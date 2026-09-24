"""Direct OpenModelica runtime prototype for external Modelica classes.

This module is import-safe: it does not import OMPython or start
OpenModelica at module import time. Real OpenModelica access happens only when
``OMDirectRuntimeBackend`` is invoked without an injected controller.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

from ._om_metadata import (
    NormalizedOMUnitSource,
    OMMetadataDiagnostic,
    OMMetadataLookup,
    OMVariableMetadata,
    normalize_unit_source,
    query_openmodelica_variable_metadata,
)
from ._om_result_files import (
    OMResultFileDiagnostic,
    WorkingDirectoryOwner,
    cleanup_working_directory,
    normalize_result_file,
)
from .external_adapter import (
    ExternalDiagnostic,
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalSimulationSpec,
    ExternalVariableRef,
)
from .om_session import OMCommandResult, OMSessionConfig, OMSessionController, quote_om_string


OM_BACKEND_NAME = "openmodelica-direct"
OMUnitSource = NormalizedOMUnitSource | Literal["openmodelica", "user", "modelica_si_default"]
OMVariableRole = Literal["time", "state", "output", "input", "parameter", "local", "unknown"]
DiagnosticSeverity = Literal["info", "warning", "error"]


class OMRuntimeError(RuntimeError):
    """Raised when direct OpenModelica runtime execution cannot complete."""

    def __init__(self, message: str, diagnostics: Sequence["OMSimulationDiagnostic"] = ()):
        super().__init__(message)
        self.diagnostics = tuple(diagnostics)


@dataclass(frozen=True)
class OMSimulationDiagnostic:
    """Structured diagnostic emitted by the direct OpenModelica runtime."""

    message: str
    severity: DiagnosticSeverity = "error"
    command: str | None = None
    raw_result: Any = None
    source: str | None = None
    exception_type: str | None = None
    exception_message: str | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class OMVariableRequest:
    """One explicitly requested OpenModelica output variable."""

    name: str
    alias: str | None = None
    unit: str | None = None
    unit_source: OMUnitSource | None = None
    required: bool = True
    description: str | None = None
    role: OMVariableRole = "unknown"
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("OMVariableRequest.name must be non-empty.")
        if self.alias is not None and not self.alias.strip():
            raise ValueError("OMVariableRequest.alias must be non-empty when provided.")
        if self.role not in {"time", "state", "output", "input", "parameter", "local", "unknown"}:
            raise ValueError(
                "role must be one of 'time', 'state', 'output', 'input', "
                "'parameter', 'local', or 'unknown'."
            )
        unit_source = self.unit_source
        if unit_source is None:
            unit_source = "request" if self.unit is not None else "unknown"
        unit_source = normalize_unit_source(unit_source)
        if self.unit is not None and not str(self.unit).strip():
            raise ValueError("OMVariableRequest.unit must be non-empty when provided.")
        object.__setattr__(self, "unit_source", unit_source)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def output_name(self) -> str:
        """PyxCybSim-facing name used in normalized outputs."""
        return self.alias or self.name


@dataclass(frozen=True)
class OMSimulationRequest:
    """Typed request for one direct OpenModelica class simulation."""

    model_class: str
    variables: Sequence[OMVariableRequest | str]
    start_time: float
    stop_time: float
    output_times: Sequence[float] | None = None
    number_of_intervals: int | None = None
    output_interval: float | None = None
    time_unit: str | None = None
    use_modelica_default_units: bool = False
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    simulation_options: Mapping[str, Any] = field(default_factory=dict)
    working_directory: str | Path | None = None
    result_prefix: str | None = None
    cybsim_package: str | Path | None = None
    load_cybsim: bool = True
    require_class_exists: bool = True
    query_variable_metadata: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    label: str | None = None

    def __post_init__(self) -> None:
        if not self.model_class or not self.model_class.strip():
            raise ValueError("OMSimulationRequest.model_class must be non-empty.")
        start_time = float(self.start_time)
        stop_time = float(self.stop_time)
        if not isfinite(start_time) or not isfinite(stop_time):
            raise ValueError("OMSimulationRequest start_time and stop_time must be finite.")
        if stop_time < start_time:
            raise ValueError("OMSimulationRequest.stop_time must be greater than or equal to start_time.")

        variables = tuple(_coerce_variable_request(item) for item in self.variables)
        if not variables:
            raise ValueError("At least one OMVariableRequest is required.")

        grid_count = sum(
            value is not None
            for value in (self.output_times, self.number_of_intervals, self.output_interval)
        )
        if grid_count != 1:
            raise ValueError(
                "Provide exactly one of output_times, number_of_intervals, or output_interval."
            )
        output_times, number_of_intervals = _resolve_time_grid(
            start_time=start_time,
            stop_time=stop_time,
            output_times=self.output_times,
            number_of_intervals=self.number_of_intervals,
            output_interval=self.output_interval,
        )

        parameters = dict(self.parameter_overrides)
        starts = dict(self.start_value_overrides)
        overlap = set(parameters).intersection(starts)
        if overlap:
            raise ValueError(
                "parameter_overrides and start_value_overrides must not share keys: "
                + ", ".join(sorted(overlap))
            )

        working_directory = None if self.working_directory is None else Path(self.working_directory)
        cybsim_package = None if self.cybsim_package is None else Path(self.cybsim_package)
        if self.time_unit is not None and not str(self.time_unit).strip():
            raise ValueError("time_unit must be non-empty when provided.")
        if self.result_prefix is not None and not self.result_prefix.strip():
            raise ValueError("result_prefix must be non-empty when provided.")

        object.__setattr__(self, "start_time", start_time)
        object.__setattr__(self, "stop_time", stop_time)
        object.__setattr__(self, "variables", variables)
        object.__setattr__(self, "output_times", output_times)
        object.__setattr__(self, "number_of_intervals", number_of_intervals)
        object.__setattr__(self, "working_directory", working_directory)
        object.__setattr__(self, "cybsim_package", cybsim_package)
        object.__setattr__(self, "query_variable_metadata", bool(self.query_variable_metadata))
        object.__setattr__(self, "parameter_overrides", MappingProxyType(parameters))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(starts))
        object.__setattr__(self, "simulation_options", MappingProxyType(dict(self.simulation_options)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class OMSimulationResult:
    """Normalized direct OpenModelica simulation result before external adaptation."""

    model_class: str
    time: tuple[float, ...]
    outputs: Mapping[str, tuple[Any, ...]]
    variable_requests: tuple[OMVariableRequest, ...]
    request: OMSimulationRequest
    backend: str = OM_BACKEND_NAME
    output_units: Mapping[str, str | None] = field(default_factory=dict)
    output_unit_sources: Mapping[str, OMUnitSource] = field(default_factory=dict)
    result_file: Path | None = None
    working_directory: Path | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    diagnostics: tuple[OMSimulationDiagnostic, ...] = ()
    provenance: Mapping[str, Any] = field(default_factory=dict)
    success: bool = True

    def __post_init__(self) -> None:
        time = tuple(float(t) for t in self.time)
        if not time:
            raise ValueError("OMSimulationResult.time must not be empty.")
        if any(not isfinite(t) for t in time):
            raise ValueError("OMSimulationResult.time must contain only finite values.")
        if any(current < previous for previous, current in zip(time, time[1:])):
            raise ValueError("OMSimulationResult.time must be non-decreasing.")
        outputs = {str(name): tuple(values) for name, values in self.outputs.items()}
        for name, values in outputs.items():
            if len(values) != len(time):
                raise ValueError(
                    f"OM output {name!r} has {len(values)} samples, expected {len(time)}."
                )
        object.__setattr__(self, "time", time)
        object.__setattr__(self, "outputs", MappingProxyType(outputs))
        object.__setattr__(self, "variable_requests", tuple(self.variable_requests))
        object.__setattr__(self, "output_units", MappingProxyType(dict(self.output_units)))
        object.__setattr__(self, "output_unit_sources", MappingProxyType(dict(self.output_unit_sources)))
        if self.result_file is not None:
            object.__setattr__(self, "result_file", Path(self.result_file))
        if self.working_directory is not None:
            object.__setattr__(self, "working_directory", Path(self.working_directory))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def t(self) -> tuple[float, ...]:
        """Alias matching ``ExternalSimulationOutcome.t``."""
        return self.time


@dataclass(frozen=True)
class OMRuntimeCapabilities:
    """Capabilities exposed by the direct OpenModelica runtime backend."""

    backend_name: str = OM_BACKEND_NAME
    can_create_session: bool = True
    can_load_cybsim: bool = True
    can_simulate: bool = True
    can_extract_values: bool = True
    supports_result_file_extraction: bool = False
    supports_val_extraction: bool = True
    supports_parameter_overrides: bool = True
    supports_start_value_overrides: bool = True
    dependency_available: bool | None = None
    diagnostics: tuple[OMSimulationDiagnostic, ...] = ()


class OMDirectRuntimeBackend:
    """Minimal direct OpenModelica backend over ``OMSessionController``."""

    backend_name = OM_BACKEND_NAME

    def __init__(
        self,
        controller: OMSessionController | None = None,
        *,
        config: OMSessionConfig | None = None,
    ):
        self._controller = controller
        self._config = config

    @property
    def capabilities(self) -> OMRuntimeCapabilities:
        """Return static capabilities without starting OpenModelica."""
        return OMRuntimeCapabilities()

    def close(self) -> None:
        """Close the underlying controller if it has been created."""
        if self._controller is not None:
            self._controller.close()

    def simulate(self, request: OMSimulationRequest) -> OMSimulationResult:
        """Simulate one Modelica class and extract requested trajectories."""
        controller = self._get_controller()
        diagnostics: list[OMSimulationDiagnostic] = []
        old_cwd: str | None = None
        temp_dir: TemporaryDirectory[str] | None = None
        result: OMSimulationResult | None = None
        working_dir: Path | None = None
        result_file: Path | None = None
        working_dir_owner: WorkingDirectoryOwner = (
            "caller_supplied" if request.working_directory is not None else "runtime_temporary"
        )

        try:
            if request.load_cybsim:
                load_result = controller.load_cybsim(request.cybsim_package)
                diagnostics.extend(_diagnostics_from_command(load_result, source="load_cybsim"))
                if not load_result.ok:
                    raise OMRuntimeError("OpenModelica failed to load CybSim.", diagnostics)

            if request.require_class_exists:
                class_result = controller.class_exists(request.model_class)
                diagnostics.extend(_diagnostics_from_command(class_result, source="class_exists"))
                if class_result.parsed_value is not True:
                    diagnostics.append(
                        OMSimulationDiagnostic(
                            message=f"OpenModelica class not found: {request.model_class}",
                            command=class_result.expression,
                            raw_result=class_result.raw_response,
                            source="class_exists",
                        )
                    )
                    raise OMRuntimeError(f"OpenModelica class not found: {request.model_class}", diagnostics)

            version_result = controller.send("getVersion()", false_is_error=False)
            diagnostics.extend(_diagnostics_from_command(version_result, source="metadata"))
            openmodelica_version = (
                str(version_result.parsed_value).strip().strip('"')
                if isinstance(version_result.parsed_value, str)
                else None
            )

            old_cwd_result = controller.send('OpenModelica.Scripting.cd("")', false_is_error=False)
            diagnostics.extend(_diagnostics_from_command(old_cwd_result, source="working_directory"))
            if old_cwd_result.parsed_value:
                old_cwd = str(old_cwd_result.parsed_value).strip().strip('"')

            working_dir, temp_dir = _working_directory_for_request(request)
            working_dir.mkdir(parents=True, exist_ok=True)
            cd_result = controller.send(f"OpenModelica.Scripting.cd({quote_om_string(working_dir)})")
            diagnostics.extend(_diagnostics_from_command(cd_result, source="working_directory"))
            if not cd_result.ok:
                raise OMRuntimeError(f"OpenModelica failed to enter working directory: {working_dir}", diagnostics)

            command = _simulate_expression(request)
            simulate_result = controller.send(command)
            diagnostics.extend(_diagnostics_from_command(simulate_result, source="simulate"))
            if not simulate_result.ok:
                raise OMRuntimeError("OpenModelica simulation failed.", diagnostics)

            result_file_provenance = _result_file_from_response(
                simulate_result.raw_response,
                working_dir,
                working_dir_owner=working_dir_owner,
            )
            result_file = result_file_provenance.path
            metadata_lookup = (
                query_openmodelica_variable_metadata(
                    controller,
                    model_class=request.model_class,
                    variable_names=tuple(variable.name for variable in request.variables),
                )
                if request.query_variable_metadata
                else OMMetadataLookup()
            )
            diagnostics.extend(_diagnostics_from_metadata(metadata_lookup.diagnostics))
            outputs, units, unit_sources, extraction_diagnostics = _extract_outputs(
                controller,
                request,
                metadata_lookup.variables,
            )
            diagnostics.extend(extraction_diagnostics)

            result = OMSimulationResult(
                model_class=request.model_class,
                time=tuple(request.output_times or ()),
                outputs=outputs,
                variable_requests=tuple(request.variables),
                request=request,
                output_units=units,
                output_unit_sources=unit_sources,
                result_file=result_file,
                working_directory=working_dir,
                metadata={
                    **dict(request.metadata),
                    "time_unit": _time_unit(request),
                    "time_unit_source": _time_unit_source(request),
                    "metadata_query_enabled": request.query_variable_metadata,
                    "variable_metadata": _metadata_lookup_payload(metadata_lookup),
                },
                diagnostics=tuple(diagnostics),
                provenance={
                    **dict(request.provenance),
                    "backend": self.backend_name,
                    "openmodelica_version": openmodelica_version,
                    "simulate_command": command,
                    **result_file_provenance.to_provenance(),
                    "temporary_working_directory": request.working_directory is None,
                    "extraction_policy": "val",
                    "result_file_extraction_policy": "deferred",
                    "metadata_query_enabled": request.query_variable_metadata,
                    "metadata_query_policy": metadata_lookup.provenance.get("metadata_query_policy", "disabled"),
                    "time_unit": _time_unit(request),
                    "time_unit_source": _time_unit_source(request),
                    "parameter_overrides": dict(request.parameter_overrides),
                    "start_value_overrides": dict(request.start_value_overrides),
                },
                success=True,
            )
        finally:
            if old_cwd:
                controller.send(f"OpenModelica.Scripting.cd({quote_om_string(old_cwd)})", false_is_error=False)
            cleanup_report = cleanup_working_directory(
                temp_dir.cleanup if temp_dir is not None else None,
                working_directory=working_dir,
                owner=working_dir_owner,
                result_file=result_file,
            )
            if result is not None:
                result = replace(
                    result,
                    diagnostics=(
                        *result.diagnostics,
                        *_diagnostics_from_result_file(cleanup_report.diagnostics),
                    ),
                    provenance={
                        **dict(result.provenance),
                        **dict(cleanup_report.provenance),
                    },
                    metadata={
                        **dict(result.metadata),
                        "cleanup_status": cleanup_report.status,
                    },
                )

        if result is None:
            raise OMRuntimeError("OpenModelica simulation did not produce a result.", diagnostics)
        return result

    def _get_controller(self) -> OMSessionController:
        if self._controller is None:
            self._controller = OMSessionController.create_real(config=self._config)
        return self._controller


def om_result_to_external_outcome(
    result: OMSimulationResult,
    *,
    metadata: Mapping[str, Any] | None = None,
    provenance: Mapping[str, Any] | None = None,
) -> ExternalSimulationOutcome:
    """Convert a direct OpenModelica result to an external simulation outcome."""
    diagnostics = tuple(
        ExternalDiagnostic(
            message=diagnostic.message,
            severity=diagnostic.severity,
            backend=result.backend,
            source=diagnostic.source or "om_runtime",
            exception_type=diagnostic.exception_type,
            exception_message=diagnostic.exception_message,
        )
        for diagnostic in result.diagnostics
    )
    model = ExternalModelRef(
        name=result.request.label or result.model_class,
        backend_family="openmodelica",
        source_model_name=result.model_class,
        provenance={
            "model_class": result.model_class,
            "backend": result.backend,
            "working_directory": None if result.working_directory is None else str(result.working_directory),
            "result_file": None if result.result_file is None else str(result.result_file),
            **dict(result.request.provenance),
        },
    )
    variables: list[ExternalVariableRef] = []
    requested_outputs: list[ExternalVariableRef] = []
    for request in result.variable_requests:
        name = request.output_name
        if name not in result.outputs:
            continue
        variable = ExternalVariableRef(
            external_name=request.name,
            name=name,
            role=request.role,
            unit=result.output_units.get(name),
            description=request.description,
            provenance={
                "source": "openmodelica-direct",
                "unit_source": result.output_unit_sources.get(name, "unknown"),
                "normalized_unit_source": normalize_unit_source(result.output_unit_sources.get(name, "unknown")),
                "extraction_policy": "val",
                "result_file_extraction_policy": result.provenance.get("result_file_extraction_policy", "deferred"),
                "metadata": dict(result.metadata.get("variable_metadata", {})).get(request.name, {}),
                **dict(request.provenance),
            },
            required=request.required,
        )
        variables.append(variable)
        requested_outputs.append(variable)

    spec = ExternalSimulationSpec(
        model=model,
        start_time=result.request.start_time,
        stop_time=result.request.stop_time,
        requested_outputs=tuple(requested_outputs),
        parameter_overrides=dict(result.request.parameter_overrides),
        start_value_overrides=dict(result.request.start_value_overrides),
        backend_name=result.backend,
        backend_options=dict(result.request.simulation_options),
        provenance={
            "model_class": result.model_class,
            "case_metadata": dict(result.request.metadata),
            **dict(result.request.provenance),
        },
    )
    outcome_provenance = {
        **dict(result.provenance),
        **dict(provenance or {}),
        "metadata": dict(metadata or {}),
        "output_unit_sources": dict(result.output_unit_sources),
        "spec": dict(spec.provenance),
    }
    return ExternalSimulationOutcome(
        t=result.time,
        values=result.outputs,
        variables=tuple(variables),
        model=model,
        backend_name=result.backend,
        diagnostics=diagnostics,
        provenance=outcome_provenance,
        success=result.success,
        metadata=None,
        spec=spec,
    )


def run_om_external(
    request: OMSimulationRequest | None = None,
    *,
    model_class: str | None = None,
    variables: Sequence[OMVariableRequest | str] | None = None,
    start_time: float = 0.0,
    stop_time: float = 1.0,
    output_times: Sequence[float] | None = None,
    number_of_intervals: int | None = None,
    output_interval: float | None = None,
    time_unit: str | None = None,
    use_modelica_default_units: bool = False,
    parameter_overrides: Mapping[str, Any] | None = None,
    start_value_overrides: Mapping[str, Any] | None = None,
    simulation_options: Mapping[str, Any] | None = None,
    working_directory: str | Path | None = None,
    result_prefix: str | None = None,
    cybsim_package: str | Path | None = None,
    load_cybsim: bool = True,
    require_class_exists: bool = True,
    query_variable_metadata: bool = False,
    metadata: Mapping[str, Any] | None = None,
    provenance: Mapping[str, Any] | None = None,
    label: str | None = None,
    backend: OMDirectRuntimeBackend | None = None,
) -> ExternalSimulationOutcome:
    """Run one direct OpenModelica simulation and return an external outcome."""
    resolved_request = request or OMSimulationRequest(
        model_class=_require_model_class(model_class),
        variables=tuple(variables or ()),
        start_time=start_time,
        stop_time=stop_time,
        output_times=output_times,
        number_of_intervals=number_of_intervals,
        output_interval=output_interval,
        time_unit=time_unit,
        use_modelica_default_units=use_modelica_default_units,
        parameter_overrides=dict(parameter_overrides or {}),
        start_value_overrides=dict(start_value_overrides or {}),
        simulation_options=dict(simulation_options or {}),
        working_directory=working_directory,
        result_prefix=result_prefix,
        cybsim_package=cybsim_package,
        load_cybsim=load_cybsim,
        require_class_exists=require_class_exists,
        query_variable_metadata=query_variable_metadata,
        metadata=dict(metadata or {}),
        provenance=dict(provenance or {}),
        label=label,
    )
    runtime = backend or OMDirectRuntimeBackend()
    return om_result_to_external_outcome(runtime.simulate(resolved_request))


def run_om_external_case(
    request: OMSimulationRequest,
    *,
    case_id: str | None = None,
    label: str | None = None,
    case_metadata: Mapping[str, Any] | None = None,
    provenance: Mapping[str, Any] | None = None,
    backend: OMDirectRuntimeBackend | None = None,
) -> ExternalSimulationOutcome:
    """Run one explicit direct OpenModelica case from an OM request template.

    This intentionally does not consume ``ExternalCaseSpec`` because that
    contract is FMU-path-specific today. Case metadata/provenance is merged into
    the OM request before execution.
    """
    metadata = {**dict(request.metadata), **dict(case_metadata or {})}
    if case_id is not None:
        metadata.setdefault("ID", case_id)
    merged_provenance = {**dict(request.provenance), **dict(provenance or {})}
    if case_id is not None:
        merged_provenance["case_id"] = case_id
    if label is not None:
        merged_provenance["case_label"] = label
    return run_om_external(
        replace(
            request,
            output_times=request.output_times,
            number_of_intervals=None,
            output_interval=None,
            label=label or request.label or case_id,
            metadata=metadata,
            provenance=merged_provenance,
        ),
        backend=backend,
    )


def _coerce_variable_request(item: OMVariableRequest | str) -> OMVariableRequest:
    if isinstance(item, OMVariableRequest):
        return item
    return OMVariableRequest(name=str(item))


def _resolve_time_grid(
    *,
    start_time: float,
    stop_time: float,
    output_times: Sequence[float] | None,
    number_of_intervals: int | None,
    output_interval: float | None,
) -> tuple[tuple[float, ...], int]:
    if output_times is not None:
        times = tuple(float(t) for t in output_times)
        _validate_times(times)
        if times[0] < start_time or times[-1] > stop_time:
            raise ValueError("output_times must fall within start_time and stop_time.")
        intervals = max(len(times) - 1, 1)
        return times, intervals

    if number_of_intervals is not None:
        intervals = int(number_of_intervals)
        if intervals < 1:
            raise ValueError("number_of_intervals must be positive.")
        times = _linspace(start_time, stop_time, intervals)
        return times, intervals

    assert output_interval is not None
    interval = float(output_interval)
    if interval <= 0.0 or not isfinite(interval):
        raise ValueError("output_interval must be finite and positive.")
    duration = stop_time - start_time
    if duration < 0:
        raise ValueError("stop_time must be greater than or equal to start_time.")
    intervals = int(round(duration / interval))
    if intervals < 1:
        raise ValueError("output_interval is larger than the requested duration.")
    if abs(intervals * interval - duration) > max(1e-12, abs(duration) * 1e-9):
        raise ValueError("output_interval must divide the requested duration for Phase 22E.")
    return _linspace(start_time, stop_time, intervals), intervals


def _validate_times(times: Sequence[float]) -> None:
    if not times:
        raise ValueError("output_times must not be empty.")
    if any(not isfinite(t) for t in times):
        raise ValueError("output_times must contain only finite values.")
    if any(current < previous for previous, current in zip(times, times[1:])):
        raise ValueError("output_times must be non-decreasing.")


def _linspace(start: float, stop: float, intervals: int) -> tuple[float, ...]:
    if intervals == 0:
        return (start,)
    step = (stop - start) / intervals
    return tuple(start + index * step for index in range(intervals)) + (stop,)


def _simulate_expression(request: OMSimulationRequest) -> str:
    pieces = [
        request.model_class,
        f"startTime={_om_number(request.start_time)}",
        f"stopTime={_om_number(request.stop_time)}",
        f"numberOfIntervals={request.number_of_intervals}",
    ]
    if request.result_prefix:
        pieces.append(f'fileNamePrefix="{request.result_prefix}"')
    simflags = _override_simflags(request)
    if simflags:
        pieces.append(f"simflags={quote_om_string(simflags)}")
    if request.simulation_options:
        unsupported = ", ".join(sorted(request.simulation_options))
        raise OMRuntimeError(
            "Phase 22E does not support arbitrary OpenModelica simulation_options: "
            + unsupported
        )
    return "simulate(" + ", ".join(pieces) + ")"


def _override_simflags(request: OMSimulationRequest) -> str:
    overrides = {**dict(request.parameter_overrides), **dict(request.start_value_overrides)}
    if not overrides:
        return ""
    pairs = []
    for key in sorted(overrides):
        if not str(key).strip():
            raise OMRuntimeError("OpenModelica override names must be non-empty.")
        pairs.append(f"{key}={_override_value(overrides[key])}")
    return "-override " + ",".join(pairs)


def _override_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        numeric = float(value)
        if not isfinite(numeric):
            raise OMRuntimeError("OpenModelica override values must be finite.")
        return _om_number(numeric)
    if isinstance(value, str):
        if any(char in value for char in (",", "\n", "\r")):
            raise OMRuntimeError("String override values must not contain commas or newlines.")
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    raise OMRuntimeError(f"Unsupported OpenModelica override value type: {type(value).__name__}.")


def _extract_outputs(
    controller: OMSessionController,
    request: OMSimulationRequest,
    variable_metadata: Mapping[str, OMVariableMetadata] | None = None,
) -> tuple[dict[str, tuple[Any, ...]], dict[str, str | None], dict[str, OMUnitSource], tuple[OMSimulationDiagnostic, ...]]:
    outputs: dict[str, tuple[Any, ...]] = {}
    units: dict[str, str | None] = {}
    unit_sources: dict[str, OMUnitSource] = {}
    diagnostics: list[OMSimulationDiagnostic] = []
    metadata_by_name = dict(variable_metadata or {})

    for variable in request.variables:
        values: list[Any] = []
        variable_diagnostics: list[OMSimulationDiagnostic] = []
        for time_value in request.output_times or ():
            expression = f"val({variable.name}, {_om_number(time_value)})"
            result = controller.send(expression, false_is_error=False)
            variable_diagnostics.extend(_diagnostics_from_command(result, source="val"))
            if not result.ok or result.parsed_value is None:
                break
            try:
                values.append(_coerce_om_value(result.parsed_value))
            except ValueError as exc:
                variable_diagnostics.append(
                    OMSimulationDiagnostic(
                        message=str(exc),
                        command=expression,
                        raw_result=result.raw_response,
                        source="val",
                        exception_type=type(exc).__name__,
                        exception_message=str(exc),
                    )
                )
                break

        if len(values) != len(request.output_times or ()):
            diagnostics.extend(variable_diagnostics)
            message = f"OpenModelica did not return all requested values for variable {variable.name!r}."
            diagnostics.append(OMSimulationDiagnostic(message=message, source="val"))
            if variable.required:
                raise OMRuntimeError(message, diagnostics)
            continue

        diagnostics.extend(variable_diagnostics)
        output_name = variable.output_name
        outputs[output_name] = tuple(values)
        unit, unit_source, unit_diagnostics = _unit_for_variable(
            variable,
            request,
            metadata_by_name.get(variable.name),
        )
        units[output_name] = unit
        unit_sources[output_name] = unit_source
        diagnostics.extend(unit_diagnostics)

    return outputs, units, unit_sources, tuple(diagnostics)


def _unit_for_variable(
    variable: OMVariableRequest,
    request: OMSimulationRequest,
    metadata: OMVariableMetadata | None = None,
) -> tuple[str | None, OMUnitSource, tuple[OMSimulationDiagnostic, ...]]:
    diagnostics: list[OMSimulationDiagnostic] = []
    variable_unit_source = normalize_unit_source(variable.unit_source)
    if variable.unit is not None:
        if (
            variable_unit_source == "request"
            and metadata is not None
            and metadata.unit is not None
            and metadata.unit != variable.unit
        ):
            diagnostics.append(
                OMSimulationDiagnostic(
                    message=(
                        f"Requested unit for {variable.name!r} conflicts with "
                        f"OpenModelica metadata unit {metadata.unit!r}; preserving request unit."
                    ),
                    severity="warning",
                    source="metadata",
                    provenance={
                        "variable": variable.name,
                        "request_unit": variable.unit,
                        "metadata_unit": metadata.unit,
                        "unit_source": "request",
                        "metadata_unit_source": metadata.unit_source,
                    },
                )
            )
        return variable.unit, variable_unit_source, tuple(diagnostics)
    if metadata is not None and metadata.unit is not None:
        return metadata.unit, "openmodelica_metadata", tuple(diagnostics)
    if variable_unit_source == "openmodelica_metadata":
        return variable.unit, "openmodelica_metadata", tuple(diagnostics)
    if variable_unit_source == "result_file_metadata":
        return variable.unit, "result_file_metadata", tuple(diagnostics)
    if request.use_modelica_default_units:
        return None, "modelica_si_fallback", tuple(diagnostics)
    return None, "unknown", tuple(diagnostics)


def _diagnostics_from_command(result: OMCommandResult, *, source: str) -> tuple[OMSimulationDiagnostic, ...]:
    diagnostics = [
        OMSimulationDiagnostic(
            message=diagnostic.message,
            severity=diagnostic.severity,
            command=diagnostic.expression or result.expression,
            raw_result=result.raw_response,
            source=source,
            exception_type=diagnostic.exception_type,
            exception_message=diagnostic.exception_message,
        )
        for diagnostic in result.diagnostics
    ]
    return tuple(diagnostics)


def _diagnostics_from_metadata(
    diagnostics: Sequence[OMMetadataDiagnostic],
) -> tuple[OMSimulationDiagnostic, ...]:
    return tuple(
        OMSimulationDiagnostic(
            message=diagnostic.message,
            severity=diagnostic.severity,
            command=diagnostic.command,
            raw_result=diagnostic.raw_result,
            source=diagnostic.source,
            exception_type=diagnostic.exception_type,
            exception_message=diagnostic.exception_message,
            provenance=diagnostic.provenance,
        )
        for diagnostic in diagnostics
    )


def _diagnostics_from_result_file(
    diagnostics: Sequence[OMResultFileDiagnostic],
) -> tuple[OMSimulationDiagnostic, ...]:
    return tuple(
        OMSimulationDiagnostic(
            message=diagnostic.message,
            severity=diagnostic.severity,
            source=diagnostic.source,
            exception_type=diagnostic.exception_type,
            exception_message=diagnostic.exception_message,
            provenance=diagnostic.provenance,
        )
        for diagnostic in diagnostics
    )


def _metadata_lookup_payload(lookup: OMMetadataLookup) -> dict[str, dict[str, Any]]:
    payload: dict[str, dict[str, Any]] = {}
    for name, metadata in lookup.variables.items():
        payload[name] = {
            "name": metadata.name,
            "unit": metadata.unit,
            "unit_source": metadata.unit_source,
            "display_unit": metadata.display_unit,
            "quantity": metadata.quantity,
            "description": metadata.description,
            "variability": metadata.variability,
            "causality": metadata.causality,
            "source": metadata.source,
            "provenance": dict(metadata.provenance),
        }
    return payload


def _coerce_om_value(value: Any) -> Any:
    if isinstance(value, int | float):
        numeric = float(value)
        if not isfinite(numeric):
            raise ValueError("OpenModelica returned a non-finite numeric value.")
        return numeric
    if isinstance(value, str):
        text = value.strip().strip('"')
        try:
            numeric = float(text)
        except ValueError as exc:
            raise ValueError(f"OpenModelica returned a non-numeric value: {value!r}.") from exc
        if not isfinite(numeric):
            raise ValueError("OpenModelica returned a non-finite numeric value.")
        return numeric
    raise ValueError(f"OpenModelica returned an unsupported value type: {type(value).__name__}.")


def _working_directory_for_request(
    request: OMSimulationRequest,
) -> tuple[Path, TemporaryDirectory[str] | None]:
    if request.working_directory is not None:
        return Path(request.working_directory).expanduser().resolve(), None
    temp_dir = TemporaryDirectory(prefix="pyxcybsim_om_")
    return Path(temp_dir.name).resolve(), temp_dir


def _result_file_from_response(
    response: Any,
    working_dir: Path,
    *,
    working_dir_owner: WorkingDirectoryOwner,
):
    if isinstance(response, Mapping):
        for key in ("resultFile", "result_file"):
            if key in response and response[key]:
                return normalize_result_file(
                    response[key],
                    working_directory=working_dir,
                    source="openmodelica_response",
                    working_directory_owner=working_dir_owner,
                )
    if isinstance(response, str) and response.strip():
        return normalize_result_file(
            response,
            working_directory=working_dir,
            source="openmodelica_response",
            working_directory_owner=working_dir_owner,
        )
    return normalize_result_file(
        None,
        working_directory=working_dir,
        source="unknown",
        working_directory_owner=working_dir_owner,
    )


def _time_unit(request: OMSimulationRequest) -> str | None:
    if request.time_unit is not None:
        return request.time_unit
    if request.use_modelica_default_units:
        return "s"
    return None


def _time_unit_source(request: OMSimulationRequest) -> str:
    if request.time_unit is not None:
        return "request"
    if request.use_modelica_default_units:
        return "modelica_si_fallback"
    return "unknown"


def _om_number(value: float) -> str:
    return f"{float(value):.15g}"


def _require_model_class(model_class: str | None) -> str:
    if model_class is None:
        raise ValueError("model_class is required for direct OpenModelica execution.")
    return model_class


def replace_om_request(request: OMSimulationRequest, **changes: Any) -> OMSimulationRequest:
    """Return ``request`` with ``changes`` applied, keeping its single time grid.

    ``OMSimulationRequest`` normalizes its time grid when constructed, so a plain
    ``dataclasses.replace`` would present more than one grid field and fail.
    """

    if request.number_of_intervals is not None:
        grid = {"output_times": None, "output_interval": None}
    elif request.output_interval is not None:
        grid = {"output_times": None, "number_of_intervals": None}
    else:
        grid = {"number_of_intervals": None, "output_interval": None}
    return replace(request, **{**grid, **changes})


__all__ = [
    "OMDirectRuntimeBackend",
    "OMRuntimeCapabilities",
    "OMRuntimeError",
    "OMSimulationDiagnostic",
    "OMSimulationRequest",
    "OMSimulationResult",
    "OMVariableRequest",
    "om_result_to_external_outcome",
    "replace_om_request",
    "run_om_external",
    "run_om_external_case",
]

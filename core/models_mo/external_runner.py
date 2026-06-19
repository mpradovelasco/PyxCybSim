"""Minimal Python API runner for single-FMU external simulations."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable, Mapping, Sequence

from .external_adapter import (
    DefaultExternalResultAdapter,
    ExternalModelRef,
    ExternalResultAdapter,
    ExternalSimulationOutcome,
    ExternalSimulationSpec,
    ExternalVariableRef,
    external_model_ref_from_fmu_metadata,
)
from .fmu_runtime import FMPyRuntimeBackend, FMURuntimeBackend, FMUSimulationRequest


@dataclass(frozen=True)
class ExternalCaseSpec:
    """Explicit Python API contract for one external FMU case."""

    fmu_path: str | Path
    case_id: str | None = None
    label: str | None = None
    start_time: float = 0.0
    stop_time: float = 1.0
    output_interval: float | None = None
    output_times: Sequence[float] | None = None
    requested_outputs: Sequence[str | ExternalVariableRef] = ()
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    case_metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    require_exists: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "fmu_path",
            _resolve_fmu_path(self.fmu_path, require_exists=self.require_exists),
        )
        start_time = float(self.start_time)
        stop_time = float(self.stop_time)
        if stop_time < start_time:
            raise ValueError("External case stop_time must be greater than or equal to start_time.")
        if self.output_interval is not None and self.output_times is not None:
            raise ValueError("Provide at most one of output_interval or output_times.")

        object.__setattr__(self, "start_time", start_time)
        object.__setattr__(self, "stop_time", stop_time)
        if self.output_interval is not None:
            object.__setattr__(self, "output_interval", float(self.output_interval))
        if self.output_times is not None:
            object.__setattr__(self, "output_times", tuple(float(t) for t in self.output_times))
        object.__setattr__(self, "requested_outputs", tuple(self.requested_outputs))
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "case_metadata", MappingProxyType(dict(self.case_metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


ExternalFMURunner = Callable[..., ExternalSimulationOutcome]


def build_fmu_external_request(
    fmu_path: str | Path,
    *,
    start_time: float,
    stop_time: float,
    output_interval: float | None = None,
    output_times: Sequence[float] | None = None,
    requested_outputs: Sequence[str | ExternalVariableRef] = (),
    parameter_overrides: Mapping[str, Any] | None = None,
    start_value_overrides: Mapping[str, Any] | None = None,
    backend_options: Mapping[str, Any] | None = None,
    label: str | None = None,
    require_exists: bool = True,
) -> FMUSimulationRequest:
    """Build a backend-neutral FMU request for one external run."""
    path = _resolve_fmu_path(fmu_path, require_exists=require_exists)
    if output_interval is not None and output_times is not None:
        raise ValueError("Provide at most one of output_interval or output_times.")

    return FMUSimulationRequest(
        fmu_path=path,
        start_time=float(start_time),
        stop_time=float(stop_time),
        output_interval=output_interval,
        output_times=None if output_times is None else tuple(float(t) for t in output_times),
        start_values=_merge_start_values(parameter_overrides, start_value_overrides),
        output_variables=tuple(_requested_output_names(requested_outputs)),
        backend="fmpy",
        backend_options=dict(backend_options or {}),
        label=label,
    )


def run_fmu_external(
    fmu_path: str | Path,
    *,
    start_time: float,
    stop_time: float,
    output_interval: float | None = None,
    output_times: Sequence[float] | None = None,
    requested_outputs: Sequence[str | ExternalVariableRef] = (),
    parameter_overrides: Mapping[str, Any] | None = None,
    start_value_overrides: Mapping[str, Any] | None = None,
    backend_options: Mapping[str, Any] | None = None,
    label: str | None = None,
    provenance: Mapping[str, Any] | None = None,
    backend: FMURuntimeBackend | None = None,
    adapter: ExternalResultAdapter | None = None,
) -> ExternalSimulationOutcome:
    """Execute one FMU through the FMPy runtime backend and normalize the result."""
    request = build_fmu_external_request(
        fmu_path,
        start_time=start_time,
        stop_time=stop_time,
        output_interval=output_interval,
        output_times=output_times,
        requested_outputs=requested_outputs,
        parameter_overrides=parameter_overrides,
        start_value_overrides=start_value_overrides,
        backend_options=backend_options,
        label=label,
    )
    runtime = backend or FMPyRuntimeBackend()
    result = runtime.simulate(request)

    model = (
        external_model_ref_from_fmu_metadata(result.metadata)
        if result.metadata is not None
        else ExternalModelRef(
            name=label or request.fmu_path.stem,
            backend_family="fmu",
            artifact_path=request.fmu_path,
            provenance={"fmu_path": str(request.fmu_path)},
        )
    )
    if label is not None and model.name != label:
        model = ExternalModelRef(
            name=label,
            backend_family=model.backend_family,
            artifact_path=model.artifact_path,
            source_model_name=model.source_model_name,
            provenance=model.provenance,
        )

    spec = ExternalSimulationSpec(
        model=model,
        start_time=request.start_time,
        stop_time=request.stop_time,
        requested_outputs=tuple(requested_outputs),
        parameter_overrides=dict(parameter_overrides or {}),
        start_value_overrides=dict(start_value_overrides or {}),
        backend_name=result.backend_name,
        backend_options=dict(backend_options or {}),
        provenance={
            "fmu_path": str(request.fmu_path),
            **dict(provenance or {}),
        },
    )
    result_adapter = adapter or DefaultExternalResultAdapter()
    return result_adapter.from_fmu_result(result, spec=spec)


def external_case_to_fmu_request(case: ExternalCaseSpec) -> FMUSimulationRequest:
    """Convert one explicit external case specification to an FMU runtime request."""
    return build_fmu_external_request(
        case.fmu_path,
        start_time=case.start_time,
        stop_time=case.stop_time,
        output_interval=case.output_interval,
        output_times=case.output_times,
        requested_outputs=case.requested_outputs,
        parameter_overrides=case.parameter_overrides,
        start_value_overrides=case.start_value_overrides,
        backend_options=case.backend_options,
        label=case.label or case.case_id,
    )


def run_fmu_external_case(
    case: ExternalCaseSpec | None = None,
    *,
    fmu_path: str | Path | None = None,
    case_id: str | None = None,
    label: str | None = None,
    start_time: float = 0.0,
    stop_time: float = 1.0,
    output_interval: float | None = None,
    output_times: Sequence[float] | None = None,
    requested_outputs: Sequence[str | ExternalVariableRef] = (),
    parameter_overrides: Mapping[str, Any] | None = None,
    start_value_overrides: Mapping[str, Any] | None = None,
    backend_options: Mapping[str, Any] | None = None,
    case_metadata: Mapping[str, Any] | None = None,
    provenance: Mapping[str, Any] | None = None,
    backend: FMURuntimeBackend | None = None,
    adapter: ExternalResultAdapter | None = None,
    runner: ExternalFMURunner | None = None,
) -> ExternalSimulationOutcome:
    """Run one explicit external FMU case through the Phase 6 Python API runner."""
    resolved_case = case or _case_from_explicit_args(
        fmu_path=fmu_path,
        case_id=case_id,
        label=label,
        start_time=start_time,
        stop_time=stop_time,
        output_interval=output_interval,
        output_times=output_times,
        requested_outputs=requested_outputs,
        parameter_overrides=parameter_overrides,
        start_value_overrides=start_value_overrides,
        backend_options=backend_options,
        case_metadata=case_metadata,
        provenance=provenance,
    )

    run = runner or run_fmu_external
    return run(
        resolved_case.fmu_path,
        start_time=resolved_case.start_time,
        stop_time=resolved_case.stop_time,
        output_interval=resolved_case.output_interval,
        output_times=resolved_case.output_times,
        requested_outputs=resolved_case.requested_outputs,
        parameter_overrides=resolved_case.parameter_overrides,
        start_value_overrides=resolved_case.start_value_overrides,
        backend_options=resolved_case.backend_options,
        label=resolved_case.label or resolved_case.case_id,
        provenance=_case_provenance(resolved_case),
        backend=backend,
        adapter=adapter,
    )


def _resolve_fmu_path(fmu_path: str | Path, *, require_exists: bool) -> Path:
    if fmu_path is None:
        raise ValueError("FMU path is required.")
    path = Path(fmu_path).expanduser().resolve()
    if require_exists and not path.is_file():
        raise FileNotFoundError(f"FMU file not found: {path}")
    return path


def _requested_output_names(requested_outputs: Sequence[str | ExternalVariableRef]) -> tuple[str, ...]:
    return tuple(
        item.external_name if isinstance(item, ExternalVariableRef) else str(item)
        for item in requested_outputs
    )


def _merge_start_values(
    parameter_overrides: Mapping[str, Any] | None,
    start_value_overrides: Mapping[str, Any] | None,
) -> dict[str, Any]:
    parameters = dict(parameter_overrides or {})
    starts = dict(start_value_overrides or {})
    overlap = set(parameters).intersection(starts)
    if overlap:
        raise ValueError(
            "Parameter overrides and start-value overrides must not share keys: "
            + ", ".join(sorted(overlap))
        )
    return {**parameters, **starts}


def _case_from_explicit_args(
    *,
    fmu_path: str | Path | None,
    case_id: str | None,
    label: str | None,
    start_time: float,
    stop_time: float,
    output_interval: float | None,
    output_times: Sequence[float] | None,
    requested_outputs: Sequence[str | ExternalVariableRef],
    parameter_overrides: Mapping[str, Any] | None,
    start_value_overrides: Mapping[str, Any] | None,
    backend_options: Mapping[str, Any] | None,
    case_metadata: Mapping[str, Any] | None,
    provenance: Mapping[str, Any] | None,
) -> ExternalCaseSpec:
    if fmu_path is None:
        raise ValueError("FMU path is required for an external case run.")
    return ExternalCaseSpec(
        fmu_path=fmu_path,
        case_id=case_id,
        label=label,
        start_time=start_time,
        stop_time=stop_time,
        output_interval=output_interval,
        output_times=output_times,
        requested_outputs=requested_outputs,
        parameter_overrides=dict(parameter_overrides or {}),
        start_value_overrides=dict(start_value_overrides or {}),
        backend_options=dict(backend_options or {}),
        case_metadata=dict(case_metadata or {}),
        provenance=dict(provenance or {}),
    )


def _case_provenance(case: ExternalCaseSpec) -> dict[str, Any]:
    case_provenance = dict(case.provenance)
    if case.case_id is not None:
        case_provenance["case_id"] = case.case_id
    if case.label is not None:
        case_provenance["case_label"] = case.label
    if case.case_metadata:
        case_provenance["case_metadata"] = dict(case.case_metadata)
    return case_provenance


__all__ = [
    "ExternalCaseSpec",
    "build_fmu_external_request",
    "external_case_to_fmu_request",
    "run_fmu_external",
    "run_fmu_external_case",
]

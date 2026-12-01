"""Explicit external .experimentspec preparation and execution.

This module is intentionally separate from the internal scenario lowering and
execution path.  External declarations lower to external descriptors and run
through ``core.models_mo`` contracts; they are never converted into StudyPlan,
RunOutcome, ResultCase, or SimResult objects.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal

import pandas as pd

from core.config import paths as config_paths
from core.config.project_context import project_context_for_spec, resolve_declared_path
from core.models_mo.config import cybsim_package_for_project
from core.models_mo.external_adapter import ExternalSimulationOutcome, ExternalVariableRef
from core.models_mo.external_dataset_bridge import (
    ExternalBridgedDatasetArtifact,
    ExternalDatasetBridgeSpec,
    ExternalIdentityBridgeSpec,
    ExternalVariableBridgeSpec,
    external_outcomes_to_bridged_dataset_artifact,
)
from core.models_mo.external_pk_exports import (
    ExternalDoseTableSpec,
    ExternalNONMEMExportArtifact,
    ExternalNONMEMExportSpec,
    ExternalObservationMapping,
    ExternalPKNCAExportArtifact,
    ExternalPKNCAExportSpec,
    build_external_nonmem_dataset,
    build_external_pknca_tables,
)
from core.models_mo.external_runner import run_fmu_external
from core.models_mo.om_external_runner import run_om_external_case_spec
from core.models_mo.om_runtime import (
    OMSimulationRequest,
    OMVariableRequest,
    replace_om_request,
    run_om_external,
)

from .diagnostics import ExperimentSpecError, ExperimentSpecValidationError
from .ir import (
    ExperimentSpec,
    ExternalBackendKind,
    ExternalDoseSourceDecl,
    ExternalExperimentDecl,
    ExternalInputTrajectoryDecl,
    ExternalModelRefDecl,
    ExternalPKExportDecl,
    ExternalRuntimeDecl,
    ExternalVariableDecl,
)
from .model_binding import raise_for_invalid_experiment_spec_model_bound
from .parser import parse_experiment_spec, parse_experiment_spec_file
from .validator import try_parse_leading_float

ExternalExperimentDiagnosticSeverity = Literal["info", "warning", "error"]


class ExperimentSpecExternalExecutionError(ExperimentSpecError):
    """Raised when an external .experimentspec cannot be prepared or executed."""


@dataclass(frozen=True)
class LoweredExternalVariableSpec:
    """Prepared external variable request, independent of backend execution."""

    name: str
    source: str
    alias: str | None = None
    role: str = "unknown"
    required: bool = True
    unit: str | None = None
    unit_source: str = "unknown"
    description: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def output_name(self) -> str:
        """Name used by bridged external tables."""

        return self.alias or self.name

    def as_external_variable_ref(self) -> ExternalVariableRef:
        """Return the FMU/external-runner variable request representation."""

        return ExternalVariableRef(
            external_name=self.source,
            name=self.output_name,
            role=_external_role(self.role),
            unit=self.unit,
            description=self.description,
            provenance={
                "declared_name": self.name,
                "unit_source": self.unit_source,
                **dict(self.metadata),
            },
            required=self.required,
        )

    def as_om_variable_request(self) -> OMVariableRequest:
        """Return the direct OpenModelica variable request representation."""

        return OMVariableRequest(
            name=self.source,
            alias=self.output_name,
            unit=self.unit,
            unit_source=self.unit_source,
            required=self.required,
            role=_om_role(self.role),
            description=self.description,
            metadata=dict(self.metadata),
            provenance={
                "declared_name": self.name,
                "unit_source": self.unit_source,
            },
        )


@dataclass(frozen=True)
class LoweredExternalModelSpec:
    """Prepared external model reference."""

    backend: ExternalBackendKind
    model_id: str | None = None
    model_knowledge_id: str | None = None
    fmu_path: str | None = None
    model_class: str | None = None
    package_path: str | None = None
    library_paths: tuple[str, ...] = ()
    model_knowledge: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "library_paths", tuple(self.library_paths))
        object.__setattr__(
            self,
            "model_knowledge",
            MappingProxyType(dict(self.model_knowledge)),
        )
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class LoweredExternalRuntimeSpec:
    """Prepared single-run external runtime settings."""

    start_time: float
    stop_time: float
    number_of_intervals: int | None = None
    output_interval: float | None = None
    time_unit: str | None = None
    tolerance: float | None = None
    solver: str | None = None
    result_file: str | None = None
    result_format: str | None = None
    variable_filter: str | None = None
    working_directory: str | None = None
    timeout_seconds: float | None = None
    cleanup_policy: str | None = None
    query_variable_metadata: bool = False
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class LoweredExternalDoseSourceSpec:
    """Prepared explicit dose/event table source for table-only exports."""

    name: str
    source: str = "table"
    table: str | None = None
    file: str | None = None
    id_column: str = "ID"
    time_column: str = "TIME"
    amount_column: str = "AMT"
    cmt_column: str | None = None
    unit: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class LoweredExternalPKExportSpec:
    """Prepared table-only PK export declaration."""

    name: str
    kind: str
    observation_variable: str
    dose_source: str | None = None
    concentration_column: str = "CONC"
    dv_column: str = "DV"
    cmt: int | None = None
    require_cmt: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class LoweredExternalInputTrajectorySpec:
    """Prepared inert external expression-input declaration.

    Phase X4 keeps this descriptor backend-neutral and table-first: it records
    what must later be materialized and bound, but it does not evaluate the
    expression, write a table, prepare wrapper parameters, or run a backend.
    """

    target: str
    expression_source: str
    referenced_names: tuple[str, ...] = ()
    kind: str = "expression"
    sample: str = "simulation_grid"
    interpolation: str = "piecewise_constant"
    extrapolation: str = "hold"
    wrapper_spec_id: str | None = None
    source_unit: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    binding: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "referenced_names", tuple(self.referenced_names))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "binding", MappingProxyType(dict(self.binding)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class LoweredExternalExperiment:
    """Prepared external experiment descriptor for exactly one external run."""

    spec: ExperimentSpec
    model: LoweredExternalModelSpec
    runtime: LoweredExternalRuntimeSpec
    variables: tuple[LoweredExternalVariableSpec, ...]
    dose_sources: tuple[LoweredExternalDoseSourceSpec, ...] = ()
    exports: tuple[LoweredExternalPKExportSpec, ...] = ()
    input_trajectories: tuple[LoweredExternalInputTrajectorySpec, ...] = ()
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "variables", tuple(self.variables))
        object.__setattr__(self, "dose_sources", tuple(self.dose_sources))
        object.__setattr__(self, "exports", tuple(self.exports))
        object.__setattr__(self, "input_trajectories", tuple(self.input_trajectories))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalExperimentDiagnostic:
    """Structured diagnostic emitted by explicit external execution."""

    stage: str
    message: str
    severity: ExternalExperimentDiagnosticSeverity = "error"
    source: str | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.severity not in {"info", "warning", "error"}:
            raise ValueError("severity must be 'info', 'warning', or 'error'.")
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalExperimentRunResult:
    """Result of an explicit external .experimentspec single-run execution."""

    spec: ExperimentSpec
    lowered: LoweredExternalExperiment
    outcome: ExternalSimulationOutcome | None = None
    dataset_artifact: ExternalBridgedDatasetArtifact | None = None
    export_artifacts: Mapping[str, ExternalPKNCAExportArtifact | ExternalNONMEMExportArtifact] = field(
        default_factory=dict
    )
    diagnostics: tuple[ExternalExperimentDiagnostic, ...] = ()
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "export_artifacts", MappingProxyType(dict(self.export_artifacts)))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def success(self) -> bool:
        """Return whether the external run produced a successful outcome and no error diagnostics."""

        outcome_success = self.outcome.success if self.outcome is not None else False
        return outcome_success and not any(item.severity == "error" for item in self.diagnostics)


FMURunner = Callable[..., ExternalSimulationOutcome]
OMRunner = Callable[..., ExternalSimulationOutcome]


def prepare_external_experiment(
    spec_or_text: ExperimentSpec | str,
    *,
    source_name: str | None = None,
    validate: bool = True,
) -> LoweredExternalExperiment:
    """Parse when needed, validate, and prepare an external experiment descriptor."""

    spec = _coerce_spec(spec_or_text, source_name=source_name)
    if spec.external is None:
        raise ExperimentSpecExternalExecutionError(
            "External execution requires VERSION: 1.1 with EXTERNAL_* declarations."
        )
    if validate:
        try:
            raise_for_invalid_experiment_spec_model_bound(spec)
        except ExperimentSpecValidationError:
            raise
        except Exception as exc:  # pragma: no cover - defensive compatibility
            raise ExperimentSpecExternalExecutionError(str(exc)) from exc
    return _lower_external_experiment(spec, spec.external)


def lower_external_experiment_spec(
    spec: ExperimentSpec,
    *,
    validate: bool = True,
) -> LoweredExternalExperiment:
    """Lower an already parsed external experiment spec into external descriptors."""

    return prepare_external_experiment(spec, validate=validate)


def run_external_experiment_spec(
    spec_or_text: ExperimentSpec | str,
    *,
    source_name: str | None = None,
    validate: bool = True,
    fmu_runner: FMURunner | None = None,
    om_runner: OMRunner | None = None,
    external_input_output_dir: str | Path | None = None,
    dose_tables: Mapping[str, pd.DataFrame] | None = None,
    build_dataset: bool = True,
    build_exports: bool = True,
) -> ExternalExperimentRunResult:
    """Execute exactly one declared external model run through explicit external contracts."""

    lowered = prepare_external_experiment(spec_or_text, source_name=source_name, validate=validate)
    runtime_provenance: dict[str, Any] = {}
    if lowered.input_trajectories:
        outcome, runtime_provenance = _run_om_with_materialized_input_trajectories(
            lowered,
            runner=om_runner,
            output_dir=external_input_output_dir,
        )
    else:
        outcome = _run_single_external(lowered, fmu_runner=fmu_runner, om_runner=om_runner)
    dataset_artifact = (
        _build_default_dataset_artifact(lowered, outcome) if build_dataset else None
    )
    export_artifacts = (
        _build_export_artifacts(lowered, dataset_artifact, dose_tables=dose_tables)
        if build_exports and lowered.exports
        else {}
    )
    diagnostics = tuple(
        ExternalExperimentDiagnostic(
            stage="runtime",
            message=diagnostic.message,
            severity=diagnostic.severity,
            source=diagnostic.source,
            provenance={"backend": diagnostic.backend},
        )
        for diagnostic in outcome.diagnostics
    )
    return ExternalExperimentRunResult(
        spec=lowered.spec,
        lowered=lowered,
        outcome=outcome,
        dataset_artifact=dataset_artifact,
        export_artifacts=export_artifacts,
        diagnostics=diagnostics,
        provenance={
            **dict(lowered.provenance),
            **runtime_provenance,
            "entry_point": "run_external_experiment_spec",
            "single_run_only": True,
        },
    )


def run_external_experiment_spec_file(
    path: str | Path,
    *,
    validate: bool = True,
    fmu_runner: FMURunner | None = None,
    om_runner: OMRunner | None = None,
    external_input_output_dir: str | Path | None = None,
    dose_tables: Mapping[str, pd.DataFrame] | None = None,
    build_dataset: bool = True,
    build_exports: bool = True,
) -> ExternalExperimentRunResult:
    """Read and execute one external .experimentspec file explicitly."""

    spec = parse_experiment_spec_file(path)
    return run_external_experiment_spec(
        spec,
        validate=validate,
        fmu_runner=fmu_runner,
        om_runner=om_runner,
        external_input_output_dir=external_input_output_dir,
        dose_tables=dose_tables,
        build_dataset=build_dataset,
        build_exports=build_exports,
    )


def _coerce_spec(spec_or_text: ExperimentSpec | str, *, source_name: str | None) -> ExperimentSpec:
    if isinstance(spec_or_text, ExperimentSpec):
        return spec_or_text
    if isinstance(spec_or_text, str):
        return parse_experiment_spec(spec_or_text, source_name=source_name)
    raise TypeError("spec_or_text must be an ExperimentSpec or .experimentspec text.")


def _lower_external_experiment(
    spec: ExperimentSpec,
    external: ExternalExperimentDecl,
) -> LoweredExternalExperiment:
    runtime = _lower_runtime(external.runtime)
    return LoweredExternalExperiment(
        spec=spec,
        model=_lower_model(external.model),
        runtime=runtime,
        variables=tuple(_lower_variable(variable) for variable in external.variables),
        dose_sources=tuple(_lower_dose_source(source) for source in external.dose_sources),
        exports=tuple(_lower_pk_export(export) for export in external.exports),
        input_trajectories=tuple(
            _lower_input_trajectory(trajectory, external)
            for trajectory in external.input_trajectories
        ),
        provenance={
            "experimentspec_name": spec.name,
            "experimentspec_version": spec.version,
            "external_execution_scope": "single_run",
            "parser_branch": "external",
            "external_input_trajectory_count": len(external.input_trajectories),
            "external_input_trajectories_lowered_only": bool(external.input_trajectories),
        },
    )


def _lower_model(model: ExternalModelRefDecl) -> LoweredExternalModelSpec:
    model_knowledge = _lower_model_knowledge_metadata(model)
    return LoweredExternalModelSpec(
        backend=model.backend,
        model_id=model.model_id,
        model_knowledge_id=model.model_knowledge_id,
        fmu_path=model.fmu_path,
        model_class=model.model_class,
        package_path=model.package_path,
        library_paths=tuple(model.library_paths),
        model_knowledge=model_knowledge,
        metadata=dict(model.metadata),
    )


def _lower_model_knowledge_metadata(model: ExternalModelRefDecl) -> dict[str, Any]:
    if (
        model.backend is not ExternalBackendKind.OPENMODELICA
        or (model.model_knowledge_id is None and model.model_class is None)
    ):
        return {}
    try:
        from core.models_mo.om_model_knowledge import default_om_model_knowledge_catalog

        catalog = default_om_model_knowledge_catalog()
        descriptor = (
            catalog.get(model.model_knowledge_id)
            if model.model_knowledge_id is not None
            else catalog.get_by_modelica_class(model.model_class or "")
        )
    except Exception as exc:
        return {
            "resolution": "unresolved",
            "reason": "model knowledge catalog unavailable",
            "error": str(exc),
        }
    if descriptor is None:
        if model.model_knowledge_id is None:
            return {}
        return {
            "resolution": "unresolved",
            "declared_model_knowledge_id": model.model_knowledge_id,
        }
    return {
        "resolution": (
            "explicit_model_knowledge_id"
            if model.model_knowledge_id is not None
            else "model_class_lookup"
        ),
        "descriptor_id": descriptor.descriptor_id,
        "modelica_class": descriptor.modelica_class,
        "source_family": descriptor.identity.source_family,
        "source_ownership": descriptor.identity.source_ownership,
        "schema_version": descriptor.identity.schema_version,
        "source_path": (
            None
            if descriptor.identity.source_path is None
            else descriptor.identity.source_path.as_posix()
        ),
        "generated_wrapper_eligible": descriptor.generated_wrapper_eligible,
        "runtime_execution": "not performed by model knowledge",
    }


def _lower_runtime(runtime: ExternalRuntimeDecl) -> LoweredExternalRuntimeSpec:
    start_time = _required_float(runtime.start_time, "EXTERNAL_RUNTIME start_time")
    stop_time = _required_float(runtime.stop_time, "EXTERNAL_RUNTIME stop_time")
    number_of_intervals = _optional_int(runtime.number_of_intervals, "EXTERNAL_RUNTIME number_of_intervals")
    output_interval = _optional_float(runtime.output_interval, "EXTERNAL_RUNTIME output_interval")
    if output_interval is None and number_of_intervals is not None and number_of_intervals > 0:
        output_interval = (stop_time - start_time) / float(number_of_intervals)
    return LoweredExternalRuntimeSpec(
        start_time=start_time,
        stop_time=stop_time,
        number_of_intervals=number_of_intervals,
        output_interval=output_interval,
        time_unit=runtime.time_unit,
        tolerance=_optional_float(runtime.tolerance, "EXTERNAL_RUNTIME tolerance"),
        solver=runtime.solver,
        result_file=runtime.result_file,
        result_format=runtime.result_format,
        variable_filter=runtime.variable_filter,
        working_directory=runtime.working_directory,
        timeout_seconds=_optional_float(runtime.timeout_seconds, "EXTERNAL_RUNTIME timeout_seconds"),
        cleanup_policy=runtime.cleanup_policy,
        query_variable_metadata=runtime.query_variable_metadata,
        parameter_overrides=dict(runtime.parameter_overrides),
        start_value_overrides=dict(runtime.start_value_overrides),
        backend_options=dict(runtime.backend_options),
        metadata=dict(runtime.metadata),
    )


def _lower_variable(variable: ExternalVariableDecl) -> LoweredExternalVariableSpec:
    return LoweredExternalVariableSpec(
        name=variable.name,
        source=variable.source,
        alias=variable.alias,
        role=variable.role,
        required=variable.required,
        unit=variable.unit,
        unit_source=variable.unit_source or ("request" if variable.unit is not None else "unknown"),
        description=variable.description,
        metadata=dict(variable.metadata),
    )


def _lower_dose_source(source: ExternalDoseSourceDecl) -> LoweredExternalDoseSourceSpec:
    return LoweredExternalDoseSourceSpec(
        name=source.name,
        source=source.source,
        table=source.table,
        file=source.file,
        id_column=source.id_column,
        time_column=source.time_column,
        amount_column=source.amount_column,
        cmt_column=source.cmt_column,
        unit=source.unit,
        metadata=dict(source.metadata),
    )


def _lower_pk_export(export: ExternalPKExportDecl) -> LoweredExternalPKExportSpec:
    if not export.observation_variable:
        raise ExperimentSpecExternalExecutionError(
            f"External export {export.name!r} requires observation_variable."
        )
    return LoweredExternalPKExportSpec(
        name=export.name,
        kind=export.kind,
        observation_variable=export.observation_variable,
        dose_source=export.dose_source,
        concentration_column=export.concentration_column,
        dv_column=export.dv_column,
        cmt=_optional_int(export.cmt, f"EXTERNAL_EXPORTS {export.name!r} cmt"),
        require_cmt=export.require_cmt,
        metadata=dict(export.metadata),
    )


def _lower_input_trajectory(
    trajectory: ExternalInputTrajectoryDecl,
    external: ExternalExperimentDecl,
) -> LoweredExternalInputTrajectorySpec:
    binding = _input_trajectory_binding_metadata(trajectory, external)
    return LoweredExternalInputTrajectorySpec(
        target=trajectory.target,
        expression_source=trajectory.expression.source,
        referenced_names=tuple(trajectory.expression.referenced_names),
        kind=trajectory.kind,
        sample=trajectory.sample,
        interpolation=trajectory.interpolation,
        extrapolation=trajectory.extrapolation,
        wrapper_spec_id=trajectory.wrapper_spec_id,
        source_unit=trajectory.source_unit,
        metadata=dict(trajectory.metadata),
        binding=binding,
        provenance={
            "source": "external_experimentspec_input_trajectory",
            "feature": "external_expression_inputs",
            "lowering_phase": "External Layer vNext Phase X4",
            "execution_policy": "table_first_wrapper_required",
            "lowered_only": True,
            "expression_evaluated": False,
            "table_materialized": False,
            "direct_om_parameter_overrides_prepared": False,
        },
    )


def _input_trajectory_binding_metadata(
    trajectory: ExternalInputTrajectoryDecl,
    external: ExternalExperimentDecl,
) -> dict[str, Any]:
    binding: dict[str, Any] = {
        "binding_policy": "table_first_wrapper_required",
        "declared_backend": external.model.backend.value,
        "declared_modelica_class": external.model.model_class,
        "wrapper_required": True,
        "table_artifact_required": True,
        "table_materialized": False,
        "runtime_binding_prepared": False,
        "parameter_overrides_prepared": False,
    }
    if trajectory.wrapper_spec_id is None:
        return binding
    binding["wrapper_spec_id"] = trajectory.wrapper_spec_id
    try:
        from core.models_mo.om_wrapper_registry import default_om_wrapper_registry

        wrapper_spec = default_om_wrapper_registry().require(trajectory.wrapper_spec_id)
    except Exception as exc:  # pragma: no cover - validation normally catches this
        binding["wrapper_spec_lookup"] = "failed"
        binding["wrapper_spec_diagnostic"] = str(exc)
        return binding

    wrapper_metadata = wrapper_spec.to_metadata()
    binding.update(
        {
            "wrapper_spec_lookup": "resolved",
            "binding_kind": wrapper_metadata["binding_kind"],
            "wrapper_original_modelica_class": wrapper_metadata[
                "original_modelica_class"
            ],
            "simulated_modelica_class": wrapper_metadata["simulated_modelica_class"],
            "wrapper_class": wrapper_metadata["wrapper_class"],
            "wrapper_source_path": wrapper_metadata["wrapper_source_path"],
            "target_input": wrapper_metadata["target_input"],
            "table_source_type": wrapper_metadata["table_source_type"],
            "file_parameter_name": wrapper_metadata["file_parameter_name"],
            "table_name_parameter_name": wrapper_metadata[
                "table_name_parameter_name"
            ],
            "table_name": wrapper_metadata["table_name"],
            "columns": tuple(wrapper_metadata["columns"]),
            "interpolation": wrapper_metadata["interpolation"],
            "extrapolation": wrapper_metadata["extrapolation"],
            "generated_wrapper": wrapper_metadata["generated_wrapper"],
            "runtime_ready_wrapper_spec": wrapper_metadata["runtime_ready"],
            "uses_wrapper_class": wrapper_metadata["uses_wrapper_class"],
            "simulates_original_class": wrapper_metadata["simulates_original_class"],
        }
    )
    return binding


def _run_single_external(
    lowered: LoweredExternalExperiment,
    *,
    fmu_runner: FMURunner | None,
    om_runner: OMRunner | None,
) -> ExternalSimulationOutcome:
    # An injected runner receives the declarations as written and owns their
    # resolution (the real-runtime driver resolves them against the project).
    # The default runners are given paths already resolved against the
    # project that owns the specification, never the process cwd.
    if lowered.model.backend is ExternalBackendKind.FMU:
        return _run_fmu(lowered, runner=fmu_runner or _project_fmu_runner(lowered))
    if lowered.model.backend is ExternalBackendKind.OPENMODELICA:
        return _run_om(lowered, runner=om_runner or _project_om_runner(lowered))
    raise ExperimentSpecExternalExecutionError(
        f"Unsupported external backend {lowered.model.backend!r}."
    )


def _project_fmu_runner(lowered: LoweredExternalExperiment) -> FMURunner:
    context = project_context_for_spec(lowered.spec)

    def _runner(fmu_path: str | Path, **kwargs: Any) -> ExternalSimulationOutcome:
        return run_fmu_external(
            resolve_declared_path(fmu_path, context=context, what="fmu_path"), **kwargs
        )

    return _runner


def _project_om_runner(
    lowered: LoweredExternalExperiment,
    *,
    registered_wrapper: str | Path | None = None,
) -> OMRunner:
    """Default OM runner; ``registered_wrapper`` comes only from an input-trajectory binding."""

    context = project_context_for_spec(lowered.spec)

    def _runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        working_directory = request.working_directory
        if working_directory is not None:
            working_directory = resolve_declared_path(
                working_directory, context=context, what="working_directory"
            )
        package = _om_package(
            request.cybsim_package, context=context, registered_wrapper=registered_wrapper
        )
        provenance = dict(request.provenance)
        if lowered.input_trajectories:
            provenance["cybsim_package"] = str(package)
        return run_om_external(
            replace_om_request(
                request,
                cybsim_package=package,
                working_directory=working_directory,
                provenance=provenance,
            )
        )

    return _runner


def _om_package(
    package: str | Path | None,
    *,
    context: Any,
    registered_wrapper: str | Path | None,
) -> Path:
    """The Modelica package a default OM run loads.

    A registered wrapper path is eligible only when no package was declared.
    An explicit ``package_path`` resolves in the owning project, including
    when it has the same spelling as a registered source path.
    """

    if registered_wrapper is not None:
        if config_paths.installation_root() is not None:
            raise ExperimentSpecExternalExecutionError(
                f"Registered Modelica wrapper is unavailable in this distribution: {registered_wrapper}. "
                "Declare the project's wrapper using EXTERNAL_MODEL package_path."
            )
        root = config_paths.distribution_root().resolve()
        shipped = (root / Path(registered_wrapper)).resolve()
        if not shipped.is_relative_to(root):
            raise ExperimentSpecExternalExecutionError(
                f"Registered wrapper {registered_wrapper!s} resolves outside the distribution."
            )
        return shipped
    return cybsim_package_for_project(package, context=context)


def _run_om_with_materialized_input_trajectories(
    lowered: LoweredExternalExperiment,
    *,
    runner: OMRunner | None,
    output_dir: str | Path | None,
) -> tuple[ExternalSimulationOutcome, dict[str, Any]]:
    if lowered.model.backend is not ExternalBackendKind.OPENMODELICA:
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory execution is currently supported only "
            "for Direct OM/OpenModelica external specs."
        )
    output_root = _external_input_output_root(lowered, output_dir=output_dir)
    table_dir = output_root / "tables"
    runtime_dir = output_root / "runtime"

    from .external_input_trajectories import (
        bind_materialized_external_input_trajectory_tables_to_om_case,
        materialize_external_input_trajectory_tables,
    )

    materialized = materialize_external_input_trajectory_tables(
        lowered,
        directory=table_dir,
        case_id=lowered.spec.name,
    )
    bound = bind_materialized_external_input_trajectory_tables_to_om_case(
        lowered,
        materialized,
        case_id=lowered.spec.name,
        working_directory=runtime_dir,
    )
    outcome = run_om_external_case_spec(
        bound.case,
        runner=runner or _project_om_runner(
            lowered,
            registered_wrapper=(
                bound.provenance.get("wrapper_source_path")
                if lowered.model.package_path is None else None
            ),
        ),
    )
    provenance = {
        "external_input_trajectory_integration_phase": "External Layer vNext Phase W6",
        "external_input_trajectory_materialization_phase": "External Layer vNext Phase X5",
        "external_input_trajectory_binding_phase": "External Layer vNext Phase X6",
        "external_input_trajectory_execution_policy": "table_first_explicit_wrapper",
        "external_input_trajectory_output_root": str(output_root),
        "external_input_trajectory_table_directory": str(table_dir),
        "external_input_trajectory_runtime_directory": str(runtime_dir),
        "external_input_trajectory_count": len(materialized),
        "external_input_trajectory_tables": [
            item.table_file.to_metadata() for item in materialized
        ],
        "external_input_trajectory_bound_case": bound.case.case_id,
        "external_input_trajectory_parameter_overrides": dict(
            bound.parameter_overrides
        ),
        "external_input_trajectory_runtime_binding_prepared": True,
        "external_input_trajectory_runtime_invoked": True,
        "generated_modelica_source": False,
        "generated_wrapper_auto_binding": False,
    }
    return outcome, provenance


def _external_input_output_root(
    lowered: LoweredExternalExperiment,
    *,
    output_dir: str | Path | None,
) -> Path:
    if output_dir is not None:
        return Path(output_dir).expanduser().resolve()
    if lowered.runtime.working_directory is not None:
        # A declared working directory means the same folder on every route:
        # relative to the project that owns the specification.
        return (
            resolve_declared_path(
                lowered.runtime.working_directory,
                context=project_context_for_spec(lowered.spec),
                what="EXTERNAL_RUNTIME working_directory",
            )
            / "external_input_trajectories"
        )
    raise ExperimentSpecExternalExecutionError(
        "External input trajectory execution requires external_input_output_dir "
        "or EXTERNAL_RUNTIME working_directory so Phase X5 table artifacts have "
        "explicit caller/runtime ownership."
    )


def _run_fmu(lowered: LoweredExternalExperiment, *, runner: FMURunner) -> ExternalSimulationOutcome:
    if not lowered.model.fmu_path:
        raise ExperimentSpecExternalExecutionError("FMU external execution requires fmu_path.")
    runtime = lowered.runtime
    backend_options = _backend_options(runtime)
    return runner(
        lowered.model.fmu_path,
        start_time=runtime.start_time,
        stop_time=runtime.stop_time,
        output_interval=runtime.output_interval,
        requested_outputs=tuple(variable.as_external_variable_ref() for variable in lowered.variables),
        parameter_overrides=dict(runtime.parameter_overrides),
        start_value_overrides=dict(runtime.start_value_overrides),
        backend_options=backend_options,
        label=lowered.model.model_id or Path(lowered.model.fmu_path).stem,
        provenance=_runtime_provenance(lowered),
    )


def _run_om(lowered: LoweredExternalExperiment, *, runner: OMRunner) -> ExternalSimulationOutcome:
    if not lowered.model.model_class:
        raise ExperimentSpecExternalExecutionError("Direct OM external execution requires model_class.")
    runtime = lowered.runtime
    request = OMSimulationRequest(
        model_class=lowered.model.model_class,
        variables=tuple(variable.as_om_variable_request() for variable in lowered.variables),
        start_time=runtime.start_time,
        stop_time=runtime.stop_time,
        number_of_intervals=runtime.number_of_intervals,
        output_interval=None if runtime.number_of_intervals is not None else runtime.output_interval,
        time_unit=runtime.time_unit,
        parameter_overrides=dict(runtime.parameter_overrides),
        start_value_overrides=dict(runtime.start_value_overrides),
        simulation_options=_om_simulation_options(runtime),
        working_directory=runtime.working_directory,
        result_prefix=runtime.result_file,
        cybsim_package=lowered.model.package_path,
        query_variable_metadata=runtime.query_variable_metadata,
        metadata={
            **dict(runtime.metadata),
            "ID": lowered.spec.name,
        },
        provenance=_runtime_provenance(lowered),
        label=lowered.model.model_id or lowered.model.model_class,
    )
    return runner(request)


def _runtime_provenance(lowered: LoweredExternalExperiment) -> dict[str, Any]:
    return {
        **dict(lowered.provenance),
        "case_metadata": {
            "ID": lowered.spec.name,
            "case_id": lowered.spec.name,
            "experimentspec": lowered.spec.name,
            "backend": lowered.model.backend.value,
            "model": lowered.model.model_id or lowered.model.model_class or lowered.model.fmu_path,
        },
    }


def _backend_options(runtime: LoweredExternalRuntimeSpec) -> dict[str, Any]:
    options = dict(runtime.backend_options)
    if runtime.solver is not None:
        options.setdefault("solver", runtime.solver)
    if runtime.tolerance is not None:
        options.setdefault("tolerance", runtime.tolerance)
    if runtime.timeout_seconds is not None:
        options.setdefault("timeout_seconds", runtime.timeout_seconds)
    if runtime.result_format is not None:
        options.setdefault("result_format", runtime.result_format)
    if runtime.cleanup_policy is not None:
        options.setdefault("cleanup_policy", runtime.cleanup_policy)
    return options


def _om_simulation_options(runtime: LoweredExternalRuntimeSpec) -> dict[str, Any]:
    options = _backend_options(runtime)
    if runtime.variable_filter is not None:
        options.setdefault("variableFilter", runtime.variable_filter)
    return options


def _build_default_dataset_artifact(
    lowered: LoweredExternalExperiment,
    outcome: ExternalSimulationOutcome,
) -> ExternalBridgedDatasetArtifact:
    bridge_spec = ExternalDatasetBridgeSpec(
        variables=tuple(
            ExternalVariableBridgeSpec(
                external_name=variable.source,
                target_name=variable.output_name,
                role=variable.role,
                source_unit=variable.unit,
                label=variable.output_name,
                description=variable.description,
                required=variable.required,
                metadata={
                    "declared_name": variable.name,
                    "unit_source": variable.unit_source,
                },
            )
            for variable in lowered.variables
        ),
        identity=ExternalIdentityBridgeSpec(id_from_metadata="ID", allow_case_idx_fallback=True),
        metadata_columns=("case_id", "experimentspec", "backend", "model"),
        provenance={
            "source": "external_experimentspec_default_bridge",
            "experimentspec_name": lowered.spec.name,
        },
    )
    return external_outcomes_to_bridged_dataset_artifact((outcome,), bridge_spec)


def _build_export_artifacts(
    lowered: LoweredExternalExperiment,
    dataset_artifact: ExternalBridgedDatasetArtifact | None,
    *,
    dose_tables: Mapping[str, pd.DataFrame] | None,
) -> dict[str, ExternalPKNCAExportArtifact | ExternalNONMEMExportArtifact]:
    if dataset_artifact is None:
        raise ExperimentSpecExternalExecutionError(
            "External PK exports require a bridged external long table."
        )
    _require_unique_lowered_names(
        tuple(export.name for export in lowered.exports),
        kind="external export artifact",
    )
    _require_unique_lowered_names(
        tuple(source.name for source in lowered.dose_sources),
        kind="external dose source",
    )
    dose_source_by_name = {source.name: source for source in lowered.dose_sources}
    artifacts: dict[str, ExternalPKNCAExportArtifact | ExternalNONMEMExportArtifact] = {}
    for export in lowered.exports:
        dose_source = dose_source_by_name.get(export.dose_source or "")
        dose_table = _resolve_dose_table(export, dose_source, dose_tables)
        if export.kind == "pknca":
            artifacts[export.name] = build_external_pknca_tables(
                dataset_artifact.long_dataframe,
                _pknca_export_spec(export, dose_source),
                dose_table=dose_table,
            )
        elif export.kind == "nonmem":
            artifacts[export.name] = build_external_nonmem_dataset(
                dataset_artifact.long_dataframe,
                _nonmem_export_spec(export, dose_source),
                dose_table=dose_table,
            )
        else:
            raise ExperimentSpecExternalExecutionError(
                f"Unsupported external PK export kind {export.kind!r}."
            )
    return artifacts


def _resolve_dose_table(
    export: LoweredExternalPKExportSpec,
    dose_source: LoweredExternalDoseSourceSpec | None,
    dose_tables: Mapping[str, pd.DataFrame] | None,
) -> pd.DataFrame | None:
    if export.dose_source is None:
        raise ExperimentSpecExternalExecutionError(
            f"External export {export.name!r} requires an explicit dose_source for execution."
        )
    if dose_source is None:
        raise ExperimentSpecExternalExecutionError(
            f"External export {export.name!r} references unknown dose_source {export.dose_source!r}."
        )
    tables = dose_tables or {}
    candidates = tuple(
        dict.fromkeys(
            value
            for value in (dose_source.name, dose_source.table)
            if value is not None and value != ""
        )
    )
    matches = tuple(
        (key, tables[key])
        for key in candidates
        if key in tables
    )
    if matches:
        first_key, first_table = matches[0]
        for key, table in matches[1:]:
            if table is first_table:
                continue
            if isinstance(first_table, pd.DataFrame) and isinstance(table, pd.DataFrame) and first_table.equals(table):
                continue
            raise ExperimentSpecExternalExecutionError(
                f"External export {export.name!r} has ambiguous dose table keys "
                f"{first_key!r} and {key!r}; provide one key or identical table data."
            )
        return first_table
    raise ExperimentSpecExternalExecutionError(
        f"External export {export.name!r} requires dose table {dose_source.table or dose_source.name!r}."
    )


def _require_unique_lowered_names(names: Sequence[str], *, kind: str) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for name in names:
        if name in seen:
            duplicates.add(name)
        seen.add(name)
    if duplicates:
        raise ExperimentSpecExternalExecutionError(
            f"Duplicate {kind} name(s): " + ", ".join(sorted(duplicates))
        )

def _pknca_export_spec(
    export: LoweredExternalPKExportSpec,
    dose_source: LoweredExternalDoseSourceSpec | None,
) -> ExternalPKNCAExportSpec:
    return ExternalPKNCAExportSpec(
        observation=ExternalObservationMapping(
            source_variable=export.observation_variable,
            output_column=export.concentration_column,
            cmt=export.cmt,
            metadata=dict(export.metadata),
        ),
        dose=_dose_table_spec(dose_source),
        concentration_column=export.concentration_column,
        metadata_columns=("case_id",),
        provenance={"experimentspec_export": export.name},
    )


def _nonmem_export_spec(
    export: LoweredExternalPKExportSpec,
    dose_source: LoweredExternalDoseSourceSpec | None,
) -> ExternalNONMEMExportSpec:
    return ExternalNONMEMExportSpec(
        observations=(
            ExternalObservationMapping(
                source_variable=export.observation_variable,
                output_column=export.dv_column,
                cmt=export.cmt,
                metadata={
                    **dict(export.metadata),
                    "nonmem_output_column_explicit": True,
                },
            ),
        ),
        dose=_dose_table_spec(dose_source),
        require_cmt=export.require_cmt,
        metadata_columns=("case_id",),
        provenance={"experimentspec_export": export.name},
    )


def _dose_table_spec(dose_source: LoweredExternalDoseSourceSpec | None) -> ExternalDoseTableSpec:
    if dose_source is None:
        return ExternalDoseTableSpec()
    return ExternalDoseTableSpec(
        id_column=dose_source.id_column,
        time_column=dose_source.time_column,
        dose_column=dose_source.amount_column,
        amount_column=dose_source.amount_column,
        cmt_column=dose_source.cmt_column,
        fixed_cmt=None if dose_source.cmt_column is not None else None,
        dose_unit_column=None,
        amount_unit_column=None,
        metadata_columns=("case_id",),
    )


def _required_float(value: Any, label: str) -> float:
    if value is None:
        raise ExperimentSpecExternalExecutionError(f"{label} is required for external execution.")
    parsed = _optional_float(value, label)
    if parsed is None:
        raise ExperimentSpecExternalExecutionError(f"{label} is required for external execution.")
    return parsed


def _optional_float(value: Any, label: str) -> float | None:
    if value is None:
        return None
    parsed = try_parse_leading_float(value)
    if parsed is None:
        raise ExperimentSpecExternalExecutionError(
            f"{label} must have a numeric magnitude."
        )
    return parsed


def _optional_int(value: Any, label: str) -> int | None:
    if value is None:
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ExperimentSpecExternalExecutionError(f"{label} must be an integer.") from exc
    return parsed


def _external_role(role: str) -> str:
    normalized = role.lower()
    if normalized == "observable":
        return "output"
    if normalized in {"time", "state", "output", "input", "parameter", "local", "unknown"}:
        return normalized
    return "unknown"


def _om_role(role: str) -> str:
    return _external_role(role)


__all__ = [
    "ExperimentSpecExternalExecutionError",
    "ExternalExperimentDiagnostic",
    "ExternalExperimentRunResult",
    "LoweredExternalDoseSourceSpec",
    "LoweredExternalExperiment",
    "LoweredExternalInputTrajectorySpec",
    "LoweredExternalModelSpec",
    "LoweredExternalPKExportSpec",
    "LoweredExternalRuntimeSpec",
    "LoweredExternalVariableSpec",
    "lower_external_experiment_spec",
    "prepare_external_experiment",
    "run_external_experiment_spec",
    "run_external_experiment_spec_file",
]

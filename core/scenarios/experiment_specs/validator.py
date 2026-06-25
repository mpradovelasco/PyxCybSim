"""Static validation for immutable ``.experimentspec`` declarations."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .diagnostics import (
    DiagnosticSeverity,
    ExperimentSpecDiagnostic,
    ExperimentSpecValidationError,
    SourceLocation,
    SourceSpan,
)
from .expressions import (
    BinaryExpr,
    CallExpr,
    ExperimentSpecExpressionError,
    ExprNode,
    NumberExpr,
    QuantityExpr,
    SymbolExpr,
    UnaryExpr,
    iter_symbols,
    parse_expr,
)
from .ir import (
    CovariateDecl,
    DatasetSourceKind,
    DatasetVariableDecl,
    DistributionDecl,
    DistributionKind,
    DoseAssignmentKind,
    DoseEventDecl,
    DoseEventKind,
    DynamicInputKind,
    DynamicStateJumpDecl,
    ExecutionMode,
    ExperimentEngine,
    ExperimentSpec,
    ExpressionDecl,
    ExternalBackendKind,
    ExternalExperimentDecl,
    IOVDistributionKind,
    IOVTransformKind,
    MetricKind,
    MetricSourceKind,
    ModelKind,
    OutputSourceKind,
    PopulationCovariateDecl,
    ResidualErrorKind,
    SummarySourceKind,
    SummaryStatisticKind,
    TimeGridKind,
)

_SYNTHETIC_ROOT_NAME = "__experiment_root__"

_DOTTED_MODULE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*\Z")
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_LEADING_FLOAT = re.compile(r"^[\s]*([+-]?(?:(?:\d+(?:\.\d*)?)|(?:\.\d+))(?:[eE][+-]?\d+)?)")
_FORBIDDEN_INPUT = re.compile(
    r"\bu\s*\(|\bufun\b|\bufunctionevent\b|\blambda\b|\bcallable\b|\bfunction\b|"
    r"\beval\s*\(|\bexec\s*\(|\bimport\b",
    re.I,
)
_EXPRESSION_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_EXPRESSION_CALL = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*\(")
_EXPRESSION_CHARS = re.compile(r"[A-Za-z0-9_+\-*/^().,\s]*\Z")
_ALLOWED_EXPRESSION_FUNCTIONS = {"exp", "log", "sqrt", "min", "max", "clip"}
_SUPPORTED_MISSING_STATE_POLICIES = {"error", "zero"}
_SUPPORTED_BOLUS_MODES = {"state_jump", "short_infusion"}
_SUPPORTED_GROUP_BY = {"regimen"}
_SUPPORTED_COMPILE_INPUTS_FROM = {"dose_events"}
_SUPPORTED_DATASET_KINDS = {
    "long",
    "dose_events",
    "dynamic_events",
    "nonmem_events",
    "pknca_tables",
}
_SUPPORTED_SUMMARY_STATISTICS = {item.value for item in SummaryStatisticKind}
_SUPPORTED_SUMMARY_VALUE_COLUMNS = {"VALUE", "OBS_VALUE"}
_SCALAR_METADATA_TYPES = (str, int, float, bool)
_SUPPORTED_VERSIONS = {"1.0", "1.1", "1.2"}
_INTERNAL_VERSIONS = {"1.0"}
_EXTERNAL_VERSIONS = {"1.1", "1.2"}
_EXTERNAL_VARIABLE_ROLES = {"observable", "state", "parameter", "input", "diagnostic"}
_EXTERNAL_UNIT_SOURCES = {
    "request",
    "openmodelica_metadata",
    "result_file_metadata",
    "modelica_si_fallback",
    "unknown",
}
_EXTERNAL_EXPORT_KINDS = {"pknca", "nonmem"}
_EXTERNAL_DOSE_SOURCE_KINDS = {"table", "file", "inline"}
_EXTERNAL_INPUT_TRAJECTORY_KINDS = {"expression"}
_EXTERNAL_INPUT_SAMPLE_POLICIES = {"simulation_grid"}
_EXTERNAL_INPUT_INTERPOLATIONS = {"piecewise_constant"}
_EXTERNAL_INPUT_EXTRAPOLATIONS = {"hold"}
_EXTERNAL_INPUT_ALLOWED_FUNCTIONS = {
    "exp",
    "log",
    "sqrt",
    "min",
    "max",
    "clip",
    "sin",
    "cos",
    "tan",
}
_EXTERNAL_INPUT_TRIG_FUNCTIONS = {"sin", "cos", "tan"}
_EXTERNAL_INPUT_DIMENSIONLESS_FUNCTIONS = {"exp", "log", "sqrt", "sin", "cos", "tan"}
_ABSOLUTE_DOSE_VERSIONS = {"1.0"}
_POPULATION_VERSIONS = {"1.0"}
_METRICS_VERSIONS = {"1.0"}
_FULL_CONTRACT_VERSIONS = {"1.0"}
_DATASET_METRIC_KINDS = {
    MetricKind.AUC.value,
    MetricKind.AUMC.value,
    MetricKind.CMAX.value,
    MetricKind.TMAX.value,
    MetricKind.CLAST.value,
}
_MATRIX_METRIC_KINDS = {
    MetricKind.VSS_MATRIX.value,
    MetricKind.VZ_TERMINAL_MATRIX.value,
    MetricKind.CL_MATRIX.value,
    MetricKind.CLZ_MATRIX.value,
    MetricKind.MRT_MATRIX.value,
}
_MOMENT_METRIC_KINDS = {
    MetricKind.CL_MOMENTS.value,
    MetricKind.VSS_MOMENTS.value,
    MetricKind.MRT_MOMENTS.value,
    MetricKind.VCLZ_MOMENTS.value,
}
_DYNAMIC_EXPLICIT_DOSE_MOMENT_METRICS = {
    MetricKind.CL_MOMENTS.value,
    MetricKind.VSS_MOMENTS.value,
    MetricKind.MRT_MOMENTS.value,
}
_DYNAMIC_EXPLICIT_VCLZ_METRICS = {MetricKind.VCLZ_MOMENTS.value}
_DYNAMIC_MOMENT_FORBIDDEN_OPTIONS = {
    "CLz_source",
    "F",
    "F_route",
    "Vss_ref_source",
    "apparent_dose",
    "bioavailable_dose",
    "bioavailability",
    "depot_effective_dose",
    "dose_artifact",
    "dose_interpretation",
    "dose_source",
    "ev_dataset",
    "ev_profile",
    "ev_variable",
    "fallback_to_vss",
    "half_life",
    "iv_dataset",
    "iv_profile",
    "iv_variable",
    "lambda_z",
    "route",
    "systemic_dose",
    "tail",
    "terminal",
    "terminal_slope",
    "vss_anchor_mode",
}
_DYNAMIC_VCLZ_FORBIDDEN_OPTIONS = {
    "CLz_source",
    "F",
    "F_route",
    "Vss_ref_source",
    "apparent_dose",
    "bioavailable_dose",
    "bioavailability",
    "cmt",
    "dose_artifact",
    "dose_interpretation",
    "dose_source",
    "ev_dataset",
    "ev_profile",
    "ev_variable",
    "half_life",
    "iv_dataset",
    "iv_profile",
    "iv_variable",
    "lambda_z",
    "pknca_lambda_z",
    "route",
    "systemic_dose",
    "tail",
    "terminal",
    "terminal_lambda",
    "terminal_slope",
}


@dataclass(frozen=True)
class ValidationReport:
    """Immutable collection of static experiment-specification diagnostics."""

    issues: tuple[ExperimentSpecDiagnostic, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "issues", tuple(self.issues))

    @property
    def errors(self) -> tuple[ExperimentSpecDiagnostic, ...]:
        return tuple(issue for issue in self.issues if issue.severity is DiagnosticSeverity.ERROR)

    @property
    def warnings(self) -> tuple[ExperimentSpecDiagnostic, ...]:
        return tuple(issue for issue in self.issues if issue.severity is DiagnosticSeverity.WARNING)

    @property
    def infos(self) -> tuple[ExperimentSpecDiagnostic, ...]:
        return tuple(issue for issue in self.issues if issue.severity is DiagnosticSeverity.INFO)

    @property
    def ok(self) -> bool:
        return not self.errors


class _Issues:
    def __init__(self, source_name: str | None) -> None:
        self.source_name = source_name
        self.items: list[ExperimentSpecDiagnostic] = []

    def error(self, message: str, *, section: str, hint: str | None = None) -> None:
        self.items.append(
            ExperimentSpecDiagnostic(
                severity=DiagnosticSeverity.ERROR,
                message=message,
                span=SourceSpan(SourceLocation(line=1, column=1, source_name=self.source_name)),
                section=section,
                hint=hint,
            )
        )


def validate_experiment_spec(spec: ExperimentSpec) -> ValidationReport:
    """Validate source-level consistency without importing a model."""

    if not isinstance(spec, ExperimentSpec):
        issues = _Issues(None)
        issues.error("Expected an ExperimentSpec instance.", section="EXPERIMENT")
        return ValidationReport(tuple(issues.items))

    issues = _Issues(spec.source_name)
    _validate_top_level(spec, issues)
    if spec.external is not None:
        _validate_external_experiment(spec, issues)
        _validate_metadata(spec.meta, "Experiment metadata", issues, section="META")
        return ValidationReport(tuple(issues.items))
    _validate_model(spec, issues)
    _validate_units(spec, issues)
    _validate_time(spec, issues)
    _validate_initial(spec, issues)
    _validate_input_options(spec, issues)
    _validate_dynamic_input(spec, issues)
    _validate_dynamic_state_jumps(spec, issues)
    regimen_names = _validate_regimens(spec, issues)
    _validate_dynamic_regimen_coexistence(spec, issues)
    _validate_study(spec, regimen_names, issues)
    _validate_execution(spec, issues)
    output_names = _validate_outputs(spec, issues)
    dataset_kinds, dataset_variables = _validate_datasets(spec, output_names, issues)
    _validate_metrics(spec, dataset_kinds, dataset_variables, issues)
    _validate_summaries(spec, issues)
    _validate_residual_errors(spec, dataset_kinds, dataset_variables, issues)
    _validate_iov(spec, issues)
    _validate_metrics_only_mode(spec, issues)
    _validate_population(spec, issues)
    _validate_metadata(spec.meta, "Experiment metadata", issues, section="META")
    return ValidationReport(tuple(issues.items))


def raise_for_invalid_experiment_spec(spec: ExperimentSpec) -> None:
    """Raise when static validation reports one or more errors."""

    report = validate_experiment_spec(spec)
    if report.ok:
        return
    message = f"Experiment specification has {len(report.errors)} static validation error(s)."
    raise ExperimentSpecValidationError(message, diagnostics=report.errors)


def try_parse_leading_float(value: object) -> float | None:
    """Return a finite leading numeric magnitude when it is safe to inspect."""

    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        numeric = float(value)
        return numeric if math.isfinite(numeric) else None
    if not isinstance(value, str):
        return None
    match = _LEADING_FLOAT.match(value)
    if match is None:
        return None
    numeric = float(match.group(1))
    return numeric if math.isfinite(numeric) else None


def is_positive_source_quantity(value: object) -> bool | None:
    """Return whether a safely inspectable leading magnitude is positive."""

    numeric = try_parse_leading_float(value)
    return None if numeric is None else numeric > 0


def is_nonnegative_source_quantity(value: object) -> bool | None:
    """Return whether a safely inspectable leading magnitude is non-negative."""

    numeric = try_parse_leading_float(value)
    return None if numeric is None else numeric >= 0


def is_nonnegative_integer_like(value: object) -> bool | None:
    """Return whether a safely inspectable value is an integer greater than or equal to zero."""

    if isinstance(value, bool):
        return False
    numeric = try_parse_leading_float(value)
    return None if numeric is None else numeric >= 0 and numeric.is_integer()


def _validate_top_level(spec: ExperimentSpec, issues: _Issues) -> None:
    _require_nonempty(spec.name, "Experiment name must be non-empty.", issues, "EXPERIMENT")
    if spec.version not in _SUPPORTED_VERSIONS:
        issues.error(
            f"Experiment version {spec.version!r} is not supported; expected 1.0, 1.1, or 1.2.",
            section="VERSION",
        )
    if spec.external is None and spec.version not in _INTERNAL_VERSIONS:
        issues.error(
            f"VERSION: {spec.version} is reserved for explicit external .experimentspec declarations.",
            section="VERSION",
        )
    if spec.external is not None and spec.version not in _EXTERNAL_VERSIONS:
        issues.error("External declarations require VERSION: 1.1 or VERSION: 1.2.", section="VERSION")


def _validate_model(spec: ExperimentSpec, issues: _Issues) -> None:
    if spec.model is None:
        issues.error("MODEL is required for internal .experimentspec declarations.", section="MODEL")
        return
    module = spec.model.module
    factory = spec.model.factory
    if _require_nonempty(
        module, "Model module must be non-empty.", issues, "MODEL"
    ) and not _DOTTED_MODULE.fullmatch(module):
        issues.error(
            f"Model module {module!r} is not a valid dotted Python module path.",
            section="MODEL",
        )
    if _require_nonempty(
        factory, "Model factory must be non-empty.", issues, "MODEL"
    ) and not _IDENTIFIER.fullmatch(factory):
        issues.error(f"Model factory {factory!r} is not a valid identifier.", section="MODEL")
    if spec.model.variant is not None:
        _require_nonempty(
            spec.model.variant, "Model variant must be non-empty when declared.", issues, "MODEL"
        )
    if spec.model.kind is not None:
        kind = _enum_value(spec.model.kind)
        if kind not in {item.value for item in ModelKind}:
            issues.error(
                f"Unsupported MODEL kind {kind!r}; expected linear, nonlinear, or hybrid.",
                section="MODEL",
            )
        if spec.version not in _FULL_CONTRACT_VERSIONS:
            issues.error(
                "MODEL kind declarations are part of the .experimentspec VERSION: 1.0 contract.",
                section="MODEL",
            )


def _validate_units(spec: ExperimentSpec, issues: _Issues) -> None:
    if spec.units is None:
        issues.error("UNITS is required for internal .experimentspec declarations.", section="UNITS")
        return
    for label, value in (
        ("Time", spec.units.time),
        ("Amount", spec.units.amount),
        ("Input", spec.units.input),
    ):
        _require_nonempty(value, f"{label} unit must be non-empty.", issues, "UNITS")
    for label, value in (
        ("Volume", spec.units.volume),
        ("Concentration", spec.units.concentration),
    ):
        if value is not None:
            _require_nonempty(
                value, f"{label} unit must be non-empty when declared.", issues, "UNITS"
            )


def _validate_external_experiment(spec: ExperimentSpec, issues: _Issues) -> None:
    external = spec.external
    if external is None:
        issues.error("External declaration is missing.", section="EXTERNAL")
        return
    _validate_external_model(external, issues)
    _validate_external_runtime(external, issues)
    _validate_external_variables(external, issues)
    _validate_external_dose_sources(external, issues)
    _validate_external_exports(external, issues)
    _validate_external_input_trajectories(external, issues)
    _validate_metadata(external.metadata, "External metadata", issues, section="EXTERNAL")


def _validate_external_model(external: ExternalExperimentDecl, issues: _Issues) -> None:
    model = external.model
    backend = _enum_value(model.backend)
    if backend not in {item.value for item in ExternalBackendKind}:
        issues.error(
            f"Unsupported external backend {backend!r}; expected fmu or openmodelica.",
            section="EXTERNAL_MODEL",
        )
    if model.model_id is not None:
        _require_nonempty(
            model.model_id,
            "External model_id must be non-empty when declared.",
            issues,
            "EXTERNAL_MODEL",
        )
    if model.model_knowledge_id is not None:
        _require_nonempty(
            model.model_knowledge_id,
            "External model_knowledge_id must be non-empty when declared.",
            issues,
            "EXTERNAL_MODEL",
        )
    if model.backend is ExternalBackendKind.FMU:
        if _require_nonempty(
            model.fmu_path,
            "FMU external model requires fmu_path.",
            issues,
            "EXTERNAL_MODEL",
        ) and str(model.fmu_path).strip().lower().endswith(".fmu") is False:
            issues.error("FMU fmu_path should reference a .fmu file.", section="EXTERNAL_MODEL")
        if model.model_class is not None:
            issues.error(
                "FMU external model must not declare model_class.",
                section="EXTERNAL_MODEL",
            )
    if model.backend is ExternalBackendKind.OPENMODELICA:
        _require_nonempty(
            model.model_class,
            "Direct OM external model requires model_class.",
            issues,
            "EXTERNAL_MODEL",
        )
        if model.fmu_path is not None:
            issues.error(
                "Direct OM external model must not declare fmu_path.",
                section="EXTERNAL_MODEL",
            )
    if model.package_path is not None:
        _require_nonempty(
            model.package_path,
            "External package_path must be non-empty when declared.",
            issues,
            "EXTERNAL_MODEL",
        )
    for path in model.library_paths:
        _require_nonempty(
            path, "External library_paths entries must be non-empty.", issues, "EXTERNAL_MODEL"
        )
    _validate_metadata(model.metadata, "External model metadata", issues, section="EXTERNAL_MODEL")


def _validate_external_runtime(external: ExternalExperimentDecl, issues: _Issues) -> None:
    runtime = external.runtime
    if runtime.start_time is not None and _is_empty(runtime.start_time):
        issues.error("EXTERNAL_RUNTIME start_time must be non-empty.", section="EXTERNAL_RUNTIME")
    if runtime.stop_time is not None and _is_empty(runtime.stop_time):
        issues.error("EXTERNAL_RUNTIME stop_time must be non-empty.", section="EXTERNAL_RUNTIME")
    start = try_parse_leading_float(runtime.start_time)
    stop = try_parse_leading_float(runtime.stop_time)
    if start is not None and stop is not None and stop < start:
        issues.error(
            "EXTERNAL_RUNTIME stop_time must be greater than or equal to start_time.",
            section="EXTERNAL_RUNTIME",
        )
    if (
        runtime.number_of_intervals is not None
        and is_nonnegative_integer_like(runtime.number_of_intervals) is False
    ):
        issues.error(
            "EXTERNAL_RUNTIME number_of_intervals must be a non-negative integer.",
            section="EXTERNAL_RUNTIME",
        )
    if runtime.output_interval is not None and is_positive_source_quantity(runtime.output_interval) is False:
        issues.error(
            "EXTERNAL_RUNTIME output_interval must have a positive numeric magnitude.",
            section="EXTERNAL_RUNTIME",
        )
    if runtime.timeout_seconds is not None and is_positive_source_quantity(runtime.timeout_seconds) is False:
        issues.error(
            "EXTERNAL_RUNTIME timeout_seconds must have a positive numeric magnitude.",
            section="EXTERNAL_RUNTIME",
        )
    if runtime.tolerance is not None and is_positive_source_quantity(runtime.tolerance) is False:
        issues.error(
            "EXTERNAL_RUNTIME tolerance must have a positive numeric magnitude.",
            section="EXTERNAL_RUNTIME",
        )
    if not isinstance(runtime.query_variable_metadata, bool):
        issues.error(
            "EXTERNAL_RUNTIME query_variable_metadata must be boolean.",
            section="EXTERNAL_RUNTIME",
        )
    for name in runtime.parameter_overrides:
        _require_nonempty(
            name,
            "External parameter override names must be non-empty.",
            issues,
            "EXTERNAL_RUNTIME",
        )
    for name in runtime.start_value_overrides:
        _require_nonempty(
            name,
            "External start-value override names must be non-empty.",
            issues,
            "EXTERNAL_RUNTIME",
        )
    forbidden_options = {"input_trajectory", "input_trajectories", "batch", "parallel"}
    for name in runtime.backend_options:
        if name in forbidden_options:
            issues.error(
                f"EXTERNAL_RUNTIME backend option {name!r} is not supported in Phase 28.",
                section="EXTERNAL_RUNTIME",
            )
    if "input_trajectory" in runtime.metadata or "batch" in runtime.metadata:
        issues.error(
            "Direct OM input trajectories and batch declarations are not supported in Phase 28.",
            section="EXTERNAL_RUNTIME",
        )
    _validate_metadata(
        runtime.parameter_overrides,
        "External parameter override",
        issues,
        section="EXTERNAL_RUNTIME",
    )
    _validate_metadata(
        runtime.start_value_overrides,
        "External start-value override",
        issues,
        section="EXTERNAL_RUNTIME",
    )
    _validate_metadata(
        runtime.backend_options, "External backend option", issues, section="EXTERNAL_RUNTIME"
    )
    _validate_metadata(
        runtime.metadata, "External runtime metadata", issues, section="EXTERNAL_RUNTIME"
    )


def _validate_external_variables(external: ExternalExperimentDecl, issues: _Issues) -> None:
    if not external.variables:
        issues.error(
            "At least one EXTERNAL_VARIABLES declaration is required.",
            section="EXTERNAL_VARIABLES",
        )
        return
    names: set[str] = set()
    aliases: set[str] = set()
    for variable in external.variables:
        if _require_nonempty(
            variable.name, "External variable name must be non-empty.", issues, "EXTERNAL_VARIABLES"
        ):
            _check_duplicate(variable.name, names, "external variable", issues, "EXTERNAL_VARIABLES")
        _require_nonempty(
            variable.source,
            f"External variable {variable.name!r} requires source.",
            issues,
            "EXTERNAL_VARIABLES",
        )
        alias = variable.alias or variable.name
        if _require_nonempty(
            alias, "External variable alias must be non-empty.", issues, "EXTERNAL_VARIABLES"
        ):
            _check_duplicate(alias, aliases, "external variable alias", issues, "EXTERNAL_VARIABLES")
        role = str(variable.role).lower()
        if role not in _EXTERNAL_VARIABLE_ROLES:
            issues.error(
                f"Unsupported external variable role {variable.role!r}; expected one of "
                f"{', '.join(sorted(_EXTERNAL_VARIABLE_ROLES))}.",
                section="EXTERNAL_VARIABLES",
            )
        if not isinstance(variable.required, bool):
            issues.error(
                f"External variable {variable.name!r} required flag must be boolean.",
                section="EXTERNAL_VARIABLES",
            )
        if variable.unit is not None:
            _require_nonempty(
                variable.unit,
                f"External variable {variable.name!r} unit must be non-empty when declared.",
                issues,
                "EXTERNAL_VARIABLES",
            )
        if variable.unit_source is not None and variable.unit_source not in _EXTERNAL_UNIT_SOURCES:
            issues.error(
                f"Unsupported unit_source {variable.unit_source!r}; expected one of "
                f"{', '.join(sorted(_EXTERNAL_UNIT_SOURCES))}.",
                section="EXTERNAL_VARIABLES",
            )
        _validate_metadata(
            variable.metadata,
            f"External variable {variable.name!r} metadata",
            issues,
            section="EXTERNAL_VARIABLES",
        )


def _validate_external_dose_sources(
    external: ExternalExperimentDecl, issues: _Issues
) -> None:
    names: set[str] = set()
    for source in external.dose_sources:
        if _require_nonempty(
            source.name,
            "External dose source name must be non-empty.",
            issues,
            "EXTERNAL_DOSE_SOURCES",
        ):
            _check_duplicate(
                source.name, names, "external dose source", issues, "EXTERNAL_DOSE_SOURCES"
            )
        if source.source not in _EXTERNAL_DOSE_SOURCE_KINDS:
            issues.error(
                f"Unsupported external dose source kind {source.source!r}; expected table, file, or inline.",
                section="EXTERNAL_DOSE_SOURCES",
            )
        if source.source == "table":
            _require_nonempty(
                source.table,
                f"External dose source {source.name!r} with source=table requires table.",
                issues,
                "EXTERNAL_DOSE_SOURCES",
            )
        if source.source == "file":
            _require_nonempty(
                source.file,
                f"External dose source {source.name!r} with source=file requires file.",
                issues,
                "EXTERNAL_DOSE_SOURCES",
            )
        for label, value in (
            ("id_column", source.id_column),
            ("time_column", source.time_column),
            ("amount_column", source.amount_column),
        ):
            _require_nonempty(
                value,
                f"External dose source {source.name!r} {label} must be non-empty.",
                issues,
                "EXTERNAL_DOSE_SOURCES",
            )
        if source.cmt_column is not None:
            _require_nonempty(
                source.cmt_column,
                f"External dose source {source.name!r} cmt_column must be non-empty.",
                issues,
                "EXTERNAL_DOSE_SOURCES",
            )
        _validate_metadata(
            source.metadata,
            f"External dose source {source.name!r} metadata",
            issues,
            section="EXTERNAL_DOSE_SOURCES",
        )


def _validate_external_exports(external: ExternalExperimentDecl, issues: _Issues) -> None:
    export_names: set[str] = set()
    variable_aliases = {variable.alias or variable.name for variable in external.variables}
    dose_sources = {source.name for source in external.dose_sources}
    for export in external.exports:
        if _require_nonempty(
            export.name, "External export name must be non-empty.", issues, "EXTERNAL_EXPORTS"
        ):
            _check_duplicate(export.name, export_names, "external export", issues, "EXTERNAL_EXPORTS")
        if export.kind not in _EXTERNAL_EXPORT_KINDS:
            issues.error(
                f"Unsupported external export kind {export.kind!r}; expected pknca or nonmem.",
                section="EXTERNAL_EXPORTS",
            )
        if _require_nonempty(
            export.observation_variable,
            f"External export {export.name!r} requires observation_variable.",
            issues,
            "EXTERNAL_EXPORTS",
        ) and export.observation_variable not in variable_aliases:
            issues.error(
                f"External export {export.name!r} references unknown observation_variable "
                f"{export.observation_variable!r}.",
                section="EXTERNAL_EXPORTS",
            )
        if export.dose_source is not None and export.dose_source not in dose_sources:
            issues.error(
                f"External export {export.name!r} references unknown dose_source "
                f"{export.dose_source!r}.",
                section="EXTERNAL_EXPORTS",
            )
        if export.kind == "pknca":
            _require_nonempty(
                export.concentration_column,
                f"External PKNCA export {export.name!r} concentration_column must be non-empty.",
                issues,
                "EXTERNAL_EXPORTS",
            )
        if export.kind == "nonmem":
            _require_nonempty(
                export.dv_column,
                f"External NONMEM export {export.name!r} dv_column must be non-empty.",
                issues,
                "EXTERNAL_EXPORTS",
            )
            if export.require_cmt and export.cmt is None:
                issues.error(
                    f"External NONMEM export {export.name!r} requires explicit cmt when require_cmt=true.",
                    section="EXTERNAL_EXPORTS",
                )
        _validate_metadata(
            export.metadata,
            f"External export {export.name!r} metadata",
            issues,
            section="EXTERNAL_EXPORTS",
        )


def _validate_external_input_trajectories(
    external: ExternalExperimentDecl, issues: _Issues
) -> None:
    names: set[str] = set()
    for trajectory in external.input_trajectories:
        if _require_nonempty(
            trajectory.target,
            "External input trajectory target must be non-empty.",
            issues,
            "EXTERNAL_INPUT_TRAJECTORIES",
        ):
            _check_duplicate(
                trajectory.target,
                names,
                "external input trajectory target",
                issues,
                "EXTERNAL_INPUT_TRAJECTORIES",
            )
        if trajectory.kind not in _EXTERNAL_INPUT_TRAJECTORY_KINDS:
            issues.error(
                f"Unsupported external input trajectory kind {trajectory.kind!r}; "
                "expected expression.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        if trajectory.sample not in _EXTERNAL_INPUT_SAMPLE_POLICIES:
            issues.error(
                f"Unsupported external input trajectory sample policy {trajectory.sample!r}; "
                "expected simulation_grid.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        if trajectory.interpolation not in _EXTERNAL_INPUT_INTERPOLATIONS:
            issues.error(
                f"Unsupported external input trajectory interpolation "
                f"{trajectory.interpolation!r}; expected piecewise_constant.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        if trajectory.extrapolation not in _EXTERNAL_INPUT_EXTRAPOLATIONS:
            issues.error(
                f"Unsupported external input trajectory extrapolation "
                f"{trajectory.extrapolation!r}; expected hold.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        if trajectory.wrapper_spec_id is not None:
            _require_nonempty(
                trajectory.wrapper_spec_id,
                f"External input trajectory {trajectory.target!r} wrapper_spec_id "
                "must be non-empty when declared.",
                issues,
                "EXTERNAL_INPUT_TRAJECTORIES",
            )
        if trajectory.source_unit is not None:
            _validate_external_input_unit_text(
                trajectory.source_unit,
                f"External input trajectory {trajectory.target!r} source unit",
                issues,
            )
        _validate_external_input_expression(trajectory, external, issues)
        _validate_metadata(
            trajectory.metadata,
            f"External input trajectory {trajectory.target!r} metadata",
            issues,
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )


def _validate_external_input_expression(
    trajectory: Any, external: ExternalExperimentDecl, issues: _Issues
) -> None:
    source = trajectory.expression.source
    if _is_empty(source):
        issues.error(
            f"External input trajectory {trajectory.target!r} expression must be non-empty.",
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )
        return
    calls = set(_EXPRESSION_CALL.findall(source))
    unknown_functions = sorted(calls - _EXTERNAL_INPUT_ALLOWED_FUNCTIONS)
    if unknown_functions:
        issues.error(
            f"External input trajectory {trajectory.target!r} uses unsupported "
            f"function(s): {', '.join(unknown_functions)}.",
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )
        return
    try:
        expr = parse_expr(_external_input_parse_source(source))
    except ExperimentSpecExpressionError as exc:
        issues.error(
            f"External input trajectory {trajectory.target!r} expression is invalid: {exc}",
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )
        return
    try:
        result_unit = _infer_external_input_expression_unit(expr, external, issues)
    except ExperimentSpecExpressionError as exc:
        issues.error(
            f"External input trajectory {trajectory.target!r} expression unit error: {exc}",
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )
        return
    if trajectory.source_unit is None:
        return
    try:
        declared_unit = _parse_external_input_unit(trajectory.source_unit)
    except Exception:
        return
    if _external_input_unit_is_dimensionless(result_unit):
        return
    if not _external_input_units_compatible(result_unit, declared_unit):
        issues.error(
            f"External input trajectory {trajectory.target!r} expression unit is not "
            f"compatible with declared source unit {trajectory.source_unit!r}.",
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )


def _external_input_parse_source(source: str) -> str:
    translated = source.replace("^", "**")
    for name in sorted(_EXTERNAL_INPUT_TRIG_FUNCTIONS):
        translated = re.sub(rf"\b{name}\s*\(", "exp(", translated)
    return translated


def _infer_external_input_expression_unit(
    expr: ExprNode, external: ExternalExperimentDecl, issues: _Issues
) -> Any:
    unit, _literal = _external_input_unit_and_literal(expr, external, issues)
    return unit


def _external_input_unit_and_literal(
    expr: ExprNode, external: ExternalExperimentDecl, issues: _Issues
) -> tuple[Any, float | None]:
    if isinstance(expr, NumberExpr):
        return _external_input_dimensionless_unit(), expr.value
    if isinstance(expr, QuantityExpr):
        return _parse_external_input_unit(expr.unit), None
    if isinstance(expr, SymbolExpr):
        if expr.name == "pi":
            return _external_input_dimensionless_unit(), math.pi
        if expr.name == "time":
            if _is_empty(external.runtime.time_unit):
                raise ExperimentSpecExpressionError(
                    "symbol 'time' requires EXTERNAL_RUNTIME time_unit"
                )
            return _parse_external_input_unit(str(external.runtime.time_unit)), None
        try:
            return _parse_external_input_unit(expr.name), None
        except Exception as exc:
            raise ExperimentSpecExpressionError(
                f"unsupported symbol {expr.name!r}; expected time, pi, or a unit symbol"
            ) from exc
    if isinstance(expr, UnaryExpr):
        return _external_input_unit_and_literal(expr.operand, external, issues)
    if isinstance(expr, BinaryExpr):
        left_unit, left_literal = _external_input_unit_and_literal(expr.left, external, issues)
        right_unit, right_literal = _external_input_unit_and_literal(expr.right, external, issues)
        if expr.op in {"+", "-"}:
            if not _external_input_units_compatible(left_unit, right_unit):
                raise ExperimentSpecExpressionError(
                    "addition/subtraction terms must have compatible units"
                )
            return left_unit, None
        if expr.op == "*":
            return left_unit * right_unit, None
        if expr.op == "/":
            return left_unit / right_unit, None
        if expr.op == "**":
            if not _external_input_unit_is_dimensionless(right_unit):
                raise ExperimentSpecExpressionError("expression exponent must be dimensionless")
            if right_literal is None:
                if _external_input_unit_is_dimensionless(left_unit):
                    return _external_input_dimensionless_unit(), None
                raise ExperimentSpecExpressionError(
                    "unit-carrying expressions require a numeric literal exponent"
                )
            return left_unit**right_literal, None
    if isinstance(expr, CallExpr):
        if expr.name in _EXTERNAL_INPUT_DIMENSIONLESS_FUNCTIONS and len(expr.args) != 1:
            raise ExperimentSpecExpressionError(
                f"function {expr.name!r} requires exactly one argument"
            )
        if expr.name in {"min", "max"} and len(expr.args) < 1:
            raise ExperimentSpecExpressionError(
                f"function {expr.name!r} requires at least one argument"
            )
        if expr.name == "clip" and len(expr.args) != 3:
            raise ExperimentSpecExpressionError("function 'clip' requires exactly three arguments")
        units = tuple(
            _external_input_unit_and_literal(arg, external, issues)[0] for arg in expr.args
        )
        if expr.name in _EXTERNAL_INPUT_DIMENSIONLESS_FUNCTIONS:
            for unit in units:
                if not _external_input_unit_is_dimensionless(unit):
                    raise ExperimentSpecExpressionError(
                        f"function {expr.name!r} requires dimensionless argument(s)"
                    )
            return _external_input_dimensionless_unit(), None
        if expr.name in {"min", "max", "clip"}:
            first = units[0]
            if not all(_external_input_units_compatible(first, unit) for unit in units[1:]):
                raise ExperimentSpecExpressionError(
                    f"function {expr.name!r} requires compatible argument units"
                )
            return first, None
    raise ExperimentSpecExpressionError(
        f"unsupported expression node {type(expr).__name__!r}"
    )


def _validate_external_input_unit_text(unit: str, label: str, issues: _Issues) -> None:
    if not _require_nonempty(unit, f"{label} must be non-empty.", issues, "EXTERNAL_INPUT_TRAJECTORIES"):
        return
    try:
        _parse_external_input_unit(unit)
    except Exception as exc:
        issues.error(
            f"{label} {unit!r} is not a recognized unit: {exc}",
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )


def _parse_external_input_unit(unit: str) -> Any:
    units = __import__("core.ownSetting.units", fromlist=["ureg"])
    return units.ureg.parse_units(unit)


def _external_input_dimensionless_unit() -> Any:
    units = __import__("core.ownSetting.units", fromlist=["ureg"])
    return units.ureg.dimensionless


def _external_input_unit_is_dimensionless(unit: Any) -> bool:
    return bool((1.0 * unit).dimensionless)


def _external_input_units_compatible(left: Any, right: Any) -> bool:
    try:
        (1.0 * left).to(right)
    except Exception:
        return False
    return True


def _validate_time(spec: ExperimentSpec, issues: _Issues) -> None:
    time = spec.time
    if time is None:
        if not _is_metrics_only(spec):
            issues.error("TIME is required unless EXECUTION mode is metrics_only.", section="TIME")
        return
    if not isinstance(time.include_end, bool):
        issues.error("TIME include_end must be boolean.", section="TIME")
    if time.kind == TimeGridKind.RANGE:
        for label, value in (("start", time.start), ("end", time.end), ("dt", time.dt)):
            if _is_empty(value):
                issues.error(f"TIME range requires {label}.", section="TIME")
        if time.dt is not None and is_positive_source_quantity(time.dt) is False:
            issues.error("TIME dt must have a positive numeric magnitude.", section="TIME")
        start = try_parse_leading_float(time.start)
        end = try_parse_leading_float(time.end)
        if (
            start is not None
            and end is not None
            and _same_textual_unit(time.start, time.end)
            and end < start
        ):
            issues.error("TIME end must be greater than or equal to start.", section="TIME")
    elif time.kind == TimeGridKind.VALUES:
        if not time.values:
            issues.error("Explicit TIME values must be non-empty.", section="TIME")
        numeric = tuple(try_parse_leading_float(value) for value in time.values)
        if all(value is not None for value in numeric):
            concrete = tuple(value for value in numeric if value is not None)
            if any(right < left for left, right in zip(concrete, concrete[1:], strict=False)):
                issues.error(
                    "Explicit TIME values must be monotonically non-decreasing.", section="TIME"
                )
    else:
        issues.error(f"Unsupported TIME grid kind {time.kind!r}.", section="TIME")


def _validate_initial(spec: ExperimentSpec, issues: _Issues) -> None:
    if spec.initial is None:
        if not _is_metrics_only(spec):
            issues.error(
                "INITIAL is required unless EXECUTION mode is metrics_only.", section="INITIAL"
            )
        return
    if not spec.initial.values:
        issues.error("At least one initial state assignment is required.", section="INITIAL")
    for name, value in spec.initial.values.items():
        _require_nonempty(name, "Initial state name must be non-empty.", issues, "INITIAL")
        if _is_empty(value):
            issues.error(
                f"Initial state {name!r} requires a non-empty source value.", section="INITIAL"
            )
    if spec.initial.missing_state_policy not in _SUPPORTED_MISSING_STATE_POLICIES:
        issues.error(
            f"Unsupported missing-state policy {spec.initial.missing_state_policy!r}; "
            "supported policies are error and zero.",
            section="INITIAL",
        )


def _validate_input_options(spec: ExperimentSpec, issues: _Issues) -> None:
    options = spec.input_options
    if options is None:
        return
    if options.bolus_mode not in _SUPPORTED_BOLUS_MODES:
        issues.error(
            f"Unsupported bolus mode {options.bolus_mode!r}; supported modes are "
            "state_jump and short_infusion.",
            section="INPUT_OPTIONS",
        )
    if (
        options.default_bolus_duration is not None
        and is_positive_source_quantity(options.default_bolus_duration) is False
    ):
        issues.error("Default bolus duration must be positive.", section="INPUT_OPTIONS")


def _validate_dynamic_input(spec: ExperimentSpec, issues: _Issues) -> None:
    dynamic_input = spec.dynamic_input
    if dynamic_input is None:
        return
    if spec.version not in _FULL_CONTRACT_VERSIONS:
        issues.error(
            "DYNAMIC_INPUT is part of the .experimentspec VERSION: 1.0 contract, "
            f"not {spec.version}.",
            section="DYNAMIC_INPUT",
        )
    kind = _enum_value(dynamic_input.kind)
    if kind not in {
        DynamicInputKind.CONSTANT.value,
        DynamicInputKind.PIECEWISE_CONSTANT.value,
        DynamicInputKind.INFUSION.value,
    }:
        issues.error(
            f"Unsupported DYNAMIC_INPUT kind {kind!r}; expected constant, "
            "piecewise_constant, or infusion.",
            section="DYNAMIC_INPUT",
        )
        return
    if kind == DynamicInputKind.INFUSION.value:
        _validate_dynamic_infusion_input(dynamic_input, issues)
        return
    if not dynamic_input.values:
        issues.error(
            "DYNAMIC_INPUT values must declare at least one input.", section="DYNAMIC_INPUT"
        )
    names: set[str] = set()
    for name, value in dynamic_input.values.items():
        _require_nonempty(
            name, "DYNAMIC_INPUT input name must be non-empty.", issues, "DYNAMIC_INPUT"
        )
        _check_duplicate(name, names, "dynamic input", issues, "DYNAMIC_INPUT")
        if not _IDENTIFIER.fullmatch(str(name)):
            issues.error(
                f"DYNAMIC_INPUT input name {name!r} must be an identifier.",
                section="DYNAMIC_INPUT",
            )
        _validate_no_forbidden_input(
            value, f"DYNAMIC_INPUT {name!r}", issues, section="DYNAMIC_INPUT"
        )
        if kind == DynamicInputKind.CONSTANT.value:
            if isinstance(value, tuple | list):
                issues.error(
                    f"DYNAMIC_INPUT constant value for {name!r} must be scalar.",
                    section="DYNAMIC_INPUT",
                )
            elif _finite_leading_float(value) is None:
                issues.error(
                    f"DYNAMIC_INPUT constant value for {name!r} must start with a finite number.",
                    section="DYNAMIC_INPUT",
                )
        elif not isinstance(value, tuple | list):
            issues.error(
                f"DYNAMIC_INPUT piecewise value for {name!r} must be a bracketed series.",
                section="DYNAMIC_INPUT",
            )
        else:
            for item in value:
                if _finite_leading_float(item) is None:
                    issues.error(
                        f"DYNAMIC_INPUT piecewise value for {name!r} must contain finite numbers.",
                        section="DYNAMIC_INPUT",
                    )
    if kind == DynamicInputKind.CONSTANT.value and dynamic_input.times:
        issues.error("DYNAMIC_INPUT constant kind does not accept times.", section="DYNAMIC_INPUT")
    if kind == DynamicInputKind.PIECEWISE_CONSTANT.value:
        if not dynamic_input.times:
            issues.error(
                "DYNAMIC_INPUT piecewise_constant kind requires times.",
                section="DYNAMIC_INPUT",
            )
        parsed_times = tuple(_finite_leading_float(value) for value in dynamic_input.times)
        if any(value is None for value in parsed_times):
            issues.error(
                "DYNAMIC_INPUT times must contain finite numeric values.",
                section="DYNAMIC_INPUT",
            )
        elif any(
            next_value <= value
            for value, next_value in zip(parsed_times, parsed_times[1:], strict=False)
            if value is not None and next_value is not None
        ):
            issues.error(
                "DYNAMIC_INPUT times must be strictly increasing.",
                section="DYNAMIC_INPUT",
            )
        for name, value in dynamic_input.values.items():
            if isinstance(value, tuple | list) and len(value) != len(dynamic_input.times):
                issues.error(
                    f"DYNAMIC_INPUT piecewise value series for {name!r} must have "
                    "the same length as times.",
                    section="DYNAMIC_INPUT",
                )


def _validate_dynamic_infusion_input(dynamic_input: Any, issues: _Issues) -> None:
    if dynamic_input.values:
        issues.error("DYNAMIC_INPUT kind infusion does not accept values.", section="DYNAMIC_INPUT")
    if dynamic_input.times:
        issues.error("DYNAMIC_INPUT kind infusion does not accept times.", section="DYNAMIC_INPUT")
    if not dynamic_input.infusions:
        issues.error(
            "DYNAMIC_INPUT kind infusion requires at least one infusion event.",
            section="DYNAMIC_INPUT",
        )
        return
    names: set[str] = set()
    for event in dynamic_input.infusions:
        _require_nonempty(
            event.name,
            "DYNAMIC_INPUT infusion name must be non-empty.",
            issues,
            "DYNAMIC_INPUT",
        )
        _check_duplicate(event.name, names, "dynamic infusion", issues, "DYNAMIC_INPUT")
        if not _IDENTIFIER.fullmatch(str(event.name)):
            issues.error(
                f"DYNAMIC_INPUT infusion name {event.name!r} must be an identifier.",
                section="DYNAMIC_INPUT",
            )
        _require_nonempty(
            event.input,
            f"DYNAMIC_INPUT infusion {event.name!r} input must be non-empty.",
            issues,
            "DYNAMIC_INPUT",
        )
        if not _IDENTIFIER.fullmatch(str(event.input)):
            issues.error(
                f"DYNAMIC_INPUT infusion {event.name!r} input {event.input!r} "
                "must be an identifier.",
                section="DYNAMIC_INPUT",
            )
        for label, value in (
            ("start", event.start),
            ("duration", event.duration),
            ("amount", event.amount),
            ("rate", event.rate),
        ):
            if value is not None:
                _validate_no_forbidden_input(
                    value,
                    f"DYNAMIC_INPUT infusion {event.name!r} {label}",
                    issues,
                    section="DYNAMIC_INPUT",
                )
        start = _finite_leading_float(event.start)
        duration = _finite_leading_float(event.duration)
        amount = _finite_leading_float(event.amount) if event.amount is not None else None
        rate = _finite_leading_float(event.rate) if event.rate is not None else None
        if start is None:
            issues.error(
                f"DYNAMIC_INPUT infusion {event.name!r} start must be finite.",
                section="DYNAMIC_INPUT",
            )
        if duration is None:
            issues.error(
                f"DYNAMIC_INPUT infusion {event.name!r} duration must be finite.",
                section="DYNAMIC_INPUT",
            )
        elif duration <= 0.0:
            issues.error(
                f"DYNAMIC_INPUT infusion {event.name!r} duration must be positive.",
                section="DYNAMIC_INPUT",
            )
        if event.amount is None and event.rate is None:
            issues.error(
                f"DYNAMIC_INPUT infusion {event.name!r} requires amount or rate.",
                section="DYNAMIC_INPUT",
            )
        if event.amount is not None:
            if amount is None:
                issues.error(
                    f"DYNAMIC_INPUT infusion {event.name!r} amount must be finite.",
                    section="DYNAMIC_INPUT",
                )
            elif amount < 0.0:
                issues.error(
                    f"DYNAMIC_INPUT infusion {event.name!r} amount must be non-negative.",
                    section="DYNAMIC_INPUT",
                )
        if event.rate is not None:
            if rate is None:
                issues.error(
                    f"DYNAMIC_INPUT infusion {event.name!r} rate must be finite.",
                    section="DYNAMIC_INPUT",
                )
            elif rate < 0.0:
                issues.error(
                    f"DYNAMIC_INPUT infusion {event.name!r} rate must be non-negative.",
                    section="DYNAMIC_INPUT",
                )
        if amount is not None and rate is not None and duration is not None:
            expected = rate * duration
            tolerance = 1e-9 * max(1.0, abs(amount), abs(expected))
            if abs(amount - expected) > tolerance:
                issues.error(
                    f"DYNAMIC_INPUT infusion {event.name!r} amount must equal rate * duration.",
                    section="DYNAMIC_INPUT",
                )


def _validate_dynamic_state_jumps(spec: ExperimentSpec, issues: _Issues) -> None:
    jumps = spec.dynamic_state_jumps
    if not jumps:
        return
    if spec.version not in _FULL_CONTRACT_VERSIONS:
        issues.error(
            "DYNAMIC_STATE_JUMPS is part of the .experimentspec VERSION: 1.0 contract, "
            f"not {spec.version}.",
            section="DYNAMIC_STATE_JUMPS",
        )
    names: set[str] = set()
    forbidden_metadata = {
        "cmt",
        "route",
        "bioavailability",
        "input",
        "rate",
        "duration",
        "tinf",
        "ii",
        "addl",
        "ss",
    }
    for jump in jumps:
        if not isinstance(jump, DynamicStateJumpDecl):
            issues.error(
                "DYNAMIC_STATE_JUMPS entries must be DynamicStateJumpDecl declarations.",
                section="DYNAMIC_STATE_JUMPS",
            )
            continue
        _require_nonempty(
            jump.name,
            "DYNAMIC_STATE_JUMPS jump name must be non-empty.",
            issues,
            "DYNAMIC_STATE_JUMPS",
        )
        _check_duplicate(jump.name, names, "dynamic state jump", issues, "DYNAMIC_STATE_JUMPS")
        _require_nonempty(
            jump.target_state,
            f"DYNAMIC_STATE_JUMPS jump {jump.name!r} target_state must be non-empty.",
            issues,
            "DYNAMIC_STATE_JUMPS",
        )
        if not _IDENTIFIER.fullmatch(str(jump.target_state)):
            issues.error(
                f"DYNAMIC_STATE_JUMPS jump {jump.name!r} target_state "
                f"{jump.target_state!r} must be an identifier.",
                section="DYNAMIC_STATE_JUMPS",
            )
        for label, value in (("time", jump.time), ("amount", jump.amount)):
            _validate_no_forbidden_input(
                value,
                f"DYNAMIC_STATE_JUMPS jump {jump.name!r} {label}",
                issues,
                section="DYNAMIC_STATE_JUMPS",
            )
            numeric = _finite_leading_float(value)
            if numeric is None:
                issues.error(
                    f"DYNAMIC_STATE_JUMPS jump {jump.name!r} {label} must be finite.",
                    section="DYNAMIC_STATE_JUMPS",
                )
            elif label == "amount" and numeric < 0.0:
                issues.error(
                    f"DYNAMIC_STATE_JUMPS jump {jump.name!r} amount must be non-negative.",
                    section="DYNAMIC_STATE_JUMPS",
                )
        if jump.metadata:
            unknown = sorted(str(key) for key in jump.metadata)
            issues.error(
                f"DYNAMIC_STATE_JUMPS does not accept extra field(s): {', '.join(unknown)}.",
                section="DYNAMIC_STATE_JUMPS",
            )
            for key, value in jump.metadata.items():
                if str(key).lower() in forbidden_metadata:
                    issues.error(
                        f"DYNAMIC_STATE_JUMPS field {key!r} is regimen-like and is not supported.",
                        section="DYNAMIC_STATE_JUMPS",
                    )
                _validate_no_forbidden_input(
                    value,
                    f"DYNAMIC_STATE_JUMPS jump {jump.name!r} metadata {key!r}",
                    issues,
                    section="DYNAMIC_STATE_JUMPS",
                )


def _finite_leading_float(value: object) -> float | None:
    if isinstance(value, int | float) and not isinstance(value, bool):
        numeric = float(value)
        return numeric if math.isfinite(numeric) else None
    parsed = try_parse_leading_float(value)
    return parsed if parsed is not None and math.isfinite(parsed) else None


def _validate_regimens(spec: ExperimentSpec, issues: _Issues) -> set[str]:
    if not spec.regimens:
        if not _is_metrics_only(spec):
            issues.error("At least one regimen is required.", section="REGIMENS")
        return set()
    names: set[str] = set()
    for regimen in spec.regimens:
        if _require_nonempty(regimen.name, "Regimen name must be non-empty.", issues, "REGIMENS"):
            if regimen.name in names:
                issues.error(f"Duplicate regimen name {regimen.name!r}.", section="REGIMENS")
            names.add(regimen.name)
        if not regimen.events and not _allows_empty_dynamic_regimen(spec):
            issues.error(
                f"Regimen {regimen.name!r} must contain at least one event.", section="REGIMENS"
            )
        for index, event in enumerate(regimen.events, start=1):
            _validate_event(event, regimen.name, index, spec, issues)
    return names


def _validate_event(
    event: DoseEventDecl,
    regimen_name: str,
    index: int,
    spec: ExperimentSpec,
    issues: _Issues,
) -> None:
    label = f"Event {index} in regimen {regimen_name!r}"
    if event.kind not in {DoseEventKind.BOLUS, DoseEventKind.INFUSION}:
        issues.error(f"{label} has unsupported event kind {event.kind!r}.", section="REGIMENS")
    if _is_empty(event.time):
        issues.error(f"{label} requires a time.", section="REGIMENS")
    if _uses_dynamic_regimen_syntax(spec):
        _validate_dynamic_regimen_event(event, regimen_name, index, issues)
        return
    if _is_empty(event.target) and _is_empty(event.cmt):
        issues.error(f"{label} requires a target or cmt.", section="REGIMENS")
    if not _is_empty(event.target) and not _is_empty(event.cmt):
        issues.error(f"{label} declares both target and cmt; choose one.", section="REGIMENS")
    if event.tag is not None:
        _require_nonempty(
            event.tag, f"{label} tag must be non-empty when declared.", issues, "REGIMENS"
        )
    if event.kind == DoseEventKind.BOLUS:
        if _is_empty(event.amount):
            issues.error(
                f"Dose amount for bolus event in regimen {regimen_name!r} is required.",
                section="REGIMENS",
            )
        elif is_positive_source_quantity(event.amount) is False:
            issues.error(
                f"Dose amount for bolus event in regimen {regimen_name!r} must be positive.",
                section="REGIMENS",
            )
        if event.rate is not None or event.duration is not None:
            issues.error(
                f"Bolus event in regimen {regimen_name!r} cannot declare rate or duration.",
                section="REGIMENS",
            )
    elif event.kind == DoseEventKind.INFUSION:
        if _is_empty(event.rate):
            issues.error(
                f"Infusion event in regimen {regimen_name!r} requires a rate.", section="REGIMENS"
            )
        elif is_positive_source_quantity(event.rate) is False:
            issues.error(
                f"Infusion rate in regimen {regimen_name!r} must be positive.", section="REGIMENS"
            )
        if _is_empty(event.duration):
            issues.error(
                f"Infusion event in regimen {regimen_name!r} requires a duration.",
                section="REGIMENS",
            )
        elif is_positive_source_quantity(event.duration) is False:
            issues.error(
                f"Infusion duration in regimen {regimen_name!r} must be positive.",
                section="REGIMENS",
            )
    if event.addl is not None and is_nonnegative_integer_like(event.addl) is not True:
        issues.error(
            f"{label} addl must be an integer greater than or equal to zero.", section="REGIMENS"
        )
    if event.ii is not None and is_positive_source_quantity(event.ii) is False:
        issues.error(f"{label} ii must be positive.", section="REGIMENS")
    if event.ss is not None and not (
        isinstance(event.ss, bool) or isinstance(event.ss, int) and event.ss in {0, 1}
    ):
        issues.error(f"{label} ss must be boolean-compatible.", section="REGIMENS")
    for value in (
        event.time,
        event.target,
        event.cmt,
        event.amount,
        event.rate,
        event.duration,
        event.ii,
        event.tag,
    ):
        _validate_no_forbidden_input(value, label, issues, section="REGIMENS")
    _validate_no_forbidden_input(event.metadata, label, issues, section="REGIMENS")


def _validate_dynamic_regimen_event(
    event: DoseEventDecl,
    regimen_name: str,
    index: int,
    issues: _Issues,
) -> None:
    label = f"Event {index} in regimen {regimen_name!r}"
    if _is_empty(event.name):
        issues.error(
            f"{label} must use named block syntax for nonlinear/hybrid compact regimens.",
            section="REGIMENS",
        )
    if event.cmt is not None:
        issues.error(
            f"{label} declares cmt; nonlinear/hybrid compact regimens require explicit "
            "target_state for bolus or input for infusion.",
            section="REGIMENS",
        )
    if event.target is not None:
        issues.error(
            f"{label} declares target; nonlinear/hybrid compact regimens require explicit "
            "target_state for bolus or input for infusion.",
            section="REGIMENS",
        )
    if event.ss is not None:
        issues.error(
            f"{label} declares ss; steady-state dosing is not supported for "
            "nonlinear/hybrid compact regimens.",
            section="REGIMENS",
        )
    if event.tag is not None:
        _require_nonempty(
            event.tag, f"{label} tag must be non-empty when declared.", issues, "REGIMENS"
        )
    if event.kind == DoseEventKind.BOLUS:
        if _is_empty(event.target_state):
            issues.error(
                f"{label} bolus requires target_state for nonlinear/hybrid compact regimens.",
                section="REGIMENS",
            )
        if event.input is not None:
            issues.error(f"{label} bolus cannot declare input.", section="REGIMENS")
        if _is_empty(event.amount):
            issues.error(f"{label} bolus requires amount.", section="REGIMENS")
        elif is_positive_source_quantity(event.amount) is False:
            issues.error(f"{label} bolus amount must be positive.", section="REGIMENS")
        if event.rate is not None or event.duration is not None:
            issues.error(f"{label} bolus cannot declare rate or duration.", section="REGIMENS")
    elif event.kind == DoseEventKind.INFUSION:
        if _is_empty(event.input):
            issues.error(
                f"{label} infusion requires input for nonlinear/hybrid compact regimens.",
                section="REGIMENS",
            )
        if event.target_state is not None:
            issues.error(f"{label} infusion cannot declare target_state.", section="REGIMENS")
        if _is_empty(event.duration):
            issues.error(f"{label} infusion requires duration.", section="REGIMENS")
        elif is_positive_source_quantity(event.duration) is False:
            issues.error(f"{label} infusion duration must be positive.", section="REGIMENS")
        if _is_empty(event.amount) and _is_empty(event.rate):
            issues.error(f"{label} infusion requires amount or rate.", section="REGIMENS")
        if event.amount is not None and is_nonnegative_source_quantity(event.amount) is False:
            issues.error(f"{label} infusion amount must be non-negative.", section="REGIMENS")
        if event.rate is not None and is_nonnegative_source_quantity(event.rate) is False:
            issues.error(f"{label} infusion rate must be non-negative.", section="REGIMENS")
        if event.amount is not None and event.rate is not None and event.duration is not None:
            _validate_dynamic_regimen_infusion_consistency(event, label, issues)
    if event.addl is not None and is_nonnegative_integer_like(event.addl) is not True:
        issues.error(
            f"{label} addl must be an integer greater than or equal to zero.",
            section="REGIMENS",
        )
    if event.ii is not None and is_positive_source_quantity(event.ii) is False:
        issues.error(f"{label} ii must be positive.", section="REGIMENS")
    if event.addl is not None and int(event.addl) > 0 and event.ii is None:
        issues.error(f"{label} addl requires ii for deterministic expansion.", section="REGIMENS")
    if event.ii is not None and event.addl is None:
        issues.error(f"{label} ii requires addl for deterministic expansion.", section="REGIMENS")
    for value in (
        event.name,
        event.target_state,
        event.input,
        event.time,
        event.amount,
        event.rate,
        event.duration,
        event.ii,
        event.tag,
    ):
        _validate_no_forbidden_input(value, label, issues, section="REGIMENS")
    _validate_no_forbidden_input(event.metadata, label, issues, section="REGIMENS")


def _validate_dynamic_regimen_infusion_consistency(
    event: DoseEventDecl,
    label: str,
    issues: _Issues,
) -> None:
    try:
        amount = try_parse_leading_float(event.amount)
        rate = try_parse_leading_float(event.rate)
        duration = try_parse_leading_float(event.duration)
    except Exception:
        return
    if amount is None or rate is None or duration is None:
        return
    expected = rate * duration
    tolerance = 1e-9 * max(1.0, abs(amount), abs(expected))
    if abs(amount - expected) > tolerance:
        issues.error(
            f"{label} infusion amount must equal rate * duration.",
            section="REGIMENS",
        )


def _validate_dynamic_regimen_coexistence(spec: ExperimentSpec, issues: _Issues) -> None:
    if not _is_dynamic_model_spec(spec):
        return
    has_compact_infusion = any(
        event.kind == DoseEventKind.INFUSION
        for regimen in spec.regimens
        for event in regimen.events
    )
    if (
        has_compact_infusion
        and spec.dynamic_input is not None
        and spec.dynamic_input.kind not in {DynamicInputKind.ZERO, DynamicInputKind.INFUSION}
    ):
        issues.error(
            "Compact nonlinear/hybrid infusion regimens can coexist only with absent "
            "DYNAMIC_INPUT or DYNAMIC_INPUT kind = infusion in V0.6 phase 2.",
            section="REGIMENS",
        )


def _validate_study(spec: ExperimentSpec, regimen_names: set[str], issues: _Issues) -> None:
    if spec.study is None:
        issues.error("STUDY is required for internal .experimentspec declarations.", section="STUDY")
        return
    if not spec.study.cohorts:
        issues.error("At least one cohort is required.", section="STUDY")
    cohort_names: set[str] = set()
    for cohort in spec.study.cohorts:
        if _require_nonempty(cohort.name, "Cohort name must be non-empty.", issues, "STUDY"):
            _check_duplicate(cohort.name, cohort_names, "cohort", issues, "STUDY")
            if cohort.name == _SYNTHETIC_ROOT_NAME:
                issues.error(
                    f"Cohort name {_SYNTHETIC_ROOT_NAME!r} is reserved for the internal "
                    ".experimentspec synthetic study root.",
                    section="STUDY",
                )
        override_names: set[str] = set()
        for override in cohort.overrides:
            if _require_nonempty(
                override.parameter, "Override name must be non-empty.", issues, "STUDY"
            ):
                _check_duplicate(override.parameter, override_names, "override", issues, "STUDY")
            if _is_empty(override.value):
                issues.error(
                    f"Override {override.parameter!r} requires a non-empty value.", section="STUDY"
                )
            _validate_no_forbidden_input(
                override.value, f"Override {override.parameter!r}", issues, section="STUDY"
            )
        grid_names: set[str] = set()
        grid_variables: set[str] = set()
        for grid in cohort.grids:
            if _require_nonempty(grid.name, "Grid name must be non-empty.", issues, "STUDY"):
                _check_duplicate(grid.name, grid_names, "grid", issues, "STUDY")
            if _require_nonempty(
                grid.parameter, "Grid variable must be non-empty.", issues, "STUDY"
            ):
                _check_duplicate(grid.parameter, grid_variables, "grid variable", issues, "STUDY")
            if not grid.values:
                issues.error(
                    f"Grid {grid.name!r} must contain at least one value.", section="STUDY"
                )
            for value in grid.values:
                if _is_empty(value):
                    issues.error(f"Grid {grid.name!r} contains an empty value.", section="STUDY")
                _validate_no_forbidden_input(value, f"Grid {grid.name!r}", issues, section="STUDY")
        available_scale_variables = override_names | grid_variables
        arm_names: set[str] = set()
        for arm in cohort.arms:
            if _require_nonempty(arm.name, "Arm name must be non-empty.", issues, "STUDY"):
                _check_duplicate(arm.name, arm_names, "arm", issues, "STUDY")
            if _is_metrics_only(spec) and arm.regimen == "none":
                pass
            elif (
                _require_nonempty(
                    arm.regimen,
                    f"Arm {arm.name!r} requires a regimen reference.",
                    issues,
                    "STUDY",
                )
                and arm.regimen not in regimen_names
            ):
                issues.error(
                    f"Arm {arm.name!r} references unknown regimen {arm.regimen!r}.",
                    section="STUDY",
                )
            for target, variable in arm.scales.items():
                _require_nonempty(
                    target, f"Scale target in arm {arm.name!r} must be non-empty.", issues, "STUDY"
                )
                if (
                    _require_nonempty(
                        variable,
                        f"Scale variable in arm {arm.name!r} must be non-empty.",
                        issues,
                        "STUDY",
                    )
                    and variable not in available_scale_variables
                ):
                    issues.error(
                        f"Scale variable {variable!r} in arm {arm.name!r} does not resolve "
                        "to a grid variable or override in the same cohort.",
                        section="STUDY",
                    )
                _validate_no_forbidden_input(
                    target, f"Arm {arm.name!r} scale", issues, section="STUDY"
                )
                _validate_no_forbidden_input(
                    variable, f"Arm {arm.name!r} scale", issues, section="STUDY"
                )
            assigned_tags: set[str] = set()
            for assignment in arm.dose_assignments:
                if spec.version not in _ABSOLUTE_DOSE_VERSIONS:
                    issues.error(
                        "Absolute dose assignment requires .experimentspec VERSION: 1.0.",
                        section="STUDY",
                    )
                if assignment.kind != DoseAssignmentKind.SET_AMOUNT:
                    issues.error(
                        f"Dose assignment kind {assignment.kind!r} in arm {arm.name!r} "
                        "is not supported.",
                        section="STUDY",
                    )
                if _require_nonempty(
                    assignment.tag,
                    f"Dose assignment tag in arm {arm.name!r} must be non-empty.",
                    issues,
                    "STUDY",
                ):
                    _check_duplicate(
                        assignment.tag,
                        assigned_tags,
                        "dose assignment tag",
                        issues,
                        "STUDY",
                    )
                    if assignment.tag in arm.scales:
                        issues.error(
                            f"Tag {assignment.tag!r} in arm {arm.name!r} cannot be both "
                            "multiplicatively scaled and assigned an absolute dose.",
                            section="STUDY",
                        )
                    if assignment.tag == _SYNTHETIC_ROOT_NAME:
                        issues.error(
                            f"Dose assignment tag {_SYNTHETIC_ROOT_NAME!r} is reserved.",
                            section="STUDY",
                        )
                if (
                    _require_nonempty(
                        assignment.symbol,
                        f"Dose assignment symbol in arm {arm.name!r} must be non-empty.",
                        issues,
                        "STUDY",
                    )
                    and assignment.symbol not in grid_variables
                ):
                    issues.error(
                        f"Dose assignment symbol {assignment.symbol!r} in arm {arm.name!r} "
                        "must resolve to a cohort-local grid variable.",
                        section="STUDY",
                    )
                if assignment.symbol == _SYNTHETIC_ROOT_NAME:
                    issues.error(
                        f"Dose assignment symbol {_SYNTHETIC_ROOT_NAME!r} is reserved.",
                        section="STUDY",
                    )
                _validate_no_forbidden_input(
                    assignment.tag,
                    f"Arm {arm.name!r} dose assignment",
                    issues,
                    section="STUDY",
                )
                _validate_no_forbidden_input(
                    assignment.symbol,
                    f"Arm {arm.name!r} dose assignment",
                    issues,
                    section="STUDY",
                )
        _validate_metadata(
            cohort.metadata, f"Cohort {cohort.name!r} metadata", issues, section="STUDY"
        )


def _validate_execution(spec: ExperimentSpec, issues: _Issues) -> None:
    if spec.execution is None:
        issues.error(
            "EXECUTION is required for internal .experimentspec declarations.",
            section="EXECUTION",
        )
        return
    mode = _enum_value(spec.execution.mode)
    if mode not in {ExecutionMode.SIMULATION.value, ExecutionMode.METRICS_ONLY.value}:
        issues.error(
            f"Unsupported execution mode {mode!r}; expected simulation or metrics_only.",
            section="EXECUTION",
        )
    if mode == ExecutionMode.METRICS_ONLY.value and spec.version not in _METRICS_VERSIONS:
        issues.error(
            "EXECUTION mode metrics_only is part of the .experimentspec VERSION: 1.0 contract.",
            section="EXECUTION",
        )
    engine = _enum_value(spec.execution.engine)
    if engine != ExperimentEngine.LIN.value:
        if engine == "modelica":
            message = (
                "Execution engine 'modelica' is reserved for future .experimentspec "
                "extensions and is not supported."
            )
        else:
            message = f"Execution engine {engine!r} is not supported in .experimentspec V1.0."
        issues.error(message, section="EXECUTION")
    _require_nonempty(
        spec.execution.backend, "Execution backend must be non-empty.", issues, "EXECUTION"
    )
    if spec.execution.group_by is not None and spec.execution.group_by not in _SUPPORTED_GROUP_BY:
        issues.error(
            f"Unsupported group_by {spec.execution.group_by!r}; supported value is regimen.",
            section="EXECUTION",
        )
    if spec.execution.compile_inputs_from not in _SUPPORTED_COMPILE_INPUTS_FROM:
        issues.error(
            f"Unsupported compile_inputs_from {spec.execution.compile_inputs_from!r}; "
            "supported value is dose_events.",
            section="EXECUTION",
        )
    if not isinstance(spec.execution.return_params, bool):
        issues.error("Execution return_params must be boolean.", section="EXECUTION")


def _validate_metrics_only_mode(spec: ExperimentSpec, issues: _Issues) -> None:
    if not _is_metrics_only(spec):
        return
    if not spec.metrics:
        issues.error("EXECUTION mode metrics_only requires a METRICS block.", section="METRICS")
        return
    if _enum_value(spec.model.kind) in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
        issues.error(
            "metrics_only execution requires source=model matrix/LTI metrics and a "
            "linear/LTI model with accessible matrices.",
            section="EXECUTION",
        )
    for metric in spec.metrics:
        kind = _enum_value(metric.kind)
        source_type = _enum_value(metric.source.source_type)
        if kind not in _MATRIX_METRIC_KINDS or source_type != MetricSourceKind.MODEL.value:
            issues.error(
                "metrics_only execution requires source=model matrix/LTI metrics and a "
                "linear/LTI model with accessible matrices.",
                section="METRICS",
            )


def _validate_outputs(spec: ExperimentSpec, issues: _Issues) -> set[str] | None:
    outputs = spec.outputs
    if outputs is None:
        return None
    _require_nonempty(
        outputs.sample_policy, "Output sample policy must be non-empty.", issues, "OUTPUTS"
    )
    names: set[str] = set()
    for variable in outputs.variables:
        if _require_nonempty(
            variable.name, "Output variable name must be non-empty.", issues, "OUTPUTS"
        ):
            _check_duplicate(variable.name, names, "output variable", issues, "OUTPUTS")
        if _enum_value(variable.source_kind) not in {
            OutputSourceKind.OBSERVABLE.value,
            OutputSourceKind.STATE.value,
        }:
            issues.error(
                f"Output variable {variable.name!r} has unsupported source kind {variable.source_kind!r}.",
                section="OUTPUTS",
            )
        _require_nonempty(
            variable.source_name,
            f"Output variable {variable.name!r} requires a source name.",
            issues,
            "OUTPUTS",
        )
        if variable.unit is not None:
            _require_nonempty(
                variable.unit,
                f"Output variable {variable.name!r} unit must be non-empty when declared.",
                issues,
                "OUTPUTS",
            )
    return names


def _validate_datasets(
    spec: ExperimentSpec, output_names: set[str] | None, issues: _Issues
) -> tuple[Mapping[str, str], Mapping[str, set[str]]]:
    names: set[str] = set()
    kinds: dict[str, str] = {}
    variable_names: dict[str, set[str]] = {}
    for dataset in spec.datasets:
        if _require_nonempty(dataset.name, "Dataset name must be non-empty.", issues, "DATASETS"):
            _check_duplicate(dataset.name, names, "dataset", issues, "DATASETS")
            _reject_dataset_reserved_name(dataset.name, "Dataset name", issues)
        if dataset.kind not in _SUPPORTED_DATASET_KINDS:
            issues.error(
                f"Dataset {dataset.name!r} has unsupported kind {dataset.kind!r}; "
                f"expected one of {', '.join(sorted(_SUPPORTED_DATASET_KINDS))}.",
                section="DATASETS",
            )
        if dataset.kind == "long" and not dataset.variables:
            issues.error(
                f"Dataset {dataset.name!r} must reference at least one variable.",
                section="DATASETS",
            )
        current_variable_names: set[str] = set()
        for variable in dataset.variables:
            if isinstance(variable, str):
                if (
                    _require_nonempty(
                        variable,
                        f"Dataset {dataset.name!r} contains an empty variable reference.",
                        issues,
                        "DATASETS",
                    )
                    and output_names is not None
                    and variable not in output_names
                ):
                    issues.error(
                        f"Dataset {dataset.name!r} references unknown output variable {variable!r}.",
                        section="DATASETS",
                    )
                continue
            _validate_dataset_variable(dataset.name, variable, current_variable_names, issues)
        variable_names[dataset.name] = current_variable_names or {
            item for item in dataset.variables if isinstance(item, str)
        }
        _require_nonempty(
            dataset.id_from_meta,
            f"Dataset {dataset.name!r} id_from_meta must be non-empty.",
            issues,
            "DATASETS",
        )
        _reject_dataset_reserved_name(dataset.id_from_meta, "Dataset metadata key", issues)
        _reject_dataset_reserved_name(dataset.id_col, "Dataset id_col", issues)
        _reject_dataset_reserved_name(dataset.time_col, "Dataset time_col", issues)
        meta_names: set[str] = set()
        for meta_col in dataset.meta_cols:
            if _require_nonempty(
                meta_col,
                f"Dataset {dataset.name!r} contains an empty metadata column.",
                issues,
                "DATASETS",
            ):
                _check_duplicate(
                    meta_col, meta_names, "dataset metadata column", issues, "DATASETS"
                )
                _reject_dataset_reserved_name(meta_col, "Dataset metadata column", issues)
        dynamic_dataset = spec.model.kind is not None and spec.model.kind.value in {
            "nonlinear",
            "hybrid",
        }
        if dynamic_dataset and dataset.kind == "dynamic_events":
            _validate_dynamic_events_dataset(dataset, issues)
        elif dataset.kind == "dynamic_events":
            issues.error(
                f"Dataset {dataset.name!r} kind 'dynamic_events' requires a nonlinear/hybrid "
                "dynamic model.",
                section="DATASETS",
            )
        allowed_interp = {"linear", "zoh", "none"} if dynamic_dataset else {"linear", "zoh"}
        if dataset.interp not in allowed_interp:
            allowed = "'linear', 'zoh', or 'none'" if dynamic_dataset else "'linear' or 'zoh'"
            issues.error(
                f"Dataset {dataset.name!r} interp must be {allowed}.",
                section="DATASETS",
            )
        elif dynamic_dataset and dataset.interp_explicit and dataset.interp != "linear":
            issues.error(
                f"Dynamic dataset {dataset.name!r} interp must be 'linear' when declared; "
                "zoh and other interpolation modes are not supported for dynamic state/output "
                "datasets.",
                section="DATASETS",
            )
        if (
            not isinstance(dataset.tol, int | float)
            or not math.isfinite(dataset.tol)
            or dataset.tol < 0
        ):
            issues.error(
                f"Dataset {dataset.name!r} tol must be finite and non-negative.",
                section="DATASETS",
            )
        if dataset.sample_times is not None:
            if any(
                not isinstance(value, int | float) or not math.isfinite(value)
                for value in dataset.sample_times
            ):
                issues.error(
                    f"Dataset {dataset.name!r} sample_times must be finite numbers.",
                    section="DATASETS",
                )
            elif any(
                right <= left
                for left, right in zip(dataset.sample_times, dataset.sample_times[1:], strict=False)
            ):
                issues.error(
                    f"Dataset {dataset.name!r} sample_times must be strictly increasing.",
                    section="DATASETS",
                )
        if not isinstance(dataset.include_failed, bool):
            issues.error(
                f"Dataset {dataset.name!r} include_failed must be boolean.", section="DATASETS"
            )
        if not isinstance(dataset.include_dose_events, bool):
            issues.error(
                f"Dataset {dataset.name!r} include_dose_events must be boolean.",
                section="DATASETS",
            )
        for unit_name, unit in (
            ("dose_time_unit", dataset.dose_time_unit),
            ("dose_amount_unit", dataset.dose_amount_unit),
            ("dose_rate_unit", dataset.dose_rate_unit),
        ):
            if unit is not None:
                _require_nonempty(
                    unit,
                    f"Dataset {dataset.name!r} {unit_name} must be non-empty.",
                    issues,
                    "DATASETS",
                )
        if not isinstance(dataset.include_unit_cols, bool):
            issues.error(
                f"Dataset {dataset.name!r} include_unit_cols must be boolean.",
                section="DATASETS",
            )
        for field_name, value in (
            ("include_tag", dataset.include_tag),
            ("expand_addl", dataset.expand_addl),
            ("require_exportable_regimen", dataset.require_exportable_regimen),
        ):
            if not isinstance(value, bool):
                issues.error(
                    f"Dataset {dataset.name!r} {field_name} must be boolean.",
                    section="DATASETS",
                )
        value_column = getattr(dataset, "value_column", "VALUE")
        if value_column not in {"VALUE", "OBS_VALUE"}:
            issues.error(
                f"Dataset {dataset.name!r} value_column must be VALUE or OBS_VALUE.",
                section="DATASETS",
            )
        target_cmt = getattr(dataset, "target_cmt", {})
        if target_cmt:
            for target, cmt in target_cmt.items():
                if not isinstance(target, str) or not target:
                    issues.error(
                        f"Dataset {dataset.name!r} target_cmt contains an empty target.",
                        section="DATASETS",
                    )
                if not isinstance(cmt, int) or isinstance(cmt, bool) or cmt <= 0:
                    issues.error(
                        f"Dataset {dataset.name!r} target_cmt for target {target!r} "
                        "must be a positive integer.",
                        section="DATASETS",
                    )
        for value in (
            dataset.observations,
            getattr(dataset, "events", None),
            dataset.obs_var,
            dataset.conc_var,
        ):
            if value is not None:
                _reject_dataset_reserved_name(value, "Dataset reference", issues)
        if dataset.kind not in {"nonmem_events", "pknca_tables"}:
            unsupported_export_options = []
            if getattr(dataset, "events", None) is not None:
                unsupported_export_options.append("events")
            if value_column != "VALUE":
                unsupported_export_options.append("value_column")
            if target_cmt:
                unsupported_export_options.append("target_cmt")
            if unsupported_export_options:
                issues.error(
                    f"Dataset {dataset.name!r} kind {dataset.kind!r} does not support "
                    f"dynamic export option(s): {', '.join(unsupported_export_options)}.",
                    section="DATASETS",
                )
        elif not dynamic_dataset:
            unsupported_lti_options = []
            if getattr(dataset, "events", None) is not None:
                unsupported_lti_options.append("events")
            if value_column != "VALUE":
                unsupported_lti_options.append("value_column")
            if target_cmt:
                unsupported_lti_options.append("target_cmt")
            if unsupported_lti_options:
                issues.error(
                    f"Dataset {dataset.name!r} kind {dataset.kind!r} supports option(s) "
                    f"{', '.join(unsupported_lti_options)} only for dynamic V0.9 export.",
                    section="DATASETS",
                )
        if dataset.kind in {"nonmem_events", "pknca_tables"}:
            _validate_derived_dataset(dataset, kinds, variable_names, issues)
        kinds[dataset.name] = dataset.kind
    return kinds, variable_names


def _validate_dynamic_events_dataset(dataset: Any, issues: _Issues) -> None:
    if dataset.variables:
        issues.error(
            f"Dataset {dataset.name!r} kind 'dynamic_events' does not accept variables; "
            "it exports expanded dynamic event rows.",
            section="DATASETS",
        )
    if dataset.sample_times is not None:
        issues.error(
            f"Dataset {dataset.name!r} kind 'dynamic_events' does not accept sample_times.",
            section="DATASETS",
        )
    if dataset.interp_explicit:
        issues.error(
            f"Dataset {dataset.name!r} kind 'dynamic_events' does not accept interp.",
            section="DATASETS",
        )
    unsupported = {
        "tol": dataset.tol != 0.0,
        "include_failed": dataset.include_failed,
        "include_dose_events": dataset.include_dose_events,
        "observations": dataset.observations is not None,
        "events": getattr(dataset, "events", None) is not None,
        "obs_var": dataset.obs_var is not None,
        "conc_var": dataset.conc_var is not None,
        "value_column": getattr(dataset, "value_column", "VALUE") != "VALUE",
        "id_col": dataset.id_col != "ID",
        "time_col": dataset.time_col != "TIME",
        "target_cmt": bool(getattr(dataset, "target_cmt", {})),
        "include_tag": not dataset.include_tag,
        "expand_addl": dataset.expand_addl,
        "require_exportable_regimen": not dataset.require_exportable_regimen,
        "dose_time_unit": dataset.dose_time_unit is not None,
        "dose_amount_unit": dataset.dose_amount_unit is not None,
        "dose_rate_unit": dataset.dose_rate_unit is not None,
        "include_unit_cols": not dataset.include_unit_cols,
    }
    fields = tuple(name for name, is_unsupported in unsupported.items() if is_unsupported)
    if fields:
        issues.error(
            f"Dataset {dataset.name!r} kind 'dynamic_events' does not support option(s): "
            f"{', '.join(fields)}.",
            section="DATASETS",
        )


def _validate_derived_dataset(
    dataset: Any,
    kinds: Mapping[str, str],
    variable_names: Mapping[str, set[str]],
    issues: _Issues,
) -> None:
    reference = dataset.observations
    if not reference:
        issues.error(
            f"Dataset {dataset.name!r} kind {dataset.kind!r} requires observations.",
            section="DATASETS",
        )
        return
    if reference not in kinds:
        issues.error(
            f"Dataset {dataset.name!r} references unknown or later observations dataset "
            f"{reference!r}; references must target an earlier declared long dataset.",
            section="DATASETS",
        )
        return
    if kinds[reference] != "long":
        issues.error(
            f"Dataset {dataset.name!r} observations reference {reference!r} must be kind 'long'.",
            section="DATASETS",
        )
    variable = dataset.obs_var if dataset.kind == "nonmem_events" else dataset.conc_var
    field = "obs_var" if dataset.kind == "nonmem_events" else "conc_var"
    if not variable:
        issues.error(
            f"Dataset {dataset.name!r} kind {dataset.kind!r} requires {field}.",
            section="DATASETS",
        )
    elif variable not in variable_names.get(reference, set()):
        issues.error(
            f"Dataset {dataset.name!r} {field} {variable!r} is not a variable of "
            f"observations dataset {reference!r}.",
            section="DATASETS",
        )
    for label, value in (("id_col", dataset.id_col), ("time_col", dataset.time_col)):
        _require_nonempty(
            value,
            f"Dataset {dataset.name!r} {label} must be non-empty.",
            issues,
            "DATASETS",
        )
    if dataset.id_col != "ID":
        issues.error(
            f"Dataset {dataset.name!r} id_col must be 'ID' "
            "because referenced long datasets use the canonical ID column.",
            section="DATASETS",
        )
    if dataset.time_col != "TIME":
        issues.error(
            f"Dataset {dataset.name!r} time_col must be 'TIME' "
            "because referenced long datasets use the canonical TIME column.",
            section="DATASETS",
        )


def _validate_dataset_variable(
    dataset_name: str,
    variable: DatasetVariableDecl,
    names: set[str],
    issues: _Issues,
) -> None:
    if _require_nonempty(
        variable.name,
        f"Dataset {dataset_name!r} variable name must be non-empty.",
        issues,
        "DATASETS",
    ):
        _check_duplicate(variable.name, names, "dataset variable", issues, "DATASETS")
        _reject_dataset_reserved_name(variable.name, "Dataset variable name", issues)
    supported = {item.value for item in DatasetSourceKind}
    source = getattr(variable.source_kind, "value", variable.source_kind)
    if source not in supported:
        issues.error(
            f"Dataset variable {variable.name!r} has unsupported extractor source {source!r}.",
            section="DATASETS",
        )
    if (
        source in {DatasetSourceKind.OUTPUT.value, DatasetSourceKind.STATE.value}
        and len(variable.refs) != 1
    ):
        issues.error(
            f"Dataset variable {variable.name!r} source {source!r} requires exactly one reference.",
            section="DATASETS",
        )
    if source == DatasetSourceKind.STATE_SUM.value and len(variable.refs) < 2:
        issues.error(
            f"Dataset variable {variable.name!r} state_sum requires at least two state references.",
            section="DATASETS",
        )
    for ref in variable.refs:
        _require_nonempty(
            ref,
            f"Dataset variable {variable.name!r} contains an empty reference.",
            issues,
            "DATASETS",
        )
        _reject_dataset_reserved_name(ref, "Dataset extractor reference", issues)


def _validate_metrics(
    spec: ExperimentSpec,
    dataset_kinds: Mapping[str, str],
    dataset_variables: Mapping[str, set[str]],
    issues: _Issues,
) -> None:
    if spec.metrics and spec.version not in _METRICS_VERSIONS:
        issues.error(
            f"METRICS is part of the .experimentspec VERSION: 1.0 contract, "
            f"not VERSION: {spec.version}.",
            section="METRICS",
        )
    names: set[str] = set()
    for metric in spec.metrics:
        if _require_nonempty(metric.name, "Metric name must be non-empty.", issues, "METRICS"):
            _check_duplicate(metric.name, names, "metric", issues, "METRICS")
            _reject_metric_reserved_name(metric.name, "Metric name", issues)
        kind = _enum_value(metric.kind)
        supported = _DATASET_METRIC_KINDS | _MATRIX_METRIC_KINDS | _MOMENT_METRIC_KINDS
        if kind not in supported:
            issues.error(f"Unsupported metric kind {kind!r}.", section="METRICS")
        source = metric.source
        source_type = _enum_value(source.source_type)
        if source_type not in {item.value for item in MetricSourceKind}:
            issues.error(
                f"Metric {metric.name!r} has unsupported source kind {source_type!r}.",
                section="METRICS",
            )
        if source_type in {MetricSourceKind.DATASET.value, MetricSourceKind.ARTIFACT.value}:
            _require_nonempty(
                source.name,
                f"Metric {metric.name!r} source {source_type!r} requires a name.",
                issues,
                "METRICS",
            )
        if source.name is not None:
            _reject_metric_reserved_name(source.name, "Metric source reference", issues)
        _validate_metric_common_fields(metric, issues)
        if kind in _DATASET_METRIC_KINDS:
            _validate_dataset_metric(metric, dataset_kinds, dataset_variables, issues)
        elif kind in _MATRIX_METRIC_KINDS:
            _validate_matrix_metric(metric, issues)
            if _enum_value(spec.model.kind) in {
                ModelKind.NONLINEAR.value,
                ModelKind.HYBRID.value,
            }:
                issues.error(
                    f"Matrix/LTI metric {metric.name!r} requires a linear/LTI model; "
                    "nonlinear/hybrid models are not supported by this metric family.",
                    section="METRICS",
                )
        elif kind in _MOMENT_METRIC_KINDS:
            if _enum_value(spec.model.kind) in {
                ModelKind.NONLINEAR.value,
                ModelKind.HYBRID.value,
            }:
                _validate_dynamic_explicit_dose_moment_metric(
                    metric, dataset_kinds, dataset_variables, issues
                )
            else:
                if kind == MetricKind.MRT_MOMENTS.value:
                    issues.error(
                        f"Metric {metric.name!r} kind 'mrt_moments' is supported only for "
                        "nonlinear/hybrid dynamic experiments with an explicit scalar dose.",
                        section="METRICS",
                    )
                _validate_moment_metric(metric, dataset_kinds, issues)


def _validate_summaries(
    spec: ExperimentSpec,
    issues: _Issues,
) -> None:
    if not spec.summaries:
        return
    if spec.version not in _FULL_CONTRACT_VERSIONS:
        issues.error(
            f"SUMMARIES is part of the .experimentspec VERSION: 1.0 contract, not {spec.version}.",
            section="SUMMARIES",
        )
    names: set[str] = set()
    for summary in spec.summaries:
        if _require_nonempty(
            summary.name,
            "Summary declaration name must be non-empty.",
            issues,
            "SUMMARIES",
        ):
            _check_duplicate(summary.name, names, "summary", issues, "SUMMARIES")
        source_kind = _enum_value(summary.source_kind)
        if source_kind not in {item.value for item in SummarySourceKind}:
            issues.error(
                f"Summary {summary.name!r} has unsupported source kind {source_kind!r}.",
                section="SUMMARIES",
            )
            continue
        _require_nonempty(
            summary.source_name,
            f"Summary {summary.name!r} source name must be non-empty.",
            issues,
            "SUMMARIES",
        )
        if not summary.group_by:
            issues.error(
                f"Summary {summary.name!r} requires non-empty group_by.",
                section="SUMMARIES",
            )
        if not summary.statistics:
            issues.error(
                f"Summary {summary.name!r} requires non-empty statistics.",
                section="SUMMARIES",
            )
        for statistic in summary.statistics:
            statistic_value = _enum_value(statistic)
            if statistic_value not in _SUPPORTED_SUMMARY_STATISTICS:
                issues.error(
                    f"Summary {summary.name!r} has unsupported statistic {statistic_value!r}.",
                    section="SUMMARIES",
                )
        if source_kind == SummarySourceKind.DATASET.value:
            _validate_dataset_summary(summary, issues)
        elif source_kind == SummarySourceKind.METRIC.value:
            _validate_metric_summary(summary, issues)
        _validate_summary_forbidden_inputs(summary, issues)


def _validate_dataset_summary(summary: Any, issues: _Issues) -> None:
    _require_nonempty(
        summary.variable,
        f"Dataset summary {summary.name!r} requires variable.",
        issues,
        "SUMMARIES",
    )
    value_column = summary.value_column or "VALUE"
    if value_column not in _SUPPORTED_SUMMARY_VALUE_COLUMNS:
        issues.error(
            f"Dataset summary {summary.name!r} value_column {value_column!r} is not "
            "supported; expected VALUE or OBS_VALUE.",
            section="SUMMARIES",
        )


def _validate_metric_summary(summary: Any, issues: _Issues) -> None:
    if summary.variable is not None:
        issues.error(
            f"Metric summary {summary.name!r} must not declare variable in V0.8 phase 7.",
            section="SUMMARIES",
        )
    if summary.value_column is not None:
        issues.error(
            f"Metric summary {summary.name!r} must not declare value_column in V0.8 phase 7.",
            section="SUMMARIES",
        )


def _validate_summary_forbidden_inputs(summary: Any, issues: _Issues) -> None:
    values: list[tuple[str, object]] = [
        ("source_name", summary.source_name),
        ("variable", summary.variable),
        ("value_column", summary.value_column),
        *[(f"group_by {index}", value) for index, value in enumerate(summary.group_by)],
        *[(f"statistic {index}", value) for index, value in enumerate(summary.statistics)],
    ]
    for label, value in values:
        if value is not None:
            _validate_no_forbidden_input(
                value,
                f"Summary {summary.name!r} {label}",
                issues,
                section="SUMMARIES",
            )


def _validate_residual_errors(
    spec: ExperimentSpec,
    dataset_kinds: Mapping[str, str],
    dataset_variables: Mapping[str, set[str]],
    issues: _Issues,
) -> None:
    if not spec.residual_errors:
        return
    if spec.version not in _FULL_CONTRACT_VERSIONS:
        issues.error(
            "RESIDUAL_ERROR is part of the .experimentspec VERSION: 1.0 contract, "
            f"not {spec.version}.",
            section="RESIDUAL_ERROR",
        )
    names: set[str] = set()
    for error in spec.residual_errors:
        if _require_nonempty(
            error.name,
            "Residual-error declaration name must be non-empty.",
            issues,
            "RESIDUAL_ERROR",
        ):
            _check_duplicate(error.name, names, "residual error", issues, "RESIDUAL_ERROR")
        dataset = error.applies_to_dataset
        variable = error.applies_to_variable
        _require_nonempty(
            dataset,
            f"Residual-error {error.name!r} applies_to dataset must be non-empty.",
            issues,
            "RESIDUAL_ERROR",
        )
        _require_nonempty(
            variable,
            f"Residual-error {error.name!r} applies_to variable must be non-empty.",
            issues,
            "RESIDUAL_ERROR",
        )
        kind = _enum_value(error.kind)
        if kind not in {item.value for item in ResidualErrorKind}:
            issues.error(
                f"Residual-error {error.name!r} has unsupported kind {kind!r}.",
                section="RESIDUAL_ERROR",
            )
            continue
        if dataset in dataset_kinds:
            if dataset_kinds[dataset] != "long":
                issues.error(
                    f"Residual-error {error.name!r} targets dataset {dataset!r} of kind "
                    f"{dataset_kinds[dataset]!r}; expected kind 'long'.",
                    section="RESIDUAL_ERROR",
                )
            elif variable and variable not in dataset_variables.get(dataset, set()):
                issues.error(
                    f"Residual-error {error.name!r} targets unknown variable {variable!r} "
                    f"in dataset {dataset!r}. Available variables: "
                    f"{_available(tuple(sorted(dataset_variables.get(dataset, set()))))}.",
                    section="RESIDUAL_ERROR",
                )
        _validate_residual_error_kind_requirements(error, kind, issues)
        _validate_residual_error_seed(error, issues)
        for label, value in (
            ("sigma_add", error.sigma_add),
            ("sigma_prop", error.sigma_prop),
            ("sigma_log", error.sigma_log),
            ("seed", error.seed),
        ):
            if value is not None:
                _validate_no_forbidden_input(
                    value,
                    f"Residual-error {error.name!r} {label}",
                    issues,
                    section="RESIDUAL_ERROR",
                )


def _validate_residual_error_kind_requirements(error: Any, kind: str, issues: _Issues) -> None:
    required = {
        ResidualErrorKind.NONE.value: (),
        ResidualErrorKind.ADDITIVE.value: ("sigma_add",),
        ResidualErrorKind.PROPORTIONAL.value: ("sigma_prop",),
        ResidualErrorKind.COMBINED.value: ("sigma_add", "sigma_prop"),
        ResidualErrorKind.LOGNORMAL.value: ("sigma_log",),
    }[kind]
    provided = {
        "sigma_add": error.sigma_add,
        "sigma_prop": error.sigma_prop,
        "sigma_log": error.sigma_log,
    }
    for field_name in required:
        if provided[field_name] is None:
            issues.error(
                f"Residual-error {error.name!r} kind {kind!r} requires {field_name}.",
                section="RESIDUAL_ERROR",
            )
    if kind == ResidualErrorKind.NONE.value:
        extras = tuple(name for name, value in provided.items() if value is not None)
        if extras:
            issues.error(
                f"Residual-error {error.name!r} kind 'none' does not accept sigma field(s): "
                f"{', '.join(extras)}.",
                section="RESIDUAL_ERROR",
            )
    for field_name, value in provided.items():
        if value is None:
            continue
        numeric = _finite_leading_float(value)
        if numeric is None:
            issues.error(
                f"Residual-error {error.name!r} {field_name} must be finite.",
                section="RESIDUAL_ERROR",
            )
        elif numeric < 0.0:
            issues.error(
                f"Residual-error {error.name!r} {field_name} must be non-negative.",
                section="RESIDUAL_ERROR",
            )


def _validate_residual_error_seed(error: Any, issues: _Issues) -> None:
    if error.seed is None:
        return
    if isinstance(error.seed, bool):
        numeric = None
    elif isinstance(error.seed, int):
        numeric = error.seed
    elif isinstance(error.seed, float) and math.isfinite(error.seed) and error.seed.is_integer():
        numeric = int(error.seed)
    elif isinstance(error.seed, str):
        stripped = error.seed.strip()
        numeric = int(stripped) if re.fullmatch(r"[+-]?\d+", stripped) else None
    else:
        numeric = None
    if numeric is None:
        issues.error(
            f"Residual-error {error.name!r} seed must be a finite integer.",
            section="RESIDUAL_ERROR",
        )


def _validate_iov(spec: ExperimentSpec, issues: _Issues) -> None:
    if not spec.occasions and not spec.iov_effects:
        return
    if spec.version not in _FULL_CONTRACT_VERSIONS:
        issues.error(
            "OCCASIONS/IOV are part of the .experimentspec VERSION: 1.0 contract, "
            f"not {spec.version}.",
            section="IOV",
        )
    occasion_names = _validate_occasions(spec, issues)
    _validate_iov_effects(spec, occasion_names, issues)


def _validate_occasions(spec: ExperimentSpec, issues: _Issues) -> set[str]:
    names: set[str] = set()
    for occasion in spec.occasions:
        if _require_nonempty(
            occasion.name,
            "Occasion declaration name must be non-empty.",
            issues,
            "OCCASIONS",
        ):
            _check_duplicate(occasion.name, names, "occasion", issues, "OCCASIONS")
        labels: set[str] = set()
        intervals: list[tuple[float, float, str]] = []
        if not occasion.intervals:
            issues.error(
                f"Occasion {occasion.name!r} requires at least one interval.",
                section="OCCASIONS",
            )
        for interval in occasion.intervals:
            if _require_nonempty(
                interval.label,
                f"Occasion {occasion.name!r} interval label must be non-empty.",
                issues,
                "OCCASIONS",
            ):
                _check_duplicate(
                    interval.label,
                    labels,
                    "occasion interval",
                    issues,
                    "OCCASIONS",
                )
            if interval.unit is None:
                issues.error(
                    f"Occasion {occasion.name!r} interval {interval.label!r} must include "
                    "a time unit.",
                    section="OCCASIONS",
                )
                continue
            start = _time_quantity_magnitude(
                interval.start,
                spec.units.time,
                f"Occasion {occasion.name!r} interval {interval.label!r} start",
                issues,
                section="OCCASIONS",
            )
            end = _time_quantity_magnitude(
                interval.end,
                spec.units.time,
                f"Occasion {occasion.name!r} interval {interval.label!r} end",
                issues,
                section="OCCASIONS",
            )
            if start is None or end is None:
                continue
            if end <= start:
                issues.error(
                    f"Occasion {occasion.name!r} interval {interval.label!r} end must be "
                    "greater than start.",
                    section="OCCASIONS",
                )
            intervals.append((start, end, interval.label))
            _validate_no_forbidden_input(
                interval.start,
                f"Occasion {occasion.name!r} interval {interval.label!r} start",
                issues,
                section="OCCASIONS",
            )
            _validate_no_forbidden_input(
                interval.end,
                f"Occasion {occasion.name!r} interval {interval.label!r} end",
                issues,
                section="OCCASIONS",
            )
        for left, right in zip(
            sorted(intervals, key=lambda item: (item[0], item[1], item[2])),
            sorted(intervals, key=lambda item: (item[0], item[1], item[2]))[1:],
            strict=False,
        ):
            if right[0] < left[1]:
                issues.error(
                    f"Occasion {occasion.name!r} intervals {left[2]!r} and {right[2]!r} overlap.",
                    section="OCCASIONS",
                )
    return names


def _validate_iov_effects(
    spec: ExperimentSpec,
    occasion_names: set[str],
    issues: _Issues,
) -> None:
    names: set[str] = set()
    for effect in spec.iov_effects:
        if _require_nonempty(effect.name, "IOV effect name must be non-empty.", issues, "IOV"):
            _check_duplicate(effect.name, names, "IOV effect", issues, "IOV")
        if effect.occasion not in occasion_names:
            issues.error(
                f"IOV effect {effect.name!r} references unknown occasion {effect.occasion!r}. "
                f"Available occasions: {_available(tuple(sorted(occasion_names)))}.",
                section="IOV",
            )
        if effect.target_kind != "parameter":
            issues.error(
                f"IOV effect {effect.name!r} target kind {effect.target_kind!r} is not "
                "supported; V0.8 phase 5 supports target = parameter <name> only.",
                section="IOV",
            )
        _require_nonempty(
            effect.target_name,
            f"IOV effect {effect.name!r} target parameter must be non-empty.",
            issues,
            "IOV",
        )
        distribution_kind = _enum_value(effect.distribution.kind)
        if distribution_kind != IOVDistributionKind.NORMAL.value.lower():
            issues.error(
                f"IOV effect {effect.name!r} distribution must be Normal.",
                section="IOV",
            )
        _validate_iov_dimensionless_distribution_value(
            effect.name,
            "mean",
            effect.distribution.mean,
            allow_zero=True,
            issues=issues,
        )
        _validate_iov_dimensionless_distribution_value(
            effect.name,
            "sigma",
            effect.distribution.sigma,
            allow_zero=True,
            issues=issues,
        )
        sigma = _finite_leading_float(effect.distribution.sigma)
        if sigma is not None and sigma < 0.0:
            issues.error(
                f"IOV effect {effect.name!r} distribution sigma must be non-negative.",
                section="IOV",
            )
        transform = _enum_value(effect.transform)
        if transform != IOVTransformKind.LOGNORMAL.value:
            issues.error(
                f"IOV effect {effect.name!r} transform must be 'lognormal'.",
                section="IOV",
            )
        _validate_iov_seed(effect, issues)
        for label, value in (
            ("target", effect.target_name),
            ("occasion", effect.occasion),
            ("distribution mean", effect.distribution.mean),
            ("distribution sigma", effect.distribution.sigma),
            ("seed", effect.seed),
            ("metadata", effect.metadata),
        ):
            if value is not None:
                _validate_no_forbidden_input(
                    value,
                    f"IOV effect {effect.name!r} {label}",
                    issues,
                    section="IOV",
                )


def _validate_iov_dimensionless_distribution_value(
    effect_name: str,
    field_name: str,
    value: object,
    *,
    allow_zero: bool,
    issues: _Issues,
) -> None:
    numeric = _finite_leading_float(value)
    if numeric is None:
        issues.error(
            f"IOV effect {effect_name!r} distribution {field_name} must be finite.",
            section="IOV",
        )
        return
    if not allow_zero and numeric <= 0.0:
        issues.error(
            f"IOV effect {effect_name!r} distribution {field_name} must be positive.",
            section="IOV",
        )
    unit = _textual_unit(value)
    if unit:
        issues.error(
            f"IOV effect {effect_name!r} distribution {field_name} must be dimensionless.",
            section="IOV",
        )


def _validate_iov_seed(effect: Any, issues: _Issues) -> None:
    if effect.seed is None:
        return
    if isinstance(effect.seed, bool):
        numeric = None
    elif isinstance(effect.seed, int):
        numeric = effect.seed
    elif isinstance(effect.seed, float) and math.isfinite(effect.seed) and effect.seed.is_integer():
        numeric = int(effect.seed)
    elif isinstance(effect.seed, str):
        stripped = effect.seed.strip()
        numeric = int(stripped) if re.fullmatch(r"[+-]?\d+", stripped) else None
    else:
        numeric = None
    if numeric is None:
        issues.error(
            f"IOV effect {effect.name!r} seed must be a finite integer.",
            section="IOV",
        )


def _validate_metric_common_fields(metric: Any, issues: _Issues) -> None:
    group_names: set[str] = set()
    for group in metric.group_by:
        if _require_nonempty(
            group,
            f"Metric {metric.name!r} group_by entries must be non-empty.",
            issues,
            "METRICS",
        ):
            _check_duplicate(group, group_names, "metric group_by column", issues, "METRICS")
            _reject_metric_reserved_name(group, "Metric group_by column", issues)
    for label, value in (
        ("unit", metric.unit),
        ("label", metric.label),
        ("description", metric.description),
    ):
        if value is None:
            continue
        if not isinstance(value, str):
            issues.error(
                f"Metric {metric.name!r} {label} must be a scalar string.",
                section="METRICS",
            )
            continue
        if label == "unit":
            _require_nonempty(
                value,
                f"Metric {metric.name!r} unit must be non-empty when declared.",
                issues,
                "METRICS",
            )
        _reject_metric_reserved_name(value, f"Metric {label}", issues)
        _validate_no_forbidden_input(
            value, f"Metric {metric.name!r} {label}", issues, section="METRICS"
        )
    _validate_no_forbidden_input(
        metric.options, f"Metric {metric.name!r}", issues, section="METRICS"
    )
    _validate_no_callable(metric.options, f"Metric {metric.name!r}", issues)
    if "value_column" in metric.options:
        issues.error(
            f"Metric {metric.name!r} option 'value_column' is reserved for a future noisy "
            "metric policy and is not supported in V0.8 phase 2.",
            section="METRICS",
        )


def _validate_dataset_metric(
    metric: Any,
    dataset_kinds: Mapping[str, str],
    dataset_variables: Mapping[str, set[str]],
    issues: _Issues,
) -> None:
    if _enum_value(metric.source.source_type) != MetricSourceKind.DATASET.value:
        issues.error(
            f"Metric {metric.name!r} kind {_enum_value(metric.kind)!r} requires source = dataset <name>.",
            section="METRICS",
        )
        return
    dataset_name = metric.source.name
    if dataset_name in dataset_kinds and dataset_kinds[dataset_name] != "long":
        issues.error(
            f"Metric {metric.name!r} dataset source {dataset_name!r} must reference a long dataset.",
            section="METRICS",
        )
    if dataset_name and dataset_kinds and dataset_name not in dataset_kinds:
        issues.error(
            f"Metric {metric.name!r} references unknown dataset {dataset_name!r}.",
            section="METRICS",
        )
    variable = metric.options.get("variable")
    if (
        _require_nonempty(
            variable,
            f"Metric {metric.name!r} requires a variable declaration.",
            issues,
            "METRICS",
        )
        and dataset_name in dataset_variables
    ):
        known = dataset_variables[dataset_name]
        if known and str(variable) not in known:
            issues.error(
                f"Metric {metric.name!r} variable {variable!r} is not a variable of dataset "
                f"{dataset_name!r}.",
                section="METRICS",
            )
    for column in ("time_col", "value_col", "id_col"):
        value = metric.options.get(column)
        if value is not None:
            _require_nonempty(
                value,
                f"Metric {metric.name!r} {column} must be non-empty when declared.",
                issues,
                "METRICS",
            )


def _validate_matrix_metric(metric: Any, issues: _Issues) -> None:
    if _enum_value(metric.source.source_type) != MetricSourceKind.MODEL.value:
        issues.error(
            f"Metric {metric.name!r} kind {_enum_value(metric.kind)!r} requires source = model.",
            section="METRICS",
        )
    variant = metric.options.get("variant")
    if variant is not None and variant not in {"core", "extended"}:
        issues.error(
            f"Metric {metric.name!r} variant must be 'core' or 'extended' when declared.",
            section="METRICS",
        )
    for field_name in ("observable", "input"):
        value = metric.options.get(field_name)
        if value is not None:
            _require_nonempty(
                value,
                f"Metric {metric.name!r} {field_name} must be non-empty when declared.",
                issues,
                "METRICS",
            )


def _validate_moment_metric(
    metric: Any,
    dataset_kinds: Mapping[str, str],
    issues: _Issues,
) -> None:
    kind = _enum_value(metric.kind)
    source_type = _enum_value(metric.source.source_type)
    if source_type not in {MetricSourceKind.DATASET.value, MetricSourceKind.ARTIFACT.value}:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} requires a dataset or artifact source.",
            section="METRICS",
        )
    if (
        source_type == MetricSourceKind.DATASET.value
        and metric.source.name
        and dataset_kinds
        and metric.source.name not in dataset_kinds
    ):
        issues.error(
            f"Metric {metric.name!r} references unknown dataset {metric.source.name!r}.",
            section="METRICS",
        )
    if kind == MetricKind.VCLZ_MOMENTS.value:
        _validate_vclz_moment_metric(metric, issues)
    else:
        concentration = (
            metric.options.get("concentration_variable")
            or metric.options.get("concentration")
            or metric.options.get("variable")
        )
        _require_nonempty(
            concentration,
            f"Metric {metric.name!r} requires a concentration variable declaration.",
            issues,
            "METRICS",
        )
    if kind in {
        MetricKind.CL_MOMENTS.value,
        MetricKind.VSS_MOMENTS.value,
    } and not metric.options.get("dose_artifact"):
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} requires dose_artifact.",
            section="METRICS",
        )
    if kind == MetricKind.VSS_MOMENTS.value and not (
        metric.options.get("route") or metric.options.get("dose_interpretation")
    ):
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} requires route or dose_interpretation "
            "to identify an IV/systemic profile.",
            section="METRICS",
        )
    for field_name in ("dose_source", "dose_artifact", "iv_profile", "ev_profile"):
        value = metric.options.get(field_name)
        if value is not None:
            _require_nonempty(
                value,
                f"Metric {metric.name!r} {field_name} must be non-empty when declared.",
                issues,
                "METRICS",
            )


def _validate_dynamic_explicit_dose_moment_metric(
    metric: Any,
    dataset_kinds: Mapping[str, str],
    dataset_variables: Mapping[str, set[str]],
    issues: _Issues,
) -> None:
    kind = _enum_value(metric.kind)
    if kind in _DYNAMIC_EXPLICIT_VCLZ_METRICS:
        _validate_dynamic_vclz_moment_metric(metric, dataset_kinds, dataset_variables, issues)
        return
    if kind not in _DYNAMIC_EXPLICIT_DOSE_MOMENT_METRICS:
        issues.error(
            f"Moment/profile PK metric {metric.name!r} kind {kind!r} is not supported for "
            "nonlinear/hybrid dynamic experiments in v0.7; supported explicit-dose dynamic "
            "moment metrics are cl_moments, vss_moments, mrt_moments, and vclz_moments.",
            section="METRICS",
        )
        return
    _validate_dataset_metric(metric, dataset_kinds, dataset_variables, issues)
    _validate_dynamic_moment_dose(metric, issues)
    for option_name in sorted(_DYNAMIC_MOMENT_FORBIDDEN_OPTIONS):
        if _metric_option_any(metric, option_name) is not None:
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} option {option_name!r} is not "
                "supported for nonlinear/hybrid dynamic explicit-dose moment metrics.",
                section="METRICS",
            )


def _validate_dynamic_vclz_moment_metric(
    metric: Any,
    dataset_kinds: Mapping[str, str],
    dataset_variables: Mapping[str, set[str]],
    issues: _Issues,
) -> None:
    kind = _enum_value(metric.kind)
    _validate_dataset_metric(metric, dataset_kinds, dataset_variables, issues)
    reference = _metric_dataset_source_option(metric, "reference_source", issues)
    reference_variable = _metric_option_any(metric, "reference_variable")
    _require_nonempty(
        reference,
        f"Metric {metric.name!r} kind 'vclz_moments' requires reference_source = dataset <name>.",
        issues,
        "METRICS",
    )
    if reference and dataset_kinds.get(reference) != "long":
        issues.error(
            f"Metric {metric.name!r} reference_source {reference!r} must reference a long dataset.",
            section="METRICS",
        )
    if reference and reference not in dataset_kinds:
        issues.error(
            f"Metric {metric.name!r} references unknown reference dataset {reference!r}.",
            section="METRICS",
        )
    if (
        _require_nonempty(
            reference_variable,
            f"Metric {metric.name!r} kind 'vclz_moments' requires reference_variable.",
            issues,
            "METRICS",
        )
        and reference in dataset_variables
        and str(reference_variable) not in dataset_variables[reference]
    ):
        issues.error(
            f"Metric {metric.name!r} reference_variable {reference_variable!r} is not a "
            f"variable of dataset {reference!r}.",
            section="METRICS",
        )
    _validate_dynamic_quantity_option(metric, "dose", issues, allow_unitless=False)
    _validate_dynamic_quantity_option(metric, "reference_dose", issues, allow_unitless=False)
    _validate_dynamic_quantity_option(metric, "clz", issues, allow_unitless=False)
    for option_name in ("vss_ref", "depot_effective_dose", "depot_t_abs"):
        if _metric_option_any(metric, option_name) is not None:
            _validate_dynamic_quantity_option(metric, option_name, issues, allow_unitless=False)
    if _metric_option_any(metric, "depot_t_lag") is not None:
        _validate_dynamic_quantity_option(
            metric, "depot_t_lag", issues, allow_unitless=False, allow_zero=True
        )
    if _metric_option_any(metric, "depot_eta") is not None:
        _validate_dynamic_quantity_option(metric, "depot_eta", issues, allow_unitless=True)
    for option_name in sorted(_DYNAMIC_VCLZ_FORBIDDEN_OPTIONS):
        if _metric_option_any(metric, option_name) is not None:
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} option {option_name!r} is not "
                "supported for nonlinear/hybrid dynamic vclz_moments.",
                section="METRICS",
            )
    mode = _metric_option_any(metric, "vss_anchor_mode") or "off"
    if mode not in {"off", "diagnostic", "classify"}:
        issues.error(
            f"Metric {metric.name!r} vss_anchor_mode must be 'off', 'diagnostic', or 'classify'.",
            section="METRICS",
        )
    if mode in {"diagnostic", "classify"} and _metric_option_any(metric, "vss_ref") is None:
        issues.error(
            f"Metric {metric.name!r} kind 'vclz_moments' requires vss_ref when "
            f"vss_anchor_mode = {mode}.",
            section="METRICS",
        )
    depot_shape = _metric_option_any(metric, "depot_shape")
    if depot_shape is not None and depot_shape not in {"bolus", "rectangular", "eta"}:
        issues.error(
            f"Metric {metric.name!r} depot_shape must be 'bolus', 'rectangular', or 'eta'.",
            section="METRICS",
        )
    if _metric_option_any(metric, "depot_effective_dose") is not None and depot_shape is None:
        issues.error(
            f"Metric {metric.name!r} depot_shape must be explicit when "
            "depot_effective_dose is declared.",
            section="METRICS",
        )
    for field_name in ("fallback_to_vss", "enforce_vz_ge_vss", "sensitivity_analysis"):
        value = _metric_option_any(metric, field_name)
        if value is not None and str(value).lower() not in {"true", "false", "yes", "no", "1", "0"}:
            issues.error(
                f"Metric {metric.name!r} {field_name} must be boolean when declared.",
                section="METRICS",
            )


def _metric_dataset_source_option(metric: Any, option_name: str, issues: _Issues) -> str | None:
    value = _metric_option_any(metric, option_name)
    if _is_empty(value):
        return None
    parts = str(value).split()
    if len(parts) != 2 or parts[0] != "dataset" or not parts[1].strip():
        issues.error(
            f"Metric {metric.name!r} {option_name} must use 'dataset <name>' syntax.",
            section="METRICS",
        )
        return None
    return parts[1]


def _validate_dynamic_quantity_option(
    metric: Any,
    option_name: str,
    issues: _Issues,
    *,
    allow_unitless: bool,
    allow_zero: bool = False,
) -> None:
    value = _metric_option_any(metric, option_name)
    if _is_empty(value):
        issues.error(
            f"Metric {metric.name!r} kind {_enum_value(metric.kind)!r} requires explicit "
            f"{option_name}.",
            section="METRICS",
        )
        return
    if not isinstance(value, str):
        issues.error(
            f"Metric {metric.name!r} {option_name} must be a scalar quantity.",
            section="METRICS",
        )
        return
    text = value.strip()
    match = _LEADING_FLOAT.match(text)
    if match is None:
        issues.error(
            f"Metric {metric.name!r} {option_name} must start with a finite numeric magnitude.",
            section="METRICS",
        )
        return
    try:
        magnitude = float(match.group(1))
    except ValueError:
        magnitude = math.nan
    if not math.isfinite(magnitude) or magnitude < 0.0 or (magnitude == 0.0 and not allow_zero):
        sign = "non-negative" if allow_zero else "positive"
        issues.error(
            f"Metric {metric.name!r} {option_name} must be finite and {sign}.",
            section="METRICS",
        )
    unit_text = text[match.end() :].strip()
    if not allow_unitless and not unit_text:
        issues.error(
            f"Metric {metric.name!r} {option_name} must include a unit.",
            section="METRICS",
        )
    if any(token in text for token in ("(", ")", "=", ",")):
        issues.error(
            f"Metric {metric.name!r} {option_name} must be a scalar quantity, not an expression.",
            section="METRICS",
        )


def _validate_dynamic_moment_dose(metric: Any, issues: _Issues) -> None:
    dose = _metric_option_any(metric, "dose")
    if _is_empty(dose):
        issues.error(
            f"Metric {metric.name!r} kind {_enum_value(metric.kind)!r} requires explicit "
            "positive scalar dose with an amount unit.",
            section="METRICS",
        )
        return
    if not isinstance(dose, str):
        issues.error(
            f"Metric {metric.name!r} dose must be declared as a scalar quantity with an "
            "amount unit, for example dose = 10 mg.",
            section="METRICS",
        )
        return
    text = dose.strip()
    match = _LEADING_FLOAT.match(text)
    if match is None:
        issues.error(
            f"Metric {metric.name!r} dose must start with a finite positive numeric "
            "magnitude and include an amount unit.",
            section="METRICS",
        )
        return
    try:
        magnitude = float(match.group(1))
    except ValueError:
        magnitude = math.nan
    if not math.isfinite(magnitude) or magnitude <= 0.0:
        issues.error(
            f"Metric {metric.name!r} dose must be finite and positive.",
            section="METRICS",
        )
    unit_text = text[match.end() :].strip()
    if not unit_text:
        issues.error(
            f"Metric {metric.name!r} dose must include an amount unit.",
            section="METRICS",
        )
    if any(token in text for token in ("(", ")", "=", ",")):
        issues.error(
            f"Metric {metric.name!r} dose must be a scalar quantity, not an expression.",
            section="METRICS",
        )
    for field_name in ("route", "dose_interpretation", "dose_amount_col"):
        value = metric.options.get(field_name)
        if value is not None:
            _require_nonempty(
                value,
                f"Metric {metric.name!r} {field_name} must be non-empty when declared.",
                issues,
                "METRICS",
            )


def _validate_vclz_moment_metric(metric: Any, issues: _Issues) -> None:
    for field_name in ("iv_dataset", "iv_variable", "ev_dataset", "ev_variable", "CLz_source"):
        _require_nonempty(
            _metric_option_any(metric, field_name),
            f"Metric {metric.name!r} kind 'vclz_moments' requires {field_name}.",
            issues,
            "METRICS",
        )
    clz_source = _metric_option_any(metric, "CLz_source")
    if clz_source is not None:
        _validate_metric_source_syntax(metric, "CLz_source", clz_source, issues)
    mode = _metric_option_any(metric, "vss_anchor_mode") or "off"
    if mode not in {"off", "diagnostic", "classify"}:
        issues.error(
            f"Metric {metric.name!r} vss_anchor_mode must be 'off', 'diagnostic', or 'classify'.",
            section="METRICS",
        )
    vss_ref_source = _metric_option_any(metric, "Vss_ref_source")
    if mode in {"diagnostic", "classify"} and not vss_ref_source:
        issues.error(
            f"Metric {metric.name!r} kind 'vclz_moments' requires Vss_ref_source when "
            f"vss_anchor_mode = {mode}.",
            section="METRICS",
        )
    if vss_ref_source is not None:
        _validate_metric_source_syntax(metric, "Vss_ref_source", vss_ref_source, issues)
    for field_name in ("fallback_to_vss", "enforce_vz_ge_vss", "sensitivity_analysis"):
        value = _metric_option_any(metric, field_name)
        if value is not None and str(value).lower() not in {"true", "false", "yes", "no", "1", "0"}:
            issues.error(
                f"Metric {metric.name!r} {field_name} must be boolean when declared.",
                section="METRICS",
            )
    depot_shape = _metric_option_any(metric, "depot_shape")
    if depot_shape is not None and depot_shape not in {"bolus", "rectangular", "eta"}:
        issues.error(
            f"Metric {metric.name!r} depot_shape must be 'bolus', 'rectangular', or 'eta'.",
            section="METRICS",
        )


def _validate_metric_source_syntax(
    metric: Any,
    option_name: str,
    value: Any,
    issues: _Issues,
) -> None:
    parts = str(value).split()
    if len(parts) != 2 or parts[0] != "metric" or not parts[1].strip():
        issues.error(
            f"Metric {metric.name!r} {option_name} must use 'metric <name>' syntax.",
            section="METRICS",
        )


def _metric_option_any(metric: Any, option_name: str) -> Any:
    option_norm = option_name.lower()
    for key, value in metric.options.items():
        if str(key).lower() == option_norm:
            return value
    return None


def _validate_population(spec: ExperimentSpec, issues: _Issues) -> None:
    if (
        spec.covariates or spec.population is not None
    ) and spec.version not in _POPULATION_VERSIONS:
        issues.error(
            "Population and covariate declarations are part of the .experimentspec "
            f"VERSION: 1.0 contract, not {spec.version}.",
            section="POPULATION",
        )

    covariate_names: set[str] = set()
    for covariate in spec.covariates:
        _validate_covariate(covariate, covariate_names, issues)

    population = spec.population
    if population is None:
        return
    if population.sampling is not None:
        if isinstance(population.sampling.n, bool) or not isinstance(population.sampling.n, int):
            issues.error("Population sampling n must be an integer.", section="POPULATION")
        elif population.sampling.n <= 0:
            issues.error("Population sampling n must be a positive integer.", section="POPULATION")
        if isinstance(population.sampling.seed, bool) or not isinstance(
            population.sampling.seed, int
        ):
            issues.error("Population sampling seed must be an integer.", section="POPULATION")

    theta_names: set[str] = set()
    for theta in population.theta:
        if (
            _validate_population_name(theta.name, "Theta", theta_names, issues)
            and theta.name in covariate_names
        ):
            issues.error(
                f"Theta name {theta.name!r} collides with a covariate name.",
                section="POPULATION",
            )
        if _is_empty(theta.value):
            issues.error(f"Theta {theta.name!r} requires a non-empty value.", section="POPULATION")
        if callable(theta.value):
            issues.error(f"Theta {theta.name!r} cannot store a callable.", section="POPULATION")

    population_covariate_names: set[str] = set()
    for source in population.covariates:
        _validate_population_covariate_source(
            source, covariate_names, population_covariate_names, issues
        )
    random_names: set[str] = set()
    for random_effect in population.random_effects:
        for name in random_effect.names:
            if (
                _validate_population_name(name, "Random-effect", random_names, issues)
                and name in covariate_names | theta_names
            ):
                issues.error(
                    f"Random-effect name {name!r} collides with a covariate or theta name.",
                    section="POPULATION",
                )
        _validate_distribution(random_effect.names, random_effect.distribution, issues)

    parameter_names: set[str] = set()
    known_names = covariate_names | theta_names | random_names
    unit_names = _declared_unit_names(spec)
    for parameter in population.parameters:
        _validate_population_name(parameter.name, "Population parameter", parameter_names, issues)
        _validate_population_expression(
            parameter.name,
            parameter.expression,
            known_names,
            unit_names,
            issues,
        )


def _validate_population_covariate_source(
    source: PopulationCovariateDecl,
    declared_names: set[str],
    names: set[str],
    issues: _Issues,
) -> None:
    if (
        _validate_population_name(source.name, "Population covariate", names, issues)
        and source.name not in declared_names
    ):
        issues.error(
            f"Population covariate source {source.name!r} does not resolve to a "
            "COVARIATES declaration.",
            section="POPULATION",
        )
    has_value = source.value is not None
    has_distribution = source.distribution is not None
    if has_value == has_distribution:
        issues.error(
            f"Population covariate source {source.name!r} must declare exactly one fixed "
            "value or distribution.",
            section="POPULATION",
        )
    if callable(source.value):
        issues.error(
            f"Population covariate source {source.name!r} cannot store a callable.",
            section="POPULATION",
        )
    if source.distribution is not None:
        _validate_covariate_distribution(source.name, source.distribution, issues)


def _validate_covariate_distribution(
    name: str, distribution: DistributionDecl, issues: _Issues
) -> None:
    if distribution.kind == DistributionKind.MVNORMAL:
        issues.error(
            f"Population covariate {name!r} cannot use MVNormal; correlated covariates "
            "are not supported.",
            section="POPULATION",
        )
        return
    _require_distribution_args(
        distribution,
        {
            DistributionKind.NORMAL: {"mean", "sd"},
            DistributionKind.LOGNORMAL: {"meanlog", "sdlog"},
            DistributionKind.UNIFORM: {"low", "high"},
            DistributionKind.CATEGORICAL: {"values", "probabilities"},
        }.get(distribution.kind, set()),
        issues,
    )
    if distribution.kind in {DistributionKind.NORMAL, DistributionKind.LOGNORMAL}:
        key = "sd" if distribution.kind == DistributionKind.NORMAL else "sdlog"
        if is_positive_source_quantity(distribution.args.get(key)) is False:
            issues.error(
                f"Population covariate {name!r} {distribution.kind.value} {key} must be positive.",
                section="POPULATION",
            )
    elif distribution.kind == DistributionKind.UNIFORM:
        low = try_parse_leading_float(distribution.args.get("low"))
        high = try_parse_leading_float(distribution.args.get("high"))
        if low is not None and high is not None and high <= low:
            issues.error(
                f"Population covariate {name!r} Uniform high must be greater than low.",
                section="POPULATION",
            )
    elif distribution.kind == DistributionKind.CATEGORICAL:
        _validate_categorical(distribution.args, issues)


def _validate_covariate(covariate: CovariateDecl, names: set[str], issues: _Issues) -> None:
    if (
        _validate_population_name(covariate.name, "Covariate", names, issues)
        and covariate.name == _SYNTHETIC_ROOT_NAME
    ):
        issues.error(
            f"Covariate name {_SYNTHETIC_ROOT_NAME!r} is reserved.",
            section="COVARIATES",
        )
    if covariate.unit is not None:
        _require_nonempty(
            covariate.unit,
            f"Covariate {covariate.name!r} unit must be non-empty when declared.",
            issues,
            "COVARIATES",
        )
    if not isinstance(covariate.required, bool):
        issues.error(
            f"Covariate {covariate.name!r} required must be boolean.",
            section="COVARIATES",
        )
    if (
        covariate.default is not None
        and covariate.unit
        and (
            isinstance(covariate.default, int | float)
            or (
                isinstance(covariate.default, str)
                and try_parse_leading_float(covariate.default) is not None
                and not _LEADING_FLOAT.sub("", covariate.default, count=1).strip()
            )
        )
    ):
        issues.error(
            f"Covariate {covariate.name!r} default must carry declared unit {covariate.unit!r}.",
            section="COVARIATES",
        )


def _validate_population_name(name: str, label: str, names: set[str], issues: _Issues) -> bool:
    if not _require_nonempty(name, f"{label} name must be non-empty.", issues, "POPULATION"):
        return False
    if not _IDENTIFIER.fullmatch(name):
        issues.error(f"{label} name {name!r} must be an identifier.", section="POPULATION")
        return False
    _check_duplicate(name, names, label.lower(), issues, "POPULATION")
    return True


def _validate_distribution(
    names: tuple[str, ...], distribution: DistributionDecl, issues: _Issues
) -> None:
    kind = distribution.kind
    args = distribution.args
    if kind == DistributionKind.MVNORMAL:
        if len(names) < 2:
            issues.error(
                "MVNormal must attach to at least two random effects.",
                section="POPULATION",
            )
        _require_distribution_args(distribution, {"mean", "covariance"}, issues)
        _validate_mvnormal(len(names), args, issues)
        return
    if len(names) != 1:
        issues.error(
            f"Scalar distribution {_enum_value(kind)!r} must attach to exactly one random effect.",
            section="POPULATION",
        )
    if kind == DistributionKind.NORMAL:
        _require_distribution_args(distribution, {"mean", "sd"}, issues)
        _require_positive_distribution_arg(args.get("sd"), "Normal sd", issues)
    elif kind == DistributionKind.LOGNORMAL:
        _require_distribution_args(distribution, {"meanlog", "sdlog"}, issues)
        _require_positive_distribution_arg(args.get("sdlog"), "LogNormal sdlog", issues)
    elif kind == DistributionKind.UNIFORM:
        _require_distribution_args(distribution, {"low", "high"}, issues)
        low = _finite_number(args.get("low"))
        high = _finite_number(args.get("high"))
        if low is None or high is None:
            issues.error("Uniform low and high must be finite numbers.", section="POPULATION")
        elif high <= low:
            issues.error("Uniform high must be greater than low.", section="POPULATION")
    elif kind == DistributionKind.CATEGORICAL:
        _require_distribution_args(distribution, {"values", "probabilities"}, issues)
        _validate_categorical(args, issues)
    else:
        issues.error(f"Unsupported distribution kind {kind!r}.", section="POPULATION")


def _require_distribution_args(
    distribution: DistributionDecl, expected: set[str], issues: _Issues
) -> None:
    actual = set(distribution.args)
    missing = sorted(expected - actual)
    unknown = sorted(actual - expected)
    if missing:
        issues.error(
            f"Distribution {distribution.kind.value} is missing argument(s): {', '.join(missing)}.",
            section="POPULATION",
        )
    if unknown:
        issues.error(
            f"Distribution {distribution.kind.value} has unknown argument(s): {', '.join(unknown)}.",
            section="POPULATION",
        )


def _require_positive_distribution_arg(value: object, label: str, issues: _Issues) -> None:
    numeric = _finite_number(value)
    if numeric is None or numeric <= 0:
        issues.error(f"{label} must be a finite positive number.", section="POPULATION")


def _validate_categorical(args: Mapping[str, object], issues: _Issues) -> None:
    values = _sequence(args.get("values"))
    probabilities = _sequence(args.get("probabilities"))
    if not values:
        issues.error("Categorical values must be non-empty.", section="POPULATION")
    if len(values) != len(probabilities):
        issues.error(
            "Categorical probabilities must have the same length as values.",
            section="POPULATION",
        )
        return
    numeric = tuple(_finite_number(item) for item in probabilities)
    if any(item is None or item < 0 for item in numeric):
        issues.error(
            "Categorical probabilities must be finite and non-negative.",
            section="POPULATION",
        )
    elif not math.isclose(sum(item for item in numeric if item is not None), 1.0, abs_tol=1e-9):
        issues.error("Categorical probabilities must sum to 1.", section="POPULATION")


def _validate_mvnormal(dimension: int, args: Mapping[str, object], issues: _Issues) -> None:
    mean = _sequence(args.get("mean"))
    covariance = _sequence(args.get("covariance"))
    if len(mean) != dimension:
        issues.error(
            f"MVNormal mean dimension {len(mean)} does not match {dimension} random effects.",
            section="POPULATION",
        )
    elif any(_finite_number(value) is None for value in mean):
        issues.error("MVNormal mean must contain finite numbers.", section="POPULATION")
    rows = tuple(_sequence(row) for row in covariance)
    if len(rows) != dimension or any(len(row) != dimension for row in rows):
        issues.error(
            f"MVNormal covariance must be a {dimension}x{dimension} square matrix.",
            section="POPULATION",
        )
        return
    numeric_rows = tuple(tuple(_finite_number(value) for value in row) for row in rows)
    if any(value is None for row in numeric_rows for value in row):
        issues.error("MVNormal covariance must contain finite numbers.", section="POPULATION")
        return
    matrix = tuple(tuple(float(value) for value in row) for row in numeric_rows)
    if any(
        not math.isclose(matrix[i][j], matrix[j][i], abs_tol=1e-12)
        for i in range(dimension)
        for j in range(i + 1, dimension)
    ):
        issues.error("MVNormal covariance must be symmetric.", section="POPULATION")
        return
    if not _is_positive_semidefinite(matrix):
        issues.error("MVNormal covariance must be positive semidefinite.", section="POPULATION")


def _is_positive_semidefinite(matrix: tuple[tuple[float, ...], ...]) -> bool:
    tolerance = 1e-12
    size = len(matrix)
    lower = [[0.0] * size for _ in range(size)]
    for row in range(size):
        for column in range(row + 1):
            residual = matrix[row][column] - sum(
                lower[row][k] * lower[column][k] for k in range(column)
            )
            if row == column:
                if residual < -tolerance:
                    return False
                lower[row][column] = math.sqrt(max(0.0, residual))
            elif lower[column][column] > tolerance:
                lower[row][column] = residual / lower[column][column]
            elif abs(residual) > tolerance:
                return False
    return True


def _validate_population_expression(
    parameter_name: str,
    expression: ExpressionDecl,
    known_names: set[str],
    unit_names: set[str],
    issues: _Issues,
) -> None:
    source = expression.source
    if not source.strip():
        issues.error(
            f"Population parameter {parameter_name!r} expression must be non-empty.",
            section="POPULATION",
        )
        return
    if _FORBIDDEN_INPUT.search(source) or not _EXPRESSION_CHARS.fullmatch(source):
        issues.error(
            f"Population parameter {parameter_name!r} expression contains unsupported syntax.",
            section="POPULATION",
        )
    if source.count("(") != source.count(")"):
        issues.error(
            f"Population parameter {parameter_name!r} expression has unbalanced parentheses.",
            section="POPULATION",
        )
    calls = set(_EXPRESSION_CALL.findall(source))
    for function in sorted(calls - _ALLOWED_EXPRESSION_FUNCTIONS):
        issues.error(
            f"Population parameter {parameter_name!r} uses disallowed function {function!r}.",
            section="POPULATION",
        )
    try:
        references = set(iter_symbols(parse_expr(source.replace("^", "**"))))
    except ExperimentSpecExpressionError as exc:
        issues.error(
            f"Population parameter {parameter_name!r} expression contains unsupported syntax: {exc}",
            section="POPULATION",
        )
        references = set(expression.referenced_names) or set(_EXPRESSION_NAME.findall(source))
    unknown = references - known_names - unit_names - _ALLOWED_EXPRESSION_FUNCTIONS
    if unknown:
        issues.error(
            f"Population parameter {parameter_name!r} references unknown name(s): "
            f"{', '.join(sorted(unknown))}.",
            section="POPULATION",
        )


def _declared_unit_names(spec: ExperimentSpec) -> set[str]:
    sources: list[object] = [
        spec.units.time,
        spec.units.amount,
        spec.units.input,
        spec.units.volume,
        spec.units.concentration,
        *(covariate.unit for covariate in spec.covariates),
    ]
    if spec.population is not None:
        sources.extend(theta.value for theta in spec.population.theta)
    return {
        name
        for source in sources
        if isinstance(source, str)
        for name in _EXPRESSION_NAME.findall(_LEADING_FLOAT.sub("", source, count=1))
    }


def _sequence(value: object) -> tuple[object, ...]:
    return tuple(value) if isinstance(value, tuple | list) else ()


def _finite_number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    numeric = float(value)
    return numeric if math.isfinite(numeric) else None


def _reject_dataset_reserved_name(value: object, label: str, issues: _Issues) -> None:
    if value == _SYNTHETIC_ROOT_NAME:
        issues.error(
            f"{label} {_SYNTHETIC_ROOT_NAME!r} is reserved for the internal synthetic root.",
            section="DATASETS",
        )


def _reject_metric_reserved_name(value: object, label: str, issues: _Issues) -> None:
    if value == _SYNTHETIC_ROOT_NAME:
        issues.error(
            f"{label} {_SYNTHETIC_ROOT_NAME!r} is reserved for the internal synthetic root.",
            section="METRICS",
        )


def _validate_metadata(
    metadata: Mapping[object, object], label: str, issues: _Issues, *, section: str
) -> None:
    for key, value in metadata.items():
        _require_nonempty(key, f"{label} key must be non-empty.", issues, section)
        if value is not None and not isinstance(value, _SCALAR_METADATA_TYPES):
            issues.error(
                f"{label} value for {key!r} must be a simple scalar value.", section=section
            )
        _validate_no_forbidden_input(value, label, issues, section=section)


def _validate_no_forbidden_input(
    value: object, label: str, issues: _Issues, *, section: str
) -> None:
    if isinstance(value, str) and _FORBIDDEN_INPUT.search(value):
        issues.error(
            f"{label} contains unsupported free or callable input syntax.", section=section
        )
    elif isinstance(value, Mapping):
        for nested_key, nested_value in value.items():
            _validate_no_forbidden_input(nested_key, label, issues, section=section)
            _validate_no_forbidden_input(nested_value, label, issues, section=section)
    elif isinstance(value, tuple | list):
        for nested_value in value:
            _validate_no_forbidden_input(nested_value, label, issues, section=section)


def _validate_no_callable(value: object, label: str, issues: _Issues) -> None:
    if callable(value):
        issues.error(f"{label} cannot store a callable.", section="METRICS")
    elif isinstance(value, Mapping):
        for nested_key, nested_value in value.items():
            _validate_no_callable(nested_key, label, issues)
            _validate_no_callable(nested_value, label, issues)
    elif isinstance(value, tuple | list):
        for nested_value in value:
            _validate_no_callable(nested_value, label, issues)


def _require_nonempty(value: object, message: str, issues: _Issues, section: str) -> bool:
    if _is_empty(value):
        issues.error(message, section=section)
        return False
    return True


def _is_empty(value: object) -> bool:
    return value is None or isinstance(value, str) and not value.strip()


def _check_duplicate(name: str, names: set[str], kind: str, issues: _Issues, section: str) -> None:
    if name in names:
        issues.error(f"Duplicate {kind} name {name!r}.", section=section)
    names.add(name)


def _same_textual_unit(left: object, right: object) -> bool:
    if not isinstance(left, str) or not isinstance(right, str):
        return True
    left_unit = _LEADING_FLOAT.sub("", left, count=1).strip()
    right_unit = _LEADING_FLOAT.sub("", right, count=1).strip()
    return left_unit == right_unit


def _textual_unit(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return _LEADING_FLOAT.sub("", value, count=1).strip()


def _time_quantity_magnitude(
    value: object,
    target_unit: str,
    label: str,
    issues: _Issues,
    *,
    section: str,
) -> float | None:
    try:
        units = __import__("core.ownSetting.units", fromlist=["ureg"])
        quantity = units.ureg.Quantity(value).to(target_unit)
        numeric = float(quantity.magnitude)
    except Exception:
        issues.error(
            f"{label} must be a finite time quantity compatible with {target_unit!r}.",
            section=section,
        )
        return None
    if not math.isfinite(numeric):
        issues.error(f"{label} must be finite.", section=section)
        return None
    return numeric


def _enum_value(value: object) -> str:
    return str(getattr(value, "value", value)).lower()


def _available(names: tuple[str, ...]) -> str:
    return ", ".join(names) if names else "<none>"


def _is_metrics_only(spec: ExperimentSpec) -> bool:
    if spec.execution is None:
        return False
    return _enum_value(spec.execution.mode) == ExecutionMode.METRICS_ONLY.value


def _is_dynamic_model_spec(spec: ExperimentSpec) -> bool:
    if spec.model is None:
        return False
    return spec.version in _FULL_CONTRACT_VERSIONS and _enum_value(spec.model.kind) in {
        ModelKind.NONLINEAR.value,
        ModelKind.HYBRID.value,
    }


def _uses_dynamic_regimen_syntax(spec: ExperimentSpec) -> bool:
    if _is_dynamic_model_spec(spec):
        return True
    if spec.version not in _FULL_CONTRACT_VERSIONS or spec.model.kind is not None:
        return False
    return any(
        event.target_state is not None or event.input is not None
        for regimen in spec.regimens
        for event in regimen.events
    )


def _allows_empty_dynamic_regimen(spec: ExperimentSpec) -> bool:
    return _is_dynamic_model_spec(spec)


__all__ = [
    "ValidationReport",
    "raise_for_invalid_experiment_spec",
    "validate_experiment_spec",
]

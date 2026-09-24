"""Lazy model resolution and model-bound validation for ``.experimentspec``."""

from __future__ import annotations

import importlib
import math
from collections.abc import Mapping
from dataclasses import dataclass, fields, is_dataclass
from types import MappingProxyType
from typing import Any

from .diagnostics import (
    DiagnosticSeverity,
    ExperimentSpecDiagnostic,
    ExperimentSpecValidationError,
    SourceLocation,
    SourceSpan,
)
from .ir import (
    DatasetSourceKind,
    DatasetVariableDecl,
    DoseEventKind,
    DynamicInputKind,
    ExperimentSpec,
    ExternalBackendKind,
    MetricDecl,
    MetricKind,
    MetricSourceKind,
    ModelKind,
    OutputSourceKind,
    ResidualErrorKind,
    SummarySourceKind,
    TimeGridKind,
)
from .model_resolution import (
    ModelResolution,
    ModelResolutionError,
    resolve_experiment_model_module,
)
from .validator import ValidationReport, validate_experiment_spec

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
_ARTIFACT_DATASET_KINDS = {"dose_events", "dynamic_events", "nonmem_events", "pknca_tables"}
_LONG_DATASET_COLUMNS = {"CASE_IDX", "ID", "TIME", "VAR", "VALUE", "UNIT", "LABEL"}
_METRIC_RESULT_COLUMNS = {"metric", "kind", "value", "unit"}
_FULL_CONTRACT_VERSIONS = {"1.0"}


@dataclass(frozen=True)
class ResolvedModelContract:
    """Immutable source-relevant contract inspected from a referenced model."""

    module: str
    factory: str
    variant: str | None
    model_name: str | None
    model_kind: str
    model_type: str
    lin_compatible: bool
    state_names: tuple[str, ...]
    input_names: tuple[str, ...]
    output_names: tuple[str, ...]
    observable_names: tuple[str, ...]
    parameter_names: tuple[str, ...]
    meta: Mapping[str, Any]
    resolution: ModelResolution | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "state_names", tuple(self.state_names))
        object.__setattr__(self, "input_names", tuple(self.input_names))
        object.__setattr__(self, "output_names", tuple(self.output_names))
        object.__setattr__(self, "observable_names", tuple(self.observable_names))
        object.__setattr__(self, "parameter_names", tuple(self.parameter_names))
        object.__setattr__(self, "meta", MappingProxyType(dict(self.meta)))


@dataclass(frozen=True)
class ModelBindingReport:
    """Combined static and model-bound validation result."""

    static_report: ValidationReport
    issues: tuple[ExperimentSpecDiagnostic, ...] = ()
    contract: ResolvedModelContract | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "issues", tuple(self.issues))

    @property
    def errors(self) -> tuple[ExperimentSpecDiagnostic, ...]:
        return self.static_report.errors + tuple(
            issue for issue in self.issues if issue.severity is DiagnosticSeverity.ERROR
        )

    @property
    def warnings(self) -> tuple[ExperimentSpecDiagnostic, ...]:
        return self.static_report.warnings + tuple(
            issue for issue in self.issues if issue.severity is DiagnosticSeverity.WARNING
        )

    @property
    def infos(self) -> tuple[ExperimentSpecDiagnostic, ...]:
        return self.static_report.infos + tuple(
            issue for issue in self.issues if issue.severity is DiagnosticSeverity.INFO
        )

    @property
    def ok(self) -> bool:
        return not self.errors


class _Issues:
    def __init__(self, source_name: str | None) -> None:
        self.source_name = source_name
        self.items: list[ExperimentSpecDiagnostic] = []

    def error(self, message: str, *, section: str) -> None:
        self._add(DiagnosticSeverity.ERROR, message, section)

    def warning(self, message: str, *, section: str) -> None:
        self._add(DiagnosticSeverity.WARNING, message, section)

    def _add(self, severity: DiagnosticSeverity, message: str, section: str) -> None:
        self.items.append(
            ExperimentSpecDiagnostic(
                severity=severity,
                message=message,
                span=SourceSpan(SourceLocation(1, 1, self.source_name)),
                section=section,
            )
        )


def resolve_model_contract(spec: ExperimentSpec) -> ResolvedModelContract:
    """Import, instantiate, and inspect the model referenced by ``spec``.

    ``model.build()`` is called only for LinModel-compatible objects because
    variant-specific names and observables are stored in deterministic matrix
    metadata by generated LTI models.
    """

    issues = _Issues(spec.source_name)
    contract = _try_resolve_model_contract(spec, issues)
    if contract is None:
        raise ExperimentSpecValidationError(
            "Could not resolve experiment model contract.",
            diagnostics=tuple(issues.items),
        )
    return contract


def validate_experiment_spec_model_bound(spec: ExperimentSpec) -> ModelBindingReport:
    """Run static validation, then resolve and validate the referenced model."""

    static_report = validate_experiment_spec(spec)
    if not static_report.ok:
        return ModelBindingReport(static_report=static_report)

    issues = _Issues(spec.source_name)
    if spec.external is not None:
        _validate_external_bound_contract(spec, issues)
        return ModelBindingReport(
            static_report=static_report,
            issues=tuple(issues.items),
            contract=None,
        )

    contract = _try_resolve_model_contract(spec, issues)
    if contract is not None:
        _validate_bound_contract(spec, contract, issues)
    return ModelBindingReport(
        static_report=static_report,
        issues=tuple(issues.items),
        contract=contract,
    )


def _validate_external_bound_contract(spec: ExperimentSpec, issues: _Issues) -> None:
    external = spec.external
    if external is None:
        return
    model_knowledge = _resolve_external_model_knowledge(external, issues)
    if model_knowledge is not None:
        _validate_external_variables_against_model_knowledge(
            external,
            model_knowledge,
            issues,
        )
        _validate_external_runtime_against_model_knowledge(
            external,
            model_knowledge,
            issues,
        )
        _validate_external_trajectories_against_model_knowledge(
            external,
            model_knowledge,
            issues,
        )
    if not external.input_trajectories:
        return
    if external.model.backend is not ExternalBackendKind.OPENMODELICA:
        issues.error(
            "EXTERNAL_INPUT_TRAJECTORIES currently require an OpenModelica wrapper spec.",
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )
        return
    try:
        from core.models_mo.om_wrapper_registry import (
            OMWrapperRegistryError,
            default_om_wrapper_registry,
        )

        registry = default_om_wrapper_registry()
    except Exception as exc:
        issues.error(
            f"Could not load Direct OM wrapper registry: {exc}",
            section="EXTERNAL_INPUT_TRAJECTORIES",
        )
        return

    for trajectory in external.input_trajectories:
        if not trajectory.wrapper_spec_id:
            issues.error(
                f"External input trajectory {trajectory.target!r} requires wrapper_spec_id "
                "before model-bound validation.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
            continue
        try:
            wrapper_spec = registry.require(trajectory.wrapper_spec_id)
        except OMWrapperRegistryError as exc:
            issues.error(
                f"External input trajectory {trajectory.target!r} references unknown "
                f"wrapper_spec_id {trajectory.wrapper_spec_id!r}: {exc}",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
            continue
        if wrapper_spec.binding_kind == "unsupported":
            detail = (
                f": {wrapper_spec.diagnostic}" if wrapper_spec.diagnostic is not None else ""
            )
            issues.error(
                f"External input trajectory {trajectory.target!r} targets an unsupported "
                f"dynamic wrapper contract{detail}",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
            continue
        if wrapper_spec.binding_kind != "explicit_table_file_wrapper":
            issues.error(
                f"External input trajectory {trajectory.target!r} requires an explicit "
                "table-file wrapper spec, not a scalar parameter override spec.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
            continue
        if (
            external.model.model_class is not None
            and wrapper_spec.simulated_modelica_class is not None
            and external.model.model_class != wrapper_spec.simulated_modelica_class
        ):
            issues.error(
                f"External input trajectory {trajectory.target!r} wrapper spec "
                f"{wrapper_spec.spec_id!r} simulates "
                f"{wrapper_spec.simulated_modelica_class!r}, but EXTERNAL_MODEL declares "
                f"{external.model.model_class!r}.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        known_targets = {
            value
            for value in (wrapper_spec.target_input, wrapper_spec.table_name)
            if value is not None
        }
        if known_targets and trajectory.target not in known_targets:
            issues.error(
                f"External input trajectory target {trajectory.target!r} is not known "
                f"to wrapper spec {wrapper_spec.spec_id!r}. Expected one of: "
                f"{', '.join(sorted(known_targets))}.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        if wrapper_spec.interpolation != trajectory.interpolation:
            issues.error(
                f"External input trajectory {trajectory.target!r} interpolation "
                f"{trajectory.interpolation!r} does not match wrapper spec "
                f"{wrapper_spec.spec_id!r} interpolation {wrapper_spec.interpolation!r}.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        if wrapper_spec.extrapolation != trajectory.extrapolation:
            issues.error(
                f"External input trajectory {trajectory.target!r} extrapolation "
                f"{trajectory.extrapolation!r} does not match wrapper spec "
                f"{wrapper_spec.spec_id!r} extrapolation {wrapper_spec.extrapolation!r}.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )


def _resolve_external_model_knowledge(
    external: Any,
    issues: _Issues,
) -> Any | None:
    model = external.model
    if model.model_knowledge_id is not None and model.backend is not ExternalBackendKind.OPENMODELICA:
        issues.error(
            "EXTERNAL_MODEL model_knowledge_id is only supported for OpenModelica/direct OM "
            "external specs.",
            section="EXTERNAL_MODEL",
        )
        return None
    if model.backend is not ExternalBackendKind.OPENMODELICA:
        return None
    try:
        from core.models_mo.om_model_knowledge import default_om_model_knowledge_catalog

        catalog = default_om_model_knowledge_catalog()
        if model.model_knowledge_id is not None:
            descriptor = catalog.require(model.model_knowledge_id)
            resolution = "explicit model_knowledge_id"
        elif model.model_class is not None:
            descriptor = catalog.get_by_modelica_class(model.model_class)
            resolution = "model_class lookup"
        else:
            descriptor = None
            resolution = "unresolved"
    except Exception as exc:
        issues.error(
            f"External model knowledge resolution failed: {exc}",
            section="EXTERNAL_MODEL",
        )
        return None
    if descriptor is None:
        return None
    if (
        model.model_class is not None
        and descriptor.modelica_class != model.model_class
    ):
        issues.error(
            f"External model knowledge descriptor {descriptor.descriptor_id!r} describes "
            f"modelica_class {descriptor.modelica_class!r}, but EXTERNAL_MODEL declares "
            f"{model.model_class!r}.",
            section="EXTERNAL_MODEL",
        )
        return None
    return {"descriptor": descriptor, "resolution": resolution}


def _validate_external_variables_against_model_knowledge(
    external: Any,
    model_knowledge: Mapping[str, Any],
    issues: _Issues,
) -> None:
    descriptor = model_knowledge["descriptor"]
    output_roles = {"output", "result"}
    for variable in external.variables:
        known = descriptor.variable(variable.source)
        if known is not None:
            if known.role not in output_roles:
                issues.error(
                    f"External variable {variable.name!r} source {variable.source!r} is "
                    f"known to model knowledge descriptor {descriptor.descriptor_id!r} "
                    f"as role {known.role!r}, not a runtime result/output.",
                    section="EXTERNAL_VARIABLES",
                )
            continue
        diagnostic = descriptor.diagnose_target(variable.source)
        detail = "" if diagnostic is None else f": {diagnostic.diagnostic}"
        issues.error(
            f"External variable {variable.name!r} source {variable.source!r} is not a "
            f"known result/output in model knowledge descriptor "
            f"{descriptor.descriptor_id!r}{detail}",
            section="EXTERNAL_VARIABLES",
        )


def _validate_external_runtime_against_model_knowledge(
    external: Any,
    model_knowledge: Mapping[str, Any],
    issues: _Issues,
) -> None:
    descriptor = model_knowledge["descriptor"]
    explicit_descriptor = external.model.model_knowledge_id is not None
    for target in external.runtime.parameter_overrides:
        _validate_external_override_target(
            target,
            descriptor,
            explicit_descriptor,
            expected_kind="scalar_parameter_override",
            label="parameter override",
            section="EXTERNAL_RUNTIME",
            issues=issues,
        )
    for target in external.runtime.start_value_overrides:
        _validate_external_override_target(
            target,
            descriptor,
            explicit_descriptor,
            expected_kind="start_value_override",
            label="start-value override",
            section="EXTERNAL_RUNTIME",
            issues=issues,
        )


def _validate_external_override_target(
    target: str,
    descriptor: Any,
    explicit_descriptor: bool,
    *,
    expected_kind: str,
    label: str,
    section: str,
    issues: _Issues,
) -> None:
    capability = descriptor.capability_for_target(target)
    if capability is None:
        if explicit_descriptor:
            diagnostic = descriptor.diagnose_target(target)
            detail = "" if diagnostic is None else f": {diagnostic.diagnostic}"
            issues.error(
                f"External {label} {target!r} is not described by model knowledge "
                f"descriptor {descriptor.descriptor_id!r}{detail}",
                section=section,
            )
        return
    if capability.capability_kind == expected_kind and capability.runtime_ready is True:
        return
    reason = capability.diagnostic or (
        f"capability kind {capability.capability_kind!r} with binding family "
        f"{capability.binding_family!r} is not a {label} binding"
    )
    if capability.generated_wrapper_eligible:
        reason = (
            f"{reason}; generated-wrapper eligibility is not automatic "
            "experimentspec binding"
        )
    issues.error(
        f"External {label} {target!r} is not supported by model knowledge "
        f"descriptor {descriptor.descriptor_id!r}: {reason}",
        section=section,
    )


def _validate_external_trajectories_against_model_knowledge(
    external: Any,
    model_knowledge: Mapping[str, Any],
    issues: _Issues,
) -> None:
    descriptor = model_knowledge["descriptor"]
    for trajectory in external.input_trajectories:
        capability = descriptor.capability_for_target(trajectory.target)
        if capability is None:
            continue
        if capability.capability_kind == "reviewed_generated_wrapper_candidate":
            issues.error(
                f"External input trajectory target {trajectory.target!r} is only "
                "generated-wrapper eligible in model knowledge; generated-wrapper "
                "eligibility is not automatic experimentspec binding.",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )
        elif (
            capability.capability_kind != "explicit_table_file_wrapper"
            and capability.runtime_ready is not True
        ):
            reason = capability.diagnostic or capability.capability_kind
            issues.error(
                f"External input trajectory target {trajectory.target!r} is not a "
                f"runtime-ready wrapper binding in model knowledge descriptor "
                f"{descriptor.descriptor_id!r}: {reason}",
                section="EXTERNAL_INPUT_TRAJECTORIES",
            )


def raise_for_invalid_experiment_spec_model_bound(spec: ExperimentSpec) -> None:
    """Raise when static or model-bound validation reports errors."""

    report = validate_experiment_spec_model_bound(spec)
    if report.ok:
        return
    raise ExperimentSpecValidationError(
        f"Experiment specification has {len(report.errors)} model-bound validation error(s).",
        diagnostics=report.errors,
    )


def _try_resolve_model_contract(
    spec: ExperimentSpec, issues: _Issues
) -> ResolvedModelContract | None:
    try:
        resolved = resolve_experiment_model_module(spec)
    except ModelResolutionError as exc:
        issues.error(str(exc), section="MODEL")
        return None
    except Exception as exc:
        issues.error(
            f"Could not import model module {spec.model.module!r}: {exc}",
            section="MODEL",
        )
        return None
    module = resolved.module

    if not hasattr(module, spec.model.factory):
        issues.error(
            f"Model factory {spec.model.factory!r} was not found in module {spec.model.module!r}.",
            section="MODEL",
        )
        return None
    factory = getattr(module, spec.model.factory)
    if not callable(factory):
        issues.error(
            f"Model factory attribute {spec.model.factory!r} in module "
            f"{spec.model.module!r} is not callable.",
            section="MODEL",
        )
        return None
    try:
        model = factory()
    except Exception as exc:
        issues.error(
            f"Model factory {spec.model.factory!r} raised while creating the model: {exc}",
            section="MODEL",
        )
        return None

    model_type = f"{type(model).__module__}.{type(model).__qualname__}"
    actual_model_kind = _model_kind(model)
    declared_model_kind = _enum_value(spec.model.kind) if spec.model.kind is not None else None
    if declared_model_kind is not None and declared_model_kind != actual_model_kind:
        issues.error(
            f"MODEL kind {declared_model_kind!r} does not match factory result "
            f"{model_type!r}, which is {actual_model_kind!r}.",
            section="MODEL",
        )
        return None
    variant = spec.model.variant
    if actual_model_kind == ModelKind.LINEAR.value and variant is None:
        issues.error(
            "MODEL variant is required for model-bound validation; choose 'extended' or 'core'.",
            section="MODEL",
        )
        return None
    if actual_model_kind == ModelKind.LINEAR.value and variant not in {"extended", "core"}:
        issues.error(
            f"Unsupported model variant {variant!r}; supported variants are 'extended' and 'core'.",
            section="MODEL",
        )
        return None
    if actual_model_kind in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value} and variant:
        issues.error(
            "MODEL variant is not supported for nonlinear/hybrid declarations in "
            ".experimentspec sources; use MODEL kind instead.",
            section="MODEL",
        )
        return None

    parameter_names = _parameter_names(getattr(model, "params", None))
    model_name = _optional_name(getattr(model, "name", None))
    state_names = _names(getattr(model, "state_names", None))
    input_names = _names(getattr(model, "input_names", None))
    output_names = _names(getattr(model, "output_names", None))
    observable_names = output_names
    selected_meta: Mapping[str, Any] = {}

    lin_compatible = _is_lin_model(model)
    if lin_compatible:
        try:
            system = model.build()
        except Exception as exc:
            issues.error(
                f"Model {model_name or model_type!r} could not be built for contract inspection: {exc}",
                section="MODEL",
            )
            return None
        built_meta = system.mats.meta or {}
        if variant == "core":
            core = built_meta.get("core")
            if not isinstance(core, Mapping):
                issues.error(
                    "Variant 'core' was requested, but the model does not expose core metadata.",
                    section="MODEL",
                )
                return None
            selected_meta = core
        else:
            selected_meta = built_meta
        state_names = _names(selected_meta.get("state_names")) or state_names
        input_names = _names(selected_meta.get("input_names")) or input_names
        observable_names = _mapping_names(selected_meta.get("Cs")) or output_names
        output_names = observable_names or output_names
    elif actual_model_kind in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
        requested_outputs = _requested_dynamic_dataset_outputs(spec)
        if output_names or requested_outputs:
            try:
                dynamic_meta = _build_dynamic_metadata(model, actual_model_kind)
            except Exception as exc:
                issues.error(
                    f"Model {model_name or model_type!r} could not be built for dynamic "
                    f"observable contract inspection: {exc}",
                    section="MODEL",
                )
                return None
            selected_meta = dynamic_meta
            output_names = (
                _names(dynamic_meta.get("output_names"))
                or _names(dynamic_meta.get("observable_names"))
                or output_names
            )
            observable_names = _dynamic_evaluator_observable_names(output_names, dynamic_meta)

    return ResolvedModelContract(
        module=spec.model.module,
        factory=spec.model.factory,
        variant=variant,
        model_name=model_name,
        model_kind=actual_model_kind,
        model_type=model_type,
        lin_compatible=lin_compatible,
        state_names=state_names,
        input_names=input_names,
        output_names=output_names,
        observable_names=observable_names,
        parameter_names=parameter_names,
        meta=_metadata_snapshot(selected_meta),
        resolution=resolved.resolution,
    )


def _validate_bound_contract(
    spec: ExperimentSpec, contract: ResolvedModelContract, issues: _Issues
) -> None:
    if contract.model_kind == "unknown":
        issues.error(
            f"Model factory {contract.factory!r} returned unsupported model type "
            f"{contract.model_type!r}; expected linear, nonlinear, or hybrid PyxCybSim model.",
            section="MODEL",
        )
    if spec.version not in _FULL_CONTRACT_VERSIONS and contract.model_kind in {
        ModelKind.NONLINEAR.value,
        ModelKind.HYBRID.value,
    }:
        issues.error(
            "Nonlinear/hybrid model declarations require .experimentspec VERSION: 1.0.",
            section="MODEL",
        )
    if not contract.lin_compatible and (
        contract.model_kind == "unknown" or spec.version not in _FULL_CONTRACT_VERSIONS
    ):
        issues.error(
            f"Execution engine 'lin' requires a LinModel-compatible model, but factory "
            f"{contract.factory!r} returned {contract.model_type!r}.",
            section="EXECUTION",
        )
    if _enum_value(spec.execution.mode) == "metrics_only" and not contract.lin_compatible:
        issues.error(
            "metrics_only execution requires source=model matrix/LTI metrics and a "
            "linear/LTI model with accessible matrices.",
            section="EXECUTION",
        )
    if not contract.state_names:
        issues.error(
            f"Model kind {contract.model_kind!r} does not expose state names.",
            section="MODEL",
        )
    if not contract.input_names:
        issues.error(
            f"Model kind {contract.model_kind!r} does not expose input names.",
            section="MODEL",
        )
    _validate_dynamic_input_binding(spec, contract, issues)
    _validate_dynamic_state_jump_binding(spec, contract, issues)

    available_states = _available(contract.state_names)
    if spec.initial is not None:
        for state_name in spec.initial.values:
            if state_name not in contract.state_names:
                issues.error(
                    f"Initial state {state_name!r} is not a state of variant "
                    f"{contract.variant!r}. Available states: {available_states}.",
                    section="INITIAL",
                )
        if contract.model_kind in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
            missing_states = tuple(
                state_name
                for state_name in contract.state_names
                if state_name not in spec.initial.values
            )
            if missing_states and spec.initial.missing_state_policy != "zero":
                missing = ", ".join(repr(name) for name in missing_states)
                issues.error(
                    "Nonlinear/hybrid runtime contracts require explicit initial values "
                    "for all model states unless model defaults are exposed; missing "
                    f"state(s): {missing}.",
                    section="INITIAL",
                )

    state_set = set(contract.state_names)
    input_set = set(contract.input_names)
    if contract.model_kind in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
        _validate_dynamic_regimen_bindings(spec, contract, issues)
    else:
        for regimen in spec.regimens:
            for event in regimen.events:
                if event.target_state is not None or event.input is not None:
                    issues.error(
                        f"Dose event in regimen {regimen.name!r} uses dynamic "
                        "target_state/input fields, but the resolved model is not "
                        "nonlinear/hybrid.",
                        section="REGIMENS",
                    )
                target = event.target if event.target is not None else event.cmt
                if isinstance(target, int):
                    issues.error(
                        f"Numeric dose target {target!r} in regimen {regimen.name!r} is not "
                        "supported by model-bound validation; use a named state.",
                        section="REGIMENS",
                    )
                elif isinstance(target, str):
                    if target in state_set and target in input_set:
                        issues.error(
                            f"Dose target {target!r} in regimen {regimen.name!r} is ambiguous "
                            "between state and input namespaces.",
                            section="REGIMENS",
                        )
                    elif target not in state_set:
                        issues.error(
                            f"Dose target {target!r} in regimen {regimen.name!r} is not a state "
                            f"of variant {contract.variant!r}. Available states: "
                            f"{available_states}.",
                            section="REGIMENS",
                        )

    if spec.outputs is not None:
        available_observables = _available(contract.observable_names)
        for variable in spec.outputs.variables:
            if variable.source_kind == OutputSourceKind.STATE:
                if variable.source_name not in state_set:
                    issues.error(
                        f"Output variable {variable.name!r} references unknown state "
                        f"{variable.source_name!r}. Available states: {available_states}.",
                        section="OUTPUTS",
                    )
            elif (
                variable.source_kind == OutputSourceKind.OBSERVABLE
                and variable.source_name not in contract.observable_names
            ):
                issues.error(
                    f"Output variable {variable.name!r} references unknown observable "
                    f"{variable.source_name!r}. Available observables: "
                    f"{available_observables}.",
                    section="OUTPUTS",
                )

    available_observables = _available(contract.observable_names)
    for dataset in spec.datasets:
        if contract.model_kind in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
            _validate_dynamic_dataset_binding(dataset, spec, contract, issues)
        for variable in dataset.variables:
            if not isinstance(variable, DatasetVariableDecl):
                continue
            if variable.source_kind in {DatasetSourceKind.STATE, DatasetSourceKind.STATE_SUM}:
                for ref in variable.refs:
                    if ref not in state_set:
                        issues.error(
                            f"Dataset variable {variable.name!r} references unknown state {ref!r}. "
                            f"Available states: {available_states}.",
                            section="DATASETS",
                        )
            elif variable.source_kind == DatasetSourceKind.OUTPUT:
                ref = variable.refs[0] if variable.refs else ""
                if ref not in contract.observable_names:
                    issues.error(
                        f"Dataset variable {variable.name!r} references unknown observable {ref!r}. "
                        f"Available observables: {available_observables}.",
                        section="DATASETS",
                    )

    _validate_parameters_and_grids(spec, contract, issues)
    _validate_population_contract(spec, contract, issues)
    _validate_absolute_dose_assignments(spec, issues)
    _validate_metric_bindings(spec, contract, issues)
    _validate_residual_error_bindings(spec, issues)
    _validate_iov_bindings(spec, contract, issues)
    _validate_summary_bindings(spec, issues)


def _validate_dynamic_input_binding(
    spec: ExperimentSpec, contract: ResolvedModelContract, issues: _Issues
) -> None:
    dynamic_input = spec.dynamic_input
    if dynamic_input is None:
        return
    if contract.model_kind not in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
        issues.error(
            "DYNAMIC_INPUT is supported only for nonlinear/hybrid dynamic execution in "
            ".experimentspec sources.",
            section="DYNAMIC_INPUT",
        )
        return
    if _enum_value(dynamic_input.kind) == DynamicInputKind.INFUSION.value:
        _validate_dynamic_infusion_binding(spec, contract, issues)
        return
    declared_names = tuple(dynamic_input.values.keys())
    unknown = tuple(name for name in declared_names if name not in contract.input_names)
    if unknown:
        issues.error(
            "DYNAMIC_INPUT references unknown model input(s): "
            f"{', '.join(unknown)}. Available inputs: {_available(contract.input_names)}.",
            section="DYNAMIC_INPUT",
        )
    missing = tuple(name for name in contract.input_names if name not in dynamic_input.values)
    if missing:
        issues.error(
            f"DYNAMIC_INPUT must declare all model inputs; missing: {', '.join(missing)}.",
            section="DYNAMIC_INPUT",
        )
    _validate_dynamic_input_units(spec, issues)
    if _enum_value(dynamic_input.kind) != DynamicInputKind.PIECEWISE_CONSTANT.value:
        return
    try:
        time_grid = _declared_time_grid_magnitudes(spec)
        knots = tuple(
            _source_quantity_magnitude(value, spec.units.time, unit=dynamic_input.time_unit)
            for value in dynamic_input.times
        )
    except Exception as exc:
        issues.error(
            f"Could not validate DYNAMIC_INPUT times against TIME grid: {exc}",
            section="DYNAMIC_INPUT",
        )
        return
    if not time_grid:
        return
    start = time_grid[0]
    end = time_grid[-1]
    tolerance = 1e-9 * max(1.0, abs(end - start))
    if any(knot < start - tolerance or knot > end + tolerance for knot in knots):
        issues.error(
            "DYNAMIC_INPUT piecewise_constant times must lie within the experiment TIME domain.",
            section="DYNAMIC_INPUT",
        )
    off_grid = tuple(
        knot for knot in knots if not any(abs(knot - time) <= tolerance for time in time_grid)
    )
    if off_grid:
        issues.error(
            "DYNAMIC_INPUT piecewise_constant times must be present in the simulation TIME grid "
            "for dynamic execution.",
            section="DYNAMIC_INPUT",
        )


def _validate_dynamic_infusion_binding(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    issues: _Issues,
) -> None:
    dynamic_input = spec.dynamic_input
    if dynamic_input is None:
        return
    unknown = tuple(
        event.input for event in dynamic_input.infusions if event.input not in contract.input_names
    )
    if unknown:
        issues.error(
            "DYNAMIC_INPUT infusion references unknown model input(s): "
            f"{', '.join(unknown)}. Available inputs: {_available(contract.input_names)}.",
            section="DYNAMIC_INPUT",
        )
    try:
        time_grid = _declared_time_grid_magnitudes(spec)
    except Exception as exc:
        issues.error(
            f"Could not validate DYNAMIC_INPUT infusion times against TIME grid: {exc}",
            section="DYNAMIC_INPUT",
        )
        return
    if not time_grid:
        return
    start_domain = time_grid[0]
    end_domain = time_grid[-1]
    tolerance = 1e-9 * max(1.0, abs(end_domain - start_domain))
    for event in dynamic_input.infusions:
        try:
            start = _source_quantity_magnitude(event.start, spec.units.time)
            duration = _source_quantity_magnitude(event.duration, spec.units.time)
            rate = (
                _source_quantity_magnitude(event.rate, spec.units.input)
                if event.rate is not None
                else None
            )
            amount = (
                _source_quantity_magnitude(event.amount, spec.units.amount)
                if event.amount is not None
                else None
            )
        except Exception as exc:
            issues.error(
                f"Could not validate DYNAMIC_INPUT infusion {event.name!r} units: {exc}",
                section="DYNAMIC_INPUT",
            )
            continue
        end = start + duration
        if start < start_domain - tolerance or end > end_domain + tolerance:
            issues.error(
                f"DYNAMIC_INPUT infusion {event.name!r} must lie within the experiment "
                "TIME domain.",
                section="DYNAMIC_INPUT",
            )
        boundary_off_grid = tuple(
            value
            for value in (start, end)
            if not any(abs(value - time) <= tolerance for time in time_grid)
        )
        if boundary_off_grid:
            issues.error(
                f"DYNAMIC_INPUT infusion {event.name!r} start/end must be present in "
                "the simulation TIME grid.",
                section="DYNAMIC_INPUT",
            )
        if amount is not None and rate is not None:
            expected = rate * duration
            amount_tolerance = 1e-9 * max(1.0, abs(amount), abs(expected))
            if abs(amount - expected) > amount_tolerance:
                issues.error(
                    f"DYNAMIC_INPUT infusion {event.name!r} amount must equal "
                    "rate * duration after unit conversion.",
                    section="DYNAMIC_INPUT",
                )


def _validate_dynamic_state_jump_binding(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    issues: _Issues,
) -> None:
    if not spec.dynamic_state_jumps:
        return
    if contract.model_kind not in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
        issues.error(
            "DYNAMIC_STATE_JUMPS is supported only for nonlinear/hybrid dynamic execution "
            "in .experimentspec sources.",
            section="DYNAMIC_STATE_JUMPS",
        )
        return
    available_states = _available(contract.state_names)
    unknown = tuple(
        jump.target_state
        for jump in spec.dynamic_state_jumps
        if jump.target_state not in contract.state_names
    )
    if unknown:
        issues.error(
            "DYNAMIC_STATE_JUMPS references unknown model state(s): "
            f"{', '.join(unknown)}. Available states: {available_states}.",
            section="DYNAMIC_STATE_JUMPS",
        )
    try:
        time_grid = _declared_time_grid_magnitudes(spec)
    except Exception as exc:
        issues.error(
            f"Could not validate DYNAMIC_STATE_JUMPS times against TIME grid: {exc}",
            section="DYNAMIC_STATE_JUMPS",
        )
        return
    if not time_grid:
        return
    start_domain = time_grid[0]
    end_domain = time_grid[-1]
    tolerance = 1e-9 * max(1.0, abs(end_domain - start_domain))
    for jump in spec.dynamic_state_jumps:
        try:
            time = _source_quantity_magnitude(jump.time, spec.units.time)
            amount = _source_quantity_magnitude(jump.amount, spec.units.amount)
        except Exception as exc:
            issues.error(
                f"Could not validate DYNAMIC_STATE_JUMPS jump {jump.name!r} units: {exc}",
                section="DYNAMIC_STATE_JUMPS",
            )
            continue
        if amount < 0.0:
            issues.error(
                f"DYNAMIC_STATE_JUMPS jump {jump.name!r} amount must be non-negative.",
                section="DYNAMIC_STATE_JUMPS",
            )
        if time < start_domain - tolerance or time > end_domain + tolerance:
            issues.error(
                f"DYNAMIC_STATE_JUMPS jump {jump.name!r} time must lie within the "
                "experiment TIME domain.",
                section="DYNAMIC_STATE_JUMPS",
            )
        if not any(abs(time - grid_time) <= tolerance for grid_time in time_grid):
            issues.error(
                f"DYNAMIC_STATE_JUMPS jump {jump.name!r} time must be present in the "
                "simulation TIME grid.",
                section="DYNAMIC_STATE_JUMPS",
            )


def _validate_dynamic_input_units(spec: ExperimentSpec, issues: _Issues) -> None:
    dynamic_input = spec.dynamic_input
    if dynamic_input is None:
        return
    for name, value in dynamic_input.values.items():
        unit = dynamic_input.value_units.get(name)
        values = value if isinstance(value, tuple) else (value,)
        for item in values:
            try:
                _source_quantity_magnitude(item, spec.units.input, unit=unit)
            except Exception:
                issues.error(
                    f"DYNAMIC_INPUT value for input {name!r} is not compatible with "
                    f"input unit {spec.units.input!r}.",
                    section="DYNAMIC_INPUT",
                )
                break


def _validate_dynamic_regimen_bindings(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    issues: _Issues,
) -> None:
    available_states = _available(contract.state_names)
    available_inputs = _available(contract.input_names)
    state_set = set(contract.state_names)
    input_set = set(contract.input_names)
    for regimen in spec.regimens:
        for event in regimen.events:
            event_label = event.name if event.name is not None else event.kind.value
            label = f"Regimen {regimen.name!r} event {event_label!r}"
            if event.cmt is not None:
                issues.error(
                    f"{label} declares cmt; nonlinear/hybrid compact regimens require "
                    "explicit target_state for bolus or input for infusion.",
                    section="REGIMENS",
                )
            if event.target is not None:
                issues.error(
                    f"{label} declares target; nonlinear/hybrid compact regimens require "
                    "explicit target_state for bolus or input for infusion.",
                    section="REGIMENS",
                )
            if event.kind == DoseEventKind.BOLUS:
                if event.target_state not in state_set:
                    issues.error(
                        f"{label} references unknown target_state {event.target_state!r}. "
                        f"Available states: {available_states}.",
                        section="REGIMENS",
                    )
                if event.input is not None:
                    issues.error(
                        f"{label} bolus cannot declare input for nonlinear/hybrid compact "
                        "regimens.",
                        section="REGIMENS",
                    )
            elif event.kind == DoseEventKind.INFUSION:
                if event.input not in input_set:
                    issues.error(
                        f"{label} references unknown input {event.input!r}. "
                        f"Available inputs: {available_inputs}.",
                        section="REGIMENS",
                    )
                if event.target_state is not None:
                    issues.error(
                        f"{label} infusion cannot declare target_state for "
                        "nonlinear/hybrid compact regimens.",
                        section="REGIMENS",
                    )


def _validate_dynamic_dataset_binding(
    dataset: Any,
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    issues: _Issues,
) -> None:
    if dataset.kind == "dynamic_events":
        if dataset.variables:
            issues.error(
                f"Dynamic event artifact {dataset.name!r} must not declare variables.",
                section="DATASETS",
            )
        return
    if dataset.kind in {"nonmem_events", "pknca_tables"}:
        _validate_dynamic_export_dataset_binding(dataset, spec, contract, issues)
        return
    if dataset.kind != "long":
        issues.error(
            f"Dynamic dataset {dataset.name!r} has kind {dataset.kind!r}; "
            "dynamic DATASETS support kind = long, kind = dynamic_events, "
            "kind = nonmem_events, or kind = pknca_tables.",
            section="DATASETS",
        )
    for variable in dataset.variables:
        if isinstance(variable, str):
            issues.error(
                f"Dynamic dataset {dataset.name!r} variable {variable!r} must use explicit "
                "state:<name> or output:<name> syntax.",
                section="DATASETS",
            )
            continue
        if variable.source_kind == DatasetSourceKind.OUTPUT:
            ref = variable.refs[0] if variable.refs else variable.name
            if ref not in contract.observable_names:
                issues.error(
                    f"Dynamic observable {ref!r} is not available for dataset extraction "
                    "because the resolved dynamic model exposes no explicit "
                    "observable evaluator for that name.",
                    section="DATASETS",
                )
        elif variable.source_kind != DatasetSourceKind.STATE:
            issues.error(
                f"Dynamic dataset {dataset.name!r} variable {variable.name!r} uses "
                f"{variable.source_kind.value!r}; dynamic datasets support state:<name> "
                "and output:<name> only.",
                section="DATASETS",
            )


def _validate_dynamic_export_dataset_binding(
    dataset: Any,
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    issues: _Issues,
) -> None:
    dataset_by_name = {item.name: item for item in spec.datasets}
    dataset_index = {item.name: index for index, item in enumerate(spec.datasets)}
    residual_targets = {
        (error.applies_to_dataset, error.applies_to_variable) for error in spec.residual_errors
    }
    source = dataset_by_name.get(dataset.observations)
    variable = dataset.obs_var if dataset.kind == "nonmem_events" else dataset.conc_var
    if source is None:
        return
    if source.kind != "long":
        return
    if dataset_index[source.name] >= dataset_index[dataset.name]:
        issues.error(
            f"Dynamic export dataset {dataset.name!r} observations source "
            f"{source.name!r} must be declared earlier.",
            section="DATASETS",
        )
    if variable not in _dataset_variable_names(source):
        return
    event_source_name = getattr(dataset, "events", None)
    if not event_source_name:
        issues.error(
            f"Dynamic export dataset {dataset.name!r} requires events = "
            "<dynamic_events dataset> in V0.9 phase 2.",
            section="DATASETS",
        )
    else:
        event_source = dataset_by_name.get(event_source_name)
        if event_source is None:
            issues.error(
                f"Dynamic export dataset {dataset.name!r} references unknown events "
                f"dataset {event_source_name!r}.",
                section="DATASETS",
            )
        elif event_source.kind != "dynamic_events":
            issues.error(
                f"Dynamic export dataset {dataset.name!r} events source "
                f"{event_source_name!r} must be kind 'dynamic_events'.",
                section="DATASETS",
            )
        elif dataset_index[event_source.name] >= dataset_index[dataset.name]:
            issues.error(
                f"Dynamic export dataset {dataset.name!r} events source "
                f"{event_source.name!r} must be declared earlier.",
                section="DATASETS",
            )
    if (
        getattr(dataset, "value_column", "VALUE") == "OBS_VALUE"
        and (
            source.name,
            str(variable),
        )
        not in residual_targets
    ):
        issues.error(
            f"Dynamic export dataset {dataset.name!r} value_column 'OBS_VALUE' "
            f"requires a matching RESIDUAL_ERROR declaration for dataset "
            f"{source.name!r} variable {variable!r}.",
            section="DATASETS",
        )
    target_cmt = getattr(dataset, "target_cmt", {})
    if dataset.kind == "nonmem_events" and not target_cmt:
        issues.error(
            f"Dynamic NONMEM export dataset {dataset.name!r} requires explicit "
            "target_cmt mapping for dynamic dose rows; CMT is not inferred.",
            section="DATASETS",
        )
    valid_targets = set(contract.state_names) | set(contract.input_names)
    for target in target_cmt:
        if target not in valid_targets:
            issues.error(
                f"Dynamic export dataset {dataset.name!r} target_cmt references "
                f"unknown dynamic target {target!r}. Available targets: "
                f"{_available(tuple(sorted(valid_targets)))}.",
                section="DATASETS",
            )


def _validate_metric_bindings(
    spec: ExperimentSpec, contract: ResolvedModelContract, issues: _Issues
) -> None:
    if not spec.metrics:
        return
    dataset_by_name = {dataset.name: dataset for dataset in spec.datasets}
    dataset_variables = {
        dataset.name: _dataset_variable_names(dataset) for dataset in spec.datasets
    }
    prior_metrics: dict[str, MetricDecl] = {}
    for metric in spec.metrics:
        kind = _enum_value(metric.kind)
        _validate_metric_unit(metric, issues)
        if kind in _DATASET_METRIC_KINDS:
            _validate_dataset_metric_binding(metric, dataset_by_name, dataset_variables, issues)
        elif kind in _MATRIX_METRIC_KINDS:
            _validate_matrix_metric_binding(metric, contract, issues)
        elif kind in _MOMENT_METRIC_KINDS:
            if contract.model_kind in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
                _validate_dynamic_moment_metric_binding(
                    metric, dataset_by_name, dataset_variables, spec, issues
                )
            else:
                _validate_moment_metric_binding(
                    metric, dataset_by_name, dataset_variables, prior_metrics, issues
                )
        prior_metrics[metric.name] = metric


def _validate_residual_error_bindings(spec: ExperimentSpec, issues: _Issues) -> None:
    if not spec.residual_errors:
        return
    dataset_by_name = {dataset.name: dataset for dataset in spec.datasets}
    variable_by_dataset = {
        dataset.name: {
            variable.name: variable
            for variable in dataset.variables
            if isinstance(variable, DatasetVariableDecl)
        }
        for dataset in spec.datasets
    }
    for error in spec.residual_errors:
        dataset = dataset_by_name.get(error.applies_to_dataset)
        if dataset is None:
            issues.error(
                f"Residual-error {error.name!r} references unknown dataset "
                f"{error.applies_to_dataset!r}.",
                section="RESIDUAL_ERROR",
            )
            continue
        if dataset.kind != "long":
            message = (
                "dynamic_events artifacts cannot be targeted by residual error."
                if dataset.kind == "dynamic_events"
                else "expected kind 'long'."
            )
            issues.error(
                f"Residual-error {error.name!r} targets dataset {dataset.name!r} "
                f"of kind {dataset.kind!r}; {message}",
                section="RESIDUAL_ERROR",
            )
            continue
        variable = variable_by_dataset.get(dataset.name, {}).get(error.applies_to_variable)
        if variable is None:
            issues.error(
                f"Residual-error {error.name!r} references unknown variable "
                f"{error.applies_to_variable!r} in dataset {dataset.name!r}.",
                section="RESIDUAL_ERROR",
            )
            continue
        _validate_residual_error_units(spec, error, variable, issues)


def _validate_residual_error_units(
    spec: ExperimentSpec,
    error: Any,
    variable: DatasetVariableDecl,
    issues: _Issues,
) -> None:
    kind = _enum_value(error.kind)
    target_unit = _residual_variable_unit(spec, variable)
    if (
        kind in {ResidualErrorKind.ADDITIVE.value, ResidualErrorKind.COMBINED.value}
        and error.sigma_add is not None
    ):
        if target_unit is None:
            issues.error(
                f"Residual-error {error.name!r} sigma_add requires an explicit unit for "
                f"dataset variable {variable.name!r}.",
                section="RESIDUAL_ERROR",
            )
        else:
            _validate_residual_quantity_convertible(
                error,
                "sigma_add",
                error.sigma_add,
                target_unit=target_unit,
                issues=issues,
                require_dimensionless=False,
            )
    for field_name, value in (("sigma_prop", error.sigma_prop), ("sigma_log", error.sigma_log)):
        if value is not None:
            _validate_residual_quantity_convertible(
                error,
                field_name,
                value,
                target_unit=None,
                issues=issues,
                require_dimensionless=True,
            )


def _residual_variable_unit(spec: ExperimentSpec, variable: DatasetVariableDecl) -> str | None:
    if variable.target_unit:
        return variable.target_unit
    if variable.source_kind is DatasetSourceKind.STATE:
        return spec.units.amount
    return None


def _validate_residual_quantity_convertible(
    error: Any,
    field_name: str,
    value: Any,
    *,
    target_unit: str | None,
    issues: _Issues,
    require_dimensionless: bool,
) -> None:
    units = importlib.import_module("core.ownSetting.units")
    try:
        quantity = units.ureg.Quantity(value)
        dimensionless = bool(getattr(quantity, "dimensionless", False))
        if require_dimensionless:
            if not dimensionless:
                raise ValueError(f"{field_name} must be dimensionless")
            magnitude = float(quantity.magnitude)
        else:
            if dimensionless:
                raise ValueError(f"{field_name} is unitless")
            magnitude = float(quantity.to(units.ureg.parse_units(str(target_unit))).magnitude)
    except Exception as exc:
        expected = "dimensionless" if require_dimensionless else str(target_unit)
        issues.error(
            f"Residual-error {error.name!r} {field_name} {value!r} is not compatible "
            f"with expected unit {expected!r}: {exc}",
            section="RESIDUAL_ERROR",
        )
        return
    if not math.isfinite(magnitude) or magnitude < 0.0:
        issues.error(
            f"Residual-error {error.name!r} {field_name} must be finite and non-negative.",
            section="RESIDUAL_ERROR",
        )


def _validate_iov_bindings(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    issues: _Issues,
) -> None:
    if not spec.iov_effects:
        return
    if not contract.parameter_names:
        issues.error(
            f"Model {contract.module!r} factory {contract.factory!r} variant "
            f"{contract.variant!r} does not expose parameter names required for "
            "IOV target validation.",
            section="IOV",
        )
        return
    parameter_names = set(contract.parameter_names)
    available = _available(contract.parameter_names)
    for effect in spec.iov_effects:
        if effect.target_kind != "parameter":
            continue
        if effect.target_name not in parameter_names:
            issues.error(
                f"IOV effect {effect.name!r} target parameter {effect.target_name!r} "
                f"is not a parameter of model {contract.module!r} factory "
                f"{contract.factory!r} variant {contract.variant!r}. Available "
                f"parameters include: {available}.",
                section="IOV",
            )


def _validate_summary_bindings(spec: ExperimentSpec, issues: _Issues) -> None:
    if not spec.summaries:
        return
    dataset_by_name = {dataset.name: dataset for dataset in spec.datasets}
    dataset_variables = {
        dataset.name: _dataset_variable_names(dataset) for dataset in spec.datasets
    }
    metric_by_name = {metric.name: metric for metric in spec.metrics}
    residual_targets = {
        (error.applies_to_dataset, error.applies_to_variable) for error in spec.residual_errors
    }
    for summary in spec.summaries:
        source_kind = _enum_value(summary.source_kind)
        if source_kind == SummarySourceKind.DATASET.value:
            _validate_dataset_summary_binding(
                summary,
                dataset_by_name,
                dataset_variables,
                residual_targets,
                issues,
            )
        elif source_kind == SummarySourceKind.METRIC.value:
            _validate_metric_summary_binding(summary, metric_by_name, issues)


def _validate_dataset_summary_binding(
    summary: Any,
    dataset_by_name: Mapping[str, Any],
    dataset_variables: Mapping[str, set[str]],
    residual_targets: set[tuple[str, str]],
    issues: _Issues,
) -> None:
    dataset = dataset_by_name.get(summary.source_name)
    if dataset is None:
        issues.error(
            f"Summary {summary.name!r} references unknown dataset {summary.source_name!r}.",
            section="SUMMARIES",
        )
        return
    if dataset.kind != "long":
        message = (
            "dynamic_events artifacts are not valid summary sources in V0.8 phase 7."
            if dataset.kind == "dynamic_events"
            else "expected kind 'long'."
        )
        issues.error(
            f"Summary {summary.name!r} references dataset {dataset.name!r} of kind "
            f"{dataset.kind!r}; {message}",
            section="SUMMARIES",
        )
        return
    variable = summary.variable
    if variable not in dataset_variables.get(dataset.name, set()):
        issues.error(
            f"Summary {summary.name!r} references unknown variable {variable!r} in "
            f"dataset {dataset.name!r}. Available variables: "
            f"{_available(tuple(sorted(dataset_variables.get(dataset.name, set()))))}.",
            section="SUMMARIES",
        )
    available_columns = _dataset_available_columns(dataset)
    for column in summary.group_by:
        if column not in available_columns:
            issues.error(
                f"Summary {summary.name!r} group_by column {column!r} is not a "
                f"statically available column of dataset {dataset.name!r}. Available "
                f"columns: {_available(tuple(sorted(available_columns)))}.",
                section="SUMMARIES",
            )
    if (summary.value_column or "VALUE") == "OBS_VALUE" and (
        dataset.name,
        str(variable),
    ) not in residual_targets:
        issues.error(
            f"Summary {summary.name!r} value_column 'OBS_VALUE' requires a matching "
            f"RESIDUAL_ERROR declaration for dataset {dataset.name!r} variable {variable!r}.",
            section="SUMMARIES",
        )


def _validate_metric_summary_binding(
    summary: Any,
    metric_by_name: Mapping[str, MetricDecl],
    issues: _Issues,
) -> None:
    metric = metric_by_name.get(summary.source_name)
    if metric is None:
        issues.error(
            f"Summary {summary.name!r} references unknown metric {summary.source_name!r}.",
            section="SUMMARIES",
        )
        return
    available_columns = set(metric.group_by) | _METRIC_RESULT_COLUMNS
    for column in summary.group_by:
        if column not in available_columns:
            issues.error(
                f"Summary {summary.name!r} group_by column {column!r} is not a "
                f"statically available output column of metric {metric.name!r}. Available "
                f"columns: {_available(tuple(sorted(available_columns)))}.",
                section="SUMMARIES",
            )


def _validate_dataset_metric_binding(
    metric: MetricDecl,
    dataset_by_name: Mapping[str, Any],
    dataset_variables: Mapping[str, set[str]],
    issues: _Issues,
) -> None:
    kind = _enum_value(metric.kind)
    if _enum_value(metric.source.source_type) != MetricSourceKind.DATASET.value:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} requires source = dataset <name>, "
            f"not {_metric_source_label(metric)}.",
            section="METRICS",
        )
        return
    dataset_name = metric.source.name
    dataset = dataset_by_name.get(str(dataset_name))
    if dataset is None:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} references unknown dataset {dataset_name!r}.",
            section="METRICS",
        )
        return
    if dataset.kind != "long":
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} dataset source {dataset.name!r} "
            f"has kind {dataset.kind!r}; expected kind 'long'.",
            section="METRICS",
        )
    variable = _option_string(metric, "variable")
    if variable and variable not in dataset_variables.get(dataset.name, set()):
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} variable {variable!r} is not a "
            f"declared variable of dataset {dataset.name!r}. Available variables: "
            f"{_available(tuple(sorted(dataset_variables.get(dataset.name, set()))))}.",
            section="METRICS",
        )

    available_columns = _dataset_available_columns(dataset)
    for column_option in ("time_col", "value_col", "id_col"):
        column = _option_string(metric, column_option)
        if column and column not in available_columns:
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} {column_option} {column!r} "
                f"is not a statically available column of dataset {dataset.name!r}. "
                f"Available columns: {_available(tuple(sorted(available_columns)))}.",
                section="METRICS",
            )
    for column in metric.group_by:
        if column not in available_columns:
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} group_by column {column!r} "
                f"is not a statically available column of dataset {dataset.name!r}. "
                f"Available columns: {_available(tuple(sorted(available_columns)))}.",
                section="METRICS",
            )


def _validate_matrix_metric_binding(
    metric: MetricDecl, contract: ResolvedModelContract, issues: _Issues
) -> None:
    kind = _enum_value(metric.kind)
    if _enum_value(metric.source.source_type) != MetricSourceKind.MODEL.value:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} requires source = model, "
            f"not {_metric_source_label(metric)}.",
            section="METRICS",
        )
        return
    if not contract.lin_compatible:
        issues.error(
            f"Matrix/LTI metric {metric.name!r} requires a linear/LTI model; "
            "nonlinear/hybrid models are not supported by this metric family.",
            section="METRICS",
        )
        return
    variant = _option_string(metric, "variant")
    if variant and variant != contract.variant:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} requests model variant {variant!r}, "
            f"but the resolved model contract is variant {contract.variant!r}.",
            section="METRICS",
        )
    observable = _option_string(metric, "observable")
    if observable and observable not in contract.observable_names:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} references unknown observable "
            f"{observable!r}. Available observables: {_available(contract.observable_names)}.",
            section="METRICS",
        )
    input_name = _option_string(metric, "input")
    if input_name and input_name not in contract.input_names:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} references unknown input "
            f"{input_name!r} for variant {contract.variant!r}. Available inputs: "
            f"{_available(contract.input_names)}.",
            section="METRICS",
        )
    for option_name in ("state", "central_state", "depot_state"):
        _validate_metric_state_option(metric, option_name, contract, issues)
    for state_name in _option_strings(metric, "states"):
        if state_name not in contract.state_names:
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} references unknown state "
                f"{state_name!r}. Available states: {_available(contract.state_names)}.",
                section="METRICS",
            )


def _validate_moment_metric_binding(
    metric: MetricDecl,
    dataset_by_name: Mapping[str, Any],
    dataset_variables: Mapping[str, set[str]],
    prior_metrics: Mapping[str, MetricDecl],
    issues: _Issues,
) -> None:
    kind = _enum_value(metric.kind)
    source_type = _enum_value(metric.source.source_type)
    if source_type == MetricSourceKind.DATASET.value:
        dataset_name = metric.source.name
        dataset = dataset_by_name.get(str(dataset_name))
        if dataset is None:
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} references unknown profile dataset "
                f"{dataset_name!r}.",
                section="METRICS",
            )
        elif dataset.kind != "long":
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} profile source {dataset.name!r} "
                f"has kind {dataset.kind!r}; expected kind 'long'.",
                section="METRICS",
            )
        else:
            concentration = _metric_concentration_variable(metric)
            if concentration and concentration not in dataset_variables.get(dataset.name, set()):
                issues.error(
                    f"Metric {metric.name!r} kind {kind!r} concentration variable "
                    f"{concentration!r} is not a declared variable of profile dataset "
                    f"{dataset.name!r}. Available variables: "
                    f"{_available(tuple(sorted(dataset_variables.get(dataset.name, set()))))}.",
                    section="METRICS",
                )
    elif source_type == MetricSourceKind.ARTIFACT.value:
        _validate_artifact_reference(
            metric,
            metric.source.name,
            dataset_by_name,
            issues,
            label="source artifact",
        )
    else:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} requires a dataset or artifact source, "
            f"not {_metric_source_label(metric)}.",
            section="METRICS",
        )

    for option_name in ("dose_artifact", "dose_source"):
        reference = _option_string(metric, option_name)
        if reference:
            _validate_artifact_reference(
                metric, reference, dataset_by_name, issues, label=option_name
            )
            if option_name == "dose_artifact" and kind in {
                MetricKind.CL_MOMENTS.value,
                MetricKind.VSS_MOMENTS.value,
            }:
                dataset = dataset_by_name.get(reference)
                if dataset is not None and dataset.kind != "dose_events":
                    issues.error(
                        f"Metric {metric.name!r} kind {kind!r} {option_name} "
                        f"{reference!r} has dataset kind {dataset.kind!r}; expected "
                        "dose_events for phase 3C.1 moment execution.",
                        section="METRICS",
                    )
    for option_name in ("iv_dataset", "ev_dataset"):
        reference = _option_string_any(metric, option_name)
        if reference:
            _validate_profile_dataset_reference(
                metric, reference, dataset_by_name, dataset_variables, issues, label=option_name
            )
    if kind == MetricKind.VCLZ_MOMENTS.value:
        _validate_vclz_metric_dependencies(metric, prior_metrics, issues)


def _validate_dynamic_moment_metric_binding(
    metric: MetricDecl,
    dataset_by_name: Mapping[str, Any],
    dataset_variables: Mapping[str, set[str]],
    spec: ExperimentSpec,
    issues: _Issues,
) -> None:
    kind = _enum_value(metric.kind)
    if kind in _DYNAMIC_EXPLICIT_VCLZ_METRICS:
        _validate_dynamic_vclz_metric_binding(
            metric, dataset_by_name, dataset_variables, spec, issues
        )
        return
    if kind not in _DYNAMIC_EXPLICIT_DOSE_MOMENT_METRICS:
        return
    _validate_dataset_metric_binding(metric, dataset_by_name, dataset_variables, issues)
    dose = _option_string_any(metric, "dose")
    if dose is None:
        return
    try:
        units = importlib.import_module("core.ownSetting.units")
        quantity = units.ureg.Quantity(dose)
        if bool(getattr(quantity, "dimensionless", False)):
            raise ValueError("dose is unitless")
        value = float(quantity.to(units.ureg.parse_units(spec.units.amount)).magnitude)
    except Exception as exc:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} dose {dose!r} is not convertible to "
            f"experiment amount unit {spec.units.amount!r}: {exc}",
            section="METRICS",
        )
        return
    if not math.isfinite(value) or value <= 0.0:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} dose must be finite and positive.",
            section="METRICS",
        )


def _validate_dynamic_vclz_metric_binding(
    metric: MetricDecl,
    dataset_by_name: Mapping[str, Any],
    dataset_variables: Mapping[str, set[str]],
    spec: ExperimentSpec,
    issues: _Issues,
) -> None:
    kind = _enum_value(metric.kind)
    _validate_dataset_metric_binding(metric, dataset_by_name, dataset_variables, issues)
    reference = _metric_dataset_source_option(metric, "reference_source", issues)
    if reference is not None:
        dataset = dataset_by_name.get(reference)
        if dataset is None:
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} references unknown reference dataset "
                f"{reference!r}.",
                section="METRICS",
            )
        elif dataset.kind != "long":
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} reference_source {reference!r} "
                f"has kind {dataset.kind!r}; expected kind 'long'.",
                section="METRICS",
            )
        else:
            reference_variable = _option_string_any(metric, "reference_variable")
            if reference_variable and reference_variable not in dataset_variables.get(
                reference, set()
            ):
                issues.error(
                    f"Metric {metric.name!r} kind {kind!r} reference_variable "
                    f"{reference_variable!r} is not a declared variable of dataset "
                    f"{reference!r}. Available variables: "
                    f"{_available(tuple(sorted(dataset_variables.get(reference, set()))))}.",
                    section="METRICS",
                )
            available_columns = _dataset_available_columns(dataset)
            for column in _option_strings(metric, "reference_group_by"):
                if column not in available_columns:
                    issues.error(
                        f"Metric {metric.name!r} kind {kind!r} reference_group_by column "
                        f"{column!r} is not a statically available column of dataset "
                        f"{reference!r}. Available columns: "
                        f"{_available(tuple(sorted(available_columns)))}.",
                        section="METRICS",
                    )
    units = importlib.import_module("core.ownSetting.units")
    unit_targets = {
        "dose": units.ureg.parse_units(spec.units.amount),
        "reference_dose": units.ureg.parse_units(spec.units.amount),
        "depot_effective_dose": units.ureg.parse_units(spec.units.amount),
        "clz": units.ureg.parse_units(_clearance_unit(spec)),
        "vss_ref": units.ureg.parse_units(_volume_unit(spec)),
        "depot_t_abs": units.ureg.parse_units(spec.units.time),
        "depot_t_lag": units.ureg.parse_units(spec.units.time),
    }
    for option_name, target_unit in unit_targets.items():
        value = _option_string_any(metric, option_name)
        if value is None:
            continue
        allow_zero = option_name == "depot_t_lag"
        _validate_dynamic_quantity_convertible(
            metric,
            option_name,
            value,
            target_unit=target_unit,
            issues=issues,
            allow_zero=allow_zero,
        )
    eta = _option_string_any(metric, "depot_eta")
    if eta is not None:
        try:
            parsed = float(eta)
        except ValueError as exc:
            issues.error(
                f"Metric {metric.name!r} kind {kind!r} depot_eta {eta!r} must be a "
                f"positive finite scalar: {exc}",
                section="METRICS",
            )
        else:
            if not math.isfinite(parsed) or parsed <= 0.0:
                issues.error(
                    f"Metric {metric.name!r} kind {kind!r} depot_eta must be finite and positive.",
                    section="METRICS",
                )


def _metric_dataset_source_option(
    metric: MetricDecl, option_name: str, issues: _Issues
) -> str | None:
    value = _option_string_any(metric, option_name)
    if value is None:
        return None
    parts = value.split()
    if len(parts) != 2 or parts[0] != "dataset" or not parts[1].strip():
        issues.error(
            f"Metric {metric.name!r} kind {_enum_value(metric.kind)!r} {option_name} "
            "must use 'dataset <name>' syntax.",
            section="METRICS",
        )
        return None
    return parts[1]


def _validate_dynamic_quantity_convertible(
    metric: MetricDecl,
    option_name: str,
    value: str,
    *,
    target_unit: Any,
    issues: _Issues,
    allow_zero: bool,
) -> None:
    kind = _enum_value(metric.kind)
    units = importlib.import_module("core.ownSetting.units")
    try:
        quantity = units.ureg.Quantity(value)
        if bool(getattr(quantity, "dimensionless", False)):
            raise ValueError(f"{option_name} is unitless")
        magnitude = float(quantity.to(target_unit).magnitude)
    except Exception as exc:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} {option_name} {value!r} is not "
            f"convertible to expected unit {target_unit!s}: {exc}",
            section="METRICS",
        )
        return
    if not math.isfinite(magnitude) or magnitude < 0.0 or (magnitude == 0.0 and not allow_zero):
        sign = "non-negative" if allow_zero else "positive"
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} {option_name} must be finite and {sign}.",
            section="METRICS",
        )


def _clearance_unit(spec: ExperimentSpec) -> str:
    return f"{_volume_unit(spec)}/{spec.units.time}"


def _volume_unit(spec: ExperimentSpec) -> str:
    return spec.units.volume or "L"


def _validate_artifact_reference(
    metric: MetricDecl,
    reference: str | None,
    dataset_by_name: Mapping[str, Any],
    issues: _Issues,
    *,
    label: str,
) -> None:
    kind = _enum_value(metric.kind)
    dataset = dataset_by_name.get(str(reference))
    if dataset is None:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} {label} references unknown artifact "
            f"{reference!r}.",
            section="METRICS",
        )
        return
    if dataset.kind not in _ARTIFACT_DATASET_KINDS:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} {label} {reference!r} has dataset "
            f"kind {dataset.kind!r}; expected one of "
            f"{', '.join(sorted(_ARTIFACT_DATASET_KINDS))}.",
            section="METRICS",
        )


def _validate_profile_dataset_reference(
    metric: MetricDecl,
    reference: str,
    dataset_by_name: Mapping[str, Any],
    dataset_variables: Mapping[str, set[str]],
    issues: _Issues,
    *,
    label: str,
) -> None:
    kind = _enum_value(metric.kind)
    dataset = dataset_by_name.get(reference)
    if dataset is None:
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} {label} references unknown dataset "
            f"{reference!r}.",
            section="METRICS",
        )
        return
    if dataset.kind != "long":
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} {label} {reference!r} has kind "
            f"{dataset.kind!r}; expected kind 'long'.",
            section="METRICS",
        )
        return
    if kind == MetricKind.VCLZ_MOMENTS.value and label == "iv_dataset":
        concentration = _option_string_any(metric, "iv_variable")
    elif kind == MetricKind.VCLZ_MOMENTS.value and label == "ev_dataset":
        concentration = _option_string_any(metric, "ev_variable")
    else:
        concentration = _metric_concentration_variable(metric)
    if concentration and concentration not in dataset_variables.get(reference, set()):
        issues.error(
            f"Metric {metric.name!r} kind {kind!r} concentration variable "
            f"{concentration!r} is not a declared variable of {label} dataset "
            f"{reference!r}.",
            section="METRICS",
        )


def _validate_vclz_metric_dependencies(
    metric: MetricDecl,
    prior_metrics: Mapping[str, MetricDecl],
    issues: _Issues,
) -> None:
    _validate_metric_dependency_source(
        metric,
        prior_metrics,
        "CLz_source",
        allowed_kinds={MetricKind.CLZ_MATRIX.value},
        issues=issues,
    )
    mode = _option_string_any(metric, "vss_anchor_mode") or "off"
    if mode in {"diagnostic", "classify"} or _option_string_any(metric, "Vss_ref_source"):
        _validate_metric_dependency_source(
            metric,
            prior_metrics,
            "Vss_ref_source",
            allowed_kinds={MetricKind.VSS_MATRIX.value, MetricKind.VSS_MOMENTS.value},
            issues=issues,
        )


def _validate_metric_dependency_source(
    metric: MetricDecl,
    prior_metrics: Mapping[str, MetricDecl],
    option_name: str,
    *,
    allowed_kinds: set[str],
    issues: _Issues,
) -> None:
    source = _option_string_any(metric, option_name)
    if not source:
        issues.error(
            f"Metric {metric.name!r} kind 'vclz_moments' requires {option_name} = metric <name>.",
            section="METRICS",
        )
        return
    parts = source.split()
    if len(parts) != 2 or parts[0] != "metric":
        return
    name = parts[1]
    dependency = prior_metrics.get(name)
    if dependency is None:
        issues.error(
            f"Metric {metric.name!r} kind 'vclz_moments' {option_name} references metric "
            f"{name!r}, but dependency metrics must be declared earlier in METRICS.",
            section="METRICS",
        )
        return
    dependency_kind = _enum_value(dependency.kind)
    if dependency_kind not in allowed_kinds:
        issues.error(
            f"Metric {metric.name!r} kind 'vclz_moments' {option_name} references metric "
            f"{name!r} of kind {dependency_kind!r}; expected one of "
            f"{', '.join(sorted(allowed_kinds))}.",
            section="METRICS",
        )


def _validate_metric_state_option(
    metric: MetricDecl,
    option_name: str,
    contract: ResolvedModelContract,
    issues: _Issues,
) -> None:
    state_name = _option_string(metric, option_name)
    if state_name and state_name not in contract.state_names:
        issues.error(
            f"Metric {metric.name!r} kind {_enum_value(metric.kind)!r} {option_name} "
            f"{state_name!r} is not a state of variant {contract.variant!r}. "
            f"Available states: {_available(contract.state_names)}.",
            section="METRICS",
        )


def _validate_metric_unit(metric: MetricDecl, issues: _Issues) -> None:
    if metric.unit is None:
        return
    units = importlib.import_module("core.ownSetting.units")
    try:
        units.ureg.parse_expression(metric.unit)
    except Exception as exc:
        issues.error(
            f"Metric {metric.name!r} kind {_enum_value(metric.kind)!r} unit "
            f"{metric.unit!r} is not parseable: {exc}",
            section="METRICS",
        )


def _dataset_variable_names(dataset: Any) -> set[str]:
    names: set[str] = set()
    for variable in dataset.variables:
        if isinstance(variable, DatasetVariableDecl):
            names.add(variable.name)
        elif isinstance(variable, str):
            names.add(variable)
    return names


def _dataset_available_columns(dataset: Any) -> set[str]:
    columns = set(_LONG_DATASET_COLUMNS if dataset.kind == "long" else ())
    columns.add(dataset.id_from_meta)
    columns.update(dataset.meta_cols)
    if getattr(dataset, "include_dose_events", False):
        columns.update({"EVID", "CMT", "AMT", "RATE", "DUR", "II", "ADDL", "SS", "TAG"})
    if getattr(dataset, "include_unit_cols", False):
        columns.add("UNIT")
    return columns


def _option_string(metric: MetricDecl, option_name: str) -> str | None:
    value = metric.options.get(option_name)
    return value if isinstance(value, str) and value.strip() else None


def _option_string_any(metric: MetricDecl, option_name: str) -> str | None:
    option_norm = option_name.lower()
    for key, value in metric.options.items():
        if str(key).lower() == option_norm and isinstance(value, str) and value.strip():
            return value
    return None


def _option_strings(metric: MetricDecl, option_name: str) -> tuple[str, ...]:
    value = metric.options.get(option_name)
    if isinstance(value, str) and value.strip():
        return (value,)
    if isinstance(value, tuple | list):
        return tuple(item for item in value if isinstance(item, str) and item.strip())
    return ()


def _metric_concentration_variable(metric: MetricDecl) -> str | None:
    for option_name in ("concentration_variable", "concentration", "variable"):
        value = _option_string(metric, option_name)
        if value:
            return value
    return None


def _metric_source_label(metric: MetricDecl) -> str:
    source_type = _enum_value(metric.source.source_type)
    return source_type if metric.source.name is None else f"{source_type} {metric.source.name}"


def _validate_population_contract(
    spec: ExperimentSpec, contract: ResolvedModelContract, issues: _Issues
) -> None:
    population = spec.population
    if population is None and not spec.covariates:
        return
    if not contract.parameter_names:
        issues.error(
            f"Model {contract.module!r} factory {contract.factory!r} variant "
            f"{contract.variant!r} does not expose parameter names required for "
            "population validation.",
            section="POPULATION",
        )
        return

    parameter_names = set(contract.parameter_names)
    available = _available(contract.parameter_names)
    if population is not None:
        for parameter in population.parameters:
            if parameter.name not in parameter_names:
                issues.error(
                    f"Population parameter target {parameter.name!r} is not a parameter of "
                    f"model {contract.module!r} factory {contract.factory!r} variant "
                    f"{contract.variant!r}. Available parameters include: {available}.",
                    section="POPULATION",
                )

    source_names = {covariate.name for covariate in spec.covariates}
    if population is not None:
        source_names.update(theta.name for theta in population.theta)
        source_names.update(
            name for random_effect in population.random_effects for name in random_effect.names
        )
    collisions = tuple(name for name in contract.parameter_names if name in source_names)
    if collisions:
        issues.error(
            "Population source name(s) collide with model parameter names and are ambiguous: "
            f"{', '.join(collisions)}. Use distinct theta, covariate, and random-effect names.",
            section="POPULATION",
        )


def _validate_absolute_dose_assignments(spec: ExperimentSpec, issues: _Issues) -> None:
    if not any(arm.dose_assignments for cohort in spec.study.cohorts for arm in cohort.arms):
        return
    regimen_by_name = {regimen.name: regimen for regimen in spec.regimens}
    grid_by_cohort = {
        cohort.name: {grid.parameter: grid for grid in cohort.grids}
        for cohort in spec.study.cohorts
    }
    units = importlib.import_module("core.ownSetting.units")
    try:
        amount_unit = units.ureg.parse_units(spec.units.amount)
    except Exception as exc:
        issues.error(
            f"Absolute dose assignment could not resolve declared amount unit "
            f"{spec.units.amount!r}: {exc}",
            section="UNITS",
        )
        return

    for cohort in spec.study.cohorts:
        grids = grid_by_cohort[cohort.name]
        for arm in cohort.arms:
            regimen = regimen_by_name.get(arm.regimen)
            if regimen is None:
                continue
            for assignment in arm.dose_assignments:
                matches = tuple(event for event in regimen.events if event.tag == assignment.tag)
                if len(matches) != 1:
                    issues.error(
                        f"Absolute dose assignment for tag {assignment.tag!r} in arm "
                        f"{arm.name!r} must match exactly one event in regimen "
                        f"{arm.regimen!r}; found {len(matches)}.",
                        section="STUDY",
                    )
                    continue
                event = matches[0]
                if event.kind != DoseEventKind.BOLUS:
                    issues.error(
                        f"Absolute dose assignment for tag {assignment.tag!r} in arm "
                        f"{arm.name!r} supports bolus events only.",
                        section="STUDY",
                    )
                grid = grids.get(assignment.symbol)
                if grid is None:
                    continue
                for value in grid.values:
                    try:
                        quantity = units.ureg.Quantity(value)
                        if bool(getattr(quantity, "dimensionless", False)):
                            raise ValueError("dose grid value must carry an amount unit")
                        magnitude = float(quantity.to(amount_unit).magnitude)
                        if magnitude <= 0:
                            raise ValueError("dose grid value must be positive")
                    except Exception as exc:
                        issues.error(
                            f"Absolute dose grid {grid.name!r} value {value!r} for symbol "
                            f"{assignment.symbol!r} must be a positive amount-compatible "
                            f"quantity in {spec.units.amount!r}: {exc}",
                            section="STUDY",
                        )


def _validate_parameters_and_grids(
    spec: ExperimentSpec, contract: ResolvedModelContract, issues: _Issues
) -> None:
    if not contract.parameter_names:
        if any(cohort.overrides for cohort in spec.study.cohorts):
            issues.warning(
                "Model parameter names could not be discovered; cohort overrides were not "
                "checked against the model.",
                section="STUDY",
            )
        return
    parameter_set = set(contract.parameter_names)
    available = _available(contract.parameter_names)
    for cohort in spec.study.cohorts:
        for override in cohort.overrides:
            if override.parameter not in parameter_set:
                issues.error(
                    f"Cohort {cohort.name!r} overrides unknown parameter "
                    f"{override.parameter!r}. Available parameters include: {available}.",
                    section="STUDY",
                )
        scaling_variables = {
            str(variable) for arm in cohort.arms for variable in arm.scales.values()
        }
        assignment_variables = {
            assignment.symbol for arm in cohort.arms for assignment in arm.dose_assignments
        }
        for grid in cohort.grids:
            if (
                grid.parameter not in scaling_variables
                and grid.parameter not in assignment_variables
                and grid.parameter not in parameter_set
            ):
                issues.error(
                    f"Grid {grid.name!r} references unknown model parameter "
                    f"{grid.parameter!r}; it is not used as an arm-scaling design variable.",
                    section="STUDY",
                )


def _is_lin_model(model: object) -> bool:
    linmodels = importlib.import_module("core.models_py.linmodels")
    return isinstance(model, linmodels.LinModel)


def _model_kind(model: object) -> str:
    if _is_lin_model(model):
        return ModelKind.LINEAR.value
    nolinmodels = importlib.import_module("core.models_py.nolinmodels")
    if isinstance(model, nolinmodels.NonLinModel):
        return ModelKind.NONLINEAR.value
    hybridmodels = importlib.import_module("core.models_py.hybridmodels")
    if isinstance(model, hybridmodels.HybridLinNLModel):
        return ModelKind.HYBRID.value
    return "unknown"


def _parameter_names(params: object) -> tuple[str, ...]:
    if params is None:
        return ()
    if is_dataclass(params):
        return tuple(field.name for field in fields(params))
    if hasattr(params, "__dict__"):
        return tuple(name for name in vars(params) if not name.startswith("_"))
    return ()


def _requested_dynamic_dataset_outputs(spec: ExperimentSpec) -> tuple[str, ...]:
    names: list[str] = []
    for dataset in spec.datasets:
        for variable in dataset.variables:
            if (
                isinstance(variable, DatasetVariableDecl)
                and variable.source_kind is DatasetSourceKind.OUTPUT
                and variable.refs
                and variable.refs[0] not in names
            ):
                names.append(variable.refs[0])
    return tuple(names)


def _build_dynamic_metadata(model: object, model_kind: str) -> Mapping[str, Any]:
    if model_kind == ModelKind.NONLINEAR.value:
        system = model.build()  # type: ignore[attr-defined]
        meta = getattr(system, "meta", None)
        return meta if isinstance(meta, Mapping) else {}
    if model_kind == ModelKind.HYBRID.value:
        system = model.build()  # type: ignore[attr-defined]
        mats = getattr(system, "mats", None)
        meta = getattr(mats, "meta", None)
        return meta if isinstance(meta, Mapping) else {}
    return {}


def _dynamic_evaluator_observable_names(
    output_names: tuple[str, ...], meta: Mapping[str, Any]
) -> tuple[str, ...]:
    evaluator_names = _dynamic_observable_evaluator_names(meta)
    if not evaluator_names:
        return ()
    explicit_names = (
        _names(meta.get("observable_names")) or _names(meta.get("output_names")) or output_names
    )
    if explicit_names:
        return tuple(name for name in explicit_names if name in evaluator_names)
    return evaluator_names


def _dynamic_observable_evaluator_names(meta: Mapping[str, Any]) -> tuple[str, ...]:
    for key in ("observable_evaluators", "output_evaluators"):
        value = meta.get(key)
        if isinstance(value, Mapping):
            return tuple(str(name) for name in value)
    return ()


def _metadata_snapshot(meta: Mapping[str, Any]) -> Mapping[str, Any]:
    snapshot: dict[str, Any] = {}
    for key in (
        "model",
        "variant",
        "state_names",
        "input_names",
        "output_names",
        "observable_names",
        "observable_units",
        "output_units",
        "observable_labels",
        "output_labels",
    ):
        value = meta.get(key)
        if isinstance(value, Mapping):
            snapshot[key] = MappingProxyType(
                {
                    item_key: item_value
                    for item_key, item_value in value.items()
                    if not callable(item_value)
                }
            )
        elif isinstance(value, tuple | list):
            snapshot[key] = tuple(value)
        elif isinstance(value, str | int | float | bool) or value is None:
            snapshot[key] = value
    return MappingProxyType(snapshot)


def _mapping_names(value: object) -> tuple[str, ...]:
    return tuple(str(name) for name in value) if isinstance(value, Mapping) else ()


def _names(value: object) -> tuple[str, ...]:
    if isinstance(value, str) or value is None:
        return ()
    try:
        return tuple(str(name) for name in value)
    except TypeError:
        return ()


def _optional_name(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def _available(names: tuple[str, ...]) -> str:
    return ", ".join(names) if names else "<none exposed>"


def _declared_time_grid_magnitudes(spec: ExperimentSpec) -> tuple[float, ...]:
    if spec.time is None:
        return ()
    unit = spec.time.unit or spec.units.time
    if spec.time.kind == TimeGridKind.VALUES:
        return tuple(
            _source_quantity_magnitude(value, spec.units.time, unit=unit)
            for value in spec.time.values
        )
    if spec.time.kind != TimeGridKind.RANGE:
        return ()
    start = _source_quantity_magnitude(spec.time.start, spec.units.time, unit=unit)
    end = _source_quantity_magnitude(spec.time.end, spec.units.time, unit=unit)
    dt = _source_quantity_magnitude(spec.time.dt, spec.units.time, unit=unit)
    if dt <= 0 or end < start:
        return ()
    span_steps = (end - start) / dt
    nearest_steps = round(span_steps)
    tolerance = 1e-10 * max(1.0, abs(span_steps))
    if spec.time.include_end:
        if abs(span_steps - nearest_steps) > tolerance:
            return ()
        values = [start + dt * index for index in range(nearest_steps + 1)]
        values[-1] = end
        return tuple(float(value) for value in values)
    count = max(1, int(span_steps + 1.0 - tolerance))
    return tuple(float(start + dt * index) for index in range(count))


def _source_quantity_magnitude(
    value: Any,
    default_unit: str,
    *,
    unit: str | None = None,
) -> float:
    units = importlib.import_module("core.ownSetting.units")
    ureg = units.ureg
    target_unit = ureg.parse_units(default_unit)
    source_unit = unit or default_unit
    quantity = value if hasattr(value, "to") else ureg.Quantity(value)
    if hasattr(quantity, "to"):
        if bool(getattr(quantity, "dimensionless", False)):
            quantity = float(quantity.magnitude) * ureg.parse_units(source_unit)
        return float(quantity.to(target_unit).magnitude)
    return float(ureg.Quantity(float(quantity), source_unit).to(target_unit).magnitude)


def _enum_value(value: object) -> str:
    return str(getattr(value, "value", value)).lower()


__all__ = [
    "ModelBindingReport",
    "ResolvedModelContract",
    "raise_for_invalid_experiment_spec_model_bound",
    "resolve_model_contract",
    "validate_experiment_spec_model_bound",
]

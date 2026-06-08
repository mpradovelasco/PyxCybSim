"""Lazy model resolution and model-bound validation for ``.experimentspec``."""

from __future__ import annotations

import importlib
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
    ExperimentSpec,
    OutputSourceKind,
)
from .validator import ValidationReport, validate_experiment_spec


@dataclass(frozen=True)
class ResolvedModelContract:
    """Immutable source-relevant contract inspected from a referenced model."""

    module: str
    factory: str
    variant: str | None
    model_name: str | None
    model_type: str
    lin_compatible: bool
    state_names: tuple[str, ...]
    input_names: tuple[str, ...]
    output_names: tuple[str, ...]
    observable_names: tuple[str, ...]
    parameter_names: tuple[str, ...]
    meta: Mapping[str, Any]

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
    contract = _try_resolve_model_contract(spec, issues)
    if contract is not None:
        _validate_bound_contract(spec, contract, issues)
    return ModelBindingReport(
        static_report=static_report,
        issues=tuple(issues.items),
        contract=contract,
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
        module = importlib.import_module(spec.model.module)
    except Exception as exc:
        issues.error(
            f"Could not import model module {spec.model.module!r}: {exc}",
            section="MODEL",
        )
        return None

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
    variant = spec.model.variant
    if variant is None:
        issues.error(
            "MODEL variant is required for model-bound validation; choose 'extended' or 'core'.",
            section="MODEL",
        )
        return None
    if variant not in {"extended", "core"}:
        issues.error(
            f"Unsupported model variant {variant!r}; v0.1 supports 'extended' and 'core'.",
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

    return ResolvedModelContract(
        module=spec.model.module,
        factory=spec.model.factory,
        variant=variant,
        model_name=model_name,
        model_type=model_type,
        lin_compatible=lin_compatible,
        state_names=state_names,
        input_names=input_names,
        output_names=output_names,
        observable_names=observable_names,
        parameter_names=parameter_names,
        meta=_metadata_snapshot(selected_meta),
    )


def _validate_bound_contract(
    spec: ExperimentSpec, contract: ResolvedModelContract, issues: _Issues
) -> None:
    if not contract.lin_compatible:
        issues.error(
            f"Execution engine 'lin' requires a LinModel-compatible model, but factory "
            f"{contract.factory!r} returned {contract.model_type!r}.",
            section="EXECUTION",
        )
    if not contract.state_names:
        issues.error(
            f"Variant {contract.variant!r} does not expose state names.",
            section="MODEL",
        )
    if not contract.input_names:
        issues.error(
            f"Variant {contract.variant!r} does not expose input names.",
            section="MODEL",
        )

    available_states = _available(contract.state_names)
    for state_name in spec.initial.values:
        if state_name not in contract.state_names:
            issues.error(
                f"Initial state {state_name!r} is not a state of variant "
                f"{contract.variant!r}. Available states: {available_states}.",
                section="INITIAL",
            )

    state_set = set(contract.state_names)
    input_set = set(contract.input_names)
    for regimen in spec.regimens:
        for event in regimen.events:
            target = event.target if event.target is not None else event.cmt
            if isinstance(target, int):
                issues.error(
                    f"Numeric dose target {target!r} in regimen {regimen.name!r} is not "
                    "supported by model-bound v0.1 validation; use a named state.",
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
                        f"of variant {contract.variant!r}. Available states: {available_states}.",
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
            "v0.2 population validation.",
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
                        f"{arm.name!r} supports bolus events only in v0.1.1.",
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


def _parameter_names(params: object) -> tuple[str, ...]:
    if params is None:
        return ()
    if is_dataclass(params):
        return tuple(field.name for field in fields(params))
    if hasattr(params, "__dict__"):
        return tuple(name for name in vars(params) if not name.startswith("_"))
    return ()


def _metadata_snapshot(meta: Mapping[str, Any]) -> Mapping[str, Any]:
    snapshot: dict[str, Any] = {}
    for key in ("model", "variant", "state_names", "input_names", "observable_units"):
        value = meta.get(key)
        if isinstance(value, Mapping):
            snapshot[key] = MappingProxyType(dict(value))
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


__all__ = [
    "ModelBindingReport",
    "ResolvedModelContract",
    "raise_for_invalid_experiment_spec_model_bound",
    "resolve_model_contract",
    "validate_experiment_spec_model_bound",
]

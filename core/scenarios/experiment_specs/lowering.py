"""Lower validated ``.experimentspec`` IR to existing PyxCybSim specifications.

This module constructs runtime specification objects only. It does not compile
dose events into inputs, execute studies, build datasets, or compute metrics.
Runtime dependencies and referenced model modules are imported lazily when
``lower_experiment_spec`` is called.
"""

from __future__ import annotations

import importlib
import math
from collections.abc import Mapping
from dataclasses import dataclass, replace
from itertools import product
from types import MappingProxyType
from typing import Any

from .diagnostics import (
    ExperimentSpecError,
    ExperimentSpecValidationError,
)
from .ir import (
    DatasetSourceKind,
    DatasetVariableDecl,
    DoseAssignmentKind,
    DoseEventKind,
    DynamicInputKind,
    ExecutionMode,
    ExperimentSpec,
    MetricDecl,
    ModelKind,
    ModelRefDecl,
    OutputSourceKind,
    SummaryDecl,
    TimeGridKind,
)
from .model_binding import (
    ResolvedModelContract,
    resolve_model_contract,
    validate_experiment_spec_model_bound,
)
from .model_resolution import ModelResolution, resolve_experiment_model_factory
from .population import PopulationMaterialization, materialize_population

_ABSOLUTE_DOSE_VERSIONS = {"1.0"}


class ExperimentSpecLoweringError(ExperimentSpecError):
    """Raised when a validated experiment cannot be lowered."""


@dataclass(frozen=True)
class LoweredOutputSpec:
    """Declarative output metadata retained for a later dataset stage."""

    name: str
    source_kind: str
    source_name: str
    unit: str | None = None


@dataclass(frozen=True)
class LoweredDatasetVariableSpec:
    """Trusted declarative extractor plan without a user-provided callable."""

    name: str
    source_kind: str
    refs: tuple[str, ...]
    target_unit: str | None = None
    label: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "refs", tuple(self.refs))


@dataclass(frozen=True)
class LoweredDatasetSpec:
    """Deterministic plan for constructing one dataset/export artifact."""

    name: str
    kind: str
    variables: tuple[LoweredDatasetVariableSpec, ...]
    id_from_meta: str
    meta_cols: tuple[str, ...]
    sample_times: tuple[float, ...] | None
    sample_time_unit: str
    tol: float
    interp: str
    include_failed: bool
    include_dose_events: bool
    interp_explicit: bool = False
    observations: str | None = None
    events: str | None = None
    obs_var: str | None = None
    conc_var: str | None = None
    value_column: str = "VALUE"
    id_col: str = "ID"
    time_col: str = "TIME"
    target_cmt: Mapping[str, int] = MappingProxyType({})
    include_tag: bool = True
    expand_addl: bool = False
    require_exportable_regimen: bool = True
    dose_time_unit: str | None = None
    dose_amount_unit: str | None = None
    dose_rate_unit: str | None = None
    include_unit_cols: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "variables", tuple(self.variables))
        object.__setattr__(self, "meta_cols", tuple(self.meta_cols))
        object.__setattr__(self, "target_cmt", MappingProxyType(dict(self.target_cmt)))
        if self.sample_times is not None:
            object.__setattr__(self, "sample_times", tuple(self.sample_times))


@dataclass(frozen=True)
class LoweredMetricSpec:
    """Inert metric declaration preserved for execution."""

    name: str
    kind: str
    source_type: str
    source_name: str | None = None
    options: Mapping[str, Any] = MappingProxyType({})
    group_by: tuple[str, ...] = ()
    unit: str | None = None
    label: str | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "options", MappingProxyType(dict(self.options)))
        object.__setattr__(self, "group_by", tuple(self.group_by))


@dataclass(frozen=True)
class LoweredSummarySpec:
    """Inert population-summary declaration retained without computed tables."""

    name: str
    source_kind: str
    source_name: str
    variable: str | None = None
    value_column: str = "VALUE"
    group_by: tuple[str, ...] = ()
    statistics: tuple[str, ...] = ()
    provenance: Mapping[str, Any] = MappingProxyType({})

    def __post_init__(self) -> None:
        object.__setattr__(self, "group_by", tuple(self.group_by))
        object.__setattr__(self, "statistics", tuple(self.statistics))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class LoweredResidualErrorSpec:
    """Inert residual-error declaration for future dataset observation layers."""

    name: str
    target_dataset: str
    target_variable: str
    kind: str
    sigma_add: float | None = None
    sigma_add_unit: str | None = None
    sigma_prop: float | None = None
    sigma_log: float | None = None
    seed: int | None = None
    provenance: Mapping[str, Any] = MappingProxyType({})

    def __post_init__(self) -> None:
        if self.sigma_add is not None:
            object.__setattr__(self, "sigma_add", float(self.sigma_add))
        if self.sigma_prop is not None:
            object.__setattr__(self, "sigma_prop", float(self.sigma_prop))
        if self.sigma_log is not None:
            object.__setattr__(self, "sigma_log", float(self.sigma_log))
        if self.seed is not None:
            object.__setattr__(self, "seed", int(self.seed))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class LoweredOccasionIntervalSpec:
    """Inert occasion interval normalized to experiment time units."""

    label: str
    start: float
    end: float
    unit: str
    provenance: Mapping[str, Any] = MappingProxyType({})

    def __post_init__(self) -> None:
        object.__setattr__(self, "start", float(self.start))
        object.__setattr__(self, "end", float(self.end))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class LoweredOccasionSpec:
    """Inert lowered occasion declaration."""

    name: str
    intervals: tuple[LoweredOccasionIntervalSpec, ...]
    provenance: Mapping[str, Any] = MappingProxyType({})

    def __post_init__(self) -> None:
        object.__setattr__(self, "intervals", tuple(self.intervals))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class LoweredIOVEffectSpec:
    """Inert IOV effect declaration retained without sampled eta values."""

    name: str
    target_parameter: str
    occasion: str
    distribution: str
    mean: float
    sigma: float
    transform: str
    seed: int | None = None
    provenance: Mapping[str, Any] = MappingProxyType({})

    def __post_init__(self) -> None:
        object.__setattr__(self, "mean", float(self.mean))
        object.__setattr__(self, "sigma", float(self.sigma))
        if self.seed is not None:
            object.__setattr__(self, "seed", int(self.seed))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class LoweredDynamicInfusionSpec:
    """Inert finite-infusion event lowered to one dynamic input channel."""

    name: str
    input_name: str
    input_index: int
    start: float
    end: float
    duration: float
    rate: float
    amount: float | None = None
    provenance: Mapping[str, Any] = MappingProxyType({})

    def __post_init__(self) -> None:
        object.__setattr__(self, "input_index", int(self.input_index))
        object.__setattr__(self, "start", float(self.start))
        object.__setattr__(self, "end", float(self.end))
        object.__setattr__(self, "duration", float(self.duration))
        object.__setattr__(self, "rate", float(self.rate))
        if self.amount is not None:
            object.__setattr__(self, "amount", float(self.amount))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class LoweredDynamicInputSpec:
    """Inert numeric dynamic input descriptor without runtime callables."""

    kind: DynamicInputKind
    input_names: tuple[str, ...]
    values: tuple[float, ...] = ()
    times: tuple[float, ...] = ()
    series: tuple[tuple[float, ...], ...] = ()
    infusions: tuple[LoweredDynamicInfusionSpec, ...] = ()
    unit: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "input_names", tuple(self.input_names))
        object.__setattr__(self, "values", tuple(float(value) for value in self.values))
        object.__setattr__(self, "times", tuple(float(value) for value in self.times))
        object.__setattr__(
            self,
            "series",
            tuple(tuple(float(item) for item in row) for row in self.series),
        )
        object.__setattr__(self, "infusions", tuple(self.infusions))


@dataclass(frozen=True)
class LoweredDynamicStateJumpSpec:
    """Inert numeric additive jump into one dynamic state."""

    name: str
    target_state: str
    state_index: int
    time: float
    amount: float
    provenance: Mapping[str, Any] = MappingProxyType({})

    def __post_init__(self) -> None:
        object.__setattr__(self, "state_index", int(self.state_index))
        object.__setattr__(self, "time", float(self.time))
        object.__setattr__(self, "amount", float(self.amount))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class LoweredDynamicRuntimeSpec:
    """Inert runtime contract for future nonlinear/hybrid execution phases."""

    model_kind: ModelKind
    model_ref: ModelRefDecl
    model_contract: ResolvedModelContract
    state_names: tuple[str, ...]
    input_names: tuple[str, ...]
    observable_names: tuple[str, ...]
    parameter_names: tuple[str, ...]
    time_start: Any | None
    time_end: Any | None
    time_dt: Any | None
    time_unit: str | None
    time_grid: tuple[float, ...] | None
    initial_state: Mapping[str, Any]
    dynamic_input: LoweredDynamicInputSpec
    input_policy: Mapping[str, Any]
    execution_policy: Mapping[str, Any]
    dynamic_state_jumps: tuple[LoweredDynamicStateJumpSpec, ...] = ()
    metadata: Mapping[str, Any] = MappingProxyType({})

    def __post_init__(self) -> None:
        object.__setattr__(self, "state_names", tuple(self.state_names))
        object.__setattr__(self, "input_names", tuple(self.input_names))
        object.__setattr__(self, "observable_names", tuple(self.observable_names))
        object.__setattr__(self, "parameter_names", tuple(self.parameter_names))
        if self.time_grid is not None:
            object.__setattr__(self, "time_grid", tuple(float(value) for value in self.time_grid))
        object.__setattr__(self, "initial_state", MappingProxyType(dict(self.initial_state)))
        object.__setattr__(self, "dynamic_state_jumps", tuple(self.dynamic_state_jumps))
        object.__setattr__(self, "input_policy", MappingProxyType(dict(self.input_policy)))
        object.__setattr__(self, "execution_policy", MappingProxyType(dict(self.execution_policy)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class LoweredExperiment:
    """Existing runtime specifications produced from one experiment IR."""

    spec: ExperimentSpec
    model: Any
    model_contract: ResolvedModelContract
    sim_spec: Any
    runner_spec: Any
    study_plan: Any
    input_options: Any
    output_specs: tuple[LoweredOutputSpec, ...]
    dataset_specs: tuple[LoweredDatasetSpec, ...]
    metric_specs: tuple[LoweredMetricSpec, ...]
    summary_specs: tuple[LoweredSummarySpec, ...]
    residual_error_specs: tuple[LoweredResidualErrorSpec, ...]
    occasion_specs: tuple[LoweredOccasionSpec, ...]
    iov_effect_specs: tuple[LoweredIOVEffectSpec, ...]
    provenance: Mapping[str, Any]
    population_materialization: PopulationMaterialization | None = None
    dynamic_runtime: LoweredDynamicRuntimeSpec | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "output_specs", tuple(self.output_specs))
        object.__setattr__(self, "dataset_specs", tuple(self.dataset_specs))
        object.__setattr__(self, "metric_specs", tuple(self.metric_specs))
        object.__setattr__(self, "summary_specs", tuple(self.summary_specs))
        object.__setattr__(self, "residual_error_specs", tuple(self.residual_error_specs))
        object.__setattr__(self, "occasion_specs", tuple(self.occasion_specs))
        object.__setattr__(self, "iov_effect_specs", tuple(self.iov_effect_specs))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class _DesignValue:
    symbol: str
    value: Any


_SYMBOLS_META_KEY = "_experimentspec_symbols"
_ARM_SCALES_META_KEY = "_experimentspec_scale_by_tag"
_SYNTHETIC_ROOT_NAME = "__experiment_root__"
_SYNTHETIC_ROOT_META_KEY = "_experimentspec_synthetic_root"


def lower_experiment_spec(
    spec: ExperimentSpec,
    *,
    validate: bool = True,
) -> LoweredExperiment:
    """Lower an experiment IR to existing runtime specification objects.

    Model-bound validation resolves a contract but intentionally does not retain
    the model instance. Lowering therefore instantiates the referenced factory
    once more, deterministically, to supply ``LoweredExperiment.model``.
    """

    if spec.external is not None:
        raise ExperimentSpecLoweringError(
            "External .experimentspec declarations are parsed and validated only in Phase 28; "
            "external execution/lowering is deferred to a later phase."
        )

    if validate:
        report = validate_experiment_spec_model_bound(spec)
        if not report.ok:
            raise ExperimentSpecValidationError(
                f"Experiment specification has {len(report.errors)} validation error(s).",
                diagnostics=report.errors,
            )
        if report.contract is None:
            raise ExperimentSpecLoweringError(
                "Model-bound validation succeeded without a resolved model contract."
            )
        contract = report.contract
    else:
        _require_lowerable_study(spec)
        contract = resolve_model_contract(spec)

    try:
        population_materialization = (
            materialize_population(spec, validate=not validate)
            if spec.population is not None or spec.covariates
            else None
        )
        model, model_resolution = _instantiate_model(spec)
        input_options = _lower_input_options(spec)
        regimens = _lower_regimens(spec, contract, input_options)
        execution_policy = _lower_execution_policy(spec)
        study_plan = _lower_study(
            spec,
            regimens,
            execution_policy,
            population_materialization=population_materialization,
        )
        dynamic_runtime = None
        if spec.execution.mode == ExecutionMode.METRICS_ONLY:
            sim_spec = None
        elif contract.model_kind in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
            dynamic_runtime = _lower_dynamic_runtime_spec(spec, contract)
            sim_spec = None
        else:
            time_vector = _lower_time_grid(spec)
            initial_state = _lower_initial_state(spec, contract)
            sim_spec = _lower_sim_spec(time_vector, initial_state, contract)
        runner_spec = _lower_runner_spec(spec)
        output_specs = _lower_outputs(spec)
        dataset_specs = _lower_datasets(spec)
        metric_specs = _lower_metrics(spec)
        summary_specs = _lower_summaries(spec)
        residual_error_specs = _lower_residual_errors(spec)
        occasion_specs = _lower_occasions(spec)
        iov_effect_specs = _lower_iov_effects(spec)
    except ExperimentSpecError:
        raise
    except Exception as exc:
        raise ExperimentSpecLoweringError(
            f"Could not lower experiment specification: {exc}"
        ) from exc

    return LoweredExperiment(
        spec=spec,
        model=model,
        model_contract=contract,
        sim_spec=sim_spec,
        runner_spec=runner_spec,
        study_plan=study_plan,
        input_options=input_options,
        output_specs=output_specs,
        dataset_specs=dataset_specs,
        metric_specs=metric_specs,
        summary_specs=summary_specs,
        residual_error_specs=residual_error_specs,
        occasion_specs=occasion_specs,
        iov_effect_specs=iov_effect_specs,
        provenance=_provenance(spec, model_resolution),
        population_materialization=population_materialization,
        dynamic_runtime=dynamic_runtime,
    )


def _require_lowerable_study(spec: ExperimentSpec) -> None:
    """Defensively enforce structural contracts when validation is bypassed."""

    if not spec.study.cohorts:
        raise ExperimentSpecLoweringError(
            "Cannot lower .experimentspec source without a top-level cohort."
        )
    if any(cohort.name == _SYNTHETIC_ROOT_NAME for cohort in spec.study.cohorts):
        raise ExperimentSpecLoweringError(
            f"Cohort name {_SYNTHETIC_ROOT_NAME!r} is reserved for the internal "
            ".experimentspec synthetic study root."
        )


def _instantiate_model(spec: ExperimentSpec) -> tuple[Any, ModelResolution]:
    factory, resolution = resolve_experiment_model_factory(spec)
    return factory(), resolution


def _lower_time_grid(spec: ExperimentSpec) -> Any:
    if spec.time is None:
        raise ExperimentSpecLoweringError("TIME is required for simulation execution.")
    np = importlib.import_module("numpy")
    ureg = importlib.import_module("core.ownSetting.units").ureg
    unit = ureg.parse_units(spec.time.unit or spec.units.time)

    if spec.time.kind == TimeGridKind.VALUES:
        values = [
            _quantity_magnitude(value, unit, ureg, "TIME value") for value in spec.time.values
        ]
        return ureg.Quantity(np.asarray(values, dtype=float), unit)

    if spec.time.kind != TimeGridKind.RANGE:
        raise ExperimentSpecLoweringError(f"Unsupported time grid kind {spec.time.kind!r}.")
    start = _quantity_magnitude(spec.time.start, unit, ureg, "TIME start")
    end = _quantity_magnitude(spec.time.end, unit, ureg, "TIME end")
    dt = _quantity_magnitude(spec.time.dt, unit, ureg, "TIME dt")
    if dt <= 0 or end < start:
        raise ExperimentSpecLoweringError("TIME range requires dt > 0 and end >= start.")

    span_steps = (end - start) / dt
    nearest_steps = round(span_steps)
    tolerance = 1e-10 * max(1.0, abs(span_steps))
    if spec.time.include_end:
        if abs(span_steps - nearest_steps) > tolerance:
            raise ExperimentSpecLoweringError(
                "TIME end does not lie on the declared dt grid while include_end is true."
            )
        values = start + dt * np.arange(nearest_steps + 1, dtype=float)
        values[-1] = end
    else:
        count = max(1, int(np.ceil(span_steps - tolerance)))
        values = start + dt * np.arange(count, dtype=float)
    return ureg.Quantity(values, unit)


def _lower_initial_state(spec: ExperimentSpec, contract: ResolvedModelContract) -> Any:
    if spec.initial is None:
        raise ExperimentSpecLoweringError("INITIAL is required for simulation execution.")
    np = importlib.import_module("numpy")
    ureg = importlib.import_module("core.ownSetting.units").ureg
    unit = ureg.parse_units(spec.units.amount)
    values: list[float] = []
    for state_name in contract.state_names:
        if state_name in spec.initial.values:
            value = _quantity_magnitude(
                spec.initial.values[state_name],
                unit,
                ureg,
                f"initial state {state_name!r}",
            )
        elif spec.initial.missing_state_policy == "zero":
            value = 0.0
        else:
            raise ExperimentSpecLoweringError(
                f"Initial state {state_name!r} is missing and missing-state policy is 'error'."
            )
        values.append(value)
    return ureg.Quantity(np.asarray(values, dtype=float), unit)


def _lower_dynamic_runtime_spec(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
) -> LoweredDynamicRuntimeSpec:
    """Lower nonlinear/hybrid declarations into an explicit inert contract."""

    if spec.time is None:
        raise ExperimentSpecLoweringError(
            "TIME is required to lower nonlinear/hybrid runtime contracts."
        )
    if spec.initial is None:
        raise ExperimentSpecLoweringError(
            "INITIAL is required to lower nonlinear/hybrid runtime contracts."
        )
    time_vector = _lower_time_grid(spec)
    time_magnitudes = getattr(time_vector, "magnitude", time_vector)
    time_grid = tuple(float(value) for value in time_magnitudes)
    dynamic_input = _lower_dynamic_input_spec(spec, contract, time_grid)
    compact_infusions = _lower_dynamic_regimen_infusions(spec, contract, time_grid)
    dynamic_input = _merge_dynamic_regimen_infusions(dynamic_input, compact_infusions)
    dynamic_state_jumps = tuple(
        sorted(
            (
                *_lower_dynamic_state_jumps(spec, contract, time_grid),
                *_lower_dynamic_regimen_state_jumps(spec, contract, time_grid),
            ),
            key=lambda jump: (
                jump.time,
                int(jump.provenance.get("source_order", 0)),
                int(jump.provenance.get("repeat_index", 0)),
                jump.name,
            ),
        )
    )
    input_policy = {
        "bolus_mode": getattr(spec.input_options, "bolus_mode", None)
        if spec.input_options is not None
        else None,
        "default_bolus_duration": getattr(spec.input_options, "default_bolus_duration", None)
        if spec.input_options is not None
        else None,
        "compile_inputs_from": spec.execution.compile_inputs_from,
        "dynamic_input_kind": dynamic_input.kind.value,
    }
    execution_policy = {
        "mode": _decl_value(spec.execution.mode),
        "engine": _decl_value(spec.execution.engine),
        "backend": _decl_value(spec.execution.backend),
        "group_by": spec.execution.group_by,
        "return_params": spec.execution.return_params,
    }
    dose_event_count = sum(len(regimen.events) for regimen in spec.regimens)
    return LoweredDynamicRuntimeSpec(
        model_kind=ModelKind(contract.model_kind),
        model_ref=spec.model,
        model_contract=contract,
        state_names=contract.state_names,
        input_names=contract.input_names,
        observable_names=contract.observable_names,
        parameter_names=contract.parameter_names,
        time_start=spec.time.start,
        time_end=spec.time.end,
        time_dt=spec.time.dt,
        time_unit=spec.time.unit or spec.units.time,
        time_grid=time_grid,
        initial_state=spec.initial.values,
        dynamic_input=dynamic_input,
        input_policy=input_policy,
        execution_policy=execution_policy,
        dynamic_state_jumps=dynamic_state_jumps,
        metadata={
            "time_kind": spec.time.kind.value,
            "include_end": spec.time.include_end,
            "regimen_names": tuple(regimen.name for regimen in spec.regimens),
            "dose_event_count": dose_event_count,
            "study_cohorts": tuple(cohort.name for cohort in spec.study.cohorts),
        },
    )


def _lower_dynamic_input_spec(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    time_grid: tuple[float, ...],
) -> LoweredDynamicInputSpec:
    units = importlib.import_module("core.ownSetting.units")
    input_unit = units.ureg.parse_units(spec.units.input)
    input_names = tuple(contract.input_names)
    if spec.dynamic_input is None:
        return LoweredDynamicInputSpec(
            kind=DynamicInputKind.ZERO,
            input_names=input_names,
            values=tuple(0.0 for _ in input_names),
            unit=spec.units.input,
        )

    dynamic_input = spec.dynamic_input
    if dynamic_input.kind == DynamicInputKind.CONSTANT:
        values = tuple(
            _finite_dynamic_input_magnitude(
                dynamic_input.values[name],
                input_unit,
                units.ureg,
                f"DYNAMIC_INPUT value for {name!r}",
                source_unit=dynamic_input.value_units.get(name),
            )
            for name in input_names
        )
        return LoweredDynamicInputSpec(
            kind=DynamicInputKind.CONSTANT,
            input_names=input_names,
            values=values,
            unit=spec.units.input,
        )

    if dynamic_input.kind == DynamicInputKind.PIECEWISE_CONSTANT:
        time_unit = units.ureg.parse_units(spec.time.unit or spec.units.time)
        times = tuple(
            _finite_dynamic_input_magnitude(
                value,
                time_unit,
                units.ureg,
                "DYNAMIC_INPUT time",
                source_unit=dynamic_input.time_unit,
            )
            for value in dynamic_input.times
        )
        _require_dynamic_input_knots_on_grid(times, time_grid)
        rows: list[tuple[float, ...]] = []
        for idx in range(len(times)):
            rows.append(
                tuple(
                    _finite_dynamic_input_magnitude(
                        dynamic_input.values[name][idx],  # type: ignore[index]
                        input_unit,
                        units.ureg,
                        f"DYNAMIC_INPUT value for {name!r} at index {idx}",
                        source_unit=dynamic_input.value_units.get(name),
                    )
                    for name in input_names
                )
            )
        return LoweredDynamicInputSpec(
            kind=DynamicInputKind.PIECEWISE_CONSTANT,
            input_names=input_names,
            times=times,
            series=tuple(rows),
            unit=spec.units.input,
        )

    if dynamic_input.kind == DynamicInputKind.INFUSION:
        time_unit = units.ureg.parse_units(spec.time.unit or spec.units.time)
        amount_unit = units.ureg.parse_units(spec.units.amount)
        infusions: list[LoweredDynamicInfusionSpec] = []
        boundaries: list[float] = []
        for event in dynamic_input.infusions:
            start = _finite_dynamic_input_magnitude(
                event.start,
                time_unit,
                units.ureg,
                f"DYNAMIC_INPUT infusion {event.name!r} start",
            )
            duration = _finite_dynamic_input_magnitude(
                event.duration,
                time_unit,
                units.ureg,
                f"DYNAMIC_INPUT infusion {event.name!r} duration",
            )
            if duration <= 0.0:
                raise ExperimentSpecLoweringError(
                    f"DYNAMIC_INPUT infusion {event.name!r} duration must be positive."
                )
            amount = (
                _finite_dynamic_input_magnitude(
                    event.amount,
                    amount_unit,
                    units.ureg,
                    f"DYNAMIC_INPUT infusion {event.name!r} amount",
                )
                if event.amount is not None
                else None
            )
            rate = (
                _finite_dynamic_input_magnitude(
                    event.rate,
                    input_unit,
                    units.ureg,
                    f"DYNAMIC_INPUT infusion {event.name!r} rate",
                )
                if event.rate is not None
                else None
            )
            if amount is None and rate is None:
                raise ExperimentSpecLoweringError(
                    f"DYNAMIC_INPUT infusion {event.name!r} requires amount or rate."
                )
            if amount is not None and amount < 0.0:
                raise ExperimentSpecLoweringError(
                    f"DYNAMIC_INPUT infusion {event.name!r} amount must be non-negative."
                )
            if rate is not None and rate < 0.0:
                raise ExperimentSpecLoweringError(
                    f"DYNAMIC_INPUT infusion {event.name!r} rate must be non-negative."
                )
            if rate is None:
                rate = amount / duration  # type: ignore[operator]
            elif amount is None:
                amount = rate * duration
            else:
                expected = rate * duration
                tolerance = 1e-9 * max(1.0, abs(amount), abs(expected))
                if abs(amount - expected) > tolerance:
                    raise ExperimentSpecLoweringError(
                        f"DYNAMIC_INPUT infusion {event.name!r} amount must equal "
                        "rate * duration after unit conversion."
                    )
            end = start + duration
            boundaries.extend((start, end))
            infusions.append(
                LoweredDynamicInfusionSpec(
                    name=event.name,
                    input_name=event.input,
                    input_index=input_names.index(event.input),
                    start=start,
                    end=end,
                    duration=duration,
                    rate=rate,
                    amount=amount,
                )
            )
        _require_dynamic_input_knots_on_grid(
            tuple(boundaries),
            time_grid,
            label="DYNAMIC_INPUT infusion start/end times",
            phase="dynamic execution",
        )
        return LoweredDynamicInputSpec(
            kind=DynamicInputKind.INFUSION,
            input_names=input_names,
            infusions=tuple(infusions),
            unit=spec.units.input,
        )

    raise ExperimentSpecLoweringError(
        f"Unsupported DYNAMIC_INPUT kind {dynamic_input.kind.value!r}."
    )


def _lower_dynamic_state_jumps(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    time_grid: tuple[float, ...],
) -> tuple[LoweredDynamicStateJumpSpec, ...]:
    if not spec.dynamic_state_jumps:
        return ()
    units = importlib.import_module("core.ownSetting.units")
    time_unit = units.ureg.parse_units(spec.time.unit or spec.units.time)  # type: ignore[union-attr]
    amount_unit = units.ureg.parse_units(spec.units.amount)
    state_indexes = {name: idx for idx, name in enumerate(contract.state_names)}
    lowered: list[LoweredDynamicStateJumpSpec] = []
    jump_times: list[float] = []
    for jump in spec.dynamic_state_jumps:
        if jump.target_state not in state_indexes:
            raise ExperimentSpecLoweringError(
                f"DYNAMIC_STATE_JUMPS jump {jump.name!r} references unknown state "
                f"{jump.target_state!r}."
            )
        time = _finite_dynamic_input_magnitude(
            jump.time,
            time_unit,
            units.ureg,
            f"DYNAMIC_STATE_JUMPS jump {jump.name!r} time",
        )
        amount = _finite_dynamic_input_magnitude(
            jump.amount,
            amount_unit,
            units.ureg,
            f"DYNAMIC_STATE_JUMPS jump {jump.name!r} amount",
        )
        if amount < 0.0:
            raise ExperimentSpecLoweringError(
                f"DYNAMIC_STATE_JUMPS jump {jump.name!r} amount must be non-negative."
            )
        lowered.append(
            LoweredDynamicStateJumpSpec(
                name=jump.name,
                target_state=jump.target_state,
                state_index=state_indexes[jump.target_state],
                time=time,
                amount=amount,
            )
        )
        jump_times.append(time)
    _require_dynamic_input_knots_on_grid(
        tuple(jump_times),
        time_grid,
        label="DYNAMIC_STATE_JUMPS jump times",
        phase="dynamic execution",
    )
    return tuple(lowered)


def _lower_dynamic_regimen_infusions(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    time_grid: tuple[float, ...],
) -> tuple[LoweredDynamicInfusionSpec, ...]:
    if contract.model_kind not in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
        return ()
    units = importlib.import_module("core.ownSetting.units")
    time_unit = units.ureg.parse_units(spec.time.unit or spec.units.time)  # type: ignore[union-attr]
    amount_unit = units.ureg.parse_units(spec.units.amount)
    input_unit = units.ureg.parse_units(spec.units.input)
    infusions: list[LoweredDynamicInfusionSpec] = []
    boundaries: list[float] = []
    for source_order, regimen, event, repeat_index, start in _expanded_dynamic_regimen_events(
        spec, time_unit
    ):
        if event.kind != DoseEventKind.INFUSION:
            continue
        if event.input not in contract.input_names:
            raise ExperimentSpecLoweringError(
                f"Regimen {regimen.name!r} infusion {event.name!r} references unknown "
                f"input {event.input!r}."
            )
        duration = _finite_dynamic_input_magnitude(
            event.duration,
            time_unit,
            units.ureg,
            f"regimen {regimen.name!r} infusion {event.name!r} duration",
        )
        amount = (
            _finite_dynamic_input_magnitude(
                event.amount,
                amount_unit,
                units.ureg,
                f"regimen {regimen.name!r} infusion {event.name!r} amount",
            )
            if event.amount is not None
            else None
        )
        rate = (
            _finite_dynamic_input_magnitude(
                event.rate,
                input_unit,
                units.ureg,
                f"regimen {regimen.name!r} infusion {event.name!r} rate",
            )
            if event.rate is not None
            else None
        )
        if rate is None:
            if amount is None:
                raise ExperimentSpecLoweringError(
                    f"Regimen {regimen.name!r} infusion {event.name!r} requires amount or rate."
                )
            rate = _rate_from_amount_duration(
                amount,
                duration,
                amount_unit=amount_unit,
                time_unit=time_unit,
                input_unit=input_unit,
            )
        elif amount is None:
            amount = _amount_from_rate_duration(
                rate,
                duration,
                amount_unit=amount_unit,
                time_unit=time_unit,
                input_unit=input_unit,
            )
        end = start + duration
        boundaries.extend((start, end))
        infusions.append(
            LoweredDynamicInfusionSpec(
                name=_dynamic_regimen_event_name(regimen.name, event.name, repeat_index),
                input_name=str(event.input),
                input_index=contract.input_names.index(str(event.input)),
                start=start,
                end=end,
                duration=duration,
                rate=rate,
                amount=amount,
                provenance={
                    "source": "regimen",
                    "regimen": regimen.name,
                    "event": event.name,
                    "tag": event.tag,
                    "source_order": source_order,
                    "repeat_index": repeat_index,
                },
            )
        )
    if boundaries:
        _require_dynamic_input_knots_on_grid(
            tuple(boundaries),
            time_grid,
            label="compact nonlinear/hybrid regimen infusion start/end times",
            phase="V0.6 phase 2",
        )
    return tuple(
        sorted(
            infusions,
            key=lambda event: (
                event.start,
                int(event.provenance.get("source_order", 0)),
                int(event.provenance.get("repeat_index", 0)),
                event.name,
            ),
        )
    )


def _merge_dynamic_regimen_infusions(
    dynamic_input: LoweredDynamicInputSpec,
    compact_infusions: tuple[LoweredDynamicInfusionSpec, ...],
) -> LoweredDynamicInputSpec:
    if not compact_infusions:
        return dynamic_input
    if dynamic_input.kind == DynamicInputKind.ZERO:
        return LoweredDynamicInputSpec(
            kind=DynamicInputKind.INFUSION,
            input_names=dynamic_input.input_names,
            infusions=compact_infusions,
            unit=dynamic_input.unit,
        )
    if dynamic_input.kind == DynamicInputKind.INFUSION:
        return LoweredDynamicInputSpec(
            kind=DynamicInputKind.INFUSION,
            input_names=dynamic_input.input_names,
            infusions=tuple((*dynamic_input.infusions, *compact_infusions)),
            unit=dynamic_input.unit,
        )
    raise ExperimentSpecLoweringError(
        "Compact nonlinear/hybrid infusion regimens can coexist only with absent "
        "DYNAMIC_INPUT or DYNAMIC_INPUT kind = infusion in V0.6 phase 2."
    )


def _lower_dynamic_regimen_state_jumps(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    time_grid: tuple[float, ...],
) -> tuple[LoweredDynamicStateJumpSpec, ...]:
    if contract.model_kind not in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}:
        return ()
    units = importlib.import_module("core.ownSetting.units")
    time_unit = units.ureg.parse_units(spec.time.unit or spec.units.time)  # type: ignore[union-attr]
    amount_unit = units.ureg.parse_units(spec.units.amount)
    jumps: list[LoweredDynamicStateJumpSpec] = []
    for source_order, regimen, event, repeat_index, time in _expanded_dynamic_regimen_events(
        spec, time_unit
    ):
        if event.kind != DoseEventKind.BOLUS:
            continue
        if event.target_state not in contract.state_names:
            raise ExperimentSpecLoweringError(
                f"Regimen {regimen.name!r} bolus {event.name!r} references unknown "
                f"target_state {event.target_state!r}."
            )
        amount = _finite_dynamic_input_magnitude(
            event.amount,
            amount_unit,
            units.ureg,
            f"regimen {regimen.name!r} bolus {event.name!r} amount",
        )
        jumps.append(
            LoweredDynamicStateJumpSpec(
                name=_dynamic_regimen_event_name(regimen.name, event.name, repeat_index),
                target_state=str(event.target_state),
                state_index=contract.state_names.index(str(event.target_state)),
                time=time,
                amount=amount,
                provenance={
                    "source": "regimen",
                    "regimen": regimen.name,
                    "event": event.name,
                    "tag": event.tag,
                    "source_order": source_order,
                    "repeat_index": repeat_index,
                },
            )
        )
    if jumps:
        _require_dynamic_input_knots_on_grid(
            tuple(jump.time for jump in jumps),
            time_grid,
            label="compact nonlinear/hybrid regimen bolus times",
            phase="V0.6 phase 2",
        )
    return tuple(
        sorted(
            jumps,
            key=lambda jump: (
                jump.time,
                int(jump.provenance.get("source_order", 0)),
                int(jump.provenance.get("repeat_index", 0)),
                jump.name,
            ),
        )
    )


def _expanded_dynamic_regimen_events(
    spec: ExperimentSpec,
    time_unit: Any,
) -> tuple[tuple[int, Any, Any, int, float], ...]:
    units = importlib.import_module("core.ownSetting.units")
    expanded: list[tuple[int, Any, Any, int, float]] = []
    source_order = 0
    for regimen in spec.regimens:
        for event in regimen.events:
            base_time = _finite_dynamic_input_magnitude(
                event.time,
                time_unit,
                units.ureg,
                f"regimen {regimen.name!r} event {event.name!r} time",
            )
            addl = int(event.addl or 0)
            interval = (
                _finite_dynamic_input_magnitude(
                    event.ii,
                    time_unit,
                    units.ureg,
                    f"regimen {regimen.name!r} event {event.name!r} ii",
                )
                if addl > 0
                else 0.0
            )
            for repeat_index in range(addl + 1):
                expanded.append(
                    (
                        source_order,
                        regimen,
                        event,
                        repeat_index,
                        base_time + repeat_index * interval,
                    )
                )
            source_order += 1
    return tuple(sorted(expanded, key=lambda item: (item[4], item[0], item[3])))


def _dynamic_regimen_event_name(
    regimen_name: str,
    event_name: str | None,
    repeat_index: int,
) -> str:
    base = f"{regimen_name}.{event_name or 'event'}"
    if repeat_index == 0:
        return base
    return f"{base}.{repeat_index}"


def _rate_from_amount_duration(
    amount: float,
    duration: float,
    *,
    amount_unit: Any,
    time_unit: Any,
    input_unit: Any,
) -> float:
    quantity = (amount * amount_unit) / (duration * time_unit)
    return float(quantity.to(input_unit).magnitude)


def _amount_from_rate_duration(
    rate: float,
    duration: float,
    *,
    amount_unit: Any,
    time_unit: Any,
    input_unit: Any,
) -> float:
    quantity = (rate * input_unit) * (duration * time_unit)
    return float(quantity.to(amount_unit).magnitude)


def _finite_dynamic_input_magnitude(
    value: Any,
    target_unit: Any,
    ureg: Any,
    label: str,
    *,
    source_unit: str | None = None,
) -> float:
    source = ureg.parse_units(source_unit) if source_unit else target_unit
    try:
        if isinstance(value, int | float) and not isinstance(value, bool):
            quantity = float(value) * source
        else:
            quantity = value if hasattr(value, "to") else ureg.Quantity(value)
            if hasattr(quantity, "to") and bool(getattr(quantity, "dimensionless", False)):
                quantity = float(quantity.magnitude) * source
        magnitude = (
            float(quantity.to(target_unit).magnitude)
            if hasattr(quantity, "to")
            else float(quantity)
        )
    except Exception as exc:
        raise ExperimentSpecLoweringError(
            f"Could not lower {label} {value!r} to unit {target_unit!s}."
        ) from exc
    if not math.isfinite(magnitude):
        raise ExperimentSpecLoweringError(f"{label} must be finite.")
    return magnitude


def _require_dynamic_input_knots_on_grid(
    times: tuple[float, ...],
    time_grid: tuple[float, ...],
    *,
    label: str = "DYNAMIC_INPUT piecewise_constant times",
    phase: str = "dynamic execution",
) -> None:
    tolerance = 1e-10 * max(1.0, *(abs(value) for value in time_grid))
    for knot in times:
        if not any(abs(knot - grid_value) <= tolerance for grid_value in time_grid):
            raise ExperimentSpecLoweringError(
                f"{label} must be present on the declared TIME grid in {phase}."
            )


def _lower_input_options(spec: ExperimentSpec) -> Any:
    InputOptions = importlib.import_module("core.scenarios.input_options").InputOptions
    if spec.input_options is None:
        return InputOptions()
    default_dt = InputOptions().default_bolus_dt
    if spec.input_options.default_bolus_duration is not None:
        units = importlib.import_module("core.ownSetting.units")
        default_dt = _quantity_magnitude(
            spec.input_options.default_bolus_duration,
            units.ureg.parse_units(spec.units.time),
            units.ureg,
            "default bolus duration",
        )
    return InputOptions(
        bolus_mode=spec.input_options.bolus_mode,
        default_bolus_dt=default_dt,
    )


def _lower_regimens(
    spec: ExperimentSpec,
    contract: ResolvedModelContract,
    input_options: Any,
) -> Mapping[str, Any]:
    study_api = importlib.import_module("core.scenarios.study_api")
    lowered: dict[str, Any] = {}
    for regimen in spec.regimens:
        events = (
            ()
            if contract.model_kind in {ModelKind.NONLINEAR.value, ModelKind.HYBRID.value}
            else tuple(_lower_event(event, spec, contract) for event in regimen.events)
        )
        lowered[regimen.name] = study_api.RegimenSpec(
            events=events,
            input_options=input_options,
            policy="replace",
            label=regimen.name,
        )
    return MappingProxyType(lowered)


def _lower_event(event: Any, spec: ExperimentSpec, contract: ResolvedModelContract) -> Any:
    DoseEvent = importlib.import_module("core.scenarios.dose_events").DoseEvent
    units = importlib.import_module("core.ownSetting.units")
    time_unit = units.ureg.parse_units(spec.units.time)
    amount_unit = units.ureg.parse_units(spec.units.amount)
    rate_unit = units.ureg.parse_units(spec.units.input)
    target = event.target if event.target is not None else event.cmt
    if not isinstance(target, str) or target not in contract.state_names:
        raise ExperimentSpecLoweringError(f"Cannot lower unresolved dose target {target!r}.")
    cmt = contract.state_names.index(target) + 1

    time = _quantity_magnitude(event.time, time_unit, units.ureg, "dose time")
    amount = _optional_magnitude(event.amount, amount_unit, units.ureg, "dose amount")
    rate = _optional_magnitude(event.rate, rate_unit, units.ureg, "infusion rate")
    duration = _optional_magnitude(event.duration, time_unit, units.ureg, "infusion duration")
    ii = _optional_magnitude(event.ii, time_unit, units.ureg, "dose interval")
    if event.kind == DoseEventKind.BOLUS:
        rate = None
        duration = None

    return DoseEvent(
        time=time,
        cmt=cmt,
        amt=amount,
        rate=rate,
        tinf=duration,
        ii=ii,
        addl=event.addl,
        ss=event.ss,
        tag=event.tag,
        time_unit=spec.units.time,
        amt_unit=spec.units.amount,
        rate_unit=spec.units.input if event.kind == DoseEventKind.INFUSION else None,
        meta=dict(event.metadata),
    )


def _lower_execution_policy(spec: ExperimentSpec) -> Any:
    ExecutionPolicy = importlib.import_module("core.scenarios.study_api").ExecutionPolicy
    return ExecutionPolicy(
        group_by=spec.execution.group_by or "none",
        compile_inputs_from=spec.execution.compile_inputs_from,
    )


def _lower_study(
    spec: ExperimentSpec,
    regimens: Mapping[str, Any],
    execution_policy: Any,
    *,
    population_materialization: PopulationMaterialization | None,
) -> Any:
    study_api = importlib.import_module("core.scenarios.study_api")
    levels = tuple(
        _lower_cohort(
            cohort,
            regimens,
            study_api,
            spec,
            population_materialization=population_materialization,
        )
        for cohort in spec.study.cohorts
    )
    if len(levels) > 1:
        levels = (
            study_api.cohort(
                _SYNTHETIC_ROOT_NAME,
                meta={_SYNTHETIC_ROOT_META_KEY: True},
                children=levels,
            ),
        )
    return study_api.StudyPlan(levels=levels, execution=execution_policy)


def _lower_cohort(
    cohort: Any,
    regimens: Mapping[str, Any],
    study_api: Any,
    spec: ExperimentSpec,
    *,
    population_materialization: PopulationMaterialization | None,
) -> Any:
    overrides = {item.parameter: _source_quantity(item.value) for item in cohort.overrides}
    symbols = dict(overrides)
    meta = dict(cohort.metadata)
    meta[_SYMBOLS_META_KEY] = symbols
    children: tuple[Any, ...] = ()

    assignment_variables = {
        assignment.symbol for arm in cohort.arms for assignment in arm.dose_assignments
    }
    arm_specs = _lower_arm_specs(cohort, regimens, study_api, spec)
    if arm_specs:
        if any(arm.scales for arm in cohort.arms):
            children = (
                study_api.sequence(
                    "arms",
                    arm_specs,
                    map_value=_arm_to_item_with_symbolic_scales,
                ),
            )
        else:
            # Native arm levels let run_study detect and preprocess dose regimens.
            children = (study_api.arms(*arm_specs),)

    scaling_variables = {str(variable) for arm in cohort.arms for variable in arm.scales.values()}
    for grid_decl in reversed(cohort.grids):
        if grid_decl.parameter in assignment_variables:
            # Absolute-dose grids are materialized into concrete native ArmSpecs.
            continue
        if grid_decl.parameter in scaling_variables:
            values = tuple(
                _DesignValue(
                    grid_decl.parameter,
                    _quantity_magnitude_in_default(value, spec.units.amount),
                )
                for value in grid_decl.values
            )
            level = study_api.sequence(
                grid_decl.name,
                values,
                map_value=_map_design_value,
                children=children,
            )
        else:
            level = study_api.grid(
                grid_decl.name,
                {grid_decl.parameter: tuple(_source_quantity(value) for value in grid_decl.values)},
                children=children,
            )
        children = (level,)

    if population_materialization is not None:
        children = (
            study_api.subjects(
                population_materialization.n,
                sampler=_population_subject_sampler(population_materialization),
                seed=population_materialization.seed,
                subject_id_key="subject_id",
                meta_seed_key="population_seed",
                name="population_subjects",
                children=children,
            ),
        )

    return study_api.cohort(
        cohort.name,
        overrides=overrides,
        meta=meta,
        children=children,
    )


def _population_subject_sampler(
    materialization: PopulationMaterialization,
) -> Any:
    subjects = tuple(materialization.subjects)

    def _sample(
        _rng: Any, _ctx: Mapping[str, Any], index: int
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        try:
            subject = subjects[index]
        except IndexError as exc:
            raise ExperimentSpecLoweringError(
                f"Population subject index {index} is outside the materialized population."
            ) from exc
        return (
            dict(subject.parameter_overrides),
            _population_subject_metadata(subject, materialization),
        )

    return _sample


def _population_subject_metadata(
    subject: Any,
    materialization: PopulationMaterialization,
) -> dict[str, Any]:
    meta = {
        "subject_id": subject.subject_id,
        "population_seed": materialization.seed,
    }
    meta.update(dict(subject.metadata))
    for name, value in subject.covariates.items():
        meta[f"covariate.{name}"] = _metadata_scalar(value)
    for name, value in subject.random_effects.items():
        meta[f"eta.{name}"] = _metadata_scalar(value)
    return meta


def _metadata_scalar(value: Any) -> Any:
    magnitude = getattr(value, "magnitude", value)
    try:
        if hasattr(magnitude, "item"):
            magnitude = magnitude.item()
    except Exception:
        pass
    if isinstance(magnitude, int | float | str | bool) or magnitude is None:
        return magnitude
    return str(magnitude)


def _lower_arm_specs(
    cohort: Any,
    regimens: Mapping[str, Any],
    study_api: Any,
    spec: ExperimentSpec,
) -> tuple[Any, ...]:
    assignment_symbols = tuple(
        dict.fromkeys(
            assignment.symbol for arm in cohort.arms for assignment in arm.dose_assignments
        )
    )
    if not assignment_symbols:
        return tuple(
            study_api.ArmSpec(
                name=arm.name,
                regimen=None if arm.regimen == "none" else regimens[arm.regimen],
                meta={_ARM_SCALES_META_KEY: dict(arm.scales)} if arm.scales else {},
            )
            for arm in cohort.arms
        )
    if spec.version not in _ABSOLUTE_DOSE_VERSIONS:
        raise ExperimentSpecLoweringError(
            "Absolute dose assignment requires .experimentspec VERSION: 1.0."
        )
    unsupported = tuple(
        assignment.kind
        for arm in cohort.arms
        for assignment in arm.dose_assignments
        if assignment.kind != DoseAssignmentKind.SET_AMOUNT
    )
    if unsupported:
        raise ExperimentSpecLoweringError(
            f"Unsupported absolute dose assignment kind(s): {', '.join(map(str, unsupported))}."
        )

    grid_by_symbol = {grid.parameter: grid for grid in cohort.grids}
    missing = tuple(symbol for symbol in assignment_symbols if symbol not in grid_by_symbol)
    if missing:
        raise ExperimentSpecLoweringError(
            "Absolute dose assignment symbol(s) do not resolve to cohort-local grids: "
            + ", ".join(missing)
        )
    choices = tuple(
        tuple(
            _DesignValue(symbol, _absolute_dose_magnitude(value, spec.units.amount))
            for value in grid_by_symbol[symbol].values
        )
        for symbol in assignment_symbols
    )

    lowered: list[Any] = []
    for selected in product(*choices):
        values = {item.symbol: item.value for item in selected}
        grid_names = {symbol: grid_by_symbol[symbol].name for symbol in assignment_symbols}
        for arm in cohort.arms:
            regimen = None if arm.regimen == "none" else regimens[arm.regimen]
            assignment_meta: dict[str, Any] = {}
            if arm.dose_assignments:
                if regimen is None:
                    raise ExperimentSpecLoweringError(
                        f"Arm {arm.name!r} cannot assign absolute doses without a regimen."
                    )
                regimen = _regimen_with_absolute_doses(regimen, arm, values, spec.units.amount)
                assignment_meta = _dose_assignment_metadata(
                    arm, values, grid_names, spec.units.amount
                )
            suffix = ",".join(
                f"{symbol}={values[symbol]:g} {spec.units.amount}" for symbol in assignment_symbols
            )
            meta = {
                "original_arm": arm.name,
                "dose_grid_name": _single_or_tuple(
                    tuple(grid_names[symbol] for symbol in assignment_symbols)
                ),
                "dose_symbol": _single_or_tuple(assignment_symbols),
                "dose_value": _single_or_tuple(
                    tuple(values[symbol] for symbol in assignment_symbols)
                ),
                "dose_unit": _single_or_tuple(tuple(spec.units.amount for _ in assignment_symbols)),
                **assignment_meta,
            }
            if arm.scales:
                meta[_ARM_SCALES_META_KEY] = dict(arm.scales)
            lowered.append(
                study_api.ArmSpec(
                    name=f"{arm.name}[{suffix}]",
                    regimen=regimen,
                    meta=meta,
                )
            )
    return tuple(lowered)


def _regimen_with_absolute_doses(
    regimen: Any, arm: Any, values: Mapping[str, float], amount_unit: str
) -> Any:
    assignments = {assignment.tag: assignment.symbol for assignment in arm.dose_assignments}
    if assignments.keys() & arm.scales.keys():
        raise ExperimentSpecLoweringError(
            f"Arm {arm.name!r} cannot scale and assign the same dose tag."
        )
    matches = {tag: 0 for tag in assignments}
    events: list[Any] = []
    for event in regimen.events:
        symbol = assignments.get(event.tag)
        if symbol is None:
            events.append(event)
            continue
        if event.rate is not None or event.tinf is not None:
            raise ExperimentSpecLoweringError(
                f"Absolute dose assignment for tag {event.tag!r} supports bolus events only."
            )
        matches[event.tag] += 1
        events.append(replace(event, amt=values[symbol], amt_unit=amount_unit))
    invalid = tuple(tag for tag, count in matches.items() if count != 1)
    if invalid:
        raise ExperimentSpecLoweringError(
            f"Absolute dose assignment tag(s) must match exactly one event: {', '.join(invalid)}."
        )
    return replace(regimen, events=tuple(events))


def _dose_assignment_metadata(
    arm: Any,
    values: Mapping[str, float],
    grid_names: Mapping[str, str],
    amount_unit: str,
) -> dict[str, Any]:
    assignments = tuple(arm.dose_assignments)
    return {
        "dose_assignment_tag": _single_or_tuple(tuple(item.tag for item in assignments)),
        "dose_assignment_symbol": _single_or_tuple(tuple(item.symbol for item in assignments)),
        "dose_assignment_grid": _single_or_tuple(
            tuple(grid_names[item.symbol] for item in assignments)
        ),
        "dose_assignment_value": _single_or_tuple(
            tuple(values[item.symbol] for item in assignments)
        ),
        "dose_assignment_unit": _single_or_tuple(tuple(amount_unit for _ in assignments)),
    }


def _single_or_tuple(values: tuple[Any, ...]) -> Any:
    return values[0] if len(values) == 1 else values


def _map_design_value(
    value: _DesignValue, ctx: Mapping[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    symbols = dict(ctx.get(_SYMBOLS_META_KEY, {}) or {})
    symbols[value.symbol] = value.value
    return {}, {
        "level": value.symbol,
        "value": value.value,
        "label": f"{value.symbol}={value.value}",
        _SYMBOLS_META_KEY: symbols,
    }


def _arm_to_item_with_symbolic_scales(
    arm: Any, ctx: Mapping[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    arm_to_item = importlib.import_module("core.scenarios.study_compile").arm_to_item
    overrides, meta = arm_to_item(arm, ctx)
    scale_variables = dict(meta.pop(_ARM_SCALES_META_KEY, {}) or {})
    symbols = dict(ctx.get(_SYMBOLS_META_KEY, {}) or {})
    if scale_variables:
        meta["dose_scale_by_tag_therapy"] = {
            str(tag): _scale_factor(symbols[str(variable)], str(variable))
            for tag, variable in scale_variables.items()
        }
    return overrides, meta


def _scale_factor(value: Any, symbol: str) -> float:
    magnitude = getattr(value, "magnitude", value)
    try:
        return float(magnitude)
    except Exception as exc:
        raise ExperimentSpecLoweringError(
            f"Scaling variable {symbol!r} could not be converted to a numeric factor."
        ) from exc


def _lower_sim_spec(
    time_vector: Any,
    initial_state: Any,
    contract: ResolvedModelContract,
) -> Any:
    SimSpec = importlib.import_module("core.scenarios.engines.simulation_manager").SimSpec
    # The existing dose-event runner merges events into a correctly-sized base input.
    zero_input = tuple(0.0 for _ in contract.input_names)
    return SimSpec(t=time_vector, A0=initial_state, u=zero_input)


def _lower_runner_spec(spec: ExperimentSpec) -> Any:
    RunnerSpec = importlib.import_module("core.scenarios.runners").RunnerSpec
    return RunnerSpec(
        backend=spec.execution.backend,
        variant=spec.model.variant,
    )


def _lower_outputs(spec: ExperimentSpec) -> tuple[LoweredOutputSpec, ...]:
    if spec.outputs is None:
        return ()
    return tuple(
        LoweredOutputSpec(
            name=variable.name,
            source_kind=str(variable.source_kind.value),
            source_name=variable.source_name,
            unit=variable.unit,
        )
        for variable in spec.outputs.variables
    )


def _lower_datasets(spec: ExperimentSpec) -> tuple[LoweredDatasetSpec, ...]:
    output_by_name = {
        variable.name: variable
        for variable in (() if spec.outputs is None else spec.outputs.variables)
    }
    return tuple(
        LoweredDatasetSpec(
            name=dataset.name,
            kind=dataset.kind,
            variables=tuple(
                _lower_dataset_variable(variable, output_by_name) for variable in dataset.variables
            ),
            id_from_meta=dataset.id_from_meta,
            meta_cols=dataset.meta_cols,
            sample_times=dataset.sample_times,
            sample_time_unit=spec.units.time,
            tol=float(dataset.tol),
            interp=dataset.interp,
            interp_explicit=dataset.interp_explicit,
            include_failed=dataset.include_failed,
            include_dose_events=dataset.include_dose_events,
            observations=dataset.observations,
            events=dataset.events,
            obs_var=dataset.obs_var,
            conc_var=dataset.conc_var,
            value_column=dataset.value_column,
            id_col=dataset.id_col,
            time_col=dataset.time_col,
            target_cmt=dataset.target_cmt,
            include_tag=dataset.include_tag,
            expand_addl=dataset.expand_addl,
            require_exportable_regimen=dataset.require_exportable_regimen,
            dose_time_unit=dataset.dose_time_unit,
            dose_amount_unit=dataset.dose_amount_unit,
            dose_rate_unit=dataset.dose_rate_unit,
            include_unit_cols=dataset.include_unit_cols,
        )
        for dataset in spec.datasets
    )


def _lower_metrics(spec: ExperimentSpec) -> tuple[LoweredMetricSpec, ...]:
    return tuple(_lower_metric(metric) for metric in spec.metrics)


def _lower_summaries(spec: ExperimentSpec) -> tuple[LoweredSummarySpec, ...]:
    return tuple(_lower_summary(summary, index) for index, summary in enumerate(spec.summaries))


def _lower_summary(summary: SummaryDecl, index: int) -> LoweredSummarySpec:
    return LoweredSummarySpec(
        name=summary.name,
        source_kind=summary.source_kind.value,
        source_name=summary.source_name,
        variable=summary.variable,
        value_column=summary.value_column or "VALUE",
        group_by=summary.group_by,
        statistics=tuple(statistic.value for statistic in summary.statistics),
        provenance={
            "source": "summaries",
            "source_order": index,
            "source_kind": summary.source_kind.value,
            "source_name": summary.source_name,
        },
    )


def _lower_residual_errors(spec: ExperimentSpec) -> tuple[LoweredResidualErrorSpec, ...]:
    dataset_by_name = {dataset.name: dataset for dataset in spec.datasets}
    lowered: list[LoweredResidualErrorSpec] = []
    for index, error in enumerate(spec.residual_errors):
        dataset = dataset_by_name[error.applies_to_dataset]
        variable = next(
            variable
            for variable in dataset.variables
            if isinstance(variable, DatasetVariableDecl)
            and variable.name == error.applies_to_variable
        )
        target_unit = _residual_variable_unit(spec, variable)
        sigma_add, sigma_add_unit = _lower_residual_sigma_add(
            error.sigma_add,
            target_unit=target_unit,
        )
        lowered.append(
            LoweredResidualErrorSpec(
                name=error.name,
                target_dataset=error.applies_to_dataset,
                target_variable=error.applies_to_variable,
                kind=error.kind.value,
                sigma_add=sigma_add,
                sigma_add_unit=sigma_add_unit,
                sigma_prop=_lower_residual_dimensionless(error.sigma_prop),
                sigma_log=_lower_residual_dimensionless(error.sigma_log),
                seed=_lower_residual_seed(error.seed),
                provenance={
                    "source": "residual_error",
                    "source_order": index,
                    "target_dataset": error.applies_to_dataset,
                    "target_variable": error.applies_to_variable,
                },
            )
        )
    return tuple(lowered)


def _lower_occasions(spec: ExperimentSpec) -> tuple[LoweredOccasionSpec, ...]:
    lowered: list[LoweredOccasionSpec] = []
    for occasion_index, occasion in enumerate(spec.occasions):
        intervals: list[LoweredOccasionIntervalSpec] = []
        for interval_index, interval in enumerate(occasion.intervals):
            intervals.append(
                LoweredOccasionIntervalSpec(
                    label=interval.label,
                    start=_lower_time_quantity(interval.start, spec.units.time),
                    end=_lower_time_quantity(interval.end, spec.units.time),
                    unit=spec.units.time,
                    provenance={
                        "source": "occasion",
                        "source_order": occasion_index,
                        "interval_order": interval_index,
                        "occasion": occasion.name,
                    },
                )
            )
        lowered.append(
            LoweredOccasionSpec(
                name=occasion.name,
                intervals=tuple(intervals),
                provenance={
                    "source": "occasion",
                    "source_order": occasion_index,
                },
            )
        )
    return tuple(lowered)


def _lower_iov_effects(spec: ExperimentSpec) -> tuple[LoweredIOVEffectSpec, ...]:
    lowered: list[LoweredIOVEffectSpec] = []
    for index, effect in enumerate(spec.iov_effects):
        lowered.append(
            LoweredIOVEffectSpec(
                name=effect.name,
                target_parameter=effect.target_name,
                occasion=effect.occasion,
                distribution=effect.distribution.kind.value,
                mean=_lower_iov_dimensionless(effect.distribution.mean),
                sigma=_lower_iov_dimensionless(effect.distribution.sigma),
                transform=effect.transform.value,
                seed=_lower_iov_seed(effect.seed),
                provenance={
                    "source": "iov",
                    "source_order": index,
                    "target_kind": effect.target_kind,
                    "target_parameter": effect.target_name,
                    "occasion": effect.occasion,
                },
            )
        )
    return tuple(lowered)


def _lower_metric(metric: MetricDecl) -> LoweredMetricSpec:
    return LoweredMetricSpec(
        name=metric.name,
        kind=metric.kind.value,
        source_type=metric.source.source_type.value,
        source_name=metric.source.name,
        options=metric.options,
        group_by=metric.group_by,
        unit=metric.unit,
        label=metric.label,
        description=metric.description,
    )


def _residual_variable_unit(spec: ExperimentSpec, variable: DatasetVariableDecl) -> str | None:
    if variable.target_unit:
        return variable.target_unit
    if variable.source_kind is DatasetSourceKind.STATE:
        return spec.units.amount
    return None


def _lower_residual_sigma_add(
    value: Any | None,
    *,
    target_unit: str | None,
) -> tuple[float | None, str | None]:
    if value is None:
        return None, None
    if target_unit is None:
        raise ExperimentSpecLoweringError(
            "Residual-error sigma_add requires a validated target variable unit."
        )
    units = importlib.import_module("core.ownSetting.units")
    unit = units.ureg.parse_units(target_unit)
    quantity = units.ureg.Quantity(value).to(unit)
    return float(quantity.magnitude), target_unit


def _lower_residual_dimensionless(value: Any | None) -> float | None:
    if value is None:
        return None
    units = importlib.import_module("core.ownSetting.units")
    quantity = units.ureg.Quantity(value)
    if not bool(getattr(quantity, "dimensionless", False)):
        raise ExperimentSpecLoweringError("Residual-error sigma must be dimensionless.")
    return float(quantity.magnitude)


def _lower_residual_seed(value: Any | None) -> int | None:
    if value is None:
        return None
    return int(value)


def _lower_time_quantity(value: Any, target_unit: str) -> float:
    units = importlib.import_module("core.ownSetting.units")
    quantity = units.ureg.Quantity(value).to(target_unit)
    return float(quantity.magnitude)


def _lower_iov_dimensionless(value: Any) -> float:
    units = importlib.import_module("core.ownSetting.units")
    quantity = units.ureg.Quantity(value)
    if not bool(getattr(quantity, "dimensionless", False)):
        raise ExperimentSpecLoweringError("IOV distribution values must be dimensionless.")
    return float(quantity.magnitude)


def _lower_iov_seed(value: Any | None) -> int | None:
    if value is None:
        return None
    return int(value)


def _lower_dataset_variable(
    variable: DatasetVariableDecl | str,
    output_by_name: Mapping[str, Any],
) -> LoweredDatasetVariableSpec:
    if isinstance(variable, DatasetVariableDecl):
        return LoweredDatasetVariableSpec(
            name=variable.name,
            source_kind=variable.source_kind.value,
            refs=variable.refs,
            target_unit=variable.target_unit,
            label=variable.label,
        )
    output = output_by_name.get(variable)
    if output is None:
        raise ExperimentSpecLoweringError(
            f"Legacy dataset variable {variable!r} does not resolve to a declared output."
        )
    source_kind = (
        DatasetSourceKind.OUTPUT.value
        if output.source_kind == OutputSourceKind.OBSERVABLE
        else DatasetSourceKind.STATE.value
    )
    return LoweredDatasetVariableSpec(
        name=output.name,
        source_kind=source_kind,
        refs=(output.source_name,),
        target_unit=output.unit,
    )


def _provenance(spec: ExperimentSpec, model_resolution: ModelResolution) -> Mapping[str, Any]:
    synthetic_root_used = len(spec.study.cohorts) > 1
    assignment_arms = tuple(
        f"{cohort.name}/{arm.name}"
        for cohort in spec.study.cohorts
        for arm in cohort.arms
        if arm.dose_assignments
    )
    return {
        "experiment_name": spec.name,
        "experiment_version": spec.version,
        "source_name": spec.source_name,
        "model_module": spec.model.module,
        "model_factory": spec.model.factory,
        "model_variant": spec.model.variant,
        "model_resolution": model_resolution.as_provenance(),
        "engine": spec.execution.engine.value,
        "execution_mode": spec.execution.mode.value,
        "compile_inputs_from": spec.execution.compile_inputs_from,
        "group_by": spec.execution.group_by,
        "return_params": spec.execution.return_params,
        "synthetic_root_used": synthetic_root_used,
        "synthetic_root_name": _SYNTHETIC_ROOT_NAME if synthetic_root_used else None,
        "top_level_user_cohorts": tuple(cohort.name for cohort in spec.study.cohorts),
        "dataset_names": tuple(dataset.name for dataset in spec.datasets),
        "dataset_sample_time_unit": spec.units.time if spec.datasets else None,
        "metric_names": tuple(metric.name for metric in spec.metrics),
        "absolute_dose_assignment_used": bool(assignment_arms),
        "absolute_dose_assignment_arms": assignment_arms,
        "population_materialized": spec.population is not None or bool(spec.covariates),
    }


def _source_quantity(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    ureg = importlib.import_module("core.ownSetting.units").ureg
    try:
        return ureg.Quantity(value)
    except Exception as exc:
        raise ExperimentSpecLoweringError(f"Could not parse source quantity {value!r}.") from exc


def _decl_value(value: Any) -> Any:
    return value.value if hasattr(value, "value") else value


def _quantity_magnitude_in_default(value: Any, default_unit: str) -> float:
    units = importlib.import_module("core.ownSetting.units")
    return _quantity_magnitude(
        value, units.ureg.parse_units(default_unit), units.ureg, "grid value"
    )


def _absolute_dose_magnitude(value: Any, amount_unit: str) -> float:
    units = importlib.import_module("core.ownSetting.units")
    try:
        quantity = value if hasattr(value, "to") else units.ureg.Quantity(value)
        if bool(getattr(quantity, "dimensionless", False)):
            raise ValueError("absolute dose values must carry an amount unit")
        magnitude = float(quantity.to(units.ureg.parse_units(amount_unit)).magnitude)
        if magnitude <= 0:
            raise ValueError("absolute dose values must be positive")
        return magnitude
    except Exception as exc:
        raise ExperimentSpecLoweringError(
            f"Absolute dose grid value {value!r} must be a positive amount-compatible "
            f"quantity in {amount_unit!r}."
        ) from exc


def _quantity_magnitude(value: Any, unit: Any, ureg: Any, label: str) -> float:
    if value is None:
        raise ExperimentSpecLoweringError(f"{label} is required.")
    try:
        if isinstance(value, int | float) and not isinstance(value, bool):
            return float(value)
        quantity = value if hasattr(value, "to") else ureg.Quantity(value)
        if hasattr(quantity, "to"):
            if bool(getattr(quantity, "dimensionless", False)):
                return float(quantity.magnitude)
            return float(quantity.to(unit).magnitude)
        return float(quantity)
    except Exception as exc:
        raise ExperimentSpecLoweringError(
            f"Could not lower {label} {value!r} to unit {unit!s}."
        ) from exc


def _optional_magnitude(value: Any, unit: Any, ureg: Any, label: str) -> float | None:
    return None if value is None else _quantity_magnitude(value, unit, ureg, label)


__all__ = [
    "ExperimentSpecLoweringError",
    "LoweredDatasetSpec",
    "LoweredDatasetVariableSpec",
    "LoweredDynamicInfusionSpec",
    "LoweredDynamicInputSpec",
    "LoweredDynamicRuntimeSpec",
    "LoweredDynamicStateJumpSpec",
    "LoweredExperiment",
    "LoweredIOVEffectSpec",
    "LoweredMetricSpec",
    "LoweredOccasionIntervalSpec",
    "LoweredOccasionSpec",
    "LoweredOutputSpec",
    "LoweredResidualErrorSpec",
    "LoweredSummarySpec",
    "lower_experiment_spec",
]

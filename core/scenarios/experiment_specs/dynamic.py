"""Controlled deterministic dynamic execution for ``.experimentspec``.

This module is intentionally narrow. It reuses existing model/runtime APIs and
does not compile inputs, build datasets, compute metrics, or introduce a new
runner framework.
"""

from __future__ import annotations

import importlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from .cases import MaterializedExperimentCase
from .diagnostics import ExperimentSpecError
from .ir import DynamicInputKind, ExecutionMode, ModelKind
from .lowering import LoweredDynamicRuntimeSpec, LoweredExperiment

_DYNAMIC_DATASET_METRICS = frozenset({"auc", "aumc", "cmax", "tmax", "clast"})
_DYNAMIC_EXPLICIT_DOSE_MOMENT_METRICS = frozenset({"cl_moments", "vss_moments", "mrt_moments"})
_DYNAMIC_EXPLICIT_VCLZ_METRICS = frozenset({"vclz_moments"})


class ExperimentSpecDynamicExecutionError(ExperimentSpecError):
    """Raised when a dynamic experiment cannot execute safely."""


@dataclass(frozen=True)
class DynamicRunOutcome:
    """Minimal outcome wrapper for controlled dynamic v0.4 execution."""

    case_idx: int
    model_kind: str
    t: Any
    A: Any
    params: Any = None
    state_names: tuple[str, ...] = ()
    outputs: Mapping[str, Any] = field(default_factory=dict)
    output_units: Mapping[str, str | None] = field(default_factory=dict)
    output_labels: Mapping[str, str | None] = field(default_factory=dict)
    discontinuity_times: tuple[float, ...] = ()
    result: Any = None
    meta: Mapping[str, Any] = field(default_factory=dict)
    overrides: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "state_names", tuple(self.state_names))
        object.__setattr__(self, "outputs", _freeze_mapping(self.outputs))
        object.__setattr__(self, "output_units", _freeze_mapping(self.output_units))
        object.__setattr__(self, "output_labels", _freeze_mapping(self.output_labels))
        object.__setattr__(
            self,
            "discontinuity_times",
            tuple(float(value) for value in self.discontinuity_times),
        )
        object.__setattr__(self, "meta", _freeze_mapping(self.meta))
        object.__setattr__(self, "overrides", _freeze_mapping(self.overrides))
        object.__setattr__(self, "provenance", _freeze_mapping(self.provenance))


def execute_dynamic_experiment(
    lowered: LoweredExperiment,
    materialized_cases: Sequence[MaterializedExperimentCase],
) -> tuple[DynamicRunOutcome, ...]:
    """Execute the supported deterministic nonlinear/hybrid-split subset."""

    runtime = lowered.dynamic_runtime
    if runtime is None:
        raise ExperimentSpecDynamicExecutionError(
            "Dynamic execution requires a lowered dynamic runtime contract."
        )
    if runtime.model_kind is ModelKind.NONLINEAR:
        _require_supported_nonlinear_subset(lowered, runtime)
        return _execute_nonlinear_cases(lowered, runtime, tuple(materialized_cases))
    if runtime.model_kind is ModelKind.HYBRID:
        _require_supported_hybrid_subset(lowered, runtime)
        return _execute_hybrid_cases(lowered, runtime, tuple(materialized_cases))
    raise ExperimentSpecDynamicExecutionError(
        "Dynamic execution in v0.4 supports only the restricted nonlinear and "
        "HybridLinNLModel split execution subsets."
    )


def _require_supported_nonlinear_subset(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
) -> None:
    _require_common_dynamic_subset(lowered, runtime, label="Nonlinear")
    if lowered.spec.input_options is not None:
        raise ExperimentSpecDynamicExecutionError(
            "Nonlinear input/event execution is not implemented in v0.4 phase 3; "
            "zero-input execution is allowed only for specs without declared nonlinear input events."
        )


def _require_supported_hybrid_subset(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
) -> None:
    _require_common_dynamic_subset(lowered, runtime, label="Hybrid split")
    if lowered.spec.input_options is not None:
        raise ExperimentSpecDynamicExecutionError(
            "Hybrid split input/event execution is not implemented in v0.4 phase 4; "
            "zero-input execution is allowed only for specs without declared hybrid input events."
        )


def _require_common_dynamic_subset(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
    *,
    label: str,
) -> None:
    spec = lowered.spec
    if spec.execution.mode != ExecutionMode.SIMULATION:
        raise ExperimentSpecDynamicExecutionError(
            f"{label} execution in v0.4 requires EXECUTION mode = simulation."
        )
    invalid_metrics = tuple(
        metric.name
        for metric in lowered.metric_specs
        if metric.kind
        not in _DYNAMIC_DATASET_METRICS
        | _DYNAMIC_EXPLICIT_DOSE_MOMENT_METRICS
        | _DYNAMIC_EXPLICIT_VCLZ_METRICS
        or metric.source_type != "dataset"
    )
    if invalid_metrics:
        raise ExperimentSpecDynamicExecutionError(
            f"{label} dynamic metric execution supports dataset/profile metrics "
            "auc, aumc, cmax, tmax, clast, plus explicit-dose dynamic moment "
            "metrics cl_moments, vss_moments, mrt_moments, and vclz_moments, "
            "with source = dataset <long_dataset>. Unsupported metric(s): "
            f"{', '.join(invalid_metrics)}."
        )
    unsupported_regimen_events = _unsupported_dynamic_regimen_events(spec)
    if unsupported_regimen_events:
        raise ExperimentSpecDynamicExecutionError(
            "Nonlinear/hybrid compact regimen execution in V0.6 phase 2 requires "
            "explicit bolus target_state or infusion input declarations; unsupported "
            f"event(s): {', '.join(unsupported_regimen_events)}."
        )
    time_grid = runtime.time_grid
    if time_grid is None or len(time_grid) < 2:
        raise ExperimentSpecDynamicExecutionError(
            f"{label} execution requires a deterministic TIME grid with at least two points."
        )
    if any(next_time <= time for time, next_time in zip(time_grid, time_grid[1:], strict=False)):
        raise ExperimentSpecDynamicExecutionError(
            f"{label} execution requires strictly increasing TIME values."
        )


def _unsupported_dynamic_regimen_events(lowered_spec: Any) -> tuple[str, ...]:
    unsupported: list[str] = []
    for regimen in lowered_spec.regimens:
        for event in regimen.events:
            event_name = event.name or event.kind.value
            label = f"{regimen.name}.{event_name}"
            if event.cmt is not None or event.target is not None or event.ss is not None:
                unsupported.append(label)
                continue
            if event.kind.value == "bolus":
                if not event.target_state or event.input is not None:
                    unsupported.append(label)
            elif event.kind.value == "infusion":
                if not event.input or event.target_state is not None:
                    unsupported.append(label)
            else:
                unsupported.append(label)
    return tuple(unsupported)


def _execute_nonlinear_cases(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
    materialized_cases: tuple[MaterializedExperimentCase, ...],
) -> tuple[DynamicRunOutcome, ...]:
    nolinmodels = importlib.import_module("core.models_py.nolinmodels")
    if not isinstance(lowered.model, nolinmodels.NonLinModel):
        raise ExperimentSpecDynamicExecutionError(
            "Nonlinear execution requires a core.models_py.nolinmodels.NonLinModel."
        )
    manager_mod = importlib.import_module("core.scenarios.engines.simulation_manager_nl")
    SimSpecNL = manager_mod.SimSpecNL
    SimJobNL = manager_mod.SimJobNL
    SimulationManagerNL = manager_mod.SimulationManagerNL
    ureg = importlib.import_module("core.ownSetting.units").ureg

    try:
        with SimulationManagerNL(
            lowered.model,
            backend="serial",
            n_workers=1,
            cache_systems=False,
        ) as manager:
            results = []
            for case in materialized_cases:
                t = _time_quantity(runtime, ureg)
                a0 = _initial_state_quantity(lowered, runtime, ureg)
                u, _ = _dynamic_input_runtime(lowered, runtime, ureg, case=case)
                state_jumps = _dynamic_state_jumps_runtime(lowered, runtime, ureg, case=case)
                sim_spec = SimSpecNL(t=t, A0=a0, u=u, state_jumps=state_jumps)
                job = SimJobNL(
                    overrides=_parameter_overrides(case, runtime), tag=str(case.case_idx)
                )
                results.append(
                    manager.run_one(
                        sim_spec,
                        job,
                        return_params=lowered.spec.execution.return_params,
                        return_mats=False,
                        t_unit=ureg.parse_units(runtime.time_unit or lowered.spec.units.time),
                        A_out_unit=ureg.parse_units(lowered.spec.units.amount),
                    )
                )
    except Exception as exc:
        raise ExperimentSpecDynamicExecutionError(
            f"Nonlinear dynamic execution failed for experiment {lowered.spec.name!r}: {exc}"
        ) from exc

    provenance = {
        "experiment_name": lowered.spec.name,
        "experiment_version": lowered.spec.version,
        "execution_backend": "dynamic_nonlinear",
    }
    outcomes: list[DynamicRunOutcome] = []
    for case, result in zip(materialized_cases, results, strict=True):
        discontinuity_times = _dynamic_state_discontinuity_times(runtime, case=case)
        outputs, output_units, output_labels = _dynamic_observable_outputs(
            lowered, runtime, case, result
        )
        outcomes.append(
            DynamicRunOutcome(
                case_idx=case.case_idx,
                model_kind=runtime.model_kind.value,
                t=result.t,
                A=result.A,
                params=result.params,
                state_names=runtime.state_names,
                outputs=outputs,
                output_units=output_units,
                output_labels=output_labels,
                discontinuity_times=discontinuity_times,
                result=result,
                meta=case.meta,
                overrides=case.overrides,
                provenance=provenance,
            )
        )
    return tuple(outcomes)


def _execute_hybrid_cases(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
    materialized_cases: tuple[MaterializedExperimentCase, ...],
) -> tuple[DynamicRunOutcome, ...]:
    hybridmodels = importlib.import_module("core.models_py.hybridmodels")
    if not isinstance(lowered.model, hybridmodels.HybridLinNLModel):
        raise ExperimentSpecDynamicExecutionError(
            "Hybrid split execution requires a core.models_py.hybridmodels.HybridLinNLModel."
        )
    manager_mod = importlib.import_module("core.scenarios.engines.simulation_manager_split")
    SplitSpec = manager_mod.SplitSpec
    SimJobSplit = manager_mod.SimJobSplit
    SimulationManagerSplit = manager_mod.SimulationManagerSplit
    ureg = importlib.import_module("core.ownSetting.units").ureg

    try:
        with SimulationManagerSplit(
            lowered.model,
            backend="serial",
            n_workers=1,
            cache_systems=False,
            cache_zoh=False,
        ) as manager:
            results = []
            for case in materialized_cases:
                t = _time_quantity(runtime, ureg)
                a0 = _initial_state_quantity(lowered, runtime, ureg)
                u, u_change_times = _dynamic_input_runtime(lowered, runtime, ureg, case=case)
                state_jumps = _dynamic_state_jumps_runtime(lowered, runtime, ureg, case=case)
                split_spec = SplitSpec(
                    t=t,
                    A0=a0,
                    u=u,
                    u_change_times=u_change_times,
                    state_jumps=state_jumps,
                    A_out_unit=ureg.parse_units(lowered.spec.units.amount),
                )
                job = SimJobSplit(
                    overrides=_parameter_overrides(case, runtime),
                    tag=str(case.case_idx),
                )
                results.append(
                    manager.run_one(
                        split_spec,
                        job,
                        return_params=lowered.spec.execution.return_params,
                        return_mats=False,
                        t_unit=ureg.parse_units(runtime.time_unit or lowered.spec.units.time),
                        A_out_unit=ureg.parse_units(lowered.spec.units.amount),
                    )
                )
    except Exception as exc:
        raise ExperimentSpecDynamicExecutionError(
            f"Hybrid split dynamic execution failed for experiment {lowered.spec.name!r}: {exc}"
        ) from exc

    provenance = {
        "experiment_name": lowered.spec.name,
        "experiment_version": lowered.spec.version,
        "execution_backend": "dynamic_hybrid_split",
    }
    outcomes: list[DynamicRunOutcome] = []
    for case, result in zip(materialized_cases, results, strict=True):
        discontinuity_times = _dynamic_state_discontinuity_times(runtime, case=case)
        outputs, output_units, output_labels = _dynamic_observable_outputs(
            lowered, runtime, case, result
        )
        outcomes.append(
            DynamicRunOutcome(
                case_idx=case.case_idx,
                model_kind=runtime.model_kind.value,
                t=result.t,
                A=result.A,
                params=result.params,
                state_names=runtime.state_names,
                outputs=outputs,
                output_units=output_units,
                output_labels=output_labels,
                discontinuity_times=discontinuity_times,
                result=result,
                meta=case.meta,
                overrides=case.overrides,
                provenance=provenance,
            )
        )
    return tuple(outcomes)


def _dynamic_observable_outputs(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
    case: MaterializedExperimentCase,
    result: Any,
) -> tuple[Mapping[str, Any], Mapping[str, str | None], Mapping[str, str | None]]:
    requested = _requested_dynamic_observables(lowered)
    if not requested:
        return MappingProxyType({}), MappingProxyType({}), MappingProxyType({})

    precomputed = getattr(result, "outputs", None)
    output_units = dict(getattr(result, "output_units", {}) or {})
    output_labels = dict(getattr(result, "output_labels", {}) or {})
    if isinstance(precomputed, Mapping) and all(name in precomputed for name in requested):
        outputs = {
            name: _validated_observable_trajectory(name, precomputed[name], result.t)
            for name in requested
        }
        return (
            MappingProxyType(outputs),
            MappingProxyType({name: output_units.get(name) for name in requested}),
            MappingProxyType({name: output_labels.get(name) for name in requested}),
        )

    try:
        system = _build_case_system(lowered, runtime, case)
    except Exception as exc:
        raise ExperimentSpecDynamicExecutionError(
            f"Could not rebuild case-specific dynamic model for observable extraction "
            f"in case {case.case_idx}: {exc}"
        ) from exc
    meta = _dynamic_system_meta(system)
    evaluators = _observable_evaluators(meta)
    outputs: dict[str, Any] = {}
    units = _metadata_mapping(meta, "observable_units", "output_units")
    labels = _metadata_mapping(meta, "observable_labels", "output_labels")
    for name in requested:
        evaluator = evaluators.get(name)
        if not callable(evaluator):
            raise ExperimentSpecDynamicExecutionError(
                f"Dynamic observable {name!r} is not available for runtime extraction "
                "because the model exposes no explicit observable evaluator."
            )
        try:
            values = evaluator(result.A, result.t, getattr(system, "params", result.params))
        except Exception as exc:
            raise ExperimentSpecDynamicExecutionError(
                f"Dynamic observable {name!r} evaluation failed for case {case.case_idx}: {exc}"
            ) from exc
        outputs[name] = _validated_observable_trajectory(name, values, result.t)
    return (
        MappingProxyType(outputs),
        MappingProxyType({name: units.get(name) for name in requested}),
        MappingProxyType({name: labels.get(name) for name in requested}),
    )


def _requested_dynamic_observables(lowered: LoweredExperiment) -> tuple[str, ...]:
    names: list[str] = []
    for dataset in lowered.dataset_specs:
        for variable in dataset.variables:
            if variable.source_kind == "output" and variable.refs:
                name = variable.refs[0]
                if name not in names:
                    names.append(name)
    return tuple(names)


def _build_case_system(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
    case: MaterializedExperimentCase,
) -> Any:
    overrides = dict(_parameter_overrides(case, runtime))
    if runtime.model_kind is ModelKind.NONLINEAR:
        return lowered.model.build(overrides=overrides)
    if runtime.model_kind is ModelKind.HYBRID:
        return lowered.model.build(**overrides)
    raise ExperimentSpecDynamicExecutionError(
        f"Dynamic observable extraction does not support model kind {runtime.model_kind.value!r}."
    )


def _dynamic_system_meta(system: Any) -> Mapping[str, Any]:
    meta = getattr(system, "meta", None)
    if isinstance(meta, Mapping):
        return meta
    mats = getattr(system, "mats", None)
    meta = getattr(mats, "meta", None)
    return meta if isinstance(meta, Mapping) else {}


def _observable_evaluators(meta: Mapping[str, Any]) -> Mapping[str, Any]:
    for key in ("observable_evaluators", "output_evaluators"):
        value = meta.get(key)
        if isinstance(value, Mapping):
            return value
    return {}


def _metadata_mapping(meta: Mapping[str, Any], *keys: str) -> Mapping[str, Any]:
    for key in keys:
        value = meta.get(key)
        if isinstance(value, Mapping):
            return value
    return {}


def _validated_observable_trajectory(name: str, values: Any, t: Any) -> Any:
    np = importlib.import_module("numpy")
    magnitudes = getattr(values, "magnitude", values)
    array = np.asarray(magnitudes, dtype=float)
    if array.ndim != 1:
        raise ExperimentSpecDynamicExecutionError(
            f"Dynamic observable {name!r} trajectory must be one-dimensional; "
            f"got shape {array.shape}."
        )
    time_values = getattr(t, "magnitude", t)
    if array.shape[0] != len(time_values):
        raise ExperimentSpecDynamicExecutionError(
            f"Dynamic observable {name!r} trajectory length {array.shape[0]} does not "
            f"match executed time grid length {len(time_values)}."
        )
    if not np.all(np.isfinite(array)):
        raise ExperimentSpecDynamicExecutionError(
            f"Dynamic observable {name!r} trajectory contains non-finite values."
        )
    return values


def _time_quantity(runtime: LoweredDynamicRuntimeSpec, ureg: Any) -> Any:
    np = importlib.import_module("numpy")
    return ureg.Quantity(
        np.asarray(tuple(runtime.time_grid or ()), dtype=float),
        ureg.parse_units(runtime.time_unit),
    )


def _initial_state_quantity(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
    ureg: Any,
) -> Any:
    np = importlib.import_module("numpy")
    unit = ureg.parse_units(lowered.spec.units.amount)
    values = [
        _quantity_magnitude(runtime.initial_state[state_name], unit, ureg, state_name)
        for state_name in runtime.state_names
    ]
    return ureg.Quantity(np.asarray(values, dtype=float), unit)


def _dynamic_input_runtime(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
    ureg: Any,
    *,
    case: MaterializedExperimentCase | None = None,
) -> tuple[Any, Any | None]:
    np = importlib.import_module("numpy")
    unit = ureg.parse_units(lowered.spec.units.input)
    dynamic_input = runtime.dynamic_input
    if dynamic_input.kind == DynamicInputKind.ZERO:
        return (
            ureg.Quantity(np.zeros(len(runtime.input_names), dtype=float), unit),
            None,
        )
    if dynamic_input.kind == DynamicInputKind.CONSTANT:
        return (
            ureg.Quantity(np.asarray(dynamic_input.values, dtype=float), unit),
            None,
        )
    if dynamic_input.kind == DynamicInputKind.PIECEWISE_CONSTANT:
        make_pwconst_u = importlib.import_module("core.scenarios.input_compiler").make_pwconst_u
        times = np.asarray(dynamic_input.times, dtype=float)
        values = np.asarray(dynamic_input.series, dtype=float)
        base_u = make_pwconst_u(times, values)

        def u_of_t(t_value: Any) -> Any:
            return ureg.Quantity(base_u(t_value), unit)

        time_unit = ureg.parse_units(runtime.time_unit or lowered.spec.units.time)
        return u_of_t, ureg.Quantity(times, time_unit)
    if dynamic_input.kind == DynamicInputKind.INFUSION:
        make_pwconst_u = importlib.import_module("core.scenarios.input_compiler").make_pwconst_u
        times, values = _infusion_piecewise_table(runtime, case=case)
        base_u = make_pwconst_u(times, values)

        def u_of_t(t_value: Any) -> Any:
            return ureg.Quantity(base_u(t_value), unit)

        time_unit = ureg.parse_units(runtime.time_unit or lowered.spec.units.time)
        return u_of_t, ureg.Quantity(times, time_unit)
    raise ExperimentSpecDynamicExecutionError(
        f"Unsupported dynamic input kind {dynamic_input.kind.value!r}."
    )


def _dynamic_state_jumps_runtime(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
    ureg: Any,
    *,
    case: MaterializedExperimentCase | None = None,
) -> tuple[tuple[float, Any], ...] | None:
    if not runtime.dynamic_state_jumps:
        return None
    np = importlib.import_module("numpy")
    amount_unit = ureg.parse_units(lowered.spec.units.amount)
    jumps: list[tuple[float, Any]] = []
    n_states = len(runtime.state_names)
    for jump in _applicable_dynamic_state_jumps(runtime, case):
        if jump.state_index < 0 or jump.state_index >= n_states:
            raise ExperimentSpecDynamicExecutionError(
                f"DYNAMIC_STATE_JUMPS jump {jump.name!r} targets invalid state index "
                f"{jump.state_index}."
            )
        delta = np.zeros(n_states, dtype=float)
        delta[jump.state_index] = jump.amount
        jumps.append((jump.time, ureg.Quantity(delta, amount_unit)))
    return tuple(jumps)


def _dynamic_state_discontinuity_times(
    runtime: LoweredDynamicRuntimeSpec,
    *,
    case: MaterializedExperimentCase | None = None,
) -> tuple[float, ...]:
    return tuple(
        sorted({float(jump.time) for jump in _applicable_dynamic_state_jumps(runtime, case)})
    )


def _infusion_piecewise_table(
    runtime: LoweredDynamicRuntimeSpec,
    *,
    case: MaterializedExperimentCase | None = None,
) -> tuple[Any, Any]:
    np = importlib.import_module("numpy")
    dynamic_input = runtime.dynamic_input
    infusions = _applicable_dynamic_infusions(runtime, case)
    if not infusions:
        time_grid = tuple(runtime.time_grid or ())
        if not time_grid:
            raise ExperimentSpecDynamicExecutionError(
                "DYNAMIC_INPUT infusion runtime requires a lowered TIME grid."
            )
        return (
            np.asarray((float(time_grid[0]),), dtype=float),
            np.zeros((1, len(runtime.input_names)), dtype=float),
        )
    if not dynamic_input.infusions:
        raise ExperimentSpecDynamicExecutionError(
            "DYNAMIC_INPUT infusion runtime requires at least one lowered infusion."
        )
    time_grid = tuple(runtime.time_grid or ())
    if not time_grid:
        raise ExperimentSpecDynamicExecutionError(
            "DYNAMIC_INPUT infusion runtime requires a lowered TIME grid."
        )
    knots = {float(time_grid[0])}
    for event in infusions:
        knots.add(float(event.start))
        knots.add(float(event.end))
    ordered = tuple(sorted(knots))
    rows: list[list[float]] = []
    for knot in ordered:
        row = [0.0 for _ in runtime.input_names]
        for event in infusions:
            if event.start <= knot < event.end:
                row[event.input_index] += event.rate
        rows.append(row)
    return np.asarray(ordered, dtype=float), np.asarray(rows, dtype=float)


def _applicable_dynamic_infusions(
    runtime: LoweredDynamicRuntimeSpec,
    case: MaterializedExperimentCase | None,
) -> tuple[Any, ...]:
    return tuple(
        event for event in runtime.dynamic_input.infusions if _applies_to_case(event, case)
    )


def _applicable_dynamic_state_jumps(
    runtime: LoweredDynamicRuntimeSpec,
    case: MaterializedExperimentCase | None,
) -> tuple[Any, ...]:
    return tuple(jump for jump in runtime.dynamic_state_jumps if _applies_to_case(jump, case))


def _applies_to_case(event: Any, case: MaterializedExperimentCase | None) -> bool:
    source = event.provenance.get("source") if hasattr(event, "provenance") else None
    if source != "regimen":
        return True
    if case is None:
        return False
    return event.provenance.get("regimen") == case.meta.get("regimen")


def _parameter_overrides(
    case: MaterializedExperimentCase,
    runtime: LoweredDynamicRuntimeSpec,
) -> Mapping[str, Any]:
    parameter_names = set(runtime.parameter_names)
    return {name: value for name, value in case.overrides.items() if name in parameter_names}


def _quantity_magnitude(value: Any, unit: Any, ureg: Any, label: str) -> float:
    try:
        quantity = value if hasattr(value, "to") else ureg.Quantity(value)
        if hasattr(quantity, "to"):
            if bool(getattr(quantity, "dimensionless", False)):
                return float(quantity.magnitude)
            return float(quantity.to(unit).magnitude)
        return float(quantity)
    except Exception as exc:
        raise ExperimentSpecDynamicExecutionError(
            f"Could not lower initial state {label!r} value {value!r} to unit {unit!s}."
        ) from exc


def _freeze_mapping(value: Mapping[str, Any]) -> Mapping[str, object]:
    return MappingProxyType(dict(value))


__all__ = [
    "DynamicRunOutcome",
    "ExperimentSpecDynamicExecutionError",
    "execute_dynamic_experiment",
]

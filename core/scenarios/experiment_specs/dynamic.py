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
from .ir import ExecutionMode, ModelKind
from .lowering import LoweredDynamicRuntimeSpec, LoweredExperiment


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
    result: Any = None
    meta: Mapping[str, Any] = field(default_factory=dict)
    overrides: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "state_names", tuple(self.state_names))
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
    if spec.metrics or lowered.metric_specs:
        raise ExperimentSpecDynamicExecutionError(
            f"{label} metric execution is deferred beyond v0.4 phase 5."
        )
    if lowered.population_materialization is not None:
        raise ExperimentSpecDynamicExecutionError(
            f"{label} population execution is deferred beyond v0.4 phase 4."
        )
    if any(regimen.events for regimen in spec.regimens):
        raise ExperimentSpecDynamicExecutionError(
            "Nonlinear/hybrid dose-event execution is not implemented in v0.4 phase 3."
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

    t = _time_quantity(runtime, ureg)
    a0 = _initial_state_quantity(lowered, runtime, ureg)
    u = _zero_input_quantity(lowered, runtime, ureg)
    sim_spec = SimSpecNL(t=t, A0=a0, u=u)
    jobs = (
        SimJobNL(overrides=_parameter_overrides(case, runtime), tag=str(case.case_idx))
        for case in materialized_cases
    )
    try:
        with SimulationManagerNL(
            lowered.model,
            backend="serial",
            n_workers=1,
            cache_systems=False,
        ) as manager:
            results = manager.run(
                tuple(jobs),
                sim_spec,
                return_params=lowered.spec.execution.return_params,
                return_mats=False,
                t_unit=ureg.parse_units(runtime.time_unit or lowered.spec.units.time),
                A_out_unit=ureg.parse_units(lowered.spec.units.amount),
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
    return tuple(
        DynamicRunOutcome(
            case_idx=case.case_idx,
            model_kind=runtime.model_kind.value,
            t=result.t,
            A=result.A,
            params=result.params,
            state_names=runtime.state_names,
            result=result,
            meta=case.meta,
            overrides=case.overrides,
            provenance=provenance,
        )
        for case, result in zip(materialized_cases, results, strict=True)
    )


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

    t = _time_quantity(runtime, ureg)
    a0 = _initial_state_quantity(lowered, runtime, ureg)
    u = _zero_input_quantity(lowered, runtime, ureg)
    split_spec = SplitSpec(t=t, A0=a0, u=u, A_out_unit=ureg.parse_units(lowered.spec.units.amount))
    jobs = (
        SimJobSplit(overrides=_parameter_overrides(case, runtime), tag=str(case.case_idx))
        for case in materialized_cases
    )
    try:
        with SimulationManagerSplit(
            lowered.model,
            backend="serial",
            n_workers=1,
            cache_systems=False,
            cache_zoh=False,
        ) as manager:
            results = manager.run(
                tuple(jobs),
                split_spec,
                return_params=lowered.spec.execution.return_params,
                return_mats=False,
                t_unit=ureg.parse_units(runtime.time_unit or lowered.spec.units.time),
                A_out_unit=ureg.parse_units(lowered.spec.units.amount),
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
    return tuple(
        DynamicRunOutcome(
            case_idx=case.case_idx,
            model_kind=runtime.model_kind.value,
            t=result.t,
            A=result.A,
            params=result.params,
            state_names=runtime.state_names,
            result=result,
            meta=case.meta,
            overrides=case.overrides,
            provenance=provenance,
        )
        for case, result in zip(materialized_cases, results, strict=True)
    )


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


def _zero_input_quantity(
    lowered: LoweredExperiment,
    runtime: LoweredDynamicRuntimeSpec,
    ureg: Any,
) -> Any:
    np = importlib.import_module("numpy")
    unit = ureg.parse_units(lowered.spec.units.input)
    return ureg.Quantity(np.zeros(len(runtime.input_names), dtype=float), unit)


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

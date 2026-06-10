"""LTI execution bridge for materialized ``.experimentspec`` cases."""

from __future__ import annotations

import importlib
from collections.abc import Sequence
from typing import Any

from .cases import MaterializedExperimentCase
from .diagnostics import ExperimentSpecError
from .lowering import LoweredExperiment


class ExperimentSpecLTICaseExecutionError(ExperimentSpecError):
    """Raised when materialized LTI cases cannot execute through ``run_cases``."""


def execute_lti_materialized_cases(
    lowered: LoweredExperiment,
    materialized_cases: Sequence[MaterializedExperimentCase],
) -> tuple[Any, ...]:
    """Execute already materialized LTI cases through the existing case runner."""

    if lowered.model_contract.model_kind != "linear":
        raise ExperimentSpecLTICaseExecutionError(
            "The materialized-case LTI bridge requires MODEL.kind = linear."
        )
    if lowered.sim_spec is None:
        raise ExperimentSpecLTICaseExecutionError(
            "The materialized-case LTI bridge requires simulation execution with a SimSpec."
        )

    runners = importlib.import_module("core.scenarios.runners")
    study_api = importlib.import_module("core.scenarios.study_api")
    cases = tuple(materialized_case_to_sweep_case(case) for case in materialized_cases)
    try:
        outcomes = runners.run_cases(
            lowered.model,
            cases,
            lowered.sim_spec,
            lowered.runner_spec,
            return_params=lowered.spec.execution.return_params,
            auto_group_by_events=study_api.resolve_runner_auto_grouping(
                lowered.study_plan.execution
            ),
        )
    except Exception as exc:
        raise ExperimentSpecLTICaseExecutionError(
            f"Could not execute materialized LTI cases through run_cases: {exc}"
        ) from exc
    return tuple(outcomes)


def materialized_case_to_sweep_case(materialized_case: MaterializedExperimentCase) -> Any:
    """Convert an immutable experiment-spec case to the runner ``Case`` shape."""

    sweeps = importlib.import_module("core.scenarios.sweeps")
    meta = dict(materialized_case.meta)
    meta["case_id"] = str(materialized_case.case_idx)
    meta["CASE_IDX"] = materialized_case.case_idx
    return sweeps.Case(overrides=dict(materialized_case.overrides), meta=meta)


__all__ = [
    "ExperimentSpecLTICaseExecutionError",
    "execute_lti_materialized_cases",
    "materialized_case_to_sweep_case",
]

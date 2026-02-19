"""pkmetrics.scenarios.runners

Dispatch runner for nested sweep plans.

This module bridges:
  - `pkmetrics.scenarios.sweeps` (case generation)
  - `pkmetrics.scenarios.engines` (batch execution)

Design goals
------------
- Keep `sweeps.py` independent from model/engine specifics.
- Provide a small, explicit dispatch layer that:
    * builds engine jobs from `Case` objects,
    * selects the proper SimulationManager (LTI / NL / Split),
    * runs with serial or joblib backend using chunking,
    * returns results enriched with the originating case metadata.

Notes
-----
Split (Lin + NL operator splitting) is planned and the runner is prepared to
dispatch to a `SimulationManagerSplit` if present in the environment.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Mapping, Optional, Sequence, Tuple, Union

from .sweeps import Case, SweepPlan, generate_cases

Backend = Literal["serial", "joblib"]


@dataclass(frozen=True)
class RunnerSpec:
    """Execution configuration for sweep plans."""

    backend: Backend = "serial"
    n_workers: int = 1
    n_chunks: Optional[int] = None
    chunk_size: Optional[int] = None

    # Optional engine tuning knobs (passed as kwargs where applicable).
    # Example: {"cache_zoh": True, "cache_mats": False, "max_cache": 64}
    cache: Dict[str, Any] = field(default_factory=dict)

    # If True, any batch-level exception re-raises.
    # If False, the runner falls back to serial per-job execution to isolate failures.
    fail_fast: bool = False

    def __post_init__(self) -> None:
        if self.n_workers <= 0:
            raise ValueError("n_workers must be positive")
        if self.n_chunks is not None and self.n_chunks <= 0:
            raise ValueError("n_chunks must be positive")
        if self.chunk_size is not None and self.chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if self.n_chunks is not None and self.chunk_size is not None:
            raise ValueError("Provide at most one of n_chunks or chunk_size")


@dataclass(frozen=True)
class ResultCase:
    """Successful run for a `Case`."""

    case: Case
    result: Any


@dataclass(frozen=True)
class FailedCase:
    """Failed run for a `Case`."""

    case: Case
    error_type: str
    error_msg: str


RunOutcome = Union[ResultCase, FailedCase]


def run_plan(
    model: Any,
    plan: SweepPlan,
    sim_spec: Any,
    runner_spec: RunnerSpec,
    *,
    base_overrides: Optional[Mapping[str, Any]] = None,
    base_meta: Optional[Mapping[str, Any]] = None,
    seed: int = 0,
    return_params: bool = True,
    # Only used by NL manager; ignored by linear manager.
    t_unit: Any = None,
    A_unit: Any = None,
) -> List[RunOutcome]:
    """Generate cases from `plan` and execute them using the appropriate engine."""

    cases = list(
        generate_cases(
            plan,
            base_overrides=base_overrides,
            base_meta=base_meta,
            seed=seed,
        )
    )
    return run_cases(
        model,
        cases,
        sim_spec,
        runner_spec,
        return_params=return_params,
        t_unit=t_unit,
        A_unit=A_unit,
    )


def run_cases(
    model: Any,
    cases: Sequence[Case],
    sim_spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool = True,
    t_unit: Any = None,
    A_unit: Any = None,
) -> List[RunOutcome]:
    """Execute a pre-generated list of `Case` objects."""

    engine_kind, mgr = _make_manager(model, runner_spec)
    try:
        if engine_kind == "lin":
            return _run_linear(mgr, cases, sim_spec, runner_spec, return_params=return_params)
        if engine_kind == "nl":
            return _run_nl(
                mgr,
                cases,
                sim_spec,
                runner_spec,
                return_params=return_params,
                t_unit=t_unit,
                A_unit=A_unit,
            )
        if engine_kind == "split":
            return _run_split(mgr, cases, sim_spec, runner_spec, return_params=return_params)
        raise RuntimeError(f"Unsupported engine kind: {engine_kind}")
    finally:
        close = getattr(mgr, "close", None)
        if callable(close):
            close()


def _make_manager(model: Any, runner_spec: RunnerSpec) -> Tuple[str, Any]:
    """Return (engine_kind, manager_instance)."""

    # Local imports to keep module import cost low.
    try:
        from pkmetrics.models_py.linmodels import LinModel
    except Exception:  # pragma: no cover
        LinModel = None  # type: ignore

    try:
        from pkmetrics.models_py.nolinmodels import NonLinModel
    except Exception:  # pragma: no cover
        NonLinModel = None  # type: ignore

    SplitModelType = None
    try:  # pragma: no cover
        from pkmetrics.models_py.splitmodels import HybridLinNLModel  # type: ignore

        SplitModelType = HybridLinNLModel
    except Exception:
        SplitModelType = None

    if LinModel is not None and isinstance(model, LinModel):
        from .engines import SimulationManager

        mgr = SimulationManager(
            model,
            backend=runner_spec.backend,
            n_workers=runner_spec.n_workers,
            **dict(runner_spec.cache),
        )
        return "lin", mgr

    if NonLinModel is not None and isinstance(model, NonLinModel):
        from .engines import SimulationManagerNL

        mgr = SimulationManagerNL(
            model,
            backend=runner_spec.backend,
            n_workers=runner_spec.n_workers,
            **dict(runner_spec.cache),
        )
        return "nl", mgr

    if SplitModelType is not None and isinstance(model, SplitModelType):  # pragma: no cover
        try:
            from .engines.simulation_manager_split import SimulationManagerSplit  # type: ignore
        except Exception as e:
            raise ImportError(
                "Split model detected but SimulationManagerSplit is not available. "
                "Implement step 3 (split engine) or fix imports."
            ) from e

        mgr = SimulationManagerSplit(
            model,
            backend=runner_spec.backend,
            n_workers=runner_spec.n_workers,
            **dict(runner_spec.cache),
        )
        return "split", mgr

    raise TypeError(
        "Unsupported model type for runner. Expected LinModel, NonLinModel, "
        "or a split model (future)."
    )


def _case_tag(case: Case) -> Optional[str]:
    cid = case.meta.get("case_id", None)
    return str(cid) if cid is not None else None


def _run_linear(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool,
) -> List[RunOutcome]:
    from .engines import SimJob

    jobs = [SimJob(overrides=dict(c.overrides), variant=mgr.variant_default, tag=_case_tag(c)) for c in cases]

    try:
        results = mgr.run(
            jobs,
            spec,
            n_chunks=runner_spec.n_chunks,
            chunk_size=runner_spec.chunk_size,
            return_params=return_params,
        )
        return [ResultCase(case=cases[i], result=results[i]) for i in range(len(cases))]
    except Exception as e:
        if runner_spec.fail_fast:
            raise
        return _fallback_serial_linear(mgr, cases, spec, return_params=return_params)


def _fallback_serial_linear(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    *,
    return_params: bool,
) -> List[RunOutcome]:
    out: List[RunOutcome] = []
    for c in cases:
        try:
            r = mgr.run_one(dict(c.overrides), spec, tag=_case_tag(c), return_params=return_params)
            out.append(ResultCase(case=c, result=r))
        except Exception as ee:
            out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee)))
    return out


def _run_nl(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool,
    t_unit: Any,
    A_unit: Any,
) -> List[RunOutcome]:
    from .engines import SimJobNL

    jobs = [SimJobNL(overrides=dict(c.overrides), tag=_case_tag(c)) for c in cases]
    try:
        results = mgr.run(
            jobs,
            spec,
            n_chunks=runner_spec.n_chunks,
            chunk_size=runner_spec.chunk_size,
            return_params=return_params,
            t_unit=t_unit,
            A_unit=A_unit,
        )
        return [ResultCase(case=cases[i], result=results[i]) for i in range(len(cases))]
    except Exception as e:
        if runner_spec.fail_fast:
            raise
        return _fallback_serial_nl(mgr, cases, spec, return_params=return_params, t_unit=t_unit, A_unit=A_unit)


def _fallback_serial_nl(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    *,
    return_params: bool,
    t_unit: Any,
    A_unit: Any,
) -> List[RunOutcome]:
    out: List[RunOutcome] = []
    for c in cases:
        try:
            r = mgr.run_one(
                dict(c.overrides),
                spec,
                tag=_case_tag(c),
                return_params=return_params,
                t_unit=t_unit,
                A_unit=A_unit,
            )
            out.append(ResultCase(case=c, result=r))
        except Exception as ee:
            out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee)))
    return out


def _run_split(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool,
) -> List[RunOutcome]:  # pragma: no cover
    # Implemented in step 3 (SimulationManagerSplit). We keep the runner ready.
    jobs = [dict(c.overrides) for c in cases]
    try:
        results = mgr.run(
            jobs,
            spec,
            n_chunks=runner_spec.n_chunks,
            chunk_size=runner_spec.chunk_size,
            return_params=return_params,
        )
        return [ResultCase(case=cases[i], result=results[i]) for i in range(len(cases))]
    except Exception:
        if runner_spec.fail_fast:
            raise
        out: List[RunOutcome] = []
        for c in cases:
            try:
                r = mgr.run_one(dict(c.overrides), spec, return_params=return_params)
                out.append(ResultCase(case=c, result=r))
            except Exception as ee:
                out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee)))
        return out

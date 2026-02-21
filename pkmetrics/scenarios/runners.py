# pkmetrics/scenarios/runners.py
"""
pkmetrics.scenarios.runners
===========================

Dispatch + execution runner for nested sweep plans.

This module bridges:

- pkmetrics.scenarios.sweeps  (case generation: Case, SweepPlan, generate_cases)
- pkmetrics.scenarios.engines (execution backends: SimulationManager variants)

Key features
------------
1) Generate Case objects from a nested SweepPlan.
2) Dispatch to the appropriate engine depending on model type:
   - LinModel   -> SimulationManager (LTI)
   - NonLinModel -> SimulationManagerNL
   - Split model -> (planned) SimulationManagerSplit
3) Adapt Case -> engine job (SimJob / SimJobNL / ...)
4) Run jobs in batch (optionally parallel) with robust fallback behavior.
5) Preserve original case order in returned outcomes.

New in this version: *grouped execution by simulation specification*
-------------------------------------------------------------------
Many PK use cases require that the "therapy" (input regimen) changes across cases,
while the model parameters may also change. Engines currently accept a *common*
SimSpec per batch (mgr.run(jobs, spec)).

To support therapy-varying specs while keeping joblib parallelism, this runner
can group cases by a user-provided key (e.g., therapy signature) and execute one
batch per group. This preserves:
- joblib parallelism (spec remains picklable and common per batch),
- chunking (n_chunks / chunk_size),
- stable output order.

Typical usage (LTI, piecewise-constant input):
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    # Put therapy as DATA in meta (or overrides):
    # c.meta["u_profile"] = "pwconst"
    # c.meta["u_params"]  = {"times":[...], "values":[...]}
    # Optionally, use spec.zoh_policy="exact_pwconst" and spec.u_change_times=times.

    def therapy_key(case):
        prof = case.meta.get("u_profile", "const")
        p = case.meta.get("u_params", {}) or {}
        if prof == "pwconst":
            return (prof, tuple(map(float, p["times"])), tuple(map(float, p["values"])))
        return (prof, tuple(sorted(p.items())))

    def build_spec_for_group(key, base_spec):
        prof = key[0]
        if prof == "pwconst":
            _, times, values = key
            u_fun = make_pwconst_u(times, values)
            # exact_pwconst + u_change_times makes ZOH exact at discontinuities
            return replace_sim_spec(
                base_spec,
                u=u_fun,
                zoh_policy="exact_pwconst",
                u_change_times=list(times),
            )
        return base_spec

    outcomes = run_plan(
        model, plan, base_spec, RunnerSpec(backend="joblib", n_workers=8, n_chunks=16),
        group_key=therapy_key,
        group_spec_builder=build_spec_for_group,
    )

Notes on incompatibilities / no-ops
-----------------------------------
- RunnerSpec.backend="serial": n_workers/n_chunks/chunk_size are effectively ignored.
- Grouped execution runs one batch per group. If you create many small groups,
  overhead may increase; keep keys coarse (therapy-level, not per-case) when possible.
"""

from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass, fields
from typing import (
    Any,
    Callable,
    Dict,
    Hashable,
    List,
    Literal,
    Mapping,
    Optional,
    Sequence,
    Tuple,
    Union,
    Set,
    TYPE_CHECKING,
)

import numpy as np

if TYPE_CHECKING:
    from .engines.simulation_manager import SimulationManager, SimJob
    from .engines.simulation_manager_nl import SimulationManagerNL, SimJobNL

from .sweeps import Case, SweepPlan, generate_cases

Backend = Literal["serial", "joblib"]


# -------------------------
# Public configuration
# -------------------------


@dataclass(frozen=True)
class RunnerSpec:
    """
    Execution configuration for running sweep cases.

    Parameters
    ----------
    backend:
        - "serial": run in-process.
        - "joblib": run using joblib parallel backend (if the manager supports it).
    n_workers:
        Number of workers (meaningful only for backend="joblib").
    n_chunks, chunk_size:
        Chunking controls. Provide at most one.
    cache:
        Optional engine tuning knobs passed to SimulationManager constructor.
        Common knobs: cache_zoh, cache_mats, max_cache, verbose, cache_systems, ...
    fail_fast:
        If True, batch-level exceptions are raised immediately.
        If False, batch failures fallback to serial per-case execution and return FailedCase.
    """

    backend: Backend = "serial"
    n_workers: int = 1
    n_chunks: Optional[int] = None
    chunk_size: Optional[int] = None
    cache: Dict[str, Any] = field(default_factory=dict)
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
    """Successful execution outcome for a Case."""

    case: Case
    result: Any


@dataclass(frozen=True)
class FailedCase:
    """Failed execution outcome for a Case (lightweight error summary)."""

    case: Case
    error_type: str
    error_msg: str


RunOutcome = Union[ResultCase, FailedCase]


# -------------------------
# Grouped execution support
# -------------------------

GroupKeyFn = Callable[[Case], Hashable]
GroupSpecBuilder = Callable[[Hashable, Any], Any]


def u_pwconst_left_hold(t: float, *, times: np.ndarray, values: np.ndarray) -> float:
    """
    Piecewise-constant left-hold input.

    Assumes:
    - times is sorted (len >= 1),
    - values has length len(times) or len(times)-1 depending on convention.

    Convention used here
    --------------------
    values[i] applies on [times[i], times[i+1]) and for t >= times[-1] uses values[-1].
    Therefore, require len(values) == len(times) (simple and robust).
    """
    tt = float(t)
    i = int(np.searchsorted(times, tt, side="right") - 1)
    i = 0 if i < 0 else i
    i = (len(values) - 1) if i >= len(values) else i
    return float(values[i])


def make_pwconst_u(times: Sequence[float], values: Sequence[float]) -> Callable[[float], float]:
    """
    Return a picklable callable implementing a PW-constant regimen (left-hold).

    Important
    ---------
    - The returned callable is picklable because it is a closure-free function
      reference with captured arrays via default args (cloudpickle handles it well).
    - Avoid lambdas defined in-notebook for joblib robustness.
    """
    t_arr = np.asarray(times, dtype=float).reshape(-1)
    v_arr = np.asarray(values, dtype=float).reshape(-1)
    if t_arr.size == 0:
        raise ValueError("times must be non-empty for pwconst")
    if np.any(np.diff(t_arr) < 0):
        raise ValueError("times must be sorted increasing for pwconst")
    if v_arr.size != t_arr.size:
        raise ValueError("For this convention, require len(values)==len(times).")

    # Use a small wrapper that binds arrays as keyword-only defaults.
    def _u(t: float, _times=t_arr, _values=v_arr) -> float:  # noqa: B008
        return u_pwconst_left_hold(t, times=_times, values=_values)

    return _u


def replace_sim_spec(base_spec: Any, **kwargs: Any) -> Any:
    """
    Best-effort "replace" for SimSpec-like objects.

    - If base_spec is a dataclass: use dataclasses.replace.
    - Else: try to reconstruct via type(base_spec)(**fields) (requires init signature).
    """
    try:
        from dataclasses import replace as dc_replace

        return dc_replace(base_spec, **kwargs)
    except Exception:
        # fallback: shallow copy by building dict from __dict__ if possible
        d = dict(getattr(base_spec, "__dict__", {}))
        d.update(kwargs)
        return type(base_spec)(**d)


# -------------------------
# Public API
# -------------------------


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
    # Grouped execution:
    group_key: Optional[GroupKeyFn] = None,
    group_spec_builder: Optional[GroupSpecBuilder] = None,
) -> List[RunOutcome]:
    """
    Generate cases from a sweep plan and execute them.

    Grouped execution
    -----------------
    If group_key and group_spec_builder are provided, cases are grouped and executed
    with one SimSpec per group (built from base sim_spec). This is the recommended way
    to support therapy-varying specs while preserving joblib parallelism.
    """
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
        group_key=group_key,
        group_spec_builder=group_spec_builder,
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
    # Grouped execution:
    group_key: Optional[GroupKeyFn] = None,
    group_spec_builder: Optional[GroupSpecBuilder] = None,
) -> List[RunOutcome]:
    """
    Execute a pre-generated list of cases.

    If group_key/group_spec_builder are set, the runner will:
    - group cases by group_key(case),
    - build one group-spec via group_spec_builder(key, sim_spec),
    - run each group as a batch (mgr.run), preserving original case order.
    """
    if (group_key is None) ^ (group_spec_builder is None):
        raise ValueError("Provide both group_key and group_spec_builder, or neither.")

    engine_kind, mgr = _make_manager(model, runner_spec)
    try:
        if group_key is None:
            # Current behavior (single spec for all cases)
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

        # Grouped execution path
        if engine_kind == "lin":
            return _run_linear_grouped(
                mgr,
                cases,
                sim_spec,
                runner_spec,
                group_key=group_key,
                group_spec_builder=group_spec_builder,
                return_params=return_params,
            )
        if engine_kind == "nl":
            return _run_nl_grouped(
                mgr,
                cases,
                sim_spec,
                runner_spec,
                group_key=group_key,
                group_spec_builder=group_spec_builder,
                return_params=return_params,
                t_unit=t_unit,
                A_unit=A_unit,
            )
        if engine_kind == "split":
            # Planned: grouped split
            return _run_split(mgr, cases, sim_spec, runner_spec, return_params=return_params)
        raise RuntimeError(f"Unsupported engine kind: {engine_kind}")

    finally:
        close = getattr(mgr, "close", None)
        if callable(close):
            close()


# -------------------------
# Dispatch
# -------------------------


def _make_manager(model: Any, runner_spec: RunnerSpec) -> Tuple[str, Any]:
    """Select and instantiate the appropriate SimulationManager for the model."""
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
        from .engines.simulation_manager import SimulationManager

        mgr = SimulationManager(
            model,
            backend=runner_spec.backend,
            n_workers=runner_spec.n_workers,
            **dict(runner_spec.cache),
        )
        return "lin", mgr

    if NonLinModel is not None and isinstance(model, NonLinModel):
        from .engines.simulation_manager_nl import SimulationManagerNL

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
                "Split model detected but SimulationManagerSplit is not available."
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


# -------------------------
# Overrides filtering
# -------------------------


def _param_field_names(model: Any) -> Set[str]:
    params = getattr(model, "params", None)
    if params is None:
        return set()
    if is_dataclass(params):
        return {f.name for f in fields(params)}
    d = getattr(params, "__dict__", None)
    if isinstance(d, dict):
        return set(d.keys())
    return set()


def _split_overrides(model: Any, overrides: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    allowed = _param_field_names(model)
    if not allowed:
        return dict(overrides), {}
    param_overrides = {k: v for k, v in overrides.items() if k in allowed}
    extra = {k: v for k, v in overrides.items() if k not in allowed}
    return param_overrides, extra


def _case_tag(case: Case) -> Optional[str]:
    cid = case.meta.get("case_id", None)
    return str(cid) if cid is not None else None


# -------------------------
# Linear execution
# -------------------------


def _run_linear(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool,
) -> List[RunOutcome]:
    from .engines.simulation_manager import SimJob

    jobs = []
    for c in cases:
        param_overrides, _extra = _split_overrides(mgr.model, dict(c.overrides))
        jobs.append(SimJob(overrides=param_overrides, variant=mgr.variant_default, tag=_case_tag(c)))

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
        return _fallback_serial_linear(mgr, cases, spec, return_params=return_params)


def _run_linear_grouped(
    mgr: Any,
    cases: Sequence[Case],
    base_spec: Any,
    runner_spec: RunnerSpec,
    *,
    group_key: GroupKeyFn,
    group_spec_builder: GroupSpecBuilder,
    return_params: bool,
) -> List[RunOutcome]:
    """
    Grouped execution for linear manager.

    Preserves output order by placing results back into a preallocated list.
    """
    from .engines.simulation_manager import SimJob

    # group indices by key
    groups: Dict[Hashable, List[int]] = {}
    for i, c in enumerate(cases):
        k = group_key(c)
        groups.setdefault(k, []).append(i)

    out: List[Optional[RunOutcome]] = [None] * len(cases)

    for k, idxs in groups.items():
        spec_g = group_spec_builder(k, base_spec)

        jobs_g: List[Any] = []
        cases_g: List[Case] = []
        for i in idxs:
            c = cases[i]
            cases_g.append(c)
            param_overrides, _extra = _split_overrides(mgr.model, dict(c.overrides))
            jobs_g.append(SimJob(overrides=param_overrides, variant=mgr.variant_default, tag=_case_tag(c)))

        try:
            results_g = mgr.run(
                jobs_g,
                spec_g,
                n_chunks=runner_spec.n_chunks,
                chunk_size=runner_spec.chunk_size,
                return_params=return_params,
            )
            for local_j, i in enumerate(idxs):
                out[i] = ResultCase(case=cases[i], result=results_g[local_j])
        except Exception:
            if runner_spec.fail_fast:
                raise
            # fallback per case (still uses the group spec)
            for i in idxs:
                c = cases[i]
                try:
                    r = mgr.run_one(
                        _split_overrides(mgr.model, dict(c.overrides))[0],
                        spec_g,
                        tag=_case_tag(c),
                        return_params=return_params,
                    )
                    out[i] = ResultCase(case=c, result=r)
                except Exception as ee:
                    out[i] = FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee))

    # mypy-safe cast
    return [x for x in out if x is not None]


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
            r = mgr.run_one(
                _split_overrides(mgr.model, dict(c.overrides))[0],
                spec,
                tag=_case_tag(c),
                return_params=return_params,
            )
            out.append(ResultCase(case=c, result=r))
        except Exception as ee:
            out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee)))
    return out


# -------------------------
# Nonlinear execution
# -------------------------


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
    from .engines.simulation_manager_nl import SimJobNL

    jobs = [SimJobNL(overrides=_split_overrides(mgr.model, dict(c.overrides))[0], tag=_case_tag(c)) for c in cases]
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
    except Exception:
        if runner_spec.fail_fast:
            raise
        return _fallback_serial_nl(mgr, cases, spec, return_params=return_params, t_unit=t_unit, A_unit=A_unit)


def _run_nl_grouped(
    mgr: Any,
    cases: Sequence[Case],
    base_spec: Any,
    runner_spec: RunnerSpec,
    *,
    group_key: GroupKeyFn,
    group_spec_builder: GroupSpecBuilder,
    return_params: bool,
    t_unit: Any,
    A_unit: Any,
) -> List[RunOutcome]:
    """
    Grouped execution for nonlinear manager.

    Note: NL SimSpec is typically simpler (no ZOH). Grouping is still useful if you
    want different u(t) or A0 across therapy groups and want to keep batch runs.
    """
    from .engines.simulation_manager_nl import SimJobNL

    groups: Dict[Hashable, List[int]] = {}
    for i, c in enumerate(cases):
        k = group_key(c)
        groups.setdefault(k, []).append(i)

    out: List[Optional[RunOutcome]] = [None] * len(cases)

    for k, idxs in groups.items():
        spec_g = group_spec_builder(k, base_spec)

        jobs_g: List[Any] = []
        for i in idxs:
            c = cases[i]
            jobs_g.append(SimJobNL(overrides=_split_overrides(mgr.model, dict(c.overrides))[0], tag=_case_tag(c)))

        try:
            results_g = mgr.run(
                jobs_g,
                spec_g,
                n_chunks=runner_spec.n_chunks,
                chunk_size=runner_spec.chunk_size,
                return_params=return_params,
                t_unit=t_unit,
                A_unit=A_unit,
            )
            for local_j, i in enumerate(idxs):
                out[i] = ResultCase(case=cases[i], result=results_g[local_j])
        except Exception:
            if runner_spec.fail_fast:
                raise
            for i in idxs:
                c = cases[i]
                try:
                    r = mgr.run_one(
                        spec_g,
                        type(jobs_g[0])(overrides=_split_overrides(mgr.model, dict(c.overrides))[0], tag=_case_tag(c)),
                        return_params=return_params,
                        t_unit=t_unit,
                        A_unit=A_unit,
                    )
                    out[i] = ResultCase(case=c, result=r)
                except Exception as ee:
                    out[i] = FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee))

    return [x for x in out if x is not None]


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
            from .engines.simulation_manager_nl import SimJobNL

            r = mgr.run_one(
                spec,
                SimJobNL(overrides=_split_overrides(mgr.model, dict(c.overrides))[0], tag=_case_tag(c)),
                return_params=return_params,
                t_unit=t_unit,
                A_unit=A_unit,
            )
            out.append(ResultCase(case=c, result=r))
        except Exception as ee:
            out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee)))
    return out


# -------------------------
# Split execution (placeholder)
# -------------------------


def _run_split(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool,
) -> List[RunOutcome]:  # pragma: no cover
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

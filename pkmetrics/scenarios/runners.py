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

from pkmetrics.models_py.linmodels import _is_qty

if TYPE_CHECKING:
    from .engines.simulation_manager import SimulationManager, SimJob
    from .engines.simulation_manager_nl import SimulationManagerNL, SimJobNL
    from .engines.simulation_manager_split import SimJobSplit, SimulationManagerSplit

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


def u_pwconst_left_hold(t: float, *, times: np.ndarray, values: np.ndarray) -> np.ndarray:
    """
    Piecewise-constant left-hold input (scalar or vector-valued).

    Parameters
    ----------
    t:
        Time (float, in the caller's time base).
    times:
        1D float array of knot times (sorted increasing, non-empty).
    values:
        Array of held values. Supported shapes:
          - (n_times,)    : scalar PW-constant
          - (n_times, m)  : vector PW-constant with m inputs

    Convention
    ----------
    ``values[i]`` applies on [times[i], times[i+1]) and for t >= times[-1]
    uses values[-1]. Therefore we require:

        values.shape[0] == len(times)

    Returns
    -------
    np.ndarray
        - If values is 1D: returns shape (1,) array containing the scalar.
        - If values is 2D: returns shape (m,) array.
    
    Numerical robustness:
    ---------------------
    When `t` is extremely close to a knot due to floating-point roundoff
    (e.g. grid construction, unit conversion, or accumulation of dt),
    t may fall slightly below or above the exact knot value.
    This can lead to incorrect interval selection (e.g. double-applying
    a pulse over two intervals in ZOH simulations).
     To prevent this, `t` is "snapped" to the nearest knot if:
        |t - knot| <= tol_abs
    where
        tol_abs = max(1e-12, 1e-9 * dt_min)
    and `dt_min` is the minimum spacing between consecutive knots.

    This tolerance is:
     - Small relative to the actual grid resolution,
     - Large compared to floating-point noise,
     - Safe against unintended snapping across real intervals.

    This guarantees stable behavior of PW-constant inputs in ZOH
    and hybrid split simulations.
    """
    tt = float(t)
    # --- NEW: snap tt to the nearest knot if very close (avoids double-pulse due to fp roundoff)
    # tolerance scaled to knot magnitude (and a floor)
    dt_min = np.min(np.diff(times)) if times.size > 1 else np.inf
    tol_abs = 1e-12 if not np.isfinite(dt_min) else max(1e-12, 1e-9 * dt_min)

    j = int(np.searchsorted(times, tt, side="left"))

    if j < times.size and abs(tt - float(times[j])) <= tol_abs:
        tt = float(times[j])
    elif j > 0 and abs(tt - float(times[j-1])) <= tol_abs:
        tt = float(times[j-1])

    i = int(np.searchsorted(times, tt, side="right") - 1)
    i = 0 if i < 0 else i
    i = (values.shape[0] - 1) if i >= values.shape[0] else i
    v = values[i]
    return np.asarray(v, dtype=float).reshape(-1)


def make_pwconst_u(
    times: Sequence[Any],
    values: Sequence[Union[float, Sequence[float], np.ndarray]],
    *,
    t_unit: Any = None,
    u_unit: Any = None,
) -> Callable[[float], Union[float, np.ndarray]]:
    """
    Return a picklable callable implementing a PW-constant regimen (left-hold).

    This helper supports both scalar and vector-valued inputs:

    - Scalar case:
        times:  (n,)
        values: (n,) of floats
        returns u(t) -> float

    - Vector case:
        times:  (n,)
        values: (n, m) (sequence/array per knot)
        returns u(t) -> ndarray shape (m,)

    Notes
    -----
    - The returned callable is picklable because it avoids lambdas and binds
      numpy arrays through default arguments.
    - For joblib robustness, prefer using this helper rather than defining
      lambdas in-notebook.

    Examples
    --------
    Scalar:
        u = make_pwconst_u([0, 1, 2], [10, 0, 0])  # left-hold

    Vector (m=2):
        u = make_pwconst_u([0, 1], [[1, 5], [0, 5]])  # u0 steps, u1 constant

        In a notebook, with pint quantities:    
        u_infusion = make_pwconst_u(
        [0.0 * p.t_unit, t_stop],   # quantities
        [
            [ratem, ksyn_amt],
            [0.0 * p.u_unit, ksyn_amt],
        ],
        t_unit=p.t_unit,
        u_unit=p.u_unit,
    )
    """
    if len(times) == 0:
        raise ValueError("times must be non-empty for pwconst")

    def _to_time_float(x: Any) -> float:
        if _is_qty(x):
            if t_unit is None:
                raise ValueError("Quantity times require t_unit to be specified")
            return float(x.to(t_unit).magnitude)
        return float(x)

    t_arr = np.asarray([_to_time_float(tt) for tt in times], dtype=float).reshape(-1)
    if t_arr.size == 0:
        raise ValueError("times must be non-empty for pwconst")
    if np.any(np.diff(t_arr) < 0):
        raise ValueError("times must be sorted increasing for pwconst")

    # Convert values to float, accepting pint quantities (and mixed sequences).
    # If u_unit is provided, quantity entries are converted to u_unit.
    if len(values) == 0:
        raise ValueError("values must be non-empty for pwconst")

    def _to_float(x: Any) -> float:
        if _is_qty(x):
            x = x.to(u_unit) if u_unit is not None else x
            return float(x.magnitude)
        return float(x)

    v0 = values[0]
    if np.isscalar(v0) or _is_qty(v0):
        v_arr = np.asarray([_to_float(v) for v in values], dtype=float).reshape(-1, 1)
        scalar_out = True
    else:
        rows: List[List[float]] = []
        for row in values:
            rows.append([_to_float(v) for v in row])  # type: ignore[arg-type]
        v_arr = np.asarray(rows, dtype=float)
        if v_arr.ndim != 2:
            raise ValueError("values must be 1D (scalar) or 2D (vector)")
        scalar_out = False

    # If the user passed a 2D ndarray directly in `values`, keep old behavior.
    # (This happens in make_pwconst_u2 and existing notebooks.)
    if isinstance(values, np.ndarray):
        vv = np.asarray(values)
        if vv.ndim == 1:
            v_arr = np.asarray(vv, dtype=float).reshape(-1, 1)
            scalar_out = True
        elif vv.ndim == 2:
            v_arr = np.asarray(vv, dtype=float)
            scalar_out = False

    if v_arr.shape[0] != t_arr.size:
        raise ValueError("For left-hold convention, require values.shape[0] == len(times).")

    def _u(t: float, _times=t_arr, _values=v_arr, _scalar=scalar_out):  # noqa: B008
        out = u_pwconst_left_hold(t, times=_times, values=_values)
        return float(out[0]) if _scalar else out

    return _u


def make_pwconst_u2(
    times: Sequence[float],
    values_u0: Sequence[float],
    values_u1: Sequence[float],
) -> Callable[[float], np.ndarray]:
    """
    Convenience helper for 2-input PW-constant regimen.

    Equivalent to:
        make_pwconst_u(times, np.c_[values_u0, values_u1])

    Returns u(t) -> ndarray shape (2,)
    """
    v0 = np.asarray(values_u0, dtype=float).reshape(-1)
    v1 = np.asarray(values_u1, dtype=float).reshape(-1)
    if v0.size != v1.size:
        raise ValueError("values_u0 and values_u1 must have same length")
    v = np.column_stack([v0, v1])
    u = make_pwconst_u(times, v)
    # Ensure ndarray output
    def _u2(t: float, _u=u):  # noqa: B008
        out = _u(t)
        return np.asarray(out, dtype=float).reshape(2)
    return _u2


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
    case_preprocessor: Optional[Callable[[Sequence[Case]], Sequence[Case]]] = None,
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
    if case_preprocessor is not None:
        cases = list(case_preprocessor(cases))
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
            return _run_split_grouped(
                mgr,
                cases,
                sim_spec,
                runner_spec,
                group_key=group_key,
                group_spec_builder=group_spec_builder,
                return_params=return_params,
            )
        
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
        from pkmetrics.models_py.hybridmodels import HybridLinNLModel  # type: ignore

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

def _run_split_grouped(
    mgr: Any,
    cases: Sequence[Case],
    base_spec: Any,
    runner_spec: RunnerSpec,
    *,
    group_key: GroupKeyFn,
    group_spec_builder: GroupSpecBuilder,
    return_params: bool,
) -> List[RunOutcome]:  # pragma: no cover
    """
    Grouped execution for split manager.

    Mirrors _run_linear_grouped / _run_nl_grouped:
    - group cases by group_key(case),
    - build one SplitSpec per group via group_spec_builder(key, base_spec),
    - run each group as a batch using mgr.run(...),
    - preserve original case order.
    """
    from .engines.simulation_manager_split import SimJobSplit

    groups: Dict[Hashable, List[int]] = {}
    for i, c in enumerate(cases):
        k = group_key(c)
        groups.setdefault(k, []).append(i)

    out: List[Optional[RunOutcome]] = [None] * len(cases)

    for k, idxs in groups.items():
        spec_g = group_spec_builder(k, base_spec)

        jobs_g: List[SimJobSplit] = []
        for i in idxs:
            c = cases[i]
            param_overrides, _extra = _split_overrides(mgr.model, dict(c.overrides))
            jobs_g.append(SimJobSplit(overrides=param_overrides, tag=_case_tag(c)))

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
            # fallback per-case (still uses the group spec)
            for i in idxs:
                c = cases[i]
                try:
                    param_overrides, _extra = _split_overrides(mgr.model, dict(c.overrides))
                    r = mgr.run(
                        [SimJobSplit(overrides=param_overrides, tag=_case_tag(c))],
                        spec_g,
                        return_params=return_params,
                    )[0]
                    out[i] = ResultCase(case=c, result=r)
                except Exception as ee:
                    out[i] = FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee))

    return [x for x in out if x is not None]

def _run_split(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool,
) -> List[RunOutcome]:  # pragma: no cover
    from .engines.simulation_manager_split import SimJobSplit

    jobs: List[SimJobSplit] = []
    for c in cases:
        param_overrides, _extra = _split_overrides(mgr.model, dict(c.overrides))
        jobs.append(SimJobSplit(overrides=param_overrides, tag=_case_tag(c)))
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
                param_overrides, _extra = _split_overrides(mgr.model, dict(c.overrides))
                r = mgr.run([SimJobSplit(overrides=param_overrides, tag=_case_tag(c))], spec, return_params=return_params)[0]
                out.append(ResultCase(case=c, result=r))
            except Exception as ee:
                out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee)))
        return out

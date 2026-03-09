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
        # Priority (UX): if spec.u is None/"auto" and dose_events are present -> derive u(t) from them.
        u_is_auto = getattr(spec, "u", None) in (None, "auto")
        if u_is_auto and case.meta.get("dose_events") is not None:
            events = case.meta["dose_events"]
            # Signature must be hashable and stable for grouping
            from pkmetrics.scenarios.dose_events import DoseEvent, UFunctionEvent, expand_addl_ii  # type: ignore
            expanded = expand_addl_ii(events)
            sig: list[tuple] = []
            for ev in expanded:
                if isinstance(ev, UFunctionEvent):
                    sig.append(("ufun", float(ev.time), str(ev.tag)))
                    continue
                if isinstance(ev, DoseEvent):
                    sig.append((
                        "dose",
                        float(ev.time),
                        int(ev.cmt),
                        None if ev.amt is None else float(ev.amt),
                        None if ev.rate is None else float(ev.rate),
                        None if ev.tinf is None else float(ev.tinf),
                        ev.ss,
                        ev.tag,
                    ))
            return ("dose_events", tuple(sig))

        # Legacy explicit u_profile/u_params
        prof = case.meta.get("u_profile", "const")
        p = case.meta.get("u_params", {}) or {}
        if prof == "pwconst":
            return (prof, tuple(map(float, p["times"])), tuple(map(float, p["values"])))
        return (prof, tuple(sorted(p.items())))

    _m_inputs_cache: dict[str, int] = {}

    def _infer_m_inputs() -> int:
        if "m" in _m_inputs_cache:
            return _m_inputs_cache["m"]
        # Build once with first case's param overrides (B-shape typically invariant; still safe).
        param_over, _extra = _split_overrides(mgr.model, dict(cases[0].overrides))
        sys = mgr.model.build(**param_over)
        B = getattr(sys, "B", None)
        if B is None:
            raise ValueError("Cannot infer input dimension: built system has no B matrix.")
        _m_inputs_cache["m"] = int(B.shape[1])
        return _m_inputs_cache["m"]

    def build_spec_for_group(key, base_spec):
        prof = key[0]
        if prof == "pwconst":
            _, times, values = key
            u_fun = make_pwconst_u(times, values)
            return replace_sim_spec(base_spec, u=u_fun, zoh_policy="exact_pwconst", u_change_times=list(times))

        if prof == "dose_events":
            # Derive PW-constant u(t) from DoseEvent list.
            # (UFunctionEvent, if present, is ignored here: it already carries a callable.)
            m_in = _infer_m_inputs()
            # Reconstruct events from signature is not possible; take representative case from group.
            # We rely on grouping key stability and pull events from first matching case in this group.
            rep = next(c for c in cases if therapy_key(c) == key)
            events = rep.meta.get("dose_events") or []
            t_vec = np.asarray(base_spec.t, dtype=float)
            t0 = float(t_vec[0])
            tf = float(t_vec[-1])
            u_fun, knots = dose_events_to_pwconst_u(events, t0=t0, tf=tf, m=m_in)
            return replace_sim_spec(base_spec, u=u_fun, zoh_policy="exact_pwconst", u_change_times=knots)

        return base_spec

    outcomes = run_plan(outcomes = run_plan(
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
import traceback as _tb_mod

from pkmetrics.models_py.linmodels import _is_qty

if TYPE_CHECKING:
    from .engines.simulation_manager import SimulationManager, SimJob
    from .engines.simulation_manager_nl import SimulationManagerNL, SimJobNL
    from .engines.simulation_manager_split import SimJobSplit, SimulationManagerSplit

from .sweeps import Case, SweepPlan, generate_cases
from .dose_events import DoseEvent, DoseLikeEvent, normalize_event, normalize_dose_event, realize_addl
from .input_options import input_options_from_meta, InputOptions
from .input_compiler import (
    compile_from_events as _compile_from_events,
    make_pwconst_u as _make_pwconst_u,
    compile_inputs as _compile_inputs,
)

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


def _format_exception_message(exc: BaseException) -> str:
    """Return a compact but informative error string including traceback."""
    tb = "".join(_tb_mod.format_exception(type(exc), exc, exc.__traceback__))
    msg = str(exc).strip()
    if msg:
        return f"{msg}\nTRACEBACK:\n{tb}"
    return tb



# -------------------------
# Grouped execution support
# -------------------------

GroupKeyFn = Callable[[Case], Hashable]
GroupSpecBuilder = Callable[[Hashable, Any], Any]


# -------------------------
# Automatic u(t) derivation from dose_events (no redundancy)
# -------------------------

def _dose_signature(events: Sequence[DoseLikeEvent], opts: InputOptions) -> tuple:
    """Build a hashable signature for therapy grouping."""
    # expand ii/addl for DoseEvent only (UFunctionEvent are excluded from this auto path)
    dose = [normalize_dose_event(e) for e in events if isinstance(e, DoseEvent)]
    dose = realize_addl(dose, keep_compact=False)
    tup = []
    for e in dose:
        tup.append((
            float(e.time),
            int(e.cmt),
            None if e.amt is None else float(e.amt),
            None if e.rate is None else float(e.rate),
            None if e.tinf is None else float(e.tinf),
            getattr(e, "bolus_dt", None),
            e.tag,
        ))
    tup.sort()
    return (
        tuple(tup),
        opts.bolus_mode,
        float(opts.default_bolus_dt),
        tuple(sorted((str(k), float(v)) for k, v in (opts.bolus_dt_by_tag or {}).items())),
    )

def _compile_pwconst_from_dose_events(
    events: Sequence[DoseLikeEvent],
    *,
    opts: InputOptions,
) -> tuple[list[float], np.ndarray]:
    """Compile DoseEvents into (knots, values) for left-hold pw-const u(t).

    Important
    ---------
    - If opts.bolus_mode == "state_jump", bolus do NOT contribute to u(t);
      they are represented via exact state jumps (consumed by engines).
    """
    # Infer m as max(cmt) to keep this helper self-contained; the caller should
    # prefer passing an engine-consistent m when building the final spec.
    dose = [e for e in events if isinstance(e, DoseEvent)]
    m_guess = max(1, max((int(e.cmt) for e in dose), default=1))
    n_guess = m_guess
    ci = _compile_from_events(events, options=opts, m=m_guess, n_state=n_guess)
    if ci.pw_times is None or ci.pw_values is None:
        return [0.0], np.zeros((1, m_guess), dtype=float)
    return list(map(float, ci.pw_times)), np.asarray(ci.pw_values, dtype=float)

def _auto_group_key_from_dose_events(case: Case) -> Hashable:
    events = list((case.meta or {}).get("dose_events", []) or [])
    opts = input_options_from_meta((case.meta or {}).get("dose_input_options", None))
    return _dose_signature(events, opts)

def _auto_group_spec_builder_from_dose_events(key: Hashable, base_spec: Any) -> Any:
    # key = signature tuple; we cannot easily reconstruct events here, so we store
    # a normalized event signature in the key for grouping stability.
    (dose_tup, bolus_mode, default_bolus_dt, bolus_dt_by_tag) = key  # type: ignore[misc]

    # Rebuild a normalized DoseEvent list from the signature (hashable -> structured).
    events: list[DoseEvent] = []
    for (time, cmt, amt, rate, tinf, bolus_dt, tag) in dose_tup:
        events.append(DoseEvent(time=time, cmt=cmt, amt=amt, rate=rate, tinf=tinf, tag=tag, bolus_dt=bolus_dt))

    opts = InputOptions(
        bolus_mode=bolus_mode,
        default_bolus_dt=float(default_bolus_dt),
        bolus_dt_by_tag={k: float(v) for k, v in bolus_dt_by_tag},
    )

    # Engine-consistent dimensions:
    # - m: try to infer from base_spec.u (callable), otherwise fall back to max(cmt)
    # - n_state: inferred from A0 length
    import numpy as np

    # Infer input dimension m.
    # Priority:
    #   1) if base_spec.u is a callable (u_base), trust its output size (this is the model's true input dimension)
    #   2) otherwise, fall back to a conservative guess from events (max cmt)
    u_base = getattr(base_spec, "u", None)

    m_guess_events = max(1, max((int(e.cmt) for e in events), default=1))
    m_guess = m_guess_events

    m_base: int | None = None
    if callable(u_base) and u_base not in ("auto",):
        try:
            t_probe = _time_grid_to_float_list(getattr(base_spec, "t"))[0]
            vv = np.asarray(u_base(t_probe), dtype=float).reshape(-1)
            m_base = int(vv.size)
            m_guess = m_base
        except Exception:
            # Best-effort only; keep m_guess from events.
            m_base = None

    # If u_base exists and its dimension is smaller than event cmt indices, assume
    # DoseEvent.cmt refers to *state/compartment index* (mrgsolve-like) rather than input channel index.
    # In that common PK case (e.g., TMDD hybrid), map infusion-type events to dosing input channel 1 (u[0]).
    # Bolus events remain mapped to state jumps via their original cmt when bolus_mode == "state_jump".
    if m_base is not None and m_guess_events > m_base:
        from dataclasses import replace
        _mode = getattr(opts, "bolus_mode", None)
        remapped: list[Any] = []
        for e in events:
            if isinstance(e, DoseEvent):
                is_infusion = (e.rate is not None and float(e.rate) > 0) or (e.tinf is not None and float(e.tinf) > 0)
                is_bolus = not is_infusion
                if is_infusion and int(e.cmt) > m_base:
                    remapped.append(replace(e, cmt=1))
                elif is_bolus and _mode == "short_infusion" and int(e.cmt) > m_base:
                    remapped.append(replace(e, cmt=1))
                else:
                    remapped.append(e)
            else:
                remapped.append(e)
        events = remapped

    n_state = int(np.asarray(getattr(base_spec, "A0")).reshape(-1).size)

    # Compile both sources (events + optional base callable) and merge them.
    # Use a grid compatible with ZOH/pw-const engines: prefer event pw_times when available;
    # otherwise fall back to the simulation time vector.
    grid = None
    t_vec = _time_grid_to_float_list(getattr(base_spec, "t"))
    if t_vec:
        grid = list(t_vec)

    u_arg = u_base if (callable(u_base) and u_base not in ("auto",)) else None
    ci = _compile_inputs(u=u_arg, grid=grid, events=events, options=opts, m=m_guess, n_state=n_state)

    kw: dict[str, Any] = {}

    # Prefer pw-const representation when available (picklable and fast).
    if ci.pw_times is not None and ci.pw_values is not None:
        kw["u"] = _make_pwconst_u(ci.pw_times, ci.pw_values)
        if hasattr(base_spec, "zoh_policy"):
            kw["zoh_policy"] = "exact_pwconst"
        if hasattr(base_spec, "u_change_times"):
            kw["u_change_times"] = list(map(float, ci.u_change_times or ci.pw_times))
    else:
        # Fallback: if only callable is present.
        if ci.u_callable is not None:
            kw["u"] = ci.u_callable

    if hasattr(base_spec, "state_jumps"):
        kw["state_jumps"] = list(ci.state_jumps)

    return replace_sim_spec(base_spec, **kw)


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



def dose_events_to_pwconst_u(
    events: Sequence[Any],
    *,
    t0: float,
    tf: float,
    m: int,
    bolus_dt: float = 1e-6,
    t_unit: Any = None,
    u_unit: Any = None,
) -> tuple[Callable[[float], Union[float, np.ndarray]], list[float]]:
    """Compile DoseEvent list into a PW-constant u(t) (left-hold) and its knot grid.

    This is the *internal* representation used by ZOH/pw-const workflows.

    - Infusions are represented exactly on their start/end times.
    - Bolus events are approximated as short infusions of duration ``bolus_dt``:
        rate = amt / bolus_dt

    Parameters
    ----------
    events:
        Iterable of DoseEvent / UFunctionEvent. UFunctionEvent are ignored here
        (they already carry a callable and are not expanded/segmented here).
    t0, tf:
        Simulation window. Knots are clipped to [t0, tf].
    m:
        Number of input channels expected by the model (dimension of u(t)).
        Convention: DoseEvent.cmt is 1-indexed and mapped to u[cmt-1].
    bolus_dt:
        Duration used to approximate a bolus as a finite infusion.
        Choose small relative to your solver step.
    """
    # Local import to avoid circular deps at module import time.
    from pkmetrics.scenarios.dose_events import DoseEvent, UFunctionEvent, expand_addl_ii  # type: ignore

    if m <= 0:
        raise ValueError("m must be positive (number of input channels).")
    t0 = float(t0)
    tf = float(tf)
    if tf < t0:
        raise ValueError("require tf >= t0")
    bolus_dt = float(bolus_dt)
    if not np.isfinite(bolus_dt) or bolus_dt <= 0:
        raise ValueError("bolus_dt must be finite and > 0")

    expanded = expand_addl_ii(events)

    # Active infusion windows: list[(t_start, t_end, cmt_index, rate)]
    windows: list[tuple[float, float, int, float]] = []
    for e in expanded:
        if isinstance(e, UFunctionEvent):
            continue
        if not isinstance(e, DoseEvent):
            continue
        cmt_idx = int(e.cmt) - 1
        if cmt_idx < 0 or cmt_idx >= m:
            raise ValueError(f"DoseEvent.cmt={e.cmt} out of range for m={m}")
        if e.rate is None:  # bolus -> short infusion
            t_start = float(e.time)
            t_end = t_start + bolus_dt
            rate = float(e.amt) / bolus_dt  # type: ignore[arg-type]
        else:
            t_start = float(e.time)
            tinf = float(e.tinf) if e.tinf is not None else 0.0
            t_end = t_start + tinf
            rate = float(e.rate)

        # clip to [t0, tf]
        if t_end <= t0 or t_start >= tf:
            continue
        t_start = max(t_start, t0)
        t_end = min(t_end, tf)
        if t_end > t_start:
            windows.append((t_start, t_end, cmt_idx, rate))

    # Knots = {t0, tf} U {starts, ends}
    knots_set = {t0, tf}
    for a, b, _, _ in windows:
        knots_set.add(a)
        knots_set.add(b)
    knots = sorted(knots_set)
    if len(knots) == 1:
        knots = [t0, tf]

    def _u_at(t: float) -> np.ndarray:
        u = np.zeros((m,), dtype=float)
        for a, b, j, r in windows:
            if a <= t < b:
                u[j] += r
        return u

    values = [_u_at(t) for t in knots]
    u_fun = make_pwconst_u(knots, values, t_unit=t_unit, u_unit=u_unit)
    return u_fun, knots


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


def _time_grid_to_float_list(t_like: Any, t_unit: Any | None = None) -> list[float]:
    """Convert a time grid (possibly pint-aware) to a plain float list."""
    arr = np.asarray(getattr(t_like, "magnitude", t_like)) if _is_qty(t_like) else np.asarray(t_like)
    if arr.size == 0:
        return []
    if _is_qty(t_like):
        if t_unit is None:
            t_unit = getattr(t_like, "units", None)
        if t_unit is None:
            raise ValueError("Quantity time grid requires an explicit or attached time unit")
        return [float(tt.to(t_unit).magnitude) for tt in t_like.reshape(-1)]
    return list(map(float, np.asarray(t_like, dtype=float).reshape(-1)))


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

    # Auto-derivation path: if cases carry dose_events and user did not request grouping,
    # build one spec per unique regimen (avoids redundant user-defined u(t)).
    #
    # IMPORTANT: dose_events are NOT exclusive with a callable base input u(t).
    # If sim_spec.u is callable, we still group by regimen and compile both:
    #   u_total = u_base + u_events
    auto_group_by_events = False
    if group_key is None and group_spec_builder is None:
        auto_group_by_events = any(((c.meta or {}).get('dose_events', None)) for c in cases)

    engine_kind, mgr = _make_manager(model, runner_spec)

    # Internal auto-grouping by regimen when dose_events are present.
    # NOTE: We implement it *after* manager construction so we can infer the
    # base input dimension from the built system matrices (no heuristics).
    if auto_group_by_events and engine_kind in ("lin", "split", "nl"):
        import numpy as np
        from pkmetrics.scenarios.input_compiler import compile_from_events as _compile_from_events
        from pkmetrics.scenarios.input_compiler import compile_from_function as _compile_from_function
        from pkmetrics.scenarios.input_compiler import compile_inputs as _compile_inputs
        from pkmetrics.scenarios.input_compiler import u_pwconst_left_hold as _u_pw_left
        from pkmetrics.scenarios.input_compiler import make_pwconst_u as _make_pw_u
        from pkmetrics.scenarios.input_options import input_options_from_meta
        from pkmetrics.scenarios.dose_events import DoseEvent, normalize_dose_event, realize_addl

        def _infer_lin_dims() -> tuple[int, int, np.ndarray]:
            # Build once with first case's param overrides.
            param_over, _extra = _split_overrides(mgr.model, dict(cases[0].overrides))
            sys0 = mgr.model.build(**param_over) if hasattr(mgr.model, 'build') else mgr.model.builder(param_over)  # type: ignore[attr-defined]
            # LinModel: sys0 is LinSystem/LinMatrices; Split: HybridSystem; NL additive not handled here.
            mats = getattr(sys0, 'mats', sys0)
            K = np.asarray(getattr(mats, 'K'), dtype=float)
            B = np.asarray(getattr(mats, 'B'), dtype=float)
            if B.ndim == 1:
                B = B.reshape(-1, 1)
            return int(K.shape[0]), int(B.shape[1]), B

        if engine_kind == "nl":
            # Deterministic dimensions for NL:
            # - n_state from A0 length
            # - m from model.u_dim (preferred) or len(model.input_names)
            n_state_base = int(len(getattr(sim_spec, "A0")))
            u_dim = getattr(getattr(mgr, "model", None), "u_dim", None)
            if u_dim is None:
                in_names = getattr(getattr(mgr, "model", None), "input_names", ())
                u_dim = int(len(in_names)) if in_names else None
            if u_dim is None:
                raise ValueError(
                    "Non-linear models require an explicit input dimension to compile dose_events. "
                    "Set NonLinModel.u_dim (preferred) or provide input_names with the intended length."
                )
            m_base = int(u_dim)
            B_base = None  # not used for NL
        else:
            n_state_base, m_base, B_base = _infer_lin_dims()

        def _therapy_key(case: Case) -> Hashable:
            events = list((case.meta or {}).get("dose_events", []) or [])
            opts = input_options_from_meta((case.meta or {}).get("dose_input_options", None))
            return _dose_signature(events, opts)

        def _build_spec_for_group(key: Hashable, base_spec: Any) -> Any:
            # Representative case for this group.
            rep = next(c for c in cases if _therapy_key(c) == key)
            events = list((rep.meta or {}).get("dose_events", []) or [])
            opts = input_options_from_meta((rep.meta or {}).get("dose_input_options", None))

            # ---- Base u(t) (may be callable or constant). Always treat as dimension m_base.
            u_base = getattr(base_spec, "u", None)
            if u_base in (None, "auto"):
                u_base = 0.0

            t_vec = _time_grid_to_float_list(getattr(base_spec, "t"))
            grid = list(t_vec) if t_vec else [0.0]

            # NL and LTI share the same compiler for base u(t)
            ci_base = _compile_from_function(lambda tt: u_base(tt), grid=grid, m=m_base) if callable(u_base) else _compile_from_function(lambda tt, u0=u_base: u0, grid=grid, m=m_base)

            if engine_kind == "nl":
                # For NL: compile events into the SAME u-dimension space (no extra channels).
                # This means DoseEvent.cmt targets u-index (cmt-1) for infusions/short-infusions.
                ci = _compile_inputs(u=(lambda tt: u_base(tt)) if callable(u_base) else (lambda tt, u0=u_base: u0),
                                    grid=grid,
                                    events=events,
                                    options=opts,
                                    m=m_base,
                                    n_state=n_state_base)

                if ci.pw_times is not None and ci.pw_values is not None:
                    u_total = _make_pw_u(ci.pw_times, ci.pw_values)
                else:
                    u_total = ci.u_callable or u_base

                jumps = list(getattr(base_spec, "state_jumps", None) or [])
                if ci.state_jumps:
                    jumps.extend(list(ci.state_jumps))

                return replace_sim_spec(
                    base_spec,
                    u=u_total,
                    state_jumps=jumps,
                )

            # ---- Dose-event inputs as *additional channels* (no remapping heuristics)
            # We create one channel per distinct cmt used as an INPUT (infusions + short-infusion bolus).
            dose = [normalize_dose_event(e) for e in events if isinstance(e, DoseEvent)]
            dose = realize_addl(dose, keep_compact=False)
            cmts: list[int] = []
            for e in dose:
                is_infusion = (e.rate is not None and float(e.rate) > 0) or (e.tinf is not None and float(e.tinf) > 0)
                if is_infusion:
                    cmts.append(int(e.cmt))
                else:
                    if opts.bolus_mode == "short_infusion":
                        cmts.append(int(e.cmt))
            uniq_cmts = sorted(set(cmts))
            m_events = int(len(uniq_cmts))

            ci_ev = None
            jumps_ev: list[tuple[float, np.ndarray]] = []

            if m_events == 0 and opts.bolus_mode == "state_jump":
                for e in dose:
                    is_infusion = (e.rate is not None and float(e.rate) > 0) or (e.tinf is not None and float(e.tinf) > 0)
                    if is_infusion:
                        raise RuntimeError("Internal inconsistency: infusion event found with m_events == 0")
                    idx = int(e.cmt) - 1
                    if not (0 <= idx < n_state_base):
                        raise ValueError(f"DoseEvent.cmt={e.cmt} out of range for n_state={n_state_base}")
                    if e.amt is None:
                        raise ValueError(f"Bolus DoseEvent requires amt; got None for cmt={e.cmt}")
                    dv = np.zeros((n_state_base,), dtype=float)
                    dv[idx] += float(e.amt)
                    jumps_ev.append((float(e.time), dv))
            else:
                if m_events > 0:
                    cmt_to_idx = {c: i for i, c in enumerate(uniq_cmts)}

                    def _cmt_to_input(cmt: int) -> int:
                        return int(cmt_to_idx[int(cmt)])
                else:
                    def _cmt_to_input(cmt: int) -> int:
                        raise ValueError(f"No input channels available for DoseEvent.cmt={cmt}")

                ci_ev = _compile_from_events(
                    events,
                    options=opts,
                    m=m_events,
                    n_state=n_state_base,
                    cmt_to_input=_cmt_to_input,
                    # state jumps still map to state index (cmt-1)
                )

            # ---- Merge as concatenation of channels: [u_base ; u_events]
            # Union knot set
            tset: set[float] = set()
            if ci_base.pw_times is not None:
                tset.update(float(x) for x in ci_base.pw_times)
            if ci_ev is not None and ci_ev.pw_times is not None:
                tset.update(float(x) for x in ci_ev.pw_times)
            pw_times = np.array(sorted(tset), dtype=float) if tset else None

            if pw_times is not None:
                # resample each part to union grid
                base_vals = np.vstack([
                    _u_pw_left(tk, times=ci_base.pw_times, values=ci_base.pw_values)
                    for tk in pw_times
                ]) if ci_base.pw_times is not None and ci_base.pw_values is not None else np.zeros((pw_times.size, m_base), dtype=float)

                ev_vals = None
                if ci_ev is not None and ci_ev.pw_times is not None and ci_ev.pw_values is not None:
                    ev_vals = np.vstack([
                        _u_pw_left(tk, times=ci_ev.pw_times, values=ci_ev.pw_values)
                        for tk in pw_times
                    ])
                else:
                    ev_vals = np.zeros((pw_times.size, m_events), dtype=float)

                pw_values = np.hstack([base_vals, ev_vals])
                u_total = _make_pw_u(pw_times, pw_values)
                u_change_times = list(map(float, pw_times))
            else:
                # Fallback (no knots): constant base + no events
                pw_values = None
                u_total = u_base
                u_change_times = None

            # state jumps (from events only; plus any already on base_spec)
            jumps = list(getattr(base_spec, "state_jumps", None) or [])
            jumps.extend(jumps_ev)
            if ci_ev is not None and ci_ev.state_jumps:
                jumps.extend(list(ci_ev.state_jumps))

            # B augmentation for event channels
            if m_events > 0:
                B_ev = np.zeros((n_state_base, m_events), dtype=float)
                for j, cmt in enumerate(uniq_cmts):
                    idx = int(cmt) - 1
                    if not (0 <= idx < n_state_base):
                        raise ValueError(f"DoseEvent.cmt={cmt} out of range for n_state={n_state_base}")
                    B_ev[idx, j] = 1.0
                B_aug = np.hstack([B_base, B_ev])
            else:
                B_aug = B_base

            return replace_sim_spec(
                base_spec,
                u=u_total,
                zoh_policy=("exact_pwconst" if getattr(base_spec, "method", "odeint") == "zoh" else getattr(base_spec, "zoh_policy", "uniform")),
                u_change_times=u_change_times,
                state_jumps=jumps,
                B_override=B_aug,
            )

        group_key = _therapy_key
        group_spec_builder = _build_spec_for_group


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
                    out[i] = FailedCase(case=c, error_type=type(ee).__name__, error_msg=_format_exception_message(ee))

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
            out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=_format_exception_message(ee)))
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
                    out[i] = FailedCase(case=c, error_type=type(ee).__name__, error_msg=_format_exception_message(ee))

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
            out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=_format_exception_message(ee)))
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
                    out[i] = FailedCase(case=c, error_type=type(ee).__name__, error_msg=_format_exception_message(ee))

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
                out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=_format_exception_message(ee)))
        return out
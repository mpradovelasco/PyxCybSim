# PyxCybSim/scenarios/input_compiler.py
"""
core.scenarios.input_compiler
==================================

Single place to compile regimen inputs (DoseEvent / UFunctionEvent / u(t)) into
an executable representation consumed by all engines (LTI / NL / split).

Goals
-----
- Remove redundancy: if users provide DoseEvent, they should not need to also
  provide u(t).
- Keep engines simple: engines receive a uniform "compiled input" structure:
  piecewise-constant inputs + optional exact state jumps.
- Support addl/ii expansion consistently.
- Keep ss field for compatibility, but do NOT implement steady-state yet.

Conventions
-----------
- DoseEvent.cmt is 1-indexed.
- Default mapping for input channels: input_index = cmt - 1.
- Default mapping for state jumps: state_index = cmt - 1 (typical PK state=amount).

You can override these mappings with callables in `compile_from_events`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Literal, Mapping, Sequence, Tuple, List, Optional

import numpy as np

from .dose_events import DoseEvent, DoseLikeEvent, UFunctionEvent, normalize_event, normalize_dose_event, realize_addl
from .input_options import InputOptions, input_options_from_meta
from core.ownSetting.units import (
    is_quantity as _is_quantity,
    parse_unit_like as _parse_unit_like,
    convert_scalar_to_unit as _convert_scalar_to_unit,
    convert_rate_from_amount_and_duration as _convert_rate_from_amount_and_duration,
    resolve_input_rate_unit as _resolve_input_rate_unit,
    input_to_float_array_in_unit as _input_to_float_array_in_unit,
)

BolusMode = Literal["state_jump", "short_infusion"]


# ----------------------------
# Piecewise-constant utilities
# ----------------------------

def _as_1d_float_array(x: Any) -> np.ndarray:
    return np.asarray(x, dtype=float).reshape(-1)


def u_pwconst_left_hold(t: float, *, times: np.ndarray, values: np.ndarray) -> np.ndarray:
    """Left-hold pw-constant evaluation. times must be sorted increasing."""
    idx = np.searchsorted(times, float(t), side="right") - 1
    if idx < 0:
        idx = 0
    if idx >= times.size:
        idx = times.size - 1
    return values[idx]


def make_pwconst_u(times: Any, values: Any) -> Callable[[float], Any]:
    """Build a callable u(t) from pw-constant samples under left-hold convention."""
    t_arr = _as_1d_float_array(times)
    v_arr = np.asarray(values, dtype=float)

    if v_arr.ndim == 1:
        v_arr = v_arr.reshape(-1, 1)
        scalar_out = True
    elif v_arr.ndim == 2:
        scalar_out = False
    else:
        raise ValueError("values must be 1D or 2D array-like")

    if v_arr.shape[0] != t_arr.size:
        raise ValueError("For left-hold convention, require values.shape[0] == len(times).")

    def _u(t: float, _times=t_arr, _values=v_arr, _scalar=scalar_out):  # noqa: B008
        out = u_pwconst_left_hold(float(t), times=_times, values=_values)
        if _scalar:
            return float(out.reshape(-1)[0])
        return out

    return _u


# ----------------------------
# Compiled input representation
# ----------------------------


@dataclass(frozen=True, slots=True)
class CompiledInputs:
    """Uniform compiled input for engines."""

    # Base callable (optional). If None, engine should use pwconst.
    u_callable: Optional[Callable[[float], Any]] = None

    # Piecewise-constant representation (optional)
    pw_times: Optional[np.ndarray] = None  # shape (K,)
    pw_values: Optional[np.ndarray] = None  # shape (K,m)

    # Exact state jumps (bolus exact)
    state_jumps: Tuple[Tuple[float, np.ndarray], ...] = ()

    # Times where input changes (typically pw_times)
    u_change_times: Optional[np.ndarray] = None

    # Traceability
    meta: Mapping[str, Any] = field(default_factory=dict)


# ----------------------------
# Helpers
# ----------------------------


def normalize_events(events: Sequence[DoseLikeEvent]) -> list[DoseLikeEvent]:
    """Validate event list and normalize DoseEvent fields."""
    out: list[DoseLikeEvent] = [normalize_event(e) for e in events]
    out.sort(key=lambda ev: float(getattr(ev, "time", 0.0)))
    return out


def _default_cmt_to_index(cmt: int) -> int:
    return int(cmt) - 1


def _resolve_bolus_dt(e: DoseEvent, opts: InputOptions) -> float:
    return opts.resolved_bolus_dt(tag=e.tag, event_bolus_dt=e.bolus_dt)



def compile_from_events(
    events: Sequence[DoseLikeEvent],
    *,
    options: InputOptions | Mapping[str, Any] | None = None,
    m: int,
    n_state: int,
    cmt_to_input: Callable[[int], int] | None = None,
    cmt_to_state_jump: Callable[[int], int] | None = None,
    t_unit: Any = None,
    u_unit: Any = None,
    canonical_A_unit: Any = None,
    A_unit: Any = None,
) -> CompiledInputs:
    """Compile DoseEvent into pw-const u(t) + optional exact state jumps."""
    if canonical_A_unit is not None and A_unit is not None:
        raise ValueError("Use only one of canonical_A_unit or deprecated A_unit")
    if canonical_A_unit is None:
        canonical_A_unit = A_unit
    effective_u_unit = _resolve_input_rate_unit(
        canonical_u_unit=u_unit,
        A_unit=canonical_A_unit,
        t_unit=t_unit,
        quantity_name="input",
    )
    opts = input_options_from_meta(options)
    cmt_to_input = cmt_to_input or _default_cmt_to_index
    cmt_to_state_jump = cmt_to_state_jump or _default_cmt_to_index

    evs = normalize_events(list(events))
    dose_evs = [e for e in evs if isinstance(e, DoseEvent)]
    other = [e for e in evs if not isinstance(e, DoseEvent)]

    # Expand addl/ii for DoseEvent only
    dose_evs = [normalize_dose_event(e) for e in dose_evs]
    dose_evs = realize_addl(dose_evs, keep_compact=False)

    # ss is kept but not implemented (no history/periodic solution)

    delta_by_time: dict[float, np.ndarray] = {}
    knots_set: set[float] = set()
    jumps: list[tuple[float, np.ndarray]] = []

    def add_delta(t: float, vec: np.ndarray) -> None:
        if t in delta_by_time:
            delta_by_time[t] = delta_by_time[t] + vec
        else:
            delta_by_time[t] = vec.copy()

    for e in dose_evs:
        t = _convert_scalar_to_unit(e.time, source_unit=e.time_unit, target_unit=t_unit, name="time")

        # Bolus
        rate_is_zero = (e.rate is None)
        if not rate_is_zero:
            rate_cmp = _convert_scalar_to_unit(e.rate, source_unit=e.rate_unit, target_unit=effective_u_unit, name="rate")
            rate_is_zero = (rate_cmp == 0.0)

        if rate_is_zero:
            if opts.bolus_mode == "state_jump":
                j = int(cmt_to_state_jump(int(e.cmt)))
                if not (0 <= j < n_state):
                    raise ValueError(
                        f"state jump index out of range: cmt={e.cmt} -> {j}, n_state={n_state}"
                    )
                jump_vec = np.zeros((n_state,), dtype=float)
                amt_f = 0.0 if e.amt is None else _convert_scalar_to_unit(
                    e.amt, source_unit=e.amt_unit, target_unit=canonical_A_unit, name="amt"
                )
                jump_vec[j] += amt_f
                jumps.append((t, jump_vec))
            else:
                dt = _resolve_bolus_dt(e, opts)
                rate = _convert_rate_from_amount_and_duration(
                    e.amt,
                    dt,
                    amt_source_unit=e.amt_unit,
                    dt_source_unit=e.time_unit,
                    target_rate_unit=effective_u_unit,
                )
                i = int(cmt_to_input(int(e.cmt)))
                if not (0 <= i < m):
                    raise ValueError(f"input index out of range: cmt={e.cmt} -> {i}, m={m}")
                vec = np.zeros((m,), dtype=float)
                vec[i] = rate
                # The stop knot uses the model's time coordinate.
                t_end = t + _convert_scalar_to_unit(
                    dt, source_unit=e.time_unit, target_unit=t_unit, name="bolus_dt"
                )
                add_delta(t, vec)
                add_delta(t_end, -vec)
                knots_set.add(t)
                knots_set.add(t_end)
            continue

        # Infusion
        rate = _convert_scalar_to_unit(e.rate, source_unit=e.rate_unit, target_unit=effective_u_unit, name="rate")
        tinf = _convert_scalar_to_unit(e.tinf, source_unit=e.time_unit, target_unit=t_unit, name="tinf") if e.tinf is not None else 0.0
        if tinf <= 0:
            raise ValueError("infusion with rate>0 requires tinf>0")
        i = int(cmt_to_input(int(e.cmt)))
        if not (0 <= i < m):
            raise ValueError(f"input index out of range: cmt={e.cmt} -> {i}, m={m}")
        vec = np.zeros((m,), dtype=float)
        vec[i] = rate
        add_delta(t, vec)
        add_delta(t + tinf, -vec)
        knots_set.add(t)
        knots_set.add(t + tinf)

    # Build knots and values (left-hold)
    if knots_set:
        knots = np.array(sorted(knots_set), dtype=float)
        values = np.zeros((knots.size, m), dtype=float)
        cur = np.zeros((m,), dtype=float)
        for k, tk in enumerate(knots):
            if tk in delta_by_time:
                cur = cur + delta_by_time[tk]
            values[k, :] = cur
    else:
        knots = None
        values = None

    jumps.sort(key=lambda x: x[0])

    return CompiledInputs(
        u_callable=None,
        pw_times=knots,
        pw_values=values,
        state_jumps=tuple((t, v) for t, v in jumps),
        u_change_times=(knots.copy() if knots is not None else None),
        meta={
            "source": "events",
            "options": opts,
            "n_events": len(dose_evs),
            "other_events": other,
        },
    )


def compile_from_function(
    u: Callable[[float], Any],
    *,
    grid: Sequence[float],
    m: int,
    t_unit: Any = None,
    u_unit: Any = None,
    canonical_A_unit: Any = None,
    A_unit: Any = None,
) -> CompiledInputs:
    """Compile a general u(t) to pw-const on a given grid."""
    if canonical_A_unit is not None and A_unit is not None:
        raise ValueError("Use only one of canonical_A_unit or deprecated A_unit")
    if canonical_A_unit is None:
        canonical_A_unit = A_unit

    effective_u_unit = _resolve_input_rate_unit(
        canonical_u_unit=u_unit,
        A_unit=canonical_A_unit,
        t_unit=t_unit,
        quantity_name="input",
    )

    times = _as_1d_float_array(grid)
    if times.size == 0:
        raise ValueError("grid must be non-empty")

    def _u_callable_float(ti: float) -> np.ndarray:
        vv = _input_to_float_array_in_unit(u(float(ti)), effective_u_unit, name="u(t)").reshape(-1)
        vv = np.asarray(vv, dtype=float).reshape(-1)
        if vv.size == 1 and m == 1:
            vv = vv.reshape(1)
        if vv.size != m:
            raise ValueError(f"u(t) returned size {vv.size}, expected m={m}")
        return vv

    vals = [_u_callable_float(float(t)) for t in times]
    values = np.vstack(vals)

    return CompiledInputs(
        u_callable=_u_callable_float,
        pw_times=times,
        pw_values=values,
        state_jumps=(),
        u_change_times=times.copy(),
        meta={"source": "function", "u_unit": effective_u_unit},
    )


def merge_inputs(base: CompiledInputs, add: CompiledInputs) -> CompiledInputs:
    """Merge two compiled inputs (pwconst sums, jumps concatenation)."""
    if base.pw_times is None and add.pw_times is None:
        pw_times = None
        pw_values = None
    else:
        tset: set[float] = set()
        if base.pw_times is not None:
            tset.update(float(x) for x in base.pw_times)
        if add.pw_times is not None:
            tset.update(float(x) for x in add.pw_times)
        pw_times = np.array(sorted(tset), dtype=float)

        def resample(ci: CompiledInputs, m_hint: int) -> np.ndarray:
            if ci.pw_times is None or ci.pw_values is None:
                return np.zeros((pw_times.size, m_hint), dtype=float)

            t_first = float(ci.pw_times[0])
            is_event_like = (ci.meta or {}).get("source") == "events"

            rows = []
            for t in pw_times:
                tt = float(t)

                # Critical fix:
                # For event-derived inputs, the piecewise-constant representation
                # is naturally defined from the first event knot onward. When
                # merging with another input on a larger union grid, sampling
                # strictly before the first event knot must yield zero rather
                # than the first post-knot value.
                if is_event_like and tt < t_first:
                    rows.append(np.zeros((m_hint,), dtype=float))
                else:
                    rows.append(
                        u_pwconst_left_hold(tt, times=ci.pw_times, values=ci.pw_values)
                    )
            return np.vstack(rows)


        m_hint = (
            int(base.pw_values.shape[1])
            if base.pw_values is not None
            else int(add.pw_values.shape[1])
            if add.pw_values is not None
            else 1
        )
        pw_values = resample(base, m_hint) + resample(add, m_hint)

    jumps = list(base.state_jumps) + list(add.state_jumps)
    jumps.sort(key=lambda x: x[0])

    if base.u_callable and add.u_callable:
        def u_sum(t: float, ua=base.u_callable, ub=add.u_callable):  # noqa: B008
            return np.asarray(ua(t), dtype=float) + np.asarray(ub(t), dtype=float)

        u_callable = u_sum
    else:
        u_callable = base.u_callable or add.u_callable

    return CompiledInputs(
        u_callable=u_callable,
        pw_times=pw_times,
        pw_values=pw_values,
        state_jumps=tuple(jumps),
        u_change_times=(pw_times.copy() if pw_times is not None else None),
        meta={"source": "mixed", "base": base.meta, "add": add.meta},
    )


def compile_inputs(
    *,
    u: Callable[[float], Any] | None = None,
    grid: Sequence[float] | None = None,
    events: Sequence[DoseLikeEvent] | None = None,
    options: InputOptions | Mapping[str, Any] | None = None,
    m: int | None = None,
    n_state: int | None = None,
    t_unit: Any = None,
    u_unit: Any = None,
    canonical_A_unit: Any = None,
    A_unit: Any = None,
) -> CompiledInputs:
    """Single entry point."""
    if canonical_A_unit is not None and A_unit is not None:
        raise ValueError("Use only one of canonical_A_unit or deprecated A_unit")
    if canonical_A_unit is None:
        canonical_A_unit = A_unit

    if events is None and u is None:
        return CompiledInputs(meta={"source": "none"})

    parts: list[CompiledInputs] = []

    if events is not None:
        if m is None or n_state is None:
            raise ValueError("m and n_state required when compiling from events")
        parts.append(
            compile_from_events(
                events,
                options=options,
                m=m,
                n_state=n_state,
                t_unit=t_unit,
                u_unit=u_unit,
                canonical_A_unit=canonical_A_unit,
            )
        )

    if u is not None:
        if m is None:
            raise ValueError("m required when compiling from function")
        if grid is None:
            raise ValueError("grid required when compiling from function")
        parts.append(
            compile_from_function(
                u,
                grid=grid,
                m=m,
                t_unit=t_unit,
                u_unit=u_unit,
                canonical_A_unit=canonical_A_unit,
            )
        )

    out = parts[0]
    for p in parts[1:]:
        out = merge_inputs(out, p)
    return out

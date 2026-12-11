# PyxCybSim/scenarios/grouping.py
"""
core.scenarios.grouping
===========================

Public grouping policies for grouped execution of sweep cases.

This module provides a stable, user-facing interface for case grouping and
per-group simulation-spec compilation. It is intentionally independent from
`runners.py` to avoid circular imports and to keep grouping semantics explicit.

Current public policy
---------------------
- Regimen-based grouping:
    Group cases by the normalized signature of `case.meta["dose_events"]`
    together with the effective `dose_input_options`, and build one SimSpec
    per regimen group.

Two builder levels are provided
-------------------------------
1) build_sim_spec_from_regimen():
   Generic lightweight public builder reconstructed only from the hashable
   regimen key.

2) grouping_by_regimen_for_runner() / make_regimen_group_spec_builder():
   Runner-aware builder factory used internally by runners. It preserves the
   previous engine-specific semantics for NL, LIN, and SPLIT execution.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass
import hashlib
from typing import Any, Callable, Hashable, Mapping, Optional, Sequence, Set

import numpy as np

from .sweeps import Case
from .dose_events import DoseEvent, DoseLikeEvent, normalize_dose_event, realize_addl
from .input_options import InputOptions, input_options_from_meta
from .input_compiler import (
    compile_from_events as _compile_from_events,
    compile_from_function as _compile_from_function,
    compile_inputs as _compile_inputs,
    merge_inputs as _merge_inputs,
    make_pwconst_u as _make_pwconst_u,
    u_pwconst_left_hold as _u_pw_left,
)

# ---------------------------------------------------------------------
# Public types
# ---------------------------------------------------------------------

GroupKeyFn = Callable[[Case], Hashable]
GroupSpecBuilder = Callable[[Hashable, Any], Any]


@dataclass(frozen=True)
class GroupingPolicy:
    """
    Public grouped-execution policy.

    Parameters
    ----------
    name:
        Human-readable policy name.
    group_key:
        Function mapping a Case to a hashable group key.
    group_spec_builder:
        Function building a SimSpec-like object for one group from the group key
        and a base SimSpec.
    requires_preprocessed_regimen:
        If True, the policy assumes that hierarchical regimen inheritance has
        already been resolved, so `case.meta["dose_events"]` is final.
    """

    name: str
    group_key: GroupKeyFn
    group_spec_builder: GroupSpecBuilder
    requires_preprocessed_regimen: bool = False


# ---------------------------------------------------------------------
# Small internal helpers
# ---------------------------------------------------------------------

from dataclasses import fields as dc_fields, is_dataclass

def _replace_sim_spec(base_spec: Any, **kwargs: Any) -> Any:
    """
    Best-effort immutable-style replacement for SimSpec-like objects.

    Unsupported keyword arguments are ignored. This is important because
    different spec classes expose different fields, e.g. SimSpecNL does not
    support `u_change_times`, `zoh_policy`, or `B_override`.
    """
    if is_dataclass(base_spec):
        allowed = {f.name for f in dc_fields(base_spec)}
        filtered = {k: v for k, v in kwargs.items() if k in allowed}
        from dataclasses import replace as dc_replace
        return dc_replace(base_spec, **filtered)

    d = dict(getattr(base_spec, "__dict__", {}))
    d.update(kwargs)

    try:
        import inspect
        sig = inspect.signature(type(base_spec))
        allowed = {
            name for name, p in sig.parameters.items()
            if name != "self"
            and p.kind in (
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
                inspect.Parameter.KEYWORD_ONLY,
            )
        }
        d = {k: v for k, v in d.items() if k in allowed}
    except Exception:
        pass

    return type(base_spec)(**d)


def _time_grid_to_float_list(t: Any, *, t_unit: Any = None) -> list[float]:
    if hasattr(t, "to") and hasattr(t, "magnitude"):
        arr = np.asarray(t.to(t_unit).magnitude if t_unit is not None else t.magnitude, dtype=float).reshape(-1)
    else:
        arr = np.asarray(t, dtype=float).reshape(-1)
    if arr.size == 0:
        raise ValueError("SimSpec.t must contain at least one time point.")
    return [float(x) for x in arr]




def _resolve_target_units_from_manager_or_spec(mgr: Any | None, base_spec: Any) -> tuple[Any, Any, Any]:
    t_unit = None
    u_unit = None
    A_unit = None
    try:
        if mgr is not None and hasattr(mgr, "build_mats"):
            # Respect the manager's effective linear realization. For linear
            # managers this is controlled by SimulationManager.variant_default,
            # which may now be set through RunnerSpec.variant.
            _params_eff, mats = mgr.build_mats({})
            meta = getattr(mats, "meta", {}) or {}
            t_unit = meta.get("t_unit", None)
            u_unit = meta.get("u_unit", None)
            A_unit = meta.get("A_unit", None)
        elif mgr is not None and hasattr(getattr(mgr, "model", None), "build"):
            sys0 = mgr.model.build(overrides={})
            if hasattr(sys0, "mats"):
                meta = getattr(sys0.mats, "meta", {}) or {}
            else:
                meta = getattr(sys0, "meta", {}) or {}
            t_unit = meta.get("t_unit", None)
            u_unit = meta.get("u_unit", None)
            A_unit = meta.get("A_unit", None)
    except Exception:
        pass
    if t_unit is None:
        t = getattr(base_spec, "t", None)
        t_unit = getattr(t, "units", None)
    if A_unit is None:
        A0 = getattr(base_spec, "A0", None)
        A_unit = getattr(A0, "units", None)
    return t_unit, u_unit, A_unit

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


def _split_overrides_for_model(model: Any, overrides: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    allowed = _param_field_names(model)
    if not allowed:
        return dict(overrides), {}
    param_overrides = {k: v for k, v in overrides.items() if k in allowed}
    extra = {k: v for k, v in overrides.items() if k not in allowed}
    return param_overrides, extra


def _dose_signature(events: Sequence[DoseLikeEvent], opts: InputOptions) -> tuple:
    """
    Build a hashable signature for a DoseEvent-based regimen.

    Notes
    -----
    - Only classic DoseEvent objects participate in the signature.
    - addl/ii compact notation is expanded for grouping stability.
    - The effective InputOptions are included because they affect compilation.
    """
    dose = [normalize_dose_event(e) for e in events if isinstance(e, DoseEvent)]
    dose = realize_addl(dose, keep_compact=False)

    tup = []
    for e in dose:
        tup.append(
            (
                float(e.time),
                int(e.cmt),
                None if e.amt is None else float(e.amt),
                None if e.rate is None else float(e.rate),
                None if e.tinf is None else float(e.tinf),
                getattr(e, "bolus_dt", None),
                e.tag,
                e.time_unit,
                e.amt_unit,
                e.rate_unit,
            )
        )
    tup.sort()

    return (
        tuple(tup),
        opts.bolus_mode,
        float(opts.default_bolus_dt),
        tuple(sorted((str(k), float(v)) for k, v in (opts.bolus_dt_by_tag or {}).items())),
    )


def _events_and_opts_from_regimen_key(key: Hashable) -> tuple[list[DoseEvent], InputOptions]:
    """
    Reconstruct a normalized DoseEvent list and InputOptions from a regimen key.
    """
    dose_tup, bolus_mode, default_bolus_dt, bolus_dt_by_tag = key  # type: ignore[misc]

    events: list[DoseEvent] = []
    for item in dose_tup:
        if len(item) == 10:
            time, cmt, amt, rate, tinf, bolus_dt, tag, time_unit, amt_unit, rate_unit = item
        elif len(item) == 7:
            time, cmt, amt, rate, tinf, bolus_dt, tag = item
            time_unit = None
            amt_unit = None
            rate_unit = None
        else:
            raise ValueError(f"Unexpected regimen key item format: {item!r}")
        events.append(
            DoseEvent(
                time=time,
                cmt=cmt,
                amt=amt,
                rate=rate,
                tinf=tinf,
                tag=tag,
                bolus_dt=bolus_dt,
                time_unit=time_unit,
                amt_unit=amt_unit,
                rate_unit=rate_unit,
            )
        )

    opts = InputOptions(
        bolus_mode=bolus_mode,
        default_bolus_dt=float(default_bolus_dt),
        bolus_dt_by_tag={str(k): float(v) for k, v in bolus_dt_by_tag},
    )
    return events, opts


def _infer_nl_input_dim(mgr: Any) -> int:
    u_dim = getattr(getattr(mgr, "model", None), "u_dim", None)
    if u_dim is None:
        in_names = getattr(getattr(mgr, "model", None), "input_names", ())
        u_dim = int(len(in_names)) if in_names else None
    if u_dim is None:
        raise ValueError(
            "Non-linear models require an explicit input dimension to compile dose_events. "
            "Set NonLinModel.u_dim (preferred) or provide input_names."
        )
    return int(u_dim)


def _infer_lin_split_dims(
    *,
    mgr: Any,
    cases: Sequence[Case],
) -> tuple[int, int, np.ndarray]:
    """
    Infer (n_state_base, m_base, B_base) from the first case / built system.
    """
    if not cases:
        raise ValueError("Cannot infer linear/split dimensions from an empty case list.")

    param_over, _extra = _split_overrides_for_model(mgr.model, dict(cases[0].overrides))
    if hasattr(mgr, "build_mats"):
        # Use the manager path when available so dimension inference follows
        # the same core/extended realization selected for execution.
        _params_eff, mats = mgr.build_mats(param_over)
    else:
        sys0 = (
            mgr.model.build(**param_over)
            if hasattr(mgr.model, "build")
            else mgr.model.builder(param_over)  # type: ignore[attr-defined]
        )
        mats = getattr(sys0, "mats", sys0)

    K = np.asarray(getattr(mats, "K"), dtype=float)
    B = np.asarray(getattr(mats, "B"), dtype=float)
    if B.ndim == 1:
        B = B.reshape(-1, 1)

    return int(K.shape[0]), int(B.shape[1]), B


# ---------------------------------------------------------------------
# Public regimen policy
# ---------------------------------------------------------------------

def group_key_from_regimen(case: Case) -> Hashable:
    """
    Public grouping key for DoseEvent-based regimens.

    The key is built from:
    - `case.meta["dose_events"]`
    - effective `case.meta["dose_input_options"]`

    Notes
    -----
    This function assumes that any hierarchical regimen inheritance has already
    been resolved by preprocessing, so `case.meta["dose_events"]` contains the
    final regimen for the case.
    """
    meta = dict(case.meta or {})
    events = list(meta.get("dose_events", []) or [])
    opts = input_options_from_meta(meta.get("dose_input_options", None))
    return _dose_signature(events, opts)


def build_sim_spec_from_regimen(key: Hashable, base_spec: Any) -> Any:
    """
    Build a SimSpec-like object for a regimen group.

    Behavior
    --------
    - Compile the regimen into a piecewise-constant input contribution.
    - If `base_spec.u` is callable, combine it additively with the regimen input.
    - If `base_spec.u` is None or "auto", the regimen contribution becomes the
      full input.
    - Attach `u_change_times` and use `zoh_policy="exact_pwconst"`.

    Notes
    -----
    - This public builder targets simple generic use.
    - For engine-specific grouped execution preserving legacy linear/split
      semantics, use `grouping_by_regimen_for_runner()`.
    """
    events, opts = _events_and_opts_from_regimen_key(key)

    t_unit_model, u_unit_model, A_unit_model = _resolve_target_units_from_manager_or_spec(None, base_spec)
    t_vec = _time_grid_to_float_list(getattr(base_spec, "t"), t_unit=t_unit_model)
    t0 = float(t_vec[0])

    u_base = getattr(base_spec, "u", None)
    m_guess_events = max(1, max((int(e.cmt) for e in events), default=1))
    m_guess = m_guess_events

    if callable(u_base) and u_base not in ("auto",):
        try:
            probe = np.asarray(u_base(t0), dtype=float).reshape(-1)
            if probe.size > 0:
                m_guess = int(probe.size)
        except Exception:
            pass

    A0_base = getattr(base_spec, "A0")
    n_state = int(np.asarray(getattr(A0_base, "magnitude", A0_base), dtype=float).reshape(-1).size)
    ci = _compile_from_events(
        events,
        options=opts,
        m=m_guess,
        n_state=n_state,
        t_unit=t_unit_model,
        u_unit=u_unit_model,
        canonical_A_unit=A_unit_model,
    )

    if ci.u_callable is not None:
        if callable(u_base) and u_base not in ("auto",):
            def _u_total(tt: float, u0=u_base, ue=ci.u_callable):
                return np.asarray(u0(tt), dtype=float).reshape(-1) + np.asarray(ue(tt), dtype=float).reshape(-1)
            u_total = _u_total
        else:
            u_total = ci.u_callable
    else:
        if callable(u_base) and u_base not in ("auto",):
            u_total = u_base
        elif u_base in (None, "auto"):
            u_total = 0.0
        else:
            u_total = u_base

    jumps = list(getattr(base_spec, "state_jumps", None) or [])
    if ci.state_jumps:
        jumps.extend(list(ci.state_jumps))

    kw: dict[str, Any] = {
        "u": u_total,
        "state_jumps": jumps,
    }

    # Only attach ZOH-related fields when the spec supports them.
    spec_fields = set()
    try:
        from dataclasses import fields as dc_fields, is_dataclass
        if is_dataclass(base_spec):
            spec_fields = {f.name for f in dc_fields(base_spec)}
    except Exception:
        pass

    supports_u_change_times = "u_change_times" in spec_fields or hasattr(base_spec, "u_change_times")
    supports_zoh_policy = "zoh_policy" in spec_fields or hasattr(base_spec, "zoh_policy")

    if ci.pw_times is not None and supports_u_change_times:
        kw["u_change_times"] = [float(x) for x in ci.pw_times]

    if ci.pw_times is not None and supports_zoh_policy:
        kw["zoh_policy"] = "exact_pwconst"

    return _replace_sim_spec(base_spec, **kw)


def grouping_by_regimen() -> GroupingPolicy:
    """
    Return the public regimen-based grouping policy.
    """
    return GroupingPolicy(
        name="regimen",
        group_key=group_key_from_regimen,
        group_spec_builder=build_sim_spec_from_regimen,
        requires_preprocessed_regimen=True,
    )


# ---------------------------------------------------------------------
# Runner-aware regimen grouping
# ---------------------------------------------------------------------

def make_regimen_group_spec_builder(
    *,
    engine_kind: str,
    mgr: Any,
    cases: Sequence[Case],
    sim_spec: Any,
) -> GroupSpecBuilder:
    """
    Return an engine-aware builder preserving grouped auto-regimen semantics.

    This is the builder used by runners for the automatic dose_events grouping
    path. It reproduces the previous engine-specific behavior while moving the
    logic out of `runners.py`.
    """
    if engine_kind not in ("lin", "split", "nl"):
        raise ValueError(f"Unsupported engine kind for regimen grouping: {engine_kind!r}")

    reps: dict[Hashable, Case] = {}
    for c in cases:
        reps.setdefault(group_key_from_regimen(c), c)

    if engine_kind == "nl":
        _A0_base = getattr(sim_spec, "A0")
        n_state_base = int(np.asarray(getattr(_A0_base, "magnitude", _A0_base), dtype=float).reshape(-1).size)
        m_base = _infer_nl_input_dim(mgr)
        B_base = None
    else:
        n_state_base, m_base, B_base = _infer_lin_split_dims(mgr=mgr, cases=cases)

    def _builder(key: Hashable, base_spec: Any) -> Any:
        rep = reps[key]
        events = list((rep.meta or {}).get("dose_events", []) or [])
        opts = input_options_from_meta((rep.meta or {}).get("dose_input_options", None))

        # Base input u(t), treated as dimension m_base.
        u_base = getattr(base_spec, "u", None)
        if u_base in (None, "auto"):
            u_base = 0.0

        t_unit_model, u_unit_model, A_unit_model = _resolve_target_units_from_manager_or_spec(mgr, base_spec)
        t_vec = _time_grid_to_float_list(getattr(base_spec, "t"), t_unit=t_unit_model)
        grid = list(t_vec) if t_vec else [0.0]

        ci_base = (
            _compile_from_function(
                lambda tt: u_base(tt),
                grid=grid,
                m=m_base,
                t_unit=t_unit_model,
                u_unit=u_unit_model,
                canonical_A_unit=A_unit_model,
            )
            if callable(u_base)
            else _compile_from_function(
                lambda tt, u0=u_base: u0,
                grid=grid,
                m=m_base,
                t_unit=t_unit_model,
                u_unit=u_unit_model,
                canonical_A_unit=A_unit_model,
            )
        )

        if engine_kind == "nl":
            # NL: compile events in the same input-space as the base input.
            ci = _compile_inputs(
                u=(lambda tt: u_base(tt)) if callable(u_base) else (lambda tt, u0=u_base: u0),
                grid=grid,
                events=events,
                options=opts,
                m=m_base,
                n_state=n_state_base,
                t_unit=t_unit_model,
                u_unit=u_unit_model,
                canonical_A_unit=A_unit_model,
            )

            if ci.pw_times is not None and ci.pw_values is not None:
                u_total = _make_pwconst_u(ci.pw_times, ci.pw_values)
            else:
                u_total = ci.u_callable or u_base

            jumps = list(getattr(base_spec, "state_jumps", None) or [])
            if ci.state_jumps:
                jumps.extend(list(ci.state_jumps))

            kw: dict[str, Any] = {
                "u": u_total,
                "state_jumps": jumps,
            }
            if ci.pw_times is not None:
                kw["u_change_times"] = [float(x) for x in ci.pw_times]

            return _replace_sim_spec(base_spec, **kw)

        # LIN / SPLIT:
        # Event inputs become additional channels appended to the base channels.
        dose = [normalize_dose_event(e) for e in events if isinstance(e, DoseEvent)]
        dose = realize_addl(dose, keep_compact=False)

        cmts: list[int] = []
        for e in dose:
            is_infusion = (e.rate is not None and float(e.rate) > 0) or (e.tinf is not None and float(e.tinf) > 0)
            if is_infusion:
                cmts.append(int(e.cmt))
            elif opts.bolus_mode == "short_infusion":
                cmts.append(int(e.cmt))

        uniq_cmts = sorted(set(cmts))
        m_events = int(len(uniq_cmts))

        ci_ev = None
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
            t_unit=t_unit_model,
            u_unit=u_unit_model,
            canonical_A_unit=A_unit_model,
        )

        # Merge as concatenation of channels: [u_base ; u_events]
        tset: set[float] = set()
        if ci_base.pw_times is not None:
            tset.update(float(x) for x in ci_base.pw_times)
        if ci_ev is not None and ci_ev.pw_times is not None:
            tset.update(float(x) for x in ci_ev.pw_times)
        pw_times = np.array(sorted(tset), dtype=float) if tset else None

        if pw_times is not None:
            if ci_base.pw_times is not None and ci_base.pw_values is not None:
                base_vals = np.vstack([
                    _u_pw_left(tk, times=ci_base.pw_times, values=ci_base.pw_values)
                    for tk in pw_times
                ])
            else:
                base_vals = np.zeros((pw_times.size, m_base), dtype=float)

            if ci_ev is not None and ci_ev.pw_times is not None and ci_ev.pw_values is not None:
                ev_vals = np.vstack([
                    _u_pw_left(tk, times=ci_ev.pw_times, values=ci_ev.pw_values)
                    for tk in pw_times
                ])
            else:
                ev_vals = np.zeros((pw_times.size, m_events), dtype=float)

            pw_values = np.hstack([base_vals, ev_vals])
            u_total = _make_pwconst_u(pw_times, pw_values)
            u_change_times = list(map(float, pw_times))
        else:
            u_total = u_base
            u_change_times = None

        jumps = list(getattr(base_spec, "state_jumps", None) or [])
        if ci_ev is not None and ci_ev.state_jumps:
            jumps.extend(list(ci_ev.state_jumps))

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

        return _replace_sim_spec(
            base_spec,
            u=u_total,
            zoh_policy=(
                "exact_pwconst"
                if getattr(base_spec, "method", "odeint") == "zoh"
                else getattr(base_spec, "zoh_policy", "uniform")
            ),
            u_change_times=u_change_times,
            state_jumps=jumps,
            B_override=B_aug,
        )

    return _builder



# ---------------------------------------------------------------------
# Runner-aware compiled-input grouping
# ---------------------------------------------------------------------

def _normalize_signature_array(arr: Any) -> np.ndarray:
    out = np.asarray(arr, dtype=float)
    if out.ndim == 0:
        out = out.reshape(1)
    out = out.copy()
    out[out == 0.0] = 0.0
    return out


def _canonicalize_pwconst(
    pw_times: np.ndarray | None,
    pw_values: np.ndarray | None,
) -> tuple[np.ndarray | None, np.ndarray | None]:
    if pw_times is None or pw_values is None:
        return None, None

    times = _normalize_signature_array(pw_times).reshape(-1)
    values = _normalize_signature_array(pw_values)
    if values.ndim == 1:
        values = values.reshape(-1, 1)
    if values.shape[0] != times.size:
        raise ValueError('pw_times and pw_values have incompatible shapes for signature canonicalization.')
    if times.size == 0:
        return times, values

    keep = [0]
    for i in range(1, times.size):
        if not np.array_equal(values[i], values[keep[-1]]):
            keep.append(i)

    keep_idx = np.asarray(keep, dtype=int)
    return times[keep_idx], values[keep_idx]


def _canonicalize_state_jumps(
    jumps: Sequence[tuple[float, np.ndarray]] | None,
) -> tuple[tuple[float, np.ndarray], ...]:
    if not jumps:
        return ()

    ordered = sorted(
        (float(t), _normalize_signature_array(v).reshape(-1))
        for t, v in jumps
    )

    merged: list[tuple[float, np.ndarray]] = []
    for t, vec in ordered:
        if merged and t == merged[-1][0]:
            merged[-1] = (t, merged[-1][1] + vec)
        else:
            merged.append((t, vec.copy()))

    return tuple(merged)


def _update_hasher_with_array(h: Any, label: str, arr: np.ndarray | None) -> None:
    h.update(label.encode('utf-8'))
    if arr is None:
        h.update(b'NONE')
        return
    arr_f = _normalize_signature_array(arr)
    h.update(str(arr_f.shape).encode('utf-8'))
    h.update(arr_f.tobytes(order='C'))


def _signature_from_runner_artifacts(*, engine_kind: str, artifact: Mapping[str, Any]) -> Hashable:
    h = hashlib.sha256()
    h.update(f'runner-compiled-inputs:{engine_kind}:v1'.encode('utf-8'))

    if engine_kind == 'nl':
        ci_ev = artifact['ci_events']
        pw_times, pw_values = _canonicalize_pwconst(ci_ev.pw_times, ci_ev.pw_values)
        jumps = _canonicalize_state_jumps(ci_ev.state_jumps)
        _update_hasher_with_array(h, 'pw_times', pw_times)
        _update_hasher_with_array(h, 'pw_values', pw_values)
        h.update(f'jumps:{len(jumps)}'.encode('utf-8'))
        for t, vec in jumps:
            h.update(np.asarray([float(t)], dtype=float).tobytes())
            _update_hasher_with_array(h, 'jump_vec', vec)
        return ('compiled_inputs', engine_kind, h.hexdigest())

    ci_ev = artifact['ci_events']
    B_ev = artifact['B_events']
    pw_times, pw_values = _canonicalize_pwconst(ci_ev.pw_times, ci_ev.pw_values)
    jumps = _canonicalize_state_jumps(ci_ev.state_jumps)
    _update_hasher_with_array(h, 'pw_times', pw_times)
    _update_hasher_with_array(h, 'pw_values', pw_values)
    _update_hasher_with_array(h, 'B_events', B_ev)
    h.update(f'jumps:{len(jumps)}'.encode('utf-8'))
    for t, vec in jumps:
        h.update(np.asarray([float(t)], dtype=float).tobytes())
        _update_hasher_with_array(h, 'jump_vec', vec)
    return ('compiled_inputs', engine_kind, h.hexdigest())


def _make_runner_event_artifact_builder(
    *,
    engine_kind: str,
    mgr: Any,
    cases: Sequence[Case],
    sim_spec: Any,
) -> Callable[[Case], Mapping[str, Any]]:
    if engine_kind not in ('lin', 'split', 'nl'):
        raise ValueError(f'Unsupported engine kind for regimen grouping: {engine_kind!r}')

    t_unit_model, u_unit_model, A_unit_model = _resolve_target_units_from_manager_or_spec(mgr, sim_spec)
    grid = _time_grid_to_float_list(getattr(sim_spec, 't'), t_unit=t_unit_model)
    if not grid:
        grid = [0.0]

    u_base = getattr(sim_spec, 'u', None)
    if u_base in (None, 'auto'):
        u_base = 0.0

    if engine_kind == 'nl':
        A0_base = getattr(sim_spec, 'A0')
        n_state_base = int(np.asarray(getattr(A0_base, 'magnitude', A0_base), dtype=float).reshape(-1).size)
        m_base = _infer_nl_input_dim(mgr)

        if callable(u_base):
            ci_base = _compile_from_function(
                lambda tt: u_base(tt),
                grid=grid,
                m=m_base,
                t_unit=t_unit_model,
                u_unit=u_unit_model,
                canonical_A_unit=A_unit_model,
            )
        else:
            ci_base = _compile_from_function(
                lambda tt, u0=u_base: u0,
                grid=grid,
                m=m_base,
                t_unit=t_unit_model,
                u_unit=u_unit_model,
                canonical_A_unit=A_unit_model,
            )

        cache: dict[int, Mapping[str, Any]] = {}

        def _for_case(case: Case) -> Mapping[str, Any]:
            cid = id(case)
            if cid in cache:
                return cache[cid]

            meta = dict(case.meta or {})
            events = list(meta.get('dose_events', []) or [])
            opts = input_options_from_meta(meta.get('dose_input_options', None))
            ci_ev = _compile_from_events(
                events,
                options=opts,
                m=m_base,
                n_state=n_state_base,
                t_unit=t_unit_model,
                u_unit=u_unit_model,
                canonical_A_unit=A_unit_model,
            )
            ci_total = _merge_inputs(ci_base, ci_ev)
            artifact: Mapping[str, Any] = {
                'ci_base': ci_base,
                'ci_events': ci_ev,
                'ci_total': ci_total,
            }
            cache[cid] = artifact
            return artifact

        return _for_case

    n_state_base, m_base, B_base = _infer_lin_split_dims(mgr=mgr, cases=cases)
    if callable(u_base):
        ci_base = _compile_from_function(
            lambda tt: u_base(tt),
            grid=grid,
            m=m_base,
            t_unit=t_unit_model,
            u_unit=u_unit_model,
            canonical_A_unit=A_unit_model,
        )
    else:
        ci_base = _compile_from_function(
            lambda tt, u0=u_base: u0,
            grid=grid,
            m=m_base,
            t_unit=t_unit_model,
            u_unit=u_unit_model,
            canonical_A_unit=A_unit_model,
        )

    cache: dict[int, Mapping[str, Any]] = {}

    def _for_case(case: Case) -> Mapping[str, Any]:
        cid = id(case)
        if cid in cache:
            return cache[cid]

        meta = dict(case.meta or {})
        events = list(meta.get('dose_events', []) or [])
        opts = input_options_from_meta(meta.get('dose_input_options', None))

        dose = [normalize_dose_event(e) for e in events if isinstance(e, DoseEvent)]
        dose = realize_addl(dose, keep_compact=False)

        cmts: list[int] = []
        for e in dose:
            is_infusion = (e.rate is not None and float(e.rate) > 0) or (e.tinf is not None and float(e.tinf) > 0)
            if is_infusion:
                cmts.append(int(e.cmt))
            elif opts.bolus_mode == 'short_infusion':
                cmts.append(int(e.cmt))

        uniq_cmts = sorted(set(cmts))
        m_events = int(len(uniq_cmts))

        if m_events > 0:
            cmt_to_idx = {c: i for i, c in enumerate(uniq_cmts)}
            def _cmt_to_input(cmt: int) -> int:
                return int(cmt_to_idx[int(cmt)])
        else:
            def _cmt_to_input(cmt: int) -> int:
                raise ValueError(f'No input channels available for DoseEvent.cmt={cmt}')

        ci_ev = _compile_from_events(
            events,
            options=opts,
            m=m_events,
            n_state=n_state_base,
            cmt_to_input=_cmt_to_input,
            t_unit=t_unit_model,
            u_unit=u_unit_model,
            canonical_A_unit=A_unit_model,
        )

        if m_events > 0:
            B_ev = np.zeros((n_state_base, m_events), dtype=float)
            for j, cmt in enumerate(uniq_cmts):
                idx = int(cmt) - 1
                if not (0 <= idx < n_state_base):
                    raise ValueError(f'DoseEvent.cmt={cmt} out of range for n_state={n_state_base}')
                B_ev[idx, j] = 1.0
        else:
            B_ev = np.zeros((n_state_base, 0), dtype=float)

        artifact = {
            'ci_base': ci_base,
            'ci_events': ci_ev,
            'B_base': B_base,
            'B_events': B_ev,
            'm_base': m_base,
            'm_events': m_events,
        }
        cache[cid] = artifact
        return artifact

    return _for_case


def _build_runner_group_spec_from_artifact(
    *,
    engine_kind: str,
    artifact: Mapping[str, Any],
    base_spec: Any,
) -> Any:
    if engine_kind == 'nl':
        ci_total = artifact['ci_total']
        if ci_total.pw_times is not None and ci_total.pw_values is not None:
            u_total = _make_pwconst_u(ci_total.pw_times, ci_total.pw_values)
        else:
            u_total = ci_total.u_callable or getattr(base_spec, 'u', 0.0)

        jumps = list(getattr(base_spec, 'state_jumps', None) or [])
        if ci_total.state_jumps:
            jumps.extend(list(ci_total.state_jumps))

        kw: dict[str, Any] = {
            'u': u_total,
            'state_jumps': jumps,
        }
        if ci_total.pw_times is not None:
            kw['u_change_times'] = [float(x) for x in ci_total.pw_times]
        return _replace_sim_spec(base_spec, **kw)

    ci_base = artifact['ci_base']
    ci_ev = artifact['ci_events']
    B_base = artifact['B_base']
    B_ev = artifact['B_events']
    m_base = int(artifact['m_base'])
    m_events = int(artifact['m_events'])

    tset: set[float] = set()
    if ci_base.pw_times is not None:
        tset.update(float(x) for x in ci_base.pw_times)
    if ci_ev.pw_times is not None:
        tset.update(float(x) for x in ci_ev.pw_times)
    pw_times = np.array(sorted(tset), dtype=float) if tset else None

    if pw_times is not None:
        if ci_base.pw_times is not None and ci_base.pw_values is not None:
            base_vals = np.vstack([
                _u_pw_left(tk, times=ci_base.pw_times, values=ci_base.pw_values)
                for tk in pw_times
            ])
        else:
            base_vals = np.zeros((pw_times.size, m_base), dtype=float)

        ev_vals = np.zeros((pw_times.size, m_events), dtype=float)
        if ci_ev.pw_times is not None and ci_ev.pw_values is not None:
            # Dose inputs are zero outside the compiled event window.
            event_times = ci_ev.pw_times
            active = (pw_times >= event_times[0]) & (pw_times < event_times[-1])
            rows = np.searchsorted(event_times, pw_times[active], side="right") - 1
            ev_vals[active] = ci_ev.pw_values[rows]

        pw_values = np.hstack([base_vals, ev_vals])
        first_knot = float(pw_times[0])
        before_first = np.concatenate((base_vals[0], np.zeros(m_events, dtype=float)))

        def u_total(t: float) -> np.ndarray:
            # The first merged knot can already contain an active dose.
            if float(t) < first_knot:
                return before_first
            return _u_pw_left(t, times=pw_times, values=pw_values)

        u_change_times = list(map(float, pw_times))
    else:
        u_total = getattr(base_spec, 'u', 0.0)
        u_change_times = None

    jumps = list(getattr(base_spec, 'state_jumps', None) or [])
    if ci_ev.state_jumps:
        jumps.extend(list(ci_ev.state_jumps))

    B_aug = np.hstack([B_base, B_ev]) if m_events > 0 else B_base

    return _replace_sim_spec(
        base_spec,
        u=u_total,
        zoh_policy=(
            'exact_pwconst'
            if getattr(base_spec, 'method', 'odeint') == 'zoh'
            else getattr(base_spec, 'zoh_policy', 'uniform')
        ),
        u_change_times=u_change_times,
        state_jumps=jumps,
        B_override=B_aug,
    )

def grouping_by_regimen_for_runner(
    *,
    engine_kind: str,
    mgr: Any,
    cases: Sequence[Case],
    sim_spec: Any,
) -> GroupingPolicy:
    """
    Return the runner-aware regimen grouping policy.

    For runner auto-grouping we group by the compiled regimen contribution seen
    by the execution backend, not by the raw dose-event description. This keeps
    grouping aligned with the effective executable input while preserving the
    existing builder semantics of the runner path.
    """
    artifact_for_case = _make_runner_event_artifact_builder(
        engine_kind=engine_kind,
        mgr=mgr,
        cases=cases,
        sim_spec=sim_spec,
    )

    key_cache: dict[int, Hashable] = {}

    def _group_key(case: Case) -> Hashable:
        cid = id(case)
        if cid in key_cache:
            return key_cache[cid]
        key = _signature_from_runner_artifacts(
            engine_kind=engine_kind,
            artifact=artifact_for_case(case),
        )
        key_cache[cid] = key
        return key

    reps: dict[Hashable, Case] = {}
    for c in cases:
        reps.setdefault(_group_key(c), c)

    def _builder(key: Hashable, base_spec: Any) -> Any:
        rep = reps[key]
        return _build_runner_group_spec_from_artifact(
            engine_kind=engine_kind,
            artifact=artifact_for_case(rep),
            base_spec=base_spec,
        )

    return GroupingPolicy(
        name='regimen',
        group_key=_group_key,
        group_spec_builder=_builder,
        requires_preprocessed_regimen=True,
    )


def no_grouping() -> None:
    """
    Explicit sentinel for 'do not group'.
    """
    return None


__all__ = [
    "GroupKeyFn",
    "GroupSpecBuilder",
    "GroupingPolicy",
    "build_sim_spec_from_regimen",
    "group_key_from_regimen",
    "grouping_by_regimen",
    "grouping_by_regimen_for_runner",
    "make_regimen_group_spec_builder",
    "no_grouping",
]
# pkmetrics/scenarios/dose_events.py
"""
pkmetrics.scenarios.dose_events
==============================

Lightweight dosing/event specification inspired by mrgsolve's `ev()` and
event datasets, designed to feed:

- Exporters (NONMEM, PKNCA)
- Simulation plans (case.meta["dose_events"])
- Richer PKMetrics-only regimen descriptions (u(t) functions tagged & documented)

Key concepts
------------
DoseEvent
    A classic dosing event (bolus or finite-duration infusion) with optional
    ii/addl/ss repetition fields.

UFunctionEvent
    A PKMetrics-only "input function activation" marker that stores a callable
    u(t) plus tagging/metadata. It is *not* directly exportable to NONMEM/PKNCA
    as a compact record. If needed for export, approximate it via segmentation
    (see `from_u_function_segmented`).

Contract (recommended storage)
------------------------------
case.meta["dose_events"] = list[DoseLikeEvent]
where DoseLikeEvent is DoseEvent or UFunctionEvent.

Hierarchy-friendly composition
------------------------------
You may attach base regimens at cohort level, then apply therapy-level edits and
subject-level scaling. Helpers are provided to keep this explicit and testable.

No external deps beyond stdlib.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Callable, Iterable, Literal, Sequence, Union
import math


Number = float
DoseLikeEvent = Union["DoseEvent", "UFunctionEvent"]


# -----------------------
# Core event definitions
# -----------------------

@dataclass(frozen=True, slots=True)
class DoseEvent:
    """
    A dosing event (bolus or finite-duration infusion).

    Fields follow common NONMEM/mrgsolve conventions:
    - time: event time
    - evid: 1 dosing (default)
    - cmt:  1-indexed compartment
    - amt:  amount administered (required for bolus; inferred for infusion)
    - rate: infusion rate (>0); None/0 => bolus
    - tinf: infusion duration (>0 if rate>0)
    - ii/addl/ss: compact repetition controls (optional)
    - bolus_dt: optional bolus duration when approximating as short infusion
    - tag: optional identifier to target edits/scaling
    - meta: free-form metadata (route, formulation, notes...)

    Notes
    -----
    For exportability, infusion events require tinf>0 when rate>0.
    """

    time: Number
    cmt: int = 1
    amt: Number | None = None
    evid: int = 1
    rate: Number | None = None
    tinf: Number | None = None
    bolus_dt: Number | None = None
    ii: Number | None = None
    addl: int | None = None
    ss: int | bool | None = None
    tag: str | None = None
    id: int | str | None = None
    time_unit: str | None = None
    amt_unit: str | None = None
    rate_unit: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class UFunctionEvent:
    """
    PKMetrics-only event: "activate input function u(t)".

    This captures richer regimen descriptions than classic event tables.
    It is NOT directly exportable to NONMEM/PKNCA as a single row. Use
    `from_u_function_segmented` when you need an export-compatible approximation.

    Parameters
    ----------
    time:
        Activation time.
    u:
        Callable u(t) returning a scalar or a vector.
        Semantics: mass/time (or whatever the model expects).
    tag:
        Identifier to connect this functional form to external documentation.
        Recommended patterns:
          - "LIB:<name>:<version>:<id>"  (library/registry reference)
          - "DOI:<doi>"                  (paper-defined regimen)
          - "FILE:<path>#<anchor>"       (internal doc / notebook anchor)
          - "JIRA:<ticket>"              (engineering traceability)
    cmt_map:
        If u(t) is scalar -> single cmt
        If u(t) is vector -> one cmt per component (same length).
    scale:
        Optional scalar or vector scaling applied to u(t).
    mode:
        "full" -> keep callable (no segmentation)
        "pwconst_infusion" -> (not used here) segmentation via helper.
    """

    time: Number
    u: Callable[[float], Any]
    tag: str
    cmt_map: int | Sequence[int] = 1
    scale: float | Sequence[float] = 1.0
    mode: Literal["full"] = "full"
    id: int | str | None = None
    meta: dict[str, Any] = field(default_factory=dict)


# -----------------------
# Normalization / checks
# -----------------------

def _isfinite(x: Any) -> bool:
    try:
        return math.isfinite(float(x))
    except Exception:
        return False

def _copy_meta_dict(meta: dict[str, Any]) -> dict[str, Any]:
    # shallow copy: suficiente para evitar aliasing del dict raíz
    return dict(meta) if meta else {}

def normalize_dose_event(e: DoseEvent, *, tol_amt: float = 1e-12) -> DoseEvent:
    """Validate and infer missing (amt, rate, tinf) fields for DoseEvent."""
    if not _isfinite(e.time):
        raise ValueError(f"time must be finite; got {e.time!r}")
    if e.cmt < 1:
        raise ValueError(f"cmt must be >=1 (1-indexed); got {e.cmt}")
    if e.evid is None:
        raise ValueError("evid cannot be None")
    if e.rate is not None and not _isfinite(e.rate):
        raise ValueError(f"rate must be finite; got {e.rate!r}")
    if e.amt is not None and not _isfinite(e.amt):
        raise ValueError(f"amt must be finite; got {e.amt!r}")
    if e.tinf is not None:
        if not _isfinite(e.tinf) or float(e.tinf) < 0:
            raise ValueError(f"tinf must be finite and >=0; got {e.tinf!r}")

    if getattr(e, "bolus_dt", None) is not None:
        if not _isfinite(e.bolus_dt) or float(e.bolus_dt) <= 0:
            raise ValueError(f"bolus_dt must be finite and >0; got {e.bolus_dt!r}")

    rate = None if e.rate is None else float(e.rate)
    tinf = None if e.tinf is None else float(e.tinf)
    amt = None if e.amt is None else float(e.amt)
    bolus_dt = None if getattr(e, 'bolus_dt', None) is None else float(e.bolus_dt)

    # Bolus
    if rate is None or rate == 0.0:
        if tinf not in (None, 0.0):
            raise ValueError("bolus event cannot have tinf>0 (set rate or remove tinf).")
        if amt is None:
            raise ValueError("bolus event requires amt.")
        return replace(e, rate=None, tinf=None, amt=amt, bolus_dt=bolus_dt, meta=_copy_meta_dict(e.meta))

    # Infusion
    if tinf is None or tinf == 0.0:
        raise ValueError("infusion with rate>0 requires tinf>0 (or provide a segmentation grid).")
    if amt is None:
        amt = rate * tinf
    else:
        if abs(amt - rate * tinf) > tol_amt * max(1.0, abs(amt), abs(rate * tinf)):
            raise ValueError("inconsistent amt vs rate*tinf in infusion event.")
    return replace(e, rate=rate, tinf=tinf, amt=amt, bolus_dt=None, meta=_copy_meta_dict(e.meta))


def normalize_event(e: DoseLikeEvent) -> DoseLikeEvent:
    if isinstance(e, DoseEvent):
        return normalize_dose_event(e)
    if isinstance(e, UFunctionEvent):
        if not _isfinite(e.time):
            raise ValueError(f"time must be finite; got {e.time!r}")
        if not e.tag:
            raise ValueError("UFunctionEvent.tag must be non-empty")
        return e
    raise TypeError(f"Unknown event type: {type(e)!r}")


# -----------------------
# mrgsolve-like builders
# -----------------------

def ev(
    *,
    time: Number = 0.0,
    amt: Number | None = None,
    cmt: int = 1,
    evid: int = 1,
    rate: Number | None = None,
    tinf: Number | None = None,
    bolus_dt: Number | None = None,
    ii: Number | None = None,
    addl: int | None = None,
    ss: int | bool | None = None,
    tag: str | None = None,
    id: int | str | None = None,
    time_unit: str | None = None,
    amt_unit: str | None = None,
    rate_unit: str | None = None,
    meta: dict[str, Any] | None = None,
) -> DoseEvent:
    """Create and normalize a DoseEvent."""
    e = DoseEvent(
        time=float(time),
        amt=amt,
        cmt=int(cmt),
        evid=int(evid),
        rate=rate,
        tinf=tinf,
        bolus_dt=bolus_dt,
        ii=ii,
        addl=addl,
        ss=ss,
        tag=tag,
        id=id,
        time_unit=time_unit,
        amt_unit=amt_unit,
        rate_unit=rate_unit,
        meta={} if meta is None else dict(meta),
    )
    return normalize_dose_event(e)


def bolus(
    time: Number,
    amt: Number,
    *,
    cmt: int = 1,
    tag: str | None = None,
    bolus_dt: Number | None = None,
    **kw: Any,
) -> DoseEvent:
    return ev(time=time, amt=amt, cmt=cmt, rate=None, tinf=None, bolus_dt=bolus_dt, tag=tag, **kw)


def infusion(
    time: Number,
    *,
    amt: Number | None = None,
    rate: Number | None = None,
    tinf: Number | None = None,
    bolus_dt: Number | None = None,
    cmt: int = 1,
    tag: str | None = None,
    **kw: Any,
) -> DoseEvent:
    return ev(time=time, amt=amt, rate=rate, tinf=tinf, bolus_dt=bolus_dt, cmt=cmt, tag=tag, **kw)


def ufun_event(
    *,
    time: Number,
    u: Callable[[float], Any],
    tag: str,
    cmt_map: int | Sequence[int] = 1,
    scale: float | Sequence[float] = 1.0,
    id: int | str | None = None,
    meta: dict[str, Any] | None = None,
) -> UFunctionEvent:
    """Create a UFunctionEvent (keeps u(t) intact; PKMetrics-only)."""
    return UFunctionEvent(
        time=float(time),
        u=u,
        tag=str(tag),
        cmt_map=cmt_map,
        scale=scale,
        id=id,
        meta={} if meta is None else dict(meta),
    )


@dataclass(frozen=True, slots=True)
class DoseEventUnits:
    """
    Unit context for unit-aware event builders.

    Parameters
    ----------
    time_unit:
        Internal time unit expected by DoseEvent.time / ii / tinf.
    amt_unit:
        Internal amount unit expected by DoseEvent.amt.
    rate_unit:
        Internal rate unit expected by DoseEvent.rate.

    Notes
    -----
    These helpers are intentionally a thin facade:
    they convert quantities to floats in the requested internal units and then
    delegate to the existing numeric builders `ev`, `bolus`, `infusion`.
    """
    time_unit: Any
    amt_unit: Any
    rate_unit: Any


def _is_quantity(x: Any) -> bool:
    return hasattr(x, "to") and hasattr(x, "magnitude")

def _to_float_in_unit(x: Any, unit: Any, *, name: str) -> float:
    if _is_quantity(x):
        return float(x.to(unit).magnitude)
    try:
        return float(x)
    except Exception as exc:
        raise TypeError(f"{name} must be a real number or a Quantity; got {type(x)!r}") from exc

def ev_q(
    *,
    units: DoseEventUnits | None = None,
    time: Any = 0.0,
    amt: Any | None = None,
    cmt: int = 1,
    evid: int = 1,
    rate: Any | None = None,
    tinf: Any | None = None,
    bolus_dt: Any | None = None,
    ii: Any | None = None,
    addl: int | None = None,
    ss: int | bool | None = None,
    tag: str | None = None,
    id: int | str | None = None,
    time_unit: str | None = None,
    amt_unit: str | None = None,
    rate_unit: str | None = None,
    meta: dict[str, Any] | None = None,
) -> DoseEvent:
    """
    Unit-aware DoseEvent builder.

    All quantity-like fields are converted to floats in `units`.
    Scalar numeric inputs are interpreted as already being in the target units.
    
    units:
    Target units for conversion of input quantities.
    If None, default internal units are used. In that case:
    - input quantities are converted to those internal units
    - resulting DoseEvent stores both magnitudes (float) and explicit unit strings
    """
    if units is None:
        return ev(
            time=time,
            amt=amt,
            cmt=cmt,
            evid=evid,
            rate=rate,
            tinf=tinf,
            bolus_dt=bolus_dt,
            ii=ii,
            addl=addl,
            ss=ss,
            tag=tag,
            id=id,
            time_unit=time_unit,
            amt_unit=amt_unit,
            rate_unit=rate_unit,
            meta=meta,
        )

    time_f = _to_float_in_unit(time, units.time_unit, name="time")
    amt_f = None if amt is None else _to_float_in_unit(amt, units.amt_unit, name="amt")
    rate_f = None if rate is None else _to_float_in_unit(rate, units.rate_unit, name="rate")
    tinf_f = None if tinf is None else _to_float_in_unit(tinf, units.time_unit, name="tinf")
    ii_f = None if ii is None else _to_float_in_unit(ii, units.time_unit, name="ii")
    bolus_dt_f = None if bolus_dt is None else _to_float_in_unit(bolus_dt, units.time_unit, name="bolus_dt")

    return ev(
        time=time_f,
        amt=amt_f,
        cmt=cmt,
        evid=evid,
        rate=rate_f,
        tinf=tinf_f,
        bolus_dt=bolus_dt_f,
        ii=ii_f,
        addl=addl,
        ss=ss,
        tag=tag,
        id=id,
        time_unit=str(units.time_unit),
        amt_unit=str(units.amt_unit),
        rate_unit=str(units.rate_unit),
        meta=meta,
    )


def bolus_q(
    time: Any,
    amt: Any,
    *,
    units: DoseEventUnits | None = None,
    cmt: int = 1,
    tag: str | None = None,
    bolus_dt: Any | None = None,
    **kw: Any,
) -> DoseEvent:
    """
    Unit-aware bolus builder.

    units:
    Target units for conversion of input quantities.

    If None, default internal units are used. In that case:
    - input quantities are converted to those internal units
    - resulting DoseEvent stores both magnitudes (float) and explicit unit strings
    """
    return ev_q(
        units=units,
        time=time,
        amt=amt,
        cmt=cmt,
        rate=None,
        tinf=None,
        bolus_dt=bolus_dt,
        tag=tag,
        **kw,
    )


def infusion_q(
    time: Any,
    *,
    units: DoseEventUnits | None = None,
    amt: Any | None = None,
    rate: Any | None = None,
    tinf: Any | None = None,
    bolus_dt: Any | None = None,
    cmt: int = 1,
    tag: str | None = None,
    **kw: Any,
) -> DoseEvent:
    """
    Unit-aware infusion builder.

    units:
    Target units for conversion of input quantities.

    If None, default internal units are used. In that case:
    - input quantities are converted to those internal units
    - resulting DoseEvent stores both magnitudes (float) and explicit unit strings
    """
    return ev_q(
        units=units,
        time=time,
        amt=amt,
        rate=rate,
        tinf=tinf,
        bolus_dt=bolus_dt,
        cmt=cmt,
        tag=tag,
        **kw,
    )

# -----------------------
# Repetition realization
# -----------------------

def realize_addl(events: Iterable[DoseEvent], *, keep_compact: bool = False) -> list[DoseEvent]:
    """
    Expand events with ii/addl into explicit events.

    If keep_compact=True, the original compact event is kept as-is (no expansion).
    """
    out: list[DoseEvent] = []
    for e0 in events:
        e = normalize_dose_event(e0)
        out.append(e)
        if keep_compact:
            continue
        if e.addl is not None and e.ii is not None and int(e.addl) > 0:
            for k in range(1, int(e.addl) + 1):
                out.append(replace(e, time=float(e.time) + k * float(e.ii), addl=0))
    out.sort(key=lambda x: (0.0, float(x.time), x.cmt))
    return out


# -----------------------
# u(t) segmentation helper
# -----------------------

@dataclass(frozen=True, slots=True)
class InputFunctionSpec:
    """Specification to approximate a general u(t) for export."""
    u: Callable[[float], Any]
    grid: Sequence[Number]
    cmt_map: int | Sequence[int] = 1
    scale: float | Sequence[float] = 1.0
    tag: str | None = None
    sample: Literal["midpoint", "left"] = "midpoint"


def from_u_function_segmented(
    spec: InputFunctionSpec,
    *,
    id: int | str | None = None,
    meta: dict[str, Any] | None = None,
    reject_negative: bool = True,
) -> list[DoseEvent]:
    """
    Approximate a general u(t) by piecewise-constant finite infusions on spec.grid.

    Each interval [t_k, t_{k+1}] becomes one (or several) infusion events with:
      - time = t_k
      - tinf = dt
      - rate = u(sample point)
      - amt inferred as rate*tinf

    If u(t) is vector-valued, each component maps to a cmt via cmt_map.
    """
    grid = [float(t) for t in spec.grid]
    if len(grid) < 2:
        raise ValueError("grid must have at least 2 points.")
    if any(not _isfinite(t) for t in grid):
        raise ValueError("grid contains non-finite times.")
    if any(grid[i + 1] <= grid[i] for i in range(len(grid) - 1)):
        raise ValueError("grid must be strictly increasing.")

    cmt_map = [spec.cmt_map] if isinstance(spec.cmt_map, int) else list(spec.cmt_map)
    scale = [spec.scale] if isinstance(spec.scale, (int, float)) else list(spec.scale)

    out: list[DoseEvent] = []
    for k in range(len(grid) - 1):
        t0 = grid[k]
        t1 = grid[k + 1]
        dt = t1 - t0
        if dt <= 0:
            continue
        ts = t0 if spec.sample == "left" else 0.5 * (t0 + t1)
        uk = spec.u(ts)

        # scalar vs vector
        if isinstance(uk, (int, float)):
            uvec = [float(uk)]
        else:
            uvec = list(uk)

        if len(cmt_map) == 1 and len(uvec) > 1:
            raise ValueError("u(t) returned vector but cmt_map is scalar; provide cmt_map per component.")
        if len(cmt_map) > 1 and len(uvec) != len(cmt_map):
            raise ValueError("len(uvec) != len(cmt_map).")
        if len(scale) not in (1, len(uvec)):
            raise ValueError("scale must be scalar or match u dimension.")

        for j, uj in enumerate(uvec):
            sc = float(scale[0] if len(scale) == 1 else scale[j])
            rate = sc * float(uj)
            if reject_negative and rate < 0:
                raise ValueError("negative rate in segmented u(t) (not a dosing administration).")
            if rate == 0:
                continue
            cmt = int(cmt_map[0] if len(cmt_map) == 1 else cmt_map[j])
            out.append(
                ev(
                    time=t0,
                    cmt=cmt,
                    rate=rate,
                    tinf=dt,
                    amt=None,
                    tag=spec.tag,
                    id=id,
                    meta=meta,
                )
            )
    return out


# -----------------------
# Hierarchy-friendly edits
# -----------------------

@dataclass(frozen=True, slots=True)
class EventSelector:
    """Select events to edit/scale/remove by simple predicates."""
    tag: str | None = None
    cmt: int | None = None
    evid: int | None = None

    def match(self, e: DoseEvent) -> bool:
        if self.tag is not None and e.tag != self.tag:
            return False
        if self.cmt is not None and e.cmt != self.cmt:
            return False
        if self.evid is not None and e.evid != self.evid:
            return False
        return True

def _copy_event_meta(e: DoseEvent) -> DoseEvent:
    # DoseEvent is frozen but meta dict is mutable; copy defensively.
    return e if not getattr(e, "meta", None) else replace(e, meta=dict(e.meta))

def scale_events(
    events: Iterable[DoseEvent],
    *,
    factor: float,
    selector: EventSelector | None = None,
) -> list[DoseEvent]:
    """Scale AMT (and RATE) of selected events by factor.

    Notes:
      - Normalizes each DoseEvent before scaling.
      - Re-normalizes after scaling to enforce internal consistency (amt, rate, tinf).
      - Copies meta defensively to avoid shared mutable dicts across derived events.
    """
    sel = selector or EventSelector()
    f = float(factor)
    out: list[DoseEvent] = []

    for e0 in events:
        e = normalize_dose_event(e0)
        e = _copy_event_meta(e)  # ✅ defensive copy even if factor==1

        if sel.match(e) and f != 1.0:
            amt = None if e.amt is None else float(e.amt) * f
            rate = None if e.rate is None else float(e.rate) * f
            e = normalize_dose_event(replace(e, amt=amt, rate=rate))  # re-normalize
            e = _copy_event_meta(e)  # ✅ ensure meta is still a fresh dict after replace/normalize

        out.append(e)

    return out


def shift_times(events: Iterable[DoseEvent], *, dt: float) -> list[DoseEvent]:
    """Shift event times by dt."""
    out = [replace(normalize_dose_event(e), time=float(e.time) + float(dt)) for e in events]
    out.sort(key=lambda x: float(x.time))
    return out


def combine_dose_events(
    *,
    cohort: Iterable[DoseLikeEvent] | None = None,
    therapy: Iterable[DoseLikeEvent] | None = None,
    subject_scale: float | None = None,
    therapy_scale: float | None = None,
    selector: EventSelector | None = None,
) -> list[DoseLikeEvent]:
    """
    Compose dose events across hierarchy:

    - cohort: base events
    - therapy: appended events (or replacements by user, by passing only therapy)
    - therapy_scale: optional scale applied to therapy DoseEvents
    - subject_scale: optional scale applied to *all* DoseEvents (subject covariate)
    - selector: optional selector for scaling (defaults to all)

    UFunctionEvent are kept as-is (scales are encoded in the UFunctionEvent.scale).
    """
    events: list[DoseLikeEvent] = []
    if cohort is not None:
        events.extend([normalize_event(e) for e in cohort])
    if therapy is not None:
        events.extend([normalize_event(e) for e in therapy])

    # scale DoseEvents only
    sel = selector or EventSelector()

    def _scale_if(ev: DoseLikeEvent, fac: float) -> DoseLikeEvent:
        if not isinstance(ev, DoseEvent):
            return ev
        e = normalize_dose_event(ev)
        if sel.match(e):
            amt = None if e.amt is None else float(e.amt) * fac
            rate = None if e.rate is None else float(e.rate) * fac
            return replace(e, amt=amt, rate=rate)
        return e

    # robust approach: just scale all if therapy_scale provided, and recommend selector/tag to target.
    if therapy_scale is not None:
        events = [_scale_if(e, float(therapy_scale)) for e in events]

    if subject_scale is not None:
        events = [_scale_if(e, float(subject_scale)) for e in events]

    # stable sort for DoseEvents; keep UFunctionEvent order relative by time
    def _key(e: DoseLikeEvent) -> tuple[float, int]:
        if isinstance(e, DoseEvent):
            return (float(e.time), 0)
        return (float(e.time), 1)

    events.sort(key=_key)
    return events

__all__ = [
    # core types
    "DoseEvent",
    "UFunctionEvent",
    "DoseLikeEvent",

    # builders
    "ev",
    "bolus",
    "infusion",
    "ufun_event",

    # unit-aware builders
    "DoseEventUnits",
    "ev_q",
    "bolus_q",
    "infusion_q",

    # realization
    "realize_addl",

    # u(t) segmentation
    "InputFunctionSpec",
    "from_u_function_segmented",

    # hierarchy utilities
    "EventSelector",
    "scale_events",
    "shift_times",
    "combine_dose_events",
]
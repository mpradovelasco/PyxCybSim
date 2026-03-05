# pkmetrics/scenarios/input_options.py
"""pkmetrics.scenarios.input_options

Small, engine-agnostic policy objects controlling how dosing events are compiled
into an executable input representation.

Motivation
----------
Users should not need to define both:
- a list of DoseEvent, and
- an explicit u(t) for simulation.

Instead, DoseEvent are treated as the primary source of truth, and the runner
(or a dedicated compiler) derives the internal u(t) representation. These
options control *how* that derivation happens.

Notes
-----
- `ss` (steady-state) is intentionally *not* implemented yet. The field is kept
  in DoseEvent for compatibility and traceability, but realizing true steady
  state requires additional logic (history construction / periodic solution).

"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Dict, Literal, Mapping, Any


BolusMode = Literal["state_jump", "short_infusion"]


@dataclass(frozen=True, slots=True)
class InputOptions:
    """Policy controlling conversion DoseEvent -> internal input representation.

    Parameters
    ----------
    bolus_mode:
        - "state_jump": represent bolus as an instantaneous state jump (exact).
          (Engines must support jumps; until then a fallback approximation may
          be used internally for execution.)
        - "short_infusion": approximate bolus as a finite infusion of duration
          `bolus_dt` with rate = amt/bolus_dt.
    default_bolus_dt:
        Default duration used when approximating bolus by short infusion and the
        event does not provide `bolus_dt`.
    bolus_dt_by_tag:
        Optional per-tag override for bolus_dt.
        Resolution order: event.bolus_dt -> bolus_dt_by_tag[tag] -> default_bolus_dt
    """

    bolus_mode: BolusMode = "state_jump"
    default_bolus_dt: float = 1e-6
    bolus_dt_by_tag: Dict[str, float] = field(default_factory=dict)

    def resolved_bolus_dt(self, *, tag: str | None, event_bolus_dt: float | None) -> float:
        if event_bolus_dt is not None:
            dt = float(event_bolus_dt)
        elif tag is not None and tag in self.bolus_dt_by_tag:
            dt = float(self.bolus_dt_by_tag[tag])
        else:
            dt = float(self.default_bolus_dt)
        if not (dt > 0.0):
            raise ValueError(f"bolus_dt must be >0; got {dt}")
        return dt


def input_options_from_meta(x: Any | None) -> InputOptions:
    """Parse InputOptions from Case.meta (dict or InputOptions or None)."""
    if x is None:
        return InputOptions()
    if isinstance(x, InputOptions):
        return x
    if isinstance(x, Mapping):
        d = dict(x)
        return InputOptions(
            bolus_mode=d.get("bolus_mode", "state_jump"),
            default_bolus_dt=float(d.get("default_bolus_dt", 1e-6)),
            bolus_dt_by_tag={str(k): float(v) for k, v in (d.get("bolus_dt_by_tag", {}) or {}).items()},
        )
    raise TypeError(f"Unsupported input options type: {type(x)!r}")


def merge_input_options(*opts: InputOptions) -> InputOptions:
    """Merge multiple InputOptions with rightmost precedence."""
    if not opts:
        return InputOptions()
    out = opts[0]
    for o in opts[1:]:
        # precedence: later overrides simple fields; dict merges (later wins)
        bolus_dt_by_tag = dict(out.bolus_dt_by_tag)
        bolus_dt_by_tag.update(o.bolus_dt_by_tag)
        out = InputOptions(
            bolus_mode=o.bolus_mode if o.bolus_mode is not None else out.bolus_mode,
            default_bolus_dt=float(o.default_bolus_dt) if o.default_bolus_dt is not None else out.default_bolus_dt,
            bolus_dt_by_tag=bolus_dt_by_tag,
        )
    return out

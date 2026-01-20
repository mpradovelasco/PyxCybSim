"""scenarios.protocols

Dose regimens and sampling specifications for PKMetrics experiments.

This module is model-agnostic. It defines:

- DoseEvent: a single administration event (bolus or infusion)
- DoseRegimen: a list of DoseEvent objects
- SamplingSpec: sampling times and desired observables

All times are expressed in hours (float) at the interface of scenarios.
Users may still pass pint quantities; helpers normalize to floats.

The objective is to decouple:
  (i) *what* is administered and *when* (regimen)
 from
  (ii) *how* a particular engine implements it (input signal vs IC, depot vs none).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Sequence

import numpy as np

from ownSetting.units import magnitude_in, ureg


def as_hours(x: Any) -> float:
    """Return x as hours (float)."""
    return float(magnitude_in(x, ureg.h))


def as_mg(x: Any) -> float:
    """Return x as milligram (float)."""
    return float(magnitude_in(x, ureg.mg))


@dataclass(frozen=True)
class DoseEvent:
    """A dose event.

    Parameters
    ----------
    time_h:
        Event start time in hours.
    amount_mg:
        Bolus amount in mg (if `duration_h` is 0).
    duration_h:
        Infusion duration in hours. If 0, event is treated as a bolus.
    route:
        High-level route string, e.g. "EV" or "IV".
    """

    time_h: float
    amount_mg: float
    duration_h: float = 0.0
    route: str = "EV"

    @staticmethod
    def bolus(*, time: Any, amount: Any, route: str) -> "DoseEvent":
        return DoseEvent(time_h=as_hours(time), amount_mg=as_mg(amount), duration_h=0.0, route=route)

    @staticmethod
    def infusion(*, time: Any, amount: Any, duration: Any, route: str) -> "DoseEvent":
        return DoseEvent(time_h=as_hours(time), amount_mg=as_mg(amount), duration_h=as_hours(duration), route=route)

    @property
    def is_bolus(self) -> bool:
        return float(self.duration_h) <= 0.0

    def rate_mg_per_h(self) -> float:
        if self.is_bolus:
            raise ValueError("Bolus event has no infusion rate.")
        return float(self.amount_mg) / float(self.duration_h)


@dataclass
class DoseRegimen:
    """A dose regimen as an ordered list of events."""

    events: list[DoseEvent] = field(default_factory=list)

    def sorted(self) -> "DoseRegimen":
        return DoseRegimen(events=sorted(self.events, key=lambda e: e.time_h))

    def routes(self) -> set[str]:
        return {e.route for e in self.events}

    def add(self, ev: DoseEvent) -> None:
        self.events.append(ev)

    @staticmethod
    def single_bolus(*, amount: Any, route: str = "EV", time: Any = 0.0) -> "DoseRegimen":
        return DoseRegimen([DoseEvent.bolus(time=time, amount=amount, route=route)])


@dataclass(frozen=True)
class SamplingSpec:
    """Sampling configuration.

    Parameters
    ----------
    times_h:
        Sampling times in hours.
    observables:
        Names of observables to extract (engine-dependent).
        For Straube models we use:
          - "D_c"  : drug concentration in central (mg/L)
          - "D_p"  : drug concentration in peripheral (mg/L)
          - "DR_c" : complex concentration in central as drug mass (mg/L)
          - "R_c"  : free IgE concentration in central (nM) [nonlinear only]
    """

    times_h: np.ndarray
    observables: tuple[str, ...] = ("D_c", "D_p", "DR_c")

    @staticmethod
    def from_iterable(times: Iterable[Any], observables: Sequence[str] = ("D_c", "D_p", "DR_c")) -> "SamplingSpec":
        t = np.asarray([as_hours(x) for x in times], dtype=float)
        if t.ndim != 1 or t.size == 0:
            raise ValueError("times must be a non-empty 1D iterable")
        if np.any(t < 0):
            raise ValueError("sampling times must be >= 0")
        # ensure sorted unique
        t = np.unique(t)
        return SamplingSpec(times_h=t, observables=tuple(observables))


def make_time_grid(*, t_end: Any, dt: Any, t0: Any = 0.0) -> np.ndarray:
    """Uniform time grid (hours) including t_end."""
    t0_h = as_hours(t0)
    t_end_h = as_hours(t_end)
    dt_h = as_hours(dt)
    if dt_h <= 0:
        raise ValueError("dt must be > 0")
    if t_end_h < t0_h:
        raise ValueError("t_end must be >= t0")
    n = int(np.floor((t_end_h - t0_h) / dt_h))
    t = t0_h + dt_h * np.arange(n + 1, dtype=float)
    if t[-1] < t_end_h:
        t = np.append(t, t_end_h)
    return t


def recommended_sampling_single_dose(
    *,
    t_end_h: float,
    early_dense_h: float = 24.0,
    n_early: int = 10,
    n_late: int = 12,
) -> np.ndarray:
    """Heuristic sampling times for NCA-friendly single-dose profiles.

    Rationale (practical):
    - More points early to capture Cmax and the rising phase.
    - Sufficient late points to estimate terminal slope (lambda_z) and extrapolate.

    This does not try to infer lambda_z; it is a reasonable default.
    Users can (and should) override with explicit sampling when needed.
    """
    if t_end_h <= 0:
        raise ValueError("t_end_h must be > 0")
    early_dense_h = float(min(max(early_dense_h, 1e-9), t_end_h))

    # Early: include 0 plus log spacing up to early_dense_h
    t_early = np.geomspace(1e-3, early_dense_h, num=max(n_early - 1, 2))
    t_early = np.concatenate(([0.0], t_early))

    # Late: linear spacing from early_dense_h to t_end_h
    if early_dense_h < t_end_h:
        t_late = np.linspace(early_dense_h, t_end_h, num=max(n_late, 2))
        t = np.unique(np.concatenate((t_early, t_late)))
    else:
        t = np.unique(t_early)

    # clamp and sort
    t = t[(t >= 0.0) & (t <= t_end_h)]
    return np.unique(t)

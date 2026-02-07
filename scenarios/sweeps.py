"""scenarios.sweeps

Utilities to build *parameter sweeps* and *Monte Carlo* sets of simulation jobs.

This module is intentionally decoupled from specific models and from the
simulation engines:

- It returns only "overrides" dictionaries (+ lightweight metadata),
  compatible with both:
    - ``scenarios.engines.simulation_manager.SimJob`` (linear), and
    - ``scenarios.engines.simulation_manager_nl.SimJobNL`` (non-linear).

The actual execution is done by SimulationManager* instances.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from ownSetting.units import strip_units_array


# -----------------------------------------------------------------------------
# Grid sweeps
# -----------------------------------------------------------------------------


@dataclass(frozen=True)
class GridSweep:
    """Cartesian-product parameter sweep."""

    grid: Mapping[str, Sequence[Any]]

    def cases(self) -> List[Dict[str, Any]]:
        keys = list(self.grid.keys())
        vals = [list(self.grid[k]) for k in keys]
        out: List[Dict[str, Any]] = []
        for combo in product(*vals):
            out.append({k: v for k, v in zip(keys, combo)})
        return out


# -----------------------------------------------------------------------------
# Monte Carlo sweeps
# -----------------------------------------------------------------------------


def _f(x: Any) -> float:
    return float(strip_units_array(x))


def sample_lognormal(
    rng: np.random.Generator,
    *,
    mean: Any = 0.0,
    sigma: Any = 1.0,
    size: int,
    min_pos: float = 1e-12,
) -> np.ndarray:
    mu = _f(mean)
    sig = _f(sigma)
    if sig <= 0:
        raise ValueError("sigma must be > 0")
    x = rng.lognormal(mu, sig, size=int(size))
    return np.maximum(x, float(min_pos))


def sample_uniform(
    rng: np.random.Generator,
    *,
    low: Any,
    high: Any,
    size: int,
    min_pos: float = 1e-12,
) -> np.ndarray:
    lo = _f(low)
    hi = _f(high)
    if hi <= lo:
        raise ValueError("high must be > low")
    x = rng.uniform(lo, hi, size=int(size))
    return np.maximum(x, float(min_pos))


@dataclass(frozen=True)
class MonteCarloSweep:
    """Monte Carlo sampling for parameter overrides.

    Parameters
    ----------
    specs
        Mapping param_name -> spec dict. Each spec must define:
        - "dist": "uniform" | "lognormal"
        and distribution parameters.
    n
        Number of cases.
    seed
        RNG seed.
    """

    specs: Mapping[str, Mapping[str, Any]]
    n: int
    seed: int = 0

    def cases(self) -> List[Dict[str, Any]]:
        if self.n <= 0:
            raise ValueError("n must be positive")
        rng = np.random.default_rng(int(self.seed))
        keys = list(self.specs.keys())
        draws: Dict[str, np.ndarray] = {}
        for k in keys:
            sp = dict(self.specs[k])
            dist = str(sp.pop("dist")).lower()
            if dist == "uniform":
                draws[k] = sample_uniform(rng, size=self.n, **sp)
            elif dist == "lognormal":
                draws[k] = sample_lognormal(rng, size=self.n, **sp)
            else:
                raise ValueError(f"Unsupported dist: {dist}")

        out: List[Dict[str, Any]] = []
        for i in range(self.n):
            out.append({k: draws[k][i] for k in keys})
        return out


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------


def attach_tags(
    overrides_list: Iterable[Dict[str, Any]],
    *,
    prefix: str = "case",
    start: int = 0,
) -> List[Tuple[Dict[str, Any], str]]:
    """Add deterministic tags to a list of override dicts."""
    out: List[Tuple[Dict[str, Any], str]] = []
    for i, ov in enumerate(overrides_list, start=int(start)):
        out.append((dict(ov), f"{prefix}{i}"))
    return out

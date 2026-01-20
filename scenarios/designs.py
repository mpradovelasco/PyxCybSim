"""scenarios.designs

Deterministic designs (parameter sweeps) and Monte Carlo designs.

This module provides a small, explicit API to generate lists of `CaseSpec`
instances. These can be executed by :func:`scenarios.run.run_many` using any
engine (Python LTI, Python nonlinear, OpenModelica).

Design philosophy
-----------------
The execution pipeline is the same for a deterministic sweep and for a Monte
Carlo experiment: a *design* produces a list of cases, and each case is
executed independently by an engine.

Conventions
-----------
- Parameters are stored in plain dicts mapping str -> float / pint quantity.
- Times at the scenario level are expressed in hours.
- Case identifiers are strings and must be unique inside a run.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Any, Dict, Iterable, Mapping, Sequence

import numpy as np

from scenarios.montecarlo import _sample_positive
from ownSetting.units import magnitude_in, ureg


def _as_float(x: Any) -> float:
    """Convert a scalar (possibly pint) to float magnitude."""
    if hasattr(x, "to"):
        # Keep unitless parameters as-is; for dimensional quantities the caller
        # should pass values with the intended unit already.
        return float(x.magnitude)
    return float(x)


@dataclass(frozen=True)
class CaseSpec:
    """A single simulation case.

    Parameters
    ----------
    case_id:
        Unique identifier.
    params:
        Parameter dict for the engine/model.
    meta:
        Free-form dict for experiment bookkeeping.
    """

    case_id: str
    params: Dict[str, Any]
    meta: Dict[str, Any] | None = None


def sweep_around_center(
    center: Mapping[str, Any],
    keys: Sequence[str],
    *,
    rel_span: float = 0.10,
    n: int = 10,
) -> Dict[str, np.ndarray]:
    """Build a sweep grid around a center point.

    For each key, create n values in [c*(1-rel_span), c*(1+rel_span)].

    Notes
    -----
    - For dimensional quantities (pint), the returned array contains pint
      quantities with the same unit as the center value.
    - For unitless parameters, it returns floats.
    """
    if rel_span <= 0:
        raise ValueError("rel_span must be > 0")
    if n < 2:
        raise ValueError("n must be >= 2")

    out: Dict[str, np.ndarray] = {}
    for k in keys:
        if k not in center:
            raise KeyError(f"center missing parameter '{k}'")
        c = center[k]
        if hasattr(c, "to"):
            c_mag = float(c.magnitude)
            vals = np.linspace((1 - rel_span) * c_mag, (1 + rel_span) * c_mag, n)
            out[k] = vals * c.units
        else:
            c_mag = float(c)
            out[k] = np.linspace((1 - rel_span) * c_mag, (1 + rel_span) * c_mag, n)
    return out


def grid_design(
    base_params: Mapping[str, Any],
    grid_spec: Mapping[str, Sequence[Any]],
    *,
    id_prefix: str = "case",
    meta: Mapping[str, Any] | None = None,
) -> list[CaseSpec]:
    """Cartesian-product deterministic design.

    Parameters
    ----------
    base_params:
        Dict of baseline parameters.
    grid_spec:
        Dict mapping parameter name -> sequence of values.
    id_prefix:
        Prefix for generated case ids.
    meta:
        Shared meta to attach to each case.
    """
    keys = list(grid_spec.keys())
    values = [list(grid_spec[k]) for k in keys]
    cases: list[CaseSpec] = []
    for i, combo in enumerate(product(*values)):
        p = dict(base_params)
        for k, v in zip(keys, combo):
            p[k] = v
        cases.append(CaseSpec(case_id=f"{id_prefix}_{i:06d}", params=p, meta=dict(meta or {})))
    return cases


def one_at_a_time_design(
    base_params: Mapping[str, Any],
    sweep_spec: Mapping[str, Sequence[Any]],
    *,
    id_prefix: str = "oat",
    meta: Mapping[str, Any] | None = None,
) -> list[CaseSpec]:
    """One-at-a-time sweep: vary one parameter while keeping the rest fixed."""
    cases: list[CaseSpec] = []
    idx = 0
    for k, vals in sweep_spec.items():
        for v in vals:
            p = dict(base_params)
            p[k] = v
            m = dict(meta or {})
            m.update({"varied": k})
            cases.append(CaseSpec(case_id=f"{id_prefix}_{idx:06d}", params=p, meta=m))
            idx += 1
    return cases


def mc_design(
    base_params: Mapping[str, Any],
    dist_spec: Mapping[str, Mapping[str, Any]],
    *,
    n: int,
    seed: int | None = None,
    id_prefix: str = "mc",
    meta: Mapping[str, Any] | None = None,
) -> list[CaseSpec]:
    """Monte Carlo design with independent normal distributions.

    dist_spec format
    ----------------
    dist_spec[pname] = {"mean": ..., "sd": ..., "positive": True/False}

    The helper `_sample_positive` (already used elsewhere in the project) is
    used when `positive=True` to avoid negative samples.
    """
    rng = np.random.default_rng(seed)
    cases: list[CaseSpec] = []
    for i in range(n):
        p = dict(base_params)
        for k, d in dist_spec.items():
            mean = d["mean"]
            sd = d["sd"]
            positive = bool(d.get("positive", True))
            if hasattr(mean, "to"):
                # sample magnitude then reattach unit
                mu = float(mean.magnitude)
                sig = float(sd.magnitude) if hasattr(sd, "to") else float(sd)
                x = _sample_positive(rng, mu, sig) if positive else rng.normal(mu, sig)
                p[k] = x * mean.units
            else:
                mu = float(mean)
                sig = float(sd)
                x = _sample_positive(rng, mu, sig) if positive else rng.normal(mu, sig)
                p[k] = float(x)
        cases.append(CaseSpec(case_id=f"{id_prefix}_{i:06d}", params=p, meta=dict(meta or {})))
    return cases

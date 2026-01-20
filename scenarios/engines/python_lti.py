"""scenarios.engines.python_lti

Python engine for LTI surrogate models.

Requirements
------------
- Primary method: exact discrete-time simulation with ZOH (matrix exponential).
- Secondary method (optional): ODE integration (odeint) for parity testing.

Model interface
---------------
Currently supports model="LTIStraube" (linear surrogate of Straube TMDD).
The mapping from parameters to matrices is implemented in
`models_py.models.straube_tmdd.build_lti_core_matrices` and depot extension helpers.

Outputs
-------
The engine returns observables named as in `scenarios.protocols.SamplingSpec`:
  - "D_c"  : drug conc in central (mg/L)
  - "D_p"  : drug conc in peripheral (mg/L)
  - "DR_c" : complex conc (drug mass equivalent) in central (mg/L)

Metrics
-------
For LTI, Vss, Vz and flip-flop can be computed analytically without
simulation. This engine computes these metrics by default.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np

from scipy.linalg import expm
from scipy.integrate import odeint

from scenarios.designs import CaseSpec
from scenarios.protocols import DoseRegimen, SamplingSpec
from scenarios.run import ResultCase

from ownSetting.units import ureg, magnitude_in


def _as_per_h(x: Any) -> float:
    if hasattr(x, "to"):
        return float(magnitude_in(x, 1 / ureg.h))
    return float(x)


def _as_L(x: Any) -> float:
    if hasattr(x, "to"):
        return float(magnitude_in(x, ureg.L))
    return float(x)


def _zoh_discretize(K: np.ndarray, B: np.ndarray, dt: float) -> Tuple[np.ndarray, np.ndarray]:
    """Exact ZOH discretization using an augmented matrix exponential."""
    n = K.shape[0]
    m = B.shape[1]
    M = np.zeros((n + m, n + m), dtype=float)
    M[:n, :n] = K
    M[:n, n:] = B
    Md = expm(M * dt)
    Ad = Md[:n, :n]
    Bd = Md[:n, n:]
    return Ad, Bd


def _build_u_series(regimen: DoseRegimen, t: np.ndarray, *, route: str) -> np.ndarray:
    """Return u[k] (mg/h) on each interval [t[k], t[k+1])."""
    u = np.zeros(t.size - 1, dtype=float)
    events = regimen.sorted().events
    for ev in events:
        if ev.route.upper() != route.upper():
            continue
        # locate start index
        k0 = int(np.searchsorted(t, ev.time_h, side="left"))
        if k0 >= t.size - 1:
            continue
        if ev.is_bolus:
            # represent bolus as rate over one dt
            dt = t[k0 + 1] - t[k0]
            u[k0] += float(ev.amount_mg) / float(dt)
        else:
            rate = ev.rate_mg_per_h()
            t_end = ev.time_h + ev.duration_h
            k1 = int(np.searchsorted(t, t_end, side="left"))
            k1 = min(k1, t.size - 1)
            u[k0:k1] += rate
    return u


def _simulate_zoh(K: np.ndarray, B: np.ndarray, x0: np.ndarray, u: np.ndarray, dt: float) -> np.ndarray:
    """Discrete simulation with constant dt and u[k] per step."""
    Ad, Bd = _zoh_discretize(K, B, dt)
    n_steps = u.size
    n = K.shape[0]
    X = np.zeros((n_steps + 1, n), dtype=float)
    X[0] = x0
    for k in range(n_steps):
        X[k + 1] = Ad @ X[k] + (Bd @ np.asarray([[u[k]]])).ravel()
    return X


def _simulate_odeint(K: np.ndarray, B: np.ndarray, x0: np.ndarray, t: np.ndarray, u: np.ndarray) -> np.ndarray:
    """Continuous simulation using odeint with piecewise-constant u."""
    dt = float(t[1] - t[0])

    def rhs(x, tt):
        k = int(min(max(np.floor((tt - t[0]) / dt), 0), u.size - 1))
        return (K @ x + B.reshape(-1) * u[k]).astype(float)

    X = odeint(rhs, x0, t)
    return np.asarray(X, dtype=float)


def _compute_lti_metrics(K: np.ndarray, B: np.ndarray, C: np.ndarray, *, ka_h: float | None = None) -> Dict[str, Any]:
    """Compute Vss, Vz and flip-flop flag using existing metrics functions."""
    from metrics.vdis import Vss_general_matrix, detect_flipflop_matrix, Vz_no_flipflop_matrix, Vz_flipflop_matrix

    Vss = float(Vss_general_matrix(K, B, C))
    ff, lam_z = detect_flipflop_matrix(K, ka_h=ka_h) if ka_h is not None else (False, None)
    if ff:
        Vz = float(Vz_flipflop_matrix(K, B, C))
    else:
        Vz = float(Vz_no_flipflop_matrix(K, B, C))
    return {
        "Vss": Vss,
        "Vz": Vz,
        "Vz_over_Vss": Vz / Vss if Vss != 0 else np.nan,
        "flipflop": bool(ff),
        "lambda_z": float(lam_z) if lam_z is not None else np.nan,
    }


def simulate_case(
    case: CaseSpec,
    *,
    model: str,
    regimen: DoseRegimen,
    sampling: SamplingSpec,
    t_end_h: float,
    dt_h: float,
    options: Dict[str, Any] | None = None,
) -> ResultCase:
    """Simulate one case for the LTI surrogate."""
    options = dict(options or {})
    method = options.get("method", "zoh")  # "zoh" or "odeint"

    if model != "LTIStraube":
        raise ValueError("python_lti engine currently supports model='LTIStraube' only")

    # parameters (pint expected for dimensional)
    p = dict(case.params)
    route = str(options.get("route", "EV")).upper()
    if route not in {"EV", "IV"}:
        raise ValueError("route must be 'EV' or 'IV'")

    from models_py.models.straube_tmdd import StraubeParams, build_lti_core_matrices, extend_lti_with_depot

    sp = StraubeParams(
        kon=p.get("kon", StraubeParams().kon),
        koff=p.get("koff", StraubeParams().koff),
        keD=p.get("keD", StraubeParams().keD),
        keDR=p.get("keDR", StraubeParams().keDR),
        keR=p.get("keR", StraubeParams().keR),
        ksyn=p.get("ksyn", StraubeParams().ksyn),
        Rb=p.get("Rb", StraubeParams().Rb),
        Vc=p.get("Vc", StraubeParams().Vc),
        Vp=p.get("Vp", StraubeParams().Vp),
        Q=p.get("Q", StraubeParams().Q),
        ka=p.get("ka", StraubeParams().ka),
        F=float(p.get("F", StraubeParams().F)),
        MWD=p.get("MWD", StraubeParams().MWD),
        MWR=p.get("MWR", StraubeParams().MWR),
    )

    Kc, Bc, Cc, meta_core = build_lti_core_matrices(
        kon=sp.kon,
        koff=sp.koff,
        keD=sp.keD,
        keDR=sp.keDR,
        Rb=sp.Rb,
        Q=sp.Q,
        Vc=sp.Vc,
        Vp=sp.Vp,
    )

    Vc_L = _as_L(sp.Vc)
    Vp_L = _as_L(sp.Vp)

    if route == "EV":
        Kext, Bext, meta_ext = extend_lti_with_depot(Kc, ka=sp.ka, F=sp.F)
        K = Kext
        B = Bext
        # outputs for D_c, DR_c, D_p
        C_map = {
            "D_c": np.array([1.0 / Vc_L, 0.0, 0.0, 0.0], dtype=float),
            "DR_c": np.array([0.0, 1.0 / Vc_L, 0.0, 0.0], dtype=float),
            "D_p": np.array([0.0, 0.0, 1.0 / Vp_L, 0.0], dtype=float),
        }
        x0 = np.zeros(4, dtype=float)
        # bolus as input to depot (mg), represented as rate over first step
        ka_h = _as_per_h(sp.ka)
    else:
        K = Kc
        B = Bc
        C_map = {
            "D_c": np.array([1.0 / Vc_L, 0.0, 0.0], dtype=float),
            "DR_c": np.array([0.0, 1.0 / Vc_L, 0.0], dtype=float),
            "D_p": np.array([0.0, 0.0, 1.0 / Vp_L], dtype=float),
        }
        x0 = np.zeros(3, dtype=float)
        ka_h = None

    # time grid (uniform)
    t = np.arange(0.0, float(t_end_h) + 1e-12, float(dt_h), dtype=float)
    if t.size < 2:
        raise ValueError("t_end_h too small for dt_h")

    # input u(t) (mg/h)
    u = _build_u_series(regimen, t, route=route)

    # simulate
    if method == "zoh":
        X = _simulate_zoh(K, B, x0, u, float(dt_h))
    elif method == "odeint":
        X = _simulate_odeint(K, B, x0, t, u)
    else:
        raise ValueError("method must be 'zoh' or 'odeint'")

    # sample at specified times (nearest on grid)
    t_s = np.asarray(sampling.times_h, dtype=float)
    idx = np.clip(np.searchsorted(t, t_s, side="left"), 0, t.size - 1)

    y: Dict[str, np.ndarray] = {}
    for obs in sampling.observables:
        if obs not in C_map:
            raise KeyError(f"Unknown observable '{obs}' for LTIStraube")
        cvec = C_map[obs].reshape(1, -1)
        yy = (X @ cvec.T).ravel()
        y[obs] = yy[idx]

    # metrics (analytic)
    C_for_metrics = np.array([C_map["D_c"]], dtype=float)
    metrics = _compute_lti_metrics(K, B, C_for_metrics, ka_h=ka_h)

    meta = {"engine": "python_lti", "model": model, "route": route, "method": method}
    return ResultCase(case_id=case.case_id, params=case.params, t_sample_h=t_s, y=y, metrics=metrics, meta=meta)

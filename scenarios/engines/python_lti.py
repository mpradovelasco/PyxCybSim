"""scenarios.engines.python_lti

Python engine for LTI surrogate models.

Requirements
------------
- Primary method: exact discrete-time simulation with ZOH (matrix exponential).
- Secondary method (optional): ODE integration (odeint) for parity testing.

Model interface
---------------
This engine consumes a ModelAdapter providing an LTI representation.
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

from typing import Any, Callable, Dict, Tuple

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


def _simulate_zoh(K: np.ndarray, B: np.ndarray, x0: np.ndarray, U: np.ndarray, dt: float) -> np.ndarray:
    """Discrete simulation with constant dt and piecewise-constant inputs.

    Parameters
    ----------
    K:
        State matrix (n, n).
    B:
        Input matrix (n, m). If passed as (n,), it must be pre-sanitized to (n, 1).
    x0:
        Initial state (n,).
    U:
        Input samples per interval, shape (n_steps, m). U[k] is applied on [t_k, t_{k+1}).
    dt:
        Step size (hours).
    """
    Ad, Bd = _zoh_discretize(K, B, dt)
    U = np.asarray(U, dtype=float)
    if U.ndim == 1:
        U = U.reshape(-1, 1)
    n_steps = int(U.shape[0])
    n = int(K.shape[0])
    X = np.zeros((n_steps + 1, n), dtype=float)
    X[0] = np.asarray(x0, dtype=float).reshape(-1)
    for k in range(n_steps):
        X[k + 1] = Ad @ X[k] + (Bd @ U[k].reshape(-1, 1)).ravel()
    return X


def _simulate_odeint(K: np.ndarray, B: np.ndarray, x0: np.ndarray, t: np.ndarray, U: np.ndarray) -> np.ndarray:
    """Continuous simulation using odeint with piecewise-constant input U."""
    dt = float(t[1] - t[0])
    U = np.asarray(U, dtype=float)
    if U.ndim == 1:
        U = U.reshape(-1, 1)
    n_steps = int(U.shape[0])

    def rhs(x, tt):
        k = int(min(max(np.floor((tt - t[0]) / dt), 0), n_steps - 1))
        return (K @ x + (B @ U[k].reshape(-1, 1)).ravel()).astype(float)

    X = odeint(rhs, np.asarray(x0, dtype=float), t)
    return np.asarray(X, dtype=float)


def _sanitize_B(B: np.ndarray, *, n: int) -> np.ndarray:
    """Sanitize B using the same convention as models_py.linoperators.make_rhs.

    - If B is (n,), interpret as (n, 1).
    - Else require B to be (n, m).
    """
    B = np.asarray(B, dtype=float)
    if B.ndim == 1:
        if B.size != n:
            raise ValueError(f"B has shape {(B.shape,)} but expected (n,) with n={n}")
        return B.reshape(n, 1)
    if B.ndim != 2 or B.shape[0] != n:
        raise ValueError(f"B must have shape (n,m) with n={n}; got {B.shape}")
    return B


def _build_U_from_callable(
    u: Callable[[float], Any],
    t: np.ndarray,
    *,
    m: int,
) -> np.ndarray:
    """Evaluate user callable u(t) on a uniform grid to form U[k] on intervals.

    Validation policy:
    - Validate the output length only on the first evaluation (assume stable thereafter).
    - Accept outputs shaped as (m,), (m,1) or (1,m).
    """
    t = np.asarray(t, dtype=float)
    n_steps = int(t.size - 1)
    U = np.zeros((n_steps, int(m)), dtype=float)
    first = True
    for k in range(n_steps):
        ut = np.asarray(u(float(t[k])))
        ut = ut.reshape(-1)
        if first:
            if ut.size != int(m):
                raise ValueError(f"u(t) returned length {ut.size}, expected m={m}")
            first = False
        U[k, : min(ut.size, int(m))] = ut[: int(m)]
    return U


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
    adapter: Any,
    regimen: DoseRegimen,
    sampling: SamplingSpec,
    t_end_h: float,
    dt_h: float,
    options: Dict[str, Any] | None = None,
) -> ResultCase:
    """Simulate one case for an LTI surrogate.

    Parameters
    ----------
    adapter:
        Model adapter implementing ``build_lti`` and declaring observables.
    """
    if adapter is None:
        raise ValueError("python_lti engine requires 'adapter' (ModelAdapter)")

    options = dict(options or {})
    method = options.get("method", "zoh")  # "zoh" or "odeint"

    # General input mode: user supplies u(t)->(m,). In this mode we must use the
    # *non-depot* model (core) and treat the route as general.
    u_opt = options.get("u", None)
    use_callable_u = u_opt is not None

    # Route selection.
    # - If u(t) is provided: force core (no-depot) model; route becomes "GEN".
    # - Else: keep existing EV/IV behavior.
    if use_callable_u:
        route = "GEN"
        build_route = "IV"  # use the non-depot variant exposed by adapters
    else:
        route_opt = options.get("route", None)
        if route_opt is not None:
            route = str(route_opt).upper()
        else:
            routes = {e.route.upper() for e in regimen.events}
            route = (next(iter(routes)) if len(routes) == 1 else "EV")
            route = route.upper()
        if route not in {"EV", "IV"}:
            raise ValueError("route must be 'EV' or 'IV'")
        build_route = route

    # Resolve observables: if none specified, take adapter defaults.
    obs_keys = tuple(sampling.observables)
    if len(obs_keys) == 0:
        obs_keys = tuple(adapter.default_observables())
    adapter.validate_observables(obs_keys)

    # Build model-dependent LTI spec
    spec = adapter.build_lti(params=dict(case.params), route=build_route)
    K = np.asarray(spec.K, dtype=float)
    x0 = np.asarray(spec.x0, dtype=float)

    # Resolve B with same conventions as models_py.linoperators.make_rhs:
    # - if (n,), treat as (n,1)
    # - allow override via engine options
    B_raw = options.get("B", None)
    if B_raw is None:
        B_raw = spec.B
    B = _sanitize_B(B_raw, n=int(K.shape[0]))

    C_map = dict(spec.C_map)

    # time grid (uniform)
    t = np.arange(0.0, float(t_end_h) + 1e-12, float(dt_h), dtype=float)
    if t.size < 2:
        raise ValueError("t_end_h too small for dt_h")

    # Input: either user-supplied callable u(t)->(m,) or protocol-derived scalar input.
    if use_callable_u:
        if not callable(u_opt):
            raise TypeError("options['u'] must be callable: u(t)->(m,) or (m,1)")
        U = _build_U_from_callable(u_opt, t, m=int(B.shape[1]))
    else:
        u1 = _build_u_series(regimen, t, route=route)
        U = u1.reshape(-1, 1)

    # simulate
    if method == "zoh":
        X = _simulate_zoh(K, B, x0, U, float(dt_h))
    elif method == "odeint":
        X = _simulate_odeint(K, B, x0, t, U)
    else:
        raise ValueError("method must be 'zoh' or 'odeint'")

    # sample at specified times (nearest on grid)
    t_s = np.asarray(sampling.times_h, dtype=float)
    idx_s = np.clip(np.searchsorted(t, t_s, side="left"), 0, t.size - 1)

    y: Dict[str, np.ndarray] = {}
    for obs in obs_keys:
        if obs not in C_map:
            raise KeyError(f"Observable '{obs}' not available for adapter '{getattr(adapter, 'name', '?')}'")
        cvec = np.asarray(C_map[obs], dtype=float).reshape(1, -1)
        yy = (X @ cvec.T).ravel()
        y[obs] = yy[idx_s]

    # metrics (analytic): use D_c if available, else the first observable.
    key_for_metrics = "D_c" if "D_c" in C_map else obs_keys[0]
    C_for_metrics = np.asarray(C_map[key_for_metrics], dtype=float).reshape(1, -1)

    ka_h = None
    if route == "EV":
        p = dict(case.params)
        if "ka" in p:
            try:
                ka_h = _as_per_h(p["ka"])
            except Exception:
                ka_h = None

    metrics = _compute_lti_metrics(K, B, C_for_metrics, ka_h=ka_h)

    meta = {
        "engine": "python_lti",
        "adapter": getattr(adapter, "name", None),
        "route": route,
        "method": method,
    }
    return ResultCase(case_id=case.case_id, params=case.params, t_sample_h=t_s, y=y, metrics=metrics, meta=meta)

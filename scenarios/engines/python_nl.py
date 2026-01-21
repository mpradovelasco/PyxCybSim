"""scenarios.engines.python_nl

Python engine for nonlinear ODE models.

Model-specific behavior (RHS, initial conditions, observable extraction) is
provided by a ModelAdapter (see ``models_py.interfaces``).

This engine uses ``scipy.integrate.odeint`` for parity with existing notebooks.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Tuple

import numpy as np
from scipy.integrate import odeint

from scenarios.designs import CaseSpec
from scenarios.protocols import DoseRegimen, SamplingSpec
from scenarios.run import ResultCase


def _linreg_log_tail(t: np.ndarray, c: np.ndarray, n_tail: int = 6) -> Tuple[float, float]:
    """Estimate terminal slope lambda_z from last n_tail positive points.

    Returns (lambda_z, r2). If insufficient points, returns (nan, nan).
    """
    t = np.asarray(t, dtype=float)
    c = np.asarray(c, dtype=float)
    mask = np.isfinite(c) & (c > 0) & np.isfinite(t)
    t = t[mask]
    c = c[mask]
    if t.size < max(3, n_tail):
        return np.nan, np.nan
    t_tail = t[-n_tail:]
    y = np.log(c[-n_tail:])
    A = np.vstack([t_tail, np.ones_like(t_tail)]).T
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    slope = float(coef[0])
    y_hat = A @ coef
    ss_res = float(np.sum((y - y_hat) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan
    lam = -slope
    if lam <= 0:
        return np.nan, r2
    return lam, r2


def _trapz(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.trapz(y, x))


def _nca_proxy_metrics(
    *,
    t: np.ndarray,
    c: np.ndarray,
    dose_mg: float,
    F: float = 1.0,
    ka_h: float | None = None,
) -> Dict[str, Any]:
    """Simple NCA-like proxy metrics for diagnostic sweeps."""
    t = np.asarray(t, dtype=float)
    c = np.asarray(c, dtype=float)
    auc = _trapz(t, c)
    aumc = _trapz(t, t * c)
    lam, r2 = _linreg_log_tail(t, c)

    cl = np.nan
    vz = np.nan
    vss = np.nan
    mrt = np.nan

    if np.isfinite(auc) and auc > 0 and np.isfinite(dose_mg):
        dose_eff = float(F) * float(dose_mg)
        if np.isfinite(lam) and lam > 0:
            idx_last = np.where(np.isfinite(c) & (c >= 0))[0]
            c_last = float(c[idx_last[-1]]) if idx_last.size > 0 else np.nan
            auc_inf = auc + (c_last / lam if np.isfinite(c_last) else 0.0)
            aumc_inf = aumc + (
                (t[-1] * c_last / lam + c_last / (lam**2)) if np.isfinite(c_last) else 0.0
            )
        else:
            auc_inf = auc
            aumc_inf = aumc

        cl = dose_eff / auc_inf if auc_inf > 0 else np.nan
        mrt = aumc_inf / auc_inf if auc_inf > 0 else np.nan
        vss = mrt * cl if np.isfinite(mrt) and np.isfinite(cl) else np.nan
        vz = cl / lam if np.isfinite(cl) and np.isfinite(lam) and lam > 0 else np.nan

    ff = False
    if ka_h is not None and np.isfinite(lam):
        ff = bool(ka_h < lam)

    return {
        "AUC": auc,
        "AUMC": aumc,
        "lambda_z": lam,
        "r2_lambda_z": r2,
        "CL": cl,
        "MRT": mrt,
        "Vss": vss,
        "Vz": vz,
        "Vz_over_Vss": (vz / vss) if (np.isfinite(vz) and np.isfinite(vss) and vss != 0) else np.nan,
        "flipflop": ff,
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
    """Simulate one case for a nonlinear ODE model.

    The adapter must implement ``build_nl`` and declare supported observables.
    """
    if adapter is None:
        raise ValueError("python_nl engine requires 'adapter' (ModelAdapter)")

    options = dict(options or {})

    # General input mode: user supplies u(t)->(m,) and an input matrix B.
    # In this mode we must use the *non-depot* model (core) and treat the route as
    # general (not IV/EV). Since current adapters only expose route {EV,IV}, we
    # build with route="IV" (no depot) and wrap the RHS with the external input.
    u_opt = options.get("u", None)
    use_callable_u = u_opt is not None

    # Route selection.
    # - If u(t) is provided: force core (no-depot) model; route becomes "GEN".
    # - Else: keep existing EV/IV behavior.
    if use_callable_u:
        route = "GEN"
        build_route = "IV"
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

    reg = regimen.sorted()
    if not use_callable_u:
        if len(reg.events) == 0:
            raise ValueError("regimen must contain at least one event")
        # For current experiments: single bolus at t=0
        dose_mg = float(reg.events[0].amount_mg)
    else:
        if not callable(u_opt):
            raise TypeError("options['u'] must be callable: u(t)->(m,) or (m,1)")
        # With a general input u(t), the delivered dose is not uniquely defined here.
        # Keep dose_mg as NaN for proxy-NCA metrics unless the user overrides it.
        dose_mg = float(options.get("dose_mg", np.nan))

    # Resolve observables: if none specified, take adapter defaults.
    obs_keys = tuple(sampling.observables)
    if len(obs_keys) == 0:
        obs_keys = tuple(adapter.default_observables())

    adapter.validate_observables(obs_keys)

    # Build NL spec (adapter controls IC and base RHS). For callable u(t), we build the
    # *non-depot* variant and add the input term B@u(t) at the engine level.
    # Note: in callable-u mode, dose_mg is used for proxy metrics only; the initial
    # condition dose can be controlled independently via options['ic_dose_mg'] (default 0).
    if use_callable_u:
        ic_dose_mg = float(options.get("ic_dose_mg", 0.0))
        inputs: Dict[str, Any] = {"dose_mg": ic_dose_mg}
    else:
        inputs = {"dose_mg": dose_mg}
    spec = adapter.build_nl(params=dict(case.params), route=build_route, inputs=inputs)

    # Optional external input wrapper (make_rhs-style)
    if use_callable_u:
        B_raw = options.get("B", None)
        if B_raw is None:
            raise ValueError("For callable u(t), options['B'] must be provided (shape (n,m) or (n,)).")

        # Sanitize B: if (n,), interpret as (n,1)
        B = np.asarray(B_raw, dtype=float)
        n = int(np.asarray(spec.x0, dtype=float).size)
        if B.ndim == 1:
            if B.size != n:
                raise ValueError(f"B has length {B.size} but expected n={n}.")
            B = B.reshape(n, 1)
        if B.ndim != 2 or B.shape[0] != n:
            raise ValueError(f"B must have shape (n,m) with n={n}; got {B.shape}")

        # One-time validation of m on first call to u(t)
        m = int(B.shape[1])
        u_first = np.asarray(u_opt(float(0.0))).reshape(-1)
        if u_first.size != m:
            raise ValueError(f"u(t) returned length {u_first.size}, expected m={m}")

        base_rhs = spec.rhs

        def rhs_wrapped(x, tt):
            ut = np.asarray(u_opt(float(tt))).reshape(-1)
            # Assume stable length after first validation
            return (base_rhs(x, tt) + (B @ ut.reshape(-1, 1)).ravel()).astype(float)

        rhs_to_solve = rhs_wrapped
    else:
        rhs_to_solve = spec.rhs

    # time grid (uniform)
    t = np.arange(0.0, float(t_end_h) + 1e-12, float(dt_h), dtype=float)
    if t.size < 2:
        raise ValueError("t_end_h too small for dt_h")

    # Solve ODE
    X = odeint(rhs_to_solve, np.asarray(spec.x0, dtype=float), t)

    # Sample at specified times
    t_s = np.asarray(sampling.times_h, dtype=float)
    idx = np.clip(np.searchsorted(t, t_s, side="left"), 0, t.size - 1)

    # Observables
    full_map = spec.observables(np.asarray(X, dtype=float), t=t, _params=spec.meta.get("params") if isinstance(spec.meta, dict) else None)

    y: Dict[str, np.ndarray] = {}
    for obs in obs_keys:
        if obs not in full_map:
            raise KeyError(
                f"Observable '{obs}' not produced by adapter '{getattr(adapter, 'name', '?')}'"
            )
        y[obs] = np.asarray(full_map[obs], dtype=float)[idx]

    # Metrics proxy based on D_c if present
    c_for_metrics = y.get("D_c", np.full_like(t_s, np.nan, dtype=float))

    ka_h = None
    F_eff = 1.0
    try:
        meta = spec.meta if isinstance(spec.meta, dict) else {}
        p_obj = meta.get("params", None)
        if route == "EV" and p_obj is not None:
            # StraubeParams-like: has ka and F with pint units in current codebase.
            from ownSetting.units import ureg, magnitude_in

            if hasattr(p_obj, "ka"):
                ka_h = float(magnitude_in(p_obj.ka, 1 / ureg.h))
            if hasattr(p_obj, "F"):
                F_eff = float(getattr(p_obj, "F"))
    except Exception:
        ka_h = None
        F_eff = 1.0

    metrics = _nca_proxy_metrics(t=t_s, c=c_for_metrics, dose_mg=dose_mg, F=F_eff, ka_h=ka_h)

    meta_out = {
        "engine": "python_nl",
        "adapter": getattr(adapter, "name", None),
        "route": route,
        "solver": "odeint",
    }
    return ResultCase(case_id=case.case_id, params=case.params, t_sample_h=t_s, y=y, metrics=metrics, meta=meta_out)

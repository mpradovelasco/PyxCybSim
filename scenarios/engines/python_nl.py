"""scenarios.engines.python_nl

Python engine for the nonlinear Straube TMDD model.

This engine uses `scipy.integrate.odeint` to match the notebooks.

States
------
The RHS in :mod:`models_py.models.straube_tmdd` uses molar states (mol). Output
concentrations are computed as:

  Drug in central (mg/L):   D_c = (MWD * MD / Vc)
  Drug in peripheral (mg/L): D_p = (MWD * MDP / Vp)
  Complex in central as drug mass (mg/L): DR_c = (MWD * MDR / Vc)
  Free receptor in central (nM): R_c = (MR / Vc) in mol/L -> nM

Route handling
--------------
- EV: depot state exists; bolus is set as initial MDD.
- IV: depot removed; bolus is set as initial MD.

Metrics
-------
For nonlinear systems, this engine provides an NCA-like proxy for Vz, Vss
and flip-flop detection (based on terminal slope) to support sweep plots.
For final analysis, use PKNCA on the exported dataset.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np

from scipy.integrate import odeint

from scenarios.designs import CaseSpec
from scenarios.protocols import DoseRegimen, SamplingSpec
from scenarios.run import ResultCase

from ownSetting.units import ureg, magnitude_in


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
    slope = coef[0]
    y_hat = A @ coef
    ss_res = float(np.sum((y - y_hat) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan
    lam = -float(slope)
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
    """Simple NCA-like metrics proxy.

    This is *not* intended to replace PKNCA, but to provide consistent
    diagnostic plots during sweeps.
    """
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
            c_last = float(c[np.where(np.isfinite(c) & (c >= 0))[0][-1]]) if np.any(np.isfinite(c)) else np.nan
            auc_inf = auc + (c_last / lam if np.isfinite(c_last) else 0.0)
            aumc_inf = aumc + (t[-1] * c_last / lam + c_last / (lam**2) if np.isfinite(c_last) else 0.0)
        else:
            auc_inf = auc
            aumc_inf = aumc
        cl = dose_eff / auc_inf if auc_inf > 0 else np.nan
        mrt = aumc_inf / auc_inf if auc_inf > 0 else np.nan
        vss = mrt * cl if np.isfinite(mrt) and np.isfinite(cl) else np.nan
        vz = cl / lam if np.isfinite(cl) and np.isfinite(lam) and lam > 0 else np.nan

    ff = False
    if ka_h is not None and np.isfinite(lam):
        ff = bool(ka_h < lam)  # heuristic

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
    model: str,
    regimen: DoseRegimen,
    sampling: SamplingSpec,
    t_end_h: float,
    dt_h: float,
    options: Dict[str, Any] | None = None,
) -> ResultCase:
    """Simulate one case for the nonlinear Straube TMDD model."""
    options = dict(options or {})
    if model != "Straube":
        raise ValueError("python_nl engine supports model='Straube' only")

    route = str(options.get("route", "EV")).upper()
    if route not in {"EV", "IV"}:
        raise ValueError("route must be 'EV' or 'IV'")

    # Expect a single-dose regimen at t=0 for these experiments.
    reg = regimen.sorted()
    if len(reg.events) == 0:
        raise ValueError("regimen must contain at least one event")
    dose_mg = float(reg.events[0].amount_mg)

    from models_py.models.straube_tmdd import StraubeParams, rhs_straube_ev_molar, rhs_straube_iv_molar, initial_state_straube

    p = dict(case.params)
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

    # time grid
    t = np.arange(0.0, float(t_end_h) + 1e-12, float(dt_h), dtype=float)
    if t.size < 2:
        raise ValueError("t_end_h too small for dt_h")

    x0, _meta0 = initial_state_straube(route=route, dose_mg=dose_mg, params=sp)

    # u(t) not used (bolus-as-IC), keep API
    u = np.zeros(t.size, dtype=float)

    if route == "EV":
        def rhs(x, tt):
            return rhs_straube_ev_molar(x, tt, np.array([0.0]), kon=sp.kon, koff=sp.koff, keD=sp.keD, keDR=sp.keDR, keR=sp.keR, ksyn=sp.ksyn, ka=sp.ka, F=sp.F, Q=sp.Q, Vc=sp.Vc, Vp=sp.Vp)
    else:
        def rhs(x, tt):
            return rhs_straube_iv_molar(x, tt, np.array([0.0]), kon=sp.kon, koff=sp.koff, keD=sp.keD, keDR=sp.keDR, keR=sp.keR, ksyn=sp.ksyn, Q=sp.Q, Vc=sp.Vc, Vp=sp.Vp)

    X = odeint(rhs, x0, t)

    # sample
    t_s = np.asarray(sampling.times_h, dtype=float)
    idx = np.clip(np.searchsorted(t, t_s, side="left"), 0, t.size - 1)

    # outputs
    Vc_L = float(magnitude_in(sp.Vc, ureg.L))
    Vp_L = float(magnitude_in(sp.Vp, ureg.L))
    MWD_g_per_mol = float(magnitude_in(sp.MWD, ureg.g / ureg.mol))

    # convert mol -> mg: mol * (g/mol) -> g -> mg
    mol_to_mg = MWD_g_per_mol * 1000.0

    y: Dict[str, np.ndarray] = {}
    if route == "EV":
        MD = X[:, 0]
        MR = X[:, 1]
        MDR = X[:, 2]
        MDP = X[:, 3]
        # MDD = X[:, 4]
    else:
        MD = X[:, 0]
        MR = X[:, 1]
        MDR = X[:, 2]
        MDP = X[:, 3]

    D_c = (mol_to_mg * MD) / Vc_L  # mg/L
    DR_c = (mol_to_mg * MDR) / Vc_L  # mg/L (drug mass equivalent)
    D_p = (mol_to_mg * MDP) / Vp_L  # mg/L
    # R in nM
    R_c_nM = (MR / Vc_L) * 1e9

    full_map = {"D_c": D_c, "DR_c": DR_c, "D_p": D_p, "R_c": R_c_nM}
    for obs in sampling.observables:
        if obs not in full_map:
            raise KeyError(f"Unknown observable '{obs}'")
        y[obs] = np.asarray(full_map[obs], dtype=float)[idx]

    ka_h = float(magnitude_in(sp.ka, 1 / ureg.h)) if route == "EV" else None
    F_eff = sp.F if route == "EV" else 1.0
    metrics = _nca_proxy_metrics(t=t_s, c=y.get("D_c", np.full_like(t_s, np.nan)), dose_mg=dose_mg, F=F_eff, ka_h=ka_h)

    meta = {"engine": "python_nl", "model": model, "route": route, "solver": "odeint"}
    return ResultCase(case_id=case.case_id, params=case.params, t_sample_h=t_s, y=y, metrics=metrics, meta=meta)

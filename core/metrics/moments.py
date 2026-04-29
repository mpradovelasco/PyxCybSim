"""
metrics.moments
Moment-based NCA utilities (AUC, AUMC), compatible with typical PyxCybSim examples.

Implements a LULD-style (linear-up/log-down) trapezoidal rule, plus optional exponential tail
estimated from the last fraction of samples (log-linear regression on the tail).

Extended:
- Compute only the requested moment order m (0=AUC, 1=AUMC, 2=∫t^2 c(t)dt, ...)
- Tail correction is computed only for the requested moment order.
"""
from __future__ import annotations
import math
from itertools import combinations
from typing import Any

import numpy as np

from core.ownSetting.units import as_quantity, is_quantity, strip_units_array, ureg


def _validate_time_conc(t: np.ndarray, c: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    t = np.asarray(t, dtype=float).ravel()
    c = np.asarray(c, dtype=float).ravel()

    if t.size != c.size:
        raise ValueError(f"t and c must have the same length. Got {t.size} and {c.size}.")
    if t.size < 2:
        raise ValueError("t and c must contain at least 2 samples.")
    if not np.all(np.isfinite(t)) or not np.all(np.isfinite(c)):
        raise ValueError("t and c must be finite (no NaN/Inf).")
    dt = np.diff(t)
    if not np.all(dt > 0):
        raise ValueError("t must be strictly increasing (monotonic).")

    return t, c


def _validate_tail_fraction(tail_fraction: float) -> float:
    tail_fraction = float(tail_fraction)
    if not (0.0 < tail_fraction < 1.0):
        raise ValueError("tail_fraction must satisfy 0 < tail_fraction < 1.")
    return tail_fraction

def _poly_int_linear(alpha: float, beta: float, t0: float, t1: float, m: int) -> float:
    """
    Integral_{t0}^{t1} t^m * (alpha + beta*t) dt  (exact for integer m>=0)
    """
    return (
        alpha * (t1 ** (m + 1) - t0 ** (m + 1)) / (m + 1)
        + beta * (t1 ** (m + 2) - t0 ** (m + 2)) / (m + 2)
    )


def _F_exp_poly(t: float, k: float, m: int) -> float:
    """
    Antiderivative helper for ∫ t^m e^{-k t} dt, integer m>=0, k != 0.

    F_m(t) = -e^{-k t} * Σ_{r=0}^m [ m!/(m-r)! * t^(m-r) / k^(r+1) ]
    """
    fact_m = math.factorial(m)
    s = 0.0
    for r in range(0, m + 1):
        s += fact_m / math.factorial(m - r) * (t ** (m - r)) / (k ** (r + 1))
    return -math.exp(-k * t) * s


def _segment_moment_luld(t0: float, c0: float, t1: float, c1: float, m: int) -> float:
    """
    Moment contribution on one segment [t0,t1]:
        ∫_{t0}^{t1} t^m c(t) dt
    using LULD (linear-up/log-down). Exact for m integer >=0 under the assumed c(t).
    """
    if t1 <= t0:
        return 0.0

    # If both concentrations are nonpositive, return 0 (robust default).
    # (PK data negative values usually mean noise; adjust if you prefer a fallback.)
    if (c0 <= 0.0) and (c1 <= 0.0):
        return 0.0

    # Linear-up OR invalid for log rule -> linear interpolation
    if c1 >= c0 or c0 <= 0.0 or c1 <= 0.0:
        dt = t1 - t0
        beta = (c1 - c0) / dt
        alpha = c0 - beta * t0
        return _poly_int_linear(alpha, beta, t0, t1, m)

    # Log-linear down: c(t)=c0*exp(-k*(t-t0)), with k>0 fitted from endpoints
    dt = t1 - t0
    dlog = (math.log(c1) - math.log(c0))
    if dlog == 0.0:
        # degenerate, fall back to linear
        beta = (c1 - c0) / dt
        alpha = c0 - beta * t0
        return _poly_int_linear(alpha, beta, t0, t1, m)

    k = (math.log(c0) - math.log(c1)) / dt  # >0 for decreasing
    if k <= 0.0:
        # safety, fall back to linear
        beta = (c1 - c0) / dt
        alpha = c0 - beta * t0
        return _poly_int_linear(alpha, beta, t0, t1, m)

    pref = c0 * math.exp(k * t0)  # so that c(t)=pref*exp(-k t)
    return pref * (_F_exp_poly(t1, k, m) - _F_exp_poly(t0, k, m))


def _luld_segments(t: np.ndarray, c: np.ndarray, moment_order: int = 0) -> float:
    """
    Compute only the requested moment over sampled segments (no tail):
        M_m,seg = ∫ t^m c(t) dt  on [t0, t_end]
    using LULD.

    moment_order:
        0 -> AUC
        1 -> AUMC
        2 -> ∫ t^2 c(t) dt
        ...
    """
    m = int(moment_order)
    if m < 0 or m != moment_order:
        raise ValueError("moment_order must be an integer >= 0.")

    mm = 0.0
    for i in range(len(t) - 1):
        mm += _segment_moment_luld(float(t[i]), float(c[i]), float(t[i + 1]), float(c[i + 1]), m)
    return float(mm)


def _exp_tail(t: np.ndarray, c: np.ndarray, moment_order: int = 0, tail_fraction: float = 0.75) -> float:
    """
    Tail correction using log-linear regression on the last (1-tail_fraction) portion,
    computed only for the requested moment order m:

      tail_m = ∫_{t_last}^∞ t^m c_last exp(-lambda (t - t_last)) dt

    For integer m>=0 (closed-form):
      tail_m = c_last * Σ_{r=0}^m [ m!/(m-r)! * t_last^(m-r) / lambda^(r+1) ].
    
    In the case of c with zeros at the end, (LLOQ, truncate,...) only the las positive
    phase is rescued.
    """
    m = int(moment_order)
    if m < 0 or m != moment_order:
        raise ValueError("moment_order must be an integer >= 0.")

    tail_fraction = _validate_tail_fraction(tail_fraction)
    n = len(t)
    tail_idx = int(tail_fraction * n)

    # 1) Recorta ceros/negativos finales: define el último punto válido para terminal
    valid = (c > 0) & np.isfinite(c) & np.isfinite(t)
    if not np.any(valid):
        return 0.0

    last = np.max(np.where(valid)[0])

    # 2) Cola candidata: desde tail_idx hasta 'last' (terminal), y sólo puntos válidos
    i0 = min(tail_idx, last)  # por si last cae antes del tail_idx
    tt = t[i0:last + 1]
    cc = c[i0:last + 1]
    msk = (cc > 0) & np.isfinite(cc) & np.isfinite(tt)
    tt = tt[msk]
    cc = cc[msk]

    # 3) Necesitas puntos suficientes y variedad temporal
    if tt.size < 3 or np.allclose(tt, tt[0]):
        return 0.0

    slope, intercept = np.polyfit(tt, np.log(cc), 1)
    lamb = -slope
    if lamb <= 0 or not np.isfinite(lamb):
        return 0.0

    clast = float(cc[-1])
    tlast = float(tt[-1])
    if clast <= 0.0:
        return 0.0

    fact_m = math.factorial(m)
    s = 0.0
    for r in range(0, m + 1):
        s += fact_m / math.factorial(m - r) * (tlast ** (m - r)) / (lamb ** (r + 1))
        
    return float(clast * s)


def moment(
    t: Any,
    c: Any,
    *,
    moment_order: int = 0,
    tail: bool = True,
    tail_fraction: float = 0.75
):
    """Compute the moment of order m:
        M_m = ∫ t^m c(t) dt
    using LULD trapezoidal rule + optional exponential tail.

    If `t` and/or `c` are pint Quantities, returns a Quantity.

    moment_order:
        0 -> AUC
        1 -> AUMC
        2 -> 2nd time moment
        ...
    """
    t_is_q = is_quantity(t)
    c_is_q = is_quantity(c)

    t_arr = strip_units_array(t)
    c_arr = strip_units_array(c)
    
    t_arr, c_arr = _validate_time_conc(t_arr, c_arr) # assure 1D, t monotonic, and equal lenghts, Nan/Inf
    tail_fraction = _validate_tail_fraction(tail_fraction)

    m0 = _luld_segments(t_arr, c_arr, moment_order=moment_order)
    if tail:
        m_tail = _exp_tail(t_arr, c_arr, moment_order=moment_order, tail_fraction=tail_fraction)
        m0 += m_tail

    if t_is_q or c_is_q:
        qt = as_quantity(t, ureg.hour) if not t_is_q else t
        qc = as_quantity(c, ureg.mg/ureg.L) if not c_is_q else c
        # units: c * t^(m+1)
        return m0 * (qc.units * (qt.units ** (int(moment_order) + 1)))
    return float(m0)


def auc(
    t: Any,
    c: Any,
    *,
    tail: bool = True,
    tail_fraction: float = 0.75
):
    """Compute AUC using LULD trapezoidal rule + optional exponential tail.

    If `t` and/or `c` are pint Quantities, returns a Quantity.
    """
    return moment(t, c, moment_order=0, tail=tail, tail_fraction=tail_fraction)


def aumc(
    t: Any,
    c: Any,
    *,
    tail: bool = True,
    tail_fraction: float = 0.75
):
    """Compute AUMC using LULD trapezoidal rule + optional exponential tail.

    If `t` and/or `c` are pint Quantities, returns a Quantity.
    """
    return moment(t, c, moment_order=1, tail=tail, tail_fraction=tail_fraction)


def _validate_positive_scalar(x: Any, name: str) -> Any:
    x_num = float(strip_units_array(x))
    if not np.isfinite(x_num) or x_num <= 0.0:
        raise ValueError(f"{name} must be finite and > 0.")
    return x


def _validate_nonnegative_scalar(x: Any, name: str) -> Any:
    x_num = float(strip_units_array(x))
    if not np.isfinite(x_num) or x_num < 0.0:
        raise ValueError(f"{name} must be finite and >= 0.")
    return x


def _quantity_default_dose(dose: Any, concentration_or_auc: Any) -> Any:
    if is_quantity(dose):
        return dose
    if is_quantity(concentration_or_auc):
        return as_quantity(dose, ureg.mg)
    return dose


def _quantity_default_concentration(c: Any, dose: Any, context: Any | None = None) -> Any:
    if is_quantity(c):
        return c
    if is_quantity(dose) or is_quantity(context):
        return c * ureg.mg / ureg.L
    return c


def _relative_variation(values: list[Any], base: Any) -> float:
    if len(values) == 0:
        return float("nan")

    if is_quantity(base):
        base_num = float(base.magnitude)
        vals = np.asarray([float(v.to(base.units).magnitude) for v in values], dtype=float)
    else:
        base_num = float(base)
        vals = np.asarray([float(v) for v in values], dtype=float)

    vals = vals[np.isfinite(vals)]
    if vals.size == 0 or not np.isfinite(base_num):
        return float("nan")
    scale = max(abs(base_num), np.finfo(float).eps)
    return float((np.max(vals) - np.min(vals)) / scale)


def _terminal_tail_indices(t: np.ndarray, c: np.ndarray, tail_fraction: float) -> np.ndarray:
    tail_fraction = _validate_tail_fraction(tail_fraction)
    valid = (c > 0) & np.isfinite(c) & np.isfinite(t)
    if not np.any(valid):
        return np.array([], dtype=int)

    last = int(np.max(np.where(valid)[0]))
    i0 = min(int(tail_fraction * len(t)), last)
    idx = np.arange(i0, last + 1)
    return idx[valid[idx]]


def _moment_metric_sensitivity(
    t: Any,
    c: Any,
    dose: Any,
    metric_func,
    base: Any,
    *,
    leave_k: int,
    tail: bool,
    tail_fraction: float,
    t_inf: Any | None = None,
) -> float:
    if not tail:
        return float("nan")

    t_arr = strip_units_array(t)
    c_arr = strip_units_array(c)
    t_arr, c_arr = _validate_time_conc(t_arr, c_arr)
    idx = _terminal_tail_indices(t_arr, c_arr, tail_fraction)
    leave_k = int(leave_k)
    if leave_k <= 0:
        raise ValueError("sensitivity_k must be an integer >= 1.")
    if idx.size <= leave_k:
        return float("nan")

    values: list[Any] = []
    for drop in combinations(idx.tolist(), leave_k):
        mask = np.ones(t_arr.size, dtype=bool)
        mask[list(drop)] = False
        if np.count_nonzero(mask) < 2:
            continue
        try:
            if t_inf is None:
                values.append(
                    metric_func(
                        np.asarray(t)[mask] if not is_quantity(t) else t[mask],
                        np.asarray(c)[mask] if not is_quantity(c) else c[mask],
                        dose,
                        tail=tail,
                        tail_fraction=tail_fraction,
                    )
                )
            else:
                values.append(
                    metric_func(
                        np.asarray(t)[mask] if not is_quantity(t) else t[mask],
                        np.asarray(c)[mask] if not is_quantity(c) else c[mask],
                        dose,
                        t_inf=t_inf,
                        tail=tail,
                        tail_fraction=tail_fraction,
                    )[0]
                )
        except (ValueError, ZeroDivisionError, FloatingPointError):
            continue
    return _relative_variation(values, base)


def CL_moments(
    t: Any,
    c: Any,
    dose: Any,
    *,
    tail: bool = True,
    tail_fraction: float = 0.75,
    sensitivity_analysis: bool = False,
    sensitivity_k: int = 1,
):
    r"""Compute systemic clearance from moment-based AUC.

    The implemented definition is

        CL = Dose / AUC_inf.

    ``AUC_inf`` is always computed with :func:`moment` at ``moment_order=0`` and
    ``tail=True`` by default. This function deliberately does not expose the
    alternative finite-AUC clearance choices allowed by some PKNCA workflows.
    The input profile is assumed to be IV; extravascular profiles are not
    supported because ``Dose/AUC`` would estimate apparent clearance rather than
    systemic clearance when bioavailability is unknown.

    Unit behavior follows the rest of this module. If ``dose``, ``t``, or ``c``
    are pint Quantities, arithmetic is carried by pint and the result has units
    ``dose / (concentration * time)``. Mixed quantity and non-quantity inputs use
    the existing ``moment`` defaults for missing time/concentration units.
    """
    _validate_positive_scalar(dose, "dose")
    AUC_inf = moment(t, c, moment_order=0, tail=tail, tail_fraction=tail_fraction)
    if float(strip_units_array(AUC_inf)) <= 0.0 or not np.isfinite(float(strip_units_array(AUC_inf))):
        raise ValueError(f"AUC_inf must be finite and > 0. Got {AUC_inf}.")

    dose_eff = _quantity_default_dose(dose, AUC_inf)
    CL = dose_eff / AUC_inf
    if float(strip_units_array(CL)) <= 0.0 or not np.isfinite(float(strip_units_array(CL))):
        raise ValueError(f"Non-physical CL: {CL}.")

    if sensitivity_analysis:
        sensitivity = _moment_metric_sensitivity(
            t,
            c,
            dose,
            CL_moments,
            CL,
            leave_k=sensitivity_k,
            tail=tail,
            tail_fraction=tail_fraction,
        )
        return CL, sensitivity
    return CL


def Vss_moments(
    t: Any,
    c: Any,
    dose: Any,
    *,
    t_inf: Any = 0,
    tail: bool = True,
    tail_fraction: float = 0.75,
    sensitivity_analysis: bool = False,
    sensitivity_k: int = 1,
):
    r"""Compute IV steady-state volume of distribution from moments.

    The moment-based IV relation is

        Vss = CL * MRTsys

    with ``CL = Dose / AUC_inf`` and ``AUC_inf`` always computed using
    :func:`moment`. For IV bolus (``t_inf == 0``), ``MRTsys = AUMC_inf/AUC_inf``.
    For IV infusion (``t_inf > 0``), the input-duration correction used by
    standard NCA practice is applied:

        MRTsys = AUMC_inf/AUC_inf - t_inf/2.

    The identity ``CL * MRTsys`` assumes linear IV disposition and a central
    plasma concentration output. ``AUMC/AUC`` is the mean residence time of the
    measured concentration-time curve; for infusions it includes input time and
    must be corrected by half the infusion duration. Extravascular
    administration is not supported by this function.

    Unit behavior is pint-compatible. ``AUC_inf`` has units
    ``concentration*time``, ``AUMC_inf`` has units ``concentration*time**2``,
    ``MRTsys`` has units of time, ``CL`` has units ``dose/AUC_inf``, and ``Vss``
    has units ``CL*time``. No hidden unit conversion is performed beyond the
    existing ``moment`` defaults for missing time/concentration units.
    """
    _validate_positive_scalar(dose, "dose")
    _validate_nonnegative_scalar(t_inf, "t_inf")

    AUC_inf = moment(t, c, moment_order=0, tail=tail, tail_fraction=tail_fraction)
    AUMC_inf = moment(t, c, moment_order=1, tail=tail, tail_fraction=tail_fraction)
    if float(strip_units_array(AUC_inf)) <= 0.0 or not np.isfinite(float(strip_units_array(AUC_inf))):
        raise ValueError(f"AUC_inf must be finite and > 0. Got {AUC_inf}.")
    if float(strip_units_array(AUMC_inf)) <= 0.0 or not np.isfinite(float(strip_units_array(AUMC_inf))):
        raise ValueError(f"AUMC_inf must be finite and > 0. Got {AUMC_inf}.")

    MRTsys = AUMC_inf / AUC_inf
    if float(strip_units_array(t_inf)) > 0.0:
        if is_quantity(MRTsys) and not is_quantity(t_inf):
            t_inf = t_inf * MRTsys.units
        MRTsys = MRTsys - t_inf / 2.0
    if float(strip_units_array(MRTsys)) <= 0.0 or not np.isfinite(float(strip_units_array(MRTsys))):
        raise ValueError(f"MRTsys must be finite and > 0. Got {MRTsys}.")

    CL = CL_moments(t, c, dose, tail=tail, tail_fraction=tail_fraction)
    Vss = CL * MRTsys
    if float(strip_units_array(Vss)) <= 0.0 or not np.isfinite(float(strip_units_array(Vss))):
        raise ValueError(f"Non-physical Vss: {Vss}.")

    out = (Vss, AUC_inf, AUMC_inf, MRTsys, CL)
    if sensitivity_analysis:
        sensitivity = _moment_metric_sensitivity(
            t,
            c,
            dose,
            Vss_moments,
            Vss,
            leave_k=sensitivity_k,
            tail=tail,
            tail_fraction=tail_fraction,
            t_inf=t_inf,
        )
        return (*out, sensitivity)
    return out


def _linear_regression_log(t: np.ndarray, c: np.ndarray) -> tuple[float, float, float]:
    slope, intercept = np.polyfit(t, np.log(c), 1)
    y = np.log(c)
    y_hat = slope * t + intercept
    ss_res = float(np.sum((y - y_hat) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 if ss_tot <= np.finfo(float).eps else 1.0 - ss_res / ss_tot
    return float(slope), float(intercept), float(r2)


def _estimate_lambdaz(
    t: Any,
    c: Any,
    *,
    min_points: int = 3,
    r2_min: float = 0.8,
    require_monotonic: bool = True,
    eps: float = 1e-12,
) -> dict[str, Any]:
    t_has_units = is_quantity(t)
    c_has_units = is_quantity(c)
    t_arr = strip_units_array(t)
    c_arr = strip_units_array(c)
    t_arr, c_arr = _validate_time_conc(t_arr, c_arr)

    valid_idx = np.where((c_arr > 0.0) & np.isfinite(c_arr) & np.isfinite(t_arr))[0]
    if valid_idx.size < min_points:
        raise ValueError("Terminal lambda_z estimation requires at least min_points positive samples.")

    best: dict[str, Any] | None = None
    for start_pos in range(0, valid_idx.size - min_points + 1):
        idx = valid_idx[start_pos:]
        tt = t_arr[idx]
        cc = c_arr[idx]
        if require_monotonic and np.any(np.diff(cc) > eps):
            continue
        if np.unique(tt).size < min_points:
            continue
        slope, intercept, r2 = _linear_regression_log(tt, cc)
        lambdaz = -slope
        if not np.isfinite(lambdaz) or lambdaz <= eps:
            continue
        if not np.isfinite(r2) or r2 < r2_min:
            continue
        adj_r2 = 1.0 - (1.0 - r2) * (tt.size - 1) / max(tt.size - 2, 1)
        lambda_out = lambdaz / t.units if t_has_units else lambdaz
        cp_z0_out = math.exp(intercept) * c.units if c_has_units else math.exp(intercept)
        candidate = {
            "lambda_z": lambda_out,
            "lambda_z_num": lambdaz,
            "intercept": intercept,
            "cp_z0": cp_z0_out,
            "r2": r2,
            "adj_r2": float(adj_r2),
            "indices": idx,
        }
        if best is None:
            best = candidate
            continue
        if (candidate["adj_r2"], idx.size, -int(idx[0])) > (
            best["adj_r2"],
            best["indices"].size,
            -int(best["indices"][0]),
        ):
            best = candidate

    if best is None:
        raise ValueError(
            "Could not estimate a valid terminal lambda_z. Check positive terminal "
            "samples, monotonic decay, and regression quality."
        )
    return best


def _VCLz_from_terminal_fits(
    fit_iv: dict[str, Any],
    fit_ev: dict[str, Any],
    CL: Any,
    dose_ev: Any,
    *,
    bioavailability: float,
    eps: float,
    flipflop_rtol: float,
    max_iter: int,
) -> tuple[Any, Any, bool]:
    lambda_ev = fit_ev["lambda_z"]
    lambda_iv_num = float(fit_iv["lambda_z_num"])
    lambda_ev_num = float(fit_ev["lambda_z_num"])
    cp_z0_ev = _quantity_default_concentration(fit_ev["cp_z0"], dose_ev, CL)
    dose_ev_eff = _quantity_default_dose(dose_ev, cp_z0_ev)
    depot_to_plasma = float(bioavailability) * dose_ev_eff / cp_z0_ev

    CL_ref = CL
    CLz = CL
    no_flipflop = np.isclose(lambda_ev_num, lambda_iv_num, rtol=flipflop_rtol, atol=eps)
    if no_flipflop:
        Vz = CLz / lambda_ev
        if float(strip_units_array(Vz)) <= 0.0 or not np.isfinite(float(strip_units_array(Vz))):
            raise ValueError(f"Non-physical Vz: {Vz}.")
        return Vz, CLz, True
    if not (lambda_ev_num < lambda_iv_num):
        raise ValueError(
            "EV terminal slope is faster than IV terminal slope; the IV/EV terminal "
            "regime is not compatible with the VzDepotInside procedure."
        )

    flag = False
    last_CLz = CLz
    last_CLz_next = CLz
    for _ in range(int(max_iter)):
        Vz_current = CLz / lambda_ev - depot_to_plasma
        CLz_next = lambda_ev * Vz_current
        last_CLz = CLz
        last_CLz_next = CLz_next
        if float(strip_units_array(Vz_current)) <= 0.0 or float(strip_units_array(CLz_next)) <= 0.0:
            break
        diff = abs(float(strip_units_array(CLz_next - CLz)))
        if diff < eps:
            CLz = CLz_next
            flag = True
            break
        CLz = CLz_next

    if not flag:
        step_diff = abs(float(strip_units_array(last_CLz_next - last_CLz)))
        ref_diff = abs(float(strip_units_array(last_CLz_next - CL_ref)))
        if step_diff < ref_diff and float(strip_units_array(last_CLz_next)) > 0.0:
            CLz = last_CLz_next
        else:
            CLz = CL_ref

    Vz = CLz / lambda_ev - depot_to_plasma
    if float(strip_units_array(Vz)) <= 0.0 or not np.isfinite(float(strip_units_array(Vz))):
        raise ValueError(f"Non-physical Vz: {Vz}.")
    if float(strip_units_array(CLz)) <= 0.0 or not np.isfinite(float(strip_units_array(CLz))):
        raise ValueError(f"Non-physical CLz: {CLz}.")
    return Vz, CLz, flag


def _terminal_leave_k_fits(
    t: Any,
    c: Any,
    base_fit: dict[str, Any],
    *,
    leave_k: int,
    min_points: int,
    r2_min: float,
    require_monotonic: bool,
    eps: float,
) -> list[dict[str, Any]]:
    t_has_units = is_quantity(t)
    c_has_units = is_quantity(c)
    t_arr = strip_units_array(t)
    c_arr = strip_units_array(c)
    idx = np.asarray(base_fit["indices"], dtype=int)
    if idx.size <= leave_k:
        return []
    fits: list[dict[str, Any]] = []
    for drop in combinations(idx.tolist(), leave_k):
        keep = np.array([ii for ii in idx.tolist() if ii not in drop], dtype=int)
        if keep.size < min_points:
            continue
        tt = t_arr[keep]
        cc = c_arr[keep]
        if require_monotonic and np.any(np.diff(cc) > eps):
            continue
        try:
            slope, intercept, r2 = _linear_regression_log(tt, cc)
        except (ValueError, FloatingPointError):
            continue
        lambdaz = -slope
        if lambdaz <= eps or not np.isfinite(lambdaz) or r2 < r2_min:
            continue
        lambda_out = lambdaz / t.units if t_has_units else lambdaz
        cp_z0_out = math.exp(intercept) * c.units if c_has_units else math.exp(intercept)
        fits.append(
            {
                "lambda_z": lambda_out,
                "lambda_z_num": lambdaz,
                "intercept": intercept,
                "cp_z0": cp_z0_out,
                "r2": r2,
                "adj_r2": r2,
                "indices": keep,
            }
        )
    return fits


def VCLz_moments(
    t_iv: Any,
    c_iv: Any,
    t_ev: Any,
    c_ev: Any,
    dose_iv: Any,
    dose_ev: Any | None = None,
    *,
    tail: bool = True,
    tail_fraction: float = 0.75,
    bioavailability: float = 1.0,
    min_terminal_points: int = 3,
    r2_min: float = 0.8,
    require_monotonic_terminal: bool = True,
    eps: float = 1e-10,
    flipflop_rtol: float = 0.05,
    max_iter: int = 100,
    sensitivity_analysis: bool = False,
    sensitivity_k: int = 1,
):
    r"""Compute terminal volume ``Vz`` and terminal clearance ``CLz`` from IV/EV profiles.

    This sampled-profile implementation follows the five-step procedure for the
    CybSimPKMetrics depot-inside formulation:

    1. Estimate ``lambda_z`` for IV and EV profiles by terminal suffix selection
       and log-linear regression, with minimum-points, monotonic-decay, and R2
       validation.
    2. Compute ``c_p,z(0)`` as ``exp(intercept)`` from the terminal regression.
    3. For impulse input to depot only, compute the depot-to-plasma ratio as
       ``dose_ev / c_p,z_EV(0)``.
    4. Iterate ``CLz`` from ``CL_moments(t_iv, c_iv, dose_iv)`` using
       ``CLz[n+1] = lambda_z_EV * Vz[n]``.
    5. Return ``Vz = CLz/lambda_z_EV`` when no flip-flop is detected, or
       ``Vz = CLz/lambda_z_EV - F*dose_ev/c_p,z_EV(0)`` in flip-flop.

    The EV profile is restricted to an impulse input to a depot. Other
    extravascular input shapes, unknown bioavailability, and mixed IV/EV
    semantics are not inferred; ``bioavailability`` is the explicit ``F`` term
    in equation ``{e:VzDepotInside}`` and defaults to 1. Pint quantities are
    preserved through ``CL/lambda`` and ``dose/concentration`` arithmetic. If
    the time inputs are pint Quantities, lambda estimates carry reciprocal time
    units; otherwise the reciprocal unit is the caller's numeric time scale.
    """
    _validate_positive_scalar(dose_iv, "dose_iv")
    dose_ev = dose_iv if dose_ev is None else dose_ev
    _validate_positive_scalar(dose_ev, "dose_ev")
    bioavailability = float(bioavailability)
    if not np.isfinite(bioavailability) or bioavailability < 0.0:
        raise ValueError("bioavailability must be finite and >= 0.")
    if int(max_iter) <= 0:
        raise ValueError("max_iter must be an integer >= 1.")

    fit_iv = _estimate_lambdaz(
        t_iv,
        c_iv,
        min_points=min_terminal_points,
        r2_min=r2_min,
        require_monotonic=require_monotonic_terminal,
        eps=eps,
    )
    fit_ev = _estimate_lambdaz(
        t_ev,
        c_ev,
        min_points=min_terminal_points,
        r2_min=r2_min,
        require_monotonic=require_monotonic_terminal,
        eps=eps,
    )
    CL = CL_moments(t_iv, c_iv, dose_iv, tail=tail, tail_fraction=tail_fraction)
    Vz, CLz, flag = _VCLz_from_terminal_fits(
        fit_iv,
        fit_ev,
        CL,
        dose_ev,
        bioavailability=bioavailability,
        eps=eps,
        flipflop_rtol=flipflop_rtol,
        max_iter=max_iter,
    )

    if sensitivity_analysis:
        leave_k = int(sensitivity_k)
        if leave_k <= 0:
            raise ValueError("sensitivity_k must be an integer >= 1.")
        iv_fits = _terminal_leave_k_fits(
            t_iv,
            c_iv,
            fit_iv,
            leave_k=leave_k,
            min_points=min_terminal_points,
            r2_min=r2_min,
            require_monotonic=require_monotonic_terminal,
            eps=eps,
        )
        ev_fits = _terminal_leave_k_fits(
            t_ev,
            c_ev,
            fit_ev,
            leave_k=leave_k,
            min_points=min_terminal_points,
            r2_min=r2_min,
            require_monotonic=require_monotonic_terminal,
            eps=eps,
        )
        vz_values: list[Any] = []
        clz_values: list[Any] = []
        for iv_fit in iv_fits:
            for ev_fit in ev_fits:
                try:
                    vz_i, clz_i, _ = _VCLz_from_terminal_fits(
                        iv_fit,
                        ev_fit,
                        CL,
                        dose_ev,
                        bioavailability=bioavailability,
                        eps=eps,
                        flipflop_rtol=flipflop_rtol,
                        max_iter=max_iter,
                    )
                except (ValueError, ZeroDivisionError, FloatingPointError):
                    continue
                vz_values.append(vz_i)
                clz_values.append(clz_i)
        sensitivity = {
            "Vz": _relative_variation(vz_values, Vz),
            "CLz": _relative_variation(clz_values, CLz),
        }
        return Vz, CLz, flag, sensitivity
    return Vz, CLz, flag

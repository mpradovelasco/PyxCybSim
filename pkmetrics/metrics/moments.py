"""
metrics.moments
Moment-based NCA utilities (AUC, AUMC), compatible with typical PKMetrics examples.

Implements a LULD-style (linear-up/log-down) trapezoidal rule, plus optional exponential tail
estimated from the last fraction of samples (log-linear regression on the tail).

Extended:
- Compute only the requested moment order m (0=AUC, 1=AUMC, 2=∫t^2 c(t)dt, ...)
- Tail correction is computed only for the requested moment order.
"""
from __future__ import annotations
from typing import Any
import math
import numpy as np

from pkmetrics.ownSetting.units import strip_units_array, is_quantity, as_quantity, ureg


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

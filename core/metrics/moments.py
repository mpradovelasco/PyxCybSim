"""
core.metrics.moments
====================

Moment-based non-compartmental analysis (NCA) utilities for sampled
concentration-time profiles.

The module computes sampled moments

    M_m = int_0^infty t^m c(t) dt,  m = 0, 1, 2, ...

where M_0 is AUC and M_1 is AUMC. The finite sampled interval is integrated
with a linear-up/log-down (LULD) rule, and the optional terminal contribution is
estimated by log-linear regression of the terminal positive samples. This follows
the NCA logic summarized in CybSimPKMetrics, Section S1.3: AUC is formed from
sampled LULD intervals plus clast/lambda_z, AUMC is the corresponding first time
moment, MRT is AUMC/AUC, CL = Dose/AUC_IV, and the IV relation Vss = CL*MRTsys
is used only under the assumptions stated below.

Layer scope
-----------
This module belongs to the metrics layer. It does not define models, compile
dosing events, or run simulations. It operates on already sampled time and
concentration arrays, optionally carrying pint units.

Important assumptions
---------------------
- ``t`` is strictly increasing and finite.
- ``c`` is finite; non-positive values are tolerated in segment integration but
  cannot be used for log-linear terminal fitting.
- ``CL_moments`` and ``Vss_moments`` are IV moment estimators. For
  extravascular data, Dose/AUC estimates apparent clearance unless
  bioavailability is explicitly handled elsewhere.
- ``VCLz_moments`` is restricted to paired IV/EV profiles where the EV profile
  represents impulse input to a first-order depot and bioavailability is
  supplied explicitly.
"""
from __future__ import annotations
import math
from itertools import combinations
from typing import Any

import numpy as np

from core.ownSetting.units import as_quantity, is_quantity, strip_units_array, ureg


def _validate_time_conc(t: np.ndarray, c: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Normalize and validate a sampled concentration-time profile.

    Parameters
    ----------
    t, c:
        Arrays or array-like objects already stripped of units. They are converted
        to one-dimensional ``float`` arrays with matching length.

    Returns
    -------
    tuple[np.ndarray, np.ndarray]
        The validated flattened time and concentration arrays.

    Raises
    ------
    ValueError
        If lengths differ, fewer than two samples are supplied, a value is
        non-finite, or ``t`` is not strictly increasing.

    Examples
    --------
    >>> _validate_time_conc([0, 1, 2], [10, 7, 3])
    (array([0., 1., 2.]), array([10.,  7.,  3.]))
    """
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
    """Validate the terminal-tail start fraction.

    ``tail_fraction`` is interpreted as a position in the complete sample array:
    ``int(tail_fraction * n)`` is the first candidate terminal index before final
    filtering to positive concentrations. The value must be strictly between 0 and
    1 so the terminal window is a suffix of the profile.

    Examples
    --------
    >>> _validate_tail_fraction(0.75)
    0.75
    """
    tail_fraction = float(tail_fraction)
    if not (0.0 < tail_fraction < 1.0):
        raise ValueError("tail_fraction must satisfy 0 < tail_fraction < 1.")
    return tail_fraction

def _poly_int_linear(alpha: float, beta: float, t0: float, t1: float, m: int) -> float:
    """Integrate a polynomial-weighted linear concentration segment exactly.

    Computes

        int_{t0}^{t1} t^m (alpha + beta t) dt

    for integer ``m >= 0``. This is the exact contribution used by the LULD rule on
    linear-up segments, flat segments, and segments where log-linear interpolation is
    not admissible because at least one endpoint is non-positive.

    Examples
    --------
    >>> _poly_int_linear(alpha=2.0, beta=0.0, t0=0.0, t1=3.0, m=0)
    6.0
    >>> _poly_int_linear(alpha=2.0, beta=0.0, t0=0.0, t1=3.0, m=1)
    9.0
    """
    return (
        alpha * (t1 ** (m + 1) - t0 ** (m + 1)) / (m + 1)
        + beta * (t1 ** (m + 2) - t0 ** (m + 2)) / (m + 2)
    )


def _F_exp_poly(t: float, k: float, m: int) -> float:
    """Return an antiderivative for polynomial-weighted exponential decay.

    For integer ``m >= 0`` and ``k != 0``, this helper evaluates

        F_m(t) = -exp(-k t) * sum_{r=0}^m m!/(m-r)! * t^(m-r)/k^(r+1),

    so that ``F_m(t1) - F_m(t0)`` equals ``int_{t0}^{t1} t^m exp(-k t) dt``. It is
    used internally for exact log-linear-down segment moments.

    Examples
    --------
    >>> round(_F_exp_poly(1.0, k=2.0, m=0) - _F_exp_poly(0.0, k=2.0, m=0), 6)
    0.432332
    """
    fact_m = math.factorial(m)
    s = 0.0
    for r in range(0, m + 1):
        s += fact_m / math.factorial(m - r) * (t ** (m - r)) / (k ** (r + 1))
    return -math.exp(-k * t) * s


def _segment_moment_luld(t0: float, c0: float, t1: float, c1: float, m: int) -> float:
    """Compute one LULD segment contribution to a sampled moment.

    The returned value is

        int_{t0}^{t1} t^m c(t) dt.

    Interpolation policy
    --------------------
    - If ``c1 >= c0`` or either endpoint is non-positive, the segment is integrated
      as a straight line.
    - If ``0 < c1 < c0``, the segment is integrated as log-linear decay,
      ``c(t) = c0 exp[-k(t-t0)]``.
    - If both endpoints are non-positive, the contribution is set to zero as a
      robust NCA default for noisy or BLQ-like samples.

    This generalizes the standard LULD AUC rule to arbitrary integer moments.

    Examples
    --------
    >>> _segment_moment_luld(0.0, 1.0, 1.0, 2.0, 0)  # linear-up trapezoid
    1.5
    >>> round(_segment_moment_luld(0.0, 2.0, 1.0, 1.0, 0), 6)  # log-down
    1.442695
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
    """Integrate the requested moment over the observed sampling interval.

    This function computes only the finite-interval part

        M_m,seg = sum_i int_{t_i}^{t_{i+1}} t^m c_i(t) dt,

    using :func:`_segment_moment_luld`. It deliberately does not add a terminal
    tail. Use :func:`moment` for the public AUC/AUMC-style interface.

    Examples
    --------
    >>> t = np.array([0.0, 1.0, 2.0])
    >>> c = np.array([1.0, 2.0, 1.0])
    >>> _luld_segments(t, c, moment_order=0) > 0
    True
    """
    m = int(moment_order)
    if m < 0 or m != moment_order:
        raise ValueError("moment_order must be an integer >= 0.")

    mm = 0.0
    for i in range(len(t) - 1):
        mm += _segment_moment_luld(float(t[i]), float(c[i]), float(t[i + 1]), float(c[i + 1]), m)
    return float(mm)


def _exp_tail(t: np.ndarray, c: np.ndarray, moment_order: int = 0, tail_fraction: float = 0.75) -> float:
    """Estimate the exponential terminal contribution to one moment.

    The terminal phase is selected as the positive finite suffix beginning at
    ``int(tail_fraction * len(t))`` and ending at the last positive concentration.
    A log-linear regression of ``log(c)`` against time gives ``lambda_z = -slope``.
    If fewer than three usable terminal points exist, or the fitted slope is not
    negative, the tail contribution is zero.

    For integer ``m >= 0`` the closed-form correction is

        tail_m = c_last * sum_{r=0}^m m!/(m-r)! * t_last^(m-r)/lambda_z^(r+1).

    For ``m = 0`` this reduces to the usual NCA ``c_last/lambda_z`` tail term
    (CybSimPKMetrics Eq. 363). For ``m = 1`` it gives the corresponding AUMC tail.

    Examples
    --------
    >>> t = np.array([0.0, 1.0, 2.0, 3.0])
    >>> c = np.exp(-0.5 * t)
    >>> round(_exp_tail(t, c, moment_order=0, tail_fraction=0.25), 6)
    0.44626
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
    """Compute a sampled concentration moment with optional terminal tail.

    The computed quantity is

        M_m = int t^m c(t) dt,

    where ``moment_order=m`` is a non-negative integer. ``m=0`` is AUC and ``m=1``
    is AUMC. The observed interval is integrated with the module's LULD rule. If
    ``tail=True``, an exponential terminal correction is added for the same moment
    order using :func:`_exp_tail`.

    Parameters
    ----------
    t, c:
        Time and concentration samples. They may be numeric arrays or pint
        Quantities. ``t`` must be strictly increasing. ``c`` must be finite.
    moment_order:
        Non-negative integer moment order. Use 0 for AUC, 1 for AUMC, 2 for the
        second raw time moment, etc.
    tail:
        If True, add the fitted terminal contribution from the last positive phase.
    tail_fraction:
        Fractional index at which the candidate terminal suffix begins.

    Returns
    -------
    float or pint.Quantity
        Numeric moment if both inputs are unitless. If either input carries pint
        units, the result has units ``concentration * time**(m+1)``. If only one
        input carries units, default units are assigned to the other input through
        ``as_quantity``: hour for time and mg/L for concentration.

    Examples
    --------
    >>> t = np.array([0.0, 1.0, 2.0])
    >>> c = np.array([0.0, 2.0, 1.0])
    >>> auc0 = moment(t, c, moment_order=0, tail=False)
    >>> auc0 > 0
    True

    >>> tq = np.array([0.0, 1.0, 2.0]) * ureg.hour
    >>> cq = np.array([0.0, 2.0, 1.0]) * ureg.mg / ureg.L
    >>> moment(tq, cq, moment_order=1, tail=False).units
    <Unit('hour ** 2 * milligram / liter')>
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
    """Compute AUC from sampled concentration-time data.

    This is a thin wrapper around ``moment(t, c, moment_order=0, ...)``. It uses
    LULD integration over the observed interval and, by default, adds the
    log-linear terminal tail. The calculation corresponds to the NCA AUC structure
    ``AUC_0-inf = AUC_0-tlast + c_last/lambda_z`` when the tail fit is valid.

    Examples
    --------
    >>> auc([0, 1, 2], [0, 2, 1], tail=False) > 0
    True
    >>> auc(np.array([0, 1, 2]) * ureg.hour,
    ...     np.array([0, 2, 1]) * ureg.mg / ureg.L,
    ...     tail=False).units
    <Unit('hour * milligram / liter')>
    """
    return moment(t, c, moment_order=0, tail=tail, tail_fraction=tail_fraction)


def aumc(
    t: Any,
    c: Any,
    *,
    tail: bool = True,
    tail_fraction: float = 0.75
):
    """Compute AUMC from sampled concentration-time data.

    This is a thin wrapper around ``moment(t, c, moment_order=1, ...)``. The result
    is the first raw time moment of the concentration profile,

        AUMC = int t c(t) dt,

    with the same LULD and optional terminal-tail policy used by :func:`auc`.

    Examples
    --------
    >>> aumc([0, 1, 2], [0, 2, 1], tail=False) > 0
    True
    """
    return moment(t, c, moment_order=1, tail=tail, tail_fraction=tail_fraction)


def _validate_positive_scalar(x: Any, name: str) -> Any:
    """Validate that a scalar-like value is finite and strictly positive.

    The value may be numeric or a pint Quantity. Only its magnitude is tested; the
    original object is returned unchanged so unit information is preserved by the
    caller.

    Examples
    --------
    >>> _validate_positive_scalar(1.0, "dose")
    1.0
    """
    x_num = float(strip_units_array(x))
    if not np.isfinite(x_num) or x_num <= 0.0:
        raise ValueError(f"{name} must be finite and > 0.")
    return x


def _validate_nonnegative_scalar(x: Any, name: str) -> Any:
    """Validate that a scalar-like value is finite and non-negative.

    The value may be numeric or a pint Quantity. Only its magnitude is tested; the
    original object is returned unchanged.

    Examples
    --------
    >>> _validate_nonnegative_scalar(0.0, "t_inf")
    0.0
    """
    x_num = float(strip_units_array(x))
    if not np.isfinite(x_num) or x_num < 0.0:
        raise ValueError(f"{name} must be finite and >= 0.")
    return x


def _quantity_default_dose(dose: Any, concentration_or_auc: Any) -> Any:
    """Attach a default dose unit when another operand already has units.

    If ``dose`` is unitless but ``concentration_or_auc`` is a pint Quantity, the
    dose is interpreted as milligrams. This preserves backward-compatible unit
    behavior for mixed inputs without changing fully numeric workflows.

    Examples
    --------
    >>> _quantity_default_dose(10, 2 * ureg.mg / ureg.L).units
    <Unit('milligram')>
    """
    if is_quantity(dose):
        return dose
    if is_quantity(concentration_or_auc):
        return as_quantity(dose, ureg.mg)
    return dose


def _quantity_default_concentration(c: Any, dose: Any, context: Any | None = None) -> Any:
    """Attach a default concentration unit when unit context requires it.

    If ``c`` is unitless but either ``dose`` or ``context`` carries pint units, ``c``
    is interpreted as mg/L. This is used for terminal intercept-derived
    concentrations before ratios such as ``dose/cp_z0`` are formed.

    Examples
    --------
    >>> _quantity_default_concentration(1.2, 10 * ureg.mg).units
    <Unit('milligram / liter')>
    """
    if is_quantity(c):
        return c
    if is_quantity(dose) or is_quantity(context):
        return c * ureg.mg / ureg.L
    return c


def _relative_variation(values: list[Any], base: Any) -> float:
    """Compute relative spread of sensitivity-analysis recalculations.

    The returned value is

        (max(values) - min(values)) / max(abs(base), eps).

    Quantity values are first converted to the units of ``base``. Non-finite
    candidate values are ignored. If no valid candidates remain, ``nan`` is
    returned.

    Examples
    --------
    >>> _relative_variation([9.0, 11.0], 10.0)
    0.2
    """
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


def _validate_bioavailability(F: Any, name: str = "bioavailability") -> float:
    """Validate bioavailability and return as a plain float.

    Accepts plain numeric values and dimensionless pint Quantities.
    The value must be finite and strictly positive.

    Examples
    --------
    >>> _validate_bioavailability(0.7)
    0.7
    """
    try:
        F_val = float(strip_units_array(F))
    except (TypeError, ValueError) as exc:
        raise TypeError(
            f"{name} must be a numeric value (or a dimensionless pint Quantity), "
            f"got {type(F).__name__}."
        ) from exc
    if not np.isfinite(F_val) or F_val <= 0.0:
        raise ValueError(
            f"{name} must be finite and > 0 (got {F_val}). "
            "Use bioavailability=1.0 for IV profiles or when F is unknown."
        )
    return F_val


def _terminal_tail_indices(t: np.ndarray, c: np.ndarray, tail_fraction: float) -> np.ndarray:
    """Return positive finite indices used as the candidate terminal suffix.

    The suffix starts at ``int(tail_fraction * len(t))`` but is clipped so it cannot
    begin after the last positive concentration. Only indices with positive finite
    concentrations and finite times are returned.

    Examples
    --------
    >>> _terminal_tail_indices(np.array([0, 1, 2]), np.array([3.0, 2.0, 0.0]), 0.5)
    array([1])
    """
    tail_fraction = _validate_tail_fraction(tail_fraction)
    valid = (c > 0) & np.isfinite(c) & np.isfinite(t)
    if not np.any(valid):
        return np.array([], dtype=int)

    last = int(np.max(np.where(valid)[0]))
    i0 = min(int(tail_fraction * len(t)), last)
    idx = np.arange(i0, last + 1)
    return idx[valid[idx]]


def _prepare_iv_bolus_profile(
    t: Any, c: Any, *, iv_bolus: bool
) -> tuple[Any, Any]:
    """Return local copies of (t, c) with the t\u22480 bolus point excluded when requested.

    For IV bolus NCA moment calculations the concentration sample at t=0 represents
    the instantaneous post-dose discontinuity. Including it as an ordinary trapezoidal
    endpoint can bias the first LULD segment because log-linear interpolation between
    a very high t=0 value and the first post-dose sample may underestimate the area
    under multi-compartmental profiles. PKNCA uses a convention consistent with
    excluding this discontinuity from moment integration.

    Parameters
    ----------
    t, c:
        Time and concentration samples. May be pint Quantities or plain arrays.
        The function assumes these arrays have already been validated (strictly
        increasing t, finite values) by the calling function.
    iv_bolus:
        If True and the first sampling time is numerically close to 0, that sample
        is excluded from the returned arrays. If False, or if the first time is
        not near 0, (t, c) are returned unchanged.

    Returns
    -------
    tuple[Any, Any]
        Filtered (t_out, c_out). Pint units are preserved when present. The
        returned objects are sliced local references; the originals are not mutated.

    Raises
    ------
    ValueError
        If fewer than 2 samples remain after excluding t\u22480.

    Notes
    -----
    EV profiles should not use ``iv_bolus=True``. A t=0 sample with c=0 in an EV
    profile is a valid pre-dose observation and must not be excluded by this helper.
    """
    if not iv_bolus:
        return t, c

    t_arr = strip_units_array(t)
    if not np.isclose(float(t_arr.ravel()[0]), 0.0):
        return t, c  # first time is not near zero; nothing to exclude

    n = int(t_arr.ravel().size)
    if n < 3:
        raise ValueError(
            "iv_bolus=True: excluding t\u22480 would leave fewer than 2 samples. "
            "Provide at least 3 samples including the t=0 bolus point."
        )

    if is_quantity(t):
        return t[1:], c[1:]
    return (
        np.asarray(t, dtype=float).ravel()[1:],
        np.asarray(c, dtype=float).ravel()[1:],
    )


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
    **extra_kwargs: Any,
) -> float:
    """Leave-k-out sensitivity analysis for moment-derived metrics.

    The function drops every combination of ``leave_k`` points from the selected
    terminal suffix, recomputes ``metric_func``, and returns the relative spread of
    the successful recalculations around ``base``. It is intentionally conservative:
    failed recalculations are skipped and ``nan`` is returned when no meaningful
    tail perturbation is possible.

    For ``Vss_moments`` the metric function returns a tuple and only the first item
    (``Vss``) is used; for ``CL_moments`` the scalar result is used directly.

    Additional keyword arguments in ``extra_kwargs`` (e.g. ``bioavailability``) are
    forwarded to ``metric_func`` in every perturbation call.

    Examples
    --------
    >>> _moment_metric_sensitivity([0, 1, 2, 3],
    ...                            [4, 2, 1, 0.5],
    ...                            10.0,
    ...                            CL_moments,
    ...                            10.0,
    ...                            leave_k=1,
    ...                            tail=True,
    ...                            tail_fraction=0.25) >= 0
    True
    """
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
                        **extra_kwargs,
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
                        **extra_kwargs,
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
    bioavailability: Any = 1.0,
    sensitivity_analysis: bool = False,
    sensitivity_k: int = 1,
    iv_bolus: bool = False,
):
    r"""Compute systemic clearance from moment-based AUC.

    The implemented estimator is

        CL = F * Dose / AUC_inf,

    where ``F`` is the bioavailability (default 1.0 for IV profiles).

    ``AUC_inf`` is computed by :func:`moment` with ``moment_order=0`` and the
    requested terminal-tail policy.

    Ordinary LULD integration treats every sample as an endpoint of a continuous
    concentration-time segment. For IV bolus simulations or observations the sample
    at t = 0 represents the instantaneous post-dose plasma concentration -- a
    discontinuity arising from the bolus, not a point on the continuous post-dose
    decay curve. Including it as an ordinary trapezoidal endpoint can bias the first
    LULD segment and propagate to AUC and therefore CL. Use ``iv_bolus=True`` to
    exclude this point consistently with PKNCA NCA convention.

    Parameters
    ----------
    t, c:
        Concentration-time profile.
    dose:
        Administered dose. May be numeric or a pint Quantity.
    tail, tail_fraction:
        Passed to :func:`moment` for ``AUC_inf``.
    bioavailability:
        Systemic bioavailability fraction ``F``. Must be finite and > 0.
        Defaults to 1.0 (IV or unknown). For extravascular profiles, supply
        the independently known ``F`` to obtain true systemic CL instead of
        apparent clearance CL/F.
    sensitivity_analysis:
        If True, return a leave-k-out terminal-tail sensitivity index alongside
        CL. The index is a relative spread measure computed by systematically
        removing groups of ``sensitivity_k`` terminal-tail points and recomputing
        CL for each perturbed profile::

            sensitivity = (max(CL_perturbed) - min(CL_perturbed)) / CL_base.

        A high sensitivity index indicates that CL depends strongly on the
        specific terminal-tail points selected, which may signal an insufficient
        sampling horizon, a poorly fitted terminal phase, or a ``tail_fraction``
        that includes non-terminal samples. In that case, review ``tail_fraction``
        or extend the observation period.

        The ``iv_bolus`` filter is applied consistently inside every perturbed
        CL computation.
    sensitivity_k:
        Number of terminal-tail points removed in each sensitivity perturbation.
    iv_bolus:
        If True, the first sample at t \u2248 0 is excluded before AUC integration.

        Use this for IV bolus simulations or observations where ``t[0] \u2248 0``
        represents the instantaneous post-dose plasma concentration. For
        multi-compartmental profiles the LULD log-linear approximation of the
        steep initial distribution segment can underestimate the true area,
        biasing CL upward. Excluding t=0 is consistent with PKNCA NCA convention
        for IV bolus data.

        Leave ``False`` (default) for:

        - EV profiles (t=0 with c=0 is a valid pre-dose observation);
        - IV infusion profiles;
        - profiles where the first sample is not at t = 0;
        - backward-compatible calls.

        Requires at least 3 samples in (t, c) so that 2 remain after exclusion.

    Returns
    -------
    CL or (CL, sensitivity)
        Clearance, optionally with a dimensionless relative sensitivity measure.

    Examples
    --------
    >>> t = np.array([0, 1, 2, 3], dtype=float)
    >>> c = np.array([8.0, 4.0, 2.0, 1.0])
    >>> CL_moments(t, c, dose=100.0, tail=False) > 0
    True

    >>> tq = t * ureg.hour
    >>> cq = c * ureg.mg / ureg.L
    >>> CL_moments(tq, cq, 100 * ureg.mg, tail=False).units
    <Unit('liter / hour')>

    >>> # IV bolus: exclude t=0 discontinuity
    >>> CL_moments(t, c, dose=100.0, tail=False, iv_bolus=True) > 0
    True
    """
    _validate_positive_scalar(dose, "dose")
    _F = _validate_bioavailability(bioavailability)
    t_m, c_m = _prepare_iv_bolus_profile(t, c, iv_bolus=iv_bolus)
    AUC_inf = moment(t_m, c_m, moment_order=0, tail=tail, tail_fraction=tail_fraction)
    if float(strip_units_array(AUC_inf)) <= 0.0 or not np.isfinite(float(strip_units_array(AUC_inf))):
        raise ValueError(f"AUC_inf must be finite and > 0. Got {AUC_inf}.")

    dose_eff = _quantity_default_dose(dose, AUC_inf)
    CL = (_F * dose_eff) / AUC_inf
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
            bioavailability=bioavailability,
            iv_bolus=iv_bolus,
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
    bioavailability: Any = 1.0,
    sensitivity_analysis: bool = False,
    sensitivity_k: int = 1,
    iv_bolus: bool = False,
):
    r"""Compute IV steady-state volume of distribution from sampled moments.

    The estimator uses the NCA moment identity

        Vss = CL * MRTsys,

    with ``CL = Dose/AUC_inf``. For an IV bolus, ``MRTsys = AUMC_inf/AUC_inf``. For
    an IV infusion of duration ``t_inf``, the input-duration term is removed:

        MRTsys = AUMC_inf/AUC_inf - t_inf/2.

    This correction follows the LTI decomposition of MRT into system and input
    terms. The identity is valid here only for IV administration under the usual
    central plasma concentration interpretation and the assumptions discussed in
    CybSimPKMetrics Section S1.3.2.

    Ordinary LULD integration treats every sample as an endpoint of a continuous
    concentration-time segment. For IV bolus simulations or observations the sample
    at t = 0 represents the instantaneous post-dose plasma concentration -- a
    discontinuity that is not part of the continuous post-dose decay curve. Including
    it as an ordinary trapezoidal endpoint biases both AUC and AUMC, and therefore
    Vss. Use ``iv_bolus=True`` to exclude this point from both moment integrals
    consistently with PKNCA NCA convention.

    Parameters
    ----------
    t, c:
        IV concentration-time profile.
    dose:
        Administered IV dose.
    t_inf:
        Infusion duration. Use zero for IV bolus.
    tail, tail_fraction:
        Passed to :func:`moment` for AUC and AUMC.
    bioavailability:
        Bioavailability passed to :func:`CL_moments`.
    sensitivity_analysis:
        If True, append a leave-k-out terminal-tail sensitivity index for ``Vss``.
        The index measures the relative spread of Vss estimates obtained by
        systematically removing groups of ``sensitivity_k`` terminal-tail points.
        A high sensitivity index signals dependence on terminal-tail selection
        and should trigger review of ``tail_fraction`` or the sampling horizon.
        The ``iv_bolus`` filter is applied consistently inside every perturbed
        Vss computation.
    sensitivity_k:
        Number of terminal-tail points removed in each sensitivity perturbation.
    iv_bolus:
        If True, the first sample at t approx 0 is excluded before both AUC and AUMC
        integration. Both moment integrals use the same filtered profile so that
        their ratio MRTsys = AUMC/AUC remains internally consistent.

        Use this for IV bolus simulations or observations where ``t[0] approx 0``
        represents the instantaneous post-dose concentration discontinuity.
        Leave ``False`` (default) for EV profiles, IV infusion profiles, profiles
        where the first sample is not at t = 0, or backward-compatible calls.

        Requires at least 3 samples in (t, c) so that 2 remain after exclusion.

    Returns
    -------
    tuple
        ``(Vss, AUC_inf, AUMC_inf, MRTsys, CL)``. If sensitivity is requested,
        returns ``(Vss, AUC_inf, AUMC_inf, MRTsys, CL, sensitivity)``.

    Examples
    --------
    >>> t = np.array([0, 1, 2, 3], dtype=float)
    >>> c = np.array([8.0, 4.0, 2.0, 1.0])
    >>> Vss, AUC_inf, AUMC_inf, MRTsys, CL = Vss_moments(t, c, 100.0, tail=False)
    >>> Vss > 0 and MRTsys > 0 and CL > 0
    True

    >>> Vss_q, *_ = Vss_moments(t * ureg.hour,
    ...                         c * ureg.mg / ureg.L,
    ...                         100 * ureg.mg,
    ...                         tail=False)
    >>> Vss_q.units
    <Unit('liter')>

    >>> # IV bolus: exclude t=0 discontinuity from both AUC and AUMC
    >>> Vss_b, *_ = Vss_moments(t, c, 100.0, tail=False, iv_bolus=True)
    >>> Vss_b > 0
    True
    """
    _validate_positive_scalar(dose, "dose")
    _validate_nonnegative_scalar(t_inf, "t_inf")
    t_m, c_m = _prepare_iv_bolus_profile(t, c, iv_bolus=iv_bolus)

    AUC_inf = moment(t_m, c_m, moment_order=0, tail=tail, tail_fraction=tail_fraction)
    AUMC_inf = moment(t_m, c_m, moment_order=1, tail=tail, tail_fraction=tail_fraction)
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

    # CL is computed from the already-filtered profile; iv_bolus=False avoids
    # double-filtering (t_m does not contain t=0 when iv_bolus was True).
    CL = CL_moments(
        t_m, c_m, dose,
        tail=tail, tail_fraction=tail_fraction,
        bioavailability=bioavailability,
        iv_bolus=False,
    )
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
            bioavailability=bioavailability,
            iv_bolus=iv_bolus,
        )
        return (*out, sensitivity)
    return out


def _linear_regression_log(t: np.ndarray, c: np.ndarray) -> tuple[float, float, float]:
    """Fit log-linear terminal decay and return slope, intercept, and R2.

    The fitted model is

        log(c) = slope * t + intercept.

    For terminal PK decay, ``lambda_z = -slope`` must be positive. This helper does
    not enforce positivity of the slope-derived decay rate; callers perform that
    validation.

    Examples
    --------
    >>> t = np.array([0.0, 1.0, 2.0])
    >>> c = np.exp(-0.5 * t)
    >>> slope, intercept, r2 = _linear_regression_log(t, c)
    >>> round(slope, 6), round(intercept, 6), round(r2, 6)
    (-0.5, 0.0, 1.0)
    """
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
    """Estimate terminal ``lambda_z`` by suffix search and log-linear regression.

    All positive finite samples are considered. The function scans terminal suffixes
    with at least ``min_points`` samples, optionally rejects suffixes that are not
    monotonically non-increasing in concentration, fits ``log(c)`` versus time, and
    keeps the best valid candidate. Ranking is by adjusted R2, then by number of
    points, then by earlier start index.

    Parameters
    ----------
    t, c:
        Time and concentration samples, optionally pint Quantities.
    min_points:
        Minimum number of positive samples in the terminal regression.
    r2_min:
        Minimum acceptable R2 for the log-linear fit.
    require_monotonic:
        If True, reject suffixes with concentration increases.
    eps:
        Numerical tolerance for monotonicity and positive decay.

    Returns
    -------
    dict
        Keys include ``lambda_z`` (with reciprocal time units if present),
        ``lambda_z_num`` (unitless numeric magnitude), ``cp_z0`` (zero-time terminal
        extrapolated concentration), ``r2``, ``adj_r2``, and ``indices``.

    Examples
    --------
    >>> t = np.array([0.0, 1.0, 2.0, 3.0])
    >>> c = 5.0 * np.exp(-0.4 * t)
    >>> fit = _estimate_lambdaz(t, c, min_points=3, r2_min=0.99)
    >>> round(fit["lambda_z_num"], 6)
    0.4
    """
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
    CL_used: Any,
    dose_ev: Any,
    *,
    bioavailability: float,
    eps: float,
    flipflop_rtol: float,
    CL_iv: Any | None = None,
) -> tuple[Any, bool, dict[str, Any]]:
    """Compute ``Vz`` from already fitted IV/EV terminal phases.

    This helper implements the algebra used by :func:`VCLz_moments` after terminal
    fits and the explicit clearance source have been obtained.

    Decision logic
    --------------
    - If ``lambda_z_EV`` is close to ``lambda_z_IV`` according to
      ``flipflop_rtol``, the profile is treated as non-flip-flop and
      ``Vz = CL_used/lambda_z_EV``.
    - If ``lambda_z_EV < lambda_z_IV``, flip-flop is assumed and the depot-inside
      correction is applied:

          Vz = CL_used/lambda_z_EV - F*dose_ev/cp_z0_EV.
    - If EV is faster than IV, the paired profile is rejected because it is
      incompatible with this procedure.

    Returns
    -------
    tuple
        ``(Vz, flag, info)`` where ``flag`` is True for detected flip-flop and
        False for non-flip-flop.

    Examples
    --------
    Usually called through :func:`VCLz_moments`, not directly.
    """
    lambda_ev = fit_ev["lambda_z"]
    lambda_iv_num = float(fit_iv["lambda_z_num"])
    lambda_ev_num = float(fit_ev["lambda_z_num"])
    cp_z0_ev = _quantity_default_concentration(fit_ev["cp_z0"], dose_ev, CL_used)
    dose_ev_eff = _quantity_default_dose(dose_ev, cp_z0_ev)
    depot_to_plasma = float(bioavailability) * dose_ev_eff / cp_z0_ev

    no_flipflop = np.isclose(lambda_ev_num, lambda_iv_num, rtol=flipflop_rtol, atol=eps)
    if no_flipflop:
        Vz = CL_used / lambda_ev
        flag = False
    elif lambda_ev_num < lambda_iv_num:
        Vz = CL_used / lambda_ev - depot_to_plasma
        flag = True
    else:
        raise ValueError(
            "EV terminal slope is faster than IV terminal slope; the IV/EV terminal "
            "regime is not compatible with the VzDepotInside procedure."
        )

    if float(strip_units_array(Vz)) <= 0.0 or not np.isfinite(float(strip_units_array(Vz))):
        raise ValueError(f"Non-physical Vz: {Vz}.")
    if float(strip_units_array(CL_used)) <= 0.0 or not np.isfinite(float(strip_units_array(CL_used))):
        raise ValueError(f"Non-physical CL_used: {CL_used}.")
    info = {
        "lambda_z_iv": fit_iv["lambda_z"],
        "lambda_z_ev": fit_ev["lambda_z"],
        "cp_z0_ev": cp_z0_ev,
        "CL_iv": CL_iv if CL_iv is not None else CL_used,
        "CL_used": CL_used,
        "flipflop": flag,
        "depot_to_plasma": depot_to_plasma,
    }
    return Vz, flag, info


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
    """Generate leave-k-out terminal fits from a selected base terminal phase.

    The combinations are restricted to ``base_fit["indices"]`` so the sensitivity
    analysis perturbs the accepted terminal window rather than reselecting an
    entirely different phase. Each successful fit returns the same dictionary shape
    as :func:`_estimate_lambdaz`.

    Examples
    --------
    >>> t = np.array([0.0, 1.0, 2.0, 3.0])
    >>> c = 5.0 * np.exp(-0.4 * t)
    >>> base = _estimate_lambdaz(t, c, min_points=3, r2_min=0.99)
    >>> len(_terminal_leave_k_fits(t, c, base, leave_k=1,
    ...                            min_points=3, r2_min=0.99,
    ...                            require_monotonic=True, eps=1e-12)) >= 0
    True
    """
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
    dose_ev: Any,
    *,
    tail: bool = True,
    tail_fraction: float = 0.75,
    bioavailability: float = 1.0,
    min_terminal_points: int = 3,
    r2_min: float = 0.8,
    require_monotonic_terminal: bool = True,
    eps: float = 1e-10,
    flipflop_rtol: float = 0.05,
    CLz: Any | None = None,
    return_info: bool = False,
    sensitivity_analysis: bool = False,
    sensitivity_k: int = 1,
):
    r"""Compute terminal volume ``Vz`` from IV/EV terminal slopes and EV-derived clearance.

    This function estimates terminal slopes from paired IV and EV profiles. By
    default, clearance is estimated from the EV profile as

        CL = F * Dose_EV / AUC_EV,inf,

    using :func:`CL_moments` with ``bioavailability``. Therefore, if ``F`` is
    known, ``CL_used`` is systemic clearance; if ``F=1`` is used for EV data
    without true complete bioavailability, the estimate corresponds to apparent
    clearance only in interpretation.

    If ``CLz`` is supplied, that value is used directly instead of the EV-derived
    clearance. ``CLz`` is not identified from concentration-time profiles alone.

    The flip-flop correction is valid only for impulse input to a first-order
    depot under the assumptions encoded in this implementation.

    Parameters
    ----------
    t_iv, c_iv:
        IV concentration-time profile, used for terminal-slope comparison.
    t_ev, c_ev:
        EV concentration-time profile from impulse input to depot.
    dose_ev:
        Administered EV depot dose. 
    tail, tail_fraction:
        Passed to :func:`CL_moments` for EV ``AUC_inf`` estimation.
    bioavailability:
        EV bioavailability ``F``. Used both in EV clearance estimation and in the
        flip-flop depot correction term. Defaults to 1.
    min_terminal_points, r2_min, require_monotonic_terminal:
        Terminal regression selection controls.
    eps:
        Numerical tolerance.
    flipflop_rtol:
        Relative tolerance for considering IV and EV terminal slopes equal.
    CLz:
        Optional externally supplied terminal clearance to use in the ``Vz``
        calculation. If omitted, IV system clearance is used as an explicit
        approximation.
    return_info:
        If True, append a diagnostics dictionary without changing the simple tuple
        API.
    sensitivity_analysis:
        If True, append leave-k-out sensitivity values for ``Vz`` and ``CL_used``.
    sensitivity_k:
        Number of terminal points removed per sensitivity perturbation.

    Returns
    -------
    tuple
        ``(Vz, CL_used, flag)`` where ``flag`` is True for flip-flop and False for
        non-flip-flop. If ``return_info`` is True, appends ``info``. If sensitivity
        is requested, appends ``{"Vz": value, "CL_used": value}``.

    Examples
    --------
    >>> t = np.linspace(0, 24, 13)
    >>> c_iv = 10.0 * np.exp(-0.25 * t)
    >>> c_ev = 4.0 * np.exp(-0.10 * t)  # slower EV terminal slope: flip-flop-like
    >>> Vz, CL_used, flag = VCLz_moments(t, c_iv, t, c_ev,
    ...                                  dose_ev=100.0,
    ...                                  tail=False,
    ...                                  r2_min=0.95)
    >>> Vz > 0 and CL_used > 0
    True
    """
    _validate_positive_scalar(dose_ev, "dose_ev")
    bioavailability_ev_float = float(bioavailability)
    if not np.isfinite(bioavailability_ev_float) or bioavailability_ev_float < 0.0:
        raise ValueError("bioavailability must be finite and >= 0.")
    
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
    CL = CL_moments(
        t_ev, c_ev, dose_ev,
        tail=tail, tail_fraction=tail_fraction,
        bioavailability=bioavailability_ev_float,
    )
    if CLz is None:
        CL_used = CL
        clearance_source = "ev_CL"
    else:
        _validate_positive_scalar(CLz, "CLz")
        CL_used = CLz
        clearance_source = "provided_CLz"

    Vz, flag, info = _VCLz_from_terminal_fits(
        fit_iv,
        fit_ev,
        CL_used,
        dose_ev,
        bioavailability=bioavailability_ev_float,
        eps=eps,
        flipflop_rtol=flipflop_rtol,
        CL_iv=CL,
    )
    info.update(
        {
            "clearance_source": clearance_source,
            "assumption_CL_used_equals_CLz": CLz is None,
            "bioavailability_ev": bioavailability_ev_float,
            "validity_note": (
                "CLz is not identified from concentration-time profiles alone; "
                "when CLz is not provided, EV system clearance CL is used as an "
                "explicit approximation."
            ),
        }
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
        cl_used_values: list[Any] = []
        for iv_fit in iv_fits:
            for ev_fit in ev_fits:
                try:
                    vz_i, _, _ = _VCLz_from_terminal_fits(
                        iv_fit,
                        ev_fit,
                        CL_used,
                        dose_ev,
                        bioavailability=bioavailability_ev_float,
                        eps=eps,
                        flipflop_rtol=flipflop_rtol,
                        CL_iv=CL,
                    )
                except (ValueError, ZeroDivisionError, FloatingPointError):
                    continue
                vz_values.append(vz_i)
                cl_used_values.append(CL_used)
        sensitivity = {
            "Vz": _relative_variation(vz_values, Vz),
            "CL_used": _relative_variation(cl_used_values, CL_used),
        }
        out = (Vz, CL_used, flag, sensitivity)
        if return_info:
            return (*out, info)
        return out
    if return_info:
        return Vz, CL_used, flag, info
    return Vz, CL_used, flag

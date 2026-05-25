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
- ``VCLz_moments`` compares paired IV/EV profiles of the same selected
  observable concentration and supports the legacy bolus depot correction plus
  explicit aggregate depot-shape extensions for flip-flop terminal regimes.
"""
from __future__ import annotations
import math
from itertools import combinations
from typing import Any, Literal, cast

import numpy as np

from core.ownSetting.units import as_quantity, is_quantity, strip_units_array, ureg


TailMethod = Literal["fraction", "adaptive"]

_ADAPTIVE_TAIL_FRACTION_GRID: tuple[float, ...] = (0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9)
_ADAPTIVE_ADJ_R2_TOLERANCE = 1e-4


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


def _validate_tail_method(tail_method: TailMethod) -> TailMethod:
    """Validate the requested terminal-tail selection policy."""
    if tail_method not in ("fraction", "adaptive"):
        raise ValueError("tail_method must be either 'fraction' or 'adaptive'.")
    return tail_method


def _validate_tail_fraction_grid(
    tail_fraction_grid: tuple[float, ...] | None,
) -> tuple[float, ...]:
    """Validate or supply the adaptive terminal-tail candidate grid."""
    if tail_fraction_grid is None:
        return _ADAPTIVE_TAIL_FRACTION_GRID
    if len(tail_fraction_grid) == 0:
        raise ValueError("tail_fraction_grid must contain at least one fraction.")
    return tuple(_validate_tail_fraction(frac) for frac in tail_fraction_grid)


def _moment_value_with_units(value: float, t: Any, c: Any, moment_order: int) -> Any:
    """Attach moment units using the same convention as :func:`moment`."""
    t_is_q = is_quantity(t)
    c_is_q = is_quantity(c)
    if t_is_q or c_is_q:
        qt = as_quantity(t, ureg.hour) if not t_is_q else t
        qc = as_quantity(c, ureg.mg / ureg.L) if not c_is_q else c
        return value * (qc.units * (qt.units ** (int(moment_order) + 1)))
    return float(value)


def _tail_moment_from_lambda(tlast: float, clast: float, lambda_z: float, moment_order: int) -> float:
    """Return the closed-form exponential tail for a fitted terminal slope."""
    m = int(moment_order)
    fact_m = math.factorial(m)
    s = 0.0
    for r in range(0, m + 1):
        s += fact_m / math.factorial(m - r) * (tlast ** (m - r)) / (lambda_z ** (r + 1))
    return float(clast * s)


def _tail_lambda_with_units(lambda_z: float, t: Any) -> Any:
    """Attach reciprocal-time units to a terminal slope when time carries units."""
    if is_quantity(t):
        return lambda_z / t.units
    return lambda_z


def _tail_candidate_lambda_sensitivity(
    t: np.ndarray,
    c: np.ndarray,
    idx: np.ndarray,
    *,
    base_lambda: float,
    leave_k: int,
    min_tail_points: int,
    eps: float,
) -> float:
    """Estimate relative lambda_z spread under leave-k-out tail refits."""
    if idx.size <= leave_k or idx.size - leave_k < min_tail_points:
        return float("nan")

    lambdas: list[float] = []
    for drop in combinations(idx.tolist(), leave_k):
        keep = np.array([ii for ii in idx.tolist() if ii not in drop], dtype=int)
        if keep.size < min_tail_points:
            continue
        tt = t[keep]
        cc = c[keep]
        if np.unique(tt).size < min_tail_points:
            continue
        try:
            slope, _, _ = _linear_regression_log(tt, cc)
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            continue
        lambda_z = -slope
        if np.isfinite(lambda_z) and lambda_z > eps:
            lambdas.append(float(lambda_z))
    return _relative_variation(lambdas, base_lambda)


def _validate_optional_extrap_fraction(value: float | None, name: str) -> float | None:
    """Validate an optional extrapolated-fraction acceptance threshold."""
    if value is None:
        return None
    value = float(value)
    if not np.isfinite(value) or not (0.0 <= value <= 1.0):
        raise ValueError(f"{name} must be a finite value in [0, 1].")
    return value


def _tail_quality_classification(diag: dict[str, Any]) -> tuple[str, tuple[str, ...]]:
    """Classify terminal-tail confidence from fit and extrapolation diagnostics.

    The returned class is diagnostic metadata for interpretation and reporting.
    It does not reject a metric by itself and it is not meant to encode agreement
    with any external NCA implementation.
    """
    if not bool(diag.get("valid", False)):
        reason = diag.get("rejection_reason")
        return "rejected", ((str(reason),) if reason else tuple())

    flags: list[str] = []
    adj_r2 = float(diag.get("adj_r_squared", float("nan")))
    auc_extrap = float(diag.get("auc_extrap_fraction", float("nan")))
    aumc_extrap = float(diag.get("aumc_extrap_fraction", float("nan")))
    sensitivity = float(diag.get("sensitivity", float("nan")))
    n_tail_points = int(diag.get("n_tail_points", 0))

    if not np.isfinite(adj_r2) or adj_r2 < 0.99:
        flags.append("fit_not_strong")
    if np.isfinite(auc_extrap) and auc_extrap > 0.35:
        flags.append("auc_extrap_high")
    elif np.isfinite(auc_extrap) and auc_extrap > 0.2:
        flags.append("auc_extrap_moderate")
    if np.isfinite(aumc_extrap) and aumc_extrap > 0.75:
        flags.append("aumc_extrap_high")
    elif np.isfinite(aumc_extrap) and aumc_extrap > 0.5:
        flags.append("aumc_extrap_moderate")
    if np.isfinite(sensitivity) and sensitivity > 0.15:
        flags.append("sensitivity_high")
    elif np.isfinite(sensitivity) and sensitivity > 0.05:
        flags.append("sensitivity_moderate")
    if n_tail_points < 4:
        flags.append("few_terminal_points")

    severe = {"auc_extrap_high", "aumc_extrap_high", "sensitivity_high", "fit_not_strong"}
    moderate = {
        "auc_extrap_moderate",
        "aumc_extrap_moderate",
        "sensitivity_moderate",
        "few_terminal_points",
    }
    if any(flag in severe for flag in flags):
        return "low", tuple(flags)
    if any(flag in moderate for flag in flags):
        return "moderate", tuple(flags)
    return "high", tuple(flags)


def _apply_tail_acceptance_criteria(
    diag: dict[str, Any],
    *,
    max_auc_extrap_fraction: float | None,
    max_aumc_extrap_fraction: float | None,
) -> dict[str, Any]:
    """Optionally reject a tail candidate when extrapolated fractions exceed limits."""
    if not diag["valid"]:
        return diag
    if (
        max_auc_extrap_fraction is not None
        and float(diag["auc_extrap_fraction"]) > max_auc_extrap_fraction
    ):
        diag["valid"] = False
        diag["rejection_reason"] = "auc_extrap_fraction_exceeds_max"
        return diag
    if (
        max_aumc_extrap_fraction is not None
        and float(diag["aumc_extrap_fraction"]) > max_aumc_extrap_fraction
    ):
        diag["valid"] = False
        diag["rejection_reason"] = "aumc_extrap_fraction_exceeds_max"
        return diag
    return diag


def _evaluate_terminal_tail_candidate(
    t: np.ndarray,
    c: np.ndarray,
    idx: np.ndarray,
    *,
    source_tail_fractions: tuple[float, ...],
    auc_segments: float,
    aumc_segments: float,
    tmax_idx: int,
    min_tail_points: int,
    sensitivity_k: int,
    eps: float,
    require_post_tmax: bool,
    max_auc_extrap_fraction: float | None = None,
    max_aumc_extrap_fraction: float | None = None,
) -> dict[str, Any]:
    """Evaluate one candidate terminal suffix using fit-quality diagnostics."""
    diag: dict[str, Any] = {
        "tail_indices": idx.copy(),
        "n_tail_points": int(idx.size),
        "effective_tail_fraction": (float(idx[0]) / float(t.size)) if idx.size else float("nan"),
        "source_tail_fractions": source_tail_fractions,
        "valid": False,
        "rejection_reason": None,
        "lambda_z_num": float("nan"),
        "intercept": float("nan"),
        "r_squared": float("nan"),
        "adj_r_squared": float("nan"),
        "sensitivity": float("nan"),
        "auc_extrap_fraction": float("nan"),
        "aumc_extrap_fraction": float("nan"),
        "auc_inf_num": float("nan"),
        "aumc_inf_num": float("nan"),
    }

    if idx.size < min_tail_points:
        diag["rejection_reason"] = "fewer_than_min_tail_points"
        return diag
    if require_post_tmax and int(idx[0]) <= tmax_idx:
        diag["rejection_reason"] = "starts_at_or_before_tmax"
        return diag

    tt = t[idx]
    cc = c[idx]
    if np.any(~np.isfinite(tt)) or np.any(~np.isfinite(cc)):
        diag["rejection_reason"] = "non_finite_terminal_points"
        return diag
    if np.any(cc <= 0.0):
        diag["rejection_reason"] = "non_positive_terminal_points"
        return diag
    if np.unique(tt).size < min_tail_points:
        diag["rejection_reason"] = "insufficient_time_variation"
        return diag

    try:
        slope, intercept, r2 = _linear_regression_log(tt, cc)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError):
        diag["rejection_reason"] = "terminal_fit_failed"
        return diag

    lambda_z = -slope
    if not np.isfinite(lambda_z) or lambda_z <= eps:
        diag["rejection_reason"] = "non_positive_lambda_z"
        return diag

    tail_auc = _tail_moment_from_lambda(float(tt[-1]), float(cc[-1]), lambda_z, 0)
    tail_aumc = _tail_moment_from_lambda(float(tt[-1]), float(cc[-1]), lambda_z, 1)
    auc_inf = auc_segments + tail_auc
    aumc_inf = aumc_segments + tail_aumc
    if auc_inf <= eps or aumc_inf <= eps:
        diag["rejection_reason"] = "non_physical_moment_extrapolation"
        return diag

    adj_r2 = 1.0 - (1.0 - r2) * (tt.size - 1) / max(tt.size - 2, 1)
    diag.update(
        {
            "valid": True,
            "lambda_z_num": float(lambda_z),
            "intercept": float(intercept),
            "r_squared": float(r2),
            "adj_r_squared": float(adj_r2),
            "sensitivity": _tail_candidate_lambda_sensitivity(
                t,
                c,
                idx,
                base_lambda=float(lambda_z),
                leave_k=int(sensitivity_k),
                min_tail_points=min_tail_points,
                eps=eps,
            ),
            "auc_extrap_fraction": float(tail_auc / auc_inf),
            "aumc_extrap_fraction": float(tail_aumc / aumc_inf),
            "auc_inf_num": float(auc_inf),
            "aumc_inf_num": float(aumc_inf),
        }
    )
    diag = _apply_tail_acceptance_criteria(
        diag,
        max_auc_extrap_fraction=max_auc_extrap_fraction,
        max_aumc_extrap_fraction=max_aumc_extrap_fraction,
    )
    quality_class, quality_flags = _tail_quality_classification(diag)
    diag["quality_class"] = quality_class
    diag["quality_flags"] = quality_flags
    return diag


def _select_terminal_tail_adaptive(
    t: Any,
    c: Any,
    *,
    tail_fraction_grid: tuple[float, ...] | None = None,
    min_tail_points: int = 3,
    sensitivity_k: int = 1,
    adj_r2_tolerance: float = _ADAPTIVE_ADJ_R2_TOLERANCE,
    eps: float = 1e-12,
    max_auc_extrap_fraction: float | None = None,
    max_aumc_extrap_fraction: float | None = None,
) -> dict[str, Any]:
    """Select a terminal suffix from internal fit diagnostics only.

    Candidate suffixes are built from a deduplicated grid of terminal fractions.
    Valid candidates must have at least ``min_tail_points`` positive finite samples,
    admit a positive terminal slope ``lambda_z``, and preferably start strictly
    after ``tmax``. Selection is deterministic: keep candidates within
    ``adj_r2_tolerance`` of the best adjusted R2, then prefer more terminal points,
    then lower leave-k lambda_z sensitivity, and finally the later suffix.
    """
    t_arr = np.asarray(strip_units_array(t), dtype=float).ravel()
    c_arr = np.asarray(strip_units_array(c), dtype=float).ravel()
    t_arr, c_arr = _validate_time_conc(t_arr, c_arr)
    grid = _validate_tail_fraction_grid(tail_fraction_grid)
    min_tail_points = int(min_tail_points)
    sensitivity_k = int(sensitivity_k)
    max_auc_extrap_fraction = _validate_optional_extrap_fraction(
        max_auc_extrap_fraction,
        "max_auc_extrap_fraction",
    )
    max_aumc_extrap_fraction = _validate_optional_extrap_fraction(
        max_aumc_extrap_fraction,
        "max_aumc_extrap_fraction",
    )
    if min_tail_points < 3:
        raise ValueError("min_tail_points must be an integer >= 3.")
    if sensitivity_k <= 0:
        raise ValueError("sensitivity_k must be an integer >= 1.")

    valid_positive = (c_arr > 0.0) & np.isfinite(c_arr) & np.isfinite(t_arr)
    if np.count_nonzero(valid_positive) < min_tail_points:
        raise ValueError(
            "Adaptive tail selection requires at least min_tail_points positive finite samples."
        )

    last_positive = int(np.max(np.where(valid_positive)[0]))
    tmax_idx = int(np.argmax(c_arr))
    auc_segments = _luld_segments(t_arr, c_arr, moment_order=0)
    aumc_segments = _luld_segments(t_arr, c_arr, moment_order=1)

    candidate_map: dict[tuple[int, ...], list[float]] = {}
    for frac in grid:
        i0 = min(int(frac * t_arr.size), last_positive)
        idx = np.arange(i0, last_positive + 1, dtype=int)
        idx = idx[valid_positive[idx]]
        key = tuple(int(ii) for ii in idx.tolist())
        candidate_map.setdefault(key, []).append(float(frac))

    def _evaluate_candidates(require_post_tmax: bool) -> list[dict[str, Any]]:
        return [
            _evaluate_terminal_tail_candidate(
                t_arr,
                c_arr,
                np.asarray(key, dtype=int),
                source_tail_fractions=tuple(fracs),
                auc_segments=auc_segments,
                aumc_segments=aumc_segments,
                tmax_idx=tmax_idx,
                min_tail_points=min_tail_points,
                sensitivity_k=sensitivity_k,
                eps=eps,
                require_post_tmax=require_post_tmax,
                max_auc_extrap_fraction=max_auc_extrap_fraction,
                max_aumc_extrap_fraction=max_aumc_extrap_fraction,
            )
            for key, fracs in candidate_map.items()
        ]

    candidates_post_tmax = _evaluate_candidates(require_post_tmax=True)
    candidates = candidates_post_tmax
    valid_post_tmax = [candidate for candidate in candidates_post_tmax if candidate["valid"]]
    valid = valid_post_tmax
    fallback_used = False
    fallback_reason: str | None = None
    if not valid:
        candidates_any_start = _evaluate_candidates(require_post_tmax=False)
        candidates = candidates_any_start
        valid = [candidate for candidate in candidates if candidate["valid"]]
        fallback_used = bool(valid)
        fallback_reason = (
            "no valid terminal suffix started strictly after tmax; fell back to the best fitted "
            "positive suffix."
        ) if valid else None
    else:
        candidates_any_start = candidates_post_tmax

    if not valid:
        rejected = sorted(
            {candidate["rejection_reason"] for candidate in candidates if candidate["rejection_reason"]}
        )
        raise ValueError(
            "Adaptive tail selection found no valid terminal suffix. Rejections: "
            + ", ".join(rejected)
        )

    best_adj_r2 = max(candidate["adj_r_squared"] for candidate in valid)
    near_best = [
        candidate
        for candidate in valid
        if candidate["adj_r_squared"] >= best_adj_r2 - float(adj_r2_tolerance)
    ]

    def _sensitivity_sort_value(candidate: dict[str, Any]) -> float:
        sensitivity = float(candidate["sensitivity"])
        return sensitivity if np.isfinite(sensitivity) else float("inf")

    selected = sorted(
        near_best,
        key=lambda candidate: (
            -int(candidate["n_tail_points"]),
            _sensitivity_sort_value(candidate),
            -int(candidate["tail_indices"][0]),
        ),
    )[0]

    return {
        "selected": selected,
        "candidates": candidates,
        "best_adj_r_squared": float(best_adj_r2),
        "adj_r2_tolerance": float(adj_r2_tolerance),
        "tail_fraction_grid": tuple(grid),
        "unique_candidate_count": len(candidate_map),
        "fallback_used": fallback_used,
        "fallback_reason": fallback_reason,
        "valid_post_tmax_candidate_count": len(valid_post_tmax),
        "valid_candidate_count": len(valid),
        "candidate_count_any_start": len(candidates_any_start),
        "post_tmax_required": True,
        "max_auc_extrap_fraction": max_auc_extrap_fraction,
        "max_aumc_extrap_fraction": max_aumc_extrap_fraction,
    }


def _fraction_tail_diagnostic(
    t: Any,
    c: Any,
    *,
    tail_fraction: float,
    sensitivity_k: int,
    eps: float = 1e-12,
    max_auc_extrap_fraction: float | None = None,
    max_aumc_extrap_fraction: float | None = None,
) -> dict[str, Any]:
    """Describe the fixed-fraction terminal suffix without changing its behavior."""
    t_arr = np.asarray(strip_units_array(t), dtype=float).ravel()
    c_arr = np.asarray(strip_units_array(c), dtype=float).ravel()
    t_arr, c_arr = _validate_time_conc(t_arr, c_arr)
    idx = _terminal_tail_indices(t_arr, c_arr, tail_fraction)
    diag = _evaluate_terminal_tail_candidate(
        t_arr,
        c_arr,
        idx,
        source_tail_fractions=(float(tail_fraction),),
        auc_segments=_luld_segments(t_arr, c_arr, moment_order=0),
        aumc_segments=_luld_segments(t_arr, c_arr, moment_order=1),
        tmax_idx=int(np.argmax(c_arr)),
        min_tail_points=3,
        sensitivity_k=int(sensitivity_k),
        eps=eps,
        require_post_tmax=False,
        max_auc_extrap_fraction=_validate_optional_extrap_fraction(
            max_auc_extrap_fraction,
            "max_auc_extrap_fraction",
        ),
        max_aumc_extrap_fraction=_validate_optional_extrap_fraction(
            max_aumc_extrap_fraction,
            "max_aumc_extrap_fraction",
        ),
    )
    diag["effective_tail_fraction"] = float(tail_fraction)
    diag["tail_starts_after_tmax"] = bool(idx.size and int(idx[0]) > int(np.argmax(c_arr)))
    diag["fallback_used"] = False
    diag["fallback_reason"] = None
    return diag


def _tail_info_dict(
    diag: dict[str, Any],
    t: Any,
    *,
    tail_method: TailMethod,
) -> dict[str, Any]:
    """Convert internal tail diagnostics into a public ``return_info`` payload.

    The payload intentionally stays NCA-internal: selected tail geometry,
    log-linear fit diagnostics, extrapolation burden, and confidence metadata.
    Report-only validation against external tools such as PKNCA belongs outside
    the metric functions.
    """
    info = {
        "tail_method": tail_method,
        "tail_fraction_selected": float(diag["effective_tail_fraction"]),
        "n_tail_points": int(diag["n_tail_points"]),
        "tail_indices": diag["tail_indices"].tolist(),
        "tail_start_time": (
            t[int(diag["tail_indices"][0])] if len(diag["tail_indices"]) else float("nan")
        ),
        "lambda_z": _tail_lambda_with_units(float(diag["lambda_z_num"]), t)
        if np.isfinite(float(diag["lambda_z_num"]))
        else float("nan"),
        "lambda_z_num": float(diag["lambda_z_num"]),
        "intercept": float(diag["intercept"]),
        "r_squared": float(diag["r_squared"]),
        "adj_r_squared": float(diag["adj_r_squared"]),
        "sensitivity": float(diag["sensitivity"]),
        "auc_extrap_fraction": float(diag["auc_extrap_fraction"]),
        "aumc_extrap_fraction": float(diag["aumc_extrap_fraction"]),
        "candidate_tail_fractions": tuple(float(frac) for frac in diag["source_tail_fractions"]),
        "confidence": str(diag.get("quality_class", "rejected")),
        "tail_quality_class": str(diag.get("quality_class", "rejected")),
        "tail_quality_flags": tuple(str(flag) for flag in diag.get("quality_flags", tuple())),
        "tail_starts_after_tmax": bool(diag.get("tail_starts_after_tmax", False)),
    }
    if diag["rejection_reason"] is not None:
        info["rejection_reason"] = str(diag["rejection_reason"])
    return info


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

    t_arr = np.asarray(strip_units_array(t), dtype=float).ravel()
    c_arr = np.asarray(strip_units_array(c), dtype=float).ravel()

    t_arr, c_arr = _validate_time_conc(t_arr, c_arr)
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


def _quantity_default_time(t: Any, context: Any | None = None) -> Any:
    """Attach a default time unit when another operand already has units."""
    if is_quantity(t):
        return t
    if is_quantity(context):
        return as_quantity(t, ureg.hour)
    return t


def _validate_choice(value: str, *, name: str, allowed: tuple[str, ...]) -> str:
    """Validate a small string-valued option."""
    if value not in allowed:
        allowed_fmt = ", ".join(repr(item) for item in allowed)
        raise ValueError(f"{name} must be one of {allowed_fmt}.")
    return value


def _validate_nonnegative_float(value: float, *, name: str) -> float:
    """Validate a finite non-negative numeric tolerance."""
    value = float(value)
    if not np.isfinite(value) or value < 0.0:
        raise ValueError(f"{name} must be finite and >= 0.")
    return value


def _effective_depot_dose(
    dose_ev: Any | None,
    *,
    bioavailability: float,
    depot_effective_dose: Any | None,
    name: str = "depot_effective_dose",
) -> Any:
    """Return the aggregate controlling absorbed dose ``S_ctrl``.

    If ``depot_effective_dose`` is supplied it is taken directly as
    ``S_ctrl = sum(F_j D_j)``. Otherwise the legacy back-compatible expression
    ``bioavailability * dose_ev`` is used.
    """
    if depot_effective_dose is not None:
        return _validate_positive_scalar(depot_effective_dose, name)
    dose_ev = _validate_positive_scalar(dose_ev, "dose_ev")
    return float(bioavailability) * dose_ev


def _rectangular_eta(
    lambda_z: Any,
    lambda_z_num: float,
    t_abs: Any,
    t_lag: Any = 0.0,
    *,
    eps: float,
) -> float:
    """Return the rectangular-window terminal shape factor."""
    _validate_positive_scalar(t_abs, "depot_t_abs")
    _validate_nonnegative_scalar(t_lag, "depot_t_lag")
    t_abs_eff = _quantity_default_time(t_abs, lambda_z)
    t_lag_eff = _quantity_default_time(t_lag, lambda_z)
    x = float(strip_units_array(lambda_z * t_abs_eff))
    if abs(x) <= float(eps):
        eta_core = 1.0 + 0.5 * x + (x * x) / 6.0
    else:
        eta_core = math.expm1(x) / x
    lag_shift = float(strip_units_array(lambda_z * t_lag_eff))
    return float(math.exp(lag_shift) * eta_core)


def _resolve_flipflop_eta(
    *,
    lambda_z: Any,
    lambda_z_num: float,
    cp_z0_ev: Any,
    CL_used: Any,
    dose_ev: Any | None,
    bioavailability: float,
    depot_effective_dose: Any | None,
    depot_shape: Literal["bolus", "rectangular", "eta"],
    depot_eta: Any | None,
    depot_t_abs: Any | None,
    depot_t_lag: Any = 0.0,
    Vss_ref: Any | None = None,
    vss_anchor_mode: Literal["off", "diagnostic", "classify"] = "off",
    eta_bolus_rtol: float = 0.05,
    eta_incompatible_tol: float = 0.05,
    eps: float = 1e-12,
) -> dict[str, Any]:
    """
    Resolve the aggregate flip-flop correction factor η used in the EV
    terminal-volume correction:

        Vz = CLz / λz - θz / cp,z(0),
    with
        θz = S_ctrl * η,
    where S_ctrl is the effective absorbed dose associated with the
    depot controlling the terminal phase.

    The function supports three depot models:
    - "bolus":
        instantaneous depot release (η = 1).
    - "rectangular":
        constant absorption during a window of duration depot_t_abs
        and optional lag depot_t_lag.
    - "eta":
        user-provided aggregate correction η.

    In addition, the function may use a reference steady-state volume
    Vss_ref to diagnose or classify the compatibility of the inferred
    flip-flop correction.

    Vss-anchor modes
    ----------------
    off:
        Use the requested depot model directly (no estimate indeed)
    diagnostic:
        Compute η_vss implied by Vss_ref, but do not alter the
        requested depot correction.
    classify:
        Infer the most compatible correction model from η_vss:
        - η_vss ≈ 1:
              classify as bolus.
        - η_vss > 1:
              classify as rectangular absorption.
        - η_vss < 1 - eta_incompatible_tol:
              mark correction as incompatible.
        - intermediate region:
              mark classification as ambiguous.

    Parameters
    ----------
    lambda_z:
        Terminal slope quantity with units.
    lambda_z_num:
        Numerical value of λz used in exponentials and comparisons.
    cp_z0_ev:
        Zero-time extrapolated EV terminal concentration cp,z(0).
    CL_used:
        Clearance associated with the terminal mode used for Vz.
    dose_ev:
        Administered EV dose.
    bioavailability:
        Fraction of dose effectively reaching the PK subsystem.
    depot_effective_dose:
        Optional externally supplied effective depot dose S_ctrl.
        Overrides dose_ev * bioavailability if provided.
    depot_shape:
        Requested depot correction model:
        {"bolus", "rectangular", "eta"}.
    depot_eta:
        Explicit η correction when depot_shape="eta".
    depot_t_abs:
        Rectangular absorption duration.
    depot_t_lag:
        Delay before rectangular absorption begins.
    Vss_ref:
        Reference Vss used for anchor diagnostics/classification.
    vss_anchor_mode:
        {"off", "diagnostic", "classify"}.
    eta_bolus_rtol:
        Relative tolerance used to classify η_vss ≈ 1 as bolus.
    eta_incompatible_tol:
        Lower compatibility margin for η_vss.
    eps:
        Numerical epsilon used in rectangular η evaluation.
    Returns
    -------
    dict
        Diagnostic dictionary containing:
        - η requested/used,
        - effective depot dose,
        - θz correction term,
        - Vss-anchor diagnostics,
        - inferred classification,
        - compatibility flags,
        - fallback metadata.

    Notes
    -----
    In classify mode, incompatibility does not necessarily indicate a
    numerical failure. It indicates that the inferred EV terminal
    correction is not sufficiently compatible with the supplied Vss_ref
    under the current depot model assumptions.

    This function does not compute Vz directly. It only resolves the
    aggregate flip-flop correction structure used downstream by
    VCLz_moments().  :contentReference[oaicite:0]{index=0}
    """
    depot_shape = cast(
        Literal["bolus", "rectangular", "eta"],
        _validate_choice(
            depot_shape,
            name="depot_shape",
            allowed=("bolus", "rectangular", "eta"),
        ),
    )
    vss_anchor_mode = cast(
        Literal["off", "diagnostic", "classify"],
        _validate_choice(
            vss_anchor_mode,
            name="vss_anchor_mode",
            allowed=("off", "diagnostic", "classify"),
        ),
    )
    eta_bolus_rtol = _validate_nonnegative_float(eta_bolus_rtol, name="eta_bolus_rtol")
    eta_incompatible_tol = _validate_nonnegative_float(
        eta_incompatible_tol,
        name="eta_incompatible_tol",
    )
    if depot_eta is not None:
        depot_eta = _validate_positive_scalar(depot_eta, "depot_eta")
    if Vss_ref is not None:
        Vss_ref = _validate_positive_scalar(Vss_ref, "Vss_ref")

    S_ctrl = _effective_depot_dose(
        dose_ev,
        bioavailability=bioavailability,
        depot_effective_dose=depot_effective_dose,
    )
    S_ctrl = _quantity_default_dose(S_ctrl, cp_z0_ev)

    base_vz_term = CL_used / lambda_z
    theta_vss = None
    eta_vss = None
    if vss_anchor_mode in ("diagnostic", "classify"):
        if Vss_ref is None:
            raise ValueError(
                f"Vss_ref is required when vss_anchor_mode={vss_anchor_mode!r}."
            )
        if float(strip_units_array(S_ctrl)) <= 0.0:
            raise ValueError("S_ctrl must be finite and > 0 for Vss-anchor diagnostics.")
        theta_vss = cp_z0_ev * (base_vz_term - Vss_ref)
        eta_vss = float(strip_units_array(theta_vss / S_ctrl))

    eta_requested = None if depot_eta is None else float(strip_units_array(depot_eta))
    eta_used: float | None = None
    shape_used: str | None = None
    classification = "off" if vss_anchor_mode == "off" else None
    compatible = True
    compatibility_reason: str | None = None

    if vss_anchor_mode == "classify":
        assert eta_vss is not None
        if eta_vss < 1.0 - eta_incompatible_tol:
            classification = "incompatible"
            compatible = False
            compatibility_reason = "eta_vss_below_compatible_range"
        elif np.isclose(eta_vss, 1.0, rtol=eta_bolus_rtol, atol=float(eps)):
            classification = "bolus"
            eta_used = 1.0
            shape_used = "bolus"
        elif eta_vss > 1.0 + eta_bolus_rtol:
            classification = "rectangular"
            if depot_t_abs is None:
                compatible = False
                compatibility_reason = "rectangular_classification_requires_depot_t_abs"
            else:
                eta_used = _rectangular_eta(
                    lambda_z,
                    lambda_z_num,
                    depot_t_abs,
                    depot_t_lag,
                    eps=eps,
                )
                shape_used = "rectangular"
        else:
            classification = "ambiguous"
            compatible = False
            compatibility_reason = "eta_vss_ambiguous"
    else:
        if depot_eta is not None:
            eta_used = eta_requested
            shape_used = "eta"
        elif depot_shape == "bolus":
            eta_used = 1.0
            shape_used = "bolus"
        elif depot_shape == "rectangular":
            if depot_t_abs is None:
                raise ValueError("depot_t_abs must be provided when depot_shape='rectangular'.")
            eta_used = _rectangular_eta(
                lambda_z,
                lambda_z_num,
                depot_t_abs,
                depot_t_lag,
                eps=eps,
            )
            shape_used = "rectangular"
        else:
            raise ValueError("depot_eta must be provided when depot_shape='eta'.")

    theta_z = None if eta_used is None else S_ctrl * eta_used
    return {
        "depot_shape_requested": depot_shape,
        "depot_shape_used": shape_used,
        "depot_eta_requested": depot_eta,
        "depot_eta_used": eta_used,
        "eta_used": eta_used,
        "depot_effective_dose": S_ctrl,
        "theta_z": theta_z,
        "Vss_ref": Vss_ref,
        "theta_vss": theta_vss,
        "eta_vss": eta_vss,
        "vss_anchor_mode": vss_anchor_mode,
        "vss_anchor_classification": classification,
        "fallback_used": False,
        "fallback_reason": None,
        "fallback_value": None,
        "correction_compatible": compatible,
        "compatibility_reason": compatibility_reason,
    }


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

    t_arr = np.asarray(strip_units_array(t), dtype=float).ravel()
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
    tail_method: TailMethod = "fraction",
    tail_fraction_grid: tuple[float, ...] | None = None,
    min_tail_points: int = 3,
    max_auc_extrap_fraction: float | None = None,
    max_aumc_extrap_fraction: float | None = None,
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

    The returned value is a relative terminal-tail dependence diagnostic, not a
    proof that the selected tail is correct. Large values indicate that the metric
    is sensitive to removing ``leave_k`` terminal points; small values only mean
    this local perturbation was limited.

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

    t_arr = np.asarray(strip_units_array(t), dtype=float).ravel()
    c_arr = np.asarray(strip_units_array(c), dtype=float).ravel()
    t_arr, c_arr = _validate_time_conc(t_arr, c_arr)
    if tail_method == "adaptive":
        selection = _select_terminal_tail_adaptive(
            t,
            c,
            tail_fraction_grid=tail_fraction_grid,
            min_tail_points=min_tail_points,
            sensitivity_k=leave_k,
            max_auc_extrap_fraction=max_auc_extrap_fraction,
            max_aumc_extrap_fraction=max_aumc_extrap_fraction,
        )
        idx = np.asarray(selection["selected"]["tail_indices"], dtype=int)
    else:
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
                        tail_method=tail_method,
                        tail_fraction_grid=tail_fraction_grid,
                        min_tail_points=min_tail_points,
                        max_auc_extrap_fraction=max_auc_extrap_fraction,
                        max_aumc_extrap_fraction=max_aumc_extrap_fraction,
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
                        tail_method=tail_method,
                        tail_fraction_grid=tail_fraction_grid,
                        min_tail_points=min_tail_points,
                        max_auc_extrap_fraction=max_auc_extrap_fraction,
                        max_aumc_extrap_fraction=max_aumc_extrap_fraction,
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
    tail_method: TailMethod = "fraction",
    tail_fraction: float = 0.75,
    tail_fraction_grid: tuple[float, ...] | None = None,
    min_tail_points: int = 3,
    max_auc_extrap_fraction: float | None = None,
    max_aumc_extrap_fraction: float | None = None,
    bioavailability: Any = 1.0,
    sensitivity_analysis: bool = False,
    sensitivity_k: int = 1,
    iv_bolus: bool = False,
    return_info: bool = False,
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
    tail:
        If True, include a terminal extrapolation; otherwise use the observed
        sampled interval only.
    tail_method:
        ``"fraction"`` preserves the backward-compatible fixed ``tail_fraction``
        policy.

        ``"adaptive"`` applies an NCA heuristic that searches an admissible set
        of terminal suffixes and ranks them using internal terminal log-linear fit
        diagnostics, point-count preference, and leave-k sensitivity metadata.
        It is not a structural-model fit and it does not encode agreement with
        PKNCA or any other external tool.
    tail_fraction:
        Fixed terminal suffix start fraction used when ``tail_method="fraction"``.
    tail_fraction_grid:
        Optional candidate grid for ``tail_method="adaptive"``. Fractions are
        deduplicated after conversion to suffix index sets.
    min_tail_points:
        Minimum number of positive finite terminal points required by the adaptive
        selector.
    max_auc_extrap_fraction, max_aumc_extrap_fraction:
        Optional explicit acceptance limits for the fitted tail. If provided, the
        selected tail is rejected when its extrapolated AUC or AUMC fraction
        exceeds the corresponding threshold. Defaults remain ``None`` for backward
        compatibility. These fractions are diagnostics of extrapolation burden;
        ``aumc_extrap_fraction`` is especially important for ``Vss``-related
        interpretation because AUMC weights late time strongly.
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
    or extend the observation period. This is a diagnostic of terminal-tail
    dependence, not a proof of correctness.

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
    return_info:
        If True, append a diagnostic info dictionary. Key fields include the
        selected tail fraction and indices, ``lambda_z``, adjusted ``R^2``,
        leave-k ``sensitivity``, ``auc_extrap_fraction``,
        ``aumc_extrap_fraction``, and the confidence/tail-quality metadata
        (``confidence`` and ``tail_quality_class``).

        Confidence classes are diagnostic metadata only; they are not an
        automatic rejection rule. Likewise, adaptive-vs-PKNCA disagreement is not
        part of the selector and should be handled as report metadata outside this
        function.

    Returns
    -------
    CL or tuple
        ``CL`` by default. If ``sensitivity_analysis=True``, returns
        ``(CL, sensitivity)``. If ``return_info=True``, returns ``(CL, info)`` or
        ``(CL, sensitivity, info)``.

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
    tail_method = _validate_tail_method(tail_method)
    _F = _validate_bioavailability(bioavailability)
    t_m, c_m = _prepare_iv_bolus_profile(t, c, iv_bolus=iv_bolus)

    tail_info: dict[str, Any] = {"tail_method": tail_method}
    if tail and tail_method == "adaptive":
        selection = _select_terminal_tail_adaptive(
            t_m,
            c_m,
            tail_fraction_grid=tail_fraction_grid,
            min_tail_points=min_tail_points,
            sensitivity_k=sensitivity_k,
            max_auc_extrap_fraction=max_auc_extrap_fraction,
            max_aumc_extrap_fraction=max_aumc_extrap_fraction,
        )
        selected = selection["selected"]
        AUC_inf = _moment_value_with_units(float(selected["auc_inf_num"]), t_m, c_m, moment_order=0)
        tail_info.update(_tail_info_dict(selected, t_m, tail_method=tail_method))
        tail_info.update(
            {
                "tail_fraction_grid": tuple(selection["tail_fraction_grid"]),
                "tail_candidate_count": int(selection["unique_candidate_count"]),
                "tail_candidates": [
                    _tail_info_dict(candidate, t_m, tail_method=tail_method)
                    for candidate in selection["candidates"]
                ],
                "tail_fallback_used": bool(selection["fallback_used"]),
                "tail_fallback_reason": selection["fallback_reason"],
                "tail_valid_post_tmax_candidate_count": int(selection["valid_post_tmax_candidate_count"]),
                "tail_valid_candidate_count": int(selection["valid_candidate_count"]),
                "tail_max_auc_extrap_fraction": selection["max_auc_extrap_fraction"],
                "tail_max_aumc_extrap_fraction": selection["max_aumc_extrap_fraction"],
            }
        )
    else:
        AUC_inf = moment(t_m, c_m, moment_order=0, tail=tail, tail_fraction=tail_fraction)
        if tail:
            tail_diag = _fraction_tail_diagnostic(
                t_m,
                c_m,
                tail_fraction=tail_fraction,
                sensitivity_k=sensitivity_k,
                max_auc_extrap_fraction=max_auc_extrap_fraction,
                max_aumc_extrap_fraction=max_aumc_extrap_fraction,
            )
            if (
                (max_auc_extrap_fraction is not None or max_aumc_extrap_fraction is not None)
                and not tail_diag["valid"]
            ):
                raise ValueError(
                    "Fixed tail_fraction did not satisfy the requested tail acceptance criteria: "
                    f"{tail_diag['rejection_reason']}."
                )
            tail_info.update(_tail_info_dict(tail_diag, t_m, tail_method=tail_method))
            tail_info.update(
                {
                    "tail_fallback_used": False,
                    "tail_fallback_reason": None,
                    "tail_valid_post_tmax_candidate_count": int(tail_diag["tail_starts_after_tmax"]),
                    "tail_valid_candidate_count": 1,
                    "tail_max_auc_extrap_fraction": _validate_optional_extrap_fraction(
                        max_auc_extrap_fraction,
                        "max_auc_extrap_fraction",
                    ),
                    "tail_max_aumc_extrap_fraction": _validate_optional_extrap_fraction(
                        max_aumc_extrap_fraction,
                        "max_aumc_extrap_fraction",
                    ),
                }
            )
        else:
            tail_info.update(
                {
                    "tail_fraction_selected": float(tail_fraction),
                    "n_tail_points": 0,
                    "tail_indices": [],
                }
            )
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
            tail_method=tail_method,
            tail_fraction_grid=tail_fraction_grid,
            min_tail_points=min_tail_points,
            max_auc_extrap_fraction=max_auc_extrap_fraction,
            max_aumc_extrap_fraction=max_aumc_extrap_fraction,
            bioavailability=bioavailability,
            iv_bolus=iv_bolus,
        )
        if return_info:
            tail_info["sensitivity"] = sensitivity
            return CL, sensitivity, tail_info
        return CL, sensitivity
    if return_info:
        return CL, tail_info
    return CL


def Vss_moments(
    t: Any,
    c: Any,
    dose: Any,
    *,
    t_inf: Any = 0,
    tail: bool = True,
    tail_method: TailMethod = "fraction",
    tail_fraction: float = 0.75,
    tail_fraction_grid: tuple[float, ...] | None = None,
    min_tail_points: int = 3,
    max_auc_extrap_fraction: float | None = None,
    max_aumc_extrap_fraction: float | None = None,
    bioavailability: Any = 1.0,
    sensitivity_analysis: bool = False,
    sensitivity_k: int = 1,
    iv_bolus: bool = False,
    return_info: bool = False,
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
    tail:
        If True, include a terminal extrapolation; otherwise use the observed
        sampled interval only.
    tail_method:
        ``"fraction"`` preserves the backward-compatible fixed ``tail_fraction``
        policy.

        ``"adaptive"`` applies an NCA heuristic that selects a terminal suffix
        from log-linear fit quality, point-count preference, and leave-k
        sensitivity diagnostics. It does not optimize against structural truth or
        external tool agreement.
    tail_fraction:
        Fixed terminal suffix start fraction used when ``tail_method="fraction"``.
    tail_fraction_grid:
        Optional adaptive candidate grid. Duplicate fractions mapping to the same
        suffix are evaluated only once.
    min_tail_points:
        Minimum number of positive finite terminal points required by the adaptive
        selector.
    max_auc_extrap_fraction, max_aumc_extrap_fraction:
        Optional explicit acceptance limits for the fitted tail. If provided, the
        selected tail is rejected when its extrapolated AUC or AUMC fraction
        exceeds the corresponding threshold. Defaults remain ``None``. These are
        diagnostics of extrapolation burden; ``aumc_extrap_fraction`` deserves
        particular attention for ``Vss_moments`` because late-time weighting makes
        Vss more tail-dependent than CL.
    bioavailability:
        Bioavailability passed to :func:`CL_moments`.
    sensitivity_analysis:
        If True, append a leave-k-out terminal-tail sensitivity index for ``Vss``.
        The index measures the relative spread of Vss estimates obtained by
        systematically removing groups of ``sensitivity_k`` terminal-tail points.
        A high sensitivity index signals dependence on terminal-tail selection
        and should trigger review of ``tail_fraction`` or the sampling horizon.
        The ``iv_bolus`` filter is applied consistently inside every perturbed
        Vss computation. This remains a dependence diagnostic, not a proof of
        correctness.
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
    return_info:
        If True, append a diagnostics dictionary describing the selected terminal
        region. Key fields include selected tail metadata, ``lambda_z``, adjusted
        ``R^2``, leave-k ``sensitivity``, ``auc_extrap_fraction``,
        ``aumc_extrap_fraction``, and confidence/tail-quality metadata.

        The adaptive selector remains an NCA heuristic and does not fit a
        structural model. Confidence classes are diagnostic metadata only, not an
        automatic rejection rule. Adaptive-vs-PKNCA disagreement is report-only
        validation metadata and should be computed outside this function.

    Returns
    -------
    tuple
        ``(Vss, AUC_inf, AUMC_inf, MRTsys, CL)``. If sensitivity is requested,
        returns ``(Vss, AUC_inf, AUMC_inf, MRTsys, CL, sensitivity)``. If
        ``return_info=True``, appends ``info`` at the end.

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
    tail_method = _validate_tail_method(tail_method)
    _validate_nonnegative_scalar(t_inf, "t_inf")
    t_m, c_m = _prepare_iv_bolus_profile(t, c, iv_bolus=iv_bolus)

    tail_info: dict[str, Any] = {"tail_method": tail_method}
    cl_tail_info: dict[str, Any] | None = None
    if tail and tail_method == "adaptive":
        selection = _select_terminal_tail_adaptive(
            t_m,
            c_m,
            tail_fraction_grid=tail_fraction_grid,
            min_tail_points=min_tail_points,
            sensitivity_k=sensitivity_k,
            max_auc_extrap_fraction=max_auc_extrap_fraction,
            max_aumc_extrap_fraction=max_aumc_extrap_fraction,
        )
        selected = selection["selected"]
        AUC_inf = _moment_value_with_units(float(selected["auc_inf_num"]), t_m, c_m, moment_order=0)
        AUMC_inf = _moment_value_with_units(float(selected["aumc_inf_num"]), t_m, c_m, moment_order=1)
        tail_info.update(_tail_info_dict(selected, t_m, tail_method=tail_method))
        tail_info.update(
            {
                "tail_fraction_grid": tuple(selection["tail_fraction_grid"]),
                "tail_candidate_count": int(selection["unique_candidate_count"]),
                "tail_candidates": [
                    _tail_info_dict(candidate, t_m, tail_method=tail_method)
                    for candidate in selection["candidates"]
                ],
                "tail_fallback_used": bool(selection["fallback_used"]),
                "tail_fallback_reason": selection["fallback_reason"],
                "tail_valid_post_tmax_candidate_count": int(selection["valid_post_tmax_candidate_count"]),
                "tail_valid_candidate_count": int(selection["valid_candidate_count"]),
                "tail_max_auc_extrap_fraction": selection["max_auc_extrap_fraction"],
                "tail_max_aumc_extrap_fraction": selection["max_aumc_extrap_fraction"],
            }
        )
        if return_info:
            cl_selection = _select_terminal_tail_adaptive(
                t_m,
                c_m,
                tail_fraction_grid=tail_fraction_grid,
                min_tail_points=min_tail_points,
                sensitivity_k=sensitivity_k,
                max_auc_extrap_fraction=max_auc_extrap_fraction,
                max_aumc_extrap_fraction=max_aumc_extrap_fraction,
            )
            cl_tail_info = _tail_info_dict(cl_selection["selected"], t_m, tail_method=tail_method)
    else:
        AUC_inf = moment(t_m, c_m, moment_order=0, tail=tail, tail_fraction=tail_fraction)
        AUMC_inf = moment(t_m, c_m, moment_order=1, tail=tail, tail_fraction=tail_fraction)
        if tail:
            tail_diag = _fraction_tail_diagnostic(
                t_m,
                c_m,
                tail_fraction=tail_fraction,
                sensitivity_k=sensitivity_k,
                max_auc_extrap_fraction=max_auc_extrap_fraction,
                max_aumc_extrap_fraction=max_aumc_extrap_fraction,
            )
            if (
                (max_auc_extrap_fraction is not None or max_aumc_extrap_fraction is not None)
                and not tail_diag["valid"]
            ):
                raise ValueError(
                    "Fixed tail_fraction did not satisfy the requested tail acceptance criteria: "
                    f"{tail_diag['rejection_reason']}."
                )
            tail_info.update(_tail_info_dict(tail_diag, t_m, tail_method=tail_method))
            tail_info.update(
                {
                    "tail_fallback_used": False,
                    "tail_fallback_reason": None,
                    "tail_valid_post_tmax_candidate_count": int(tail_diag["tail_starts_after_tmax"]),
                    "tail_valid_candidate_count": 1,
                    "tail_max_auc_extrap_fraction": _validate_optional_extrap_fraction(
                        max_auc_extrap_fraction,
                        "max_auc_extrap_fraction",
                    ),
                    "tail_max_aumc_extrap_fraction": _validate_optional_extrap_fraction(
                        max_aumc_extrap_fraction,
                        "max_aumc_extrap_fraction",
                    ),
                }
            )
        else:
            tail_info.update(
                {
                    "tail_fraction_selected": float(tail_fraction),
                    "n_tail_points": 0,
                    "tail_indices": [],
                }
            )
    if float(strip_units_array(AUC_inf)) <= 0.0 or not np.isfinite(float(strip_units_array(AUC_inf))):
        raise ValueError(f"AUC_inf must be finite and > 0. Got {AUC_inf}.")
    if float(strip_units_array(AUMC_inf)) <= 0.0 or not np.isfinite(float(strip_units_array(AUMC_inf))):
        raise ValueError(f"AUMC_inf must be finite and > 0. Got {AUMC_inf}.")

    MRTsys = AUMC_inf / AUC_inf
    if float(strip_units_array(t_inf)) > 0.0:
        if is_quantity(MRTsys) and not is_quantity(t_inf):
            t_inf = t_inf * getattr(MRTsys, "units")
        MRTsys = MRTsys - t_inf / 2.0
    if float(strip_units_array(MRTsys)) <= 0.0 or not np.isfinite(float(strip_units_array(MRTsys))):
        raise ValueError(f"MRTsys must be finite and > 0. Got {MRTsys}.")

    dose_eff = _quantity_default_dose(dose, AUC_inf)
    CL = (_validate_bioavailability(bioavailability) * dose_eff) / AUC_inf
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
            tail_method=tail_method,
            tail_fraction_grid=tail_fraction_grid,
            min_tail_points=min_tail_points,
            max_auc_extrap_fraction=max_auc_extrap_fraction,
            max_aumc_extrap_fraction=max_aumc_extrap_fraction,
            t_inf=t_inf,
            bioavailability=bioavailability,
            iv_bolus=iv_bolus,
        )
        if return_info:
            tail_info["sensitivity"] = sensitivity
            if cl_tail_info is not None:
                tail_info["cl_tail_info"] = cl_tail_info
                tail_info["tail_selection_differs_from_cl"] = (
                    tail_info["tail_indices"] != cl_tail_info["tail_indices"]
                )
            return (*out, sensitivity, tail_info)
        return (*out, sensitivity)
    if return_info:
        if cl_tail_info is not None:
            tail_info["cl_tail_info"] = cl_tail_info
            tail_info["tail_selection_differs_from_cl"] = (
                tail_info["tail_indices"] != cl_tail_info["tail_indices"]
            )
        return (*out, tail_info)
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
    t_arr = np.asarray(strip_units_array(t), dtype=float).ravel()
    c_arr = np.asarray(strip_units_array(c), dtype=float).ravel()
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
    dose_ev: Any | None,
    *,
    bioavailability: float,
    eps: float,
    flipflop_rtol: float,
    CL_iv: Any | None = None,
    depot_effective_dose: Any | None = None,
    depot_shape: Literal["bolus", "rectangular", "eta"] = "bolus",
    depot_eta: Any | None = None,
    depot_t_abs: Any | None = None,
    depot_t_lag: Any = 0.0,
    Vss_ref: Any | None = None,
    vss_anchor_mode: Literal["off", "diagnostic", "classify"] = "off",
    eta_bolus_rtol: float = 0.05,
    eta_incompatible_tol: float = 0.05,
    enforce_vz_ge_vss: bool = False,
    fallback_to_vss: bool = False,
) -> tuple[Any, bool, dict[str, Any]]:
    """Compute ``Vz`` from already fitted IV/EV terminal phases.

    This helper implements the algebra used by :func:`VCLz_moments` after terminal
    fits and the explicit clearance source have been obtained.

        Decision logic
    --------------
    - If ``lambda_z_EV`` is close to ``lambda_z_IV`` according to
      ``flipflop_rtol``, the profile is treated as non-flip-flop and

          Vz = CL_used / lambda_z_EV.

    - If ``lambda_z_EV < lambda_z_IV``, flip-flop is assumed and the
      generalized depot-inside correction is applied:

          Vz = CL_used / lambda_z_EV - theta_z / c_obs,z(0),
      where ``theta_z = S_ctrl * eta`` is the aggregate terminal depot
      contribution.

      The legacy correction is recovered with:
          theta_z = F * dose_ev
      corresponding to a bolus-equivalent depot contribution.

    - ``vss_anchor_mode="diagnostic"`` computes anchor-compatible
      ``theta_vss`` and ``eta_vss`` but does not modify the requested
      correction.

    - ``vss_anchor_mode="classify"`` uses ``eta_vss`` to classify the
      correction as bolus-compatible, rectangular-compatible, ambiguous,
      or incompatible.

      If a rectangular correction is selected, ``depot_t_abs`` must be
      supplied explicitly. The function never infers an effective
      absorption duration from ``eta_vss`` because doing so would force
      ``Vz`` toward ``Vss_ref`` by construction.

    - If the detected correction is incompatible and
      ``fallback_to_vss=True``, the function returns ``Vz = Vss_ref`` as
      an explicit exploratory fallback. This fallback is applied only to
      incompatible detected flip-flop corrections.

    - EV faster than IV remains an incompatible paired-profile condition
      and is never hidden by the fallback.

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
    cp_z0_ev = _quantity_default_concentration(
        fit_ev["cp_z0"],
        dose_ev if dose_ev is not None else depot_effective_dose,
        CL_used,
    )

    no_flipflop = np.isclose(lambda_ev_num, lambda_iv_num, rtol=flipflop_rtol, atol=eps)
    correction_info: dict[str, Any] = {
        "depot_shape_requested": depot_shape,
        "depot_shape_used": None,
        "depot_eta_requested": depot_eta,
        "depot_eta_used": None,
        "eta_used": None,
        "depot_effective_dose": (
            None
            if depot_effective_dose is None
            else _quantity_default_dose(depot_effective_dose, cp_z0_ev)
        ),
        "theta_z": None,
        "Vss_ref": Vss_ref,
        "theta_vss": None,
        "eta_vss": None,
        "vss_anchor_mode": vss_anchor_mode,
        "vss_anchor_classification": "off" if vss_anchor_mode == "off" else None,
        "fallback_used": False,
        "fallback_reason": None,
        "fallback_value": None,
        "correction_compatible": True,
        "compatibility_reason": None,
    }

    if no_flipflop:
        Vz = CL_used / lambda_ev
        flag = False
    elif lambda_ev_num < lambda_iv_num:
        flag = True
        correction_info = _resolve_flipflop_eta(
            lambda_z=lambda_ev,
            lambda_z_num=lambda_ev_num,
            cp_z0_ev=cp_z0_ev,
            CL_used=CL_used,
            dose_ev=dose_ev,
            bioavailability=bioavailability,
            depot_effective_dose=depot_effective_dose,
            depot_shape=depot_shape,
            depot_eta=depot_eta,
            depot_t_abs=depot_t_abs,
            depot_t_lag=depot_t_lag,
            Vss_ref=Vss_ref,
            vss_anchor_mode=vss_anchor_mode,
            eta_bolus_rtol=eta_bolus_rtol,
            eta_incompatible_tol=eta_incompatible_tol,
            eps=eps,
        )
        if not correction_info["correction_compatible"]:
            if fallback_to_vss:
                if Vss_ref is None:
                    raise ValueError("fallback_to_vss=True requires Vss_ref.")
                Vz = Vss_ref
                correction_info["fallback_used"] = True
                correction_info["fallback_reason"] = correction_info["compatibility_reason"]
                correction_info["fallback_value"] = Vss_ref
            else:
                reason = correction_info["compatibility_reason"] or "incompatible_flipflop_correction"
                raise ValueError(f"Incompatible flip-flop correction: {reason}.")
        else:
            Vz = CL_used / lambda_ev - correction_info["theta_z"] / cp_z0_ev
            if float(strip_units_array(Vz)) <= 0.0 or not np.isfinite(float(strip_units_array(Vz))):
                if fallback_to_vss:
                    if Vss_ref is None:
                        raise ValueError("fallback_to_vss=True requires Vss_ref.")
                    Vz = Vss_ref
                    correction_info["fallback_used"] = True
                    correction_info["fallback_reason"] = "non_physical_vz"
                    correction_info["fallback_value"] = Vss_ref
                else:
                    raise ValueError(f"Non-physical Vz: {Vz}.")
            if enforce_vz_ge_vss:
                if Vss_ref is None:
                    raise ValueError("Vss_ref is required when enforce_vz_ge_vss=True.")
                vz_num = float(strip_units_array(Vz))
                vss_num = float(strip_units_array(Vss_ref))
                vss_tol = max(float(eps), 1e-12 * max(abs(vz_num), abs(vss_num), 1.0))
                if vz_num < vss_num - vss_tol:
                    if fallback_to_vss:
                        Vz = Vss_ref
                        correction_info["fallback_used"] = True
                        correction_info["fallback_reason"] = "Vz_below_Vss_ref"
                        correction_info["fallback_value"] = Vss_ref
                    else:
                        raise ValueError("Vz is below Vss_ref under enforce_vz_ge_vss=True.")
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
        "c_obs_z0_ev": cp_z0_ev,
        "CL_iv": CL_iv if CL_iv is not None else CL_used,
        "CL_used": CL_used,
        "flipflop": flag,
        "depot_to_plasma": (
            None if correction_info["theta_z"] is None else correction_info["theta_z"] / cp_z0_ev
        ),
    }
    info.update(correction_info)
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
    t_arr = np.asarray(strip_units_array(t), dtype=float).ravel()
    c_arr = np.asarray(strip_units_array(c), dtype=float).ravel()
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
    dose_ev: Any | None,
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
    depot_effective_dose: Any | None = None,
    depot_shape: Literal["bolus", "rectangular", "eta"] = "bolus",
    depot_eta: Any | None = None,
    depot_t_abs: Any | None = None,
    depot_t_lag: Any = 0.0,
    Vss_ref: Any | None = None,
    vss_anchor_mode: Literal["off", "diagnostic", "classify"] = "off",
    eta_bolus_rtol: float = 0.05,
    eta_incompatible_tol: float = 0.05,
    enforce_vz_ge_vss: bool = False,
    fallback_to_vss: bool = False,
):
    r"""Compute terminal apparent volume ``Vz`` from paired IV/EV terminal slopes.

    ``c_iv`` and ``c_ev`` are sampled values of the same selected observable
    concentration ``c_obs(t) = C A(t)``. All terminal intercepts, clearances,
    supplied ``Vss_ref`` values, and the returned ``Vz`` therefore refer to that
    same observable. The function does not receive or reconstruct ``C``; it works
    only at the sampled-signal metrics layer.

    This function estimates terminal slopes from paired IV and EV profiles. If
    ``CLz`` is not supplied, the clearance used in the estimator is obtained from
    the EV observable profile as

        CL = F * Dose_EV / AUC_EV,inf,

    using :func:`CL_moments` with ``bioavailability``. For a general observable,
    this internally estimated clearance is an EV-AUC-based apparent clearance for
    the supplied observable and is not automatically a structurally justified
    terminal-mode ``CLz^(C)``. If ``CLz`` is supplied externally, it must already
    be the terminal clearance relative to the same observable concentration.

    In non-flip-flop, the estimator is

        Vz^(C) = CL_used^(C) / lambda_z.

    In flip-flop, the default legacy correction remains the bolus aggregate

        Vz^(C) = CL_used^(C) / lambda_z_EV - F * Dose_EV / c_obs,z(0),

    and can be generalized with ``depot_effective_dose`` and depot-shape options:

    - ``depot_effective_dose`` is the aggregate absorbed controlling dose
      ``S_ctrl = sum(F_j D_j)`` and is not multiplied by ``bioavailability`` again.
    - ``depot_shape="rectangular"`` uses the known duration ``depot_t_abs`` and
      optional lag ``depot_t_lag`` to form
      ``eta = (exp(k*T_abs)-1) / (k*T_abs)``, shifted by ``exp(k*t_lag)``.
    - ``depot_shape="eta"`` uses the externally supplied direct shape factor
      ``depot_eta``.
    - ``vss_anchor_mode="diagnostic"`` computes ``theta_vss`` and ``eta_vss`` but
      does not alter the requested correction.
    - ``vss_anchor_mode="classify"`` uses ``eta_vss`` to classify the correction as
      bolus, rectangular, or incompatible. If rectangular is selected, the final
      correction uses the user-supplied ``depot_t_abs`` rather than solving an
      effective duration from the anchor.
        If ``vss_anchor_mode="classify"`` selects a rectangular-compatible
      correction, ``depot_t_abs`` must be supplied explicitly. The
      function does not infer an effective absorption duration from
      ``eta_vss`` because that would force the final estimate toward
      ``Vss_ref`` by construction.
    - ``fallback_to_vss=True`` returns ``Vss_ref`` only when a detected flip-flop
      correction is incompatible and the fallback is explicitly enabled.
    - EV faster than IV remains an incompatible paired-profile condition and is
      never hidden by the fallback.

    Parameters
    ----------
    t_iv, c_iv:
        IV sampled observable concentration profile.
    t_ev, c_ev:
        EV sampled observable concentration profile.
    dose_ev:
        Administered EV dose used by the legacy depot correction and by internal
        EV-AUC clearance estimation. It may be ``None`` only when neither path
        needs it, e.g. when ``CLz`` and ``depot_effective_dose`` are both supplied
        explicitly or when no flip-flop correction is required.
    tail, tail_fraction:
        Passed to :func:`CL_moments` for EV ``AUC_inf`` estimation.
    bioavailability:
        EV bioavailability ``F``. Used in EV clearance estimation and in the
        legacy ``S_ctrl = F * dose_ev`` correction when
        ``depot_effective_dose`` is not supplied.
    min_terminal_points, r2_min, require_monotonic_terminal:
        Terminal regression selection controls.
    eps:
        Numerical tolerance.
    flipflop_rtol:
        Relative tolerance for considering IV and EV terminal slopes equal.
    CLz:
        Optional externally supplied terminal clearance relative to the same
        observable concentration used in ``c_iv`` and ``c_ev``.
    return_info:
        If True, append a diagnostics dictionary without changing the simple tuple
        API.
    sensitivity_analysis:
        If True, append leave-k-out sensitivity values for ``Vz`` and ``CL_used``.
    sensitivity_k:
        Number of terminal points removed per sensitivity perturbation.
    depot_effective_dose:
        Aggregate controlling absorbed dose ``sum(F_j D_j)``. When supplied it is
        used directly and is not multiplied by ``bioavailability`` again.
    depot_shape:
        Requested terminal input family for the flip-flop correction:
        ``"bolus"``, ``"rectangular"``, or ``"eta"``.
    depot_eta:
        Direct externally supplied terminal shape factor. When provided it defines
        the applied correction unless ``vss_anchor_mode="classify"``.
    depot_t_abs, depot_t_lag:
        Duration and optional lag of a rectangular depot-input window.
    Vss_ref:
        Optional apparent steady-state volume for the same observable concentration.
        It is only required for Vss-anchor diagnostics, classification, fallback,
        or explicit ``Vz >= Vss_ref`` enforcement.
    vss_anchor_mode:
        ``"off"`` leaves the requested correction unchanged. ``"diagnostic"``
        reports anchor-compatible ``theta_vss`` and ``eta_vss``. ``"classify"``
        uses ``eta_vss`` to choose bolus, rectangular, or incompatible.
    eta_bolus_rtol, eta_incompatible_tol:
        Numerical tolerances for Vss-anchor classification.
    enforce_vz_ge_vss:
        Optional user-asserted compatibility check. It defaults to ``False``
        because ``Vz^(C) >= Vss^(C)`` is not a universal ordering for arbitrary
        observables.
    fallback_to_vss:
        If True, and only for incompatible detected flip-flop corrections,
        returns ``Vss_ref`` as an explicit fallback.

    Returns
    -------
    tuple
        ``(Vz, CL_used, flag)`` where ``flag`` is True for flip-flop and False for
        non-flip-flop. If ``return_info`` is True, appends ``info``. If sensitivity
        is requested, appends ``{"Vz": value, "CL_used": value}``. When both are
        requested, the existing return ordering is preserved exactly.
    Notes
    -----
    The examples below use dimensionless NumPy arrays for simplicity. In practical
    use, the function is intended for concentration-time profiles with physically
    consistent units, for example:

    - time: h or day
    - concentration: mg/L
    - dose: mg
    - clearance: L/h
    - Vz, Vss: L

    If Pint quantities are supplied, dimensional consistency is preserved internally.

    The observable profiles ``c_iv`` and ``c_ev`` correspond to the same selected
    observable concentration ``c_obs(t) = C A(t)``. The function does not reconstruct
    ``C`` explicitly; all estimated quantities are therefore relative to the supplied
    observable signal.

    Examples
    --------
    Basic flip-flop estimation using the legacy bolus correction:
    >>> t = np.linspace(0, 24, 13)   # h
    >>> c_iv = 10.0 * np.exp(-0.25 * t)   # mg/L
    >>> c_ev = 4.0 * np.exp(-0.10 * t)    # mg/L
    The synthetic EV profile decays more slowly than the IV profile, producing an
operational flip-flop condition.

    >>> Vz, CL_used, flag = VCLz_moments(
    ...     t, c_iv, t, c_ev,
    ...     dose_ev=100.0,   # mg
    ...     tail=False,
    ...     r2_min=0.95,
    ... )
    >>> flag
    True
    >>> Vz > 0 and CL_used > 0
    True

    Same estimator with explicit EV bioavailability:
    >>> VCLz_moments(
    ...     t, c_iv, t, c_ev,
    ...     dose_ev=100.0,
    ...     bioavailability=0.7,
    ... )
    (Vz, CL_used, flipflop_flag)

    Externally supplied terminal clearance and aggregate controlling dose:
    >>> VCLz_moments(
    ...     t, c_iv, t, c_ev,
    ...     dose_ev=None,
    ...     CLz=1.8,                 # L/h
    ...     depot_effective_dose=70.0,  # mg
    ... )
    (Vz, CL_used, flipflop_flag)

    Flip-flop correction using a rectangular depot-input window:
    >>> VCLz_moments(
    ...     t, c_iv, t, c_ev,
    ...     dose_ev=None,
    ...     CLz=1.8,
    ...     depot_effective_dose=70.0,
    ...     depot_shape="rectangular",
    ...     depot_t_abs=1.0,   # h
    ... )
    (Vz, CL_used, flipflop_flag)

    Direct terminal shape-factor correction, useful when the aggregate terminal
    amplitude factor has been estimated or specified outside this function:
    >>> VCLz_moments(
    ...     t, c_iv, t, c_ev,
    ...     dose_ev=None,
    ...     CLz=1.8,                   # L/h
    ...     depot_effective_dose=70.0, # mg
    ...     depot_shape="eta",
    ...     depot_eta=1.2,             # dimensionless
    ... )
    (Vz, CL_used, flipflop_flag)

    Use a Vss anchor only as a diagnostic. This computes theta_vss and eta_vss in
    the returned info dictionary, but does not change the requested correction:
    >>> Vz, CL_used, flag, info = VCLz_moments(
    ...     t, c_iv, t, c_ev,
    ...     dose_ev=None,
    ...     CLz=1.8,                   # L/h
    ...     depot_effective_dose=70.0, # mg
    ...     Vss_ref=7.0,               # L, for the same observable c_obs(t)
    ...     vss_anchor_mode="diagnostic",
    ...     return_info=True,
    ... )
    >>> "eta_vss" in info and "theta_vss" in info
    True

    Use a Vss anchor to classify the correction. If eta_vss is compatible with a
    rectangular input, the final correction still uses the user-supplied depot_t_abs
    rather than solving an effective duration from Vss_ref:
    >>> Vz, CL_used, flag, info = VCLz_moments(
    ...     t, c_iv, t, c_ev,
    ...     dose_ev=None,
    ...     CLz=1.8,                   # L/h
    ...     depot_effective_dose=70.0, # mg
    ...     Vss_ref=7.0,               # L, for the same observable c_obs(t)
    ...     vss_anchor_mode="classify",
    ...     depot_t_abs=1.0,           # h
    ...     fallback_to_vss=True,
    ...     return_info=True,
    ... )
    >>> flag is True and info["vss_anchor_mode"] == "classify"
    True
    """
    depot_shape = _validate_choice(
        depot_shape,
        name="depot_shape",
        allowed=("bolus", "rectangular", "eta"),
    )
    vss_anchor_mode = _validate_choice(
        vss_anchor_mode,
        name="vss_anchor_mode",
        allowed=("off", "diagnostic", "classify"),
    )
    eta_bolus_rtol = _validate_nonnegative_float(eta_bolus_rtol, name="eta_bolus_rtol")
    eta_incompatible_tol = _validate_nonnegative_float(
        eta_incompatible_tol,
        name="eta_incompatible_tol",
    )
    if depot_eta is not None:
        _validate_positive_scalar(depot_eta, "depot_eta")
    if depot_t_abs is not None:
        _validate_positive_scalar(depot_t_abs, "depot_t_abs")
    _validate_nonnegative_scalar(depot_t_lag, "depot_t_lag")
    if Vss_ref is not None:
        _validate_positive_scalar(Vss_ref, "Vss_ref")

    bioavailability_ev_float = float(bioavailability)
    if not np.isfinite(bioavailability_ev_float) or bioavailability_ev_float <= 0.0:
        raise ValueError("bioavailability must be finite and > 0.")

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

    if CLz is None:
        _validate_positive_scalar(dose_ev, "dose_ev")
        CL = CL_moments(
            t_ev,
            c_ev,
            dose_ev,
            tail=tail,
            tail_fraction=tail_fraction,
            bioavailability=bioavailability_ev_float,
        )
        CL_used = CL
        clearance_source = "ev_CL"
        CLz_source = "ev_auc_estimate"
        CLz_terminal_validity = "not_guaranteed_for_general_C"
    else:
        _validate_positive_scalar(CLz, "CLz")
        CL_used = CLz
        CL = None
        clearance_source = "provided_CLz"
        CLz_source = "provided"
        CLz_terminal_validity = "user_supplied_or_structurally_assumed"

    Vz, flag, info = _VCLz_from_terminal_fits(
        fit_iv,
        fit_ev,
        CL_used,
        dose_ev,
        bioavailability=bioavailability_ev_float,
        eps=eps,
        flipflop_rtol=flipflop_rtol,
        CL_iv=CL,
        depot_effective_dose=depot_effective_dose,
        depot_shape=depot_shape,
        depot_eta=depot_eta,
        depot_t_abs=depot_t_abs,
        depot_t_lag=depot_t_lag,
        Vss_ref=Vss_ref,
        vss_anchor_mode=vss_anchor_mode,
        eta_bolus_rtol=eta_bolus_rtol,
        eta_incompatible_tol=eta_incompatible_tol,
        enforce_vz_ge_vss=enforce_vz_ge_vss,
        fallback_to_vss=fallback_to_vss,
    )
    info.update(
        {
            "clearance_source": clearance_source,
            "assumption_CL_used_equals_CLz": CLz is None,
            "bioavailability_ev": bioavailability_ev_float,
            "observable_semantics": "sampled_concentration_c_equals_C_A",
            "clearance_observable_reference": "same_as_input_concentration",
            "CLz_observable_reference": "same_as_input_concentration",
            "CLz_source": CLz_source,
            "CLz_terminal_validity": CLz_terminal_validity,
            "Vz_observable_reference": "same_as_input_concentration",
            "Vss_ref_observable_reference": (
                None if Vss_ref is None else "same_as_input_concentration"
            ),
            "validity_note": (
                "c_iv and c_ev are sampled observable concentrations c_obs(t)=C A(t); "
                "all reported apparent volumes and any supplied CLz or Vss_ref must "
                "refer to that same observable. When CLz is not provided, the "
                "function uses an EV-AUC-based apparent clearance for the supplied "
                "observable, which is not automatically a structurally justified "
                "terminal-mode CLz^(C) for arbitrary C."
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
                        depot_effective_dose=depot_effective_dose,
                        depot_shape=depot_shape,
                        depot_eta=depot_eta,
                        depot_t_abs=depot_t_abs,
                        depot_t_lag=depot_t_lag,
                        Vss_ref=Vss_ref,
                        vss_anchor_mode=vss_anchor_mode,
                        eta_bolus_rtol=eta_bolus_rtol,
                        eta_incompatible_tol=eta_incompatible_tol,
                        enforce_vz_ge_vss=enforce_vz_ge_vss,
                        fallback_to_vss=fallback_to_vss,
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

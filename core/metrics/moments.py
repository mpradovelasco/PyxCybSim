"""
core.metrics.moments
====================

Moment-based non-compartmental analysis (NCA) utilities for sampled
concentration-time profiles.

The module computes sampled moments

    M_m = int_{t_first}^b t^m c(t) dt,  m = 0, 1, 2, ...

where M_0 is AUC and M_1 is AUMC. The finite sampled interval is integrated
with a linear-up/log-down (LULD) rule. For extrapolation, b is infinity and the
terminal contribution starts at the last observation, using its measured
concentration and a log-linear fit on an admissible contiguous suffix. This follows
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
- ``VCLz_moments`` computes the terminal volume from paired IV/EV profiles of
    the same observable concentration using an externally supplied ``CLz``; it
    does not estimate clearance from AUC or dose internally.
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


def _moment_with_tail(
    observed: float, tlast: float, clast: float, lambda_z: float, order: int,
) -> tuple[float, float]:
    """Combine the observed integral and the tail anchored at its endpoint."""
    try:
        contribution = _tail_moment_from_lambda(tlast, clast, lambda_z, order)
    except ArithmeticError as exc:
        raise ValueError("non_finite_moment_extrapolation") from exc
    total = observed + contribution
    if not math.isfinite(total):
        raise ValueError("non_finite_moment_extrapolation")
    return total, contribution


def _fit_terminal_log_decay(
    t: np.ndarray, c: np.ndarray, *, eps: float, legacy_time_check: bool,
) -> tuple[float, float, float]:
    """Fit an integrated tail on an unfiltered candidate from a validated profile."""
    if np.any(c <= 0.0):
        raise ValueError("non_positive_terminal_points")
    if np.all(c == c[0]):
        raise ValueError("constant_terminal_samples")
    if legacy_time_check and np.allclose(t, t[0]):
        raise ValueError("insufficient_time_variation")
    try:
        slope, intercept, r_squared = _linear_regression_log(t, c)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
        raise ValueError("terminal_fit_failed") from exc
    lambda_z = -slope
    if not math.isfinite(lambda_z) or lambda_z <= eps:
        raise ValueError("non_positive_lambda_z")
    if not math.isfinite(intercept) or not math.isfinite(r_squared):
        raise ValueError("terminal_fit_failed")
    return lambda_z, intercept, r_squared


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
    legacy_time_check: bool,
) -> float:
    """Estimate relative lambda_z spread under leave-k-out tail refits."""
    if idx.size <= leave_k or idx.size - leave_k < min_tail_points:
        return float("nan")

    lambdas: list[float] = []
    for drop in combinations(idx.tolist(), leave_k):
        keep = np.array([ii for ii in idx.tolist() if ii not in drop], dtype=int)
        try:
            lambda_z, _, _ = _fit_terminal_log_decay(
                t[keep], c[keep], eps=eps, legacy_time_check=legacy_time_check,
            )
        except ValueError:
            continue
        lambdas.append(lambda_z)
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
    observed_moments: dict[int, float],
    tmax_idx: int,
    min_tail_points: int,
    sensitivity_k: int | None,
    eps: float,
    minimum_moment: float | None,
    legacy_time_check: bool,
    require_post_tmax: bool,
    max_auc_extrap_fraction: float | None = None,
    max_aumc_extrap_fraction: float | None = None,
) -> dict[str, Any]:
    """Evaluate one candidate terminal suffix using fit-quality diagnostics."""
    diag: dict[str, Any] = {
        "tail_indices": idx,
        "n_tail_points": int(idx.size),
        "effective_tail_fraction": float(idx[0]) / float(t.size),
        "source_tail_fractions": source_tail_fractions,
        "tail_starts_after_tmax": bool(idx[0] > tmax_idx),
        "valid": False,
        "rejection_reason": None,
        "lambda_z_num": float("nan"),
        "intercept": float("nan"),
        "r_squared": float("nan"),
        "adj_r_squared": float("nan"),
        "sensitivity": float("nan"),
        "auc_extrap_fraction": float("nan"),
        "aumc_extrap_fraction": float("nan"),
    }

    if idx.size < min_tail_points:
        diag["rejection_reason"] = "fewer_than_min_tail_points"
        return diag
    if require_post_tmax and not diag["tail_starts_after_tmax"]:
        diag["rejection_reason"] = "starts_at_or_before_tmax"
        return diag

    try:
        lambda_z, intercept, r2 = _fit_terminal_log_decay(
            t[idx], c[idx], eps=eps, legacy_time_check=legacy_time_check,
        )
    except ValueError as exc:
        diag["rejection_reason"] = str(exc)
        return diag

    try:
        integrated = {
            order: _moment_with_tail(observed, float(t[-1]), float(c[-1]), lambda_z, order)
            for order, observed in observed_moments.items()
        }
    except ValueError as exc:
        diag["rejection_reason"] = str(exc)
        return diag
    totals = {order: value for order, (value, _) in integrated.items()}
    if minimum_moment is not None and any(value <= minimum_moment for value in totals.values()):
        diag["rejection_reason"] = "non_physical_moment_extrapolation"
        return diag

    adj_r2 = 1.0 - (1.0 - r2) * (idx.size - 1) / (idx.size - 2)
    diag.update(
        {
            "valid": True,
            "lambda_z_num": float(lambda_z),
            "intercept": float(intercept),
            "r_squared": float(r2),
            "adj_r_squared": float(adj_r2),
            "moments": totals,
        }
    )
    for order, key in ((0, "auc_extrap_fraction"), (1, "aumc_extrap_fraction")):
        if order in integrated:
            total, contribution = integrated[order]
            if total > 0:
                diag[key] = contribution / total
    if sensitivity_k is not None:
        diag["sensitivity"] = _tail_candidate_lambda_sensitivity(
            t, c, idx, base_lambda=lambda_z, leave_k=sensitivity_k,
            min_tail_points=min_tail_points, eps=eps, legacy_time_check=legacy_time_check,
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


def _select_terminal_tail(
    t: np.ndarray,
    c: np.ndarray,
    *,
    moment_orders: tuple[int, ...],
    tail_method: TailMethod = "fraction",
    tail_fraction: float = 0.75,
    tail_fraction_grid: tuple[float, ...] | None = None,
    min_tail_points: int = 3,
    sensitivity_k: int | None = None,
    eps: float = 0.0,
    minimum_moment: float | None = None,
    legacy_time_check: bool = False,
    max_auc_extrap_fraction: float | None = None,
    max_aumc_extrap_fraction: float | None = None,
) -> dict[str, Any]:
    """Integrate the full observed profile and select an admissible terminal fit.

    Each candidate is the complete suffix from its fractional index through the
    observed endpoint. Adaptive selection first considers post-peak candidates.
    Among near-best adjusted R2 values, it prefers more points, then lower
    leave-k slope sensitivity, then the later start.
    """
    if c[-1] <= 0:
        raise ValueError(
            f"An infinite-horizon estimate requires a positive final sample (t={t[-1]}, c={c[-1]})."
        )
    adaptive = tail_method == "adaptive"
    grid = (_validate_tail_fraction_grid(tail_fraction_grid) if adaptive
            else (_validate_tail_fraction(tail_fraction),))
    min_tail_points = int(min_tail_points)
    if adaptive:
        sensitivity_k = 1 if sensitivity_k is None else int(sensitivity_k)
        if sensitivity_k <= 0:
            raise ValueError("sensitivity_k must be an integer >= 1.")
    if min_tail_points < 3:
        raise ValueError("min_tail_points must be an integer >= 3.")
    max_auc_extrap_fraction = _validate_optional_extrap_fraction(
        max_auc_extrap_fraction,
        "max_auc_extrap_fraction",
    )
    max_aumc_extrap_fraction = _validate_optional_extrap_fraction(
        max_aumc_extrap_fraction,
        "max_aumc_extrap_fraction",
    )
    try:
        observed_moments = {order: _luld_segments(t, c, order) for order in moment_orders}
    except ArithmeticError as exc:
        raise ValueError("non_finite_observed_moment") from exc
    if not all(math.isfinite(value) for value in observed_moments.values()):
        raise ValueError("non_finite_observed_moment")

    tmax_idx = int(np.argmax(c))
    candidate_map: dict[int, list[float]] = {}
    for frac in grid:
        candidate_map.setdefault(int(frac * t.size), []).append(frac)

    def evaluate(start: int, *, require_post_tmax: bool) -> dict[str, Any]:
        return _evaluate_terminal_tail_candidate(
            t, c, np.arange(start, t.size), source_tail_fractions=tuple(candidate_map[start]),
            observed_moments=observed_moments, tmax_idx=tmax_idx, min_tail_points=min_tail_points,
            sensitivity_k=sensitivity_k, eps=eps, minimum_moment=minimum_moment,
            legacy_time_check=legacy_time_check, require_post_tmax=require_post_tmax,
            max_auc_extrap_fraction=max_auc_extrap_fraction,
            max_aumc_extrap_fraction=max_aumc_extrap_fraction,
        )

    candidates = [evaluate(start, require_post_tmax=adaptive) for start in candidate_map]
    valid = [candidate for candidate in candidates if candidate["valid"]]
    valid_post_tmax_count = sum(candidate["tail_starts_after_tmax"] for candidate in valid)
    fallback_used = adaptive and not valid
    if fallback_used:
        candidates = [
            evaluate(start, require_post_tmax=False)
            if candidate["rejection_reason"] == "starts_at_or_before_tmax" else candidate
            for start, candidate in zip(candidate_map, candidates, strict=True)
        ]
        valid = [candidate for candidate in candidates if candidate["valid"]]

    if not valid:
        rejected = sorted(
            {candidate["rejection_reason"] for candidate in candidates if candidate["rejection_reason"]}
        )
        reasons = ", ".join(rejected)
        if adaptive:
            raise ValueError(f"Adaptive tail selection found no valid terminal suffix. Rejections: {reasons}")
        if max_auc_extrap_fraction is not None or max_aumc_extrap_fraction is not None:
            raise ValueError(f"Fixed tail_fraction did not satisfy the requested tail acceptance criteria: {reasons}.")
        raise ValueError(f"Invalid terminal tail: {reasons}")

    if adaptive:
        best_adj_r2 = max(candidate["adj_r_squared"] for candidate in valid)
        near_best = [candidate for candidate in valid
                     if candidate["adj_r_squared"] >= best_adj_r2 - _ADAPTIVE_ADJ_R2_TOLERANCE]

        def rank(candidate: dict[str, Any]) -> tuple[int, float, int]:
            sensitivity = candidate["sensitivity"]
            return (-candidate["n_tail_points"],
                    sensitivity if math.isfinite(sensitivity) else math.inf,
                    -int(candidate["tail_indices"][0]))

        selected = min(near_best, key=rank)
    else:
        selected = valid[0]
        selected["effective_tail_fraction"] = grid[0]

    return {
        "selected": selected,
        "candidates": candidates,
        "tail_fraction_grid": grid,
        "unique_candidate_count": len(candidate_map),
        "fallback_used": fallback_used,
        "fallback_reason": (
            "no valid terminal suffix started strictly after tmax; fell back to the best fitted "
            "positive suffix." if fallback_used else None
        ),
        "valid_post_tmax_candidate_count": valid_post_tmax_count,
        "valid_candidate_count": len(valid),
        "max_auc_extrap_fraction": max_auc_extrap_fraction,
        "max_aumc_extrap_fraction": max_aumc_extrap_fraction,
    }


def _tail_info_dict(
    diag: dict[str, Any],
    t: Any,
    c: Any,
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
        "tail_start_time": t[int(diag["tail_indices"][0])],
        "tail_end_time": t[int(diag["tail_indices"][-1])],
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
    else:
        info.update(extrapolation_start=t[-1], extrapolation_amplitude=c[-1],
                    extrapolation_amplitude_source="observed_endpoint")
    return info


def _integration_window_info(t: np.ndarray, *, tail: bool) -> dict[str, Any]:
    """Record the actual observed window in the supplied time coordinate."""
    start, end = float(t[0]), float(t[-1])
    return dict(integration_start=start, integration_end=end,
                integration_horizon=(start, math.inf if tail else end), truncated_start=start > 0)


def _trapezoid_moment_pair(t, c):
    """Historical endpoint trapezoids, including t*c for the first moment."""
    points = tuple(zip(t, c, strict=True))
    auc_value = sum(
        0.5 * (left[1] + right[1]) * (right[0] - left[0])
        for left, right in zip(points, points[1:], strict=False)
    )
    aumc_value = sum(
        0.5 * (left[0] * left[1] + right[0] * right[1]) * (right[0] - left[0])
        for left, right in zip(points, points[1:], strict=False)
    )
    return auc_value, aumc_value


def _legacy_dynamic_moments(t, c, dose):
    """Return (CL, observable MRT, Vss) with the dynamic adapter's exact rules.

    Profile filtering/order and explicit dose validation remain in the adapter.
    No new PK-profile, tail or LTI restrictions apply to this compatibility path.
    Names CL/Vss do not certify concentration dimensions for amount observations.
    """
    auc_value, aumc_value = _trapezoid_moment_pair(t, c)
    if not math.isfinite(auc_value) or auc_value <= 0.0:
        raise ValueError("requires positive finite AUC.")
    if not math.isfinite(aumc_value):
        raise ValueError("produced non-finite AUMC.")
    cl, mrt = dose / auc_value, aumc_value / auc_value
    return cl, mrt, cl * mrt


def _profile_moment_pair(t, c, *, method, tail, tail_method, tail_fraction,
                         tail_fraction_grid, min_tail_points,
                         max_auc_extrap_fraction, max_aumc_extrap_fraction):
    """One AUC/AUMC integration and one tail selection for the new profile API."""
    t_arr, c_arr = _validate_time_conc(strip_units_array(t), strip_units_array(c))
    if np.any(t_arr < 0) or np.any(c_arr < 0):
        raise ValueError("PK profile times and concentrations must be nonnegative.")
    if is_quantity(t) and not t.check("[time]"):
        raise ValueError("t must have time units.")
    if method not in ("luld", "trapezoid"):
        raise ValueError("method must be 'luld' or 'trapezoid'.")
    if method == "trapezoid" and tail:
        raise ValueError("method='trapezoid' requires tail=False.")
    tail_method = _validate_tail_method(tail_method)
    tail_fraction = _validate_tail_fraction(tail_fraction)
    if (isinstance(min_tail_points, (bool, np.bool_))
            or not isinstance(min_tail_points, (int, np.integer)) or min_tail_points < 3):
        raise ValueError("min_tail_points must be an integer >= 3.")
    max_auc_extrap_fraction = _validate_optional_extrap_fraction(
        max_auc_extrap_fraction, "max_auc_extrap_fraction")
    max_aumc_extrap_fraction = _validate_optional_extrap_fraction(
        max_aumc_extrap_fraction, "max_aumc_extrap_fraction")
    unitful = is_quantity(t) or is_quantity(c)
    time_unit = t.units if is_quantity(t) else (ureg.hour if unitful else None)
    output_unit = c.units if is_quantity(c) else (ureg.mg / ureg.L if unitful else None)
    info = dict(_integration_window_info(t_arr, tail=tail),
                method=method, time_origin=0.0, tail=bool(tail),
                tail_method=tail_method, tail_fraction=tail_fraction,
                time_unit=str(time_unit) if unitful else None,
                output_unit=str(output_unit) if unitful else None,
                auc_extrap_fraction=0.0, aumc_extrap_fraction=0.0)
    if tail:
        selection = _select_terminal_tail(
            t_arr, c_arr, moment_orders=(0, 1), tail_method=tail_method,
            tail_fraction=tail_fraction, tail_fraction_grid=tail_fraction_grid,
            min_tail_points=min_tail_points, sensitivity_k=1, minimum_moment=0.0,
            max_auc_extrap_fraction=max_auc_extrap_fraction,
            max_aumc_extrap_fraction=max_aumc_extrap_fraction,
        )
        selected = selection["selected"]
        info.update(fallback_used=selection["fallback_used"], fallback_reason=selection["fallback_reason"])
        if tail_method == "adaptive":
            info["tail_candidate_count"] = selection["unique_candidate_count"]
        time_profile = t_arr * time_unit if unitful else t_arr
        concentration_profile = c_arr * output_unit if unitful else c_arr
        info.update(_tail_info_dict(selected, time_profile, concentration_profile, tail_method=tail_method))
        auc_value, aumc_value = selected["moments"][0], selected["moments"][1]
    elif method == "trapezoid":
        auc_value, aumc_value = _trapezoid_moment_pair(t_arr, c_arr)
    else:
        auc_value = _luld_segments(t_arr, c_arr, 0)
        aumc_value = _luld_segments(t_arr, c_arr, 1)
    if (not np.isfinite(auc_value) or auc_value <= 0
            or not np.isfinite(aumc_value) or aumc_value < 0):
        raise ValueError("Profile requires positive finite AUC and nonnegative finite AUMC.")
    return (_moment_value_with_units(auc_value, t, c, 0),
            _moment_value_with_units(aumc_value, t, c, 1), info)


def MRT_moments(t, c, *, method="luld", tail=True, tail_method="fraction",
                tail_fraction=0.75, tail_fraction_grid=None, min_tail_points=3,
                max_auc_extrap_fraction=None, max_aumc_extrap_fraction=None,
                input_mrt=None, assume_lti=False, return_info=False):
    """Observable time centroid, optionally corrected for temporal input timing.

    The uncorrected MRT_y uses the supplied time origin and actual window.
    LULD integrates t*c using the concentration interpolant; finite trapezoids
    instead apply endpoint quadrature separately to c and t*c. No IV-origin
    sample is filtered. An infinite estimate requires a declining fit on a
    contiguous positive suffix of at least three samples through the endpoint.
    An inadmissible tail raises ValueError.

    input_mrt requires assume_lti=True, t[0]=0 and tail=True. This asserts a
    complete causal fixed-direction scalar convolution with finite moments,
    zero predose and known administration origin. These assumptions cannot be
    diagnosed from samples alone. The corrected MRT_y,system is not generally
    amount MRT_system. Route labels never infer input timing.

    Quantities retain the moments convention: hour for numeric t when c has
    units, mg/L for numeric c when t has units. Numeric input_mrt uses that
    coordinate; quantities must convert to its time unit. return_info includes
    both centroids, correction, integration bounds, units and tail diagnostics.
    """
    auc_value, aumc_value, info = _profile_moment_pair(
        t, c, method=method, tail=tail, tail_method=tail_method,
        tail_fraction=tail_fraction, tail_fraction_grid=tail_fraction_grid,
        min_tail_points=min_tail_points, max_auc_extrap_fraction=max_auc_extrap_fraction,
        max_aumc_extrap_fraction=max_aumc_extrap_fraction)
    observed = aumc_value / auc_value
    corrected, correction = None, None
    if input_mrt is not None:
        if not assume_lti or not tail or info["integration_start"] != 0.0:
            raise ValueError("Input correction requires assume_lti=True, origin t=0 and tail=True.")
        if is_quantity(input_mrt):
            if not is_quantity(observed):
                raise ValueError("Dimensional input_mrt requires profile time units.")
            try:
                correction = input_mrt.to(observed.units)
            except Exception as exc:
                raise ValueError("input_mrt must have compatible time units.") from exc
        else:
            correction = float(input_mrt)
            if is_quantity(observed):
                correction *= observed.units
        correction_num = float(strip_units_array(correction))
        if not np.isfinite(correction_num) or correction_num < 0:
            raise ValueError("input_mrt must be finite and nonnegative.")
        corrected = observed - correction
        if not np.isfinite(float(strip_units_array(corrected))) or corrected <= 0:
            raise ValueError("Input-corrected observable centroid must be positive and finite.")
    value = observed if corrected is None else corrected
    info.update(estimand="MRT_y" if corrected is None else "MRT_y,system",
                mrt_y=observed, mrt_y_system=corrected, input_mrt=correction,
                input_correction=correction, assume_lti=bool(assume_lti),
                auc=auc_value, aumc=aumc_value)
    return (value, info) if return_info else value


def _accumulation_profile(t, c):
    """Strict new-profile validation; legacy filtering/tails remain unchanged."""
    for values in (t, c):
        raw = np.asarray(values.magnitude if is_quantity(values) else values)
        if raw.ndim != 1 or raw.dtype.kind not in "iuf":
            raise ValueError("Accumulation profiles require one-dimensional real numeric arrays.")
    if is_quantity(t) and not t.check("[time]"):
        raise ValueError("Profile t must have time units.")
    times, values = _validate_time_conc(strip_units_array(t), strip_units_array(c))
    if np.any(times < 0) or np.any(values < 0):
        raise ValueError("Accumulation profiles must be nonnegative.")
    return times, values


def _profile_at_phase(t, c, phase, *, method="luld"):
    """Evaluate the enclosing segment, without rounding or extrapolation."""
    t, c = _accumulation_profile(t, c)
    if method not in ("luld", "trapezoid"):
        raise ValueError("method must be 'luld' or 'trapezoid'.")
    if not np.isfinite(phase) or not t[0] <= phase <= t[-1]:
        raise ValueError("phase is outside actual profile coverage.")
    i = min(int(np.searchsorted(t, phase, side="right"))-1, len(t)-2)
    fraction = (phase-t[i])/(t[i+1]-t[i])
    if method == "luld" and 0 < c[i+1] < c[i]:
        return float(np.exp((1-fraction)*np.log(c[i]) + fraction*np.log(c[i+1])))
    return float((1-fraction)*c[i] + fraction*c[i+1])


def _moment_interval(t, c, a, b, *, moment_order=0, method="luld"):
    """Integrate clipped enclosing segments; trapezoids retain t**m*c endpoints."""
    t, c = _accumulation_profile(t, c)
    if method not in ("luld", "trapezoid"):
        raise ValueError("method must be 'luld' or 'trapezoid'.")
    if (not np.isfinite(a) or not np.isfinite(b) or not t[0] <= a <= b <= t[-1]):
        raise ValueError("Interval is outside actual profile coverage.")
    if (isinstance(moment_order, (bool, np.bool_))
            or not isinstance(moment_order, (int, np.integer)) or moment_order < 0):
        raise ValueError("moment_order must be an integer >= 0.")
    if a == b:
        return 0.0
    knots = np.r_[a, t[(t > a) & (t < b)], b]
    values = [_profile_at_phase(t, c, x, method=method) for x in knots]
    total = 0.0
    for left, right, low, high in zip(knots[:-1], knots[1:], values[:-1], values[1:]):
        if method == "trapezoid":
            total += (right-left)*(left**moment_order*low + right**moment_order*high)/2
        elif moment_order == 0 and 0 < high < low:
            # Logarithmic mean, avoiding exp(k*absolute_time) and cancellation.
            delta = math.log(high)-math.log(low)
            total += low*(right-left)*math.expm1(delta)/delta if delta else low*(right-left)
        else:
            total += _segment_moment_luld(left, low, right, high, moment_order)
    return float(total)


def _sampled_accumulation_time(value, time_unit, name):
    if is_quantity(value):
        if time_unit is None:
            raise ValueError(f"Quantity {name} requires profile time units.")
        try:
            value = value.to(time_unit).magnitude
        except Exception as exc:
            raise ValueError(f"{name} must have compatible time units.") from exc
    raw = np.asarray(value)
    if raw.ndim != 0 or raw.dtype.kind not in "iuf" or not np.isfinite(raw):
        raise ValueError(f"{name} must be a finite real scalar.")
    return float(raw)


def _paired_accumulation_profiles(t, c, t_ss, c_ss):
    source_units = tuple(str(x.units) if is_quantity(x) else None for x in (t, c, t_ss, c_ss))
    unitful = [is_quantity(x) for x in (t, c, t_ss, c_ss)]
    if any(unitful) and not all(unitful):
        raise ValueError("Paired profiles require all time/output arrays unitful or all numeric.")
    if all(unitful):
        try:
            t_ss, c_ss = t_ss.to(t.units), c_ss.to(c.units)
        except Exception as exc:
            raise ValueError("Paired profiles require compatible time and output units.") from exc
    a, b = _accumulation_profile(t, c)
    x, y = _accumulation_profile(t_ss, c_ss)
    return a, b, x, y, source_units


def _require_cycle_coverage(t, tau):
    if tau <= 0 or t[0] != 0 or t[-1] < tau:
        raise ValueError("Require tau > 0, aligned origin t=0 and coverage through tau.")


def _sampled_accumulation_ratio(numerator, denominator):
    if not np.isfinite(denominator) or denominator <= 0:
        raise ValueError("Accumulation requires a strictly positive finite denominator.")
    value = numerator / denominator
    if not np.isfinite(numerator) or numerator < 0 or not np.isfinite(value):
        raise ValueError("Accumulation requires finite nonnegative exposure/response.")
    return float(value)


def Rbar_moments(t, c, tau, *, mode="single_dose", t_ss=None, c_ss=None,
                 method="luld", tail=True, tail_method="fraction", tail_fraction=0.75,
                 tail_fraction_grid=None, min_tail_points=3,
                 max_auc_extrap_fraction=None, max_aumc_extrap_fraction=None,
                 assume_lti=False, steady_state=False, return_info=False):
    """Predicted or descriptive interval-average accumulation, dimensionless.

    single_dose requires assume_lti=True, origin zero, coverage through tau,
    LULD and a valid infinite tail: AUC(0,inf)/AUC(0,tau). The assertion includes
    identical repeated dose, spatial direction and temporal shape. observed_cycles
    requires a second aligned profile, steady_state=True and tail=False; it
    compares only the observed [0,tau] areas, without LTI or infinite inference.
    Paired quantities must all carry compatible time/output units. Numeric
    tau uses the common time coordinate; single-profile units follow M1.
    Diagnostics record coverage, units, assumptions and tail selection/burden.
    """
    time_unit = t.units if is_quantity(t) else (ureg.hour if is_quantity(c) else None)
    tau = _sampled_accumulation_time(tau, time_unit, "tau")
    if mode == "single_dose":
        if not assume_lti or method != "luld" or not tail or t_ss is not None or c_ss is not None:
            raise ValueError("single_dose requires assume_lti=True, luld, tail=True and no second profile.")
        times, values = _accumulation_profile(t, c)
        _require_cycle_coverage(times, tau)
        area, _, info = _profile_moment_pair(
            t, c, method=method, tail=tail, tail_method=tail_method,
            tail_fraction=tail_fraction, tail_fraction_grid=tail_fraction_grid,
            min_tail_points=min_tail_points, max_auc_extrap_fraction=max_auc_extrap_fraction,
            max_aumc_extrap_fraction=max_aumc_extrap_fraction)
        numerator = float(strip_units_array(area))
        info.update(source_units=tuple(str(x.units) if is_quantity(x) else None for x in (t, c)),
                    coverage=((float(times[0]), float(times[-1])),))
    elif mode == "observed_cycles":
        if t_ss is None or c_ss is None or not steady_state or tail:
            raise ValueError("observed_cycles requires t_ss/c_ss, steady_state=True and tail=False.")
        times, values, ss_times, ss_values, source_units = _paired_accumulation_profiles(t, c, t_ss, c_ss)
        _require_cycle_coverage(times, tau)
        _require_cycle_coverage(ss_times, tau)
        numerator = _moment_interval(ss_times, ss_values, 0, tau, method=method)
        info = dict(source_units=source_units, tail=False,
                    coverage=((float(times[0]), float(times[-1])),
                              (float(ss_times[0]), float(ss_times[-1]))),
                    integration_horizon=(0.0, tau))
    else:
        raise ValueError("mode must be 'single_dose' or 'observed_cycles'.")
    denominator = _moment_interval(times, values, 0, tau, method=method)
    value = _sampled_accumulation_ratio(numerator, denominator)
    info.update(estimand="Rbar", mode=mode, tau=tau, numerator=numerator,
                denominator=denominator, method=method, integration_method=method,
                denominator_interval=(0.0, tau), time_unit=str(time_unit) if time_unit else None,
                assume_lti=bool(assume_lti), steady_state=bool(steady_state),
                same_dose_direction_shape=True, assumptions_verified=False)
    return (value, info) if return_info else value


def R_from_profiles(t, c, t_ss, c_ss, tau, phase, *, method="luld", side="right",
                    steady_state=False, return_info=False):
    """Descriptive y_ss/y_single at a common phase; no prediction or peak search.

    Caller asserts steady state, matched administration/observable, aligned
    post-dose starts and predose ends, with no unresolved interior jumps.
    Both profiles must cover [0,tau]; 0/right and tau/left are the endpoint
    conventions, never phase wrapping. No baseline subtraction is performed.
    Off-grid evaluation uses the enclosing LULD or linear segment. Paired
    quantities convert to common coordinates; the result is a float.
    """
    if not steady_state:
        raise ValueError("R_from_profiles requires steady_state=True.")
    times, values, ss_times, ss_values, source_units = _paired_accumulation_profiles(t, c, t_ss, c_ss)
    time_unit = t.units if is_quantity(t) else None
    tau = _sampled_accumulation_time(tau, time_unit, "tau")
    phase = _sampled_accumulation_time(phase, time_unit, "phase")
    _require_cycle_coverage(times, tau)
    _require_cycle_coverage(ss_times, tau)
    if (not 0 <= phase <= tau or side not in ("left", "right")
            or (phase == 0 and side == "left") or (phase == tau and side == "right")):
        raise ValueError("Require covered phase, valid side, and endpoints 0/right or tau/left.")
    denominator = _profile_at_phase(times, values, phase, method=method)
    numerator = _profile_at_phase(ss_times, ss_values, phase, method=method)
    value = _sampled_accumulation_ratio(numerator, denominator)
    info = dict(estimand="R(phase)", mode="observed_cycles", tau=tau, phase=phase,
                side=side, numerator=numerator, denominator=denominator,
                method=method, integration_method=method, source_units=source_units,
                time_unit=str(time_unit) if time_unit else None,
                coverage=((float(times[0]), float(times[-1])),
                          (float(ss_times[0]), float(ss_times[-1]))),
                steady_state=True, same_dose_direction_shape=True,
                matched_observable_origin_side=True, assumptions_verified=False)
    return (value, info) if return_info else value


def _exposure_scalar(value, name):
    """Validate a real numeric scalar without accepting arrays or coercing text."""
    raw = np.asarray(value)
    if raw.ndim != 0 or raw.dtype.kind not in "iuf":
        raise ValueError(f"{name} must be a finite real numeric scalar.")
    result = float(raw)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite (got {result}).")
    return result


def _bioavailability_exposures(auc_test, dose_test, auc_reference, dose_reference,
                             same_disposition):
    """Validate paired exposure coordinates; scientific matching is asserted only."""
    if same_disposition is not True:
        raise ValueError(
            "Require same_disposition=True: assert common clearance, the same "
            "observable and comparable complete exposure; these cannot be inferred."
        )
    inputs = (auc_test, dose_test, auc_reference, dose_reference)
    names = ("auc_test", "dose_test", "auc_reference", "dose_reference")
    unitful = tuple(is_quantity(x) for x in inputs)
    if any(unitful) and not all(unitful):
        raise ValueError("All four AUC/dose inputs must be quantities or all numeric.")
    source_units = dict(zip(names, (str(x.units) if q else None
                                   for x, q in zip(inputs, unitful))))
    exposure_unit = None
    if all(unitful):
        try:
            # Match both coordinates before normalizing, including hour/minute
            # and mass/volume scaling. No default units or mass/mole inference.
            inputs = (auc_test.magnitude, dose_test.magnitude,
                      auc_reference.to(auc_test.units).magnitude,
                      dose_reference.to(dose_test.units).magnitude)
            exposure_unit = str(auc_test.units / dose_test.units)
        except Exception as exc:
            raise ValueError("Require compatible AUC units and compatible dose units.") from exc
    at, dt, ar, dr = (_exposure_scalar(x, name) for x, name in zip(inputs, names))
    if at < 0 or ar <= 0 or dt <= 0 or dr <= 0:
        raise ValueError("Test AUC must be >= 0; reference AUC and both doses must be > 0.")
    test, reference = at / dt, ar / dr
    if (not math.isfinite(test) or not math.isfinite(reference) or reference <= 0
            or (at > 0 and test == 0)):
        raise ValueError("Dose-normalized exposures exceed finite positive floating-point range.")
    info = {
        "normalized_exposure_test": test,
        "normalized_exposure_reference": reference,
        "normalized_exposure_unit": exposure_unit,
        "source_units": source_units,
        "units": "dimensionless",
        "same_disposition": True,
        "assumptions_verified": False,
        "assumptions": (
            "Caller asserts common clearance and the same observable.",
            "Caller supplies comparable complete single-dose exposures or appropriately "
            "matched per-dose stationary-cycle exposures, not partial-window exposure.",
            "Each AUC uses its actual administered dose/impulse scale.",
            "Numeric coordinates are coherent; units alone do not establish scientific matching.",
        ),
    }
    return test, reference, info


def Frel_from_auc(auc_test, dose_test, auc_reference, dose_reference, *,
                  same_disposition=False, return_info=False):
    """Return (AUC_test / Dose_test) / (AUC_reference / Dose_reference).

    ``same_disposition=True`` explicitly asserts common clearance, the same
    observable and comparable complete single-dose or appropriately matched
    per-dose stationary-cycle exposure. These facts cannot be inferred from
    four scalars. Partial-window ratios are relative exposure, not claimed F.
    Matrix AUCs require their actual administered impulse scale; do not pair
    a normalized AUC with an unrelated dose. No profile/tail fitting is done.

    Supply all four inputs as coherent real numeric scalars or all as compatible
    quantities (AUC-to-AUC and dose-to-dose); coordinates are converted before
    division. Test AUC may be zero; reference AUC and doses must be positive.
    All inputs and the result must be finite. Frel may exceed one.
    Returns a dimensionless float, or ``(value, info)`` with normalized exposures,
    units and unverified caller assumptions when ``return_info=True``.

    An isolated AUC/dose identifies F/CL, not F and CL separately. Clearance
    derived from the same unknown-F exposure is not independent information.
    """
    test, reference, info = _bioavailability_exposures(
        auc_test, dose_test, auc_reference, dose_reference, same_disposition)
    value = test / reference
    if not math.isfinite(value) or (test > 0 and value == 0):
        raise ValueError(f"Frel={value} is outside representable floating-point range.")
    info["estimand"] = "Frel"
    return (value, info) if return_info else value


def Fabs_from_auc(auc_test, dose_test, auc_reference, dose_reference, *,
                  reference_fraction, same_disposition=False, return_info=False):
    """Return independently known reference_fraction * Frel_from_auc(...).

    All paired-exposure, unit and explicit ``same_disposition=True`` assertions
    of :func:`Frel_from_auc` apply. ``reference_fraction`` must be independently
    known for the same defined boundary, finite and in (0, 1]; numeric or
    dimensionless quantity values are accepted. An IV label alone does not
    establish F=1 at an arbitrary model boundary. Do not derive clearance from
    these same unknown-F AUC/dose data and feed it back as independent evidence.

    Returns a dimensionless float or ``(value, info)``. Fabs outside [0, 1]
    raises ValueError including the computed value; it is never clamped.
    This is not a structural, regional or first-pass bioavailability estimator.
    """
    if is_quantity(reference_fraction):
        try:
            reference_fraction = reference_fraction.to(ureg.dimensionless).magnitude
        except Exception as exc:
            raise ValueError("reference_fraction must be dimensionless.") from exc
    fraction = _exposure_scalar(reference_fraction, "reference_fraction")
    if not 0 < fraction <= 1:
        raise ValueError(f"reference_fraction must be in (0, 1] (got {fraction}).")
    relative, info = Frel_from_auc(
        auc_test, dose_test, auc_reference, dose_reference,
        same_disposition=same_disposition, return_info=True)
    value = fraction * relative
    if not 0 <= value <= 1:
        raise ValueError(f"Fabs={value} is outside [0, 1]; check data and asserted assumptions.")
    if relative > 0 and value == 0:
        raise ValueError(f"Fabs={value} underflowed floating-point range.")
    info.update(estimand="Fabs", reference_fraction=fraction, frel=relative)
    info["assumptions"] += (
        "Reference fraction is independently known for the same defined boundary; "
        "an IV label alone does not establish F=1.",
    )
    return (value, info) if return_info else value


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
    order, starting at the last observation and anchored to its measured value.

    Parameters
    ----------
    t, c:
        Time and concentration samples. They may be numeric arrays or pint
        Quantities. ``t`` must be strictly increasing. ``c`` must be finite.
    moment_order:
        Non-negative integer moment order. Use 0 for AUC, 1 for AUMC, 2 for the
        second raw time moment, etc.
    tail:
        If True, require a declining fit on the chosen contiguous positive suffix
        through the endpoint. An inadmissible tail raises ValueError. If False,
        integrate only over the supplied window.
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
    t_arr, c_arr = _validate_time_conc(strip_units_array(t), strip_units_array(c))
    tail_fraction = _validate_tail_fraction(tail_fraction)
    if tail:
        selection = _select_terminal_tail(
            t_arr, c_arr, moment_orders=(moment_order,), tail_fraction=tail_fraction,
            legacy_time_check=True,
        )
        value = selection["selected"]["moments"][moment_order]
    else:
        value = _luld_segments(t_arr, c_arr, moment_order=moment_order)
    return _moment_value_with_units(value, t, c, moment_order)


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
    ``AUC_first-inf = AUC_first-last + c_last/lambda_z`` when the tail fit is valid.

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
    CLz_used: Any,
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
    r"""Resolve the aggregate flip-flop correction factor η for the EV terminal-volume correction."""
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

    _s_ctrl: Any = None

    def _get_s_ctrl(context: str) -> Any:
        nonlocal _s_ctrl
        if _s_ctrl is None:
            if depot_effective_dose is None:
                raise ValueError(
                    f"depot_effective_dose (S_ctrl) must be provided for {context}. "
                    "VCLz_moments does not compute it from AUC or dose internally. "
                    "Pass the aggregate absorbed controlling depot dose explicitly."
                )
            _s_ctrl = _quantity_default_dose(
                _validate_positive_scalar(depot_effective_dose, "depot_effective_dose"),
                cp_z0_ev,
            )
        return _s_ctrl

    base_vz_term = CLz_used / lambda_z
    theta_vss = None
    eta_vss = None
    if vss_anchor_mode in ("diagnostic", "classify"):
        if Vss_ref is None:
            raise ValueError(
                f"Vss_ref is required when vss_anchor_mode={vss_anchor_mode!r}."
            )
        s = _get_s_ctrl(f"vss_anchor_mode={vss_anchor_mode!r}")
        if float(strip_units_array(s)) <= 0.0:
            raise ValueError(
                "depot_effective_dose must be finite and > 0 for Vss-anchor diagnostics."
            )
        theta_vss = cp_z0_ev * (base_vz_term - Vss_ref)
        eta_vss = float(strip_units_array(theta_vss / s))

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

    if eta_used is not None:
        s = _get_s_ctrl("flip-flop correction theta_z")
        theta_z: Any = s * eta_used
    else:
        theta_z = None

    return {
        "depot_shape_requested": depot_shape,
        "depot_shape_used": shape_used,
        "depot_eta_requested": depot_eta,
        "depot_eta_used": eta_used,
        "eta_used": eta_used,
        "depot_effective_dose": _s_ctrl,
        "theta_z": theta_z,
        "Vss_ref": Vss_ref,
        "theta_vss": theta_vss,
        "eta_vss": eta_vss,
        "vss_anchor_mode": vss_anchor_mode,
        "vss_anchor_classification": classification,
        "correction_compatible": compatible,
        "compatibility_reason": compatibility_reason,
        "fallback_used": False,
        "fallback_reason": None,
        "fallback_value": None,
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


def _legacy_profile_moments(
    t: Any,
    c: Any,
    *,
    include_aumc: bool,
    tail: bool,
    tail_method: TailMethod,
    tail_fraction: float,
    tail_fraction_grid: tuple[float, ...] | None,
    min_tail_points: int,
    sensitivity_k: int,
    max_auc_extrap_fraction: float | None,
    max_aumc_extrap_fraction: float | None,
    return_info: bool,
) -> tuple[dict[int, Any], dict[str, Any], np.ndarray | None]:
    """Integrate the profile used for legacy CL/Vss and reuse its selected fit."""
    t_arr, c_arr = _validate_time_conc(strip_units_array(t), strip_units_array(c))
    info: dict[str, Any] = {}
    if return_info:
        info.update(_integration_window_info(t_arr, tail=tail), tail_method=tail_method)

    indices = None
    if tail:
        adaptive = tail_method == "adaptive"
        # These routes already used a floor for fit and paired moments. A
        # diagnostic-only AUMC in unrestricted fixed CL cannot reject its AUC.
        paired_acceptance = adaptive or max_auc_extrap_fraction is not None or max_aumc_extrap_fraction is not None
        orders = (0, 1) if include_aumc or paired_acceptance else (0,)
        eps = 1e-12 if paired_acceptance else 0.0
        selection = _select_terminal_tail(
            t_arr, c_arr, moment_orders=orders, tail_method=tail_method,
            tail_fraction=tail_fraction, tail_fraction_grid=tail_fraction_grid,
            min_tail_points=min_tail_points if adaptive else 3,
            sensitivity_k=int(sensitivity_k) if adaptive or return_info else None,
            eps=eps, minimum_moment=eps if paired_acceptance else None,
            legacy_time_check=not adaptive,
            max_auc_extrap_fraction=max_auc_extrap_fraction,
            max_aumc_extrap_fraction=max_aumc_extrap_fraction,
        )
        selected = selection["selected"]
        numeric = selected["moments"]
        indices = selected["tail_indices"]
        if return_info:
            if 1 not in numeric:
                try:
                    aumc, tail_aumc = _moment_with_tail(
                        _luld_segments(t_arr, c_arr, 1), float(t_arr[-1]), float(c_arr[-1]),
                        selected["lambda_z_num"], 1,
                    )
                except (ArithmeticError, ValueError):
                    pass  # The diagnostic fraction remains NaN if AUMC is undefined.
                else:
                    if aumc > 0:
                        selected["aumc_extrap_fraction"] = tail_aumc / aumc
                selected["quality_class"], selected["quality_flags"] = _tail_quality_classification(selected)

            time_profile = t_arr * t.units if is_quantity(t) else t_arr
            if is_quantity(c):
                concentration_profile = c_arr * c.units
            elif is_quantity(t):
                concentration_profile = c_arr * (ureg.mg / ureg.L)
            else:
                concentration_profile = c_arr
            info.update(_tail_info_dict(selected, time_profile, concentration_profile, tail_method=tail_method))
            info.update(
                tail_fallback_used=bool(selection["fallback_used"]),
                tail_fallback_reason=selection["fallback_reason"],
                tail_valid_post_tmax_candidate_count=selection["valid_post_tmax_candidate_count"],
                tail_valid_candidate_count=selection["valid_candidate_count"],
                tail_max_auc_extrap_fraction=selection["max_auc_extrap_fraction"],
                tail_max_aumc_extrap_fraction=selection["max_aumc_extrap_fraction"],
            )
            if adaptive:
                info.update(
                    tail_fraction_grid=selection["tail_fraction_grid"],
                    tail_candidate_count=selection["unique_candidate_count"],
                    tail_candidates=[
                        _tail_info_dict(candidate, time_profile, concentration_profile, tail_method=tail_method)
                        for candidate in selection["candidates"]
                    ],
                )
                if include_aumc:
                    # Preserve the CL diagnostic of Vss using the same fitted pair.
                    info["cl_tail_info"] = _tail_info_dict(
                        selected, time_profile, concentration_profile, tail_method=tail_method,
                    )
                    info["tail_selection_differs_from_cl"] = False
    else:
        tail_fraction = _validate_tail_fraction(tail_fraction)
        orders = (0, 1) if include_aumc else (0,)
        numeric = {order: _luld_segments(t_arr, c_arr, order) for order in orders}
        if return_info:
            info.update(tail_fraction_selected=tail_fraction, n_tail_points=0, tail_indices=[])

    values = {order: _moment_value_with_units(value, t, c, order) for order, value in numeric.items()}
    return values, info, indices


def _moment_metric_sensitivity(
    t: Any,
    c: Any,
    dose: Any,
    metric_func,
    base: Any,
    *,
    tail_indices: np.ndarray | None,
    leave_k: int,
    **extra_kwargs: Any,
) -> float:
    """Leave-k-out sensitivity analysis for moment-derived metrics.

    Perturb the actual profile and selected indices of the base estimate. Each
    perturbation reselects its tail and contributes only if it is admissible.
    """
    if tail_indices is None:
        return float("nan")
    leave_k = int(leave_k)
    if leave_k <= 0:
        raise ValueError("sensitivity_k must be an integer >= 1.")
    if tail_indices.size <= leave_k:
        return float("nan")

    t = t.reshape(-1) if is_quantity(t) else np.asarray(t).ravel()
    c = c.reshape(-1) if is_quantity(c) else np.asarray(c).ravel()
    values: list[Any] = []
    for drop in combinations(tail_indices.tolist(), leave_k):
        mask = np.ones(t.size, dtype=bool)
        mask[list(drop)] = False
        if np.count_nonzero(mask) < 2:
            continue
        try:
            result = metric_func(t[mask], c[mask], dose, sensitivity_k=leave_k, **extra_kwargs)
        except (ValueError, ArithmeticError):
            continue
        values.append(result[0] if isinstance(result, tuple) else result)
    if len(values) < 2:
        return float("nan")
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

    The AUC uses the observed integration window and, when requested, a tail
    anchored at the last measured sample.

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
        If True, require an admissible declining fit on a contiguous positive
        suffix through the endpoint. An inadmissible tail raises ValueError.
        If False, use only the observed interval.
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

        Perturbations use the profile after the explicit ``iv_bolus`` filter.
        Inadmissible perturbations are excluded. Undefined sensitivity is NaN.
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
        (``confidence`` and ``tail_quality_class``). It also records the actual
        observed window and the extrapolation origin and measured amplitude.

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

    tail_options = dict(
        tail=tail, tail_method=tail_method, tail_fraction=tail_fraction,
        tail_fraction_grid=tail_fraction_grid, min_tail_points=min_tail_points,
        max_auc_extrap_fraction=max_auc_extrap_fraction,
        max_aumc_extrap_fraction=max_aumc_extrap_fraction,
    )
    moments, tail_info, tail_indices = _legacy_profile_moments(
        t_m, c_m, include_aumc=False, sensitivity_k=sensitivity_k, return_info=return_info, **tail_options,
    )
    AUC_inf = moments[0]
    if float(strip_units_array(AUC_inf)) <= 0.0 or not np.isfinite(float(strip_units_array(AUC_inf))):
        raise ValueError(f"AUC_inf must be finite and > 0. Got {AUC_inf}.")

    dose_eff = _quantity_default_dose(dose, AUC_inf)
    CL = (_F * dose_eff) / AUC_inf
    if float(strip_units_array(CL)) <= 0.0 or not np.isfinite(float(strip_units_array(CL))):
        raise ValueError(f"Non-physical CL: {CL}.")

    if sensitivity_analysis:
        sensitivity = _moment_metric_sensitivity(
            t_m, c_m, dose, CL_moments, CL, tail_indices=tail_indices,
            leave_k=sensitivity_k, bioavailability=bioavailability, **tail_options,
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

    The legacy label ``MRTsys`` in tuple position 4 means the observable
    centroid minus t_inf/2, including the selected finite window/origin filter.
    It is not automatically the true amount-based MRT_system.

    This correction follows the LTI decomposition of MRT into observable and input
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
        If True, require an admissible declining fit on a contiguous positive
        suffix through the endpoint. An inadmissible tail raises ValueError.
        If False, use only the observed interval.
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
        Perturbations use the profile after the explicit ``iv_bolus`` filter.
        Inadmissible perturbations are excluded. Undefined sensitivity is NaN.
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
        ``aumc_extrap_fraction``, and confidence/tail-quality metadata. It also
        records the actual observed window and the extrapolation origin and
        measured amplitude shared by AUC and AUMC.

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

    tail_options = dict(
        tail=tail, tail_method=tail_method, tail_fraction=tail_fraction,
        tail_fraction_grid=tail_fraction_grid, min_tail_points=min_tail_points,
        max_auc_extrap_fraction=max_auc_extrap_fraction,
        max_aumc_extrap_fraction=max_aumc_extrap_fraction,
    )
    moments, tail_info, tail_indices = _legacy_profile_moments(
        t_m, c_m, include_aumc=True, sensitivity_k=sensitivity_k, return_info=return_info, **tail_options,
    )
    AUC_inf, AUMC_inf = moments[0], moments[1]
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
            t_m, c_m, dose, Vss_moments, Vss, tail_indices=tail_indices,
            leave_k=sensitivity_k, t_inf=t_inf, bioavailability=bioavailability, **tail_options,
        )
        if return_info:
            tail_info["sensitivity"] = sensitivity
            return (*out, sensitivity, tail_info)
        return (*out, sensitivity)
    if return_info:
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
    CLz_used: Any,
    *,
    eps: float,
    flipflop_rtol: float,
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

    This helper implements the Vz algebra used by :func:`VCLz_moments` after
    terminal fits and the externally supplied ``CLz_used`` have been obtained.

    Decision logic
    --------------
        - If ``lambda_z_EV`` ≈ ``lambda_z_IV`` (within ``flipflop_rtol``):
            non-flip-flop → ``Vz = CLz_used / lambda_z_EV``. Depot correction
            inputs, Vss-anchor diagnostics/classification, and Vss fallback are
            skipped.
        - If ``lambda_z_EV < lambda_z_IV``: flip-flop →
            ``Vz = CLz_used / lambda_z_EV - theta_z / cp_z0_EV``.
        - If ``lambda_z_EV > lambda_z_IV``: incompatible paired profile; always
            raises regardless of ``fallback_to_vss``.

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
        depot_effective_dose,
        CLz_used,
    )

    no_flipflop = np.isclose(lambda_ev_num, lambda_iv_num, rtol=flipflop_rtol, atol=eps)
    if no_flipflop:
        Vz = CLz_used / lambda_ev
        flag = False
        correction_info: dict[str, Any] = {
            "depot_shape_requested": depot_shape,
            "depot_shape_used": None,
            "depot_eta_requested": None,
            "depot_eta_used": None,
            "eta_used": None,
            "depot_effective_dose": None,
            "theta_z": None,
            "Vss_ref": None,
            "theta_vss": None,
            "eta_vss": None,
            "vss_anchor_mode": vss_anchor_mode,
            "vss_anchor_mode_effective": "skipped",
            "vss_anchor_diagnostics_applied": False,
            "vss_anchor_skip_reason": "flipflop=False",
            "vss_anchor_classification": None,
            "fallback_used": False,
            "fallback_reason": None,
            "fallback_value": None,
            "correction_compatible": True,
            "compatibility_reason": "depot_and_vss_anchor_skipped_non_flipflop",
        }
    elif lambda_ev_num < lambda_iv_num:
        flag = True
        if enforce_vz_ge_vss and Vss_ref is None:
            raise ValueError("Vss_ref is required when enforce_vz_ge_vss=True.")
        if fallback_to_vss and Vss_ref is None:
            raise ValueError("Vss_ref is required when fallback_to_vss=True.")
        correction_info = _resolve_flipflop_eta(
            lambda_z=lambda_ev,
            lambda_z_num=lambda_ev_num,
            cp_z0_ev=cp_z0_ev,
            CLz_used=CLz_used,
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
                reason = correction_info.get("compatibility_reason", "unknown")
                raise ValueError(
                    f"Flip-flop correction is incompatible ({reason}). "
                    "Set fallback_to_vss=True to use Vss_ref as Vz fallback, or "
                    "review depot_shape / depot_effective_dose inputs."
                )
        else:
            theta_z = correction_info["theta_z"]
            if theta_z is None:
                raise ValueError(
                    "Flip-flop detected but theta_z is None after correction resolution. "
                    "Check vss_anchor_mode and depot inputs."
                )
            Vz = CLz_used / lambda_ev - theta_z / cp_z0_ev
    else:
        raise ValueError(
            f"EV terminal slope ({lambda_ev_num:.4g}) is faster than IV terminal slope "
            f"({lambda_iv_num:.4g}). Paired IV/EV profiles are incompatible. "
            "EV faster than IV is not hidden by fallback_to_vss."
        )

    if flag and enforce_vz_ge_vss and Vss_ref is not None:
        vz_num = float(strip_units_array(Vz))
        vss_num = float(strip_units_array(Vss_ref))
        if vz_num < vss_num - float(eps):
            raise ValueError(
                f"enforce_vz_ge_vss=True but Vz ({vz_num:.4g}) < Vss_ref ({vss_num:.4g}). "
                "Vz >= Vss is not universally guaranteed for arbitrary observables."
            )

    if float(strip_units_array(Vz)) <= 0.0 or not np.isfinite(float(strip_units_array(Vz))):
        raise ValueError(f"Non-physical Vz: {Vz}.")
    if float(strip_units_array(CLz_used)) <= 0.0 or not np.isfinite(float(strip_units_array(CLz_used))):
        raise ValueError(f"Non-physical CLz_used: {CLz_used}.")
    info = {
        "lambda_z_iv": fit_iv["lambda_z"],
        "lambda_z_ev": fit_ev["lambda_z"],
        "cp_z0_ev": cp_z0_ev,
        "c_obs_z0_ev": cp_z0_ev,
        "CLz_used": CLz_used,
        "CL_used": CLz_used,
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
    *,
    CLz: Any,
    min_terminal_points: int = 3,
    r2_min: float = 0.8,
    require_monotonic_terminal: bool = True,
    eps: float = 1e-10,
    flipflop_rtol: float = 0.05,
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
    r"""Compute terminal volume ``Vz`` from paired IV/EV terminal slopes using an externally
    supplied ``CLz``.

    ``VCLz_moments`` is a sampled-profile, semi-NCA helper for estimating the
    terminal apparent volume associated with a selected observable concentration

        c_obs(t) = C A(t).

    The same observable must be used for the IV profile, the EV profile, the
    terminal intercept, the supplied ``CLz``, and any supplied ``Vss_ref``. The
    function does not receive the structural observable row ``C`` and does not
    reconstruct it. It only operates on sampled concentration-time arrays and on
    an externally justified terminal clearance.

    The returned volume is therefore an observable-specific terminal volume,
    denoted conceptually as ``Vz^(C)``. For central plasma concentration,
    ``C = e_c^T / V_c`` and this reduces to the usual central-observation
    interpretation. For non-central or composite observables, all reported
    quantities remain tied to that same supplied signal.

    Clearance semantics
    -------------------
    ``CLz`` is mandatory and keyword-only. It must be the terminal clearance of
    the PK subsystem relative to the supplied observable concentration, not an
    automatically estimated ``Dose/AUC`` value. This is intentional:
    - the function does not estimate ``CL``;
    - the function does not estimate ``CL/F``;
    - the function does not estimate ``CLz`` from EV AUC;
    - no dose argument is accepted by this API.

    This avoids silently replacing a terminal-mode clearance by an
    input-dependent average apparent clearance. If ``CLz`` is not structurally
    justified for the selected observable, the resulting ``Vz`` is not
    scientifically interpretable even if the numerical calculation succeeds.

    Terminal-regime logic
    ---------------------
    The IV and EV terminal slopes are estimated independently by log-linear
    regression using :func:`_estimate_lambdaz`.

    Let ``lambda_z_iv`` and ``lambda_z_ev`` denote the fitted positive terminal
    decay rates.

    1. Non-flip-flop regime
       If ``lambda_z_ev`` is close to ``lambda_z_iv`` within ``flipflop_rtol``,
       the EV terminal phase is treated as disposition-controlled and
           Vz = CLz / lambda_z_ev.

       No depot correction is needed, and all depot-correction, Vss-anchor,
       and Vss-fallback arguments are ignored in this branch.

    2. Flip-flop regime
       If ``lambda_z_ev < lambda_z_iv``, the EV terminal phase is treated as
       absorption-controlled. The estimator applies the aggregate depot correction
           Vz = CLz / lambda_z_ev - theta_z / c_obs,z,ev(0),
       where ``c_obs,z,ev(0)`` is the zero-time extrapolated EV terminal
       concentration and

           theta_z = S_ctrl * eta.
       Here ``S_ctrl`` is the aggregate absorbed dose amplitude of the depot
       branch or branches controlling the terminal phase. It must be supplied
       explicitly as ``depot_effective_dose``. The function never computes
       ``S_ctrl`` from nominal dose or bioavailability.

    3. Incompatible paired profiles
       If ``lambda_z_ev > lambda_z_iv`` beyond tolerance, the paired IV/EV
       terminal regimes are incompatible with this procedure and a
       ``ValueError`` is raised. This condition is not hidden by
       ``fallback_to_vss``.

    Depot correction models
    -----------------------
    ``depot_shape`` selects how the dimensionless shape factor ``eta`` is obtained
    once flip-flop has been detected.

    ``"bolus"``
        Uses ``eta = 1``. This corresponds to an instantaneous effective depot
        loading with aggregate controlling dose ``S_ctrl = depot_effective_dose``.

    ``"rectangular"``
        Uses a finite zero-order input window of duration ``depot_t_abs`` and
        optional lag ``depot_t_lag``. The correction factor is
            eta = exp(lambda_z * depot_t_lag)
                  * (exp(lambda_z * depot_t_abs) - 1)
                    / (lambda_z * depot_t_abs).

        ``depot_t_abs`` must be supplied explicitly.

    ``"eta"``
        Uses a direct externally supplied dimensionless correction
        ``depot_eta``. This is appropriate when the aggregate terminal
        amplitude factor has been estimated or derived outside this function.

    Vss anchor modes
    ----------------
    ``Vss_ref`` is optional and must refer to the same observable concentration.
    It can be used for diagnostics, classification, or an explicit exploratory
    fallback. Vss-anchor diagnostics and depot-shape classification apply only
    after flip-flop has been detected. For non-flip-flop profiles these
    diagnostics are skipped, ``vss_anchor_mode`` is not honored, and ``Vz`` is
    returned as ``CLz / lambda_z_ev``.
    ``vss_anchor_mode="off"``
        Uses the requested depot correction directly.

    ``vss_anchor_mode="diagnostic"``
        Computes the anchor-compatible correction
            theta_vss = c_obs,z,ev(0) * (CLz / lambda_z_ev - Vss_ref)
        and the corresponding
            eta_vss = theta_vss / S_ctrl,
        but does not change the requested depot correction.

    ``vss_anchor_mode="classify"``
        Uses ``eta_vss`` to classify the correction as bolus-compatible,
        rectangular-compatible, ambiguous, or incompatible. If a rectangular
        correction is selected, ``depot_t_abs`` must still be supplied explicitly.
        The function does not solve an effective absorption duration from
        ``Vss_ref`` because that would force ``Vz`` toward the anchor by
        construction.

    ``fallback_to_vss=True``
        Allows returning ``Vss_ref`` only for incompatible detected flip-flop
        corrections. It is explicit, diagnostic, and should not be used as a
        default production estimator.

    Parameters
    ----------
    t_iv, c_iv:
        IV sampled observable concentration profile. ``t_iv`` must be strictly
        increasing. ``c_iv`` must be finite, and the terminal fit requires enough
        positive terminal samples.
    t_ev, c_ev:
        EV sampled observable concentration profile of the same observable as
        ``c_iv``.
    CLz:
        Mandatory keyword-only terminal clearance relative to the same observable
        concentration used in ``c_iv`` and ``c_ev``. May be numeric or a pint
        Quantity. It must be finite and strictly positive.
    min_terminal_points:
        Minimum number of positive samples required in each terminal regression.
    r2_min:
        Minimum accepted coefficient of determination for the log-linear terminal
        fit.
    require_monotonic_terminal:
        If True, candidate terminal suffixes with concentration increases are
        rejected.
    eps:
        Numerical tolerance used in slope comparison, positivity checks, and
        small-argument rectangular-window calculations.
    flipflop_rtol:
        Relative tolerance for treating IV and EV terminal slopes as equal.
    return_info:
        If True, append a diagnostics dictionary. Important keys include
        ``lambda_z_iv``, ``lambda_z_ev``, ``cp_z0_ev``, ``CLz_used``,
        ``CL_used`` as a backward-compatible alias, ``flipflop``,
        ``theta_z``, ``eta_used``, ``eta_vss``, ``theta_vss``,
        ``clearance_source``, and observable-reference metadata.
    sensitivity_analysis:
        If True, append a dictionary with leave-k-out sensitivity indices for
        ``Vz`` and ``CL_used``. The terminal windows are perturbed, but ``CLz``
        itself is kept fixed.
    sensitivity_k:
        Number of terminal points removed per leave-k-out perturbation.
    depot_effective_dose:
        Aggregate controlling absorbed depot dose ``S_ctrl``. Required only
        when flip-flop correction is needed. Ignored for non-flip-flop profiles,
        including when Vss-anchor diagnostics or classification are requested.
        It is used directly and is not multiplied by any bioavailability inside
        this function.
    depot_shape:
        One of ``"bolus"``, ``"rectangular"``, or ``"eta"``.
    depot_eta:
        Direct dimensionless shape factor. Required when ``depot_shape="eta"``.
    depot_t_abs:
        Duration of the rectangular input window. Required in detected
        flip-flop profiles when ``depot_shape="rectangular"`` or when
        ``vss_anchor_mode="classify"`` selects a rectangular-compatible
        correction.
    depot_t_lag:
        Optional lag before the rectangular input window begins. Defaults to zero.
    Vss_ref:
        Reference apparent steady-state volume for the same observable. Used
        only in detected flip-flop profiles for ``vss_anchor_mode`` values other
        than ``"off"``, for ``fallback_to_vss=True``, and for
        ``enforce_vz_ge_vss=True``. Ignored for non-flip-flop profiles.
    vss_anchor_mode:
        One of ``"off"``, ``"diagnostic"``, or ``"classify"``. Diagnostic and
        classification modes apply only to detected flip-flop profiles.
    eta_bolus_rtol:
        Relative tolerance used to classify ``eta_vss`` as bolus-compatible.
    eta_incompatible_tol:
        Lower tolerance margin used to classify ``eta_vss`` as incompatible.
    enforce_vz_ge_vss:
        If True, require ``Vz >= Vss_ref``. This is disabled by default because
        the ordering is not universal for arbitrary observables.
    fallback_to_vss:
        If True, return ``Vss_ref`` only when a detected flip-flop correction is
        classified as incompatible. Ignored for non-flip-flop profiles.

    Returns
    -------
    tuple
        By default returns
            (Vz, CLz_used, flag)
        where ``flag`` is True for detected flip-flop and False otherwise.
        ``CLz_used`` is the supplied ``CLz``.

        If ``sensitivity_analysis=True``, returns
            (Vz, CLz_used, flag, sensitivity)
        where ``sensitivity`` is a dictionary with keys ``"Vz"`` and
        ``"CL_used"``.

        If ``return_info=True``, appends the diagnostics dictionary at the end.
        When both sensitivity and info are requested, the return value is
            (Vz, CLz_used, flag, sensitivity, info).

    Notes
    -----
    The examples below use unitless NumPy arrays for compactness. In practical
    use, use consistent physical units, for example:
    - time: h or day;
    - concentration: mg/L;
    - ``CLz``: L/h or L/day;
    - ``depot_effective_dose``: mg;
    - ``Vz`` and ``Vss_ref``: L.
    If pint Quantities are supplied, dimensional consistency is preserved through
    the algebra.

    Examples
    --------
    Non-flip-flop profile pair. No depot correction is required because the IV
    and EV terminal slopes are indistinguishable:
    >>> t = np.linspace(0.0, 48.0, 25)
    >>> c_iv = 10.0 * np.exp(-0.25 * t)
    >>> c_ev = 4.0 * np.exp(-0.25 * t)
    >>> Vz, CLz_used, flag = VCLz_moments(
    ...     t, c_iv,
    ...     t, c_ev,
    ...     CLz=2.0,
    ...     r2_min=0.95,
    ... )
    >>> flag
    False
    >>> round(Vz, 6)
    8.0
    >>> CLz_used
    2.0

    Flip-flop with a bolus-equivalent aggregate depot correction. The EV terminal
    slope is slower than the IV terminal slope, so ``depot_effective_dose`` is
    required:
    >>> c_ev_ff = 4.0 * np.exp(-0.10 * t)
    >>> Vz, CLz_used, flag, info = VCLz_moments(
    ...     t, c_iv,
    ...     t, c_ev_ff,
    ...     CLz=2.0,
    ...     depot_effective_dose=10.0,
    ...     depot_shape="bolus",
    ...     r2_min=0.95,
    ...     return_info=True,
    ... )
    >>> flag
    True
    >>> info["depot_shape_used"]
    'bolus'
    >>> round(Vz, 6)
    17.5

    Flip-flop with a rectangular finite input window:
    >>> Vz_rect, CLz_used, flag, info = VCLz_moments(
    ...     t, c_iv,
    ...     t, c_ev_ff,
    ...     CLz=2.0,
    ...     depot_effective_dose=10.0,
    ...     depot_shape="rectangular",
    ...     depot_t_abs=4.0,
    ...     depot_t_lag=0.0,
    ...     r2_min=0.95,
    ...     return_info=True,
    ... )
    >>> flag
    True
    >>> info["depot_shape_used"]
    'rectangular'
    >>> Vz_rect > 0
    True

    Flip-flop with an externally supplied aggregate shape factor:
    >>> Vz_eta, CLz_used, flag, info = VCLz_moments(
    ...     t, c_iv,
    ...     t, c_ev_ff,
    ...     CLz=2.0,
    ...     depot_effective_dose=10.0,
    ...     depot_shape="eta",
    ...     depot_eta=1.2,
    ...     r2_min=0.95,
    ...     return_info=True,
    ... )
    >>> flag
    True
    >>> info["eta_used"]
    1.2
    >>> Vz_eta > 0
    True

    Vss-anchor diagnostic. The anchor-compatible ``theta_vss`` and ``eta_vss``
    are reported but do not alter the requested bolus correction:
    >>> Vz_diag, CLz_used, flag, info = VCLz_moments(
    ...     t, c_iv,
    ...     t, c_ev_ff,
    ...     CLz=2.0,
    ...     depot_effective_dose=10.0,
    ...     depot_shape="bolus",
    ...     Vss_ref=16.0,
    ...     vss_anchor_mode="diagnostic",
    ...     r2_min=0.95,
    ...     return_info=True,
    ... )
    >>> flag
    True
    >>> "theta_vss" in info and "eta_vss" in info
    True
    >>> info["depot_shape_used"]
    'bolus'

    Vss-anchor classification. If the anchor implies a rectangular-compatible
    correction, ``depot_t_abs`` must still be provided explicitly:
    >>> Vz_cls, CLz_used, flag, info = VCLz_moments(
    ...     t, c_iv,
    ...     t, c_ev_ff,
    ...     CLz=2.0,
    ...     depot_effective_dose=10.0,
    ...     Vss_ref=16.0,
    ...     vss_anchor_mode="classify",
    ...     depot_t_abs=4.0,
    ...     r2_min=0.95,
    ...     return_info=True,
    ... )
    >>> flag
    True
    >>> info["vss_anchor_mode"]
    'classify'
    >>> info["depot_shape_used"] in ("bolus", "rectangular")
    True

    Sensitivity analysis perturbs the terminal fits but keeps the supplied
    ``CLz`` fixed:
    >>> Vz_s, CLz_used, flag, sensitivity = VCLz_moments(
    ...     t, c_iv,
    ...     t, c_ev_ff,
    ...     CLz=2.0,
    ...     depot_effective_dose=10.0,
    ...     r2_min=0.95,
    ...     sensitivity_analysis=True,
    ... )
    >>> set(sensitivity) == {"Vz", "CL_used"}
    True
    >>> sensitivity["CL_used"] == 0.0
    True

    Pint quantities may be supplied. The returned ``Vz`` carries volume units
    when the input dimensions are consistent:
    >>> tq = t * ureg.hour
    >>> c_iv_q = c_iv * ureg.mg / ureg.L
    >>> c_ev_q = c_ev * ureg.mg / ureg.L
    >>> Vz_q, CLz_q, flag = VCLz_moments(
    ...     tq, c_iv_q,
    ...     tq, c_ev_q,
    ...     CLz=2.0 * ureg.L / ureg.hour,
    ...     r2_min=0.95,
    ... )
    >>> str(Vz_q.units)
    'liter'
    """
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
    _validate_positive_scalar(CLz, "CLz")
    
    CLz_used = CLz
    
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

    Vz, flag, info = _VCLz_from_terminal_fits(
        fit_iv,
        fit_ev,
        CLz_used,
        eps=eps,
        flipflop_rtol=flipflop_rtol,
        depot_effective_dose=depot_effective_dose,
        depot_shape=cast(Literal["bolus", "rectangular", "eta"], depot_shape),
        depot_eta=depot_eta,
        depot_t_abs=depot_t_abs,
        depot_t_lag=depot_t_lag,
        Vss_ref=Vss_ref,
        vss_anchor_mode=cast(Literal["off", "diagnostic", "classify"], vss_anchor_mode),
        eta_bolus_rtol=eta_bolus_rtol,
        eta_incompatible_tol=eta_incompatible_tol,
        enforce_vz_ge_vss=enforce_vz_ge_vss,
        fallback_to_vss=fallback_to_vss,
    )
    info.update(
        {
            "clearance_source": "provided_CLz",
            "observable_semantics": "sampled_concentration_c_equals_C_A",
            "clearance_observable_reference": "same_as_input_concentration",
            "CLz_observable_reference": "same_as_input_concentration",
            "CLz_source": "provided",
            "CLz_terminal_validity": "user_supplied_or_structurally_assumed",
            "Vz_observable_reference": "same_as_input_concentration",
            "Vss_ref_observable_reference": (
                None if (Vss_ref is None or not flag) else "same_as_input_concentration"
            ),
            "validity_note": (
                "CLz is externally supplied and must refer to the same observable as "
                "c_iv and c_ev. VCLz_moments does not compute CL, CL/F, or CLz from "
                "AUC. t_iv/c_iv and t_ev/c_ev are paired sampled profiles of the same "
                "observable concentration c_obs(t) = C A(t)."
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
                        CLz_used,
                        eps=eps,
                        flipflop_rtol=flipflop_rtol,
                        depot_effective_dose=depot_effective_dose,
                        depot_shape=cast(Literal["bolus", "rectangular", "eta"], depot_shape),
                        depot_eta=depot_eta,
                        depot_t_abs=depot_t_abs,
                        depot_t_lag=depot_t_lag,
                        Vss_ref=Vss_ref,
                        vss_anchor_mode=cast(Literal["off", "diagnostic", "classify"], vss_anchor_mode),
                        eta_bolus_rtol=eta_bolus_rtol,
                        eta_incompatible_tol=eta_incompatible_tol,
                        enforce_vz_ge_vss=enforce_vz_ge_vss,
                        fallback_to_vss=fallback_to_vss,
                    )
                except (ValueError, ZeroDivisionError, FloatingPointError):
                    continue
                vz_values.append(vz_i)
                cl_used_values.append(CLz_used)
        sensitivity = {
            "Vz": _relative_variation(vz_values, Vz),
            "CL_used": _relative_variation(cl_used_values, CLz_used),
        }
        out = (Vz, CLz_used, flag, sensitivity)
        if return_info:
            return (*out, info)
        return out
    if return_info:
        return Vz, CLz_used, flag, info
    return Vz, CLz_used, flag

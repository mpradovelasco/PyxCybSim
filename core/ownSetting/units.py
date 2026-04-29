"""
ownSetting.units
Centralized pint unit registry and shared unit helpers.

Conventions for PyxCybSim examples:
- time: hour
- volume: liter
- mass (dose): milligram
- concentration: milligram / liter
- rate constants (ka, lambda): 1 / hour
"""
from __future__ import annotations

from numbers import Real
from typing import Any

import numpy as np
from pint import UnitRegistry

# Single shared registry for the project
ureg = UnitRegistry(autoconvert_offset_to_baseunit=True)
Q_ = ureg.Quantity

# Convenience units
hour = ureg.hour
liter = ureg.liter
milligram = ureg.milligram


# -----------------------------------------------------------------------------
# Basic quantity predicates / normalization
# -----------------------------------------------------------------------------

def is_quantity(x: Any) -> bool:
    """Return True for pint-like quantities using duck typing."""
    return hasattr(x, "magnitude") and hasattr(x, "units") and hasattr(x, "to")


def as_quantity(x: Any, unit: Any) -> Any:
    """Return ``x`` as a quantity expressed in ``unit``."""
    if is_quantity(x):
        return x.to(unit)
    return Q_(x, unit)


def magnitude_in(x: Any, unit: Any) -> Any:
    """Return the magnitude of ``x`` expressed in ``unit``."""
    return as_quantity(x, unit).magnitude


def normalize_unit_like(unit: Any | None) -> str | None:
    """Normalize a unit-like specification to a canonical string or None."""
    if unit is None:
        return None

    if isinstance(unit, str):
        s = unit.strip()
        if not s:
            return None
        if "ureg." in s:
            raise ValueError(
                f"Invalid unit string {unit!r}. Use a real unit name like 'h' or 'nmol/h', "
                "or pass the Pint unit object directly, e.g. ureg.h."
            )
        return s

    if hasattr(unit, "units"):
        try:
            return str(unit.units).strip()
        except Exception:
            pass

    try:
        s = str(unit).strip()
    except Exception as exc:
        raise TypeError(f"Unsupported unit specification: {unit!r}") from exc

    if not s:
        return None
    if "ureg." in s:
        raise ValueError(
            f"Invalid unit specification {unit!r}. Pass the Pint unit object itself, "
            "not the string 'ureg.xxx'."
        )
    return s


def parse_unit_like(unit: Any | None) -> Any | None:
    """Parse a unit-like object to a pint Unit when possible, preserving None."""
    if unit is None:
        return None
    if isinstance(unit, str):
        return ureg.parse_units(unit)
    return unit


# -----------------------------------------------------------------------------
# Magnitude extraction / array conversion
# -----------------------------------------------------------------------------

def strip_units_array(x: Any) -> np.ndarray | float:
    """
    Return magnitudes (float/ndarray float) from x.

    Accepts:
      - pint.Quantity scalar
      - array-like of numbers
      - array-like of pint.Quantity with convertible units

    Raises:
      ValueError if units are not convertible
      TypeError if input is neither numeric nor Quantity-like
    """
    if is_quantity(x):
        return x.magnitude

    arr = np.asarray(x, dtype=object)
    if arr.size == 0:
        return np.asarray(arr, dtype=float)

    if all(is_quantity(q) for q in arr.flat):
        ref_units = arr.flat[0].units
        try:
            mags = [q.to(ref_units).magnitude for q in arr.flat]
        except Exception as exc:
            raise ValueError(f"Non-convertible or heterogeneous units in array: {exc}") from exc
        return np.asarray(mags, dtype=float).reshape(arr.shape)

    try:
        return np.asarray(x, dtype=float)
    except Exception as exc:
        raise TypeError(f"Input is not numeric and not a pint.Quantity array: {exc}") from exc


def to_float_array(x: Any) -> np.ndarray:
    """Convert array-like possibly containing quantities into float magnitudes."""
    try:
        return np.asarray(strip_units_array(x), dtype=float)
    except Exception:
        if is_quantity(x):
            return np.asarray(x.magnitude, dtype=float)
        return np.asarray(x, dtype=float)


def maybe_attach_unit(arr: np.ndarray, unit: Any, *, enabled: bool) -> Any:
    """Attach ``unit`` to an ndarray as a vectorial quantity when enabled."""
    if enabled and unit is not None:
        return np.asarray(arr) * unit
    return arr


# -----------------------------------------------------------------------------
# Time conversion helpers
# -----------------------------------------------------------------------------

def to_float_time(t: Any, t_unit: Any) -> float:
    """Convert a time scalar to float in ``t_unit``."""
    if is_quantity(t):
        unit_eff = t_unit if t_unit is not None else getattr(t, "units", None)
        if unit_eff is None:
            raise ValueError("t_unit is None for quantity-valued time scalar")
        return float(t.to(unit_eff).magnitude)
    return float(t)


def to_float_array_time(t: Any, t_unit: Any) -> np.ndarray:
    """Convert a time-like vector to float ndarray in ``t_unit``."""
    if is_quantity(t):
        unit_eff = t_unit if t_unit is not None else getattr(t, "units", None)
        if unit_eff is None:
            raise ValueError("t_unit is None for quantity-valued time grid")
        return np.asarray(t.to(unit_eff).magnitude, dtype=float)
    return np.asarray(t, dtype=float)


def to_float_array_time_any(x: Any, t_unit: Any) -> np.ndarray | None:
    """Permissive time conversion supporting scalars, vectors, and sequences of quantities."""
    if x is None:
        return None
    if is_quantity(x):
        unit_eff = t_unit if t_unit is not None else getattr(x, "units", None)
        if unit_eff is None:
            raise ValueError("t_unit is None for quantity-valued time input")
        return np.asarray(x.to(unit_eff).magnitude, dtype=float).reshape(-1)
    if isinstance(x, (list, tuple, np.ndarray)):
        if len(x) == 0:
            return np.asarray([], dtype=float)
        if is_quantity(x[0]):
            unit_eff = t_unit if t_unit is not None else getattr(x[0], "units", None)
            if unit_eff is None:
                raise ValueError("t_unit is None for quantity-valued time input")
            return np.asarray([xi.to(unit_eff).magnitude for xi in x], dtype=float).reshape(-1)
        return np.asarray(x, dtype=float).reshape(-1)
    return np.asarray([to_float_time(x, t_unit)], dtype=float)


def _is_scalar_dimensionless_unit(unit: Any) -> bool:
    return isinstance(unit, Real) and not isinstance(unit, bool)


def _is_dimensionless_unit_like(unit: Any) -> bool:
    if unit is None:
        return True
    if _is_scalar_dimensionless_unit(unit):
        return True
    try:
        parsed = parse_unit_like(unit)
        return bool((1 * parsed).dimensionless)
    except Exception:
        return False


def _units_compatible(unit_a: Any | None, unit_b: Any | None) -> bool:
    """Return True when two unit-like specs are mutually convertible."""
    if unit_a is None or unit_b is None:
        return True
    if _is_dimensionless_unit_like(unit_a) and _is_dimensionless_unit_like(unit_b):
        return True
    ua = parse_unit_like(unit_a)
    ub = parse_unit_like(unit_b)
    try:
        (1 * ua).to(ub)
        return True
    except Exception:
        return False


def resolve_time_unit(
    x: Any,
    *,
    canonical_unit: Any = None,
    execution_unit: Any = None,
    quantity_name: str = "time",
    canonical_t_unit: Any = None,
    t_unit: Any = None,
) -> Any:
    """Resolve the canonical time unit used for numerical execution.

    Parameters
    ----------
    x
        Time-like input used only for unit inference/validation (typically the
        external output grid ``t``).
    canonical_unit, canonical_t_unit
        Canonical/internal execution unit declared by model metadata.
        ``canonical_t_unit`` is accepted as a backward-compatible alias.
    execution_unit, t_unit
        Optional execution-unit fallback requested by the caller. It is used
        only when canonical metadata is unavailable. ``t_unit`` is accepted as
        a backward-compatible alias.

    Notes
    -----
    Priority is:
        1. canonical metadata unit
        2. explicit execution-unit fallback
        3. inferred unit from ``x``

    If both canonical metadata and a caller fallback are present, the canonical
    unit wins. In that case we still validate that both are convertible so unit
    mismatches do not remain silent.
    """
    if canonical_unit is not None and canonical_t_unit is not None:
        raise ValueError("Use only one of canonical_unit or canonical_t_unit")
    if execution_unit is not None and t_unit is not None:
        raise ValueError("Use only one of execution_unit or t_unit")

    canonical_unit_eff = canonical_unit if canonical_unit is not None else canonical_t_unit
    execution_unit_eff = execution_unit if execution_unit is not None else t_unit
    inferred_input_unit = infer_common_unit(x)

    if canonical_unit_eff is not None:
        if execution_unit_eff is not None and not _units_compatible(execution_unit_eff, canonical_unit_eff):
            raise ValueError(
                f"Requested execution {quantity_name}_unit {execution_unit_eff!r} is not compatible with "
                f"canonical {quantity_name}_unit {canonical_unit_eff!r}."
            )
        if inferred_input_unit is not None and not _units_compatible(inferred_input_unit, canonical_unit_eff):
            raise ValueError(
                f"Input {quantity_name} unit {inferred_input_unit!r} is not compatible with "
                f"canonical {quantity_name}_unit {canonical_unit_eff!r}."
            )
        return canonical_unit_eff

    if execution_unit_eff is not None:
        if inferred_input_unit is not None and not _units_compatible(inferred_input_unit, execution_unit_eff):
            raise ValueError(
                f"Input {quantity_name} unit {inferred_input_unit!r} is not compatible with "
                f"requested execution {quantity_name}_unit {execution_unit_eff!r}."
            )
        return execution_unit_eff

    return inferred_input_unit


def resolve_input_rate_unit(
    *,
    canonical_unit: Any = None,
    canonical_u_unit: Any = None,
    A_unit: Any = None,
    t_unit: Any = None,
    quantity_name: str = "input",
) -> Any:
    """Resolve the canonical execution unit for an input-rate quantity.

    Priority is:
        1. explicit canonical input-rate unit (``u_unit`` metadata)
        2. derived unit from ``A_unit / t_unit`` when both are available
        3. otherwise ``None``

    Notes
    -----
    This helper is intentionally conservative: unlike ``resolve_time_unit`` it
    does not infer a unit from runtime values. When an input carries quantities,
    callers should provide either an explicit canonical ``u_unit`` or enough
    model metadata to derive it as ``A_unit / t_unit``.
    """
    if canonical_unit is not None and canonical_u_unit is not None:
        raise ValueError("Use only one of canonical_unit or canonical_u_unit")

    canonical_unit_eff = canonical_unit if canonical_unit is not None else canonical_u_unit
    derived_unit = None
    if A_unit is not None and t_unit is not None:
        derived_unit = parse_unit_like(A_unit) / parse_unit_like(t_unit)

    if canonical_unit_eff is not None and derived_unit is not None:
        if not _units_compatible(canonical_unit_eff, derived_unit):
            raise ValueError(
                f"Canonical {quantity_name}_unit {canonical_unit_eff!r} is not compatible with "
                f"derived {quantity_name}_unit {derived_unit!r} from A_unit/t_unit."
            )

    return canonical_unit_eff if canonical_unit_eff is not None else derived_unit


def input_to_float_array_in_unit(x: Any, target_unit: Any, *, name: str) -> np.ndarray:
    """Convert a scalar/vector input to float magnitudes in ``target_unit``.

    Plain numeric values are returned unchanged as floats. Quantity-valued
    inputs require ``target_unit`` so that magnitudes are converted to the
    canonical execution unit before numerical propagation.
    """
    if is_quantity(x):
        if target_unit is None:
            raise ValueError(
                f"{name} carries units but no canonical target unit is defined"
            )
        return np.asarray(x.to(target_unit).magnitude, dtype=float).reshape(-1)

    arr = np.asarray(x, dtype=object).reshape(-1)
    if arr.size == 0:
        return np.asarray([], dtype=float)

    out: list[float] = []
    for xi in arr:
        if is_quantity(xi):
            if target_unit is None:
                raise ValueError(
                    f"{name} carries units but no canonical target unit is defined"
                )
            out.append(float(xi.to(target_unit).magnitude))
        else:
            out.append(float(xi))
    return np.asarray(out, dtype=float).reshape(-1)


# -----------------------------------------------------------------------------
# State/unit resolution helpers
# -----------------------------------------------------------------------------

def iter_quantity_entries(x: Any) -> list[Any]:
    """Return entries of a state-like object preserving quantity entries."""
    if is_quantity(x):
        mag = np.asarray(x.magnitude, dtype=object).reshape(-1)
        return [mi * x.units for mi in mag]
    arr = np.asarray(x, dtype=object).reshape(-1)
    return list(arr)


def infer_common_unit(x: Any) -> Any:
    """Infer a common compatible unit from a scalar/vector input when possible."""
    if is_quantity(x):
        return x.units
    units = []
    for xi in iter_quantity_entries(x):
        if is_quantity(xi):
            units.append(xi.units)
    if not units:
        return None
    first = units[0]
    for ui in units[1:]:
        try:
            (1 * ui).to(first)
        except Exception as exc:
            raise ValueError(
                "Input contains quantities with incompatible units; "
                "homogenize the values or pass an explicit target unit."
            ) from exc
    return first


def state_to_float_array_in_unit(x: Any, target_unit: Any, *, name: str) -> np.ndarray:
    """Convert a state-like vector to float magnitudes in ``target_unit``."""
    if is_quantity(x):
        if target_unit is None:
            raise ValueError(
                f"{name} carries units but no canonical target unit is defined"
            )
        return np.asarray(x.to(target_unit).magnitude, dtype=float).reshape(-1)

    arr = np.asarray(x, dtype=object).reshape(-1)
    if arr.size == 0:
        return np.asarray([], dtype=float)

    out: list[float] = []
    for xi in arr:
        if is_quantity(xi):
            if target_unit is None:
                raise ValueError(
                    f"{name} carries units but no canonical target unit is defined"
                )
            out.append(float(xi.to(target_unit).magnitude))
        else:
            out.append(float(xi))
    return np.asarray(out, dtype=float).reshape(-1)


def resolve_state_units(
    x: Any,
    *,
    canonical_unit: Any = None,
    out_unit: Any = None,
    quantity_name: str = "state",
    canonical_A_unit: Any = None,
    A_out_unit: Any = None,
) -> tuple[Any, Any]:
    """Resolve canonical and output units for state-like trajectories/ICs.

    Backward compatibility
    ----------------------
    Historical callers in the simulation layers use the keyword names
    ``canonical_A_unit`` and ``A_out_unit``. Those aliases are accepted here so
    the shared helper can replace the former per-module private helpers without
    touching the higher layers.
    """
    if canonical_unit is not None and canonical_A_unit is not None:
        raise ValueError("Use only one of canonical_unit or canonical_A_unit")
    if out_unit is not None and A_out_unit is not None:
        raise ValueError("Use only one of out_unit or A_out_unit")

    canonical_unit_eff = canonical_unit if canonical_unit is not None else canonical_A_unit
    out_unit_eff = out_unit if out_unit is not None else A_out_unit

    inferred_input_unit = infer_common_unit(x)
    if canonical_unit_eff is None and (inferred_input_unit is not None or out_unit_eff is not None):
        raise ValueError(
            f"Model metadata must define canonical {quantity_name}_unit when "
            f"{quantity_name} or its output unit use quantities."
        )
    resolved_out = out_unit_eff if out_unit_eff is not None else inferred_input_unit
    if resolved_out is None:
        resolved_out = canonical_unit_eff
    return canonical_unit_eff, resolved_out


def state_output_from_canonical(
    A: np.ndarray,
    *,
    canonical_unit: Any = None,
    out_unit: Any = None,
    canonical_A_unit: Any = None,
    A_out_unit: Any = None,
) -> Any:
    """Materialize a canonical float state array as plain ndarray or quantity.

    Accepts both the generic keyword names (``canonical_unit``, ``out_unit``)
    and the historical state-specific aliases (``canonical_A_unit``,
    ``A_out_unit``).
    """
    if canonical_unit is not None and canonical_A_unit is not None:
        raise ValueError("Use only one of canonical_unit or canonical_A_unit")
    if out_unit is not None and A_out_unit is not None:
        raise ValueError("Use only one of out_unit or A_out_unit")

    canonical_unit_eff = canonical_unit if canonical_unit is not None else canonical_A_unit
    out_unit_eff = out_unit if out_unit is not None else A_out_unit

    A = np.asarray(A, dtype=float)
    if out_unit_eff is None:
        return A
    if canonical_unit_eff is None:
        raise ValueError("Cannot materialize quantity output without a canonical unit")
    if _is_dimensionless_unit_like(canonical_unit_eff) and _is_dimensionless_unit_like(out_unit_eff):
        return A
    q = A * canonical_unit_eff
    try:
        return q.to(out_unit_eff)
    except Exception as exc:
        raise ValueError(
            f"Incompatible output unit {out_unit_eff!r} for canonical unit {canonical_unit_eff!r}"
        ) from exc


# -----------------------------------------------------------------------------
# Scalar unit conversion helpers
# -----------------------------------------------------------------------------

_MASS_FACTORS = {
    "ug": 1e-6,
    "mcg": 1e-6,
    "mg": 1e-3,
    "g": 1.0,
    "kg": 1e3,
}
_AMOUNT_FACTORS = {
    "pmol": 1e-12,
    "picomol": 1e-12,
    "picomole": 1e-12,
    "nmol": 1e-9,
    "nanomol": 1e-9,
    "nanomole": 1e-9,
    "umol": 1e-6,
    "micromol": 1e-6,
    "micromole": 1e-6,
    "mmol": 1e-3,
    "millimol": 1e-3,
    "millimole": 1e-3,
    "mol": 1.0,
    "mole": 1.0,
}
_TIME_FACTORS = {
    "s": 1.0,
    "sec": 1.0,
    "second": 1.0,
    "min": 60.0,
    "h": 3600.0,
    "hr": 3600.0,
    "hour": 3600.0,
    "d": 86400.0,
    "day": 86400.0,
}
_UNIT_ALIASES = {
    "mole": "mol",
    "nanomole": "nmol",
    "nanomol": "nmol",
    "micromole": "umol",
    "micromol": "umol",
    "millimole": "mmol",
    "millimol": "mmol",
    "picomole": "pmol",
    "picomol": "pmol",
    "hour": "h",
    "hr": "h",
    "day": "d",
    "second": "s",
    "sec": "s",
}


def fallback_unit_factor(unit: str) -> tuple[float, tuple[int, int, int]]:
    """Fallback scalar conversion factor and coarse dimensions for simple units."""
    u = normalize_unit_like(unit)
    if u is None:
        raise ValueError("Unit cannot be empty")
    u = _UNIT_ALIASES.get(u, u)
    if "/" in u:
        num, den = [part.strip() for part in u.split("/", 1)]
        fn, dn = fallback_unit_factor(num)
        fd, dd = fallback_unit_factor(den)
        dims = (dn[0] - dd[0], dn[1] - dd[1], dn[2] - dd[2])
        return fn / fd, dims
    if u in _MASS_FACTORS:
        return _MASS_FACTORS[u], (1, 0, 0)
    if u in _AMOUNT_FACTORS:
        return _AMOUNT_FACTORS[u], (0, 1, 0)
    if u in _TIME_FACTORS:
        return _TIME_FACTORS[u], (0, 0, 1)
    raise ValueError(f"Unsupported unit for fallback conversion: {unit!r}")


def convert_scalar_unit_without_pint(value: float, *, src_unit: str, dst_unit: str) -> float:
    """Convert a scalar numeric value between compatible simple units without Pint."""
    src_factor, src_dims = fallback_unit_factor(src_unit)
    dst_factor, dst_dims = fallback_unit_factor(dst_unit)
    if src_dims != dst_dims:
        raise ValueError(f"Incompatible units: {src_unit!r} vs {dst_unit!r}")
    return float(value) * src_factor / dst_factor


def convert_scalar_unit(
    value: float | None,
    *,
    src_unit: Any | None,
    dst_unit: Any | None,
    quantity_name: str,
) -> tuple[float | None, str | None]:
    """Convert a scalar numeric value between units using Pint when available."""
    src_unit_s = normalize_unit_like(src_unit)
    dst_unit_s = normalize_unit_like(dst_unit)

    if value is None:
        return None, None

    val = float(value)
    if dst_unit_s is None:
        return val, src_unit_s
    if src_unit_s is None:
        raise ValueError(
            f"Cannot convert {quantity_name}: source unit is missing but target unit {dst_unit_s!r} was requested."
        )
    if src_unit_s == dst_unit_s:
        return val, dst_unit_s

    try:
        q = ureg.Quantity(val, src_unit_s).to(dst_unit_s)
        return float(q.magnitude), str(q.units)
    except Exception:
        pass

    try:
        converted = convert_scalar_unit_without_pint(
            val,
            src_unit=src_unit_s,
            dst_unit=dst_unit_s,
        )
    except Exception as exc:
        raise ValueError(
            f"Cannot convert {quantity_name} from {src_unit_s!r} to {dst_unit_s!r}."
        ) from exc
    return float(converted), str(dst_unit_s)


def convert_scalar_to_unit(
    x: Any,
    *,
    source_unit: Any = None,
    target_unit: Any = None,
    name: str,
) -> float:
    """Convert a scalar value/quantity to float magnitude in ``target_unit`` when provided."""
    if x is None:
        raise TypeError(f"{name} cannot be None")
    src = parse_unit_like(source_unit)
    dst = parse_unit_like(target_unit)

    if is_quantity(x):
        if dst is not None:
            return float(x.to(dst).magnitude)
        if src is not None:
            return float(x.to(src).magnitude)
        return float(x.magnitude)

    val = float(x)
    if src is not None and dst is not None:
        return float((val * src).to(dst).magnitude)
    return val


def convert_rate_from_amount_and_duration(
    amt: Any,
    dt: Any,
    *,
    amt_source_unit: Any = None,
    dt_source_unit: Any = None,
    target_rate_unit: Any = None,
) -> float:
    """Convert amount and duration to a rate magnitude in ``target_rate_unit`` when requested."""
    dst = parse_unit_like(target_rate_unit)
    amt_src = parse_unit_like(amt_source_unit)
    dt_src = parse_unit_like(dt_source_unit)

    if dst is None:
        amt_f = convert_scalar_to_unit(amt, source_unit=amt_src, target_unit=None, name="amt")
        dt_f = convert_scalar_to_unit(dt, source_unit=dt_src, target_unit=None, name="dt")
        return float(amt_f) / float(dt_f)

    if is_quantity(amt):
        q_amt = amt
    elif amt_src is not None:
        q_amt = float(amt) * amt_src
    else:
        q_amt = float(amt)

    if is_quantity(dt):
        q_dt = dt
    elif dt_src is not None:
        q_dt = float(dt) * dt_src
    else:
        q_dt = float(dt)

    q_rate = q_amt / q_dt
    if hasattr(q_rate, "to"):
        return float(q_rate.to(dst).magnitude)
    return float(q_rate)

"""
ownSetting.units
Centralized pint unit registry and helpers.

Conventions for PKMetrics examples:
- time: hour
- volume: liter
- mass (dose): milligram
- concentration: milligram / liter
- rate constants (ka, lambda): 1 / hour
"""
from __future__ import annotations
from typing import Any, Optional
import numpy as np

from pint import UnitRegistry

# Single shared registry for the project
ureg = UnitRegistry(autoconvert_offset_to_baseunit=True)
Q_ = ureg.Quantity

# Convenience units
hour = ureg.hour
liter = ureg.liter
milligram = ureg.milligram

def is_quantity(x: Any) -> bool:
    # Duck-typing: robusto a distintas clases Quantity de pint/facets
    return hasattr(x, "magnitude") and hasattr(x, "units") and hasattr(x, "to")

def as_quantity(x: Any, unit) -> Quantity:
    """Return x as a Quantity in the given unit (if x is already a Quantity, convert)."""
    if is_quantity(x):
        return x.to(unit)
    return Q_(x, unit)

def magnitude_in(x: Any, unit) -> Any:
    """Return the magnitude of x expressed in `unit` (works with scalars/arrays)."""
    q = as_quantity(x, unit)
    # For numpy arrays, pint stores magnitude as ndarray
    return q.magnitude

def strip_units_array(x):
    """
    Return magnitudes (float/ndarray float) from x.
    Accepts:
      - pint.Quantity scalar
      - array-like of numbers
      - array-like of pint.Quantity with convertible units (e.g., mg and g)
    Noto:
        It is allowed using lists that are converted. In the case of lists (or iterables) with heterogeneous types an exception raises.
    Raises:
      ValueError if units are not convertible (incompatible dimensions)
      TypeError  if input is not numeric nor Quantity-like
    """
    # Scalar Quantity (robusto)
    if is_quantity(x):
        return x.magnitude

    # --- IMPORTANT: do not let numpy coerce a list of Quantities to float ---
    arr = np.asarray(x, dtype=object)

    # Empty arrayS
    if arr.size == 0:
        return np.asarray(arr, dtype=float)

    # Array-like of Quantities (all elements)
    if all(is_quantity(q) for q in arr.flat):
        ref_units = arr.flat[0].units
        try:
            mags = [q.to(ref_units).magnitude for q in arr.flat]
        except Exception as e:
            raise ValueError(f"Non-convertible or heterogeneous units in array: {e}")
        return np.asarray(mags, dtype=float).reshape(arr.shape)

    # Pure numeric array-like
    try:
        return np.asarray(x, dtype=float)
    except Exception as e:
        raise TypeError(f"Input is not numeric and not a pint.Quantity array: {e}")
        

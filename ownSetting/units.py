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

import pint

# Single shared registry for the project
ureg = pint.UnitRegistry(autoconvert_offset_to_baseunit=True)
Q_ = ureg.Quantity

# Convenience units
hour = ureg.hour
liter = ureg.liter
milligram = ureg.milligram

def is_quantity(x: Any) -> bool:
    return isinstance(x, pint.Quantity)

def as_quantity(x: Any, unit) -> pint.Quantity:
    """Return x as a Quantity in the given unit (if x is already a Quantity, convert)."""
    if is_quantity(x):
        return x.to(unit)
    return Q_(x, unit)

def magnitude_in(x: Any, unit) -> Any:
    """Return the magnitude of x expressed in `unit` (works with scalars/arrays)."""
    q = as_quantity(x, unit)
    # For numpy arrays, pint stores magnitude as ndarray
    return q.magnitude

def strip_units_array(x: Any) -> np.ndarray:
    """If x is a Quantity array, return its magnitude as ndarray; else return np.asarray(x)."""
    if is_quantity(x):
        return np.asarray(x.magnitude)
    return np.asarray(x)

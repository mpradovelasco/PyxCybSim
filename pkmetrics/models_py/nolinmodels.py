"""models_py.nolinmodels

Reusable utilities for **non-linear** continuous-time PK models.

This module mirrors the design of ``models_py.linmodels`` but targets models
whose state equation is non-linear:

    dA/dt = f(A, t, u(t); params)

where ``A`` are amounts (or molar amounts) and ``u(t)`` is an input-rate vector.

Design goals
------------
- Model-specific code lives in ``models_py.models.<model>.py``.
- This module provides reusable infrastructure:
  - parameter update helper (frozen and mutable dataclasses),
  - a lightweight model/system wrapper (NonLinModel / NonLinSystem),
  - simulation via ``scipy.integrate.odeint`` using ``models_py.nolinmodels.make_rhs``
    for input handling and (optional) unit stripping.

Notes
-----
- We use ``odeint`` (LSODA) for robustness on moderately stiff TMDD-like models.
- ZOH exact discretization is not available for non-linear dynamics; higher-order
  fixed-step schemes can be added later if needed.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass, replace
from typing import Any, Callable, Dict, Mapping, Optional, Tuple, Union

import numpy as np
from scipy.integrate import odeint

from pkmetrics.ownSetting.units import strip_units_array
from pkmetrics.models_py.linmodels import (
    _resolve_A_units,
    _state_output_from_canonical,
    _state_to_float_array_in_unit,
)


# -----------------------
# RHS wrapper for odeint
# -----------------------

def make_rhs(
    K: np.ndarray | None = None,
    B: np.ndarray | None = None,
    u: Any = 0.0,
    *,
    rhs_user: Callable[[np.ndarray, float, np.ndarray], Any] | None = None,
    additive: bool = False,
    rhs_user_kwargs: dict[str, Any] | None = None,
    m_expected: int | None = None,
    eps: float = 1e-12,
) -> Callable[[np.ndarray, float], np.ndarray]:
    """Build an ``odeint``-compatible RHS without using ``args``.

    Modes
    -----
    1) ``rhs_user is None``
         ``dA/dt = K A + B u(t)`` (requires ``K`` and ``B``)
    2) ``rhs_user is not None`` and ``additive=False`` (default)
         ``dA/dt = rhs_user(A, t, u(t), **rhs_user_kwargs)`` (no ``K``/``B`` required)
    3) ``rhs_user is not None`` and ``additive=True``
         ``dA/dt = K A + B u(t) + rhs_user(...)`` (requires ``K`` and ``B``)

    Notes
    -----
    - ``A`` is treated as a 1D vector (shape ``(n,)``).
    - ``u(t)`` is normalized to a 1D vector (shape ``(m,)``) or ``(1,)`` for scalar.
    - If ``K``/``B`` are provided, their magnitudes are used (pint quantities allowed).
    """

    rhs_user_kwargs = _as_mapping_dict(rhs_user_kwargs, name="rhs_user_kwargs")

    # --- sanitize linear part if needed
    if rhs_user is None or additive:
        if K is None or B is None:
            raise ValueError("K and B must be provided when rhs_user is None or additive=True")
        K0 = np.asarray(strip_units_array(K), dtype=float)
        B0 = np.asarray(strip_units_array(B), dtype=float)
        if B0.ndim == 1:
            B0 = B0.reshape(-1, 1)
        if K0.ndim != 2 or K0.shape[0] != K0.shape[1]:
            raise ValueError("K must be square (n,n)")
        if B0.shape[0] != K0.shape[0]:
            raise ValueError("B must have shape (n,m) with the same n as K")
        n = int(K0.shape[0])
        m = int(B0.shape[1])
    else:
        K0 = None
        B0 = None
        n = None
        m = int(m_expected) if m_expected is not None else None

    # --- sanitize constant u if not callable
    u_callable = callable(u)
    if not u_callable:
        u0 = np.asarray(strip_units_array(u), dtype=float)
        if u0.ndim == 0:
            u0 = u0.reshape(1)
        elif u0.ndim == 2 and u0.shape[1] == 1:
            u0 = u0.reshape(-1)
        elif u0.ndim != 1:
            raise ValueError("u must be scalar, (m,), or (m,1) when constant")
        if m is not None and u0.size != m:
            raise ValueError(f"u has length {u0.size}, expected m={m}")
    else:
        u0 = None

    def _u_at(t: float) -> np.ndarray:
        if u_callable:
            ut = u(t)
            ut0 = np.asarray(strip_units_array(ut), dtype=float)
            if ut0.ndim == 0:
                ut0 = ut0.reshape(1)
            elif ut0.ndim == 2 and ut0.shape[1] == 1:
                ut0 = ut0.reshape(-1)
            elif ut0.ndim != 1:
                raise ValueError("u(t) must return scalar, (m,), or (m,1)")
            if m is not None and ut0.size != m:
                raise ValueError(f"u(t) has length {ut0.size}, expected m={m}")
            return ut0
        return u0  # type: ignore[return-value]

    # --- build RHS
    if rhs_user is None:
        def rhs(A: np.ndarray, t: float) -> np.ndarray:
            A0 = np.asarray(A, dtype=float)
            ut = _u_at(float(t))
            return (K0 @ A0) + (B0 @ ut)
        return rhs

    if not additive:
        def rhs(A: np.ndarray, t: float) -> np.ndarray:
            A0 = np.asarray(A, dtype=float)
            ut = _u_at(float(t))
            out = rhs_user(A0, float(t), ut, **rhs_user_kwargs)
            out0 = np.asarray(strip_units_array(out), dtype=float)
            if out0.ndim != 1 or out0.shape[0] != A0.shape[0]:
                raise ValueError("rhs_user must return a 1D vector with same length as state")
            return out0
        return rhs

    # additive=True
    def rhs(A: np.ndarray, t: float) -> np.ndarray:
        A0 = np.asarray(A, dtype=float)
        ut = _u_at(float(t))
        out = rhs_user(A0, float(t), ut, **rhs_user_kwargs)
        out0 = np.asarray(strip_units_array(out), dtype=float)
        if out0.ndim != 1 or out0.shape[0] != A0.shape[0]:
            raise ValueError("rhs_user must return a 1D vector with same length as state")
        return (K0 @ A0) + (B0 @ ut) + out0

    return rhs


# -----------------------
# Quantity helpers (pint)
# -----------------------

def _is_qty(x: Any) -> bool:
    return hasattr(x, "to") and hasattr(x, "magnitude")


def _to_float_array_time(t: Any, t_unit: Any) -> np.ndarray:
    """Convert time-like vector to float ndarray in ``t_unit``."""

    if hasattr(t, "to") and hasattr(t, "magnitude"):
        unit_eff = t_unit if t_unit is not None else getattr(t, "units", None)
        if unit_eff is None:
            raise ValueError("t_unit is None for quantity-valued time grid")
        return np.asarray(t.to(unit_eff).magnitude, dtype=float)

    return np.asarray(t, dtype=float)


def _to_float_array(x: Any) -> np.ndarray:
    """Convert array-like possibly containing quantities into float magnitudes."""
    if _is_qty(x):
        return np.asarray(x.magnitude, dtype=float)
    return np.asarray(x, dtype=float)


def _maybe_attach_unit(arr: np.ndarray, unit: Any, *, enabled: bool) -> Any:
    """Attach ``unit`` to ndarray as a vectorial pint.Quantity (if enabled)."""
    if enabled and unit is not None:
        return arr * unit
    return arr


def _as_mapping_dict(x: Mapping[str, Any] | None, *, name: str) -> Dict[str, Any]:
    """Return a plain dict from an optional mapping-like input.

    This helper centralizes the common pattern "optional Mapping or None" and
    prevents accidental ``None.items()`` failures deep inside numerical code.
    """
    if x is None:
        return {}
    return dict(x)


# -----------------------
# Parameter update helper
# -----------------------

def update_params(params: Any, **overrides: Any) -> Any:
    """Return an updated parameter object without mutating the input.

    Supports:
    - dataclasses (frozen or mutable),
    - generic objects with attributes.
    """
    if params is None:
        raise ValueError("params cannot be None")
    if not overrides:
        return params

    if is_dataclass(params):
        fset = {f.name for f in fields(params)}
        bad = set(overrides) - fset
        if bad:
            raise AttributeError(f"Unknown parameter fields: {sorted(bad)}")
        return replace(params, **overrides)

    # generic object: copy + setattr
    import copy

    p2 = copy.copy(params)
    for k, v in overrides.items():
        if not hasattr(p2, k):
            raise AttributeError(f"Unknown parameter attribute: {k}")
        setattr(p2, k, v)
    return p2


# -----------------------
# Core data structures
# -----------------------

UInput = Union[
    float,
    np.ndarray,
    Any,  # pint scalar/array
    Callable[[float], Any],
]


@dataclass(frozen=True)
class NonLinSystem:
    """Concrete non-linear system (params already bound into rhs_user)."""

    model: "NonLinModel"
    params: Any
    rhs_user: Callable[[np.ndarray, float, np.ndarray], Any]
    meta: Dict[str, Any]

    def simulate(
        self,
        *,
        t: Any,
        A0: Any,
        u: UInput,
        t_unit: Any = None,
        A_out_unit: Any = None,
        A_unit: Any = None,
        odeint_kwargs: Optional[Mapping[str, Any]] = None,
    ) -> Tuple[Any, Any]:
        return simulate_odeint_nl(
            self,
            t=t,
            A0=A0,
            u=u,
            t_unit=t_unit,
            A_out_unit=A_out_unit,
            A_unit=A_unit,
            odeint_kwargs=odeint_kwargs,
        )


@dataclass(frozen=True)
class NonLinModel:
    """Non-linear model definition (builder + nominal parameters)."""

    name: str
    params: Any
    builder: Callable[[Any], Tuple[Callable[[np.ndarray, float, np.ndarray], Any], Dict[str, Any]]]
    state_names: Tuple[str, ...] = ()
    input_names: Tuple[str, ...] = ()
    # If provided, enforces u(t) dimension checking in the solver wrapper.
    # Recommended whenever dose_events are used for NL compilation.
    u_dim: int | None = None

    def build(self, *, overrides: Optional[Dict[str, Any]] = None) -> NonLinSystem:
        p_eff = update_params(self.params, **(overrides or {}))
        rhs_user, meta = self.builder(p_eff)
        meta = {} if meta is None else dict(meta)
        meta.setdefault("model", self.name)
        if self.state_names:
            meta.setdefault("state_names", self.state_names)
        if self.input_names:
            meta.setdefault("input_names", self.input_names)
        # Deterministic u dimension declaration.
        # - If u_dim is explicitly provided: use it.
        # - Else if input_names provided: infer u_dim = len(input_names) (still deterministic).
        if self.u_dim is not None:
            meta.setdefault("u_dim", int(self.u_dim))
        elif self.input_names:
            meta.setdefault("u_dim", int(len(self.input_names)))
        return NonLinSystem(model=self, params=p_eff, rhs_user=rhs_user, meta=meta)


# -----------------------
# Simulation
# -----------------------

def simulate_odeint_nl(
    sys: NonLinSystem,
    *,
    t: Any,
    A0: Any,
    u: UInput,
    t_unit: Any = None,
    A_out_unit: Any = None,
    A_unit: Any = None,
    odeint_kwargs: Optional[Mapping[str, Any]] = None,
) -> Tuple[Any, Any]:
    """Continuous-time simulation for a non-linear system using ``odeint``."""
    odeint_kwargs = _as_mapping_dict(odeint_kwargs, name="odeint_kwargs")
    if A_out_unit is not None and A_unit is not None:
        raise ValueError("Use only one of A_out_unit or deprecated A_unit")
    if A_out_unit is None:
        A_out_unit = A_unit
    if t_unit is None:
        t_unit = sys.meta.get("t_unit", None)
    if t_unit is None and _is_qty(t):
        t_unit = t.units
    if _is_qty(t) and t_unit is None:
        raise ValueError("t_unit must be provided (or present in sys.meta) when using quantities")
    t_f = _to_float_array_time(t, t_unit) if t_unit is not None else np.asarray(t, dtype=float)
    canonical_A_unit, A_out_unit_eff = _resolve_A_units(
        A0, canonical_A_unit=sys.meta.get("A_unit", None), A_out_unit=A_out_unit
    )
    A0_f = _state_to_float_array_in_unit(A0, canonical_A_unit, name="A0")
    rhs = make_rhs(u=u, rhs_user=sys.rhs_user, m_expected=sys.meta.get("u_dim", None))
    A_f, info = odeint(rhs, A0_f, t_f, full_output=True, **dict(odeint_kwargs))
    A_out = _state_output_from_canonical(np.asarray(A_f, dtype=float), canonical_A_unit=canonical_A_unit, A_out_unit=A_out_unit_eff)
    t_out = t if _is_qty(t) else np.asarray(t, dtype=float)
    return t_out, A_out

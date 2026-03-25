"""
Generic utilities for linear time-invariant (LTI) PK models.

Design goals
------------
- Model-specific code lives in `models_py.models.<model>.py`.
- This module provides reusable infrastructure:
  - parameter updates (supports frozen and mutable dataclasses),
  - simulation (continuous via odeint, and fixed-step / sample-time ZOH),
  - exact ZOH (zero order hold) discretization via matrix exponential.
- Extensive use of pint quantities is supported:
  - `t`, `dt`, `A0`, and `u(t)` may be pint quantities.
  - Internally, solvers use float magnitudes; outputs can be returned as quantities.

Conventions
-----------
Continuous-time dynamics are written in "amount" coordinates:

    dA/dt = K A + B u(t)
    y = C A + D u(t)

where:
- A: (n,) amounts (e.g., mg)
- u(t): (m,) input rates (e.g., mg/h)
- K: (n,n) 1/time
- B: (n,m) maps input rates into state rates
- y: output vector (p,)
- C: observation matrix
- D: input matrix
"""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass, replace
from typing import Any, Callable, Dict, Iterable, Mapping, Optional, Protocol, Tuple, Union, runtime_checkable, List, Literal

import numpy as np
from scipy.integrate import odeint
from scipy.linalg import expm

from pkmetrics.ownSetting.units import strip_units_array

# -----------------------
# Quantity helpers (pint)
# -----------------------

def _is_qty(x: Any) -> bool:
    return hasattr(x, "to") and hasattr(x, "magnitude")

def _to_float_time(t: Any, t_unit: Any) -> float:
    """Convert time scalar to float in `t_unit`."""
    if _is_qty(t):
        return float(t.to(t_unit).magnitude)
    return float(t)

def _to_float_array_time(t: Any, t_unit: Any) -> np.ndarray:
    """
    Convert a time-like input to a 1D NumPy array of floats in a given time unit.

    This helper assumes that ``t`` is either:
      - a pint.Quantity with array-like magnitude (1D), or
      - an array-like object of floats already expressed in the desired unit.
    Parameters
    ----------
    t
        Time-like input. Expected to be either:
        - a pint.Quantity with 1D magnitude, or
        - an array-like of floats.
    t_unit
        Target time unit used when ``t`` is a pint.Quantity.
    Returns
    -------
    ndarray
        1D NumPy array of floats representing times in ``t_unit``.
    Notes
    -----
    This function does *not* support sequences (lists/tuples) of pint.Quantity
    objects. Passing such inputs will result in a conversion error.
    For more permissive handling of mixed or heterogeneous inputs, use
    :func:`_to_float_array_time_any`.
    """
    if _is_qty(t):
        # pint Quantity with numpy magnitude
        return np.asarray(t.to(t_unit).magnitude, dtype=float)
    return np.asarray(t, dtype=float)


def _to_float_array_time_any(x: Any, t_unit: Any) -> np.ndarray:
    """
    Convert a generic time specification to a 1D NumPy array of floats.

    This helper is a permissive wrapper around :func:`_to_float_array_time` that
    supports heterogeneous time inputs commonly encountered in high-level APIs
    and notebooks.
    Supported input forms
    ---------------------
    - ``None``:
        Returns ``None``.
    - pint.Quantity (scalar or vector):
        Converted to a float array in ``t_unit``.
    - sequence (list/tuple/ndarray) of floats:
        Interpreted as already expressed in ``t_unit``.
    - sequence (list/tuple/ndarray) of pint.Quantity:
        Each element is converted individually to ``t_unit``.
    - scalar float or pint.Quantity:
        Converted to a length-1 array.
    Parameters
    ----------
    x
        Generic time specification.
    t_unit
        Target time unit used for all conversions.
    Returns
    -------
    ndarray or None
        1D NumPy array of floats representing times in ``t_unit``,
        or ``None`` if ``x`` is ``None``.
    Notes
    -----
    This function is intended for *user-facing* inputs such as ``u_change_times``,
    where accepting flexible representations is desirable. Low-level solvers
    may continue to rely on the stricter :func:`_to_float_array_time` when the
    input format is already controlled.
    """
    if x is None:
        return None
    # Case 1: pint.Quantity vectorial
    if _is_qty(x):
        return np.asarray(x.to(t_unit).magnitude, dtype=float).reshape(-1)
    # Case 2: sequence (list/tuple/np array)
    if isinstance(x, (list, tuple, np.ndarray)):
        if len(x) == 0:
            return np.asarray([], dtype=float)
        # If elements are quantities, convert each
        if _is_qty(x[0]):
            return np.asarray([xi.to(t_unit).magnitude for xi in x], dtype=float).reshape(-1)
        return np.asarray(x, dtype=float).reshape(-1)
    # Scalar float-like
    return np.asarray([_to_float_time(x, t_unit)], dtype=float)



def _to_float_array(x: Any) -> np.ndarray:
    """Convert array-like possibly containing quantities into float magnitudes."""
    try:
        return np.asarray(strip_units_array(x), dtype=float)
    except Exception:
        if _is_qty(x):
            return np.asarray(x.magnitude, dtype=float)
        return np.asarray(x, dtype=float)



def _maybe_attach_unit(arr: np.ndarray, unit: Any, *, enabled: bool) -> Any:
    """ 
    Convert npdarray into a vectorial pint.Quantity.

    Note that this is different to a numpy.ndarray with quantity entries.
    """
    if enabled and unit is not None:
        return arr*unit
    return arr


def _iter_state_entries(x: Any) -> list[Any]:
    if _is_qty(x):
        mag = np.asarray(x.magnitude, dtype=object).reshape(-1)
        return [mi * x.units for mi in mag]
    arr = np.asarray(x, dtype=object).reshape(-1)
    return list(arr)


def _infer_common_state_input_unit(x: Any) -> Any:
    """Infer a common state unit from ``x`` when possible."""
    if _is_qty(x):
        return x.units
    units = []
    for xi in _iter_state_entries(x):
        if _is_qty(xi):
            units.append(xi.units)
    if not units:
        return None
    first = units[0]
    for ui in units[1:]:
        try:
            (1 * ui).to(first)
        except Exception as exc:
            raise ValueError(
                "State input contains quantities with incompatible units; "
                "pass A_out_unit explicitly or homogenize A0."
            ) from exc
    return first


def _state_to_float_array_in_unit(x: Any, target_unit: Any, *, name: str) -> np.ndarray:
    """Convert a state-like vector to float magnitudes in ``target_unit``."""
    if _is_qty(x):
        if target_unit is None:
            raise ValueError(f"{name} carries units but no canonical A_unit is defined in model metadata")
        return np.asarray(x.to(target_unit).magnitude, dtype=float).reshape(-1)
    arr = np.asarray(x, dtype=object).reshape(-1)
    if arr.size == 0:
        return np.asarray([], dtype=float)
    out: list[float] = []
    for xi in arr:
        if _is_qty(xi):
            if target_unit is None:
                raise ValueError(f"{name} carries units but no canonical A_unit is defined in model metadata")
            out.append(float(xi.to(target_unit).magnitude))
        else:
            out.append(float(xi))
    return np.asarray(out, dtype=float).reshape(-1)


def _resolve_A_units(A0: Any, *, canonical_A_unit: Any, A_out_unit: Any = None) -> tuple[Any, Any]:
    inferred_input_unit = _infer_common_state_input_unit(A0)
    if canonical_A_unit is None and (inferred_input_unit is not None or A_out_unit is not None):
        raise ValueError(
            "Model metadata must define meta['A_unit'] when A0 or A_out_unit use quantities."
        )
    resolved_out = A_out_unit if A_out_unit is not None else inferred_input_unit
    if resolved_out is None:
        resolved_out = canonical_A_unit
    return canonical_A_unit, resolved_out


def _state_output_from_canonical(A: np.ndarray, *, canonical_A_unit: Any, A_out_unit: Any) -> Any:
    A = np.asarray(A, dtype=float)
    if A_out_unit is None:
        return A
    if canonical_A_unit is None:
        raise ValueError("Cannot materialize quantity output without canonical model A_unit")
    q = A * canonical_A_unit
    try:
        return q.to(A_out_unit)
    except Exception as exc:
        raise ValueError(
            f"Incompatible A_out_unit {A_out_unit!r} for canonical A_unit {canonical_A_unit!r}"
        ) from exc
    

# -----------------------
# Core data structures
# -----------------------

@dataclass(frozen=True)
class LinMatrices:
    """
    Container for a continuous-time LTI system.

    Use C/D:
    - when the model has a single canonical output,
    - or when interoperability with classical control tools is required.
    Use meta['Cs'] (and related entries):
    - when multiple observables are needed,
    - when the observable belongs to the PK analysis rather than to the dynamic model itself,
    - when maximum extensibility and flexibility are desired.
    """
    K: np.ndarray                 # (n,n)
    B: np.ndarray                 # (n,m)
    C: Optional[np.ndarray] = None  # (p,n)
    D: Optional[np.ndarray] = None  # (p,m)
    meta: Dict[str, Any] = None      # arbitrary metadata

    def __post_init__(self) -> None:
        """Called just after init where annotated fields are loaded."""
        K = np.asarray(self.K, dtype=float)
        B = np.asarray(self.B, dtype=float)
        # Bypassing frozen condition through setattr of base class
        object.__setattr__(self, "K", K)
        object.__setattr__(self, "B", B)
        n = K.shape[0]
        if K.shape != (n, n):
            raise ValueError(f"K must be square, got {K.shape}")
        if B.shape[0] != n:
            raise ValueError(f"B must have shape (n,m) with n={n}, got {B.shape}")
        if self.C is not None:
            C = np.asarray(self.C, dtype=float)
            if C.shape[1] != n:
                raise ValueError(f"C must have shape (p,n) with n={n}, got {C.shape}")
            object.__setattr__(self, "C", C)
        if self.D is not None:
            D = np.asarray(self.D, dtype=float)
            if D.shape[1] != B.shape[1]:
                raise ValueError(f"D must have shape (p,m) with m={B.shape[1]}, got {D.shape}")
            object.__setattr__(self, "D", D)
        if self.meta is None:
            object.__setattr__(self, "meta", {})


UInput = Union[
    float,
    np.ndarray,
    Iterable[float],
    Any,  # pint scalar/array
    Callable[[float], Any],  # callable u(t) in float time
]


@dataclass(frozen=True)
class LinModel:
    """
    A picklable model wrapper: parameters + matrix builder + metadata.

    `builder(params) -> LinMatrices` must be a top-level function (for multiprocessing).
    """
    name: str
    params: Any
    builder: Callable[[Any], LinMatrices]
    state_names: Optional[Tuple[str, ...]] = None
    input_names: Optional[Tuple[str, ...]] = None
    output_names: Optional[Tuple[str, ...]] = None

    def build(self, **param_overrides: Any) -> "LinSystem":
        peff = update_params(self.params, **param_overrides)
        mats = self.builder(peff)
        return LinSystem(model=self, params=peff, mats=mats)


@dataclass(frozen=True)
class LinSystem:
    """
    Concrete linear time-invariant (LTI) system obtained from a LinModel
    after applying a specific set of parameter values.

    A LinSystem represents a *fully instantiated* continuous-time linear system
    of the form:
        dA/dt = K A + B u(t)
    where the matrices (K, B, optional C/D) have already been built from a
    particular parameter set. It is therefore the natural object on which
    simulations are executed.
    Attributes
    ----------
    model : LinModel
        Reference to the parent LinModel that defines the model structure
        (builder, metadata, naming conventions).
    params : dataclass
        The effective parameter set used to build this system. This may differ
        from the nominal parameters of the model if overrides were applied.
    mats : LinMatrices
        Container holding the system matrices (K, B, optional C/D) and
        associated metadata.
    Notes
    -----
    - LinSystem is intentionally lightweight and immutable in spirit: it does
      not modify parameters or matrices once constructed.
    - Multiple LinSystem instances can be built from the same LinModel with
      different parameter overrides (e.g. for sweeps or Monte Carlo analyses).
    - Observables are *not* evaluated during simulation. Simulations return
      only (t, A); observables can be computed afterwards using C matrices
      stored in `mats` or in `mats.meta` (e.g. `meta['Cs']`).
    Methods
    -------
    simulate(...)
        Run a time simulation of the system using the selected method
        (e.g. continuous integration with odeint or discrete ZOH simulation).
        This method is a thin wrapper delegating to the generic simulators
        defined in `models_py.linmodels`.
        Currently, simulate can manage odeint and zoh integration. The zoh integrator
        uses a uniform grid with dt step (defined by user or forced by the minimal 
        distance between sample instant in the temporal grid). Final instant samples
        are chosen as the closest points in the temporal grid.         
    rhs(t, A, u) [optional] 
        Right-hand side of the state equation, mainly intended for debugging
        or diagnostic purposes.
    Design Rationale
    ----------------
    LinSystem cleanly separates:
    - model *definition* (LinModel),
    - parameterization (params),
    - numerical realization (LinMatrices).
    This separation is essential to support large-scale simulation workflows,
    including parameter sweeps and parallel execution.
    -------------------
    
    Integrator control (odeint_kwargs)
    ---------------------------------
    Although the system dynamics (K, B, u) are fully defined, additional keyword
    arguments can be passed to the underlying LSODA integrator via `odeint_kwargs` to control numerical behavior.
    
    This is particularly useful for systems with multiple time scales or very fast transients.
        Example
        -------
        A system with one very fast mode and one slow mode:
        K = [[-1e6, 0],
             [   0, -1 ]]
        may require tighter tolerances or a larger number of internal steps to avoid loss of accuracy or integrator warnings.
        Typical usage:
        sys.simulate(
                method="odeint",
                t=t,
                A0=A0,
                u=u,
                odeint_kwargs=dict(
                    rtol=1e-10,
                    atol=1e-12,
                    mxstep=20000,
                    hmax=1e-3,
                ),
            )
    Common parameters
    -----------------
    rtol, atol
        Relative and absolute error tolerances. Smaller values increase accuracy
        at the cost of computation time.
    mxstep
        Maximum number of internal integration steps allowed per output interval.
        Increase this value to avoid "Excess work done" errors in stiff or
        multi-scale systems.
    hmax
        Maximum allowed internal step size. Can be used to enforce finer temporal
        resolution during rapid transients.
    """
    model: LinModel
    params: Any
    mats: LinMatrices

    def core(self) -> "LinSystem":
        """
        Return a new LinSystem built from the core (non-extended) matrices stored in
        `self.mats.meta['core']`.

        Expected schema in mats.meta['core']:
            {
              "K": (n_core, n_core) ndarray,
              "B": (n_core, m_core) ndarray,
              "Cs": {name: (p, n_core) ndarray, ...}           [optional],
              "state_names": tuple[str, ...] length n_core     [optional],
              "input_names": tuple[str, ...] length m_core     [optional],
            }
        """
        meta = self.mats.meta or {}
        if meta.get("variant") == "core":
            return self  # idempotent
    
        core = meta.get("core")
        if core is None:
            raise ValueError("Core matrices not available: mats.meta['core'] is missing.")
        if "K" not in core or "B" not in core:
            raise ValueError("Core matrices incomplete: mats.meta['core'] must contain 'K' and 'B'.")
        meta2: Dict[str, Any] = dict(meta)
        meta2["variant"] = "core"
        # Activate core-specific entries if present
        if core.get("Cs") is not None:
            meta2["Cs"] = core["Cs"]
        if core.get("state_names") is not None:
            meta2["state_names"] = core["state_names"]
        if core.get("input_names") is not None:
            meta2["input_names"] = core["input_names"]
        # Store a back-reference to the current (extended) realization if needed later.
        # Only store if not already present (avoid overwriting).
        meta2.setdefault("_extended", {})
        if not meta2["_extended"]:
            meta2["_extended"] = {
                "K": self.mats.K,
                "B": self.mats.B,
                "Cs": meta.get("Cs"),
                "state_names": meta.get("state_names"),
                "input_names": meta.get("input_names"),
            }
        mats2 = type(self.mats)(K=core["K"], B=core["B"], meta=meta2)
        return LinSystem(model=self.model, params=self.params, mats=mats2)

    def extended(self) -> "LinSystem":
        """
        Return a new LinSystem built from the extended matrices.

        If this LinSystem was obtained via `.core()`, the extended realization is
        recovered from `mats.meta['_extended']`. Otherwise, this returns `self`.
        """
        meta = self.mats.meta or {}
        if meta.get("variant") == "extended":
            return self  # idempotent
    
        ext = meta.get("_extended")
        if ext is None or "K" not in ext or "B" not in ext:
            raise ValueError(
                "Extended matrices not available: this core system does not provide mats.meta['_extended']."
            )
        meta2: Dict[str, Any] = dict(meta)
        meta2["variant"] = "extended"
            # Restore extended-specific entries if present
        if ext.get("Cs") is not None:
            meta2["Cs"] = ext["Cs"]
        if ext.get("state_names") is not None:
            meta2["state_names"] = ext["state_names"]
        if ext.get("input_names") is not None:
            meta2["input_names"] = ext["input_names"]
    
        mats2 = type(self.mats)(K=ext["K"], B=ext["B"], meta=meta2)
        return LinSystem(model=self.model, params=self.params, mats=mats2)
        
    def simulate(
        self,
        *,
        method: str,
        t: Any,
        A0: Any,
        u: UInput,
        dt: Any = None,
        warn_dt_adjust: bool = False,
        odeint_kwargs: Optional[Mapping[str, Any]] = None,
        A_out_unit: Any = None,
    ) -> Tuple[Any, Any]:
        if method.lower() == "odeint":
            return simulate_odeint(
                self.mats, t=t, A0=A0, u=u, t_unit=getattr(self.params, "t_unit", None),
                A_out_unit=A_out_unit,
                odeint_kwargs=odeint_kwargs
            )
        if method.lower() == "zoh":
            return simulate_zoh(
                self.mats, t=t, A0=A0, u=u,
                t_unit=getattr(self.params, "t_unit", None),
                A_out_unit=A_out_unit,
                dt=dt, warn_dt_adjust=warn_dt_adjust
            )
        raise ValueError(f"Unknown method={method!r}. Use 'odeint' or 'zoh'.")


# -----------------------
# Parameter update helper
# -----------------------

def update_params(params: Any, **overrides: Any) -> Any:
    """
    Update dataclass parameters.

    - If `params` is a frozen dataclass: returns a new instance via `dataclasses.replace`.
    - If `params` is a mutable dataclass or a simple object: updates in-place and returns it.
    Note: the function raise an exception if some parameter does not exist in
    params.
    """
    if params is None:
        raise ValueError("params cannot be None")
    # Managing if it is a dataclass (expected)
    if is_dataclass(params):
        frozen = getattr(type(params), "__dataclass_params__", None)
        is_frozen = bool(getattr(frozen, "frozen", False))
        # Validate keys
        valid = {f.name for f in fields(params)}
        bad = set(overrides) - valid
        if bad:
            raise AttributeError(f"Unknown parameter(s): {sorted(bad)}")
        if is_frozen:
            return replace(params, **overrides)
        for k, v in overrides.items():
            setattr(params, k, v)
        return params

    # Non-dataclass: best effort
    for k, v in overrides.items():
        if not hasattr(params, k):
            raise AttributeError(f"Unknown parameter {k!r}")
        setattr(params, k, v)
    return params


# -----------------------
# Input normalization
# -----------------------

def normalize_u(u: UInput, m: int, *, u_unit: Any = None) -> Callable[[float], np.ndarray]:
    """
    Return a callable u_fun(t_float) -> (m,) float ndarray.

    - If u is callable: expects u(t)->(m,) (float or quantity).
    - If u is constant: broadcasts scalar only if m==1.
    """
    def _val_to_float_vec(val: Any) -> np.ndarray:
        """Convert scalar / vector (possibly with pint quantities) to float ndarray.

        Supports:
        - scalar float / scalar Quantity
        - list/tuple/np.ndarray of floats
        - list/tuple/np.ndarray with Quantity entries (optionally mixed with floats)

        Notes
        -----
        - If an entry is a Quantity and u_unit is provided, it is converted to u_unit.
        - Mixed sequences (floats + quantities) are accepted; floats are assumed
          already expressed in the model's u_unit.
        """
        if _is_qty(val):
            if u_unit is None:
                raise ValueError(
                    "u(t) returned a Quantity but no u_unit was provided. "
                    "Ensure sys.mats.meta['u_unit'] is defined or pass u_unit explicitly."
                    )
            val = val.to(u_unit)
            return np.asarray(val.magnitude, dtype=float).reshape(-1)

        if isinstance(val, (list, tuple, np.ndarray)):
            arr = np.asarray(val, dtype=object).reshape(-1)
            if arr.size == 0:
                return np.asarray([], dtype=float)
            out: List[float] = []
            for xi in arr:
                if _is_qty(xi):
                    if u_unit is None:
                        raise ValueError(
                            "u(t) returned Quantity entries but no u_unit was provided. "
                            "Ensure sys.mats.meta['u_unit'] is defined or pass u_unit explicitly."
                        )
                    xi = xi.to(u_unit)
                    out.append(float(xi.magnitude))
                else:
                    out.append(float(xi))
            return np.asarray(out, dtype=float).reshape(-1)

        # Scalar float-like
        return np.asarray([float(val)], dtype=float)

    if callable(u):
        def u_fun(ti: float) -> np.ndarray:
            arr = _val_to_float_vec(u(ti)).reshape(-1)
            if arr.size == 1 and m == 1:
                return arr.astype(float)
            if arr.size != m:
                raise ValueError(f"u(t) must return length m={m}, got {arr.size}")
            return arr.astype(float)
        return u_fun
    # constant
    arr = _val_to_float_vec(u).reshape(-1)
    if arr.size == 1 and m == 1:
        return lambda ti: arr.astype(float)
    if arr.size != m:
        raise ValueError(f"Constant u must have length m={m}, got {arr.size}")
    return lambda ti: arr.astype(float)


# -----------------------
# ZOH discretization
# -----------------------

def discretize_zoh(K: np.ndarray, B: np.ndarray, dt: Any, *, t_unit: Any = None) -> Tuple[np.ndarray, np.ndarray]:
    """
    Exact ZOH discretization for:
        dA/dt = K A + B u(t), with u(t) held constant on [k dt, (k+1) dt)

    Returns (Ad, Bd) such that:
        A_{k+1} = Ad A_k + Bd u_k
    Notes:
     - The exact ZOH discretization is obtained by computing the matrix exponential of an augmented system matrix, as described in standard control theory references (e.g., Franklin et al., Chen).
    """
    if t_unit is None:
        # dt already expressed in the same time unit used by K.
        # If dt is a Quantity, DO NOT convert to base units here.
        dt_f = float(dt.magnitude) if _is_qty(dt) else float(dt)
    else:
        dt_f = _to_float_time(dt, t_unit)
    K = np.asarray(K, dtype=float)
    B = np.asarray(B, dtype=float)
    n = K.shape[0]
    m = B.shape[1]
    # Augmented matrix exponential trick
    M = np.zeros((n + m, n + m), dtype=float)
    M[:n, :n] = K
    M[:n, n:] = B
    Md = expm(M * dt_f)
    Ad = Md[:n, :n]
    Bd = Md[:n, n:]
    return Ad, Bd


# -----------------------
# Simulators
# -----------------------

def simulate_odeint(
    mats: LinMatrices,
    *,
    t: Any,
    A0: Any,
    u: UInput,
    t_unit: Any = None,
    A_out_unit: Any = None,
    A_unit: Any = None,
    odeint_kwargs: Optional[Mapping[str, Any]] = None,
) -> Tuple[Any, Any]:
    """
    Continuous-time simulation using scipy.integrate.odeint.

    Returns (t_out, A_out). Y outputs are not computed here.
    Notes:
     - t_unit forces the conversion of t to that unit, or the asignation of
     that unit. If it is none t is keep in the "implicit unit" carried
     - A_unit is not applied to A0 since K and B has been built properly and
     they must be respected. Once computed A, it could converted to new units as
     performs the code.
    """
    K, B = mats.K, mats.B
    n = K.shape[0]
    m = B.shape[1]
    if A_out_unit is not None and A_unit is not None:
        raise ValueError("Use only one of A_out_unit or deprecated A_unit")
    if A_out_unit is None:
        A_out_unit = A_unit
    if t_unit is None and _is_qty(t):
        t_unit = t.units
    t_f = _to_float_array_time(t, t_unit) if t_unit is not None else np.asarray(t, dtype=float)

    canonical_A_unit, A_out_unit_eff = _resolve_A_units(
        A0, canonical_A_unit=(mats.meta or {}).get("A_unit", None), A_out_unit=A_out_unit
    )
    A0_f = _state_to_float_array_in_unit(A0, canonical_A_unit, name="A0")
    if A0_f.size != n:
        raise ValueError(f"A0 must have length n={n}, got {A0_f.size}")
    # u preparation
    u_fun = normalize_u(u, m, u_unit=mats.meta.get("u_unit") if mats.meta else None)
    # RHS
    def rhs(A: np.ndarray, ti: float) -> np.ndarray:
        return (K @ A) + (B @ u_fun(ti))
    # Call to integrator
    kwargs = dict(hmax=np.inf)
    if odeint_kwargs is not None:
        kwargs.update(dict(odeint_kwargs))
    A = odeint(rhs, A0_f, t_f, **kwargs)
    A = np.asarray(A, dtype=float)
    # Re-attach units if desired
    t_out = t if _is_qty(t) else t_f
    A_out = _state_output_from_canonical(A, canonical_A_unit=canonical_A_unit, A_out_unit=A_out_unit_eff)

    return t_out, A_out


def simulate_zoh(
    mats: LinMatrices,
    *,
    t: Any,
    A0: Any,
    u: UInput,
    t_unit: Any = None,
    A_out_unit: Any = None,
    A_unit: Any = None,
    dt: Any = None,
    warn_dt_adjust: bool = False,
    zoh_cache: Any = None,
) -> Tuple[Any, Any]:
    """
    Discrete-time simulation using exact ZOH updates with a constant internal step `dt`.

    The input is handled as a left-hold (piecewise-constant) signal: on each internal
    interval [t_k, t_{k+1}), the input is held constant at u(t_k).

    Parameters
    ----------
    t
        Output sample times (1D, strictly increasing). Can be float or pint.Quantity.
    A0
        Initial condition (shape (n,)). Can be float or pint.Quantity.
    u
        Input specification. Normalized internally to a callable u_fun(t_float) that
        returns a (m,) vector (or scalar if m=1).
    dt
        Internal fixed step used for ZOH propagation. If None, uses min(diff(t)).
        If dt > min(diff(t)), dt is forced to min(diff(t)) (optionally warned).
    zoh_cache
        Optional cache helper. Expected interface:
          zoh_cache.get(K, B, dt_float) -> (Ad, Bd) or None
          zoh_cache.set(K, B, dt_float, (Ad, Bd))
        Works without cache.
    Returns
    -------
    (t_out, A_out)
        Time samples and state trajectory sampled at `t`.
        Observables are computed later using C matrices (not here).
    Notes:
    ------
    It propagates on an internal grid and then samples over it; it does not include the output times exactly.
    """
    eps = 1e-12

    K, B = mats.K, mats.B
    n = K.shape[0]
    m = B.shape[1]

    # Units handling (best-effort, compatible with floats)
    if A_out_unit is not None and A_unit is not None:
        raise ValueError("Use only one of A_out_unit or deprecated A_unit")
    if A_out_unit is None:
        A_out_unit = A_unit

    if t_unit is None:
        if mats.meta is not None and mats.meta.get("t_unit") is not None:
            t_unit = mats.meta["t_unit"]
        else:
            t_unit = t.units if _is_qty(t) else 1.0

    canonical_A_unit, A_out_unit_eff = _resolve_A_units(
        A0,
        canonical_A_unit=(mats.meta or {}).get("A_unit", None),
        A_out_unit=A_out_unit,
    )

    # Output sample times as float array
    ts_f = _to_float_array_time(t, t_unit)
    if ts_f.ndim != 1 or ts_f.size < 2:
        raise ValueError("t must be a 1D array with at least 2 points")
    if np.any(np.diff(ts_f) <= 0):
        raise ValueError("t must be strictly increasing")

    # Determine internal dt (constant)
    min_step = float(np.min(np.diff(ts_f)))
    dt_f = min_step if dt is None else _to_float_time(dt, t_unit)
    if dt_f <= 0:
        raise ValueError("dt must be positive")
    if dt_f > min_step + eps:
        dt_f = min_step
        if warn_dt_adjust:
            print(
                f"[simulate_zoh] dt adjusted to min_step={min_step:g} "
                "to match output sampling."
            )

    # Internal uniform grid (robust construction)
    t0, tf = float(ts_f[0]), float(ts_f[-1])
    grid = np.arange(t0, tf, dt_f, dtype=float)
    if grid.size == 0:
        grid = np.array([t0], dtype=float)
    if grid[-1] < tf - eps:
        grid = np.append(grid, tf)
    else:
        # Snap last point to tf to avoid tiny final interval due to floating error
        grid[-1] = tf

    # Initial condition
    A0_f = _state_to_float_array_in_unit(A0, canonical_A_unit, name="A0")
    if A0_f.size != n:
        raise ValueError(f"A0 must have length n={n}")

    # Input callable normalized to floats
    u_fun = normalize_u(u, m, u_unit=mats.meta.get("u_unit") if mats.meta else None)

    # Cache helpers (robust to missing get/set)
    def _cache_get(dt_local: float):
        if zoh_cache is None:
            return None
        get = getattr(zoh_cache, "get", None)
        if get is None:
            return None
        return get(K, B, float(dt_local))

    def _cache_set(dt_local: float, Ad: np.ndarray, Bd: np.ndarray) -> None:
        if zoh_cache is None:
            return
        set_ = getattr(zoh_cache, "set", None)
        if set_ is None:
            return
        set_(K, B, float(dt_local), (Ad, Bd))

    # Precompute (Ad,Bd) for the dominant uniform step dt_f
    cached = _cache_get(dt_f)
    if cached is None:
        Ad0, Bd0 = discretize_zoh(K, B, dt_f, t_unit=t_unit)
        _cache_set(dt_f, Ad0, Bd0)
    else:
        Ad0, Bd0 = cached

    # Streaming propagation + sampling on output times (left sample over internal grid)
    As = np.zeros((ts_f.size, n), dtype=float)
    A = A0_f.copy()
    As[0, :] = A
    i = 0  # last filled output index
    
    t_curr = float(grid[0])
    for k in range(grid.size - 1):
        t_next = float(grid[k + 1])
        dt_k = float(t_next - t_curr)
    
        # Choose discretization (usually dt_k == dt_f except possibly last step)
        if abs(dt_k - dt_f) <= 10 * np.finfo(float).eps * max(1.0, dt_f):
            Ad, Bd = Ad0, Bd0
        else:
            cached_k = _cache_get(dt_k)
            if cached_k is None:
                Ad, Bd = discretize_zoh(K, B, dt_k, t_unit=None)
                _cache_set(dt_k, Ad, Bd)
            else:
                Ad, Bd = cached_k
        # Left-hold input on [t_curr, t_next)
        u_k = u_fun(float(np.nextafter(t_curr, np.inf)))
        A = Ad @ A + Bd @ u_k
        t_curr = t_next
        # Fill all output samples reached by this internal step
        t_reach = float(np.nextafter(t_curr, np.inf))
        j_reach = np.searchsorted(ts_f, t_reach, side="right") - 1
        if j_reach > i:
            As[i + 1 : j_reach + 1, :] = A
            i = j_reach
    
    # Defensive: fill any remaining samples (should not happen)
    while (i + 1) < ts_f.size:
        i += 1
        As[i, :] = A
    
    t_out = t if _is_qty(t) else ts_f
    A_out = _state_output_from_canonical(
        As,
        canonical_A_unit=canonical_A_unit,
        A_out_unit=A_out_unit_eff,
    )
    return t_out, A_out
    

# Helpers for simulate_zoh_hybrid

def _sanitize_change_times_f(
    uct_f: Optional[np.ndarray],
    *,
    t0: float,
    tf: float,
    eps: float = 1e-12,
    warn: bool = False,
) -> np.ndarray:
    """
    Sanitize change times already expressed as floats in the solver time base.

    Returns a strictly increasing array with t0 < t < tf, removing duplicates
    within eps and clipping to the open interval (t0, tf).
    """
    if uct_f is None:
        return np.empty(0, dtype=float)
    times = np.asarray(uct_f, dtype=float)
    if times.size == 0:
        return np.empty(0, dtype=float)
    times = np.sort(times)

    mask = (times > t0 + eps) & (times < tf - eps)
    clipped = times[mask]
    if warn and clipped.size != times.size:
        import warnings
        warnings.warn("u_change_times clipped to (t0, tf).", RuntimeWarning)

    if clipped.size == 0:
        return np.empty(0, dtype=float)

    out = [clipped[0]]
    for x in clipped[1:]:
        if x - out[-1] > eps:
            out.append(x)
        elif warn:
            import warnings
            warnings.warn(
                "Duplicate / near-duplicate u_change_times removed.",
                RuntimeWarning,
            )
    return np.asarray(out, dtype=float)


def _build_internal_grid_zoh_hybrid(
    *,
    ts_f: np.ndarray,
    uct_f: np.ndarray,
    policy: Literal["hybrid", "exact_pwconst"],
    dt_base_f: Optional[float],
    max_step_f: Optional[float],
    eps: float = 1e-12,
) -> np.ndarray:
    """
    Build the internal time grid for ZOH hybrid simulation.

    Parameters
    ----------
    ts_f
        Output times as float array (strictly increasing), shape (N,).
    uct_f
        Sanitized change times (float array), strictly increasing and within (t0, tf).
        May be empty.
    policy
        "hybrid" or "exact_pwconst".
    dt_base_f
        Quantization base step (float). Required for policy="hybrid", and for
        policy="exact_pwconst" only if max_step_f forces subdivision.
    max_step_f
        Optional maximum allowed step. If None:
          - policy="exact_pwconst": never subdivide
          - policy="hybrid": subdivide by default using dt_base_f
    eps
        Numerical tolerance.
    Returns
    -------
    np.ndarray
        Internal grid as float array, strictly increasing, includes ts_f and uct_f.
    """
    ts_f = np.asarray(ts_f, dtype=float)
    if ts_f.ndim != 1 or ts_f.size < 2:
        raise ValueError("ts_f must be 1D with at least 2 points")
    if np.any(np.diff(ts_f) <= 0):
        raise ValueError("ts_f must be strictly increasing")

    uct_f = np.asarray(uct_f, dtype=float) if uct_f is not None else np.empty(0, dtype=float)
    if uct_f.size and np.any(np.diff(uct_f) <= 0):
        raise ValueError("uct_f must be strictly increasing (sanitize first)")

    if policy not in ("hybrid", "exact_pwconst"):
        raise ValueError("policy must be 'hybrid' or 'exact_pwconst'")

    if policy == "hybrid" and (dt_base_f is None or dt_base_f <= 0.0):
        raise ValueError("dt_base_f must be provided and > 0 for policy='hybrid'")

    if max_step_f is not None and max_step_f <= 0.0:
        raise ValueError("max_step_f must be > 0 when provided")

    t0 = float(ts_f[0])
    tf = float(ts_f[-1])

    # Breakpoints: union of output times, change times, and endpoints (endpoints are already in ts_f)
    bps = np.unique(np.concatenate((ts_f, uct_f, np.array([t0, tf], dtype=float))))
    bps.sort()
    grid_list: List[float] = [float(bps[0])]
    for a, b in zip(bps[:-1], bps[1:]):
        a = float(a)
        b = float(b)
        if b <= a + eps:
            continue
        dt = b - a
        if policy == "exact_pwconst":
            # One step by default; subdivide only if max_step is set and dt is too large
            if (max_step_f is None) or (dt <= max_step_f + eps):
                grid_list.append(b)
                continue
            # forced subdivision
            if dt_base_f is None or dt_base_f <= 0.0:
                raise ValueError(
                    "dt_base_f must be provided and > 0 when max_step_f forces "
                    "subdivision in policy='exact_pwconst'"
                )
        else:
            # policy == "hybrid"
            # If max_step is set and dt is small enough, single step; otherwise subdivide
            if (max_step_f is not None) and (dt <= max_step_f + eps):
                grid_list.append(b)
                continue
            # subdivide by default (dt_base_f already validated)

        # --- Subdivision (shared) ---
        n_full = int(np.floor(dt / dt_base_f))
        if n_full == 0:
            grid_list.append(b)
            continue
        for k in range(1, n_full + 1):
            tk = a + k * dt_base_f
            if tk < b - eps:
                grid_list.append(tk)
        if grid_list[-1] < b - eps:
            grid_list.append(b)

    grid = np.asarray(grid_list, dtype=float)

    # Final strictness check (defensive)
    if grid.size < 2 or np.any(np.diff(grid) <= 0):
        raise RuntimeError("Internal grid construction failed (non-increasing grid).")

    return grid


def simulate_zoh_hybrid(
    mats: LinMatrices,
    *,
    t: Any,
    A0: Any,
    u: UInput,
    t_unit: Any = None,
    A_out_unit: Any = None,
    A_unit: Any = None,
    dt_base: Any = None,
    max_step: Any = None,
    u_change_times: Any = None,
    policy: Literal["hybrid", "exact_pwconst"] = "hybrid",
    warn_dt_adjust: bool = False,
    zoh_cache: Any = None,
) -> Tuple[Any, Any]:
    """ZOH simulation on a *non-uniform* internal grid (hybrid strategy).

    This solver generalizes :func:`simulate_zoh` by building an internal grid as
    the union of output sample times and optional input change times, then
    subdividing long intervals with a quantized base step. This is useful when:
    - you want high resolution only where it matters (e.g., around dosing events),
    - you want to keep the ZOH discretization cache effective by reusing a small
      set of step sizes (via ``dt_base``),
    - ``u(t)`` is piecewise-constant (or has known discontinuities).
    Parameters
    ----------
    t
        Output sample times (1D, strictly increasing). Float array or pint.Quantity.
    dt_base
        Base step used to subdivide long intervals. If provided, subdivision
        uses multiples of ``dt_base`` (plus a final remainder). This typically
        improves cache hit rates for (Ad,Bd).
    max_step
        Maximum allowed internal step. If None, defaults to min(diff(t)).
    u_change_times
        Optional 1D sequence of times where the input may change discontinuously.
        These times are *included* in the internal grid (clipped to [t0, tf]).
        For ``policy='exact_pwconst'``, intervals are defined by the union of
        ``t`` and ``u_change_times`` and propagated exactly without further
        subdivision (unless ``max_step`` forces it).
    policy
        Strategy used to construct the internal ZOH integration grid.
        - "hybrid":
        Use an adaptive grid based on output times and u_change_times.
        Intervals larger than max_step are subdivided using a quantized
        step dt_base, favoring reuse of cached ZOH discretizations.
        - "exact_pwconst":
        Propagate exactly over each interval defined by output times and
        u_change_times using a single ZOH step, assuming piecewise-constant
        input. Subdivision is applied only if max_step is exceeded.
    Notes
    -----
    - The propagation is exact on each step (ZOH). The *approximation* (if any)
      comes from how you choose the internal grid when ``u`` is not truly
      piecewise-constant.
    - The optional ``zoh_cache`` follows the same protocol as in
      :func:`simulate_zoh`.
    - It constructs an internal grid that explicitly includes output and change times.
    """
    # Internal tolerance
    eps = 1e-12

    K, B = mats.K, mats.B
    n = K.shape[0]
    m = B.shape[1]

    if A_out_unit is not None and A_unit is not None:
        raise ValueError("Use only one of A_out_unit or deprecated A_unit")
    if A_out_unit is None:
        A_out_unit = A_unit

    if t_unit is None:
        if mats.meta is not None and mats.meta.get("t_unit") is not None:
            t_unit = mats.meta["t_unit"]
        else:
            t_unit = t.units if _is_qty(t) else 1.0

    canonical_A_unit, A_out_unit_eff = _resolve_A_units(
        A0,
        canonical_A_unit=(mats.meta or {}).get("A_unit", None),
        A_out_unit=A_out_unit,
    )

    ts_f = _to_float_array_time(t, t_unit)
    if ts_f.ndim != 1 or ts_f.size < 2:
        raise ValueError("t must be a 1D array with at least 2 points")
    if np.any(np.diff(ts_f) <= 0):
        raise ValueError("t must be strictly increasing")

    # Internal step semantics
    min_step = float(np.min(np.diff(ts_f)))

    max_step_f = None if max_step is None else _to_float_time(max_step, t_unit)
    if max_step_f is not None and max_step_f <= 0:
        raise ValueError("max_step must be positive")

    if (
        max_step_f is not None
        and max_step_f > min_step + eps
        and warn_dt_adjust
    ):
        print(
            f"[simulate_zoh_hybrid] max_step={max_step_f:g} > "
            f"min(diff(t))={min_step:g}."
        )

    dt_base_f = None
    if dt_base is not None:
        dt_base_f = _to_float_time(dt_base, t_unit)
        if dt_base_f <= 0:
            raise ValueError("dt_base must be positive")

    # Change times (convert + sanitize)
    t0 = float(ts_f[0])
    tf = float(ts_f[-1])
    uct_f = _to_float_array_time_any(u_change_times, t_unit)
    uct_f = _sanitize_change_times_f(uct_f, t0=t0, tf=tf, eps=eps, warn=warn_dt_adjust)

    # Build internal grid
    grid = _build_internal_grid_zoh_hybrid(
        ts_f=ts_f,
        uct_f=uct_f,
        policy=policy,
        dt_base_f=dt_base_f,
        max_step_f=max_step_f,
        eps=eps,
    )

    # Initial condition
    A0_f = _state_to_float_array_in_unit(A0, canonical_A_unit, name="A0")
    if A0_f.size != n:
        raise ValueError(f"A0 must have length n={n}")

    # Input callable normalized to floats
    u_fun = normalize_u(u, m, u_unit=mats.meta.get("u_unit") if mats.meta else None)

    # Cache helpers (robust to missing get/set)
    def _cache_get(dt_local: float):
        if zoh_cache is None:
            return None
        get = getattr(zoh_cache, "get", None)
        if get is None:
            return None
        return get(K, B, float(dt_local))

    def _cache_set(dt_local: float, Ad: np.ndarray, Bd: np.ndarray) -> None:
        if zoh_cache is None:
            return
        set_ = getattr(zoh_cache, "set", None)
        if set_ is None:
            return
        set_(K, B, float(dt_local), (Ad, Bd))

    # Sample at output times.
    #
    # IMPORTANT: do NOT use a pure "left" snap (searchsorted with side='left')
    # as a proxy for "nearest". With floating-point grids, tiny rounding
    # discrepancies can make grid[k] < ts_f[i] < grid[k+1] even when values
    # print as equal, causing an unintended jump to k+1.
    #
    # We therefore compute the nearest grid index for each output time.
    idx_r = np.searchsorted(grid, ts_f, side="left")
    idx_r = np.clip(idx_r, 1, grid.size - 1)
    idx_l = idx_r - 1
    # Choose the closer of left/right (tie -> left)
    choose_left = (ts_f - grid[idx_l]) <= (grid[idx_r] - ts_f)
    idx = np.where(choose_left, idx_l, idx_r).astype(int, copy=False)
    # After computing idx_l, idx_r and idx (nearest)
    dist = np.minimum(np.abs(ts_f - grid[idx_l]), np.abs(grid[idx_r] - ts_f))
    # tolerance relative to local step (avoid false positives)
    step_r = grid[idx_r] - grid[idx_l]
    tol = np.maximum(10 * eps, 1e-9 * step_r)   # parecido a lo que hice en pwconst
    if np.any(dist > tol):
        raise RuntimeError(
            "Output times are not aligned with internal grid beyond tolerance. "
            "Check u_change_times / dt_base / max_step."
        )
    # Handle the first point explicitly (clip above forces idx>=1)
    idx[0] = 0

    # Streaming propagation + sampling at exact grid nodes for output times
    As = np.zeros((ts_f.size, n), dtype=float)
    A = A0_f.copy()

    As[0, :] = A
    j = 1  # next output sample index to store
    next_k = int(idx[j]) if j < ts_f.size else None

    for k in range(grid.size - 1):
        t_curr = float(grid[k])
        t_next = float(grid[k + 1])
        dt_k = float(t_next - t_curr)

        cached = _cache_get(dt_k)
        if cached is None:
            Ad, Bd = discretize_zoh(K, B, dt_k, t_unit=None)
            _cache_set(dt_k, Ad, Bd)
        else:
            Ad, Bd = cached

        # Left-hold input on [t_curr, t_next)
        u_k = u_fun(float(np.nextafter(t_curr, np.inf)))
        A = Ad @ A + Bd @ u_k

        # Store if this grid node matches the next required output time
        if next_k is not None and (k + 1) == next_k:
            As[j, :] = A
            j += 1
            if j >= ts_f.size:
                break
            next_k = int(idx[j])

    # Defensive: if any remaining samples exist, fill with last state
    while j < ts_f.size:
        As[j, :] = A
        j += 1

    t_out = t if _is_qty(t) else ts_f
    A_out = _state_output_from_canonical(
        As,
        canonical_A_unit=canonical_A_unit,
        A_out_unit=A_out_unit_eff,
    )
    return t_out, A_out
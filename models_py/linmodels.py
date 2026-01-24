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

where:
- A: (n,) amounts (e.g., mg)
- u(t): (m,) input rates (e.g., mg/h)
- K: (n,n) 1/time
- B: (n,m) maps input rates into state rates
"""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass, replace
from typing import Any, Callable, Dict, Iterable, Mapping, Optional, Protocol, Tuple, Union, runtime_checkable

import numpy as np
from scipy.integrate import odeint
from scipy.linalg import expm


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
    """Convert time array to float ndarray in `t_unit`."""
    if _is_qty(t):
        # pint Quantity with numpy magnitude
        return np.asarray(t.to(t_unit).magnitude, dtype=float)
    return np.asarray(t, dtype=float)

def _to_float_array(x: Any) -> np.ndarray:
    """Convert array-like possibly containing quantities into float magnitudes."""
    if _is_qty(x):
        return np.asarray(x.magnitude, dtype=float)
    # numpy array of quantities is not supported here; caller should sanitize
    # That is: the case np.array([1*ureg.mg, 2*ureg.mg]) or similar, where
    # entries are quantities in a numpy.ndarray is not allowed. 
    return np.asarray(x, dtype=float)

def _maybe_attach_unit(arr: np.ndarray, unit: Any, *, enabled: bool) -> Any:
    """ 
    Convert npdarray into a vectorial pint.Quantity.

    Note that this is different to a numpy.ndarray with quantity entries.
    """
    if enabled and unit is not None:
        return arr*unit
    return arr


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
    ) -> Tuple[Any, Any]:
        if method.lower() == "odeint":
            return simulate_odeint(
                self.mats, t=t, A0=A0, u=u, t_unit=getattr(self.params, "t_unit", None),
                A_unit=getattr(self.params, "A_unit", None),
                odeint_kwargs=odeint_kwargs
            )
        if method.lower() == "zoh":
            return simulate_zoh(
                self.mats, t=t, A0=A0, u=u,
                t_unit=getattr(self.params, "t_unit", None),
                A_unit=getattr(self.params, "A_unit", None),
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
    if callable(u):
        def u_fun(ti: float) -> np.ndarray:
            val = u(ti)
            if _is_qty(val) and u_unit is not None:
                val = val.to(u_unit)
            arr = _to_float_array(val).reshape(-1)
            if arr.size == 1 and m == 1:
                return arr.astype(float)
            if arr.size != m:
                raise ValueError(f"u(t) must return length m={m}, got {arr.size}")
            return arr.astype(float)
        return u_fun
    # constant
    val = u
    if _is_qty(val) and u_unit is not None:
        val = val.to(u_unit)
    arr = _to_float_array(val).reshape(-1)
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
        # dt already in float-time units used by K
        dt_f = float(dt.to_base_units().magnitude) if _is_qty(dt) else float(dt)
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
    # Decide unit-enabled mode
    unit_enabled = _is_qty(t) or _is_qty(A0)
    if t_unit is None and _is_qty(t):
        t_unit = t.units
    t_f = _to_float_array_time(t, t_unit) if t_unit is not None else np.asarray(t, dtype=float)
    # A0 preparation
    A0_f = _to_float_array(A0).reshape(-1)
    if A0_f.size != n:
        raise ValueError(f"A0 must have length n={n}, got {A0_f.size}")
    # u preparation
    u_fun = normalize_u(u, m, u_unit=mats.meta.get("u_unit") if mats.meta else None)
    # RHS
    def rhs(A: np.ndarray, ti: float) -> np.ndarray:
        return (K @ A) + (B @ u_fun(ti))
    # Call to integrator
    kwargs = dict(hmax=np.inf)
    if odeint_kwargs:
        kwargs.update(dict(odeint_kwargs))
    A = odeint(rhs, A0_f, t_f, **kwargs)
    A = np.asarray(A, dtype=float)
    # Re-attach units if desired
    t_out = t if _is_qty(t) else t_f
    A_out = _maybe_attach_unit(A, A_unit, enabled=unit_enabled)
    return t_out, A_out


def _build_sample_times_from_spec(t: Any, sample_t: Any, *, t_unit: Any) -> Any:
    """
    Interpret sample_t:
    - None -> use t as given (assumed iterable of times)
    - scalar -> uniform sampling interval
    - iterable -> explicit sample times
    """
    if sample_t is None:
        return t

    # scalar interval
    if not isinstance(sample_t, (list, tuple, np.ndarray)) and not hasattr(sample_t, "__iter__"):
        # interval case
        dt_s = sample_t
        t_f = _to_float_array_time(t, t_unit)
        t0, tf = float(t_f[0]), float(t_f[-1])
        dt_f = _to_float_time(dt_s, t_unit)
        N = int(np.floor((tf - t0) / dt_f)) + 1
        grid = (t0 + dt_f * np.arange(N, dtype=float))
        # ensure last equals tf (or close): append if needed
        if grid[-1] < tf - 1e-12:
            grid = np.append(grid, tf)
        return grid * (t_unit if _is_qty(dt_s) or _is_qty(t) else 1.0)

    # iterable explicit times
    return sample_t


def simulate_zoh(
    mats: LinMatrices,
    *,
    t: Any,
    A0: Any,
    u: UInput,
    t_unit: Any = None,
    A_unit: Any = None,
    dt: Any = None,
    warn_dt_adjust: bool = False,
    zoh_cache: Any = None,
) -> Tuple[Any, Any]:
    """
    Discrete-time simulation using exact ZOH updates with a constant internal step `dt`.

    Parameters
    ----------
    t
        Output sample times (1D, strictly increasing). Can be float or pint.Quantity.
    dt
        Internal fixed step used for ZOH propagation. If None, uses min(diff(t)).
        If dt > min(diff(t)), dt is forced to min(diff(t)) (optionally warned).
    zoh_cache
        Cache lookup helper: expected interface is
          zoh_cache.get(K, B, dt_float) -> (Ad,Bd) or None
          zoh_cache.set(K, B, dt_float, (Ad,Bd))
        The code is robust and it allows working without cache
    Returns
    -------
    (t_out, A_out)
        Time samples and state trajectory sampled at `t`.
        Observables are computed later using C matrices (not here).
    """
    K, B = mats.K, mats.B
    n = K.shape[0]
    m = B.shape[1]
    unit_enabled = _is_qty(t) or _is_qty(A0) or _is_qty(dt)
    # Time unit base
    if t_unit is None:
        if _is_qty(t):
            t_unit = t.units
        else:
            t_unit = 1.0  # dimensionless base for floats

    # Output sample times as float array
    ts_f = _to_float_array_time(t, t_unit)
    if ts_f.ndim != 1 or ts_f.size < 2:
        raise ValueError("t must be a 1D array with at least 2 points")
    if np.any(np.diff(ts_f) <= 0):
        raise ValueError("t must be strictly increasing")
    # Determine internal dt (constant)
    min_step = float(np.min(np.diff(ts_f)))
    dt_f = min_step if dt is None else _to_float_time(dt, t_unit)
    if dt_f > min_step + 1e-12:
        dt_f = min_step
        if warn_dt_adjust:
            print(f"[simulate_zoh] dt adjusted to min_step={min_step:g} to match output sampling.")

    # Internal uniform grid
    t0, tf = float(ts_f[0]), float(ts_f[-1])
    grid = np.arange(t0, tf + 1e-12, dt_f, dtype=float)
    if grid[-1] < tf - 1e-12:
        grid = np.append(grid, tf)

    # Initial condition
    A0_f = _to_float_array(A0).reshape(-1)
    if A0_f.size != n:
        raise ValueError(f"A0 must have length n={n}")
    # Input callable normalized to floats
    u_fun = normalize_u(u, m, u_unit=mats.meta.get("u_unit") if mats.meta else None)
    # Propagate on internal grid (exact ZOH per interval)
    Agrid = np.zeros((grid.size, n), dtype=float)
    Agrid[0, :] = A0_f
    # Robust definitions of get and set for the case of non existence
    def _cache_get(dt_local: float):
        if zoh_cache is None:
            return None
        get = getattr(zoh_cache, "get", None)
        if get is None:
            return None
        return get(K, B, dt_local)
    def _cache_set(dt_local: float, Ad: np.ndarray, Bd: np.ndarray) -> None:
        if zoh_cache is None:
            return
        set_ = getattr(zoh_cache, "set", None)
        if set_ is None:
            return
        set_(K, B, dt_local, (Ad, Bd))
    # Read Ad and Bd 
    cached = _cache_get(dt_f)
    if cached is None:
        Ad0, Bd0 = discretize_zoh(K, B, dt_f, t_unit=None)
        _cache_set(dt_f, Ad0, Bd0)
    else:
        Ad0, Bd0 = cached
    # Main loop of simulation ZOH
    for k in range(grid.size - 1):
        dt_k = grid[k + 1] - grid[k]
        if abs(dt_k - dt_f) <= 10 * np.finfo(float).eps * max(1.0, dt_f):
            Ad, Bd = Ad0, Bd0
        else:
            # usually only the last step
            cached_k = _cache_get(dt_k)
            if cached_k is None:
                Ad, Bd = discretize_zoh(K, B, dt_k, t_unit=None)
                _cache_set(dt_k, Ad, Bd)
            else:
                Ad, Bd = cached_k
        Agrid[k + 1, :] = Ad @ Agrid[k, :] + Bd @ u_fun(grid[k])
    # Sample Agrid at requested times (nearest-left)
    idx = np.searchsorted(grid, ts_f, side="right") - 1
    idx = np.clip(idx, 0, grid.size - 1)
    As = Agrid[idx, :]
    # Final results
    t_out = t  # preserve original type (float array or quantity)
    A_out = _maybe_attach_unit(As, A_unit, enabled=unit_enabled)
    return t_out, A_out


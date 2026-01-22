"""
Generic utilities for linear time-invariant (LTI) PK models.

Design goals
------------
- Model-specific code lives in `models_py.models.<model>.py`.
- This module provides reusable infrastructure:
  - parameter updates (supports frozen and mutable dataclasses),
  - simulation (continuous via odeint, and fixed-step / sample-time ZOH),
  - exact ZOH discretization via matrix exponential.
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


@dataclass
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
        p2 = update_params(self.params, **param_overrides)
        mats = self.builder(p2)
        return LinSystem(model=self, params=p2, mats=mats)


@dataclass
class LinSystem:
    """A concrete instantiated LTI system: (params, matrices)."""
    model: LinModel
    params: Any
    mats: LinMatrices

    def simulate(
        self,
        *,
        method: str,
        t: Any,
        A0: Any,
        u: UInput,
        dt: Any = None,
        sample_t: Any = None,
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
                dt=dt, sample_t=sample_t, warn_dt_adjust=warn_dt_adjust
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
    """
    K, B = mats.K, mats.B
    n = K.shape[0]
    m = B.shape[1]

    # Decide unit-enabled mode
    unit_enabled = _is_qty(t) or _is_qty(A0)
    if t_unit is None and _is_qty(t):
        t_unit = t.units

    t_f = _to_float_array_time(t, t_unit) if t_unit is not None else np.asarray(t, dtype=float)
    A0_f = _to_float_array(A0).reshape(-1)
    if A0_f.size != n:
        raise ValueError(f"A0 must have length n={n}, got {A0_f.size}")

    u_fun = normalize_u(u, m, u_unit=mats.meta.get("u_unit") if mats.meta else None)

    def rhs(A: np.ndarray, ti: float) -> np.ndarray:
        return (K @ A) + (B @ u_fun(ti))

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
    sample_t: Any = None,
    warn_dt_adjust: bool = False,
) -> Tuple[Any, Any]:
    """
    Discrete-time simulation with exact ZOH updates.

    - If `sample_t` is an iterable of times: steps exactly between sample times (variable dt allowed).
    - If `sample_t` is a scalar interval: generates uniform sample times over [t0, tf].
    - If `sample_t` is None: uses `t` as sample times.

    `dt` is the internal step only when `sample_t` is None or scalar interval and you want a finer grid.
    For explicit `sample_t` iterable, `dt` is ignored.
    """
    K, B = mats.K, mats.B
    n = K.shape[0]
    m = B.shape[1]

    unit_enabled = _is_qty(t) or _is_qty(A0) or _is_qty(sample_t) or _is_qty(dt)
    if t_unit is None:
        # Default time unit: take from params if present; else if t is quantity, use its unit; else None
        if _is_qty(t):
            t_unit = t.units
        else:
            t_unit = 1.0  # "dimensionless" time base for floats

    # Determine sample times specification
    ts_spec = _build_sample_times_from_spec(t, sample_t, t_unit=t_unit)

    # If explicit iterable sample times, simulate with variable step on those times.
    if isinstance(ts_spec, (list, tuple, np.ndarray)) or (_is_qty(ts_spec) and hasattr(ts_spec, "__len__")):
        ts_f = _to_float_array_time(ts_spec, t_unit)
        if ts_f.ndim != 1 or ts_f.size < 2:
            raise ValueError("sample times must be a 1D array with at least 2 points")
        # enforce strictly increasing (soft)
        if np.any(np.diff(ts_f) <= 0):
            raise ValueError("sample times must be strictly increasing")
        A = np.zeros((ts_f.size, n), dtype=float)
        A[0, :] = _to_float_array(A0).reshape(-1)
        if A.shape[1] != n:
            raise ValueError(f"A0 must have length n={n}")

        u_fun = normalize_u(u, m, u_unit=mats.meta.get("u_unit") if mats.meta else None)

        # variable-step exact ZOH from ts_k to ts_{k+1}
        for k in range(ts_f.size - 1):
            dt_k = ts_f[k + 1] - ts_f[k]
            Ad, Bd = discretize_zoh(K, B, dt_k, t_unit=None)  # dt_k already float in chosen base
            A[k + 1, :] = Ad @ A[k, :] + Bd @ u_fun(ts_f[k])
        t_out = ts_spec
        A_out = _maybe_attach_unit(A, A_unit, enabled=unit_enabled)
        return t_out, A_out

    # Otherwise ts_spec is a quantity array created above (handled by variable step path) or something unexpected
    # If ts_spec is a numpy array of floats, it reaches above.
    # Fallback: treat as time array
    ts_f = _to_float_array_time(ts_spec, t_unit)
    if ts_f.size < 2:
        raise ValueError("Need at least 2 time points")

    # Determine internal dt grid
    min_step = float(np.min(np.diff(ts_f)))
    dt_f = min_step if dt is None else _to_float_time(dt, t_unit)
    if dt_f > min_step + 1e-12:
        dt_f = min_step
        if warn_dt_adjust:
            print(f"[simulate_zoh] dt adjusted to min_step={min_step:g} to match sample times.")

    # Build internal grid and map to sample indices
    t0, tf = float(ts_f[0]), float(ts_f[-1])
    grid = np.arange(t0, tf + 1e-12, dt_f, dtype=float)
    if grid[-1] < tf - 1e-12:
        grid = np.append(grid, tf)

    # Precompute Ad,Bd for constant dt (except possibly last step)
    u_fun = normalize_u(u, m, u_unit=mats.meta.get("u_unit") if mats.meta else None)
    Agrid = np.zeros((grid.size, n), dtype=float)
    Agrid[0, :] = _to_float_array(A0).reshape(-1)
    if Agrid.shape[1] != n:
        raise ValueError(f"A0 must have length n={n}")

    for k in range(grid.size - 1):
        dt_k = grid[k + 1] - grid[k]
        Ad, Bd = discretize_zoh(K, B, dt_k, t_unit=None)
        Agrid[k + 1, :] = Ad @ Agrid[k, :] + Bd @ u_fun(grid[k])

    # Sample Agrid at requested ts_f (nearest-left)
    idx = np.searchsorted(grid, ts_f, side="right") - 1
    idx = np.clip(idx, 0, grid.size - 1)
    As = Agrid[idx, :]

    # Output time array: preserve original type if possible
    t_out = ts_spec if _is_qty(ts_spec) else ts_f
    A_out = _maybe_attach_unit(As, A_unit, enabled=unit_enabled)
    return t_out, A_out

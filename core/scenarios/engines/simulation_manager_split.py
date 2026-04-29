"""core.scenarios.engines.simulation_manager_split

Batch simulation orchestration for **hybrid split-ZOH** models.

This engine targets additive hybrid dynamics:

    dA/dt = K A + B u(t) + g(A, t, u)

and performs operator splitting on an internal ZOH grid:

1) exact linear propagation per interval via ZOH discretization (Ad,Bd),
2) non-linear correction via an explicit method (Euler / Heun / RK4)
   with optional substepping.

The design intentionally mirrors ``simulation_manager`` (linear) and
``simulation_manager_nl`` (non-linear) to keep runners and notebooks uniform.
"""

from __future__ import annotations

from dataclasses import dataclass
from collections import OrderedDict
from math import ceil
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union, Literal, TypeAlias

import copy
import hashlib

import numpy as np

from core.models_py.hybridmodels import HybridLinNLModel, HybridSystem, NonlinearTerm
from core.models_py.linmodels import (
    discretize_zoh,
    normalize_u,
    _is_qty,
    _to_float_array,
    _to_float_array_time,
    _to_float_time,
    _to_float_array_time_any,
    _sanitize_change_times_f,
    _build_internal_grid_zoh_hybrid,
    _resolve_A_units,
    _state_output_from_canonical,
    _state_to_float_array_in_unit,
    _resolve_time_unit,
)
from core.scenarios.engines.simulation_manager import _normalize_overrides


try:
    # Optional: allows g(u) to return pint quantities.
    from core.ownSetting.units import (
        strip_units_array,
        resolve_input_rate_unit as _resolve_input_rate_unit,
    )
except Exception:  # pragma: no cover
    strip_units_array = None  # type: ignore
    _resolve_input_rate_unit = None  # type: ignore


MethodSplit = Literal["zoh"]
ZOHPolicy = Literal["uniform", "hybrid", "exact_pwconst"]
NLMethod = Literal["euler", "heun", "rk4", "imp_euler"]
SplitScheme = Literal["lie", "strang"]

TimeLike1D: TypeAlias = Any
StateLike1D: TypeAlias = Any
UInput: TypeAlias = Any


@dataclass(frozen=True)
class SplitSpec:
    """Split-ZOH specification.

    This extends the linear ``SimSpec`` fields with non-linear correction options.
    """

    # common
    t: TimeLike1D
    A0: StateLike1D
    A_out_unit: Any = None
    u: UInput = 0.0

    # ZOH grid policy
    method: MethodSplit = "zoh"
    zoh_policy: ZOHPolicy = "uniform"
    dt: Any = None
    dt_base: Any = None
    max_step: Any = None
    # NEW: automatic macro-step cap derived from NL settings (used when max_step is None)
    macro_dt_factor: float = 10.0     # macro_dt_max = macro_dt_factor * nl_dt_max
    macro_dt_max: Any = None          # explicit override for auto cap (in t_unit)
    u_change_times: Any = None
    # Optional override for the input matrix used by the linear part.
    # When provided, it must have shape (n, m_eff) and is used instead of sys.mats.B.
    B_override: Any = None
    # Exact discontinuities (bolus as instantaneous state jumps)
    # Sequence of (t_float, jump_vec) where jump_vec has shape (n,).
    state_jumps: Any = None
    warn_dt_adjust: bool = False
    attach_units: bool = True

    # Non-linear correction
    nl_method: NLMethod = "heun"
    nl_substeps: int = 1
    nl_clip_nonneg: bool = False
    # NEW: substepping controlled by step bounds (in t_unit)
    nl_dt_max: Any = None   # e.g., 0.25 * ureg.h or float in solver t_unit
    nl_dt_min: Any = None   # optional lower bound (avoid too many tiny steps)

    # NEW: optional adaptive integrator for NL correction (Dormand–Prince RK45)
    nl_adaptive: bool = False
    nl_rtol: float = 1e-6
    nl_atol: float = 1e-9

    # NEW: splitting scheme
    split_scheme: SplitScheme = "lie"
    # Implicit Euler controls (advanced; optional)
    newton_maxiter: int = 12
    newton_tol: float = 1e-10

    def __post_init__(self) -> None:
        if self.method != "zoh":
            raise ValueError("SplitSpec currently supports only method='zoh'")
        if self.zoh_policy not in ("uniform", "hybrid", "exact_pwconst"):
            raise ValueError("zoh_policy must be 'uniform', 'hybrid', or 'exact_pwconst'")
        if self.nl_method not in ("euler", "heun", "rk4", "imp_euler"):
            raise ValueError("nl_method must be one of 'euler','heun','rk4','imp_euler'")
        if int(self.nl_substeps) <= 0:
            raise ValueError("nl_substeps must be >= 1")
        if int(self.newton_maxiter) <= 0:
            raise ValueError("newton_maxiter must be >= 1")
        if float(self.newton_tol) <= 0:
            raise ValueError("newton_tol must be > 0")
        if self.nl_dt_max is not None:
            dt_max = float(self.nl_dt_max.magnitude) if _is_qty(self.nl_dt_max) else float(self.nl_dt_max)
            if dt_max <= 0:
                raise ValueError("nl_dt_max must be > 0")
        if self.nl_dt_min is not None:
            dt_min = float(self.nl_dt_min.magnitude) if _is_qty(self.nl_dt_min) else float(self.nl_dt_min)
            if dt_min <= 0:
                raise ValueError("nl_dt_min must be > 0")
        if bool(self.nl_adaptive):
            if float(self.nl_rtol) <= 0 or float(self.nl_atol) <= 0:
                raise ValueError("nl_rtol and nl_atol must be > 0")
        if self.split_scheme not in ("lie", "strang"):
            raise ValueError("split_scheme must be 'lie' or 'strang'")
        if float(self.macro_dt_factor) < 1:
            raise ValueError("macro_dt_factor must be >= 1")
        if self.macro_dt_max is not None:
            mm = float(self.macro_dt_max.magnitude) if _is_qty(self.macro_dt_max) else float(self.macro_dt_max)
            if mm <= 0:
                raise ValueError("macro_dt_max must be > 0")


@dataclass(frozen=True)
class SimJobSplit:
    """A single split simulation job."""

    overrides: Mapping[str, Any] | None
    tag: Optional[str] = None


@dataclass(frozen=True)
class SimResultSplit:
    """Simulation output."""

    job: SimJobSplit
    t: Any
    A: Any
    params: Any = None
    mats: Any = None


class LRUCache:
    """Tiny LRU cache (minimal implementation)."""

    def __init__(self, maxsize: int = 256) -> None:
        if maxsize <= 0:
            raise ValueError("maxsize must be positive")
        self.maxsize = int(maxsize)
        self._data: "OrderedDict[Any, Any]" = OrderedDict()

    def get(self, key: Any, default: Any = None) -> Any:
        if key not in self._data:
            return default
        self._data.move_to_end(key, last=True)
        return self._data[key]

    def set(self, key: Any, value: Any) -> None:
        if key in self._data:
            self._data.move_to_end(key)
        self._data[key] = value
        if len(self._data) > self.maxsize:
            self._data.popitem(last=False)

    def clear(self) -> None:
        self._data.clear()


def _hash_overrides(overrides: Mapping[str, Any] | None) -> str:
    items = sorted((str(k), str(v)) for k, v in _normalize_overrides(overrides).items())
    return hashlib.sha256(repr(items).encode("utf-8")).hexdigest()


def _chunk_jobs(jobs: Sequence[SimJobSplit], chunk_size: int) -> List[List[SimJobSplit]]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    out: List[List[SimJobSplit]] = []
    for i in range(0, len(jobs), chunk_size):
        out.append(list(jobs[i : i + chunk_size]))
    return out


def _strip(x: Any) -> np.ndarray:
    if strip_units_array is None:
        return np.asarray(x, dtype=float)
    return np.asarray(strip_units_array(x), dtype=float)


def _g_eval(g: NonlinearTerm, A: np.ndarray, t: float, u: np.ndarray) -> np.ndarray:
    return _strip(g(A, float(t), u)).reshape(-1)


def _imp_euler_step(
    g: NonlinearTerm,
    A0: np.ndarray,
    t1: float,
    u: np.ndarray,
    dt: float,
    *,
    maxiter: int,
    tol: float,
) -> np.ndarray:
    """Implicit Euler on the NL correction: A = A0 + dt*g(A,t1,u)."""
    # Simple Newton with finite-diff Jacobian (opt-in; used rarely).
    A = A0.copy()
    n = A.size
    eps_fd = 1e-7

    def F(x: np.ndarray) -> np.ndarray:
        return x - A0 - dt * _g_eval(g, x, t1, u)

    for _ in range(maxiter):
        fx = F(A)
        nrm = float(np.linalg.norm(fx, ord=np.inf))
        if nrm < tol:
            return A
        # Jacobian by forward differences
        J = np.eye(n)
        for i in range(n):
            xh = A.copy()
            xh[i] += eps_fd
            J[:, i] = (F(xh) - fx) / eps_fd
        try:
            d = np.linalg.solve(J, -fx)
        except np.linalg.LinAlgError:
            break
        A = A + d
    return A


def _nl_correct(
    g: NonlinearTerm,
    A: np.ndarray,
    t0: float,
    dt: float,
    u: np.ndarray,
    *,
    nl_method: NLMethod,
    n_sub: int,
    clip_nonneg: bool,
    newton_maxiter: int,
    newton_tol: float,
) -> np.ndarray:
    """
    Apply nonlinear correction over one time step after exact linear ZOH propagation.

    This function performs the second stage of a Lie–Trotter splitting scheme
    for hybrid systems of the form:

        dA/dt = K A + B u(t) + g(A, t, u),

    where the linear part (K, B) has already been integrated exactly over Δt
    assuming zero-order hold (ZOH) input.

    Parameters
    ----------
    A : np.ndarray
        State vector after exact linear propagation over Δt:
            A_lin = Φ_L(Δt)(A_k)
        where Φ_L denotes the exact linear flow.

    g : Callable[[np.ndarray, float, np.ndarray], np.ndarray]
        Nonlinear vector field g(A, t, u) defining the additive nonlinear
        component of the ODE. Must return a vector of same dimension as A.

    t0 : float
        Time at which the nonlinear field is evaluated.
        Typically t_k or t_{k+1}, depending on the splitting convention.
        Since u(t) is ZOH within the interval, g is evaluated using u_k.

    u : np.ndarray
        Input vector held constant over the current interval [t_k, t_{k+1}].

    dt : float
        Time step length Δt over which the nonlinear correction is applied.

    nl_method : str, optional
        Explicit integration scheme for the nonlinear subsystem:
            - "euler" : first-order explicit Euler
            - "heun"  : second-order RK2 (predictor–corrector)
            - "rk4"   : classical fourth-order Runge–Kutta
            - "imp_euler" : implicit Euler (fixed-point / Newton FD)
        Default is "heun".

    n_sub : int, optional
        Number of substeps used to integrate the nonlinear subsystem
        over Δt. If n_sub > 1, the interval Δt is divided into equal
        subintervals Δt/n_sub, improving stability for stiff nonlinear
        components (e.g., strong TMDD association).

    clip_nonneg : bool, optional
        If True, negative state values after correction are clipped to zero.
        Useful for pharmacokinetic states representing amounts or
        concentrations where negativity is non-physical.

    Returns
    -------
    np.ndarray
        Corrected state vector A_{k+1} approximating:

            A_{k+1} ≈ Φ_N(Δt) ∘ Φ_L(Δt) (A_k)

        where Φ_N is numerically approximated using the selected method.

    Notes
    -----
    Mathematical formulation:

        Let A* = Φ_L(Δt)(A_k) be the exact linear ZOH solution.
        The nonlinear correction integrates:

            dA/dτ = g(A, t_eval, u_k),
            A(0) = A*,
            τ ∈ [0, Δt].

        This corresponds to a Lie–Trotter splitting of the full system:

            A_{k+1} ≈ Φ_N(Δt) Φ_L(Δt) A_k.

        The global accuracy of the full split scheme is first order
        in Δt (O(Δt)), even if a higher-order explicit method (e.g., RK4)
        is used for the nonlinear substep, due to the splitting error.

    Stability considerations
    ------------------------
    For strongly nonlinear or stiff terms (e.g., high k_on in TMDD),
    reducing Δt or increasing n_sub is recommended to maintain
    numerical stability.
    """
    if n_sub <= 1:
        dt_s = dt
        if nl_method == "euler":
            A = A + dt_s * _g_eval(g, A, t0, u)
        elif nl_method == "heun":
            k1 = _g_eval(g, A, t0, u)
            k2 = _g_eval(g, A + dt_s * k1, t0 + dt_s, u)
            A = A + 0.5 * dt_s * (k1 + k2)
        elif nl_method == "rk4":
            k1 = _g_eval(g, A, t0, u)
            k2 = _g_eval(g, A + 0.5 * dt_s * k1, t0 + 0.5 * dt_s, u)
            k3 = _g_eval(g, A + 0.5 * dt_s * k2, t0 + 0.5 * dt_s, u)
            k4 = _g_eval(g, A + dt_s * k3, t0 + dt_s, u)
            A = A + (dt_s / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        else:  # imp_euler
            A = _imp_euler_step(g, A0=A, t1=t0 + dt_s, u=u, dt=dt_s, maxiter=newton_maxiter, tol=newton_tol)
    else:
        dt_s = dt / float(n_sub)
        for j in range(int(n_sub)):
            tj = t0 + j * dt_s
            A = _nl_correct(
                g,
                A,
                tj,
                dt_s,
                u,
                nl_method=nl_method,
                n_sub=1,
                clip_nonneg=False,
                newton_maxiter=newton_maxiter,
                newton_tol=newton_tol,
            )

    if clip_nonneg:
        A = np.maximum(A, 0.0)
    return A

def _compute_nsub(
    dt_k: float,
    *,
    nl_substeps: int,
    nl_dt_max: Any,
    nl_dt_min: Any,
    t_unit: Any,
) -> int:
    """Compute number of NL substeps for an interval of length dt_k (float in t_unit)."""
    n = int(nl_substeps) if int(nl_substeps) > 0 else 1

    dt_max_f: Optional[float] = None
    if nl_dt_max is not None:
        dt_max_f = _to_float_time(nl_dt_max, t_unit) if _is_qty(nl_dt_max) else float(nl_dt_max)
        if dt_max_f <= 0:
            raise ValueError("nl_dt_max must be positive")

    dt_min_f: Optional[float] = None
    if nl_dt_min is not None:
        dt_min_f = _to_float_time(nl_dt_min, t_unit) if _is_qty(nl_dt_min) else float(nl_dt_min)
        if dt_min_f <= 0:
            raise ValueError("nl_dt_min must be positive")

    # Refine by dt_max: enforce dt_k / n <= dt_max  => n >= dt_k/dt_max
    if dt_max_f is not None:
        n = max(n, int(ceil(float(dt_k) / float(dt_max_f))))

    # Coarsen by dt_min: enforce dt_k / n >= dt_min => n <= dt_k/dt_min
    if dt_min_f is not None:
        n_max = max(1, int(np.floor(float(dt_k) / float(dt_min_f)))) if dt_k > 0 else 1
        n = min(n, n_max)

    return max(1, int(n))


def _nl_correct_adaptive_rk45(
    g: NonlinearTerm,
    A: np.ndarray,
    t0: float,
    dt: float,
    u: np.ndarray,
    *,
    rtol: float,
    atol: float,
    dt_min: Optional[float],
    dt_max: Optional[float],
    clip_nonneg: bool,
    newton_maxiter: int,
    newton_tol: float,
) -> np.ndarray:
    """Adaptive Dormand–Prince RK45 for dA/dt = g(A,t,u) with constant u over the interval."""
    # If user chose implicit Euler for NL, keep it deterministic (no adaptive RK) and fall back.
    # (Adaptive RK is meant for explicit NL flows.)
    if dt <= 0:
        return A

    # Dormand–Prince 5(4) tableau (compact constants)
    c2, c3, c4, c5, c6, c7 = 1/5, 3/10, 4/5, 8/9, 1.0, 1.0
    a21 = 1/5
    a31, a32 = 3/40, 9/40
    a41, a42, a43 = 44/45, -56/15, 32/9
    a51, a52, a53, a54 = 19372/6561, -25360/2187, 64448/6561, -212/729
    a61, a62, a63, a64, a65 = 9017/3168, -355/33, 46732/5247, 49/176, -5103/18656
    a71, a72, a73, a74, a75, a76 = 35/384, 0.0, 500/1113, 125/192, -2187/6784, 11/84

    # 5th order solution weights (b)
    b1, b2, b3, b4, b5, b6, b7 = a71, a72, a73, a74, a75, a76, 0.0
    # 4th order weights (bhat)
    bh1, bh2, bh3, bh4, bh5, bh6, bh7 = 5179/57600, 0.0, 7571/16695, 393/640, -92097/339200, 187/2100, 1/40

    def f(y: np.ndarray, tt: float) -> np.ndarray:
        return _g_eval(g, y, tt, u)

    t = float(t0)
    y = A.copy()
    tf = float(t0 + dt)

    # Step bounds
    h = float(dt)
    if dt_max is not None:
        h = min(h, float(dt_max))
    if dt_min is not None:
        h = max(h, float(dt_min))
    h = min(h, tf - t)

    safety = 0.9
    min_fac, max_fac = 0.2, 5.0

    # guard to avoid infinite loops
    max_steps = 100000
    steps = 0

    while t < tf - 1e-15:
        steps += 1
        if steps > max_steps:
            # fallback: accept last value
            break

        h = min(h, tf - t)

        k1 = f(y, t)
        k2 = f(y + h*(a21*k1), t + c2*h)
        k3 = f(y + h*(a31*k1 + a32*k2), t + c3*h)
        k4 = f(y + h*(a41*k1 + a42*k2 + a43*k3), t + c4*h)
        k5 = f(y + h*(a51*k1 + a52*k2 + a53*k3 + a54*k4), t + c5*h)
        k6 = f(y + h*(a61*k1 + a62*k2 + a63*k3 + a64*k4 + a65*k5), t + c6*h)

        y5 = y + h*(b1*k1 + b2*k2 + b3*k3 + b4*k4 + b5*k5 + b6*k6)
        k7 = f(y5, t + c7*h)
        y4 = y + h*(bh1*k1 + bh2*k2 + bh3*k3 + bh4*k4 + bh5*k5 + bh6*k6 + bh7*k7)

        e = y5 - y4
        scale = float(atol) + float(rtol)*np.maximum(np.abs(y), np.abs(y5))
        err = float(np.max(np.abs(e) / scale))

        if err <= 1.0:
            t += h
            y = y5
            if clip_nonneg:
                y = np.maximum(y, 0.0)

        # Step size update
        if err == 0.0:
            fac = max_fac
        else:
            fac = safety * (err ** (-0.2))  # based on 4th order error estimate
            fac = min(max_fac, max(min_fac, fac))

        h = h * fac
        if dt_max is not None:
            h = min(h, float(dt_max))
        if dt_min is not None:
            h = max(h, float(dt_min))

        # If we keep rejecting at dt_min, do one implicit Euler step as a safety net
        if err > 1.0 and dt_min is not None and h <= float(dt_min):
            y = _imp_euler_step(g, A0=y, t1=t + float(dt_min), u=u, dt=float(dt_min),
                                maxiter=newton_maxiter, tol=newton_tol)
            if clip_nonneg:
                y = np.maximum(y, 0.0)
            t += float(dt_min)

    return y


def _nl_flow(
    g: NonlinearTerm,
    A: np.ndarray,
    t0: float,
    dt: float,
    u: np.ndarray,
    *,
    nl_method: NLMethod,
    nl_substeps: int,
    nl_dt_max: Any,
    nl_dt_min: Any,
    nl_adaptive: bool,
    nl_rtol: float,
    nl_atol: float,
    t_unit: Any,
    clip_nonneg: bool,
    newton_maxiter: int,
    newton_tol: float,
) -> np.ndarray:
    """Integrate the NL subsystem over dt using either fixed substeps or adaptive RK45."""
    if dt <= 0:
        return A
    if bool(nl_adaptive):
        dt_max_f = None if nl_dt_max is None else (_to_float_time(nl_dt_max, t_unit) if _is_qty(nl_dt_max) else float(nl_dt_max))
        dt_min_f = None if nl_dt_min is None else (_to_float_time(nl_dt_min, t_unit) if _is_qty(nl_dt_min) else float(nl_dt_min))
        return _nl_correct_adaptive_rk45(
            g, A, t0, dt, u,
            rtol=float(nl_rtol),
            atol=float(nl_atol),
            dt_min=dt_min_f,
            dt_max=dt_max_f,
            clip_nonneg=clip_nonneg,
            newton_maxiter=newton_maxiter,
            newton_tol=newton_tol,
        )
    n_sub = _compute_nsub(
        float(dt),
        nl_substeps=int(nl_substeps),
        nl_dt_max=nl_dt_max,
        nl_dt_min=nl_dt_min,
        t_unit=t_unit,
    )
    return _nl_correct(
        g, A, t0, dt, u,
        nl_method=nl_method,
        n_sub=int(n_sub),
        clip_nonneg=clip_nonneg,
        newton_maxiter=newton_maxiter,
        newton_tol=newton_tol,
    )



def simulate_split_zoh(
    sys: HybridSystem,
    *,
    t: Any,
    A0: Any,
    u: Any,
    t_unit: Any = None,
    A_out_unit: Any = None,
    # ZOH grid
    zoh_policy: ZOHPolicy = "uniform",
    dt: Any = None,
    dt_base: Any = None,
    max_step: Any = None,
    macro_dt_factor: float = 10.0,
    macro_dt_max: Any = None,
    u_change_times: Any = None,
    warn_dt_adjust: bool = False,
    zoh_cache: Any = None,
    # NL correction
    nl_method: NLMethod = "heun",
    nl_substeps: int = 1,
    nl_clip_nonneg: bool = False,
    newton_maxiter: int = 12,
    newton_tol: float = 1e-10,
    # NEW: NL step-size controls (in t_unit)
    nl_dt_max: Any = None,
    nl_dt_min: Any = None,
    # NEW: adaptive RK45 for NL correction
    nl_adaptive: bool = False,
    nl_rtol: float = 1e-6,
    nl_atol: float = 1e-9,
    # NEW: splitting scheme
    split_scheme: SplitScheme = "lie",
) -> Tuple[Any, Any]:
    """
    Split-ZOH simulation for a single instantiated system.

    This solver uses the strategy of simulate_zoh_hybrid, but extends it with a second non-linear
    correction stage per interval, effectively implementing a Lie–Trotter splitting scheme for additive
    hybrid systems of the form:
    dA/dt = K A + B u(t) + g(A, t, u)

    where the linear part (K, B) is integrated exactly over each interval via ZOH discretization,
    and the nonlinear part g is then corrected via an explicit method (Euler / Heun / RK4) 
    with optional substepping for improved stability.
    """

    eps = 1e-12

    K, B = sys.mats.K, sys.mats.B
    n = int(K.shape[0])
    m = int(B.shape[1])

    t_unit = _resolve_time_unit(
        t,
        canonical_t_unit=(sys.mats.meta or {}).get("t_unit", None),
        t_unit=t_unit,
        quantity_name="time",
    )
    if t_unit is None:
        t_unit = 1.0
    canonical_A_unit, A_out_unit_eff = _resolve_A_units(
        A0, canonical_A_unit=(sys.mats.meta or {}).get("A_unit", None), A_out_unit=A_out_unit
    )

    ts_f = _to_float_array_time(t, t_unit)
    if ts_f.ndim != 1 or ts_f.size < 2:
        raise ValueError("t must be a 1D array with at least 2 points")
    if np.any(np.diff(ts_f) <= 0):
        raise ValueError("t must be strictly increasing")

    # Internal grid
    if zoh_policy == "uniform":
        # dt default is min diff
        min_step = float(np.min(np.diff(ts_f)))
        if dt is None:
            dt_f = min_step
        else:
            dt_f = _to_float_time(dt, t_unit) if t_unit is not None else float(dt)
        if dt_f <= 0:
            raise ValueError("dt must be positive")
        if dt_f > min_step + eps and warn_dt_adjust:
            print(f"[simulate_split_zoh] dt={dt_f:g} > min(diff(t))={min_step:g}.")
        # build uniform grid from t0..tf with dt_f, always including output times via snapping
        # We follow the same approach as simulate_zoh: internal grid and then sample.
        t0 = float(ts_f[0])
        tf = float(ts_f[-1])
        n_steps = int(ceil((tf - t0) / dt_f))
        grid = t0 + np.arange(n_steps + 1, dtype=float) * dt_f
        if grid[-1] < tf - eps:
            grid = np.append(grid, tf)
        else:
            grid[-1] = tf
    else:
        t0 = float(ts_f[0])
        tf = float(ts_f[-1])
        min_step = float(np.min(np.diff(ts_f)))
        # --- NEW: effective macro-step cap (splitting step) ---
        # Priority:
        # 1) user max_step (explicit)
        # 2) macro_dt_max (explicit auto-cap)
        # 3) derived from nl_dt_max via macro_dt_factor
        max_step_eff = max_step
        if max_step_eff is None:
            if macro_dt_max is not None:
                max_step_eff = macro_dt_max
            elif nl_dt_max is not None:
                # derive macro cap from NL cap
                if _is_qty(nl_dt_max):
                    max_step_eff = float(macro_dt_factor) * nl_dt_max
                else:
                    max_step_eff = float(macro_dt_factor) * float(nl_dt_max)
        max_step_f = None if max_step_eff is None else _to_float_time(max_step_eff, t_unit)
        if max_step_f is not None and max_step_f <= 0:
            raise ValueError("max_step must be positive")
        if max_step_f is not None and max_step_f > min_step + eps and warn_dt_adjust:
            print(f"[simulate_split_zoh] max_step={max_step_f:g} > min(diff(t))={min_step:g}.")
        # --- NEW: dt_base required for exact_pwconst when macro refinement is active ---
        dt_base_eff = dt_base
        if zoh_policy == "exact_pwconst" and max_step_f is not None:
            if dt_base_eff is None:
                # minimal consistent choice: base step equals the macro cap
                dt_base_eff = max_step_eff

        dt_base_f = None
        if dt_base_eff is not None:
            dt_base_f = _to_float_time(dt_base_eff, t_unit)
            if dt_base_f <= 0:
                raise ValueError("dt_base must be positive")

        uct_f = _to_float_array_time_any(u_change_times, t_unit)
        uct_f = _sanitize_change_times_f(uct_f, t0=t0, tf=tf, eps=eps, warn=warn_dt_adjust)
        grid = _build_internal_grid_zoh_hybrid(
            ts_f=ts_f,
            uct_f=uct_f,
            policy="hybrid" if zoh_policy == "hybrid" else "exact_pwconst",
            dt_base_f=dt_base_f,
            max_step_f=max_step_f,
            eps=eps,
        )

    # Initial condition
    A = _state_to_float_array_in_unit(A0, canonical_A_unit, name="A0").astype(float)
    if A.size != n:
        raise ValueError(f"A0 must have length n={n}")

    effective_u_unit = (
        _resolve_input_rate_unit(
            canonical_u_unit=sys.mats.meta.get("u_unit") if sys.mats.meta else None,
            A_unit=canonical_A_unit,
            t_unit=t_unit,
            quantity_name="input",
        )
        if _resolve_input_rate_unit is not None
        else (sys.mats.meta.get("u_unit") if sys.mats.meta else None)
    )
    u_fun = normalize_u(u, m, u_unit=effective_u_unit, A_unit=canonical_A_unit, t_unit=t_unit)

    # Cache helpers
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
        set_(K, B, float(dt_local), Ad, Bd)

    # Propagate on internal grid
    Agrid = np.zeros((grid.size, n), dtype=float)
    Agrid[0, :] = A

    def _right_limit_time(t: float) -> float:
        """
        Devuelve el siguiente float representable hacia +inf.
        Sirve para evaluar u(t) en el límite derecho del intervalo.
        """
        return float(np.nextafter(t, np.inf))

    for k in range(grid.size - 1):
        tk = float(grid[k])
        dt_k = float(grid[k + 1] - grid[k])
        uk = np.asarray(u_fun(_right_limit_time(tk)), dtype=float).reshape(-1)
        cached = _cache_get(dt_k)
        if cached is None:
            # Use the same time unit used to interpret the output grid.
            Ad, Bd = discretize_zoh(K, B, dt_k, t_unit=None)
            _cache_set(dt_k, Ad, Bd)
        else:
            Ad, Bd = cached

        # 1) split step on this interval
        if split_scheme == "lie":
            # Lie–Trotter: L(Δt) then N(Δt)
            A_lin = (Ad @ Agrid[k, :]) + (Bd @ uk)
            A_next = _nl_flow(
                sys.g,
                A_lin,
                t0=tk,
                dt=dt_k,
                u=uk,
                nl_method=nl_method,
                nl_substeps=int(nl_substeps),
                nl_dt_max=nl_dt_max,
                nl_dt_min=nl_dt_min,
                nl_adaptive=bool(nl_adaptive),
                nl_rtol=float(nl_rtol),
                nl_atol=float(nl_atol),
                t_unit=t_unit,
                clip_nonneg=bool(nl_clip_nonneg),
                newton_maxiter=int(newton_maxiter),
                newton_tol=float(newton_tol),
            )
        else:
            # Strang (order 2): N(Δt/2) -> L(Δt) -> N(Δt/2)
            half = 0.5 * dt_k
            A_half = _nl_flow(
                sys.g,
                Agrid[k, :],
                t0=tk,
                dt=half,
                u=uk,
                nl_method=nl_method,
                nl_substeps=int(nl_substeps),
                nl_dt_max=nl_dt_max,
                nl_dt_min=nl_dt_min,
                nl_adaptive=bool(nl_adaptive),
                nl_rtol=float(nl_rtol),
                nl_atol=float(nl_atol),
                t_unit=t_unit,
                clip_nonneg=bool(nl_clip_nonneg),
                newton_maxiter=int(newton_maxiter),
                newton_tol=float(newton_tol),
            )
            A_lin = (Ad @ A_half) + (Bd @ uk)
            A_next = _nl_flow(
                sys.g,
                A_lin,
                t0=tk + half,
                dt=half,
                u=uk,
                nl_method=nl_method,
                nl_substeps=int(nl_substeps),
                nl_dt_max=nl_dt_max,
                nl_dt_min=nl_dt_min,
                nl_adaptive=bool(nl_adaptive),
                nl_rtol=float(nl_rtol),
                nl_atol=float(nl_atol),
                t_unit=t_unit,
                clip_nonneg=bool(nl_clip_nonneg),
                newton_maxiter=int(newton_maxiter),
                newton_tol=float(newton_tol),
            )

        Agrid[k + 1, :] = A_next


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
    if zoh_policy != "uniform":
        if np.any(dist > tol):
            raise RuntimeError(
                "Output times are not aligned with internal grid beyond tolerance. "
                "Check u_change_times / dt_base / max_step."
            )

    # Handle the first point explicitly (clip above forces idx>=1)
    idx[0] = 0

    A_out = Agrid[idx, :]
    t_out = t if _is_qty(t) else ts_f
    A_out2 = _state_output_from_canonical(A_out, canonical_A_unit=canonical_A_unit, A_out_unit=A_out_unit_eff)
    return t_out, A_out2


def _worker_run_chunk_split(
    model: HybridLinNLModel,
    cache_systems: bool,
    cache_zoh: bool,
    max_cache: int,
    chunk: Sequence[SimJobSplit],
    spec: SplitSpec,
    return_params: bool,
    return_mats: bool,
    t_unit: Any,
    A_out_unit: Any,
) -> List[SimResultSplit]:
    mgr = SimulationManagerSplit(
        model,
        cache_systems=cache_systems,
        cache_zoh=cache_zoh,
        max_cache=max_cache,
        n_workers=1,
        backend="serial",
        verbose=0,
    )
    return [
        mgr._run_job(
            job,
            spec,
            return_params=return_params,
            return_mats=return_mats,
            t_unit=t_unit,
            A_out_unit=A_out_unit,
        )
        for job in chunk
    ]


class SimulationManagerSplit:
    """Orchestrate batch simulations for a ``HybridLinNLModel``."""

    def __init__(
        self,
        model: HybridLinNLModel,
        *,
        cache_systems: bool = True,
        cache_zoh: bool = True,
        max_cache: int = 128,
        n_workers: int = 1,
        backend: Literal["serial", "joblib"] = "serial",
        verbose: int = 0,
    ) -> None:
        self.model = model
        self.cache_systems = bool(cache_systems)
        self.cache_zoh = bool(cache_zoh)
        self.max_cache = int(max_cache)
        self.n_workers = int(n_workers)
        self.backend = backend
        self.verbose = int(verbose)

        if self.backend not in ("serial", "joblib"):
            raise ValueError("backend must be 'serial' or 'joblib'")

        self._sys_cache = LRUCache(self.max_cache) if self.cache_systems else None
        self._zoh_cache = LRUCache(self.max_cache) if self.cache_zoh else None
        self._parallel = None

    def close(self) -> None:
        par = getattr(self, "_parallel", None)
        if par is None:
            return
        try:
            par.__exit__(None, None, None)
        finally:
            self._parallel = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def _get_parallel(self):
        if self._parallel is None:
            from joblib import Parallel

            par = Parallel(n_jobs=self.n_workers, verbose=self.verbose)
            par.__enter__()
            self._parallel = par
        return self._parallel

    def clear_cache(self) -> None:
        if self._sys_cache is not None:
            self._sys_cache.clear()
        if self._zoh_cache is not None:
            self._zoh_cache.clear()

    def _build_system_immutable(self, overrides: Mapping[str, Any] | None) -> HybridSystem:
        m = copy.deepcopy(self.model)
        return m.build(**_normalize_overrides(overrides))

    def _get_system(self, overrides: Mapping[str, Any] | None) -> HybridSystem:
        overrides_dict = _normalize_overrides(overrides)
        if not self.cache_systems:
            return self._build_system_immutable(overrides_dict)
        key = _hash_overrides(overrides_dict)
        sys = self._sys_cache.get(key) if self._sys_cache is not None else None
        if sys is not None:
            return sys
        sys = self._build_system_immutable(overrides_dict)
        if self._sys_cache is not None:
            self._sys_cache.set(key, sys)
        return sys

    def _zoh_cache_get(self, K: np.ndarray, B: np.ndarray, dt: float):
        if self._zoh_cache is None:
            return None
        key = (id(K), id(B), float(dt))
        return self._zoh_cache.get(key)

    def _zoh_cache_set(self, K: np.ndarray, B: np.ndarray, dt: float, Ad: np.ndarray, Bd: np.ndarray) -> None:
        if self._zoh_cache is None:
            return
        key = (id(K), id(B), float(dt))
        self._zoh_cache.set(key, (Ad, Bd))

    def _run_job(
        self,
        job: SimJobSplit,
        spec: SplitSpec,
        *,
        return_params: bool,
        return_mats: bool,
        t_unit: Any,
        A_out_unit: Any,
    ) -> SimResultSplit:
        sys = self._get_system(job.overrides)

        # Optional B override (e.g., augmented input channels).
        if getattr(spec, "B_override", None) is not None:
            from dataclasses import replace as dc_replace

            B_eff = np.asarray(spec.B_override, dtype=float)
            if B_eff.ndim == 1:
                B_eff = B_eff.reshape(-1, 1)
            n = int(np.asarray(sys.mats.K).shape[0])
            if B_eff.shape[0] != n:
                raise ValueError(f"B_override has shape {B_eff.shape}, expected (n, m) with n={n}")
            meta2 = dict(sys.mats.meta or {})
            meta2["_B_override"] = True
            mats2 = dc_replace(sys.mats, B=B_eff, meta=meta2)
            sys = dc_replace(sys, mats=mats2)
        # Provide a tiny cache interface compatible with simulate_split_zoh
        zoh_cache = None
        if self._zoh_cache is not None:
            class _Cache:
                def __init__(self, outer: "SimulationManagerSplit", K: np.ndarray, B: np.ndarray):
                    self.outer = outer
                    self.K = K
                    self.B = B

                def get(self, K: np.ndarray, B: np.ndarray, dt: float):
                    return self.outer._zoh_cache_get(self.K, self.B, dt)

                def set(self, K: np.ndarray, B: np.ndarray, dt: float, Ad: np.ndarray, Bd: np.ndarray) -> None:
                    self.outer._zoh_cache_set(self.K, self.B, dt, Ad, Bd)

            zoh_cache = _Cache(self, sys.mats.K, sys.mats.B)

        effective_t_unit = _resolve_time_unit(
            spec.t,
            canonical_t_unit=(sys.mats.meta or {}).get("t_unit", None),
            t_unit=t_unit,
            quantity_name="time",
        )

        jumps = list(spec.state_jumps or [])
        if jumps:
            t_out, A_out = self._simulate_with_state_jumps(sys, spec, jumps=jumps, 
                                                           t_unit=effective_t_unit, A_out_unit=(A_out_unit if A_out_unit is not None else spec.A_out_unit), 
                                                           zoh_cache=zoh_cache)
        else:
            t_out, A_out = simulate_split_zoh(
                sys,
                t=spec.t,
                A0=spec.A0,
                u=spec.u,
                t_unit=effective_t_unit,
                A_out_unit=(A_out_unit if A_out_unit is not None else spec.A_out_unit),
                zoh_policy=spec.zoh_policy,
                dt=spec.dt,
                dt_base=spec.dt_base,
                max_step=spec.max_step,
                macro_dt_factor=spec.macro_dt_factor,
                macro_dt_max=spec.macro_dt_max,
                u_change_times=spec.u_change_times,
                warn_dt_adjust=spec.warn_dt_adjust,
                zoh_cache=zoh_cache,
                nl_method=spec.nl_method,
                nl_substeps=spec.nl_substeps,
                nl_clip_nonneg=spec.nl_clip_nonneg,
                newton_maxiter=spec.newton_maxiter,
                newton_tol=spec.newton_tol,
                nl_dt_max=spec.nl_dt_max,
                nl_dt_min=spec.nl_dt_min,
                nl_adaptive=spec.nl_adaptive,
                nl_rtol=spec.nl_rtol,
                nl_atol=spec.nl_atol,
                split_scheme=spec.split_scheme,
            )
        params = sys.params if return_params else None
        return SimResultSplit(
            job=job,
            t=t_out,
            A=A_out,
            params=params,
            mats=sys.mats if return_mats else None,
        )

    def _simulate_with_state_jumps(
        self,
        sys: Any,
        spec: SplitSpec,
        *,
        jumps: list[tuple[float, Any]],
        t_unit: Any,
        A_out_unit: Any,
        zoh_cache: Any,
    ):
        """Piecewise split-ZOH simulation with exact state jumps (post-jump convention)."""
        import numpy as np

        ts_f = _to_float_array_time(spec.t, t_unit)
        t0_f, tf_f = float(ts_f[0]), float(ts_f[-1])
        canonical_A_unit = (getattr(sys.mats, "meta", {}) or {}).get("A_unit", None)
        canonical_A_unit, A_out_unit_eff = _resolve_A_units(
            getattr(spec, "A0", None),
            canonical_A_unit=canonical_A_unit,
            A_out_unit=A_out_unit,
        )
        n_state = int(np.asarray(getattr(spec.A0, 'magnitude', spec.A0), dtype=float).reshape(-1).size)

        def _time_to_float(tt: Any) -> float:
            return float(_to_float_array_time_any(tt, t_unit).reshape(-1)[0])

        sj_raw: list[tuple[float, np.ndarray]] = []
        for tj, dv in jumps:
            tj_f = _time_to_float(tj)
            if tj_f < t0_f - 1e-12 or tj_f > tf_f + 1e-12:
                continue
            dv_arr = _state_to_float_array_in_unit(dv, canonical_A_unit, name="state jump")
            if dv_arr.size != n_state:
                raise ValueError("state jump vector length mismatch")
            sj_raw.append((tj_f, dv_arr))
        sj_raw.sort(key=lambda x: x[0])

        sj: list[tuple[float, np.ndarray]] = []
        for tj_f, dv_arr in sj_raw:
            if sj and abs(sj[-1][0] - tj_f) <= 1e-12:
                sj[-1] = (sj[-1][0], sj[-1][1] + dv_arr)
            else:
                sj.append((tj_f, dv_arr))
        # Freeze the effective uniform-ZOH step across all segmented runs so that
        # adding state jumps does not alter the pre-jump trajectory merely because
        # a local segment ends at a non-reporting time.
        uniform_dt_eff = spec.dt
        if spec.method == "zoh" and spec.zoh_policy == "uniform" and uniform_dt_eff is None:
            if ts_f.size < 2:
                raise ValueError("t must contain at least two time points for uniform ZOH simulation.")
            uniform_dt_eff = float(np.min(np.diff(ts_f)))

        if not sj:
            return simulate_split_zoh(
                sys,
                t=spec.t,
                A0=spec.A0,
                u=spec.u,
                t_unit=t_unit,
                A_out_unit=A_out_unit_eff,
                zoh_policy=spec.zoh_policy,
                dt=uniform_dt_eff,
                dt_base=spec.dt_base,
                max_step=spec.max_step,
                macro_dt_factor=spec.macro_dt_factor,
                macro_dt_max=spec.macro_dt_max,
                u_change_times=spec.u_change_times,
                warn_dt_adjust=spec.warn_dt_adjust,
                zoh_cache=zoh_cache,
                nl_method=spec.nl_method,
                nl_substeps=spec.nl_substeps,
                nl_clip_nonneg=spec.nl_clip_nonneg,
                newton_maxiter=spec.newton_maxiter,
                newton_tol=spec.newton_tol,
                nl_dt_max=spec.nl_dt_max,
                nl_dt_min=spec.nl_dt_min,
                nl_adaptive=spec.nl_adaptive,
                nl_rtol=spec.nl_rtol,
                nl_atol=spec.nl_atol,
                split_scheme=spec.split_scheme,
            )

        idx_by_time = {float(t): i for i, t in enumerate(ts_f)}
        A_store_f = np.empty((len(ts_f), n_state), dtype=float)
        A_store_f[:] = np.nan

        A0_local_f = _state_to_float_array_in_unit(spec.A0, canonical_A_unit, name="A0")
        cur_t_f = t0_f

        def _run_segment(t_start_f: float, t_end_f: float, A0_seg_f: Any):
            if abs(float(t_end_f) - float(t_start_f)) <= 1e-12:
                return np.asarray(A0_seg_f, dtype=float).reshape(-1)

            mask = (ts_f >= t_start_f - 1e-12) & (ts_f <= t_end_f + 1e-12)
            t_seg = spec.t[mask]
            ts_seg_f = ts_f[mask]

            if spec.zoh_policy != "uniform":
                if abs(float(ts_seg_f[-1]) - float(t_end_f)) > 1e-12:
                    if _is_qty(spec.t):
                        mag = np.append(np.asarray(t_seg.to(t_unit).magnitude, dtype=float), float(t_end_f))
                        t_seg = mag * t_unit
                    else:
                        t_seg = np.append(np.asarray(t_seg, dtype=float), float(t_end_f))
                t_out_s, A_out_s = simulate_split_zoh(
                    sys,
                    t=t_seg,
                    A0=A0_seg_f,
                    u=spec.u,
                    t_unit=t_unit,
                    A_out_unit=canonical_A_unit,
                    zoh_policy=spec.zoh_policy,
                    dt=uniform_dt_eff,
                    dt_base=spec.dt_base,
                    max_step=spec.max_step,
                    macro_dt_factor=spec.macro_dt_factor,
                    macro_dt_max=spec.macro_dt_max,
                    u_change_times=spec.u_change_times,
                    warn_dt_adjust=spec.warn_dt_adjust,
                    zoh_cache=zoh_cache,
                    nl_method=spec.nl_method,
                    nl_substeps=spec.nl_substeps,
                    nl_clip_nonneg=spec.nl_clip_nonneg,
                    newton_maxiter=spec.newton_maxiter,
                    newton_tol=spec.newton_tol,
                    nl_dt_max=spec.nl_dt_max,
                    nl_dt_min=spec.nl_dt_min,
                    nl_adaptive=spec.nl_adaptive,
                    nl_rtol=spec.nl_rtol,
                    nl_atol=spec.nl_atol,
                    split_scheme=spec.split_scheme,
                )
                t_out_f = _to_float_array_time(t_out_s, t_unit)
                for i, tf_ in enumerate(t_out_f):
                    j = idx_by_time.get(float(tf_))
                    if j is not None:
                        A_store_f[j, :] = _state_to_float_array_in_unit(A_out_s[i], canonical_A_unit, name="segment output")
                return _state_to_float_array_in_unit(A_out_s[-1], canonical_A_unit, name="segment output")

            # Uniform split-ZOH segmented execution must keep the same effective dt
            # across all segments. We therefore propagate directly on a fixed grid
            # instead of calling simulate_split_zoh() on t_seg, because that solver
            # clips dt to min(diff(t_seg)).
            K, B = sys.mats.K, sys.mats.B
            n = int(K.shape[0])
            m = int(B.shape[1])
            A = np.asarray(A0_seg_f, dtype=float).reshape(-1).copy()
            if A.size != n:
                raise ValueError(f"A0 must have length n={n}")

            if ts_seg_f.size:
                j0 = idx_by_time.get(float(ts_seg_f[0]))
                if j0 is not None and abs(float(ts_seg_f[0]) - float(t_start_f)) <= 1e-12:
                    A_store_f[j0, :] = A

            local_idx = np.where(mask)[0]
            i_filled = 0 if (ts_seg_f.size and abs(float(ts_seg_f[0]) - float(t_start_f)) <= 1e-12) else -1

            effective_u_unit = (
                _resolve_input_rate_unit(
                    canonical_u_unit=sys.mats.meta.get("u_unit") if sys.mats.meta else None,
                    A_unit=canonical_A_unit,
                    t_unit=t_unit,
                    quantity_name="input",
                )
                if _resolve_input_rate_unit is not None
                else (sys.mats.meta.get("u_unit") if sys.mats.meta else None)
            )
            u_fun = normalize_u(spec.u, m, u_unit=effective_u_unit, A_unit=canonical_A_unit, t_unit=t_unit)

            def _cache_get(dt_local: float):
                if zoh_cache is None:
                    return None
                return zoh_cache.get(K, B, float(dt_local))

            def _cache_set(dt_local: float, Ad: np.ndarray, Bd: np.ndarray) -> None:
                if zoh_cache is not None:
                    zoh_cache.set(K, B, float(dt_local), Ad, Bd)

            dt0 = _to_float_time(uniform_dt_eff, t_unit) if _is_qty(uniform_dt_eff) else float(uniform_dt_eff)
            cached = _cache_get(dt0)
            if cached is None:
                Ad0, Bd0 = discretize_zoh(K, B, dt0, t_unit=t_unit)
                _cache_set(dt0, Ad0, Bd0)
            else:
                Ad0, Bd0 = cached

            grid = np.arange(float(t_start_f), float(t_end_f), dt0, dtype=float)
            if grid.size == 0:
                grid = np.array([float(t_start_f)], dtype=float)
            if grid[-1] < float(t_end_f) - 1e-12:
                grid = np.append(grid, float(t_end_f))
            else:
                grid[-1] = float(t_end_f)

            t_curr = float(grid[0])
            for k in range(grid.size - 1):
                t_next = float(grid[k + 1])
                dt_k = float(t_next - t_curr)
                cached_k = _cache_get(dt_k)
                if cached_k is None:
                    Ad, Bd = discretize_zoh(K, B, dt_k, t_unit=(t_unit if abs(dt_k - dt0) <= 10 * np.finfo(float).eps * max(1.0, dt0) else None))
                    _cache_set(dt_k, Ad, Bd)
                else:
                    Ad, Bd = cached_k
                uk = np.asarray(u_fun(float(np.nextafter(t_curr, np.inf))), dtype=float).reshape(-1)

                if spec.split_scheme == "lie":
                    A_lin = (Ad @ A) + (Bd @ uk)
                    A = _nl_flow(
                        sys.g,
                        A_lin,
                        t0=t_curr,
                        dt=dt_k,
                        u=uk,
                        nl_method=spec.nl_method,
                        nl_substeps=int(spec.nl_substeps),
                        nl_dt_max=spec.nl_dt_max,
                        nl_dt_min=spec.nl_dt_min,
                        nl_adaptive=bool(spec.nl_adaptive),
                        nl_rtol=float(spec.nl_rtol),
                        nl_atol=float(spec.nl_atol),
                        t_unit=t_unit,
                        clip_nonneg=bool(spec.nl_clip_nonneg),
                        newton_maxiter=int(spec.newton_maxiter),
                        newton_tol=float(spec.newton_tol),
                    )
                else:
                    half = 0.5 * dt_k
                    A_half = _nl_flow(
                        sys.g, A, t0=t_curr, dt=half, u=uk,
                        nl_method=spec.nl_method, nl_substeps=int(spec.nl_substeps),
                        nl_dt_max=spec.nl_dt_max, nl_dt_min=spec.nl_dt_min,
                        nl_adaptive=bool(spec.nl_adaptive), nl_rtol=float(spec.nl_rtol), nl_atol=float(spec.nl_atol),
                        t_unit=t_unit, clip_nonneg=bool(spec.nl_clip_nonneg),
                        newton_maxiter=int(spec.newton_maxiter), newton_tol=float(spec.newton_tol),
                    )
                    A_lin = (Ad @ A_half) + (Bd @ uk)
                    A = _nl_flow(
                        sys.g, A_lin, t0=t_curr + half, dt=half, u=uk,
                        nl_method=spec.nl_method, nl_substeps=int(spec.nl_substeps),
                        nl_dt_max=spec.nl_dt_max, nl_dt_min=spec.nl_dt_min,
                        nl_adaptive=bool(spec.nl_adaptive), nl_rtol=float(spec.nl_rtol), nl_atol=float(spec.nl_atol),
                        t_unit=t_unit, clip_nonneg=bool(spec.nl_clip_nonneg),
                        newton_maxiter=int(spec.newton_maxiter), newton_tol=float(spec.newton_tol),
                    )

                t_curr = t_next
                if ts_seg_f.size:
                    t_reach = float(np.nextafter(t_curr, np.inf))
                    j_reach = np.searchsorted(ts_seg_f, t_reach, side="right") - 1
                    if j_reach > i_filled:
                        for jloc in range(i_filled + 1, j_reach + 1):
                            A_store_f[local_idx[jloc], :] = A
                        i_filled = j_reach

            while ts_seg_f.size and (i_filled + 1) < ts_seg_f.size:
                i_filled += 1
                A_store_f[local_idx[i_filled], :] = A

            return A

        for tj_f, dv_arr in sj:
            if tj_f > cur_t_f + 1e-12:
                A_pre_f = _run_segment(cur_t_f, tj_f, A0_local_f)
            else:
                A_pre_f = A0_local_f
            A0_local_f = np.asarray(A_pre_f, dtype=float).reshape(-1) + dv_arr

            j_out = idx_by_time.get(float(tj_f))
            if j_out is not None:
                A_store_f[j_out, :] = A0_local_f

            cur_t_f = tj_f

        if tf_f > cur_t_f + 1e-12:
            _run_segment(cur_t_f, tf_f, A0_local_f)

        if np.isnan(A_store_f).any():
            raise RuntimeError('failed to fill all output samples during segmented simulation')
        A_out = _state_output_from_canonical(
            A_store_f,
            canonical_A_unit=canonical_A_unit,
            A_out_unit=A_out_unit_eff,
        )
        return spec.t, A_out

    def run_one(
        self,
        spec: SplitSpec,
        job: Optional[SimJobSplit] = None,
        *,
        overrides: Mapping[str, Any] | None = None,
        tag: Optional[str] = None,
        return_params: bool = True,
        return_mats: bool = False,
        t_unit: Any = None,
        A_out_unit: Any = None,
    ) -> SimResultSplit:
        """Convenience wrapper for a single split run.

        Supports both calling conventions::

            run_one(spec, ...)
            run_one(spec, job, ...)

        or directly supplying ``overrides``/``tag`` without constructing a job.

        Parameters
        ----------
        t_unit
            Optional time unit override for this call only.
        A_out_unit
            Optional state output unit override for this call only. When omitted,
            the default stored in ``spec.A_out_unit`` is used.
        """
        if job is not None and (overrides is not None or tag is not None):
            raise ValueError("Provide either job or overrides/tag, not both")
        if job is None:
            job = SimJobSplit(overrides=_normalize_overrides(overrides), tag=tag)
        return self._run_job(
            job,
            spec,
            return_params=return_params,
            return_mats=return_mats,
            t_unit=t_unit,
            A_out_unit=A_out_unit,
        )

    def run(
        self,
        jobs: Sequence[SimJobSplit],
        spec: SplitSpec,
        *,
        n_chunks: Optional[int] = None,
        chunk_size: Optional[int] = None,
        return_params: bool = True,
        return_mats: bool = False,
        t_unit: Any = None,
        A_out_unit: Any = None,
    ) -> List[SimResultSplit]:
        if self.backend == "serial" or self.n_workers <= 1:
            return [
                self._run_job(
                    j,
                    spec,
                    return_params=return_params,
                    return_mats=return_mats,
                    t_unit=t_unit,
                    A_out_unit=A_out_unit,
                )
                for j in jobs
            ]

        # joblib mode
        if chunk_size is None:
            if n_chunks is None:
                n_chunks = self.n_workers
            chunk_size = int(ceil(len(jobs) / max(int(n_chunks), 1)))
        chunks = _chunk_jobs(jobs, int(chunk_size))

        from joblib import delayed

        par = self._get_parallel()
        out_chunks: List[List[SimResultSplit]] = par(
            delayed(_worker_run_chunk_split)(
                self.model,
                self.cache_systems,
                self.cache_zoh,
                self.max_cache,
                ch,
                spec,
                return_params,
                return_mats,
                t_unit,
                A_out_unit,
            )
            for ch in chunks
        )
        out: List[SimResultSplit] = []
        for ch in out_chunks:
            out.extend(ch)
        return out

"""
metrics.ltimetrics.py

Métricas Vss, Vz, CL y CLz para sistemas LTI generales
(y formas cerradas mamilares).

Convenciones clave:
- K usa la convención del documento:
      k_{i->j} = K[j,i]
  (fila = destino, columna = origen).

- Las APIs matriciales generales aceptan C numérico de forma (n,) o (1,n),
  finito, no negativo y no nulo, en coordenadas coherentes de cantidad/salida.
  C explícito exige V1/Vc=None y central_idx=None; no se escala por volumen.
  Con C=None se conserva C = e_c^T / V1 (o Vc), y central_idx=None significa 1.
  Los cocientes son volúmenes/clearances sólo si C representa concentración.

- Para un observable escalar general c_p(t) = C A(t), las fórmulas deben usar
  explícitamente C:
      Vss = 1^T(-K^-1)b / (C(-K^-1)b),
      Vz  = 1^T v_z / (C v_z),
      CLz = ell^T v_z / (C v_z),  ell^T = -1^T K,
  y no deben sustituirse por las formas centrales con V1 y central_idx.

- Las formas cerradas mamilares implementadas aquí son fórmulas de observación
  central. Para otros observables, debe usarse la formulación matricial con C.

- j (canal de entrada) es siempre 1-based.

- u define sólo la dirección de combinación de canales; su módulo se cancela en
  las métricas homogéneas y se normaliza internamente. La normalización interna
  usa ||u||_2 por robustez numérica, aunque el documento teórico de métricas
  emplee a menudo la dirección Manhattan-normalizada 1_u.

- Algunas formas mamilares ponderadas usan pesos de administración b_j no
  normalizados. En ellas se conserva explícitamente s = sum_j b_j; el resultado
  es invariante a escala en los pesos.

Notas:
- Índices de compartimentos (central_idx, adm_idxs) son 1-based.
- K, B y V1/Vc conservan su soporte de unidades; C explícito no admite Pint.
"""
from __future__ import annotations
from collections.abc import Sequence
import numpy as np
from numpy.linalg import eig, solve
from scipy.linalg import expm

from core.ownSetting.units import strip_units_array, is_quantity  # is_quantity: duck-typing


def _has_quantity_elements(x) -> bool:
    if is_quantity(x):
        return True
    arr = np.asarray(x, dtype=object)
    return arr.size > 0 and any(is_quantity(v) for v in arr.ravel())


# -----------------------------------------------------------------------------
# Helpers básicos
# -----------------------------------------------------------------------------
def _as_2d_col(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    return x.reshape(-1, 1) if x.ndim == 1 else x


def _as_2d_row(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    return x.reshape(1, -1) if x.ndim == 1 else x


def _sanitize_KBC(K, B=None, C=None):
    K = np.asarray(strip_units_array(K), dtype=float)
    if K.ndim != 2 or K.shape[0] != K.shape[1]:
        raise ValueError("K must be a square (n,n) array")
    out = [K]
    if B is not None:
        B = np.asarray(strip_units_array(B), dtype=float)
        B = _as_2d_col(B) if B.ndim == 1 else B
        if B.shape[0] != K.shape[0]:
            raise ValueError("B has incompatible shape with K")
        out.append(B)
    if C is not None:
        C = np.asarray(strip_units_array(C), dtype=float)
        C = _as_2d_row(C)
        if C.shape[1] != K.shape[0]:
            raise ValueError("C has incompatible shape with K")
        out.append(C)
    return tuple(out)


def _C_central_conc_row(n: int, V1: float, central_idx0: int) -> np.ndarray:
    """C para concentración central: y = A_c/V1."""
    V1 = float(strip_units_array(V1))
    if not np.isfinite(V1) or V1 <= 0:
        raise ValueError("V1 must be finite and > 0.")
    if not (0 <= central_idx0 < n):
        raise ValueError(f"central_idx out of range. Must be in [1, {n}].")
    C = np.zeros((1, n), dtype=float)
    C[0, central_idx0] = 1.0 / V1
    return C


def _resolve_scalar_observable(n, volume, central_idx, C, *, volume_name):
    """Resolve one scalar row; explicit C and legacy selectors are exclusive."""
    if C is None:
        if volume is None:
            raise ValueError(f"{volume_name} is required when C is None.")
        volume = float(strip_units_array(volume))
        if not np.isfinite(volume) or volume <= 0:
            raise ValueError(f"{volume_name} must be finite and > 0.")
        c0 = 0 if central_idx is None else int(central_idx) - 1
        return _C_central_conc_row(n, volume, c0)
    if volume is not None or central_idx is not None:
        raise ValueError(f"Explicit C requires {volume_name}=None and central_idx=None.")
    if _has_quantity_elements(C):
        raise ValueError("C must be numeric in coherent coordinates, without quantities.")
    raw = np.asarray(C)
    if raw.dtype.kind not in "iuf":
        raise ValueError("C must contain real numeric coefficients.")
    row = np.asarray(raw, dtype=float)
    if row.shape not in ((n,), (1, n)):
        raise ValueError(f"C must have shape ({n},) or (1, {n}).")
    if not np.all(np.isfinite(row)) or np.any(row < 0) or not np.any(row > 0):
        raise ValueError("C must be finite, nonnegative and not all zero.")
    return row.reshape(1, n)


def _check_explicit_impulse(K, d):
    """Domain checks for the new physical C path; never renormalize d."""
    if not np.all(np.isfinite(K)) or np.any(np.linalg.eigvals(K).real >= 0):
        raise ValueError("Explicit C requires a finite stable K.")
    if not np.all(np.isfinite(d)) or np.any(d < 0) or np.sum(d) <= 0:
        raise ValueError("Explicit C requires a finite nonnegative, nonzero input direction.")


def _positive_observable_projection(C, v, *, name):
    """Explicit C retains its scale; only nonpositive/nonfinite outputs fail."""
    value = float((C @ v).item())
    if not np.isfinite(value) or value <= 0:
        raise ValueError(f"{name} has zero/nonpositive or non-finite C projection.")
    return value


def _check_explicit_terminal_mode(K, decay, *, eps, imag_tol=1e-10):
    """Check the selected mode, without selecting a different observable mode."""
    if not np.all(np.isfinite(K)):
        raise ValueError("Explicit C requires a finite terminal system.")
    values = np.linalg.eigvals(K)
    tol = eps * max(1.0, float(np.linalg.norm(K, ord=np.inf)))
    dominant = np.max(values.real)
    tied = values[np.abs(values.real - dominant) <= tol]
    if (dominant >= 0 or tied.size != 1 or abs(tied[0].imag) > imag_tol
            or abs(dominant + decay) > tol):
        raise ValueError("Explicit C requires a simple real dominant terminal mode.")


def _u_direction(B: np.ndarray, u: np.ndarray | None, j1: int | None, *, eps: float) -> np.ndarray:
    """Devuelve û (m,1). j1 es 1-based. Normaliza para estabilidad numérica."""
    m = B.shape[1]
    if (u is None) == (j1 is None):
        raise ValueError("Specify exactly one of {u, j}.")
    if u is None:
        j0 = int(j1) - 1
        if j0 < 0 or j0 >= m:
            raise ValueError(f"j out of range. Must be in [1, {m}].")
        uhat = np.zeros((m, 1), dtype=float)
        uhat[j0, 0] = 1.0
        return uhat

    u_arr = np.asarray(strip_units_array(u), dtype=float)
    u_vec = _as_2d_col(u_arr)
    if u_vec.shape != (m, 1):
        raise ValueError(f"u must have shape (m,1) with m={m}.")
    nu = float(np.linalg.norm(u_vec, ord=2))
    if not np.isfinite(nu) or nu <= eps:
        raise ValueError("u has ~0 norm; undefined direction.")
    return u_vec / nu


# -----------------------------------------------------------------------------
# Convención CybSimPKMetrics: k_{i->j} = K[j,i]
# -----------------------------------------------------------------------------
def _k_rate(K: np.ndarray, i_from: int, j_to: int) -> float:
    """Rate k_{i->j} con convención del documento."""
    return float(K[j_to, i_from])


def _check_K_convention_doc(
    K: np.ndarray,
    *,
    eps: float = 1e-12,
    allow_positive_colsum: bool = False,
) -> np.ndarray:
    """Chequea: Metzler, diagonal <=0 y sumas de columna <=0. Devuelve k0_i = -sum_j K[j,i]."""
    (K,) = _sanitize_KBC(K)
    off = K.copy()
    np.fill_diagonal(off, 0.0)
    if np.min(off) < -eps:
        raise ValueError("K is not Metzler (negative off-diagonals).")
    if np.max(np.diag(K)) > eps:
        raise ValueError("K has positive diagonal entries; expected <= 0.")
    colsum = np.sum(K, axis=0)
    if (not allow_positive_colsum) and np.max(colsum) > eps:
        raise ValueError("K violates mass balance: some column sum is positive.")
    k0 = -colsum
    k0[np.abs(k0) < eps] = 0.0
    return k0


def _check_mammillary_structure_doc(K: np.ndarray, c: int, *, eps: float = 1e-12) -> None:
    """Mamilar: no hay transferencia periférico-periférico."""
    (K,) = _sanitize_KBC(K)
    n = K.shape[0]
    for i in range(n):
        for j in range(n):
            if i != j and i != c and j != c:
                if K[i, j] > eps:  # rate j->i
                    raise ValueError("Not mammillary: peripheral-peripheral transfer detected.")


# -----------------------------------------------------------------------------
# AUC/AUMC (salida escalar)
# -----------------------------------------------------------------------------
def AUC_AUMC_impulse_matrix(
    K: np.ndarray,
    B: np.ndarray,
    V1: float | None = None,
    *,
    C=None,
    central_idx: int | None = None,   # 1-based; None preserves legacy index 1
    u: np.ndarray | None = None,
    j: int | None = 1,   # 1-based canal si u es None
    eps: float = 1e-12,
) -> tuple[float, float]:
    """
    (AUC, AUMC) del impulso de canales, observado por C o e_c^T/V1.

    Se introduce en este módulo porque se basa en el calculo canónico, sobre
    la estructura matricial, en vez de usar valores muestreados de la señal.
    """
    K, B = _sanitize_KBC(K, B)
    n, _ = B.shape
    explicit_C = C is not None
    C = _resolve_scalar_observable(n, V1, central_idx, C, volume_name="V1")
    uhat = _u_direction(B, u, j, eps=eps)

    Bu = B @ uhat
    if explicit_C:
        _check_explicit_impulse(K, Bu)
    X = solve(K, Bu)              # K^{-1} B uhat
    AUC = float((C @ (-X)).item())

    Y = solve(K, X)               # K^{-2} B uhat
    AUMC = float((C @ Y).item())
    if explicit_C:
        _positive_observable_projection(C, -X, name="Impulse exposure")
        _positive_observable_projection(C, Y, name="Impulse first moment")
    return AUC, AUMC


# -----------------------------------------------------------------------------
# MRT: amount, observable and regional balances
# -----------------------------------------------------------------------------
def _residence_system(K, B, u, j, *, eps):
    """Validate a conserved amount subsystem and retain its channel impulse scale."""
    raw_k = np.asarray(K.magnitude if is_quantity(K) else K, dtype=object)
    raw_b = np.asarray(B.magnitude if is_quantity(B) else B, dtype=object)
    if (raw_b.ndim not in (1, 2) or any(
            np.iscomplexobj(v.magnitude if is_quantity(v) else v)
            for arr in (raw_k, raw_b) for v in arr.flat)):
        raise ValueError("MRT requires real K and a vector or matrix B.")
    K, B = _sanitize_KBC(K, B)
    if K.size == 0 or B.ndim != 2 or B.shape[1] == 0:
        raise ValueError("MRT requires nonempty K and a two-dimensional B.")
    if not np.isfinite(eps) or eps < 0:
        raise ValueError("eps must be finite and nonnegative.")
    if not np.all(np.isfinite(K)) or not np.all(np.isfinite(B)):
        raise ValueError("MRT requires finite K and B.")
    off = K.copy()
    np.fill_diagonal(off, 0.0)
    if np.any(off < 0) or np.any(np.diag(K) >= 0):
        raise ValueError("MRT requires a compartmental Metzler K with negative diagonal.")
    # Permit only summation roundoff, not a physical source/synthesis term.
    balance_tol = 8 * np.finfo(float).eps * np.sum(np.abs(K), axis=0)
    if np.any(np.sum(K, axis=0) > balance_tol):
        raise ValueError("MRT requires conserved amounts without synthesis.")
    if np.any(np.linalg.eigvals(K).real >= 0):
        raise ValueError("MRT requires a stable K without traps.")
    d = (B @ _u_direction(B, u, j, eps=eps)).ravel()
    s = float(np.sum(d))
    if not np.all(np.isfinite(d)) or np.any(d < 0) or not np.isfinite(s) or s <= 0:
        raise ValueError("MRT requires a finite nonnegative, nonzero input direction.")
    g = solve(-K, d)
    if not np.all(np.isfinite(g)) or np.any(g < 0):
        raise ValueError("Nonphysical or ill-conditioned integrated amount balance.")
    return K, d, g, s


def MRT_system_matrix(K, B, *, u=None, j=1, eps=1e-12):
    """Amount residence time sum(-K^-1 d)/sum(d) in K's time coordinate.

    States must share a conserved amount basis, with zero predose amount,
    no synthesis/traps and complete elimination. The supplied K defines the
    subsystem (including any explicitly retained depots). B/j/u retain the
    existing spatial-direction convention; temporal input delay is not added.
    """
    _, _, g, s = _residence_system(K, B, u, j, eps=eps)
    value = float(np.sum(g) / s)
    if not np.isfinite(value) or value <= 0:
        raise ValueError("Nonpositive or non-finite MRT_system.")
    return value


def MRT_observable_matrix(K, B, V1=None, *, C=None, central_idx=None,
                          u=None, j=1, eps=1e-12):
    """Impulse observable centroid CG^2d/CGd, i.e. MRT_y,system.

    This is not generally MRT_system. Equality follows, for example, when C
    is proportional to the total loss row -1^T K. C/volume/index selection
    follows M0C, including unscaled numeric C and positive exposure at any scale.
    Returns numeric time in K's coordinate; no temporal input mean is added.
    """
    K, _, g, _ = _residence_system(K, B, u, j, eps=eps)
    C = _resolve_scalar_observable(len(K), V1, central_idx, C, volume_name="V1")
    h0 = _positive_observable_projection(C, g, name="Impulse exposure")
    h1 = _positive_observable_projection(C, solve(-K, g), name="Impulse first moment")
    value = h1 / h0
    if not np.isfinite(value) or value <= 0:
        raise ValueError("Nonpositive or non-finite observable MRT.")
    return value


def _region_residence_balance(K, d, g, region, *, eps):
    """Integrated true boundary entries for a validated one-based region."""
    # eps is intentionally retained for the approved internal signature; entries
    # and reachability use strict positivity, preserving arbitrarily small flows.
    inside = np.asarray(region, dtype=int) - 1
    outside = np.ones(len(K), dtype=bool)
    outside[inside] = False
    entry = d[inside] + K[np.ix_(inside, np.flatnonzero(outside))] @ g[outside]
    return entry, float(np.sum(entry)), float(np.sum(g[inside]))


def MRT_partition_matrix(K, B, regions, *, u=None, j=1, eps=1e-12):
    """Regional MTT (time/visit), MRN (expected visits) and MRT contributions.

    regions is an ordered disjoint exhaustive partition of one-based indices.
    External impulse entries count; internal transfers within a region do not.
    MRN may exceed one through recirculation and is not a probability or Fabs.
    Unvisited MTT is undefined (NaN); reachability uses strictly positive edges,
    never an epsilon entry threshold. All times use K's coordinate, and entry
    amounts/amount areas retain the channel impulse scale.
    """
    K, d, g, s = _residence_system(K, B, u, j, eps=eps)
    if (not isinstance(regions, (Sequence, np.ndarray))
            or isinstance(regions, np.ndarray) and regions.ndim == 0):
        raise ValueError("regions must be an ordered sequence of index sequences.")
    partition = []
    seen = set()
    for region in regions:
        if not isinstance(region, (Sequence, np.ndarray)) or np.ndim(region) != 1 or len(region) == 0:
            raise ValueError("Each region must be a nonempty ordered index sequence.")
        indices = []
        for index in region:
            if isinstance(index, (bool, np.bool_)) or not isinstance(index, (int, np.integer)):
                raise ValueError("Region indices must be one-based integers, not booleans.")
            if not 1 <= index <= len(K) or index in seen:
                raise ValueError("Region indices overlap, repeat or are out of range.")
            seen.add(index)
            indices.append(int(index))
        partition.append(tuple(indices))
    if seen != set(range(1, len(K) + 1)):
        raise ValueError("regions must cover every state exactly once.")

    reachable = d > 0
    while True:
        expanded = reachable | np.any(K[:, reachable] > 0, axis=1)
        if np.array_equal(expanded, reachable):
            break
        reachable = expanded
    size = len(partition)
    mtt = np.full(size, np.nan)
    entry_amount = np.zeros(size)
    amount_area = np.zeros(size)
    visited = np.zeros(size, dtype=bool)
    for i, region in enumerate(partition):
        visited[i] = np.any(reachable[np.asarray(region) - 1])
        if not visited[i]:
            continue
        _, entry, area = _region_residence_balance(K, d, g, region, eps=eps)
        if not np.isfinite(entry) or not np.isfinite(area) or entry <= 0 or area <= 0:
            raise ValueError("Reachable region has nonpositive/non-finite balance; check conditioning.")
        entry_amount[i], amount_area[i], mtt[i] = entry, area, area / entry
    mrn, mrt = entry_amount / s, amount_area / s
    mrt_system = float(np.sum(g) / s)
    if (not np.all(np.isfinite(mtt[visited])) or not np.all(np.isfinite(mrn))
            or not np.all(np.isfinite(mrt)) or not np.isfinite(mrt_system)):
        raise ValueError("Non-finite regional residence metrics; check conditioning.")
    return dict(regions=tuple(partition), mtt=mtt, mrn=mrn, mrt=mrt,
                entry_amount=entry_amount, amount_area=amount_area,
                visited=visited, mrt_system=mrt_system)


def _input_mean(input_kind, *, t_inf=0.0, ka=None):
    """Temporal centroid in coherent numeric time units, separate from spatial u."""
    if _has_quantity_elements(t_inf) or (ka is not None and _has_quantity_elements(ka)):
        raise ValueError("Input timing parameters must be numeric in coherent time coordinates.")
    t_inf = float(t_inf)
    if not np.isfinite(t_inf) or t_inf < 0:
        raise ValueError("t_inf must be finite and nonnegative.")
    if input_kind == "bolus" and t_inf == 0 and ka is None:
        return 0.0
    if input_kind == "infusion" and t_inf > 0 and ka is None:
        return t_inf / 2.0
    if input_kind == "first_order" and t_inf == 0 and ka is not None:
        ka = float(ka)
        if np.isfinite(ka) and ka > 0 and np.isfinite(1.0 / ka):
            return 1.0 / ka
    raise ValueError("Unsupported input_kind or incompatible t_inf/ka parameters.")


# -----------------------------------------------------------------------------
# Accumulation: interval-average and fixed-common-phase ratios
# -----------------------------------------------------------------------------
def _numeric_accumulation_time(value, name):
    """Low-level timing has no implicit Quantity conversion (M0.G D7)."""
    if _has_quantity_elements(value):
        raise ValueError(f"{name} must be numeric in K's time coordinate, without quantities.")
    raw = np.asarray(value)
    if raw.ndim != 0 or raw.dtype.kind not in "iuf":
        raise ValueError(f"{name} must be a finite real numeric scalar.")
    value = float(raw)
    if not np.isfinite(value):
        raise ValueError(f"{name} must be finite.")
    return value


def _accumulation_timing(tau, input_kind, t_inf, ka):
    tau = _numeric_accumulation_time(tau, "tau")
    t_inf = _numeric_accumulation_time(t_inf, "t_inf")
    ka = None if ka is None else _numeric_accumulation_time(ka, "ka")
    _input_mean(input_kind, t_inf=t_inf, ka=ka)
    if tau <= 0 or (input_kind == "infusion" and t_inf > tau):
        raise ValueError("Require tau > 0 and infusion duration <= tau.")
    return tau, t_inf, ka


def _accumulation_phase(tau, phase, side, *, bolus):
    phase = _numeric_accumulation_time(phase, "phase")
    if not 0 <= phase <= tau or side not in ("left", "right"):
        raise ValueError("Require 0 <= phase <= tau and side='left' or 'right'.")
    if bolus and ((phase == 0 and side == "left") or (phase == tau and side == "right")):
        raise ValueError("Bolus endpoints require 0/right or tau/left; no phase wrapping.")
    return phase


def _propagator_integral(K, t):
    """Return exp(K*t), integral exp(K*s) ds without subtracting nearby matrices."""
    n = len(K)
    block = np.zeros((2*n, 2*n))
    block[:n, :n], block[:n, n:] = K, np.eye(n)
    result = expm(block * t)
    return result[:n, :n], result[:n, n:]


def _accumulation_realization(K, d, C, *, input_kind, ka):
    """First-order filter is input machinery, never additional PK amount."""
    if input_kind != "first_order":
        return K, d, C
    n = len(K)
    A = np.zeros((n+1, n+1))
    A[:n, :n], A[:n, n], A[n, n] = K, ka*d, -ka
    impulse = np.zeros(n+1)
    impulse[n] = 1.0
    return A, impulse, np.append(C, 0.0).reshape(1, -1)


def _infusion_step(K, d, C, state, duration, rate):
    """Exact state and area on one constant-forcing segment, including its stop."""
    n = len(K)
    block = np.zeros((n+2, n+2))
    block[:n, :n], block[:n, n], block[n+1, :n] = K, d*rate, C.ravel()
    result = expm(block*duration) @ np.r_[state, 1.0, 0.0]
    return result[:n], float(result[-1])


def _single_dose_response(K, d, C, t, *, input_kind, t_inf, ka):
    """Causal normalized single administration; caller validates coordinates."""
    if t < 0:
        return 0.0
    if input_kind == "infusion":
        state, _ = _infusion_step(K, d, C, np.zeros(len(K)), min(t, t_inf), 1/t_inf)
        if t > t_inf:
            state = expm(K*(t-t_inf)) @ state
        return float((C @ state).item())
    A, impulse, row = _accumulation_realization(K, d, C, input_kind=input_kind, ka=ka)
    return float((row @ expm(A*t) @ impulse).item())


def _periodic_response(K, d, C, tau, phase, *, input_kind, t_inf, ka, side):
    """Exact stable geometric series, retaining infinite first-order support."""
    if input_kind == "infusion":
        # Predose state solves (I-exp(K*tau))*x = first-dose state at tau.
        stop, _ = _infusion_step(K, d, C, np.zeros(len(K)), t_inf, 1/t_inf)
        end = expm(K*(tau-t_inf)) @ stop
        _, integral = _propagator_integral(K, tau)
        predose = solve(-K @ integral, end)
        state, _ = _infusion_step(K, d, C, predose, min(phase, t_inf), 1/t_inf)
        if phase > t_inf:
            state = expm(K*(phase-t_inf)) @ state
        return float((C @ state).item())
    A, impulse, row = _accumulation_realization(K, d, C, input_kind=input_kind, ka=ka)
    _, integral = _propagator_integral(A, tau)
    # -A*integral == I-exp(A*tau), with no small-period cancellation.
    postdose = solve(-A @ integral, impulse)
    return float((row @ expm(A*phase) @ postdose).item())


def _first_dose_auc(K, d, C, tau, *, input_kind, t_inf, ka):
    """Exact area on [0,tau], never a terminal or MRT approximation."""
    if input_kind == "infusion":
        stop, area_on = _infusion_step(K, d, C, np.zeros(len(K)), t_inf, 1/t_inf)
        _, area_off = _infusion_step(K, d, C, stop, tau-t_inf, 0.0)
        return area_on + area_off
    A, impulse, row = _accumulation_realization(K, d, C, input_kind=input_kind, ka=ka)
    _, integral = _propagator_integral(A, tau)
    return float((row @ integral @ impulse).item())


def _accumulation_ratio(numerator, denominator):
    if not np.isfinite(denominator) or denominator <= 0:
        raise ValueError("Accumulation requires a strictly positive finite denominator.")
    value = numerator / denominator
    if not np.isfinite(numerator) or numerator < 0 or not np.isfinite(value):
        raise ValueError("Accumulation requires finite nonnegative exposure/response.")
    return float(value)


def Rbar_matrix(K, B, V1=None, *, tau, C=None, central_idx=None,
                input_kind="bolus", t_inf=0.0, ka=None, u=None, j=1, eps=1e-12):
    """Interval-average accumulation AUC_single(0,inf)/AUC_single(0,tau).

    A normalized bolus, infusion (0<T<=tau), or first-order input repeats in
    the same B/j/u direction. K is a stable conserved-amount generator; C is
    the M0C scalar observable. Known amplitude/F cancels and is not estimated.
    Timing is numeric in K's coordinate, with no Quantity inference. Uses
    exact exponential/linear algebra, including coincident absorption rates.
    """
    tau, t_inf, ka = _accumulation_timing(tau, input_kind, t_inf, ka)
    K, d, g, _ = _residence_system(K, B, u, j, eps=eps)
    C = _resolve_scalar_observable(len(K), V1, central_idx, C, volume_name="V1")
    numerator = _positive_observable_projection(C, g, name="Complete single-dose exposure")
    denominator = _first_dose_auc(K, d, C, tau, input_kind=input_kind, t_inf=t_inf, ka=ka)
    return _accumulation_ratio(numerator, denominator)


def R_matrix(K, B, V1=None, *, tau, phase, C=None, central_idx=None,
             input_kind="bolus", t_inf=0.0, ka=None, side="right",
             u=None, j=1, eps=1e-12):
    """Fixed-common-phase y_ss/y_single; neither peak search nor ratio of maxima.

    Input shape, observable, normalization, origin and side are identical in
    both responses. Bolus endpoints require 0/right (0+) or tau/left (tau-);
    tau never wraps to zero. The other shapes have continuous PK output.
    First-order support extends beyond tau via an internal filter. Undefined
    ratios raise, with no absolute eps cutoff on positive output scale.
    Other domain/time-coordinate assumptions are those of Rbar_matrix.
    """
    tau, t_inf, ka = _accumulation_timing(tau, input_kind, t_inf, ka)
    phase = _accumulation_phase(tau, phase, side, bolus=input_kind == "bolus")
    K, d, _, _ = _residence_system(K, B, u, j, eps=eps)
    C = _resolve_scalar_observable(len(K), V1, central_idx, C, volume_name="V1")
    denominator = _single_dose_response(K, d, C, phase, input_kind=input_kind, t_inf=t_inf, ka=ka)
    numerator = _periodic_response(K, d, C, tau, phase, input_kind=input_kind,
                                   t_inf=t_inf, ka=ka, side=side)
    return _accumulation_ratio(numerator, denominator)


# -----------------------------------------------------------------------------
# Vss (general)
# -----------------------------------------------------------------------------
def Vss_general_matrix(
    K: np.ndarray,
    B: np.ndarray,
    V1: float | None = None,
    *,
    C=None,
    central_idx: int | None = None,   # 1-based (estado central)
    u: np.ndarray | None = None,
    j: int | None = 1,   # 1-based canal si u es None
    eps: float = 1e-12,
) -> float:
    r"""Vss general (calculo matricial).

    Con entrada en la dirección û:
        g = -K^{-1} B û
        Vss = (1^T g) / (C g),   C explícito o e_c^T / V1
    """
    K, B = _sanitize_KBC(K, B)
    n, _ = B.shape
    explicit_C = C is not None
    C = _resolve_scalar_observable(n, V1, central_idx, C, volume_name="V1")

    uhat = _u_direction(B, u, j, eps=eps)
    w = B @ uhat
    if explicit_C:
        _check_explicit_impulse(K, w)
    g = -solve(K, w)

    num = float((np.ones((1, n)) @ g).item())
    den = float((C @ g).item())
    if explicit_C:
        _positive_observable_projection(C, g, name="Impulse exposure")
    elif not np.isfinite(den) or abs(den) <= eps:
        raise ZeroDivisionError("Denominator ~0 or non-finite (AUC).")
    Vss = num / den
    if not np.isfinite(Vss) or Vss <= 0:
        raise ValueError(f"Non-physical Vss: {Vss}.")
    return Vss


def Vss_channel_matrix(
    K: np.ndarray,
    B: np.ndarray,
    V1: float | None = None,
    j: int = 1, # 1-based canal si u es None
    *,
    C=None,
    central_idx: int | None = None,
    eps: float = 1e-12,
) -> float:
    """Wrapper: Vss del canal j (1-based)."""
    return Vss_general_matrix(K, B, V1, C=C, central_idx=central_idx, j=j, eps=eps)


# -----------------------------------------------------------------------------
# Terminal mode helpers
# -----------------------------------------------------------------------------
def _terminal_real_right_mode(
    K: np.ndarray,
    *,
    eps: float = 1e-12,
    imag_tol: float = 1e-10,
    require_real_terminal: bool = True,
    metric_name: str = "terminal metric",
) -> tuple[float, np.ndarray]:
    r"""Return the slowest decaying real right mode of an LTI PK matrix.

    The returned pair ``(lambda_z, v_z)`` satisfies, up to numerical tolerance,

        K v_z = -lambda_z v_z,

    where ``lambda_z`` is the smallest positive decay rate among admissible
    modes. For compartmental PK matrices the dominant terminal mode is expected
    to be real. If no near-real decaying mode is available, complex modes are
    rejected by default; the previous explicit real-projection fallback is kept
    only when ``require_real_terminal=False``.

    This helper centralizes the spectral selection used by both
    :func:`Vz_no_flipflop_matrix` and :func:`CLz_general_matrix`.
    """
    (K,) = _sanitize_KBC(K)

    eigvals, eigvecs = eig(K)  # may be complex because of numerical roundoff
    decay_rates = -eigvals.real

    candidates = np.where(decay_rates > eps)[0]
    if candidates.size == 0:
        raise ValueError("No positive decay rates found (unstable system?).")

    real_candidates = candidates[np.abs(eigvals[candidates].imag) <= imag_tol]
    if real_candidates.size > 0:
        candidates_use = real_candidates
    else:
        if require_real_terminal:
            raise ValueError(
                "No (near-)real decaying eigenvalue found for terminal mode. "
                f"{metric_name} is not well-defined for a genuinely complex terminal mode."
            )
        candidates_use = candidates

    idx = candidates_use[np.argmin(decay_rates[candidates_use])]
    lambda_z = float(decay_rates[idx])

    v_z = eigvecs[:, idx]
    if abs(eigvals[idx].imag) <= imag_tol:
        v_z = v_z.real
    else:
        # Only reachable when require_real_terminal=False and no near-real modes
        # exist. This preserves the previous explicit real-projection fallback.
        v_z = np.real(v_z)

    v_z = np.asarray(v_z, dtype=float)
    if not np.all(np.isfinite(v_z)):
        raise ValueError("Terminal right eigenvector contains non-finite entries.")

    return lambda_z, v_z


# -----------------------------------------------------------------------------
# Vz (modo terminal)
# -----------------------------------------------------------------------------
def Vz_no_flipflop_matrix(
    K: np.ndarray,
    Vc: float | None = None,
    *,
    C=None,
    central_idx: int | None = None,   # 1-based
    eps: float = 1e-12,
    imag_tol: float = 1e-10,
    require_real_terminal: bool = True,
) -> float:
    """Vz (sin flip-flop) a partir del modo terminal del sistema.

    Definición (modo terminal):
        Vz = (1^T v_z) / (C v_z), con C explícito o e_c^T/Vc.
    donde v_z es el autovector derecho asociado al autovalor con menor tasa positiva
    (lambda = -Re(w) > 0). Para modelos PK compartimentales se espera w real.
    La ruta C requiere un modo dominante real simple y observable. La excitación
    de ese modo por la administración/estado inicial es un supuesto del llamante.
    """
    (K,) = _sanitize_KBC(K)
    n = K.shape[0]
    explicit_C = C is not None
    C = _resolve_scalar_observable(n, Vc, central_idx, C, volume_name="Vc")

    decay, v = _terminal_real_right_mode(
        K,
        eps=eps,
        imag_tol=imag_tol,
        require_real_terminal=require_real_terminal,
        metric_name="Vz",
    )

    if explicit_C:
        _check_explicit_terminal_mode(K, decay, eps=eps, imag_tol=imag_tol)
        # Eigenvector sign is arbitrary; orient only, never change the mode.
        if float((C @ v).item()) < 0:
            v = -v
        vc = _positive_observable_projection(C, v, name="Terminal eigenvector")
        Vz = float(np.sum(v)) / vc
        if not np.isfinite(Vz) or Vz <= 0:
            raise ValueError(f"Non-physical Vz: {Vz}.")
        return Vz

    Vc = float(strip_units_array(Vc))
    c0 = int(np.flatnonzero(C)[0])
    vc = float(v[c0])
    if not np.isfinite(vc) or abs(vc) <= eps:
        raise ValueError("Terminal eigenvector has ~0 central component.")
    # Fix sign so central component is positive (Vz invariant to scaling/sign).
    if vc < 0:
        v = -v
        vc = -vc
    Vz = Vc * float(np.sum(v)) / vc
    if not np.isfinite(Vz) or Vz <= 0:
        raise ValueError(f"Non-physical Vz: {Vz}.")
    return Vz

def _detect_parallel_depot_states(
    K_ext: np.ndarray,
    *,
    eps: float = 1e-12,
) -> list[int]:
    """Detect depot-like states in an extended matrix.

    A depot-like state is identified by having no inbound autonomous couplings,
    i.e. its row is ~0 outside the diagonal:
        dA_d/dt = -k_a A_d
    This matches the parallel first-order depot structure used in the document.
    Returned indices are 0-based.
    """
    (K_ext,) = _sanitize_KBC(K_ext)
    n = K_ext.shape[0]
    depots = []
    for i in range(n):
        row_off = np.delete(K_ext[i, :], i)
        scale = max(1.0, abs(K_ext[i, i]))
        if np.linalg.norm(row_off, ord=np.inf) <= 1e3 * eps * scale:
            depots.append(i)
    return depots


def Vz_flipflop_matrix(
    K_ext: np.ndarray,
    Vc: float | None = None,
    *,
    C=None,
    central_idx: int | None = None,  # 1-based in the EXTENDED system
    depot_idx: int | None = None,  # 1-based controlling depot; default: last state
    eps: float = 1e-12,
    rcond: float = 1e-12,
    check_structure: bool = True,
) -> float:
    r"""
    Vz en flip-flop para un sistema extendido con uno o varios depots en paralelo.

    La matriz extendida puede contener varios depots de primer orden en paralelo.
    Sea ``r`` el depot controlante de la fase terminal (seleccionado con
    ``depot_idx``). Si el subsistema PK interno es ``K`` y la columna del depot
    controlante hacia el bloque PK es ``g_r = k_{a1,r} B_r``, entonces

        w proportional (K + k_{a,r} I)^{-1} B_r
          proportional (K + k_{a,r} I)^{-1} g_r

    y, por tanto,

        Vz = Vc * (1^T w) / w_c ,

    donde ``w_c`` es la componente central de ``w``. El factor escalar
    ``k_{a1,r}`` se cancela, de modo que internamente puede usarse directamente
    la columna del depot controlante en ``K_ext`` restringida al bloque PK.

    Parámetros
    ----------
    K_ext : (n_ext, n_ext) ndarray
        Matriz extendida (bloque PK + todos los depots en paralelo), en cualquier orden.
    C : array-like, optional
        Numeric full-width K_ext row, zero on every detected depot. Requires
        Vc=None and central_idx=None; Vz=sum(w)/(C_core w), without rescaling.
        Explicit C requires a simple real dominant depot mode, nonresonant
        with the core. Legacy least-squares/pseudoinverse fallbacks are unchanged.
    Vc : float, optional
        Volumen central (convierte A_c -> c_p = A_c / Vc).
    central_idx : int, optional
        Índice 1-based del compartimento central en la numeración de ``K_ext``.
        Debe referirse a un estado PK, no a un depot.
    depot_idx : int | None, optional
        Índice 1-based del depot controlante de la fase terminal en la numeración
        de ``K_ext``. Por defecto se toma el último estado de ``K_ext``. Aunque
        la matriz extendida contenga varios depots en paralelo, esta función usa
        sólo el depot seleccionado para construir ``B_r`` y elimina del bloque PK
        a todos los estados detectados como depot.
    eps : float, optional
        Tolerancia numérica para positividad/ceros.
    rcond : float, optional
        Tolerancia para ``lstsq`` / ``pinv`` en caso de sistema mal condicionado.
    check_structure : bool, optional
        Si True, verifica que el depot controlante y los depots detectados tengan
        la estructura de fila compatible con depots en paralelo:
        ``dA_d/dt = -k_a A_d``.

    Devuelve
    --------
    Vz : float
        Cociente cantidad/observable del sistema PK (excluyendo todos los
        depots); tiene unidades de volumen cuando C representa concentración.
    """
    (Kext,) = _sanitize_KBC(K_ext)
    n_ext = Kext.shape[0]
    explicit_C = C is not None
    C = _resolve_scalar_observable(n_ext, Vc, central_idx, C, volume_name="Vc")
    if not explicit_C:
        Vc = float(strip_units_array(Vc))
    if n_ext < 2:
        raise ValueError("K_ext must have at least dimension 2 (PK + depot).")

    d0 = (n_ext - 1) if depot_idx is None else (int(depot_idx) - 1)
    if d0 < 0 or d0 >= n_ext:
        raise ValueError(f"depot_idx out of range. Must be in [1, {n_ext}].")

    c0_ext = None if explicit_C else int(np.flatnonzero(C)[0])

    depot_states = _detect_parallel_depot_states(Kext, eps=eps)
    if len(depot_states) == 0:
        raise ValueError(
            "No depot-like states detected in K_ext. Expected at least one row with "
            "no inbound autonomous couplings (parallel depot structure)."
        )
    if d0 not in depot_states:
        raise ValueError(
            "Selected depot_idx does not match a detected depot-like state. "
            "Pass the controlling depot state in the extended-system numbering."
        )
    if c0_ext in depot_states:
        raise ValueError("central_idx cannot point to a depot state.")
    if explicit_C and np.any(C[0, depot_states] != 0):
        raise ValueError("C must be zero on every detected depot state.")

    if check_structure:
        for jj in depot_states:
            row_off = np.delete(Kext[jj, :], jj)
            scale = max(1.0, abs(Kext[jj, jj]))
            if np.linalg.norm(row_off, ord=np.inf) > 1e3 * eps * scale:
                raise ValueError(
                    f"State {jj + 1} is not compatible with parallel depot structure: "
                    "its row has non-zero entries outside the diagonal."
                )

    pk_idx = [i for i in range(n_ext) if i not in depot_states]
    n_sys = len(pk_idx)
    if n_sys <= 0:
        raise ValueError("No PK states remain after removing depot states.")
    C_core = C[:, pk_idx]
    if not explicit_C:
        c0 = pk_idx.index(c0_ext)

    K = Kext[np.ix_(pk_idx, pk_idx)]
    ka = -float(Kext[d0, d0])
    if not np.isfinite(ka) or ka <= eps:
        raise ValueError(f"Invalid ka extracted from K_ext[{d0},{d0}]: ka={ka}")
    # g_r = k_{a1,r} B_r restricted to PK states; scalar k_{a1,r} cancels in Vz.
    b_r = np.asarray(Kext[np.ix_(pk_idx, [d0])], dtype=float).reshape(-1)
    if not np.all(np.isfinite(b_r)):
        raise ValueError("Non-finite entries found in the controlling depot column.")
    if np.linalg.norm(b_r, ord=1) <= eps:
        raise ValueError(
            "The selected depot has ~0 coupling into the PK block; cannot build B_r."
        )

    A = K + ka * np.eye(n_sys)
    if explicit_C:
        _check_explicit_impulse(K, b_r)
        terminal_system = np.zeros((n_sys + 1, n_sys + 1))
        terminal_system[:n_sys, :n_sys] = K
        terminal_system[:n_sys, n_sys] = b_r
        terminal_system[n_sys, n_sys] = -ka
        _check_explicit_terminal_mode(terminal_system, ka, eps=eps)
        w = -solve(A, b_r)
        den = _positive_observable_projection(C_core, w, name="Forced distribution")
        Vz = float(np.sum(w)) / den
        if not np.isfinite(Vz) or Vz <= 0:
            raise ValueError(f"Non-physical Vz: {Vz}.")
        return Vz
    try:
        w = np.linalg.solve(A, b_r)
    except np.linalg.LinAlgError:
        w = np.linalg.lstsq(A, b_r, rcond=rcond)[0]

    den = float(w[c0])
    if not np.isfinite(den) or abs(den) <= eps:
        w = np.linalg.pinv(A, rcond=rcond) @ b_r
        den = float(w[c0])
        if not np.isfinite(den) or abs(den) <= eps:
            raise ValueError("Denominator w[central] ~0: cannot compute Vz stably.")

    if den < 0:
        w = -w
        den = -den

    num = float(np.sum(w))
    if not np.isfinite(num):
        raise ValueError("Non-finite numerator sum(w).")

    Vz = Vc * (num / den)
    if not np.isfinite(Vz) or Vz <= 0:
        raise ValueError(
            f"Non-physical Vz: {Vz}. Check K_ext/sign convention/depot selection."
        )
    return Vz




# -----------------------------------------------------------------------------
# Vss mamilar (formas cerradas)
# -----------------------------------------------------------------------------
def Vss_mamillary_pure(
    K: np.ndarray,
    V1: float,
    *,
    central_idx: int = 1,   # 1-based
    eps: float = 1e-12,
    check_structure: bool = False,
    check_convention: bool = True,
) -> float:
    """ 
    Vss for mamillary systems with administration and elimination only in central.
    
    Vss = V1*(1 + sum_{i!=c} k_{c->i}/k_{i->c}).
    Note:
     1. The equation can be applied even if administration an elimination are
    applied in non central compartment, but the result will be only an estimation.
     2. Peripheral compartments must be connected to central and allow transfer mass 
     to central (on the contrary the system has drug traps in peripheral and
     Vss -> infinite)
    """
    V1 = strip_units_array(V1)
    (K,) = _sanitize_KBC(K)
    n = K.shape[0]
    c0 = int(central_idx) - 1
    k0 = _check_K_convention_doc(K, eps=eps) if check_convention else -np.sum(K, axis=0)
    if k0[c0] <= eps:
        raise ValueError("PK system requires central elimination k_{c0} > 0.")
    if check_structure:
        _check_mammillary_structure_doc(K, c0, eps=eps)
    # Computing Vss
    s = 0.0
    for i in range(n):
        if i == c0:
            continue
        k_c_i = _k_rate(K, c0, i)
        k_i_c = _k_rate(K, i, c0)
        if k_i_c <= eps:
            raise ValueError("Some peripheral acts as trap k_{i->c} = 0 and Vss is not finite.")
        s += k_c_i / k_i_c
    Vss = V1 * (1.0 + s)
    if not np.isfinite(Vss) or Vss <= 0:
        raise ValueError(f"Non-physical Vss: {Vss}.")
    return Vss


def Vss_mamillary_padm(
    K: np.ndarray,
    V1: float,
    *,
    central_idx: int = 1,   # 1-based
    adm_idxs: list[int] | None = None,   # 1-based periféricos con administración adicional
    eps: float = 1e-12,
    check_structure: bool = False,
    check_convention: bool = True,
    validate_general: bool = True,
    validate_rtol: float = 1e-10,
    validate_atol: float = 1e-12,
) -> float:
    r"""
    Exact Vss for mammillary systems with elimination only in the central compartment
    and equal administration weights in the active administration compartments.

    This is a convenience wrapper around :func:`Vss_mamillary_padm_weighted`. It assumes
    one unit administration in the central compartment plus one unit administration
    in each peripheral compartment listed in ``adm_idxs``.

    If ``J = {central} ∪ adm_idxs`` and all active administration channels have equal
    weight, then

        Vss = V1 * (1 + Σ_{i>=2} k_{1i}/k_{i1} + (k10/|J|) Σ_{j in J, j>=2} 1/k_{j1}).

    Parameters
    ----------
    K, V1, central_idx, eps, check_structure, check_convention
        Same meaning as in :func:`Vss_mamillary_padm_weighted`.
    adm_idxs : list[int] or None, optional (1-based)
        Peripheral compartments with additional administration, each one with the
        same weight as the central administration. The central compartment, if
        provided, is ignored.
    validate_general : bool, optional
        If True, validate automatically against :func:`Vss_general_matrix`.
    validate_rtol, validate_atol : float, optional
        Relative and absolute tolerances for the automatic validation.

    Returns
    -------
    float
        Exact steady-state volume of distribution Vss for the specified equal-weight
        administration pattern.
    """
    weights = {int(central_idx): 1.0}
    if adm_idxs:
        for jj in adm_idxs:
            j1 = int(jj)
            if j1 == int(central_idx):
                continue
            weights[j1] = 1.0
    return Vss_mamillary_padm_weighted(
        K,
        V1,
        central_idx=central_idx,
        admin_weights=weights,
        eps=eps,
        check_structure=check_structure,
        check_convention=check_convention,
        validate_general=validate_general,
        validate_rtol=validate_rtol,
        validate_atol=validate_atol,
    )


def Vss_mamillary_padm_weighted(
    K: np.ndarray,
    V1: float,
    *,
    central_idx: int = 1,   # 1-based
    admin_weights: dict[int, float] | None = None,  # 1-based compartment -> weight
    eps: float = 1e-12,
    check_structure: bool = False,
    check_convention: bool = True,
    validate_general: bool = True,
    validate_rtol: float = 1e-10,
    validate_atol: float = 1e-12,
) -> float:
    r"""
    Exact Vss for mammillary systems with central elimination and arbitrary
    non-negative administration weights.

    Let ``b`` be the effective administration vector, with entries ``b_j >= 0``,
    and assume the mammillary structure with elimination only from the central
    compartment. Then the exact closed form is

        Vss = V1 * (1 + Σ_{i>=2} k_{1i}/k_{i1} + (k10 / Σ_j b_j) Σ_{i>=2} b_i/k_{i1}),

    where ``b`` is specified here through ``admin_weights`` using 1-based
    compartment indices.

    By default, the result is validated automatically against the general matrix
    formula implemented in :func:`Vss_general_matrix`, by constructing the
    equivalent single-column input matrix ``B = b``.

    Parameters
    ----------
    K : np.ndarray
        Mammillary micro-rate constant matrix following the internal PK convention.
    V1 : float
        Central compartment volume.
    central_idx : int, optional (1-based)
        Index of the central compartment. Default is 1.
    admin_weights : dict[int, float] or None, optional
        Mapping ``compartment_index -> administration_weight`` using 1-based
        indices. Weights must be finite and non-negative. If None, a unit weight
        in the central compartment is assumed.
    eps : float, optional
        Numerical tolerance for zero checks.
    check_structure : bool, optional
        If True, check that the system has mammillary structure.
    check_convention : bool, optional
        If True, validate the PK sign convention.
    validate_general : bool, optional
        If True, validate automatically against :func:`Vss_general_matrix`.
    validate_rtol, validate_atol : float, optional
        Relative and absolute tolerances used in the validation against the
        general matrix expression.

    Returns
    -------
    float
        Exact steady-state volume of distribution Vss for the specified weighted
        administration pattern.

    Raises
    ------
    ValueError
        If the system is not physically admissible or the validation against the
        general matrix formula fails.
    """
    V1 = float(strip_units_array(V1))
    if not np.isfinite(V1) or V1 <= 0:
        raise ValueError("V1 must be finite and > 0.")

    (K,) = _sanitize_KBC(K)
    n = K.shape[0]
    c0 = int(central_idx) - 1
    if c0 < 0 or c0 >= n:
        raise ValueError(f"central_idx out of range. Must be in [1, {n}].")

    k0 = _check_K_convention_doc(K, eps=eps) if check_convention else -np.sum(K, axis=0)
    if check_structure:
        _check_mammillary_structure_doc(K, c0, eps=eps)

    k10 = float(k0[c0])
    if k10 <= eps:
        raise ValueError("PK system requires central elimination k_{c0} > 0.")

    if admin_weights is None:
        admin_weights = {int(central_idx): 1.0}
    elif not isinstance(admin_weights, dict):
        raise TypeError("admin_weights must be a dict[int, float] or None.")

    b = np.zeros((n, 1), dtype=float)
    for jj, ww in admin_weights.items():
        j1 = int(jj)
        j0 = j1 - 1
        if j0 < 0 or j0 >= n:
            raise ValueError(f"admin_weights contains out-of-range compartment index: {jj}")
        w = float(strip_units_array(ww))
        if not np.isfinite(w) or w < 0:
            raise ValueError(f"Administration weight for compartment {jj} must be finite and >= 0.")
        b[j0, 0] = w

    s = float(np.sum(b))
    if s <= eps:
        raise ValueError("At least one administration weight must be > 0.")

    s_dist = 0.0
    s_padm = 0.0
    for i in range(n):
        if i == c0:
            continue
        k_c_i = _k_rate(K, c0, i)
        k_i_c = _k_rate(K, i, c0)
        if k_i_c <= eps:
            raise ValueError("Some peripheral acts as trap k_{i->c} = 0 and Vss is not finite.")
        s_dist += k_c_i / k_i_c
        s_padm += float(b[i, 0]) / k_i_c

    Vss = V1 * (1.0 + s_dist + (k10 / s) * s_padm)
    if not np.isfinite(Vss) or Vss <= 0:
        raise ValueError(f"Non-physical Vss: {Vss}.")

    if validate_general:
        vss_general = Vss_general_matrix(
            K,
            b,
            V1,
            central_idx=central_idx,
            j=1,
            eps=eps,
        )
        if not np.isclose(Vss, vss_general, rtol=validate_rtol, atol=validate_atol):
            raise ValueError(
                "Closed-form mammillary weighted Vss does not match the general matrix formula: "
                f"closed_form={Vss:.16g}, general={vss_general:.16g}, "
                f"rtol={validate_rtol}, atol={validate_atol}."
            )
    return Vss

def Vss_mamillary_pelim(
    K: np.ndarray,
    V1: float,
    *,
    central_idx: int = 1,   # 1-based
    eps: float = 1e-12,
    check_structure: bool = False,
    check_convention: bool = True,
) -> float:
    """
    Vss for mamillary systems with administration only in central but with peripheral 
    (and central) elimination.

    Note:
     1. The equation can be applied even if administration is applied in non central 
     compartment, but then the result will be only an estimation.
     2. Peripheral compartments must be connected to central and allow transfer mass 
     to central (on the contrary the system has drug traps in peripheral and
     Vss -> infinite)
    """
    V1 = strip_units_array(V1)
    (K,) = _sanitize_KBC(K)
    n = K.shape[0]
    c0 = int(central_idx) - 1
    k0 = _check_K_convention_doc(K, eps=eps) if check_convention else -np.sum(K, axis=0)
    if np.sum(k0) <= eps:
        raise ValueError("PK system requires a positive net elimination rate.")
    if check_structure:
        _check_mammillary_structure_doc(K, c0, eps=eps)
    s = 0.0
    for i in range(n):
        if i == c0:
            continue
        k_c_i = _k_rate(K, c0, i)
        k_i_c = _k_rate(K, i, c0)
        k_i_0 = float(k0[i])
        den = k_i_c + k_i_0
        if den <= eps:
            raise ValueError("Some peripheral acts as trap k_{i->c}+k_{i0} = 0 and Vss is not finite.")
        s += k_c_i / den
    Vss = V1 * (1.0 + s)
    if not np.isfinite(Vss) or Vss <= 0:
        raise ValueError(f"Non-physical Vss: {Vss}.")
    return Vss


# -----------------------------------------------------------------------------
# CL y CLz (salida central)
# -----------------------------------------------------------------------------
def CL_general_matrix(
    K: np.ndarray,
    B: np.ndarray,
    V1: float | None = None,
    *,
    C=None,
    central_idx: int | None = None,   # 1-based
    u: np.ndarray | None = None,
    j: int | None = 1,   # 1-based canal si u es None
    eps: float = 1e-12,
) -> float:
    """
    Systemic clearance referred to C or the legacy central concentration.

    For the impulse response associated with the input direction û,
    the effective dose is D_eff = 1^T B û and

        CL = D_eff / AUC .
    """
    K, B = _sanitize_KBC(K, B)
    
    uhat = _u_direction(B, u, j, eps=eps)
    Bu = B @ uhat

    AUC, _ = AUC_AUMC_impulse_matrix(
        K, B, V1, C=C, central_idx=central_idx, u=uhat, j=None, eps=eps
    )
    if C is None and (not np.isfinite(AUC) or abs(AUC) <= eps):
        raise ValueError(f"AUC non-finite or ~0 (AUC={AUC}).")

    dose_eff = float(np.sum(Bu))
    if not np.isfinite(dose_eff) or dose_eff <= 0:
        raise ValueError(f"Non-physical effective dose (dose_eff={dose_eff}).")

    CL = dose_eff / AUC
    if not np.isfinite(CL) or CL <= 0:
        raise ValueError(f"Non-physical CL: {CL}.")
    return float(CL)


def _infer_quantity_unit(x):
    """Return the unit attached to a Quantity-like scalar/array, if any."""
    if is_quantity(x):
        return x.units
    arr = np.asarray(x, dtype=object)
    for value in arr.flat:
        if is_quantity(value):
            return value.units
    return None


def _rate_scalar_in_K_units(value, K_like, *, rate_unit=None, name: str = "rate") -> float:
    """Convert a scalar rate to the numeric unit system used by ``K_like``.

    If ``value`` is unitless, it is interpreted as already expressed in the
    same time unit as ``K_like``. If ``value`` is a Pint quantity, conversion is
    attempted to ``rate_unit`` when provided, otherwise to the unit inferred
    from ``K_like``. A quantity-valued rate with a unitless ``K`` is rejected
    unless ``rate_unit`` is provided, because silently using its bare magnitude
    would make the result depend on the arbitrary unit carried by ``value``.
    """
    if is_quantity(value):
        target_unit = rate_unit if rate_unit is not None else _infer_quantity_unit(K_like)
        if target_unit is None:
            raise ValueError(
                f"{name} has units, but K is unitless and rate_unit was not provided. "
                "Pass a unitless rate expressed in K time units, or pass rate_unit."
            )
        return float(value.to(target_unit).magnitude)
    return float(strip_units_array(value))


def _central_positive_distribution_ratio(
    v: np.ndarray,
    central_idx0: int,
    *,
    eps: float,
    name: str,
) -> np.ndarray:
    """Return ``v / v_c`` after orienting the vector to a positive central component."""
    v = np.asarray(v, dtype=float).reshape(-1)
    vc = float(v[central_idx0])
    if not np.isfinite(vc) or abs(vc) <= eps:
        raise ValueError(f"{name} has ~0 central component.")
    if vc < 0:
        v = -v
        vc = -vc
    return v / vc


def CLz_general_matrix(
    K: np.ndarray,
    V1: float | None = None,
    *,
    C=None,
    central_idx: int | None = None,   # 1-based
    ka=None,
    B: np.ndarray | None = None,
    u: np.ndarray | None = None,
    j: int | None = 1,      # 1-based canal si u es None
    eps: float = 1e-12,
    imag_tol: float = 1e-10,
    check_convention: bool = True,
    require_real_terminal: bool = True,
    rate_unit=None,
) -> float:
    r"""Terminal elimination clearance referred to C or central concentration.

    Explicit numeric C replaces e_c^T/V1 without a second volume scaling.
    It requires a simple real dominant mode with nonzero observable projection;
    intrinsic mode excitation remains a caller assumption. Forced C uses
    (sum(b) + ka*sum(w_a))/(C w_a), never ka*Vz.

    Two modes are supported.

    1) Intrinsic terminal mode, ``ka is None`` (backward compatible).

       The terminal distribution is the right eigenmode of ``K``:

           K v_z = -lambda_z v_z,

       and the terminal clearance is computed from the elimination/loss vector
       inferred from the column sums of ``K``:

           k0_i = -sum_j K[j, i],

           CL_z = V1 * (k0^T v_z) / (e_c^T v_z).

       This is the classical terminal clearance of the analysed core system.
       It assumes that the column sums of ``K`` represent net loss from the
       analysed system.

    2) Absorption-controlled / flip-flop forced mode, ``ka is not None``.

       In this case ``ka`` is the controlling depot/routing decay rate and
       ``B`` plus ``u`` or ``j`` define how the depot/routing process feeds the
       analysed core. The forced terminal distribution is

           w_a = -(K + ka I)^(-1) B uhat,

       where ``uhat`` is the selected input-channel direction.

       The returned clearance is the elimination/loss clearance of the analysed
       core during that forced terminal phase, excluding the depot amount itself.
       It is obtained from the dynamic balance

           A_z(t) = w_a exp(-ka t),
           u_z(t) = b exp(-ka t),   b = B uhat,
           dA_z/dt = K A_z + b exp(-ka t) = -ka A_z.

       Therefore, for the analysed core,

           r_elim,z(t) = 1^T b exp(-ka t) + ka 1^T w_a exp(-ka t),

       and, with central concentration ``c_p = A_c / V1``,

           CL_z(ka,u) = V1 * (1^T b + ka 1^T w_a) / (e_c^T w_a).

       This forced-mode clearance is generally distinct from:

       - system clearance ``CL(u)``;
       - intrinsic terminal-mode clearance of ``K``;
       - any extended-system terminal clearance that includes depot amounts or
         depot loss terms.

    Notes
    -----
    A scalar ``ka`` alone fixes only the forced terminal decay rate. It does not
    define the forced terminal geometry. Therefore ``B`` and an input direction
    (``u`` or ``j``) are required when ``ka`` is provided.

    The function uses only ``K`` and the specified input direction. It does not
    accept an external elimination vector, in order to remain consistent with
    :func:`CL_general_matrix` and :func:`clearances_general_matrix`.
    """
    K_raw = K
    (K,) = _sanitize_KBC(K)
    n = K.shape[0]
    explicit_C = C is not None
    C = _resolve_scalar_observable(n, V1, central_idx, C, volume_name="V1")
    if not explicit_C:
        V1 = float(strip_units_array(V1))
        c0 = int(np.flatnonzero(C)[0])

    if ka is None:
        if check_convention:
            k0 = _check_K_convention_doc(K, eps=eps)
        else:
            k0 = -np.sum(K, axis=0)
            k0[np.abs(k0) < eps] = 0.0

        decay, v = _terminal_real_right_mode(
            K,
            eps=eps,
            imag_tol=imag_tol,
            require_real_terminal=require_real_terminal,
            metric_name="CLz",
        )

        if explicit_C:
            _check_explicit_terminal_mode(K, decay, eps=eps, imag_tol=imag_tol)
            if float((C @ v).item()) < 0:
                v = -v
            den = _positive_observable_projection(C, v, name="Terminal eigenvector")
            CLz = float(np.dot(k0, v)) / den
        else:
            terminal_distribution_ratio = _central_positive_distribution_ratio(
                v, c0, eps=eps, name="Terminal eigenvector"
            )
            elimination_weighted_ratio = float(np.dot(k0, terminal_distribution_ratio))
            CLz = V1 * elimination_weighted_ratio

        if not np.isfinite(CLz) or CLz <= 0:
            raise ValueError(f"Non-physical CLz: {CLz}.")
        return float(CLz)

    # Forced flip-flop / route-controlled terminal mode.
    if B is None:
        raise ValueError(
            "B must be provided when ka is not None. "
            "ka gives the controlling depot/routing rate, while B and u/j "
            "define how that route feeds the analysed core."
        )

    K_check, B_s = _sanitize_KBC(K, B)
    if K_check.shape != K.shape or not np.allclose(K_check, K, rtol=0.0, atol=0.0):
        raise ValueError("Internal K sanitation mismatch while processing B.")

    ka_value = _rate_scalar_in_K_units(ka, K_raw, rate_unit=rate_unit, name="ka")
    if not np.isfinite(ka_value) or ka_value <= eps:
        raise ValueError(f"ka must be finite and > 0; got {ka_value!r}.")

    uhat = _u_direction(B_s, u, j, eps=eps)
    b_eff = (B_s @ uhat).reshape(-1)

    if not np.all(np.isfinite(b_eff)) or np.linalg.norm(b_eff, ord=1) <= eps:
        raise ValueError("The selected input direction B @ uhat must be finite and non-zero.")
    if explicit_C:
        _check_explicit_impulse(K, b_eff)
        terminal_system = np.zeros((n + 1, n + 1))
        terminal_system[:n, :n] = K
        terminal_system[:n, n] = b_eff
        terminal_system[n, n] = -ka_value
        _check_explicit_terminal_mode(terminal_system, ka_value, eps=eps, imag_tol=imag_tol)

    A = K + ka_value * np.eye(n)
    try:
        forced = -solve(A, b_eff)
    except np.linalg.LinAlgError as exc:
        raise np.linalg.LinAlgError(
            "K + ka*I is singular or ill-conditioned for the forced terminal "
            "distribution. Check that ka is a distinct controlling depot/routing rate."
        ) from exc

    if not np.all(np.isfinite(forced)):
        raise ValueError("Forced terminal distribution contains non-finite values.")
    if explicit_C:
        den = _positive_observable_projection(C, forced, name="Forced distribution")
        CLz = float(np.sum(b_eff) + ka_value * np.sum(forced)) / den
        if not np.isfinite(CLz) or CLz <= 0:
            raise ValueError(f"Non-physical CLz: {CLz}.")
        return CLz

    wc = float(forced[c0])
    if not np.isfinite(wc) or abs(wc) <= eps:
        raise ValueError("Forced terminal distribution has ~0 central component.")

    if wc < 0:
        forced = -forced
        wc = -wc

    # Dynamic forced-mode balance:
    #   CLz = V1 * (1^T b_eff + ka * 1^T forced) / forced_c.
    # This avoids interpreting positive column sums in route/core matrices as
    # negative elimination, while remaining entirely defined by K, B, and ka.
    input_flow_ratio = float(np.sum(b_eff) / wc)
    mass_decay_ratio = float(ka_value * np.sum(forced) / wc)
    elimination_weighted_ratio = input_flow_ratio + mass_decay_ratio

    CLz = V1 * elimination_weighted_ratio
    if not np.isfinite(CLz) or CLz <= 0:
        raise ValueError(f"Non-physical CLz: {CLz}.")
    return float(CLz)


def clearances_general_matrix(
    K: np.ndarray,
    B: np.ndarray,
    V1: float | None = None,
    *,
    C=None,
    central_idx: int | None = None,
    u: np.ndarray | None = None,
    j: int | None = 1,   # 1-based canal si u es None
    ka=None,
    eps: float = 1e-12,
    imag_tol: float = 1e-10,
    check_convention: bool = True,
    require_real_terminal: bool = True,
    rate_unit=None,
) -> tuple[float, float]:
    """Return ``(CL, CLz)`` for C or the legacy central concentration output.

    ``CL`` is always computed from AUC for the selected input direction in
    ``B``. ``CLz`` is computed either from the intrinsic terminal mode
    (``ka is None``) or from the absorption-controlled forced terminal
    distribution (``ka is not None``). In the latter case, the same ``u``/``j``
    input direction is used to construct ``B @ uhat`` for the forced terminal
    distribution.
    """
    K_s, B_s = _sanitize_KBC(K, B)
    uhat = _u_direction(B_s, u, j, eps=eps)

    CL = CL_general_matrix(K_s, B_s, V1, C=C, central_idx=central_idx, u=uhat, j=None, eps=eps)
    CLz = CLz_general_matrix(
        K_s,
        V1,
        C=C,
        central_idx=central_idx,
        ka=ka,
        B=B_s,
        u=uhat,
        j=None,
        eps=eps,
        imag_tol=imag_tol,
        check_convention=check_convention,
        require_real_terminal=require_real_terminal,
        rate_unit=rate_unit,
    )
    return CL, CLz


# -----------------------------------------------------------------------------
# Flip-flop detector (con soporte opcional de unidades)
# -----------------------------------------------------------------------------
def _convert_quantity_array(X, target_unit):
    if not _has_quantity_elements(X):
        return X
    # Fast path: X is already a pint Quantity (e.g. created by array * unit).
    # np.asarray(..., dtype=object) would silently strip its units, so we
    # must convert before downcasting.
    if is_quantity(X):
        return X.to(target_unit)
    X = np.asarray(X, dtype=object)
    out = np.empty_like(X, dtype=object)
    it = np.nditer(X, flags=["multi_index", "refs_ok"], op_flags=["readonly"])
    for a in it:
        out[it.multi_index] = a.item().to(target_unit)
    return out


def detect_flipflop_matrix(
    K_core_or_ext,
    ka=None,
    *,
    depot_idx: int | None = None,
    active_depot_idxs: Sequence[int] | None = None,
    eps: float = 1e-12,
    rate_unit=None,
    check_structure: bool = True,
):
    r"""Detect flip-flop by comparing the controlling absorption rate with the slowest PK mode.

    Usage modes
    -----------
    1) Classical mode (backward compatible)::

           detect_flipflop_matrix(K_core, ka, ...)

       where ``K_core`` is the internal PK block and ``ka`` is the absorption
       rate already identified by the caller.

    2) Extended mode with one or more parallel first-order depots::

           detect_flipflop_matrix(
               K_ext,
               ka=None,
               depot_idx=None,
               active_depot_idxs=None,
               ...,
           )

       where ``K_ext`` contains the PK block plus one or more depot states. In
       this mode:

       - depot-like states are detected automatically from their row structure
         ``dA_d/dt = -k_a A_d``;
       - the full set of detected depots is removed to recover the internal PK block;
       - the **controlling depot** is selected automatically when
         ``depot_idx is None``;
       - the caller may restrict the selection to a subset of depots that are
         truly active in the current regimen via ``active_depot_idxs``;
       - the caller may force a specific depot explicitly with ``depot_idx``
         (1-based index in the numbering of ``K_ext``).

    Controlling depot in extended mode
    ----------------------------------
    Two notions must be distinguished:

    - **Structurally active depot**:
      a detected depot whose coupling column into the PK block is not negligible.
      If ``g_r`` denotes the column of depot ``r`` restricted to the PK block,
      then the depot is structurally active when ``||g_r||_1 > eps``.

    - **Regimen-active depot**:
      a depot that is truly active in the current dosing regimen. This may
      depend on the preset, fractions, initial conditions, or input functions,
      and therefore may not be inferable from ``K_ext`` alone.

    Selection priority is:

    1. If ``depot_idx`` is provided, that depot is used.
    2. Else, if ``active_depot_idxs`` is provided, the controlling depot is
       chosen within that subset.
    3. Else, the controlling depot is chosen among all structurally active depots.

    In the automatic cases (2)-(3), the controlling depot is defined as the
    eligible depot with the smallest positive absorption rate ``k_{a,r}``.

    Flip-flop criterion
    -------------------
    Flip-flop is declared when

        k_{a,r} < min lambda_pos(K_core),

    where ``r`` is the depot effectively used in the comparison and
    ``lambda_pos(K_core)`` are the positive decay rates of the internal PK block.

    Parameters
    ----------
    K_core_or_ext : ndarray
        Internal PK block in classical mode, or extended matrix with depot states
        in extended mode.
    ka : float | Quantity | None
        Depot absorption rate in classical mode. If ``None``, extended mode is used.
    depot_idx : int | None, optional
        1-based index of the depot to use in extended mode. If provided, it takes
        precedence over automatic selection.
    active_depot_idxs : sequence[int] | None, optional
        1-based subset of depot indices considered active in the current regimen.
        This is useful when true depot activity depends on the regimen and cannot
        be inferred from ``K_ext`` alone. Ignored if ``depot_idx`` is provided.
    eps : float, optional
        Numerical tolerance for positivity, zeros, and depot->PK activity.
    rate_unit : optional
        Target rate unit used when inputs carry units.
    check_structure : bool, optional
        In extended mode, if ``True`` verifies that detected depot-like states
        are compatible with parallel first-order depot structure.

    Returns
    -------
    is_flipflop : bool
        ``True`` if the controlling depot is slower than the slowest PK mode.
    ka_num : float
        Numerical absorption rate of the depot effectively compared.
    lambda_min_num : float
        Smallest positive decay rate of the internal PK block.
    depot_idx_out : int | None
        1-based index of the depot effectively used. In classical mode this is
        ``None``. In extended mode this is the automatically selected or forced depot.

    Notes
    -----
    - In extended mode this function does not default to "the last state".
    - When several depot branches exist but only some are active in the current
      regimen, passing ``active_depot_idxs`` is the preferred usage.
    - The returned ``depot_idx_out`` should be passed to
      :func:`Vz_flipflop_matrix` when computing ``V_z`` under flip-flop.
    
    - This function does not inspect ``B``, ``u(t)``, ``A0``, or
      ``state_jumps``. In extended mode, regimen dependence is represented
      explicitly by ``active_depot_idxs`` or ``depot_idx``. Therefore, for
      route-specific analyses the caller must pass the depot states that are
      actually loaded by the regimen, whether loading occurs through continuous
      inputs, initial conditions, or state jumps.
    - If ``active_depot_idxs`` is omitted, the function performs a structural
      comparison over all structurally active depots in ``K_ext``. This is useful
      as a conservative structural diagnostic, but it is not equivalent to
      detecting flip-flop for a specific administration regimen.
    - The criterion compares the selected depot absorption rate with the slowest
      positive decay rate of the internal PK block. It does not evaluate modal
      residues for a particular observable/output; it assumes the selected depot
      is relevant for the concentration profile under analysis.
    """
    K_has_units = _has_quantity_elements(K_core_or_ext)
    ka_has_units = is_quantity(ka)

    # ------------------------------------------------------------------
    # Classical mode: K_core + explicit ka
    # ------------------------------------------------------------------
    if ka is not None:
        if rate_unit is None:
            if (not K_has_units) and (not ka_has_units):
                K_u, ka_u = K_core_or_ext, ka
            elif K_has_units and ka_has_units:
                target = ka.units
                K_u, ka_u = _convert_quantity_array(K_core_or_ext, target), ka
            else:
                raise TypeError(
                    "Mixed Quantity/non-Quantity inputs. Provide rate_unit or pass both with units."
                )
        else:
            K_u = _convert_quantity_array(K_core_or_ext, rate_unit)
            ka_u = ka.to(rate_unit) if ka_has_units else ka

        K_num = np.asarray(strip_units_array(K_u), dtype=float)
        if K_num.ndim != 2 or K_num.shape[0] != K_num.shape[1]:
            raise ValueError("K_core must be a square (n,n) array.")

        ka_num = float(strip_units_array(ka_u))
        if not np.isfinite(ka_num) or ka_num <= eps:
            raise ValueError(f"Invalid ka: {ka_num}")

        depot_idx_out = None

    # ------------------------------------------------------------------
    # Extended mode: K_ext with one or more parallel depots
    # ------------------------------------------------------------------
    else:
        if rate_unit is None:
            K_u = K_core_or_ext
        else:
            K_u = _convert_quantity_array(K_core_or_ext, rate_unit)

        K_ext = np.asarray(strip_units_array(K_u), dtype=float)
        if K_ext.ndim != 2 or K_ext.shape[0] != K_ext.shape[1]:
            raise ValueError("K_ext must be a square (n,n) array.")

        n_ext = K_ext.shape[0]
        if n_ext < 2:
            raise ValueError("K_ext must have at least dimension 2 (PK + depot).")

        depot_states = _detect_parallel_depot_states(K_ext, eps=eps)
        if len(depot_states) == 0:
            raise ValueError(
                "No depot-like states detected in K_ext. Expected at least one row with "
                "no inbound autonomous couplings (parallel depot structure)."
            )

        if check_structure:
            for jj in depot_states:
                row_off = np.delete(K_ext[jj, :], jj)
                scale = max(1.0, abs(K_ext[jj, jj]))
                if np.linalg.norm(row_off, ord=np.inf) > 1e3 * eps * scale:
                    raise ValueError(
                        f"State {jj + 1} is not compatible with parallel depot structure: "
                        "its row has non-zero entries outside the diagonal."
                    )

        pk_idx = [i for i in range(n_ext) if i not in depot_states]
        if len(pk_idx) == 0:
            raise ValueError("No PK states remain after removing depot states.")

        K_num = K_ext[np.ix_(pk_idx, pk_idx)]

        structural_active_depots: list[tuple[int, float]] = []
        for d0i in depot_states:
            ka_i = -float(K_ext[d0i, d0i])
            if not np.isfinite(ka_i) or ka_i <= eps:
                continue

            g_i = np.asarray(K_ext[np.ix_(pk_idx, [d0i])], dtype=float).reshape(-1)
            if not np.all(np.isfinite(g_i)):
                raise ValueError(
                    f"Non-finite entries found in the PK coupling column of depot state {d0i + 1}."
                )

            if np.linalg.norm(g_i, ord=1) > eps:
                structural_active_depots.append((d0i, ka_i))

        structural_active_set = {d0 for d0, _ in structural_active_depots}
        depot_state_set = set(depot_states)

        if active_depot_idxs is None:
            eligible_depots = list(structural_active_depots)
        else:
            try:
                requested = [int(ix) - 1 for ix in active_depot_idxs]
            except Exception as exc:
                raise TypeError(
                    "active_depot_idxs must be a sequence of 1-based integer indices."
                ) from exc

            if len(requested) == 0:
                raise ValueError("active_depot_idxs must not be empty when provided.")
            if len(set(requested)) != len(requested):
                raise ValueError("active_depot_idxs contains duplicated indices.")

            for d0 in requested:
                if d0 < 0 or d0 >= n_ext:
                    raise ValueError(
                        f"active_depot_idxs contains an out-of-range index: {d0 + 1}. "
                        f"Valid range is [1, {n_ext}]."
                    )
                if d0 not in depot_state_set:
                    raise ValueError(
                        f"State {d0 + 1} in active_depot_idxs is not a detected depot-like state."
                    )
                if d0 not in structural_active_set:
                    raise ValueError(
                        f"State {d0 + 1} in active_depot_idxs corresponds to an inactive depot: "
                        "its coupling into the PK block is ~0."
                    )

            ka_by_depot = {d0: ka_i for d0, ka_i in structural_active_depots}
            eligible_depots = [(d0, ka_by_depot[d0]) for d0 in requested]

        if depot_idx is None:
            if len(eligible_depots) == 0:
                if active_depot_idxs is None:
                    raise ValueError(
                        "No structurally active depot states detected in K_ext. "
                        "A depot is considered structurally active only if its coupling "
                        "into the PK block is non-negligible."
                    )
                raise ValueError(
                    "No eligible depot states remain after applying active_depot_idxs."
                )

            d0, ka_num = min(eligible_depots, key=lambda item: (item[1], item[0]))

        else:
            d0 = int(depot_idx) - 1
            if d0 < 0 or d0 >= n_ext:
                raise ValueError(f"depot_idx out of range. Must be in [1, {n_ext}].")
            if d0 not in depot_state_set:
                raise ValueError(
                    "Selected depot_idx does not match a detected depot-like state. "
                    "Pass the controlling depot state in the extended-system numbering."
                )
            if d0 not in structural_active_set:
                raise ValueError(
                    "Selected depot_idx corresponds to an inactive depot: its coupling into the PK block is ~0."
                )
            if active_depot_idxs is not None:
                requested_set = {int(ix) - 1 for ix in active_depot_idxs}
                if d0 not in requested_set:
                    raise ValueError("Selected depot_idx is not included in active_depot_idxs.")

            ka_num = -float(K_ext[d0, d0])
            if not np.isfinite(ka_num) or ka_num <= eps:
                raise ValueError(f"Invalid ka extracted from K_ext[{d0},{d0}]: ka={ka_num}")

        depot_idx_out = d0 + 1

    w, _ = eig(K_num)
    lam = -w.real
    lam_pos = lam[lam > eps]
    if lam_pos.size == 0:
        raise ValueError("Core PK block has no positive decay rates (unstable system?).")

    lambda_min_num = float(np.min(lam_pos))
    return (ka_num < lambda_min_num), ka_num, lambda_min_num, depot_idx_out

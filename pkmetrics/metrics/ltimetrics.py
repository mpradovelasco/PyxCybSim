"""
metrics.ltimetrics.py
Métricas Vss, Vz, CL y CLz para sistemas LTI generales (y formas cerradas mamilares).

Convenciones clave:
- K usa la convención del documento: k_{i->j} = K[j,i]  (fila=destino, columna=origen).
- La salida asociada a C es SIEMPRE la concentración central: c_p(t) = A_c(t)/V1, por tanto C no se pasa como argumento: se construye internamente con V1 y central_idx.
- j (canal de entrada) es SIEMPRE 1-based en todas las funciones.
- u define sólo dirección de combinación de canales (su módulo se cancela); se normaliza internamente.

Notas:
- Índices de compartimentos (central_idx, adm_idxs) son 1-based.
- K,B y V1 pueden venir con unidades (pint); se “strip” para cálculo numérico.
"""
from __future__ import annotations
import numpy as np
from numpy.linalg import eig, solve

from pkmetrics.ownSetting.units import strip_units_array, is_quantity  # is_quantity: duck-typing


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
# AUC/AUMC (salida central)
# -----------------------------------------------------------------------------
def AUC_AUMC_impulse_matrix(
    K: np.ndarray,
    B: np.ndarray,
    V1: float,
    *,
    central_idx: int = 1,   # 1-based
    u: np.ndarray | None = None,
    j: int | None = 1,   # 1-based canal si u es None
    eps: float = 1e-12,
) -> tuple[float, float]:
    """
    (AUC, AUMC) de respuesta a impulso de 0 a infinito sobre concentración central.

    Se introduce en este módulo porque se basa en el calculo canónico, sobre
    la estructura matricial, en vez de usar valores muestreados de la señal.
    """
    K, B = _sanitize_KBC(K, B)
    n, _ = B.shape
    c0 = int(central_idx) - 1
    C = _C_central_conc_row(n, V1, c0)
    uhat = _u_direction(B, u, j, eps=eps)

    Bu = B @ uhat
    X = solve(K, Bu)              # K^{-1} B uhat
    AUC = float((C @ (-X)).item())

    Y = solve(K, X)               # K^{-2} B uhat
    AUMC = float((C @ Y).item())
    return AUC, AUMC


# -----------------------------------------------------------------------------
# Vss (general)
# -----------------------------------------------------------------------------
def Vss_general_matrix(
    K: np.ndarray,
    B: np.ndarray,
    V1: float,
    *,
    central_idx: int = 1,   # 1-based (estado central)
    u: np.ndarray | None = None,
    j: int | None = 1,   # 1-based canal si u es None
    eps: float = 1e-12,
) -> float:
    r"""Vss general (calculo matricial).

    Con entrada en la dirección û:
        g = -K^{-1} B û
        Vss = (1^T g) / (C g),   C = e_c^T / V1
    """
    K, B = _sanitize_KBC(K, B)
    n, _ = B.shape
    c0 = int(central_idx) - 1
    C = _C_central_conc_row(n, V1, c0)

    uhat = _u_direction(B, u, j, eps=eps)
    w = B @ uhat
    g = -solve(K, w)

    num = float((np.ones((1, n)) @ g).item())
    den = float((C @ g).item())
    if not np.isfinite(den) or abs(den) <= eps:
        raise ZeroDivisionError("Denominator ~0 or non-finite (AUC).")
    Vss = num / den
    if not np.isfinite(Vss) or Vss <= 0:
        raise ValueError(f"Non-physical Vss: {Vss}.")
    return Vss


def Vss_channel_matrix(
    K: np.ndarray,
    B: np.ndarray,
    V1: float,
    j: int = 1, # 1-based canal si u es None
    *,
    central_idx: int = 1,
    eps: float = 1e-12,
) -> float:
    """Wrapper: Vss del canal j (1-based)."""
    return Vss_general_matrix(K, B, V1, central_idx=central_idx, j=j, eps=eps)


# -----------------------------------------------------------------------------
# Vz (modo terminal)
# -----------------------------------------------------------------------------
def Vz_no_flipflop_matrix(
    K: np.ndarray,
    Vc: float,
    *,
    central_idx: int = 1,   # 1-based
    eps: float = 1e-12,
    imag_tol: float = 1e-10,
    require_real_terminal: bool = True,
) -> float:
    """Vz (sin flip-flop) a partir del modo terminal del sistema.

    Definición (modo terminal):
        Vz = Vc * (1^T v_z) / (e_c^T v_z)
    donde v_z es el autovector derecho asociado al autovalor con menor tasa positiva
    (lambda = -Re(w) > 0). Para modelos PK compartimentales se espera w real.
    """
    Vc = strip_units_array(Vc)
    if not np.isfinite(Vc) or Vc <= 0:
        raise ValueError("Vc must be finite and > 0.")
    (K,) = _sanitize_KBC(K)
    n = K.shape[0]
    c0 = int(central_idx) - 1
    if c0 < 0 or c0 >= n:
        raise ValueError(f"central_idx out of range. Must be in [1, {n}].")
    # Spectral modes 
    w, Vr = eig(K)                      # possibly complex (numerics)
    lam = -w.real                       # decay rates
    cand = np.where(lam > eps)[0]
    if cand.size == 0:
        raise ValueError("No positive decay rates found (unstable system?).")
    # Prefer (near-)real modes; otherwise either error (PK-consistent) or fallback.
    cand_real = cand[np.abs(w[cand].imag) <= imag_tol]
    if cand_real.size > 0:
        cand_use = cand_real
    else:
        if require_real_terminal:
            raise ValueError(
                "No (near-)real decaying eigenvalue found for terminal mode. "
                "Vz is not well-defined for a genuinely complex terminal mode."
            )
        cand_use = cand
    idx = cand_use[np.argmin(lam[cand_use])]
    v = Vr[:, idx]
    # If eigenvalue is near real, drop residual imaginary part of eigenvector.
    if abs(w[idx].imag) <= imag_tol:
        v = v.real # Remove noise from image part
    else:
        # Only reachable when require_real_terminal=False and no near-real modes exist.
        # Avoid silently mixing complex arithmetic downstream.
        v = np.real(v)  # Project only to Real

    # Final computation (eq 62)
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


def Vz_flipflop_matrix(
    K_ext: np.ndarray,
    Vc: float,
    *,
    central_idx: int = 1,          # 1-based dentro del bloque PK (excluye depot)
    depot_idx: int | None = None,  # 1-based; por defecto: último estado
    eps: float = 1e-12,
    rcond: float = 1e-12,
    check_structure: bool = True,
) -> float:
    """
    Vz en flip-flop (ka domina) para un sistema extendido con UN depot.

    Estructura (tras reordenar si es necesario para poner el depot al final):
        dA_sys/dt = K A_sys + (ka * A_d) e_c
        dA_d/dt   = -ka A_d
    Salida:
        c_p = A_c / Vc  (A_c es el estado central dentro de A_sys)
    Propiedad (tipo E2 del documento):
        w ∝ (K + ka I)^(-1) e_c
        Vz = Vc * (1^T w) / w_c
    donde w_c es el componente central de w. Este Vz es el del sistema PK (sin incluir depot).

    Parámetros
    ----------
    K_ext : (n+1, n+1) ndarray
        Matriz extendida (PK + depot), en cualquier orden.
    Vc : float
        Volumen central (convierte A_c -> c_p = A_c/Vc).
    central_idx : int
        Índice 1-based del estado central dentro del BLOQUE PK (no debe apuntar al depot).
        Nota: si depot_idx no está al final y se reordena, este índice se ajusta internamente.
    depot_idx : int | None
        Índice 1-based del depot en K_ext (por defecto el último).
    eps : float
        Tolerancia numérica para positividad/ceros.
    rcond : float
        Tolerancia para lstsq/pinv.
    check_structure : bool
        Si True, verifica que la última fila corresponde a dA_d/dt = -ka A_d tras reordenar.
    Devuelve
    --------
    Vz : float
        Volumen terminal del sistema PK (excluyendo depot), en unidades de Vc.
    """
    Vc = strip_units_array(Vc)
    if not np.isfinite(Vc) or Vc <= 0:
        raise ValueError("Vc must be finite and > 0.")
    (Kext,) = _sanitize_KBC(K_ext)
    n_ext = Kext.shape[0]
    if n_ext < 2:
        raise ValueError("K_ext must have at least dimension 2 (PK + depot).")
    # 0-based indices in the EXTENDED system
    d0 = (n_ext - 1) if depot_idx is None else (int(depot_idx) - 1)
    if d0 < 0 or d0 >= n_ext:
        raise ValueError(f"depot_idx out of range. Must be in [1, {n_ext}].")
    c0 = int(central_idx) - 1
    if c0 < 0 or c0 >= n_ext:
        raise ValueError(f"central_idx out of range for extended system. Must be in [1, {n_ext}].")
    if c0 == d0:
        raise ValueError("central_idx cannot point to the depot state.")

    # Reorder to place depot at the end (clarity + consistent block extraction)
    if d0 != n_ext - 1:
        # permutation p: remove depot position and append it at the end
        p = list(range(n_ext))
        p.pop(d0)
        p.append(d0)
        # update central index after moving depot:
        # removing an element before c0 shifts c0 left by 1
        if c0 > d0:
            c0 -= 1
        Kext = Kext[np.ix_(p, p)]
        d0 = n_ext - 1  # depot now at the end by construction
    # Now depot is last; PK block is first n_sys states
    n_sys = n_ext - 1
    if c0 < 0 or c0 >= n_sys:
        raise ValueError(f"central_idx must refer to PK block (1..{n_sys}) after reordering.")
    K = Kext[:n_sys, :n_sys]
    ka = -float(Kext[-1, -1])  # dA_d/dt = -ka A_d
    if not np.isfinite(ka) or ka <= eps:
        raise ValueError(f"Invalid ka extracted from K_ext[-1,-1]: ka={ka}")
    if check_structure:
        last_row = Kext[-1, :]
        if np.linalg.norm(last_row[:-1], ord=np.inf) > 1e-8 * max(1.0, abs(last_row[-1])):
            raise ValueError(
                "Unexpected depot structure: last row should be ~0 except last entry (-ka)."
            )

    # Solve (K + ka I) w = e_c
    A = K + ka * np.eye(n_sys)
    e_c = np.zeros((n_sys,), dtype=float)
    e_c[c0] = 1.0
    try:
        w = np.linalg.solve(A, e_c)
    except np.linalg.LinAlgError:
        w = np.linalg.lstsq(A, e_c, rcond=rcond)[0]
    den = float(w[c0])
    if not np.isfinite(den) or abs(den) <= eps:
        w = (np.linalg.pinv(A, rcond=rcond) @ e_c)
        den = float(w[c0])
        if not np.isfinite(den) or abs(den) <= eps:
            raise ValueError("Denominator w[central] ~0: cannot compute Vz stably.")
    # Fix sign so den>0 (Vz invariant to scaling/sign of w)
    if den < 0:
        w = -w
        den = -den
    num = float(np.sum(w))
    if not np.isfinite(num):
        raise ValueError("Non-finite numerator sum(w).")
    Vz = Vc * (num / den)
    if not np.isfinite(Vz) or Vz <= 0:
        raise ValueError(f"Non-physical Vz: {Vz}. Check K_ext/sign convention/structure.")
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

    This is a convenience wrapper around :func:`Vss_mamillary_weighted`. It assumes
    one unit administration in the central compartment plus one unit administration
    in each peripheral compartment listed in ``adm_idxs``.

    If ``J = {central} ∪ adm_idxs`` and all active administration channels have equal
    weight, then

        Vss = V1 * (1 + Σ_{i>=2} k_{1i}/k_{i1} + (k10/|J|) Σ_{j in J, j>=2} 1/k_{j1}).

    Parameters
    ----------
    K, V1, central_idx, eps, check_structure, check_convention
        Same meaning as in :func:`Vss_mamillary_weighted`.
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
    return Vss_mamillary_weighted(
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


def Vss_mamillary_weighted(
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
    V1: float,
    *,
    central_idx: int = 1,   # 1-based
    u: np.ndarray | None = None,
    j: int | None = 1,   # 1-based canal si u es None
    eps: float = 1e-12,
) -> float:
    """
    Systemic clearance referred to the central concentration output.

    For the impulse response associated with the input direction û,
    the effective dose is D_eff = 1^T B û and

        CL = D_eff / AUC .
    """
    K, B = _sanitize_KBC(K, B)
    
    uhat = _u_direction(B, u, j, eps=eps)
    Bu = B @ uhat

    AUC, _ = AUC_AUMC_impulse_matrix(
        K, B, V1, central_idx=central_idx, u=uhat, j=None, eps=eps
    )
    if not np.isfinite(AUC) or abs(AUC) <= eps:
        raise ValueError(f"AUC non-finite or ~0 (AUC={AUC}).")

    dose_eff = float(np.sum(Bu))
    if not np.isfinite(dose_eff) or dose_eff <= 0:
        raise ValueError(f"Non-physical effective dose (dose_eff={dose_eff}).")

    CL = dose_eff / AUC
    if not np.isfinite(CL) or CL <= 0:
        raise ValueError(f"Non-physical CL: {CL}.")
    return float(CL)


def CLz_general_matrix(
    K: np.ndarray,
    V1: float,
    *,
    central_idx: int = 1,   # 1-based
    eps: float = 1e-12,
    imag_tol: float = 1e-10,
    check_convention: bool = True,
    require_real_terminal: bool = True,
) -> float:
    r"""CLz usando sólo el modo terminal (autovector derecho).

    CLz = V1 * \sum_i k_{i0} * (v_{z,i} / v_{z,c})   (eq 70)
    Para modelos PK compartimentales, el modo terminal relevante debe ser (casi) real.
    """
    (K,) = _sanitize_KBC(K)
    n = K.shape[0]
    c0 = int(central_idx) - 1
    if c0 < 0 or c0 >= n:
        raise ValueError(f"central_idx out of range. Must be in [1, {n}].")
    k0 = _check_K_convention_doc(K, eps=eps) if check_convention else -np.sum(K, axis=0)
    wvals, Vr = eig(K)
    lam = -wvals.real
    cand = np.where(lam > eps)[0]
    if cand.size == 0:
        raise ValueError("No positive decay rates found (unstable system?).")
    # Prefer near-real candidates
    cand_real = cand[np.abs(wvals[cand].imag) <= imag_tol]
    if cand_real.size == 0:
        if require_real_terminal:
            raise ValueError(
                "No (near-)real decaying eigenvalue found for terminal mode; "
                "CLz not well-defined for a genuinely complex terminal mode."
            )
        cand_use = cand
    else:
        cand_use = cand_real
    # eigenvector z
    idx = cand_use[np.argmin(lam[cand_use])]
    v = Vr[:, idx]

    # En modo near-real, eliminamos residuo imaginario de una vez
    if abs(wvals[idx].imag) <= imag_tol:
        v = v.real
    else:
        # Si hemos llegado aquí es porque require_real_terminal=False y no había near-real.
        # En ese caso no “proyectamos” silenciosamente a real: lo hacemos explícito.
        v = np.real(v)
    # Final equation
    vc = float(v[c0])
    if not np.isfinite(vc) or abs(vc) <= eps:
        raise ValueError("Terminal eigenvector has ~0 central component.")
    if vc < 0:   # fija signo (invariante)
        v = -v
        vc = -vc
    v_ratio = v / vc
    CLz = strip_units_array(V1) * np.dot(k0, v_ratio)
    if not np.isfinite(CLz) or CLz <= 0:
        raise ValueError(f"Non-physical CLz: {CLz}.")
    return CLz


def clearances_general_matrix(
    K: np.ndarray,
    B: np.ndarray,
    V1: float,
    *,
    central_idx: int = 1,
    u: np.ndarray | None = None,
    j: int | None = 1,   # 1-based canal si u es None
    eps: float = 1e-12,
    imag_tol: float = 1e-10,
    check_convention: bool = True,
) -> tuple[float, float]:
    """Devuelve (CL, CLz) con salida central."""
    CL = CL_general_matrix(K, B, V1, central_idx=central_idx, u=u, j=j, eps=eps)
    CLz = CLz_general_matrix(K, V1, central_idx=central_idx, eps=eps, imag_tol=imag_tol, check_convention=check_convention)
    return CL, CLz


# -----------------------------------------------------------------------------
# Flip-flop detector (con soporte opcional de unidades)
# -----------------------------------------------------------------------------
def _convert_quantity_array(X, target_unit):
    if not _has_quantity_elements(X):
        return X
    X = np.asarray(X, dtype=object)
    out = np.empty_like(X, dtype=object)
    it = np.nditer(X, flags=["multi_index", "refs_ok"], op_flags=["readonly"])
    for a in it:
        out[it.multi_index] = a.item().to(target_unit)
    return out


def detect_flipflop_matrix(K_core, ka, *, eps: float = 1e-12, rate_unit=None):
    """Flip-flop si ka < min lambda_pos(K_core). Devuelve (is_flipflop, ka_num, lambda_min_num)."""
    K_core_has_units = _has_quantity_elements(K_core)
    ka_has_units = is_quantity(ka)

    if rate_unit is None:
        if (not K_core_has_units) and (not ka_has_units):
            K_core_u, ka_u = K_core, ka
        elif K_core_has_units and ka_has_units:
            target = ka.units
            K_core_u, ka_u = _convert_quantity_array(K_core, target), ka
        else:
            raise TypeError("Mixed Quantity/non-Quantity inputs. Provide rate_unit or pass both with units.")
    else:
        K_core_u = _convert_quantity_array(K_core, rate_unit)
        ka_u = ka.to(rate_unit) if ka_has_units else ka

    K_num = np.asarray(strip_units_array(K_core_u), dtype=float)
    ka_num = float(strip_units_array(ka_u))

    w, _ = eig(K_num)
    lam = -w.real
    lam_pos = lam[lam > eps]
    if lam_pos.size == 0:
        raise ValueError("Core system has no positive decay rates (unstable?).")

    return (ka_num < float(np.min(lam_pos))), ka_num, float(np.min(lam_pos))

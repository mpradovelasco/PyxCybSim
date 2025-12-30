"""
metrics.vdis.py
Métricas Vss y Vz para sistemas LTI generales 3-comp y extensión con depot (4º estado).
"""
from __future__ import annotations
import numpy as np
from numpy.linalg import eig, solve

from ownSetting.units import strip_units_array, is_quantity  # is_quantity = duck-typing

def _as_2d_col(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        return x.reshape(-1, 1)
    return x

def _as_2d_row(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        return x.reshape(1, -1)
    return x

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


def Vss_general(
    K: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
    *,
    u: np.ndarray | None = None,
    j: int | None = None,
    eps: float = 1e-12
) -> float:
    """
    Vss para un sistema LTI estable en espacio de estados:

        x'(t) = K x(t) + B u(t)
        y(t)  = C x(t)          (salida escalar)

    Definición (direccional):
        Vss(u) = (1^T (-K^{-1}) B û) / (C (-K^{-1}) B û),
        con û = u / ||u||_2

    Caso canal (entrada unitaria en el canal j):
        Vss_channel(j) = Vss(u = e_j)

    Parámetros
    ----------
    K : (n,n) ndarray
        Matriz del sistema (debe ser Hurwitz/estable para que exista K^{-1} y las métricas sean finitas).
        Puede ser una K “extendida” que incluya un depot (p.ej., absorción oral) siempre que el sistema
        completo sea estable. En ese caso, B y C deben ser coherentes con la definición de entrada/salida
        deseada (p.ej., salida = concentración en central).
    B : (n,m) ndarray o (n,) ndarray
        Matriz de entrada. Si se pasa (n,), se interpreta como (n,1).
    C : (1,n) ndarray o (n,) ndarray
        Matriz de salida escalar. Si se pasa (n,), se interpreta como (1,n).
    u : (m,1) ndarray o (m,) ndarray, opcional
        Vector de entrada real (define la dirección). Se normaliza internamente.
    j : int, opcional
        Índice 0-based del canal de entrada (construye û = e_j).
    eps : float
        Umbral numérico.

    Restricciones
    -------------
    - Debe proporcionarse exactamente uno de {u, j}.
    - C debe ser (1,n) (salida escalar).

    Retorna
    -------
    float
        Valor de Vss.
    """
    K, B, C = _sanitize_KBC(K, B, C)
    n, m = B.shape

    # Dirección uhat
    if u is None:
        if j is None:
            j = 0
        if not (0 <= j < m):
            raise ValueError(f"j must satisfy 0 <= j < {m}")
        uhat = np.zeros((m, 1), dtype=float)
        uhat[j, 0] = 1.0
    else:
        u = np.asarray(strip_units_array(u), dtype=float)
        u = _as_2d_col(u)
        if u.shape != (m, 1):
            raise ValueError(f"u must have shape (m,1) with m={m}")
        nu = float(np.linalg.norm(u, ord=2))
        if nu <= eps:
            raise ValueError("u has (near) zero norm; direction undefined")
        uhat = u / nu

    # Computa -K^{-1} (B uhat) sin invertir K
    w = B @ uhat                      # (n,1)
    x = solve(K, w)                   # K x = w  -> x = K^{-1} w
    g = -x                            # g = -K^{-1} w

    num = float((np.ones((1, n)) @ g).item())
    den = float((C @ g).item())

    if abs(den) <= eps:
        raise ZeroDivisionError("Denominator is (near) zero")

    return num / den


def Vss_channel(K: np.ndarray, B: np.ndarray, C: np.ndarray, j: int, *, eps: float = 1e-12) -> float:
    """
    Wrapper de conveniencia: Vss_channel(j) = Vss_general(..., j=j).

    Uso:
        Vss_j = Vss_channel(K, B, C, j=0)
    """
    return Vss_general(K, B, C, j=j, eps=eps)


def Vz_no_flip(K: np.ndarray, C: np.ndarray, *, eps: float = 1e-12, imag_tol: float = 1e-10) -> float:
    """
    Sin flip-flop (eliminación terminal; no hay depot o ka > lambda_z del núcleo).
    Vz = (1^T v_z) / (C v_z), donde v_z es autovector derecho asociado a lambda_z (mínima lambda>0).
    Trabaja con K (3x3) del sistema PK sin depot.
    Se aplican diferentes filtros para asegurar la validez de los autovalores.
    """
    K, C = _sanitize_KBC(K, None, C)

    w, V = eig(K)                 # w: autovalores, V: autovectores (cols)
    lam = -w.real                 # tasas de decaimiento

    # Candidatos físicos: lam>0 y autovalor casi real (si es posible)
    mask = (lam > eps) & (np.abs(w.imag) <= imag_tol)
    if not np.any(mask):
        mask = (lam > eps)
    if not np.any(mask):
        raise ValueError("No positive decay rates found (system may be unstable)")

    idxs = np.where(mask)[0]
    idx = idxs[np.argmin(lam[idxs])]   # lambda_z = mínima positiva
    v = V[:, idx].real

    if v[0] < 0:
        v = -v
    vcol = v.reshape(-1, 1)

    num = float((np.ones((1, K.shape[0])) @ vcol).item())
    den = float((C @ vcol).item())
    return num / den

def Vz_flip_from_extended(
    K_ext: np.ndarray,
    C_ext: np.ndarray,
    n_sys: int = 3,
    *,
    eps: float = 1e-12,
    imag_tol: float = 1e-10
) -> float:
    """
    Con flip-flop (ka domina), usando el sistema extendido (incluye depot como último estado).
    Vz (definido sobre el sistema PK, SIN contar el depot) = (1^T_sys v_ka) / (C_ext v_ka)
    donde v_ka es el autovector derecho de K_ext asociado al menor lambda.
    Se aplican diferentes filtros para asegurar la validez de los autovalores.
    """
    K_ext, C_ext = _sanitize_KBC(K_ext, None, C_ext)

    w, V = eig(K_ext)
    lam = -w.real

    mask = (lam > eps) & (np.abs(w.imag) <= imag_tol)
    if not np.any(mask):
        mask = (lam > eps)
    if not np.any(mask):
        raise ValueError("No positive decay rates found (extended system may be unstable)")

    idxs = np.where(mask)[0]
    idx = idxs[np.argmin(lam[idxs])]
    v = V[:, idx].real

    if v[0] < 0:
        v = -v
    vcol = v.reshape(-1, 1)

    num = float((np.ones((1, n_sys)) @ vcol[:n_sys]).item())
    den = float((C_ext @ vcol).item())
    return num / den

def _convert_quantity_array(Q, target_unit):
    """
    Convierte un array (dtype object) de pint quantities a target_unit.
    Si no es object/Quantity, lo devuelve tal cual.
    """
    arr = np.asarray(Q)
    if arr.size == 0:
        return arr
    if arr.dtype == object and is_quantity(arr.flat[0]):
        return np.asarray([q.to(target_unit) for q in arr.flat], dtype=object).reshape(arr.shape)
    if is_quantity(Q):
        return Q.to(target_unit)
    return Q


def detect_flipflop(K_core, ka, *, rate_unit=None, eps=1e-12) -> bool:
    """
    True si hay flip-flop: ka < lambda_z(core), comparando en la MISMA unidad.

    Regla:
      - Si rate_unit is None:
          * Si K_core y ka son magnitudes (sin unidades): se asume misma unidad implícita.
          * Si ambos son Quantities: se convierte K_core a la unidad de ka.
          * Si hay mezcla Quantity/no-Quantity: error (ambigüedad).
      - Si rate_unit is not None:
          convierte las Quantities disponibles a rate_unit; lo numérico se asume ya en rate_unit.
    """
    K_arr = np.asarray(K_core)

    K_has_units = (K_arr.dtype == object and K_arr.size > 0 and is_quantity(K_arr.flat[0])) or is_quantity(K_core)
    ka_has_units = is_quantity(ka)

    if rate_unit is None:
        # (A) Ambos sin unidades: usar magnitudes directamente
        if (not K_has_units) and (not ka_has_units):
            K_core_u = K_core
            ka_u = ka

        # (B) Ambos con unidades: convertir K_core a unidades de ka
        elif K_has_units and ka_has_units:
            target = ka.units
            K_core_u = _convert_quantity_array(K_core, target)
            ka_u = ka

        # (C) Mezcla: ambigüedad
        else:
            raise TypeError(
                "rate_unit is None but inputs mix Quantity and non-Quantity. "
                "Provide rate_unit (e.g. 1/ureg.hour) or pass both with units."
            )
    else:
        # Convertir Quantities a rate_unit; lo demás se asume ya en rate_unit
        K_core_u = _convert_quantity_array(K_core, rate_unit)
        ka_u = ka.to(rate_unit) if ka_has_units else ka

    # Strip a magnitudes (floats)
    K_num = np.asarray(strip_units_array(K_core_u), dtype=float)
    ka_num = float(strip_units_array(ka_u))

    # Autovalores de K (tasas = -Re(λ))
    w, _ = eig(K_num)
    lam = -w.real
    lam_pos = lam[lam > eps]
    if lam_pos.size == 0:
        raise ValueError("Core system has no positive decay rates (may be unstable).")

    return ka_num < float(np.min(lam_pos))
    

def AUC_AUMC_impulse_spectral(K: np.ndarray, B: np.ndarray, C: np.ndarray):
    """
    Devuelve (AUC, AUMC) de la respuesta a impulso del sistema (para y = C A), usando 
    algebra matricial.
    AUC  = C (-K^{-1}) B
    AUMC = C (K^{-2}) B = C (K^{-1}(K^{-1}B))
    """
    K, B, C = _sanitize_KBC(K, B, C)

    X = solve(K, B)          # K X = B  -> X = K^{-1} B
    AUC = float((C @ (-X)).item())

    Y = solve(K, X)          # Y = K^{-1} X = K^{-2} B
    AUMC = float((C @ Y).item())

    return AUC, AUMC



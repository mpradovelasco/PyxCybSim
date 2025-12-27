"""
pk_metrics.py
Métricas Vss y Vz para sistemas LTI generales 3-comp y extensión con depot (4º estado).
"""
from __future__ import annotations
import numpy as np
from numpy.linalg import inv, eig

from models_py.linoperators import one_u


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
    if (u is None) == (j is None):
        raise ValueError("Provide exactly one of {u, j}")

    K = np.asarray(K, dtype=float)
    B = np.asarray(B, dtype=float)
    C = np.asarray(C, dtype=float)

    n = K.shape[0]
    if K.shape != (n, n):
        raise ValueError("K must be (n,n)")

    if B.ndim == 1:
        B = B.reshape(-1, 1)
    if B.shape[0] != n:
        raise ValueError("B must have n rows")

    m = B.shape[1]

    if C.ndim == 1:
        C = C.reshape(1, -1)
    if C.shape != (1, n):
        raise ValueError("C must have shape (1,n)")

    # Dirección de entrada uhat (m,1)
    if j is not None:
        if not (0 <= j < m):
            raise ValueError(f"j must satisfy 0 <= j < {m}")
        uhat = np.zeros((m, 1), dtype=float)
        uhat[j, 0] = 1.0
    else:
        u = np.asarray(u, dtype=float)
        if u.ndim == 1:
            u = u.reshape(-1, 1)
        if u.shape != (m, 1):
            raise ValueError(f"u must have shape (m,1) with m={m}")
        nu = float(np.linalg.norm(u, ord=2))
        if nu <= eps:
            raise ValueError("u has (near) zero norm; direction undefined")
        uhat = u / nu

    G0 = -inv(K) @ B                      # (n,m)
    num = (np.ones((1, n)) @ G0 @ uhat).item()
    den = (C @ G0 @ uhat).item()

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


def Vz_no_flip(K: np.ndarray, C: np.ndarray) -> float:
    """
    Sin flip-flop (eliminación terminal; no hay depot o ka > lambda_z del núcleo).
    Vz = (1^T v_z) / (C v_z), donde v_z es autovector derecho asociado a lambda_z (mínima lambda>0).
    Trabaja con K (3x3) del sistema PK sin depot.
    """
    w, V = eig(K)
    lam = -np.real(w); V = np.real(V)
    idx = np.argmin(lam)
    vz = V[:, idx]
    if (vz[0] < 0): vz = -vz

    num = (np.ones((1, K.shape[0])) @ vz.reshape(-1,1)).item()
    den = (C @ vz.reshape(-1,1)).item()
    
    return float(num/den)

def Vz_flip_from_extended(K_ext: np.ndarray, C_ext: np.ndarray, n_sys: int = 3) -> float:
    """
    Con flip-flop (ka domina), usando el sistema extendido (incluye depot como último estado).
    Vz (definido sobre el sistema PK, SIN contar el depot) = (1^T_sys v_ka) / (C_ext v_ka)
    donde v_ka es el autovector derecho de K_ext asociado al menor lambda.
    """
    w, V = eig(K_ext)
    lam = -np.real(w); V = np.real(V)
    idx = np.argmin(lam)
    v = np.real(V[:, idx])
    if v[0] < 0: v = -v
    vcol = v.reshape(-1,1)
    num = (np.ones((1, n_sys)) @ vcol[:n_sys]).item()
    den = (C_ext @ vcol).item()
    
    return float(num/den)

def detect_flipflop(K_core: np.ndarray, ka: float) -> bool:
    """Devuelve True si hay flip-flop (ka < lambda_min del núcleo)."""
    w, _ = eig(K_core)
    lam_core = -np.real(w)
    lam_min_core = float(np.min(lam_core))
    return ka < lam_min_core

def AUC_AUMC_impulse_spectral(K: np.ndarray, B: np.ndarray, C: np.ndarray):
    """
    Devuelve (AUC, AUMC) de la respuesta a impulso del sistema (para y = C A), usando descomposición espectral.
    AUC = C (-K^{-1}) B ; AUMC = C K^{-2} B.
    """
    from numpy.linalg import inv
    Kinv = inv(K)
    AUC  = (C @ (-Kinv) @ B).item()
    AUMC = (C @ (Kinv @ Kinv) @ B).item()
    
    return AUC, AUMC

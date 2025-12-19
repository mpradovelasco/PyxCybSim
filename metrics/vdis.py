"""
pk_metrics.py
Métricas Vss y Vz para sistemas LTI generales 3-comp y extensión con depot (4º estado).
"""
from __future__ import annotations
import numpy as np
from numpy.linalg import inv, eig

def Vss_general(K: np.ndarray, B: np.ndarray, C: np.ndarray) -> float:
    """
    Vss = (1^T (-K^{-1}) B) / (C (-K^{-1}) B), para un sistema LTI estable (sin depot).
    Asume entrada escalar (B nx1) y salida escalar (C 1xn). (Se puede usar con K_ext y C_ext también.)
    """
    G0 = -inv(K) @ B  # (n x 1)
    num = np.ones((1, K.shape[0])) @ G0
    den = C @ G0
    return float(num/den)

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
    num = np.ones((1, K.shape[0])) @ vz
    den = C @ vz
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
    num = np.ones((1, n_sys)) @ v[:n_sys]
    den = C_ext @ v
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
    AUC = float(C @ (-Kinv) @ B)
    AUMC = float(C @ (Kinv @ Kinv) @ B)
    return AUC, AUMC

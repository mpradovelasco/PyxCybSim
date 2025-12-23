"""
pk_metrics.py
Métricas Vss y Vz para sistemas LTI generales 3-comp y extensión con depot (4º estado).
"""
from __future__ import annotations
import numpy as np
from numpy.linalg import inv, eig

def Vss_general(K: np.ndarray, B: np.ndarray, C: np.ndarray, one_u=None) -> float:
    """
    Vss = (1^T (-K^{-1}) B) / (C (-K^{-1}) B), para un sistema LTI estable (sin depot).
    Asume entrada escalar (B nx1) y salida escalar (C 1xn). (Se puede usar con K_ext y C_ext también.)

    Ampliación para corresponder exactamente con doc metricas:
    Vss = (1^T (-K^{-1}) B 1_u) / (C (-K^{-1}) B 1_u)
    K: (n,n), B: (n,m) o (n,1), C: (1,n)
    one_u: (m,) o (m,1). Si m=1, puede omitirse (equivale a 1).

    Si m=1, one_u se asume implícitamente en Vss.
    """
    n = K.shape[0]
    if one_u is None:
        # entrada escalar por defecto
        one_u = np.array([1.0])
    one_u = np.asarray(one_u, dtype=float).reshape(-1, 1)   # (m,1)
    
    G0 = -inv(K) @ B  # (n,m) o (n,1)
    num = (np.ones((1, n)) @ G0 @ one_u).item()             # escalar
    den = (C @ G0 @ one_u).item()                           # escalar
    
    return num/den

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

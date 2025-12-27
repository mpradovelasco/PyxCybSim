"""
lin3cmp.py
Modelos LTI (no mamilares) y extensión con DEPOT para experimentos PK.

Convención K: columna = origen, fila = destino. Diagonal = -sum(salidas).
"""
from __future__ import annotations
import numpy as np


def build_K_from_rates(rates: dict) -> np.ndarray:
    """
    Construye la matriz K (3x3) del sistema PK sin depot a partir de un diccionario de tasas:
        k10,k20,k30  (eliminaciones)
        k12,k13,k21,k23,k31,k32 (transferencias j->i con i != j)
    Convención: columna = origen, fila = destino.
    """
    k10 = float(rates.get("k10", 0.0)); k20 = float(rates.get("k20", 0.0)); k30 = float(rates.get("k30", 0.0))
    k12 = float(rates.get("k12", 0.0)); k13 = float(rates.get("k13", 0.0))
    k21 = float(rates.get("k21", 0.0)); k23 = float(rates.get("k23", 0.0))
    k31 = float(rates.get("k31", 0.0)); k32 = float(rates.get("k32", 0.0))

    # Validación mínima: tasas no negativas
    for name, val in [
        ("k10", k10), ("k20", k20), ("k30", k30),
        ("k12", k12), ("k13", k13),
        ("k21", k21), ("k23", k23),
        ("k31", k31), ("k32", k32),
    ]:
        if val < 0:
            raise ValueError(f"{name} must be >= 0 (got {val})")

    K = np.array([
        [-(k10 + k12 + k13),  k21,                 k31],
        [ k12,               -(k21 + k20 + k23),   k32],
        [ k13,                 k23,               -(k31 + k32 + k30)]
    ], dtype=float)
    return K

def extend_with_depot(K3: np.ndarray, ka1: float, ka0: float) -> np.ndarray:
    """
    Devuelve K_ext (4x4) que añade un depot como cuarto estado.
    Estados: [A1,A2,A3,Ad].
    Flujos: Ad --ka1--> A1 ; Ad --ka0--> eliminación (salida del sistema).
    En K_ext: K_ext[0,3] = ka1 ; K_ext[3,3] = -(ka1+ka0).
    No se permite retorno desde PK al depot.
    """
    K3 = np.asarray(K3, dtype=float)
    if K3.shape != (3, 3):
        raise ValueError("K3 must be (3,3)")
    
    ka1 = float(ka1)
    ka0 = float(ka0)
    if ka1 < 0 or ka0 < 0:
        raise ValueError("ka1 and ka0 must be >= 0")
    
    K_ext = np.zeros((4,4), dtype=float)
    K_ext[:3,:3] = K3
    ka = ka1 + ka0
    # acoplo depot -> central
    K_ext[0,3] = ka1
    # pérdidas en depot
    K_ext[3,3] = -ka
    return K_ext

def example_non_mamillary():
    """
    Devuelve un sistema 3-comp no mamilar de ejemplo.
    IV en el 1 (B=e1), medida en el 1 (C=[1/V1,0,0]).
    Eliminación en 1 y 3 (k10>0, k30>0).
    """
    V1, V2, V3 = 10.0, 15.0, 25.0
    rates = dict(
        k10=0.30, k20=0.0, k30=0.06,
        k12=0.25, k13=0.05,
        k21=0.15, k23=0.20,
        k31=0.08, k32=0.10
    )
    K = build_K_from_rates(rates)
    B = np.array([[1.0],[0.0],[0.0]], dtype=float)
    C = np.array([[1.0/V1, 0.0, 0.0]], dtype=float)
    V = np.array([V1, V2, V3], dtype=float)
    return K, B, C, V, rates



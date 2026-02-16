"""
lin2cmp.py
Modelos LTI (no mamilares) y extensión con DEPOT para experimentos PK.

Convención K: columna = origen, fila = destino. Diagonal = -sum(salidas).
"""
from __future__ import annotations
import numpy as np

from pkmetrics.ownsetting.units import strip_units_array

def _rate(rates: dict, key: str, default: float = 0.0) -> float:
    """Read rate from dict, accepting pint.Quantity, ensure finite and >=0."""
    v = rates.get(key, default)
    v = float(strip_units_array(v))
    if not np.isfinite(v):
        raise ValueError(f"{key} must be finite (got {v})")
    if v < 0:
        raise ValueError(f"{key} must be >= 0 (got {v})")
    return v


def build_K_from_rates(rates: dict) -> np.ndarray:
    """
    k10,k20 eliminaciones
    k12,k21 transferencias
    Convención: columna = origen, fila = destino.
    """
    k10 = _rate(rates, "k10", 0.0); k20 = _rate(rates, "k20", 0.0)
    k12 = _rate(rates, "k12", 0.0); k21 = _rate(rates, "k21", 0.0)

    K = np.array([
        [-(k10 + k12),   k21],
        [ k12,          -(k21 + k20)]
    ], dtype=float)
    return K


def extend_with_depot(K2: np.ndarray, ka1, ka0) -> np.ndarray:
    """
    Devuelve K_ext (3x3) que añade un depot como tercer estado.
    Estados: [A1,A2,Ad].
    Flujos: Ad --ka1--> A1 ; Ad --ka0--> eliminación (salida del sistema).
    En K_ext: K_ext[0,2] = ka1 ; K_ext[2,2] = -(ka1+ka0).
    No se permite retorno desde PK al depot.
    """
    K2 = np.asarray(strip_units_array(K2), dtype=float)
    if K2.shape != (2, 2):
        raise ValueError("K2 must be (2,2)")

    ka1 = float(strip_units_array(ka1))
    ka0 = float(strip_units_array(ka0))
    if not (np.isfinite(ka1) and np.isfinite(ka0)):
        raise ValueError("ka1 and ka0 must be finite")
    if ka1 < 0 or ka0 < 0:
        raise ValueError("ka1 and ka0 must be >= 0")

    K_ext = np.zeros((3, 3), dtype=float)
    K_ext[:2, :2] = K2
    K_ext[0, 2] = ka1
    K_ext[2, 2] = -(ka1 + ka0)
    return K_ext



def example_non_mamillary():
    """
    Devuelve un sistema 2-comp no mamilar de ejemplo.
    IV en el 1 (B=e1), medida en el 1 (C=[1/V1,0]).
    Eliminación en 1 (k10>0). Eliminación en 2 opcional (k20 puede ser 0 o >0).
    """
    V1, V2 = 10.0, 20.0
    rates = dict(
        k10=0.30, k20=0.00,
        k12=0.25, k21=0.15,
    )
    K = build_K_from_rates(rates)
    B = np.array([[1.0], [0.0]], dtype=float)
    C = np.array([[1.0 / V1, 0.0]], dtype=float)
    V = np.array([V1, V2], dtype=float)
    return K, B, C, V, rates

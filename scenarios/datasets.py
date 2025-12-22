"""
scenarios.datasets
Dataset generators for PKMetrics experiments (IV / EV, flip-flop scenarios, etc.).
"""
from __future__ import annotations
from typing import Any, Optional, Tuple
import numpy as np
import pandas as pd

from models_py.lin3cmp import extend_with_depot
from models_py.linoperators import lti_convolve_discrete
from ownSetting.units import as_quantity, magnitude_in, hour, liter, milligram, ureg

def make_ev_dataset(
    K_core: np.ndarray,
    V1: Any,
    ka1: Any,
    ka0: Any = 0.0,
    t_end: Any = 72.0,
    dt: Any = 0.05,
    D: Any = 1.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Generate an EV (extravascular) dataset by adding a depot state and applying a dose impulse at t=0.

    Conventions (if floats are passed):
    - V1 in liter
    - ka0, ka1 in 1/hour
    - t_end, dt in hour
    - D (dose) in milligram

    Returns
    -------
    t : ndarray [hour]
    c1 : ndarray [mg/L]
    """
    V1_L = float(magnitude_in(V1, liter))
    ka1_h = float(magnitude_in(ka1, 1/hour))
    ka0_h = float(magnitude_in(ka0, 1/hour))
    t_end_h = float(magnitude_in(t_end, hour))
    dt_h = float(magnitude_in(dt, hour))
    D_mg = float(magnitude_in(D, milligram))

    t = np.arange(0.0, t_end_h + dt_h, dt_h)

    # Extend core system with depot (4th state)
    K_ext = extend_with_depot(K_core, ka1=ka1_h, ka0=ka0_h)

    # Output: central concentration (mg/L) if states are masses in mg
    C_ext = np.array([[1.0 / V1_L, 0.0, 0.0, 0.0]])

    # Input into depot state (mass rate into depot). Impulse at t=0: u[0] = D/dt
    B_ext = np.zeros((4, 1)); B_ext[3, 0] = 1.0
    u = np.zeros_like(t); u[0] = D_mg / dt_h
    #u[1] = D_mg / dt_h   # en vez de u[0] 
    #print("D_mg:", D_mg, "V1_L:", V1_L, "ka1_h:", ka1_h, "dt_h:", dt_h, "t_end_h:", t_end_h)
    #print("u[0:5]:", u[:5], "max(u):", float(np.max(u)))
    
    c = lti_convolve_discrete(K_ext, B_ext, C_ext, t, u)
    
    #print("c[0:5]:", c[:5], "max(c):", float(np.max(c)))
    
    return t, c

def make_iv_dataset(
    K_core: np.ndarray,
    V1: Any,
    t_end: Any = 72.0,
    dt: Any = 0.05,
    D: Any = 1.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Generate an IV bolus dataset (impulse into central state at t=0).

    Conventions (if floats are passed):
    - V1 in liter
    - t_end, dt in hour
    - D (dose) in milligram
    """
    V1_L = float(magnitude_in(V1, liter))
    t_end_h = float(magnitude_in(t_end, hour))
    dt_h = float(magnitude_in(dt, hour))
    D_mg = float(magnitude_in(D, milligram))

    t = np.arange(0.0, t_end_h + dt_h, dt_h)
    C = np.array([[1.0 / V1_L, 0.0, 0.0]])
    B = np.array([[1.0], [0.0], [0.0]])

    u = np.zeros_like(t); u[0] = D_mg / dt_h
    c = lti_convolve_discrete(K_core, B, C, t, u)
    return t, c

def dataset_to_dataframe(t: np.ndarray, c: np.ndarray) -> pd.DataFrame:
    """Convert (t, c) arrays to a canonical DataFrame with columns: time [h], c [mg/L]."""
    return pd.DataFrame({"time": np.asarray(t, dtype=float), "c": np.asarray(c, dtype=float)})

def generate_and_save_ev_datasets(
    K_core: np.ndarray,
    V1: Any,
    ka_flip: Any,
    ka_no_flip: Any,
    out_dir: Any,
    *,
    ka0: Any = 0.0,
    t_end: Any = 72.0,
    dt: Any = 0.05,
    D: Any = 1.0,
    file_flip: str = "dataset_flipflop.csv",
    file_no_flip: str = "dataset_no_flipflop.csv",
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Generate two EV datasets (flip-flop / no flip-flop) and save as CSV into `out_dir`."""
    import os
    out_dir = os.fspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)

    t_ff, c_ff = make_ev_dataset(K_core, V1, ka1=ka_flip, ka0=ka0, t_end=t_end, dt=dt, D=D)
    t_nff, c_nff = make_ev_dataset(K_core, V1, ka1=ka_no_flip, ka0=ka0, t_end=t_end, dt=dt, D=D)

    df_ff = dataset_to_dataframe(t_ff, c_ff)
    df_nff = dataset_to_dataframe(t_nff, c_nff)

    df_ff.to_csv(os.path.join(out_dir, file_flip), index=False)
    df_nff.to_csv(os.path.join(out_dir, file_no_flip), index=False)
    return df_ff, df_nff

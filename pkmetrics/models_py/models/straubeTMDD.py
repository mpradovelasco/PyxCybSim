"""Straube (Omalizumab / IgE) **non-linear** TMDD model.

This module is model-specific and intended to be user-editable:
- parameter definitions (with pint quantities),
- state/input naming,
- construction of the RHS function in *amount* coordinates.

Generic non-linear infrastructure (parameter update + simulation + managers)
lives in ``models_py.nolinmodels`` and ``scenarios.engines.simulation_manager_nl``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Tuple

import numpy as np

from pkmetrics.ownSetting.units import ureg
from pkmetrics.models_py.nolinmodels import NonLinModel


@dataclass
class StraubeTMDDParams:
    """Nominal parameters for Straube 2025 TMDD model (Omalizumab/IgE).

    Units follow the original notebook ``Vdis_flipflopStraube.ipynb``.
    States (extended, 5):
      1) MD   : drug (molar amount) in central
      2) MR   : target (molar amount) in central
      3) MDR  : complex (molar amount) in central
      4) MDP  : drug (molar amount) in peripheral
      5) MDD  : drug (molar amount) in depot
    Input:
      u_depot(t): molar input rate into depot (mol / t_unit)
    """
    # Physico-chemical properties
    MWD = 149000.0 * ureg.g/ureg.mol
    MWR = 190000.0 * ureg.g/ureg.mol
    MWDR = MWD + MWR # Valid approximation
    # --- Binding and elimination ---
    kon: Any = 1.01 / ureg.nM / ureg.d
    koff: Any = 1.98 / ureg.d
    keD: Any = 0.10 / ureg.d
    keDR: Any = 0.167 / ureg.d
    keR: Any = 0.90 / ureg.d
    ksyn: Any = 0.99 * ureg.nM / ureg.d
    # --- Distribution ---
    Vc: Any = 1.34 * ureg.L
    Vp: Any = 4.41 * ureg.L
    Q: Any = 4.3 * ureg.L / ureg.d
    # --- Depot absorption split ---
    ka: Any = 0.31 / ureg.d
    F: float = 0.42  # ka1 = F*ka ; ka0 = ka - ka1
    # --- Time / amount base units used by simulators ---
    t_unit: Any = ureg.h
    A_unit: Any = ureg.mol
    u_unit: Any = A_unit / t_unit
    V_unit: Any = ureg.L
    # --- Names ---
    state_names_ext: Tuple[str, ...] = ("MD", "MR", "MDR", "MDP", "Depot")
    input_names_ext: Tuple[str, ...] = ("u_depot",)

    def ka1(self):
        return (self.F * self.ka).to(1 / self.t_unit)
    def ka0(self):
        return (self.ka - (self.F * self.ka)).to(1 / self.t_unit)
    def Rb(self):
        # Baseline receptor concentration (nM) 
        return (self.ksyn / self.keR).to(ureg.nM)


def nominal_params() -> StraubeTMDDParams:
    return StraubeTMDDParams()


def build_rhs(p: StraubeTMDDParams) -> Tuple[Callable[[np.ndarray, float, np.ndarray], Any], Dict[str, Any]]:
    """Bind parameters and return ``rhs_user`` plus metadata.

    The returned RHS follows the signature expected by ``models_py.nolinmodels.make_rhs``:
        rhs_user(A, t, u_t) -> vector-like of derivatives

    - ``A`` is a float ndarray (magnitudes in mol), shape (5,)
    - ``t`` is float in ``p.t_unit``
    - ``u_t`` is a float vector; by convention, its first element is interpreted
      as a quantity rate in p.u_unit
    Observation:
      u_t has been defined as a vector to consider the concurrent input to 
    several zones, we have not used this capability in this model.
    """
    # Precompute to avoid repeated attribute lookups
    kon = p.kon
    koff = p.koff
    keD = p.keD
    keDR = p.keDR
    keR = p.keR
    ksyn = p.ksyn
    Q = p.Q
    Vc = p.Vc
    Vp = p.Vp
    ka = p.ka
    ka1 = p.ka1()

    # Basic parameter validation
    if p.ka0() <= 0 * (1 / p.t_unit):
        raise ValueError("ka must be greater than ka1 (F must be in (0,1))")

    def rhs_user(A: np.ndarray, t: float, u_t: np.ndarray) -> Any:
        # Enforce non-negativity in state for physical robustness
        M = np.maximum(np.asarray(A, dtype=float).reshape(-1), 0.0) * p.A_unit
        if M.size != 5:
            raise ValueError(f"Expected 5 states, got {M.size}")
        MD, MR, MDR, MDP, MDD = M

        # Interpret input as u_unit
        u0 = float(np.asarray(u_t).reshape(-1)[0]) * p.u_unit

        # Absorption from depot into central
        uM_t = ka1*MDD

        d = np.empty(5, dtype=object)
        d[0] = (-kon/Vc*MD*MR + koff*MDR - keD*MD + uM_t - Q*(MD/Vc - MDP/Vp)).to( p.A_unit/p.t_unit)
        d[1] = (-kon/Vc*MD*MR + koff*MDR + Vc*ksyn - keR*MR).to(p.A_unit/p.t_unit)
        d[2] = (kon/Vc*MD*MR - koff*MDR - keDR*MDR).to(p.A_unit/p.t_unit)
        d[3] = (Q*(MD/Vc - MDP/Vp)).to(p.A_unit/p.t_unit)
        d[4] = (-ka*MDD + u0).to(p.A_unit/p.t_unit)
        return d.reshape(-1)

    meta = dict(
        model="StraubeTMDD",
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        V_unit=p.V_unit,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
    )
    return rhs_user, meta


def make_model(params: Optional[StraubeTMDDParams] = None) -> NonLinModel:
    p = nominal_params() if params is None else params
    return NonLinModel(
        name="StraubeTMDD",
        params=p,
        builder=build_rhs,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
    )

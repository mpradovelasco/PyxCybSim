"""Straube (Omalizumab / IgE) TMDD model.

This module provides two *compatible* representations of the same system:

1) A full non-linear RHS model (``NonLinModel``) for reference / validation.
2) A **hybrid** decomposition

       dA/dt = K A + B u(t) + g(A,t,u)

   where ``(K,B)`` capture all linear / affine parts (distribution, elimination,
   turnover, depot absorption, dissociation) and ``g`` contains the TMDD
   association term (with receptor synthesis represented as a constant input).

The hybrid form is designed to be simulated efficiently with the split-ZOH
engine (operator splitting): exact linear propagation + explicit NL correction.

This module is model-specific and intended to be user-editable:
- parameter definitions (with pint quantities),
- state/input naming,
- construction of the RHS function in *amount* coordinates.

Generic non-linear infrastructure (parameter update + simulation + managers)
lives in ``models_py.nolinmodels`` and ``scenarios.engines.simulation_manager_nl``.

Hybrid infrastructure lives in ``models_py.hybridmodels`` and
``scenarios.engines.simulation_manager_split``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Tuple

import numpy as np

from pkmetrics.ownSetting.units import ureg
from pkmetrics.models_py.hybridmodels import HybridLinNLModel, NonlinearTerm
from pkmetrics.models_py.linmodels import LinMatrices
from pkmetrics.models_py.nolinmodels import NonLinModel


@dataclass(frozen=True)
class StraubeTMDDParams:
    """Nominal parameters for Straube TMDD model (Omalizumab/IgE).

    States (extended, 5):
      1) MD   : drug amount in central (mol)
      2) MR   : target amount in central (mol)
      3) MDR  : complex amount in central (mol)
      4) MDP  : drug amount in peripheral (mol)
      5) Depot: drug amount in depot (mol)

    Input:
      u_depot(t): molar input rate into depot (mol / t_unit)

    Hybrid inputs (split engine):
      u_depot(t): molar input rate into depot (mol / t_unit)
      u_synR(t): receptor synthesis rate into MR (mol / t_unit)
                (typically u_synR(t) ≡ ksyn_amt = ksyn * Vc)
    """

    # Physico-chemical properties (must be dataclass fields if you want them overrideable)
    MWD: Any = 149000.0 * ureg.g / ureg.mol
    MWR: Any = 190000.0 * ureg.g / ureg.mol
    MWDR: Any = (149000.0 + 190000.0) * ureg.g / ureg.mol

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
    input_names_hybrid: Tuple[str, ...] = ("u_depot", "u_synR")

    def ka1(self):
        return (self.F * self.ka).to(1 / self.t_unit)

    def ka0(self):
        return (self.ka - (self.F * self.ka)).to(1 / self.t_unit)

    def Rb(self):
        # Baseline receptor concentration (nM)
        return (self.ksyn / self.keR).to(ureg.nM)


def nominal_params() -> StraubeTMDDParams:
    return StraubeTMDDParams()


def build_rhs(p: StraubeTMDDParams) -> Tuple[Callable[[np.ndarray, float, np.ndarray], np.ndarray], Dict[str, Any]]:
    """Bind parameters and return ``rhs_user`` plus metadata.

    The returned RHS follows the signature expected by ``models_py.nolinmodels.make_rhs``:
        rhs_user(A, t, u_t) -> float ndarray of derivatives

    Conventions:
    - A is float (magnitudes) in p.A_unit
    - t is float in p.t_unit
    - u_t[0] is float (magnitude) in p.u_unit

    Implementation detail:
    - This RHS is *float-only* (no pint.Quantity and no dtype=object), for performance.
    """

    # Validate split
    if p.ka0() <= 0 * (1 / p.t_unit):
        raise ValueError("ka must be greater than ka1 (F must be in (0,1))")

    # --- Precompute magnitudes in consistent bases ---
    # Volumes
    Vc = float(p.Vc.to(p.V_unit).magnitude)
    Vp = float(p.Vp.to(p.V_unit).magnitude)

    # Flows
    Q = float(p.Q.to(p.V_unit / p.t_unit).magnitude)

    # Rates (1/t)
    koff = float(p.koff.to(1 / p.t_unit).magnitude)
    keD = float(p.keD.to(1 / p.t_unit).magnitude)
    keDR = float(p.keDR.to(1 / p.t_unit).magnitude)
    keR = float(p.keR.to(1 / p.t_unit).magnitude)
    ka = float(p.ka.to(1 / p.t_unit).magnitude)
    ka1 = float(p.ka1().to(1 / p.t_unit).magnitude)

    # Association constant: convert to L/(mol*t)
    kon = float(p.kon.to(p.V_unit / p.A_unit / p.t_unit).magnitude)

    # Production: ksyn is concentration/time, multiply by Vc to get amount/time
    ksyn_amt = float((p.ksyn * p.Vc).to(p.A_unit / p.t_unit).magnitude)

    def rhs_user(A: np.ndarray, t: float, u_t: np.ndarray) -> np.ndarray:
        M = np.maximum(np.asarray(A, dtype=float).reshape(-1), 0.0)
        if M.size != 5:
            raise ValueError(f"Expected 5 states, got {M.size}")

        MD, MR, MDR, MDP, MDD = M

        # Input (molar rate into depot)
        u0 = float(np.asarray(u_t).reshape(-1)[0])

        # Absorption from depot into central
        uM_t = ka1 * MDD

        dMD = -kon / Vc * MD * MR + koff * MDR - keD * MD + uM_t - Q * (MD / Vc - MDP / Vp)
        dMR = -kon / Vc * MD * MR + koff * MDR + ksyn_amt - keR * MR
        dMDR = kon / Vc * MD * MR - koff * MDR - keDR * MDR
        dMDP = Q * (MD / Vc - MDP / Vp)
        dMDD = -ka * MDD + u0

        return np.array([dMD, dMR, dMDR, dMDP, dMDD], dtype=float)

    meta = dict(
        model="StraubeTMDD",
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        V_unit=p.V_unit,
        state_names=p.state_names_ext,
        input_names=p.input_names_hybrid,
        ksyn_amt=ksyn_amt,  # amount/time; typical constant value for u_synR
    )

    return rhs_user, meta


def make_model(params: Optional[StraubeTMDDParams] = None) -> NonLinModel:
    p = nominal_params() if params is None else params
    return NonLinModel(
        name="StraubeTMDD",
        params=p,
        builder=build_rhs,
        state_names=p.state_names_ext,
        input_names=p.input_names_hybrid,
    )


def build_hybrid(p: StraubeTMDDParams) -> Tuple[LinMatrices, NonlinearTerm]:
    """Build (K,B) and additive term g for the hybrid split-ZOH engine.

    State order (extended, 5)
    ------------------------
    1) MD    : drug amount in central (mol)
    2) MR    : target amount in central (mol)
    3) MDR   : complex amount in central (mol)
    4) MDP   : drug amount in peripheral (mol)
    5) Depot : drug amount in depot (mol)

    Input
    -----
    u_depot(t): molar input rate into depot (mol / t_unit), injected as B[4,0] = 1.
    u_synR(t): receptor synthesis rate into MR (mol / t_unit), injected as B[1,1] = 1.
              Typically constant: u_synR(t) ≡ ksyn_amt = ksyn * Vc.

    Decomposition
    -------------
    Linear part includes:
    - distribution between MD and MDP,
    - elimination of MD and MDR,
    - dissociation (koff) contributions,
    - receptor turnover *linear* part (-keR*MR),
    - depot absorption (-ka*Depot) and transfer ka1*Depot -> MD.

    The additive term g includes:
    - association TMDD term (kon/Vc * MD * MR) with signs (-,-,+).

    Affine receptor synthesis is represented as a *constant input* u_synR(t),
    injected into MR through B[1,1] = 1.

    Notes
    -----
    All computations are float-only magnitudes in the bases (t_unit, A_unit, V_unit).
    """

    # --- Guardrails ---
    if p.ka0() <= 0 * (1 / p.t_unit):
        raise ValueError("ka must be greater than ka1 (F must be in (0,1))")

    # --- Precompute magnitudes in consistent bases ---
    # Volumes
    Vc = float(p.Vc.to(p.V_unit).magnitude)
    Vp = float(p.Vp.to(p.V_unit).magnitude)

    # Flow
    Q = float(p.Q.to(p.V_unit / p.t_unit).magnitude)

    # Rates (1/t)
    koff = float(p.koff.to(1 / p.t_unit).magnitude)
    keD = float(p.keD.to(1 / p.t_unit).magnitude)
    keDR = float(p.keDR.to(1 / p.t_unit).magnitude)
    keR = float(p.keR.to(1 / p.t_unit).magnitude)
    ka = float(p.ka.to(1 / p.t_unit).magnitude)
    ka1 = float(p.ka1().to(1 / p.t_unit).magnitude)

    # Association constant: convert to L/(mol*t)
    kon = float(p.kon.to(p.V_unit / p.A_unit / p.t_unit).magnitude)

    # Production: ksyn is concentration/time, multiply by Vc to get amount/time
    ksyn_amt = float((p.ksyn * p.Vc).to(p.A_unit / p.t_unit).magnitude)

    # --- Build K (5x5) and B (5x2) ---
    # Inputs: u = [u_depot, u_synR]^T (both in amount/time units)
    n = 5
    K = np.zeros((n, n), dtype=float)
    B = np.zeros((n, 2), dtype=float)
    B[4, 0] = 1.0  # u_depot -> Depot
    B[1, 1] = 1.0  # u_synR -> MR (receptor synthesis as constant input)

    # Distribution couplings in amount coordinates
    k_MD_to = Q / Vc
    k_MDP_to = Q / Vp

    # dMD = ... - (Q/Vc)*MD + (Q/Vp)*MDP
    K[0, 0] += -(keD + k_MD_to)
    K[0, 3] += +k_MDP_to
    # dMD receives ka1 * Depot
    K[0, 4] += +ka1
    # dMD receives +koff * MDR
    K[0, 2] += +koff

    # dMR = ... -keR*MR + koff*MDR + ksyn_amt (in g)
    K[1, 1] += -keR
    K[1, 2] += +koff

    # dMDR = ... -(koff+keDR)*MDR
    K[2, 2] += -(koff + keDR)

    # dMDP = +(Q/Vc)*MD - (Q/Vp)*MDP
    K[3, 0] += +k_MD_to
    K[3, 3] += -k_MDP_to

    # dDepot = -ka*Depot + u
    K[4, 4] += -ka

    def g(A: np.ndarray, t: float, u_t: np.ndarray) -> np.ndarray:
        """Additive correction term for TMDD association."""

        M = np.maximum(np.asarray(A, dtype=float).reshape(-1), 0.0)
        if M.size != 5:
            raise ValueError(f"Expected 5 states, got {M.size}")

        MD, MR, _MDR, _MDP, _Depot = M
        assoc = (kon / Vc) * MD * MR

        # Only association lives here. Receptor synthesis is handled by the
        # linear input u_synR(t) through B[1,1] = 1.
        return np.array(
            [
                -assoc,  # MD
                -assoc,  # MR
                +assoc,  # MDR
                0.0,  # MDP
                0.0,  # Depot
            ],
            dtype=float,
        )

    meta = dict(
        model="StraubeTMDD",
        variant="hybrid",
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        V_unit=p.V_unit,
        state_names=p.state_names_ext,
        input_names=p.input_names_hybrid,
        ksyn_amt=ksyn_amt,  # amount/time; typical constant value for u_synR
    )

    return LinMatrices(K=K, B=B, meta=meta), g


def make_model_hybrid(params: Optional[StraubeTMDDParams] = None) -> HybridLinNLModel:
    """Factory returning the hybrid split-ZOH representation of Straube TMDD."""

    p = nominal_params() if params is None else params
    return HybridLinNLModel(
        name="StraubeTMDD",
        params=p,
        builder=build_hybrid,
        state_names=p.state_names_ext,
        input_names=p.input_names_hybrid,
    )

"""
Straube (Omalizumab / IgE) LTI model (core + depot extension).

This module is model-specific and intended to be user-editable:
- parameter definitions (with pint quantities),
- state/input naming,
- construction of continuous-time matrices K, B (and optional observer matrices C).

The generic linear-model infrastructure (simulation, parameter update, discretization) lives in `models_py.linmodels`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple, Optional
import numpy as np

from pkmetrics.ownsetting.units import ureg, magnitude_in
from pkmetrics.models_py.lin3cmp import build_K_from_rates, extend_with_depot
from pkmetrics.models_py.linoperators import is_hurwitz
from pkmetrics.models_py.linmodels import LinMatrices, LinModel


@dataclass
class StraubeLTIParams:
    # --- Kinetic parameters (nominal) ---
    kon: any = 1.01 / ureg.nM / ureg.d
    koff: any = 1.98 / ureg.d
    keD: any = 0.10 / ureg.d
    keDR: any = 0.167 / ureg.d
    Rb: any = 1.1 * ureg.nM
    # --- Structural / distribution parameters ---
    Vc: any = 1.34 * ureg.L
    Vp: any = 4.41 * ureg.L
    Q: any = 4.3 * ureg.L / ureg.d
    # Depot absorption split
    ka: any = 0.31 / ureg.d
    F: float = 0.42  # ka1 = F * ka ; ka0 = ka - ka1
    # Molecular weights (optional; used in post-processing in notebooks)
    MWD: any = 149000.0 * ureg.g / ureg.mol
    MWR: any = 190000.0 * ureg.g / ureg.mol

    # --- Time/amount base units used by the linear infrastructure ---
    # K and B will be built in these bases (magnitudes).
    t_unit: any = ureg.h
    A_unit: any = ureg.mg
    u_unit: any = A_unit / t_unit
    V_unit: any = ureg.L
     # --- NEW: explicit core/extended metadata ---
    n_core: int = 3
    n_ext: int = 4
    # Core states: no depot
    state_names_core: Tuple[str, ...] = ("D_c", "DR_c", "D_p")
    # Extended states: with depot
    state_names_ext: Tuple[str, ...] = ("D_c", "DR_c", "D_p", "Depot")
    # Input semantics (important because Bcore and Bext inject in different states)
    input_names_core: Tuple[str, ...] = ("u_central",)  # Bcore[0,0] = 1
    input_names_ext: Tuple[str, ...] = ("u_depot",)     # Bext[3,0]  = 1

    # Methods for parameters that depend on others
    def ka1(self):
        return (self.F*self.ka).to(1 / self.t_unit)
    def ka0(self):
        return (self.ka - (self.F*self.ka)).to(1 / self.t_unit)


def nominal_params() -> StraubeLTIParams:
    """Return a fresh instance with nominal values."""
    return StraubeLTIParams()


def build_matrices(p: StraubeLTIParams) -> LinMatrices:
    """
    Build continuous-time matrices for the LTI model in magnitude form.

    States (core 3):
      1) D_c  : free drug in central
      2) DR_c : complex in central
      3) D_p  : free drug in peripheral
    Extended states (4):
      4) Depot: SC depot (absorbing into core)
    Dynamics convention:
      dA/dt = K A + B u(t)
    Input semantics:
      - Extended system: u(t) is the rate into the Depot state (Bext[3,0] = 1).
      - Core system:     u(t) is the rate into the Central state (Bcore[0,0] = 1).
    Notes: 
      Working units are extracted from dataclass of straube.
    """
    # Convert rates to 1/t_unit
    rates = dict(
        k10=p.keD.to(1/p.t_unit),
        k20=p.keDR.to(1/p.t_unit),
        k12=(p.kon*p.Rb).to(1/p.t_unit),
        k21=p.koff.to(1/p.t_unit),
        k13=(p.Q/p.Vc).to(1/p.t_unit),
        k31=(p.Q/p.Vp).to(1/p.t_unit),
    )
    # Core K (3x3) in magnitude
    Kcore = build_K_from_rates(rates)
    if not is_hurwitz(Kcore):
        raise ValueError("Kcore is not Hurwitz (unstable LTI system)")
    # Core B: (3,1) injection into central would be Bcore[0,0]=1.
    Bcore = np.zeros((p.n_core, 1), dtype=float)
    Bcore[0, 0] = 1.0
    # Extend with depot (4x4)
    Kext = extend_with_depot(Kcore, ka1=p.ka1(), ka0=p.ka0())
    Bext = np.zeros((p.n_ext, 1), dtype=float)
    Bext[3, 0] = 1.0  # input goes into depot state
    # Optional observers (C matrices) for later post-processing:
    # Provide several C so the user can compute different observables easily.
    invVc = 1.0/magnitude_in(p.Vc, p.V_unit)
    invVp = 1.0/magnitude_in(p.Vp, p.V_unit)
    # Core observers (shape 1x3)
    Cs_core: Dict[str, np.ndarray] = {
        "D_c": np.array([[invVc, 0.0, 0.0]], dtype=float),
        "DR_c": np.array([[0.0, invVc, 0.0]], dtype=float),
        "D_p": np.array([[0.0, 0.0, invVp]], dtype=float),
        "A_c_total": np.array([[1.0, 1.0, 0.0]], dtype=float),
    }
    # Extended observers (shape 1x4)
    Cs_ext: Dict[str, np.ndarray] = {
        "D_c": np.array([[invVc, 0.0, 0.0, 0.0]], dtype=float),
        "DR_c": np.array([[0.0, invVc, 0.0, 0.0]], dtype=float),
        "D_p": np.array([[0.0, 0.0, invVp, 0.0]], dtype=float),
        "Depot": np.array([[0.0, 0.0, 0.0, 1.0]], dtype=float),
        "A_c_total": np.array([[1.0, 1.0, 0.0, 0.0]], dtype=float),
    }
    # Meta information and main matrices
    # core field must exist always, but not the extended field.
    meta = dict(
        model="StraubeLTI",
        variant="extended",
        core=dict(
            K=Kcore,
            B=Bcore,
            Cs=Cs_core,
            state_names=p.state_names_core,
            input_names=p.input_names_core,
        ),
        Cs=Cs_ext,
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        V_unit=p.V_unit,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
    )
    return LinMatrices(K=Kext, B=Bext, meta=meta)

def make_model(
    params: Optional[StraubeLTIParams] = None,
) -> LinModel:
    """
    Factory returning a LinModel wrapper suitable for batch/parallel execution.

    Parameters
    ----------
    params
        Parameter dataclass. If None, nominal_params() is used.
    Notes
    ------
    Make model always build the "extended" or full version of the model.
    """
    p = nominal_params() if params is None else params

    return LinModel(
        name="StraubeLTI",
        params=p,
        builder=build_matrices,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
    )


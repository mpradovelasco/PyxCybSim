"""Straube (Omalizumab / IgE) LTI model with Zhao-inspired presystemic lymphatic transit.

This module defines a *new* structural LTI model, distinct from ``straubeLTI.py``.
It keeps the Straube linear systemic block and replaces the simple depot->central
absorption by a richer presystemic block inspired by Zhao et al. (2013):

    simplified preset:
        Depot -> Lymph -> Central

    zhao_skin_vascular preset:
        Depot -> Lymph -> Central
          +-------> Central

Core vs extended realizations
-----------------------------
- Core (4 states): systemic Straube block + presystemic lymphatic transit
- Extended (5 states): core + depot

The fifth state (``Depot``) is the only purely extravascular extension. The
presystemic lymphatic transit state (``Lymph``) is considered part of the core
by design, so that structural analyses on the core can explicitly include the
presystemic transit dynamics.

Design choice
-------------
The systemic Straube linear block is preserved exactly:
- D_c   : free drug in central
- DR_c  : complex in central
- D_p   : free drug in peripheral

The Zhao-inspired absorption block is represented in a reduced linear form:
- Lymph : presystemic transit / lymphatic compartment
- Depot : injection site

The model defines a nominal parameter set intended to preserve the kinetic scale
and systemic behavior of the original Straube LTI formulation, while introducing
a physiologically motivated pre-systemic absorption structure. In addition,
optional absorption presets are provided to reproduce scenarios inspired by Zhao
et al. (2013), where the relative contributions of lymphatic and direct vascular
uptake are adjusted according to experimental or mechanistic considerations.
These presets modify only the pre-systemic parameters (e.g., absorption rates
and fractions) without altering the underlying systemic dynamics, ensuring that
comparisons across configurations remain structurally consistent.

This is a *lumped* model. It does not attempt to reproduce the full PBPK
endothelial/interstitial structure of Zhao et al.; instead, it captures the two
structural absorption motifs relevant here:

1) a dominant lymphatic presystemic route with optional loss during transit;
2) an optional small direct vascular route from depot to central.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Dict, Literal, Optional, Tuple

import numpy as np

from core.models_py.linmodels import LinMatrices, LinModel, as_float_matrix
from core.models_py.linoperators import is_hurwitz
from core.ownSetting.units import magnitude_in, ureg


PresetName = Literal["simplified", "zhao_skin_vascular"]


def _rate_float(x: Any, t_unit: Any) -> float:
    """Return the magnitude of a rate-like quantity in the canonical unit 1/t_unit."""
    return float(magnitude_in(x, 1 / t_unit))


@dataclass(frozen=True)
class StraubeLTILymphParams:
    # ------------------------------------------------------------------
    # Systemic Straube block (unchanged from straubeLTI.py)
    # ------------------------------------------------------------------
    kon: Any = 1.01 / ureg.nM / ureg.d
    koff: Any = 1.98 / ureg.d
    keD: Any = 0.10 / ureg.d
    keDR: Any = 0.167 / ureg.d
    Rb: Any = 1.1 * ureg.nM

    Vc: Any = 1.34 * ureg.L
    Vp: Any = 4.41 * ureg.L
    Q: Any = 4.3 * ureg.L / ureg.d

    # ------------------------------------------------------------------
    # Zhao-inspired absorption block
    # ------------------------------------------------------------------
    # Depot depletion rate. We retain the nominal Straube depot time scale so
    # the new model remains close to the original in terms of macroscopic SC
    # entry kinetics, while the additional lymphatic state refines the pathway.
    ka: Any = 0.31 / ureg.d

    # Survival fraction through the lymphatic transit compartment in the reduced
    # Zhao-like scheme:
    #   F_lymph = k_LC / (k_LC + k_L0)
    # Nominal value 0.62 is taken from Zhao's omalizumab case.
    F_lymph: float = 0.62

    # Transit time from lymphatic compartment to systemic circulation.
    # Zhao discusses a short lymph->blood transit of roughly 2-3 hours.
    tau_lymph: Any = 2.5 * ureg.h

    # Optional direct vascular fraction of depot outflow.
    # 0.0     -> simplified dominant-lymphatic route
    # 0.00102 -> Zhao physiological skin-like estimate (~0.102%)
    f_vascular: float = 0.0

    # Metadata constants from Zhao's reported physiological interpretation.
    zhao_skin_endothelial_fraction: float = 0.00102
    zhao_sc_bioavailability: float = 0.62

    # Molecular weights (kept for continuity with the Straube family)
    MWD: Any = 149000.0 * ureg.g / ureg.mol
    MWR: Any = 190000.0 * ureg.g / ureg.mol

    # ------------------------------------------------------------------
    # Time/amount base units used by the linear infrastructure
    # ------------------------------------------------------------------
    t_unit: Any = ureg.h
    A_unit: Any = ureg.mg
    u_unit: Any = A_unit / t_unit
    V_unit: Any = ureg.L

    # ------------------------------------------------------------------
    # Model dimensions and names
    # ------------------------------------------------------------------
    n_core: int = 4
    n_ext: int = 5

    # Core includes the presystemic lymphatic state by design.
    state_names_core: Tuple[str, ...] = ("D_c", "DR_c", "D_p", "Lymph")
    state_names_ext: Tuple[str, ...] = ("D_c", "DR_c", "D_p", "Lymph", "Depot")

    # Input semantics:
    # - core: central/systemic input
    # - extended: depot/presystemic input
    input_names_core: Tuple[str, ...] = ("u_central",)
    input_names_ext: Tuple[str, ...] = ("u_lymph",)

    # ------------------------------
    # Presystemic helper rates
    # ------------------------------
    def depot_to_central(self):
        return ((self.f_vascular * self.ka)).to(1 / self.t_unit)

    def depot_to_lymph(self):
        return (((1.0 - self.f_vascular) * self.ka)).to(1 / self.t_unit)

    def lymph_to_central(self):
        return (1.0 / self.tau_lymph).to(1 / self.t_unit)

    def lymph_loss(self):
        # Zhao simplified relation:
        #   F_lymph = k_LC / (k_LC + k_L0)
        # => k_L0 = k_LC * (1/F_lymph - 1)
        k_lc = self.lymph_to_central()
        return ((((1.0 / self.F_lymph) - 1.0) * k_lc)).to(1 / self.t_unit)

    def lymph_total_out(self):
        return (self.lymph_to_central() + self.lymph_loss()).to(1 / self.t_unit)


# ----------------------------------------------------------------------
# Public helpers
# ----------------------------------------------------------------------

def nominal_params() -> StraubeLTILymphParams:
    """Return a fresh parameter set for the simplified nominal lymph model."""
    return StraubeLTILymphParams()


def with_absorption_preset(
    params: StraubeLTILymphParams,
    preset: PresetName,
) -> StraubeLTILymphParams:
    """Return a copy of ``params`` with a named absorption preset applied.

    Presets
    -------
    simplified
        Dominant lymphatic route only:
            Depot -> Lymph -> Central
        with Zhao-like nominal lymphatic bioavailability.

    zhao_skin_vascular
        Same as ``simplified`` but adds the tiny direct vascular route inspired
        by Zhao's physiological skin estimate (~0.102% of initial uptake).
    """
    if preset == "simplified":
        return replace(
            params,
            F_lymph=float(params.zhao_sc_bioavailability),
            f_vascular=0.0,
        )
    if preset == "zhao_skin_vascular":
        return replace(
            params,
            F_lymph=float(params.zhao_sc_bioavailability),
            f_vascular=float(params.zhao_skin_endothelial_fraction),
        )
    raise ValueError(f"Unknown absorption preset: {preset!r}")


# ----------------------------------------------------------------------
# Internal validation
# ----------------------------------------------------------------------

def _validate_params(p: StraubeLTILymphParams) -> None:
    if not (0.0 < float(p.F_lymph) <= 1.0):
        raise ValueError(f"F_lymph must satisfy 0 < F_lymph <= 1; got {p.F_lymph!r}")
    if not (0.0 <= float(p.f_vascular) < 1.0):
        raise ValueError(f"f_vascular must satisfy 0 <= f_vascular < 1; got {p.f_vascular!r}")

    ka = p.ka.to(1 / p.t_unit)
    tau = p.tau_lymph.to(p.t_unit)
    if float(ka.magnitude) <= 0.0:
        raise ValueError("ka must be > 0")
    if float(tau.magnitude) <= 0.0:
        raise ValueError("tau_lymph must be > 0")

    if _rate_float(p.depot_to_central(), p.t_unit) < 0.0:
        raise ValueError("Derived depot_to_central is negative")
    if _rate_float(p.depot_to_lymph(), p.t_unit) <= 0.0:
        raise ValueError("Derived depot_to_lymph must be > 0")
    if _rate_float(p.lymph_to_central(), p.t_unit) <= 0.0:
        raise ValueError("Derived lymph_to_central must be > 0")
    if _rate_float(p.lymph_loss(), p.t_unit) < 0.0:
        raise ValueError("Derived lymph_loss must be >= 0")


# ----------------------------------------------------------------------
# Matrix builder
# ----------------------------------------------------------------------

def build_matrices(p: StraubeLTILymphParams) -> LinMatrices:
    """Build continuous-time matrices in magnitude form.

    States (core 4)
    ---------------
    1) D_c   : free drug in central
    2) DR_c  : complex in central
    3) D_p   : free drug in peripheral
    4) Lymph : presystemic lymphatic transit compartment

    States (extended 5)
    -------------------
    5) Depot : injection-site depot

    Dynamics convention
    -------------------
    ``dA/dt = K A + B u(t)`` with the PyxCybSim convention
    (column = origin, row = destination).

    Core realization
    ----------------
    The core retains the full presystemic lymphatic state so structural metrics
    can be studied on:
        (D_c, DR_c, D_p, Lymph)

    Input semantics:
        u_central -> D_c

    Extended realization
    --------------------
    The extended system adds only the depot and routes its autonomous outflow
    according to:

        Depot --ka*(1-f_vascular)--> Lymph
        Depot --ka*f_vascular------> Central

    Input semantics:
        u_lymph -> Lymph

    The depot state is intended for EV dose initialization/state jumps. The
    explicit extended input matrix represents the effective non-central route
    used for route-dependent matrix metrics, not a direct input into Depot.
    """
    _validate_params(p)

    # ------------------------------
    # Canonical numerical rates (all in 1 / p.t_unit)
    # ------------------------------
    k10 = _rate_float(p.keD, p.t_unit)
    k20 = _rate_float(p.keDR, p.t_unit)
    k12 = _rate_float(p.kon * p.Rb, p.t_unit)
    k21 = _rate_float(p.koff, p.t_unit)
    k13 = _rate_float(p.Q / p.Vc, p.t_unit)
    k31 = _rate_float(p.Q / p.Vp, p.t_unit)

    k_lc = _rate_float(p.lymph_to_central(), p.t_unit)
    k_l0 = _rate_float(p.lymph_loss(), p.t_unit)
    k_dl = _rate_float(p.depot_to_lymph(), p.t_unit)
    k_dc = _rate_float(p.depot_to_central(), p.t_unit)
    ka_total = _rate_float(p.ka, p.t_unit)

    # ------------------------------
    # Core (4x4): systemic Straube block plus lymphatic transit
    # ------------------------------
    # Lymph is part of the core by design. Therefore the core matrix is
    # constructed directly as a 4-state realization rather than defining a
    # separate three-state subsystem.
    Kcore = np.array(
        [
            [-(k10 + k12 + k13), +k21, +k31, +k_lc],
            [+k12, -(k20 + k21), 0.0, 0.0],
            [+k13, 0.0, -k31, 0.0],
            [0.0, 0.0, 0.0, -(k_lc + k_l0)],
        ],
        dtype=float,
    )
    Kcore = as_float_matrix(Kcore, name="Kcore")

    if not is_hurwitz(Kcore):
        raise ValueError("Kcore is not Hurwitz (unstable LTI system)")

    Bcore = np.zeros((p.n_core, 1), dtype=float)
    Bcore[0, 0] = 1.0  # u_central -> D_c for IV/core-system use

    # ------------------------------
    # Extended (5x5): add depot
    # ------------------------------
    Kext = np.zeros((p.n_ext, p.n_ext), dtype=float)
    Kext[: p.n_core, : p.n_core] = Kcore
    Kext[0, 4] = +k_dc                  # Depot -> Central (optional)
    Kext[3, 4] = +k_dl                  # Depot -> Lymph
    Kext[4, 4] = -ka_total              # total depot depletion

    if not is_hurwitz(Kext):
        raise ValueError("Kext is not Hurwitz (unstable LTI system)")

    Bext = np.zeros((p.n_ext, 1), dtype=float)
    Bext[3, 0] = 1.0  # u_lymph -> Lymph (route-dependent non-central input)

    # ------------------------------
    # Observers / metadata
    # ------------------------------
    invVc = 1.0 / float(magnitude_in(p.Vc, p.V_unit))
    invVp = 1.0 / float(magnitude_in(p.Vp, p.V_unit))

    Cs_core: Dict[str, np.ndarray] = {
        "D_c": np.array([[invVc, 0.0, 0.0, 0.0]], dtype=float),
        "DR_c": np.array([[0.0, invVc, 0.0, 0.0]], dtype=float),
        "D_p": np.array([[0.0, 0.0, invVp, 0.0]], dtype=float),
        "A_lymph": np.array([[0.0, 0.0, 0.0, 1.0]], dtype=float),
        "Lymph": np.array([[0.0, 0.0, 0.0, 1.0]], dtype=float),   # backward-compatible alias
        "A_c_total": np.array([[1.0, 1.0, 0.0, 0.0]], dtype=float),
        "A_systemic_total": np.array([[1.0, 1.0, 1.0, 0.0]], dtype=float),
    }

    Cs_ext: Dict[str, np.ndarray] = {
        "D_c": np.array([[invVc, 0.0, 0.0, 0.0, 0.0]], dtype=float),
        "DR_c": np.array([[0.0, invVc, 0.0, 0.0, 0.0]], dtype=float),
        "D_p": np.array([[0.0, 0.0, invVp, 0.0, 0.0]], dtype=float),
        "A_lymph": np.array([[0.0, 0.0, 0.0, 1.0, 0.0]], dtype=float),
        "Lymph": np.array([[0.0, 0.0, 0.0, 1.0, 0.0]], dtype=float),  # backward-compatible alias
        "A_depot": np.array([[0.0, 0.0, 0.0, 0.0, 1.0]], dtype=float),
        "Depot": np.array([[0.0, 0.0, 0.0, 0.0, 1.0]], dtype=float),  # backward-compatible alias
        "A_c_total": np.array([[1.0, 1.0, 0.0, 0.0, 0.0]], dtype=float),
        "A_systemic_total": np.array([[1.0, 1.0, 1.0, 0.0, 0.0]], dtype=float),
    }

    meta = dict(
        model="StraubeLTILymph",
        variant="extended",
        absorption_scheme=(
            "depot_to_lymph_to_central"
            if float(p.f_vascular) == 0.0
            else "depot_to_lymph_to_central_plus_direct_vascular"
        ),
        absorption_params=dict(
            ka_total=ka_total,
            depot_to_lymph=k_dl,
            depot_to_central=k_dc,
            lymph_to_central=k_lc,
            lymph_loss=k_l0,
            F_lymph=float(p.F_lymph),
            tau_lymph=float(magnitude_in(p.tau_lymph, p.t_unit)),
            f_vascular=float(p.f_vascular),
        ),
        core=dict(
            K=Kcore,
            B=Bcore,
            Cs=Cs_core,
            state_names=p.state_names_core,
            input_names=p.input_names_core,
            input_semantics="u_central is a rate into D_c (systemic central compartment)",
        ),
        Cs=Cs_ext,
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        V_unit=p.V_unit,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
        input_semantics="u_lymph is a rate into Lymph (effective non-central route); Depot dosing uses initial conditions or state jumps",
    )

    return LinMatrices(K=Kext, B=Bext, meta=meta)


def make_model(params: Optional[StraubeLTILymphParams] = None) -> LinModel:
    """Return a ``LinModel`` wrapper for the Zhao-inspired Straube LTI lymph model."""
    p = nominal_params() if params is None else params
    return LinModel(
        name="StraubeLTILymph",
        params=p,
        builder=build_matrices,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
    )
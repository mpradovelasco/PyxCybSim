"""models_py.models.straube_tmdd

Straube Omalizumab TMDD model (nonlinear) and its LTI surrogate.

This module consolidates code that previously lived in:

- experiments/Vdis_flipflopStraube.ipynb  (nonlinear TMDD)
- experiments/Vdis_flipflopLTIStraube.ipynb (LTI surrogate)

so that experiments can be implemented as plain scripts.

Conventions
-----------
- Nonlinear RHS uses *molar* states (mol) to follow the original notebook:

    x = [MD, MR, MDR, MDP, MDD]

  where
    MD  : free drug in central (mol)
    MR  : free receptor (IgE) in central (mol)
    MDR : complex in central (mol)
    MDP : free drug in peripheral (mol)
    MDD : drug in depot (mol)

- The LTI surrogate uses *mass* states (mg) and three core compartments:

    x_core = [AD, ADR, ADP]  (mg)

  and an optional depot as an extra state for EV.

- Units are handled with pint (ownSetting.units.ureg). Internally, engines
  typically work with magnitudes (float arrays) in hours/L/mg.

Notes
-----
- For EV in the nonlinear model, the depot is represented explicitly by MDD and
  the system is driven by ka/ka1 via the uM_t = ka1*MDD term.
- For IV in the nonlinear model, we use an RHS without depot and represent the
  bolus by setting initial MD.

The functions here are intentionally small and explicit. Higher level handling
(dose regimens, sampling, outputs) is implemented in scenarios.engines.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Tuple
import numpy as np

from ownSetting.units import ureg, magnitude_in
# Adapter interface (model-agnostic contract)
from models_py.interfaces import LTISystemSpec, NLDynamicSpec, ObservableDef


# -----------------------------------------------------------------------------
# Nominal parameter set (Straube 2025 as used in the notebooks)
# -----------------------------------------------------------------------------

@dataclass(frozen=True)
class StraubeParams:
    # Binding / turnover
    kon: Any = 1.01 / ureg.nM / ureg.d
    koff: Any = 1.98 / ureg.d
    keD: Any = 0.10 / ureg.d
    keDR: Any = 0.167 / ureg.d
    keR: Any = 0.90 / ureg.d
    ksyn: Any = 0.99 * ureg.nM / ureg.d
    # Baseline receptor concentration
    Rb: Any = 1.1 * ureg.nM
    # Distribution
    Vc: Any = 1.34 * ureg.L
    Vp: Any = 4.41 * ureg.L
    Q: Any = 4.3 * ureg.L / ureg.d
    # Absorption
    ka: Any = 0.31 / ureg.d
    F: float = 0.42  # fraction feeding central from depot (ka1 = F*ka)
    # Molecular weights
    MWD: Any = 149000.0 * ureg.g / ureg.mol
    MWR: Any = 190000.0 * ureg.g / ureg.mol

    @property
    def MWDR(self):
        return self.MWD + self.MWR


def _to_per_hour(q) -> float:
    """Convert a rate quantity to 1/hour magnitude."""
    return float(magnitude_in(q, 1 / ureg.h))


# -----------------------------------------------------------------------------
# Nonlinear RHS (molar) as in Vdis_flipflopStraube.ipynb
# -----------------------------------------------------------------------------

def rhs_straube_ev_molar(
    A: np.ndarray,
    t_h: float,
    u_t: np.ndarray,
    *,
    kon=StraubeParams().kon,
    koff=StraubeParams().koff,
    keD=StraubeParams().keD,
    keDR=StraubeParams().keDR,
    keR=StraubeParams().keR,
    ksyn=StraubeParams().ksyn,
    ka=StraubeParams().ka,
    F: float = StraubeParams().F,
    Q=StraubeParams().Q,
    Vc=StraubeParams().Vc,
    Vp=StraubeParams().Vp,
) -> np.ndarray:
    """Derivatives for the full extended TMDD model with depot (EV).

    This is a direct translation of `rhs_Straube` from
    experiments/Vdis_flipflopStraube.ipynb.
    Parameters
    ----------
    A:
        State vector magnitudes (mol). Shape (5,).
    t_h:
        Time in hours (float). (Used only for external input, if any.)
    u_t:
        External molar input rate to depot in mol/h. Typically zero for bolus-as-IC.
    kon,koff,keD,keDR,keR,ksyn,ka,F,Q,Vc,Vp:
        Model parameters. Units are pint quantities.
    Returns
    -------
    dA_dt:
        Derivatives in mol/h (float array shape (5,)).
    """
    ka = ka.to(1 / ureg.h)
    kon = kon.to(1 / ureg.nM / ureg.h)
    koff = koff.to(1 / ureg.h)
    keD = keD.to(1 / ureg.h)
    keDR = keDR.to(1 / ureg.h)
    keR = keR.to(1 / ureg.h)
    ksyn = ksyn.to(ureg.nM / ureg.h)
    Q = Q.to(ureg.L / ureg.h)
    Vc = Vc.to(ureg.L)
    Vp = Vp.to(ureg.L)

    ka1 = (F * ka).to(1 / ureg.h)
    ka0 = (ka - ka1).to(1 / ureg.h)
    if ka0 <= 0 * (1 / ureg.h):
        raise ValueError("ka must be greater than ka1 (i.e., F must be < 1)")

    # enforce non-negativity
    M = np.maximum(np.asarray(A, dtype=float), 0.0) * ureg.mol
    U = float(np.asarray(u_t).reshape(-1)[0]) * (ureg.mol / ureg.h)

    MD, MR, MDR, MDP, MDD = M
    uM_t = ka1 * MDD
    dMD = (-kon/Vc*MD*MR + koff*MDR - keD*MD + uM_t - Q*(MD/Vc - MDP/Vp)).to(
        ureg.mol / ureg.h
    )
    dMR = (-kon/Vc*MD*MR + koff*MDR + Vc*ksyn - keR*MR).to(ureg.mol/ureg.h)
    dMDR = (kon/Vc*MD*MR - koff*MDR - keDR*MDR).to(ureg.mol/ureg.h)
    dMDP = (Q*(MD/Vc - MDP/Vp)).to(ureg.mol/ureg.h)
    dMDD = (-ka*MDD + U).to(ureg.mol/ureg.h)

    out = np.array([dMD.magnitude, dMR.magnitude, dMDR.magnitude, dMDP.magnitude, dMDD.magnitude], dtype=float)
    return out


def rhs_straube_iv_molar(
    A: np.ndarray,
    t_h: float,
    u_t: np.ndarray,
    *,
    kon=StraubeParams().kon,
    koff=StraubeParams().koff,
    keD=StraubeParams().keD,
    keDR=StraubeParams().keDR,
    keR=StraubeParams().keR,
    ksyn=StraubeParams().ksyn,
    Q=StraubeParams().Q,
    Vc=StraubeParams().Vc,
    Vp=StraubeParams().Vp,
) -> np.ndarray:
    """Nonlinear TMDD RHS without depot (IV).

    State vector is (4,): [MD, MR, MDR, MDP] in mol.
    Bolus is represented by setting MD(0) in the initial condition.

    External input `u_t` is accepted for API compatibility but typically zero. That
    is, this rhs is thought for bolus (modelled as initial condition). In the 
    case of infusion u_t could have a non zero value.
    """
    kon = kon.to(1 / ureg.nM / ureg.h)
    koff = koff.to(1 / ureg.h)
    keD = keD.to(1 / ureg.h)
    keDR = keDR.to(1 / ureg.h)
    keR = keR.to(1 / ureg.h)
    ksyn = ksyn.to(ureg.nM / ureg.h)
    Q = Q.to(ureg.L / ureg.h)
    Vc = Vc.to(ureg.L)
    Vp = Vp.to(ureg.L)

    M = np.maximum(np.asarray(A, dtype=float), 0.0) * ureg.mol
    # optional external input to central (mol/h)
    U = float(np.asarray(u_t).reshape(-1)[0]) * (ureg.mol / ureg.h)

    MD, MR, MDR, MDP = M
    dMD = (-kon/Vc*MD*MR + koff*MDR - keD*MD - Q*(MD/Vc - MDP/Vp) + U).to(ureg.mol/ ureg.h)
    dMR = (-kon/Vc*MD*MR + koff*MDR + Vc*ksyn - keR*MR).to(ureg.mol/ureg.h)
    dMDR = (kon/Vc*MD*MR - koff*MDR - keDR*MDR).to(ureg.mol/ureg.h)
    dMDP = (Q*(MD/Vc - MDP/Vp)).to(ureg.mol/ureg.h)

    out = np.array([dMD.magnitude, dMR.magnitude, dMDR.magnitude, dMDP.magnitude], dtype=float)
    return out


# -----------------------------------------------------------------------------
# Initial states helpers
# -----------------------------------------------------------------------------

def initial_state_straube(
    *,
    route: str,
    dose_mg: Any,
    params: StraubeParams = StraubeParams(),
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Build initial condition for the nonlinear TMDD model.

    Parameters
    ----------
    route:
        "EV" (with depot) or "IV" (without depot).
    dose_mg:
        Dose mass (mg). For EV: bolus in depot. For IV: bolus in central.
    params:
        StraubeParams.
    Returns
    -------
    x0:
        State magnitudes (mol). Shape (5,) for EV, (4,) for IV.
    meta:
        Useful derived quantities.
    """
    route_u = route.upper().strip()
    dose_mg = dose_mg * ureg.mg if not hasattr(dose_mg, "to") else dose_mg
    dose_mol = (dose_mg.to(ureg.g) / params.MWD).to(ureg.mol)
    Vc = params.Vc.to(ureg.L)
    Rb = params.Rb.to(ureg.nM)
    MR0 = (Rb * Vc).to(ureg.nmol).to(ureg.mol)  # nM*L -> nmol
    if route_u == "EV":
        x0 = np.zeros(5, dtype=float)
        # MD, MR, MDR, MDP, MDD
        x0[1] = MR0.magnitude
        x0[4] = dose_mol.magnitude
        meta = {"route": "EV", "dose_mol": dose_mol, "MR0": MR0}
        return x0, meta
    if route_u == "IV":
        x0 = np.zeros(4, dtype=float)
        # MD, MR, MDR, MDP
        x0[0] = dose_mol.magnitude
        x0[1] = MR0.magnitude
        meta = {"route": "IV", "dose_mol": dose_mol, "MR0": MR0}
        return x0, meta

    raise ValueError("route must be 'EV' or 'IV'")


# -----------------------------------------------------------------------------
# LTI surrogate matrices (as used in Vdis_flipflopLTIStraube.ipynb)
# -----------------------------------------------------------------------------


def build_lti_core_matrices(
    *,
    kon: Any,
    koff: Any,
    keD: Any,
    keDR: Any,
    Rb: Any,
    Q: Any,
    Vc: Any,
    Vp: Any,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, Dict[str, Any]]:
    """Build (K,B,C) for the 3-compartment LTI surrogate.

    Compartments:
      1: central free drug (mass)
      2: complex (mass equivalent of drug in complex)
      3: peripheral free drug (mass)

    Rates follow the notebook:
      k10 = keD
      k20 = keDR
      k12 = kon*Rb
      k21 = koff
      k13 = Q/Vc
      k31 = Q/Vp

    Returns
    -------
    K : (3,3)
    B : (3,1) injection to central
    C : (1,3) central concentration output (mg/L) given masses in mg
    meta : dict with Vc_L
    """
    from models_py.lin3cmp import build_K_from_rates

    k10 = _to_per_hour(keD)
    k20 = _to_per_hour(keDR)
    k12 = _to_per_hour(kon * Rb)
    k21 = _to_per_hour(koff)
    k13 = _to_per_hour(Q / Vc)
    k31 = _to_per_hour(Q / Vp)

    rates = dict(k10=k10, k20=k20, k12=k12, k21=k21, k13=k13, k31=k31)
    K = build_K_from_rates(rates)

    B = np.zeros((3, 1), dtype=float)
    B[0, 0] = 1.0

    Vc_L = float(magnitude_in(Vc, ureg.L))
    C = np.array([[1.0 / Vc_L, 0.0, 0.0]], dtype=float)

    meta = {"Vc_L": Vc_L, "Vp_L": float(magnitude_in(Vp, ureg.L)), "rates": rates}
    return K, B, C, meta


def extend_lti_with_depot(K_core: np.ndarray, *, ka: Any, F: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray, Dict[str, Any]]:
    """Extend core LTI (3 states) with a depot for EV.

    The depot state is appended as the last state.
    Parameters
    ----------
    K_core:
        (3,3)
    ka:
        Total absorption rate.
    F:
        Fraction to central (ka1 = F*ka, ka0 = ka-ka1).
    Returns
    -------
    K_ext, B_ext, C_ext, meta
    """
    from models_py.lin3cmp import extend_with_depot

    ka_h = _to_per_hour(ka)
    ka1_h = float(F) * ka_h
    ka0_h = ka_h - ka1_h
    if ka0_h <= 0:
        raise ValueError("ka must be greater than ka1 (F must be < 1).")

    K_ext = extend_with_depot(K_core, ka1=ka1_h, ka0=ka0_h)
    B_ext = np.zeros((4, 1), dtype=float)
    B_ext[3, 0] = 1.0

    # C_ext must be built by the caller because Vc may be needed; keep placeholder
    meta = {"ka_h": ka_h, "ka1_h": ka1_h, "ka0_h": ka0_h}
    return K_ext, B_ext, meta


# -----------------------------------------------------------------------------
# ModelAdapter implementation
# -----------------------------------------------------------------------------


class StraubeTMDDAdapter:
    """Adapter for the Straube Omalizumab TMDD model.

    This adapter provides a stable, model-agnostic interface for:
      * Declaring supported observables (Python-layer keys).
      * Building NL and LTI representations used by engines.
    Notes
    -----
    - NL states follow the molar convention of this module.
    - LTI surrogate uses mass states (mg) as in the existing LTI notebooks.
    """
    name: str = "StraubeTMDD"
    kind: str = "nl+lti"
    _OBS: dict[str, ObservableDef] = {
        "D_c": ObservableDef("D_c", "Free drug concentration in central", "mg/L"),
        "D_p": ObservableDef("D_p", "Free drug concentration in peripheral", "mg/L"),
        "DR_c": ObservableDef("DR_c", "Drug mass-equivalent concentration of complex in central", "mg/L"),
        "R_c": ObservableDef("R_c", "Free receptor concentration in central", "nM"),
    }
    def observables(self):
        return self._OBS
    def default_observables(self) -> tuple[str, ...]:
        # Keep compatibility with current sweeps/plots.
        return ("D_c", "D_p", "DR_c")
    def validate_observables(self, keys) -> None:
        bad = [k for k in keys if k not in self._OBS]
        if bad:
            raise ValueError(f"Unsupported observables for {self.name}: {bad}")
            
    @staticmethod
    def _params_from_mapping(params: Dict[str, Any]) -> StraubeParams:
        """Build :class:`StraubeParams` from a generic mapping."""
        p = dict(params or {})
        return StraubeParams(
            kon=p.get("kon", StraubeParams().kon),
            koff=p.get("koff", StraubeParams().koff),
            keD=p.get("keD", StraubeParams().keD),
            keDR=p.get("keDR", StraubeParams().keDR),
            keR=p.get("keR", StraubeParams().keR),
            ksyn=p.get("ksyn", StraubeParams().ksyn),
            Rb=p.get("Rb", StraubeParams().Rb),
            Vc=p.get("Vc", StraubeParams().Vc),
            Vp=p.get("Vp", StraubeParams().Vp),
            Q=p.get("Q", StraubeParams().Q),
            ka=p.get("ka", StraubeParams().ka),
            F=float(p.get("F", StraubeParams().F)),
            MWD=p.get("MWD", StraubeParams().MWD),
            MWR=p.get("MWR", StraubeParams().MWR),
        )

    def build_nl(self, *, params, route: str | None = None, inputs: Any | None = None) -> NLDynamicSpec:
        """Return NL model spec.

        Parameters
        ----------
        params
            Mapping of parameter overrides.
        route
            "EV" or "IV" (default "EV").
        inputs
            Optional dict. If it contains ``dose_mg`` it will be used to build
            the initial condition.
        """
        route_u = (route or "EV").upper().strip()
        if route_u not in {"EV", "IV"}:
            raise ValueError("route must be 'EV' or 'IV'")
        sp = self._params_from_mapping(params)
        dose_mg = 0.0
        if isinstance(inputs, dict) and "dose_mg" in inputs:
            dose_mg = float(inputs["dose_mg"])
        x0, meta0 = initial_state_straube(route=route_u, dose_mg=dose_mg, params=sp)

        if route_u == "EV":
            def rhs(x, tt):
                return rhs_straube_ev_molar(
                    x,
                    tt,
                    np.array([0.0]),
                    kon=sp.kon,
                    koff=sp.koff,
                    keD=sp.keD,
                    keDR=sp.keDR,
                    keR=sp.keR,
                    ksyn=sp.ksyn,
                    ka=sp.ka,
                    F=sp.F,
                    Q=sp.Q,
                    Vc=sp.Vc,
                    Vp=sp.Vp,
                )
        else:
            def rhs(x, tt):
                return rhs_straube_iv_molar(
                    x,
                    tt,
                    np.array([0.0]),
                    kon=sp.kon,
                    koff=sp.koff,
                    keD=sp.keD,
                    keDR=sp.keDR,
                    keR=sp.keR,
                    ksyn=sp.ksyn,
                    Q=sp.Q,
                    Vc=sp.Vc,
                    Vp=sp.Vp,
                )

        def obs(X: np.ndarray, t: np.ndarray | None = None, _params: Any | None = None) -> Dict[str, np.ndarray]:
            X = np.asarray(X, dtype=float)
            Vc_L = float(magnitude_in(sp.Vc, ureg.L))
            Vp_L = float(magnitude_in(sp.Vp, ureg.L))
            MWD_g_per_mol = float(magnitude_in(sp.MWD, ureg.g / ureg.mol))
            mol_to_mg = MWD_g_per_mol * 1000.0

            if route_u == "EV":
                MD = X[:, 0]
                MR = X[:, 1]
                MDR = X[:, 2]
                MDP = X[:, 3]
            else:
                MD = X[:, 0]
                MR = X[:, 1]
                MDR = X[:, 2]
                MDP = X[:, 3]

            D_c = (mol_to_mg * MD) / Vc_L
            DR_c = (mol_to_mg * MDR) / Vc_L
            D_p = (mol_to_mg * MDP) / Vp_L
            R_c = (MR / Vc_L) * 1e9

            return {"D_c": D_c, "DR_c": DR_c, "D_p": D_p, "R_c": R_c}

        meta = {"route": route_u, "params": sp, **(meta0 or {})}
        return NLDynamicSpec(rhs=rhs, x0=np.asarray(x0, dtype=float), observables=obs, meta=meta)

    def build_lti(self, *, params, route: str | None = None) -> LTISystemSpec:
        """Return LTI surrogate spec."""
        route_u = (route or "EV").upper().strip()
        if route_u not in {"EV", "IV"}:
            raise ValueError("route must be 'EV' or 'IV'")

        sp = self._params_from_mapping(params)

        Kc, Bc, _Cc, meta_core = build_lti_core_matrices(
            kon=sp.kon,
            koff=sp.koff,
            keD=sp.keD,
            keDR=sp.keDR,
            Rb=sp.Rb,
            Q=sp.Q,
            Vc=sp.Vc,
            Vp=sp.Vp,
        )

        Vc_L = float(magnitude_in(sp.Vc, ureg.L))
        Vp_L = float(magnitude_in(sp.Vp, ureg.L))

        if route_u == "EV":
            K, B, meta_ext = extend_lti_with_depot(Kc, ka=sp.ka, F=sp.F)
            x0 = np.zeros(4, dtype=float)
            C_map = {
                "D_c": np.array([[1.0 / Vc_L, 0.0, 0.0, 0.0]], dtype=float),
                "DR_c": np.array([[0.0, 1.0 / Vc_L, 0.0, 0.0]], dtype=float),
                "D_p": np.array([[0.0, 0.0, 1.0 / Vp_L, 0.0]], dtype=float),
            }
            meta = {**(meta_core or {}), **(meta_ext or {}), "route": "EV"}
        else:
            K, B = Kc, Bc
            x0 = np.zeros(3, dtype=float)
            C_map = {
                "D_c": np.array([[1.0 / Vc_L, 0.0, 0.0]], dtype=float),
                "DR_c": np.array([[0.0, 1.0 / Vc_L, 0.0]], dtype=float),
                "D_p": np.array([[0.0, 0.0, 1.0 / Vp_L]], dtype=float),
            }
            meta = {**(meta_core or {}), "route": "IV"}

        return LTISystemSpec(K=np.asarray(K, dtype=float), B=np.asarray(B, dtype=float), x0=x0, C_map=C_map, meta=meta)


def get_straube_adapter() -> StraubeTMDDAdapter:
    """Convenience factory used by experiments or future registries."""
    return StraubeTMDDAdapter()

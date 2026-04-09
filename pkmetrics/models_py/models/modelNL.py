"""
Generic non-linear / hybrid model template for PKMetrics.

Copy this module, rename it to the target model name, and replace the
model-specific parameter semantics, state/input names, and dynamics.

This template preserves the conventions used by PKMetrics:
- the non-linear RHS is float-only in canonical units,
- unit semantics remain explicit in the parameter dataclass and metadata,
- an optional hybrid decomposition can be exposed for split-ZOH execution.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Tuple

import numpy as np

from pkmetrics.ownSetting.units import ureg
from pkmetrics.models_py.hybridmodels import HybridLinNLModel, NonlinearTerm
from pkmetrics.models_py.linmodels import LinMatrices, as_float_matrix
from pkmetrics.models_py.nolinmodels import NonLinModel


@dataclass(frozen=True)
class ModelNLParams:
    """Nominal parameters for a user-defined non-linear model."""

    # --- Structural / kinetic parameters (examples only) ---
    k_elim: Any = 0.10 / ureg.h
    k_dist: Any = 0.20 / ureg.h
    k_return: Any = 0.15 / ureg.h
    k_nl: Any = 0.05 / ureg.h

    Vc: Any = 10.0 * ureg.L
    Vp: Any = 15.0 * ureg.L

    # Optional depot / absorption parameters
    ka: Any = 1.0 / ureg.h
    F: float = 1.0

    # --- Canonical units used by PKMetrics ---
    t_unit: Any = ureg.h
    A_unit: Any = ureg.mg
    u_unit: Any = A_unit / t_unit
    V_unit: Any = ureg.L

    # --- Naming conventions ---
    state_names: Tuple[str, ...] = ("A_c", "A_p", "Depot")
    input_names_nl: Tuple[str, ...] = ("u_depot",)
    input_names_hybrid: Tuple[str, ...] = ("u_depot", "u_aux")

    def ka1(self):
        return (self.F * self.ka).to(1 / self.t_unit)

    def ka0(self):
        return (self.ka - (self.F * self.ka)).to(1 / self.t_unit)


def nominal_params() -> ModelNLParams:
    return ModelNLParams()


def build_rhs(p: ModelNLParams) -> Tuple[Callable[[np.ndarray, float, np.ndarray], np.ndarray], Dict[str, Any]]:
    """Bind parameters and return ``rhs_user`` plus metadata.

    Contract
    --------
    - ``rhs_user(A, t, u_t)`` must consume float magnitudes in canonical units.
    - Returned metadata must expose at least units plus state/input names.
    """
    if p.ka0() < 0 * (1 / p.t_unit):
        raise ValueError("ka must be >= ka1 (F must be in [0,1]).")

    vc = float(p.Vc.to(p.V_unit).magnitude)
    vp = float(p.Vp.to(p.V_unit).magnitude)

    k_elim = float(p.k_elim.to(1 / p.t_unit).magnitude)
    k_dist = float(p.k_dist.to(1 / p.t_unit).magnitude)
    k_return = float(p.k_return.to(1 / p.t_unit).magnitude)
    k_nl = float(p.k_nl.to(1 / p.t_unit).magnitude)
    ka = float(p.ka.to(1 / p.t_unit).magnitude)
    ka1 = float(p.ka1().to(1 / p.t_unit).magnitude)

    def rhs_user(A: np.ndarray, t: float, u_t: np.ndarray) -> np.ndarray:
        A0 = np.maximum(np.asarray(A, dtype=float).reshape(-1), 0.0)
        if A0.size != 3:
            raise ValueError(f"Expected 3 states, got {A0.size}")

        A_c, A_p, A_dep = A0
        u0 = float(np.asarray(u_t, dtype=float).reshape(-1)[0])

        conc_c = A_c / vc
        _conc_p = A_p / vp
        absorb = ka1 * A_dep
        nonlinear_loss = k_nl * conc_c * A_c

        dA_c = -k_elim * A_c - k_dist * A_c + k_return * A_p + absorb - nonlinear_loss
        dA_p = +k_dist * A_c - k_return * A_p
        dA_dep = -ka * A_dep + u0

        return np.array([dA_c, dA_p, dA_dep], dtype=float)

    meta = dict(
        model="ModelNL",
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        V_unit=p.V_unit,
        state_names=p.state_names,
        input_names=p.input_names_nl,
    )
    return rhs_user, meta


def make_model(params: Optional[ModelNLParams] = None) -> NonLinModel:
    p = nominal_params() if params is None else params
    return NonLinModel(
        name="ModelNL",
        params=p,
        builder=build_rhs,
        state_names=p.state_names,
        input_names=p.input_names_nl,
    )


def build_hybrid(p: ModelNLParams) -> Tuple[LinMatrices, NonlinearTerm]:
    """Build an optional linear + additive non-linear decomposition.

    Remove this function if the model is intended to remain purely non-linear.
    """
    if p.ka0() < 0 * (1 / p.t_unit):
        raise ValueError("ka must be >= ka1 (F must be in [0,1]).")

    vc = float(p.Vc.to(p.V_unit).magnitude)
    _vp = float(p.Vp.to(p.V_unit).magnitude)

    k_elim = float(p.k_elim.to(1 / p.t_unit).magnitude)
    k_dist = float(p.k_dist.to(1 / p.t_unit).magnitude)
    k_return = float(p.k_return.to(1 / p.t_unit).magnitude)
    k_nl = float(p.k_nl.to(1 / p.t_unit).magnitude)
    ka = float(p.ka.to(1 / p.t_unit).magnitude)
    ka1 = float(p.ka1().to(1 / p.t_unit).magnitude)

    K = np.zeros((3, 3), dtype=float)
    B = np.zeros((3, 2), dtype=float)

    # Input channels: u = [u_depot, u_aux]^T
    B[2, 0] = 1.0
    B[0, 1] = 1.0

    # Linear part
    K[0, 0] += -(k_elim + k_dist)
    K[0, 1] += +k_return
    K[0, 2] += +ka1

    K[1, 0] += +k_dist
    K[1, 1] += -k_return

    K[2, 2] += -ka

    def g(A: np.ndarray, t: float, u_t: np.ndarray) -> np.ndarray:
        A0 = np.maximum(np.asarray(A, dtype=float).reshape(-1), 0.0)
        if A0.size != 3:
            raise ValueError(f"Expected 3 states, got {A0.size}")

        A_c, _A_p, _A_dep = A0
        conc_c = A_c / vc
        nonlinear_loss = k_nl * conc_c * A_c

        return np.array(
            [
                -nonlinear_loss,
                0.0,
                0.0,
            ],
            dtype=float,
        )

    meta = dict(
        model="ModelNL",
        variant="hybrid",
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        V_unit=p.V_unit,
        state_names=p.state_names,
        input_names=p.input_names_hybrid,
    )

    return LinMatrices(K=as_float_matrix(K, name="K"), B=as_float_matrix(B, name="B"), meta=meta), g


def make_model_hybrid(params: Optional[ModelNLParams] = None) -> HybridLinNLModel:
    p = nominal_params() if params is None else params
    return HybridLinNLModel(
        name="ModelHybrid",
        params=p,
        builder=build_hybrid,
        state_names=p.state_names,
        input_names=p.input_names_hybrid,
    )

"""
Generic LTI model template for PKMetrics.

Copy this module, rename it to the target model name, and replace the
model-specific parameter semantics, state/input names, and matrix construction.

This template preserves the conventions used by PKMetrics:
- model-specific logic lives in this file,
- the reusable linear infrastructure lives in ``pkmetrics.models_py.linmodels``,
- matrices are built in amount coordinates as float magnitudes,
- unit semantics remain explicit in parameter fields and ``LinMatrices.meta``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

import numpy as np

from pkmetrics.ownSetting.units import magnitude_in, ureg
from pkmetrics.models_py.linmodels import LinMatrices, LinModel, as_float_matrix


@dataclass(frozen=True)
class ModelLTIParams:
    """Nominal parameters for a user-defined LTI model.

    Replace, extend, or remove fields according to the target model.
    Keep the canonical unit fields because they are consumed by the PKMetrics
    simulation infrastructure.
    """

    # --- Structural / kinetic parameters (examples only) ---
    k10: Any = 0.10 / ureg.h
    k12: Any = 0.20 / ureg.h
    k21: Any = 0.15 / ureg.h

    Vc: Any = 10.0 * ureg.L

    # Optional depot / absorption parameters. Remove if not needed.
    ka: Any = 1.0 / ureg.h
    F: float = 1.0

    # --- Canonical units used by PKMetrics ---
    t_unit: Any = ureg.h
    A_unit: Any = ureg.mg
    u_unit: Any = A_unit / t_unit
    V_unit: Any = ureg.L

    # --- Dimensions and names ---
    n_core: int = 2
    n_ext: int = 3

    state_names_core: Tuple[str, ...] = ("A_c", "A_p")
    state_names_ext: Tuple[str, ...] = ("A_c", "A_p", "Depot")

    input_names_core: Tuple[str, ...] = ("u_central",)
    input_names_ext: Tuple[str, ...] = ("u_depot",)

    def ka1(self):
        """Example absorption split. Simplify or remove if not required."""
        return (self.F * self.ka).to(1 / self.t_unit)

    def ka0(self):
        return (self.ka - (self.F * self.ka)).to(1 / self.t_unit)


def nominal_params() -> ModelLTIParams:
    """Return a fresh nominal parameter object."""
    return ModelLTIParams()


def build_matrices(p: ModelLTIParams) -> LinMatrices:
    """Build continuous-time matrices for the target LTI model.

    Contract
    --------
    - Return ``LinMatrices`` with plain float ``K`` and ``B``.
    - Keep state/input order consistent with the naming tuples stored in params.
    - Store canonical units and observable metadata in ``meta``.
    - If the model supports core/extended variants, expose the core realization
      in ``meta["core"]`` using the schema expected by ``LinSystem.core()``.
    """
    # ------------------------------------------------------------------
    # 1) Convert user parameters to magnitudes in the canonical bases
    # ------------------------------------------------------------------
    k10 = float(p.k10.to(1 / p.t_unit).magnitude)
    k12 = float(p.k12.to(1 / p.t_unit).magnitude)
    k21 = float(p.k21.to(1 / p.t_unit).magnitude)

    inv_vc = 1.0 / magnitude_in(p.Vc, p.V_unit)

    # ------------------------------------------------------------------
    # 2) Build the core realization (example 2-state mammillary structure)
    #    Replace this block with the true structure of the target model.
    # ------------------------------------------------------------------
    Kcore = np.array(
        [
            [-(k10 + k12), k21],
            [k12, -k21],
        ],
        dtype=float,
    )
    Bcore = np.zeros((p.n_core, 1), dtype=float)
    Bcore[0, 0] = 1.0

    Kcore = as_float_matrix(Kcore, name="Kcore")
    Bcore = as_float_matrix(Bcore, name="Bcore")

    # ------------------------------------------------------------------
    # 3) Optional extended realization with depot
    #    Remove this block if the model has only one realization.
    # ------------------------------------------------------------------
    Kext = np.zeros((p.n_ext, p.n_ext), dtype=float)
    Kext[: p.n_core, : p.n_core] = Kcore
    Kext[0, p.n_ext - 1] = float(p.ka1().to(1 / p.t_unit).magnitude)
    Kext[p.n_ext - 1, p.n_ext - 1] = -float(p.ka.to(1 / p.t_unit).magnitude)

    Bext = np.zeros((p.n_ext, 1), dtype=float)
    Bext[p.n_ext - 1, 0] = 1.0

    Kext = as_float_matrix(Kext, name="Kext")
    Bext = as_float_matrix(Bext, name="Bext")

    # ------------------------------------------------------------------
    # 4) Optional observables for later post-processing
    # ------------------------------------------------------------------
    Cs_core: Dict[str, np.ndarray] = {
        "C_central": np.array([[inv_vc, 0.0]], dtype=float),
        "A_total": np.array([[1.0, 1.0]], dtype=float),
    }
    Cs_ext: Dict[str, np.ndarray] = {
        "C_central": np.array([[inv_vc, 0.0, 0.0]], dtype=float),
        "Depot": np.array([[0.0, 0.0, 1.0]], dtype=float),
        "A_total": np.array([[1.0, 1.0, 0.0]], dtype=float),
    }

    # ------------------------------------------------------------------
    # 5) Metadata consumed by the rest of PKMetrics
    # ------------------------------------------------------------------
    meta = dict(
        model="ModelLTI",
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


def make_model(params: Optional[ModelLTIParams] = None) -> LinModel:
    """Factory returning the PKMetrics ``LinModel`` wrapper."""
    p = nominal_params() if params is None else params
    return LinModel(
        name="ModelLTI",
        params=p,
        builder=build_matrices,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
    )

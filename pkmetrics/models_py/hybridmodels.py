"""pkmetrics.models_py.hybridmodels

Hybrid (linear + additive non-linear) models and split-ZOH simulation.

This module provides a **high-performance** alternative for models of the form:

    dA/dt = K A + B u(t) + g(A, t, u)

where (K,B) describe a linear LTI core and ``g`` is a (typically weak) additive
non-linear correction.

The intended numerical strategy is **operator splitting** on each internal ZOH
interval [t_k, t_{k+1}]:

1) propagate the linear part exactly with ZOH (matrix exponential discretization),
2) apply a non-linear correction with an explicit integrator (Euler / Heun / RK4)
   optionally using substeps.

The batch orchestration lives in ``pkmetrics.scenarios.engines.simulation_manager_split``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Protocol, Tuple

import numpy as np

from .linmodels import LinModel, LinMatrices, LinSystem, update_params


class NonlinearTerm(Protocol):
    """Callable non-linear additive term.

    Signature
    ---------
    ``g(A, t, u) -> dA_dt_nl``

    Inputs are expected to be *magnitudes* (float arrays) in the internal units
    used by the solver.
    """

    def __call__(self, A: np.ndarray, t: float, u: np.ndarray) -> Any: ...


@dataclass(frozen=True)
class HybridSystem:
    """Concrete instantiated hybrid system."""

    model: "HybridLinNLModel"
    params: Any
    mats: LinMatrices
    g: NonlinearTerm

    # Convenience for similarity with LinSystem
    def linear_system(self) -> LinSystem:
        return LinSystem(model=self.model.lin_model, params=self.params, mats=self.mats)


@dataclass(frozen=True)
class HybridLinNLModel:
    """Hybrid model wrapper: linear matrices + additive non-linear term.

    Notes
    -----
    - ``builder(params)`` must be a top-level function for multiprocessing.
    - The builder returns ``(LinMatrices, g_callable)``.
    """

    name: str
    params: Any
    builder: Callable[[Any], Tuple[LinMatrices, NonlinearTerm]]
    # Optional naming metadata (kept for consistency with other models)
    state_names: Optional[Tuple[str, ...]] = None
    input_names: Optional[Tuple[str, ...]] = None
    output_names: Optional[Tuple[str, ...]] = None

    @property
    def lin_model(self) -> LinModel:
        # A lightweight LinModel view for convenience.
        def _lin_builder(p: Any) -> LinMatrices:
            mats, _g = self.builder(p)
            return mats

        return LinModel(
            name=self.name,
            params=self.params,
            builder=_lin_builder,
            state_names=self.state_names,
            input_names=self.input_names,
            output_names=self.output_names,
        )

    def build(self, **param_overrides: Any) -> HybridSystem:
        peff = update_params(self.params, **param_overrides)
        mats, g = self.builder(peff)
        return HybridSystem(model=self, params=peff, mats=mats, g=g)

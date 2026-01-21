"""models_py.interfaces
====================

This module defines *model-facing* interfaces used by the scenario/engine layer.

Motivation
----------
The project currently contains scenario utilities (designs, protocols, engines)
that are partially coupled to a specific model implementation (e.g. Straube
TMDD), mainly through hard-coded observable names and direct imports.

The goal of this interface layer is to make engines work against a stable
contract ("adapter") provided by each model module, so that:

* ``scenarios`` remains model-agnostic.
* Model-specific aspects (state definition, parameters, observable formulas,
  output variable naming, etc.) live in ``models_py.models`` (or experiments).

This file intentionally contains *only* typing/dataclass definitions and no
project-specific model logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Mapping, Optional, Protocol, Sequence, Tuple, runtime_checkable

import numpy as np


@dataclass(frozen=True, slots=True)
class ObservableDef:
    """Definition of a model observable.

    Parameters
    ----------
    key
        Canonical observable key used across the Python layer (e.g. ``"D_c"``).
        Keys are *model-defined* and should be stable.
    description
        Short description (human readable).
    unit
        Optional unit string (free text; for display/metadata only).
    """
    key: str
    description: str = ""
    unit: Optional[str] = None


@dataclass(frozen=True, slots=True)
class LTISystemSpec:
    """Continuous-time LTI system representation used by the Python LTI engine.

    The system is assumed to follow:
        x'(t) = K x(t) + B u(t)
        y_k(t) = C_k x(t)  for each observable k
    where each observable is provided via a row vector C_k.
    Attributes
    ----------
    K
        (n,n) state matrix.
    B
        (n,m) input matrix.
    x0
        (n,) initial state.
    C_map
        Mapping from observable key to C row vector, each of shape (1,n).
    meta
        Optional metadata (state names, parameterization notes, etc.).
    """
    K: np.ndarray
    B: np.ndarray
    x0: np.ndarray
    C_map: Dict[str, np.ndarray]
    meta: Dict[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class NLDynamicSpec:
    """Nonlinear dynamic model representation used by the Python NL engine.

    Attributes
    ----------
    rhs
        Callable implementing the ODE RHS: ``dx/dt = rhs(x, t, params, inputs)``.
        The exact calling convention is left to the engine; adapters should
        provide a compatible callable.
    x0
        (n,) initial state.
    observables
        Callable mapping simulated state trajectories to observable time-series.
        Expected signature (recommended):
            ``obs = observables(X, t, params)``
        where ``X`` is (len(t), n) and returns ``dict[key] -> (len(t),)``.
    meta
        Optional metadata.
    """
    rhs: Callable[..., np.ndarray]
    x0: np.ndarray
    observables: Callable[..., Dict[str, np.ndarray]]
    meta: Dict[str, Any] | None = None


@runtime_checkable
class ModelAdapter(Protocol):
    """Stable contract between models and scenario/engine layers.

    A model adapter is responsible for:
    * Declaring supported observables and providing defaults.
    * Providing engine-specific build functions (LTI, NL, Modelica/OM).

    The scenario layer should *not* import model modules directly; instead it
    should operate through this protocol.
    """
    # --- Identification / capability ---
    name: str
    kind: str  # e.g. "lti", "nl", "modelica" (can be more specific)
    # --- Observables ---
    def observables(self) -> Mapping[str, ObservableDef]:
        """Return the observable registry for this model."""
    def default_observables(self) -> Tuple[str, ...]:
        """Return a sensible default observable key tuple for experiments."""
    def validate_observables(self, keys: Sequence[str]) -> None:
        """Raise ValueError if any key is not supported by this adapter."""
    # --- Builders (optional depending on kind/engine) ---
    def build_lti(self, *, params: Mapping[str, Any], route: str | None = None) -> LTISystemSpec:
        """Build and return the LTI representation for the Python LTI engine."""
    def build_nl(self, *, params: Mapping[str, Any], route: str | None = None, inputs: Any | None = None) -> NLDynamicSpec:
        """Build and return the NL representation for the Python NL engine."""

    # For OpenModelica engines, adapters may provide additional methods
    # (e.g. modelica_class(), override_mapping(), output_var_map(), etc.).

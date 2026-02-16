"""scenarios.engines

Execution backends and orchestration helpers for scenario simulation.

This subpackage is intentionally lightweight. The numerical solvers live in
`models_py.linmodels` (linear) and analogous modules for non-linear models.
The engines here provide higher-level orchestration (batch runs, caching,
parallel execution) without changing the low-level simulation APIs.
"""

from .simulation_manager import (
    SimulationManager,
    SimSpec,
    SimJob,
    SimResult,
    Variant,
    Method,
)

from .simulation_manager_nl import (
    SimulationManagerNL,
    SimSpecNL,
    SimJobNL,
    SimResultNL,
)

__all__ = [
    "SimulationManager",
    "SimSpec",
    "SimJob",
    "SimResult",
    "Variant",
    "Method",

    "SimulationManagerNL",
    "SimSpecNL",
    "SimJobNL",
    "SimResultNL",
]

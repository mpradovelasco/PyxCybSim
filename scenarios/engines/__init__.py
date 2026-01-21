# scenarios/engines/__init__.py

# API pública mínima (reexport opcional)
"""scenarios.engines

Simulation engines.

Engines implement a single function:

    simulate_case(case: CaseSpec, adapter: Any, regimen: DoseRegimen, sampling: SamplingSpec,
                  t_end_h: float, dt_h: float, options: dict) -> ResultCase

The runner (scenarios.run) dispatches to engines by name.
"""
from .python_lti import simulate_case as simulate_case_python_lti
from .python_nl import simulate_case as simulate_case_python_nl
from .openmodelica import simulate_case as simulate_case_openmodelica

ENGINE_REGISTRY = {
    "python_lti": simulate_case_python_lti,
    "python_nl": simulate_case_python_nl,
    "openmodelica": simulate_case_openmodelica,
}

__all__ = ["ENGINE_REGISTRY"]
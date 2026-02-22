"""pkmetrics.scenarios.engines

Execution engines and orchestration helpers.

Design note
-----------
Keep imports robust: some engines depend on optional packages (e.g. pint via
nonlinear models). This __init__ re-exports symbols on a best-effort basis.
"""

from __future__ import annotations

__all__: list[str] = []


def _try_export(modname: str, names: list[str]) -> None:
    try:
        mod = __import__(modname, fromlist=names)
    except Exception:
        return
    globals().update({name: getattr(mod, name) for name in names if hasattr(mod, name)})
    __all__.extend([name for name in names if hasattr(mod, name)])


# Linear engine (should be available)
_try_export(
    "pkmetrics.scenarios.engines.simulation_manager",
    [
        "SimulationManager",
        "SimSpec",
        "SimJob",
        "SimResult",
        "Variant",
        "Method",
    ],
)

# Nonlinear engine (optional)
_try_export(
    "pkmetrics.scenarios.engines.simulation_manager_nl",
    [
        "SimulationManagerNL",
        "SimSpecNL",
        "SimJobNL",
        "SimResultNL",
    ],
)

# Split / hybrid engine (optional)
_try_export(
    "pkmetrics.scenarios.engines.simulation_manager_split",
    [
        "SimulationManagerSplit",
        "SplitSpec",
        "SimJobSplit",
        "SimResultSplit",
        "simulate_split_zoh",
    ],
)

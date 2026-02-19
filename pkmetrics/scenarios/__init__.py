"""scenarios package.

This package contains *model-agnostic* scenario definitions (datasets, sweeps,
Monte Carlo designs) and simulation engines.

Design note
-----------
Keep imports here lightweight to avoid importing optional heavy dependencies
(e.g. pint) at package import time. Public symbols are re-exported on a
best-effort basis.
"""

from __future__ import annotations

__all__: list[str] = []


def _try_export(modname: str, names: list[str]) -> None:
    """Best-effort re-export to keep package import robust."""

    try:
        mod = __import__(modname, fromlist=names)
    except Exception:
        return
    globals().update({name: getattr(mod, name) for name in names if hasattr(mod, name)})
    __all__.extend([name for name in names if hasattr(mod, name)])


# Engines
_try_export("pkmetrics.scenarios.engines", ["SimulationManager", "SimSpec", "SimJob", "SimResult"])

# Nested sweeps / Monte Carlo plans (pure numpy)
_try_export(
    "pkmetrics.scenarios.sweeps",
    [
        "Case",
        "SweepPlan",
        "SweepNode",
        "GridNode",
        "SequenceNode",
        "MonteCarloNode",
        "MapNode",
        "nest",
        "generate_cases",
    ],
)

# Runner (dispatch sweeps -> engines)
_try_export(
    "pkmetrics.scenarios.runners",
    [
        "RunnerSpec",
        "ResultCase",
        "FailedCase",
        "RunOutcome",
        "run_plan",
        "run_cases",
    ],
)

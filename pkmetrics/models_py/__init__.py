"""pkmetrics.models_py

Model implementations and simulation utilities.

Design note
-----------
Keep imports lightweight at package import time.
Some submodules depend on optional packages (e.g. pint). This __init__ uses a
best-effort re-export pattern so core modules (e.g. linmodels/nolinmodels)
remain importable even when optional dependencies are missing.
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


# Core infrastructure (should not require pint)
_try_export("pkmetrics.models_py.linmodels", ["LinMatrices", "LinModel", "LinSystem"])
_try_export("pkmetrics.models_py.nolinmodels", ["NonLinModel", "NonLinSystem", "make_rhs"])
_try_export("pkmetrics.models_py.linoperators", ["lti_convolve_discrete", "one_u", "is_hurwitz"])

# Hybrid split (optional)
_try_export("pkmetrics.models_py.hybridmodels", ["HybridLinNLModel", "HybridSystem", "NonlinearTerm"])

# Optional examples / helpers (may require pint)
_try_export(
    "pkmetrics.models_py.lin3cmp",
    ["build_K_from_rates", "extend_with_depot", "example_non_mamillary"],
)
_try_export(
    "pkmetrics.models_py.lin2cmp",
    ["build_K_from_rates", "extend_with_depot", "example_non_mamillary"],
)

# Registry-like modules (may pull optional deps depending on your project layout)
_try_export("pkmetrics.models_py", ["linmodels", "nolinmodels"])  # type: ignore
try:
    from . import models  # noqa: F401

    __all__.append("models")
except Exception:
    pass

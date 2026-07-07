"""core.models_py

Model implementations and simulation utilities.

Design note
-----------
Keep imports lightweight at package import time.
Some submodules depend on optional packages (e.g. pint), so stable package
exports are resolved lazily on first attribute access.
"""

from __future__ import annotations

from importlib import import_module

_LAZY_EXPORTS = {
    "LinMatrices": "core.models_py.linmodels",
    "LinModel": "core.models_py.linmodels",
    "LinSystem": "core.models_py.linmodels",
    "NonLinModel": "core.models_py.nolinmodels",
    "NonLinSystem": "core.models_py.nolinmodels",
    "make_rhs": "core.models_py.nolinmodels",
    "lti_convolve_discrete": "core.models_py.linoperators",
    "one_u": "core.models_py.linoperators",
    "is_hurwitz": "core.models_py.linoperators",
    "HybridLinNLModel": "core.models_py.hybridmodels",
    "HybridSystem": "core.models_py.hybridmodels",
    "NonlinearTerm": "core.models_py.hybridmodels",
    "build_K_from_rates": "core.models_py.lin2cmp",
    "extend_with_depot": "core.models_py.lin2cmp",
    "example_non_mamillary": "core.models_py.lin2cmp",
}

_LAZY_SUBMODULES = {
    "hybridmodels": "core.models_py.hybridmodels",
    "linmodels": "core.models_py.linmodels",
    "linoperators": "core.models_py.linoperators",
    "models": "core.models_py." "models",
    "nolinmodels": "core.models_py.nolinmodels",
    "specs": "core.models_py.specs",
}

__all__ = sorted([*_LAZY_EXPORTS, *_LAZY_SUBMODULES])


def __getattr__(name: str):
    if name in _LAZY_EXPORTS:
        module = import_module(_LAZY_EXPORTS[name])
        value = getattr(module, name)
        globals()[name] = value
        return value
    if name in _LAZY_SUBMODULES:
        module = import_module(_LAZY_SUBMODULES[name])
        globals()[name] = module
        return module
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

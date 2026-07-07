"""Transitional compatibility aliases for moved model artifacts.

Concrete project-owned model artifacts now live under
``models.models_py``. This package keeps legacy imports such as
direct submodule imports working while project-internal code migrates to the
new location.
"""

from __future__ import annotations

import sys
from importlib import import_module

_MODEL_ALIASES = {
    "bjornssonLTI": "models.models_py.bjornssonLTI",
    "simple_tmdd_hybrid": "models.models_py.simple_tmdd_hybrid",
    "straubeLTI": "models.models_py.straubeLTI",
    "straubeLTI_lymph": "models.models_py.straubeLTI_lymph",
    "straubeNL": "models.models_py.straubeNL",
    "two_comp_depot": "models.models_py.two_comp_depot",
    "modelLTI": "models.models_py.templates.modelLTI",
    "modelLTI_mammillary": "models.models_py.templates.modelLTI_mammillary",
    "modelLTI_pbpk_flt": "models.models_py.templates.modelLTI_pbpk_flt",
    "modelNL": "models.models_py.templates.modelNL",
}


def _alias_module(name: str):
    target = _MODEL_ALIASES[name]
    module = import_module(target)
    sys.modules[f"{__name__}.{name}"] = module
    globals()[name] = module
    return module


for _name in _MODEL_ALIASES:
    _alias_module(_name)

from models.models_py.straubeLTI import (  # noqa: E402
    StraubeLTIParams,
    build_matrices as straubeLTI_build_matrices,
    make_model as make_straubeLTI_model,
    nominal_params as straubeLTI_nominal_params,
)
from models.models_py.straubeNL import (  # noqa: E402
    StraubeNLParams,
    build_hybrid as straubeNL_build_hybrid,
    build_rhs as straubeNL_build_rhs,
    make_model as make_straubeNL_model,
    make_model_hybrid as make_straubeNL_hybrid_model,
    nominal_params as straubeNL_nominal_params,
)

__all__ = [
    *_MODEL_ALIASES,
    "StraubeLTIParams",
    "straubeLTI_nominal_params",
    "straubeLTI_build_matrices",
    "make_straubeLTI_model",
    "StraubeNLParams",
    "straubeNL_nominal_params",
    "straubeNL_build_rhs",
    "make_straubeNL_model",
    "straubeNL_build_hybrid",
    "make_straubeNL_hybrid_model",
]

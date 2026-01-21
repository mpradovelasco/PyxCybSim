# pk_models/__init__.py

# API pública mínima (reexport opcional)
from .lin3cmp import (
    build_K_from_rates as build_K_from_rates3c,
    extend_with_depot as extend_with_depot3c,
    example_non_mamillary as example_non_mamillary3c,
)
__all__ = ["build_K_from_rates3c", "extend_with_depot3c", "example_non_mamillary3c"]

from .lin2cmp import (
    build_K_from_rates as build_K_from_rates2c,
    extend_with_depot as extend_with_depot2c,
    example_non_mamillary as example_non_mamillary2c,
    )
__all__.extend(["build_K_from_rates2c", "extend_with_depot2c", "example_non_mamillary2c"])

from .linoperators import lti_convolve_discrete, one_u, is_hurwitz, make_rhs
__all__.extend(["lti_convolve_discrete", "one_u", "is_hurwitz", "make_rhs"])

# Interfaces (model adapters)
from .interfaces import ObservableDef, LTISystemSpec, NLDynamicSpec, ModelAdapter
__all__.extend(["ObservableDef", "LTISystemSpec", "NLDynamicSpec", "ModelAdapter"])

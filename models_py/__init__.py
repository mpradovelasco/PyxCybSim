# pk_models/__init__.py

# API pública mínima (reexport opcional)
from .lin3cmp import build_K_from_rates, extend_with_depot, example_non_mamillary, random_metzler_stable
__all__ = ["build_K_from_rates", "extend_with_depot", "example_non_mamillary", "random_metzler_stable"]
from .linoperators import lti_convolve_discrete
__all__.append("lti_convolve_discrete")

# metrics/__init__.py

# API pública mínima (reexport opcional)
from .ltimetrics import (
    Vss_general_matrix, 
    Vss_channel_matrix, 
    Vz_no_flipflop_matrix, 
    Vz_flipflop_matrix, 
    detect_flipflop_matrix, 
    AUC_AUMC_impulse_matrix, 
    Vss_mamillary_pure,
    Vss_mamillary_padm,
    Vss_mamillary_pelim,
    CL_general_matrix,
    CLz_general_matrix,
    clearances_general_matrix,
)
__all__ = [
    "Vss_general_matrix", 
    "Vss_channel_matrix", 
    "Vz_no_flipflop_matrix", 
    "Vz_flipflop_matrix", 
    "detect_flipflop_matrix", 
    "AUC_AUMC_impulse_matrix", 
    "Vss_mamillary_pure",
    "Vss_mamillary_padm",
    "Vss_mamillary_pelim",
    "CL_general_matrix",
    "CLz_general_matrix",
    "clearances_general_matrix",
]

from .moments import CL_moments, VCLz_moments, Vss_moments, moment, auc, aumc
__all__.extend(["moment", "auc", "aumc", "CL_moments", "Vss_moments", "VCLz_moments"])

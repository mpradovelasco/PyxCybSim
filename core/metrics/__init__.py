# metrics/__init__.py

# API pública mínima (reexport opcional)
from .ltimetrics import (
    Rbar_matrix,
    R_matrix,
    MRT_system_matrix,
    MRT_observable_matrix,
    MRT_partition_matrix,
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
    "Frel_from_auc",
    "Fabs_from_auc",
    "Rbar_matrix",
    "R_matrix",
    "Rbar_moments",
    "R_from_profiles",
    "MRT_system_matrix",
    "MRT_observable_matrix",
    "MRT_partition_matrix",
    "MRT_moments",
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

from .moments import CL_moments, VCLz_moments, Vss_moments, moment, auc, aumc, MRT_moments
from .moments import Rbar_moments, R_from_profiles
from .moments import Frel_from_auc, Fabs_from_auc
__all__.extend(["moment", "auc", "aumc", "CL_moments", "Vss_moments", "VCLz_moments"])

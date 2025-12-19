# metrics/__init__.py

# API pública mínima (reexport opcional)
from .vdis import Vss_general, Vz_no_flip, Vz_flip_from_extended, detect_flipflop, AUC_AUMC_impulse_spectral
__all__ = ["Vss_general", "Vz_no_flip", "Vz_flip_from_extended", "detect_flipflop", "AUC_AUMC_impulse_spectral"]

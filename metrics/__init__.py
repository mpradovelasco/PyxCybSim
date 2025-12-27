# metrics/__init__.py

# API pública mínima (reexport opcional)
from .vdis import Vss_general, Vss_channel, Vz_no_flip, Vz_flip_from_extended, detect_flipflop, AUC_AUMC_impulse_spectral
__all__ = ["Vss_general", "Vss_channel", "Vz_no_flip", "Vz_flip_from_extended", "detect_flipflop", "AUC_AUMC_impulse_spectral"]
from .moments import auc, aumc
__all__.extend(["auc","aumc"])

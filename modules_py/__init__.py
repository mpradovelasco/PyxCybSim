# PKMetrics/modules_py/__init__
"""
Subpaquete de utilidades (modules) generales para PKMetrics.
"""

# API pública mínima (reexport opcional)
from .general import clean_space, detect_frontend

__all__ = ["clean_space", "detect_frontend"]

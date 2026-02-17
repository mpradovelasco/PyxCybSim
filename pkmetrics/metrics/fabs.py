"""
metrics.fabs.py
Métricas absolute bioavailability y derivadas para sistemas LTI generales.

Notes:

Aplicar strip_units_array(t) y strip_units_array(c) al inicio.
Validar AUC > 0
"""
from __future__ import annotations
import numpy as np
from numpy.linalg import inv, eig

from pkmetrics.ownSetting.units import strip_units_array
from pkmetrics.models_py.linoperators import one_u
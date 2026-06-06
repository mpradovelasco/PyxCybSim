"""Generated NONLINEAR model module from PyxCybSim model spec v0.1.

This file was generated from a declarative NonlinearModelSpec.
Edit the source .modelspec if possible, then regenerate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Tuple

import numpy as np

from core.models_py.nolinmodels import NonLinModel
from core.models_py.hybridmodels import HybridLinNLModel
from core.models_py.linmodels import LinMatrices, as_float_matrix
from core.ownSetting.units import ureg


@dataclass(frozen=True)
class SimpleTMDDHybridParams:
    CL: Any = (0.2 * (ureg.L / ureg.day))
    Vc: Any = (3.0 * ureg.L)
    kon: Any = (0.8 * (ureg.L / (ureg.mg * ureg.day)))
    koff: Any = (0.1 * (1 / ureg.day))
    kint: Any = (0.05 * (1 / ureg.day))

    t_unit: Any = ureg.day
    A_unit: Any = ureg.mg
    u_unit: Any = (ureg.mg / ureg.day)
    V_unit: Any = ureg.L
    C_unit: Any = (ureg.mg / ureg.L)

    state_names: Tuple[str, ...] = ('Ac', 'R', 'Cplx')
    input_names: Tuple[str, ...] = ('u_c',)
    hybrid_input_names: Tuple[str, ...] = ('u_c',)
    output_names: Tuple[str, ...] = ('Cp', 'Complex')


def nominal_params() -> SimpleTMDDHybridParams:
    """Return a fresh nominal parameter object."""
    return SimpleTMDDHybridParams()


def _is_quantity(value: Any) -> bool:
    return hasattr(value, "to") and hasattr(value, "magnitude")


def _to_magnitude(value: Any, unit: Any, name: str) -> float:
    if _is_quantity(value):
        return float(value.to(unit).magnitude)
    if float(value) == 0.0:
        return 0.0
    if bool((1 * unit).dimensionless):
        return float(value)
    raise ValueError(f"{name} must carry units convertible to {unit}")


def build_rhs(p: SimpleTMDDHybridParams):
    """Bind parameters and return rhs_user plus metadata."""
    derivative_unit = p.A_unit / p.t_unit

    def rhs_user(A: np.ndarray, t: float, u_t: Any) -> np.ndarray:
        A_vec = np.asarray(A, dtype=float).reshape(-1)
        if A_vec.size != 3:
            raise ValueError(
                f"A has length {A_vec.size}, expected 3"
            )
        _ = float(t)
        if u_t is None:
            u_vec = np.zeros(1, dtype=float)
        else:
            u_vec = np.asarray(u_t, dtype=float).reshape(-1)
        if u_vec.size != 1:
            raise ValueError(
                f"u_t has length {u_vec.size}, expected 1"
            )
        _state_Ac = float(A_vec[0]) * p.A_unit
        _state_R = float(A_vec[1]) * p.A_unit
        _state_Cplx = float(A_vec[2]) * p.A_unit
        _input_u_c = float(u_vec[0]) * p.u_unit
        _aux_Cc = (_state_Ac / p.Vc)
        _aux_Bind = ((p.kon * _aux_Cc) * _state_R)
        return np.array(
            [
                _to_magnitude(
                    (
                        ((_input_u_c - ((p.CL / p.Vc) * _state_Ac)) - _aux_Bind)
                        + (p.koff * _state_Cplx)
                    ),
                    derivative_unit,
                    'RHS Ac',
                ),
                _to_magnitude(
                    ((-_aux_Bind) + (p.koff * _state_Cplx)),
                    derivative_unit,
                    'RHS R',
                ),
                _to_magnitude(
                    (_aux_Bind - ((p.koff + p.kint) * _state_Cplx)),
                    derivative_unit,
                    'RHS Cplx',
                ),
            ],
            dtype=float,
        )

    meta = {
        'model': 'SimpleTMDDHybrid',
        'model_kind': 'nonlinear',
        'state_names': p.state_names,
        'input_names': p.input_names,
        'output_names': p.output_names,
        't_unit': p.t_unit,
        'A_unit': p.A_unit,
        'u_unit': p.u_unit,
        'observable_units': (
            {'Cp': 'milligram / liter', 'Complex': 'milligram'}
        ),
        'observable_sources': {'Cp': 'Ac / Vc', 'Complex': 'Cplx'},
        'state_constraints': (
            {
                'Ac': 'nonnegative',
                'R': 'nonnegative',
                'Cplx': 'nonnegative',
            }
        ),
        'declared_meta': (
            {
                'family': 'simple_tmdd',
                'coordinate_system': 'amount',
                'hybrid_note': 'explicit split decomposition',
                'positivity_policy': (
                    'declared_nonnegative_metadata_only_no_clipping'
                ),
                'equivalence_note': (
                    (
                        'RHS and HYBRID split are intentionally not algebra'
                        'ically checked by the validator'
                    )
                ),
            }
        ),
        'hybrid_input_names': p.hybrid_input_names,
        'V_unit': p.V_unit,
        'C_unit': p.C_unit,
    }
    return rhs_user, meta


def make_model(params: Optional[SimpleTMDDHybridParams] = None) -> NonLinModel:
    """Factory returning the PyxCybSim NonLinModel wrapper."""
    p = nominal_params() if params is None else params
    return NonLinModel(
        name='SimpleTMDDHybrid',
        params=p,
        builder=build_rhs,
        state_names=p.state_names,
        input_names=p.input_names,
        u_dim=len(p.input_names),
    )



def build_hybrid(p: SimpleTMDDHybridParams):
    """Build parameterized hybrid matrices and additive g term."""
    K = np.zeros((3, 3), dtype=float)
    B = np.zeros((3, 1), dtype=float)
    K_unit = 1 / p.t_unit
    B_unit = p.A_unit / (p.u_unit * p.t_unit)
    K[0, 0] = (
        _to_magnitude(
            (-(p.CL / p.Vc)),
            K_unit,
            'K[Ac,Ac]',
        )
    )
    K[2, 2] = (
        _to_magnitude(
            (-(p.koff + p.kint)),
            K_unit,
            'K[Cplx,Cplx]',
        )
    )
    B[0, 0] = (
        _to_magnitude(
            1.0,
            B_unit,
            'B[Ac,u_c]',
        )
    )
    K = as_float_matrix(K, name="K")
    B = as_float_matrix(B, name="B")
    derivative_unit = p.A_unit / p.t_unit

    def g(A: np.ndarray, t: float, u_t: Any) -> np.ndarray:
        A_vec = np.asarray(A, dtype=float).reshape(-1)
        if A_vec.size != 3:
            raise ValueError(
                f"A has length {A_vec.size}, expected 3"
            )
        _ = float(t)
        if u_t is None:
            u_vec = np.zeros(1, dtype=float)
        else:
            u_vec = np.asarray(u_t, dtype=float).reshape(-1)
        if u_vec.size != 1:
            raise ValueError(
                f"u_t has length {u_vec.size}, expected 1"
            )
        _state_Ac = float(A_vec[0]) * p.A_unit
        _state_R = float(A_vec[1]) * p.A_unit
        _state_Cplx = float(A_vec[2]) * p.A_unit
        _input_u_c = float(u_vec[0]) * p.u_unit
        _aux_Cc = (_state_Ac / p.Vc)
        _aux_Bind = ((p.kon * _aux_Cc) * _state_R)
        return np.array(
            [
                _to_magnitude(
                    ((-_aux_Bind) + (p.koff * _state_Cplx)),
                    derivative_unit,
                    'HYBRID G Ac',
                ),
                _to_magnitude(
                    ((-_aux_Bind) + (p.koff * _state_Cplx)),
                    derivative_unit,
                    'HYBRID G R',
                ),
                _to_magnitude(
                    _aux_Bind,
                    derivative_unit,
                    'HYBRID G Cplx',
                ),
            ],
            dtype=float,
        )

    meta = {
        'model': 'SimpleTMDDHybrid',
        'model_kind': 'hybrid',
        'state_names': p.state_names,
        'input_names': p.hybrid_input_names,
        'output_names': p.output_names,
        't_unit': p.t_unit,
        'A_unit': p.A_unit,
        'u_unit': p.u_unit,
        'observable_units': (
            {'Cp': 'milligram / liter', 'Complex': 'milligram'}
        ),
        'observable_sources': {'Cp': 'Ac / Vc', 'Complex': 'Cplx'},
        'state_constraints': (
            {
                'Ac': 'nonnegative',
                'R': 'nonnegative',
                'Cplx': 'nonnegative',
            }
        ),
        'declared_meta': (
            {
                'family': 'simple_tmdd',
                'coordinate_system': 'amount',
                'hybrid_note': 'explicit split decomposition',
                'positivity_policy': (
                    'declared_nonnegative_metadata_only_no_clipping'
                ),
                'equivalence_note': (
                    (
                        'RHS and HYBRID split are intentionally not algebra'
                        'ically checked by the validator'
                    )
                ),
            }
        ),
        'hybrid_input_names': p.hybrid_input_names,
        'V_unit': p.V_unit,
        'C_unit': p.C_unit,
        'nonlinear_input_names': p.input_names,
    }
    return LinMatrices(K=K, B=B, meta=meta), g


def make_model_hybrid(
    params: Optional[SimpleTMDDHybridParams] = None,
) -> HybridLinNLModel:
    """Factory returning the PyxCybSim HybridLinNLModel wrapper."""
    p = nominal_params() if params is None else params
    return HybridLinNLModel(
        name='SimpleTMDDHybrid',
        params=p,
        builder=build_hybrid,
        state_names=p.state_names,
        input_names=p.hybrid_input_names,
        output_names=p.output_names,
    )

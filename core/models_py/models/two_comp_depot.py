"""Generated LINEAR model module from PyxCybSim model spec v0.1.

This file was generated from a declarative LinearModelSpec.
Edit the source .modelspec if possible, then regenerate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Tuple

import numpy as np

from core.models_py.linmodels import LinMatrices, LinModel, as_float_matrix
from core.ownSetting.units import ureg


@dataclass(frozen=True)
class TwoCompDepotParams:
    CL: Any = (1.2 * (ureg.L / ureg.h))
    Vc: Any = (10.0 * ureg.L)
    Q: Any = (2.5 * (ureg.L / ureg.h))
    Vp: Any = (20.0 * ureg.L)
    ka: Any = (0.8 * (1 / ureg.h))

    t_unit: Any = ureg.h
    A_unit: Any = ureg.mg
    u_unit: Any = (ureg.mg / ureg.h)
    V_unit: Any = ureg.L

    state_names_core: Tuple[str, ...] = ('Ac', 'Ap')
    state_names_ext: Tuple[str, ...] = ('Ac', 'Ap', 'Adep')
    input_names_core: Tuple[str, ...] = ('u_c',)
    input_names_ext: Tuple[str, ...] = ('u_c', 'u_dep')


def nominal_params() -> TwoCompDepotParams:
    """Return a fresh nominal parameter object."""
    return TwoCompDepotParams()


def _is_quantity(value: Any) -> bool:
    return hasattr(value, "to") and hasattr(value, "magnitude")


def _is_dimensionless_unit(unit: Any) -> bool:
    return bool((1 * unit).dimensionless)


def _to_magnitude(value: Any, unit: Any, name: str) -> float:
    if _is_quantity(value):
        return float(value.to(unit).magnitude)
    if _is_dimensionless_unit(unit):
        return float(value)
    raise ValueError(f"{name} must carry units convertible to {unit}")


def build_matrices(p: TwoCompDepotParams) -> LinMatrices:
    """Build continuous-time LTI matrices from parameter values."""
    Kcore = np.zeros((2, 2), dtype=float)
    Bcore = np.zeros((2, 1), dtype=float)
    Kext = np.zeros((3, 3), dtype=float)
    Bext = np.zeros((3, 2), dtype=float)
    K_unit = 1 / p.t_unit
    B_unit = p.A_unit / (p.u_unit * p.t_unit)
    Cs_core = {
        'Cp': (
            np.array(
                [
                    [
                        _to_magnitude(
                            (1.0 / p.Vc),
                            ((ureg.milligram / ureg.liter) / p.A_unit),
                            "observable 'Cp' coefficient for state 'Ac'",
                        ),
                        0.0,
                    ],
                ],
                dtype=float,
            )
        ),
        'A_total': (
            np.array(
                [
                    [
                        _to_magnitude(
                            1.0,
                            (ureg.milligram / p.A_unit),
                            "observable 'A_total' coefficient for state 'Ac'",
                        ),
                        _to_magnitude(
                            1.0,
                            (ureg.milligram / p.A_unit),
                            "observable 'A_total' coefficient for state 'Ap'",
                        ),
                    ],
                ],
                dtype=float,
            )
        ),
    }
    Cs_ext = {
        'Cp': (
            np.array(
                [
                    [
                        _to_magnitude(
                            (1.0 / p.Vc),
                            ((ureg.milligram / ureg.liter) / p.A_unit),
                            "observable 'Cp' coefficient for state 'Ac'",
                        ),
                        0.0,
                        0.0,
                    ],
                ],
                dtype=float,
            )
        ),
        'A_total': (
            np.array(
                [
                    [
                        _to_magnitude(
                            1.0,
                            (ureg.milligram / p.A_unit),
                            "observable 'A_total' coefficient for state 'Ac'",
                        ),
                        _to_magnitude(
                            1.0,
                            (ureg.milligram / p.A_unit),
                            "observable 'A_total' coefficient for state 'Ap'",
                        ),
                        _to_magnitude(
                            1.0,
                            (ureg.milligram / p.A_unit),
                            "observable 'A_total' coefficient for state 'Adep'",
                        ),
                    ],
                ],
                dtype=float,
            )
        ),
    }
    Kcore[0, 0] = (
        _to_magnitude(
            (-((p.CL / p.Vc) + (p.Q / p.Vc))),
            K_unit,
            'K[Ac,Ac]',
        )
    )
    Kcore[0, 1] = (
        _to_magnitude(
            (p.Q / p.Vp),
            K_unit,
            'K[Ac,Ap]',
        )
    )
    Kcore[1, 0] = (
        _to_magnitude(
            (p.Q / p.Vc),
            K_unit,
            'K[Ap,Ac]',
        )
    )
    Kcore[1, 1] = (
        _to_magnitude(
            ((-p.Q) / p.Vp),
            K_unit,
            'K[Ap,Ap]',
        )
    )
    Bcore[0, 0] = (
        _to_magnitude(
            1.0,
            B_unit,
            'B[Ac,u_c]',
        )
    )
    Kext[0, 0] = (
        _to_magnitude(
            (-((p.CL / p.Vc) + (p.Q / p.Vc))),
            K_unit,
            'K[Ac,Ac]',
        )
    )
    Kext[0, 1] = (
        _to_magnitude(
            (p.Q / p.Vp),
            K_unit,
            'K[Ac,Ap]',
        )
    )
    Kext[0, 2] = (
        _to_magnitude(
            p.ka,
            K_unit,
            'K[Ac,Adep]',
        )
    )
    Kext[1, 0] = (
        _to_magnitude(
            (p.Q / p.Vc),
            K_unit,
            'K[Ap,Ac]',
        )
    )
    Kext[1, 1] = (
        _to_magnitude(
            ((-p.Q) / p.Vp),
            K_unit,
            'K[Ap,Ap]',
        )
    )
    Kext[2, 2] = (
        _to_magnitude(
            (-p.ka),
            K_unit,
            'K[Adep,Adep]',
        )
    )
    Bext[0, 0] = (
        _to_magnitude(
            1.0,
            B_unit,
            'B[Ac,u_c]',
        )
    )
    Bext[2, 1] = (
        _to_magnitude(
            1.0,
            B_unit,
            'B[Adep,u_dep]',
        )
    )
    Kcore = as_float_matrix(Kcore, name="Kcore")
    Bcore = as_float_matrix(Bcore, name="Bcore")
    Kext = as_float_matrix(Kext, name="Kext")
    Bext = as_float_matrix(Bext, name="Bext")
    meta = dict(
        model='TwoCompDepot',
        variant="extended",
        core=dict(
            K=Kcore,
            B=Bcore,
            Cs=Cs_core,
            state_names=p.state_names_core,
            input_names=p.input_names_core,
            observable_units={'Cp': 'milligram / liter', 'A_total': 'milligram'},
        ),
        Cs=Cs_ext,
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
        observable_units={'Cp': 'milligram / liter', 'A_total': 'milligram'},
    )
    meta["V_unit"] = p.V_unit
    return LinMatrices(K=Kext, B=Bext, meta=meta)


def make_model(params: Optional[TwoCompDepotParams] = None) -> LinModel:
    """Factory returning the PyxCybSim LinModel wrapper."""
    p = nominal_params() if params is None else params
    return LinModel(
        name='TwoCompDepot',
        params=p,
        builder=build_matrices,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
        output_names=('Cp', 'A_total'),
    )

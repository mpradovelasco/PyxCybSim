from __future__ import annotations

import numpy as np
import pytest
from numpy.testing import assert_allclose

pytestmark = pytest.mark.sandbox

from core.models_py.specs import parse_model_spec
from core.models_py.specs.lowering import lower_linear_model_spec
from core.models_py.specs.validator import ModelSpecValidationError


VALID_TWO_COMP_DEPOT_SPEC = """
MODEL: TwoCompDepot
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

PARAMETERS:
CL = 1.2 L/h
Vc = 10.0 L
Q  = 2.5 L/h
Vp = 20.0 L
ka = 0.8 1/h

STATES CORE:
Ac
Ap

STATES EXTENDED:
Ac
Ap
Adep

INPUTS CORE:
u_c

INPUTS EXTENDED:
u_c
u_dep

KCORE NONZERO:
K[Ac,Ac] = -(CL/Vc + Q/Vc)
K[Ac,Ap] = Q/Vp
K[Ap,Ac] = Q/Vc
K[Ap,Ap] = -Q/Vp

KEXT NONZERO:
K[Ac,Ac] = -(CL/Vc + Q/Vc)
K[Ac,Ap] = Q/Vp
K[Ac,Adep] = ka
K[Ap,Ac] = Q/Vc
K[Ap,Ap] = -Q/Vp
K[Adep,Adep] = -ka

BCORE NONZERO:
B[Ac,u_c] = 1

BEXT NONZERO:
B[Ac,u_c] = 1
B[Adep,u_dep] = 1

OBSERVABLES CORE:
Cp = Ac / Vc
A_total = Ac + Ap

OBSERVABLES EXTENDED:
Cp = Ac / Vc
A_total = Ac + Ap + Adep
"""


def _replace(spec: str, old: str, new: str) -> str:
    assert old in spec
    return spec.replace(old, new, 1)


def test_lower_two_comp_depot_shapes_and_names():
    spec = parse_model_spec(VALID_TWO_COMP_DEPOT_SPEC)

    lowered = lower_linear_model_spec(spec)

    assert lowered.core.K.shape == (2, 2)
    assert lowered.core.B.shape == (2, 1)
    assert lowered.extended.K.shape == (3, 3)
    assert lowered.extended.B.shape == (3, 2)
    assert lowered.core.state_names == ("Ac", "Ap")
    assert lowered.extended.state_names == ("Ac", "Ap", "Adep")
    assert lowered.core.input_names == ("u_c",)
    assert lowered.extended.input_names == ("u_c", "u_dep")


def test_lower_two_comp_depot_numeric_values():
    spec = parse_model_spec(VALID_TWO_COMP_DEPOT_SPEC)

    lowered = lower_linear_model_spec(spec)

    expected_core_k = np.array(
        [
            [-(0.12 + 0.25), 0.125],
            [0.25, -0.125],
        ]
    )
    expected_extended_k = np.array(
        [
            [-(0.12 + 0.25), 0.125, 0.8],
            [0.25, -0.125, 0.0],
            [0.0, 0.0, -0.8],
        ]
    )
    expected_core_b = np.array([[1.0], [0.0]])
    expected_extended_b = np.array(
        [
            [1.0, 0.0],
            [0.0, 0.0],
            [0.0, 1.0],
        ]
    )

    assert_allclose(lowered.core.K, expected_core_k)
    assert_allclose(lowered.extended.K, expected_extended_k)
    assert_allclose(lowered.core.B, expected_core_b)
    assert_allclose(lowered.extended.B, expected_extended_b)


def test_lowering_calls_validator_by_default():
    spec = parse_model_spec(
        _replace(VALID_TWO_COMP_DEPOT_SPEC, "K[Ac,Ac] = -(CL/Vc + Q/Vc)", "K[Ac,Ac] = -CL")
    )

    with pytest.raises(ModelSpecValidationError):
        lower_linear_model_spec(spec)


def test_observable_units_are_preserved():
    spec = parse_model_spec(VALID_TWO_COMP_DEPOT_SPEC)

    lowered = lower_linear_model_spec(spec)

    assert {"Cp", "A_total"} <= set(lowered.core.observable_units)
    assert {"Cp", "A_total"} <= set(lowered.extended.observable_units)
    assert lowered.core.observable_values == {}
    assert lowered.extended.observable_values == {}
    assert lowered.validation_report is not None

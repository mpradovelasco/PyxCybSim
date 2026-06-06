from __future__ import annotations

import numpy as np
import pytest
from numpy.testing import assert_allclose

from core.models_py.specs import parse_model_spec
from core.models_py.specs.nonlinear_lowering import lower_nonlinear_model_spec
from core.models_py.specs.nonlinear_validator import NonlinearModelSpecValidationError

pytestmark = pytest.mark.sandbox


VALID_HYBRID_SPEC = """
MODEL: SimpleTMDDHybrid
TYPE: nonlinear
VERSION: 0.1

UNITS:
time: day
amount: mg
input: mg/day
volume: L
concentration: mg/L

PARAMETERS:
CL = 0.2 L/day
Vc = 3.0 L
kon = 0.8 L/(mg*day)
koff = 0.1 1/day
kint = 0.05 1/day

STATES:
Ac
R
Cplx

INPUTS:
u_c

AUX:
Cc = Ac / Vc

RHS:
d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx
d/dt R = -kon*Cc*R + koff*Cplx
d/dt Cplx = kon*Cc*R - (koff + kint)*Cplx

HYBRID INPUTS:
u_c

HYBRID K NONZERO:
K[Ac,Ac] = -(CL/Vc)
K[Cplx,Cplx] = -(koff + kint)

HYBRID B NONZERO:
B[Ac,u_c] = 1

HYBRID G:
g[Ac] = -kon*Cc*R + koff*Cplx
g[R] = -kon*Cc*R + koff*Cplx
g[Cplx] = kon*Cc*R
"""


ASYMMETRIC_HYBRID_SPEC = """
MODEL: AsymmetricHybrid
TYPE: nonlinear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h

PARAMETERS:
k12 = 0.2 1/h
k21 = 0.3 1/h

STATES:
A1
A2

INPUTS:
u

RHS:
d/dt A1 = -k12*A1 + k21*A2 + u
d/dt A2 = k12*A1 - k21*A2

HYBRID INPUTS:
u

HYBRID K NONZERO:
K[A1,A2] = k21
K[A2,A1] = k12

HYBRID B NONZERO:
B[A1,u] = 1

HYBRID G:
g[A1] = 0
g[A2] = 0
"""


def test_lower_valid_hybrid_spec_builds_nominal_k_b():
    hybrid = lower_nonlinear_model_spec(parse_model_spec(VALID_HYBRID_SPEC)).hybrid

    assert hybrid is not None
    assert hybrid.K.shape == (3, 3)
    assert hybrid.B.shape == (3, 1)
    assert hybrid.input_names == ("u_c",)


def test_lower_hybrid_numeric_values_nominal():
    hybrid = lower_nonlinear_model_spec(parse_model_spec(VALID_HYBRID_SPEC)).hybrid
    assert hybrid is not None

    assert_allclose(
        hybrid.K,
        np.array(
            [
                [-0.2 / 3.0, 0.0, 0.0],
                [0.0, 0.0, 0.0],
                [0.0, 0.0, -0.15],
            ]
        ),
    )
    assert_allclose(hybrid.B, np.array([[1.0], [0.0], [0.0]]))


def test_lower_hybrid_preserves_g_expressions_and_units():
    hybrid = lower_nonlinear_model_spec(parse_model_spec(VALID_HYBRID_SPEC)).hybrid
    assert hybrid is not None

    assert tuple(hybrid.g) == ("Ac", "R", "Cplx")
    assert all(not callable(entry.expr) for entry in hybrid.g.values())
    assert all(hybrid.g_units.values())
    assert set(hybrid.K_units) == {"K[Ac,Ac]", "K[Cplx,Cplx]"}
    assert set(hybrid.B_units) == {"B[Ac,u_c]"}


def test_lower_hybrid_k_destination_origin_convention():
    hybrid = lower_nonlinear_model_spec(parse_model_spec(ASYMMETRIC_HYBRID_SPEC)).hybrid
    assert hybrid is not None

    assert hybrid.K[0, 1] == pytest.approx(0.3)
    assert hybrid.K[1, 0] == pytest.approx(0.2)


def test_lower_hybrid_validate_true_raises_on_invalid_k():
    invalid = VALID_HYBRID_SPEC.replace(
        "K[Ac,Ac] = -(CL/Vc)",
        "K[Ac,Ac] = -CL",
        1,
    )

    with pytest.raises(NonlinearModelSpecValidationError, match="HYBRID K"):
        lower_nonlinear_model_spec(parse_model_spec(invalid))

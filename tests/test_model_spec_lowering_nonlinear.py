from __future__ import annotations

import pytest

from core.models_py.specs import parse_model_spec
from core.models_py.specs.expressions import ExprNode
from core.models_py.specs.nonlinear_lowering import (
    LoweredNonlinearModelSpec,
    NonlinearModelSpecLoweringError,
    lower_nonlinear_model_spec,
)
from core.models_py.specs.nonlinear_validator import NonlinearModelSpecValidationError

pytestmark = pytest.mark.sandbox


VALID_NONLINEAR_SPEC = """
MODEL: SimpleTMDD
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

OBSERVABLES:
Cp = Ac / Vc
Complex = Cplx

STATE CONSTRAINTS:
Ac: nonnegative
R: nonnegative
Cplx: nonnegative

META:
family = simple_tmdd
"""


def test_lower_valid_nonlinear_spec_metadata():
    lowered = lower_nonlinear_model_spec(parse_model_spec(VALID_NONLINEAR_SPEC))

    assert isinstance(lowered, LoweredNonlinearModelSpec)
    assert lowered.model_name == "SimpleTMDD"
    assert lowered.version == "0.1"
    assert lowered.state_names == ("Ac", "R", "Cplx")
    assert lowered.input_names == ("u_c",)
    assert tuple(lowered.aux) == ("Cc",)
    assert tuple(lowered.rhs) == ("Ac", "R", "Cplx")
    assert tuple(lowered.observables) == ("Cp", "Complex")
    assert lowered.state_constraints == {
        "Ac": "nonnegative",
        "R": "nonnegative",
        "Cplx": "nonnegative",
    }
    assert lowered.meta == {"family": "simple_tmdd"}
    assert lowered.hybrid is None
    assert lowered.validation_report is not None
    assert lowered.validation_report.ok


def test_lower_nonlinear_observable_units_and_expressions_preserved():
    lowered = lower_nonlinear_model_spec(parse_model_spec(VALID_NONLINEAR_SPEC))

    assert lowered.observable_units["Cp"]
    assert lowered.observable_units["Complex"]
    assert isinstance(lowered.aux["Cc"].expr, ExprNode)
    assert isinstance(lowered.rhs["Ac"].expr, ExprNode)
    assert isinstance(lowered.observables["Cp"].expr, ExprNode)


def test_lower_nonlinear_validate_true_raises_on_invalid_spec():
    invalid = VALID_NONLINEAR_SPEC.replace(
        "d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx",
        "d/dt Ac = CL",
        1,
    )

    with pytest.raises(NonlinearModelSpecValidationError, match="RHS"):
        lower_nonlinear_model_spec(parse_model_spec(invalid))


def test_lower_nonlinear_validate_false_still_fails_cleanly_when_needed():
    invalid = VALID_NONLINEAR_SPEC.replace(
        "koff = 0.1 1/day",
        "koff = 0.1 definitely_not_a_unit",
        1,
    )

    with pytest.raises(NonlinearModelSpecLoweringError, match="koff"):
        lower_nonlinear_model_spec(parse_model_spec(invalid), validate=False)


def test_lowering_preserves_expressions_without_creating_callables():
    lowered = lower_nonlinear_model_spec(parse_model_spec(VALID_NONLINEAR_SPEC))

    assert all(not callable(item.expr) for item in lowered.aux.values())
    assert all(not callable(item.expr) for item in lowered.rhs.values())
    assert all(not callable(item.expr) for item in lowered.observables.values())
    assert not hasattr(lowered, "build_rhs")
    assert not hasattr(lowered, "make_model")

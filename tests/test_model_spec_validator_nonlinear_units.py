from __future__ import annotations

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import parse_model_spec
from core.models_py.specs.nonlinear_validator import (
    NonlinearModelSpecValidationError,
    validate_nonlinear_model_spec,
)
from core.ownSetting.units import ureg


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
"""


def _replace(old: str, new: str) -> str:
    assert old in VALID_NONLINEAR_SPEC
    return VALID_NONLINEAR_SPEC.replace(old, new, 1)


def _codes(exc: NonlinearModelSpecValidationError) -> set[str]:
    return {issue.code for issue in exc.report.errors}


def _compatible(unit_text: str | None, expected: str) -> bool:
    assert unit_text is not None
    try:
        (1 * ureg.parse_units(unit_text)).to(ureg.parse_units(expected))
        return True
    except Exception:
        return False


def test_valid_nonlinear_spec_passes_dimensional_validation():
    report = validate_nonlinear_model_spec(parse_model_spec(VALID_NONLINEAR_SPEC))

    assert report.ok
    assert _compatible(report.aux_results["Cc"].inferred_unit, "mg/L")
    assert all(_compatible(result.inferred_unit, "mg/day") for result in report.rhs_results.values())
    assert _compatible(report.observable_results["Cp"].inferred_unit, "mg/L")
    assert _compatible(report.observable_results["Complex"].inferred_unit, "mg")


def test_input_unit_must_be_amount_per_time():
    spec = parse_model_spec(_replace("input: mg/day", "input: mg"))

    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(spec)

    assert "E_NL_INPUT_UNIT" in _codes(exc_info.value)


def test_rhs_must_be_amount_per_time():
    spec = parse_model_spec(
        _replace(
            "d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx",
            "d/dt Ac = CL",
        )
    )

    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(spec)

    assert "E_NL_RHS_DIMENSION" in _codes(exc_info.value)
    assert "RHS" in str(exc_info.value)
    assert "Ac" in str(exc_info.value)


def test_raise_on_error_false_returns_rhs_error_report():
    spec = parse_model_spec(
        _replace(
            "d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx",
            "d/dt Ac = CL",
        )
    )

    report = validate_nonlinear_model_spec(spec, raise_on_error=False)

    assert report.ok is False
    assert report.errors
    assert "E_NL_RHS_DIMENSION" in {issue.code for issue in report.errors}
    with pytest.raises(NonlinearModelSpecValidationError):
        validate_nonlinear_model_spec(spec, raise_on_error=True)


def test_chained_aux_units_propagate_into_rhs():
    spec = parse_model_spec(
        _replace(
            "Cc = Ac / Vc",
            "Cc = Ac / Vc\nBind = kon * Cc * R",
        ).replace(
            "d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx",
            "d/dt Ac = u_c - (CL/Vc)*Ac - Bind + koff*Cplx",
            1,
        )
    )

    report = validate_nonlinear_model_spec(spec)

    assert report.ok
    assert _compatible(report.aux_results["Cc"].inferred_unit, "mg/L")
    assert _compatible(report.aux_results["Bind"].inferred_unit, "mg/day")


def test_numeric_zero_rhs_is_valid_but_nonzero_dimensionless_rhs_is_not():
    zero_spec = parse_model_spec(
        _replace(
            "d/dt Cplx = kon*Cc*R - (koff + kint)*Cplx",
            "d/dt Cplx = 0",
        )
    )

    zero_report = validate_nonlinear_model_spec(zero_spec)

    assert zero_report.ok
    assert _compatible(zero_report.rhs_results["Cplx"].inferred_unit, "mg/day")

    nonzero_spec = parse_model_spec(
        _replace(
            "d/dt Cplx = kon*Cc*R - (koff + kint)*Cplx",
            "d/dt Cplx = 1",
        )
    )
    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(nonzero_spec)

    assert "E_NL_RHS_DIMENSION" in _codes(exc_info.value)


def test_aux_unit_mismatch_reported():
    spec = parse_model_spec(_replace("Cc = Ac / Vc", "Cc = Ac + Vc"))

    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(spec)

    assert "E_NL_EXPR_UNIT_ADD" in _codes(exc_info.value)
    assert exc_info.value.report.aux_results["Cc"].inferred_unit is None


def test_observable_units_are_inferred():
    report = validate_nonlinear_model_spec(parse_model_spec(VALID_NONLINEAR_SPEC))

    assert _compatible(report.observable_results["Cp"].inferred_unit, "mg/L")
    assert _compatible(report.observable_results["Complex"].inferred_unit, "mg")


def test_observable_unit_mismatch_reported():
    spec = parse_model_spec(_replace("Complex = Cplx", "Complex = Cplx + Vc"))

    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(spec)

    assert "E_NL_EXPR_UNIT_ADD" in _codes(exc_info.value)


def test_bad_parameter_unit_reported():
    spec = parse_model_spec(_replace("CL = 0.2 L/day", "CL = 0.2 definitely_not_a_unit"))

    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(spec)

    assert "E_NL_PARAM_UNIT" in _codes(exc_info.value)


def test_report_returned_without_raise():
    spec = parse_model_spec(_replace("input: mg/day", "input: mg"))

    report = validate_nonlinear_model_spec(spec, raise_on_error=False)

    assert not report.ok
    assert "E_NL_INPUT_UNIT" in {issue.code for issue in report.errors}

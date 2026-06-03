from __future__ import annotations

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import parse_model_spec
from core.models_py.specs.validator import (
    ModelSpecValidationError,
    validate_linear_model_spec,
)
from core.ownSetting.units import ureg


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


def _issue_codes(exc: ModelSpecValidationError) -> set[str]:
    return {issue.code for issue in exc.report.errors}


def _unit_compatible(unit_text: str, expected: str) -> bool:
    try:
        (1 * ureg.parse_units(unit_text)).to(ureg.parse_units(expected))
        return True
    except Exception:
        return False


def test_valid_two_comp_depot_passes_dimensional_validation():
    spec = parse_model_spec(VALID_TWO_COMP_DEPOT_SPEC)

    report = validate_linear_model_spec(spec)

    assert report.ok
    assert report.errors == ()
    assert "Cp" in report.core_observable_units
    assert "A_total" in report.core_observable_units
    assert "Cp" in report.observable_results_core
    assert report.observable_results_core["Cp"].issues == ()


def test_input_unit_must_be_amount_per_time():
    spec = parse_model_spec(_replace(VALID_TWO_COMP_DEPOT_SPEC, "input: mg/h", "input: mg"))

    with pytest.raises(ModelSpecValidationError) as exc_info:
        validate_linear_model_spec(spec)
    assert "E_INPUT_UNIT" in _issue_codes(exc_info.value)

    report = validate_linear_model_spec(spec, raise_on_error=False)
    assert not report.ok
    assert "E_INPUT_UNIT" in {issue.code for issue in report.errors}


def test_k_entry_must_have_inverse_time_dimension():
    spec = parse_model_spec(
        _replace(VALID_TWO_COMP_DEPOT_SPEC, "K[Ac,Ac] = -(CL/Vc + Q/Vc)", "K[Ac,Ac] = -CL")
    )

    with pytest.raises(ModelSpecValidationError) as exc_info:
        validate_linear_model_spec(spec)

    assert "E_K_DIMENSION" in _issue_codes(exc_info.value)


def test_b_entry_dimension_checked():
    spec = parse_model_spec(_replace(VALID_TWO_COMP_DEPOT_SPEC, "B[Ac,u_c] = 1", "B[Ac,u_c] = CL"))

    with pytest.raises(ModelSpecValidationError) as exc_info:
        validate_linear_model_spec(spec)

    assert "E_B_DIMENSION" in _issue_codes(exc_info.value)


def test_parameter_unit_parse_error_reported():
    spec = parse_model_spec(
        _replace(VALID_TWO_COMP_DEPOT_SPEC, "CL = 1.2 L/h", "CL = 1.2 definitely_not_a_unit")
    )

    with pytest.raises(ModelSpecValidationError) as exc_info:
        validate_linear_model_spec(spec)

    assert "E_PARAM_UNIT" in _issue_codes(exc_info.value)


def test_addition_dimension_mismatch_in_k_reported():
    spec = parse_model_spec(
        _replace(
            VALID_TWO_COMP_DEPOT_SPEC,
            "K[Ac,Ac] = -(CL/Vc + Q/Vc)",
            "K[Ac,Ac] = -(CL + Vc)",
        )
    )

    with pytest.raises(ModelSpecValidationError) as exc_info:
        validate_linear_model_spec(spec)

    assert "E_EXPR_UNIT_ADD" in _issue_codes(exc_info.value)


def test_observable_units_are_inferred():
    spec = parse_model_spec(VALID_TWO_COMP_DEPOT_SPEC)

    report = validate_linear_model_spec(spec)

    assert _unit_compatible(report.core_observable_units["Cp"], "mg/L")
    assert _unit_compatible(report.core_observable_units["A_total"], "mg")
    assert _unit_compatible(report.extended_observable_units["Cp"], "mg/L")
    assert _unit_compatible(report.extended_observable_units["A_total"], "mg")


def test_validation_report_returned_without_raise():
    spec = parse_model_spec(_replace(VALID_TWO_COMP_DEPOT_SPEC, "input: mg/h", "input: mg"))

    report = validate_linear_model_spec(spec, raise_on_error=False)

    assert not report.ok
    assert report.errors
    assert "E_INPUT_UNIT" in {issue.code for issue in report.errors}

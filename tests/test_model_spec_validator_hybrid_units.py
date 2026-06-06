from __future__ import annotations

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import parse_model_spec
from core.models_py.specs.nonlinear_validator import (
    NonlinearModelSpecValidationError,
    validate_nonlinear_model_spec,
)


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

OBSERVABLES:
Cp = Ac / Vc
Complex = Cplx

STATE CONSTRAINTS:
Ac: nonnegative
R: nonnegative
Cplx: nonnegative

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


def _replace(old: str, new: str) -> str:
    assert old in VALID_HYBRID_SPEC
    return VALID_HYBRID_SPEC.replace(old, new, 1)


def _codes(exc: NonlinearModelSpecValidationError) -> set[str]:
    return {issue.code for issue in exc.report.errors}


def test_valid_hybrid_spec_passes_dimensional_validation():
    report = validate_nonlinear_model_spec(parse_model_spec(VALID_HYBRID_SPEC))

    assert report.ok
    assert set(report.hybrid_k_units) == {"K[Ac,Ac]", "K[Cplx,Cplx]"}
    assert set(report.hybrid_b_units) == {"B[Ac,u_c]"}
    assert set(report.hybrid_g_results) == {"Ac", "R", "Cplx"}


def test_hybrid_k_must_be_inverse_time():
    spec = parse_model_spec(_replace("K[Ac,Ac] = -(CL/Vc)", "K[Ac,Ac] = -CL"))

    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(spec)

    assert "E_NL_HYBRID_K_DIMENSION" in _codes(exc_info.value)
    assert "HYBRID K" in str(exc_info.value)
    assert "K[Ac,Ac]" in str(exc_info.value)


def test_dimensionless_hybrid_k_is_not_accepted_by_zero_policy():
    spec = parse_model_spec(_replace("K[Ac,Ac] = -(CL/Vc)", "K[Ac,Ac] = 1"))

    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(spec)

    assert "E_NL_HYBRID_K_DIMENSION" in _codes(exc_info.value)


def test_hybrid_b_dimension_checked():
    spec = parse_model_spec(_replace("B[Ac,u_c] = 1", "B[Ac,u_c] = CL"))

    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(spec)

    assert "E_NL_HYBRID_B_DIMENSION" in _codes(exc_info.value)
    assert "HYBRID B" in str(exc_info.value)
    assert "B[Ac,u_c]" in str(exc_info.value)


def test_hybrid_g_must_be_amount_per_time():
    spec = parse_model_spec(_replace("g[Ac] = -kon*Cc*R + koff*Cplx", "g[Ac] = CL"))

    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(spec)

    assert "E_NL_HYBRID_G_DIMENSION" in _codes(exc_info.value)
    assert "HYBRID G" in str(exc_info.value)
    assert "Ac" in str(exc_info.value)


def test_explicit_zero_hybrid_g_is_valid_but_nonzero_dimensionless_g_is_not():
    zero_spec = parse_model_spec(
        _replace("g[R] = -kon*Cc*R + koff*Cplx", "g[R] = 0")
    )

    zero_report = validate_nonlinear_model_spec(zero_spec)

    assert zero_report.ok
    assert zero_report.hybrid_g_results["R"].inferred_unit != "dimensionless"

    nonzero_spec = parse_model_spec(
        _replace("g[R] = -kon*Cc*R + koff*Cplx", "g[R] = 1")
    )
    with pytest.raises(NonlinearModelSpecValidationError) as exc_info:
        validate_nonlinear_model_spec(nonzero_spec)

    assert "E_NL_HYBRID_G_DIMENSION" in _codes(exc_info.value)


def test_hybrid_g_can_use_hybrid_inputs():
    spec = parse_model_spec(
        _replace(
            "g[Ac] = -kon*Cc*R + koff*Cplx",
            "g[Ac] = u_c - kon*Cc*R + koff*Cplx",
        )
    )

    assert validate_nonlinear_model_spec(spec).ok


def test_hybrid_equivalence_is_not_checked():
    spec = parse_model_spec(
        _replace(
            "g[Ac] = -kon*Cc*R + koff*Cplx",
            "g[Ac] = u_c",
        )
    )

    assert validate_nonlinear_model_spec(spec).ok

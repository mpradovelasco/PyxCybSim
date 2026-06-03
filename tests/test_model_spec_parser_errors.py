from __future__ import annotations

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import ModelSpecParseError, parse_model_spec


def _minimal_spec() -> str:
    return """
MODEL: OneComp
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h

PARAMETERS:
CL = 1.0 1/h
Vc = 10.0 L

STATES CORE:
Ac

STATES EXTENDED:
Ac

INPUTS CORE:
u_c

INPUTS EXTENDED:
u_c

KCORE NONZERO:
K[Ac,Ac] = -CL/Vc

KEXT NONZERO:
K[Ac,Ac] = -CL/Vc

BCORE NONZERO:
B[Ac,u_c] = 1

BEXT NONZERO:
B[Ac,u_c] = 1
"""


def _replace(spec: str, old: str, new: str) -> str:
    assert old in spec
    return spec.replace(old, new, 1)


def test_type_nonlinear_rejected():
    spec = _replace(_minimal_spec(), "TYPE: linear", "TYPE: nonlinear")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_unknown_type_rejected():
    spec = _replace(_minimal_spec(), "TYPE: linear", "TYPE: hybrid")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_wrong_version_rejected():
    spec = _replace(_minimal_spec(), "VERSION: 0.1", "VERSION: 0.2")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_unknown_section_rejected():
    spec = _replace(_minimal_spec(), "PARAMETERS:", "UNKNOWN SECTION:\nfoo\n\nPARAMETERS:")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_duplicate_section_rejected():
    spec = _replace(_minimal_spec(), "PARAMETERS:", "UNITS:\ntime: h\n\nPARAMETERS:")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_duplicate_parameter_rejected():
    spec = _replace(_minimal_spec(), "Vc = 10.0 L", "CL = 2.0 1/h")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_duplicate_state_rejected():
    spec = _replace(_minimal_spec(), "STATES CORE:\nAc", "STATES CORE:\nAc\nAc")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_duplicate_input_rejected():
    spec = _replace(_minimal_spec(), "INPUTS CORE:\nu_c", "INPUTS CORE:\nu_c\nu_c")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_duplicate_matrix_entry_rejected():
    spec = _replace(
        _minimal_spec(),
        "KCORE NONZERO:\nK[Ac,Ac] = -CL/Vc",
        "KCORE NONZERO:\nK[Ac,Ac] = -CL/Vc\nK[Ac,Ac] = -CL/Vc",
    )

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_undefined_parameter_symbol_in_k_rejected():
    spec = _replace(_minimal_spec(), "CL = 1.0 1/h\n", "")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_state_symbol_in_k_coefficient_rejected():
    spec = _replace(_minimal_spec(), "K[Ac,Ac] = -CL/Vc", "K[Ac,Ac] = -Ac/Vc")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_input_symbol_in_observable_rejected():
    spec = _minimal_spec() + "\nOBSERVABLES CORE:\nCp = u_c / Vc\n"

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_function_expression_rejected():
    spec = _replace(_minimal_spec(), "K[Ac,Ac] = -CL/Vc", "K[Ac,Ac] = -exp(CL)")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_power_expression_rejected():
    spec = _replace(_minimal_spec(), "K[Ac,Ac] = -CL/Vc", "K[Ac,Ac] = -CL^2")

    with pytest.raises(ModelSpecParseError):
        parse_model_spec(spec)


def test_expression_error_message_includes_line_and_section():
    spec = _replace(_minimal_spec(), "K[Ac,Ac] = -CL/Vc", "K[Ac,Ac] = -CL^2")

    with pytest.raises(ModelSpecParseError) as exc_info:
        parse_model_spec(spec)

    message = str(exc_info.value)
    assert "Line " in message
    assert "section KCORE NONZERO" in message

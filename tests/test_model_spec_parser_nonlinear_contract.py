from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from core.models_py.specs import (
    AuxSpec,
    GEntrySpec,
    HybridSpec,
    LinearModelSpec,
    ModelSpecParseError,
    NonlinearModelSpec,
    RhsSpec,
    StateConstraintSpec,
    parse_model_spec,
    parse_nonlinear_model_spec,
)

pytestmark = pytest.mark.sandbox

NONLINEAR_CONTRACT_SPEC = """
MODEL: OrderedNonlinear
TYPE: nonlinear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h

PARAMETERS:
k = 0.5 1/h

STATES:
Z
A

INPUTS:
u_z
u_a

AUX:
scaled = A / k

RHS:
d/dt A = u_a - k*A
d/dt Z = u_z + k*A

STATE CONSTRAINTS:
Z: nonnegative

META:
family = parser_contract
notes = metadata is inert
"""

HYBRID_CONTRACT_BLOCK = """
HYBRID INPUTS:
u_a
u_z

HYBRID K NONZERO:
K[A,A] = -k

HYBRID B NONZERO:
B[A,u_a] = 1
B[Z,u_z] = 1

HYBRID G:
g[A] = u_a + scaled
g[Z] = k*A + u_z
"""

LINEAR_CONTRACT_SPEC = """
MODEL: LinearDispatch
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h

PARAMETERS:
k = 0.5 1/h

STATES CORE:
A

STATES EXTENDED:
A

INPUTS CORE:
u

INPUTS EXTENDED:
u

KCORE NONZERO:
K[A,A] = -k

KEXT NONZERO:
K[A,A] = -k

BCORE NONZERO:
B[A,u] = 1

BEXT NONZERO:
B[A,u] = 1
"""


def _run_import_check(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )


def _replace(text: str, old: str, new: str) -> str:
    assert old in text
    return text.replace(old, new, 1)


def test_public_dispatch_contract():
    nonlinear = parse_model_spec(NONLINEAR_CONTRACT_SPEC)
    linear = parse_model_spec(LINEAR_CONTRACT_SPEC)

    assert isinstance(nonlinear, NonlinearModelSpec)
    assert parse_nonlinear_model_spec(NONLINEAR_CONTRACT_SPEC) == nonlinear
    assert isinstance(linear, LinearModelSpec)

    with pytest.raises(ModelSpecParseError, match="unknown TYPE"):
        parse_model_spec(_replace(NONLINEAR_CONTRACT_SPEC, "TYPE: nonlinear", "TYPE: other"))
    with pytest.raises(ModelSpecParseError, match="VERSION"):
        parse_model_spec(_replace(NONLINEAR_CONTRACT_SPEC, "VERSION: 0.1", "VERSION: 0.2"))
    with pytest.raises(ModelSpecParseError, match="expected TYPE: nonlinear"):
        parse_nonlinear_model_spec(LINEAR_CONTRACT_SPEC)


def test_order_and_metadata_contracts_are_preserved():
    spec = parse_model_spec(NONLINEAR_CONTRACT_SPEC + HYBRID_CONTRACT_BLOCK)

    assert isinstance(spec, NonlinearModelSpec)
    assert spec.state_names == ("Z", "A")
    assert spec.input_names == ("u_z", "u_a")
    assert tuple(entry.state for entry in spec.rhs) == ("Z", "A")
    assert spec.hybrid is not None
    assert spec.hybrid.input_names == ("u_a", "u_z")
    assert tuple(entry.state for entry in spec.hybrid.g_entries) == ("Z", "A")
    assert spec.meta == {"family": "parser_contract", "notes": "metadata is inert"}


def test_state_constraint_is_declarative_metadata_only():
    spec = parse_model_spec(NONLINEAR_CONTRACT_SPEC)

    assert isinstance(spec, NonlinearModelSpec)
    assert spec.state_constraints == (
        StateConstraintSpec(
            state="Z",
            constraint="nonnegative",
            source="Z: nonnegative",
        ),
    )
    assert not hasattr(spec, "rhs_callable")
    assert not hasattr(spec.state_constraints[0], "clip")


def test_complete_hybrid_accepts_allowed_g_symbols_and_partial_block_fails():
    spec = parse_model_spec(NONLINEAR_CONTRACT_SPEC + HYBRID_CONTRACT_BLOCK)

    assert isinstance(spec, NonlinearModelSpec)
    assert spec.hybrid is not None
    assert spec.hybrid.g_entries[0].source == "k*A + u_z"
    assert spec.hybrid.g_entries[1].source == "u_a + scaled"

    with pytest.raises(ModelSpecParseError, match="incomplete hybrid block"):
        parse_model_spec(NONLINEAR_CONTRACT_SPEC + "\nHYBRID INPUTS:\nu_a\n")


def test_symbol_restriction_contracts_remain_structural():
    with pytest.raises(ModelSpecParseError, match="cannot reference inputs"):
        parse_model_spec(
            NONLINEAR_CONTRACT_SPEC.replace(
                "STATE CONSTRAINTS:",
                "OBSERVABLES:\nforced = Z + u_z\n\nSTATE CONSTRAINTS:",
            )
        )
    with pytest.raises(ModelSpecParseError, match="parameters only"):
        parse_model_spec(
            NONLINEAR_CONTRACT_SPEC
            + HYBRID_CONTRACT_BLOCK.replace("K[A,A] = -k", "K[A,A] = -A")
        )
    with pytest.raises(ModelSpecParseError, match="parameters only"):
        parse_model_spec(
            NONLINEAR_CONTRACT_SPEC
            + HYBRID_CONTRACT_BLOCK.replace("B[A,u_a] = 1", "B[A,u_a] = u_a")
        )


@pytest.mark.parametrize(
    ("text", "terms"),
    [
        (
            _replace(NONLINEAR_CONTRACT_SPEC, "d/dt A = u_a - k*A\n", ""),
            ("RHS", "A"),
        ),
        (
            _replace(NONLINEAR_CONTRACT_SPEC, "d/dt A = u_a - k*A", "d/dt A = A^2"),
            ("Line ", "section RHS"),
        ),
        (
            NONLINEAR_CONTRACT_SPEC + "\nAUX:\nsecond = Z\n",
            ("duplicate section", "AUX"),
        ),
        (
            NONLINEAR_CONTRACT_SPEC + "\nUNKNOWN:\nvalue\n",
            ("unknown section", "UNKNOWN"),
        ),
    ],
)
def test_representative_errors_include_diagnostic_context(text, terms):
    with pytest.raises(ModelSpecParseError) as exc_info:
        parse_model_spec(text)

    message = str(exc_info.value)
    for term in terms:
        assert term in message


def test_public_specs_import_contract_is_lightweight():
    code = (
        "import sys;"
        "import core.models_py.specs;"
        "from core.models_py.specs import "
        "AuxSpec,GEntrySpec,HybridSpec,NonlinearModelSpec,RhsSpec,"
        "StateConstraintSpec,parse_model_spec;"
        "heavy={'numpy','scipy','pandas','sympy','pint'};"
        "loaded=sorted(heavy & set(sys.modules));"
        "print(','.join(loaded));"
        "raise SystemExit(1 if loaded else 0)"
    )

    result = _run_import_check(code)

    assert result.returncode == 0, result.stdout + result.stderr


def test_public_common_ir_names_and_linmodel_import_succeed():
    assert all(
        cls.__module__ == "core.models_py.specs.ir"
        for cls in (
            AuxSpec,
            RhsSpec,
            GEntrySpec,
            StateConstraintSpec,
            HybridSpec,
            NonlinearModelSpec,
        )
    )

    result = _run_import_check("from core.models_py import LinModel; print(LinModel.__name__)")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "LinModel" in result.stdout


def test_common_ir_docstrings_describe_parser_only_boundaries():
    docstrings = [
        AuxSpec.__doc__,
        RhsSpec.__doc__,
        GEntrySpec.__doc__,
        StateConstraintSpec.__doc__,
        HybridSpec.__doc__,
        NonlinearModelSpec.__doc__,
    ]

    assert all(docstring for docstring in docstrings)
    combined = " ".join(docstrings).lower()
    assert "declarative" in combined
    assert "dimensional validation" in combined
    assert "runtime" in combined
    assert "clipping" in combined
    assert "not inferred" in combined
    assert "consolidated" in combined

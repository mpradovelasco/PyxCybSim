from __future__ import annotations

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import LinearModelSpec, ModelSpecParseError, parse_model_spec


BASE_SPEC = """
MODEL: MinimalNL
TYPE: nonlinear
VERSION: 0.1

UNITS:
time: day
amount: mg
input: mg/day

PARAMETERS:
k = 0.2 1/day

STATES:
A
B

INPUTS:
u

AUX:
C = A / k

RHS:
d/dt A = u - k*A
d/dt B = k*A

OBSERVABLES:
Total = A + B

STATE CONSTRAINTS:
A: nonnegative
B: nonnegative
"""

HYBRID_BLOCK = """
HYBRID INPUTS:
u

HYBRID K NONZERO:
K[A,A] = -k

HYBRID B NONZERO:
B[A,u] = 1

HYBRID G:
g[A] = 0
g[B] = k*A
"""

LINEAR_SPEC = """
MODEL: OneComp
TYPE: linear
VERSION: 0.1

UNITS:
time: day
amount: mg
input: mg/day

PARAMETERS:
k = 0.2 1/day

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


def _replace(old: str, new: str, *, text: str = BASE_SPEC) -> str:
    assert old in text
    return text.replace(old, new, 1)


def _assert_parse_error(text: str, match: str | None = None) -> None:
    with pytest.raises(ModelSpecParseError, match=match):
        parse_model_spec(text)


def test_missing_rhs_section_rejected():
    _assert_parse_error(_replace("RHS:\nd/dt A = u - k*A\nd/dt B = k*A\n\n", ""), "RHS")


def test_missing_rhs_for_state_rejected():
    _assert_parse_error(_replace("d/dt B = k*A\n", ""), "missing RHS")


def test_duplicate_rhs_rejected():
    _assert_parse_error(_replace("d/dt B = k*A", "d/dt B = k*A\nd/dt A = 0"), "duplicate RHS")


def test_rhs_for_unknown_state_rejected():
    _assert_parse_error(_replace("d/dt B = k*A", "d/dt X = k*A"), "not declared")


def test_duplicate_aux_name_rejected():
    _assert_parse_error(_replace("C = A / k", "C = A / k\nC = B / k"), "duplicate auxiliary")


def test_aux_name_collision_and_forward_reference_rejected():
    _assert_parse_error(_replace("C = A / k", "A = A / k"), "collides")
    _assert_parse_error(_replace("C = A / k", "C = Later\nLater = A"), "undefined")


def test_observable_referencing_input_rejected():
    _assert_parse_error(_replace("Total = A + B", "Total = A + u"), "cannot reference inputs")


def test_invalid_or_duplicate_state_constraint_rejected():
    _assert_parse_error(_replace("A: nonnegative", "A: positive"), "unsupported")
    _assert_parse_error(_replace("B: nonnegative", "B: nonnegative\nA: nonnegative"), "duplicate")


def test_partial_hybrid_block_rejected():
    _assert_parse_error(BASE_SPEC + "\nHYBRID INPUTS:\nu\n", "incomplete hybrid block")


def test_duplicate_hybrid_k_b_and_g_entries_rejected():
    _assert_parse_error(
        BASE_SPEC + HYBRID_BLOCK.replace("K[A,A] = -k", "K[A,A] = -k\nK[A,A] = -k"),
        "duplicate matrix entry",
    )
    _assert_parse_error(
        BASE_SPEC + HYBRID_BLOCK.replace("B[A,u] = 1", "B[A,u] = 1\nB[A,u] = 1"),
        "duplicate matrix entry",
    )
    _assert_parse_error(
        BASE_SPEC + HYBRID_BLOCK.replace("g[B] = k*A", "g[B] = k*A\ng[A] = 0"),
        "duplicate hybrid g",
    )


def test_missing_hybrid_g_for_state_rejected():
    _assert_parse_error(BASE_SPEC + HYBRID_BLOCK.replace("g[B] = k*A\n", ""), "missing hybrid g")


def test_hybrid_unknown_state_or_input_rejected():
    _assert_parse_error(
        BASE_SPEC + HYBRID_BLOCK.replace("K[A,A] = -k", "K[A,X] = -k"),
        "not a declared state",
    )
    _assert_parse_error(
        BASE_SPEC + HYBRID_BLOCK.replace("B[A,u] = 1", "B[A,x] = 1"),
        "not a declared input",
    )


def test_hybrid_k_and_b_state_expressions_rejected():
    _assert_parse_error(
        BASE_SPEC + HYBRID_BLOCK.replace("K[A,A] = -k", "K[A,A] = -A"),
        "parameters only",
    )
    _assert_parse_error(
        BASE_SPEC + HYBRID_BLOCK.replace("B[A,u] = 1", "B[A,u] = B"),
        "parameters only",
    )


@pytest.mark.parametrize("expression", ["exp(A)", "A^2"])
def test_unsupported_nonlinear_expression_syntax_rejected(expression):
    _assert_parse_error(_replace("d/dt B = k*A", f"d/dt B = {expression}"))


def test_type_linear_still_dispatches_to_linear_ir():
    assert isinstance(parse_model_spec(LINEAR_SPEC), LinearModelSpec)

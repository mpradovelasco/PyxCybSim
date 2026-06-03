from __future__ import annotations

import subprocess
import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import (
    LinearModelSpec,
    UnitSpec,
    expr_to_source,
    iter_symbols,
    parse_expr,
    parse_model_spec,
    parse_model_spec_file,
)


COMPLETE_LINEAR_SPEC = """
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


def test_parse_complete_linear_spec():
    spec = parse_model_spec(COMPLETE_LINEAR_SPEC)

    assert isinstance(spec, LinearModelSpec)
    assert spec.model_name == "TwoCompDepot"
    assert spec.version == "0.1"
    assert spec.units.time == "h"
    assert spec.units.amount == "mg"
    assert spec.units.input == "mg/h"
    assert tuple(parameter.name for parameter in spec.parameters) == ("CL", "Vc", "Q", "Vp", "ka")
    assert spec.core.state_names == ("Ac", "Ap")
    assert spec.extended.state_names == ("Ac", "Ap", "Adep")
    assert spec.core.input_names == ("u_c",)
    assert spec.extended.input_names == ("u_c", "u_dep")
    assert len(spec.core.K_entries) == 4
    assert len(spec.extended.K_entries) == 6
    assert len(spec.core.B_entries) == 1
    assert len(spec.extended.B_entries) == 2
    assert len(spec.core.observables) == 2
    assert len(spec.extended.observables) == 2


def test_expression_parser_accepts_unary_diagonal():
    expr = parse_expr("-(CL/Vc + Q/Vc)")

    assert iter_symbols(expr) == {"CL", "Vc", "Q"}


def test_expr_to_source_stable():
    expr = parse_expr("-(CL/Vc + Q/Vc)")

    assert expr_to_source(expr) == "-(CL / Vc + Q / Vc)"


def test_parse_model_spec_file(tmp_path):
    path = tmp_path / "two_comp_depot.linear"
    path.write_text(COMPLETE_LINEAR_SPEC, encoding="utf-8")

    spec = parse_model_spec_file(path)

    assert spec.model_name == "TwoCompDepot"
    assert spec.extended.input_names == ("u_c", "u_dep")


def test_linear_ir_dataclasses_are_frozen():
    spec = parse_model_spec(COMPLETE_LINEAR_SPEC)

    with pytest.raises(FrozenInstanceError):
        spec.model_name = "Changed"
    with pytest.raises(FrozenInstanceError):
        spec.units.time = "day"
    with pytest.raises(FrozenInstanceError):
        spec.parameters[0].value = 2.0
    with pytest.raises(FrozenInstanceError):
        spec.core.K_entries[0].row = "Other"
    with pytest.raises(FrozenInstanceError):
        spec.core.observables[0].name = "Other"
    with pytest.raises(FrozenInstanceError):
        spec.core.state_names = ("Other",)
    with pytest.raises(FrozenInstanceError):
        parse_expr("1").value = 2.0


def test_unit_spec_is_frozen_as_public_ir_contract():
    units = UnitSpec(time="h", amount="mg", input="mg/h")

    with pytest.raises(FrozenInstanceError):
        units.amount = "g"


def test_specs_import_is_lightweight():
    repo_root = Path(__file__).resolve().parents[1]
    code = (
        "import sys;"
        "import core.models_py.specs;"
        "heavy={'numpy','pandas','scipy','pint','sympy'};"
        "loaded=sorted(heavy & set(sys.modules));"
        "print(','.join(loaded));"
        "raise SystemExit(1 if loaded else 0)"
    )

    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_comments_are_ignored():
    text = """
# full-line comment
MODEL: OneComp # inline comment
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h

PARAMETERS:
CL = 1.0 1/h # clearance rate

STATES CORE:
Ac

STATES EXTENDED:
Ac

INPUTS CORE:
u_c

INPUTS EXTENDED:
u_c

KCORE NONZERO:
K[Ac,Ac] = -CL

KEXT NONZERO:
K[Ac,Ac] = -CL

BCORE NONZERO:
B[Ac,u_c] = 1

BEXT NONZERO:
B[Ac,u_c] = 1
"""

    spec = parse_model_spec(text)

    assert spec.model_name == "OneComp"
    assert spec.core.state_names == ("Ac",)

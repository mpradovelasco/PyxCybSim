from __future__ import annotations

import subprocess
import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import NonlinearModelSpec, parse_model_spec

NONLINEAR_SPEC = """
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
  d/dt Cplx = kon*Cc*R - (koff + kint)*Cplx
  d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx
  d/dt R = -kon*Cc*R + koff*Cplx

OBSERVABLES:
  Cp = Ac / Vc
  Complex = Cplx

STATE CONSTRAINTS:
  Ac: nonnegative
  R: nonnegative
  Cplx: nonnegative

META:
  family = simple_tmdd
  coordinate_system = amount
"""


def test_parse_nonlinear_spec_without_hybrid():
    spec = parse_model_spec(NONLINEAR_SPEC)

    assert isinstance(spec, NonlinearModelSpec)
    assert spec.model_name == "SimpleTMDD"
    assert spec.version == "0.1"
    assert spec.units.time == "day"
    assert spec.units.amount == "mg"
    assert spec.units.input == "mg/day"
    assert spec.units.volume == "L"
    assert spec.units.concentration == "mg/L"
    assert tuple(parameter.name for parameter in spec.parameters) == (
        "CL",
        "Vc",
        "kon",
        "koff",
        "kint",
    )
    assert spec.state_names == ("Ac", "R", "Cplx")
    assert spec.input_names == ("u_c",)
    assert tuple(entry.name for entry in spec.aux) == ("Cc",)
    assert tuple(entry.state for entry in spec.rhs) == ("Ac", "R", "Cplx")
    assert tuple(entry.name for entry in spec.observables) == ("Cp", "Complex")
    assert tuple(entry.state for entry in spec.state_constraints) == ("Ac", "R", "Cplx")
    assert spec.hybrid is None
    assert spec.meta == {"family": "simple_tmdd", "coordinate_system": "amount"}


def test_common_nonlinear_ir_is_frozen():
    spec = parse_model_spec(NONLINEAR_SPEC)

    with pytest.raises(FrozenInstanceError):
        spec.model_name = "Changed"
    with pytest.raises(FrozenInstanceError):
        spec.aux[0].name = "Changed"
    with pytest.raises(FrozenInstanceError):
        spec.rhs[0].state = "Changed"
    with pytest.raises(FrozenInstanceError):
        spec.state_constraints[0].constraint = "changed"


def test_specs_public_imports_remain_lightweight():
    repo_root = Path(__file__).resolve().parents[1]
    code = (
        "import sys;"
        "from core.models_py.specs import NonlinearModelSpec, parse_model_spec;"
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


def test_from_core_models_py_import_linmodel_still_works():
    repo_root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-c", "from core.models_py import LinModel; print(LinModel.__name__)"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "LinModel" in result.stdout

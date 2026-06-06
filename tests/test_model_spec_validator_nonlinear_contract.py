from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import parse_model_spec
from core.models_py.specs.nonlinear_validator import (
    NonlinearValidationReport,
    validate_nonlinear_model_spec,
)


MINIMAL_SPEC = """
MODEL: MinimalValidatedNL
TYPE: nonlinear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h

PARAMETERS:
k = 0.5 1/h

STATES:
A

INPUTS:
u

RHS:
d/dt A = u - k*A

STATE CONSTRAINTS:
A: nonnegative
"""


def _run_import_check(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )


def test_import_specs_remains_lightweight():
    result = _run_import_check(
        "import sys;"
        "import core.models_py.specs;"
        "heavy={'numpy','scipy','pandas','sympy','pint'};"
        "loaded=sorted(heavy & set(sys.modules));"
        "print(','.join(loaded));"
        "raise SystemExit(1 if loaded else 0)"
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_import_nonlinear_validator_may_load_units():
    result = _run_import_check("import core.models_py.specs.nonlinear_validator; print('ok')")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "ok" in result.stdout


def test_from_core_models_py_import_linmodel_still_works():
    result = _run_import_check("from core.models_py import LinModel; print(LinModel.__name__)")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "LinModel" in result.stdout


def test_from_specs_import_parse_model_spec_still_works():
    result = _run_import_check(
        "from core.models_py.specs import parse_model_spec;"
        "print(parse_model_spec.__name__)"
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "parse_model_spec" in result.stdout


def test_validator_returns_report_without_runtime_objects():
    report = validate_nonlinear_model_spec(parse_model_spec(MINIMAL_SPEC))

    assert isinstance(report, NonlinearValidationReport)
    assert report.ok
    assert not hasattr(report, "K")
    assert not hasattr(report, "B")
    assert not hasattr(report, "rhs")
    assert not hasattr(report, "g")
    assert not any(callable(value) for value in vars(report).values())


def test_state_constraint_validation_does_not_imply_clipping():
    spec = parse_model_spec(MINIMAL_SPEC)
    report = validate_nonlinear_model_spec(spec)

    assert spec.state_constraints[0].state == "A"
    assert spec.state_constraints[0].constraint == "nonnegative"
    assert report.ok
    assert "clip" not in vars(report)

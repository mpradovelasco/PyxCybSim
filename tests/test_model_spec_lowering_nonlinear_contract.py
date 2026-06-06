from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from core.models_py.specs import parse_model_spec
from core.models_py.specs.nonlinear_lowering import (
    LoweredNonlinearModelSpec,
    lower_nonlinear_model_spec,
)

pytestmark = pytest.mark.sandbox


MINIMAL_SPEC = """
MODEL: MinimalLoweredNL
TYPE: nonlinear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h

PARAMETERS:
k = 0.5 1/h
scale = 2

STATES:
A

INPUTS:
u

RHS:
d/dt A = u - k*A

OBSERVABLES:
Amount = A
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


def test_import_nonlinear_lowering_succeeds_without_runtime_model_modules():
    result = _run_import_check(
        "import sys;"
        "import core.models_py.specs.nonlinear_lowering;"
        "runtime={'core.models_py.linmodels','core.models_py.nolinmodels',"
        "'core.models_py.hybridmodels'};"
        "loaded=sorted(runtime & set(sys.modules));"
        "print(','.join(loaded));"
        "raise SystemExit(1 if loaded else 0)"
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_from_core_models_py_import_linmodel_still_works():
    result = _run_import_check("from core.models_py import LinModel; print(LinModel.__name__)")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "LinModel" in result.stdout


def test_lowered_objects_expose_only_neutral_metadata():
    lowered = lower_nonlinear_model_spec(parse_model_spec(MINIMAL_SPEC))

    assert isinstance(lowered, LoweredNonlinearModelSpec)
    assert all(isinstance(value, float) for value in lowered.parameter_values.values())
    assert lowered.parameter_units == {"k": "1/h", "scale": None}
    assert all(
        unit is None or isinstance(unit, str) for unit in lowered.observable_units.values()
    )
    assert all(
        entry.inferred_unit is None or isinstance(entry.inferred_unit, str)
        for entry in (*lowered.aux.values(), *lowered.rhs.values())
    )
    assert not any(callable(value) for value in vars(lowered).values())

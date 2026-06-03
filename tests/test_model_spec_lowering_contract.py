from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py import LinMatrices, LinModel
from core.models_py.specs import parse_model_spec
from core.models_py.specs.lowering import LoweredLinearModelSpec, lower_linear_model_spec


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


def _run_import_check(code: str) -> subprocess.CompletedProcess[str]:
    repo_root = Path(__file__).resolve().parents[1]
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )


def test_import_specs_remains_lightweight():
    code = (
        "import sys;"
        "import core.models_py.specs;"
        "heavy={'numpy','pandas','scipy','pint','sympy'};"
        "loaded=sorted(heavy & set(sys.modules));"
        "print(','.join(loaded));"
        "raise SystemExit(1 if loaded else 0)"
    )

    result = _run_import_check(code)

    assert result.returncode == 0, result.stdout + result.stderr


def test_import_lowering_succeeds():
    code = "import core.models_py.specs.lowering; print('ok')"

    result = _run_import_check(code)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "ok" in result.stdout


def test_from_core_models_py_import_linmodel_still_works():
    code = "from core.models_py import LinModel; print(LinModel.__name__)"

    result = _run_import_check(code)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "LinModel" in result.stdout


def test_lowering_does_not_return_linmodel_or_linmatrices():
    spec = parse_model_spec(VALID_TWO_COMP_DEPOT_SPEC)

    lowered = lower_linear_model_spec(spec)

    assert isinstance(lowered, LoweredLinearModelSpec)
    assert hasattr(lowered.core, "K")
    assert hasattr(lowered.core, "B")
    assert not isinstance(lowered, LinModel)
    assert not isinstance(lowered, LinMatrices)

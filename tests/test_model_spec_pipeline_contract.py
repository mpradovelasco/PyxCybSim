from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from numpy.testing import assert_allclose

pytestmark = pytest.mark.sandbox

from core.models_py import LinMatrices, LinModel
from core.models_py.specs import parse_model_spec
from core.models_py.specs.lowering import (
    LoweredLinearModelSpec,
    ModelSpecLoweringError,
    lower_linear_model_spec,
)
from core.models_py.specs.validator import ModelSpecValidationError


def _run_import_check(code: str) -> subprocess.CompletedProcess[str]:
    repo_root = Path(__file__).resolve().parents[1]
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )


def test_lowering_preserves_k_destination_origin_convention():
    spec = parse_model_spec(
        """
MODEL: AsymmetricConvention
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h

PARAMETERS:
k12 = 0.2 1/h
k21 = 0.7 1/h

STATES CORE:
A1
A2

STATES EXTENDED:
A1
A2

INPUTS CORE:
u

INPUTS EXTENDED:
u

KCORE NONZERO:
K[A1,A2] = k21
K[A2,A1] = k12

KEXT NONZERO:
K[A1,A2] = k21
K[A2,A1] = k12

BCORE NONZERO:
B[A1,u] = 1

BEXT NONZERO:
B[A1,u] = 1
"""
    )

    lowered = lower_linear_model_spec(spec)

    assert lowered.core.state_names == ("A1", "A2")
    assert lowered.core.K[0, 1] == pytest.approx(0.7)
    assert lowered.core.K[1, 0] == pytest.approx(0.2)
    assert lowered.extended.K[0, 1] == pytest.approx(0.7)
    assert lowered.extended.K[1, 0] == pytest.approx(0.2)


def test_lowering_preserves_state_and_input_order():
    spec = parse_model_spec(
        """
MODEL: OrderedNames
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h

PARAMETERS:
k = 0.3 1/h

STATES CORE:
Z
A

STATES EXTENDED:
Z
A
M

INPUTS CORE:
u_b
u_a

INPUTS EXTENDED:
u_b
u_a
u_m

KCORE NONZERO:
K[A,Z] = k

KEXT NONZERO:
K[A,Z] = k
K[M,A] = k

BCORE NONZERO:
B[A,u_a] = 1
B[Z,u_b] = 1

BEXT NONZERO:
B[A,u_a] = 1
B[Z,u_b] = 1
B[M,u_m] = 1
"""
    )

    lowered = lower_linear_model_spec(spec)

    assert lowered.core.state_names == ("Z", "A")
    assert lowered.extended.state_names == ("Z", "A", "M")
    assert lowered.core.input_names == ("u_b", "u_a")
    assert lowered.extended.input_names == ("u_b", "u_a", "u_m")
    assert lowered.core.K[1, 0] == pytest.approx(0.3)
    assert lowered.extended.K[2, 1] == pytest.approx(0.3)
    assert_allclose(lowered.core.B, [[1.0, 0.0], [0.0, 1.0]])
    assert_allclose(
        lowered.extended.B,
        [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ],
    )


def test_lowering_equivalent_units_are_canonicalized():
    spec = parse_model_spec(
        """
MODEL: EquivalentUnits
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h
volume: L

PARAMETERS:
CL = 1200 mL/h
Vc = 10 L

STATES CORE:
A

STATES EXTENDED:
A

INPUTS CORE:
u

INPUTS EXTENDED:
u

KCORE NONZERO:
K[A,A] = -CL/Vc

KEXT NONZERO:
K[A,A] = -CL/Vc

BCORE NONZERO:
B[A,u] = 1

BEXT NONZERO:
B[A,u] = 1
"""
    )

    lowered = lower_linear_model_spec(spec)

    assert lowered.core.K[0, 0] == pytest.approx(-0.12)
    assert lowered.extended.K[0, 0] == pytest.approx(-0.12)


def test_lowering_validation_error_has_context():
    spec = parse_model_spec(
        """
MODEL: InvalidK
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h
volume: L

PARAMETERS:
CL = 1.2 L/h

STATES CORE:
A

STATES EXTENDED:
A

INPUTS CORE:
u

INPUTS EXTENDED:
u

KCORE NONZERO:
K[A,A] = -CL

KEXT NONZERO:
K[A,A] = -CL

BCORE NONZERO:
B[A,u] = 1

BEXT NONZERO:
B[A,u] = 1
"""
    )

    with pytest.raises(ModelSpecValidationError) as exc_info:
        lower_linear_model_spec(spec)

    message = str(exc_info.value)
    assert "KCORE NONZERO" in message
    assert "-CL" in message


def test_lowering_validate_false_still_fails_cleanly_for_impossible_units():
    spec = parse_model_spec(
        """
MODEL: InvalidKNoValidate
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h
volume: L

PARAMETERS:
CL = 1.2 L/h

STATES CORE:
A

STATES EXTENDED:
A

INPUTS CORE:
u

INPUTS EXTENDED:
u

KCORE NONZERO:
K[A,A] = -CL

KEXT NONZERO:
K[A,A] = -CL

BCORE NONZERO:
B[A,u] = 1

BEXT NONZERO:
B[A,u] = 1
"""
    )

    with pytest.raises(ModelSpecLoweringError) as exc_info:
        lower_linear_model_spec(spec, validate=False)

    message = str(exc_info.value)
    assert "K[A,A]" in message
    assert "-CL" in message


def test_specs_import_contract_still_lightweight():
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


def test_lowering_import_contract():
    code = "import core.models_py.specs.lowering; print('ok')"

    result = _run_import_check(code)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "ok" in result.stdout


def test_validator_import_contract():
    code = "import core.models_py.specs.validator; print('ok')"

    result = _run_import_check(code)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "ok" in result.stdout


def test_from_core_models_py_import_linmodel_still_works():
    code = "from core.models_py import LinModel; print(LinModel.__name__)"

    result = _run_import_check(code)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "LinModel" in result.stdout


def test_lowering_result_is_not_runtime_model():
    spec = parse_model_spec(
        """
MODEL: RuntimeBoundary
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
    )

    lowered = lower_linear_model_spec(spec)

    assert isinstance(lowered, LoweredLinearModelSpec)
    assert hasattr(lowered.core, "K")
    assert hasattr(lowered.core, "B")
    assert not isinstance(lowered, LinModel)
    assert not isinstance(lowered, LinMatrices)

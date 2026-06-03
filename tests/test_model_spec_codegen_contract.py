from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import parse_model_spec
from core.models_py.specs.codegen import ModelSpecCodegenError, write_linear_model_module


MINIMAL_SPEC = """
MODEL: CodegenContract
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


def test_import_codegen_succeeds():
    code = "import core.models_py.specs.codegen; print('ok')"

    result = _run_import_check(code)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "ok" in result.stdout


def test_from_core_models_py_import_linmodel_still_works():
    code = "from core.models_py import LinModel; print(LinModel.__name__)"

    result = _run_import_check(code)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "LinModel" in result.stdout


def test_codegen_temp_module_does_not_need_package_registration(tmp_path):
    spec = parse_model_spec(MINIMAL_SPEC)

    path = write_linear_model_module(
        spec,
        output_dir=tmp_path,
        module_name="codegen_contract_generated",
        overwrite=True,
    )

    assert path.exists()
    assert path.parent == tmp_path


@pytest.mark.parametrize("module_name", ["../bad", "bad-name", "123bad"])
def test_codegen_rejects_invalid_or_unsafe_module_name(tmp_path, module_name):
    spec = parse_model_spec(MINIMAL_SPEC)

    with pytest.raises(ModelSpecCodegenError):
        write_linear_model_module(
            spec,
            output_dir=tmp_path,
            module_name=module_name,
            overwrite=True,
        )

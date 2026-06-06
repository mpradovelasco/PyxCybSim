from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox


def _run(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )


def test_import_specs_remains_lightweight():
    result = _run(
        "import sys; import core.models_py.specs;"
        "heavy={'numpy','scipy','pandas','sympy','pint'};"
        "loaded=sorted(heavy & set(sys.modules)); print(','.join(loaded));"
        "raise SystemExit(1 if loaded else 0)"
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_import_nonlinear_codegen_succeeds_without_runtime_models():
    result = _run(
        "import sys; import core.models_py.specs.nonlinear_codegen;"
        "runtime={'core.models_py.nolinmodels','core.models_py.hybridmodels',"
        "'core.models_py.linmodels'};"
        "loaded=sorted(runtime & set(sys.modules)); print(','.join(loaded));"
        "raise SystemExit(1 if loaded else 0)"
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_from_core_models_py_import_linmodel_still_works():
    result = _run("from core.models_py import LinModel; print(LinModel.__name__)")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "LinModel" in result.stdout


def test_codegen_tests_do_not_write_generated_modules_to_repo():
    models_dir = Path(__file__).resolve().parents[1] / "core" / "models_py" / "models"
    assert not (models_dir / "generated_simple_tmdd.py").exists()

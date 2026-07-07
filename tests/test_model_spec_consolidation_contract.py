from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import pytest

from core.models_py.specs import parse_model_spec_file
from core.models_py.specs.codegen import (
    generate_linear_model_source,
    generate_nonlinear_model_source,
)
from core.models_py.specs.lowering import (
    lower_linear_model_spec,
    lower_nonlinear_model_spec,
)
from core.models_py.specs.validator import (
    validate_linear_model_spec,
    validate_nonlinear_model_spec,
)

pytestmark = pytest.mark.sandbox


def test_import_specs_remains_lightweight_after_consolidation():
    code = (
        "import sys; import core.models_py.specs;"
        "heavy={'numpy','scipy','pandas','sympy','pint'};"
        "loaded=sorted(heavy & set(sys.modules)); print(','.join(loaded));"
        "raise SystemExit(1 if loaded else 0)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_common_modules_process_persisted_linear_and_hybrid_specs():
    specs_dir = Path(__file__).resolve().parents[1] / "pyxcybsim" / "models" / "models_py"
    linear = parse_model_spec_file(specs_dir / "two_comp_depot.modelspec")
    hybrid = parse_model_spec_file(specs_dir / "simple_tmdd_hybrid.modelspec")

    assert validate_linear_model_spec(linear).ok
    assert validate_nonlinear_model_spec(hybrid).ok
    assert lower_linear_model_spec(linear).model_name == "TwoCompDepot"
    assert lower_nonlinear_model_spec(hybrid).model_name == "SimpleTMDDHybrid"
    compile(generate_linear_model_source(linear), "<persisted-linear>", "exec")
    compile(generate_nonlinear_model_source(hybrid), "<persisted-hybrid>", "exec")


def test_existing_generated_linear_and_hybrid_modules_import_and_build():
    linear = importlib.import_module("models.models_py.two_comp_depot")
    hybrid = importlib.import_module("models.models_py.simple_tmdd_hybrid")

    linear_system = linear.make_model().build()
    nonlinear_system = hybrid.make_model().build()
    hybrid_system = hybrid.make_model_hybrid().build()

    assert linear_system.mats.K.shape == (3, 3)
    assert callable(nonlinear_system.rhs_user)
    assert hybrid_system.mats.K.shape == (3, 3)
    assert callable(hybrid_system.g)


def test_legacy_model_import_path_is_transitional_alias():
    legacy_name = "core.models_py." "models.two_comp_depot"
    current = importlib.import_module("models.models_py.two_comp_depot")
    legacy = importlib.import_module(legacy_name)

    assert legacy is current

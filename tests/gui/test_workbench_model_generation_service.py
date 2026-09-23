from __future__ import annotations

from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.model_generation_service import (
    generate_model_from_spec,
    plan_model_generation,
    summarize_model_generation_result,
)
from gui.pyxcybsim_workbench.viewmodels.model_generation import (
    GeneratedModelOutputStatus,
    ModelGenerationActionStatus,
    ModelGenerationFailureKind,
    ModelGenerationRequest,
)

pytestmark = pytest.mark.sandbox


MODEL_SPEC = """\
MODEL: WorkbenchTwoCompDepot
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
Q = 2.5 L/h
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


def _write_model_spec(tmp_path: Path, text: str = MODEL_SPEC) -> Path:
    path = tmp_path / "workbench_two_comp_depot.modelspec"
    path.write_text(text, encoding="utf-8")
    return path


def test_plan_model_generation_dry_runs_without_writing(tmp_path: Path) -> None:
    spec_path = _write_model_spec(tmp_path)
    output_dir = tmp_path / "generated_models"

    result = plan_model_generation(
        ModelGenerationRequest(path=spec_path, output_dir=output_dir)
    )

    assert result.ok
    assert result.status is ModelGenerationActionStatus.PLANNED
    assert result.plan is not None
    assert result.plan.model_name == "WorkbenchTwoCompDepot"
    assert result.plan.model_kind == "linear"
    assert result.plan.generated_path == output_dir / "workbench_two_comp_depot.py"
    assert result.plan.output_status is GeneratedModelOutputStatus.MISSING
    assert not result.plan.generated_path.exists()
    assert "dry run completed" in result.stdout


def test_generate_model_from_spec_writes_only_when_explicit(tmp_path: Path) -> None:
    spec_path = _write_model_spec(tmp_path)
    output_dir = tmp_path / "generated_models"

    result = generate_model_from_spec(
        ModelGenerationRequest(path=spec_path, output_dir=output_dir)
    )

    assert result.ok
    assert result.status is ModelGenerationActionStatus.WRITTEN
    assert result.plan is not None
    assert result.plan.generated_path is not None
    assert result.plan.generated_path.exists()
    assert "Generated LINEAR model module" in result.plan.generated_path.read_text(
        encoding="utf-8"
    )
    summary = dict(summarize_model_generation_result(result))
    assert summary["status"] == "written"
    assert summary["model_name"] == "WorkbenchTwoCompDepot"


def test_generate_model_from_spec_protects_existing_output(tmp_path: Path) -> None:
    spec_path = _write_model_spec(tmp_path)
    output_dir = tmp_path / "generated_models"
    output_dir.mkdir()
    generated = output_dir / "workbench_two_comp_depot.py"
    generated.write_text("# existing\n", encoding="utf-8")

    result = generate_model_from_spec(
        ModelGenerationRequest(path=spec_path, output_dir=output_dir)
    )

    assert not result.ok
    assert result.status is ModelGenerationActionStatus.BLOCKED
    assert result.failure_kind is ModelGenerationFailureKind.PROTECTED_OUTPUT
    assert result.plan is not None
    assert result.plan.output_status is GeneratedModelOutputStatus.OVERWRITE_REQUIRED
    assert generated.read_text(encoding="utf-8") == "# existing\n"


def test_generate_model_from_spec_overwrite_is_explicit(tmp_path: Path) -> None:
    spec_path = _write_model_spec(tmp_path)
    output_dir = tmp_path / "generated_models"
    output_dir.mkdir()
    generated = output_dir / "workbench_two_comp_depot.py"
    generated.write_text("# existing\n", encoding="utf-8")

    result = generate_model_from_spec(
        ModelGenerationRequest(path=spec_path, output_dir=output_dir, overwrite=True)
    )

    assert result.ok
    assert result.status is ModelGenerationActionStatus.WRITTEN
    assert "Generated LINEAR model module" in generated.read_text(encoding="utf-8")


def test_default_output_is_beside_the_modelspec(tmp_path: Path) -> None:
    spec_path = _write_model_spec(tmp_path)

    planned = plan_model_generation(ModelGenerationRequest(path=spec_path))
    written = generate_model_from_spec(ModelGenerationRequest(path=spec_path))

    expected = tmp_path / "workbench_two_comp_depot.py"
    assert planned.plan is not None and planned.plan.generated_path == expected
    assert written.status is ModelGenerationActionStatus.WRITTEN
    assert written.plan is not None and written.plan.generated_path == expected
    assert expected.is_file()


def test_invalid_model_spec_returns_diagnostics_without_writing(tmp_path: Path) -> None:
    spec_path = _write_model_spec(tmp_path, "MODEL: Broken\nTYPE: linear\nVERSION: 0.1\n")
    output_dir = tmp_path / "generated_models"

    result = generate_model_from_spec(
        ModelGenerationRequest(path=spec_path, output_dir=output_dir)
    )

    assert not result.ok
    assert result.failure_kind in {
        ModelGenerationFailureKind.ANALYSIS,
        ModelGenerationFailureKind.CODEGEN,
    }
    assert result.diagnostics
    assert not output_dir.exists()

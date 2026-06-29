from __future__ import annotations

import json
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.experiment_generation_service import (
    generate_experiment_runner,
)
from gui.pyxcybsim_workbench.services.notebook_generation_service import (
    generate_experiment_notebook,
    plan_experiment_notebook_generation,
)
from gui.pyxcybsim_workbench.viewmodels.experiment_generation import (
    ExperimentGenerationActionStatus,
    ExperimentGenerationRequest,
    ExperimentNotebookGenerationRequest,
    GeneratedExperimentArtifactStatus,
)

pytestmark = pytest.mark.sandbox


INTERNAL_SPEC = """\
EXPERIMENT: WorkbenchRunnerGeneration
VERSION: 1.0

MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
concentration: mg/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)

STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true
"""


def _runner(tmp_path: Path) -> Path:
    spec_path = tmp_path / "case.experimentspec"
    spec_path.write_text(INTERNAL_SPEC, encoding="utf-8")
    result = generate_experiment_runner(
        ExperimentGenerationRequest(path=spec_path, output_dir=tmp_path / "generated")
    )
    assert result.plan is not None
    assert result.plan.generated_path is not None
    return result.plan.generated_path


def test_plan_experiment_notebook_generation_dry_runs_without_writing(tmp_path: Path) -> None:
    runner_path = _runner(tmp_path)
    notebook_path = tmp_path / "notebooks" / "case.ipynb"

    result = plan_experiment_notebook_generation(
        ExperimentNotebookGenerationRequest(
            runner_path=runner_path,
            output_path=notebook_path,
        )
    )

    assert result.ok
    assert result.status is ExperimentGenerationActionStatus.PLANNED
    assert result.plan is not None
    assert result.plan.generated_path == notebook_path
    assert result.plan.output_status is GeneratedExperimentArtifactStatus.MISSING
    assert not notebook_path.exists()
    assert "Would generate tutorial notebook" in result.stdout


def test_generate_experiment_notebook_writes_only_when_explicit(tmp_path: Path) -> None:
    runner_path = _runner(tmp_path)
    notebook_path = tmp_path / "notebooks" / "case.ipynb"

    result = generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(
            runner_path=runner_path,
            output_path=notebook_path,
        )
    )

    assert result.ok
    assert result.status is ExperimentGenerationActionStatus.WRITTEN
    assert result.plan is not None
    assert result.plan.generated_path == notebook_path
    assert notebook_path.exists()
    data = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert data["nbformat"] == 4
    assert data["cells"]


def test_generate_experiment_notebook_protects_existing_output(tmp_path: Path) -> None:
    runner_path = _runner(tmp_path)
    notebook_path = tmp_path / "case.ipynb"
    notebook_path.write_text("{\"existing\": true}\n", encoding="utf-8")

    result = generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(
            runner_path=runner_path,
            output_path=notebook_path,
        )
    )

    assert not result.ok
    assert result.status is ExperimentGenerationActionStatus.BLOCKED
    assert result.plan is not None
    assert result.plan.output_status is GeneratedExperimentArtifactStatus.OVERWRITE_REQUIRED
    assert notebook_path.read_text(encoding="utf-8") == "{\"existing\": true}\n"

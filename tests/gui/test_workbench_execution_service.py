from __future__ import annotations

from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.experiment_execution_service import (
    run_internal_experiment_spec,
)
from gui.pyxcybsim_workbench.viewmodels.execution import (
    ExperimentExecutionFailureKind,
    ExperimentExecutionRequest,
    ExperimentExecutionStatus,
)

pytestmark = pytest.mark.sandbox


INTERNAL_DATASET_SPEC = """\
EXPERIMENT: WorkbenchInternalExecution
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
end = 4 h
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

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  sample_times = [0, 1, 2, 4]
  variables:
    Cp = output:Cp unit=mg/L label="Central concentration"
    Ac = state:Ac unit=mg label="Central amount"
"""


EXTERNAL_FMU_SPEC = """\
EXPERIMENT: ExternalFMU
VERSION: 1.1

EXTERNAL_MODEL:
  backend = fmu
  model_id = ryu2022
  fmu_path = models/ryu2022.fmu

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 24
  number_of_intervals = 24
  time_unit = h

EXTERNAL_VARIABLES:
variable central:
  source = central.c
  alias = central_concentration
  role = observable
  required = true
"""


def test_run_internal_experiment_spec_executes_explicit_internal_source(
    tmp_path: Path,
) -> None:
    path = tmp_path / "workbench_internal.experimentspec"
    path.write_text(INTERNAL_DATASET_SPEC, encoding="utf-8")

    result = run_internal_experiment_spec(ExperimentExecutionRequest(path=path))

    assert result.ok
    assert result.status is ExperimentExecutionStatus.SUCCEEDED
    assert result.failure_kind is ExperimentExecutionFailureKind.NONE
    assert result.raw_result is not None
    assert result.summary is not None
    assert result.summary.experiment_name == "WorkbenchInternalExecution"
    assert result.summary.execution_backend == "run_study"
    assert result.summary.outcome_count == 1
    assert result.summary.dataset_names == ("observations",)
    assert result.summary.artifact_index.dataset_artifacts[0].tables[0].row_count == 8


def test_invalid_source_returns_diagnostics_without_execution(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "broken.experimentspec"
    path.write_text("EXPERIMENT: Broken\nVERSION: 1.0\n", encoding="utf-8")

    def forbidden(*args, **kwargs):
        raise AssertionError("invalid source reached execution")

    monkeypatch.setattr(
        "gui.pyxcybsim_workbench.services.experiment_execution_service.run_experiment_spec_file",
        forbidden,
    )

    result = run_internal_experiment_spec(ExperimentExecutionRequest(path=path))

    assert not result.ok
    assert result.status is ExperimentExecutionStatus.FAILED
    assert result.failure_kind in {
        ExperimentExecutionFailureKind.PARSE,
        ExperimentExecutionFailureKind.VALIDATION,
    }
    assert result.diagnostics
    assert result.raw_result is None


def test_external_source_is_blocked_before_internal_execution(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "external.experimentspec"
    path.write_text(EXTERNAL_FMU_SPEC, encoding="utf-8")

    def forbidden(*args, **kwargs):
        raise AssertionError("external source reached internal execution")

    monkeypatch.setattr(
        "gui.pyxcybsim_workbench.services.experiment_execution_service.run_experiment_spec_file",
        forbidden,
    )

    result = run_internal_experiment_spec(ExperimentExecutionRequest(path=path))

    assert not result.ok
    assert result.status is ExperimentExecutionStatus.BLOCKED
    assert result.failure_kind is ExperimentExecutionFailureKind.EXTERNAL_OUT_OF_SCOPE
    assert result.experiment_name == "ExternalFMU"
    assert result.raw_result is None


def test_execution_preflight_reports_missing_and_wrong_suffix(tmp_path: Path) -> None:
    missing = run_internal_experiment_spec(
        ExperimentExecutionRequest(path=tmp_path / "missing.experimentspec")
    )
    wrong_suffix = run_internal_experiment_spec(
        ExperimentExecutionRequest(path=tmp_path / "source.txt")
    )

    assert missing.failure_kind is ExperimentExecutionFailureKind.MISSING_SOURCE
    assert wrong_suffix.failure_kind is ExperimentExecutionFailureKind.WRONG_SUFFIX

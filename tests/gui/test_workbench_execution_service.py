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
module: models.models_py.two_comp_depot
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



def test_partial_run_keeps_existing_failure_contract_across_worker_wire(tmp_path, monkeypatch, capsysbinary):
    from dataclasses import replace
    from hashlib import sha256

    from core.scenarios.experiment_specs import run_experiment_spec_file
    from core.scenarios.runners import FailedCase
    from gui.pyxcybsim_workbench.services import experiment_execution_service, scientific_worker

    path = tmp_path / "partial.experimentspec"
    data = INTERNAL_DATASET_SPEC.replace(
        "      regimen = iv\n", "      regimen = iv\n    arm Second:\n      regimen = iv\n",
    ).encode()
    path.write_bytes(data)
    complete = run_experiment_spec_file(path)
    first, second = complete.outcomes
    failed = FailedCase(second.case, "ValueError", "synthetic\0case failure\nTRACEBACK:\nfixture")
    incomplete = replace(complete, outcomes=(first, failed))
    monkeypatch.setattr(experiment_execution_service, "run_experiment_spec_file", lambda *args, **kwargs: incomplete)

    direct = run_internal_experiment_spec(ExperimentExecutionRequest(path))
    assert direct.status is ExperimentExecutionStatus.FAILED
    assert direct.failure_kind is ExperimentExecutionFailureKind.EXECUTION
    assert "1 of 2 cases failed" in direct.message
    assert "case failure" in direct.diagnostics[0].message
    assert direct.raw_result is None and direct.summary is None

    scientific_worker.main(("run", "fixture", str(path), sha256(data).hexdigest(), "--native"))
    response = scientific_worker.wire.load_reply(capsysbinary.readouterr().out)
    assert response["request"] == "fixture" and response["source_sha256"] == sha256(data).hexdigest()
    assert response["result"]["materialized"] is None
    decoded = scientific_worker._decode("run", path, response["result"])
    assert decoded.status is direct.status and decoded.failure_kind is direct.failure_kind
    assert decoded.message == direct.message and decoded.diagnostics == direct.diagnostics
    assert decoded.raw_result is None

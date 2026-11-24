"""Regression controls for the credential host's executable entry points."""

from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services import project_code_boundary as boundary
from gui.pyxcybsim_workbench.services.experiment_execution_service import run_internal_experiment_spec
from gui.pyxcybsim_workbench.services.experimentspec_service import analyze_experiment_spec_file
from gui.pyxcybsim_workbench.services.notebook_kernel_service import (
    NotebookKernelSession,
    NotebookKernelUnavailableError,
)
from gui.pyxcybsim_workbench.services.python_execution_service import PythonExecutionRequest, run_python_snippet
from gui.pyxcybsim_workbench.viewmodels.execution import (
    ExperimentExecutionFailureKind,
    ExperimentExecutionRequest,
    ExperimentExecutionStatus,
)


pytestmark = pytest.mark.sandbox
EXPERIMENT = (Path(__file__).resolve().parents[2] /
              "experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec")


@pytest.fixture(autouse=True)
def fresh_process_role(monkeypatch):
    monkeypatch.setattr(boundary, "_credential_host", False)
    monkeypatch.setattr(boundary, "_local_code_admitted", False)


def test_credential_process_preserves_static_analysis_and_blocks_local_code(monkeypatch, tmp_path):
    def unexpected(*_args, **_kwargs):
        pytest.fail("Credential process attempted to reach a project-code entry point")

    prefix = "gui.pyxcybsim_workbench.services."
    monkeypatch.setattr(prefix + "experimentspec_service.validate_experiment_spec_model_bound", unexpected)
    monkeypatch.setattr(prefix + "experimentspec_service.lower_experiment_spec", unexpected)
    monkeypatch.setattr(prefix + "experiment_execution_service.run_experiment_spec_file", unexpected)
    monkeypatch.setattr(prefix + "notebook_kernel_service.check_notebook_kernel_dependencies", unexpected)
    boundary.enter_credential_host()
    assert analyze_experiment_spec_file(EXPERIMENT).ok
    diagnostics = analyze_experiment_spec_file(EXPERIMENT, lower=True).diagnostics
    assert diagnostics[-1].code == boundary.ISOLATION_REQUIRED_CODE
    result = run_internal_experiment_spec(ExperimentExecutionRequest(EXPERIMENT))
    assert result.status is ExperimentExecutionStatus.BLOCKED
    assert result.failure_kind is ExperimentExecutionFailureKind.ISOLATION_REQUIRED
    assert result.experiment_name and result.raw_result is None
    assert run_python_snippet(PythonExecutionRequest("print(1)")).message == boundary.ISOLATION_REQUIRED
    kernel = NotebookKernelSession(notebook_path=tmp_path / "example.ipynb", kernel_name="python3")
    with pytest.raises(NotebookKernelUnavailableError, match="isolated worker"):
        kernel.start()


def test_process_that_admitted_local_code_cannot_later_hold_credentials():
    result = analyze_experiment_spec_file(EXPERIMENT, model_bound=True)
    assert result.ok and result.model_binding_report.ok
    with pytest.raises(boundary.ProjectCodeBoundaryError, match="siwc_requires_fresh_workbench_process"):
        boundary.enter_credential_host()

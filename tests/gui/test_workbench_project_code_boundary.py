"""Regression controls for the credential host's executable entry points."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from core import project_code_boundary as process_boundary
from core.scenarios.experiment_specs import parse_experiment_spec_file, validate_experiment_spec
from core.scenarios.experiment_specs import model_resolution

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
    monkeypatch.setattr(process_boundary, "_credential_host", False)
    monkeypatch.setattr(process_boundary, "_protected_actors", frozenset())
    monkeypatch.setattr(process_boundary, "_local_code_admitted", False)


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


def test_direct_core_resolution_denies_before_python_discovery(monkeypatch):
    spec = parse_experiment_spec_file(EXPERIMENT)
    boundary.enter_credential_host()
    assert validate_experiment_spec(spec).ok

    def unexpected(*_args):
        pytest.fail("A credential host reached Python module discovery")

    monkeypatch.setattr(model_resolution, "_importable_origin", unexpected)
    with pytest.raises(model_resolution.ModelResolutionError) as blocked:
        model_resolution.resolve_experiment_model_factory(spec)
    assert blocked.value.failure is model_resolution.ModelResolutionFailure.ISOLATION_REQUIRED


def test_model_resolution_reserves_process_before_discovery(monkeypatch):
    reached, release = Event(), Event()

    def pause_discovery(_name):
        reached.set()
        assert release.wait(5)
        raise RuntimeError("test stops before discovery")

    monkeypatch.setattr(model_resolution, "_importable_origin", pause_discovery)
    with ThreadPoolExecutor(1) as pool:
        operation = pool.submit(model_resolution.resolve_model_module, "fixture.model", context=None)
        try:
            assert reached.wait(5)
            with pytest.raises(boundary.ProjectCodeBoundaryError, match="requires_fresh_workbench"):
                boundary.enter_credential_host()
        finally:
            release.set()
        with pytest.raises(RuntimeError, match="test stops"):
            operation.result(timeout=5)

"""Verify the scientific wire and the Workbench's isolated action lifecycle."""

from pathlib import Path
from threading import Event

import pandas as pd
import pytest

from core.scenarios.experiment_specs import run_experiment_spec_file
from gui.pyxcybsim_workbench.services import scientific_result_wire as wire
from gui.pyxcybsim_workbench.services.scientific_worker import BindResult, _decode
from gui.pyxcybsim_workbench.viewmodels.diagnostics import DiagnosticStage, WorkbenchDiagnostic


pytestmark = pytest.mark.sandbox
ROOT = Path(__file__).resolve().parents[2]
LTI = ROOT / "experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec"


def test_materialized_lti_wire_preserves_tables_and_provenance():
    master = run_experiment_spec_file(LTI)
    payload = wire.load_reply(wire.dump_reply(wire.encode_result(master)))
    result = wire.decode_result(payload, master.spec)
    assert result.outcome_count == 4 and result.provenance == master.provenance
    for name, dataset in master.dataset_artifacts.items():
        received = result.dataset_artifacts[name]
        assert received.provenance == dataset.provenance
        for key, table in dataset.tables.items():
            pd.testing.assert_frame_equal(received.tables[key], table, check_exact=True, check_index_type=True)
    for name, metric in master.metric_artifacts.items():
        received = result.metric_artifacts[name]
        assert received.metadata == metric.metadata
        pd.testing.assert_frame_equal(received.data, metric.data, check_exact=True)


def test_bind_response_normalizes_the_location_and_rejects_invalid_messages():
    diagnostic = WorkbenchDiagnostic(
        "error", "Invalid dose", DiagnosticStage.LOWERING,
        code="fixture_code", hint="Check the source", source_name="other", line=10, column=3,
    )
    data = {"ok": False, "diagnostics": wire.encode_diagnostics((diagnostic,))}
    result = _decode("bind", LTI, wire.load_reply(wire.dump_reply(data)))
    assert result.diagnostics[0].source_name == str(LTI)
    assert result == BindResult(False, result.diagnostics)
    assert result.diagnostics[0].line == 10 and result.diagnostics[0].column == 3
    with pytest.raises(ValueError):
        _decode("bind", LTI, dict(data, ok=True))
    with pytest.raises(ValueError):
        wire.load_reply(b'{"rows":[],"rows":[false]}')
    with pytest.raises(ValueError):
        wire.load_reply(b'{"$untrusted":"data"}')
    assert wire._name("observations.day1") == "observations.day1"


def test_workbench_cancels_without_accepting_a_late_result(monkeypatch, tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QPushButton

    from gui.pyxcybsim_workbench.app import create_application
    from gui.pyxcybsim_workbench.main_window import create_main_window
    from tests.gui.test_workbench_llm_execution import until

    entered, released = Event(), Event()
    path = tmp_path / "project.experimentspec"
    path.write_bytes(LTI.read_bytes())

    class Executor:
        def execute(self, operation, source, cancellation):
            assert operation == "bind" and source == str(path)
            entered.set()
            if not released.wait(5):
                raise TimeoutError()
            assert cancellation.is_set()
            return BindResult(True, ())

    app = create_application(["p1-scientific-qt"])
    from types import SimpleNamespace
    window = create_main_window(
        project_root=tmp_path, explicit_project_root=True,
        workspace_agent_binding=SimpleNamespace(scientific_executor=Executor()),
    )
    try:
        window._open_workbench_artifact_path(path, explicit=True)
        workspace = window._experiment_workspace_widget
        workspace.findChild(QPushButton, "experiment_action_bind_lower").click()
        until(app, entered.is_set)
        assert workspace.property("isolated_experiment_active")
        workspace.findChild(QPushButton, "experiment_cancel_isolated").click()
        released.set()
        until(app, lambda: not workspace.property("isolated_experiment_active"))
        assert workspace.property("last_isolated_terminal") == "cancelled"
        assert workspace.property("last_bind_lower_ok") is False
    finally:
        released.set()
        window.close()



@pytest.mark.parametrize("completion", ("failed", "cancelled", "ready_then_cancelled", "discarded"))
def test_worker_terminal_keeps_valid_monitor_result(monkeypatch, tmp_path, completion):
    from dataclasses import replace
    from types import SimpleNamespace

    from PySide6.QtWidgets import QMessageBox, QPushButton, QTabWidget

    from gui.pyxcybsim_workbench.app import create_application
    from gui.pyxcybsim_workbench.main_window import create_main_window
    from gui.pyxcybsim_workbench.services.experiment_execution_service import (
        run_internal_experiment_spec,
    )
    from gui.pyxcybsim_workbench.viewmodels.execution import ExperimentExecutionRequest
    from tests.gui.test_workbench_llm_execution import until

    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    first, later, replacement = (tmp_path / f"{name}.experimentspec" for name in ("first", "later", "replacement"))
    for source in (first, later, replacement):
        source.write_bytes(LTI.read_bytes())
    valid = run_internal_experiment_spec(ExperimentExecutionRequest(first))
    assert valid.ok
    late_result = replace(valid, requested_path=later, source_path=later)
    entered, release = Event(), Event()

    class Executor:
        def execute(self, operation, path, cancellation):
            assert operation == "run"
            if path == str(first):
                return valid
            assert path == str(later)
            if completion == "failed":
                raise RuntimeError("deterministic Worker failure")
            if completion == "ready_then_cancelled":
                return late_result
            entered.set()
            assert release.wait(5)
            assert cancellation.is_set()
            return late_result

    app = create_application(["monitor-worker-retention"])
    window = create_main_window(
        project_root=tmp_path, explicit_project_root=True,
        workspace_agent_binding=SimpleNamespace(scientific_executor=Executor()),
    )
    try:
        window.show()
        workspace = window._experiment_workspace_widget
        monitor = window._monitor_workspace_widget
        run = workspace.findChild(QPushButton, "experiment_action_execute")
        cancel = workspace.findChild(QPushButton, "experiment_cancel_isolated")
        window._open_workbench_artifact_path(first, explicit=True)
        run.click()
        until(app, lambda: workspace.property("last_isolated_terminal") == "succeeded")
        assert monitor._last_execution_result is valid

        window._open_workbench_artifact_path(later, explicit=True)
        run.click()
        if completion == "ready_then_cancelled":
            assert workspace._isolated_job.result.result(timeout=5) is late_result
            cancel.click()
        elif completion != "failed":
            until(app, entered.is_set)
            if completion == "discarded":
                window._open_workbench_artifact_path(replacement, explicit=True)
            else:
                cancel.click()
            release.set()

        terminal = "cancelled" if completion == "ready_then_cancelled" else completion
        until(app, lambda: workspace.property("last_isolated_terminal") == terminal)
        assert monitor._last_execution_result is valid
        assert monitor.property("last_execution_artifact_count") == 5
        assert monitor.findChild(QPushButton, "monitor_save_artifacts").isEnabled()
        if terminal != "discarded":
            tabs = window.findChild(QTabWidget, "lower_right_tabs")
            view = next(tabs.widget(i) for i in range(tabs.count()) if tabs.tabText(i) == "Execution")
            text = view.toPlainText() if hasattr(view, "toPlainText") else view.text()
            assert ("deterministic Worker failure" if terminal == "failed" else "cancelled") in text
    finally:
        release.set()
        window.close()

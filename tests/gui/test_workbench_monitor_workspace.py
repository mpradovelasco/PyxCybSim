import base64

import pytest

from gui.pyxcybsim_workbench import app
from gui.pyxcybsim_workbench.viewmodels.execution import (
    ExperimentExecutionResult,
    ExperimentExecutionStatus,
)
from gui.pyxcybsim_workbench.viewmodels.results import (
    ExperimentResultArtifactIndex,
    ExperimentResultSummary,
    ResultArtifactSummary,
    ResultTableSummary,
)
from gui.pyxcybsim_workbench.widgets.monitor_workspace import plan_monitor_workspace

pytestmark = pytest.mark.sandbox


def _prepare_qt_offscreen(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    if not app.is_qt_available():
        pytest.skip("PySide6 is not available in this environment")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings

    settings_root = tmp_path / "qt-settings"
    settings_root.mkdir()
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(settings_root))
    app.create_application(["test"])


def test_monitor_workspace_plan_surfaces_plot_recipe_previews() -> None:
    table = ResultTableSummary(
        key="data",
        row_count=8,
        column_names=("ID", "TIME", "VAR", "VALUE", "arm"),
        shape=(8, 5),
        numeric_column_names=("TIME", "VALUE"),
    )
    artifact = ResultArtifactSummary(
        category="dataset",
        name="observations",
        kind="long",
        tables=(table,),
    )
    summary = ExperimentResultSummary(
        experiment_name="WorkbenchInternalExecution",
        source_path=None,
        execution_backend="run_study",
        outcome_count=1,
        materialized_case_count=1,
        dataset_names=("observations",),
        metric_names=(),
        summary_names=(),
        provenance_keys=(),
        artifact_index=ExperimentResultArtifactIndex(dataset_artifacts=(artifact,)),
    )

    plan = plan_monitor_workspace(summary)

    assert plan.status_text == "Execution result loaded"
    assert plan.artifact_count == 1
    assert plan.dataset_count == 1
    assert plan.plot_recipe_count == 1
    assert plan.plot_recipes[0].table_key == "observations:data"
    assert plan.plot_recipes[0].x_column == "TIME"
    assert plan.plot_recipes[0].y_columns == ("VALUE",)
    assert plan.dataset_artifacts == (artifact,)


def test_monitor_workspace_populates_scrollable_result_tabs_and_export(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from types import SimpleNamespace

    from PySide6.QtWidgets import (
        QComboBox,
        QGraphicsView,
        QPlainTextEdit,
        QPushButton,
        QTableWidget,
        QTabWidget,
    )

    from gui.pyxcybsim_workbench.widgets.monitor_workspace import (
        create_monitor_workspace,
        populate_monitor_with_execution_result,
    )

    table = ResultTableSummary(
        key="data",
        row_count=2,
        column_names=("TIME", "VALUE"),
        shape=(2, 2),
        numeric_column_names=("TIME", "VALUE"),
    )
    artifact = ResultArtifactSummary(
        category="dataset",
        name="observations",
        kind="long",
        tables=(table,),
    )
    summary = ExperimentResultSummary(
        experiment_name="WorkbenchInternalExecution",
        source_path=None,
        execution_backend="run_study",
        outcome_count=1,
        materialized_case_count=1,
        dataset_names=("observations",),
        metric_names=(),
        summary_names=(),
        provenance_keys=("execution_backend",),
        artifact_index=ExperimentResultArtifactIndex(dataset_artifacts=(artifact,)),
    )
    raw_artifact = SimpleNamespace(
        name="observations",
        kind="long",
        tables={"data": {"TIME": [0, 1], "VALUE": [1.0, 2.0]}},
        provenance={"source": "test"},
    )
    raw_result = SimpleNamespace(
        spec=SimpleNamespace(name="WorkbenchInternalExecution"),
        dataset_artifacts={"observations": raw_artifact},
        metric_artifacts={},
        summary_artifacts={},
        datasets={"observations": object()},
        metrics={},
        provenance={"execution_backend": "run_study"},
        outcomes=(object(),),
        materialized_cases=(object(),),
    )
    execution = ExperimentExecutionResult(
        requested_path=tmp_path / "case.experimentspec",
        status=ExperimentExecutionStatus.SUCCEEDED,
        message="Execution completed",
        experiment_name="WorkbenchInternalExecution",
        summary=summary,
        raw_result=raw_result,
    )
    workspace = create_monitor_workspace()
    workspace.setProperty("monitor_export_root", str(tmp_path / "exports"))
    workspace.setProperty("monitor_export_dialog_enabled", False)
    workspace.setProperty("monitor_export_dataset_format", "xlsx")
    workspace.setProperty("monitor_export_metric_format", "mat")
    workspace.setProperty("monitor_export_summary_format", "csv")

    populate_monitor_with_execution_result(workspace, execution)

    tabs = workspace.findChild(QTabWidget, "monitor_document_tabs")
    assert tabs is not None
    assert [tabs.tabText(index) for index in range(tabs.count())] == [
        "Overview",
        "Datasets",
        "Metrics",
        "Summaries",
        "Plots",
        "Provenance",
    ]
    assert isinstance(tabs.widget(0), QPlainTextEdit)
    assert tabs.widget(0).isReadOnly()
    assert "Export folder:" in tabs.widget(0).toPlainText()
    dataset_tabs = tabs.widget(1)
    assert isinstance(dataset_tabs, QTabWidget)
    dataset_table = dataset_tabs.widget(0).findChild(QTableWidget, "monitor_table_view")
    assert dataset_table is not None
    assert dataset_table.rowCount() == 2
    assert dataset_table.columnCount() == 2
    plot_panel = tabs.widget(4)
    assert plot_panel.objectName() == "monitor_plot_panel"
    assert plot_panel.findChild(QGraphicsView, "monitor_plot_view") is not None
    x_selector = plot_panel.findChild(QComboBox, "monitor_plot_x_selector")
    y_selector = plot_panel.findChild(QComboBox, "monitor_plot_y_selector")
    assert x_selector is not None
    assert y_selector is not None
    assert x_selector.currentText() == "TIME"
    y_selector.setCurrentText("TIME")
    assert y_selector.currentText() == "TIME"

    save_artifacts = workspace.findChild(QPushButton, "monitor_save_artifacts")
    assert save_artifacts is not None
    assert save_artifacts.isEnabled()
    save_artifacts.click()

    assert workspace.property("last_result_export_ok") is True
    assert workspace.property("last_result_export_dataset_format") == "xlsx"
    assert workspace.property("last_result_export_metric_format") == "mat"
    assert workspace.property("last_result_export_plot_format") == "png"
    export_dir = tmp_path / "exports"
    assert export_dir.exists()
    assert any(path.name == "manifest.json" for path in export_dir.rglob("manifest.json"))
    assert any(path.suffix == ".xlsx" for path in export_dir.rglob("*.xlsx"))
    assert any(path.suffix == ".png" for path in export_dir.rglob("*.png"))
    open_export = workspace.findChild(QPushButton, "monitor_open_export_folder")
    assert open_export is not None
    assert open_export.isEnabled()


def test_monitor_workspace_populates_and_exports_notebook_outputs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from pathlib import Path

    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage
    from PySide6.QtWidgets import (
        QComboBox,
        QLabel,
        QMdiArea,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QTabWidget,
        QWidget,
    )

    from gui.pyxcybsim_workbench.services.monitor_capture_service import NotebookOutputCapture
    from gui.pyxcybsim_workbench.widgets.monitor_workspace import (
        create_monitor_workspace,
        populate_monitor_with_notebook_outputs,
    )

    image = QImage(1, 1, QImage.Format.Format_RGB32)
    image.fill(0xFF336699)
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    png_text = base64.b64encode(bytes(buffer.data())).decode("ascii")
    captures = (
        NotebookOutputCapture(
            notebook_path=Path("analysis.ipynb"),
            cell_index=0,
            output_index=0,
            output_type="stream",
            mime_type="text/plain",
            text="hello\n",
            label="analysis cell 1 output 1",
            timestamp="2026-07-01T00:00:00+00:00",
            execution_count=1,
        ),
        NotebookOutputCapture(
            notebook_path=Path("analysis.ipynb"),
            cell_index=1,
            output_index=0,
            output_type="display_data",
            mime_type="image/png",
            data={"image/png": png_text},
            label="analysis cell 2 output 1",
            timestamp="2026-07-01T00:00:00+00:00",
            execution_count=2,
        ),
    )
    workspace = create_monitor_workspace()
    workspace.setProperty("monitor_export_root", str(tmp_path / "exports"))
    workspace.setProperty("monitor_export_dialog_enabled", False)

    populate_monitor_with_notebook_outputs(workspace, captures)

    tabs = workspace.findChild(QTabWidget, "monitor_document_tabs")
    mdi = workspace.findChild(QMdiArea, "monitor_document_mdi")
    controls = workspace.findChild(QWidget, "monitor_notebook_capture_controls")
    notebook_selector = workspace.findChild(QComboBox, "monitor_notebook_selector")
    cell_selector = workspace.findChild(QComboBox, "monitor_notebook_cell_selector")
    clear_selected = workspace.findChild(QPushButton, "monitor_clear_selected_notebook_captures")
    assert tabs is not None
    assert controls is not None
    assert not controls.isHidden()
    assert workspace.findChild(QLabel, "monitor_notebook_capture_policy") is None
    assert notebook_selector is not None
    assert notebook_selector.count() == 1
    assert notebook_selector.currentData() == "analysis.ipynb"
    assert cell_selector is not None
    assert cell_selector.itemData(0) == -1
    assert cell_selector.count() == 3
    assert clear_selected is not None
    assert clear_selected.isEnabled()
    assert [tabs.tabText(index) for index in range(tabs.count())] == [
        "Overview",
        "Notebook Outputs",
        "Plots",
        "Provenance",
    ]
    assert workspace.property("last_notebook_output_capture_count") == 2
    assert workspace.property("last_notebook_output_session_capture_count") == 2
    assert isinstance(tabs.widget(0), QPlainTextEdit)
    assert tabs.widget(0).toPlainText().startswith(
        "Storage: session-local captures; export explicitly to persist."
    )
    assert isinstance(tabs.widget(1), QScrollArea)
    assert tabs.widget(1).objectName() == "monitor_notebook_outputs_scroll"
    assert tabs.widget(2).findChild(QLabel, "monitor_notebook_plot_image") is not None
    assert mdi is not None
    workspace._document_host.set_presentation_mode("subwindows")
    assert tabs.count() == 0
    assert len(mdi.subWindowList()) == 4
    assert workspace.property("last_notebook_output_session_capture_count") == 2
    workspace._document_host.set_presentation_mode("tabs")
    assert [tabs.tabText(index) for index in range(tabs.count())] == [
        "Overview",
        "Notebook Outputs",
        "Plots",
        "Provenance",
    ]
    populate_monitor_with_notebook_outputs(
        workspace,
        (
            NotebookOutputCapture(
                notebook_path=Path("second.ipynb"),
                cell_index=0,
                output_index=0,
                output_type="stream",
                mime_type="text/plain",
                text="second\n",
                label="second cell 1 output 1",
                timestamp="2026-07-01T00:01:00+00:00",
                execution_count=1,
            ),
        ),
    )
    assert workspace.property("last_notebook_output_capture_count") == 1
    assert workspace.property("last_notebook_output_session_capture_count") == 3
    assert notebook_selector.count() == 2
    assert notebook_selector.currentData() == "second.ipynb"
    notebook_selector.setCurrentIndex(0)
    assert notebook_selector.currentData() == "analysis.ipynb"
    clear_selected.click()
    assert workspace.property("last_monitor_cleared_notebook_path") == "analysis.ipynb"
    assert workspace.property("last_notebook_output_session_capture_count") == 1
    assert notebook_selector.count() == 1
    assert notebook_selector.currentData() == "second.ipynb"
    save_artifacts = workspace.findChild(QPushButton, "monitor_save_artifacts")
    assert save_artifacts is not None
    assert save_artifacts.isEnabled()
    save_artifacts.click()

    assert workspace.property("last_result_export_ok") is True
    export_dir = tmp_path / "exports"
    assert any(path.name == "notebook_outputs_manifest.json" for path in export_dir.rglob("*.json"))
    assert any(path.suffix == ".txt" for path in export_dir.rglob("*.txt"))
    assert not any(path.suffix == ".png" for path in export_dir.rglob("*.png"))
    assert workspace.property("last_result_export_capture_count") == 1



def test_monitor_retains_last_valid_run_and_exports_it_after_failures(monkeypatch, tmp_path):
    import os
    from pathlib import Path

    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QFileDialog, QMessageBox, QPushButton, QTableWidget, QTabWidget

    from gui.pyxcybsim_workbench.main_window import create_main_window
    from gui.pyxcybsim_workbench.services.monitor_capture_service import NotebookOutputCapture
    from gui.pyxcybsim_workbench.widgets.monitor_workspace import (
        populate_monitor_with_notebook_outputs,
    )
    from tests.gui.test_workbench_llm_execution import until
    from tests.gui.test_workbench_scientific_worker import LTI

    application = app.create_application(["monitor-retention"])
    if os.environ.get("PYXCYBSIM_A1_NATIVE_GUI") == "1":
        assert application.platformName() == "windows"
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    project = tmp_path / "project"
    project.mkdir()
    first = project / "first.experimentspec"
    first.write_bytes(LTI.read_bytes())
    invalid = project / "second.experimentspec"
    invalid.write_text("invalid experiment source\n", encoding="utf-8")
    unbound = project / "unbound.experimentspec"
    unbound.write_bytes(LTI.read_bytes().replace(b"two_comp_depot", b"missing_monitor_fixture"))
    third = project / "third.experimentspec"
    third.write_bytes(LTI.read_bytes().replace(b"LTIFixedDoseDatasets", b"MonitorReplacement"))

    window = create_main_window(project_root=project, explicit_project_root=True)
    other_window = None
    try:
        window.show()
        experiment = window._experiment_workspace_widget
        monitor = window._monitor_workspace_widget
        terminal = window.findChild(QTabWidget, "lower_right_tabs")
        tabs = monitor.findChild(QTabWidget, "monitor_document_tabs")
        export = monitor.findChild(QPushButton, "monitor_save_artifacts")
        run = experiment.findChild(QPushButton, "experiment_action_execute")
        monitor.setProperty("monitor_export_dialog_enabled", False)

        def execute(source, expected_status):
            window._open_workbench_artifact_path(source, explicit=True)
            assert run.isEnabled()
            run.click()
            until(application, lambda: experiment.property("last_execution_status") == expected_status)
            assert window.property("project_root") == str(project)

        def terminal_text(name):
            view = next(terminal.widget(i) for i in range(terminal.count()) if terminal.tabText(i) == name)
            return view.toPlainText() if hasattr(view, "toPlainText") else view.text()

        execute(invalid, "failed")
        assert getattr(monitor, "_last_execution_result", None) is None
        assert not export.isEnabled()
        assert "failed" in terminal_text("Execution")

        capture = NotebookOutputCapture(
            notebook_path=project / "analysis.ipynb", cell_index=0, output_index=0,
            output_type="stream", mime_type="text/plain", text="Notebook result",
            label="analysis cell 1 output 1", timestamp="2026-12-01T00:00:00+00:00", execution_count=1,
        )
        populate_monitor_with_notebook_outputs(monitor, (capture,))
        execute(invalid, "failed")
        assert monitor.property("last_execution_status") == "notebook_outputs_captured"
        assert export.isEnabled()
        export.click()
        notebook_export = Path(monitor.property("last_result_export_dir"))
        assert (notebook_export / "notebook_outputs_manifest.json").is_file()

        execute(first, "succeeded")
        prior = monitor._last_execution_result
        assert prior.source_path == first
        assert monitor.property("last_execution_artifact_count") == 5
        dataset_index = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Datasets")
        tabs.setCurrentIndex(dataset_index)
        datasets = tabs.widget(dataset_index)
        observation_index = next(i for i in range(datasets.count()) if datasets.tabText(i) == "observations:data")
        datasets.setCurrentIndex(observation_index)
        table = datasets.currentWidget().findChild(QTableWidget, "monitor_table_view")
        assert table.rowCount() == 56
        columns = [table.horizontalHeaderItem(i).text() for i in range(table.columnCount())]
        assert "UNIT" in columns
        units = {table.item(i, columns.index("UNIT")).text() for i in range(table.rowCount())}
        assert units == {"milligram", "milligram / liter"}

        for source, kind in ((invalid, "parse"), (unbound, "model_binding")):
            execute(source, "failed")
            assert experiment.property("last_execution_failure_kind") == kind
            execution = terminal_text("Execution")
            assert "status: failed" in execution and "error:" in execution
            assert monitor._last_execution_result is prior
            assert monitor.property("last_execution_status") == "succeeded"
            assert monitor.property("last_execution_artifact_count") == 5
            assert tabs.currentIndex() == dataset_index and table.rowCount() == 56
            assert datasets.currentIndex() == observation_index
            assert str(first) in tabs.widget(0).toPlainText()
            assert export.isEnabled()

        export.click()
        assert monitor.property("last_result_export_ok") is True
        exported = Path(monitor.property("last_result_export_dir"))
        assert len(list(exported.glob("*.csv"))) == 5
        assert (exported / "dataset__observations__data.csv").is_file()
        assert not (exported / "notebook_outputs_manifest.json").exists()

        execute(third, "succeeded")
        assert monitor._last_execution_result is not prior
        assert monitor._last_execution_result.source_path == third
        assert "MonitorReplacement" in tabs.widget(0).toPlainText()
        assert str(third) in tabs.widget(0).toPlainText()
        assert export.isEnabled()

        other = tmp_path / "other-project"
        other.mkdir()
        monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(other))
        window.findChild(QAction, "action_open_project").trigger()
        other_window = next(child for child in application._pyxcybsim_project_windows.values()
                            if child.property("project_root") == str(other))
        other_monitor = other_window._monitor_workspace_widget
        assert getattr(other_monitor, "_last_execution_result", None) is None
        assert not other_monitor.findChild(QPushButton, "monitor_save_artifacts").isEnabled()
        assert monitor._last_execution_result.source_path == third

        window.close()
        reopened = create_main_window(project_root=project, explicit_project_root=True)
        try:
            assert reopened.property("project_root") == str(project)
            assert getattr(reopened._monitor_workspace_widget, "_last_execution_result", None) is None
        finally:
            reopened.close()
    finally:
        if other_window is not None:
            other_window.close()
        window.close()

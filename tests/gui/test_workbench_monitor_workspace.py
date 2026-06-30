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

    from PySide6.QtWidgets import QPushButton, QGraphicsView, QPlainTextEdit, QTableWidget, QTabWidget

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
    plot_tabs = tabs.widget(4)
    assert isinstance(plot_tabs, QTabWidget)
    assert plot_tabs.widget(0).findChild(QGraphicsView, "monitor_plot_view") is not None

    save_artifacts = workspace.findChild(QPushButton, "monitor_save_artifacts")
    assert save_artifacts is not None
    assert save_artifacts.isEnabled()
    save_artifacts.click()

    assert workspace.property("last_result_export_ok") is True
    assert workspace.property("last_result_export_format") == "csv"
    export_dir = tmp_path / "exports"
    assert export_dir.exists()
    assert any(path.name == "manifest.json" for path in export_dir.rglob("manifest.json"))
    open_export = workspace.findChild(QPushButton, "monitor_open_export_folder")
    assert open_export is not None
    assert open_export.isEnabled()

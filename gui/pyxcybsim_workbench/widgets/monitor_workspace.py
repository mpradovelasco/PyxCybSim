"""Monitor workspace placeholder widget."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.plot_service import build_monitor_plot_plan
from ..services.result_artifact_service import write_experiment_result_artifacts
from .source_editor import SourceOpeningPlan, can_close_source_widget, create_source_editor_widget
from ..viewmodels.execution import ExperimentExecutionResult, ExperimentExecutionStatus
from ..viewmodels.plots import PlotRecipe
from ..viewmodels.results import ExperimentResultSummary, ResultArtifactSummary


@dataclass(frozen=True)
class MonitorWorkspacePlan:
    """Qt-independent Monitor state derived from execution/result viewmodels."""

    status_text: str = "No experiment run selected"
    experiment_name: str | None = None
    artifact_count: int = 0
    dataset_count: int = 0
    metric_count: int = 0
    summary_count: int = 0
    plot_recipe_count: int = 0
    plot_recipes: tuple[PlotRecipe, ...] = ()
    dataset_artifacts: tuple[ResultArtifactSummary, ...] = ()
    metric_artifacts: tuple[ResultArtifactSummary, ...] = ()
    summary_artifacts: tuple[ResultArtifactSummary, ...] = ()


def plan_monitor_workspace(
    result: ExperimentExecutionResult | ExperimentResultSummary | None = None,
) -> MonitorWorkspacePlan:
    """Build a minimal Monitor plan without touching Qt or recomputing results."""

    if result is None:
        return MonitorWorkspacePlan()
    if isinstance(result, ExperimentExecutionResult):
        if result.summary is None:
            return MonitorWorkspacePlan(
                status_text=result.message or f"Execution {result.status.value}",
                experiment_name=result.experiment_name,
            )
        status_text = (
            "Execution completed"
            if result.status is ExperimentExecutionStatus.SUCCEEDED
            else result.message
        )
        return _plan_from_result_summary(result.summary, status_text=status_text)
    return _plan_from_result_summary(result, status_text="Execution result loaded")


def create_monitor_workspace(plan: MonitorWorkspacePlan | None = None) -> Any:
    """Create the right-side monitor placeholder."""

    active_plan = plan or MonitorWorkspacePlan()
    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout, QPlainTextEdit, QTabWidget, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("monitor_workspace")
    widget.setProperty("plot_recipe_count", active_plan.plot_recipe_count)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    header = QHBoxLayout()
    title = QLabel("Monitor")
    title.setObjectName("monitor_workspace_title")
    header.addWidget(title, 1)
    maximize = QPushButton("Max")
    maximize.setObjectName("monitor_workspace_maximize")
    maximize.setToolTip("Maximize the Monitor panel.")
    restore = QPushButton("Restore")
    restore.setObjectName("monitor_workspace_restore")
    restore.setToolTip("Restore the standard workspace layout.")
    save_artifacts = QPushButton("Save Artifacts")
    save_artifacts.setObjectName("monitor_save_artifacts")
    save_artifacts.setEnabled(False)
    save_artifacts.setToolTip("Export the latest in-memory result artifacts to disk.")
    save_artifacts.clicked.connect(lambda _checked=False, target=widget: _save_latest_artifacts(target))
    header.addWidget(maximize, 0)
    header.addWidget(restore, 0)
    header.addWidget(save_artifacts, 0)
    layout.addLayout(header)
    status = QLabel(active_plan.status_text)
    status.setObjectName("monitor_workspace_status")
    layout.addWidget(status)
    counts = QLabel(
        "Artifacts: "
        f"{active_plan.artifact_count} | "
        f"Datasets: {active_plan.dataset_count} | "
        f"Metrics: {active_plan.metric_count} | "
        f"Summaries: {active_plan.summary_count}"
    )
    counts.setObjectName("monitor_workspace_counts")
    layout.addWidget(counts)
    plots = QLabel(f"Plot recipes: {active_plan.plot_recipe_count}")
    plots.setObjectName("monitor_workspace_plot_recipes")
    layout.addWidget(plots)
    tabs = QTabWidget()
    tabs.setObjectName("monitor_document_tabs")
    tabs.setDocumentMode(True)
    tabs.setTabsClosable(True)
    tabs.tabCloseRequested.connect(lambda index, target=widget: _close_document_tab(target, index))
    overview = QPlainTextEdit()
    overview.setPlainText("Open monitor/result artifacts to inspect them here.")
    overview.setReadOnly(True)
    overview.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
    overview.setObjectName("monitor_workspace_overview")
    overview.setProperty("placeholder_tab", True)
    tabs.addTab(overview, "Overview")
    layout.addWidget(tabs, 1)
    return widget


def create_monitor_artifact_workspace(opening: SourceOpeningPlan) -> Any:
    """Create a Monitor inspection view for output/result artifacts."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QTabWidget, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("monitor_workspace")
    widget.setProperty("active_artifact_path", str(opening.path))
    widget.setProperty("active_workspace_role", "monitor")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(6)
    title = QLabel("Monitor")
    title.setObjectName("monitor_workspace_title")
    layout.addWidget(title)
    status = QLabel(
        "Inspect-only artifact: "
        f"{opening.path.name} | status: {opening.editor_plan.source_status.status.value}"
    )
    status.setObjectName("monitor_workspace_status")
    status.setWordWrap(True)
    layout.addWidget(status)
    tabs = QTabWidget()
    tabs.setObjectName("monitor_document_tabs")
    tabs.setDocumentMode(True)
    tabs.setTabsClosable(True)
    tabs.tabCloseRequested.connect(lambda index, target=widget: _close_document_tab(target, index))
    editor = create_source_editor_widget(opening.editor_plan)
    editor.setProperty("source_path", str(opening.path))
    editor.setProperty("artifact_kind", opening.artifact_kind.value)
    editor.setProperty("workspace_target", "monitor")
    tabs.addTab(editor, opening.path.name)
    layout.addWidget(tabs, 1)
    return widget


def add_monitor_document(workspace: Any, opening: SourceOpeningPlan) -> Any:
    """Add or activate a Monitor artifact tab."""

    from PySide6.QtWidgets import QTabWidget

    tabs = workspace.findChild(QTabWidget, "monitor_document_tabs")
    if tabs is None:
        return None
    source_path = str(opening.path)
    for index in range(tabs.count()):
        if tabs.widget(index).property("source_path") == source_path:
            tabs.setCurrentIndex(index)
            return tabs.widget(index)
    _remove_placeholder_tabs(tabs)
    editor = create_source_editor_widget(opening.editor_plan)
    editor.setProperty("source_path", source_path)
    editor.setProperty("artifact_kind", opening.artifact_kind.value)
    editor.setProperty("workspace_target", "monitor")
    tabs.addTab(editor, opening.path.name)
    tabs.setCurrentWidget(editor)
    workspace.setProperty("active_artifact_path", source_path)
    return editor


def _remove_placeholder_tabs(tabs: Any) -> None:
    for index in reversed(range(tabs.count())):
        widget = tabs.widget(index)
        if widget is not None and widget.property("placeholder_tab"):
            tabs.removeTab(index)
            widget.deleteLater()


def _close_document_tab(workspace: Any, index: int) -> None:
    from PySide6.QtWidgets import QPlainTextEdit, QTabWidget

    tabs = workspace.findChild(QTabWidget, "monitor_document_tabs")
    if tabs is None:
        return
    widget = tabs.widget(index)
    if widget is not None and widget.property("placeholder_tab"):
        return
    if widget is not None and not can_close_source_widget(widget):
        workspace.setProperty("last_close_blocked_unsaved", True)
        return
    tabs.removeTab(index)
    if widget is not None:
        widget.deleteLater()
    if tabs.count() == 0:
        overview = QPlainTextEdit()
        overview.setPlainText("Open monitor/result artifacts to inspect them here.")
        overview.setReadOnly(True)
        overview.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        overview.setObjectName("monitor_workspace_overview")
        overview.setProperty("placeholder_tab", True)
        tabs.addTab(overview, "Overview")


def populate_monitor_with_execution_result(workspace: Any, result: ExperimentExecutionResult) -> None:
    """Expose already-materialized execution result artifacts in Monitor tabs."""

    from PySide6.QtWidgets import QLabel, QPushButton, QPlainTextEdit, QTabWidget

    plan = plan_monitor_workspace(result)
    workspace._last_execution_result = result
    workspace.setProperty("latest_result_storage_policy", "in_memory_until_explicit_export")
    workspace.setProperty("last_execution_status", result.status.value)
    workspace.setProperty("last_execution_artifact_count", plan.artifact_count)
    labels = {
        "monitor_workspace_status": plan.status_text,
        "monitor_workspace_counts": (
            "Artifacts: "
            f"{plan.artifact_count} | "
            f"Datasets: {plan.dataset_count} | "
            f"Metrics: {plan.metric_count} | "
            f"Summaries: {plan.summary_count}"
        ),
        "monitor_workspace_plot_recipes": f"Plot recipes: {plan.plot_recipe_count}",
    }
    for object_name, text in labels.items():
        label = workspace.findChild(QLabel, object_name)
        if label is not None:
            label.setText(text)
    save_button = workspace.findChild(QPushButton, "monitor_save_artifacts")
    if save_button is not None:
        save_button.setEnabled(result.raw_result is not None and plan.artifact_count > 0)
    tabs = workspace.findChild(QTabWidget, "monitor_document_tabs")
    if tabs is None:
        return
    while tabs.count():
        widget = tabs.widget(0)
        tabs.removeTab(0)
        if widget is not None:
            widget.deleteLater()
    export_root = str(workspace.property("monitor_export_root") or "")
    overview = "\n".join(
        (
            plan.status_text,
            f"Experiment: {plan.experiment_name or result.experiment_name or 'unknown'}",
            f"Storage: in memory until explicit Save Artifacts.",
            f"Export folder: {export_root or 'not configured'}",
            f"Artifacts: {plan.artifact_count}",
            f"Datasets: {plan.dataset_count}",
            f"Metrics: {plan.metric_count}",
            f"Summaries: {plan.summary_count}",
        )
    )
    _add_text_tab(tabs, "Overview", overview)
    _add_text_tab(tabs, "Datasets", _artifact_index_text(plan, category="dataset"))
    _add_text_tab(tabs, "Metrics", _artifact_index_text(plan, category="metric"))
    _add_text_tab(tabs, "Summaries", _artifact_index_text(plan, category="summary"))
    _add_text_tab(tabs, "Provenance", _provenance_text(result))


def _save_latest_artifacts(workspace: Any) -> None:
    from datetime import datetime

    from PySide6.QtWidgets import QLabel

    result = getattr(workspace, "_last_execution_result", None)
    raw_result = None if result is None else result.raw_result
    export_root = workspace.property("monitor_export_root") or ""
    if raw_result is None or not export_root:
        _set_monitor_status(workspace, "No in-memory result artifacts are available to export.")
        return
    source_name = (result.experiment_name or "experiment").replace(" ", "_")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    export_dir = Path(str(export_root)) / f"{source_name}_{stamp}"
    export = write_experiment_result_artifacts(raw_result, output_dir=export_dir)
    workspace.setProperty("last_result_export_ok", export.ok)
    workspace.setProperty("last_result_export_dir", str(export.output_dir))
    workspace.setProperty("last_result_export_count", len(export.written_paths))
    _set_monitor_status(workspace, export.message)
    tabs = workspace.findChild(_qt_tab_class(), "monitor_document_tabs")
    if tabs is not None:
        _add_or_replace_text_tab(
            tabs,
            "Export",
            export.message + "\n\n" + "\n".join(str(path) for path in export.written_paths),
        )
    status = workspace.findChild(QLabel, "monitor_workspace_status")
    if status is not None:
        status.setText(export.message)


def _artifact_index_text(plan: MonitorWorkspacePlan, *, category: str) -> str:
    if category == "dataset":
        artifacts = plan.dataset_artifacts
    elif category == "metric":
        artifacts = plan.metric_artifacts
    else:
        artifacts = plan.summary_artifacts
    if not artifacts:
        return f"No {category} artifacts."
    lines = [f"{len(artifacts)} {category} artifact(s)."]
    for artifact in artifacts:
        lines.append("")
        lines.append(f"{artifact.name} ({artifact.kind or 'table'})")
        if artifact.metadata_keys:
            lines.append(f"metadata: {', '.join(artifact.metadata_keys)}")
        for table in artifact.tables:
            lines.append(
                f"- table {table.key}: rows={table.row_count}, "
                f"shape={table.shape}, columns={', '.join(table.column_names) or 'none'}"
            )
            if table.numeric_column_names:
                lines.append(f"  numeric: {', '.join(table.numeric_column_names)}")
    lines.append("")
    lines.append("Use Save Artifacts to export materialized tables for external inspection.")
    return "\n".join(lines)


def _provenance_text(result: ExperimentExecutionResult) -> str:
    summary = result.summary
    if summary is None:
        return result.message or "No provenance summary available."
    return "\n".join(
        (
            f"Execution backend: {summary.execution_backend or 'unknown'}",
            "Provenance keys:",
            *(f"- {key}" for key in summary.provenance_keys),
        )
    )


def _add_text_tab(tabs: Any, name: str, text: str) -> None:
    from PySide6.QtWidgets import QPlainTextEdit

    viewer = QPlainTextEdit()
    viewer.setReadOnly(True)
    viewer.setPlainText(text)
    viewer.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
    tabs.addTab(viewer, name)


def _add_or_replace_text_tab(tabs: Any, name: str, text: str) -> None:
    for index in range(tabs.count()):
        if tabs.tabText(index) == name:
            widget = tabs.widget(index)
            if hasattr(widget, "setPlainText"):
                widget.setPlainText(text)
            tabs.setCurrentIndex(index)
            return
    _add_text_tab(tabs, name, text)
    tabs.setCurrentIndex(tabs.count() - 1)


def _set_monitor_status(workspace: Any, text: str) -> None:
    from PySide6.QtWidgets import QLabel

    label = workspace.findChild(QLabel, "monitor_workspace_status")
    if label is not None:
        label.setText(text)


def _qt_tab_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QTabWidget

    return QTabWidget


def _plan_from_result_summary(
    summary: ExperimentResultSummary,
    *,
    status_text: str,
) -> MonitorWorkspacePlan:
    artifacts = summary.artifact_index
    plot_plan = build_monitor_plot_plan(summary)
    return MonitorWorkspacePlan(
        status_text=status_text,
        experiment_name=summary.experiment_name,
        artifact_count=len(artifacts.all_artifacts),
        dataset_count=len(artifacts.dataset_artifacts),
        metric_count=len(artifacts.metric_artifacts),
        summary_count=len(artifacts.summary_artifacts),
        plot_recipe_count=plot_plan.recipe_count,
        plot_recipes=plot_plan.recipes,
        dataset_artifacts=artifacts.dataset_artifacts,
        metric_artifacts=artifacts.metric_artifacts,
        summary_artifacts=artifacts.summary_artifacts,
    )

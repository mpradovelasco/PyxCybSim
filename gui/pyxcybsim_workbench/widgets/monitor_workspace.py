"""Monitor workspace placeholder widget."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..app import require_qt_runtime
from ..services.plot_service import build_monitor_plot_plan
from .source_editor import SourceOpeningPlan, can_close_source_widget, create_source_editor_widget
from ..viewmodels.execution import ExperimentExecutionResult, ExperimentExecutionStatus
from ..viewmodels.plots import PlotRecipe
from ..viewmodels.results import ExperimentResultSummary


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
    from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout, QTabWidget, QVBoxLayout, QWidget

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
    header.addWidget(maximize, 0)
    header.addWidget(restore, 0)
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
    overview = QLabel("Open monitor/result artifacts to inspect them here.")
    overview.setWordWrap(True)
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
    from PySide6.QtWidgets import QLabel, QTabWidget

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
        overview = QLabel("Open monitor/result artifacts to inspect them here.")
        overview.setWordWrap(True)
        overview.setObjectName("monitor_workspace_overview")
        overview.setProperty("placeholder_tab", True)
        tabs.addTab(overview, "Overview")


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
    )

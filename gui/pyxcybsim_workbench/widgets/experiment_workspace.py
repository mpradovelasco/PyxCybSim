"""Experiment workspace widgets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from .source_editor import SourceOpeningPlan, confirm_close_source_widget, create_source_editor_widget


@dataclass(frozen=True)
class ExperimentWorkspacePlan:
    """Qt-independent visible state for the Experiment workspace."""

    source_opening: SourceOpeningPlan | None = None
    message: str = "No experiment source active"

    @property
    def active_path(self) -> Path | None:
        """Return the active artifact path, if any."""

        return None if self.source_opening is None else self.source_opening.path


EXPERIMENT_ACTIONS = (
    ("Validate", "Validate Experiment Spec", "Validation is planned for an explicit action."),
    ("Bind/Lower", "Bind/Lower Experiment", "Model binding/lowering is not run on open."),
    ("Execute", "Execute Experiment", "Execution requires an explicit runtime action."),
    ("Generate Runner", "Generate Runner", "Runner generation is planned but not executed here."),
    ("Generate Notebook", "Generate Notebook", "Notebook generation is planned but not executed here."),
    ("Open Externally", "Open Externally", "Use File > Open Externally for the active artifact."),
)


def create_experiment_workspace(plan: ExperimentWorkspacePlan | None = None) -> Any:
    """Create the top central workspace for experiment work."""

    active_plan = plan or ExperimentWorkspacePlan()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout, QTabWidget, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("experiment_workspace")
    widget.setProperty("simulation_builder_widgets_available", True)
    widget.setProperty("active_artifact_path", "" if active_plan.active_path is None else str(active_plan.active_path))
    widget.setProperty("active_workspace_role", "experiment")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(6)
    header = QHBoxLayout()
    header.setSpacing(6)
    title = QLabel("Experiment Workspace")
    title.setObjectName("experiment_workspace_title")
    title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    header.addWidget(title, 1)
    maximize = QPushButton("Max")
    maximize.setObjectName("experiment_workspace_maximize")
    maximize.setToolTip("Maximize the Experiment workspace.")
    restore = QPushButton("Restore")
    restore.setObjectName("experiment_workspace_restore")
    restore.setToolTip("Restore the standard workspace layout.")
    header.addWidget(maximize, 0)
    header.addWidget(restore, 0)
    layout.addLayout(header)

    status = QLabel(_status_text(active_plan))
    status.setObjectName("experiment_workspace_status")
    status.setWordWrap(False)
    status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    layout.addWidget(status)

    actions = QHBoxLayout()
    actions.setSpacing(6)
    for key, label, tooltip in EXPERIMENT_ACTIONS:
        button = QPushButton(label)
        button.setObjectName(f"experiment_action_{_object_key(key)}")
        button.setEnabled(False)
        button.setToolTip(tooltip)
        if key == "Validate":
            button.clicked.connect(lambda _checked=False, target=widget: _validate_active_experiment(target))
        elif key == "Bind/Lower":
            button.clicked.connect(lambda _checked=False, target=widget: _bind_lower_active_experiment(target))
        elif key == "Execute":
            button.clicked.connect(lambda _checked=False, target=widget: _execute_active_experiment(target))
        elif key == "Generate Runner":
            button.clicked.connect(lambda _checked=False, target=widget: _generate_active_runner(target))
        elif key == "Generate Notebook":
            button.clicked.connect(lambda _checked=False, target=widget: _generate_active_notebook(target))
        actions.addWidget(button)
    actions.addStretch(1)
    layout.addLayout(actions)

    diagnostics = QLabel(_diagnostics_text(active_plan))
    diagnostics.setObjectName("experiment_workspace_diagnostics")
    diagnostics.setWordWrap(False)
    layout.addWidget(diagnostics)

    empty_state = QLabel("Open an .experimentspec or experiment-related artifact to inspect it here.")
    empty_state.setObjectName("experiment_workspace_empty_state")
    empty_state.setWordWrap(True)
    layout.addWidget(empty_state)

    tabs = QTabWidget()
    tabs.setObjectName("experiment_document_tabs")
    tabs.setTabsClosable(True)
    tabs.setDocumentMode(True)
    tabs.currentChanged.connect(lambda _index, target=widget: _sync_active_document(target))
    tabs.tabCloseRequested.connect(lambda index, target=widget: _close_document_tab(target, index))
    layout.addWidget(tabs, 1)

    if active_plan.source_opening is not None:
        add_experiment_document(widget, active_plan.source_opening)
        return widget

    return widget


def add_experiment_document(workspace: Any, opening: SourceOpeningPlan) -> Any:
    """Add or activate an experiment-related document tab."""

    from PySide6.QtWidgets import QTabWidget

    tabs = workspace.findChild(QTabWidget, "experiment_document_tabs")
    if tabs is None:
        return None
    source_path = str(opening.path)
    for index in range(tabs.count()):
        if tabs.widget(index).property("source_path") == source_path:
            tabs.setCurrentIndex(index)
            _sync_active_document(workspace)
            return tabs.widget(index)
    _set_empty_state_visible(workspace, False)
    editor = create_source_editor_widget(opening.editor_plan)
    editor.setProperty("source_path", source_path)
    editor.setProperty("artifact_kind", opening.artifact_kind.value)
    editor.setProperty("workspace_target", "experiment")
    tabs.addTab(editor, opening.path.name)
    tabs.setCurrentWidget(editor)
    workspace.setProperty("active_artifact_path", source_path)
    workspace.setProperty("active_artifact_kind", opening.artifact_kind.value)
    _sync_active_document(workspace)
    return editor


def _set_empty_state_visible(workspace: Any, visible: bool) -> None:
    from PySide6.QtWidgets import QLabel

    empty_state = workspace.findChild(QLabel, "experiment_workspace_empty_state")
    if empty_state is not None:
        empty_state.setVisible(visible)


def _close_document_tab(workspace: Any, index: int) -> None:
    from PySide6.QtWidgets import QTabWidget

    tabs = workspace.findChild(QTabWidget, "experiment_document_tabs")
    if tabs is None:
        return
    widget = tabs.widget(index)
    if widget is not None and not confirm_close_source_widget(widget, parent=workspace):
        workspace.setProperty("last_close_blocked_unsaved", True)
        return
    tabs.removeTab(index)
    if widget is not None:
        widget.deleteLater()
    if tabs.count() == 0:
        _set_empty_state_visible(workspace, True)
    _sync_active_document(workspace)


def _sync_active_document(workspace: Any) -> None:
    from pathlib import Path

    from PySide6.QtWidgets import QLabel, QTabWidget

    tabs = workspace.findChild(QTabWidget, "experiment_document_tabs")
    current = None if tabs is None else tabs.currentWidget()
    status = workspace.findChild(QLabel, "experiment_workspace_status")
    diagnostics = workspace.findChild(QLabel, "experiment_workspace_diagnostics")
    if current is None:
        workspace.setProperty("active_artifact_path", "")
        workspace.setProperty("active_artifact_kind", "")
        _update_action_buttons(workspace, active_kind="")
        if status is not None:
            status.setText("No experiment source active")
        if diagnostics is not None:
            diagnostics.setText("Diagnostics: no active experiment source.")
        return
    path_text = current.property("source_path") or ""
    mode = "editable" if current.property("editable_source") else "read-only"
    source_status = current.property("source_status") or "unknown"
    workspace.setProperty("active_artifact_path", path_text)
    active_kind = current.property("artifact_kind") or ""
    workspace.setProperty("active_artifact_kind", active_kind)
    _update_action_buttons(workspace, active_kind=active_kind)
    if status is not None:
        status.setText(
            f"Active: {Path(path_text).name} | status: {source_status} | mode: {mode}"
        )
    if diagnostics is not None:
        diagnostics.setText(
            "Diagnostics: not run. Opening a file never validates, lowers, executes, or generates artifacts."
        )


def _update_action_buttons(workspace: Any, *, active_kind: str) -> None:
    from PySide6.QtWidgets import QPushButton

    is_experiment_source = active_kind == "experiment_spec"
    tooltips = {
        "experiment_action_validate": (
            is_experiment_source,
            "Validate the active ExperimentSpec without executing it.",
        ),
        "experiment_action_bind_lower": (
            is_experiment_source,
            "Bind and lower the active ExperimentSpec in memory without executing it.",
        ),
        "experiment_action_execute": (
            is_experiment_source,
            "Execute the active internal ExperimentSpec through the existing execution service.",
        ),
        "experiment_action_generate_runner": (
            is_experiment_source,
            "Generate a Python runner through the existing experimentspec generation service.",
        ),
        "experiment_action_generate_notebook": (
            active_kind == "generated_experiment_runner",
            "Generate a notebook scaffold from the active generated runner.",
        ),
        "experiment_action_open_externally": (
            False,
            "Use File > Open Externally or the project-tree context menu.",
        ),
    }
    for object_name, (enabled, tooltip) in tooltips.items():
        button = workspace.findChild(QPushButton, object_name)
        if button is not None:
            button.setEnabled(enabled)
            button.setToolTip(tooltip)


def _validate_active_experiment(workspace: Any) -> None:
    from ..services.experimentspec_service import analyze_experiment_spec_file
    from PySide6.QtWidgets import QLabel

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    active_tabs = workspace.findChild(_qt_tab_class(), "experiment_document_tabs")
    current = None if active_tabs is None else active_tabs.currentWidget()
    dirty_prefix = ""
    if current is not None and bool(current.property("document_dirty")):
        dirty_prefix = "Validated saved file; unsaved editor changes were not included.\n"
    result = analyze_experiment_spec_file(path_text, model_bound=False, lower=False)
    diagnostics = workspace.findChild(QLabel, "experiment_workspace_diagnostics")
    if diagnostics is not None:
        diagnostics.setText(
            dirty_prefix
            + _format_diagnostics(result.diagnostics, ok_message="Validation passed.")
        )
    workspace.setProperty("last_validation_ok", result.ok)


def _bind_lower_active_experiment(workspace: Any) -> None:
    from ..services.experimentspec_service import analyze_experiment_spec_file

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    result = analyze_experiment_spec_file(path_text, model_bound=True, lower=True)
    workspace.setProperty("last_bind_lower_ok", result.ok)
    _set_experiment_diagnostics(
        workspace,
        _format_diagnostics(result.diagnostics, ok_message="Bind/lower passed."),
    )
    _report_to_main_window_tab(workspace, "Diagnostics", _format_diagnostics(result.diagnostics, ok_message="Bind/lower passed."))


def _generate_active_runner(workspace: Any) -> None:
    from PySide6.QtWidgets import QMessageBox

    from ..services.experiment_generation_service import (
        generate_experiment_runner,
        summarize_experiment_generation_result,
    )
    from ..viewmodels.experiment_generation import ExperimentGenerationRequest

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    answer = QMessageBox.question(
        workspace,
        "Generate experiment runner?",
        "Generate a Python runner from the active .experimentspec?\n\n"
        f"Source: {path_text}\n\n"
        "Existing generated files are protected unless overwrite is explicitly requested.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    workspace.setProperty("last_runner_generation_confirmed", answer == QMessageBox.StandardButton.Yes)
    if answer != QMessageBox.StandardButton.Yes:
        _set_experiment_diagnostics(workspace, "Runner generation cancelled.")
        return
    result = generate_experiment_runner(ExperimentGenerationRequest(path=path_text, overwrite=False))
    workspace.setProperty("last_runner_generation_status", result.status.value)
    workspace.setProperty(
        "last_runner_generation_path",
        "" if result.plan is None or result.plan.generated_path is None else str(result.plan.generated_path),
    )
    message = _format_generation_pairs(summarize_experiment_generation_result(result), prefix=result.message)
    _set_experiment_diagnostics(workspace, message)
    _report_to_main_window_tab(workspace, "Messages", message)
    if result.ok:
        _request_project_refresh(workspace, reason="runner_generation")


def _generate_active_notebook(workspace: Any) -> None:
    from PySide6.QtWidgets import QMessageBox

    from ..services.notebook_generation_service import (
        generate_experiment_notebook,
        summarize_experiment_generation_result,
    )
    from ..viewmodels.experiment_generation import ExperimentNotebookGenerationRequest

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    answer = QMessageBox.question(
        workspace,
        "Generate experiment notebook?",
        "Generate a notebook scaffold from the active runner?\n\n"
        f"Runner: {path_text}\n\n"
        "Existing notebooks are protected unless overwrite is explicitly requested.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    workspace.setProperty("last_notebook_generation_confirmed", answer == QMessageBox.StandardButton.Yes)
    if answer != QMessageBox.StandardButton.Yes:
        _set_experiment_diagnostics(workspace, "Notebook generation cancelled.")
        return
    result = generate_experiment_notebook(ExperimentNotebookGenerationRequest(runner_path=path_text, overwrite=False))
    workspace.setProperty("last_notebook_generation_status", result.status.value)
    workspace.setProperty(
        "last_notebook_generation_path",
        "" if result.plan is None or result.plan.generated_path is None else str(result.plan.generated_path),
    )
    message = _format_generation_pairs(summarize_experiment_generation_result(result), prefix=result.message)
    _set_experiment_diagnostics(workspace, message)
    _report_to_main_window_tab(workspace, "Messages", message)
    if result.ok:
        _request_project_refresh(workspace, reason="notebook_generation")


def _execute_active_experiment(workspace: Any) -> None:
    from PySide6.QtWidgets import QMessageBox

    from ..services.experiment_execution_service import run_internal_experiment_spec
    from ..viewmodels.execution import ExperimentExecutionRequest

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    answer = QMessageBox.question(
        workspace,
        "Execute experiment?",
        "Execute the active internal .experimentspec through the existing execution service?\n\n"
        f"Source: {path_text}\n\n"
        "Execution is never triggered by selection, opening, refresh, or restore.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    workspace.setProperty("last_execution_confirmed", answer == QMessageBox.StandardButton.Yes)
    if answer != QMessageBox.StandardButton.Yes:
        _set_experiment_diagnostics(workspace, "Execution cancelled.")
        return
    result = run_internal_experiment_spec(ExperimentExecutionRequest(path=path_text, validate=True))
    workspace.setProperty("last_execution_status", result.status.value)
    workspace.setProperty("last_execution_failure_kind", result.failure_kind.value)
    message = _format_execution_result(result)
    _set_experiment_diagnostics(workspace, message)
    _report_to_main_window_tab(workspace, "Execution", message)
    _update_monitor_from_execution(workspace, result)


def _format_diagnostics(diagnostics: tuple[Any, ...], *, ok_message: str) -> str:
    if not diagnostics:
        return ok_message
    return "\n".join(
        f"{getattr(item, 'severity', 'info')}: {getattr(item, 'message', str(item))}"
        for item in diagnostics[:5]
    )


def _format_generation_pairs(pairs: tuple[tuple[str, str], ...], *, prefix: str) -> str:
    lines = [prefix or "Workflow result"]
    lines.extend(f"{key}: {value}" for key, value in pairs[:8])
    return "\n".join(lines)


def _format_execution_result(result: Any) -> str:
    lines = [result.message or f"Execution {result.status.value}"]
    lines.append(f"status: {result.status.value}")
    lines.append(f"failure_kind: {result.failure_kind.value}")
    if result.experiment_name:
        lines.append(f"experiment: {result.experiment_name}")
    summary = result.summary
    if summary is not None:
        lines.extend(
            [
                f"outcomes: {summary.outcome_count}",
                f"cases: {summary.materialized_case_count}",
                f"datasets: {', '.join(summary.dataset_names) or 'none'}",
                f"metrics: {', '.join(summary.metric_names) or 'none'}",
                f"summaries: {', '.join(summary.summary_names) or 'none'}",
            ]
        )
    if result.diagnostics:
        lines.append(_format_diagnostics(result.diagnostics, ok_message=""))
    return "\n".join(line for line in lines if line)


def _set_experiment_diagnostics(workspace: Any, text: str) -> None:
    from PySide6.QtWidgets import QLabel

    diagnostics = workspace.findChild(QLabel, "experiment_workspace_diagnostics")
    if diagnostics is not None:
        diagnostics.setText(text)


def _report_to_main_window_tab(workspace: Any, tab_name: str, text: str) -> None:
    from PySide6.QtWidgets import QLabel, QMainWindow, QTabWidget

    parent = workspace.parent()
    while parent is not None and not isinstance(parent, QMainWindow):
        parent = parent.parent()
    if parent is None:
        return
    tabs = parent.findChild(QTabWidget, "lower_right_tabs")
    if tabs is None:
        return
    for index in range(tabs.count()):
        if tabs.tabText(index) != tab_name:
            continue
        label = tabs.widget(index)
        if isinstance(label, QLabel):
            label.setText(text)
        tabs.setCurrentIndex(index)
        return


def _update_monitor_from_execution(workspace: Any, result: Any) -> None:
    from PySide6.QtWidgets import QLabel, QMainWindow

    from .monitor_workspace import plan_monitor_workspace

    parent = workspace.parent()
    while parent is not None and not isinstance(parent, QMainWindow):
        parent = parent.parent()
    if parent is None:
        return
    monitor = parent.findChild(_qt_widget_class(), "monitor_workspace")
    if monitor is None:
        return
    plan = plan_monitor_workspace(result)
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
        label = monitor.findChild(QLabel, object_name)
        if label is not None:
            label.setText(text)
    monitor.setProperty("last_execution_status", result.status.value)
    monitor.setProperty("last_execution_artifact_count", plan.artifact_count)


def _request_project_refresh(workspace: Any, *, reason: str) -> None:
    from PySide6.QtWidgets import QMainWindow

    parent = workspace.parent()
    while parent is not None and not isinstance(parent, QMainWindow):
        parent = parent.parent()
    if parent is None:
        return
    parent.setProperty("last_project_refresh_reason", reason)
    refresher = getattr(parent, "_refresh_project_tree", None)
    if callable(refresher):
        refresher(full_rescan=False)


def _qt_tab_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QTabWidget

    return QTabWidget


def _qt_widget_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QWidget

    return QWidget


def _status_text(plan: ExperimentWorkspacePlan) -> str:
    if plan.source_opening is None:
        return plan.message
    opening = plan.source_opening
    mode = "editable" if opening.editor_plan.editable else "read-only"
    return (
        f"Active: {opening.path.name} | "
        f"status: {opening.editor_plan.source_status.status.value} | "
        f"mode: {mode}"
    )


def _diagnostics_text(plan: ExperimentWorkspacePlan) -> str:
    if plan.source_opening is None:
        return "Diagnostics: no active experiment source."
    return "Diagnostics: not run. Opening a file never validates, lowers, executes, or generates artifacts."


def _object_key(value: str) -> str:
    return value.lower().replace("/", "_").replace(" ", "_")

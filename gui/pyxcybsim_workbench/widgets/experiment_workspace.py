"""Experiment workspace widgets."""

from __future__ import annotations

from concurrent.futures import Future
from dataclasses import dataclass
from pathlib import Path
from threading import Event, Thread
from typing import Any

from ..app import require_qt_runtime
from .source_editor import (
    SourceOpeningPlan,
    confirm_close_source_widget,
    create_source_editor_widget,
)
from .workspace_documents import create_document_host, document_host_for_workspace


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


def create_experiment_workspace(plan: ExperimentWorkspacePlan | None = None, *, scientific_executor=None) -> Any:
    """Create the top central workspace for experiment work."""

    active_plan = plan or ExperimentWorkspacePlan()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

    widget = QWidget()
    widget._scientific_executor = scientific_executor
    widget._isolated_job = None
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
    maximize.setAccessibleName("Focus Experiment workspace")
    maximize.setToolTip("Focus Experiment by hiding the Model workspace.")
    restore = QPushButton("Restore")
    restore.setObjectName("experiment_workspace_restore")
    restore.setAccessibleName("Restore Experiment and Model split")
    restore.setToolTip("Restore the Experiment/Model workspace split.")
    tabs_mode = QPushButton("Tabs")
    tabs_mode.setObjectName("experiment_document_mode_tabs")
    tabs_mode.setCheckable(True)
    tabs_mode.setChecked(True)
    tabs_mode.setToolTip("Show Experiment documents as tabs.")
    mdi_mode = QPushButton("MDI")
    mdi_mode.setObjectName("experiment_document_mode_subwindows")
    mdi_mode.setCheckable(True)
    mdi_mode.setToolTip("Show Experiment documents as internal subwindows.")
    header.addWidget(maximize, 0)
    header.addWidget(restore, 0)
    header.addWidget(tabs_mode, 0)
    header.addWidget(mdi_mode, 0)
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
    if scientific_executor is not None:
        cancel = QPushButton("Cancel")
        cancel.setObjectName("experiment_cancel_isolated")
        cancel.setToolTip("Cancel the isolated experiment operation.")
        cancel.hide()
        cancel.clicked.connect(lambda: cancel_isolated_experiment(widget))
        actions.addWidget(cancel)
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

    host = create_document_host(
        workspace=widget,
        role="experiment",
        tab_object_name="experiment_document_tabs",
        mdi_object_name="experiment_document_mdi",
        close_callback=lambda editor, target=widget: confirm_close_source_widget(editor, parent=target),
        active_callback=lambda _editor, target=widget: _sync_active_document(target),
    )
    tabs_mode.clicked.connect(lambda _checked=False, target=host: target.set_presentation_mode("tabs"))
    mdi_mode.clicked.connect(lambda _checked=False, target=host: target.set_presentation_mode("subwindows"))
    layout.addWidget(host.container, 1)

    if active_plan.source_opening is not None:
        add_experiment_document(widget, active_plan.source_opening)
        return widget

    return widget


def add_experiment_document(workspace: Any, opening: SourceOpeningPlan) -> Any:
    """Add or activate an experiment-related document tab."""

    host = document_host_for_workspace(workspace)
    if host is None:
        return None
    source_path = str(opening.path)
    existing = host.document_for_source_path(source_path)
    if existing is not None:
        host.activate_document(str(existing.property("document_host_id") or source_path))
        _sync_active_document(workspace)
        return existing
    _set_empty_state_visible(workspace, False)
    editor = create_source_editor_widget(opening.editor_plan)
    editor.setProperty("source_path", source_path)
    editor.setProperty("artifact_kind", opening.artifact_kind.value)
    editor.setProperty("workspace_target", "experiment")
    host.add_document(editor, opening.path.name, document_id=source_path)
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
    host = document_host_for_workspace(workspace)
    if host is None:
        return
    if not host.close_document_at_tab(index):
        workspace.setProperty("last_close_blocked_unsaved", True)
        return
    if not host.documents():
        _set_empty_state_visible(workspace, True)
    _sync_active_document(workspace)


def _sync_active_document(workspace: Any) -> None:
    from pathlib import Path

    from PySide6.QtWidgets import QLabel

    host = document_host_for_workspace(workspace)
    current = None if host is None else host.active_document()
    job = workspace._isolated_job
    if job is not None and (current is None or current.property("source_path") != job.path):
        cancel_isolated_experiment(workspace, discard=True)
    status = workspace.findChild(QLabel, "experiment_workspace_status")
    diagnostics = workspace.findChild(QLabel, "experiment_workspace_diagnostics")
    if current is None:
        workspace.setProperty("active_artifact_path", "")
        workspace.setProperty("active_artifact_kind", "")
        _update_action_buttons(workspace, active_kind="")
        _set_empty_state_visible(workspace, True)
        if status is not None:
            status.setText("No experiment source active")
        if diagnostics is not None:
            diagnostics.setText("Diagnostics: no active experiment source.")
        return
    _set_empty_state_visible(workspace, False)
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
    can_execute = is_experiment_source and workspace._isolated_job is None
    tooltips = {
        "experiment_action_validate": (
            is_experiment_source,
            "Validate the active ExperimentSpec without executing it.",
        ),
        "experiment_action_bind_lower": (
            can_execute,
            "Bind and lower the active ExperimentSpec in memory without executing it.",
        ),
        "experiment_action_execute": (
            can_execute,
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

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    host = document_host_for_workspace(workspace)
    current = None if host is None else host.active_document()
    dirty_prefix = ""
    if current is not None and bool(current.property("document_dirty")):
        dirty_prefix = "Validated saved file; unsaved editor changes were not included.\n"
    result = analyze_experiment_spec_file(path_text, model_bound=False, lower=False)
    message = dirty_prefix + _format_diagnostics(result.diagnostics, ok_message="Validation passed.")
    _set_experiment_diagnostics(workspace, "Last validation: passed." if result.ok else "Last validation: diagnostics reported.")
    _report_to_main_window_tab(workspace, "Diagnostics", message)
    workspace.setProperty("last_validation_ok", result.ok)


def _bind_lower_active_experiment(workspace: Any) -> None:
    from ..services.experimentspec_service import analyze_experiment_spec_file

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    if workspace._scientific_executor is not None:
        _start_isolated_experiment(workspace, "bind", path_text)
        return
    result = analyze_experiment_spec_file(path_text, model_bound=True, lower=True)
    _show_bind_result(workspace, result)


def _show_bind_result(workspace: Any, result) -> None:
    workspace.setProperty("last_bind_lower_ok", result.ok)
    message = _format_diagnostics(result.diagnostics, ok_message="Bind/lower passed.")
    _set_experiment_diagnostics(workspace, "Last bind/lower: passed." if result.ok else "Last bind/lower: diagnostics reported.")
    _report_to_main_window_tab(workspace, "Diagnostics", message)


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
        _set_experiment_diagnostics(workspace, "Last generation: cancelled.")
        _report_to_main_window_tab(workspace, "Messages", "Runner generation cancelled.")
        return
    result = generate_experiment_runner(ExperimentGenerationRequest(path=path_text, overwrite=False))
    workspace.setProperty("last_runner_generation_status", result.status.value)
    workspace.setProperty(
        "last_runner_generation_path",
        "" if result.plan is None or result.plan.generated_path is None else str(result.plan.generated_path),
    )
    message = _format_generation_pairs(summarize_experiment_generation_result(result), prefix=result.message)
    _set_experiment_diagnostics(workspace, f"Last runner generation: {result.status.value}.")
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
        _set_experiment_diagnostics(workspace, "Last notebook generation: cancelled.")
        _report_to_main_window_tab(workspace, "Messages", "Notebook generation cancelled.")
        return
    result = generate_experiment_notebook(ExperimentNotebookGenerationRequest(runner_path=path_text, overwrite=False))
    workspace.setProperty("last_notebook_generation_status", result.status.value)
    workspace.setProperty(
        "last_notebook_generation_path",
        "" if result.plan is None or result.plan.generated_path is None else str(result.plan.generated_path),
    )
    message = _format_generation_pairs(summarize_experiment_generation_result(result), prefix=result.message)
    _set_experiment_diagnostics(workspace, f"Last notebook generation: {result.status.value}.")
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
    if workspace._isolated_job is not None:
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
        _set_experiment_diagnostics(workspace, "Last execution: cancelled.")
        _report_to_main_window_tab(workspace, "Execution", "Execution cancelled.")
        return
    if workspace._scientific_executor is not None:
        _start_isolated_experiment(workspace, "run", path_text)
        return
    result = run_internal_experiment_spec(ExperimentExecutionRequest(path=path_text, validate=True))
    _show_execution_result(workspace, result)


def _show_execution_result(workspace: Any, result) -> None:
    workspace.setProperty("last_execution_status", result.status.value)
    workspace.setProperty("last_execution_failure_kind", result.failure_kind.value)
    message = _format_execution_result(result)
    _set_experiment_diagnostics(workspace, f"Last execution: {result.status.value}.")
    _report_to_main_window_tab(workspace, "Execution", message)
    if result.diagnostics:
        _report_to_main_window_tab(workspace, "Diagnostics", _format_diagnostics(result.diagnostics, ok_message=""))
    _update_monitor_from_execution(workspace, result)


@dataclass
class _IsolatedJob:
    path: str
    result: Future
    cancellation: Event
    discard: bool = False


def cancel_isolated_experiment(workspace, *, discard=False):
    job = workspace._isolated_job
    if job is not None:
        job.discard |= discard
        job.cancellation.set()
        if not discard:
            _set_experiment_diagnostics(workspace, "Cancelling isolated experiment…")


def _start_isolated_experiment(workspace, operation, path):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QPushButton

    if workspace._isolated_job is not None:
        return
    executor = workspace._scientific_executor
    job = _IsolatedJob(path, Future(), Event())
    workspace._isolated_job = job
    workspace.setProperty("isolated_experiment_active", True)
    workspace.setProperty("last_bind_lower_ok" if operation == "bind" else "last_execution_status",
                          False if operation == "bind" else "running")
    cancel = workspace.findChild(QPushButton, "experiment_cancel_isolated")
    cancel.show()
    _update_action_buttons(workspace, active_kind=workspace.property("active_artifact_kind"))
    _set_experiment_diagnostics(workspace, "Binding and lowering in the isolated worker…" if operation == "bind"
                               else "Running experiment in the isolated worker…")
    timer = QTimer(workspace, interval=35)

    def execute():
        try:
            job.result.set_result(executor.execute(operation, path, job.cancellation))
        except Exception as exc:
            job.result.set_exception(exc)

    def poll():
        if not job.result.done():
            return
        timer.stop()
        timer.deleteLater()
        workspace._isolated_job = None
        workspace.setProperty("isolated_experiment_active", False)
        cancel.hide()
        _update_action_buttons(workspace, active_kind=workspace.property("active_artifact_kind"))
        if job.discard or workspace.property("active_artifact_path") != path:
            workspace.setProperty("last_isolated_terminal", "discarded")
            if operation == "run":
                workspace.setProperty("last_execution_status", "cancelled")
            return
        if job.cancellation.is_set():
            workspace.setProperty("last_isolated_terminal", "cancelled")
            if operation == "run":
                workspace.setProperty("last_execution_status", "cancelled")
            _set_experiment_diagnostics(workspace, "Isolated experiment cancelled.")
            return
        try:
            result = job.result.result()
        except Exception as exc:
            message = f"Isolated experiment failed. {str(exc)[:400]}"
            workspace.setProperty("last_isolated_terminal", "failed")
            if operation == "run":
                from ..viewmodels.execution import (
                    ExperimentExecutionFailureKind, ExperimentExecutionResult, ExperimentExecutionStatus,
                )

                _show_execution_result(workspace, ExperimentExecutionResult(
                    Path(path), ExperimentExecutionStatus.FAILED, ExperimentExecutionFailureKind.INTERNAL,
                    message=message,
                ))
            else:
                _set_experiment_diagnostics(workspace, "Last bind/lower: worker failed.")
                _report_to_main_window_tab(workspace, "Diagnostics", message)
            return
        workspace.setProperty("last_isolated_terminal", "succeeded" if result.ok else "failed")
        (_show_bind_result if operation == "bind" else _show_execution_result)(workspace, result)

    timer.timeout.connect(poll)
    timer.start()
    Thread(target=execute, name="workbench-scientific-worker", daemon=True).start()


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
        elif hasattr(label, "setPlainText"):
            label.setPlainText(text)
        tabs.setCurrentIndex(index)
        return


def _update_monitor_from_execution(workspace: Any, result: Any) -> None:
    from PySide6.QtWidgets import QMainWindow

    from .monitor_workspace import populate_monitor_with_execution_result

    parent = workspace.parent()
    while parent is not None and not isinstance(parent, QMainWindow):
        parent = parent.parent()
    if parent is None:
        return
    monitor = parent.findChild(_qt_widget_class(), "monitor_workspace")
    if monitor is None:
        return
    populate_monitor_with_execution_result(monitor, result)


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

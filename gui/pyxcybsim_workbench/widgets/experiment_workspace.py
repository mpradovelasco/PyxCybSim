"""Experiment workspace widgets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from .source_editor import SourceOpeningPlan, can_close_source_widget, create_source_editor_widget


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
        actions.addWidget(button)
    actions.addStretch(1)
    layout.addLayout(actions)

    diagnostics = QLabel(_diagnostics_text(active_plan))
    diagnostics.setObjectName("experiment_workspace_diagnostics")
    diagnostics.setWordWrap(False)
    layout.addWidget(diagnostics)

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

    _add_placeholder_tab(tabs)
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
    _remove_placeholder_tabs(tabs)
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


def _add_placeholder_tab(tabs: Any) -> None:
    from PySide6.QtWidgets import QLabel

    placeholder = QLabel("Open an .experimentspec or experiment-related artifact to inspect it here.")
    placeholder.setObjectName("experiment_workspace_placeholder")
    placeholder.setWordWrap(True)
    placeholder.setProperty("placeholder_tab", True)
    index = tabs.addTab(placeholder, "Experiment")
    tabs.setTabEnabled(index, True)


def _remove_placeholder_tabs(tabs: Any) -> None:
    for index in reversed(range(tabs.count())):
        widget = tabs.widget(index)
        if widget is not None and widget.property("placeholder_tab"):
            tabs.removeTab(index)
            widget.deleteLater()


def _close_document_tab(workspace: Any, index: int) -> None:
    from PySide6.QtWidgets import QTabWidget

    tabs = workspace.findChild(QTabWidget, "experiment_document_tabs")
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
        _add_placeholder_tab(tabs)
    _sync_active_document(workspace)


def _sync_active_document(workspace: Any) -> None:
    from pathlib import Path

    from PySide6.QtWidgets import QLabel, QTabWidget

    tabs = workspace.findChild(QTabWidget, "experiment_document_tabs")
    current = None if tabs is None else tabs.currentWidget()
    status = workspace.findChild(QLabel, "experiment_workspace_status")
    diagnostics = workspace.findChild(QLabel, "experiment_workspace_diagnostics")
    if current is None or current.property("placeholder_tab"):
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
            False,
            "Prepare/bind/lower remains explicit service work for a later stabilization pass.",
        ),
        "experiment_action_execute": (
            False,
            "Execution is not wired in this editor stabilization phase.",
        ),
        "experiment_action_generate_runner": (
            False,
            "Runner generation is available through generation services, not this action bar yet.",
        ),
        "experiment_action_generate_notebook": (
            False,
            "Notebook generation is deferred here; generated notebooks remain protected.",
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
    from .source_editor import can_close_source_widget
    from ..services.experimentspec_service import analyze_experiment_spec_file
    from PySide6.QtWidgets import QLabel

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    active_tabs = workspace.findChild(_qt_tab_class(), "experiment_document_tabs")
    current = None if active_tabs is None else active_tabs.currentWidget()
    if current is not None and not can_close_source_widget(current):
        return
    result = analyze_experiment_spec_file(path_text, model_bound=False, lower=False)
    diagnostics = workspace.findChild(QLabel, "experiment_workspace_diagnostics")
    if diagnostics is not None:
        diagnostics.setText(_format_diagnostics(result.diagnostics, ok_message="Validation passed."))
    workspace.setProperty("last_validation_ok", result.ok)


def _format_diagnostics(diagnostics: tuple[Any, ...], *, ok_message: str) -> str:
    if not diagnostics:
        return ok_message
    return "\n".join(
        f"{getattr(item, 'severity', 'info')}: {getattr(item, 'message', str(item))}"
        for item in diagnostics[:5]
    )


def _qt_tab_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QTabWidget

    return QTabWidget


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

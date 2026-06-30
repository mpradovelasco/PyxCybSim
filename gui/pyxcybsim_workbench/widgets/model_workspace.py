"""Model workspace widgets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from .source_editor import SourceOpeningPlan, can_close_source_widget, create_source_editor_widget


@dataclass(frozen=True)
class ModelWorkspacePlan:
    """Qt-independent visible state for the Model workspace."""

    source_opening: SourceOpeningPlan | None = None
    message: str = "No model source active"

    @property
    def active_path(self) -> Path | None:
        """Return the active artifact path, if any."""

        return None if self.source_opening is None else self.source_opening.path


MODEL_ACTIONS = (
    ("Validate", "Validate Model Spec", "Validation is planned for an explicit action."),
    ("Lower", "Lower Model Spec", "Lowering is not run on open."),
    ("Generate", "Generate Python Model", "Generation is planned but not executed here."),
    ("Open Generated", "Open Generated Module", "Generated module discovery is planned."),
    ("Open Externally", "Open Externally", "Use File > Open Externally for the active artifact."),
)


def create_model_workspace(plan: ModelWorkspacePlan | None = None) -> Any:
    """Create the lower central workspace for model work."""

    active_plan = plan or ModelWorkspacePlan()
    require_qt_runtime()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout, QTabWidget, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("model_workspace")
    widget.setProperty("simulation_builder_widgets_available", True)
    widget.setProperty("active_artifact_path", "" if active_plan.active_path is None else str(active_plan.active_path))
    widget.setProperty("active_workspace_role", "model")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(6)
    header = QHBoxLayout()
    header.setSpacing(6)
    title = QLabel("Model Workspace")
    title.setObjectName("model_workspace_title")
    title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    header.addWidget(title, 1)
    maximize = QPushButton("Max")
    maximize.setObjectName("model_workspace_maximize")
    maximize.setToolTip("Maximize the Model workspace.")
    restore = QPushButton("Restore")
    restore.setObjectName("model_workspace_restore")
    restore.setToolTip("Restore the standard workspace layout.")
    header.addWidget(maximize, 0)
    header.addWidget(restore, 0)
    layout.addLayout(header)

    status = QLabel(_status_text(active_plan))
    status.setObjectName("model_workspace_status")
    status.setWordWrap(False)
    status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    layout.addWidget(status)

    actions = QHBoxLayout()
    actions.setSpacing(6)
    for key, label, tooltip in MODEL_ACTIONS:
        button = QPushButton(label)
        button.setObjectName(f"model_action_{_object_key(key)}")
        button.setEnabled(False)
        button.setToolTip(tooltip)
        if key == "Validate":
            button.clicked.connect(lambda _checked=False, target=widget: _validate_active_model(target, lower=False))
        elif key == "Lower":
            button.clicked.connect(lambda _checked=False, target=widget: _validate_active_model(target, lower=True))
        actions.addWidget(button)
    actions.addStretch(1)
    layout.addLayout(actions)

    diagnostics = QLabel(_diagnostics_text(active_plan))
    diagnostics.setObjectName("model_workspace_diagnostics")
    diagnostics.setWordWrap(False)
    layout.addWidget(diagnostics)

    tabs = QTabWidget()
    tabs.setObjectName("model_document_tabs")
    tabs.setTabsClosable(True)
    tabs.setDocumentMode(True)
    tabs.currentChanged.connect(lambda _index, target=widget: _sync_active_document(target))
    tabs.tabCloseRequested.connect(lambda index, target=widget: _close_document_tab(target, index))
    layout.addWidget(tabs, 1)

    if active_plan.source_opening is not None:
        add_model_document(widget, active_plan.source_opening)
        return widget

    _add_placeholder_tab(tabs)
    return widget


def add_model_document(workspace: Any, opening: SourceOpeningPlan) -> Any:
    """Add or activate a model-related document tab."""

    from PySide6.QtWidgets import QTabWidget

    tabs = workspace.findChild(QTabWidget, "model_document_tabs")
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
    editor.setProperty("workspace_target", "model")
    tabs.addTab(editor, opening.path.name)
    tabs.setCurrentWidget(editor)
    workspace.setProperty("active_artifact_path", source_path)
    workspace.setProperty("active_artifact_kind", opening.artifact_kind.value)
    _sync_active_document(workspace)
    return editor


def _add_placeholder_tab(tabs: Any) -> None:
    from PySide6.QtWidgets import QLabel

    placeholder = QLabel("Open a .modelspec or model-related artifact to inspect it here.")
    placeholder.setObjectName("model_workspace_placeholder")
    placeholder.setWordWrap(True)
    placeholder.setProperty("placeholder_tab", True)
    tabs.addTab(placeholder, "Model")


def _remove_placeholder_tabs(tabs: Any) -> None:
    for index in reversed(range(tabs.count())):
        widget = tabs.widget(index)
        if widget is not None and widget.property("placeholder_tab"):
            tabs.removeTab(index)
            widget.deleteLater()


def _close_document_tab(workspace: Any, index: int) -> None:
    from PySide6.QtWidgets import QTabWidget

    tabs = workspace.findChild(QTabWidget, "model_document_tabs")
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

    tabs = workspace.findChild(QTabWidget, "model_document_tabs")
    current = None if tabs is None else tabs.currentWidget()
    status = workspace.findChild(QLabel, "model_workspace_status")
    diagnostics = workspace.findChild(QLabel, "model_workspace_diagnostics")
    if current is None or current.property("placeholder_tab"):
        workspace.setProperty("active_artifact_path", "")
        workspace.setProperty("active_artifact_kind", "")
        _update_action_buttons(workspace, active_kind="")
        if status is not None:
            status.setText("No model source active")
        if diagnostics is not None:
            diagnostics.setText("Diagnostics: no active model source.")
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
            "Diagnostics: not run. Opening a file never validates, lowers, or generates artifacts."
        )


def _update_action_buttons(workspace: Any, *, active_kind: str) -> None:
    from PySide6.QtWidgets import QPushButton

    is_model_source = active_kind == "model_spec"
    tooltips = {
        "model_action_validate": (
            is_model_source,
            "Validate the active ModelSpec without generating code.",
        ),
        "model_action_lower": (
            is_model_source,
            "Lower the active ModelSpec in memory without writing generated code.",
        ),
        "model_action_generate": (
            False,
            "Python model generation is available through generation services, not this action bar yet.",
        ),
        "model_action_open_generated": (
            False,
            "Generated module discovery/opening is deferred for this action bar.",
        ),
        "model_action_open_externally": (
            False,
            "Use File > Open Externally or the project-tree context menu.",
        ),
    }
    for object_name, (enabled, tooltip) in tooltips.items():
        button = workspace.findChild(QPushButton, object_name)
        if button is not None:
            button.setEnabled(enabled)
            button.setToolTip(tooltip)


def _validate_active_model(workspace: Any, *, lower: bool) -> None:
    from PySide6.QtWidgets import QLabel

    from ..services.modelspec_service import analyze_model_spec_file

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    active_tabs = workspace.findChild(_qt_tab_class(), "model_document_tabs")
    current = None if active_tabs is None else active_tabs.currentWidget()
    if current is not None and not can_close_source_widget(current):
        return
    result = analyze_model_spec_file(path_text, lower=lower)
    diagnostics = workspace.findChild(QLabel, "model_workspace_diagnostics")
    if diagnostics is not None:
        diagnostics.setText(
            _format_diagnostics(
                result.diagnostics,
                ok_message="Lowering passed." if lower else "Validation passed.",
            )
        )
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


def _status_text(plan: ModelWorkspacePlan) -> str:
    if plan.source_opening is None:
        return plan.message
    opening = plan.source_opening
    mode = "editable" if opening.editor_plan.editable else "read-only"
    return (
        f"Active: {opening.path.name} | "
        f"status: {opening.editor_plan.source_status.status.value} | "
        f"mode: {mode}"
    )


def _diagnostics_text(plan: ModelWorkspacePlan) -> str:
    if plan.source_opening is None:
        return "Diagnostics: no active model source."
    return "Diagnostics: not run. Opening a file never validates, lowers, or generates artifacts."


def _object_key(value: str) -> str:
    return value.lower().replace("/", "_").replace(" ", "_")

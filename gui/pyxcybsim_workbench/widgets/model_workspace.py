"""Model workspace widgets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from .source_editor import (
    SourceOpeningPlan,
    confirm_close_source_widget,
    create_source_editor_widget,
)
from .workspace_documents import create_document_host, document_host_for_workspace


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
    from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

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
    restore.setToolTip("Restore the Experiment/Model workspace split.")
    tabs_mode = QPushButton("Tabs")
    tabs_mode.setObjectName("model_document_mode_tabs")
    tabs_mode.setCheckable(True)
    tabs_mode.setChecked(True)
    tabs_mode.setToolTip("Show Model documents as tabs.")
    mdi_mode = QPushButton("MDI")
    mdi_mode.setObjectName("model_document_mode_subwindows")
    mdi_mode.setCheckable(True)
    mdi_mode.setToolTip("Show Model documents as internal subwindows.")
    header.addWidget(maximize, 0)
    header.addWidget(restore, 0)
    header.addWidget(tabs_mode, 0)
    header.addWidget(mdi_mode, 0)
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
        elif key == "Generate":
            button.clicked.connect(lambda _checked=False, target=widget: _generate_active_model(target))
        elif key == "Open Generated":
            button.clicked.connect(lambda _checked=False, target=widget: _plan_open_generated_model(target))
        actions.addWidget(button)
    actions.addStretch(1)
    layout.addLayout(actions)

    diagnostics = QLabel(_diagnostics_text(active_plan))
    diagnostics.setObjectName("model_workspace_diagnostics")
    diagnostics.setWordWrap(False)
    layout.addWidget(diagnostics)

    empty_state = QLabel("Open a .modelspec or model-related artifact to inspect it here.")
    empty_state.setObjectName("model_workspace_empty_state")
    empty_state.setWordWrap(True)
    layout.addWidget(empty_state)

    host = create_document_host(
        workspace=widget,
        role="model",
        tab_object_name="model_document_tabs",
        mdi_object_name="model_document_mdi",
        close_callback=lambda editor, target=widget: confirm_close_source_widget(editor, parent=target),
        active_callback=lambda _editor, target=widget: _sync_active_document(target),
    )
    tabs_mode.clicked.connect(lambda _checked=False, target=host: target.set_presentation_mode("tabs"))
    mdi_mode.clicked.connect(lambda _checked=False, target=host: target.set_presentation_mode("subwindows"))
    layout.addWidget(host.container, 1)

    if active_plan.source_opening is not None:
        add_model_document(widget, active_plan.source_opening)
        return widget

    return widget


def add_model_document(workspace: Any, opening: SourceOpeningPlan) -> Any:
    """Add or activate a model-related document tab."""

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
    editor.setProperty("workspace_target", "model")
    host.add_document(editor, opening.path.name, document_id=source_path)
    workspace.setProperty("active_artifact_path", source_path)
    workspace.setProperty("active_artifact_kind", opening.artifact_kind.value)
    _sync_active_document(workspace)
    return editor


def _set_empty_state_visible(workspace: Any, visible: bool) -> None:
    from PySide6.QtWidgets import QLabel

    empty_state = workspace.findChild(QLabel, "model_workspace_empty_state")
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
    status = workspace.findChild(QLabel, "model_workspace_status")
    diagnostics = workspace.findChild(QLabel, "model_workspace_diagnostics")
    if current is None:
        workspace.setProperty("active_artifact_path", "")
        workspace.setProperty("active_artifact_kind", "")
        _update_action_buttons(workspace, active_kind="")
        _set_empty_state_visible(workspace, True)
        if status is not None:
            status.setText("No model source active")
        if diagnostics is not None:
            diagnostics.setText("Diagnostics: no active model source.")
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
            is_model_source,
            "Generate a Python model module through the existing modelspec generation service.",
        ),
        "model_action_open_generated": (
            is_model_source,
            "Plan/open the generated module path without generating code.",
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
    from ..services.modelspec_service import analyze_model_spec_file

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    host = document_host_for_workspace(workspace)
    current = None if host is None else host.active_document()
    dirty_prefix = ""
    if current is not None and bool(current.property("document_dirty")):
        dirty_prefix = "Validated saved file; unsaved editor changes were not included.\n"
    result = analyze_model_spec_file(path_text, lower=lower)
    message = dirty_prefix + _format_diagnostics(
        result.diagnostics,
        ok_message="Lowering passed." if lower else "Validation passed.",
    )
    _set_model_diagnostics(
        workspace,
        f"Last {'lowering' if lower else 'validation'}: {'passed' if result.ok else 'diagnostics reported'}.",
    )
    _report_to_main_window_tab(workspace, "Diagnostics", message)
    workspace.setProperty("last_validation_ok", result.ok)


def _generate_active_model(workspace: Any) -> None:
    from PySide6.QtWidgets import QMessageBox

    from ..services.model_generation_service import (
        generate_model_from_spec,
        summarize_model_generation_result,
    )
    from ..viewmodels.model_generation import ModelGenerationRequest

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    answer = QMessageBox.question(
        workspace,
        "Generate Python model?",
        "Generate the Python model module from the active .modelspec?\n\n"
        f"Source: {path_text}\n\n"
        "Existing generated files are protected unless overwrite is explicitly requested.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    workspace.setProperty("last_model_generation_confirmed", answer == QMessageBox.StandardButton.Yes)
    if answer != QMessageBox.StandardButton.Yes:
        _set_model_diagnostics(workspace, "Last model generation: cancelled.")
        _report_to_main_window_tab(workspace, "Messages", "Model generation cancelled.")
        return
    result = generate_model_from_spec(
        ModelGenerationRequest(
            path=path_text,
            overwrite=False,
            project_root=_main_window_project_root(workspace),
        )
    )
    workspace.setProperty("last_model_generation_status", result.status.value)
    workspace.setProperty(
        "last_model_generation_path",
        "" if result.plan is None or result.plan.generated_path is None else str(result.plan.generated_path),
    )
    _set_model_diagnostics(
        workspace,
        f"Last model generation: {result.status.value}.",
    )
    _report_to_main_window_tab(
        workspace,
        "Messages",
        _format_generation_pairs(summarize_model_generation_result(result), prefix=result.message),
    )
    if result.ok:
        _request_project_refresh(workspace, reason="model_generation")


def _plan_open_generated_model(workspace: Any) -> None:
    from ..services.model_generation_service import (
        plan_model_generation,
        summarize_model_generation_result,
    )
    from ..viewmodels.model_generation import ModelGenerationRequest

    path_text = workspace.property("active_artifact_path") or ""
    if not path_text:
        return
    result = plan_model_generation(
        ModelGenerationRequest(
            path=path_text,
            overwrite=False,
            project_root=_main_window_project_root(workspace),
        )
    )
    generated_path = "" if result.plan is None or result.plan.generated_path is None else str(result.plan.generated_path)
    workspace.setProperty("last_open_generated_model_status", result.status.value)
    workspace.setProperty("last_open_generated_model_path", generated_path)
    message = _format_generation_pairs(
        summarize_model_generation_result(result),
        prefix=f"Generated model module: {generated_path or result.message}",
    )
    _set_model_diagnostics(workspace, f"Generated module plan: {result.status.value}.")
    _report_to_main_window_tab(workspace, "Messages", message)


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


def _set_model_diagnostics(workspace: Any, text: str) -> None:
    from PySide6.QtWidgets import QLabel

    diagnostics = workspace.findChild(QLabel, "model_workspace_diagnostics")
    if diagnostics is not None:
        diagnostics.setText(text)


def _report_to_main_window_tab(workspace: Any, tab_name: str, text: str) -> None:
    from PySide6.QtWidgets import QMainWindow, QTabWidget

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
        widget = tabs.widget(index)
        if hasattr(widget, "setPlainText"):
            widget.setPlainText(text)
        elif hasattr(widget, "setText"):
            widget.setText(text)
        tabs.setCurrentIndex(index)
        return


def _main_window_project_root(workspace: Any) -> str | None:
    """Return the main window's ``project_root`` property, if the workspace has one."""

    from PySide6.QtWidgets import QMainWindow

    parent = workspace.parent()
    while parent is not None and not isinstance(parent, QMainWindow):
        parent = parent.parent()
    if parent is None:
        return None
    return str(parent.property("project_root") or "") or None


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

"""Simple source preview/editor adapters for Workbench artifacts."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from difflib import unified_diff
from enum import StrEnum
from pathlib import Path
from typing import Any

from core.config.paths import is_inside_installation

from ..app import require_qt_runtime
from ..services.action_policy import DETACH_REQUIRES_ADVANCED_MESSAGE, effective_detach_allowed
from ..services.artifact_registry import ArtifactKind, classify_artifact
from ..services.declarative_language_service import detect_declarative_source_kind
from ..services.simulation_builder_schema import (
    builder_spec_from_json_text,
    is_external_builder_kind,
)
from ..services.source_persistence import (
    MAX_SOURCE_PREVIEW_BYTES,
    SourceConflict,
    SourceFormatError,
    SourceRevision,
    editor_text,
    read_source_revision,
    recovery_files,
    save_source_text,
)
from ..services.source_status import SourceStatus, SourceStatusInfo, classify_source_status
from .syntax_highlighters import apply_syntax_highlighting

TEXT_LIKE_SUFFIXES = frozenset(
    {
        ".experimentspec",
        ".csv",
        ".ipynb",
        ".json",
        ".md",
        ".modelspec",
        ".py",
        ".toml",
        ".tsv",
        ".txt",
        ".yaml",
        ".yml",
    }
)


@dataclass(frozen=True)
class SourceEditorPlan:
    """Qt-independent plan for previewing or editing one artifact."""

    path: Path
    source_status: SourceStatusInfo
    text: str
    editable: bool
    read_only_reason: str
    declarative_language_kind: str | None = None
    language_assistance_available: bool = False
    llm_assistance_available: bool = False
    generated_from_path: Path | None = None
    generation_available: bool = False
    experiment_runner_generation_available: bool = False
    notebook_generation_available: bool = False
    simulation_builder_generation_available: bool = False
    external_simulation_builder_generation_available: bool = False
    truncated: bool = False
    save_allowed: bool = False
    notebook_editable: bool = False
    source_revision: SourceRevision | None = None
    project_root: Path | None = None

    @property
    def status_label(self) -> str:
        """Stable source-status label for display."""

        return self.source_status.status.value


class SourceOpenTarget(StrEnum):
    """Default target for opening an artifact from the Workbench tree."""

    EMBEDDED_PREVIEW = "embedded_preview"
    EXTERNAL_RECOMMENDED = "external_recommended"
    INSPECT_ONLY = "inspect_only"


@dataclass(frozen=True)
class SourceOpeningPlan:
    """Role-aware, Qt-independent source-opening decision for one artifact."""

    path: Path
    artifact_kind: ArtifactKind
    editor_plan: SourceEditorPlan
    default_target: SourceOpenTarget
    external_open_available: bool
    external_edit_recommended: bool
    read_only_recommended: bool
    authoritative_source_path: Path | None
    message: str

    @property
    def embedded_preview_available(self) -> bool:
        """Whether the embedded Source dock can show a safe preview."""

        return is_text_like_artifact(self.path) or bool(self.editor_plan.text)


def is_text_like_artifact(path: str | Path) -> bool:
    """Return whether the artifact can be shown by the simple text preview."""

    path = Path(path)
    return (
        path.suffix.lower() in TEXT_LIKE_SUFFIXES
        or path.name.lower().endswith(".simulationbuilder.json")
    )


def plan_source_opening(
    path: str | Path,
    *,
    project_root: str | Path | None = None,
    max_bytes: int = MAX_SOURCE_PREVIEW_BYTES,
    allow_unknown_python_edit: bool = False,
) -> SourceOpeningPlan:
    """Build the central role-aware source-opening plan for one artifact."""

    artifact_path = Path(path)
    root = None if project_root is None else Path(project_root)
    editor_plan = plan_source_editor(
        artifact_path,
        project_root=root,
        max_bytes=max_bytes,
        allow_unknown_python_edit=allow_unknown_python_edit,
    )
    artifact_kind = classify_artifact(artifact_path, project_root=root)
    default_target = _default_open_target(
        artifact_path,
        artifact_kind=artifact_kind,
        editor_plan=editor_plan,
    )
    external_edit_recommended = _external_edit_recommended(
        artifact_kind=artifact_kind,
        editor_plan=editor_plan,
    )
    read_only_recommended = _read_only_recommended_for_opening(
        artifact_kind=artifact_kind,
        editor_plan=editor_plan,
    )
    authoritative_source_path = editor_plan.generated_from_path
    return SourceOpeningPlan(
        path=artifact_path,
        artifact_kind=artifact_kind,
        editor_plan=editor_plan,
        default_target=default_target,
        external_open_available=True,
        external_edit_recommended=external_edit_recommended,
        read_only_recommended=read_only_recommended,
        authoritative_source_path=authoritative_source_path,
        message=_source_open_message(
            artifact_kind=artifact_kind,
            editor_plan=editor_plan,
            default_target=default_target,
            authoritative_source_path=authoritative_source_path,
        ),
    )


def plan_source_editor(
    path: str | Path,
    *,
    project_root: str | Path | None = None,
    max_bytes: int = MAX_SOURCE_PREVIEW_BYTES,
    allow_unknown_python_edit: bool = False,
) -> SourceEditorPlan:
    """Build a source editor plan without constructing Qt widgets."""

    artifact_path = Path(path)
    installed = is_inside_installation(artifact_path)
    status = classify_source_status(
        artifact_path,
        project_root=None if project_root is None else Path(project_root),
    )
    artifact_kind = classify_artifact(
        artifact_path,
        project_root=None if project_root is None else Path(project_root),
    )
    text_like = is_text_like_artifact(artifact_path)
    notebook_preview = artifact_path.suffix.lower() == ".ipynb"
    text_save_eligible = not installed and (
        status.is_editable_source
        or (
            allow_unknown_python_edit
            and artifact_kind is ArtifactKind.PYTHON
            and status.status is SourceStatus.UNKNOWN
        )
    )
    text, truncated, read_error, revision = _read_text_preview(
        artifact_path, max_bytes=max_bytes, guarded=text_save_eligible,
    )
    notebook_editable = (
        notebook_preview
        and not installed
        and read_error is None
        and artifact_kind in {ArtifactKind.NOTEBOOK, ArtifactKind.DETACHED_NOTEBOOK}
        and status.status not in {
            SourceStatus.GENERATED,
            SourceStatus.STALE_GENERATED,
            SourceStatus.OUTPUT,
            SourceStatus.EXTERNAL_ARTIFACT,
        }
    )
    text_editable = revision is not None and read_error is None
    editable = text_editable or notebook_editable
    declarative_kind = detect_declarative_source_kind(artifact_path)
    generation_available = not installed and suffix_is_modelspec(artifact_path) and status.is_editable_source
    experiment_runner_generation_available = (
        not installed and artifact_path.suffix.lower() == ".experimentspec" and status.is_editable_source
    )
    simulation_builder_generation_available = (
        not installed
        and artifact_path.name.lower().endswith(".simulationbuilder.json")
        and status.is_editable_source
    )
    external_simulation_builder_generation_available = False
    if simulation_builder_generation_available and not truncated and read_error is None:
        spec, diagnostics = builder_spec_from_json_text(text, source_name=str(artifact_path))
        if spec is not None and not diagnostics:
            external_simulation_builder_generation_available = is_external_builder_kind(spec.kind)
    notebook_generation_available = (
        not installed
        and artifact_path.suffix.lower() == ".py"
        and status.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}
        and status.source_path is not None
        and status.source_path.suffix.lower() == ".experimentspec"
    )
    llm_assistance_available = (
        text_like
        and read_error is None
        and status.status in {
            SourceStatus.SOURCE,
            SourceStatus.GENERATED,
            SourceStatus.STALE_GENERATED,
            SourceStatus.DETACHED,
            SourceStatus.OUTPUT,
            SourceStatus.UNKNOWN,
        }
    )
    if installed:
        reason = "Installed source. Use a working copy for edits."
    elif truncated and not notebook_preview:
        reason = "Preview truncated. Open the complete source externally to edit it."
    elif text_save_eligible and not notebook_preview and read_error is not None:
        reason = read_error
    else:
        reason = "" if editable else _read_only_reason(
            artifact_path,
            status,
            text_like=text_like,
            read_error=read_error,
        )
    return SourceEditorPlan(
        path=artifact_path,
        source_status=status,
        text=text,
        editable=editable,
        read_only_reason=reason,
        declarative_language_kind=None if declarative_kind is None else declarative_kind.value,
        language_assistance_available=editable and declarative_kind is not None,
        llm_assistance_available=llm_assistance_available,
        generated_from_path=status.source_path,
        generation_available=generation_available,
        experiment_runner_generation_available=experiment_runner_generation_available,
        notebook_generation_available=notebook_generation_available,
        simulation_builder_generation_available=simulation_builder_generation_available,
        external_simulation_builder_generation_available=(
            external_simulation_builder_generation_available
        ),
        truncated=truncated,
        save_allowed=editable,
        notebook_editable=notebook_editable,
        source_revision=revision,
        project_root=None if project_root is None else Path(project_root),
    )


def create_source_editor_for_path(
    path: str | Path,
    *,
    project_root: str | Path | None = None,
) -> Any:
    """Create a simple source editor widget for one path."""

    return create_source_editor_widget(plan_source_editor(path, project_root=project_root))


def create_source_editor_placeholder() -> Any:
    """Create an empty source viewer placeholder for the shell."""

    require_qt_runtime()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    widget = QWidget()
    widget.setObjectName("source_editor_placeholder")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8, 8, 8, 8)
    label = QLabel("Source")
    label.setObjectName("source_editor_placeholder_label")
    layout.addWidget(label)
    layout.addStretch(1)
    return widget


def create_source_editor_widget(plan: SourceEditorPlan) -> Any:
    """Create a simple text editor/preview widget from a plan."""

    require_qt_runtime()
    from shiboken6 import isValid

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QApplication,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QPlainTextEdit,
        QPushButton,
        QVBoxLayout,
        QWidget,
    )

    from .workspace_chrome import add_action_menu, compact_label, describe_source_status

    widget = QWidget()
    widget.setObjectName("source_editor")
    widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    widget.setProperty("source_path", str(plan.path))
    widget.setProperty("source_status", plan.source_status.status.value)
    widget.setProperty("editable_source", plan.editable)
    widget.setProperty("declarative_language_kind", plan.declarative_language_kind)
    widget.setProperty("language_assistance_available", plan.language_assistance_available)
    widget.setProperty("llm_assistance_available", plan.llm_assistance_available)
    widget.setProperty(
        "generated_from_path",
        "" if plan.generated_from_path is None else str(plan.generated_from_path),
    )
    widget.setProperty("generation_available", plan.generation_available)
    widget.setProperty(
        "simulation_builder_generation_available",
        plan.simulation_builder_generation_available,
    )
    widget.setProperty(
        "external_simulation_builder_generation_available",
        plan.external_simulation_builder_generation_available,
    )
    widget.setProperty(
        "experiment_runner_generation_available",
        plan.experiment_runner_generation_available,
    )
    widget.setProperty("notebook_generation_available", plan.notebook_generation_available)
    widget.setProperty("read_only_reason", plan.read_only_reason)
    widget.setProperty("save_allowed", plan.save_allowed)
    widget.setProperty("document_dirty", False)
    _set_source_revision(widget, plan.source_revision)
    widget._source_project_root = plan.project_root
    widget.setProperty("notebook_editable", plan.notebook_editable)
    python_execution_available = (
        plan.editable
        and plan.path.suffix.lower() == ".py"
        and plan.source_status.status
        not in {
            SourceStatus.GENERATED,
            SourceStatus.STALE_GENERATED,
            SourceStatus.OUTPUT,
            SourceStatus.EXTERNAL_ARTIFACT,
        }
    )
    widget.setProperty(
        "python_execution_available",
        python_execution_available or plan.notebook_editable,
    )
    widget.setProperty("python_execution_enabled", False)

    layout = QVBoxLayout(widget)
    layout.setContentsMargins(6, 6, 6, 6)
    layout.setSpacing(4)

    header = QHBoxLayout()
    header.setSpacing(6)
    path_label = QLineEdit(plan.path.name)
    path_label.setObjectName("source_editor_path")
    path_label.setReadOnly(True)
    path_label.setFrame(False)
    path_label.setCursorPosition(0)
    path_label.setToolTip(str(plan.path))
    path_label.setAccessibleName(f"Source file {plan.path.name}")
    path_label.setAccessibleDescription(str(plan.path))
    header.addWidget(path_label, 1)

    mode = "Editable" if plan.editable else "Read-only"
    classification = describe_source_status(plan.source_status.status.value)
    details = f"{mode}\n{classification}"
    notice_text = _source_editor_notice(plan)
    if notice_text:
        details += f"\n{notice_text}"
    protected = plan.source_status.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}
    meta = QLabel("Protected" if protected else mode)
    meta.setObjectName("source_editor_meta")
    meta.setToolTip(details)
    meta.setAccessibleDescription(details)
    header.addWidget(meta, 0)
    save_button = QPushButton("Save")
    save_button.setObjectName("source_editor_save")
    save_button.setEnabled(False)
    save_button.setToolTip(
        "No unsaved changes."
        if plan.save_allowed
        else f"Save is disabled. {plan.read_only_reason or 'This artifact is read-only.'}"
    )
    header.addWidget(save_button, 0)
    secondary = []
    run_selection_button = None
    if python_execution_available:
        run_selection_button = QPushButton("Run Selection", widget)
        run_selection_button.setObjectName("source_editor_run_selection")
        run_selection_button.setEnabled(False)
        run_selection_button.setToolTip(
            "Advanced mode only. Runs selected Python text, or the whole buffer if nothing is selected."
        )
        secondary.append(run_selection_button)
    if (
        plan.path.suffix.lower() == ".ipynb"
        and plan.generated_from_path is not None
        and not is_inside_installation(plan.path)
    ):
        detach_button = QPushButton("Detach Copy", widget)
        detach_button.setObjectName("source_editor_detach_notebook")
        widget.setProperty("generated_artifact_detachable", True)
        # Standard-safe until the window applies the active mode.
        set_generated_detach_enabled(widget, "standard", button=detach_button)
        secondary.append(detach_button)

        def detach_notebook() -> None:
            from ..services.notebook_document_service import detach_notebook_copy

            result = detach_notebook_copy(
                plan.path,
                authoritative_source=plan.generated_from_path,
            )
            widget.setProperty("last_detached_copy_ok", result.ok)
            widget.setProperty(
                "last_detached_copy_path",
                "" if result.detached_path is None else str(result.detached_path),
            )
            notice_label = widget.findChild(QLabel, "source_editor_save_status")
            if notice_label is not None:
                notice_label.setText(result.message)

        detach_button.clicked.connect(detach_notebook)
    if plan.generated_from_path is not None:
        source_button = QPushButton("Open Authoritative Source", widget)
        source_button.setObjectName("source_editor_open_authoritative")
        source_button.setToolTip(str(plan.generated_from_path))

        def open_authoritative_source() -> None:
            opener = getattr(widget.window(), "_open_workbench_artifact_path", None)
            if callable(opener):
                opener(plan.generated_from_path, explicit=True)
            else:
                save_status.setText("Open the authoritative source from the Project tree.")

        source_button.clicked.connect(open_authoritative_source)
        secondary.append(source_button)
    copy_path = QPushButton("Copy Full Path", widget)
    copy_path.setObjectName("source_editor_copy_path")
    copy_path.setToolTip(str(plan.path))
    copy_path.clicked.connect(lambda: QApplication.clipboard().setText(str(plan.path)))
    secondary.append(copy_path)
    add_action_menu(header, widget, "source_editor_more", (secondary,))
    layout.addLayout(header)

    save_status = compact_label("", "source_editor_save_status")
    layout.addWidget(save_status)

    if plan.notebook_editable:
        _add_notebook_editor(
            parent=widget,
            layout=layout,
            plan=plan,
            save_button=save_button,
            save_status=save_status,
        )
        return widget

    editor = QPlainTextEdit()
    editor.setObjectName("source_editor_text")
    editor.setPlainText(plan.text)
    editor.setReadOnly(not plan.editable)
    editor.setProperty("source_path", str(plan.path))
    editor.setProperty("source_status", plan.source_status.status.value)
    editor.setProperty("editable_source", plan.editable)
    editor.setProperty("declarative_language_kind", plan.declarative_language_kind)
    editor.setProperty("language_assistance_available", plan.language_assistance_available)
    editor.setProperty("llm_assistance_available", plan.llm_assistance_available)
    editor.setProperty(
        "generated_from_path",
        "" if plan.generated_from_path is None else str(plan.generated_from_path),
    )
    editor.setProperty("generation_available", plan.generation_available)
    editor.setProperty(
        "simulation_builder_generation_available",
        plan.simulation_builder_generation_available,
    )
    editor.setProperty(
        "external_simulation_builder_generation_available",
        plan.external_simulation_builder_generation_available,
    )
    editor.setProperty(
        "experiment_runner_generation_available",
        plan.experiment_runner_generation_available,
    )
    editor.setProperty("notebook_generation_available", plan.notebook_generation_available)
    editor.setProperty("read_only_reason", plan.read_only_reason)
    syntax_kind = apply_syntax_highlighting(editor, plan.path)
    editor.setProperty("syntax_kind", syntax_kind)
    if plan.editable:
        previous_text = source_buffer_text(editor)

        def on_text_changed() -> None:
            nonlocal previous_text
            # Deferred highlighting can emit textChanged without a source edit.
            if isValid(widget) and isValid(editor):
                text = source_buffer_text(editor)
                if text == previous_text:
                    return
                previous_text = text
                _mark_source_dirty(widget, True, save_button=save_button)

        editor.textChanged.connect(on_text_changed)
        save_button.clicked.connect(
            lambda _checked=False, target=widget, text_editor=editor, button=save_button, status=save_status: _save_text_source(
                target,
                text_editor,
                save_button=button,
                status_label=status,
            )
        )
    if run_selection_button is not None:
        run_selection_button.clicked.connect(
            lambda _checked=False, target=widget, text_editor=editor, status=save_status: _run_text_selection(
                target,
                text_editor,
                status_label=status,
            )
        )
    layout.addWidget(editor, 1)
    return widget


def force_inspector_read_only_plan(plan: SourceEditorPlan) -> SourceEditorPlan:
    """Return a read-only variant for the lower-right Inspector surface."""

    reason = plan.read_only_reason or "Inspector is read-only; open in a workspace to edit."
    if plan.editable or plan.save_allowed or plan.notebook_editable:
        reason = "Inspector is read-only; open in Experiment or Model workspace to edit."
    return replace(
        plan,
        editable=False,
        read_only_reason=reason,
        language_assistance_available=False,
        save_allowed=False,
        notebook_editable=False,
    )


def can_close_source_widget(widget: Any) -> bool:
    """Return whether a source editor can be closed without losing edits."""

    if widget is None or not bool(widget.property("document_dirty")):
        return True
    label = widget.findChild(_qt_label_class(), "source_editor_save_status")
    if label is not None:
        label.setText("Unsaved changes. Save before closing this tab.")
    widget.setProperty("close_blocked_unsaved", True)
    return False


def confirm_close_source_widget(widget: Any, *, parent: Any | None = None) -> bool:
    """Prompt for Save/Discard/Cancel when closing a dirty source editor."""

    if widget is None:
        return True
    if not bool(widget.property("document_dirty")):
        _close_notebook_session_for_widget(widget)
        return True
    require_qt_runtime()
    from PySide6.QtWidgets import QMessageBox, QPushButton

    path_text = widget.property("source_path") or "this document"
    result = QMessageBox.question(
        parent,
        "Unsaved changes",
        f"Save changes to {Path(str(path_text)).name} before closing?\n"
        "Discard closes the document without saving your edits. Cancel keeps the document open.",
        QMessageBox.StandardButton.Save
        | QMessageBox.StandardButton.Discard
        | QMessageBox.StandardButton.Cancel,
        QMessageBox.StandardButton.Cancel,
    )
    if result == QMessageBox.StandardButton.Cancel:
        widget.setProperty("close_cancelled_unsaved", True)
        return False
    save_button = widget.findChild(QPushButton, "source_editor_save")
    if result == QMessageBox.StandardButton.Save:
        if save_button is None or not save_button.isEnabled():
            label = widget.findChild(_qt_label_class(), "source_editor_save_status")
            if label is not None:
                label.setText("Save is unavailable for this document.")
            widget.setProperty("close_blocked_unsaved", True)
            return False
        save_button.click()
        if bool(widget.property("document_dirty")):
            return False
        _close_notebook_session_for_widget(widget)
        return True
    _mark_source_dirty(widget, False, save_button=save_button)
    widget.setProperty("close_discarded_unsaved", True)
    _close_notebook_session_for_widget(widget)
    return True


def set_generated_detach_enabled(widget: Any, mode: Any, *, button: Any = None) -> None:
    """Apply the mode to a generated notebook's Detach button; a no-op for other documents.

    Only availability changes. The detach operation itself is untouched, and the
    generated notebook stays read-only in every mode.
    """

    require_qt_runtime()
    from PySide6.QtWidgets import QPushButton

    buttons = (
        [button]
        if button is not None
        else widget.findChildren(QPushButton, "source_editor_detach_notebook")
    )
    if not buttons:
        return
    allowed = effective_detach_allowed(bool(widget.property("generated_artifact_detachable")), mode)
    for item in buttons:
        item.setEnabled(allowed)
        item.setToolTip(
            "Create a user-owned notebook copy before editing."
            if allowed
            else DETACH_REQUIRES_ADVANCED_MESSAGE
        )
    widget.setProperty("generated_artifact_detach_enabled", allowed)


def set_source_execution_controls_enabled(widget: Any, enabled: bool) -> None:
    """Enable or disable Advanced-only Python execution controls in a source widget."""

    require_qt_runtime()
    from PySide6.QtWidgets import QPushButton

    available = bool(widget.property("python_execution_available"))
    final_enabled = bool(enabled and available)
    widget.setProperty("python_execution_enabled", final_enabled)
    notebook_execution_active = bool(widget.property("notebook_execution_active"))
    notebook_buttons = {
        "notebook_run_cell",
        "notebook_run_selected_cells",
        "notebook_run_above",
        "notebook_run_below",
        "notebook_run_all",
        "notebook_restart_kernel",
        "notebook_interrupt_kernel",
        "notebook_clear_outputs",
        "notebook_capture_outputs",
        "notebook_split_cell",
        "notebook_cell_run",
        "notebook_cell_clear_output",
        "notebook_cell_capture_output",
    }
    kernel_required_buttons = notebook_buttons - {
        "notebook_clear_outputs",
        "notebook_capture_outputs",
        "notebook_split_cell",
        "notebook_cell_clear_output",
        "notebook_cell_capture_output",
    }
    notebook_available = bool(widget.property("notebook_kernel_available"))
    for object_name in ("source_editor_run_selection", *sorted(notebook_buttons)):
        buttons = widget.findChildren(QPushButton, object_name)
        if not buttons:
            continue
        for button in buttons:
            button_enabled = final_enabled
            if notebook_execution_active and object_name != "notebook_interrupt_kernel":
                button_enabled = False
            if object_name in kernel_required_buttons and not notebook_available:
                button_enabled = False
            button.setEnabled(button_enabled)
            if button_enabled and button.property("notebook_action_tooltip"):
                button.setToolTip(str(button.property("notebook_action_tooltip")))
            elif not button_enabled:
                if object_name in kernel_required_buttons and not notebook_available:
                    button.setToolTip(
                        str(
                            widget.property("notebook_kernel_message")
                            or "Notebook kernel support is unavailable."
                        )
                    )
                else:
                    button.setToolTip(
                        "Advanced mode required; execution is never triggered by selection/opening."
                    )


def _add_notebook_editor(
    *,
    parent: Any,
    layout: Any,
    plan: SourceEditorPlan,
    save_button: Any,
    save_status: Any,
) -> None:
    from shiboken6 import isValid

    from PySide6.QtCore import QEvent, QObject, QSignalBlocker, Qt, QThread, QTimer, Slot
    from PySide6.QtGui import QAction, QFontMetrics, QKeySequence, QShortcut
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QFrame,
        QHBoxLayout,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QMenu,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QSplitter,
        QStyle,
        QTextBrowser,
        QToolButton,
        QVBoxLayout,
        QWidget,
    )

    from ..services.notebook_kernel_service import check_notebook_kernel_dependencies
    from ..services.notebook_session_service import get_notebook_session_registry
    from ..services.workbench_config_service import (
        DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS,
        find_project_root_for_config,
        load_workbench_config,
    )
    from .notebook_cell_view import CellResizeHandle, NotebookScrollFocus, fit_saved_output, text_view_height

    splitter = QSplitter(Qt.Orientation.Horizontal)
    splitter.setObjectName("notebook_editor_splitter")
    splitter.setChildrenCollapsible(False)
    cell_list = QListWidget()
    cell_list.setObjectName("notebook_cell_list")
    cell_list.setMinimumWidth(48)
    cell_list.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
    cell_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    cell_container = QWidget()
    cell_container.setObjectName("notebook_cell_container")
    cell_layout = QVBoxLayout(cell_container)
    cell_layout.setContentsMargins(2, 3, 2, 3)
    cell_layout.setSpacing(8)
    cell_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
    cell_scroll = QScrollArea()
    cell_scroll.setObjectName("notebook_cell_scroll_area")
    cell_scroll.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    cell_scroll.setWidgetResizable(True)
    cell_scroll.setFrameShape(QFrame.Shape.NoFrame)
    cell_scroll.setWidget(cell_container)
    toolbar_frame = QFrame()
    toolbar_frame.setObjectName("notebook_action_toolbar")
    toolbar = QHBoxLayout(toolbar_frame)
    toolbar.setContentsMargins(4, 4, 4, 4)
    toolbar.setSpacing(4)
    notebook_buttons: dict[str, QPushButton] = {}
    notebook_menu_actions: dict[str, QAction] = {}
    visible_actions = (
        ("Run All", "notebook_run_all", "Run all code cells in order.", QStyle.StandardPixmap.SP_MediaPlay),
        ("Interrupt", "notebook_interrupt_kernel", "Interrupt the notebook kernel.", QStyle.StandardPixmap.SP_MediaStop),
        ("Capture All", "notebook_capture_outputs", "Capture outputs from all notebook cells to Monitor.",
         QStyle.StandardPixmap.SP_ArrowRight),
    )
    more_actions = (
        ("Run Cell", "notebook_run_cell", "Run the current code cell."),
        ("Run Selected", "notebook_run_selected_cells", "Run selected code cells in order."),
        ("Run Below", "notebook_run_below", "Run only the code cells below the current cell."),
        ("Run Above", "notebook_run_above", "Run only the code cells above the current cell."),
        ("Clear Outputs", "notebook_clear_outputs", "Clear notebook code-cell outputs."),
        ("Split Cell", "notebook_split_cell", "Split the current cell at the cursor."),
        ("Restart Kernel", "notebook_restart_kernel", "Restart the notebook kernel."),
    )

    def make_notebook_button(text: str, object_name: str, tooltip: str) -> QPushButton:
        button = QPushButton(text, toolbar_frame)
        button.setObjectName(object_name)
        button.setEnabled(False)
        button.setToolTip(f"Advanced mode only. {tooltip}")
        button.setAccessibleName(text)
        button.setProperty("notebook_action_tooltip", tooltip)
        notebook_buttons[object_name] = button
        return button

    for text, object_name, tooltip, icon in visible_actions:
        button = make_notebook_button(text, object_name, tooltip)
        button.setIcon(button.style().standardIcon(icon))
        button.setText("")
        button.setFixedWidth(30)
        toolbar.addWidget(button, 0)
    more_button = QToolButton()
    more_button.setObjectName("notebook_more_actions")
    more_button.setText("...")
    more_button.setAccessibleName("More notebook actions")
    more_button.setToolTip("More notebook actions")
    more_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    more_menu = QMenu(more_button)
    more_menu.setObjectName("notebook_more_actions_menu")
    for text, object_name, tooltip in more_actions:
        button = make_notebook_button(text, object_name, tooltip)
        button.setVisible(False)
        action = QAction(text, more_menu)
        action.setObjectName(f"action_{object_name}")
        action.setToolTip(tooltip)
        action.triggered.connect(
            lambda _checked=False, target_button=button: (
                target_button.click() if target_button.isEnabled() else None
            )
        )
        more_menu.addAction(action)
        notebook_menu_actions[object_name] = action
    more_button.setMenu(more_menu)
    toolbar.addWidget(more_button, 0)
    kernel_label = QLabel("Kernel: off")
    kernel_label.setObjectName("notebook_kernel_status")
    kernel_label.setAccessibleName("Kernel not started")
    kernel_label.setWordWrap(False)
    toolbar.addWidget(kernel_label, 1)
    layout.addWidget(toolbar_frame)
    dependency_status = check_notebook_kernel_dependencies()
    project_root_for_config = find_project_root_for_config(plan.path)
    workbench_config = load_workbench_config(project_root_for_config)
    notebook_cell_width_chars = workbench_config.notebook.cell_width_chars
    more_menu.addSeparator()
    limit_width = QAction("Limit cell width", more_menu)
    limit_width.setObjectName("notebook_limit_cell_width")
    limit_width.setCheckable(True)
    limit_width.setChecked(notebook_cell_width_chars != DEFAULT_NOTEBOOK_CELL_WIDTH_CHARS)
    limit_width.setToolTip(f"Limit cell width using the project setting of {notebook_cell_width_chars} characters.")
    more_menu.addAction(limit_width)
    parent.setProperty("workbench_config_path", str(workbench_config.config_path or ""))
    parent.setProperty("workbench_config_loaded", workbench_config.loaded)
    parent.setProperty("workbench_config_available", not workbench_config.diagnostics)
    parent.setProperty("notebook_cell_width_chars", notebook_cell_width_chars)
    parent.setProperty("notebook_kernel_available", dependency_status.available)
    parent.setProperty("notebook_kernel_message", dependency_status.message)
    parent.setProperty("notebook_kernel_status", "not started")
    parent.setProperty("notebook_kernel_name", dependency_status.preferred_kernel or "")
    parent.setProperty("notebook_kernel_python", "")
    parent.setProperty("notebook_kernel_cwd", str(plan.path.parent))
    if not dependency_status.available:
        kernel_label.setText("Kernel: unavailable")
        kernel_label.setAccessibleName("Kernel unavailable")
        kernel_label.setToolTip(dependency_status.message)
    registry = get_notebook_session_registry()
    editable_policy = "editable" if plan.notebook_editable else "protected"
    try:
        notebook_session = registry.get_or_create_session(
            plan.path,
            source_status=plan.source_status,
            editable_policy=editable_policy,
            kernel_name=dependency_status.preferred_kernel,
        )
        document = notebook_session.document
    except Exception as exc:
        save_button.setEnabled(False)
        save_status.setText("Notebook could not be parsed safely.")
        error_label = QLabel(f"Unable to open notebook for editing: {exc}")
        error_label.setObjectName("notebook_parse_error")
        error_label.setWordWrap(True)
        cell_layout.addWidget(error_label)
        splitter.addWidget(cell_list)
        splitter.addWidget(cell_scroll)
        layout.addWidget(splitter, 1)
        return
    state: dict[str, Any] = {
        "session": notebook_session,
        "document": document,
        "current_index": -1,
        "editing_cell_index": -1,
        "command_mode": True,
        "loading": False,
        "kernel_session": notebook_session.kernel_session,
        "cell_editors": {},
        "cell_blocks": {},
        "refresh_outputs": {},
        "markdown_previews": {},
        "cell_labels": {},
        "execution_thread": None,
        "execution_worker": None,
        "execution_bridge": None,
        "editor_event_filter": None,
        "shortcuts": [],
        "closing": False,
    }
    parent.setProperty("notebook_session_key", notebook_session.key)
    parent.setProperty("notebook_normalized_path", str(notebook_session.normalized_path))
    parent.setProperty("notebook_generated_or_protected", notebook_session.is_generated_or_protected)
    parent.setProperty("notebook_execution_active", notebook_session.execution_in_progress)
    parent.setProperty("notebook_cell_count", len(document.cells))
    _mark_source_dirty(parent, notebook_session.dirty, save_button=save_button)

    def rebuild_cell_list() -> None:
        cell_list.clear()
        for cell in state["document"].cells:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, cell.cell_type)
            cell_list.addItem(item)
        _refresh_notebook_cell_labels(cell_list, state["document"])

    rebuild_cell_list()
    splitter.addWidget(cell_list)
    splitter.addWidget(cell_scroll)
    splitter.setCollapsible(0, False)
    splitter.setCollapsible(1, False)
    splitter.setSizes([120, 760])
    layout.addWidget(splitter, 1)

    index_width = 120
    index_toggle = QToolButton(toolbar_frame)
    index_toggle.setObjectName("notebook_toggle_cell_index")
    index_toggle.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    index_toggle.setCheckable(True)
    index_toggle.setChecked(True)
    toolbar.insertWidget(0, index_toggle)

    def update_index_control(visible: bool) -> None:
        nonlocal index_width
        scrollbar = cell_scroll.verticalScrollBar()
        horizontal = cell_scroll.horizontalScrollBar()
        position = scrollbar.value()
        left = horizontal.value()
        anchor = next(
            (block for block in state["cell_blocks"].values() if block.geometry().bottom() >= position),
            None,
        )
        offset = position - anchor.y() if anchor is not None else 0
        if not visible and not cell_list.isHidden():
            index_width = cell_list.width()
            if cell_list.hasFocus():
                cell_scroll.setFocus(Qt.FocusReason.OtherFocusReason)
        cell_list.setVisible(visible)
        if visible:
            splitter.setSizes([index_width, max(0, splitter.width() - splitter.handleWidth() - index_width)])
        cell_layout.activate()
        if anchor is not None:
            position = anchor.y() + min(offset, anchor.height() - 1)
        scrollbar.setValue(position)
        horizontal.setValue(left)
        label = "Hide cell index" if visible else "Show cell index"
        index_toggle.setArrowType(Qt.ArrowType.LeftArrow if visible else Qt.ArrowType.RightArrow)
        index_toggle.setAccessibleName(label)
        index_toggle.setToolTip(label)

    update_index_control(True)
    index_toggle.toggled.connect(update_index_control)

    def selected_indexes() -> list[int]:
        indexes = sorted({index.row() for index in cell_list.selectedIndexes()})
        if indexes:
            return indexes
        current = int(state["current_index"])
        return [] if current < 0 else [current]

    def commit_cell(index: int) -> None:
        if state["loading"]:
            return
        editor = state["cell_editors"].get(index)
        if editor is None:
            return
        source = editor.toPlainText()
        if editor.property("notebook_committed_source") != source:
            state["document"] = state["session"].update_cell_source(index=index, source=source)
            editor.setProperty("notebook_committed_source", source)

    def commit_all_cells() -> None:
        for index in sorted(state["cell_editors"]):
            commit_cell(index)

    def refresh_cell_title(index: int) -> None:
        cell = state["document"].cells[index]
        label = state["cell_labels"].get(index)
        if label is not None:
            suffix = f" [{cell.execution_count}]" if cell.execution_count is not None else ""
            mode = ""
            if index == state["editing_cell_index"]:
                mode = " · Editing"
            elif index == state["current_index"]:
                mode = " · Command" if state["command_mode"] else " · Selected"
            label.setText(f"{cell.index + 1} · {cell.cell_type.title()}{suffix}{mode}")

    def refresh_cell(index: int) -> None:
        if index < 0 or index >= len(state["document"].cells):
            return
        cell = state["document"].cells[index]
        refresh_cell_title(index)
        preview = state["markdown_previews"].get(index)
        if preview is not None:
            _set_markdown_preview(preview, cell.source)
        refresh_outputs = state["refresh_outputs"].get(index)
        if refresh_outputs is not None:
            refresh_outputs(cell)

    def notebook_cell_max_width() -> int:
        if not limit_width.isChecked():
            return 16777215  # Qt widget size limit.
        char_width = max(7, QFontMetrics(parent.font()).horizontalAdvance("x"))
        return (char_width * int(notebook_cell_width_chars)) + 32

    def apply_cell_width() -> None:
        for block in state["cell_blocks"].values():
            block.setMaximumWidth(notebook_cell_max_width())

    limit_width.toggled.connect(apply_cell_width)

    def set_cell_editor_mode(index: int, *, editing: bool) -> None:
        editor = state["cell_editors"].get(index)
        if editor is None:
            return
        cell = state["document"].cells[index]
        preview = state["markdown_previews"].get(index)
        editor.setReadOnly(not editing)
        editor.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus if editing else Qt.FocusPolicy.NoFocus
        )
        if not editing:
            editor.clearFocus()
        if cell.cell_type == "markdown":
            editor.setVisible(editing)
            block = state["cell_blocks"][index]
            block.findChild(CellResizeHandle, "notebook_cell_source_resize_handle").setVisible(editing)
            if preview is not None:
                preview.setVisible(not editing)
        else:
            editor.setVisible(True)

    def enter_command_mode(*, focus: bool = True) -> None:
        scroll_focus.reset()
        if not state["loading"]:
            commit_all_cells()
        state["command_mode"] = True
        state["editing_cell_index"] = -1
        parent.setProperty("notebook_command_mode", True)
        parent.setProperty("notebook_editing_cell_index", -1)
        for index in sorted(state["cell_editors"]):
            set_cell_editor_mode(index, editing=False)
            refresh_cell_title(index)
        if focus:
            parent.setFocus(Qt.FocusReason.OtherFocusReason)
            cell_scroll.setFocus(Qt.FocusReason.OtherFocusReason)

    def enter_edit_mode(index: int | None = None, *, reveal: bool = True) -> None:
        target = int(state["current_index"] if index is None else index)
        if target < 0 or target >= len(state["document"].cells):
            return
        select_cell(target, reveal=reveal)
        state["command_mode"] = False
        state["editing_cell_index"] = target
        parent.setProperty("notebook_command_mode", False)
        parent.setProperty("notebook_editing_cell_index", target)
        for cell_index in sorted(state["cell_editors"]):
            set_cell_editor_mode(cell_index, editing=cell_index == target)
            refresh_cell_title(cell_index)
        editor = state["cell_editors"].get(target)
        if editor is not None:
            editor.setFocus(Qt.FocusReason.OtherFocusReason)
            scroll_focus.activate(editor)

    class NotebookCellEditorEventFilter(QObject):
        def eventFilter(self, watched: Any, event: Any) -> bool:  # noqa: N802 - Qt API
            if event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
                enter_command_mode()
                event.accept()
                return True
            if (
                event.type() == QEvent.Type.KeyPress
                and bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
                and event.key() == Qt.Key.Key_E
            ):
                enter_command_mode()
                event.accept()
                return True
            if (
                event.type() == QEvent.Type.KeyPress
                and event.key() in (Qt.Key.Key_Enter, Qt.Key.Key_Return)
                and bool(state.get("command_mode"))
            ):
                enter_edit_mode()
                event.accept()
                return True
            if (
                event.type() == QEvent.Type.KeyPress
                and bool(state.get("command_mode"))
                and bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
                and event.key() in (Qt.Key.Key_Home, Qt.Key.Key_End)
            ):
                goto_boundary_cell(last=event.key() == Qt.Key.Key_End)
                event.accept()
                return True
            if (
                event.type() == QEvent.Type.KeyPress
                and watched is cell_scroll
                and state["command_mode"]
                and cell_list.isHidden()
                and event.modifiers() == Qt.KeyboardModifier.NoModifier
                and event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down)
            ):
                step = 1 if event.key() == Qt.Key.Key_Down else -1
                select_cell(int(state["current_index"]) + step)
                event.accept()
                return True
            return super().eventFilter(watched, event)

    editor_event_filter = NotebookCellEditorEventFilter(parent)
    state["editor_event_filter"] = editor_event_filter
    cell_scroll.installEventFilter(editor_event_filter)
    cell_scroll.viewport().installEventFilter(editor_event_filter)

    def reveal_cell(index: int) -> None:
        block = state["cell_blocks"].get(index)
        editor = state["cell_editors"].get(index)
        if state["closing"] or index != state["current_index"] or block is None or editor is None:
            return
        if not all(isValid(target) for target in (parent, cell_scroll, block, editor)):
            return
        cell_scroll.ensureWidgetVisible(state["cell_labels"][index], 12, 12)
        _reset_notebook_cell_horizontal_scroll(cell_scroll, state["cell_editors"].get(index))
        parent.setProperty("notebook_last_revealed_cell_index", index)
        parent.setProperty("notebook_last_reveal_horizontal_scroll_reset", True)

    def select_cell(index: int, *, from_list: bool = False, reveal: bool = True) -> None:
        if index < 0 or index >= len(state["document"].cells):
            return
        if from_list or index != state["current_index"]:
            if state["command_mode"]:
                scroll_focus.reset()
            else:
                enter_command_mode(focus=False)
        state["current_index"] = index
        state["session"].select_cell(index)
        for cell_index, block in state["cell_blocks"].items():
            block.setProperty("selected_cell", cell_index == index)
            refresh_cell_title(cell_index)
            block.style().unpolish(block)
            block.style().polish(block)
            block.update()
        if not from_list and cell_list.currentRow() != index:
            with QSignalBlocker(cell_list):
                cell_list.setCurrentRow(index)
        if reveal:
            QTimer.singleShot(0, parent, lambda target=index: reveal_cell(target))

    def goto_boundary_cell(*, last: bool) -> None:
        if not bool(state.get("command_mode")) or not state["document"].cells:
            return
        select_cell(len(state["document"].cells) - 1 if last else 0)

    scroll_focus = NotebookScrollFocus(
        cell_scroll, cell_list, lambda index: select_cell(index, reveal=False),
    )

    def make_cell_block(index: int) -> Any:
        cell = state["document"].cells[index]
        block = QFrame()
        block.setObjectName("notebook_cell_block")
        block.setProperty("cell_index", index)
        block.setMaximumWidth(notebook_cell_max_width())
        block.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        block.setFrameShape(QFrame.Shape.StyledPanel)
        block_layout = QVBoxLayout(block)
        block_layout.setContentsMargins(4, 4, 4, 4)
        block_layout.setSpacing(4)
        header = QHBoxLayout()
        run_button = QPushButton("Run")
        run_button.setObjectName("notebook_cell_run")
        run_button.setEnabled(False)
        run_button.setToolTip("Advanced mode only. Run this code cell explicitly.")
        clear_button = QPushButton("Clear Output")
        clear_button.setObjectName("notebook_cell_clear_output")
        clear_button.setEnabled(False)
        clear_button.setToolTip("Advanced mode only. Clear this cell output.")
        capture_button = QPushButton("Capture")
        capture_button.setObjectName("notebook_cell_capture_output")
        capture_button.setEnabled(False)
        capture_button.setToolTip("Advanced mode only. Capture this cell output to Monitor.")
        for button, icon, description in (
            (run_button, QStyle.StandardPixmap.SP_MediaPlay, "Run this code cell explicitly."),
            (clear_button, QStyle.StandardPixmap.SP_DialogResetButton, "Clear this cell output."),
            (capture_button, QStyle.StandardPixmap.SP_ArrowRight, "Capture this cell output to Monitor."),
        ):
            button.setProperty("cell_index", index)
            button.setAccessibleName(f"{button.text()} · Cell {index + 1}")
            button.setProperty("notebook_action_tooltip", description)
            button.setIcon(button.style().standardIcon(icon))
            button.setText("")
            header.addWidget(button, 0)
        title = QLabel("")
        title.setObjectName("notebook_cell_header")
        title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        title.setWordWrap(True)
        header.addWidget(title, 1)
        output_toggle = QToolButton()
        output_toggle.setObjectName("notebook_cell_toggle_output")
        output_toggle.setCheckable(True)
        output_toggle.setChecked(True)
        output_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        header.addWidget(output_toggle)
        block_layout.addLayout(header)
        editor = QPlainTextEdit()
        editor.setObjectName("notebook_cell_source_editor")
        editor.setProperty("cell_index", index)
        editor.setProperty("source_path", str(plan.path))
        editor.setPlainText(cell.source)
        editor.setProperty("notebook_committed_source", editor.toPlainText())
        editor.setReadOnly(False)
        editor.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        editor.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        apply_syntax_highlighting(editor, "notebook_cell.py" if cell.cell_type == "code" else "notebook_cell.md")
        editor.installEventFilter(editor_event_filter)
        editor.viewport().installEventFilter(editor_event_filter)
        scroll_focus.watch(editor)
        block_layout.addWidget(editor)
        source_resize_handle = CellResizeHandle(
            editor, index=index, area="source", limits=(44, 640),
            property_name="notebook_cell_source_user_height",
            automatic=lambda: text_view_height(editor, 44, 256),
        )
        source_resize_handle.setObjectName("notebook_cell_source_resize_handle")
        source_resize_handle.setVisible(cell.cell_type == "code")
        editor.document().documentLayout().documentSizeChanged.connect(source_resize_handle.fit)
        source_resize_handle.fit()
        block_layout.addWidget(source_resize_handle)
        preview = None
        if cell.cell_type == "markdown":
            preview = QTextBrowser()
            preview.setObjectName("notebook_markdown_preview")
            preview.setProperty("cell_index", index)
            preview.setOpenExternalLinks(False)
            _set_markdown_preview(preview, cell.source)
            fit_saved_output(preview)
            preview.installEventFilter(editor_event_filter)
            preview.viewport().installEventFilter(editor_event_filter)
            scroll_focus.watch(preview)
            block_layout.addWidget(preview)
            editor.setVisible(False)
        output_area = QWidget()
        output_area.setObjectName("notebook_cell_output_area")
        output_area.setProperty("cell_index", index)
        output_area.setLayout(QVBoxLayout())
        output_area.layout().setContentsMargins(0, 0, 0, 0)
        output_area.layout().setSpacing(3)
        output_view = QScrollArea()
        output_view.setObjectName("notebook_cell_output_view")
        output_view.setProperty("notebook_output_cell_index", index)
        output_view.setFrameShape(QFrame.Shape.NoFrame)
        output_view.setWidgetResizable(True)
        output_view.setWidget(output_area)
        scroll_focus.watch(output_view)
        output_area.installEventFilter(scroll_focus)
        block_layout.addWidget(output_view)
        output_resize_handle = CellResizeHandle(
            output_view, index=index, area="output", limits=(28, 640),
            property_name="notebook_cell_output_user_height",
            automatic=lambda: min(320, max(28, output_area.sizeHint().height() + 4)),
        )
        output_resize_handle.setObjectName("notebook_cell_output_resize_handle")
        output_area.installEventFilter(output_resize_handle)
        block_layout.addWidget(output_resize_handle)
        resize_handle = CellResizeHandle(
            block, index=index, area="height", limits=(100, 1200), property_name="notebook_cell_user_height",
        )
        resize_handle.setObjectName("notebook_cell_resize_handle")
        resize_handle.fit()
        block_layout.addStretch(1)
        block_layout.addWidget(resize_handle)
        rendered_outputs = None

        def update_output_visibility():
            expanded = output_toggle.isChecked()
            action = "Hide output" if expanded else "Show output"
            output_toggle.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
            output_toggle.setAccessibleName(f"{action} · Cell {index + 1}")
            output_toggle.setToolTip(action)
            output_toggle.setVisible(bool(rendered_outputs))
            visible = cell.cell_type == "code" and expanded
            output_view.setVisible(visible)
            output_resize_handle.setVisible(visible)

        def refresh_outputs(current_cell):
            nonlocal rendered_outputs
            if current_cell.outputs != rendered_outputs:
                scroll_focus.reset(output_view)
                rendered_outputs = current_cell.outputs
                _render_notebook_outputs(output_area, current_cell)
                for item_index in range(output_area.layout().count()):
                    item = output_area.layout().itemAt(item_index).widget()
                    fit_saved_output(item)
                    if isinstance(item, (QPlainTextEdit, QTextBrowser)):
                        scroll_focus.watch(item)
                output_resize_handle.fit()
                QTimer.singleShot(0, output_resize_handle, output_resize_handle.fit)
            if not rendered_outputs:
                output_toggle.setChecked(True)
            update_output_visibility()

        output_toggle.toggled.connect(update_output_visibility)
        state["cell_blocks"][index] = block
        state["cell_editors"][index] = editor
        state["refresh_outputs"][index] = refresh_outputs
        state["cell_labels"][index] = title
        if preview is not None:
            state["markdown_previews"][index] = preview
        editor.textChanged.connect(
            lambda target_index=index, source=editor: on_cell_text_changed(target_index, source)
        )
        run_button.clicked.connect(lambda _checked=False, target_index=index: run_cell_indexes([target_index], action_label="Run Cell"))
        clear_button.clicked.connect(lambda _checked=False, target_index=index: clear_outputs(indexes=[target_index]))
        capture_button.clicked.connect(lambda _checked=False, target_index=index: capture_outputs([target_index]))

        def over_output(event: Any) -> bool:
            child = block.childAt(event.position().toPoint())
            return child is not None and (child is output_view or output_view.isAncestorOf(child))

        def block_mouse_press(event: Any, target_index: int = index) -> None:
            if not over_output(event):
                scroll_focus.reset()
                select_cell(target_index, reveal=False)
            event.accept()

        def block_mouse_double_click(event: Any, target_index: int = index) -> None:
            if not over_output(event):
                enter_edit_mode(target_index, reveal=False)
            event.accept()

        original_editor_mouse_press = editor.mousePressEvent
        original_editor_viewport_mouse_press = editor.viewport().mousePressEvent
        original_editor_mouse_double_click = editor.mouseDoubleClickEvent
        original_editor_viewport_mouse_double_click = editor.viewport().mouseDoubleClickEvent

        def editor_mouse_press(event: Any, target_index: int = index, original_handler: Any = None) -> None:
            if event.button() == Qt.MouseButton.LeftButton:
                if target_index != state["editing_cell_index"]:
                    enter_edit_mode(target_index, reveal=False)
                else:
                    scroll_focus.activate(editor)
            if original_handler is None:
                original_editor_mouse_press(event)
            else:
                original_handler(event)

        def editor_mouse_double_click(event: Any, target_index: int = index, original_handler: Any = None) -> None:
            cell = state["document"].cells[target_index]
            if (
                cell.cell_type == "markdown"
                and not bool(state.get("command_mode"))
                and int(state.get("editing_cell_index", -1)) == target_index
            ):
                enter_command_mode()
                event.accept()
                return
            if bool(state.get("command_mode")) or int(state.get("editing_cell_index", -1)) != target_index:
                enter_edit_mode(target_index, reveal=False)
                event.accept()
                return
            if original_handler is None:
                original_editor_mouse_double_click(event)
            else:
                original_handler(event)

        editor.mousePressEvent = editor_mouse_press

        def editor_viewport_mouse_press(event: Any, target_index: int = index) -> None:
            editor_mouse_press(event, target_index, original_editor_viewport_mouse_press)

        editor.viewport().mousePressEvent = editor_viewport_mouse_press
        editor.mouseDoubleClickEvent = editor_mouse_double_click

        def editor_viewport_mouse_double_click(event: Any, target_index: int = index) -> None:
            editor_mouse_double_click(event, target_index, original_editor_viewport_mouse_double_click)

        editor.viewport().mouseDoubleClickEvent = editor_viewport_mouse_double_click
        block.mousePressEvent = block_mouse_press
        block.mouseDoubleClickEvent = block_mouse_double_click
        if preview is not None:
            preview.mousePressEvent = block_mouse_press
            preview.mouseDoubleClickEvent = block_mouse_double_click
            preview.viewport().mousePressEvent = block_mouse_press
            preview.viewport().mouseDoubleClickEvent = block_mouse_double_click
        return block

    def rebuild_cells() -> None:
        scroll_focus.reset()
        _clear_layout(cell_layout)
        state["cell_editors"].clear()
        state["cell_blocks"].clear()
        state["refresh_outputs"].clear()
        state["markdown_previews"].clear()
        state["cell_labels"].clear()
        for index in range(len(state["document"].cells)):
            block = make_cell_block(index)
            cell_layout.addWidget(block)
            refresh_cell(index)
        cell_layout.addStretch(1)
        if state["document"].cells:
            select_cell(max(0, min(int(state["current_index"]), len(state["document"].cells) - 1)))
        enter_command_mode()

    def on_cell_text_changed(index: int, editor: Any) -> None:
        # Ignore teardown and retired cell editors, not edits from the live view.
        if state["loading"] or state["closing"]:
            return
        if not isValid(parent) or not isValid(editor) or state["cell_editors"].get(index) is not editor:
            return
        # Formatting also emits textChanged; only content edits dirty the session.
        if editor.toPlainText() == editor.property("notebook_committed_source"):
            return
        commit_cell(index)
        refresh_cell(index)
        _mark_source_dirty(parent, True, save_button=save_button)

    def update_kernel_info(info: Any) -> None:
        parent.setProperty("notebook_kernel_status", info.status.value)
        parent.setProperty("notebook_kernel_name", info.kernel_name)
        parent.setProperty("notebook_kernel_python", info.python_executable)
        parent.setProperty("notebook_kernel_cwd", str(info.working_directory))
        kernel_label.setText(f"Kernel: {info.status.value}")
        kernel_label.setAccessibleName(f"Kernel {info.status.value}, {info.kernel_name}")
        kernel_label.setToolTip(
            "\n".join(
                (
                    f"Python: {info.python_executable}",
                    f"Kernel: {info.kernel_name}",
                    f"CWD: {info.working_directory}",
                    f"Connection: {info.connection_file}",
                )
            )
        )

    if state["session"].kernel_session is not None:
        update_kernel_info(state["session"].info())

    def set_notebook_execution_active(active: bool, message: str = "") -> None:
        parent.setProperty("notebook_execution_active", bool(active))
        run_buttons = {
            "notebook_run_cell",
            "notebook_run_selected_cells",
            "notebook_run_above",
            "notebook_run_below",
            "notebook_run_all",
            "notebook_cell_run",
        }
        conflicting_buttons = run_buttons | {
            "notebook_restart_kernel",
            "notebook_clear_outputs",
            "notebook_capture_outputs",
            "notebook_split_cell",
            "notebook_cell_clear_output",
            "notebook_cell_capture_output",
        }
        advanced_enabled = bool(parent.property("python_execution_enabled"))
        kernel_available = bool(parent.property("notebook_kernel_available"))
        for object_name, button in notebook_buttons.items():
            if active:
                if object_name == "notebook_interrupt_kernel":
                    button.setEnabled(advanced_enabled and kernel_available)
                    button.setToolTip("Interrupt the currently running notebook cell.")
                elif object_name in conflicting_buttons:
                    button.setEnabled(False)
                    if object_name == "notebook_restart_kernel":
                        button.setToolTip(
                            "Restart is disabled while notebook execution is active; interrupt first."
                        )
                continue
            button.setToolTip(f"Advanced mode only. {button.property('notebook_action_tooltip')}")
        for object_name in sorted(conflicting_buttons | {"notebook_interrupt_kernel"}):
            if object_name.startswith("notebook_cell_"):
                buttons = parent.findChildren(QPushButton, object_name)
            else:
                buttons = []
            for button in buttons:
                if active:
                    button.setEnabled(False)
                    button.setToolTip("Wait for the active notebook execution to finish.")
        if not active:
            set_source_execution_controls_enabled(parent, advanced_enabled)
        for object_name, action in notebook_menu_actions.items():
            button = notebook_buttons.get(object_name)
            action.setEnabled(False if button is None else button.isEnabled())
        if message:
            parent.setProperty("notebook_execution_status_message", message)

    def kernel_disabled_message() -> str | None:
        if bool(parent.property("python_execution_enabled")):
            return None
        return "Execution disabled: switch to Advanced mode and use explicit Run controls."

    def ensure_kernel_session(*, start: bool = True) -> Any | None:
        disabled = kernel_disabled_message()
        if disabled is not None:
            _record_python_execution(
                parent,
                ok=False,
                message=disabled,
                execution_text=disabled,
                diagnostics_text="",
                status_label=save_status,
            )
            return None
        if not dependency_status.available:
            message = dependency_status.message
            _record_python_execution(
                parent,
                ok=False,
                message=message,
                execution_text=message,
                diagnostics_text=message,
                status_label=save_status,
            )
            return None
        from ..services.notebook_kernel_service import NotebookKernelUnavailableError

        notebook_session = state["session"]
        kernel_session = notebook_session.kernel_session
        was_started = bool(kernel_session is not None and kernel_session.is_started)
        kernel_session = notebook_session.ensure_kernel_session(
            kernel_name=dependency_status.preferred_kernel
        )
        state["kernel_session"] = kernel_session
        if not start:
            return kernel_session
        try:
            info = notebook_session.start()
        except NotebookKernelUnavailableError as exc:
            message = str(exc)
            _record_python_execution(
                parent,
                ok=False,
                message=message,
                execution_text=message,
                diagnostics_text=message,
                status_label=save_status,
            )
            return None
        update_kernel_info(info)
        if not was_started:
            _report_to_main_window_tab(parent, "Messages", f"Notebook kernel started: {info.kernel_name}")
        return kernel_session

    def on_cell_changed(index: int) -> None:
        select_cell(index, from_list=True)

    def save_notebook() -> None:
        commit_all_cells()

        try:
            state["session"].save()
            state["document"] = state["session"].document
        except OSError as exc:
            save_status.setVisible(True)
            save_status.setText(f"Save failed: {exc}")
            return
        _mark_source_dirty(parent, False, save_button=save_button)
        _notify_workspace_agent_save(parent, plan.path)
        save_status.setVisible(True)
        save_status.setText(f"Saved {plan.path.name}.")

    def run_cell_indexes(indexes: list[int], *, action_label: str) -> None:
        notebook_session = state["session"]
        if bool(parent.property("notebook_execution_active")) or notebook_session.execution_in_progress:
            message = (
                f"{action_label} skipped: another notebook execution is already running "
                "for this notebook."
            )
            save_status.setText(message)
            _report_to_main_window_tab(parent, "Messages", message)
            parent.setProperty("last_notebook_concurrent_execution_blocked", True)
            return
        commit_all_cells()
        valid_indexes = [
            index for index in indexes if 0 <= index < len(state["document"].cells)
        ]
        code_indexes = [
            index
            for index in valid_indexes
            if state["document"].cells[index].cell_type == "code"
        ]
        if not code_indexes:
            _record_python_execution(
                parent,
                ok=True,
                message=f"{action_label} skipped: no code cells selected.",
                execution_text=f"{action_label} skipped: no code cells selected.",
                diagnostics_text="",
                status_label=save_status,
                update_status_label=False,
            )
            return
        session = ensure_kernel_session(start=False)
        if session is None:
            return
        from .notebook_execution_worker import (
            NotebookExecutionCell,
            NotebookExecutionWorker,
        )

        cells = tuple(
            NotebookExecutionCell(
                index=index,
                code=state["document"].cells[index].source,
                label=f"Notebook cell {index + 1}",
            )
            for index in code_indexes
        )
        if not notebook_session.begin_execution(action_label):
            message = (
                f"{action_label} skipped: another notebook execution is already running "
                "for this notebook session."
            )
            save_status.setText(message)
            _report_to_main_window_tab(parent, "Messages", message)
            parent.setProperty("last_notebook_concurrent_execution_blocked", True)
            return
        thread = QThread(parent)
        worker = NotebookExecutionWorker(
            session=notebook_session,
            cells=cells,
            action_label=action_label,
        )
        worker.moveToThread(thread)
        state["execution_thread"] = thread
        state["execution_worker"] = worker
        set_notebook_execution_active(
            True,
            f"{action_label} queued for {len(cells)} code cell(s).",
        )

        def on_range_started(label: str, cell_count: int) -> None:
            set_notebook_execution_active(
                True,
                f"{label} running for {cell_count} code cell(s).",
            )
            _report_to_main_window_tab(
                parent,
                "Execution",
                f"{label} started for {cell_count} code cell(s).",
            )

        def on_cell_started(index: int, label: str) -> None:
            parent.setProperty("notebook_execution_status_message", f"{label} running.")
            _report_to_main_window_tab(parent, "Execution", f"{label} started.")

        def on_output_event(index: int, event: Any) -> None:
            event_type = str(getattr(event, "event_type", ""))
            text = str(getattr(event, "text", "") or "")
            if event_type in {"stdout", "stderr"} and text:
                _report_to_main_window_tab(
                    parent,
                    "Execution",
                    f"Notebook cell {index + 1} {event_type}:\n{text.rstrip()}",
                )

        def on_cell_completed(index: int, result: Any) -> None:
            parent.setProperty("notebook_last_completed_cell_index", index)
            parent.setProperty("notebook_last_completed_output_count", len(result.outputs))
            parent.setProperty("notebook_last_completed_stdout", result.stdout)
            state["document"] = state["session"].update_cell_execution(
                index=index,
                outputs=result.outputs,
                execution_count=result.execution_count,
            )
            refresh_cell(index)

        def on_range_completed(
            ok: bool,
            execution_text: str,
            diagnostics_text: str,
            message: str,
        ) -> None:
            if not bool(state.get("closing")):
                _refresh_notebook_cell_labels(cell_list, state["document"])
                for cell in cells:
                    refresh_cell(cell.index)
                _mark_source_dirty(parent, True, save_button=save_button)
                _record_python_execution(
                    parent,
                    ok=ok,
                    message=message,
                    execution_text=execution_text,
                    diagnostics_text=diagnostics_text,
                    status_label=save_status,
                    update_status_label=False,
                )
            state["session"].finish_execution(message)
            set_notebook_execution_active(False)

        def cleanup_thread() -> None:
            if state.get("execution_thread") is thread:
                state["execution_thread"] = None
            if state.get("execution_worker") is worker:
                state["execution_worker"] = None
            if state.get("execution_bridge") is bridge:
                state["execution_bridge"] = None
            if not bool(state.get("closing")):
                state["session"].finish_execution()
                set_notebook_execution_active(False)

        class NotebookExecutionUiBridge(QObject):
            @Slot(str, int)
            def range_started(self, label: str, cell_count: int) -> None:
                on_range_started(label, cell_count)

            @Slot(object)
            def kernel_info(self, info: Any) -> None:
                update_kernel_info(info)

            @Slot(int, str)
            def cell_started(self, index: int, label: str) -> None:
                on_cell_started(index, label)

            @Slot(int, object)
            def output_event(self, index: int, event: Any) -> None:
                on_output_event(index, event)

            @Slot(int, object)
            def cell_completed(self, index: int, result: Any) -> None:
                on_cell_completed(index, result)

            @Slot(bool, str, str, str)
            def range_completed(
                self,
                ok: bool,
                execution_text: str,
                diagnostics_text: str,
                message: str,
            ) -> None:
                on_range_completed(ok, execution_text, diagnostics_text, message)

            @Slot()
            def thread_finished(self) -> None:
                cleanup_thread()

        bridge = NotebookExecutionUiBridge(parent)
        state["execution_bridge"] = bridge
        queued = Qt.ConnectionType.QueuedConnection
        thread.started.connect(worker.run)
        worker.rangeStarted.connect(bridge.range_started, queued)
        worker.kernelInfo.connect(bridge.kernel_info, queued)
        worker.cellStarted.connect(bridge.cell_started, queued)
        worker.outputEvent.connect(bridge.output_event, queued)
        worker.cellCompleted.connect(bridge.cell_completed, queued)
        worker.rangeCompleted.connect(bridge.range_completed, queued)
        worker.rangeCompleted.connect(thread.quit)
        worker.rangeCompleted.connect(worker.deleteLater)
        thread.finished.connect(bridge.thread_finished, queued)
        thread.finished.connect(thread.deleteLater)
        thread.start()

    def run_current_cell() -> None:
        run_cell_indexes([int(state["current_index"])], action_label="Run Cell")

    def run_current_cell_and_advance() -> None:
        current = int(state["current_index"])
        run_cell_indexes([current], action_label="Run Cell")
        next_index = current + 1
        if next_index < len(state["document"].cells):
            select_cell(next_index)
            enter_command_mode()

    def run_selected_cells() -> None:
        run_cell_indexes(selected_indexes(), action_label="Run Selected")

    def run_above() -> None:
        current = int(state["current_index"])
        run_cell_indexes(list(range(max(0, current))), action_label="Run Above")

    def run_below() -> None:
        current = int(state["current_index"])
        run_cell_indexes(
            list(range(current + 1, len(state["document"].cells))),
            action_label="Run Below",
        )

    def run_all() -> None:
        run_cell_indexes(list(range(len(state["document"].cells))), action_label="Run All")

    def split_current_cell() -> None:
        commit_all_cells()
        current = int(state["current_index"])
        editor = state["cell_editors"].get(current)
        if editor is None:
            return

        try:
            state["document"] = state["session"].split_cell(
                index=current,
                offset=editor.textCursor().position(),
            )
        except (IndexError, ValueError) as exc:
            message = f"Split Cell failed: {exc}"
            _record_python_execution(
                parent,
                ok=False,
                message=message,
                execution_text=message,
                diagnostics_text=message,
                status_label=save_status,
            )
            return
        parent.setProperty("notebook_cell_count", len(state["document"].cells))
        rebuild_cell_list()
        _mark_source_dirty(parent, True, save_button=save_button)
        state["current_index"] = min(current + 1, len(state["document"].cells) - 1)
        rebuild_cells()
        cell_list.setCurrentRow(int(state["current_index"]))
        _report_to_main_window_tab(parent, "Messages", f"Notebook cell {current + 1} split.")

    def restart_kernel() -> None:
        if bool(parent.property("notebook_execution_active")) or state["session"].execution_in_progress:
            message = "Restart Kernel disabled while notebook execution is active; interrupt first."
            save_status.setText(message)
            _report_to_main_window_tab(parent, "Messages", message)
            return
        session = ensure_kernel_session()
        if session is None:
            return
        info = state["session"].restart()
        update_kernel_info(info)
        message = f"Notebook kernel restarted: {info.kernel_name}"
        save_status.setText(message)
        _report_to_main_window_tab(parent, "Messages", message)

    def interrupt_kernel() -> None:
        notebook_session = state["session"]
        if notebook_session.kernel_session is None:
            message = "Notebook kernel interrupt skipped: no kernel has been started."
            save_status.setText(message)
            _report_to_main_window_tab(parent, "Messages", message)
            return
        worker = state.get("execution_worker")
        if worker is not None:
            worker.request_abort()
        info = notebook_session.interrupt()
        update_kernel_info(info)
        message = f"Notebook kernel interrupted: {info.kernel_name}"
        save_status.setText(message)
        _report_to_main_window_tab(parent, "Messages", message)

    def clear_outputs(indexes: list[int] | None = None) -> None:
        commit_all_cells()

        try:
            state["document"] = state["session"].clear_outputs(indexes=indexes)
        except (IndexError, ValueError) as exc:
            message = f"Clear Outputs failed: {exc}"
            _record_python_execution(
                parent,
                ok=False,
                message=message,
                execution_text=message,
                diagnostics_text=message,
                status_label=save_status,
            )
            return
        _refresh_notebook_cell_labels(cell_list, state["document"])
        for index in range(len(state["document"].cells)):
            refresh_cell(index)
        _mark_source_dirty(parent, True, save_button=save_button)
        message = "Notebook outputs cleared."
        save_status.setText(message)
        _report_to_main_window_tab(parent, "Messages", message)

    def capture_outputs(indexes: list[int] | None = None) -> None:
        commit_all_cells()
        from ..services.monitor_capture_service import capture_notebook_outputs

        captures = capture_notebook_outputs(
            state["session"].document,
            indexes=selected_indexes() if indexes is None else indexes,
        )
        _capture_notebook_outputs_to_monitor(parent, captures, status_label=save_status)

    cell_list.currentRowChanged.connect(on_cell_changed)
    save_button.clicked.connect(lambda _checked=False: save_notebook())
    notebook_buttons["notebook_run_cell"].clicked.connect(lambda _checked=False: run_current_cell())
    notebook_buttons["notebook_run_selected_cells"].clicked.connect(lambda _checked=False: run_selected_cells())
    notebook_buttons["notebook_run_above"].clicked.connect(lambda _checked=False: run_above())
    notebook_buttons["notebook_run_below"].clicked.connect(lambda _checked=False: run_below())
    notebook_buttons["notebook_run_all"].clicked.connect(lambda _checked=False: run_all())
    notebook_buttons["notebook_restart_kernel"].clicked.connect(lambda _checked=False: restart_kernel())
    notebook_buttons["notebook_interrupt_kernel"].clicked.connect(lambda _checked=False: interrupt_kernel())
    notebook_buttons["notebook_clear_outputs"].clicked.connect(lambda _checked=False: clear_outputs())
    notebook_buttons["notebook_capture_outputs"].clicked.connect(
        lambda _checked=False: capture_outputs(list(range(len(state["document"].cells))))
    )
    notebook_buttons["notebook_split_cell"].clicked.connect(lambda _checked=False: split_current_cell())
    def add_shortcut(sequence: str, receiver: Any, callback: Any) -> Any:
        shortcut = QShortcut(QKeySequence(sequence), receiver)
        shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shortcut.activated.connect(callback)
        state["shortcuts"].append(shortcut)
        return shortcut

    add_shortcut("Ctrl+Return", parent, run_current_cell)
    add_shortcut("Ctrl+Enter", parent, run_current_cell)
    add_shortcut("Shift+Return", parent, run_current_cell_and_advance)
    add_shortcut("Shift+Enter", parent, run_current_cell_and_advance)
    add_shortcut("Ctrl+E", parent, enter_command_mode)
    add_shortcut("Esc", parent, enter_command_mode)

    def add_scroll_shortcut(sequence: str, callback: Any) -> None:
        shortcut = QShortcut(QKeySequence(sequence), cell_scroll)
        shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        shortcut.activated.connect(callback)
        state["shortcuts"].append(shortcut)

    add_scroll_shortcut("Return", lambda: enter_edit_mode())
    add_scroll_shortcut("Ctrl+Home", lambda: goto_boundary_cell(last=False))
    add_scroll_shortcut("Ctrl+End", lambda: goto_boundary_cell(last=True))
    parent.setProperty("notebook_shortcut_count", len(state["shortcuts"]))
    parent.setProperty("notebook_shortcuts_enabled", True)
    parent.destroyed.connect(lambda *_args: _detach_notebook_view(state))
    if document.cells:
        saved_index = int(state["session"].selected_cell_index)
        if 0 <= saved_index < len(document.cells):
            state["current_index"] = saved_index
        rebuild_cells()
        cell_list.setCurrentRow(max(0, int(state["current_index"])))
    else:
        cell_layout.addWidget(QLabel("Notebook has no cells."))
        save_button.setEnabled(False)
    save_status.setText("")
    save_status.setVisible(False)


def _refresh_notebook_cell_labels(cell_list: Any, document: Any) -> None:
    for index, cell in enumerate(document.cells):
        item = cell_list.item(index)
        if item is None:
            continue
        suffix = ""
        if cell.cell_type == "code" and cell.execution_count is not None:
            suffix = f" [{cell.execution_count}]"
        item.setText(f"{cell.index + 1}: {cell.cell_type}{suffix}")
        item.setToolTip(f"{cell.cell_type} cell {cell.index + 1}{suffix}")


def _detach_notebook_view(state: dict[str, Any]) -> None:
    """Release widget-owned refs without ending the session-owned kernel."""

    state["closing"] = True
    state["kernel_session"] = None
    state["execution_thread"] = None
    state["execution_worker"] = None
    state["execution_bridge"] = None


def _render_markdown_preview(source: str) -> str:
    import html

    lines: list[str] = []
    for raw_line in source.splitlines():
        escaped = html.escape(raw_line)
        stripped = escaped.strip()
        if stripped.startswith("### "):
            lines.append(f"<h3>{stripped[4:]}</h3>")
        elif stripped.startswith("## "):
            lines.append(f"<h2>{stripped[3:]}</h2>")
        elif stripped.startswith("# "):
            lines.append(f"<h1>{stripped[2:]}</h1>")
        elif stripped:
            lines.append(f"<p>{stripped}</p>")
        else:
            lines.append("<br>")
    return "\n".join(lines) or "<p></p>"


def _render_latex_math_source(source: str, renderer: Any) -> str:
    if not any(token in source for token in ("$", r"\(", r"\[")):
        return source

    chunks: list[str] = []
    pending: list[str] = []
    in_fence = False
    fence_marker = ""
    for line in source.splitlines(keepends=True):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            if pending:
                chunks.append(_replace_latex_math("".join(pending), renderer))
                pending.clear()
            marker = stripped[:3]
            if in_fence and marker == fence_marker:
                in_fence = False
                fence_marker = ""
            elif not in_fence:
                in_fence = True
                fence_marker = marker
            chunks.append(line)
            continue
        if in_fence:
            chunks.append(line)
        else:
            pending.append(line)
    if pending:
        chunks.append(_replace_latex_math("".join(pending), renderer))
    return "".join(chunks)


def _replace_latex_math(source: str, renderer: Any) -> str:
    result: list[str] = []
    index = 0
    while index < len(source):
        match = _next_latex_math(source, index)
        if match is None:
            result.append(source[index:])
            break
        start, body_start, body_end, end, display = match
        result.append(source[index:start])
        expression = source[body_start:body_end].strip()
        result.append(renderer(expression, display=display, original=source[start:end]))
        index = end
    return "".join(result)


def _next_latex_math(source: str, index: int) -> tuple[int, int, int, int, bool] | None:
    while index < len(source):
        if source.startswith("$$", index) and not _is_escaped(source, index):
            close = _find_latex_close(source, index + 2, "$$", inline=False)
            if close >= 0:
                return (index, index + 2, close, close + 2, True)
            index += 2
            continue
        if source.startswith(r"\[", index):
            close = _find_latex_close(source, index + 2, r"\]", inline=False)
            if close >= 0:
                return (index, index + 2, close, close + 2, True)
            index += 2
            continue
        if source.startswith(r"\(", index):
            close = _find_latex_close(source, index + 2, r"\)", inline=True)
            if close >= 0:
                return (index, index + 2, close, close + 2, False)
            index += 2
            continue
        if (
            source[index] == "$"
            and not _is_escaped(source, index)
            and not source.startswith("$$", index)
            and index + 1 < len(source)
            and not source[index + 1].isspace()
        ):
            close = _find_latex_close(source, index + 1, "$", inline=True)
            if close >= 0 and not source[close - 1].isspace():
                return (index, index + 1, close, close + 1, False)
        index += 1
    return None


def _find_latex_close(source: str, index: int, close: str, *, inline: bool) -> int:
    while index < len(source):
        found = source.find(close, index)
        if found < 0:
            return -1
        if inline and "\n" in source[index:found]:
            return -1
        if _is_escaped(source, found):
            index = found + len(close)
            continue
        if close == "$" and source.startswith("$$", found):
            index = found + 2
            continue
        return found
    return -1


def _is_escaped(source: str, index: int) -> bool:
    slash_count = 0
    cursor = index - 1
    while cursor >= 0 and source[cursor] == "\\":
        slash_count += 1
        cursor -= 1
    return slash_count % 2 == 1


def _latex_math_image_html(expression: str, *, display: bool, original: str) -> str:
    import base64
    import html
    import io

    if not expression:
        return html.escape(original)
    try:
        from matplotlib.mathtext import math_to_image

        buffer = io.BytesIO()
        math_to_image(f"${expression}$", buffer, format="png", dpi=144)
    except Exception:
        return html.escape(original)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    alt = html.escape(expression, quote=True)
    style = "vertical-align: middle;"
    image = f'<img alt="{alt}" src="data:image/png;base64,{encoded}" style="{style}">'
    if display:
        return f'\n\n<p align="center">{image}</p>\n\n'
    return image


def _render_markdown_latex_html(source: str) -> str | None:
    placeholders: list[tuple[str, str]] = []

    def placeholder_renderer(expression: str, *, display: bool, original: str) -> str:
        token = f"PYXCYBSIMLATEXMATH{len(placeholders):04d}"
        placeholders.append(
            (token, _latex_math_image_html(expression, display=display, original=original))
        )
        return f"\n\n{token}\n\n" if display else token

    markdown_source = _render_latex_math_source(source, placeholder_renderer)
    if not placeholders:
        return None

    from PySide6.QtGui import QTextDocument

    document = QTextDocument()
    if hasattr(document, "setMarkdown"):
        document.setMarkdown(markdown_source)
        html_source = document.toHtml()
    else:
        html_source = _render_markdown_preview(markdown_source)
    for token, replacement in placeholders:
        html_source = html_source.replace(token, replacement)
    return html_source


def _set_markdown_preview(preview: Any, source: str) -> None:
    html_source = _render_markdown_latex_html(source)
    if html_source is not None:
        preview.setHtml(html_source)
        return
    if hasattr(preview, "setMarkdown"):
        preview.setMarkdown(source)
        return
    preview.setHtml(_render_markdown_preview(source))


def _render_notebook_outputs(output_area: Any, cell: Any) -> None:
    from PySide6.QtWidgets import QLabel

    layout = output_area.layout()
    _clear_layout(layout)
    if cell.cell_type != "code":
        output_area.setVisible(False)
        return
    output_area.setVisible(True)
    if not cell.outputs:
        empty = QLabel("No outputs")
        empty.setObjectName("notebook_cell_output_empty")
        layout.addWidget(empty)
        return
    for index, output in enumerate(cell.outputs):
        if output.get("output_type") == "error":
            layout.addWidget(QLabel("Error"))
        elif output.get("output_type") == "stream" and output.get("name") == "stderr":
            layout.addWidget(QLabel("Standard error"))
        widget = _notebook_output_widget(output)
        widget.setProperty("output_index", index)
        layout.addWidget(widget)


def _notebook_output_widget(output: dict[str, Any]) -> Any:
    from PySide6.QtWidgets import QPlainTextEdit, QTextBrowser

    output_type = str(output.get("output_type") or "")
    if output_type == "stream":
        text = QPlainTextEdit()
        text.setObjectName("notebook_cell_stream_output")
        text.setAccessibleName("Standard error" if output.get("name") == "stderr" else "Standard output")
        text.setReadOnly(True)
        text.setPlainText(str(output.get("text") or ""))
        return text
    if output_type == "error":
        text = QPlainTextEdit()
        text.setObjectName("notebook_cell_error_output")
        text.setAccessibleName("Error traceback")
        text.setReadOnly(True)
        traceback = output.get("traceback")
        if isinstance(traceback, list):
            text.setPlainText("\n".join(str(line) for line in traceback))
        else:
            text.setPlainText(f"{output.get('ename', '')}: {output.get('evalue', '')}".strip(": "))
        return text
    data = output.get("data") if isinstance(output.get("data"), dict) else {}
    image = _png_output_label(data)
    if image is not None:
        return image
    if "image/svg+xml" in data:
        browser = QTextBrowser()
        browser.setObjectName("notebook_cell_svg_output")
        svg = data["image/svg+xml"]
        markup = "".join(str(part) for part in svg) if isinstance(svg, list) else str(svg)
        browser.setHtml(markup)
        if browser.document().isEmpty():
            browser.setPlainText(f"SVG output · stored vector source\n{markup}")
        return browser
    if "text/html" in data:
        browser = QTextBrowser()
        browser.setObjectName("notebook_cell_html_output")
        html = data["text/html"]
        browser.setHtml("".join(str(part) for part in html) if isinstance(html, list) else str(html))
        return browser
    text = QPlainTextEdit()
    text.setObjectName("notebook_cell_text_output")
    text.setReadOnly(True)
    text.setPlainText(_plain_output_text(output, data))
    return text


def _plain_output_text(output: dict[str, Any], data: dict[str, Any]) -> str:
    if "text/plain" in data:
        value = data["text/plain"]
        return "".join(str(part) for part in value) if isinstance(value, list) else str(value)
    if data:
        return "\n".join(f"{key}: {value}" for key, value in data.items())
    return str(output)


def _png_output_label(data: dict[str, Any]) -> Any | None:
    if "image/png" not in data:
        return None
    import base64

    from PySide6.QtCore import QByteArray, Qt
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QLabel

    try:
        image_bytes = base64.b64decode(str(data["image/png"]))
    except Exception:
        return None
    pixmap = QPixmap()
    if not pixmap.loadFromData(QByteArray(image_bytes), "PNG"):
        return None
    label = QLabel()
    label.setObjectName("notebook_cell_image_output")
    label.setAlignment(Qt.AlignmentFlag.AlignLeft)
    label.setPixmap(pixmap)
    return label


def _clear_layout(layout: Any) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()


def _capture_notebook_outputs_to_monitor(
    widget: Any,
    captures: tuple[Any, ...],
    *,
    status_label: Any,
) -> None:
    if not captures:
        message = "No notebook outputs selected for Monitor capture."
        status_label.setText(message)
        _report_to_main_window_tab(widget, "Messages", message)
        widget.setProperty("last_monitor_capture_count", 0)
        return
    from PySide6.QtWidgets import QMainWindow, QWidget

    from .monitor_workspace import populate_monitor_with_notebook_outputs

    parent = widget.parent()
    while parent is not None and not isinstance(parent, QMainWindow):
        parent = parent.parent()
    monitor = None if parent is None else parent.findChild(QWidget, "monitor_workspace")
    if monitor is None:
        message = f"Captured {len(captures)} notebook output(s); Monitor workspace is not open."
        widget.setProperty("last_monitor_capture_count", len(captures))
        status_label.setText(message)
        _report_to_main_window_tab(widget, "Messages", message)
        return
    populate_monitor_with_notebook_outputs(monitor, captures)
    widget.setProperty("last_monitor_capture_count", len(captures))
    message = f"Captured {len(captures)} notebook output(s) to Monitor."
    status_label.setText(message)
    _report_to_main_window_tab(widget, "Messages", message)


def _run_text_selection(widget: Any, editor: Any, *, status_label: Any) -> None:
    cursor = editor.textCursor()
    selected = cursor.selectedText().replace("\u2029", "\n")
    code = selected if selected.strip() else editor.toPlainText()
    path_text = widget.property("source_path") or ""
    _run_python_code(
        widget,
        code,
        label="Python selection",
        cwd=None if not path_text else Path(str(path_text)).parent,
        status_label=status_label,
    )


def _run_python_code(
    widget: Any,
    code: str,
    *,
    label: str,
    cwd: Path | None,
    status_label: Any,
) -> None:
    from ..services.python_execution_service import (
        PythonExecutionRequest,
        format_python_execution_result,
        run_python_snippet,
    )

    if not bool(widget.property("python_execution_enabled")):
        message = "Execution disabled: switch to Advanced mode and use explicit Run controls."
        _record_python_execution(
            widget,
            ok=False,
            message=message,
            execution_text=message,
            diagnostics_text="",
            status_label=status_label,
        )
        return
    result = run_python_snippet(
        PythonExecutionRequest(code=code, cwd=cwd, label=label)
    )
    formatted = format_python_execution_result(result)
    diagnostics = formatted if (not result.ok or result.stderr) else ""
    _record_python_execution(
        widget,
        ok=result.ok,
        message=result.message,
        execution_text=formatted,
        diagnostics_text=diagnostics,
        status_label=status_label,
    )


def _record_python_execution(
    widget: Any,
    *,
    ok: bool,
    message: str,
    execution_text: str,
    diagnostics_text: str,
    status_label: Any,
    update_status_label: bool = True,
) -> None:
    widget.setProperty("last_python_execution_ok", ok)
    widget.setProperty("last_python_execution_message", message)
    widget.setProperty("last_python_execution_output", execution_text)
    widget.setProperty("last_python_execution_diagnostics", diagnostics_text)
    if update_status_label:
        if hasattr(status_label, "setVisible"):
            status_label.setVisible(True)
        status_label.setText(message)
    _report_to_main_window_tab(widget, "Execution", execution_text)
    if diagnostics_text:
        _report_to_main_window_tab(widget, "Diagnostics", diagnostics_text)


def _report_to_main_window_tab(widget: Any, tab_name: str, text: str) -> None:
    from PySide6.QtWidgets import QMainWindow, QTabWidget

    from ..main_window import _set_lower_tab_text

    parent = widget.parent()
    while parent is not None and not isinstance(parent, QMainWindow):
        parent = parent.parent()
    if parent is None:
        return
    tabs = parent.findChild(QTabWidget, "lower_right_tabs")
    if tabs is not None:
        _set_lower_tab_text(tabs, tab_name, text)


def _reset_notebook_cell_horizontal_scroll(cell_scroll: Any, editor: Any | None = None) -> None:
    for target in (cell_scroll, editor):
        if target is None or not hasattr(target, "horizontalScrollBar"):
            continue
        scroll_bar = target.horizontalScrollBar()
        if scroll_bar is not None:
            scroll_bar.setValue(scroll_bar.minimum())


def _close_notebook_session_for_widget(widget: Any) -> None:
    session_key = widget.property("notebook_session_key")
    if not session_key:
        return
    from ..services.notebook_session_service import get_notebook_session_registry

    registry = get_notebook_session_registry()
    try:
        closed = registry.close_session_by_key(str(session_key))
    except Exception as exc:
        widget.setProperty("notebook_session_close_error", str(exc))
        _report_to_main_window_tab(
            widget,
            "Diagnostics",
            f"Notebook session shutdown failed for {widget.property('source_path')}: {exc}",
        )
        return
    widget.setProperty("notebook_session_closed", closed is not None)
    if closed is not None:
        _report_to_main_window_tab(
            widget,
            "Messages",
            f"Notebook session closed: {closed.path.name}",
        )


def _save_text_source(
    widget: Any,
    editor: Any,
    *,
    save_button: Any,
    status_label: Any,
) -> None:
    path_text = widget.property("source_path")
    expected = widget._source_saved_revision
    if not path_text or expected is None or not bool(widget.property("save_allowed")):
        status_label.setText("Save is disabled for this artifact.")
        return
    path = Path(str(path_text))
    project_root = widget._source_project_root
    draft = source_buffer_text(editor)
    status_label.setText("Saving…")
    try:
        try:
            revision, backup = save_source_text(path, expected, draft, project_root=project_root)
        except SourceConflict as conflict:
            status_label.setText("File changed on disk. Your draft is still open.")
            if not _confirm_source_save(widget, draft, conflict.current):
                widget.window().activateWindow()
                editor.setFocus()
                return
            if source_buffer_text(editor) != draft:
                status_label.setText("The draft changed during review. Review it again before saving.")
                return
            revision, backup = save_source_text(path, conflict.current, draft, project_root=project_root)
    except FileNotFoundError:
        status_label.setText(_missing_source_message(path))
        return
    except SourceConflict:
        status_label.setText("File changed on disk again. Your draft is still open.")
        return
    except (OSError, SourceFormatError) as exc:
        status_label.setText(f"Save failed: {exc}")
        return
    _set_source_revision(widget, revision)
    _mark_source_dirty(widget, False, save_button=save_button)
    status = f"Saved {path.name}."
    if backup is not None:
        status += f"\nPrevious revision retained at {backup}."
    status_label.setText(status)
    _notify_workspace_agent_save(widget, path_text)


def _confirm_source_save(parent, draft: str, current: SourceRevision) -> bool:
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPlainTextEdit, QVBoxLayout

    disk = editor_text(current.data)
    diff = "\n".join(unified_diff(disk.split("\n"), draft.split("\n"), "Disk", "Draft", lineterm=""))
    dialog = QDialog(parent)
    dialog.setObjectName("source_save_conflict")
    dialog.setWindowTitle("File changed on disk")
    dialog.resize(640, 380)
    layout = QVBoxLayout(dialog)
    message = QLabel(
        "Compare the disk revision with your draft before deciding whether to save. "
        "Cancel keeps the current file and your draft."
    )
    message.setWordWrap(True)
    layout.addWidget(message)
    preview = QPlainTextEdit(diff or "The text matches. The disk revision or file identity changed.")
    preview.setObjectName("source_save_conflict_diff")
    preview.setAccessibleName("Differences between disk revision and draft")
    preview.setReadOnly(True)
    layout.addWidget(preview)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    save = buttons.addButton("Save over reviewed revision", QDialogButtonBox.ButtonRole.AcceptRole)
    save.setObjectName("source_save_conflict_confirm")
    save.setAutoDefault(False)
    cancel = buttons.button(QDialogButtonBox.StandardButton.Cancel)
    cancel.setDefault(True)
    cancel.setFocus()
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    try:
        return dialog.exec() == QDialog.DialogCode.Accepted
    finally:
        dialog.deleteLater()


def _missing_source_message(path: Path) -> str:
    message = "File is missing. Copy your edits before closing this editor."
    retained = recovery_files(path)
    if retained:
        message += "\nInspect these recovery files before restoring anything:\n"
        message += "\n".join(str(candidate) for candidate in retained)
    return message


def source_buffer_text(editor) -> str:
    """Keep non-breaking spaces and Unicode line separators in editable text."""
    return editor.document().toRawText().replace("\u2029", "\n")


def _set_source_revision(widget, revision: SourceRevision | None) -> None:
    widget._source_saved_revision = revision
    widget.setProperty("source_revision", revision.digest if revision is not None else "")


def _workspace_agent_page(widget):
    panel = getattr(widget.window(), "_llm_assist_panel", None)
    return getattr(getattr(panel, "execution", None), "workspace_agent_page", None)


def _notify_workspace_agent_save(widget, path):
    page = _workspace_agent_page(widget)
    if page is not None:
        page.note_editor_save(path)


def reload_clean_text_source(
    widget: Any, editor: Any, saved_text: str, *, expected_identity: tuple[int, int],
    reason="supervised Apply",
) -> None:
    """Replace a compatible clean buffer with the verified saved source."""
    from PySide6.QtWidgets import QLabel, QPushButton

    if widget.property("document_dirty"):
        raise RuntimeError("dirty_editor_buffer")
    revision = read_source_revision(Path(str(widget.property("source_path"))))
    if revision.identity != expected_identity or revision.data != saved_text.encode("utf-8"):
        raise SourceConflict(revision)
    try:
        text = editor_text(revision.data)
    except SourceFormatError as exc:
        raise OSError(str(exc)) from exc
    editor.setPlainText(text)
    _set_source_revision(widget, revision)
    _mark_source_dirty(widget, False, save_button=widget.findChild(QPushButton, "source_editor_save"))
    status = widget.findChild(QLabel, "source_editor_save_status")
    if status is not None:
        status.setText(f"Reloaded from disk after {reason}.")


def _mark_source_dirty(widget: Any, dirty: bool, *, save_button: Any | None = None) -> None:
    session_key = widget.property("notebook_session_key")
    if session_key:
        from ..services.notebook_session_service import get_notebook_session_registry

        session = get_notebook_session_registry().get_session_by_key(str(session_key))
        if session is not None:
            session.set_dirty(dirty)
    widget.setProperty("document_dirty", dirty)
    if save_button is not None:
        save_button.setEnabled(dirty and bool(widget.property("save_allowed")))
        if widget.property("save_allowed"):
            save_button.setToolTip("Save your changes." if dirty else "No unsaved changes.")
    _update_tab_dirty_marker(widget, dirty)


def _update_tab_dirty_marker(widget: Any, dirty: bool) -> None:
    from PySide6.QtWidgets import QMdiSubWindow, QTabWidget

    parent = widget.parent()
    while parent is not None:
        if isinstance(parent, QTabWidget):
            index = parent.indexOf(widget)
            if index >= 0:
                text = parent.tabText(index)
                clean = text[1:] if text.startswith("*") else text
                parent.setTabText(index, f"*{clean}" if dirty else clean)
            return
        if isinstance(parent, QMdiSubWindow):
            text = parent.windowTitle() or str(widget.property("document_title") or "")
            clean = text[1:] if text.startswith("*") else text
            parent.setWindowTitle(f"*{clean}" if dirty else clean)
            return
        parent = parent.parent()


def _qt_label_class() -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import QLabel

    return QLabel


def suffix_is_modelspec(path: Path) -> bool:
    """Return whether the path is an authoritative model specification."""

    return path.suffix.lower() == ".modelspec"


def _default_open_target(
    path: Path,
    *,
    artifact_kind: ArtifactKind,
    editor_plan: SourceEditorPlan,
) -> SourceOpenTarget:
    status = editor_plan.source_status.status
    suffix = path.suffix.lower()
    if status is SourceStatus.EXTERNAL_ARTIFACT:
        return SourceOpenTarget.INSPECT_ONLY
    if status is SourceStatus.OUTPUT:
        return SourceOpenTarget.INSPECT_ONLY
    if suffix == ".ipynb" and editor_plan.notebook_editable:
        return SourceOpenTarget.EMBEDDED_PREVIEW
    if suffix == ".ipynb":
        return SourceOpenTarget.EXTERNAL_RECOMMENDED
    if artifact_kind in {
        ArtifactKind.EXTERNAL_FMU,
        ArtifactKind.EXTERNAL_MODELICA,
    }:
        return SourceOpenTarget.INSPECT_ONLY
    return SourceOpenTarget.EMBEDDED_PREVIEW


def _external_edit_recommended(
    *,
    artifact_kind: ArtifactKind,
    editor_plan: SourceEditorPlan,
) -> bool:
    if artifact_kind is ArtifactKind.DETACHED_NOTEBOOK:
        return True
    if artifact_kind is ArtifactKind.NOTEBOOK:
        return True
    return editor_plan.source_status.status is SourceStatus.DETACHED and (
        artifact_kind is ArtifactKind.DETACHED_PYTHON
    )


def _read_only_recommended_for_opening(
    *,
    artifact_kind: ArtifactKind,
    editor_plan: SourceEditorPlan,
) -> bool:
    if artifact_kind in {ArtifactKind.NOTEBOOK, ArtifactKind.DETACHED_NOTEBOOK}:
        return False
    return not editor_plan.editable


def _source_open_message(
    *,
    artifact_kind: ArtifactKind,
    editor_plan: SourceEditorPlan,
    default_target: SourceOpenTarget,
    authoritative_source_path: Path | None,
) -> str:
    status = editor_plan.source_status.status
    if editor_plan.notebook_editable:
        return "Notebook opened; execution requires explicit Advanced-mode action."
    if editor_plan.editable:
        return "Editable source preview."
    if status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}:
        if authoritative_source_path is None:
            return "Generated artifact; open read-only or locate its authoritative source."
        return f"Generated artifact; authoritative source: {authoritative_source_path}."
    if status is SourceStatus.OUTPUT:
        return "Output artifact; inspect only."
    if status is SourceStatus.EXTERNAL_ARTIFACT:
        return "External runtime artifact; inspect/open externally only."
    if artifact_kind in {ArtifactKind.NOTEBOOK, ArtifactKind.DETACHED_NOTEBOOK}:
        return "Notebook artifact; external notebook-aware editing is recommended."
    if default_target is SourceOpenTarget.EXTERNAL_RECOMMENDED:
        return "External opening is recommended for this artifact."
    return editor_plan.read_only_reason or "Read-only source preview."


def _read_text_preview(
    path: Path, *, max_bytes: int, guarded: bool,
) -> tuple[str, bool, str | None, SourceRevision | None]:
    if not is_text_like_artifact(path):
        return "", False, None, None
    if path.suffix.lower() == ".ipynb":
        text, truncated, error = _read_notebook_preview(path, max_bytes=max_bytes)
        return text, truncated, error, None
    error = None
    if guarded:
        try:
            revision = read_source_revision(path, max_bytes)
            return editor_text(revision.data), False, None, revision
        except SourceFormatError as exc:
            return revision.data.decode("utf-8-sig", errors="replace"), False, str(exc), None
        except OSError as exc:
            error = f"Safe saving is unavailable for this path: {exc}"
    try:
        with path.open("rb") as stream:
            raw = stream.read(max_bytes + 1)
    except FileNotFoundError:
        message = _missing_source_message(path)
        return message, False, message, None
    except OSError as exc:
        return f"Unable to read source preview: {exc}", False, str(exc), None
    truncated = len(raw) > max_bytes
    if truncated:
        raw = raw[:max_bytes]
    text = raw.decode("utf-8", errors="replace")
    if truncated:
        text += "\n[preview truncated]\n"
    return text, truncated, error, None


def _read_only_reason(
    path: Path,
    status: SourceStatusInfo,
    *,
    text_like: bool,
    read_error: str | None,
) -> str:
    if read_error is not None:
        return "source preview could not be read"
    if not text_like:
        return "artifact is not text-like"
    if path.suffix.lower() == ".ipynb":
        if status.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}:
            return "generated notebook artifact"
        return "notebook artifact; use a notebook-aware external editor"
    if status.status in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}:
        return "generated artifact"
    if status.status is SourceStatus.OUTPUT:
        return "output artifact"
    if status.status is SourceStatus.EXTERNAL_ARTIFACT:
        return "external runtime artifact"
    if not path.exists():
        return "artifact does not exist"
    return "not an editable source"


def _source_editor_notice(plan: SourceEditorPlan) -> str:
    if plan.editable:
        if plan.notebook_editable:
            return ""
        return "Editable source. Use Save to write changes to disk."
    parts = [f"Editing disabled: {plan.read_only_reason or 'read-only preview'}."]
    if plan.generated_from_path is not None:
        parts.append(f"Authoritative source: {plan.generated_from_path}.")
    if plan.path.suffix.lower() == ".ipynb" and plan.generated_from_path is not None:
        parts.append("Create a detached copy before notebook editing.")
    return " ".join(parts)


def _read_notebook_preview(path: Path, *, max_bytes: int) -> tuple[str, bool, str | None]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return f"Unable to read notebook preview: {exc}", False, str(exc)
    truncated = len(raw) > max_bytes
    if truncated:
        return _large_notebook_preview(path, byte_count=len(raw)), True, None
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return (
            "Notebook preview (read-only)\n"
            f"Path: {path}\n"
            f"Unable to parse notebook metadata safely: {exc}\n"
            "Use a notebook-aware external editor for inspection.",
            False,
            None,
        )
    if not isinstance(data, dict):
        return (
            "Notebook preview (read-only)\n"
            f"Path: {path}\n"
            "Unexpected notebook structure; use a notebook-aware external editor.",
            False,
            None,
        )
    cells = data.get("cells")
    cells = cells if isinstance(cells, list) else []
    metadata = data.get("metadata")
    metadata = metadata if isinstance(metadata, dict) else {}
    kernelspec = metadata.get("kernelspec")
    kernelspec = kernelspec if isinstance(kernelspec, dict) else {}
    language_info = metadata.get("language_info")
    language_info = language_info if isinstance(language_info, dict) else {}
    cell_counts: dict[str, int] = {}
    for cell in cells:
        cell_type = cell.get("cell_type") if isinstance(cell, dict) else None
        key = str(cell_type or "unknown")
        cell_counts[key] = cell_counts.get(key, 0) + 1
    lines = [
        "Notebook preview (read-only)",
        f"Path: {path}",
        f"Format: nbformat {data.get('nbformat', 'unknown')}",
        f"Kernel: {kernelspec.get('display_name') or kernelspec.get('name') or 'unknown'}",
        f"Language: {language_info.get('name') or 'unknown'}",
        f"Cells: {len(cells)} ({_format_cell_counts(cell_counts)})",
        "Editing is disabled here; use a notebook-aware external editor.",
    ]
    for index, cell in enumerate(cells[:3], start=1):
        lines.append(f"Cell {index}: {_summarize_notebook_cell(cell)}")
    if len(cells) > 3:
        lines.append(f"... {len(cells) - 3} more cells not shown.")
    return "\n".join(lines), False, None


def _large_notebook_preview(path: Path, *, byte_count: int) -> str:
    return (
        "Notebook preview (read-only)\n"
        f"Path: {path}\n"
        f"Size: {byte_count} bytes; preview metadata skipped because the file is large.\n"
        "Use a notebook-aware external editor for inspection."
    )


def _format_cell_counts(counts: dict[str, int]) -> str:
    if not counts:
        return "no cells"
    return ", ".join(f"{key} {value}" for key, value in sorted(counts.items()))


def _summarize_notebook_cell(cell: object) -> str:
    if not isinstance(cell, dict):
        return "unknown cell"
    cell_type = str(cell.get("cell_type") or "unknown")
    source = cell.get("source")
    if isinstance(source, list):
        source_text = "".join(str(part) for part in source)
    elif isinstance(source, str):
        source_text = source
    else:
        source_text = ""
    first_line = next((line.strip() for line in source_text.splitlines() if line.strip()), "")
    if len(first_line) > 100:
        first_line = first_line[:97] + "..."
    return f"{cell_type}; {first_line or 'empty'}"

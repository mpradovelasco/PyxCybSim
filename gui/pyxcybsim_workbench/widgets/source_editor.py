"""Simple source preview/editor adapters for Workbench artifacts."""

from __future__ import annotations

import json
from dataclasses import dataclass
from dataclasses import replace
from enum import StrEnum
from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.artifact_registry import ArtifactKind, classify_artifact
from ..services.declarative_language_service import detect_declarative_source_kind
from ..services.simulation_builder_schema import builder_spec_from_json_text, is_external_builder_kind
from ..services.source_status import SourceStatus, SourceStatusInfo, classify_source_status
from .syntax_highlighters import apply_syntax_highlighting


MAX_SOURCE_PREVIEW_BYTES = 1_000_000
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
    status = classify_source_status(
        artifact_path,
        project_root=None if project_root is None else Path(project_root),
    )
    artifact_kind = classify_artifact(
        artifact_path,
        project_root=None if project_root is None else Path(project_root),
    )
    text, truncated, read_error = _read_text_preview(artifact_path, max_bytes=max_bytes)
    text_like = is_text_like_artifact(artifact_path)
    notebook_preview = artifact_path.suffix.lower() == ".ipynb"
    notebook_editable = (
        notebook_preview
        and read_error is None
        and artifact_kind in {ArtifactKind.NOTEBOOK, ArtifactKind.DETACHED_NOTEBOOK}
        and status.status not in {
            SourceStatus.GENERATED,
            SourceStatus.STALE_GENERATED,
            SourceStatus.OUTPUT,
            SourceStatus.EXTERNAL_ARTIFACT,
        }
    )
    text_editable = (
        text_like
        and not notebook_preview
        and read_error is None
        and (
            status.is_editable_source
            or (
                allow_unknown_python_edit
                and artifact_kind is ArtifactKind.PYTHON
                and status.status is SourceStatus.UNKNOWN
            )
        )
    )
    editable = text_editable or notebook_editable
    declarative_kind = detect_declarative_source_kind(artifact_path)
    generation_available = suffix_is_modelspec(artifact_path) and status.is_editable_source
    experiment_runner_generation_available = (
        artifact_path.suffix.lower() == ".experimentspec" and status.is_editable_source
    )
    simulation_builder_generation_available = (
        artifact_path.name.lower().endswith(".simulationbuilder.json")
        and status.is_editable_source
    )
    external_simulation_builder_generation_available = False
    if simulation_builder_generation_available and not truncated and read_error is None:
        spec, diagnostics = builder_spec_from_json_text(text, source_name=str(artifact_path))
        if spec is not None and not diagnostics:
            external_simulation_builder_generation_available = is_external_builder_kind(spec.kind)
    notebook_generation_available = (
        artifact_path.suffix.lower() == ".py"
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
    reason = (
        ""
        if editable
        else _read_only_reason(
            artifact_path,
            status,
            text_like=text_like,
            read_error=read_error,
        )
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
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QPlainTextEdit,
        QPushButton,
        QVBoxLayout,
        QWidget,
    )

    widget = QWidget()
    widget.setObjectName("source_editor")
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
    path_label = QLineEdit(str(plan.path))
    path_label.setObjectName("source_editor_path")
    path_label.setReadOnly(True)
    path_label.setFrame(False)
    path_label.setCursorPosition(0)
    path_label.setToolTip(str(plan.path))
    header.addWidget(path_label, 1)

    mode = "Editable source" if plan.editable else "Read-only preview"
    suffix = plan.path.suffix.lower() or "file"
    meta = QLabel(
        f"Type: {suffix} | Status: {plan.source_status.status.value} | Mode: {mode}"
    )
    meta.setObjectName("source_editor_meta")
    meta.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    meta.setWordWrap(False)
    header.addWidget(meta, 0)
    save_button = QPushButton("Save")
    save_button.setObjectName("source_editor_save")
    save_button.setEnabled(False)
    save_button.setToolTip(
        "Save modified editable source."
        if plan.save_allowed
        else "Save is disabled for read-only/protected artifacts."
    )
    header.addWidget(save_button, 0)
    run_selection_button = None
    if python_execution_available:
        run_selection_button = QPushButton("Run Selection")
        run_selection_button.setObjectName("source_editor_run_selection")
        run_selection_button.setEnabled(False)
        run_selection_button.setToolTip(
            "Advanced mode only. Runs selected Python text, or the whole buffer if nothing is selected."
        )
        header.addWidget(run_selection_button, 0)
    if plan.path.suffix.lower() == ".ipynb" and plan.generated_from_path is not None:
        detach_button = QPushButton("Detach")
        detach_button.setObjectName("source_editor_detach_notebook")
        detach_button.setToolTip("Create a user-owned notebook copy before editing.")
        header.addWidget(detach_button, 0)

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
    layout.addLayout(header)

    notice_text = _source_editor_notice(plan)
    if notice_text:
        notice = QLabel(notice_text)
        notice.setObjectName("source_editor_notice")
        notice.setWordWrap(False)
        notice.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        notice.setToolTip(notice_text)
        layout.addWidget(notice)

    save_status = QLabel("")
    save_status.setObjectName("source_editor_save_status")
    save_status.setWordWrap(False)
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
    if not plan.editable:
        editor.setStyleSheet(
            "QPlainTextEdit#source_editor_text { background: #f6f8fa; color: #24292f; }"
        )
    else:
        editor.textChanged.connect(
            lambda target=widget, button=save_button: _mark_source_dirty(
                target,
                True,
                save_button=button,
            )
        )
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

    if widget is None or not bool(widget.property("document_dirty")):
        return True
    require_qt_runtime()
    from PySide6.QtWidgets import QMessageBox, QPushButton

    path_text = widget.property("source_path") or "this document"
    result = QMessageBox.question(
        parent,
        "Unsaved changes",
        f"Save changes to {Path(str(path_text)).name} before closing?",
        QMessageBox.StandardButton.Save
        | QMessageBox.StandardButton.Discard
        | QMessageBox.StandardButton.Cancel,
        QMessageBox.StandardButton.Save,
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
        return not bool(widget.property("document_dirty"))
    _mark_source_dirty(widget, False, save_button=save_button)
    widget.setProperty("close_discarded_unsaved", True)
    return True


def set_source_execution_controls_enabled(widget: Any, enabled: bool) -> None:
    """Enable or disable Advanced-only Python execution controls in a source widget."""

    require_qt_runtime()
    from PySide6.QtWidgets import QPushButton

    available = bool(widget.property("python_execution_available"))
    final_enabled = bool(enabled and available)
    widget.setProperty("python_execution_enabled", final_enabled)
    for object_name in ("source_editor_run_selection", "notebook_run_cell"):
        button = widget.findChild(QPushButton, object_name)
        if button is None:
            continue
        button.setEnabled(final_enabled)
        button.setToolTip(
            button.toolTip()
            if final_enabled
            else "Advanced mode required; execution is never triggered by selection/opening."
        )


def _add_notebook_editor(
    *,
    parent: Any,
    layout: Any,
    plan: SourceEditorPlan,
    save_button: Any,
    save_status: Any,
) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import (
        QHBoxLayout,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QPlainTextEdit,
        QPushButton,
        QSplitter,
    )

    from ..services.notebook_document_service import load_notebook_document

    splitter = QSplitter(Qt.Orientation.Horizontal)
    splitter.setObjectName("notebook_editor_splitter")
    cell_list = QListWidget()
    cell_list.setObjectName("notebook_cell_list")
    cell_list.setMinimumWidth(160)
    cell_editor = QPlainTextEdit()
    cell_editor.setObjectName("notebook_cell_source_editor")
    cell_editor.setReadOnly(False)
    cell_editor.setProperty("source_path", str(plan.path))
    apply_syntax_highlighting(cell_editor, "notebook_cell.py")
    toolbar = QHBoxLayout()
    toolbar.setSpacing(6)
    run_cell_button = QPushButton("Run Cell")
    run_cell_button.setObjectName("notebook_run_cell")
    run_cell_button.setEnabled(False)
    run_cell_button.setToolTip(
        "Advanced mode only. Explicitly runs the selected notebook code cell without running the whole notebook."
    )
    toolbar.addWidget(run_cell_button, 0)
    execution_hint = QLabel("Code cells execute only by explicit Advanced-mode action.")
    execution_hint.setObjectName("notebook_execution_hint")
    execution_hint.setWordWrap(False)
    toolbar.addWidget(execution_hint, 1)
    layout.addLayout(toolbar)
    try:
        document = load_notebook_document(plan.path)
    except Exception as exc:
        cell_editor.setPlainText(f"Unable to open notebook for editing: {exc}")
        cell_editor.setReadOnly(True)
        save_button.setEnabled(False)
        save_status.setText("Notebook could not be parsed safely.")
        splitter.addWidget(cell_list)
        splitter.addWidget(cell_editor)
        layout.addWidget(splitter, 1)
        return
    state: dict[str, Any] = {
        "document": document,
        "current_index": -1,
        "loading": False,
    }
    parent.setProperty("notebook_cell_count", len(document.cells))
    for cell in document.cells:
        item = QListWidgetItem(f"{cell.index + 1}: {cell.cell_type}")
        item.setToolTip(f"{cell.cell_type} cell {cell.index + 1}")
        if cell.cell_type == "code":
            item.setForeground(QColor("#1d4ed8"))
            item.setBackground(QColor("#eff6ff"))
        elif cell.cell_type == "markdown":
            item.setForeground(QColor("#047857"))
            item.setBackground(QColor("#ecfdf5"))
        else:
            item.setForeground(QColor("#475569"))
        cell_list.addItem(item)
    splitter.addWidget(cell_list)
    splitter.addWidget(cell_editor)
    splitter.setSizes([180, 620])
    layout.addWidget(splitter, 1)

    def load_cell(index: int) -> None:
        if index < 0 or index >= len(state["document"].cells):
            return
        state["loading"] = True
        try:
            cell = state["document"].cells[index]
            cell_editor.setPlainText(cell.source)
            cell_editor.setProperty("notebook_cell_type", cell.cell_type)
            state["current_index"] = index
        finally:
            state["loading"] = False

    def commit_current_cell() -> None:
        if state["loading"]:
            return
        index = int(state["current_index"])
        if index < 0:
            return
        from ..services.notebook_document_service import update_notebook_cell_source

        state["document"] = update_notebook_cell_source(
            state["document"],
            index=index,
            source=cell_editor.toPlainText(),
        )

    def on_cell_changed(index: int) -> None:
        commit_current_cell()
        load_cell(index)

    def on_text_changed() -> None:
        if state["loading"]:
            return
        commit_current_cell()
        _mark_source_dirty(parent, True, save_button=save_button)

    def save_notebook() -> None:
        commit_current_cell()
        from ..services.notebook_document_service import save_notebook_document

        try:
            save_notebook_document(state["document"])
        except OSError as exc:
            save_status.setText(f"Save failed: {exc}")
            return
        _mark_source_dirty(parent, False, save_button=save_button)
        save_status.setText(f"Saved {plan.path.name}.")

    def run_current_cell() -> None:
        commit_current_cell()
        index = int(state["current_index"])
        if index < 0 or index >= len(state["document"].cells):
            _record_python_execution(
                parent,
                ok=False,
                message="Execution skipped: no notebook cell is selected.",
                execution_text="Execution skipped: no notebook cell is selected.",
                diagnostics_text="",
                status_label=save_status,
            )
            return
        cell = state["document"].cells[index]
        if cell.cell_type != "code":
            message = "Execution skipped: selected notebook cell is not a Python code cell."
            _record_python_execution(
                parent,
                ok=False,
                message=message,
                execution_text=message,
                diagnostics_text="",
                status_label=save_status,
            )
            return
        _run_python_code(
            parent,
            cell.source,
            label=f"Notebook cell {index + 1}",
            cwd=plan.path.parent,
            status_label=save_status,
        )

    cell_list.currentRowChanged.connect(on_cell_changed)
    cell_editor.textChanged.connect(on_text_changed)
    save_button.clicked.connect(lambda _checked=False: save_notebook())
    run_cell_button.clicked.connect(lambda _checked=False: run_current_cell())
    if document.cells:
        cell_list.setCurrentRow(0)
        load_cell(0)
    else:
        cell_editor.setPlainText("Notebook has no cells.")
        cell_editor.setReadOnly(True)
        save_button.setEnabled(False)
    save_status.setText("Notebook cell editor. Cells are never executed by the Workbench.")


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
) -> None:
    widget.setProperty("last_python_execution_ok", ok)
    widget.setProperty("last_python_execution_message", message)
    widget.setProperty("last_python_execution_output", execution_text)
    widget.setProperty("last_python_execution_diagnostics", diagnostics_text)
    status_label.setText(message)
    _report_to_main_window_tab(widget, "Execution", execution_text)
    if diagnostics_text:
        _report_to_main_window_tab(widget, "Diagnostics", diagnostics_text)


def _report_to_main_window_tab(widget: Any, tab_name: str, text: str) -> None:
    from PySide6.QtGui import QTextCursor
    from PySide6.QtWidgets import QMainWindow, QPlainTextEdit, QTabWidget

    parent = widget.parent()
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
        target = tabs.widget(index)
        if isinstance(target, QPlainTextEdit):
            target.setPlainText(text)
            target.moveCursor(QTextCursor.MoveOperation.Start)
        elif hasattr(target, "setText"):
            target.setText(text)
        tabs.setCurrentIndex(index)
        return


def _save_text_source(
    widget: Any,
    editor: Any,
    *,
    save_button: Any,
    status_label: Any,
) -> None:
    path_text = widget.property("source_path")
    if not path_text or not bool(widget.property("save_allowed")):
        status_label.setText("Save is disabled for this artifact.")
        return
    try:
        Path(str(path_text)).write_text(editor.toPlainText(), encoding="utf-8")
    except OSError as exc:
        status_label.setText(f"Save failed: {exc}")
        return
    _mark_source_dirty(widget, False, save_button=save_button)
    status_label.setText(f"Saved {Path(str(path_text)).name}.")


def _mark_source_dirty(widget: Any, dirty: bool, *, save_button: Any | None = None) -> None:
    widget.setProperty("document_dirty", dirty)
    if save_button is not None:
        save_button.setEnabled(dirty and bool(widget.property("save_allowed")))
    _update_tab_dirty_marker(widget, dirty)


def _update_tab_dirty_marker(widget: Any, dirty: bool) -> None:
    from PySide6.QtWidgets import QTabWidget

    parent = widget.parent()
    while parent is not None:
        if isinstance(parent, QTabWidget):
            index = parent.indexOf(widget)
            if index >= 0:
                text = parent.tabText(index)
                clean = text[1:] if text.startswith("*") else text
                parent.setTabText(index, f"*{clean}" if dirty else clean)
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
        return "Notebook opened in safe cell editor; cells are never executed."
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


def _read_text_preview(path: Path, *, max_bytes: int) -> tuple[str, bool, str | None]:
    if not is_text_like_artifact(path):
        return "", False, None
    if path.suffix.lower() == ".ipynb":
        return _read_notebook_preview(path, max_bytes=max_bytes)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return f"Unable to read source preview: {exc}", False, str(exc)
    truncated = len(raw) > max_bytes
    if truncated:
        raw = raw[:max_bytes]
    text = raw.decode("utf-8", errors="replace")
    if truncated:
        text += "\n[preview truncated]\n"
    return text, truncated, None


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
            return "Notebook cell editor. Save writes notebook JSON; cells are never executed."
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

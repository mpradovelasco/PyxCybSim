"""Optional PySide6 dialogs for declarative source creation."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ..app import require_qt_runtime
from ..services.declarative_creation_service import (
    draft_experiment_spec,
    draft_model_spec,
    write_declarative_source,
)
from ..viewmodels.declarative_creation import (
    DeclarativeSourceDraft,
    ExperimentSpecDraftFields,
    ModelSpecDraftFields,
)


def create_model_creation_dialog(*, parent: Any | None = None) -> Any:
    """Create a minimal `.modelspec` draft dialog."""

    return _create_declarative_dialog(
        parent=parent,
        title="New Model Spec",
        object_name="modelspec_creation_dialog",
        default_name=ModelSpecDraftFields().model_name,
        suggested_suffix=".modelspec",
        draft_factory=lambda name: draft_model_spec(ModelSpecDraftFields(model_name=name)),
    )


def create_experiment_creation_dialog(*, parent: Any | None = None) -> Any:
    """Create a minimal `.experimentspec` draft dialog."""

    return _create_declarative_dialog(
        parent=parent,
        title="New Experiment Spec",
        object_name="experimentspec_creation_dialog",
        default_name=ExperimentSpecDraftFields().experiment_name,
        suggested_suffix=".experimentspec",
        draft_factory=lambda name: draft_experiment_spec(
            ExperimentSpecDraftFields(experiment_name=name)
        ),
    )


def _create_declarative_dialog(
    *,
    parent: Any | None,
    title: str,
    object_name: str,
    default_name: str,
    suggested_suffix: str,
    draft_factory: Callable[[str], DeclarativeSourceDraft],
) -> Any:
    require_qt_runtime()
    from PySide6.QtWidgets import (
        QDialog,
        QFileDialog,
        QFormLayout,
        QLabel,
        QLineEdit,
        QPlainTextEdit,
        QPushButton,
        QVBoxLayout,
    )

    dialog = QDialog(parent)
    dialog.setObjectName(object_name)
    dialog.setWindowTitle(title)
    dialog.resize(760, 640)

    layout = QVBoxLayout(dialog)
    form = QFormLayout()
    name_edit = QLineEdit(default_name)
    name_edit.setObjectName(f"{object_name}_name")
    form.addRow("Name", name_edit)
    layout.addLayout(form)

    preview = QPlainTextEdit()
    preview.setObjectName(f"{object_name}_preview")
    preview.setReadOnly(True)
    layout.addWidget(preview, 1)

    status = QLabel()
    status.setObjectName(f"{object_name}_status")
    layout.addWidget(status)

    save_button = QPushButton("Save As")
    save_button.setObjectName(f"{object_name}_save_as")
    layout.addWidget(save_button)

    current_draft: dict[str, DeclarativeSourceDraft] = {}

    def update_preview() -> None:
        name = name_edit.text().strip() or default_name
        draft = draft_factory(name)
        current_draft["draft"] = draft
        preview.setPlainText(draft.text)
        status.setText("OK" if draft.ok else f"{len(draft.diagnostics)} diagnostic(s)")
        dialog.setProperty("draft_kind", draft.kind.value)
        dialog.setProperty("suggested_filename", draft.suggested_filename)
        dialog.setProperty("draft_ok", draft.ok)

    def save_as() -> None:
        draft = current_draft["draft"]
        selected, _ = QFileDialog.getSaveFileName(
            dialog,
            "Save Source",
            draft.suggested_filename,
            f"Source (*{suggested_suffix})",
        )
        if not selected:
            return
        try:
            result = write_declarative_source(draft, Path(selected), overwrite=False)
        except Exception as exc:  # pragma: no cover - user-facing Qt boundary
            status.setText(str(exc))
            return
        status.setText(f"Saved {result.path}")

    name_edit.textChanged.connect(update_preview)
    save_button.clicked.connect(save_as)
    update_preview()
    return dialog


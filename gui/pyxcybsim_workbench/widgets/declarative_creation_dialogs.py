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
        QDialogButtonBox,
        QFileDialog,
        QFormLayout,
        QLineEdit,
        QPlainTextEdit,
        QPushButton,
        QVBoxLayout,
    )

    from .dialog_chrome import dialog_description, dialog_form_row, fit_dialog

    dialog = QDialog(parent)
    dialog.setObjectName(object_name)
    dialog.setWindowTitle(title)
    fit_dialog(dialog, 660, 480)

    layout = QVBoxLayout(dialog)
    layout.addWidget(dialog_description(
        f"Prepare a {suggested_suffix} source file. Save As asks where to write the draft."
    ))
    form = QFormLayout()
    name_edit = QLineEdit(default_name)
    name_edit.setObjectName(f"{object_name}_name")
    name_edit.setToolTip("Name used in the declaration and the suggested file name.")
    dialog_form_row(form, "&Name", name_edit)
    layout.addLayout(form)

    preview = QPlainTextEdit()
    preview.setObjectName(f"{object_name}_preview")
    preview.setAccessibleName("Read-only source preview")
    preview.setReadOnly(True)
    layout.addWidget(preview, 1)

    status = dialog_description("")
    status.setObjectName(f"{object_name}_status")
    layout.addWidget(status)

    save_button = QPushButton("Save As…")
    save_button.setObjectName(f"{object_name}_save_as")
    save_button.setAutoDefault(False)
    save_button.setToolTip("Choose where to save this source. Existing files are protected.")
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.button(QDialogButtonBox.StandardButton.Close).setAutoDefault(False)
    buttons.addButton(save_button, QDialogButtonBox.ButtonRole.ActionRole)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)

    current_draft: dict[str, DeclarativeSourceDraft] = {}

    def update_preview() -> None:
        name = name_edit.text().strip() or default_name
        draft = draft_factory(name)
        current_draft["draft"] = draft
        preview.setPlainText(draft.text)
        status.setText("Draft ready to save." if draft.ok else "Check the draft before saving.")
        save_button.setEnabled(draft.ok)
        if draft.diagnostics:
            status.setToolTip("\n".join(str(getattr(item, "message", item)) for item in draft.diagnostics))
        else:
            status.setToolTip("")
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
    name_edit.setFocus()
    return dialog


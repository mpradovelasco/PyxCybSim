"""Edit the USER PDF processing preferences through the research StateStore."""
from __future__ import annotations

from dataclasses import replace

from core.llm.research_settings import PDF_LIMIT_BOUNDS, PDFLimits
from core.llm.state import StateError


def show_pdf_settings(parent, store, *, saved):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel, QVBoxLayout

    from .safe_wheel import form_control_classes

    _, Spin = form_control_classes()
    dialog = QDialog(parent)
    dialog.setObjectName("assistant_pdf_settings")
    dialog.setWindowTitle("Documents and PDF limits")
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    layout = QVBoxLayout(dialog)
    description = QLabel("These USER limits apply to new PDF downloads and local extraction. "
                         "Project permission still governs Internet access. "
                         "Adding text to a question also requires room in its context budget.")
    description.setWordWrap(True)
    layout.addWidget(description)
    form = QFormLayout()
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    layout.addLayout(form)
    fields = (
        ("download_bytes", "Maximum download", " KiB", 1024),
        ("max_pages", "Pages per extraction", "", 1),
        ("max_characters", "Text per extraction", " characters", 1),
        ("extraction_seconds", "Extraction time", " s", 1),
        ("max_evidence_characters", "PDF evidence per question", " characters", 1),
    )
    controls = {}
    for name, label, suffix, divisor in fields:
        spin = Spin()
        spin.setObjectName("pdf_limit_" + name)
        spin.setAccessibleName(label)
        lo, hi = PDF_LIMIT_BOUNDS[name]
        spin.setRange(lo // divisor, hi // divisor)
        spin.setSuffix(suffix)
        form.addRow(label, spin)
        controls[name] = spin
    status = QLabel()
    status.setWordWrap(True)
    status.setAccessibleName("PDF settings status")
    layout.addWidget(status)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
    reset = buttons.addButton("Restore defaults", QDialogButtonBox.ButtonRole.ResetRole)
    layout.addWidget(buttons)

    def populate(limits):
        for name, _, _, divisor in fields:
            controls[name].setValue(getattr(limits, name) // divisor)

    configuration = None
    try:
        configuration = store.research_configuration()
        populate(configuration[0].pdf_limits)
    except (StateError, ValueError, TypeError):
        status.setText("PDF settings are unavailable. Check the USER settings location.")
        buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(False)
    reset.clicked.connect(lambda: populate(PDFLimits()))

    def save():
        if configuration is None:
            return
        try:
            limits = PDFLimits(**{name: controls[name].value() * divisor for name, _, _, divisor in fields})
            changed = store.set_research_settings(replace(configuration[0], pdf_limits=limits),
                                                  expected=configuration)
        except (StateError, ValueError, TypeError):
            status.setText("PDF settings could not be saved. Reopen this window if settings changed elsewhere.")
            return
        if changed:
            saved()
        dialog.accept()

    buttons.accepted.connect(save)
    buttons.rejected.connect(dialog.reject)
    dialog.resize(465, dialog.sizeHint().height())
    dialog.show()
    return dialog

"""Opt-in form controls: wheel scrolls the form, never edits a closed value."""
from __future__ import annotations


def form_control_classes():
    """Keep Qt optional at import time; popup/keyboard/click behavior stays native."""
    from PySide6.QtWidgets import QComboBox, QSpinBox

    class FormComboBox(QComboBox):
        def wheelEvent(self, event):  # noqa: N802
            if self.view().isVisible():
                super().wheelEvent(event)
            else:
                event.ignore()

    class FormSpinBox(QSpinBox):
        def wheelEvent(self, event):  # noqa: N802
            # Keyboard arrows, typing and the step buttons remain deliberate edits.
            event.ignore()

    return FormComboBox, FormSpinBox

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


def embedded_reader_class():
    """Give a nested reader the wheel only after deliberate activation."""
    from PySide6.QtCore import QCoreApplication, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QPlainTextEdit, QScrollArea

    class EmbeddedReader(QPlainTextEdit):
        _wheel_active = False

        def focusInEvent(self, event):  # noqa: N802
            self._wheel_active = event.reason() in (
                Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason,
                Qt.FocusReason.ShortcutFocusReason)
            super().focusInEvent(event)

        def focusOutEvent(self, event):  # noqa: N802
            self._wheel_active = False
            super().focusOutEvent(event)

        def leaveEvent(self, event):  # noqa: N802
            self._wheel_active = False
            super().leaveEvent(event)

        def mousePressEvent(self, event):  # noqa: N802
            super().mousePressEvent(event)
            if event.button() == Qt.MouseButton.LeftButton:
                self._wheel_active = True

        def wheelEvent(self, event):  # noqa: N802
            if self._wheel_active and self.hasFocus():
                super().wheelEvent(event)
                return
            parent = self.parentWidget()
            while parent is not None and not isinstance(parent, QScrollArea):
                parent = parent.parentWidget()
            if parent is None:
                event.ignore()
                return
            # A nested viewport may consume propagation before the form sees it.
            viewport = parent.viewport()
            position = QPointF(viewport.mapFromGlobal(event.globalPosition().toPoint()))
            forwarded = QWheelEvent(position, event.globalPosition(), event.pixelDelta(),
                event.angleDelta(), event.buttons(), event.modifiers(), event.phase(),
                event.inverted(), event.source(), event.pointingDevice())
            QCoreApplication.sendEvent(viewport, forwarded)
            event.accept()

    return EmbeddedReader

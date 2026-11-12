"""Opt-in form controls: wheel scrolls the form, never edits a closed value."""
from __future__ import annotations


def form_control_classes():
    """Keep popup, keyboard and click behavior native to Qt."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QPalette, QPen
    from PySide6.QtWidgets import QComboBox, QSpinBox, QStyle, QStyleOptionComboBox, QStylePainter

    class FormComboBox(QComboBox):
        def paintEvent(self, _event):  # noqa: N802
            painter = QStylePainter(self)
            option = QStyleOptionComboBox()
            self.initStyleOption(option)
            style = self.style()
            arrow = style.subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                         QStyle.SubControl.SC_ComboBoxArrow, self)
            painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
            if self.property("elideCurrentText"):
                label = style.subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                             QStyle.SubControl.SC_ComboBoxEditField, self)
                label = label.adjusted(4, 0, -4, 0)
                text = option.fontMetrics.elidedText(option.currentText, Qt.TextElideMode.ElideRight, label.width())
                alignment = QStyle.visualAlignment(option.direction,
                    Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignVCenter)
                painter.drawItemText(label, alignment, option.palette, self.isEnabled(), text, QPalette.ColorRole.Text)
            else:
                painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)
            if not arrow.isValid():
                return
            group = option.palette.currentColorGroup() if self.isEnabled() else QPalette.ColorGroup.Disabled
            active = self.isEnabled() and (self.hasFocus() or self.underMouse())
            role = QPalette.ColorRole.Highlight if active else QPalette.ColorRole.Text
            pen = QPen(option.palette.color(group, role))
            pen.setWidthF(1.5)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.setRenderHint(QStylePainter.RenderHint.Antialiasing)
            center = QPointF(arrow.center())
            painter.drawLine(center + QPointF(-3.5, -1.5), center + QPointF(0, 2))
            painter.drawLine(center + QPointF(0, 2), center + QPointF(3.5, -1.5))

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
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QPlainTextEdit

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
            _forward_form_wheel(self, event)

    return EmbeddedReader


def form_text_label_class():
    """Let selectable text scroll with its enclosing form."""
    from PySide6.QtWidgets import QLabel

    class FormTextLabel(QLabel):
        def wheelEvent(self, event):  # noqa: N802
            _forward_form_wheel(self, event)

    return FormTextLabel


def _forward_form_wheel(widget, event):
    from PySide6.QtCore import QCoreApplication, QPointF
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QScrollArea

    parent = widget.parentWidget()
    while parent is not None and not isinstance(parent, QScrollArea):
        parent = parent.parentWidget()
    if parent is None:
        event.ignore()
        return
    viewport = parent.viewport()
    position = QPointF(viewport.mapFromGlobal(event.globalPosition().toPoint()))
    forwarded = QWheelEvent(position, event.globalPosition(), event.pixelDelta(),
        event.angleDelta(), event.buttons(), event.modifiers(), event.phase(),
        event.inverted(), event.source(), event.pointingDevice())
    QCoreApplication.sendEvent(viewport, forwarded)
    event.accept()

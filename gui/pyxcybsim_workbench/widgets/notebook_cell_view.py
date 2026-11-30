"""Local presentation controls for notebook cells."""

from math import ceil

from PySide6.QtCore import QCoreApplication, QEvent, QObject, Qt, Slot
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QAbstractScrollArea, QApplication, QFrame, QPlainTextEdit, QTextBrowser, QWidget


class NotebookScrollFocus(QObject):
    """Route wheel input within one notebook, using each view's native Qt scrolling."""

    def __init__(self, notebook, index, select_output):
        super().__init__(notebook)
        self._notebook = notebook
        self._index = index
        self._select_output = select_output
        self._active = None
        QApplication.instance().focusChanged.connect(self._focus_changed)
        self.watch(index)
        notebook.installEventFilter(self)

    def watch(self, area):
        for widget in (area, area.viewport(), area.verticalScrollBar(), area.horizontalScrollBar()):
            widget.installEventFilter(self)

    def activate(self, area):
        self._active = area

    def reset(self, containing=None):
        active = self._active
        if containing is None or active is containing or (active is not None and containing.isAncestorOf(active)):
            self._active = None

    @Slot(QWidget, QWidget)
    def _focus_changed(self, _old, new):
        active = self._active
        if active is not None and new is not active and (new is None or not active.isAncestorOf(new)):
            self.reset()

    def eventFilter(self, watched, event):  # noqa: N802
        event_type = event.type()
        if event_type == QEvent.Type.Hide and (watched is self._active or watched is self._notebook):
            self.reset()
        if event_type not in (QEvent.Type.Wheel, QEvent.Type.MouseButtonPress):
            return False
        area = watched
        while area is not None and not isinstance(area, QAbstractScrollArea):
            area = area.parentWidget()
        if area is None:
            return False
        if event_type == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                if area is self._index:
                    self.reset()
                else:
                    self._activate_output(area)
            return False
        if area is self._notebook:
            return False
        target = self._notebook
        active = self._active
        if active is not None and (area is active or active.isAncestorOf(area)):
            delta = event.angleDelta() if not event.angleDelta().isNull() else event.pixelDelta()
            bar = active.horizontalScrollBar() if abs(delta.x()) > abs(delta.y()) else active.verticalScrollBar()
            if bar.maximum() > bar.minimum():
                target = active
        if area is target:
            return False
        viewport = target.viewport()
        position = event.globalPosition()
        forwarded = QWheelEvent(
            viewport.mapFromGlobal(position), position, event.pixelDelta(), event.angleDelta(),
            event.buttons(), event.modifiers(), event.phase(), event.inverted(), event.source(),
            event.pointingDevice(),
        )
        forwarded.setTimestamp(event.timestamp())
        QCoreApplication.sendEvent(viewport, forwarded)
        event.accept()
        return True

    def _activate_output(self, area):
        output = area
        while output is not None and output is not self._notebook:
            if (index := output.property("notebook_output_cell_index")) is not None:
                self._select_output(index)
                self.reset()
                for candidate in (area, output):
                    if any(bar.maximum() > bar.minimum() for bar in (
                        candidate.verticalScrollBar(), candidate.horizontalScrollBar(),
                    )):
                        area.setFocus(Qt.FocusReason.MouseFocusReason)
                        self.activate(candidate)
                        break
                return
            output = output.parentWidget()


def text_view_height(widget, minimum, maximum):
    document = widget.document()
    content = ceil(document.size().height())
    if isinstance(widget, QPlainTextEdit):
        content = max(document.blockCount(), content) * widget.fontMetrics().lineSpacing()
    return min(maximum, max(minimum, content + ceil(2 * document.documentMargin()) + 10))


def fit_saved_output(widget):
    if isinstance(widget, (QPlainTextEdit, QTextBrowser)):
        def fit():
            widget.setFixedHeight(text_view_height(widget, 32, 256))

        widget.document().documentLayout().documentSizeChanged.connect(fit)
        fit()


class CellResizeHandle(QFrame):
    """Resize or restore one view area without modifying its notebook."""

    def __init__(self, target, *, index, area, limits, property_name, automatic=None):
        super().__init__()
        self._target = target
        self._limits = limits
        self._property_name = property_name
        self._automatic = automatic
        self._height = None
        self._drag = None
        self.setProperty("cell_index", index)
        self.setFixedHeight(7)
        self.setFrameShape(QFrame.Shape.HLine)
        self.setCursor(Qt.CursorShape.SizeVerCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(f"Resize cell {index + 1} {area}")
        self.setToolTip("Drag or use Up and Down to resize. Home or double-click restores automatic height.")
        self.setStyleSheet("QFrame:focus { border-bottom: 2px solid palette(highlight); }")

    def fit(self):
        if self._automatic is None:
            self._target.setMinimumHeight(self._height or 0)
        else:
            height = self._automatic() if self._height is None else self._height
            self._target.setFixedHeight(height)
        self._target.setProperty(self._property_name, self._height)
        self.setProperty(self._property_name, self._height)
        description = "Automatic height" if self._height is None else f"Height {self._height} pixels"
        self.setAccessibleDescription(f"{description}. {self.toolTip()}")

    def _resize(self, height):
        minimum, maximum = self._limits
        self._height = min(maximum, max(minimum, height))
        self.fit()

    def _restore(self):
        self._height = None
        self.fit()

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = event.globalPosition().toPoint().y(), self._target.height()
            event.accept()
            return
        super().mousePressEvent(event)

    def eventFilter(self, watched, event):  # noqa: N802
        if event.type() == QEvent.Type.LayoutRequest:
            self.fit()
        return super().eventFilter(watched, event)

    def mouseMoveEvent(self, event):  # noqa: N802
        if self._drag is not None:
            start, height = self._drag
            self._resize(height + event.globalPosition().toPoint().y() - start)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: N802
        self._drag = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = None
            self._restore()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event):  # noqa: N802
        if event.modifiers() == Qt.KeyboardModifier.NoModifier:
            if event.key() == Qt.Key.Key_Home:
                self._restore()
            elif event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
                step = 16 if event.key() == Qt.Key.Key_Down else -16
                self._resize(self._target.height() + step)
            else:
                super().keyPressEvent(event)
                return
            event.accept()
            return
        super().keyPressEvent(event)

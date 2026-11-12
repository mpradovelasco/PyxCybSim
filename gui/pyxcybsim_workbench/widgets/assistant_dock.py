"""Assistant-only native docking and versioned Workbench layout settings."""
from __future__ import annotations

from contextlib import suppress


def create_assistant_dock(window):
    from PySide6.QtCore import QByteArray, QEvent, Qt, QTimer
    from PySide6.QtGui import QAction, QGuiApplication
    from PySide6.QtWidgets import QDockWidget, QStyle, QWidgetItem

    class AssistantDock(QDockWidget):
        def __init__(self):
            super().__init__("PyxCybSim Assistant", window)
            self.setObjectName("workbench_assistant_dock")
            self.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea)
            self.setMinimumWidth(360)
            self.docked_width = 440
            self.floating_geometry = None
            self.restoring = False
            self._floating = False
            self._configuring_window = False
            self._dock_width_floor = 0
            self._before_native_drag = None
            if QGuiApplication.platformName() == "windows":
                self._layout_update = QTimer(self)
                self._layout_update.setSingleShot(True)
                self._layout_update.timeout.connect(self.update_dock_width_floor)
                self._drag_finished = QTimer(self)
                self._drag_finished.setSingleShot(True)
                self._drag_finished.timeout.connect(self.clear_native_drag)
                for widget in (window, window.centralWidget(), self):
                    widget.installEventFilter(self)
            self.topLevelChanged.connect(self.configure_floating_window)
            self.topLevelChanged.connect(self.restore_presentation_size)

        def eventFilter(self, watched, event):  # noqa: N802
            kind = event.type()
            if kind in (QEvent.Type.LayoutRequest, QEvent.Type.Show, QEvent.Type.Hide,
                        QEvent.Type.StyleChange, QEvent.Type.ScreenChangeInternal):
                self._layout_update.start(0)
            if watched is self and self.isFloating():
                if kind == QEvent.Type.NonClientAreaMouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                    self._drag_finished.stop()
                    self._before_native_drag = self.saveGeometry()
                elif kind == QEvent.Type.NonClientAreaMouseButtonRelease and self._before_native_drag is not None:
                    # Qt's plug animation still moves and resizes the floating
                    # HWND after release. Expire a snapshot for an unaccepted
                    # drop after that interval, keeping ordinary moves saved.
                    animation = self.style().styleHint(QStyle.StyleHint.SH_Widget_Animation_Duration, None, self)
                    self._drag_finished.start(animation + 100)
            return super().eventFilter(watched, event)

        def update_dock_width_floor(self):
            # Qt rejects a hover gap if the central shell and dock cannot fit.
            # Measure them separately so the temporary hover gap is never
            # counted twice. The floating Tools window takes no dock space.
            width = 0
            if self.isFloating() and self.isVisible() and window.isVisible():
                central = QWidgetItem(window.centralWidget()).minimumSize().width()
                dock = max(self.minimumWidth(), self.minimumSizeHint().width())
                separator = window.style().pixelMetric(QStyle.PixelMetric.PM_DockWidgetSeparatorExtent, None, window)
                available = window.screen().availableGeometry()
                frame = window.frameGeometry().width() - window.width()
                if central + dock + separator + frame <= available.width():
                    width = central + dock + separator
            if width == self._dock_width_floor:
                return
            self._dock_width_floor = width
            previous_width = window.width()
            if not width:
                # setMinimumWidth(0) leaves Qt's explicit-width bit set.
                window.setMinimumSize(0, 0)
                window.layout().invalidate()
                return
            window.setMinimumWidth(width)
            if window.width() > previous_width and window.windowState() == Qt.WindowState.WindowNoState:
                overflow = window.frameGeometry().right() - available.right()
                if overflow > 0:
                    window.move(window.x() - overflow, window.y())

        def remember_floating_geometry(self):
            if not self.restoring and self._floating and self.isFloating() and self.isVisible():
                self.floating_geometry = self.saveGeometry()

        def clear_native_drag(self):
            self._before_native_drag = None

        def toggle_presentation(self):
            self.clear_native_drag()
            self.remember_floating_geometry()
            self.setFloating(not self.isFloating())

        def configure_floating_window(self):
            """Keep Qt ownership for docking, but no native owner/z-order tie."""
            if not self.isFloating() or self._configuring_window:
                return
            self._configuring_window = True
            restoring = self.restoring
            self.restoring = True
            try:
                flags = self.windowFlags()
                flags &= ~(Qt.WindowType.WindowType_Mask | Qt.WindowType.WindowStaysOnTopHint)
                flags |= (Qt.WindowType.Window | Qt.WindowType.WindowSystemMenuHint
                          | Qt.WindowType.WindowCloseButtonHint)
                flags_changed = flags != self.windowFlags()
                if flags_changed:
                    visible, geometry = not self.isHidden(), self.geometry()
                    self.setWindowFlags(flags)
                    self.setGeometry(geometry)
                handle = self.windowHandle()
                if handle is not None:
                    # A parented Qt.Window is still an owned HWND on Windows.
                    # Clear BEFORE showing: Qt's Windows plugin synchronizes the
                    # HWND owner on show, not on setTransientParent alone. Qt
                    # object ownership and the dock tree remain unchanged.
                    handle.setTransientParent(None)
                if flags_changed:
                    self.setVisible(visible)
            finally:
                self.restoring = restoring
                self._configuring_window = False

        def showEvent(self, event):  # noqa: N802
            super().showEvent(event)
            # Qt can reapply Tool flags when finishing a drag without changing
            # isFloating(), so topLevelChanged alone is insufficient.
            self.configure_floating_window()

        def restore_presentation_size(self, floating):
            self._floating = floating
            if not floating and self._before_native_drag is not None:
                self.floating_geometry = self._before_native_drag
                self.clear_native_drag()
            if self.restoring:
                return
            self.restoring = True
            try:
                if floating:
                    self.restore_floating_geometry()
                else:
                    window.resizeDocks([self], [self.docked_width], Qt.Orientation.Horizontal)
            finally:
                self.restoring = False

        def restore_floating_geometry(self):
            """Optional settings must never prevent startup or later undocking."""
            geometry = self.floating_geometry
            if isinstance(geometry, (QByteArray, bytes, bytearray)) and geometry:
                try:
                    if self.restoreGeometry(QByteArray(geometry)):
                        return
                except (TypeError, ValueError, RuntimeError):
                    # Qt bindings can reject malformed data as well as return False.
                    pass
            self.floating_geometry = None
            available = self.screen().availableGeometry()
            self.resize(min(480, available.width()), min(720, available.height()))
            self.move(available.center() - self.rect().center())

        def cancel_request(self):
            panel = self.widget()
            if panel is not None:
                panel.shutdown()

        def closeEvent(self, event):  # noqa: N802
            # Native title-bar close hides; retain the widget and session cards.
            self.cancel_request()
            super().closeEvent(event)

        def resizeEvent(self, event):  # noqa: N802
            super().resizeEvent(event)
            if not self.restoring and self.isVisible() and self._floating == self.isFloating():
                if self.isFloating():
                    self.floating_geometry = self.saveGeometry()
                else:
                    self.docked_width = self.width()

        def moveEvent(self, event):  # noqa: N802
            super().moveEvent(event)
            self.remember_floating_geometry()

    dock = AssistantDock()
    dock.hide()
    window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
    presentation = QAction("Dock / Undock Assistant", dock)
    presentation.setObjectName("action_float_assistant")
    presentation.triggered.connect(dock.toggle_presentation)
    dock.addAction(presentation)
    dock.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
    return dock


def restore_assistant_layout(window, settings):
    """Read old two-pane width once; never overwrite other Workbench settings."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QSplitter, QWidget

    dock = window._assistant_dock
    prefix = "main_window/assistant_v1/"
    current = settings.value(prefix + "version") == "1"
    width = 440
    if current:
        with suppress(TypeError, ValueError):
            width = int(settings.value(prefix + "docked_width", 440))
    else:
        state = settings.value("main_window/workbench_assistant_splitter")
        if state is not None:
            # Decode legacy geometry in a temporary empty splitter, never an
            # alternate Assistant/widget tree or a replacement main layout.
            legacy = QSplitter(Qt.Orientation.Horizontal)
            legacy.addWidget(QWidget())
            legacy.addWidget(QWidget())
            legacy.resize(window.width(), window.height())
            if legacy.restoreState(state) and legacy.sizes()[1] > 0:
                width = legacy.sizes()[1]
            legacy.deleteLater()
    dock.docked_width = max(360, min(width, max(440, window.width() // 2)))
    visible = settings.value(prefix + "visible" if current else "main_window/assistant_visible",
                             False, type=bool)
    dock.restoring = True
    try:
        window._toggle_assistant(visible)
        if current:
            dock.floating_geometry = settings.value(prefix + "floating_geometry")
            if settings.value(prefix + "floating", False, type=bool):
                dock.setFloating(True)
                dock.restore_floating_geometry()
                dock.setVisible(visible)
    finally:
        dock.restoring = False


def save_assistant_layout(window, settings):
    dock = window._assistant_dock
    prefix = "main_window/assistant_v1/"
    settings.setValue(prefix + "version", "1")
    settings.setValue(prefix + "visible", not dock.isHidden())
    settings.setValue(prefix + "floating", dock.isFloating())
    settings.setValue(prefix + "docked_width", dock.docked_width)
    geometry = dock.saveGeometry() if dock.isFloating() else dock.floating_geometry
    if geometry is not None:
        settings.setValue(prefix + "floating_geometry", geometry)


def assistant_icon(widget):
    """Palette-aware speech bubble, drawn with Qt; no font/asset dependency."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QIcon, QPainter, QPalette, QPen, QPixmap

    pixmap = QPixmap(20, 20)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    color = widget.palette().color(QPalette.ColorRole.ButtonText)
    painter.setPen(QPen(color, 1.5))
    painter.drawRoundedRect(2, 2, 16, 12, 3, 3)
    painter.drawLine(6, 14, 6, 18)
    painter.drawLine(6, 18, 10, 14)
    for x in (6, 10, 14):
        painter.drawPoint(x, 8)
    painter.end()
    return QIcon(pixmap)

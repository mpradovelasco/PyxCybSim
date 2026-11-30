"""Presentation shared by the Workbench's document workspaces."""


def compact_label(text, object_name):
    """Expose the full label to tooltips and accessibility at any width."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QStylePainter

    class CompactLabel(QLabel):
        def setText(self, value):  # noqa: N802
            super().setText(value)
            self.setToolTip(value)
            self.setAccessibleName(value)

        def paintEvent(self, event):  # noqa: N802
            rect = self.contentsRect()
            text = self.text().split("\n", 1)[0]
            displayed = self.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, rect.width())
            if displayed == self.text():
                super().paintEvent(event)
                return
            QFrame.paintEvent(self, event)
            painter = QStylePainter(self)
            painter.drawItemText(rect, self.alignment(), self.palette(), self.isEnabled(),
                                 displayed, QPalette.ColorRole.WindowText)

    label = CompactLabel()
    label.setObjectName(object_name)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    label.setText(text)
    return label


def workspace_view_buttons(owner, role, title):
    """Create the existing focus and presentation targets for an overflow menu."""
    from PySide6.QtWidgets import QPushButton

    entries = (
        (f"Focus {title}", "workspace_maximize", f"Give the {title} workspace more room."),
        ("Restore Split", "workspace_restore", f"Restore the layout from before focusing {title}."),
        ("Tabs", "document_mode_tabs", f"Show {title} documents as tabs."),
        ("Subwindows (MDI)", "document_mode_subwindows", f"Show {title} documents as internal subwindows."),
    )
    buttons = []
    for name, key, description in entries:
        button = QPushButton(name, owner)
        button.setObjectName(f"{role}_{key}")
        button.setToolTip(description)
        button.setAccessibleName(name)
        buttons.append(button)
    maximize, restore, tabs, mdi = buttons
    tabs.setCheckable(True)
    tabs.setChecked(True)
    mdi.setCheckable(True)
    return maximize, restore, tabs, mdi


def add_action_menu(layout, owner, object_name, groups):
    """Expose existing button callbacks and availability through a native More menu."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QMenu, QToolButton

    button = QToolButton(owner)
    button.setObjectName(object_name)
    button.setText("More")
    button.setAccessibleName("More actions")
    button.setToolTip("Show secondary actions and view controls.")
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    menu = QMenu(button)
    menu.setObjectName(f"{object_name}_menu")
    menu.setToolTipsVisible(True)
    delegates = []
    for group in groups:
        if not group:
            continue
        if delegates:
            menu.addSeparator()
        for target in group:
            target.hide()
            action = menu.addAction(target.text())
            action.setObjectName(f"menu_{target.objectName()}")
            action.setCheckable(target.isCheckable())
            action.triggered.connect(lambda _checked=False, control=target: control.click())
            delegates.append((action, target))

    def sync():
        for action, target in delegates:
            action.setEnabled(target.isEnabled())
            action.setChecked(target.isChecked())
            action.setToolTip(target.toolTip())
            action.setStatusTip(target.toolTip())

    menu.aboutToShow.connect(sync)
    sync()
    button.setMenu(menu)
    layout.addWidget(button, 0)
    return button


def describe_source_status(status):
    return {
        "source": "Source",
        "generated": "Generated",
        "stale_generated": "Stale generated",
        "detached": "Detached",
        "output": "Result",
        "external_artifact": "External",
        "unknown": "Status unknown",
    }.get(status, status)

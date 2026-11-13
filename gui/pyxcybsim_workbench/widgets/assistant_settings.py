"""Native section navigation for the Assistant settings form."""
from __future__ import annotations


def settings_section(form, title, description):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel, QSizePolicy

    heading = QLabel(title)
    heading.setTextFormat(Qt.TextFormat.PlainText)
    heading.setAccessibleName(title)
    heading.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
    heading.setContentsMargins(0, 8, 0, 0)
    heading.setWordWrap(True)
    font = heading.font()
    font.setBold(True)
    if font.pointSizeF() > 0:
        font.setPointSizeF(font.pointSizeF() + 1)
    heading.setFont(font)
    form.addRow(heading)

    summary = QLabel(description)
    summary.setTextFormat(Qt.TextFormat.PlainText)
    summary.setWordWrap(True)
    summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    form.addRow(summary)
    return heading


def settings_page(scroll):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtWidgets import QMenu, QToolButton, QVBoxLayout, QWidget

    page = QWidget()
    page.setObjectName("llm_assistant_settings")
    layout = QVBoxLayout(page)
    layout.setContentsMargins(0, 0, 0, 0)
    navigation = QToolButton()
    navigation.setObjectName("llm_settings_section_navigation")
    navigation.setText("Jump to section…")
    navigation.setAccessibleName("Jump to an Assistant settings section")
    navigation.setToolTip("Jump to a settings section. The controls stay in a single scrollable form.")
    navigation.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    menu = QMenu(navigation)

    def show_section(heading):
        contents = scroll.widget()
        contents.layout().activate()
        scroll.verticalScrollBar().setValue(heading.mapTo(contents, QPoint()).y())
        heading.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def add_section(heading):
        menu.addAction(heading.text(), lambda _checked=False, item=heading: show_section(item))

    navigation.setMenu(menu)
    layout.addWidget(navigation, alignment=Qt.AlignmentFlag.AlignLeft)
    layout.addWidget(scroll, 1)
    return page, add_section

"""Small presentation helpers for the Workbench's native Qt dialogs."""


def dialog_description(text):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel

    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


def dialog_form_row(form, label, field):
    from PySide6.QtWidgets import QLabel

    caption = QLabel(label)
    caption.setBuddy(field)
    field.setAccessibleName(label.replace("&", ""))
    form.addRow(caption, field)


def fit_dialog(dialog, width, height):
    available = dialog.screen().availableGeometry()
    dialog.resize(min(width, available.width() - 32), min(height, available.height() - 56))


def prefer_cancel(affirmative, cancel):
    affirmative.setAutoDefault(False)
    cancel.setDefault(True)


def restore_dialog_focus(target):
    from shiboken6 import isValid

    if target is not None and isValid(target) and target.isVisible() and target.isEnabled():
        target.window().activateWindow()
        target.setFocus()


def exec_dialog(dialog):
    from PySide6.QtWidgets import QApplication

    origin = QApplication.focusWidget()
    result = dialog.exec()
    restore_dialog_focus(origin)
    return result

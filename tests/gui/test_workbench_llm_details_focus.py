"""Strict Request details focus restoration, independent of preparation or provider calls."""
import pytest
from test_workbench_llm_attachment_recovery import case as case
from test_workbench_llm_attachment_recovery import click
from test_workbench_llm_attachment_recovery import no_network as no_network
from test_workbench_llm_attachment_recovery import qt as qt
from test_workbench_llm_execution import until

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("floating", [True, False])
@pytest.mark.parametrize("closing", ["escape", "close_button", "window_close"])
def test_request_details_close_restores_actual_trigger_focus(case, qt, floating, closing):
    from PySide6.QtCore import QCoreApplication, QEvent, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialog, QDialogButtonBox

    window, ui, _, calls = case
    window._assistant_dock.setFloating(floating)
    qt.processEvents()
    ui.question.setPlainText("Keep this draft and selected context")
    before = (ui.conversation, ui._attachments, ui.prepared)
    for _ in range(2):
        click(ui.request_details_button)
        dialog = ui.request_details_dialog
        assert dialog is not None and dialog.isVisible()
        # open() is asynchronous: route keyboard input only once the modal owns it.
        until(qt, lambda dialog=dialog: qt.activeModalWidget() is dialog and dialog.isActiveWindow())
        if closing == "escape":
            QTest.keyClick(dialog, Qt.Key.Key_Escape)
        elif closing == "close_button":
            box = dialog.findChild(QDialogButtonBox)
            click(box.button(QDialogButtonBox.StandardButton.Close))
        else:
            dialog.close()
        qt.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        until(qt, lambda: ui.request_details_dialog is None and ui.request_details_button.hasFocus())
        assert not ui.findChildren(QDialog)
        assert ui.window().focusWidget() is ui.request_details_button
        assert ui.request_details_button.hasFocus()
        assert ui.request_details_body.parentWidget() is ui
        assert not ui.request_details_body.isVisible()
        assert ui.question.toPlainText() == "Keep this draft and selected context"
        assert (ui.conversation, ui._attachments, ui.prepared) == before
        assert not calls
    ui.profile.setFocus()
    QTest.keyClick(ui.profile, Qt.Key.Key_Tab)
    assert ui.focusWidget() is not None and not ui.profile.hasFocus()


def test_background_details_close_does_not_steal_another_window_focus(case, qt):
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget

    _, ui, _, calls = case
    click(ui.request_details_button)
    dialog = ui.request_details_dialog
    until(qt, lambda: qt.activeModalWidget() is dialog and dialog.isActiveWindow())
    foreign = QWidget()
    layout = QVBoxLayout(foreign)
    entry = QLineEdit()
    layout.addWidget(entry)
    try:
        foreign.show()
        foreign.activateWindow()
        entry.setFocus()
        until(qt, lambda: entry.hasFocus())
        dialog.reject()
        until(qt, lambda: ui.request_details_dialog is None)
        QTest.qWait(20)
        assert entry.hasFocus() and qt.activeWindow() is foreign
        assert ui.window().focusWidget() is ui.request_details_button
        assert not calls
    finally:
        foreign.close()
        qt.processEvents()


def test_advanced_summary_starts_below_toggle_and_inside_viewport(case, qt):
    from PySide6.QtWidgets import QScrollArea

    _, ui, _, calls = case
    click(ui.request_details_button)
    dialog = ui.request_details_dialog
    try:
        dialog.resize(340, 260)
        click(ui.request_advanced_toggle)
        qt.processEvents()
        summary = ui.request_context_summary
        viewport = dialog.findChild(QScrollArea).viewport()
        top = summary.mapTo(viewport, summary.rect().topLeft()).y()
        toggle_bottom = ui.request_advanced_toggle.mapTo(viewport,
            ui.request_advanced_toggle.rect().bottomLeft()).y()
        assert 0 <= top < viewport.height() - summary.fontMetrics().lineSpacing()
        assert top > toggle_bottom
        assert summary.height() >= summary.heightForWidth(summary.width())
        assert not calls
    finally:
        dialog.close()

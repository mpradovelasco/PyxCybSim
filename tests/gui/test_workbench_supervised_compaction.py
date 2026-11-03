"""Synthetic supervised summary through the existing Qt coordinator."""
import pytest

from tests.gui.test_workbench_llm_attachment_recovery import case as case
from tests.gui.test_workbench_llm_execution import setup, until, widget
from tests.gui.test_workbench_llm_profile_editor import no_network as no_network
from tests.gui.test_workbench_sources_ux1 import qt as qt
from tests.test_llm_history import adaptive_exchange

pytestmark = pytest.mark.sandbox


def populate(ui, count=14):
    for _ in range(count):
        ui.conversation = adaptive_exchange(ui.conversation)
    ui.refresh_session_selector()
    ui.update_context_status()


def test_legacy_advice_relegated_and_manual_review_remains_advanced(qt, tmp_path, monkeypatch):
    from core.llm import compaction
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    panel.show()
    try:
        assert ui.compaction_notice.isHidden()
        populate(ui)
        assert ui.compaction_notice.isHidden()
        assert ui.compact_now_button.text() == "Compact now"
        assert ui.history_auto_compact.isHidden()
        monkeypatch.setattr(compaction, "detect", lambda *a, **k: pytest.fail("repeated detection"))
        for _ in range(10):
            ui.update_compaction_advice()
        ui.dismiss_compaction_advice()
        assert ui.compaction_notice.isHidden()
        ui.review_automatic_compaction()
        dialog = ui.auto_compaction_dialog
        assert dialog.original and not calls
        assert "omitted_turns" in dialog.exact.toPlainText()
        dialog.reject()
    finally:
        panel.close()


def test_prepare_and_authorize_separate_summary(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        populate(ui)
        original = ui.conversation.revision
        ui.review_automatic_compaction()
        dialog = ui.auto_compaction_dialog
        assert dialog.original and not dialog.generate.isEnabled()
        dialog.prepare.click()
        until(qt, lambda: ui._job is None)
        assert dialog.prepared is not None, ui.status.text()
        assert not calls and not ui._compactions and not ui._compaction_selection
        assert dialog.exact.toPlainText().startswith(dialog.prepared.preview.serialized_messages)
        dialog.generate.click()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1 and ui.conversation.revision == original
        assert not ui._compaction_selection
        review = ui.generated_compaction_dialog
        assert not ui._compactions and not review.keep.isEnabled()
        original_text = review.record.generation.original_text
        review.reviewed.setChecked(True)
        review.text.setPlainText("Edited with explicit uncertainty; synthetic summary.")
        assert not review.reviewed.isChecked() and not review.keep.isEnabled()
        review.reviewed.setChecked(True)
        review.keep.click()
        assert len(ui._compactions) == 1 and not ui._compaction_selection
        record = ui._compactions[0]
        assert record.reviewed_at and record.generation.original_text == original_text
        ui._compaction_selection = (record,)
        ui.show_generated_review(record, existing=True)
        review = ui.generated_compaction_dialog
        review.text.setPlainText("A further edit revokes previous acceptance.")
        assert ui._compactions[0].reviewed_at is None and not ui._compaction_selection
        review.reject()
    finally:
        panel.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_native_summary_review(case, qt, tmp_path, theme, floating):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest
    window, ui, adapter, calls = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    window._assistant_dock.setFloating(floating)
    populate(ui)
    ui.review_automatic_compaction()
    dialog = ui.auto_compaction_dialog
    dialog.prepare.click()
    until(qt, lambda: ui._job is None)
    dialog.generate.click()
    assert not calls and dialog.prepared is not None
    dialog.remote.setChecked(True)
    dialog.generate.click()
    until(qt, lambda: ui._job is None)
    review = ui.generated_compaction_dialog
    review.activateWindow()
    review.text.setFocus()
    qt.processEvents()
    from PySide6.QtGui import QPalette
    foreground = review.reviewed.palette().color(QPalette.ColorRole.WindowText)
    background = review.text.palette().color(QPalette.ColorRole.Base)
    assert abs(foreground.lightness() - background.lightness()) > 90
    QTest.keyClick(review.text, Qt.Key.Key_F1)
    assert "Compaction" in review.workflow_help.help_text.toPlainText()
    review.workflow_help.close()
    path = tmp_path / f"summary-{theme}-{floating}-{qt.platformName()}.png"
    assert review.grab().save(str(path))
    print(f"SUMMARY_CAPTURE={path}; QPA={qt.platformName()}; DPR={review.devicePixelRatioF()}")
    review.reviewed.setChecked(True)
    review.keep.click()
    assert len(ui._compactions) == 1 and not ui._compaction_selection and len(calls) == 1


def test_model_change_expires_summary_authorization(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        populate(ui)
        ui.review_automatic_compaction()
        dialog = ui.auto_compaction_dialog
        dialog.prepare.click()
        until(qt, lambda: ui._job is None)
        ui.model.setEditText("different-model")
        dialog.generate.click()
        assert dialog.prepared is None and not calls
        assert "changed" in dialog.feedback.text()
        dialog.reject()
    finally:
        panel.close()

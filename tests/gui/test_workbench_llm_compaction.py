"""Native-capable manual History dialogs, exact Preview and one-question reuse."""
import json
from dataclasses import replace

import pytest
from test_workbench_llm_attachment_recovery import accept, send_to_consent
from test_workbench_llm_attachment_recovery import case as case
from test_workbench_llm_attachment_recovery import no_network as no_network
from test_workbench_sources_ux1 import qt as qt

from core.llm import compaction
from gui.pyxcybsim_workbench.viewmodels.llm_assist import HistorySelection
from tests.test_llm_history import adaptive_exchange

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("method", [0, 1])
def test_local_manual_review_select_send_and_no_future_reuse(case, qt, monkeypatch, method):
    from PySide6.QtWidgets import QInputDialog, QPushButton
    _, ui, adapter, calls = case
    ui.conversation = adaptive_exchange(ui.conversation)
    original = ui.conversation
    ui.refresh_session_selector()
    ui.show_history_selection(original)
    dialog = ui.history_selection_dialog
    dialog.turns.setCurrentRow(0)
    next(b for b in dialog.findChildren(QPushButton) if b.text() == "Add whole message").click()
    assert len(ui._history_selection) == 1 and not calls
    dialog.accept()
    qt.processEvents()
    ui.create_manual_compaction()
    editor = ui.compaction_dialog
    editor.method.setCurrentIndex(method)
    if method:
        editor.synthesis.setPlainText("My user-authored synthesis, scientific validity unknown.")
    assert not editor.store.isEnabled() and not ui._compactions
    assert editor.record.reviewed_at is None
    editor.reviewed.setChecked(True)
    exact = editor.exact.toPlainText()
    assert editor.record.reviewed_at is not None
    editor.store.click()
    qt.processEvents()
    assert len(ui._compactions) == 1 and not ui._compaction_selection and not calls
    record = ui._compactions[0]
    assert exact == compaction.rendered_text(record) and ui.conversation == original
    # Retain the originating RAM conversation, then explicitly use its derivation in another.
    assert ui.clear_session()
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **k: (a[3][0], True))
    ui.review_manual_compaction()
    review = ui.compaction_dialog
    next(b for b in review.findChildren(QPushButton) if b.text().startswith("Select for")).click()
    qt.processEvents()
    assert ui._compaction_selection == (record,) and not calls
    ui.question.setPlainText("Use this reviewed derived History")
    send_to_consent(qt, ui)
    assert ui.prepared is not None, ui.notice.text()
    preview = ui.prepared.preview.serialized_messages
    assert compaction.rendered_text(record) in json.loads(json.loads(preview)["user"])["context"][0]["text"]
    accept(qt, ui)
    assert calls[-1][1]["user"] == json.loads(preview)["user"]
    assert not ui._compaction_selection
    ui.question.setPlainText("Next question needs fresh consent")
    send_to_consent(qt, ui)
    assert len(calls) == 1 and ui._consent_prepared is not None
    assert not any(x.handle.startswith("compaction:") for x in ui.prepared.shared.supplied_context)
    ui.cancel()
    ui._session_history_owner.publish(())
    ui.review_manual_compaction()
    review = ui.compaction_dialog
    assert not next(b for b in review.findChildren(QPushButton) if b.text().startswith("Select for")).isEnabled()
    review.reject()


def test_exact_highlight_unicode_excerpt_and_synthesis_edit_revokes_review(case, qt):
    from PySide6.QtGui import QTextCursor
    from PySide6.QtWidgets import QPushButton
    _, ui, _, calls = case
    original = adaptive_exchange(ui.conversation)
    text = "\ufeffα😀\r\nexact original text"
    ui.conversation = replace(original, turns=(replace(original.turns[0], text=text), original.turns[1]))
    ui.refresh_session_selector()
    ui.show_history_selection(ui.conversation)
    dialog = ui.history_selection_dialog
    cursor = dialog.original.textCursor()
    cursor.setPosition(1)
    cursor.setPosition(4, QTextCursor.MoveMode.KeepAnchor)  # α and non-BMP 😀
    dialog.original.setTextCursor(cursor)
    next(b for b in dialog.findChildren(QPushButton) if b.text() == "Add highlighted excerpt").click()
    assert ui._history_selection == (HistorySelection(ui.conversation, ui.conversation.turns[0].turn_id, 1, 3),)
    dialog.accept()
    ui.create_manual_compaction()
    editor = ui.compaction_dialog
    editor.method.setCurrentIndex(1)
    editor.synthesis.setPlainText("First synthesis")
    editor.reviewed.setChecked(True)
    assert editor.store.isEnabled()
    editor.synthesis.setPlainText("Changed synthesis")
    assert not editor.reviewed.isChecked() and not editor.store.isEnabled()
    editor.reject()
    assert not ui._compactions and not calls


def test_selection_clear_expires_preview_and_closing_original_blocks_compaction(case, qt):
    _, ui, _, calls = case
    ui.conversation = adaptive_exchange(ui.conversation)
    original = ui.conversation
    ui.refresh_session_selector()
    selected = HistorySelection(original, original.turns[0].turn_id, 0, len(original.turns[0].text))
    record = compaction.review(compaction.create((selected,)))
    ui.clear_session()
    target = ui.conversation.conversation_id
    ui._compactions = (record,)
    ui._compaction_selection = (record,)
    ui.question.setPlainText("Review one selected compaction")
    send_to_consent(qt, ui)
    assert ui.prepared is not None
    old = ui._consent_prepared
    ui.clear_history_context()
    assert ui.prepared is None and ui._consent_prepared is None and old is not None
    ui.accept_remote()
    assert not calls
    ui.switch_session(ui.session_selector.findData(original.conversation_id))
    ui.close_session(confirmed=True)
    assert ui.conversation.conversation_id == target
    with pytest.raises(compaction.CompactionError, match="original_unavailable"):
        compaction.supplied(record, ui.backend().resolve_history_reference)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_native_capable_compaction_review_palette_and_keyboard(case, qt, theme):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction, QPalette
    from PySide6.QtTest import QTest
    window, ui, _, _ = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    ui.conversation = adaptive_exchange(ui.conversation)
    ui.refresh_session_selector()
    turn = ui.conversation.turns[0]
    ui._history_selection = (HistorySelection(ui.conversation, turn.turn_id, 0, len(turn.text)),)
    ui.create_manual_compaction()
    dialog = ui.compaction_dialog
    qt.processEvents()
    reference = dialog.exact.palette().color(QPalette.ColorRole.Text)
    color = dialog.reviewed.palette().color(QPalette.ColorRole.WindowText)
    assert color == reference
    dialog.reviewed.setFocus()
    QTest.keyClick(dialog.reviewed, Qt.Key.Key_Space)
    assert dialog.store.isEnabled()
    QTest.keyClick(dialog.reviewed, Qt.Key.Key_Tab)
    assert dialog.focusWidget() is not None
    dialog.reject()

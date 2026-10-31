"""RDX-5 RAM sessions, isolated synthetic providers and native-capable Qt."""
import threading

import pytest
from test_workbench_llm_attachment_recovery import case as case
from test_workbench_llm_attachment_recovery import no_network as no_network
from test_workbench_llm_attachment_recovery import send_to_consent
from test_workbench_llm_continuity import complete
from test_workbench_llm_execution import until
from test_workbench_sources_ux1 import qt as qt

from gui.pyxcybsim_workbench.widgets.assistant_sessions import MAX_SESSIONS

pytestmark = pytest.mark.sandbox


def switch(ui, key):
    ui.switch_session(ui.session_selector.findData(key))


def test_three_unsaved_sessions_keep_drafts_answers_and_private_memory(case, qt):
    _, ui, adapter, calls = case
    first = ui.conversation.conversation_id
    owner = ui._memory_owner
    complete(qt, ui, "First question")
    answer = ui.result.toPlainText()
    turns = ui.conversation.turns
    ui.question.setPlainText("First next draft")
    ui.context.setPlainText("First explicit context")
    assert ui.clear_session()
    second = ui.conversation.conversation_id
    assert not ui.context.toPlainText() and not ui.result.toPlainText()
    ui.question.setPlainText("Second draft")
    assert ui.clear_session()
    third = ui.conversation.conversation_id
    ui.question.setPlainText("Third draft")
    for key, draft in ((first, "First next draft"), (second, "Second draft"), (third, "Third draft"), (first, "First next draft")):
        switch(ui, key)
        assert ui.conversation.conversation_id == key
        assert ui.question.toPlainText() == draft
        assert ui.prepared is ui._consent_prepared is None and not ui.egress.isChecked()
    assert ui.conversation.turns == turns and ui.result.toPlainText() == answer
    assert ui.context.toPlainText() == "First explicit context" and ui._memory_owner is owner
    assert len(calls) == 1 and not adapter.service.state.history_policy(adapter.project)["enabled"]
    assert not (adapter.service.state.locations.user / "history").exists()


def test_busy_switch_requires_explicit_cancel_and_late_delivery_cannot_cross(case, qt):
    _, ui, _, calls = case
    first = ui.conversation.conversation_id
    assert ui.clear_session()
    second = ui.conversation.conversation_id
    ui.question.setPlainText("Pending consent")
    send_to_consent(qt, ui)
    preview = ui.prepared
    switch(ui, first)
    assert ui.conversation.conversation_id == second and ui.prepared is preview
    ui.cancel()
    switch(ui, first)
    assert ui.conversation.conversation_id == first and ui.prepared is None
    ui.accept_remote()
    assert not calls
    gate = threading.Event()
    ui.start_job("local", lambda token: (gate.wait(2), "obsolete"), lambda value: pytest.fail("late delivery"))
    assert not ui.clear_session()
    ui.cancel()
    assert ui.clear_session()
    gate.set()
    qt.processEvents()
    assert not ui.conversation.turns


def test_session_limit_close_confirmation_and_cleanup(case, qt, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    _, ui, _, _ = case
    first = ui.conversation.conversation_id
    ui.question.setPlainText("Keep me")
    for _ in range(MAX_SESSIONS - 1):
        assert ui.clear_session()
    assert not ui.clear_session() and len(ui._sessions) == MAX_SESSIONS
    switch(ui, first)
    monkeypatch.setattr(QMessageBox, "exec", lambda *a: QMessageBox.StandardButton.Cancel)
    assert not ui.close_session() and ui.question.toPlainText() == "Keep me"
    monkeypatch.setattr(QMessageBox, "exec", lambda *a: QMessageBox.StandardButton.Discard)
    assert ui.close_session() and first not in ui._sessions
    assert len(ui._sessions) == MAX_SESSIONS - 1
    until(qt, lambda: ui._job is None)


def test_residence_limit_preserves_current_work_and_allows_close(case, monkeypatch):
    from gui.pyxcybsim_workbench.widgets import assistant_sessions
    _, ui, _, _ = case
    ui.question.setPlainText("preserved")
    monkeypatch.setattr(assistant_sessions, "MAX_RESIDENT_BYTES", 1)
    assert not ui.clear_session() and ui.question.toPlainText() == "preserved"
    assert ui.close_session(confirmed=True) and not ui.question.toPlainText()

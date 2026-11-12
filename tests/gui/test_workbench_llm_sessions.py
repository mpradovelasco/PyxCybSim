"""RDX-5 RAM sessions, isolated synthetic providers and native-capable Qt."""
import threading
from dataclasses import replace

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


def test_context_only_close_warns_and_configuration_identity_survives_reordering(case, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    _, ui, _, calls = case
    first = ui.conversation.conversation_id
    ui.context.setPlainText("Unsaved explicit context without turns or composer text")
    monkeypatch.setattr(QMessageBox, "exec", lambda *a: QMessageBox.StandardButton.Cancel)
    assert not ui.close_session() and ui.conversation.conversation_id == first
    ui.profile.addItems(("missing-profile-a", "missing-profile-b"))
    ui.profile.setCurrentText("missing-profile-b")
    ui.clear_session()
    ui.profile.removeItem(ui.profile.findText("missing-profile-a"))
    switch(ui, first)
    assert ui.profile.currentText() == "missing-profile-b"
    assert ui.context.toPlainText().startswith("Unsaved explicit context")
    assert len({ui.session_selector.itemText(i) for i in range(ui.session_selector.count())}) == 2
    assert not calls


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_native_capable_session_keyboard_theme_focus_and_dock(case, qt, tmp_path, theme, floating):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction, QPalette
    from PySide6.QtTest import QTest

    from gui.pyxcybsim_workbench.viewmodels.llm_assist import ConversationWrites

    window, ui, _, calls = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    dock = window._assistant_dock
    dock.setFloating(floating)
    if floating:
        dock.resize(480, 740)
    first = ui.conversation.conversation_id
    long_title = "Saved " + "public research and scientific context " * 4
    ui.conversation = replace(ui.conversation, title=long_title)
    ui._history_writes = ConversationWrites(ui.conversation)
    ui.question.setPlainText("First keyboard draft")
    ui.clear_session()
    assert "unsaved" in ui.session_selector.currentText()
    ui.question.setPlainText("Second keyboard draft")
    ui.session_selector.setFocus()
    QTest.keyClick(ui.session_selector, Qt.Key.Key_Up)
    qt.processEvents()
    assert ui.conversation.conversation_id == first and ui.question.toPlainText() == "First keyboard draft"
    assert "saved · " + long_title in ui.session_selector.currentText()
    assert long_title in ui.session_selector.accessibleName()
    assert long_title in ui.session_selector.toolTip()
    assert ui.session_selector.isVisible() and ui.session_selector.focusPolicy() != Qt.FocusPolicy.NoFocus
    assert ui.session_selector.width() >= 80
    assert ui.session_selector.visibleRegion().boundingRect().width() >= 80
    ui.question.setFocus()
    QTest.keyClick(ui.question, Qt.Key.Key_Tab)
    assert ui.focusWidget() is not None
    color = ui.question.palette().color(QPalette.ColorRole.Text)
    assert color.lightness() > 160 if theme == "dark" else color.lightness() < 100
    assert ui.session.viewport().height() >= 120
    capture = tmp_path / f"rdx5-sessions-{theme}-{floating}-{qt.platformName()}.png"
    assert ui.grab().save(str(capture))
    print(f"RDX5_NATIVE qpa={qt.platformName()} theme={theme} floating={floating} capture={capture}")
    assert not calls and not ui.timer.isActive()


def test_sources_and_attachment_snapshots_belong_to_their_session(case, qt, monkeypatch):
    from test_workbench_llm_attachment_recovery import attach
    from test_workbench_source_context import write_source
    from test_workbench_sources_ux1 import choose
    _, ui, adapter, calls = case
    first = ui.conversation.conversation_id
    write_source(adapter, body="# exact original source\n")
    ui.sources_page.set_discovery(adapter.discover_sources())
    choose(ui.sources_page, "core/main.py")
    ui.consult_project_sources()
    until(qt, lambda: ui._job is None)
    path = adapter.project / "attachment.txt"
    path.write_text("Exact attachment α", encoding="utf-8")
    attach(qt, monkeypatch, ui, (path,))
    source_snapshot = ui.sources_page.session_snapshot()
    attachments = ui._attachments
    ui.clear_session()
    assert not ui._attachments and ui.sources_page.discovery is None
    switch(ui, first)
    assert ui._attachments == attachments
    assert ui.sources_page.session_snapshot() == source_snapshot
    assert not calls


def test_rejected_attachment_recovery_survives_three_conversations(case, qt, monkeypatch):
    from test_workbench_llm_attachment_recovery import attach, click
    _, ui, adapter, calls = case
    rejected = adapter.project / "rejected.txt"
    accepted = adapter.project / "accepted.txt"
    rejected.write_text("x" * 96001, encoding="utf-8")
    accepted.write_text("Keep this exact selected attachment.", encoding="utf-8")
    first = ui.conversation.conversation_id
    ui.question.setPlainText("First draft with a rejected attachment")
    policy = ui.budget_policy()
    attach(qt, monkeypatch, ui, (rejected, accepted))
    rejections = dict(ui._attachment_rejections)
    selections = ui._attachments
    assert len(rejections) == len(selections) == 1
    assert ui._context_rejection and ui.notice.isVisible()
    assert ui.dismiss_context_button.text() == "Continue without rejected attachment"
    assert ui.dismiss_context_button.isVisible() and ui.dismiss_context_button.isEnabled()
    send_to_consent(qt, ui)
    assert ui.prepared is ui._consent_prepared is None and not calls
    assert ui.clear_session()
    second = ui.conversation.conversation_id
    ui.question.setPlainText("Second independent draft")
    ui.context.setPlainText("Second private context")
    ui.notice.setText("Second retained diagnostic")
    ui.notice.show()
    assert ui.clear_session()
    third = ui.conversation.conversation_id
    ui.question.setPlainText("Third independent draft")
    switch(ui, first)
    qt.processEvents()
    assert len(ui._sessions) == 3 and ui._attachment_rejections == rejections and ui._attachments == selections
    assert ui.question.toPlainText() == "First draft with a rejected attachment" and not ui.context.toPlainText()
    assert ui.budget_policy() == policy and ui._context_rejection
    assert ui.notice.isVisible() and "rejected.txt" in ui.notice.text()
    assert ui.dismiss_context_button.isVisible() and ui.dismiss_context_button.isEnabled()
    assert ui.dismiss_context_button.visibleRegion().boundingRect().width() > 0
    send_to_consent(qt, ui)
    assert ui.prepared is ui._consent_prepared is None and not calls
    assert ui._attachment_rejections == rejections and not ui.egress.isChecked()
    click(ui.dismiss_context_button)  # Only this deliberate omission resolves the rejection.
    assert not ui._context_rejection and not ui._attachment_rejections
    assert ui._attachments == selections and not ui.dismiss_context_button.isVisible()
    send_to_consent(qt, ui)
    assert ui.prepared is ui._consent_prepared and ui.prepared is not None
    assert [item.text for item in ui.prepared.inputs.attachments] == [accepted.read_text(encoding="utf-8")]
    assert not calls and not ui.egress.isChecked()  # Preparation still grants no remote authorization.
    ui.cancel()
    for key, draft, context in ((second, "Second independent draft", "Second private context"),
                                (third, "Third independent draft", "")):
        switch(ui, key)
        assert ui.question.toPlainText() == draft and ui.context.toPlainText() == context
        assert not ui._attachments and not ui._attachment_rejections and not ui._context_rejection
        assert ui.prepared is ui._consent_prepared is None and not ui.dismiss_context_button.isVisible()
        if key == second:
            assert ui.notice.text() == "Second retained diagnostic" and ui.notice.isVisible()
    assert not calls

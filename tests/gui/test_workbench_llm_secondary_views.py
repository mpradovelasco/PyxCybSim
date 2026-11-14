"""Secondary navigation over the single shared request/history authority."""
import json
import os
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Event
from uuid import uuid4
from xml.etree import ElementTree

import pytest

from core.llm import contracts as c
from core.llm.providers.base import LLMResponse
from core.llm.state import Conversation, HistoryTurn, StateError
from tests.gui.test_workbench_llm_execution import (  # noqa: F401
    FakeProvider,
    qt,
    setup,
    until,
    widget,
)

pytestmark = pytest.mark.sandbox


def record(project, title="Synthetic conversation"):
    return replace(Conversation.new(project, title), turns=(
        HistoryTurn(str(uuid4()), "request", "user", "Synthetic question", "completed"),
        HistoryTurn(str(uuid4()), "request", "assistant", "Synthetic answer", "completed")))


def saving(adapter):
    state = adapter.service.state
    state.migrate(c.StateOwner.USER, target_version=3)
    state.configure_history(adapter.project, enabled=True)
    return state


def history_fixture(tmp_path, *, project=True):
    calls = []
    dialogues = {}
    class Answers(FakeProvider):
        def generate(self, **kwargs):
            payload = json.loads(kwargs["user"])
            identity = payload["task"]["conversation"]["conversation_id"]
            expected = dialogues.get(identity, [])
            assert [(item["role"], item["text"]) for item in payload["context"]] == expected
            calls.append(payload["question"])
            answer = payload["question"].replace("Question", "Answer")
            dialogues[identity] = [*expected, ("user", payload["question"]), ("assistant", answer)]
            return LLMResponse(answer, kwargs["model"], {})
    adapter, _ = setup(tmp_path, persistent=True, project=project,
        factory=lambda route: Answers(route, calls))
    profile, _ = adapter.service.state.selected_profile()
    adapter.service.state.put(replace(profile, profile_id="blocked", persistent_payloads=False))
    return adapter, calls


def history_exchange(app, ui, question):
    count = len(ui.conversation.turns)
    ui.question.setPlainText(question)
    ui.chat_send()
    until(app, lambda: len(ui.conversation.turns) == count + 2 and not ui.property("execution_active"))
    assert "completed" in ui.status.text()


@pytest.mark.parametrize("project", [True, False])
@pytest.mark.parametrize("enable_first", [True, False])
def test_history_four_turn_save_list_open_fidelity(qt, tmp_path, monkeypatch, project, enable_first):  # noqa: F811
    from PySide6.QtWidgets import QMessageBox
    adapter, calls = history_fixture(tmp_path, project=project)
    panel = widget(adapter)
    ui = panel.execution
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    try:
        if enable_first:
            ui.enable_history()
            until(qt, lambda: not ui.property("execution_active"))
        for question in ("Question one", "Question two"):
            history_exchange(qt, ui, question)
        active = ui.conversation
        assert [t.text for t in active.turns] == ["Question one", "Answer one", "Question two", "Answer two"]
        assert len({t.turn_id for t in active.turns}) == 4
        assert len({t.request_id for t in active.turns}) == 2
        if not enable_first:
            assert not adapter.service.state.list_conversations(adapter.project)[0]
            ui.enable_history()
            until(qt, lambda: not ui.property("execution_active"))
        ui.save_history()
        until(qt, lambda: not ui.property("execution_active"))
        saved = adapter.service.state.read_conversation(adapter.project, active.conversation_id)
        assert saved == active and ui._saved_revision == saved.revision
        assert tuple(r.conversation_id for r in ui._history_records) == (saved.conversation_id,)
        assert "4 messages" in ui.history_list.item(0).text()
        assert "Open shows all questions and answers" in ui.history_info.text()
        assert "active: 4 messages · last committed: 4 messages" in ui.current_history_text()
        assert ui.history_save.isEnabled() and "saved locally" in ui.privacy_status.text()
        ui.history_list.setCurrentRow(0)
        ui.open_conversation()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.conversation == saved
        assert [t.identity for t in ui.session.model.turns] == [t.turn_id for t in saved.turns]
        assert [t.markdown for t in ui.session.model.turns] == [t.text for t in saved.turns]
        assert not ui._history_selection and ui.prepared is None and not ui.egress.isChecked()
        assert calls == ["Question one", "Question two"]
    finally:
        panel.close()


@pytest.mark.parametrize("blocker,label", [("user", "USER privacy policy"),
    ("project", "PROJECT privacy policy"), ("profile", "selected profile")])
def test_history_enabled_but_blocked_explains_effective_policy(qt, tmp_path, monkeypatch, blocker, label):  # noqa: F811
    from PySide6.QtWidgets import QMessageBox
    adapter, calls = history_fixture(tmp_path)
    state = adapter.service.state
    if blocker != "profile":
        owner = c.StateOwner.USER if blocker == "user" else c.StateOwner.PROJECT
        data = state.read(owner)
        data["privacy" if blocker == "user" else "context_policy"]["persistent_payloads"] = False
        state.save(owner, data)
    panel = widget(adapter)
    ui = panel.execution
    if blocker == "profile":
        ui.profile.setCurrentText("blocked")
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    try:
        history_exchange(qt, ui, "Question one")
        active = ui.conversation
        ui.enable_history()
        until(qt, lambda: not ui.property("execution_active"))
        assert not state.history_policy(adapter.project)["enabled"]
        assert label in ui.privacy_status.text() and "disabled" in ui.privacy_status.text()
        assert ui.privacy_status.text() == ui.history_saving_status.text()
        assert not ui.history_save.isEnabled()
        assert "Local history operation failed" not in ui.privacy_status.text()
        assert "Configure local content storage" in ui.status.text()
        assert "no successful answer" not in ui.notice.text()
        assert ui.conversation == active and not state.list_conversations(adapter.project)[0]
        assert calls == ["Question one"]
    finally:
        panel.close()


def test_history_profile_switch_and_unsaved_revision_counts(qt, tmp_path):  # noqa: F811
    adapter, calls = history_fixture(tmp_path)
    state = saving(adapter)
    panel = widget(adapter)
    ui = panel.execution
    try:
        for question in ("Question one", "Question two"):
            history_exchange(qt, ui, question)
        ui.save_history()
        until(qt, lambda: not ui.property("execution_active"))
        saved = ui._history_writes.committed
        assert len(saved.turns) == 4
        ui.profile.setCurrentText("blocked")
        assert not ui.history_save.isEnabled() and "selected profile" in ui.privacy_status.text()
        history_exchange(qt, ui, "Question three")
        ui.navigate(4)
        until(qt, lambda: not ui.property("execution_active"))
        assert "has unsaved changes · active: 6 messages · last committed: 4 messages" in ui.history_current.text()
        assert "4 messages" in ui.history_list.item(0).text()
        assert state.read_conversation(adapter.project, saved.conversation_id) == saved
        ui.profile.setCurrentText("fixture")
        assert ui.history_save.isEnabled() and "Content persistence permitted" in ui.privacy_status.text()
        ui.save_history()
        until(qt, lambda: not ui.property("execution_active"))
        assert "active: 6 messages · last committed: 6 messages" in ui.history_current.text()
        assert "has unsaved" not in ui.history_current.text()
        assert len(state.read_conversation(adapter.project, saved.conversation_id).turns) == 6
        assert ui.history_list.count() == 1 and "6 messages" in ui.history_list.item(0).text()
        assert len(calls) == 3
    finally:
        panel.close()


@pytest.mark.parametrize("failure", ["history_quota_exceeded", "history_revision_conflict", "state_storage_unavailable"])
def test_history_write_failure_is_local_and_recovery_preserves_other_notice(qt, tmp_path, monkeypatch, failure):  # noqa: F811
    adapter, calls = history_fixture(tmp_path)
    state = saving(adapter)
    panel = widget(adapter)
    ui = panel.execution
    ui.conversation = record(adapter.project)
    original = state.save_conversation
    def reject(*args, **kwargs):
        raise StateError(failure)
    try:
        ui.show_error("explicit_context_budget_exceeded")
        notice = ui.notice.text()
        monkeypatch.setattr(state, "save_conversation", reject)
        ui.save_history()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.history_save.isEnabled()  # Permission differs from storage success.
        assert "Local history operation failed" in ui.privacy_status.text()
        assert "Content persistence permitted" in ui.privacy_status.text()
        assert ui.notice.text() == notice and not state.list_conversations(adapter.project)[0]
        monkeypatch.setattr(state, "save_conversation", original)
        ui.save_history()
        until(qt, lambda: not ui.property("execution_active"))
        assert "operation failed" not in ui.privacy_status.text()
        assert "saved locally" in ui.privacy_status.text() and ui.notice.text() == notice
        assert state.read_conversation(adapter.project, ui.conversation.conversation_id) == ui.conversation
        assert not calls
    finally:
        panel.close()


def test_history_invalid_profile_is_unknown_not_payload_denial(qt, tmp_path):  # noqa: F811
    adapter, calls = setup(tmp_path, persistent=True, remote=True)
    state = saving(adapter)
    user = state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = False
    state.save(c.StateOwner.USER, user)
    user["compaction_policy_revision"] = user.get("compaction_policy_revision", 0) + 1
    panel = widget(adapter)
    try:
        ui = panel.execution
        ui.navigate(1)
        assert "could not be resolved or validated" in ui.privacy_status.text()
        assert "Content persistence blocked" not in ui.privacy_status.text()
        assert not ui.history_save.isEnabled() and not calls
        assert state.read(c.StateOwner.USER) == user
    finally:
        panel.close()


def test_history_receipt_with_undelivered_turns_qualifies_relationship(qt, tmp_path):  # noqa: F811
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import ConversationWrites
    adapter, _ = setup(tmp_path)
    panel = widget(adapter)
    try:
        ui = panel.execution
        committed = record(adapter.project)
        ui.conversation = replace(committed, turns=committed.turns[:1])
        ui._history_writes = ConversationWrites(committed)
        text = ui.current_history_text()
        assert "active and last committed versions differ" in text
        assert "active: 1 messages · last committed: 2 messages" in text
        assert "saved locally" not in text
    finally:
        panel.close()


@pytest.mark.parametrize("failure", ["policy", "quota", "revision", "missing-profile"])
def test_history_authority_rechecked_at_write(qt, tmp_path, failure):  # noqa: F811
    adapter, calls = history_fixture(tmp_path)
    state = saving(adapter)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.conversation = record(adapter.project)
        ui.save_history()
        until(qt, lambda: not ui.property("execution_active"))
        committed = ui._history_writes.committed
        assert ui.history_save.isEnabled()
        if failure == "policy":
            user = state.read(c.StateOwner.USER)
            user["privacy"]["persistent_payloads"] = False
            state.save(c.StateOwner.USER, user)
        elif failure == "missing-profile":
            user = state.read(c.StateOwner.USER)
            user["defaults"]["profile"] = "absent"
            state.save(c.StateOwner.USER, user)
        elif failure == "quota":
            limits = {**state.history_policy(adapter.project)["limits"], "record_bytes": 1}
            state.configure_history(adapter.project, enabled=True, limits=limits)
        else:
            other = replace(committed, title="Legitimate external update")
            state.save_conversation(other, expected_revision=committed.revision)
        ui.save_history()  # Previously eligible GUI state is never write authority.
        until(qt, lambda: not ui.property("execution_active"))
        assert "operation failed" in ui.history_saving_status.text()
        assert ui._history_writes.committed == committed and ui.conversation == committed
        disk = state.read_conversation(adapter.project, committed.conversation_id)
        assert disk == (other if failure == "revision" else committed)
        assert not calls
        if failure == "policy":
            assert "USER privacy policy" in ui.privacy_status.text() and not ui.history_save.isEnabled()
        if failure == "missing-profile":
            assert "could not be resolved or validated" in ui.privacy_status.text()
            assert not ui.history_save.isEnabled()
    finally:
        panel.close()


def test_history_busy_is_not_policy_denial_and_has_no_polling_reads(qt, tmp_path, monkeypatch):  # noqa: F811
    entered, release = Event(), Event()
    class Delayed(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            assert release.wait(5)
            return LLMResponse("Synthetic answer", kwargs["model"], {})
    adapter, _ = setup(tmp_path, persistent=True, factory=lambda route: Delayed(route, []))
    state = saving(adapter)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.question.setPlainText("Synthetic question")
        ui.chat_send()
        until(qt, entered.is_set)
        job = ui._job
        ui.navigate(4)
        assert ui._job is job and not job.token.cancelled
        assert "Content persistence permitted" in ui.privacy_status.text()
        assert "temporarily unavailable" in ui.privacy_status.text()
        assert not ui.history_save.isEnabled()
        release.set()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.tabs.currentIndex() == 4 and ui.history_save.isEnabled()
        assert "temporarily unavailable" not in ui.history_saving_status.text()
        assert len(ui._history_writes.committed.turns) == 2
        def no_idle_read(*args, **kwargs):
            raise AssertionError("polling must not read storage")
        monkeypatch.setattr(state, "history_policy", no_idle_read)
        for _ in range(10):
            ui.poll()
            qt.processEvents()
        assert "Content persistence permitted" in ui.history_saving_status.text()
        assert not ui.timer.isActive()
    finally:
        release.set()
        panel.close()


def test_history_project_changes_refresh_policy_and_partition(qt, tmp_path):  # noqa: F811
    from core.llm.assistance import AssistanceService
    from core.llm.state import StateLocations, StateStore
    from gui.pyxcybsim_workbench.widgets.llm_assist import create_llm_assist_widget
    adapter, calls = history_fixture(tmp_path)
    state = saving(adapter)
    saved = record(adapter.project)
    state.save_conversation(saved)
    project = state.read(c.StateOwner.PROJECT)
    project["context_policy"]["persistent_payloads"] = False
    state.save(c.StateOwner.PROJECT, project)
    def factory(root):
        locations = StateLocations.resolve(user_root=state.locations.user, project_root=root,
            installation_root=state.locations.installation)
        return AssistanceService(state=StateStore(locations), config=adapter.service.config,
            route_factory=lambda route: FakeProvider(route, calls))
    panel = create_llm_assist_widget(project_root=adapter.project, service_factory=factory)
    ui = panel.execution
    try:
        ui.navigate(4)
        until(qt, lambda: not ui.property("execution_active"))
        assert "PROJECT privacy policy" in ui.privacy_status.text()
        assert tuple(r.conversation_id for r in ui._history_records) == (saved.conversation_id,)
        ui.project_edit.clear()
        ui.apply_project()
        ui.navigate(4)
        until(qt, lambda: not ui.property("execution_active"))
        assert "No project" in ui.privacy_status.text() and "disabled" in ui.privacy_status.text()
        assert "Content persistence permitted" in ui.privacy_status.text()
        assert not ui._history_records and not ui.history_save.isEnabled()
        ui.project_edit.setText(str(adapter.project))
        ui.apply_project()
        ui.navigate(4)
        until(qt, lambda: not ui.property("execution_active"))
        assert tuple(r.conversation_id for r in ui._history_records) == (saved.conversation_id,) and not ui.history_save.isEnabled()
        assert "PROJECT privacy policy" in ui.privacy_status.text() and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("index,title", [(1, "Assistant settings"), (2, "Review / Audit"),
    (3, "Local state management"), (4, "Conversation history"),
    (5, "Context for this request"), (6, "Offline prompt plan"), (7, "Sources")])
def test_secondary_page_and_back_preserve_draft(qt, tmp_path, index, title):  # noqa: F811
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.resize(420, 740)
    panel.show()
    ui = panel.execution
    ui.question.setPlainText("Next unsent draft")
    ui.question.setFocus()
    ui.navigate(index)
    until(qt, lambda: not ui.property("execution_active"))
    assert ui.page_title.text() == title and ui.page_title.isVisible()
    assert not ui.question.isVisible() and not ui.normal_send_button.isVisible()
    assert "Conversation" in ui.chat_button.text()
    ui.chat_button.click()
    qt.processEvents()
    assert ui.question.isVisible() and ui.question.toPlainText() == "Next unsent draft"
    assert ui.question.hasFocus() and not calls
    panel.close()


def test_menu_diagnostics_and_audit_subviews(qt, tmp_path):  # noqa: F811
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    assert [a.text() for a in ui.more_menu.actions()] == [
        "History", "Assistant settings", "Context", "Review / Audit", "Diagnostic tools",
        "Help for this page (F1)", "Sources…", "Internet research…"]
    for action, title in zip(ui.diagnostics_menu.actions(), ["Local state management", "Offline prompt plan"], strict=True):
        action.trigger()
        assert ui.page_title.text() == title
    ui.show_audit_records()
    assert ui.audit_details.currentWidget() is ui.audit_session
    ui.show_exact_preview()
    assert ui.audit_details.currentWidget() is ui.preview
    assert not calls
    panel.close()


@pytest.mark.parametrize("project", [True, False])
@pytest.mark.parametrize("utc_hour", [0, 23])
def test_history_truthful_off_and_safe_automatic_refresh(qt, tmp_path, project, utc_hour):  # noqa: F811
    adapter, calls = setup(tmp_path, persistent=True, project=project)
    panel = widget(adapter)
    ui = panel.execution
    assert "not been queried" in ui.history_info.text()
    ui.navigate(4)
    until(qt, lambda: not ui.property("execution_active"))
    assert "disabled" in ui.history_saving_status.text() and "No saved" in ui.history_info.text()
    assert "only in memory" in ui.history_current.text()
    state = saving(adapter)
    stamp = (datetime.now(UTC) - timedelta(days=1)).replace(hour=utc_hour, minute=30).isoformat()
    saved = replace(record(adapter.project), updated=stamp)
    state.save_conversation(saved, profile_id="fixture")
    other = record(tmp_path / "other", "Other association")
    state.configure_history(other.project, enabled=True)
    state.save_conversation(other, profile_id="fixture")
    ui.navigate(0)
    ui.navigate(4)
    until(qt, lambda: not ui.property("execution_active"))
    assert tuple(r.conversation_id for r in ui._history_records) == (saved.conversation_id,)
    label = ui.history_list.item(0).text()
    local_stamp = datetime.fromisoformat(saved.updated).astimezone().strftime("%Y-%m-%d %H:%M")
    assert saved.title in label and local_stamp in label and saved.conversation_id not in label
    assert not ui.history_open.isEnabled()
    ui.history_list.setCurrentRow(0)
    assert ui.history_open.isEnabled()
    ui.open_conversation()
    until(qt, lambda: not ui.property("execution_active"))
    assert ui.conversation == saved and ui._saved_revision == saved.revision
    assert not ui._history_selection and ui.prepared is None and not ui.egress.isChecked()
    assert not calls
    panel.close()


def test_history_paging_and_read_failure_preserve_current(qt, tmp_path, monkeypatch):  # noqa: F811
    adapter, _ = setup(tmp_path, persistent=True)
    panel = widget(adapter)
    ui = panel.execution
    entries = tuple(record(adapter.project, f"Conversation {i}") for i in range(61))
    monkeypatch.setattr(adapter.service.state, "list_conversations",
                        lambda project, offset=0, **kwargs: (entries[offset:offset + 60], ()))
    ui.navigate(4)
    until(qt, lambda: not ui.property("execution_active"))
    assert ui.history_next.isEnabled() and not ui.history_previous.isEnabled()
    ui.next_history_page()
    until(qt, lambda: not ui.property("execution_active"))
    assert len(ui._history_records) == 1 and not ui.history_next.isEnabled()
    assert "Page 2" in ui.history_page_label.text() and "end" in ui.history_page_label.text()
    ui.previous_history_page()
    until(qt, lambda: not ui.property("execution_active"))
    active = ui.conversation
    def unavailable(*args, **kwargs):
        raise StateError("storage_unavailable")
    monkeypatch.setattr(adapter.service.state, "list_conversations", unavailable)
    ui.refresh_history()
    until(qt, lambda: not ui.property("execution_active"))
    assert "Could not read" in ui.history_info.text() and ui.conversation is active
    assert len(ui._history_records) == 60
    monkeypatch.setattr(adapter.service.state, "list_conversations", lambda *args, **kwargs: ((), ()))
    ui.refresh_history()
    until(qt, lambda: not ui.property("execution_active"))
    assert "operation failed" not in ui.history_saving_status.text()
    assert "loaded successfully" in ui.history_saving_status.text()
    panel.close()


@pytest.mark.parametrize("action", ["new", "open", "project"])
def test_unsaved_navigation_preserves_previous_session(qt, tmp_path, monkeypatch, action):  # noqa: F811
    from PySide6.QtWidgets import QMessageBox
    adapter, calls = setup(tmp_path, persistent=True)
    panel = widget(adapter)
    ui = panel.execution
    current = record(adapter.project)
    ui.conversation = current
    ui.question.setPlainText("Keep this draft")
    saved = record(adapter.project, "Saved other conversation")
    state = saving(adapter)
    state.save_conversation(saved, profile_id="fixture")
    ui._history_records = (saved,)
    ui.history_list.addItem(saved.title)
    ui.history_list.setCurrentRow(0)
    ui.project_edit.setText("")
    operation = {"new": ui.clear_session, "open": ui.open_conversation, "project": ui.apply_project}[action]
    monkeypatch.setattr(QMessageBox, "exec", lambda *args: pytest.fail("Navigation must preserve unsaved work"))
    operation()
    until(qt, lambda: not ui.property("execution_active"))
    assert ui.conversation is not current and not ui.question.toPlainText() and not calls
    snapshot = ui._sessions[current.conversation_id]
    assert snapshot["private"]["conversation"] == current and snapshot["text"]["question"] == "Keep this draft"
    panel.close()


def test_unsaved_save_returns_without_discarding_draft(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtWidgets import QMessageBox
    adapter, _ = setup(tmp_path, persistent=True)
    state = saving(adapter)
    panel = widget(adapter)
    ui = panel.execution
    current = record(adapter.project)
    ui.conversation = current
    ui.question.setPlainText("Draft is not a saved turn")
    monkeypatch.setattr(QMessageBox, "exec", lambda *args: QMessageBox.StandardButton.Save)
    ui.close_session()
    until(qt, lambda: not ui.property("execution_active"))
    assert ui.conversation is current and ui.question.toPlainText() == "Draft is not a saved turn"
    assert state.read_conversation(adapter.project, current.conversation_id) == current
    panel.close()


def test_context_owns_local_inspection(qt, tmp_path):  # noqa: F811
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    ui.audit_details.setCurrentIndex(1)
    ui.context.setPlainText("Explicit synthetic local text")
    ui.inspect_context()
    until(qt, lambda: not ui.property("execution_active"))
    assert ui.tabs.currentWidget() is ui.context_page
    assert "Explicit synthetic local text" in ui.context_preview.toPlainText()
    assert not ui.preview.toPlainText() and not calls
    panel.close()


@pytest.mark.parametrize("page", [1, 2, 4, 5])
def test_active_generation_survives_history_and_delivers_without_navigation(qt, tmp_path, page):  # noqa: F811
    entered, release = Event(), Event()
    calls = []
    class Delayed(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            entered.set()
            assert release.wait(5)
            return LLMResponse("Answer while viewing History", kwargs["model"], {})
    adapter, _ = setup(tmp_path, factory=lambda route: Delayed(route, calls))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText("Synthetic request")
        ui.chat_send()
        until(qt, entered.is_set)
        worker = ui._job
        ui.navigate(page)
        ui.configure_storage()  # A genuine active worker must remain owned and uncancelled.
        ui.refresh_history()  # Guard applies even to a direct action invocation.
        assert ui._job is worker and not worker.token.cancelled
        assert not ui.history_refresh.isEnabled() and "unavailable" in ui.status.text()
        release.set()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.tabs.currentIndex() == page and ui.response_available.isVisible()
        assert len([t for t in ui.conversation.turns if t.role == "assistant"]) == 1
        assert ui.history_refresh.isEnabled() and len(calls) == 1
        ui.poll()
        assert len(ui.conversation.turns) == 2
        ui.response_available.click()
        assert ui.tabs.currentWidget() is ui.session and not ui.response_available.isVisible()
    finally:
        release.set()
        panel.close()


def test_pending_consent_navigation_does_not_invalidate_or_authorize(qt, tmp_path):  # noqa: F811
    from PySide6.QtCore import QPoint

    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    panel.resize(420, 620)
    panel.show()
    ui = panel.execution
    ui.question.setPlainText("Synthetic remote request")
    ui.chat_send()
    until(qt, lambda: ui._consent_prepared is not None)
    prepared = ui.prepared
    for index in (2, 1, 4, 5, 0):
        ui.navigate(index)
        ui.refresh_history()
        qt.processEvents()
        assert ui.prepared is prepared and ui._consent_prepared is prepared
        assert ui.consent.isVisible() and not ui.egress.isChecked() and not calls
    ui.show_exact_preview()
    assert ui.audit_details.currentWidget() is ui.preview
    qt.processEvents()
    actions_bottom = ui.consent_decline.mapTo(ui, ui.consent_decline.rect().bottomLeft()).y()
    review_top = ui.tabs.mapTo(ui, QPoint()).y()
    assert actions_bottom < review_top < ui.height()
    ui.decline_remote()
    assert not calls and ui.prepared is None
    panel.close()


@pytest.mark.parametrize("floating", [False, True])
def test_secondary_pages_native_theme_focus_and_constrained_layout(qt, tmp_path, monkeypatch, floating):  # noqa: F811
    from PySide6.QtGui import QAction, QPalette

    from tests.gui.test_workbench_llm_ux1 import workbench
    window, _, calls = workbench(tmp_path, monkeypatch)
    window.show()
    window._toggle_assistant(True)
    ui = window._llm_assist_panel.execution
    dock = window._assistant_dock
    dock.setFloating(floating)
    if floating:
        dock.resize(420, 720)
    try:
        until(qt, lambda: not window.property("project_tree_refresh_running"))
        for theme in ("light", "dark"):
            window.findChild(QAction, "action_theme_" + theme).trigger()
            for index in (1, 4, 5, 2):
                ui.navigate(index)
                until(qt, lambda: not ui.property("execution_active"))
                qt.processEvents()
                assert ui.page_title.isVisible() and ui.chat_button.visibleRegion().boundingRect().height() > 0
                assert not ui.question.isVisible() and ui.chat_button.hasFocus()
                foreground = ui.page_title.palette().color(QPalette.ColorRole.WindowText)
                assert foreground.lightness() > 160 if theme == "dark" else foreground.lightness() < 100
                ui.grab().save(str(tmp_path / f"secondary-{index}-{theme}-{floating}.png"))
        assert not calls
    finally:
        window.close()


def test_repeated_secondary_navigation_has_bounded_widgets_and_no_polling(qt, tmp_path):  # noqa: F811
    from PySide6.QtWidgets import QWidget
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    ui.navigate(4)
    until(qt, lambda: not ui.property("execution_active"))
    count = len(panel.findChildren(QWidget))
    for _ in range(20):
        for index in (1, 2, 3, 5, 6, 0):
            ui.navigate(index)
            qt.processEvents()
    assert len(panel.findChildren(QWidget)) == count and not ui.timer.isActive() and not calls
    panel.close()


def test_secondary_return_preserves_reader_anchor_and_new_message(qt, tmp_path):  # noqa: F811
    import bisect
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.resize(600, 800)
    panel.show()
    ui, view = panel.execution, panel.execution.session
    for index in range(80):
        view.append_turn(str(index), "assistant", "Readable synthetic response\n" * 20)
    until(qt, lambda: bool(view.rows) and view.job is None and not view.layout_timer.isActive())
    view.verticalScrollBar().setValue(view.verticalScrollBar().maximum() // 2)
    until(qt, lambda: view.job is None and not view.layout_timer.isActive())
    anchor = bisect.bisect_right(view.offsets, view.verticalScrollBar().value()) - 1
    assert not view._follow
    ui.navigate(1)
    view.append_turn("new", "assistant", "A new response arrived")
    ui.navigate(0)
    until(qt, lambda: view.job is None and not view.layout_timer.isActive())
    assert not view._follow and view.new_message.isVisible()
    assert bisect.bisect_right(view.offsets, view.verticalScrollBar().value()) - 1 == anchor
    assert not calls
    panel.close()


def storage_dialog(monkeypatch, action):
    from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QLabel, QPushButton

    def interact(dialog):
        assert dialog.objectName() == "llm_storage_configuration"
        user = dialog.findChild(QCheckBox, "storage_user_permission")
        profile = dialog.findChild(QCheckBox, "storage_profile_permission")
        apply = dialog.findChild(QPushButton, "storage_confirm")
        cancel = dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Cancel)
        assert cancel.isDefault() and not apply.isDefault() and not apply.autoDefault()
        assert not apply.isEnabled()  # Opening never proposes an unrequested elevation.
        summary = dialog.findChild(QLabel, "storage_change_review")
        action(dialog, user, profile, apply, cancel, summary)
        return dialog.result()
    monkeypatch.setattr(QDialog, "exec", interact)


@pytest.mark.parametrize("user_flag,profile_flag", [(False, False), (True, False), (False, True), (True, True)])
@pytest.mark.parametrize("remote", [True, False])
def test_storage_configuration_independent_flags(qt, tmp_path, monkeypatch, user_flag, profile_flag, remote):  # noqa: F811
    adapter, calls = setup(tmp_path, remote=remote)
    state = adapter.service.state
    panel = widget(adapter)
    ui = panel.execution
    before = state.read(c.StateOwner.USER)
    active = ui.conversation
    ui.question.setPlainText("Preserved next draft")
    ui.navigate(1)
    def confirm(dialog, user, profile, apply, cancel, summary):
        assert not user.isChecked() and not profile.isChecked()
        user.setChecked(user_flag)
        profile.setChecked(profile_flag)
        assert "History, remote permissions and cache settings remain unchanged" in summary.text()
        if user_flag or profile_flag:
            apply.click()
            assert dialog.result() == 1
        else:
            cancel.click()
    storage_dialog(monkeypatch, confirm)
    try:
        ui.history_storage_toggle.click()
        ui.settings_storage_configuration.click()
        before["privacy"]["persistent_payloads"] = user_flag
        before["profiles"]["fixture"]["persistent_payloads"] = profile_flag
        if user_flag or profile_flag:
            before["compaction_policy_revision"] = before.get("compaction_policy_revision", 0) + 1
        assert state.read(c.StateOwner.USER) == before
        assert state.selected_profile()[0].persistent_payloads == (user_flag and profile_flag)
        assert not state.history_policy(adapter.project)["enabled"]
        assert ui.question.toPlainText() == "Preserved next draft" and ui.conversation is active
        assert ui.tabs.currentIndex() == 1 and not ui.history_save.isEnabled()
        assert not adapter.service.config.use_cache and not adapter.service.config.use_embed_cache
        assert not calls and not ui.timer.isActive() and not ui._history_selection and ui.prepared is None
    finally:
        panel.close()


def test_storage_configuration_cancel_and_raw_not_effective_flag(qt, tmp_path, monkeypatch):  # noqa: F811
    adapter, calls = setup(tmp_path)
    state = adapter.service.state
    raw, _ = state.selected_profile()
    state.put(replace(raw, persistent_payloads=True))
    panel = widget(adapter)
    before = state._path(c.StateOwner.USER).read_bytes()
    def decline(dialog, user, profile, apply, cancel, summary):
        assert not user.isChecked() and profile.isChecked()  # Effective permission is still false.
        user.setChecked(True)
        assert apply.isEnabled()
        cancel.click()
    storage_dialog(monkeypatch, decline)
    try:
        panel.execution.configure_storage()
        assert state._path(c.StateOwner.USER).read_bytes() == before and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("conflict", ["user", "profile_selection", "project_selection", "project_policy", "write"])
def test_storage_configuration_changed_review_or_failure(qt, tmp_path, monkeypatch, conflict):  # noqa: F811
    from PySide6.QtWidgets import QLabel
    adapter, calls = setup(tmp_path)
    state = adapter.service.state
    profile, _ = state.selected_profile()
    state.put(replace(profile, profile_id="other"))
    panel = widget(adapter)
    ui = panel.execution
    before = state.read(c.StateOwner.USER)
    def attempt(dialog, user, profile, apply, cancel, summary):
        user.setChecked(True)
        profile.setChecked(True)
        if conflict == "profile_selection":
            ui.profile.setCurrentText("other")
        elif conflict == "project_selection":
            ui.project.setText("")
        elif conflict == "project_policy":
            project = state.read(c.StateOwner.PROJECT)
            project["context_policy"]["persistent_payloads"] = False
            state.save(c.StateOwner.PROJECT, project)
        elif conflict == "user":
            before["defaults"]["profile"] = "other"
            state.save(c.StateOwner.USER, before)
            before["compaction_policy_revision"] = before.get("compaction_policy_revision", 0) + 1
        else:
            def unavailable(*args):
                raise StateError("synthetic-private-failure")
            monkeypatch.setattr(state, "_write", unavailable)
        apply.click()
        assert not apply.isEnabled() and dialog.result() == 0
        text = dialog.findChild(QLabel, "storage_configuration_feedback").text()
        assert "synthetic-private" not in text and text
        cancel.click()
    storage_dialog(monkeypatch, attempt)
    try:
        ui.configure_storage()
        assert state.read(c.StateOwner.USER) == before and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("busy", ["_job", "prepared", "previous", "_consent_prepared", "_active_inputs"])
def test_storage_configuration_never_cancels_pending_activity(qt, tmp_path, monkeypatch, busy):  # noqa: F811
    from PySide6.QtWidgets import QDialog
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    marker = object()
    setattr(ui, busy, marker)
    monkeypatch.setattr(QDialog, "exec", lambda *_: pytest.fail("Configuration opened during pending activity"))
    try:
        ui.configure_storage()
        ui.enable_history()
        assert getattr(ui, busy) is marker and not calls
        assert "unavailable" in ui.status.text()
    finally:
        setattr(ui, busy, None)
        panel.close()


@pytest.mark.parametrize("project", [True, False])
def test_storage_configuration_six_turn_roundtrip_and_revocation(qt, tmp_path, monkeypatch, project):  # noqa: F811
    from PySide6.QtWidgets import QMessageBox
    adapter, calls = history_fixture(tmp_path, project=project)
    state = adapter.service.state
    raw, _ = state.selected_profile()
    state.put(replace(raw, persistent_payloads=False))
    data = state.read(c.StateOwner.USER)
    data["privacy"]["persistent_payloads"] = False
    state.save(c.StateOwner.USER, data)
    panel = widget(adapter)
    ui = panel.execution
    def configure(user_value, profile_value):
        def accept(dialog, user, profile, apply, cancel, summary):
            user.setChecked(user_value)
            profile.setChecked(profile_value)
            apply.click()
            assert dialog.result() == 1
        storage_dialog(monkeypatch, accept)
        ui.configure_storage()
    try:
        history_exchange(qt, ui, "Question one")
        history_exchange(qt, ui, "Question two")
        four = ui.conversation
        ui.question.setPlainText("Next draft")
        configure(True, True)
        assert not state.history_policy(adapter.project)["enabled"]
        assert not state.list_conversations(adapter.project)[0]
        assert ui.question.toPlainText() == "Next draft"
        monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Yes)
        ui.enable_history()
        until(qt, lambda: not ui.property("execution_active"))
        assert state.read_conversation(adapter.project, four.conversation_id) == four
        # Existing enabled history auto-saves requests. Explicitly revoke to exercise
        # the unsaved 6/4 state without changing that accepted lifecycle.
        configure(True, False)
        history_exchange(qt, ui, "Question three")
        six = ui.conversation
        assert "active: 6 messages · last committed: 4 messages" in ui.current_history_text()
        assert state.read_conversation(adapter.project, four.conversation_id) == four
        configure(True, True)
        ui.save_history()
        until(qt, lambda: not ui.property("execution_active"))
        assert state.read_conversation(adapter.project, six.conversation_id) == six
        assert "active: 6 messages · last committed: 6 messages" in ui.current_history_text()
        ui.history_list.setCurrentRow(0)
        ui.open_conversation()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.conversation == six
        assert [t.markdown for t in ui.session.model.turns] == [t.text for t in six.turns]
        assert [t.identity for t in ui.session.model.turns] == [t.turn_id for t in six.turns]
        configure(False, True)
        assert not ui.history_save.isEnabled()
        assert state.read_conversation(adapter.project, six.conversation_id) == six
        assert calls == ["Question one", "Question two", "Question three"]
        assert not ui._history_selection and ui.prepared is None and not ui.egress.isChecked()
        assert not state.read(c.StateOwner.USER)["privacy"]["allow_remote"]
    finally:
        panel.close()


def test_storage_configuration_project_denial_and_preflight(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtWidgets import QLabel, QMessageBox
    adapter, calls = setup(tmp_path)
    state = adapter.service.state
    project = state.read(c.StateOwner.PROJECT)
    project["context_policy"]["persistent_payloads"] = False
    state.save(c.StateOwner.PROJECT, project)
    project_bytes = state._path(c.StateOwner.PROJECT).read_bytes()
    panel = widget(adapter)
    ui = panel.execution
    def confirm(dialog, user, profile, apply, cancel, summary):
        assert "read-only" in " ".join(item.text() for item in dialog.findChildren(QLabel))
        user.setChecked(True)
        profile.setChecked(True)
        assert "after confirmation: Not allowed" in summary.text()
        apply.click()
    storage_dialog(monkeypatch, confirm)
    monkeypatch.setattr(QMessageBox, "question", lambda *_: pytest.fail("Impossible enable/save confirmation"))
    try:
        ui.configure_storage()
        ui.enable_history()
        assert not state.history_policy(adapter.project)["enabled"]
        assert "PROJECT privacy policy" in ui.status.text()
        assert state._path(c.StateOwner.PROJECT).read_bytes() == project_bytes and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("problem", ["missing", "corrupt", "newer"])
def test_storage_configuration_unavailable_creates_no_dialog(qt, tmp_path, monkeypatch, problem):  # noqa: F811
    from PySide6.QtWidgets import QDialog
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    state = adapter.service.state
    data = state.read(c.StateOwner.USER)
    if problem == "missing":
        del data["profiles"]["fixture"]
    elif problem == "newer":
        data["schema_version"] = 99
    path = state._path(c.StateOwner.USER)
    path.write_text("{" if problem == "corrupt" else json.dumps(data))
    before = path.read_bytes()
    monkeypatch.setattr(QDialog, "exec", lambda *_: pytest.fail("Invalid settings offered for mutation"))
    try:
        panel.execution.configure_storage()
        assert "unavailable" in panel.execution.status.text()
        assert before == path.read_bytes() and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("floating", [False, True])
def test_storage_configuration_native_layout_keyboard_and_residency(request, tmp_path, floating):
    """Exercise a fresh Qt process so earlier suites cannot leave live GUI state."""
    node = request.node.nodeid
    marker = "PYXCYBSIM_STORAGE_DIALOG_TEST_NODE"
    if os.environ.get(marker) != node:
        env = dict(os.environ)
        env.pop("PYTEST_ADDOPTS", None)
        env[marker] = node
        report = tmp_path / "isolated-qt.xml"
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-v", "--capture=tee-sys",
             "--basetemp", str(tmp_path / "isolated-qt"), "--junitxml", str(report), node],
            cwd=Path(__file__).resolve().parents[2], env=env, capture_output=True,
            text=True, timeout=120, check=False,
        )
        print(result.stdout)
        assert result.returncode == 0, result.stdout[-6000:] + result.stderr[-3000:]
        assert "P0_DIALOG_NATIVE=" in result.stdout
        testcases = ElementTree.parse(report).findall(".//testcase")
        case, = testcases
        assert case.get("name") == node.rsplit("::", 1)[-1]
        assert all(case.find(tag) is None for tag in ("error", "failure", "skipped"))
        return

    application = request.getfixturevalue("qt")
    monkeypatch = request.getfixturevalue("monkeypatch")
    _assert_storage_configuration_native_layout_keyboard_and_residency(
        application, tmp_path, monkeypatch, floating,
    )


def _assert_storage_configuration_native_layout_keyboard_and_residency(qt, tmp_path, monkeypatch, floating):
    import platform
    import statistics
    import time

    from PySide6.QtCore import QCoreApplication, QEvent, Qt, QTimer, qVersion
    from PySide6.QtGui import QAction, QPalette
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QWidget

    from tests.gui.test_workbench_llm_chat import memory_bytes
    from tests.gui.test_workbench_llm_ux1 import workbench

    window, adapter, calls = workbench(tmp_path, monkeypatch)
    window.resize(1320, 840)
    window.show()
    window._toggle_assistant(True)
    ui = window._llm_assist_panel.execution
    dock = window._assistant_dock
    dock.setFloating(floating)
    if floating:
        dock.resize(420, 720)
    until(qt, lambda: not window.property("project_tree_refresh_running"))
    before = adapter.service.state.read(c.StateOwner.USER)
    memory_before = memory_bytes()
    reports = []
    failures = []
    ui.navigate(1)
    ui.question.setPlainText("Preserved native draft")
    try:
        for theme in ("light", "dark"):
            window.findChild(QAction, "action_theme_" + theme).trigger()
            samples, widgets = [], []
            def inspect_and_cancel(dialog, theme=theme):
                try:
                    assert qt.activeModalWidget() is dialog
                    dialog.activateWindow()
                    assert QTest.qWaitForWindowActive(dialog, 1000), "Native dialog activation unavailable"
                    cancel = dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Cancel)
                    assert cancel.isDefault() and cancel.isVisible()
                    assert dialog.rect().contains(cancel.mapTo(dialog, cancel.rect().center()))
                    assert dialog.width() <= dialog.screen().availableGeometry().width()
                    assert dialog.height() <= dialog.screen().availableGeometry().height()
                    # The window may not yet own OS input focus at the first modal
                    # event. Verify Qt's designated focus, not physical input latency.
                    assert dialog.focusWidget() is cancel
                    QTest.keyClick(cancel, Qt.Key.Key_Tab)
                    assert dialog.focusWidget() is not None
                    permission = dialog.findChild(QCheckBox, "storage_user_permission")
                    color = permission.palette().color(QPalette.ColorRole.WindowText)
                    assert (color.lightness() > 160 if theme == "dark" else color.lightness() < 100), (theme, color.name())
                    permission.toggle()
                    dialog.grab().save(str(tmp_path / f"storage-{theme}-{floating}.png"))
                    # Closing schedules deletion. Do not send a synthetic release
                    # to that closing native window (QTest.keyClick processes events).
                    QTest.keyPress(dialog, Qt.Key.Key_Escape, delay=0)
                    until(qt, lambda: not dialog.isVisible(), timeout=.5)
                except BaseException as exc:
                    failures.append(exc)
                    dialog.reject()

            original_exec = QDialog.exec

            def run_dialog(dialog):
                if dialog.objectName() == "llm_storage_configuration":
                    # Schedule within the actual dialog's modal entry. If Qt
                    # has no active widget, still close the dialog we opened.
                    QTimer.singleShot(20, lambda: inspect_and_cancel(dialog))
                return original_exec(dialog)

            with monkeypatch.context() as dialog_patch:
                dialog_patch.setattr(QDialog, "exec", run_dialog)
                for _ in range(20):
                    start = time.perf_counter()
                    ui.configure_storage()
                    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                    qt.processEvents()
                    assert dock.isVisible(), "Dialog cancellation must not invoke the dock's Escape shortcut"
                    samples.append((time.perf_counter() - start) * 1000)
                    widgets.append(len(ui.findChildren(QWidget)))
            assert not failures, failures
            assert len(set(widgets)) == 1 and not ui.findChildren(QDialog)
            reports.append(dict(theme=theme, floating=floating, n=20, median_ms=statistics.median(samples),
                p95_ms=sorted(samples)[18], widgets=widgets[-1], samples_ms=samples,
                window=window.size().toTuple(), dock=dock.size().toTuple(),
                viewport=ui.session.viewport().size().toTuple(), documents=len(ui.session.pool), cache=len(ui.session.cache)))
        assert adapter.service.state.read(c.StateOwner.USER) == before and not calls
        assert ui.question.toPlainText() == "Preserved native draft" and ui.tabs.currentIndex() == 1
        assert not ui.timer.isActive() and not ui.activity_timer.isActive()
        print("P0_DIALOG_NATIVE=" + json.dumps(dict(qpa=qt.platformName(), qt=qVersion(), python=platform.python_version(),
            dpi=ui.logicalDpiX(), dpr=ui.devicePixelRatioF(), memory_before=memory_before, memory_after=memory_bytes(),
            idle_execution_polling=ui.timer.isActive(), observations=reports)))
    finally:
        window.close()

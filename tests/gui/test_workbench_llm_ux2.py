"""UX2 fake-provider, adversarial-context and offscreen presentation evidence."""
# ruff: noqa: F811
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from uuid import uuid4

import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.state import Conversation, HistoryTurn, StateError
from gui.pyxcybsim_workbench.viewmodels.llm_assist import HistorySelection, LlmQuestionInput
from gui.pyxcybsim_workbench.widgets.assistant_rendering import (
    create_answer_browser,
    render_answer,
    safe_url,
    typeset,
)
from tests.gui.test_workbench_llm_execution import (
    execute,
    rag_inputs,
    setup,
    until,
    widget,
)
from tests.gui.test_workbench_llm_execution import qt as qt

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("answer", ["", " \n\t", "Literal answer: `2 ** 3` β\n$x^2$\n"])
def test_r2_delivery_identity_composer_and_audit(qt, tmp_path, answer):
    from core.llm.providers.base import LLMResponse
    from tests.gui.test_workbench_llm_execution import FakeProvider
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            return LLMResponse(answer, kwargs["model"], {})
    adapter, _ = setup(tmp_path, factory=lambda r: Provider(r, []))
    panel = widget(adapter)
    panel.resize(700, 850)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText("Question")
        ui.chat_send()
        until(qt, lambda: not ui.property("execution_active"))
        assert not ui.question.toPlainText()
        assert len(ui.conversation.turns) == 2
        if answer.strip():
            from tests.gui.test_workbench_llm_chat import settle_transcript
            settle_transcript(qt, ui.session)
            turn = ui.conversation.turns[-1]
            assert turn.text == answer
            assert [t.identity for t in ui.session.model.turns] == [t.turn_id for t in ui.conversation.turns]
            assert ui.session.rows[1].browser.toPlainText()
            assert ui.session.rows[1].geometry().intersects(ui.session.viewport().rect())
            # Repeat the projection and polling: exactly one logical assistant turn.
            result = c.AssistanceResult(turn.request_id, turn.preview_hash, c.CompletionStatus.COMPLETED, answer)
            ui.present_answer(result)
            ui.poll()
            assert len(ui.session.model.turns) == len(ui.conversation.turns) == 2
        else:
            assert "failed" in ui.status.text() and "empty_generation_response" in ui.result.toPlainText()
            assert ui.notice.isVisible() and "no usable answer" in ui.notice.text()
            assert [t.role for t in ui.session.model.turns] == ["user"]
            ui.restore_draft_button.click()
            assert ui.question.toPlainText() == "Question"
        audit = ui.result.toPlainText()
        ui.question.setPlainText("Next draft")
        ui.profile.addItem("unconfigured")
        ui.profile.setCurrentText("unconfigured")
        assert ui.result.toPlainText() == audit
    finally:
        panel.close()


def test_r2_new_draft_does_not_cancel_or_get_overwritten(qt, tmp_path):
    from core.llm.providers.base import LLMResponse
    from tests.gui.test_workbench_llm_execution import FakeProvider
    entered, release = threading.Event(), threading.Event()
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            assert release.wait(5)
            return LLMResponse("Answer to accepted request", kwargs["model"], {})
    adapter, _ = setup(tmp_path, factory=lambda r: Provider(r, []))
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.question.setPlainText("Accepted request")
        ui.chat_send()
        until(qt, entered.is_set)
        assert not ui.question.toPlainText()
        ui.question.setPlainText("Next unsent draft")
        ui.chat_send()
        assert ui.property("execution_active")
        release.set()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.question.toPlainText() == "Next unsent draft"
        assert ui.conversation.turns[0].text == "Accepted request"
        assert ui.conversation.turns[-1].text == "Answer to accepted request"
        assert len(ui.session.model.turns) == 2
    finally:
        release.set()
        panel.close()


@pytest.mark.parametrize("change", ["question", "profile", "decline", "hide", "close", "escape", "enter", "double_send"])
def test_r2_inline_consent_never_authorizes_by_default(qt, tmp_path, change):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    panel.resize(700, 850)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText("Remote request")
        ui.chat_send()
        until(qt, lambda: ui._consent_prepared is not None)
        preview = ui.prepared
        assert not calls and not ui.egress.isChecked()
        if change == "question":
            ui.question.setPlainText("Changed request")
        elif change == "profile":
            ui.profile.addItem("unknown")
            ui.profile.setCurrentText("unknown")
        elif change == "decline":
            ui.consent_decline.click()
        elif change == "hide":
            panel.hide()
        elif change == "close":
            panel.close()
        elif change == "escape":
            QTest.keyClick(ui.consent_decline, Qt.Key.Key_Escape)
        elif change == "enter":
            ui.question.setFocus()
            QTest.keyClick(ui.question, Qt.Key.Key_Return)
            qt.processEvents()
            assert not calls
        else:
            ui.chat_send()
            assert ui.prepared is preview and not calls
            ui.consent_decline.click()
        ui.accept_remote()  # A stale accept event must be inert.
        assert not calls and ui._consent_prepared is None and not ui.egress.isChecked()
        assert ui.question.toPlainText()
    finally:
        panel.close()


def test_r2_context_rejection_remains_visible_until_resolved(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    bad = tmp_path / "large.txt"
    bad.write_text("x" * 96001)  # R2 full-file default; preserve rejection at its exact boundary.
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a, **k: ([str(bad)], ""))
    try:
        ui.question.setPlainText("Question")
        ui.choose_attachment()
        until(qt, lambda: not ui.property("execution_active"))
        assert not ui._attachments and ui._context_rejection
        ui.chat_send()
        assert not calls and ui.prepared is None and ui.question.toPlainText() == "Question"
        ui.dismiss_context_button.click()
        ui.chat_send()
        until(qt, lambda: not ui.property("execution_active"))
        assert len(calls) == 1
    finally:
        panel.close()


@pytest.mark.parametrize("remote", [False, True])
def test_r2_rag_keeps_frozen_request_while_composer_is_new_draft(qt, tmp_path, remote):
    adapter, calls = setup(tmp_path, remote=remote)
    path = adapter.project / "evidence.md"
    path.write_text("Selected evidence only")
    panel = widget(adapter)
    ui = panel.execution
    try:
        historical = selection(adapter)
        ui.conversation = historical.conversation
        ui.refresh_session_selector()
        ui.clear_session()  # The selected unsaved original now has a real live owner.
        ui.question.setPlainText("Original RAG question")
        ui.rag.setChecked(True)
        ui.sources.setPlainText(str(path))
        ui.dimension.setValue(2)
        ui.windows.setText('{"fixture": 64000}')
        ui._history_selection = (historical,)
        for stage in range(3):
            ui.chat_send()
            until(qt, lambda: not ui.property("execution_active"))
            if remote:
                assert len(calls) == stage and ui._consent_prepared is ui.prepared
                assert not ui.egress.isChecked()
                ui.consent_accept.click()
                until(qt, lambda: not ui.property("execution_active"))
            assert len(calls) == stage + 1, ui.status.text()
            if stage == 0:
                assert not ui.question.toPlainText()
                ui.question.setPlainText("Next draft")
            assert ui.question.toPlainText() == "Next draft"
            if stage < 2:
                assert ui._history_selection and not ui.conversation.turns
        assert ui.conversation.turns[0].text == "Original RAG question"
        assert len(ui.session.model.turns) == 2 and not ui._history_selection
        assert "Selected previous message" in calls[-1][1]["user"]
        assert "Next draft" not in calls[-1][1]["user"]
    finally:
        panel.close()


def test_r2_delivery_failure_preserves_answer_and_can_reproject(qt, tmp_path, monkeypatch):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    original = ui.session.append_turn
    def fail(identity, role, text):
        if role == "assistant":
            raise RuntimeError("synthetic presentation failure")
        original(identity, role, text)
    monkeypatch.setattr(ui.session, "append_turn", fail)
    try:
        ui.question.setPlainText("Question")
        ui.chat_send()
        until(qt, lambda: not ui.property("execution_active"))
        turn = ui.conversation.turns[-1]
        assert turn.text and turn.text in ui.result.toPlainText()
        assert "Delivery failed" in ui.status.text() and ui.notice.isVisible()
        assert len(ui.conversation.turns) == 2 and len(calls) == 1
        monkeypatch.setattr(ui.session, "append_turn", original)
        result = c.AssistanceResult(turn.request_id, turn.preview_hash, c.CompletionStatus.COMPLETED, turn.text)
        ui.present_answer(result)
        ui.present_answer(result)
        assert len(ui.session.model.turns) == 2
        assert ui.session.model.turns[-1].identity == turn.turn_id
    finally:
        panel.close()


@pytest.mark.parametrize("reason", ["budget", "source", "workflow"])
def test_r2_preparation_rejection_keeps_draft_and_visible_reason(qt, tmp_path, reason):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText("Recoverable question")
        if reason == "budget":
            ui.context.setPlainText("x" * 96001)
        elif reason == "source":
            ui.target.setText(str(tmp_path / "absent.py"))
        else:
            ui.intent.setCurrentText("Technical Review")
        ui.chat_send()
        until(qt, lambda: not ui.property("execution_active"))
        assert not calls and not ui.conversation.turns and not ui.session.model.turns
        assert ui.question.toPlainText() == "Recoverable question" and ui.notice.isVisible()
        if reason == "workflow":
            assert "Select an existing source file" in ui.notice.text()
            assert "Nothing was sent" in ui.status.text()
            assert ui.workflow_target_recovery.isVisible()
        else:
            assert "nothing was sent" in ui.notice.text().lower()
    finally:
        panel.close()


def persistent_panel(tmp_path, *, project=True):
    adapter, calls = setup(tmp_path, persistent=True, project=project)
    state = adapter.service.state
    state.migrate(c.StateOwner.USER, target_version=3)
    state.configure_history(adapter.project, enabled=True)
    panel = widget(adapter)
    return adapter, calls, panel


def pause_history_commit(monkeypatch, state, number):
    entered, release = threading.Event(), threading.Event()
    original = state.save_conversation
    records = []

    def save(record, **kwargs):
        revision = original(record, **kwargs)
        records.append(record)
        if len(records) == number:
            entered.set()
            assert release.wait(10), "committed history boundary not released"
        return revision

    monkeypatch.setattr(state, "save_conversation", save)
    return entered, release, records


@pytest.mark.parametrize("commit_number", [1, 2], ids=["creation", "append"])
@pytest.mark.parametrize("project", [False, True], ids=["no-project", "project"])
def test_r1_cancelled_commit_receipt_survives_without_presenting_stale_result(qt, tmp_path, monkeypatch, commit_number, project):
    adapter, calls, panel = persistent_panel(tmp_path, project=project)
    ui, state = panel.execution, adapter.service.state
    identity = ui.conversation.conversation_id
    initial = ui.conversation
    entered, release, records = pause_history_commit(monkeypatch, state, commit_number)
    try:
        ui.question.setPlainText("First cancelled presentation")
        ui.normal_send_button.click()
        until(qt, entered.is_set)
        committed = state.read_conversation(adapter.project, identity)
        assert committed == records[-1]
        ui.cancel()
        release.set()
        until(qt, lambda: ui._saved_revision == committed.revision)
        assert ui.conversation == initial  # No late answer/history presentation.
        assert state.read_conversation(adapter.project, identity) == committed
        ui.question.setPlainText("Second deliberate request")
        ui.normal_send_button.click()
        until(qt, lambda: not ui.property("execution_active"))
        final = state.read_conversation(adapter.project, identity)
        assert final.revision == ui._saved_revision
        assert len(final.turns) == (2 if commit_number == 1 else 4)
        assert len(ui.conversation.turns) == 2
        assert len({turn.turn_id for turn in final.turns}) == len(final.turns)
        assert sum(turn.text == "Second deliberate request" for turn in final.turns) == 1
        assert "First cancelled presentation" not in calls[-1][1]["user"]
        assert "History unsaved" not in ui.status.text()
    finally:
        release.set()
        panel.close()


@pytest.mark.parametrize("commit_number", [1, 2], ids=["creation", "append"])
def test_r1_cancel_delete_then_late_worker_cannot_recreate(qt, tmp_path, monkeypatch, commit_number):
    from PySide6.QtWidgets import QMessageBox
    adapter, _, panel = persistent_panel(tmp_path)
    ui, state = panel.execution, adapter.service.state
    identity, writes = ui.conversation.conversation_id, ui._history_writes
    entered, release, records = pause_history_commit(monkeypatch, state, commit_number)
    monkeypatch.setattr(QMessageBox, "exec", lambda dialog: QMessageBox.StandardButton.Yes)
    try:
        ui.question.setPlainText("Cancel then delete")
        ui.normal_send_button.click()
        until(qt, entered.is_set)
        ui.cancel()
        ui.delete_conversation()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.conversation.conversation_id == identity  # Disk deletion preserves the active RAM session.
        assert not state._history_path(adapter.project, identity).exists()
        fresh = ui.conversation
        release.set()
        until(qt, lambda: writes.revision == records[-1].revision)
        assert ui.conversation == fresh and not ui.conversation.turns
        assert not state._history_path(adapter.project, identity).exists()
        # Even an uncancelled late append uses the receipt CAS, never creation.
        with pytest.raises(StateError, match="changed_or_deleted"):
            writes.save(state, records[-1])
        assert not state.list_conversations(adapter.project)[0]
    finally:
        release.set()
        panel.close()


def test_r1_external_update_is_not_adopted_or_overwritten(qt, tmp_path):
    adapter, _, panel = persistent_panel(tmp_path)
    ui, state = panel.execution, adapter.service.state
    try:
        ui.question.setPlainText("First request")
        ui.normal_send_button.click()
        until(qt, lambda: not ui.property("execution_active"))
        original = state.read_conversation(adapter.project, ui.conversation.conversation_id)
        external = replace(original, turns=original.turns + (
            HistoryTurn(str(uuid4()), "external", "user", "Legitimate external update", "completed"),))
        state.save_conversation(external, expected_revision=original.revision)
        ui.question.setPlainText("Second request")
        ui.normal_send_button.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert state.read_conversation(adapter.project, original.conversation_id) == external
        assert ui._saved_revision == original.revision
        assert "History unsaved" in ui.status.text()
    finally:
        panel.close()


@pytest.mark.parametrize("commit_number", [1, 2], ids=["creation", "append"])
def test_r1_next_send_can_start_before_cancelled_worker_publishes_receipt(qt, tmp_path, monkeypatch, commit_number):
    adapter, calls, panel = persistent_panel(tmp_path)
    ui, state = panel.execution, adapter.service.state
    identity = ui.conversation.conversation_id
    entered, release, _ = pause_history_commit(monkeypatch, state, commit_number)
    try:
        ui.question.setPlainText("Cancelled first response")
        ui.normal_send_button.click()
        until(qt, entered.is_set)
        ui.cancel()
        ui.question.setPlainText("Immediate next request")
        ui.normal_send_button.click()
        until(qt, lambda: ui._job_kind == "execute" and ui.property("execution_active"))
        # Receipt publication is still held; the event loop and preparation work.
        assert not ui.conversation.turns
        release.set()
        until(qt, lambda: not ui.property("execution_active"))
        record = state.read_conversation(adapter.project, identity)
        assert len(record.turns) == (2 if commit_number == 1 else 4)
        assert len(ui.conversation.turns) == 2
        assert record.revision == ui._saved_revision
        assert len({turn.turn_id for turn in record.turns}) == len(record.turns)
        assert "History unsaved" not in ui.status.text()
        assert "Cancelled first response" not in calls[-1][1]["user"]
    finally:
        release.set()
        panel.close()


@pytest.mark.parametrize("intent", [c.Intent.EXPLAIN, c.Intent.TECHNICAL_REVIEW,
    c.Intent.SCIENTIFIC_REVIEW, c.Intent.REFINE])
def test_r2_workflow_prose_survives_save_restore_and_exact_explicit_context(qt, tmp_path, monkeypatch, intent):
    from PySide6.QtWidgets import QInputDialog, QMessageBox

    from core.llm.providers.base import LLMResponse
    from tests.gui.test_workbench_llm_execution import FakeProvider
    from tests.gui.test_workbench_llm_workflows import structured
    answer = "Parsed assistant prose: alpha **meaning** and $x^2$."
    data = json.loads(structured("candidate_secret = 42\n" if intent is c.Intent.REFINE else None))
    data["answer"] = answer
    calls = []
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse(json.dumps(data), kwargs["model"], {})
    adapter, _ = setup(tmp_path, persistent=True, factory=lambda route: Provider(route, calls))
    source = adapter.project / "experiments" / "tutorial" / "user.py"
    source.parent.mkdir(parents=True)
    source.write_text("original_source = 1\n", encoding="utf-8")
    panel = widget(adapter)
    ui = panel.execution
    ui.mode.setCurrentText("advanced")
    ui.intent.setCurrentIndex(ui.intent.findData(intent.value))
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(source))
    ui.user_owned.setChecked(True)
    ui.question.setPlainText("Discuss this explicit source")
    ui.normal_send_button.click()
    until(qt, lambda: not ui.property("execution_active"), timeout=8)
    assert ui.conversation.turns[-1].text == answer
    assert answer in ui.result.toPlainText()
    assert not (adapter.service.state.locations.user / "history").exists()
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    ui.enable_history()
    until(qt, lambda: not ui.property("execution_active"))
    identity = ui.conversation.conversation_id
    saved = adapter.service.state.read_conversation(adapter.project, identity)
    assert saved.turns[-1].text == answer
    stored = adapter.service.state._history_path(adapter.project, identity).read_text(encoding="utf-8")
    for excluded in ("candidate_secret", "original_source", "Technical finding", '"candidate"'):
        assert excluded not in stored
    panel.close()
    restored_panel = widget(adapter)
    restored = restored_panel.execution
    try:
        before_calls = len(calls)
        restored.refresh_history()
        until(qt, lambda: not restored.property("execution_active"))
        restored.history_list.setCurrentRow(next(i for i, r in enumerate(restored._history_records) if r.conversation_id == identity))
        restored.open_conversation()
        until(qt, lambda: not restored.property("execution_active"))
        assert restored.conversation == saved and len(calls) == before_calls
        assert not restored._history_selection and restored.prepared is None
        monkeypatch.setattr(QInputDialog, "getItem", lambda parent, title, text, labels, **kw: (labels[-1], True))
        monkeypatch.setattr(QInputDialog, "getText", lambda *args, **kw: (f"0:{len(answer)}", True))
        restored.select_history()
        restored.question.setPlainText("Use this one selected historical answer")
        restored.prepare_request()
        until(qt, lambda: not restored.property("execution_active"))
        serialized = json.loads(json.loads(restored.prepared.preview.serialized_messages)["user"])
        selected = [item for item in serialized["context"] if item["role"] == "untrusted_history"]
        assert len(selected) == 1 and selected[0]["text"] == answer
        assert "candidate_secret" not in restored.prepared.preview.serialized_messages
        assert len(calls) == before_calls  # Restore/select/prepare never executes.
    finally:
        restored_panel.close()


@pytest.mark.parametrize("malformed", [True, False], ids=["malformed", "bounded-valid-answer"])
def test_r2_invalid_payload_exclusion_and_history_limit_diagnostic(qt, tmp_path, monkeypatch, malformed):
    from PySide6.QtWidgets import QMessageBox

    from core.llm.providers.base import LLMResponse
    from tests.gui.test_workbench_llm_execution import FakeProvider
    from tests.gui.test_workbench_llm_workflows import structured
    raw = '{"candidate":"raw_unparsed_source"' if malformed else structured(None)
    if not malformed:
        data = json.loads(raw)
        data["answer"] = "large prose " * 200
        raw = json.dumps(data)
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            return LLMResponse(raw, kwargs["model"], {})
    adapter, _ = setup(tmp_path, persistent=True, factory=lambda route: Provider(route, []))
    state = adapter.service.state
    state.migrate(c.StateOwner.USER, target_version=3)
    state.configure_history(adapter.project, enabled=True,
        limits=dict(state.history_policy()["limits"], record_bytes=2000 if not malformed else 1048576))
    source = adapter.project / "experiments" / "tutorial" / "user.py"
    source.parent.mkdir(parents=True)
    source.write_text("source_only = 1\n", encoding="utf-8")
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.mode.setCurrentText("advanced")
        ui.intent.setCurrentText("Explain")
        ui.workflow_format.setCurrentText("Prompt-only JSON")
        ui.target.setText(str(source))
        ui.user_owned.setChecked(True)
        ui.question.setPlainText("Explain")
        ui.normal_send_button.click()
        until(qt, lambda: not ui.property("execution_active"))
        record = state.read_conversation(adapter.project, ui.conversation.conversation_id)
        if malformed:
            assert "Raw output is not retained" in record.turns[-1].text
            assert "raw_unparsed_source" not in record.turns[-1].text
            assert "raw_unparsed_source" in ui.result.toPlainText()
        else:
            assert ui.conversation.turns[-1].text == data["answer"]
            assert not record.turns  # Creation succeeded; bounded append rejected.
            assert "History unsaved" in ui.status.text()
        disclosure = []
        monkeypatch.setattr(QMessageBox, "question", lambda *args: disclosure.append(args[2]) or QMessageBox.StandardButton.No)
        ui.enable_history()
        assert "Answers may quote sensitive context" in disclosure[0]
    finally:
        panel.close()


@pytest.mark.parametrize("case", ["absent", "unknown-adapter", "unknown-capabilities"])
def test_r4_unconfigured_generation_is_unknown_without_provider_activity(qt, tmp_path, case):
    adapter, calls = setup(tmp_path)
    state = adapter.service.state
    profile, _ = state.selected_profile()
    route = None if case == "absent" else (replace(profile.generation,
        provider=c.ProviderIdentity("unverified", "1", "unknown")) if case == "unknown-adapter"
        else replace(profile.generation, capabilities=c.ProviderCapabilities()))
    state.put(replace(profile, generation=route))
    panel = widget(adapter)
    try:
        assert "UNKNOWN" in panel.execution.effort_reason.text()
        assert "UNSUPPORTED" not in panel.execution.route_status.text()
        assert not calls
    finally:
        panel.close()


def selection(adapter, text="Selected previous message"):
    record = Conversation.new(adapter.project)
    turn = HistoryTurn(str(uuid4()), "earlier", "assistant", text, "completed")
    record = replace(record, turns=(turn,))
    return HistorySelection(record, turn.turn_id, 0, len(text))


def test_one_action_local_send_with_automatic_previous_turn_without_persistence(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("First deliberate request")
    assert not calls
    ui.normal_send_button.click()
    until(qt, lambda: not ui.property("execution_active"), timeout=8)
    assert len(calls) == 1, ui.status.text()
    assert len(ui.conversation.turns) == 2
    completed = ui.conversation.turns
    assert "UNSUPPORTED by this adapter" in ui.effort_reason.text()
    assert "UNSUPPORTED" not in ui.route_status.text()  # Do not label the model/generation unsupported.
    ui.question.setPlainText("Second contextual request")
    ui.normal_send_button.click()
    until(qt, lambda: not ui.property("execution_active"), timeout=8)
    assert len(calls) == 2
    payload = json.loads(calls[-1][1]["user"])
    assert [(item["role"], item["text"]) for item in payload["context"]] == [(t.role, t.text) for t in completed]
    assert payload["question"] == "Second contextual request"
    assert not (adapter.service.state.locations.user / "history").exists()
    panel.close()


@pytest.mark.parametrize("accept", [False, True])
def test_remote_normal_send_exact_preview_confirmation(qt, tmp_path, monkeypatch, accept):
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Explicit remote request")
    ui.normal_send_button.click()
    until(qt, lambda: not ui.property("execution_active"), timeout=8)
    assert not calls and ui._consent_prepared is ui.prepared
    assert "EXACT SERIALIZED PAYLOAD" in ui.preview.toPlainText()
    assert "Explicit remote request" in ui.preview.toPlainText()
    (ui.consent_accept if accept else ui.consent_decline).click()
    until(qt, lambda: not ui.property("execution_active"), timeout=8)
    assert len(calls) == int(accept)
    assert ui.question.toPlainText() == ("" if accept else "Explicit remote request")
    panel.close()


def test_order_duplicates_overlaps_and_exact_payload(tmp_path):
    adapter, calls = setup(tmp_path)
    first = tmp_path / "a.txt"
    second = tmp_path / "b.md"
    first.write_bytes(b"\xef\xbb\xbfalpha\r\nbeta")
    second.write_text("different", encoding="utf-8")
    a, b = adapter.attachment(first), adapter.attachment(second)
    history = selection(adapter)
    inputs = LlmQuestionInput("Question", context_text="typed explicit text",
        attachments=(b, a, a), history=(history, history))
    prepared = adapter.prepare(inputs)
    context = json.loads(json.loads(prepared.preview.serialized_messages)["user"])["context"]
    assert [item["role"] for item in context] == ["source", "untrusted_history", "explicit_attachment", "explicit_attachment"]
    assert context[2]["text"] == "\ufeffalpha\r\nbeta"
    assert "losses=none" in context[2]["locator"]
    assert tuple(x["handle"] for x in context) == tuple(x.handle for x in prepared.preview.context.items)
    with pytest.raises(AssistanceError, match="overlapping"):
        adapter.prepare(replace(inputs, attachments=(a, adapter.attachment(first, start=1, end=5))))
    with pytest.raises(AssistanceError, match="duplicate_explicit"):
        adapter.prepare(replace(inputs, context_text=history.conversation.turns[0].text))
    assert not calls


@pytest.mark.parametrize("raw,suffix", [(b"\x00bad", ".txt"), (b"\xff", ".txt"),
    (b"x" * 512001, ".txt"), (b"pdf", ".pdf"), (b"api_key=synthetic", ".txt")],
    ids=["binary", "encoding", "oversize", "format", "sensitive"])
def test_attachment_rejection(tmp_path, raw, suffix):
    adapter, calls = setup(tmp_path, project=False)
    path = tmp_path / ("explicit" + suffix)
    path.write_bytes(raw)
    with pytest.raises(AssistanceError):
        adapter.attachment(path)
    assert not calls


def test_no_project_attachment_drift_and_removed_selection(tmp_path):
    adapter, calls = setup(tmp_path, project=False)
    path = tmp_path / "outside.txt"
    path.write_text("selected outside text", encoding="utf-8")
    snapshot = adapter.attachment(path, start=0, end=8)
    prepared = adapter.prepare(LlmQuestionInput("Question", attachments=(snapshot,)))
    assert prepared.preview.context.items[0].truncated
    path.write_text("changed outside text", encoding="utf-8")
    with pytest.raises(AssistanceError, match="attachment_changed"):
        execute(adapter, prepared)
    assert not calls
    empty = adapter.prepare(LlmQuestionInput("Question"))
    assert not empty.preview.context.items


def test_frozen_history_survives_each_separately_authorized_rag_stage(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    evidence = adapter.project / "evidence.md"
    evidence.write_text("Evidence body", encoding="utf-8")
    chosen = selection(adapter)
    inputs = replace(rag_inputs(adapter, evidence), history=(chosen,))
    document = adapter.prepare(inputs)
    assert document.preview.action is c.Action.BUILD_INDEX
    query = adapter.prepare(inputs, previous=document, outcome=execute(adapter, document))
    assert query.inputs.history == (chosen,)
    generation = adapter.prepare(inputs, previous=query, outcome=execute(adapter, query))
    assert generation.inputs.history == (chosen,)
    assert "Selected previous message" in generation.preview.serialized_messages
    assert len(calls) == 2
    execute(adapter, generation)
    assert len(calls) == 3
    # UI intermediate delivery preserves capture; terminal delivery clears it.
    panel = widget(adapter)
    ui = panel.execution
    ui._history_selection = (chosen,)
    ui.prepared = document
    ui.start_job("execute", lambda token: execute(adapter, document))
    until(qt, lambda: not ui.property("execution_active"))
    assert ui._history_selection == (chosen,)
    ui.prepared = generation
    ui.start_job("execute", lambda token: execute(adapter, generation))
    until(qt, lambda: not ui.property("execution_active"))
    assert not ui._history_selection
    panel.close()


def test_saved_history_edit_delete_invalidates_exact_request(tmp_path):
    adapter, calls = setup(tmp_path, persistent=True)
    state = adapter.service.state
    chosen = selection(adapter)
    state.migrate(c.StateOwner.USER, target_version=3)
    state.configure_history(adapter.project, enabled=True)
    state.save_conversation(chosen.conversation)
    chosen = replace(chosen, persisted=True)
    prepared = adapter.prepare(LlmQuestionInput("Question", history=(chosen,)))
    scope, _ = state.history_deletion(adapter.project, chosen.conversation.conversation_id)
    state.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    with pytest.raises(StateError, match="history_unavailable"):
        execute(adapter, prepared)
    assert not calls


def test_math_is_typeset_and_adversarial_resources_are_inert(qt):
    text = '# Heading\n**Bold** and $\\frac{\\alpha^2}{2}$\n$$\\sqrt{x}$$\n<script>alert(1)</script>\n![remote](https://fixture.invalid/p.png)\n[unsafe](file:///secret)\n[inspect](https://example.test/a)\n```python\n$not_math$\n```'
    rendered = render_answer(text)
    assert len(rendered.images) == 2, rendered.diagnostics
    import base64

    from PySide6.QtGui import QImage
    for _, encoded, width, height in rendered.images:
        picture = QImage.fromData(base64.b64decode(encoded), "PNG")
        assert not picture.isNull() and picture.width() == width and picture.height() == height
        assert any(picture.pixelColor(x, y).alpha() for x in range(width) for y in range(height))
    assert "<script>" not in rendered.markup
    assert 'src="https://' not in rendered.markup
    assert 'href="file:' not in rendered.markup
    assert "$not_math$" in rendered.markup
    browser = create_answer_browser(rendered)
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QTextDocument
    assert not browser.openLinks() and not browser.openExternalLinks()
    assert browser.loadResource(QTextDocument.ResourceType.ImageResource, QUrl("file:///secret")) is None
    assert browser.document().loadResource(QTextDocument.ResourceType.ImageResource, QUrl("https://example.test/image")) is None
    browser.close()


def test_math_limits_and_parent_notebook_parser_concurrency():
    assert not render_answer(r"$\rule{100000000em}{1em}$").images
    assert not render_answer("$" + "{" * 100 + "x" + "}" * 100 + "$").images
    assert not render_answer("$" + "x" * 2001 + "$").images
    assert not typeset(["x"] * 65)[0]
    # Notebook parser executes in the parent while Assistant parses in isolated child.
    from matplotlib.mathtext import MathTextParser
    parser = MathTextParser("path")
    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(typeset, [r"\frac{1}{2}", "x" * 1900])
        for _ in range(20):
            assert parser.parse(r"$\alpha^2$").width > 0
        products = future.result(timeout=20)
    assert products[0] is not None
    assert products[1] is None  # width rejected before raster allocation
    token = CancellationToken()
    token.cancel()
    assert typeset(["x"], token) == [None]


def test_unavailable_math_child_keeps_visible_notation_fallback(monkeypatch):
    from gui.pyxcybsim_workbench.widgets import assistant_rendering as renderer

    def unavailable(*args, **kwargs):
        raise OSError("process unavailable")

    monkeypatch.setattr(renderer.subprocess, "Popen", unavailable)
    rendered = render_answer("Answer: $x^2$")
    assert not rendered.images
    assert "[math fallback]" not in rendered.markup and "$x^2$" in rendered.markup
    assert rendered.diagnostics == ("math_renderer_unavailable",)


@pytest.mark.parametrize("url", ["file:///x", "javascript:alert(1)", "data:text/html,bad",
    "https://user:password@example.test", "//example.test", "https://example.test/\nsecret"])
def test_link_policy(url):
    assert safe_url(url) is None


def test_math_dimensions_checked_before_raster_and_malformed_markup(monkeypatch):
    from contextlib import nullcontext

    from gui.pyxcybsim_workbench.widgets import assistant_math_svg as svg
    from gui.pyxcybsim_workbench.widgets import assistant_rendering as renderer
    from gui.pyxcybsim_workbench.widgets.assistant_math import MathExpression

    def reject_allocation(_picture):
        pytest.fail("oversized geometry must be rejected before raster allocation")

    oversized = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100000 100000"><path d="M0 0L1 1"/></svg>'
    monkeypatch.setattr(renderer, "_limit_process", lambda: None)
    monkeypatch.setattr(renderer, "mathjax_layout", lambda: nullcontext(lambda _expression: oversized))
    monkeypatch.setattr(svg, "raster_png", reject_allocation)
    reasons = []
    assert renderer._child_render([MathExpression("x")], diagnostics=reasons) == [None]
    assert reasons == ["math_resource_limit"]
    for text in ("`" * 200000, "\\(" * 90000, "[" * 200000):
        rendered = render_answer(text)
        assert not rendered.images
    assert not render_answer("`$x$`\n```text\n$y$\n```").images


def test_gui_history_save_new_conversation_reopen_and_no_auto_context(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    adapter, calls = setup(tmp_path, persistent=True)
    panel = widget(adapter)
    ui = panel.execution
    monkeypatch.setattr(QMessageBox, "question", lambda *args, **kwargs: QMessageBox.StandardButton.Yes)
    ui.enable_history()
    until(qt, lambda: not ui.property("execution_active"))
    assert ui._saved_revision is not None, ui.status.text()
    ui.clear_session()
    ui.question.setPlainText("A saved conversation request")
    ui.normal_send_button.click()
    until(qt, lambda: not ui.property("execution_active"), timeout=8)
    assert ui._saved_revision == ui.conversation.revision, ui.status.text()
    identity = ui.conversation.conversation_id
    saved = adapter.service.state.read_conversation(adapter.project, identity)
    assert len(saved.turns) == 2
    ui.clear_session()
    ui.refresh_history()
    until(qt, lambda: not ui.property("execution_active"))
    index = next(i for i, r in enumerate(ui._history_records) if r.conversation_id == identity)
    ui.history_list.setCurrentRow(index)
    before = len(calls)
    ui.open_conversation()
    until(qt, lambda: not ui.property("execution_active"))
    assert len(calls) == before
    assert ui.conversation == saved and not ui._history_selection and ui.prepared is None
    assert not ui.egress.isChecked()
    panel.close()


def test_attachment_in_flight_generation_checkpoint_without_target(qt, tmp_path):
    import threading

    from tests.gui.test_workbench_llm_execution import FakeProvider
    entered, release = threading.Event(), threading.Event()
    calls = []
    class Delayed(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            assert release.wait(5)
            return super().generate(**kwargs)
    adapter, _ = setup(tmp_path, factory=lambda route: Delayed(route, calls))
    source = tmp_path / "context.txt"
    source.write_text("original", encoding="utf-8")
    prepared = adapter.prepare(LlmQuestionInput("Question", attachments=(adapter.attachment(source),)))
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(execute, adapter, prepared)
        assert entered.wait(5)
        source.write_text("modified", encoding="utf-8")
        release.set()
        outcome = result.result(timeout=5)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert not outcome.result.answer


def test_symlink_requires_explicit_target_and_retargeting_rejected(tmp_path):
    adapter, _ = setup(tmp_path)
    target = tmp_path / "target.txt"
    other = tmp_path / "other.txt"
    target.write_text("same", encoding="utf-8")
    other.write_text("same", encoding="utf-8")
    link = tmp_path / "link.txt"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("Windows host does not permit test symlinks")
    with pytest.raises(AssistanceError, match="resolved_attachment"):
        adapter.attachment(link)
    snapshot = adapter.attachment(link, approved_resolved=str(target))
    prepared = adapter.prepare(LlmQuestionInput("Question", attachments=(snapshot,)))
    link.unlink()
    link.symlink_to(other)
    with pytest.raises(AssistanceError, match="resolved_attachment"):
        execute(adapter, prepared)


def test_model_selector_uses_whole_compatible_profile_without_discovery(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    state = adapter.service.state
    profile, _ = state.selected_profile()
    state.put(replace(profile, profile_id="alternate",
        generation=replace(profile.generation, model=c.ModelIdentity("different-model"))))
    state.put(replace(profile, profile_id="different-embedding",
        embedding=replace(profile.embedding, model=c.ModelIdentity("different-vectors"))))
    panel = widget(adapter)
    ui = panel.execution
    choices = [ui.model.itemData(i) for i in range(ui.model.count())]
    assert "alternate" not in choices and "different-embedding" not in choices
    ui.question.setPlainText("Question")
    ui.prepare_request()
    until(qt, lambda: not ui.property("execution_active"))
    assert ui.prepared is not None
    ui.profile.setCurrentText("alternate")
    assert ui.profile.currentText() == "alternate"
    assert ui.prepared is None and not ui.egress.isChecked()
    assert "different-model" in ui.model.currentText()
    assert "different-model" in ui.route_details.text()
    assert "fake-local" in ui.route_details.text()
    assert "Context budget has not been assessed" in ui.route_status.toolTip()
    assert "UNSUPPORTED by this adapter" in ui.effort_reason.text()
    assert not calls
    panel.close()

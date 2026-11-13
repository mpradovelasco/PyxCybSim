"""Automatic active-conversation continuity through actual Workbench callbacks."""
import json
import threading
from dataclasses import replace

import pytest
from test_workbench_llm_attachment_recovery import (
    accept,
    attach,
    click,
    send_to_consent,
)
from test_workbench_llm_attachment_recovery import (
    case as case,
)
from test_workbench_llm_attachment_recovery import (
    no_network as no_network,
)
from test_workbench_llm_attachment_recovery import (
    qt as qt,
)
from test_workbench_llm_execution import FakeProvider, until

from core.llm import contracts as c
from core.llm.providers.base import IncompleteGeneration, LLMResponse, ProviderDiagnostic
from gui.pyxcybsim_workbench.viewmodels.llm_assist import HistorySelection

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("exchanges", [4, 13])
def test_ordinary_followups_include_committed_dialogue_without_context_navigation(case, qt, exchanges):
    _, ui, _, calls = case
    expected = []
    questions = ("Remember alpha is the input.", "What was that input?", "Explain it further.", "Compare it with beta.")
    questions += tuple(f"Follow-up {i}: keep the same scientific conventions." for i in range(4, exchanges))
    for question in questions:
        ui.question.setPlainText(question)
        send_to_consent(qt, ui)
        assert len(calls) == len(expected) // 2
        assert ui.tabs.currentWidget() is ui.session
        assert f"{len(expected)} previous messages" in ui.capacity_status.text()
        accept(qt, ui)
        sent = json.loads(calls[-1][1]["user"])
        dialogue = [(item["role"], item["text"]) for item in sent["context"]
                    if item["role"] in {"user", "assistant"}]
        assert dialogue == expected
        assert sent["question"] == question
        expected.extend((("user", question), ("assistant", ui.conversation.turns[-1].text)))
        print("CHAT_C1_PAYLOAD=" + json.dumps(sent, ensure_ascii=True))
        assert not ui.question.toPlainText()
    assert len(ui.conversation.turns) == 2 * exchanges and len(calls) == exchanges


def sent_dialogue(calls):
    return [(item["role"], item["text"]) for item in json.loads(calls[-1][1]["user"])["context"]
            if item["role"] in {"user", "assistant"}]


def complete(qt, ui, question):
    ui.question.setPlainText(question)
    send_to_consent(qt, ui)
    accept(qt, ui)


def toggle_previous(qt, ui):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtTest import QTest
    menu = ui.conversation_context_button.menu()
    QTimer.singleShot(10, lambda: QTest.mouseClick(menu, Qt.MouseButton.LeftButton,
        pos=menu.actionGeometry(ui.include_previous_action).center()))
    click(ui.conversation_context_button)
    qt.processEvents()


@pytest.mark.parametrize("extension", [".py", ".modelspec", ".experimentspec"])
def test_exact_source_survives_followups_revalidation_and_explicit_removal(case, qt, monkeypatch, extension):
    _, ui, adapter, calls = case
    source = adapter.project / ("selected" + extension)
    original = ("# UTF-8 α😀\r\n" * 1400)
    source.write_bytes(original.encode("utf-8"))
    attach(qt, monkeypatch, ui, [source])
    complete(qt, ui, "Explain the attached model")
    first = ui.conversation.turns
    complete(qt, ui, "What units does that model use?")
    assert sent_dialogue(calls) == [(t.role, t.text) for t in first]
    assert [v["text"] for v in json.loads(calls[-1][1]["user"])["context"] if v["role"] == "explicit_attachment"] == [original]
    assert source.read_bytes() == original.encode("utf-8") and len(ui._attachments) == 1
    ui.question.setPlainText("Now review the current source")
    send_to_consent(qt, ui)
    stale = ui._consent_prepared
    current = "# current exact bytes α\r\n"
    source.write_bytes(current.encode("utf-8"))
    accept(qt, ui)
    assert len(calls) == 2 and "changed" in ui.notice.text().lower()
    assert ui._recoverable_draft == "Now review the current source"
    click(ui.restore_draft_button)
    attach(qt, monkeypatch, ui, [source])
    assert len(ui._attachments) == 1 and ui._attachments[0].text == current
    send_to_consent(qt, ui)
    assert ui._consent_prepared.preview.preview_hash != stale.preview.preview_hash
    accept(qt, ui)
    payload = json.loads(calls[-1][1]["user"])
    assert [v["text"] for v in payload["context"] if v["role"] == "explicit_attachment"] == [current]
    assert original not in calls[-1][1]["user"] and source.read_bytes() == current.encode("utf-8")
    turns = ui.conversation.turns
    ui.remove_snapshot(ui._attachments[0])
    assert ui.conversation.turns == turns
    complete(qt, ui, "Continue the discussion without the file")
    assert not any(v["role"] == "explicit_attachment" for v in json.loads(calls[-1][1]["user"])["context"])


def test_one_request_exclusion_invalidates_consent_then_restores_default(case, qt):
    _, ui, _, calls = case
    complete(qt, ui, "Remember alpha")
    ui.question.setPlainText("Independent question")
    send_to_consent(qt, ui)
    old = ui._consent_prepared
    toggle_previous(qt, ui)
    assert ui.prepared is None and ui._consent_prepared is None and not ui.include_previous_action.isChecked()
    assert ui.question.toPlainText() == "Independent question" and len(calls) == 1
    send_to_consent(qt, ui)
    assert ui._consent_prepared.preview.preview_hash != old.preview.preview_hash
    assert "excluded for this request" in ui.consent_summary.text()
    accept(qt, ui)
    assert not sent_dialogue(calls) and ui.include_previous_action.isChecked()
    expected = [(t.role, t.text) for t in ui.conversation.turns]
    complete(qt, ui, "Resume this conversation")
    assert sent_dialogue(calls) == expected


def test_explicit_history_overlap_keeps_exact_range_without_duplicate(case, qt):
    _, ui, _, calls = case
    complete(qt, ui, "A completed user question")
    record = ui.conversation
    ui._history_selection = (HistorySelection(record, record.turns[0].turn_id, 0, 11),)
    ui.update_context_status()
    complete(qt, ui, "Explain my explicitly pinned phrase")
    payload = json.loads(calls[-1][1]["user"])
    assert not sent_dialogue(calls)
    assert len(payload["context"]) == 1 and payload["context"][0]["text"] == record.turns[0].text[:11]
    assert payload["task"]["conversation"]["explicit_pairs"] == 1


@pytest.mark.parametrize("indices", [(3,), (5,), (1,), (0, 3)])
@pytest.mark.parametrize("exchanges", [3, 13])
def test_native_explicit_excerpts_interleave_without_expansion(case, qt, monkeypatch, indices, exchanges):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QInputDialog, QPushButton
    _, ui, adapter, calls = case
    source = adapter.project / "active.modelspec"
    raw = b"# exact active scientific source\r\n"
    source.write_bytes(raw)
    attach(qt, monkeypatch, ui, [source])
    for i in range(exchanges):
        complete(qt, ui, f"Completed question number {i+1}")
    record = ui.conversation
    for index in reversed(indices):
        menu = ui.conversation_context_button.menu()
        action = next(item for item in menu.actions() if item.text() == "Inspect sources and context…")
        QTimer.singleShot(10, lambda menu=menu, action=action: QTest.mouseClick(menu, Qt.MouseButton.LeftButton,
            pos=menu.actionGeometry(action).center()))
        click(ui.conversation_context_button)
        until(qt, lambda: ui._job is None)
        monkeypatch.setattr(QInputDialog, "getItem", lambda *a, index=index, **k: (a[3][index], True))
        monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("2:17", True))
        click(next(b for b in ui.findChildren(QPushButton) if b.text() == "Choose message from current conversation…"))
        click(ui.chat_button)
    ui.question.setPlainText("Q4 with my exact pinned ranges")
    send_to_consent(qt, ui)
    assert len(calls) == exchanges and ui._consent_prepared is not None
    assessment = ui._consent_prepared.preview.budget_assessment
    assert assessment.selected_count == 1 + len(indices)
    assert assessment.dialogue_count == 2 * (exchanges - len({i // 2 for i in indices}))
    authorized_payload = ui._consent_prepared.preview.serialized_messages
    accept(qt, ui)
    payload = json.loads(calls[-1][1]["user"])
    assert json.loads(authorized_payload)["user"] == calls[-1][1]["user"]
    expected = []
    for i, turn in enumerate(record.turns):
        if i in indices:
            expected.append(("untrusted_history", turn.text[2:17]))
        elif i // 2 not in {j // 2 for j in indices}:
            expected.append((turn.role, turn.text))
    assert [(x["role"], x["text"]) for x in payload["context"] if x["role"] != "explicit_attachment"] == expected
    assert [x["text"] for x in payload["context"] if x["role"] == "explicit_attachment"] == [raw.decode()]
    assert source.read_bytes() == raw and len(calls) == exchanges + 1
    print("MIXED_HISTORY_PAYLOAD=" + json.dumps(payload))


@pytest.mark.parametrize("floating,width,height", [(True, 420, 640), (True, 480, 700), (False, 480, 700)])
@pytest.mark.parametrize("intent", ["explain", "review"])
def test_long_route_combined_state_retains_readable_conversation(case, qt, monkeypatch, floating, width, height, intent):
    from test_workbench_llm_attachment_recovery import (
        test_combined_native_geometry_accessibility_and_details,
    )
    _, ui, adapter, _ = case
    profile, _ = adapter.service.state.selected_profile()
    model = "continuity-review-model-with-a-long-runtime-qualified-name"
    adapter.service.state.put(replace(profile, generation=replace(profile.generation, model=c.ModelIdentity(model))))
    ui.refresh_models()
    test_combined_native_geometry_accessibility_and_details(case, qt, monkeypatch, floating, width, height, intent)
    assert ui.session.viewport().height() >= (180 if height == 640 else 210)
    assert ui.question.height() >= 95 and "not included" in ui.notice.text()
    click(ui.request_details_button)
    qt.processEvents()
    assert ui.route_details.isVisible() and ui.route_details.wordWrap()
    assert model in ui.route_details.text()
    ui.request_details_dialog.reject()


@pytest.mark.parametrize("failure", ["failed", "incomplete"])
def test_failed_and_partial_answers_never_become_followup_authority(case, qt, failure):
    _, ui, adapter, calls = case
    complete(qt, ui, "Valid first question")
    good = ui.conversation.turns
    class Rejected(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(("generation", kwargs))
            if failure == "incomplete":
                raise IncompleteGeneration(reason="max_output_tokens", usage=c.Usage(output_tokens=800, reasoning_tokens=700),
                    visible_text="PARTIAL never accepted")
            raise ProviderDiagnostic("provider_configuration_invalid")
    adapter.service._route_factory = lambda route: Rejected(route, calls)
    complete(qt, ui, "REJECTED question")
    assert len(calls) == 2 and ui.conversation.turns[-1].status != "completed"
    adapter.service._route_factory = lambda route: FakeProvider(route, calls)
    complete(qt, ui, "Return to the valid conversation")
    assert sent_dialogue(calls) == [(t.role, t.text) for t in good]
    assert "REJECTED question" not in calls[-1][1]["user"] and "PARTIAL" not in calls[-1][1]["user"]


@pytest.mark.parametrize("action", ["cancel", "change_context"])
def test_cancelled_late_result_preserves_next_draft_and_committed_history(case, qt, action):
    _, ui, adapter, calls = case
    complete(qt, ui, "Committed question")
    good = ui.conversation
    entered, release, finished = threading.Event(), threading.Event(), threading.Event()
    class Delayed(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(("generation", kwargs))
            entered.set()
            assert release.wait(5)
            finished.set()
            return LLMResponse("LATE unaccepted answer", kwargs["model"], {})
    adapter.service._route_factory = lambda route: Delayed(route, calls)
    ui.question.setPlainText("Cancelled question")
    send_to_consent(qt, ui)
    click(ui.consent_accept)
    try:
        until(qt, entered.is_set)
        ui.question.setPlainText("Next draft survives")
        if action == "cancel":
            click(ui.cancel_button)
        else:
            toggle_previous(qt, ui)
            assert not ui.include_previous_action.isChecked()
    finally:
        release.set()
    until(qt, finished.is_set)
    assert ui.conversation == good and ui.question.toPlainText() == "Next draft survives"
    adapter.service._route_factory = lambda route: FakeProvider(route, calls)
    send_to_consent(qt, ui)
    accept(qt, ui)
    assert sent_dialogue(calls) == ([(t.role, t.text) for t in good.turns] if action == "cancel" else [])
    assert ui.include_previous_action.isChecked()
    assert "LATE" not in calls[-1][1]["user"] and "Cancelled question" not in calls[-1][1]["user"]


def test_model_route_and_navigation_changes_preserve_dialogue_require_new_consent(case, qt):
    from PySide6.QtTest import QTest
    _, ui, adapter, calls = case
    complete(qt, ui, "First model discussion")
    expected = [(t.role, t.text) for t in ui.conversation.turns]
    ui.question.setPlainText("Continue with another model")
    for page in (1, 2, 4, 5, 0):
        ui.navigate(page)
        until(qt, lambda: ui._job is None)
        assert ui.question.toPlainText() == "Continue with another model"
    send_to_consent(qt, ui)
    previous = ui._consent_prepared.preview.preview_hash
    ui.model.lineEdit().selectAll()
    QTest.keyClicks(ui.model.lineEdit(), "another-model")
    assert ui._consent_prepared is None and len(calls) == 1
    send_to_consent(qt, ui)
    assert ui._consent_prepared.preview.preview_hash != previous
    assert "another-model" in ui.consent_summary.text()
    accept(qt, ui)
    assert calls[-1][1]["model"] == "another-model" and sent_dialogue(calls) == expected
    profile, _ = adapter.service.state.selected_profile()
    route = replace(profile.generation, runtime=replace(profile.generation.runtime, endpoint="https://second.fixture.invalid"))
    adapter.service.state.put(replace(profile, profile_id="second-profile", generation=route))
    ui.refresh_selections()
    ui.question.setPlainText("Continue at this explicitly selected destination")
    ui.profile.setCurrentText("second-profile")
    send_to_consent(qt, ui)
    assert len(calls) == 2 and "https://second.fixture.invalid" in ui.consent_summary.text()
    accept(qt, ui)
    assert len(sent_dialogue(calls)) == 4


@pytest.mark.parametrize("saving", [False, True])
def test_new_conversation_isolation_and_explicit_reopen(case, qt, monkeypatch, saving):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QMessageBox
    _, ui, adapter, calls = case
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    if saving:
        profile, _ = adapter.service.state.selected_profile()
        adapter.service.state.put(replace(profile, persistent_payloads=True))
        state = adapter.service.state.read(c.StateOwner.USER)
        state["privacy"]["persistent_payloads"] = True
        adapter.service.state.save(c.StateOwner.USER, state)
        ui.enable_history()
        until(qt, lambda: ui._job is None)
    complete(qt, ui, "OLD conversation only")
    original = ui.conversation
    assert adapter.service.state.history_policy(adapter.project)["enabled"] is saving
    def discard():
        dialog = qt.activeModalWidget()
        if isinstance(dialog, QMessageBox):
            click(dialog.button(QMessageBox.StandardButton.Discard))
    QTimer.singleShot(20, discard)
    click(ui.clear_button)
    assert ui.conversation.conversation_id != original.conversation_id and not ui._attachments
    complete(qt, ui, "NEW conversation question")
    assert not sent_dialogue(calls) and "OLD conversation" not in calls[-1][1]["user"]
    if saving:
        ui.refresh_history()
        until(qt, lambda: ui._job is None)
        ui.history_list.setCurrentRow(next(i for i, r in enumerate(ui._history_records) if r.conversation_id == original.conversation_id))
        ui.open_conversation()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2 and not ui._attachments and not ui._history_selection
        complete(qt, ui, "Follow up on the reopened discussion")
        assert sent_dialogue(calls) == [(t.role, t.text) for t in original.turns]


@pytest.mark.parametrize("mode", ["manual", "auto"])
def test_long_known_budget_omits_only_old_pairs_with_visible_recovery(case, qt, mode):
    from tests.test_llm_conversation import policy
    _, ui, adapter, calls = case
    class Plain(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(("generation", kwargs))
            return LLMResponse("Accepted answer " + "a" * 200, kwargs["model"], {})
    adapter.service._route_factory = lambda route: Plain(route, calls)
    ui.output_mode.setCurrentIndex(1 if mode == "auto" else 0)
    ui._capacity_declarations = policy(adapter, 16000, output_mode=mode).declarations
    for i in range(12):
        complete(qt, ui, f"Question {i}: " + "q" * 200)
    ui.question.setPlainText("What happened recently?")
    send_to_consent(qt, ui)
    prepared = ui._consent_prepared
    selected = prepared.shared.conversation_selection
    assert selected.omitted_pairs > 0 and selected.enabled
    assert ui.notice.isVisible() and "older exchanges omitted" in ui.notice.text()
    assert "context" in ui.notice.text().lower() and "older exchanges omitted" in ui.consent_summary.text()
    assert prepared.preview.budget_assessment.effective_output_tokens <= ui.output.value()
    expected = [(t.role, t.text) for t in ui.conversation.turns[-len(selected.included_turns):]]
    accept(qt, ui)
    assert sent_dialogue(calls) == expected
    assert ui.notice.isVisible() and not ui.timer.isActive() and not ui.activity_timer.isActive()


@pytest.mark.parametrize("floating,width,height", [(True, 480, 700), (True, 420, 640), (False, 480, 700)])
def test_automatic_context_geometry_accessibility_and_focus(case, qt, monkeypatch, floating, width, height):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAccessible, QFont
    from PySide6.QtTest import QTest

    from tests.test_llm_context_plan import assert_reference
    from tests.test_llm_conversation import conversation
    window, ui, adapter, calls = case
    qt.setFont(QFont("Segoe UI", 10))
    dock = window._assistant_dock
    dock.setFloating(floating)
    if floating:
        dock.resize(width, height)
    else:
        window.resize(1360, height + 54)
        window.resizeDocks([dock], [width], Qt.Orientation.Horizontal)
    # The old 12-exchange fixture only overflowed the superseded eight-pair cap.
    # Exercise a genuine complete-input omission while retaining every original.
    ui.conversation = conversation(adapter, 500)
    ui.question.setPlainText("Continue the current discussion")
    send_to_consent(qt, ui)
    assert "older exchanges omitted" in ui.notice.text()
    prepared = ui._consent_prepared.shared
    assert len(prepared.conversation_selection.included_turns) > 16
    assert prepared.preview.budget_assessment.input_characters <= 160000
    # Consent is an existing overlay; measure the ordinary workspace after completion.
    accept(qt, ui)
    qt.processEvents()
    for control in (ui.conversation_context_button, ui.question, ui.profile, ui.selection_envelope):
        assert QAccessible.queryAccessibleInterface(control).text(QAccessible.Text.Name)
    for control in (ui.conversation_context_button, ui.question, ui.normal_send_button, ui.cancel_button, ui.notice):
        assert control.isVisible(), control.objectName() or control.accessibleName()
        assert ui.rect().contains(control.mapTo(ui, control.rect().topLeft()))
        assert ui.rect().contains(control.mapTo(ui, control.rect().bottomRight()))
    assert ui.question.height() >= 65
    assert ui.session.viewport().height() >= (140 if height == 640 else 195)
    ui.conversation_context_button.setFocus()
    QTest.keyClick(ui.conversation_context_button, Qt.Key.Key_Tab)
    assert not ui.conversation_context_button.hasFocus() and ui.focusWidget() is not None
    print("CHAT_C1_GEOMETRY=" + json.dumps(dict(floating=floating, viewport=[dock.width(), dock.height()],
        transcript=[ui.session.viewport().width(), ui.session.viewport().height()], composer=ui.question.height(),
        qpa=qt.platformName(), dpi=dock.screen().logicalDotsPerInch(), dpr=dock.devicePixelRatioF())))
    assert len(calls) == 1 and not ui.timer.isActive()
    assert len(ui.conversation.turns) == 1002
    assert_reference(adapter.service, prepared, monkeypatch)


def test_repeated_native_followup_preparation_latency_and_residency(case, qt, monkeypatch):
    import statistics
    import time

    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QTextBrowser, QWidget
    from test_workbench_llm_chat import memory_bytes
    _, ui, adapter, calls = case
    class Plain(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(("generation", kwargs))
            return LLMResponse("A short accepted scientific discussion, unvalidated.", kwargs["model"], {})
    adapter.service._route_factory = lambda route: Plain(route, calls)
    source = adapter.project / "active.modelspec"
    text = "# exact scientific source α\r\n" * 800
    source.write_bytes(text.encode("utf-8"))
    attach(qt, monkeypatch, ui, [source])
    samples, memory_before = [], memory_bytes()
    for index in range(15):
        ui.question.setPlainText(f"Follow-up {index}: discuss the same source")
        ticks = [time.perf_counter()]
        timer = QTimer()
        timer.setInterval(5)
        timer.timeout.connect(lambda ticks=ticks: ticks.append(time.perf_counter()))
        timer.start()
        send_to_consent(qt, ui)
        timer.stop()
        ticks.append(time.perf_counter())
        assert len(calls) == index and ui._consent_prepared is not None
        gaps = [1000 * (b-a) for a,b in zip(ticks[:-1],ticks[1:],strict=True)]
        samples.append(dict(send_to_consent_ms=1000*(ticks[-1]-ticks[0]), max_gap_ms=max(gaps),
            p95_gap_ms=sorted(gaps)[int(.95*(len(gaps)-1))]))
        accept(qt, ui)
        assert json.loads(calls[-1][1]["user"])["context"][0]["text"] == text
        assert not ui.timer.isActive() and not ui.activity_timer.isActive()
    memory_after = memory_bytes()
    elapsed = [s["send_to_consent_ms"] for s in samples]
    print("CHAT_C1_FOLLOWUP_PERFORMANCE=" + json.dumps(dict(qpa=qt.platformName(), dpi=ui.logicalDpiY(),
        dpr=ui.devicePixelRatioF(), viewport=[ui.width(),ui.height()], n=len(samples), samples=samples,
        median_ms=statistics.median(elapsed), p95_ms=sorted(elapsed)[int(.95*(len(elapsed)-1))],
        memory_before=memory_before,memory_after=memory_after,widgets=len(ui.findChildren(QWidget)),
        transcript_documents=len(ui.session.findChildren(QTextBrowser)),source_characters=len(text))))
    assert max(elapsed) < 5000 and memory_after-memory_before < 64*1024*1024
    assert max(s["p95_gap_ms"] for s in samples) < 150
    assert len(ui.session.findChildren(QTextBrowser)) <= 24


def test_large_exact_audit_is_available_on_demand_and_stale_text_is_cleared(case, qt):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    from tests.test_llm_conversation import conversation
    _, ui, adapter, calls = case
    ui.conversation = conversation(adapter, 500)
    ui.question.setPlainText("Inspect the complete prepared context")
    send_to_consent(qt, ui)
    prepared = ui._consent_prepared
    exact = adapter.preview_text(prepared)
    assert ui.preview.toPlainText() == exact and not calls
    assert not ui.preview.isVisible()
    assert ui.preview.document().isEmpty()
    click(ui.consent_details)
    qt.processEvents()
    assert ui.preview.isVisible()
    assert ui.preview.document().toPlainText() == exact
    ui.preview.setFocus()
    QTest.keyClick(ui.preview, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    assert ui.preview.textCursor().selectedText().replace("\u2029", "\n") == exact
    ui.question.setPlainText("Changed question invalidates the inspected preview")
    assert ui.prepared is None and ui._consent_prepared is None
    assert not ui.preview.toPlainText() and ui.preview.document().isEmpty()
    click(ui.chat_button)
    send_to_consent(qt, ui)
    current = ui._consent_prepared
    assert current.preview.preview_hash != prepared.preview.preview_hash
    assert not calls
    accept(qt, ui)
    assert len(calls) == 1
    assert calls[-1][1]["user"] == json.loads(current.preview.serialized_messages)["user"]

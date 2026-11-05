"""D4 combined fake scientific/document/recovery workflows, no paid calls."""
import json
import time
import tracemalloc
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.continuity import MAX_SUMMARY_CHARACTERS, budget_status, edit
from core.llm.providers.base import LLMResponse, effective_capabilities
from core.llm.rag import EmbeddingRecipe, EvidenceError
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_assistant_context_recovery import loss_case, open_loss
from tests.gui.test_workbench_context_continuity import choose_confirmation, panel_case
from tests.gui.test_workbench_continuity_smoke_recovery import assert_terminal_controls
from tests.gui.test_workbench_document_context import document_policy
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import FakeProvider, setup, until, widget
from tests.gui.test_workbench_sources_ux1 import qt as qt
from tests.test_llm_context_continuity import fixture, summary_text
from tests.test_llm_history import adaptive_exchange
from tests.test_llm_reduced_continuity import PIN

pytestmark = pytest.mark.sandbox


def declare(ui, adapter, window):
    profile, _ = adapter.service.state.selected_profile()
    ui.invalidate()
    ui._capacity_declarations = tuple(c.CapacityDeclaration(c.contract_hash(route), cap.endpoint, cap.api_flavor, window)
        for route in (profile.generation, *profile.fallback_routes)
        for cap in effective_capabilities(route, adapter.service.config))


def scientific_provider(adapter, calls):
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            compacting = "Maintain conversational continuity" in kwargs["system"]
            if compacting:
                assert "MANDATORY_DOCUMENT_MARKER" not in kwargs["user"]
            retained = (summary_text().replace("## Decisions\n", "## Decisions\n" + PIN + "\n")
                if PIN in kwargs["user"] else summary_text())
            text = (retained if compacting else
                "Unverified comparison: retain both hypotheses and the reported dose contradiction; no scientific execution occurred.")
            return LLMResponse(text, kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)


def test_initial_strict_then_multiple_large_documents_and_ordinary_continuation(qt, tmp_path):
    panel, ui, adapter, calls = panel_case(tmp_path)
    try:
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        summary, original = ui._continuity_summary, ui.conversation
        assert summary.fidelity == "strict" and len(calls) == 1
        scientific_provider(adapter, calls)
        ui.selection_envelope.setCurrentIndex(2)
        declare(ui, adapter, 1_000_000)
        texts = ("MANDATORY_DOCUMENT_MARKER PK CL=1.2 L/h; unverified.\n" * 3000,
                 "Alternative hypothesis μ EC50=2.5 ng/mL; contradictory prior claim.\n" * 2500)
        paths = tuple(adapter.project / f"scientific-{i}.txt" for i in range(2))
        for path, text in zip(paths, texts, strict=True):
            path.write_bytes(text.encode("utf-8"))
        ui._attachments = tuple(adapter.attachment(path, budget_policy=ui.budget_policy()) for path in paths)
        ui.question.setPlainText("Compare these documents with the preserved decisions; qualify uncertainties")
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2 and ui.conversation.turns[:len(original.turns)] == original.turns
        context = json.loads(calls[-1]["user"])["context"]
        assert all(sum(item["text"] == text for item in context) == 1 for text in texts)
        assert sum(summary.text in item["text"] for item in context) == 1
        assert "turn_hash" not in calls[-1]["user"] and "known_omissions" not in calls[-1]["user"]
    finally:
        panel.close()


def test_real_budget_pressure_auto_compacts_history_only_once_then_continues(qt, tmp_path):
    from PySide6.QtCore import Qt

    from tests.gui.test_workbench_source_context import write_source
    from tests.gui.test_workbench_sources_ux1 import row_for

    panel, ui, adapter, calls = panel_case(tmp_path)
    try:
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        scientific_provider(adapter, calls)
        for _ in range(4):
            ui.conversation = adaptive_exchange(ui.conversation)
        original = ui.conversation
        ui.refresh_session_selector()
        path = adapter.project / "pressure.txt"
        path.write_text("MANDATORY_DOCUMENT_MARKER explicit scientific context.\n" * 400, encoding="utf-8")
        ui._attachments = (adapter.attachment(path, budget_policy=ui.budget_policy()),)
        write_source(adapter, body="# EXPLICIT_SOURCE_MARKER\n")
        page = ui.sources_page
        page.set_discovery(adapter.discover_sources())
        page.candidates.item(row_for(page, "core/main.py")).setCheckState(Qt.CheckState.Checked)
        page.set_observations(adapter.consult_sources(page.discovery, page.selections()))
        ui.question.setPlainText("Continue the original question after recovering historical space")
        prepared = adapter.prepare(ui.inputs())
        assessment = prepared.preview.budget_assessment
        needed = max(row.estimated_input_units for row in assessment.routes) + assessment.effective_output_tokens
        declare(ui, adapter, needed + 500)
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 3, ui.notice.text()  # Initial strict, incremental auto, original question.
        assert ui._continuity_summary.generation == 2
        assert ui.conversation.turns[:len(original.turns)] == original.turns
        assert ui.conversation.turns[-2].text == "Continue the original question after recovering historical space"
        assert "MANDATORY_DOCUMENT_MARKER" not in calls[1]["user"]
        assert "MANDATORY_DOCUMENT_MARKER" in calls[2]["user"]
        assert "EXPLICIT_SOURCE_MARKER" not in calls[1]["user"] and "EXPLICIT_SOURCE_MARKER" in calls[2]["user"]
    finally:
        panel.close()


def test_equal_omissions_reject_more_expensive_pending_context(qt, tmp_path, monkeypatch):
    adapter, calls, source = fixture(tmp_path, count=4)
    turns = list(source.turns)
    turns[0] = replace(turns[0], text="User reports 5 mg. synthetic.modelspec. " + " Background discussion." * 290)
    turns[2] = replace(turns[2], text="Keep the repeat trial requirement. " + " More background." * 300)
    source = replace(source, turns=tuple(turns))
    panel = widget(adapter)
    ui = panel.execution
    ui.conversation = source
    ui.refresh_session_selector()
    ui.output_preset.setCurrentIndex(3)
    draft = "Carry over the most recent experimental assumptions"
    ui.question.setPlainText(draft)

    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            assert "Maintain conversational continuity" in kwargs["system"]
            summary = summary_text()
            text = (summary + " Background discussion." * 300)[:MAX_SUMMARY_CHARACTERS]
            return LLMResponse(text, kwargs["model"], {})

    adapter.service._route_factory = lambda route: Provider(route, calls)
    try:
        adapter = ui.backend()
        without_oldest = adapter.prepare(replace(ui.inputs(), conversation=replace(source, turns=source.turns[2:])))
        assessment = without_oldest.preview.budget_assessment
        declare(ui, adapter, assessment.routes[0].estimated_input_units + assessment.effective_output_tokens + 1100)
        baseline = adapter.prepare(ui.inputs())
        prepare = adapter.prepare
        candidates = []

        def observe(inputs, **kwargs):
            prepared = prepare(inputs, **kwargs)
            if inputs.continuity is not None:
                candidates.append(prepared)
            return prepared

        monkeypatch.setattr(adapter, "prepare", observe)
        for _ in range(2):
            ui.chat_send()
            until(qt, lambda: ui._job is None, timeout=8)
            assert len(calls) == len(candidates) == 1
            assert ui._continuity_summary is None and ui.conversation == source and ui.question.toPlainText() == draft
            assert "still needs more context space" in ui.notice.text()
            assert_terminal_controls(ui)
        before, after = baseline.shared.conversation_selection, candidates[0].shared.conversation_selection
        assert before.omitted_pairs == after.omitted_pairs == 1
        assert len(before.included_turns) == 6 and len(after.included_turns) == 4
        old, new = baseline.preview.budget_assessment, candidates[0].preview.budget_assessment
        assert new.input_characters > old.input_characters
        assert new.routes[0].estimated_input_units > old.routes[0].estimated_input_units
        assert new.serialized_request_bytes > old.serialized_request_bytes
        assert (candidates[0].preview.message_projections[0].wire_bytes
                > baseline.preview.message_projections[0].wire_bytes)
        assert new.effective_output_tokens == old.effective_output_tokens == 8192
        assert "continuity_summary_does_not_admit_request;binding=pending_input" in str(ui._audit_records)
    finally:
        panel.close()


@pytest.mark.parametrize(("selected_pair", "fits"), [(0, True), (1, True), (0, False)],
    ids=["oldest-fits", "prefix-fits", "oldest-under-pressure"])
def test_automatic_compaction_respects_explicit_history_before_remote_send(qt, tmp_path, selected_pair, fits):
    from PySide6.QtWidgets import QDialogButtonBox, QPushButton

    adapter, calls, source = fixture(tmp_path, count=3 + selected_pair, remote=True)
    turns = list(source.turns)
    selected_ordinal = 2 * selected_pair
    marker = "Explicit History selection with café μ. "
    selected = replace(turns[selected_ordinal], text=marker + turns[selected_ordinal].text)
    turns[selected_ordinal] = selected
    source = replace(source, turns=tuple(turns))
    panel = widget(adapter)
    ui = panel.execution
    ui.conversation = source
    ui.refresh_session_selector()
    ui.output_preset.setCurrentIndex(3)
    draft = "Review the exact selected historical exchange"
    ui.question.setPlainText(draft)
    scientific_provider(adapter, calls)
    try:
        choose_confirmation(ui, c.CompactionConfirmation.EACH)
        ui.automatic_compaction.setChecked(True)
        until(qt, lambda: ui._job is None)
        ui.show_history_selection(source)
        dialog = ui.history_selection_dialog
        dialog.turns.setCurrentRow(selected_ordinal)
        next(button for button in dialog.findChildren(QPushButton) if button.text() == "Add whole message").click()
        dialog.accept()
        history = ui.inputs().history
        assert len(history) == 1
        initial = ui.backend().prepare(ui.inputs())
        assessment = initial.preview.budget_assessment
        needed = assessment.routes[0].estimated_input_units + assessment.effective_output_tokens
        declare(ui, adapter, needed + 500 if fits else needed - 500)
        baseline = ui.backend().prepare(ui.inputs())
        assert baseline.shared.conversation_selection.explicit_pairs == 1
        assert (baseline.shared.conversation_selection.omitted_pairs == 0) is fits
        assert budget_status(baseline).needs_compaction

        ui.chat_send()
        until(qt, lambda: ui._job is None, timeout=8)
        assert not calls
        if not fits:
            ui.chat_send()
            until(qt, lambda: ui._job is None, timeout=8)
            assert not calls and ui._consent_prepared is None
            assert getattr(ui, "continuity_consent_dialog", None) is None
            assert ui.inputs().history == history and ui.conversation == source and ui.question.toPlainText() == draft
            assert "still needs more context space" in ui.notice.text()
            assert_terminal_controls(ui)
            return
        if selected_pair:
            compact = ui.continuity_consent_dialog
            assert compact is not None and ui._consent_prepared is None
            compact.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
            until(qt, lambda: ui._job is None, timeout=8)
            assert len(calls) == 1 and marker not in calls[0]["user"]
            assert tuple(ref.turn_id for ref in ui._continuity_summary.coverage) == tuple(
                turn.turn_id for turn in source.turns[:2])
        else:
            assert ui._continuity_summary is None
            assert "continuity_no_eligible_old_exchanges;binding=explicit_history" in str(ui._audit_records)
        assert getattr(ui, "continuity_consent_dialog", None) is None and ui._consent_prepared is not None
        ui.consent_accept.click()
        until(qt, lambda: ui._job is None, timeout=8)
        assert len(calls) == selected_pair + 1
        context = json.loads(calls[-1]["user"])["context"]
        assert sum(entry["text"] == selected.text for entry in context) == 1
        assert ui.conversation.turns[:-2] == source.turns and ui.conversation.turns[-2].text == draft
        assert_terminal_controls(ui)
    finally:
        panel.close()


@pytest.mark.parametrize("recent_fit", [True, False], ids=["recent-fits", "recent-omitted"])
def test_recompression_preflights_first_rag_stage(qt, tmp_path, recent_fit):
    from PySide6.QtWidgets import QDialogButtonBox

    adapter, calls, source = fixture(tmp_path, count=3, remote=True)
    oldest = source.turns[0]
    oldest = replace(oldest, text=oldest.text + " Discuss the old hypotheses." * 210)
    source = replace(source, turns=(oldest, *source.turns[1:]))
    panel = widget(adapter)
    ui = panel.execution
    ui.conversation = source
    ui.refresh_session_selector()
    draft = "Review the selected evidence for the pending scientific question"
    ui.question.setPlainText(draft)
    ui.output_preset.setCurrentIndex(3)
    evidence = adapter.project / "selected-evidence.txt"
    evidence_text = "Explicit selected synthetic experimental evidence."
    evidence.write_text(evidence_text, encoding="utf-8")
    mandatory = "Mandatory selected context for the evidence question. " * 45
    compacted = summary_text()
    older = compacted + " Prior hypothesis discussion." * 139

    class Provider(FakeProvider):
        def generate(self, **kwargs):
            if "Maintain conversational continuity" in kwargs["system"]:
                assert evidence_text not in kwargs["user"] and mandatory not in kwargs["user"]
                text = older if not calls else compacted
                calls.append(("compaction", kwargs))
                return LLMResponse(text, kwargs["model"], {})
            calls.append(("generation", kwargs))
            return LLMResponse("Discussion of the selected experimental evidence.", kwargs["model"], {})

    adapter.service._route_factory = lambda route: Provider(route, calls)

    def approve_compaction():
        until(qt, lambda: ui._job is None, timeout=8)
        dialog = ui.continuity_consent_dialog
        assert dialog is not None and ui._consent_prepared is None
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        until(qt, lambda: ui._job is None, timeout=8)

    try:
        choose_confirmation(ui, c.CompactionConfirmation.EACH)
        ui.automatic_compaction.setChecked(True)
        until(qt, lambda: ui._job is None)
        ui.compact_now()
        approve_compaction()
        previous = ui._continuity_summary
        assert previous is not None and previous.text == older
        ui.rag.setChecked(True)
        ui.sources.setPlainText(str(evidence))
        ui.dimension.setValue(2)
        ui.windows.setText("{}")
        ui.context.setPlainText(mandatory)

        shorter = edit(previous, compacted)
        direct = replace(ui.inputs(), rag_requested=False, evidence_paths=(), recipe=None, continuity=shorter)
        assessment = adapter.prepare(direct).preview.budget_assessment
        needed = assessment.routes[0].estimated_input_units + assessment.effective_output_tokens
        declare(ui, adapter, needed + 1300 if recent_fit else needed - 500)
        pending = ui.inputs()
        with pytest.raises(AssistanceError, match="^mandatory_prompt_and_output_exceed_model_budget"):
            adapter.prepare(pending)
        hypothetical = adapter.prepare(replace(pending, continuity=shorter))
        assert hypothetical.preview.action is c.Action.BUILD_INDEX
        assert hypothetical.preview.budget_assessment.operation is c.Operation.EMBEDDING
        admission = hypothetical.generation_admission
        assert admission.assessment.operation is c.Operation.GENERATION
        assert (admission.selection.omitted_pairs == 0) is recent_fit

        ui.chat_send()
        approve_compaction()
        assert [kind for kind, _ in calls] == ["compaction", "compaction"]
        if not recent_fit:
            assert ui._continuity_summary is previous and ui.inputs() == pending
            assert ui._consent_prepared is None and ui.conversation == source
            assert "still needs more context space" in ui.notice.text()
            assert "continuity_summary_does_not_admit_request;binding=conversation_coverage" in str(ui._audit_records)
            ui.chat_send()
            until(qt, lambda: ui._job is None, timeout=8)
            assert len(calls) == 2 and ui.inputs() == pending
            assert_terminal_controls(ui)
            return

        record = ui._continuity_summary
        assert record is not previous and record.text == compacted and record.coverage == previous.coverage
        for count, action in enumerate((c.Action.BUILD_INDEX, c.Action.QUERY_EMBEDDING, c.Action.SEND), start=2):
            assert ui._consent_prepared.preview.action is action and len(calls) == count
            assert ui._consent_prepared.inputs == replace(pending, continuity=record)
            ui.consent_accept.click()
            until(qt, lambda: ui._job is None, timeout=8)
            if action is not c.Action.SEND:
                ui.chat_send()
                until(qt, lambda: ui._job is None, timeout=8)
        assert [kind for kind, _ in calls] == ["compaction", "compaction", "embedding", "embedding", "generation"]
        assert [call["texts"] for _, call in calls[2:4]] == [[evidence_text], [draft]]
        context = json.loads(calls[-1][1]["user"])["context"]
        assert any(item["text"] == mandatory for item in context)
        assert any(evidence_text in item["text"] for item in context)
        assert ui.conversation.turns[:-2] == source.turns and ui.conversation.turns[-2].text == draft
        assert_terminal_controls(ui)
    finally:
        panel.close()


def test_reduced_fidelity_then_pending_remote_question_needs_separate_consent(qt, tmp_path):
    from PySide6.QtWidgets import QPushButton

    panel, ui, adapter, calls = loss_case(qt, tmp_path, remote=True)
    original, draft = ui.conversation, ui.question.toPlainText()
    scientific_provider(adapter, calls)
    try:
        dialog = open_loss(qt, ui)
        dialog.pins.setPlainText(PIN)
        dialog.prepare_pins.click()
        until(qt, lambda: ui._job is None)
        dialog.remote_permission.setChecked(True)
        dialog.proceed.click()
        until(qt, lambda: ui._job is None)
        summary = ui._continuity_summary
        assert summary and summary.fidelity == "reduced" and summary.pins
        assert len(calls) == 1 and ui.conversation == original and ui.question.toPlainText() == draft
        ui.inspect_continuity()
        inspector = ui.continuity_inspector
        inspector.text.setPlainText(summary.text.replace(PIN, ""))
        next(button for button in inspector.findChildren(QPushButton) if button.text() == "Apply summary edit").click()
        assert ui._continuity_summary is summary and ui.continuity_inspector is inspector and len(calls) == 1
        inspector.reject()
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1 and ui._consent_prepared is not None
        ui.consent_accept.click()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2 and ui.conversation.turns[-2].text == draft
        assert "Reduced fidelity" in calls[-1]["user"] and PIN in calls[-1]["user"]
    finally:
        panel.close()


def test_selection_then_mandatory_route_failure_has_working_recovery(qt, tmp_path):
    panel, ui, adapter, calls = panel_case(tmp_path)
    try:
        ui.compact_now()
        until(qt, lambda: ui._job is None)
        original, summary = ui.conversation, ui._continuity_summary
        scientific_provider(adapter, calls)
        ui.selection_envelope.setCurrentIndex(2)
        declare(ui, adapter, 100_000)
        paths = tuple(adapter.project / f"mandatory{i}.txt" for i in range(2))
        for path in paths:
            path.write_bytes(b"a" * 280_000)
        ui._attachments = tuple(adapter.attachment(p, budget_policy=ui.budget_policy()) for p in paths)
        draft = "Preserve this pending mandatory-document comparison"
        ui.question.setPlainText(draft)
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1 and ui._context_recovery_decision.cause == "selection"
        ui.invalidate()
        ui._attachments = (ui._attachments[0], adapter.attachment(paths[1], start=0, end=60_000, budget_policy=ui.budget_policy()))
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1 and ui._context_recovery_decision.cause == "mandatory documents"
        retry = ui.context_recovery_actions["retry"]
        assert retry is not ui.context_recovery_primary.defaultAction()
        assert retry not in ui.context_recovery_more.menu().actions()
        assert ui.conversation == original and ui._continuity_summary == summary and ui.question.toPlainText() == draft
        declare(ui, adapter, 1_000_000)
        ui.chat_send()
        until(qt, lambda: ui._job is None)
        assert len(calls) == 2 and ui.conversation.turns[-2].text == draft
    finally:
        panel.close()


def test_complete_large_preparation_has_measured_resource_envelope(tmp_path):
    adapter, calls = setup(tmp_path)
    policy = document_policy(adapter, window=4_000_000)
    path = adapter.project / "allocation.txt"
    seed = 'μ 漢 😀 \\" CL=1.2 L/h\n'
    text = (seed * (500_000 // len(seed) + 1))[:500_000]
    path.write_bytes(text.encode("utf-8"))
    snapshot = adapter.attachment(path, budget_policy=policy)
    started = time.perf_counter()
    tracemalloc.start()
    prepared = adapter.prepare(LlmQuestionInput("Analyze this mandatory document", attachments=(snapshot,), budget_policy=policy))
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    elapsed = time.perf_counter() - started
    print("D4_PREPARATION=" + json.dumps(dict(characters=len(text), peak_traced_bytes=peak,
        seconds=elapsed, wire_bytes=prepared.preview.budget_assessment.serialized_request_bytes)))
    assert prepared.source_context[0].text == text and not calls
    assert peak < 96 * 1024 * 1024 and elapsed < 15


def test_large_document_retrieval_keeps_its_independent_resource_envelope(tmp_path):
    adapter, calls = setup(tmp_path)
    path = adapter.project / "large-evidence.txt"
    path.write_bytes(b"inert synthetic scientific source\n" * 20_000)
    inputs = LlmQuestionInput("Retrieve relevant fragments only", rag_requested=True,
        evidence_paths=(path,), recipe=EmbeddingRecipe(2), budget_policy=document_policy(adapter))
    with pytest.raises(EvidenceError, match="source_size_limit"):
        adapter.prepare(inputs)
    decision = adapter.context_recovery("source_size_limit")
    assert decision.cause == "retrieval resources" and "Documents preset does not raise" in decision.message
    assert "retry" not in decision.actions and not calls
    unknown = adapter.context_recovery("explicit_matching_model_budget_required")
    assert unknown.cause == "unknown capacity" and "settings" in unknown.actions

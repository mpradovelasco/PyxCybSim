"""D4 combined fake scientific/document/recovery workflows, no paid calls."""
import json
import time
import tracemalloc

import pytest

from core.llm import contracts as c
from core.llm.providers.base import LLMResponse, effective_capabilities
from core.llm.rag import EmbeddingRecipe, EvidenceError
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_assistant_context_recovery import loss_case, open_loss
from tests.gui.test_workbench_context_continuity import panel_case
from tests.gui.test_workbench_document_context import document_policy
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import FakeProvider, setup, until
from tests.gui.test_workbench_sources_ux1 import qt as qt
from tests.test_llm_context_continuity import summary_text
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

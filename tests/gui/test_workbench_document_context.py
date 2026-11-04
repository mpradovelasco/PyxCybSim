"""D1 exact document admission/ordinary authorization; deterministic providers."""
import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.providers.base import effective_capabilities
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import execute, setup, until, widget
from tests.gui.test_workbench_sources_ux1 import qt as qt

pytestmark = pytest.mark.sandbox


def document_policy(adapter, *, window=2_000_000):
    profile, _ = adapter.service.state.selected_profile()
    declarations = tuple(c.CapacityDeclaration(c.contract_hash(route), cap.endpoint, cap.api_flavor, window)
        for route in (profile.generation, *profile.fallback_routes)
        for cap in effective_capabilities(route, adapter.service.config))
    return c.BudgetPolicy(documents=c.DocumentResourcePolicy(), declarations=declarations)


def test_multiple_large_documents_remain_exact_and_authorized(tmp_path):
    adapter, calls = setup(tmp_path, remote=True)
    policy = document_policy(adapter)
    texts = ("CL=1.2 L/h; hypothesis not verified.\n" * 4000, "μ V=20 L; correction pending.\n" * 5000)
    paths = tuple(adapter.project / f"document{i}.txt" for i in range(2))
    for path, text in zip(paths, texts, strict=True):
        path.write_bytes(text.encode("utf-8"))
    snapshots = tuple(adapter.attachment(p, budget_policy=policy) for p in paths)
    inputs = LlmQuestionInput("Compare hypotheses, retain contradictions", attachments=snapshots, budget_policy=policy)
    prepared = adapter.prepare(inputs)
    assert [item.text for item in prepared.source_context] == list(texts)
    assert not calls
    with pytest.raises(AssistanceError, match="authorization_rejected"):
        adapter.service.authorize(prepared.shared, explicit_action=True, remote_egress_confirmed=False)
    assert execute(adapter, prepared, remote=True).result.status is c.CompletionStatus.COMPLETED
    assert len(calls) == 1
    paths[1].write_bytes((texts[1] + "changed").encode("utf-8"))
    with pytest.raises(AssistanceError, match="changed"):
        adapter.ensure_current(prepared)
    assert len(calls) == 1


def test_document_capacity_refusal_precedes_dispatch(tmp_path):
    adapter, calls = setup(tmp_path)
    path = adapter.project / "large.txt"
    path.write_bytes(b"a" * 200_000)
    policy = document_policy(adapter, window=40_000)
    snapshot = adapter.attachment(path, budget_policy=policy)
    with pytest.raises(AssistanceError, match="model_budget"):
        adapter.prepare(LlmQuestionInput("Analyze", attachments=(snapshot,), budget_policy=policy))
    assert not calls


def test_staged_requests_are_partial_and_individually_authorized(tmp_path):
    adapter, calls = setup(tmp_path, remote=True)
    path = adapter.project / "large.txt"
    text = "PK/PD assumptions; CL=1.2 L/h; EC50=2.5 ng/mL.\r\n" * 14000
    path.write_bytes(text.encode("utf-8"))
    policy = document_policy(adapter)
    plan = adapter.document_stages(path, characters=100_000, budget_policy=policy)
    assert plan.complete and len(plan.ranges) > 1 and not calls
    for index in (0, 1):
        snapshot = adapter.document_stage(path, plan, index, budget_policy=policy)
        prepared = adapter.prepare(LlmQuestionInput("Analyze this stage only", attachments=(snapshot,), budget_policy=policy))
        assert prepared.source_context[0].text == text[snapshot.start:snapshot.end]
        assert "partial analysis only" in prepared.source_context[0].locator
        assert execute(adapter, prepared, remote=True).result.status is c.CompletionStatus.COMPLETED
    assert len(calls) == 2
    path.write_text("changed", encoding="utf-8")
    with pytest.raises((AssistanceError, ValueError)):
        adapter.document_stage(path, plan, 0, budget_policy=policy)
    assert len(calls) == 2


def test_document_controls_and_stage_selection_preserve_draft(qt, tmp_path):
    from PySide6.QtWidgets import QComboBox, QPushButton
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    path = adapter.project / "science.txt"
    path.write_text("CL=1.2 L/h. Assumption, not measured.\n" * 8000, encoding="utf-8")
    ui.selection_envelope.setCurrentIndex(2)
    ui.question.setPlainText("Keep this pending question")
    ui._attachments = (adapter.attachment(path, start=0, end=100, budget_policy=ui.budget_policy()),)
    try:
        dialog = ui.show_document_strategies()
        plan_button = next(b for b in dialog.findChildren(QPushButton) if b.text() == "Plan staged reading locally")
        plan_button.click()
        until(qt, lambda: ui._job is None)
        stages = next(b for b in dialog.findChildren(QComboBox) if b.accessibleName() == "Explicit document stage")
        assert stages.count() > 1 and not calls
        next(b for b in dialog.findChildren(QPushButton) if b.text() == "Use selected stage as mandatory excerpt").click()
        until(qt, lambda: ui._job is None)
        assert ui._attachments[0].stage_plan is not None
        assert ui.question.toPlainText() == "Keep this pending question" and not calls
    finally:
        panel.close()


def test_streaming_attachment_cancel_and_changed_ranges(tmp_path):
    adapter, calls = setup(tmp_path)
    path = adapter.project / "unicode.txt"
    path.write_text("漢😀" * 500_000, encoding="utf-8")
    policy = document_policy(adapter)
    value = adapter.attachment(path, start=100_000, end=100_500, budget_policy=policy)
    assert value.text == "漢😀" * 250 and value.byte_count > 512_000
    token = CancellationToken()
    token.cancel()
    with pytest.raises(AssistanceError, match="cancelled"):
        adapter.attachment(path, start=0, end=100, budget_policy=policy, cancellation=token)
    assert not calls

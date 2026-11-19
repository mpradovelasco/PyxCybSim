"""RDX-2 shared budgeting projections with isolated state and fake providers."""
import json
from dataclasses import replace

import pytest
from test_workbench_llm_execution import execute, preview, setup, widget
from test_workbench_llm_workflows import qt as qt

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.providers.base import IncompleteGeneration, capabilities, effective_capabilities
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput

pytestmark = pytest.mark.sandbox


def policy(adapter, **changes):
    profile, _ = adapter.service.state.selected_profile()
    declarations = tuple(c.CapacityDeclaration(c.contract_hash(route), cap.endpoint, cap.api_flavor, 1_000_000)
        for route in (profile.generation, *profile.fallback_routes)
        for cap in effective_capabilities(route, adapter.service.config))
    return c.BudgetPolicy(declarations=declarations, **changes)


def install_luna(adapter, *, runtime="openai"):
    route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("openai", "l1-1", "responses"),
        c.RuntimeIdentity(runtime, None, "https://api.openai.com/v1", c.Locality.REMOTE,
                          "official service", remote_tls_verified=True),
        c.ModelIdentity("gpt-6-luna"), capabilities("openai"))
    adapter.service.state.put(c.ResolvedProfile("luna", "1", c.ProfileKind.CLOUD, route, None, allow_remote_egress=True))
    user = adapter.service.state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    adapter.service.state.save(c.StateOwner.USER, user)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_reasoning_help_explains_the_exact_runtime_qualification(qt, tmp_path, monkeypatch, theme):
    from PySide6.QtGui import QAction, QTextCursor
    from PySide6.QtWidgets import QPlainTextEdit

    from gui.pyxcybsim_workbench.app import create_workbench_window
    from gui.pyxcybsim_workbench.services import llm_assist_service

    adapter, calls = setup(tmp_path)
    install_luna(adapter, runtime="openai-api")
    monkeypatch.setattr(llm_assist_service, "create_assistance_service", lambda root: adapter.service)
    window = create_workbench_window(project_root=adapter.project)
    window.show()
    try:
        window.findChild(QAction, "action_theme_" + theme).trigger()
        window.findChild(QAction, "action_llm_assist").trigger()
        ui = window._llm_assist_panel.execution
        ui.profile.setCurrentText("luna")
        ui.question.setPlainText("Keep this draft")
        assert ui.effort.toolTip() == ui.effort_help.toolTip()
        assert "Default omits the effort parameter" in ui.effort.toolTip()
        ui.effort_help.click()
        dialog = ui.reasoning_help_dialog
        assert dialog.windowTitle() == "Reasoning effort"
        dialog.resize(285, 200)
        explanation = dialog.findChild(QPlainTextEdit, "llm_reasoning_explanation")
        qt.processEvents()
        explanation.moveCursor(QTextCursor.MoveOperation.End)
        explanation.ensureCursorVisible()
        qt.processEvents()
        assert explanation.isReadOnly() and explanation.horizontalScrollBar().maximum() == 0
        assert explanation.viewport().rect().contains(explanation.cursorRect().center())
        text = explanation.toPlainText()
        assert "Response maximum" in text and "output allowance in tokens" in text
        assert "Default omits the effort parameter" in text and "default for the qualified route is medium" in text
        assert "Last evidence review: 2026-11-19" in text
        assert "Maintenance review recommended by 2026-12-19" in text
        assert "Capabilities do not expire by calendar." in text
        assert "offline serialization verified" in text and "Real provider accepted none, low" in text
        assert "behavioral effects are unverified" in text
        assert all(word not in text for word in ("Memory", "History", "Attachments"))
        assert ui.effort.count() == 7 and ui.effort.isEnabled()
        assert ui.request_details_dialog is None and ui.prepared is None and not calls
        assert ui.question.toPlainText() == "Keep this draft"
        dialog.reject()
        assert ui.reasoning_help_dialog is None
    finally:
        window.close()


def test_unknown_controls_reason_and_changed_ceiling_preserve_draft(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.question.setPlainText("Keep this draft")
        assert "UNSUPPORTED by this adapter" in ui.effort_reason.text()
        assert ui.effort.count() == 1 and not ui.effort.isEnabled()
        assert ui.output_mode.model().item(1).isEnabled()
        assert ui.selection_envelope.model().item(1).isEnabled()
        assert ui.inputs().budget_policy.allow_unverified_capacity
        prepared = preview(qt, ui)
        assert "unverified" in adapter.budget_summary(prepared)
        ui.output_preset.setCurrentIndex(2)
        assert ui.output.value() == 4096 and ui.prepared is None
        assert ui.question.toPlainText() == "Keep this draft" and not calls
        assert ui.result.toPlainText() == ""
    finally:
        panel.close()


def test_evidenced_effort_preview_consent_and_profile_switch(qt, tmp_path):
    from PySide6.QtCore import Qt

    from core.llm.profiles import with_favorite_models

    adapter, calls = setup(tmp_path)
    install_luna(adapter, runtime="openai-api")
    state = adapter.service.state
    state.put(with_favorite_models(state.selected_profile("luna")[0], ("unqualified-favorite",)))
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.profile.setCurrentText("luna")
        ui.question.setPlainText("Question")
        assert all(ui.effort.model().item(i).isEnabled() for i in range(1, 7))
        assert "accepted" in ui.effort.itemData(ui.effort.findText("low"), Qt.ItemDataRole.ToolTipRole)
        assert "unverified" in ui.effort.itemData(ui.effort.findText("max"), Qt.ItemDataRole.ToolTipRole)
        ui.effort.setCurrentText("max")
        prepared = preview(qt, ui)
        payload = json.loads(prepared.preview.serialized_messages)
        assert payload["parameters"]["reasoning_effort"] == "max"
        assert "offline serialization verified" in ui.effort_reason.text()
        with pytest.raises(AssistanceError, match="authorization_rejected"):
            adapter.service.authorize(prepared.shared, explicit_action=True)
        assert execute(adapter, prepared, remote=True).result.status is c.CompletionStatus.COMPLETED
        assert calls[-1][1]["reasoning_effort"] == "max"
        ui.refresh_capability_controls()
        assert ui.effort.currentText() == "max"
        ui.model.setCurrentIndex(ui.model.findText("unqualified-favorite"))
        assert ui.prepared is None and ui.effort.count() == 1 and ui.effort.currentText() == "Default"
        assert "not evidenced for this model" in ui.effort.toolTip()
        ui.model.setCurrentIndex(0)
        assert ui.effort.count() == 7 and ui.effort.currentText() == "Default"
        ui.effort.setCurrentText("low")
        ui.profile.setCurrentText("fixture")
        assert ui.prepared is None and ui.question.toPlainText() == "Question"
        assert ui.effort.currentText() == "Default" and ui.inputs().reasoning_effort is None
        assert len(calls) == 1
    finally:
        panel.close()


def test_saved_sampling_options_require_explicit_none(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    install_luna(adapter, runtime="openai-api")
    state = adapter.service.state
    profile, _ = state.selected_profile("luna")
    sampling = c.ProfileParameters(temperature=.3, top_p=.8)
    state.put(replace(profile, parameters=sampling))
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.profile.setCurrentText("luna")
        ui.question.setPlainText("Question")
        assert [ui.effort.itemText(i) for i in range(ui.effort.count())] == ["Default", "none"]
        assert not ui.effort.model().item(0).isEnabled() and ui.inputs().reasoning_effort is None
        assert "Temperature/top-p conflicts" in ui.effort_help.toolTip()
        with pytest.raises(AssistanceError, match="reasoning_effort_sampling_conflict"):
            adapter.prepare(ui.inputs())
        ui.effort.setCurrentText("none")
        p = preview(qt, ui)
        parameters = json.loads(p.preview.serialized_messages)["parameters"]
        assert (parameters["reasoning_effort"], parameters["temperature"], parameters["top_p"]) == ("none", .3, .8)
        assert not calls and state.selected_profile("luna")[0].parameters == sampling
    finally:
        panel.close()


def test_declared_auto_summary_and_exact_output(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui._capacity_declarations = policy(adapter).declarations
        ui.refresh_models()
        ui.output_preset.setCurrentIndex(3)
        ui.output_mode.setCurrentIndex(1)
        ui.question.setPlainText("Question")
        prepared = preview(qt, ui)
        summary = adapter.preview_summary(prepared)
        assert "800 / selected ceiling 8,192" in summary and "DECLARED" in summary
        assert "Approximation" in summary
        assert "serialized_request_bytes" in adapter.preview_text(prepared)
        assert execute(adapter, prepared).result.status is c.CompletionStatus.COMPLETED
        assert calls[-1][1]["max_output_tokens"] == 800
        ui.output_mode.setCurrentIndex(0)
        assert ui.prepared is None and ui.question.toPlainText() == "Question"
    finally:
        panel.close()


def test_capacity_dialog_is_explicit_session_only(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QDialog, QSpinBox

    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    before = adapter.service.state.export(c.StateOwner.USER)
    try:
        def accept(dialog):
            for spin in dialog.findChildren(QSpinBox):
                spin.setValue(100_000)
            return QDialog.DialogCode.Accepted
        monkeypatch.setattr(QDialog, "exec", accept)
        ui.declare_capacity()
        assert len(ui._capacity_declarations) == 1
        assert ui._capacity_declarations[0].context_window == 100_000
        assert ui.output_mode.model().item(1).isEnabled()
        previous = ui._capacity_declarations
        monkeypatch.setattr(QDialog, "exec", lambda dialog: QDialog.DialogCode.Rejected)
        ui.declare_capacity()
        assert ui._capacity_declarations == previous
        assert adapter.service.state.export(c.StateOwner.USER) == before and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("suffix", [".py", ".modelspec", ".experimentspec"])
def test_selected_source_expansion_is_explicit_and_exact(tmp_path, suffix):
    adapter, calls = setup(tmp_path)
    path = adapter.project / ("synthetic" + suffix)
    source = "# Scientific source, Unicode α and units mg/h\n" * 1800
    path.write_bytes(source.encode("utf-8"))
    inputs = LlmQuestionInput("Explain supplied text", target_path=path,
        family="modelspec_linear" if suffix == ".modelspec" else None)
    with pytest.raises(AssistanceError, match="selected_artifact_exceeds_context_budget"):
        adapter.prepare(inputs)
    inputs = replace(inputs, budget_policy=policy(adapter, expanded_selection=True))
    prepared = adapter.prepare(inputs)
    assert json.loads(prepared.shared.composition.user)["context"][0]["text"] == source
    assert not calls and path.read_text(encoding="utf-8") == source


def test_incomplete_reaches_audit_without_successful_answer(tmp_path):
    adapter, calls = setup(tmp_path)
    class Partial:
        def __init__(self, route):
            self.route_identity = route
        def generate(self, **kwargs):
            calls.append(kwargs)
            raise IncompleteGeneration(reason="max_output_tokens", usage=c.Usage(output_tokens=800, reasoning_tokens=700),
                                       visible_text="Partial visible evidence")
    adapter.service._route_factory = Partial
    prepared = adapter.prepare(LlmQuestionInput("Question"))
    result = execute(adapter, prepared)
    assert result.result.status is c.CompletionStatus.INCOMPLETE and not result.result.answer
    assert result.incomplete.visible_text == "Partial visible evidence" and len(calls) == 1


@pytest.mark.parametrize("declaration", ["model_budget", "model_windows"])
def test_rag_declared_infeasible_generation_rejected_before_embedding_stage(tmp_path, declaration):
    from core.llm.context import ModelBudget
    from core.llm.rag import EmbeddingRecipe

    adapter, calls = setup(tmp_path)
    source = adapter.project / "evidence.txt"
    source.write_text("Synthetic evidence, units mg/h.\n", encoding="utf-8")
    profile, _ = adapter.service.state.selected_profile()
    values = ({"model_budget": ModelBudget(profile.generation.model, 100)}
              if declaration == "model_budget" else {"model_windows": (("fixture", 100),)})
    inputs = LlmQuestionInput("Question", evidence_paths=(source,), rag_requested=True,
                              recipe=EmbeddingRecipe(2), **values)
    with pytest.raises(AssistanceError, match="mandatory_prompt_and_output_exceed_model_budget"):
        adapter.prepare(inputs)
    assert not calls


@pytest.mark.parametrize("declaration", ["model_budget", "model_windows", "route_policy"])
def test_rag_capacity_is_frozen_across_authorized_stages(tmp_path, declaration):
    from test_workbench_llm_execution import rag_inputs
    from test_workbench_llm_ux2 import selection

    from core.llm.client import CancellationToken

    adapter, calls = setup(tmp_path)
    path = adapter.project / "evidence.md"
    source = "# First\n\nUnits mg/h.\n\n# Second\n\nSynthetic evidence.\n"
    path.write_text(source, encoding="utf-8")
    inputs = replace(rag_inputs(adapter, path), history=(selection(adapter),), context_text="Mandatory selected context")
    if declaration == "model_windows":
        inputs = replace(inputs, model_budget=None, model_windows=(("fixture", 64000),))
    elif declaration == "route_policy":
        inputs = replace(inputs, model_budget=None, budget_policy=policy(adapter))
    before = adapter.service.state.export(c.StateOwner.USER)
    documents = adapter.prepare(inputs)
    declared = documents.preview.request.budget_policy
    assert declared.declarations and not calls
    assert adapter.execute(documents, None, cancellation=CancellationToken()).status is c.CompletionStatus.FAILED
    assert not calls
    built = execute(adapter, documents)
    assert built.status is c.CompletionStatus.COMPLETED
    query = adapter.prepare(inputs, previous=documents, outcome=built)
    document_auth = adapter.service.authorize(documents.shared, explicit_action=True)
    assert adapter.execute(query, document_auth, cancellation=CancellationToken()).status is c.CompletionStatus.FAILED
    assert len(calls) == 1
    queried = execute(adapter, query)
    generation = adapter.prepare(inputs, previous=query, outcome=queried)
    for prepared in (documents, query, generation):
        assert prepared.preview.request.budget_policy == declared
        assert prepared.inputs.history == inputs.history
    for prepared in (documents, query):
        assessment = prepared.preview.budget_assessment
        assert assessment.operation is c.Operation.EMBEDDING and assessment.effective_output_tokens == 0
        assert all(row.context_window is None and row.capacity_provenance == "UNKNOWN" for row in assessment.routes)
    assessment = generation.preview.budget_assessment
    assert assessment.policy == declared and assessment.effective_output_tokens == 800
    assert all(row.capacity_provenance == "DECLARED" for row in assessment.routes)
    assert generation.source_context == documents.source_context
    supplied = json.loads(generation.shared.composition.user)["context"]
    assert "Selected previous message" in generation.shared.composition.user
    assert "Mandatory selected context" in generation.shared.composition.user
    evidence = generation.shared.bounded_evidence
    assert [item["text"] for item in supplied[len(generation.source_context):]] == [
        group.chunks[0].text for group in evidence.groups]
    assert execute(adapter, generation).result.status is c.CompletionStatus.COMPLETED
    assert [kind for kind, _ in calls] == ["embedding", "embedding", "generation"]
    assert path.read_text(encoding="utf-8") == source
    assert adapter.service.state.export(c.StateOwner.USER) == before


@pytest.mark.parametrize("declaration", ["model_budget", "model_windows"])
def test_rag_exact_mandatory_boundary_and_no_side_effect_rejection(tmp_path, monkeypatch, declaration):
    from test_workbench_llm_execution import rag_inputs

    from core.llm.cache import DiskCache
    from core.llm.context import ModelBudget

    adapter, calls = setup(tmp_path)
    path = adapter.project / "evidence.txt"
    path.write_text("Evidence", encoding="utf-8")
    direct_inputs = LlmQuestionInput("Question", context_text="Explicit units mg/h")
    direct = adapter.prepare(direct_inputs)
    boundary = direct.preview.budget_assessment.routes[0].estimated_input_units + 800
    inputs = replace(rag_inputs(adapter, path), question=direct_inputs.question, context_text=direct_inputs.context_text)
    def with_window(window):
        return (replace(inputs, model_budget=ModelBudget(inputs.model_budget.model, window))
                if declaration == "model_budget" else
                replace(inputs, model_budget=None, model_windows=(("fixture", window),)))
    exact = adapter.prepare(with_window(boundary))
    assert exact.preview.action is c.Action.BUILD_INDEX
    assert exact.preview.request.budget_policy.declarations[0].context_window == boundary
    def forbidden(*args, **kwargs):
        pytest.fail("rejected generation preflight reached a side effect")
    monkeypatch.setattr("gui.pyxcybsim_workbench.services.llm_assist_service.collect", forbidden)
    monkeypatch.setattr(DiskCache, "get", forbidden)
    monkeypatch.setattr(adapter.service.state, "save", forbidden)
    monkeypatch.setattr(adapter.service, "_route_factory", forbidden)
    with pytest.raises(AssistanceError, match="mandatory_prompt_and_output_exceed_model_budget"):
        adapter.prepare(with_window(boundary - 1))
    assert not calls


@pytest.mark.parametrize("variant", ["other_model", "same_model_runtime", "same_name_revision", "endpoint_fallback"])
def test_rag_all_generation_routes_are_assessed_early(tmp_path, variant):
    from test_workbench_llm_execution import rag_inputs

    from core.llm.context import ModelBudget

    adapter, calls = setup(tmp_path)
    profile, _ = adapter.service.state.selected_profile()
    path = adapter.project / "evidence.txt"
    path.write_text("Evidence", encoding="utf-8")
    if variant == "endpoint_fallback":
        adapter.service.config = replace(adapter.service.config, local_endpoint_fallbacks=("responses",))
    else:
        fallback = replace(profile.generation,
            runtime=replace(profile.generation.runtime, endpoint="http://127.0.0.1:9999"),
            model=c.ModelIdentity("smaller") if variant == "other_model" else profile.generation.model)
        if variant == "same_name_revision":
            fallback = replace(fallback, model=replace(fallback.model, revision="2"))
        adapter.service.state.put(replace(profile, fallback_routes=(fallback,)))
    inputs = rag_inputs(adapter, path)
    if variant == "other_model":
        inputs = replace(inputs, model_budget=replace(inputs.model_budget,
            fallback_budgets=(ModelBudget(fallback.model, 100),)))
        with pytest.raises(AssistanceError, match="mandatory_prompt_and_output_exceed_model_budget"):
            adapter.prepare(inputs)
    else:
        with pytest.raises(AssistanceError, match="explicit_fallback_route_capacities_required"):
            adapter.prepare(replace(inputs, model_budget=None, model_windows=(("fixture", 64000),)))
        if variant != "same_name_revision":
            with pytest.raises(AssistanceError, match="explicit_fallback_route_capacities_required"):
                adapter.prepare(inputs)  # Model-only declaration cannot identify two transports.
    exact = policy(adapter)
    assert len(exact.declarations) == 2
    for declarations in (exact.declarations[:1], (exact.declarations[0], replace(exact.declarations[1], context_window=100))):
        with pytest.raises(AssistanceError, match="explicit_matching_model_budget_required|mandatory_prompt_and_output"):
            adapter.prepare(replace(inputs, model_budget=None, budget_policy=replace(exact, declarations=declarations)))
    prepared = adapter.prepare(replace(inputs, model_budget=None, budget_policy=exact))
    assert prepared.preview.request.budget_policy == exact and not calls


def test_rag_unknown_or_conflicting_capacity_never_silently_selects_a_source(tmp_path):
    from test_workbench_llm_execution import rag_inputs

    adapter, calls = setup(tmp_path)
    path = adapter.project / "evidence.txt"
    path.write_text("Evidence", encoding="utf-8")
    inputs = rag_inputs(adapter, path)
    with pytest.raises(AssistanceError, match="explicit_matching_model_budget_required"):
        adapter.prepare(replace(inputs, model_budget=None))
    for conflicting in (replace(inputs, model_windows=(("fixture", 100),)),
                        replace(inputs, budget_policy=policy(adapter))):
        with pytest.raises(AssistanceError, match="choose_one_capacity_declaration_source"):
            adapter.prepare(conflicting)
    direct = adapter.prepare(LlmQuestionInput("Question"))
    assert not direct.preview.budget_assessment.capacity_complete and not calls


@pytest.mark.parametrize("change", ["capacity", "context", "effort", "source"])
def test_rag_stage_changes_invalidate_preparation_without_extra_calls(tmp_path, change):
    from test_workbench_llm_execution import rag_inputs

    from core.llm.client import CancellationToken
    from core.llm.rag import EvidenceError

    adapter, calls = setup(tmp_path)
    path = adapter.project / "evidence.txt"
    path.write_text("Evidence", encoding="utf-8")
    inputs = rag_inputs(adapter, path)
    prepared = adapter.prepare(inputs)
    auth = adapter.service.authorize(prepared.shared, explicit_action=True)
    built = execute(adapter, prepared)
    changed = inputs
    if change == "capacity":
        changed = replace(inputs, model_budget=replace(inputs.model_budget, context_window=32000))
        with pytest.raises(AssistanceError, match="stale_preparation"):
            adapter.execute(replace(prepared, inputs=changed), auth, cancellation=CancellationToken())
    elif change == "context":
        changed = replace(inputs, context_text="Different selected context")
    elif change == "effort":
        changed = replace(inputs, reasoning_effort="none")
    else:
        path.write_text("Changed evidence", encoding="utf-8")
    with pytest.raises((AssistanceError, EvidenceError)):
        adapter.prepare(changed, previous=prepared, outcome=built)
    assert len(calls) == 1


@pytest.mark.parametrize("floating", [False, True])
def test_native_narrow_budget_settings_keep_navigation(qt, tmp_path, monkeypatch, floating):
    from test_workbench_llm_ux1 import workbench

    window, _, calls = workbench(tmp_path, monkeypatch)
    window.show()
    window._toggle_assistant(True)
    dock = window._assistant_dock
    dock.setFloating(floating)
    if floating:
        dock.resize(480, 740)
    ui = window._llm_assist_panel.execution
    try:
        ui.question.setPlainText("Preserved draft")
        ui.navigate(0)  # R2 request controls live beside the conversation.
        qt.processEvents()
        assert ui.output_preset.isVisible() and ui.effort.isVisible()
        assert ui.effort.width() <= ui.width()
        ui.navigate(0)
        assert ui.question.toPlainText() == "Preserved draft"
        assert not ui.timer.isActive() and not calls
    finally:
        window.close()


@pytest.mark.parametrize("intent", [c.Intent.QUESTION, c.Intent.EXPLAIN, c.Intent.REFINE])
@pytest.mark.parametrize("reason,usage,visible,expected_reason", [
    ("max_output_tokens", c.Usage(input_tokens=12, output_tokens=800, reasoning_tokens=799),
     "Visible partial\x01\n" + "x" * 5000, "max_output_tokens"),
    ("content_filter", c.Usage(output_tokens=20, reasoning_tokens=10), "", "content_filter"),
    ("UNSAFE_VENDOR_REASON", c.Usage(), "Visible partial", "unspecified"),
    ("unknown", c.Usage(output_tokens=800), "api_key=private-fixture", "unspecified"),
], ids=["exhausted-bounded-visible", "filtered-no-visible", "unknown-reason-usage", "redacted-visible"])
def test_review_r1_incomplete_audit_preserves_sanitized_terminal_facts(
        tmp_path, monkeypatch, intent, reason, usage, visible, expected_reason):
    from dataclasses import asdict

    from core.llm.cache import DiskCache
    from gui.pyxcybsim_workbench.services.llm_assist_service import (
        format_assistance_outcome,
        workflow_sections,
    )

    adapter, calls = setup(tmp_path, persistent=True)
    adapter.service.config = replace(adapter.service.config, max_retries=2)
    class Partial:
        def __init__(self, route):
            self.route_identity = route
        def generate(self, **kwargs):
            calls.append(kwargs)
            failure = IncompleteGeneration(reason=reason, usage=usage, visible_text=visible)
            failure.hidden_reasoning = "HIDDEN_REASONING_NEVER_PRESENTED"
            failure.raw_body = "RAW_PROVIDER_BODY_NEVER_PRESENTED"
            raise failure from RuntimeError("UNSANITIZED_EXCEPTION_NEVER_PRESENTED")
    adapter.service._route_factory = Partial
    monkeypatch.setattr(DiskCache, "set", lambda *a, **k: pytest.fail("incomplete result cached"))
    path = adapter.project / "synthetic.py"
    path.write_text("amount_mg = 1\n", encoding="utf-8")
    inputs = LlmQuestionInput("Explain the selected source", intent=intent, mode=c.Mode.ADVANCED,
                              target_path=path, user_owned=True, output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    if intent is c.Intent.EXPLAIN and reason == "max_output_tokens":
        inputs = replace(inputs, max_output_tokens=8192, budget_policy=policy(adapter, output_mode="auto"))
    prepared = adapter.prepare(inputs)
    allowance = prepared.preview.budget_assessment.effective_output_tokens
    before = adapter.service.state.export(c.StateOwner.USER)
    outcome = execute(adapter, prepared)
    shared = outcome if intent is c.Intent.QUESTION else outcome.assistance
    assert shared.result.status is c.CompletionStatus.INCOMPLETE
    assert shared.result.candidate is None and not shared.result.answer
    assert not shared.result.scientific_validation_granted and not shared.result.validation
    assert shared.cached is not True and len(calls) == 1
    assert calls[0]["max_output_tokens"] == allowance
    assert allowance == (2048 if inputs.budget_policy.output_mode == "auto" else 800)
    assert adapter.service.state.export(c.StateOwner.USER) == before
    audit = format_assistance_outcome(outcome)
    diagnostic = shared.incomplete
    assert diagnostic.reason == expected_reason and diagnostic.usage == usage
    assert len(diagnostic.visible_text) <= 4096 and "\x01" not in diagnostic.visible_text
    for forbidden in ("HIDDEN_REASONING_NEVER_PRESENTED", "RAW_PROVIDER_BODY_NEVER_PRESENTED",
                      "UNSANITIZED_EXCEPTION_NEVER_PRESENTED", "UNSAFE_VENDOR_REASON", "private-fixture"):
        assert forbidden not in audit
    if intent is c.Intent.QUESTION:
        # Preserve the existing direct-question Audit serialization byte for byte.
        data = asdict(outcome)
        answer = data["result"].pop("answer")
        preface, evidence = audit.split("\n\nSTATUS / PROVENANCE\n", 1)
        assert preface.startswith("ANSWER (unvalidated model text; references are not evidence of file access)\n" + answer)
        assert "Model references and citations are unvalidated claims" in preface
        assert evidence == (json.dumps(data, ensure_ascii=False, indent=2)
            + "\nUnknown usage/cost remains null. No scientific or deterministic validation granted.")
    else:
        assert not outcome.validation and outcome.candidate_hash is None
        details = json.loads(dict(workflow_sections(outcome))["Provenance / diagnostics"])
        assert details["status"] == "incomplete"
        assert details["incomplete"] == asdict(diagnostic)
        assert details["usage"]["output_tokens"] == usage.output_tokens
        assert details["usage"]["reasoning_tokens"] == usage.reasoning_tokens
        assert "includes reasoning_tokens; do not add them" in details["usage_semantics"]
        assert f"Total output allowance: {allowance} tokens (including reasoning)." in audit
        failed = replace(outcome, assistance=replace(shared,
            result=replace(shared.result, status=c.CompletionStatus.FAILED)))
        assert json.loads(dict(workflow_sections(failed))["Provenance / diagnostics"])["status"] == "failed"


@pytest.mark.parametrize("mandatory", ["", "Selected context α😀"])
@pytest.mark.parametrize("copies", [1, 2])
def test_review_r1_final_rag_summary_uses_shared_group_facts(tmp_path, mandatory, copies):
    from core.llm.rag import EmbeddingRecipe

    adapter, calls = setup(tmp_path)
    text = "# Evidence\n\nWhole retrieved α😀 evidence.\n"
    paths = tuple(adapter.project / f"evidence-{i}.md" for i in range(copies))
    for path in paths:
        path.write_text(text, encoding="utf-8")
    inputs = LlmQuestionInput("Question", rag_requested=True, context_text=mandatory,
        evidence_paths=paths, recipe=EmbeddingRecipe(2), budget_policy=policy(adapter))
    documents = adapter.prepare(inputs)
    query = adapter.prepare(inputs, previous=documents, outcome=execute(adapter, documents))
    generation = adapter.prepare(inputs, previous=query, outcome=execute(adapter, query))
    assessment = generation.preview.budget_assessment
    selected = generation.shared.bounded_evidence.selection
    assert selected.mandatory_count == bool(mandatory)
    assert selected.mandatory_characters == len(mandatory)
    assert selected.admitted_groups == 1 and selected.admitted_locators == copies
    assert selected.admitted_characters == len(text) and selected.omitted_groups == 0
    assert assessment.selected_count == bool(mandatory) + 1
    assert assessment.selected_characters == len(mandatory) + len(text)
    summary = adapter.budget_summary(generation)
    assert f"Selection: {assessment.selected_count} items" in summary
    assert f"Mandatory context: {int(bool(mandatory))} items" in summary
    assert f"admitted retrieved evidence: 1 groups, {copies} locators, {len(text)} text characters" in summary
    assert "omitted retrieved groups: 0" in summary
    audit = adapter.preview_text(generation)
    details = json.loads(audit[audit.index("{"):].split("\n\nEXACT SERIALIZED PAYLOAD\n")[0])
    assert details["rag_selection"]["admitted_locators"] == copies
    assert details["budget_assessment"]["selected_count"] == assessment.selected_count
    adapter.ensure_current(generation)
    assert len(calls) == 2

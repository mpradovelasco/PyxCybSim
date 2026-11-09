"""UX2-A3 causal budget probes; no limit changes or real provider execution."""
import json
import socket
from dataclasses import asdict, replace

import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.context import BudgetError, serialized_size_assessment
from core.llm.providers.base import IncompleteGeneration, LLMResponse
from core.llm.source_context import SourceContextSelection
from gui.pyxcybsim_workbench.services.llm_assist_service import format_assistance_outcome
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_execution import FakeProvider, execute, setup
from tests.gui.test_workbench_llm_workflows import structured
from tests.gui.test_workbench_source_context import write_source
from tests.test_llm_conversation import conversation, policy

pytestmark = pytest.mark.sandbox


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("Budget diagnosis must remain synthetic/offline")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


def record(tmp_path, **values):
    text = json.dumps(values, ensure_ascii=True, default=str, sort_keys=True)
    (tmp_path / "budget-diagnosis.json").write_text(text, encoding="utf-8")
    print("UX2A_BUDGET_DIAGNOSTIC=" + text)


@pytest.mark.parametrize("size", [8 * 1024, 80 * 1024, 400 * 1024, 512001])
def test_acquisition_limit_is_distinct_from_selected_context_limit(tmp_path, size):
    adapter, calls = setup(tmp_path)
    raw = "#" + "x" * (size - 2) + "\n"
    write_source(adapter, body=raw)
    discovery = adapter.discover_sources()
    observations = adapter.consult_sources(discovery, discovery.candidates)
    observation = observations[0]
    if size > 512000:
        assert observation.fact is None and observation.diagnostic == "source_size_limit"
        record(tmp_path, source_bytes=size, phase="acquisition", rejection=observation.diagnostic)
    else:
        fact = observation.fact
        assert fact is not None and "".join(f.text for f in fact.content.fragments) == raw
        inputs = LlmQuestionInput("Explain the selected saved text", source_discovery=discovery,
            source_observations=observations,
            source_selections=(SourceContextSelection(fact, fact.content.fragments),),
            budget_policy=c.BudgetPolicy(expanded_selection=True, allow_unverified_capacity=True))
        if size > 96000:
            with pytest.raises(AssistanceError, match="explicit_context_budget_exceeded") as error:
                adapter.prepare(inputs)
            record(tmp_path, source_bytes=size, consulted_bytes=size, phase="context selection", rejection=str(error.value))
        else:
            prepared = adapter.prepare(inputs)
            payload = json.loads(prepared.shared.composition.user)
            assert [x["text"] for x in payload["context"] if x["role"] == "selected_source"] == [raw]
            assessment = prepared.preview.budget_assessment
            assert assessment.selected_characters == size
            assert assessment.routes[0].capacity_provenance == "UNKNOWN"
            record(tmp_path, source_bytes=size, phase="prepared", assessment=asdict(assessment))
    assert not calls


@pytest.mark.parametrize("intent,target", [(c.Intent.QUESTION, 800), (c.Intent.EXPLAIN, 2048)])
@pytest.mark.parametrize("mode", ["auto", "manual"])
def test_extended_ceiling_effective_output_and_fake_payload_are_distinct(tmp_path, intent, target, mode):
    calls = []
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(("generation", kwargs))
            return LLMResponse(structured(candidate=None), kwargs["model"], {})
    adapter, _ = setup(tmp_path, factory=lambda route: Provider(route, calls))
    path = write_source(adapter, body="# Inert synthetic text; units mg/h\n")
    inputs = LlmQuestionInput("Explain selected text", target_path=path, intent=intent,
        output_mode=c.OutputMode.PROMPT_ONLY_JSON,
        max_output_tokens=8192, budget_policy=policy(adapter, 64000, output_mode=mode))
    prepared = adapter.prepare(inputs)
    a = prepared.preview.budget_assessment
    expected = target if mode == "auto" else 8192
    assert a.output_ceiling == 8192 and a.effective_output_tokens == expected
    route = a.routes[0]
    assert route.capacity_provenance == "DECLARED" and route.capability.qualification is c.Support.UNKNOWN
    assert route.capability.evidence is None  # A declaration is not verification.
    outcome = execute(adapter, prepared)
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    assert len(calls) == 1 and calls[0][1]["max_output_tokens"] == expected
    record(tmp_path, model=route.capability.route.model.requested, endpoint=route.capability.endpoint,
        intent=intent.value, mode=mode, assessment=asdict(a), sent_output_tokens=expected,
        actual_usage=asdict(outcome.result.usage))


@pytest.mark.parametrize("window", [None, 32768])
def test_readable_source_does_not_establish_route_fit(tmp_path, window):
    adapter, calls = setup(tmp_path)
    path = write_source(adapter, body="#" + "x" * 81918 + "\n")
    budget = (c.BudgetPolicy(expanded_selection=True, allow_unverified_capacity=True) if window is None
              else replace(policy(adapter, window), expanded_selection=True))
    inputs = LlmQuestionInput("Discuss this text", target_path=path, budget_policy=budget)
    if window is None:
        prepared = adapter.prepare(inputs)
        assert not prepared.preview.budget_assessment.capacity_complete
        record(tmp_path, declared_window=None, result="bounded attempt; fit unverified",
            assessment=asdict(prepared.preview.budget_assessment))
    else:
        with pytest.raises((AssistanceError, BudgetError), match="mandatory_prompt_and_output_exceed_model_budget") as error:
            adapter.prepare(inputs)
        record(tmp_path, declared_window=window, source_chars=81920, phase="route context fit", rejection=str(error.value))
    assert not calls


def test_composed_escaped_input_limit_is_distinct_from_read_and_selection(tmp_path):
    adapter, calls = setup(tmp_path)
    # The selected body fits 96k, but JSON escaping contributes to composed input.
    path = write_source(adapter, body="#" + '"' * 81918 + "\n")
    with pytest.raises((AssistanceError, BudgetError), match="complete_prompt_exceeds_input_budget") as error:
        adapter.prepare(LlmQuestionInput("Explain", target_path=path,
            budget_policy=c.BudgetPolicy(expanded_selection=True, allow_unverified_capacity=True)))
    record(tmp_path, source_chars=81920, phase="complete composed input", rejection=str(error.value))
    assert not calls


def test_automatic_dialogue_omissions_are_explicit_and_payload_is_exact(tmp_path):
    adapter, calls = setup(tmp_path)
    inputs = LlmQuestionInput("Continue", conversation=conversation(adapter, 8, size=4000),
        budget_policy=policy(adapter, 20000))
    p = adapter.prepare(inputs)
    selection = p.shared.conversation_selection
    assert selection.omitted_pairs > 0 and p.preview.budget_assessment.omissions
    outcome = execute(adapter, p)
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    assert calls[0][1]["user"] == p.shared.composition.user
    record(tmp_path, phase="automatic recent dialogue", omitted_pairs=selection.omitted_pairs,
        included_messages=len(selection.included_turns), assessment=asdict(p.preview.budget_assessment))


def test_incomplete_reasoning_output_is_a_subset_and_not_an_accepted_answer(tmp_path):
    calls = []
    class Partial:
        def __init__(self, route):
            self.route_identity = route

        def generate(self, **kwargs):
            calls.append(kwargs)
            raise IncompleteGeneration(reason="max_output_tokens",
                usage=c.Usage(output_tokens=800, reasoning_tokens=700), visible_text="Partial synthetic evidence")

    adapter, _ = setup(tmp_path, factory=Partial)
    p = adapter.prepare(LlmQuestionInput("Synthetic question", max_output_tokens=8192,
        budget_policy=policy(adapter, 64000, output_mode="auto")))
    outcome = adapter.execute(p, adapter.service.authorize(p.shared, explicit_action=True), cancellation=CancellationToken())
    assert outcome.result.status is c.CompletionStatus.INCOMPLETE and not outcome.result.answer
    assert outcome.incomplete.usage.output_tokens == 800 and outcome.incomplete.usage.reasoning_tokens == 700
    assert len(calls) == 1 and calls[0]["max_output_tokens"] == 800  # No automatic budget increase/retry.
    audit = format_assistance_outcome(outcome)
    assert '"output_tokens": 800' in audit and '"reasoning_tokens": 700' in audit
    assert "Partial synthetic evidence" in audit and "max_output_tokens" in audit
    record(tmp_path, phase="fake provider incomplete", ceiling=8192, sent_output_tokens=800,
        usage=asdict(outcome.incomplete.usage), reason=outcome.incomplete.reason,
        accepted_answer=False, partial_retained_in_audit=bool(outcome.incomplete.visible_text))


def test_capacity_declaration_is_invalid_after_model_change(tmp_path):
    adapter, calls = setup(tmp_path)
    with pytest.raises((AssistanceError, BudgetError), match="capacity_declaration_route_mismatch") as error:
        adapter.prepare(LlmQuestionInput("Question", model_id="different-model", budget_policy=policy(adapter, 64000)))
    record(tmp_path, selected_model="different-model", phase="route declaration identity", rejection=str(error.value))
    assert not calls


def test_serialized_allocation_guard_is_a_separate_byte_limit(tmp_path):
    adapter, calls = setup(tmp_path)
    a = adapter.prepare(LlmQuestionInput("Question")).preview.budget_assessment
    with pytest.raises(BudgetError, match="canonical_serialized_request_limit") as error:
        serialized_size_assessment(a, 1048577)
    record(tmp_path, phase="synthetic serialized allocation boundary", actual_bytes=1048577, rejection=str(error.value))
    assert not calls

"""Synthetic continuity evidence; no real-model semantic qualification."""
from dataclasses import replace

import pytest

from core.llm import continuity as m
from core.llm import contracts as c
from core.llm.client import CancellationToken
from core.llm.providers.base import LLMResponse
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_execution import FakeProvider, setup
from tests.test_llm_history import adaptive_exchange

pytestmark = pytest.mark.sandbox


def summary_text():
    bodies = (
        "Compare the user-reported synthetic experiments and retain the planned checks.",
        "The user reports a dose of 5 mg; this has not been independently verified.",
        "Keep the original units and perform no scientific execution.",
        "The explanation is a hypothesis, not an established result.",
        "User reports 5 mg. Assistant previously claimed 7 mg; neither value is verified.",
        "synthetic.modelspec was mentioned; no file was read.",
        "Assistant claims remain unverified; no runtime validation was supplied.",
        "Resolve the dose discrepancy and check assumptions with the author.",
        "Conflicting 5 mg and 7 mg reports remain unresolved and attributed.",
    )
    return "\n\n".join("## " + heading + "\n" + body for heading, body in zip(m.SECTIONS, bodies, strict=True))


def fixture(tmp_path, *, count=8, remote=False):
    adapter, calls = setup(tmp_path, remote=remote)
    from core.llm.state import Conversation
    conversation = Conversation.new(str(adapter.project))
    for _ in range(count):
        conversation = adaptive_exchange(conversation)
    # Deliberately include both hypotheses/claims and exact scientific quantities.
    turns = list(conversation.turns)
    turns[0] = replace(turns[0], text="User reports 5 mg. synthetic.modelspec. " + "synthetic context " * 80)
    turns[1] = replace(turns[1], text="Unverified Assistant claim: 7 mg. " + "unverified detail " * 70)
    conversation = replace(conversation, turns=tuple(turns))
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse(summary_text(), kwargs["model"], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    return adapter, calls, conversation


def generate(adapter, source, previous=None, **kwargs):
    plan = m.plan(source, previous, **kwargs)
    prepared = adapter.service.prepare_continuity(plan)
    auth = adapter.service.authorize(prepared, explicit_action=True,
        remote_egress_confirmed=any(r.runtime.locality is c.Locality.REMOTE for r in prepared.preview.routes))
    outcome = adapter.service.execute_continuity(prepared, auth, resolve=lambda _: source,
        cancellation=CancellationToken())
    return m.from_generated(prepared, outcome, source), prepared


def test_semantic_summary_automatic_context_and_no_duplicate_pairs(tmp_path):
    adapter, calls, source = fixture(tmp_path)
    record, prepared = generate(adapter, source)
    assert len(calls) == 1
    assert prepared.generation.supplied_context[0].text.startswith("USER")
    inputs = LlmQuestionInput("Continue the pending question", conversation=source, continuity=record)
    value = adapter.prepare(inputs)
    texts = [item.text for item in value.shared.supplied_context]
    assert any(record.text in text for text in texts)
    serialized = value.preview.serialized_messages
    assert "turn_hash" not in serialized and "original_text" not in serialized and "lineage_root" not in serialized
    covered = {r.turn_id for r in record.coverage}
    selected = value.shared.conversation_selection
    assert all(p.turn_id not in covered for p in selected.positions)
    assert selected.eligible_pairs == 2 and selected.omitted_pairs == 0
    assert tuple(p.turn_id for p in selected.positions) == tuple(t.turn_id for t in source.turns[-4:])


def test_append_valid_edit_delete_invalid_and_uncovered_edit_valid(tmp_path):
    adapter, _, source = fixture(tmp_path)
    record, _ = generate(adapter, source)
    appended = adaptive_exchange(source)
    assert m.ensure_current(record, appended) == record
    turns = list(appended.turns)
    turns[-1] = replace(turns[-1], text="new unverified answer")
    m.ensure_current(record, replace(appended, turns=tuple(turns)))
    turns[0] = replace(turns[0], text="modified covered user fact")
    for invalid in (replace(appended, turns=tuple(turns)), replace(appended, turns=appended.turns[2:])):
        with pytest.raises(ValueError, match="covered_turn_changed"):
            m.ensure_current(record, invalid)


def test_successive_compactions_bound_lineage_and_keep_coverage(tmp_path):
    adapter, calls, source = fixture(tmp_path)
    record, _ = generate(adapter, source)
    for _ in range(11):
        source = adaptive_exchange(source)
        record, prepared = generate(adapter, source, record)
        text = prepared.original.original_text
        assert text.count("PREVIOUS UNVERIFIED SUMMARY") == 1
        assert "lineage_root" not in text and "turn_hash" not in text
        assert len(record.lineage) <= m.MAX_LINEAGE
    assert len(calls) == 12 and record.generation == 12
    assert record.archived_generations == 3 and record.lineage_root
    assert len(record.coverage) == len(source.turns) - 4


@pytest.mark.parametrize("level", list(m.LEVELS))
def test_levels_explicit_targets_and_scientific_fidelity(tmp_path, level):
    adapter, _, source = fixture(tmp_path)
    record, prepared = generate(adapter, source, level=level)
    assert record.level == level
    assert prepared.original.target_characters <= m.LEVELS[level].target_characters
    assert m.LEVELS[level].retained_detail in prepared.preview.request.persona.system_text
    assert "5 mg" in record.text and "7 mg" in record.text and "unverified" in record.text
    assert not prepared.preview.request.rag_requested and not prepared.generation.memory
    assert not prepared.generation.sources
    assert '"cache":false' in prepared.preview.serialized_messages


def test_bad_incomplete_generic_and_missing_quantities_leave_previous_intact(tmp_path):
    adapter, _, source = fixture(tmp_path)
    record, prepared = generate(adapter, source)
    from core.llm.assistance import AssistanceOutcome
    for text in ("generic summary", summary_text().replace("## Goals", "Goals"), summary_text().replace("5 mg", "five milligrams")):
        result = c.AssistanceResult(prepared.preview.request.request_id, prepared.preview.preview_hash,
            c.CompletionStatus.COMPLETED, text)
        with pytest.raises(ValueError):
            m.from_generated(prepared, AssistanceOutcome(result), source)
    assert record.text == summary_text()

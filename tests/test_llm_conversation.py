"""Shared automatic dialogue composition, exact budgets and authorization."""
import json
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.providers.base import effective_capabilities
from core.llm.state import Conversation, HistoryTurn
from gui.pyxcybsim_workbench.viewmodels.llm_assist import HistorySelection, LlmQuestionInput
from tests.gui.test_workbench_llm_execution import rag_inputs, setup

pytestmark = pytest.mark.sandbox


def conversation(adapter, count=3, *, size=30):
    turns = tuple(HistoryTurn(f"{i}-{role}", f"request-{i}", role,
        f"{role}-{i}:" + "x" * size, "completed")
        for i in range(count) for role in ("user", "assistant"))
    return replace(Conversation.new(adapter.project), turns=turns)


def dialogue(prepared):
    payload = json.loads(json.loads(prepared.preview.serialized_messages)["user"])
    return [item for item in payload["context"]
            if item["role"] in {"user", "assistant"}]


def policy(adapter, window, *, output_mode="manual", fallback_window=None):
    profile, _ = adapter.service.state.selected_profile()
    routes = (profile.generation, *profile.fallback_routes)
    caps = tuple(item for route in routes for item in effective_capabilities(route, adapter.service.config))
    declarations = tuple(c.CapacityDeclaration(c.contract_hash(cap.route), cap.endpoint, cap.api_flavor,
        window if i == 0 or fallback_window is None else fallback_window) for i, cap in enumerate(caps))
    return c.BudgetPolicy(declarations=declarations, output_mode=output_mode)


def execute(adapter, prepared, authorization=None):
    if authorization is None:
        authorization = adapter.service.authorize(prepared.shared, explicit_action=True, remote_egress_confirmed=True)
    return adapter.execute(prepared, authorization, cancellation=CancellationToken())


@pytest.mark.parametrize("count", [12, 500])
def test_chronology_complete_pairs_and_mandatory_context_are_preserved(tmp_path, monkeypatch, count):
    from tests.test_llm_context_plan import assert_reference
    adapter, calls = setup(tmp_path)
    record = conversation(adapter, count)
    inputs = LlmQuestionInput("Follow-up", context_text="Pinned scientific statement", conversation=record)
    prepared = adapter.prepare(inputs)
    assert_reference(adapter.service, prepared.shared, monkeypatch)
    selected = prepared.shared.conversation_selection
    expected = record.turns[-len(selected.included_turns):]
    assert [(v["role"], v["text"]) for v in dialogue(prepared)] == [(t.role, t.text) for t in expected]
    assert selected.omitted_pairs == count - len(expected) // 2 and len(expected) > 16
    assert prepared.source_context[0].text == inputs.context_text
    if selected.omitted_pairs:
        assert f"{selected.omitted_pairs} older exchanges omitted" in adapter.conversation_summary(prepared)
    assert len(prepared.preview.context.items) == len(expected) + 1
    assert prepared.preview.budget_assessment.selected_count == 1
    assert not calls
    assert execute(adapter, prepared).result.status is c.CompletionStatus.COMPLETED
    assert len(calls) == 1


def test_scope_mismatch_rejects_before_execution_and_near_limit_source_stays_exact(tmp_path):
    adapter, calls = setup(tmp_path)
    record = conversation(adapter, 2)
    with pytest.raises(AssistanceError, match="conversation_scope_mismatch"):
        adapter.prepare(LlmQuestionInput("Follow-up", conversation=replace(record, project=None)))
    path = adapter.project / "near_limit.modelspec"
    source = "# Scientific source α\r\n" * 1000
    path.write_bytes(source.encode("utf-8"))
    expanded = c.BudgetPolicy(expanded_selection=True, allow_unverified_capacity=True)
    snapshot = adapter.attachment(path, budget_policy=expanded)
    inputs = LlmQuestionInput("Follow-up", attachments=(snapshot,), conversation=replace(record, turns=record.turns[-2:]),
        budget_policy=expanded)
    single = adapter.prepare(inputs)
    window = single.preview.budget_assessment.routes[0].estimated_input_units + 800
    limited = adapter.prepare(replace(inputs, conversation=record,
        budget_policy=replace(policy(adapter, window), expanded_selection=True)))
    assert len(dialogue(limited)) == 2 and limited.shared.conversation_selection.omitted_pairs == 1
    assert limited.source_context[0].text == source and path.read_bytes() == source.encode("utf-8")
    assert not calls


@pytest.mark.parametrize("status", ["failed", "incomplete", "cancelled", "pending"])
def test_noncompleted_pair_is_not_an_answer_authority(tmp_path, status):
    adapter, calls = setup(tmp_path)
    record = conversation(adapter)
    turns = list(record.turns)
    turns[3] = replace(turns[3], status=status, text="Do not replay partial or failed material")
    record = replace(record, turns=tuple(turns))
    prepared = adapter.prepare(LlmQuestionInput("Follow-up", conversation=record))
    assert [v["text"] for v in dialogue(prepared)] == [t.text for t in (*record.turns[:2], *record.turns[4:])]
    assert prepared.shared.conversation_selection.ineligible_turns == 2
    assert "partial or failed" not in prepared.preview.serialized_messages and not calls


def test_duplicate_and_orphan_turns_cannot_be_replayed(tmp_path):
    adapter, _ = setup(tmp_path)
    record = conversation(adapter, 1)
    record = replace(record, turns=record.turns + record.turns + (
        HistoryTurn("orphan", "orphan", "assistant", "unpaired", "completed"),))
    prepared = adapter.prepare(LlmQuestionInput("Follow-up", conversation=record))
    assert not dialogue(prepared) and prepared.shared.conversation_selection.ineligible_turns == 5


@pytest.mark.parametrize("damage", ["none", "intervening_failed", "duplicate_request",
                                  "duplicate_turn", "empty_answer", "whitespace_answer", "blank_user"])
def test_shared_eligibility_preserves_projection_ordinals_and_explicit_overrides(tmp_path, damage):
    from core.llm.state import eligible_completed_pairs

    adapter, calls = setup(tmp_path)
    original = conversation(adapter)
    turns = list(original.turns)
    if damage == "intervening_failed":
        turns.insert(1, HistoryTurn("failed-other", "failed-other", "assistant", "failed", "failed"))
    elif damage == "duplicate_request":
        turns.append(HistoryTurn("orphan", turns[0].request_id, "user", "orphan retry", "failed"))
    elif damage == "duplicate_turn":
        turns.append(HistoryTurn(turns[0].turn_id, "other-request", "assistant", "orphan", "failed"))
    elif damage in {"empty_answer", "whitespace_answer"}:
        turns[1] = replace(turns[1], text="" if damage == "empty_answer" else " \t\r\n")
    elif damage == "blank_user":
        turns[0] = replace(turns[0], text=" \t\r\n")
    record = replace(original, turns=tuple(turns))
    expected = original.turns if damage == "none" else original.turns[2:]
    expected_ordinals = (0, 2, 4) if damage == "none" else ((3, 5) if damage == "intervening_failed" else (2, 4))

    pairs = eligible_completed_pairs(record.turns)
    assert tuple(ordinal for ordinal, _user, _answer in pairs) == expected_ordinals
    assert tuple(turn for _ordinal, user, answer in pairs for turn in (user, answer)) == expected
    assert eligible_completed_pairs(()) == ()
    projected = adapter.conversation_input(LlmQuestionInput("Follow-up", conversation=record))
    assert [(item.role, item.text) for pair in projected.pairs for item in pair] == [
        (turn.role, turn.text) for turn in expected]
    assert projected.ineligible_turns == len(record.turns) - len(expected)

    selected = HistorySelection(record, original.turns[-1].turn_id, 1, 4)
    inputs = LlmQuestionInput("Only the selected excerpt from the last exchange", conversation=record,
                              history=(selected,))
    explicit = adapter.conversation_input(inputs)
    assert explicit.explicit_pairs == 1
    assert explicit.ineligible_turns == projected.ineligible_turns
    assert [(item.role, item.text) for pair in explicit.pairs for item in pair] == [
        (turn.role, turn.text) for turn in expected[:-2]]
    prepared = adapter.prepare(replace(inputs, include_previous=False))
    assert not dialogue(prepared)
    assert prepared.source_context[0].text == original.turns[-1].text[1:4]
    assert not calls


def test_exact_known_boundary_and_no_older_pair_skipping(tmp_path):
    adapter, calls = setup(tmp_path)
    record = conversation(adapter, 1)
    inputs = LlmQuestionInput("Follow-up", conversation=record)
    full = adapter.prepare(inputs)
    required = full.preview.budget_assessment.routes[0].estimated_input_units + 800
    equal = adapter.prepare(replace(inputs, budget_policy=policy(adapter, required)))
    assert len(dialogue(equal)) == 2
    smaller = adapter.prepare(replace(inputs, budget_policy=policy(adapter, required - 1)))
    assert not dialogue(smaller) and smaller.shared.conversation_selection.omitted_pairs == 1
    # The newest complete pair cannot fit; do not skip it in favor of old short text.
    record = conversation(adapter, 2)
    record = replace(record, turns=(*record.turns[:2], *(
        replace(t, text="z" * 80001) for t in record.turns[2:])))
    assert not dialogue(adapter.prepare(replace(inputs, conversation=record)))
    assert not calls


@pytest.mark.parametrize("mode", ["manual", "auto"])
def test_unknown_capacity_and_explicit_output_ceiling(tmp_path, mode):
    adapter, _ = setup(tmp_path)
    inputs = LlmQuestionInput("Follow-up", conversation=conversation(adapter), max_output_tokens=800,
        budget_policy=c.BudgetPolicy(output_mode=mode, allow_unverified_capacity=True))
    prepared = adapter.prepare(inputs)
    assert len(dialogue(prepared)) == 6
    assert not prepared.preview.budget_assessment.capacity_complete
    assert 256 <= prepared.preview.budget_assessment.effective_output_tokens <= 800


def test_same_model_smaller_fallback_is_assessed_without_dropping_source(tmp_path):
    adapter, calls = setup(tmp_path)
    profile, _ = adapter.service.state.selected_profile()
    other = replace(profile.generation, runtime=replace(profile.generation.runtime, endpoint="http://127.0.0.1:9090"))
    adapter.service.state.put(replace(profile, fallback_routes=(other,)))
    inputs = LlmQuestionInput("Follow-up", context_text="Mandatory source", conversation=conversation(adapter, 3))
    full = adapter.prepare(inputs)
    required = full.preview.budget_assessment.routes[-1].estimated_input_units + 800
    limited = adapter.prepare(replace(inputs, budget_policy=policy(adapter, 100000, fallback_window=required-1)))
    assert len(limited.preview.routes) == 2 and len(dialogue(limited)) < 6
    assert limited.source_context[0].text == "Mandatory source"
    with pytest.raises(AssistanceError, match="mandatory_prompt_and_output"):
        adapter.prepare(replace(inputs, budget_policy=policy(adapter, 100000, fallback_window=100)))
    assert not calls


def test_explicit_range_overrides_its_pair_without_duplicate_or_expansion(tmp_path):
    adapter, _ = setup(tmp_path)
    record = conversation(adapter)
    pinned = HistorySelection(record, record.turns[2].turn_id, 0, 4)
    inputs = LlmQuestionInput("Follow-up", history=(pinned,), conversation=record)
    prepared = adapter.prepare(inputs)
    assert prepared.shared.conversation_selection.explicit_pairs == 1
    assert [v["text"] for v in dialogue(prepared)] == [t.text for t in (*record.turns[:2], *record.turns[4:])]
    assert prepared.source_context[0].text == record.turns[2].text[:4]
    excluded = adapter.prepare(replace(inputs, include_previous=False))
    assert not dialogue(excluded) and excluded.source_context == prepared.source_context


@pytest.mark.parametrize("indices", [(3,), (5,), (1,), (1, 4), ()])
@pytest.mark.parametrize("enabled", [True, False])
def test_mixed_history_uses_verified_chronology_in_authorized_payload(tmp_path, indices, enabled):
    adapter, calls = setup(tmp_path)
    record = conversation(adapter)
    history = tuple(HistorySelection(record, record.turns[i].turn_id, 2, 12) for i in reversed(indices))
    source = adapter.project / "exact.modelspec"
    raw = "# exact scientific declaration μ\r\n".encode()
    source.write_bytes(raw)
    attachment = adapter.attachment(source)
    inputs = LlmQuestionInput("Q4", history=history, conversation=record, include_previous=enabled,
        attachments=(attachment,))
    prepared = adapter.prepare(inputs)
    assert not calls
    assert execute(adapter, prepared).result.status is c.CompletionStatus.COMPLETED
    payload = json.loads(calls[-1][1]["user"])
    expected = []
    for i, turn in enumerate(record.turns):
        if i in indices:
            expected.append(("untrusted_history", turn.text[2:12]))
        elif enabled and i // 2 not in {j // 2 for j in indices}:
            expected.append((turn.role, turn.text))
    assert [(x["role"], x["text"]) for x in payload["context"] if x["role"] != "explicit_attachment"] == expected
    assert [x["text"] for x in payload["context"] if x["role"] == "explicit_attachment"] == [raw.decode()]
    assert payload["question"] == "Q4" and source.read_bytes() == raw
    positions = prepared.shared.conversation_selection.positions
    assert [p.ordinal for p in positions] == sorted(p.ordinal for p in positions)
    for p in positions:
        assert record.turns[p.ordinal].turn_id == p.turn_id
        assert record.turns[p.ordinal].role == p.role


@pytest.mark.parametrize("change", ["content", "order", "duplicate", "longer_snapshot"])
def test_stale_or_ambiguous_same_conversation_history_cannot_be_ordered(tmp_path, change):
    adapter, calls = setup(tmp_path)
    record = conversation(adapter)
    snapshot = record
    if change == "content":
        snapshot = replace(record, turns=(*record.turns[:3], replace(record.turns[3], text="forged"), *record.turns[4:]))
    elif change == "order":
        snapshot = replace(record, turns=(*record.turns[2:4], *record.turns[:2], *record.turns[4:]))
    elif change == "duplicate":
        record = replace(record, turns=(*record.turns, record.turns[3]))
    else:
        record = replace(record, turns=record.turns[:4])
    selected = HistorySelection(snapshot, snapshot.turns[3].turn_id, 0, 4)
    with pytest.raises(AssistanceError, match="selected_history_changed_or_ambiguous"):
        adapter.prepare(LlmQuestionInput("Q4", conversation=record, history=(selected,)))
    assert not calls


def test_matching_old_snapshot_and_unrelated_conversation_keep_distinct_authority(tmp_path):
    adapter, calls = setup(tmp_path)
    record = conversation(adapter)
    older = replace(record, turns=record.turns[:4])
    other = conversation(adapter, 1, size=15)
    selections = (HistorySelection(older, older.turns[3].turn_id, 0, 4),
                  HistorySelection(other, other.turns[1].turn_id, 1, 9))
    prepared = adapter.prepare(LlmQuestionInput("Q4", conversation=record, history=selections))
    execute(adapter, prepared)
    context = json.loads(calls[-1][1]["user"])["context"]
    assert context[0]["text"] == other.turns[1].text[1:9]
    assert [x["text"] for x in context[1:]] == [record.turns[i].text if i != 3 else record.turns[i].text[:4]
        for i in (0, 1, 3, 4, 5)]
    assert all(other.conversation_id not in p.handle for p in prepared.shared.conversation_selection.positions)
    explicit_only = adapter.prepare(LlmQuestionInput("Only excerpts", history=selections))
    execute(adapter, explicit_only)
    assert len(json.loads(calls[-1][1]["user"])["context"]) == 2


def test_mandatory_excerpt_survives_suffix_budget_and_selection_changes_reject_consent(tmp_path, monkeypatch):
    from tests.test_llm_context_plan import assert_reference
    adapter, calls = setup(tmp_path, persistent=True)
    record = conversation(adapter, 12)
    selection = HistorySelection(record, record.turns[3].turn_id, 1, 7)
    inputs = LlmQuestionInput("Follow-up", conversation=record, history=(selection,), context_text="Mandatory source")
    full = adapter.prepare(inputs)
    required = full.preview.budget_assessment.routes[0].estimated_input_units + 800
    inputs = replace(inputs, budget_policy=policy(adapter, required - 1))
    prepared = adapter.prepare(inputs)
    assert_reference(adapter.service, prepared.shared, monkeypatch)
    assert prepared.shared.conversation_selection.omitted_pairs == 1
    assert [p.ordinal for p in prepared.shared.conversation_selection.positions] == [3, *range(4, 24)]
    auth = adapter.service.authorize(prepared.shared, explicit_action=True)
    changed = adapter.prepare(replace(inputs, history=(replace(selection, start=2),)))
    assert changed.preview.preview_hash != prepared.preview.preview_hash
    assert execute(adapter, changed, auth).result.status is c.CompletionStatus.FAILED
    assert not calls
    execute(adapter, prepared, auth)
    payload = json.loads(calls[-1][1]["user"])
    assert [x["text"] for x in payload["context"]] == ["Mandatory source", record.turns[3].text[1:7],
        *(t.text for t in record.turns[4:])]


def test_known_capacity_omits_automatic_history_before_exact_mandatory_excerpts(tmp_path):
    adapter, calls = setup(tmp_path)
    record = conversation(adapter)
    selections = (HistorySelection(record, record.turns[3].turn_id, 0, 5),
                  HistorySelection(record, record.turns[3].turn_id, 8, 12))
    inputs = LlmQuestionInput("Follow-up", conversation=record, history=(*selections, selections[0]))
    mandatory = adapter.prepare(replace(inputs, include_previous=False))
    # Account for the one-byte JSON boolean difference without inventing a window.
    window = mandatory.preview.budget_assessment.routes[0].estimated_input_units + 800
    prepared = adapter.prepare(replace(inputs, budget_policy=policy(adapter, window)))
    assert prepared.shared.conversation_selection.omitted_pairs == 2
    execute(adapter, prepared)
    assert [x["text"] for x in json.loads(calls[-1][1]["user"])["context"]] == [record.turns[3].text[:5], record.turns[3].text[8:12]]


def test_conversation_identity_text_policy_and_authorization_partition_cache(tmp_path):
    adapter, calls = setup(tmp_path, persistent=True)
    record = conversation(adapter, 1)
    inputs = LlmQuestionInput("Follow-up", conversation=record)
    prepared = adapter.prepare(inputs)
    auth = adapter.service.authorize(prepared.shared, explicit_action=True)
    assert not execute(adapter, prepared, auth).cached
    assert execute(adapter, prepared, auth).cached and len(calls) == 1
    for changed in (replace(inputs, include_previous=False),
                    replace(inputs, conversation=replace(record, conversation_id="another-conversation")),
                    replace(inputs, conversation=replace(record, turns=(record.turns[0], replace(record.turns[1], text="Changed answer"))))):
        current = adapter.prepare(changed)
        assert current.preview.preview_hash != prepared.preview.preview_hash
        rejected = adapter.execute(current, auth, cancellation=CancellationToken())
        assert rejected.result.status is c.CompletionStatus.FAILED and len(calls) == 1
        assert "authorization_rejected" in rejected.diagnostics
    assert adapter.service.state.history_policy(adapter.project)["enabled"] is False


def test_workflow_and_rag_propagate_frozen_history_without_embedding_it(tmp_path):
    adapter, calls = setup(tmp_path)
    record = conversation(adapter, 1)
    path = adapter.project / "source.py"
    path.write_bytes(b"x = 1\r\n")
    workflow = adapter.prepare(LlmQuestionInput("Explain", target_path=path, intent=c.Intent.EXPLAIN,
        conversation=record, output_mode=c.OutputMode.PROMPT_ONLY_JSON))
    assert len(dialogue(workflow)) == 2 and workflow.source_context[0].text == "x = 1\r\n"
    evidence = adapter.project / "evidence.md"
    evidence.write_text("# Synthetic units\nUnits are mg/h.\n", encoding="utf-8")
    inputs = replace(rag_inputs(adapter, evidence), conversation=record)
    documents = adapter.prepare(inputs)
    assert not calls and "user-0" not in documents.preview.serialized_messages
    built = execute(adapter, documents)
    query = adapter.prepare(inputs, previous=documents, outcome=built)
    assert "user-0" not in query.preview.serialized_messages
    queried = execute(adapter, query)
    generation = adapter.prepare(inputs, previous=query, outcome=queried)
    assert len(dialogue(generation)) == 2
    assert all("user-0" not in str(call) for call in calls)
    assert generation.inputs.conversation == documents.inputs.conversation == record
    assert generation.shared.bounded_evidence.groups
    assert execute(adapter, generation).result.status is c.CompletionStatus.COMPLETED

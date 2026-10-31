"""Manual local derivation, original integrity and shared authorization pipeline."""
import json
from dataclasses import replace

import pytest

from core.llm import compaction as m
from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.state import Conversation, HistoryTurn
from gui.pyxcybsim_workbench.viewmodels.llm_assist import (
    HistorySelection,
    LlmQuestionInput,
    SessionHistoryOwner,
)
from tests.gui.test_workbench_llm_execution import setup
from tests.gui.test_workbench_llm_secondary_views import saving
from tests.test_llm_history import adaptive_exchange

pytestmark = pytest.mark.sandbox


def fixture(tmp_path, *, persisted=False):
    adapter, calls = setup(tmp_path, persistent=persisted)
    original = adaptive_exchange(adaptive_exchange(Conversation.new(adapter.project)))
    owner = adapter.history_owner = SessionHistoryOwner()
    owner.publish((original,))
    if persisted:
        saving(adapter).save_conversation(original, profile_id="fixture")
    selected = (HistorySelection(original, original.turns[1].turn_id, 1, 6, persisted),
                HistorySelection(original, original.turns[2].turn_id, 0, 8, persisted))
    return adapter, calls, original, selected


@pytest.mark.parametrize("method", ["extractive", "user_synthesis"])
def test_local_derivation_review_fidelity_order_and_original_integrity(tmp_path, method):
    adapter, calls, original, selected = fixture(tmp_path)
    before = original.revision
    record = m.create(tuple(reversed(selected)), method=method, text="My interpretation; not verified.")
    assert [r.ordinal for r in record.references] == [1, 2]
    assert record.schema_version == 1 and record.reviewed_at is None
    assert all(r.revision == before for r in record.references)
    assert "omitted_turns=2" in record.omissions[0]
    with pytest.raises(m.CompactionError, match="user_review_required"):
        m.supplied(record, adapter.resolve_history_reference)
    reviewed = m.review(record)
    supplied = m.supplied(reviewed, adapter.resolve_history_reference)
    assert supplied.text == m.rendered_text(reviewed)
    content = json.loads(supplied.text)
    if method == "user_synthesis":
        assert "not a literal quotation" in content["authority"]
        assert content["text"] == "My interpretation; not verified."
    else:
        assert all(r.excerpt in content["text"] for r in record.references)
    assert not calls and original.revision == before and original.turns == selected[0].conversation.turns
    assert not (adapter.service.state.locations.user / "history").exists()


@pytest.mark.parametrize("persisted", [False, True])
@pytest.mark.parametrize("change", ["append", "rename", "delete"])
def test_original_change_or_deletion_blocks_reuse_without_altering_derived(tmp_path, persisted, change):
    adapter, calls, original, selected = fixture(tmp_path, persisted=persisted)
    record = m.review(m.create(selected))
    unchanged = record.revision
    current = (None if change == "delete" else adaptive_exchange(original) if change == "append" else replace(original, title="Renamed"))
    if persisted:
        state = adapter.service.state
        if current is None:
            scope, _ = state.history_deletion(adapter.project, original.conversation_id)
            state.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
        else:
            state.save_conversation(current, profile_id="fixture", expected_revision=original.revision)
    else:
        adapter.history_owner.publish(() if current is None else (current,))
    with pytest.raises(m.CompactionError, match="original_(unavailable|stale)"):
        m.supplied(record, adapter.resolve_history_reference)
    assert record.revision == unchanged and not calls


def test_compaction_invalid_ranges_failed_turns_scope_forgery_and_limits(tmp_path):
    adapter, _, original, selected = fixture(tmp_path)
    for values in ((selected[0], selected[0]), (replace(selected[0], end=20000),),
                   (replace(selected[0], start=-1),)):
        with pytest.raises(m.CompactionError):
            m.create(values)
    failed = replace(original, turns=(HistoryTurn("u", "bad", "user", "bad", "failed"),))
    with pytest.raises(m.CompactionError, match="not_eligible"):
        m.create((HistorySelection(failed, "u", 0, 2),))
    with pytest.raises(m.CompactionError, match="text_limit"):
        m.create(selected, method="user_synthesis", text="x" * 12001)
    reviewed = m.review(m.create(selected))
    with pytest.raises(m.CompactionError, match="invalid"):
        m.supplied(replace(reviewed, text="Not the original extracts"), adapter.resolve_history_reference)
    forged = replace(reviewed.references[0], excerpt="forged")
    tampered = replace(reviewed, references=(forged, reviewed.references[1]))
    with pytest.raises(m.CompactionError):
        m.ensure_current(tampered, adapter.resolve_history_reference)


def test_shared_preview_payload_budget_new_authorization_and_no_automatic_future_use(tmp_path):
    adapter, calls, original, selected = fixture(tmp_path)
    record = m.review(m.create(selected, method="user_synthesis", text="User synthesis of the two selected spans."))
    inputs = LlmQuestionInput("Use my reviewed summary", compactions=(record,))
    prepared = adapter.prepare(inputs)
    assert not calls
    supplied = json.loads(json.loads(prepared.preview.serialized_messages)["user"])["context"]
    assert supplied[0]["text"] == m.rendered_text(record)
    auth = adapter.service.authorize(prepared.shared, explicit_action=True)
    changed = adapter.prepare(replace(inputs, compactions=()))
    assert changed.preview.preview_hash != prepared.preview.preview_hash
    outcome = adapter.execute(changed, auth, cancellation=CancellationToken())
    assert outcome.result.status is c.CompletionStatus.FAILED and not calls
    outcome = adapter.execute(prepared, auth, cancellation=CancellationToken())
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    assert calls[-1][1]["user"] == json.loads(prepared.preview.serialized_messages)["user"]
    next_request = adapter.prepare(LlmQuestionInput("Independent question"))
    assert not json.loads(json.loads(next_request.preview.serialized_messages)["user"])["context"]
    with pytest.raises(AssistanceError, match="compaction_original_unavailable"):
        adapter.history_owner.publish(())
        adapter.execute(prepared, auth, cancellation=CancellationToken())
    assert len(calls) == 1 and original.turns == selected[0].conversation.turns


def test_derived_context_cannot_silently_exceed_shared_budget(tmp_path):
    adapter, calls, _, selected = fixture(tmp_path)
    record = m.review(m.create(selected, method="user_synthesis", text="x" * 12000))
    # Provenance and review metadata count too; the exact text is never truncated.
    with pytest.raises(ValueError, match="explicit_context_budget_exceeded"):
        adapter.prepare(LlmQuestionInput("Budget", compactions=(record,)))
    assert not calls

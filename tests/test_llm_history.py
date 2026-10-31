"""Default-off USER history and shared-state compatibility; no provider calls."""
import hashlib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest

from core.llm import contracts as c
from core.llm.state import Conversation, HistoryTurn, StateError, StateStore
from tests.test_llm_profiles import locations, profile

pytestmark = pytest.mark.sandbox


def test_semantic_inventory_is_metadata_only_scoped_search_and_cancel(tmp_path, monkeypatch):
    from core.llm import state as module
    from core.llm.client import CancellationToken
    store = history_store(tmp_path)
    alpha = adaptive_exchange(Conversation.new(title="Alpha study"))
    beta = adaptive_exchange(Conversation.new(title="Beta study"))
    for record in (alpha, beta):
        store.save_conversation(record, profile_id="fixture")
    with monkeypatch.context() as patch:
        patch.setattr(module, "_decode_history", lambda *_: pytest.fail("Inventory expanded dialogue"))
        rows, diagnostics = store.list_conversations(summaries=True, query="ALPHA", limit=1)
        assert not diagnostics and len(rows) == 1
        assert rows[0].conversation_id == alpha.conversation_id and rows[0].turn_count == 2
        assert store.list_conversations(summaries=True, query="ALPHA", offset=1)[0] == ()
    token = CancellationToken()
    token.cancel()
    with pytest.raises(StateError, match="history_read_cancelled"):
        store.list_conversations(summaries=True, cancellation=token)


@pytest.mark.parametrize("summaries", [False, True])
def test_deep_corrupt_history_does_not_suppress_valid_neighbor(tmp_path, summaries):
    store = history_store(tmp_path)
    valid = adaptive_exchange(Conversation.new())
    store.save_conversation(valid, profile_id="fixture")
    broken = store._history_path(None, str(uuid4()))
    broken.write_text("[" * 2000 + "0" + "]" * 2000, encoding="utf-8")
    rows, diagnostics = store.list_conversations(summaries=summaries)
    assert tuple(r.conversation_id for r in rows) == (valid.conversation_id,)
    assert diagnostics == ("history_unavailable_corrupt_or_newer",)


def test_rename_preserves_original_turns_detects_external_updates_and_default_off(tmp_path):
    store = history_store(tmp_path)
    original = adaptive_exchange(adaptive_exchange(Conversation.new(title="Before")))
    store.save_conversation(original, profile_id="fixture")
    summary = store.list_conversations(summaries=True)[0][0]
    before, after = store.rename_conversation(None, original.conversation_id, "After",
        expected_storage_hash=summary.storage_hash, profile_id="fixture")
    assert before == original and after.turns == original.turns and after.created == original.created
    assert after.title == "After" and store.read_conversation(None, original.conversation_id) == after
    with pytest.raises(StateError, match="history_revision_changed_or_deleted"):
        store.rename_conversation(None, original.conversation_id, "Stale", expected_storage_hash=summary.storage_hash)
    summary = store.list_conversations(summaries=True)[0][0]
    store.configure_history(enabled=False)
    with pytest.raises(StateError, match="history_persistence_not_permitted"):
        store.rename_conversation(None, original.conversation_id, "Denied", expected_storage_hash=summary.storage_hash)
    assert store.read_conversation(None, original.conversation_id) == after


def test_semantic_maximum_inventory_does_not_expand_neighbors_and_cancels_between_files(tmp_path, monkeypatch):
    import time

    from core.llm.client import CancellationToken
    store = history_store(tmp_path)
    record = Conversation.new(title="Bounded inventory")
    for _ in range(180):
        record = adaptive_exchange(record, sources=12)
    store.save_conversation(record, profile_id="fixture")
    template = json.loads(store._history_path(None, record.conversation_id).read_bytes())
    physical = 0
    for index in range(100):
        identity = record.conversation_id if index == 0 else str(uuid4())
        payload = dict(template, conversation_id=identity)
        raw = json.dumps(payload, ensure_ascii=False).encode()
        physical += len(raw)
        store._history_path(None, identity).write_bytes(raw)
    assert physical <= store.history_policy()["limits"]["total_bytes"]
    start = time.perf_counter()
    rows, diagnostics = store.list_conversations(summaries=True, limit=60)
    elapsed = time.perf_counter() - start
    assert len(rows) == 60 and not diagnostics
    assert len(store.list_conversations(summaries=True, offset=60)[0]) == 40
    token, visited = CancellationToken(), []
    read = store._conversation_summary
    def cancel_after_three(*args):
        visited.append(args)
        value = read(*args)
        if len(visited) == 3:
            token.cancel()
        return value
    monkeypatch.setattr(store, "_conversation_summary", cancel_after_three)
    with pytest.raises(StateError, match="history_read_cancelled"):
        store.list_conversations(summaries=True, cancellation=token)
    assert len(visited) == 3
    print(f"RDX5_INVENTORY records=100 physical_bytes={physical} metadata_seconds={elapsed:.4f} cancelled_after=3")


def history_store(tmp_path):
    store = StateStore(locations(tmp_path))
    store.put(profile(persistent_payloads=True))
    user = store.read(c.StateOwner.USER)
    user["defaults"]["profile"] = "fixture"
    user["privacy"]["persistent_payloads"] = True
    store.save(c.StateOwner.USER, user)
    store.migrate(c.StateOwner.USER, target_version=3)
    store.configure_history(enabled=True)
    return store


def with_turn(record, text="explicit local text"):
    return replace(record, turns=record.turns + (HistoryTurn(str(uuid4()), "request", "user", text, "completed"),))


def adaptive_exchange(record, *, sources=0, include_dialogue=True):
    """The existing Workbench projection, without provider or source execution."""
    request = uuid4().hex
    index = len(record.turns) // 2
    refs = tuple((hashlib.sha256(t.text.encode()).hexdigest(),
        f"conversation={record.conversation_id}; turn={t.turn_id}; request={t.request_id}; status=completed")
        for t in record.turns if t.status == "completed") if include_dialogue else ()
    refs = tuple((hashlib.sha256(f"source {i}".encode()).hexdigest(),
        f"selected.modelspec; chars={i}:{i + 1}/16; revision=fixture") for i in range(sources)) + refs
    return replace(record, turns=(*record.turns,
        HistoryTurn(str(uuid4()), request, "user", f"Question {index}", "completed"),
        HistoryTurn(str(uuid4()), request, "assistant", f"Answer {index}", "completed",
            context_hashes=tuple(r[0] for r in refs), context_locators=tuple(r[1] for r in refs))))


def test_logical_revision_memo_is_per_immutable_record_and_absent_from_contract(monkeypatch):
    record = adaptive_exchange(adaptive_exchange(Conversation.new()))
    logical = asdict(record)
    expected = c.contract_hash(logical)
    assert record.revision == expected
    assert asdict(record) == logical

    def no_serialization(*args, **kwargs):
        raise AssertionError("An unchanged immutable record must reuse its logical digest")

    with monkeypatch.context() as patch:
        patch.setattr(json.JSONEncoder, "iterencode", no_serialization)
        assert record.revision == expected
        # Replacement creates a fresh lifetime even when all field values agree.
        with pytest.raises(AssertionError, match="logical digest"):
            _ = replace(record).revision
    changed = replace(record, title="A changed title")
    assert changed.revision == c.contract_hash(asdict(changed)) != expected
    assert record.revision == expected


@pytest.mark.parametrize("mutable_field", ["turns", "context_hashes", "context_locators"])
def test_mutable_caller_collections_never_reuse_a_stale_revision(mutable_field):
    record = with_turn(Conversation.new())
    if mutable_field == "turns":
        values = list(record.turns)
        record = replace(record, turns=values)
        new_value = replace(record.turns[0], turn_id=str(uuid4()), text="Later appended text")
    else:
        values = []
        record = replace(record, turns=(replace(record.turns[0], **{mutable_field: values}),))
        new_value = "a" * 64 if mutable_field == "context_hashes" else "selected.modelspec; chars=1:2"
    before = record.revision
    assert before == c.contract_hash(asdict(record))
    values.append(new_value)
    assert record.revision == c.contract_hash(asdict(record)) != before


def test_history_read_returns_a_completed_immutable_revision(tmp_path, monkeypatch):
    store = history_store(tmp_path)
    record = adaptive_exchange(Conversation.new())
    expected = store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    before = path.read_bytes()
    restored = store.read_conversation(None, record.conversation_id)
    assert restored == record and restored is not record

    def no_serialization(*args, **kwargs):
        raise AssertionError("Public read must finish the digest before returning to the presenter")

    monkeypatch.setattr(json.JSONEncoder, "iterencode", no_serialization)
    assert restored.revision == expected
    assert path.read_bytes() == before


def test_history_listing_does_not_compute_unneeded_logical_revisions(tmp_path, monkeypatch):
    store = history_store(tmp_path)
    record = adaptive_exchange(Conversation.new())
    store.save_conversation(record)

    def no_revision(self):
        raise AssertionError("History listing does not need the selected record's CAS digest")

    monkeypatch.setattr(Conversation, "revision", property(no_revision))
    records, diagnostics = store.list_conversations()
    assert records == (record,) and not diagnostics


@pytest.mark.parametrize("sources", [0, 1, 16])
def test_adaptive_provenance_roundtrip_autosave_manual_and_legacy(tmp_path, sources):
    store = history_store(tmp_path)
    record, revision = Conversation.new(), None
    for _ in range(13):
        record = adaptive_exchange(record, sources=sources)
        revision = store.save_conversation(record, expected_revision=revision)
        assert store.read_conversation(None, record.conversation_id) == record
        assert revision == record.revision
    assert len(record.turns[-1].context_hashes) == 24 + sources
    assert store.save_conversation(record, expected_revision=revision) == revision
    assert json.loads(store._history_path(None, record.conversation_id).read_text())['schema_version'] == 2


@pytest.mark.parametrize("count", [0, 1, 16])
def test_old_hash_only_records_load_without_rewrite(tmp_path, count):
    store = history_store(tmp_path)
    record = with_turn(Conversation.new())
    record = replace(record, turns=(replace(record.turns[0], context_hashes=("a" * 64,) * count),))
    store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    # Seed the independently specified legacy shape, not the current encoder.
    data = asdict(record)
    del data['turns'][0]['context_locators']
    path.write_text(json.dumps(data), encoding="utf-8")
    original = path.read_bytes()
    assert store.read_conversation(None, record.conversation_id) == record
    assert path.read_bytes() == original


@pytest.mark.parametrize("version", [1, 2])
def test_history_requires_object_root_even_for_valid_key_value_pairs(tmp_path, version):
    store = history_store(tmp_path)
    record = Conversation.new()
    for _ in range(10):
        record = adaptive_exchange(record)
    store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    data = asdict(record) if version == 1 else json.loads(path.read_bytes())
    path.write_text(json.dumps(list(data.items())), encoding="utf-8")
    with pytest.raises(StateError, match="history_unavailable_corrupt_or_newer"):
        store.read_conversation(None, record.conversation_id)


@pytest.mark.parametrize("version", [1, 2])
def test_history_rejects_wrong_root_identity_before_derived_locator_allocation(tmp_path, monkeypatch, version):
    from core.llm import state as history_state

    store = history_store(tmp_path)
    record = adaptive_exchange(Conversation.new(), include_dialogue=False)
    store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    data = asdict(record) if version == 1 else json.loads(path.read_bytes())
    data["conversation_id"] = "x" * 5000
    path.write_text(json.dumps(data), encoding="utf-8")

    def no_locator(*args):
        raise AssertionError("Wrong root identity must fail before deriving locators")

    monkeypatch.setattr(history_state, "_dialogue_locator", no_locator)
    with pytest.raises(StateError, match="history_unavailable_corrupt_or_newer"):
        store.read_conversation(None, record.conversation_id)


@pytest.mark.parametrize("long_request", [False, True])
def test_compact_atom_rejection_precedes_repeated_locator_allocation(tmp_path, monkeypatch, long_request):
    from core.llm import state as history_state

    store = history_store(tmp_path)
    record = Conversation.new()
    for _ in range(10):
        record = adaptive_exchange(record)
    store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    data = json.loads(path.read_bytes())
    if long_request:
        data["turns"][0]["request_id"] = "x" * 5000
    data["context_references"] = [data["context_references"][0]] * 100
    path.write_text(json.dumps(data), encoding="utf-8")
    original = history_state._dialogue_locator
    calls = 0

    def bounded_locator(*args):
        nonlocal calls
        calls += 1
        assert calls <= 2, "Reject malformed atoms before repeated string allocation"
        return original(*args)

    monkeypatch.setattr(history_state, "_dialogue_locator", bounded_locator)
    with pytest.raises(StateError, match="invalid_history_provenance"):
        store.read_conversation(None, record.conversation_id)
    assert calls == (1 if long_request else 2)


@pytest.mark.parametrize("damage", ["hash", "foreign", "unknown", "future", "request", "duplicate", "order", "unpaired", "sources", "missing", "role", "status"])
def test_extended_provenance_must_resolve_exactly_and_atomically(tmp_path, damage):
    store = history_store(tmp_path)
    record = Conversation.new()
    for _ in range(10):
        record = adaptive_exchange(record)
    revision = store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    before = path.read_bytes()
    hashes, locators = list(record.turns[-1].context_hashes), list(record.turns[-1].context_locators)
    if damage == "hash":
        hashes[0] = "f" * 64
    elif damage == "foreign":
        locators[0] = locators[0].replace(record.conversation_id, str(uuid4()))
    elif damage == "unknown":
        locators[0] = locators[0].replace(record.turns[0].turn_id, str(uuid4()))
    elif damage == "future":
        locators[0] = locators[0].replace(record.turns[0].turn_id, record.turns[-1].turn_id)
    elif damage == "request":
        locators[0] = locators[0].replace(record.turns[0].request_id, "wrong")
    elif damage == "duplicate":
        locators[-2:], hashes[-2:] = locators[:2], hashes[:2]
    elif damage == "order":
        locators.reverse()
        hashes.reverse()
    elif damage == "unpaired":
        locators.pop()
        hashes.pop()
    elif damage == "sources":
        locators = [f"source-{i}" for i in range(len(locators))]
    elif damage == "missing":
        locators.pop()
    damaged = replace(record, turns=(*record.turns[:-1], replace(record.turns[-1],
        context_hashes=tuple(hashes), context_locators=tuple(locators))))
    if damage in {"role", "status"}:
        first = replace(damaged.turns[0], **{damage: "assistant" if damage == "role" else "failed"})
        damaged = replace(damaged, turns=(first, *damaged.turns[1:]))
    with pytest.raises(StateError, match="invalid_history_provenance"):
        store.save_conversation(damaged, expected_revision=revision)
    assert path.read_bytes() == before
    assert store.read_conversation(None, record.conversation_id) == record


def test_extended_provenance_preserves_source_and_exact_explicit_excerpt_order(tmp_path):
    store = history_store(tmp_path)
    record = Conversation.new()
    for _ in range(13):
        record = adaptive_exchange(record, sources=1)
    answer = record.turns[-1]
    refs = list(zip(answer.context_hashes, answer.context_locators, strict=True))
    selected = record.turns[3]
    prefix = replace(record, turns=record.turns[:-2])
    excerpt = selected.text[1:4]
    locator = (f"history:{record.conversation_id}:{selected.turn_id}; role=assistant; "
               f"revision={prefix.revision}; chars=1:4/{len(selected.text)}")
    # Source, Q1/A1, exact A2 excerpt, Q3/A3 onward. Never expand A2.
    refs[3:5] = [(hashlib.sha256(excerpt.encode()).hexdigest(), locator)]
    answer = replace(answer, context_hashes=tuple(x[0] for x in refs), context_locators=tuple(x[1] for x in refs))
    record = replace(record, turns=(*record.turns[:-1], answer))
    store.save_conversation(record)
    restored = store.read_conversation(None, record.conversation_id)
    assert restored == record and restored.turns[-1].context_locators[3] == locator


def test_real_byte_quota_is_distinct_from_adaptive_reference_validation(tmp_path):
    store = history_store(tmp_path)
    record, revision = Conversation.new(), None
    for _ in range(50):
        record = adaptive_exchange(record, sources=1)
    revision = store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    original = path.read_bytes()
    store.configure_history(enabled=True,
        limits=dict(store.history_policy()["limits"], record_bytes=len(original)))
    large = record
    for _ in range(50):
        large = adaptive_exchange(large, sources=1)
    assert len(json.dumps(asdict(large), indent=2).encode()) > 1024 * 1024
    with pytest.raises(StateError, match="history_record_limit"):
        store.save_conversation(large, expected_revision=revision)
    assert path.read_bytes() == original and len(large.turns) == 200
    assert store.read_conversation(None, record.conversation_id) == record
    assert not (store.locations.user / "settings.lock").exists()


def test_500_exchanges_within_actual_quota_preserve_every_original(tmp_path):
    store = history_store(tmp_path)
    record = Conversation.new()
    for _ in range(500):
        # Valid retained history whose requests explicitly excluded dialogue.
        record = adaptive_exchange(record, sources=1, include_dialogue=False)
    revision = store.save_conversation(record)
    assert len(record.turns) == 1000
    assert store.read_conversation(None, record.conversation_id) == record
    assert store.save_conversation(record, expected_revision=revision) == revision
    with pytest.raises(StateError, match="invalid_history_record"):
        store.save_conversation(adaptive_exchange(record, include_dialogue=False), expected_revision=revision)


def test_oversized_original_content_rejects_before_payload_copy(monkeypatch):
    record = Conversation.new()
    for _ in range(7):
        record = with_turn(record, "x" * 170000)
    def forbidden_copy(*args, **kwargs):
        pytest.fail("Oversized originals must be rejected before constructing a full payload copy")
    monkeypatch.setattr("core.llm.state.asdict", forbidden_copy, raising=False)
    with pytest.raises(StateError, match="history_record_limit"):
        StateStore._validate_conversation(record)


@pytest.mark.parametrize("sources", [0, 1])
def test_exact_serialized_byte_boundary_with_unicode_and_extended_provenance(tmp_path, sources):
    store = history_store(tmp_path)
    record = Conversation.new()
    for _ in range(13):
        record = adaptive_exchange(record, sources=sources)
    record = replace(record, turns=(*record.turns[:-1], replace(record.turns[-1], text='UTF-8 μ😀\r\n"\\')))
    revision = store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    original = path.read_bytes()
    limits = dict(store.history_policy()['limits'], record_bytes=len(original))
    store.configure_history(enabled=True, limits=limits)
    assert store.save_conversation(record, expected_revision=revision) == revision
    limits['record_bytes'] -= 1
    store.configure_history(enabled=True, limits=limits)
    with pytest.raises(StateError, match="history_record_limit"):
        store.save_conversation(record, expected_revision=revision)
    assert path.read_bytes() == original


def test_native_newline_bytes_cannot_create_an_unreadable_success(tmp_path):
    store = history_store(tmp_path)
    record = Conversation.new()
    for _ in range(6):
        record = with_turn(record, "x" * 170000)
    revision = store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    previous = path.read_bytes()
    payload = json.loads(previous)
    logical_bytes = len(json.dumps(payload, ensure_ascii=False, indent=2).encode())
    padding = 1024 * 1024 - logical_bytes
    record = replace(record, turns=(*record.turns[:-1], replace(record.turns[-1],
        text=record.turns[-1].text + "x" * padding)))
    assert len(record.turns[-1].text) < 200000
    payload["turns"][-1]["text"] = record.turns[-1].text
    assert len(json.dumps(payload, ensure_ascii=False, indent=2).encode()) == 1024 * 1024
    if os.linesep == "\r\n":
        with pytest.raises(StateError, match="history_record_limit"):
            store.save_conversation(record, expected_revision=revision)
        assert path.read_bytes() == previous
    else:
        store.save_conversation(record, expected_revision=revision)
        assert store.read_conversation(None, record.conversation_id) == record


def test_extended_provenance_write_failure_and_revision_conflict_keep_receipt(tmp_path, monkeypatch):
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import ConversationWrites
    store = history_store(tmp_path)
    record = Conversation.new()
    for _ in range(12):
        record = adaptive_exchange(record)
    writes = ConversationWrites()
    writes.save(store, record)
    path = store._history_path(None, record.conversation_id)
    before = path.read_bytes()
    updated = adaptive_exchange(record)
    with monkeypatch.context() as patch:
        def fail_replace(*args):
            raise OSError("synthetic failure; private details must not escape")
        patch.setattr("core.llm.state.os.replace", fail_replace)
        with pytest.raises(StateError, match="state_storage_unavailable"):
            writes.save(store, updated)
    assert path.read_bytes() == before and writes.committed == record
    external = replace(record, title="External explicit update")
    store.save_conversation(external, expected_revision=record.revision)
    with pytest.raises(StateError, match="history_revision_changed_or_deleted"):
        writes.save(store, updated)
    assert writes.committed == record
    assert store.read_conversation(None, record.conversation_id) == external


def test_absent_default_off_and_explicit_recoverable_migration(tmp_path):
    store = StateStore(locations(tmp_path))
    assert not store.history_policy()["enabled"]
    assert store.list_conversations() == ((), ())
    assert not store.locations.user.exists()
    store.put(profile())
    source = store.locations.user / "settings.json"
    before = source.read_bytes()
    with pytest.raises(StateError, match="migration"):
        store.configure_history(enabled=True)
    store.migrate(c.StateOwner.USER, target_version=3)
    assert source.with_suffix(".v2.backup.json").read_bytes() == before
    assert not store.history_policy()["enabled"]
    assert store.read(c.StateOwner.PROJECT)["schema_version"] == 2
    assert store.selected_profile("fixture")[0] == profile()
    with pytest.raises(StateError, match="migration"):
        store.save(c.StateOwner.USER, store.empty(c.StateOwner.USER))


def test_history_export_import_does_not_enable_or_include_payload(tmp_path):
    store = history_store(tmp_path)
    record = with_turn(Conversation.new())
    store.save_conversation(record)
    exported = store.export(c.StateOwner.USER)
    assert record.turns[0].text not in exported
    assert not json.loads(exported)["history_policy"]["scopes"]
    malicious = store.read(c.StateOwner.USER)
    store.import_state(c.StateOwner.USER, json.dumps(malicious))
    assert not store.history_policy()["enabled"]
    assert store.read_conversation(None, record.conversation_id) == record


def test_scope_retrieval_deletion_confirmation_and_late_append(tmp_path):
    store = history_store(tmp_path)
    record = with_turn(Conversation.new())
    revision = store.save_conversation(record)
    assert store.read_conversation(None, record.conversation_id) == record
    project = store.locations.project.parent.parent
    assert not store.list_conversations(project)[0]
    with pytest.raises(StateError):
        store.read_conversation(project, record.conversation_id)
    scope, inventory = store.history_deletion(None, record.conversation_id)
    assert inventory[0][0] == record.conversation_id + ".json"
    with pytest.raises(StateError, match="confirmation"):
        store.delete(scope, confirmed_scope_hash="wrong")
    changed = with_turn(record, "second")
    revision = store.save_conversation(changed, expected_revision=revision)
    with pytest.raises(StateError, match="inventory_changed"):
        store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    scope, _ = store.history_deletion(None, record.conversation_id)
    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    with pytest.raises(StateError, match="changed_or_deleted"):
        store.save_conversation(with_turn(changed, "late"), expected_revision=revision)
    assert not store.list_conversations()[0]
    assert store.selected_profile()[0].persistent_payloads


def test_privacy_intersection_even_after_history_opt_in(tmp_path):
    store = history_store(tmp_path)
    user = store.read(c.StateOwner.USER)
    user["privacy"]["persistent_payloads"] = False
    store.save(c.StateOwner.USER, user)
    with pytest.raises(StateError, match="not_permitted"):
        store.save_conversation(with_turn(Conversation.new()))
    assert not (store.locations.user / "history").exists()


def test_expiry_quota_corruption_and_read_only_isolation(tmp_path, monkeypatch):
    store = history_store(tmp_path)
    limits = dict(store.history_policy()["limits"], conversations=1)
    store.configure_history(enabled=True, limits=limits)
    record = with_turn(Conversation.new())
    store.save_conversation(record)
    with pytest.raises(StateError, match="quota"):
        store.save_conversation(with_turn(Conversation.new()))
    old = replace(record, updated=(datetime.now(UTC) - timedelta(days=31)).isoformat())
    store.save_conversation(old, expected_revision=record.revision)
    assert store.list_conversations()[1] == ("history_expired",)
    path = store._history_path(None, record.conversation_id)
    path.write_text('{"schema_version":99}', encoding="utf-8")
    assert store.list_conversations()[1] == ("history_unavailable_corrupt_or_newer",)
    assert store.selected_profile()[0].profile_id == "fixture"
    scope, _ = store.history_deletion(None, record.conversation_id)
    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    def denied(*args, **kwargs):
        raise StateError("state_storage_unavailable")
    monkeypatch.setattr(store, "_write", denied)
    with pytest.raises(StateError, match="storage_unavailable"):
        store.save_conversation(record)
    assert not path.exists()


def test_record_and_policy_reject_unbounded_or_secret_data(tmp_path):
    store = history_store(tmp_path)
    for limits in (dict(store.history_policy()["limits"], retention_days=0),
                   dict(store.history_policy()["limits"], record_bytes=True)):
        with pytest.raises(StateError):
            store.configure_history(enabled=True, limits=limits)
    with pytest.raises(ValueError):
        store.save_conversation(with_turn(Conversation.new(), "api_key=synthetic"))
    with pytest.raises(StateError):
        store.read_conversation(None, "../../outside")


def test_retention_removes_only_expired_opted_scope_and_late_work_fails(tmp_path):
    store = history_store(tmp_path)
    old = replace(with_turn(Conversation.new()),
        updated=(datetime.now(UTC) - timedelta(days=31)).isoformat())
    current = with_turn(Conversation.new())
    store.save_conversation(old)
    store.save_conversation(current)
    assert store.purge_expired_history() == 1
    assert store.read_conversation(None, current.conversation_id) == current
    with pytest.raises(StateError, match="changed_or_deleted"):
        store.save_conversation(with_turn(old), expected_revision=old.revision)
    store.configure_history(enabled=False)
    with pytest.raises(StateError, match="retention_not_enabled"):
        store.purge_expired_history()


def test_reviewed_delete_includes_owned_recovery_residue_only(tmp_path):
    store = history_store(tmp_path)
    record = with_turn(Conversation.new())
    other = with_turn(Conversation.new())
    store.save_conversation(record)
    store.save_conversation(other)
    root = store._history_path(None, record.conversation_id).parent
    residue = root / (".llm-" + record.conversation_id + "-interrupted")
    residue.write_text("sensitive local temporary text", encoding="utf-8")
    scope, inventory = store.history_deletion(None, record.conversation_id)
    assert len(inventory) == 2
    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    assert not residue.exists()
    assert store.read_conversation(None, other.conversation_id) == other


@pytest.mark.parametrize("copies", [1, 3])
def test_r3_expiry_removes_all_owned_copies_preserves_other_state(tmp_path, copies):
    store = history_store(tmp_path)
    old = replace(with_turn(Conversation.new()), updated=(datetime.now(UTC) - timedelta(days=31)).isoformat())
    current = with_turn(Conversation.new())
    store.save_conversation(old)
    store.save_conversation(current)
    root = store._history_path(None, old.conversation_id).parent
    residues = [root / f".llm-{old.conversation_id}-interrupted{i}" for i in range(copies)]
    for residue in residues:
        residue.write_text("private interrupted payload", encoding="utf-8")
    unrelated = [root / ".llm-not-a-conversation-keep", root / "user-note.txt",
        store.locations.user / "cache" / "keep.bin", store.locations.user / "rag" / "index.bin"]
    for path in unrelated:
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"preserved")
    settings = (store.locations.user / "settings.json").read_bytes()
    report = store.purge_expired_history(details=True)
    assert report.removed_records == 1 and report.removed_temporary_files == copies
    assert report.remaining_temporary_files == 0
    assert all(not path.exists() for path in residues)
    assert not store._history_path(None, old.conversation_id).exists()
    assert store.read_conversation(None, current.conversation_id) == current
    assert all(path.read_bytes() == b"preserved" for path in unrelated)
    assert (store.locations.user / "settings.json").read_bytes() == settings


@pytest.mark.parametrize("orphan", [False, True], ids=["with-record", "orphan"])
def test_r3_owned_temporary_bytes_enforce_scope_and_owner_quota(tmp_path, orphan):
    store = history_store(tmp_path)
    record = with_turn(Conversation.new())
    store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    residue = path.parent / f".llm-{record.conversation_id}-interrupted"
    residue.write_bytes(b"x" * 2000)
    if orphan:
        path.unlink()
    limits = dict(store.history_policy()["limits"], total_bytes=2500, record_bytes=2000)
    store.configure_history(enabled=True, limits=limits)
    with pytest.raises(StateError, match="quota"):
        store.save_conversation(with_turn(Conversation.new()))
    # A different explicit scope still counts the orphan/copy toward USER quota.
    user = store.read(c.StateOwner.USER)
    user["history_policy"]["limits"].update(total_bytes=2500, record_bytes=2000)
    store.save(c.StateOwner.USER, user)
    project = store.locations.project.parent.parent
    store.configure_history(project, enabled=True)
    with pytest.raises(StateError, match="quota"):
        store.save_conversation(with_turn(Conversation.new(project)))
    assert residue.read_bytes() == b"x" * 2000


@pytest.mark.parametrize("operation", ["expiry", "explicit"])
def test_r3_failed_residue_unlink_keeps_owner_and_reports_remaining(tmp_path, monkeypatch, operation):
    store = history_store(tmp_path)
    old = replace(with_turn(Conversation.new()), updated=(datetime.now(UTC) - timedelta(days=31)).isoformat())
    store.save_conversation(old)
    path = store._history_path(None, old.conversation_id)
    residue = path.parent / f".llm-{old.conversation_id}-locked"
    residue.write_text("private copy", encoding="utf-8")
    unlink = Path.unlink
    def denied(candidate, *args, **kwargs):
        if candidate == residue:
            raise PermissionError("controlled sharing violation")
        return unlink(candidate, *args, **kwargs)
    monkeypatch.setattr(Path, "unlink", denied)
    scope, _ = store.history_deletion(None, old.conversation_id)
    with pytest.raises(StateError, match="cleanup_incomplete_remaining") as caught:
        if operation == "expiry":
            store.purge_expired_history(details=True)
        else:
            store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    assert residue.name in str(caught.value) and path.name in str(caught.value)
    assert residue.exists() and path.exists()
    assert not (store.locations.user / "settings.lock").exists()


def test_r3_orphan_copies_require_review_not_inferred_age(tmp_path):
    store = history_store(tmp_path)
    record = with_turn(Conversation.new())
    store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    residue = path.parent / f".llm-{record.conversation_id}-orphan"
    residue.write_text("orphan payload", encoding="utf-8")
    path.unlink()
    report = store.purge_expired_history(details=True)
    assert report.orphan_temporary_files == 1 and report.remaining_temporary_bytes == len(b"orphan payload")
    assert report.removed_records == report.removed_temporary_files == 0
    with pytest.raises(StateError, match="review_required"):
        store.purge_expired_history()
    scope, inventory = store.history_deletion(None, record.conversation_id)
    assert len(inventory) == 1 and inventory[0][0] == residue.name
    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    assert not residue.exists()


@pytest.mark.parametrize("operation", ["expiry", "explicit"])
def test_r3_concurrent_write_cleanup_and_late_cas(tmp_path, monkeypatch, operation):
    store = history_store(tmp_path)
    old = with_turn(Conversation.new())
    store.save_conversation(old)
    scope, _ = store.history_deletion(None, old.conversation_id)
    entered, release = threading.Event(), threading.Event()
    write = store._write
    def interrupted(path, data):
        entered.set()
        assert release.wait(5)
        write(path, data)
    monkeypatch.setattr(store, "_write", interrupted)
    next_record = replace(with_turn(old, "in-flight append"),
        updated=(datetime.now(UTC) - timedelta(days=31)).isoformat())
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(store.save_conversation, next_record, expected_revision=old.revision)
        try:
            assert entered.wait(3)
            with pytest.raises(StateError, match="locked"):
                if operation == "expiry":
                    store.purge_expired_history()
                else:
                    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
        finally:
            release.set()
        assert future.result(timeout=3) == next_record.revision
    if operation == "expiry":
        assert store.purge_expired_history() == 1
    else:
        scope, _ = store.history_deletion(None, old.conversation_id)
        store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    with pytest.raises(StateError, match="changed_or_deleted"):
        store.save_conversation(with_turn(next_record), expected_revision=next_record.revision)
    assert not store._history_path(None, old.conversation_id).exists()


def test_r3_unsafe_link_and_bounded_inventory_fail_closed(tmp_path):
    from core.llm.state import HISTORY_INVENTORY_LIMIT
    store = history_store(tmp_path)
    record = with_turn(Conversation.new())
    store.save_conversation(record)
    root = store._history_path(None, record.conversation_id).parent
    outside = tmp_path / "unrelated.txt"
    outside.write_text("preserve", encoding="utf-8")
    link = root / f".llm-{record.conversation_id}-linked"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("host does not permit symlink fixture")
    with pytest.raises(StateError, match="linked_state"):
        store.purge_expired_history(details=True)
    assert outside.read_text() == "preserve"
    link.unlink()
    for index in range(HISTORY_INVENTORY_LIMIT):
        (root / f"unrelated-{index}").touch()
    with pytest.raises(StateError, match="inventory_limit"):
        store.purge_expired_history(details=True)

"""Versioned History provenance, compatibility and atomic storage contracts."""
import hashlib
import json
from dataclasses import asdict, replace
from uuid import uuid4

import pytest

from core.llm import contracts as c
from core.llm.state import Conversation, HistoryTurn, StateError, eligible_completed_pairs
from tests.test_llm_history import adaptive_exchange, history_store

pytestmark = pytest.mark.sandbox


def _turn(role, text, request, *, status="completed"):
    return HistoryTurn(str(uuid4()), request, role, text, status)


def _references(record, turns):
    return tuple((hashlib.sha256(turn.text.encode("utf-8")).hexdigest(),
        f"conversation={record.conversation_id}; turn={turn.turn_id}; "
        f"request={turn.request_id}; status=completed") for turn in turns)


def _context(turn, references):
    return replace(turn, context_hashes=tuple(digest for digest, _locator in references),
                   context_locators=tuple(locator for _digest, locator in references))


def _record(pairs=10):
    record = Conversation.new(title="Synthetic exact provenance")
    turns = []
    for index in range(pairs):
        request = f"exchange-{index}"
        turns.extend((_turn("user", f"Q{index}: μg/L\r\n", request),
                      _turn("assistant", f"A{index}: Δ={index}e-3; español", request)))
    record = replace(record, turns=tuple(turns))
    return replace(record, turns=(*record.turns[:-1],
        _context(record.turns[-1], _references(record, record.turns[:-2]))))


def _append(record, references=()):
    request = uuid4().hex
    return replace(record, turns=(*record.turns,
        _turn("user", "Next frozen question", request),
        _context(_turn("assistant", "Next completed answer", request), references)))


def _damaged(record, damage):
    turns = list(record.turns)
    if damage == "intervening_failed":
        turns.insert(1, _turn("assistant", "Unrelated failed record", "failed-other", status="failed"))
    elif damage == "duplicate_request":
        turns.insert(2, _turn("user", "Orphan retry", turns[0].request_id, status="failed"))
    elif damage in {"empty_answer", "whitespace_answer", "blank_user"}:
        index = 0 if damage == "blank_user" else 1
        text = "" if damage == "empty_answer" else " \t\r\n"
        turns[index] = replace(turns[index], text=text)
        hashes = list(turns[-1].context_hashes)
        hashes[index] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        turns[-1] = replace(turns[-1], context_hashes=tuple(hashes))
    else:
        raise AssertionError(damage)
    return replace(record, turns=tuple(turns))


def _seed_v1(store, record, *, omit_locators=False):
    """Install synthetic old bytes directly; a new Save must not create legacy authority."""
    path = store._history_path(record.project, record.conversation_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = asdict(record)
    if omit_locators:
        for turn in data["turns"]:
            del turn["context_locators"]
    raw = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    path.write_bytes(raw)
    return path, raw


@pytest.mark.parametrize("pairs", [2, 10])
@pytest.mark.parametrize("damage", ["intervening_failed", "duplicate_request", "empty_answer",
                                  "whitespace_answer", "blank_user"])
def test_new_automatic_references_require_snapshot_eligibility_at_every_length(tmp_path, pairs, damage):
    store = history_store(tmp_path)
    good = _record(pairs)
    revision = store.save_conversation(good)
    path = store._history_path(None, good.conversation_id)
    before = path.read_bytes()
    bad = _damaged(good, damage)
    eligible = {turn.turn_id for _ordinal, user, answer in eligible_completed_pairs(bad.turns[:-2])
                for turn in (user, answer)}
    assert good.turns[0].turn_id not in eligible
    assert len(bad.turns[-1].context_hashes) == 2 * (pairs - 1)
    with pytest.raises(StateError, match="invalid_history_provenance"):
        store.save_conversation(bad, expected_revision=revision)
    assert path.read_bytes() == before
    assert store.read_conversation(None, good.conversation_id) == good
    assert not list(path.parent.glob(".llm-*"))


@pytest.mark.parametrize("damage", ["hash", "foreign", "request", "unpaired", "order", "duplicate"])
def test_short_current_dialogue_references_do_not_use_legacy_opaque_validation(tmp_path, damage):
    store = history_store(tmp_path)
    record = _record(3)
    revision = store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    before = path.read_bytes()
    refs = list(zip(record.turns[-1].context_hashes, record.turns[-1].context_locators, strict=True))
    if damage == "hash":
        refs[0] = ("0" * 64, refs[0][1])
    elif damage == "foreign":
        refs[0] = (refs[0][0], refs[0][1].replace(record.conversation_id, str(uuid4())))
    elif damage == "request":
        refs[0] = (refs[0][0], refs[0][1].replace(record.turns[0].request_id, "different-request"))
    elif damage == "unpaired":
        refs.pop()
    elif damage == "order":
        refs.reverse()
    else:
        refs[-2:] = refs[:2]
    bad = replace(record, turns=(*record.turns[:-1], _context(record.turns[-1], refs)))
    with pytest.raises(StateError, match="invalid_history_provenance"):
        store.save_conversation(bad, expected_revision=revision)
    assert path.read_bytes() == before
    assert store.read_conversation(None, record.conversation_id) == record


def test_later_duplicate_does_not_rewrite_frozen_provenance_but_blocks_new_references(tmp_path):
    store = history_store(tmp_path)
    earlier = _record(2)
    duplicate = _turn("user", "Later orphan retry", earlier.turns[0].request_id, status="failed")
    later = replace(earlier, turns=(*earlier.turns, duplicate))
    revision = store.save_conversation(later)
    path = store._history_path(None, later.conversation_id)
    before = path.read_bytes()
    reopened = store.read_conversation(None, later.conversation_id)
    assert reopened == later
    assert reopened.turns[3].context_locators == earlier.turns[3].context_locators
    assert [(user.turn_id, answer.turn_id) for _ordinal, user, answer in eligible_completed_pairs(reopened.turns)] == [
        (earlier.turns[2].turn_id, earlier.turns[3].turn_id)]
    bad = _append(reopened, _references(reopened, reopened.turns[:2]))
    with pytest.raises(StateError, match="invalid_history_provenance"):
        store.save_conversation(bad, expected_revision=revision)
    assert path.read_bytes() == before
    valid = _append(reopened, _references(reopened, reopened.turns[2:4]))
    store.save_conversation(valid, expected_revision=revision)
    assert store.read_conversation(None, valid.conversation_id) == valid


@pytest.mark.parametrize("legacy", ["hash_only", "opaque", "intervening_failed", "duplicate_request", "empty_answer"])
def test_v1_read_does_not_rewrite_or_promote_legacy_and_cas_conversion_keeps_exact_evidence(tmp_path, legacy):
    store = history_store(tmp_path)
    record = _record(1 if legacy in {"hash_only", "opaque"} else 10)
    if legacy == "hash_only":
        record = replace(record, turns=(*record.turns[:-1], replace(record.turns[-1], context_hashes=("a" * 64,))))
    elif legacy == "opaque":
        record = replace(record, turns=(*record.turns[:-1], _context(record.turns[-1], (
            ("a" * 64, "selected.modelspec; revision=old"),
            ("a" * 64, "selected.modelspec; revision=new")))))
    else:
        record = _damaged(record, legacy)
    path, original = _seed_v1(store, record, omit_locators=legacy == "hash_only")
    reopened = store.read_conversation(None, record.conversation_id)
    assert reopened == record
    assert path.read_bytes() == original
    assert reopened.revision == c.contract_hash(asdict(record))
    if legacy not in {"hash_only", "opaque"}:
        assert record.turns[0].turn_id not in {
            turn.turn_id for _ordinal, user, answer in eligible_completed_pairs(reopened.turns)
            for turn in (user, answer)}
    revision = store.save_conversation(reopened, expected_revision=reopened.revision)
    assert json.loads(path.read_bytes())["schema_version"] == 2
    assert revision == record.revision
    assert store.read_conversation(None, record.conversation_id) == record
    eligible = tuple(turn for _ordinal, user, answer in eligible_completed_pairs(record.turns)
                     for turn in (user, answer))
    continued = _append(record, _references(record, eligible))
    store.save_conversation(continued, expected_revision=revision)
    assert store.read_conversation(None, record.conversation_id) == continued


def test_legacy_validation_bypass_is_bound_to_unchanged_persisted_rows_and_revision(tmp_path):
    store = history_store(tmp_path)
    record = _damaged(_record(), "duplicate_request")
    path, original = _seed_v1(store, record)
    changed = replace(record, turns=(*record.turns[:-1], replace(record.turns[-1], text="Changed legacy owner")))
    with pytest.raises(StateError, match="invalid_history_provenance"):
        store.save_conversation(changed, expected_revision=record.revision)
    assert path.read_bytes() == original
    with pytest.raises(StateError, match="history_revision_changed_or_deleted"):
        store.save_conversation(record, expected_revision="0" * 64)
    assert path.read_bytes() == original
    separate = replace(record, conversation_id=str(uuid4()))
    with pytest.raises(StateError, match="invalid_history_provenance"):
        store.save_conversation(separate)
    assert not store._history_path(None, separate.conversation_id).exists()


def test_compact_selection_keeps_scientific_revisions_excerpts_and_disjoint_dialogue_exact(tmp_path):
    store = history_store(tmp_path)
    record = _record(6)
    source_text = "exact scientific μg/L"
    source_hash = hashlib.sha256(source_text.encode()).hexdigest()
    source_range = f"chars=0:{len(source_text)}/{len(source_text)}"
    excerpt = record.turns[3].text[1:8]
    excerpt_locator = (f"history:{record.conversation_id}:{record.turns[3].turn_id}; role=assistant; "
        f"revision={replace(record, turns=record.turns[:-2]).revision}; chars=1:8/{len(record.turns[3].text)}")
    refs = ((source_hash, f"same.modelspec; revision=first; {source_range}"),
        *_references(record, record.turns[:2]),
        (hashlib.sha256(excerpt.encode()).hexdigest(), excerpt_locator),
        (source_hash, f"same.modelspec; revision=second; {source_range}"),
        *_references(record, record.turns[6:8]))
    record = replace(record, turns=(*record.turns[:-1], _context(record.turns[-1], refs)))
    store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    payload = json.loads(path.read_bytes())
    assert payload["schema_version"] == 2
    assert payload["context_encoding"] == "ordered-provenance-v1"
    reopened = store.read_conversation(None, record.conversation_id)
    assert reopened == record
    assert tuple(zip(reopened.turns[-1].context_hashes, reopened.turns[-1].context_locators, strict=True)) == refs
    assert reopened.revision == c.contract_hash(asdict(record))
    assert {atom["locator"] for atom in payload["context_references"] if "locator" in atom} == {
        refs[0][1], excerpt_locator, refs[4][1]}
    assert len(payload["turns"][-1]["context_selection"]) > 1


def test_compact_selection_does_not_infer_hidden_merged_commits_as_prepared_context(tmp_path):
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import ConversationWrites

    store = history_store(tmp_path)
    initial = _record(1)
    hidden = _append(initial, _references(initial, initial.turns))
    writes = ConversationWrites()
    writes.save(store, hidden)
    # The new live request was prepared against initial, before hidden UI delivery.
    live = _append(initial, _references(initial, initial.turns))
    writes.save(store, live)
    merged = store.read_conversation(None, initial.conversation_id)
    assert merged.turns == (*hidden.turns, *live.turns[-2:])
    assert merged.turns[-1].context_locators == live.turns[-1].context_locators
    assert all(hidden.turns[-1].turn_id not in locator for locator in merged.turns[-1].context_locators)
    assert writes.committed == merged


@pytest.mark.parametrize("text", ["\ufeffμ😀\r\n\"\\\t", "é\n日本語", "plain ASCII"])
def test_compact_roundtrip_and_streamed_revision_match_original_logical_hash(tmp_path, text):
    store = history_store(tmp_path)
    record = _record(3)
    turns = tuple(replace(turn, text=turn.text + text, requested_model="requested-μ", cache_origin="fixture")
                  for turn in record.turns)
    record = replace(record, title="Unicode \" title " + text, turns=turns)
    record = replace(record, turns=(*turns[:-1], _context(turns[-1], _references(record, turns[:-2]))))
    expected = c.contract_hash(asdict(record))
    assert record.revision == expected
    assert store.save_conversation(record) == expected
    reopened = store.read_conversation(None, record.conversation_id)
    assert reopened == record and reopened.revision == expected


@pytest.mark.parametrize("damage", [
    "newer_version", "boolean_version", "unknown_encoding", "extra_root", "extra_turn",
    "missing_dictionary", "atom_extra", "atom_hash", "atom_turn_negative", "atom_turn_boolean",
    "atom_turn_missing", "atom_turn_future", "literal_automatic_smuggling", "mixed_modes",
    "range_negative", "range_boolean", "range_missing", "range_zero", "range_negative_count",
    "range_boolean_count", "range_past_end", "range_excessive", "range_short_shape", "range_long_shape",
    "selection_order", "selection_duplicate", "selection_unpaired", "selection_current_pair",
])
def test_compact_reader_rejects_malformed_atoms_ranges_and_relationships_without_rewriting(tmp_path, damage):
    store = history_store(tmp_path)
    record = _record(3)
    store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    original = path.read_bytes()
    payload = json.loads(original)
    assert payload["schema_version"] == 2
    atoms = payload["context_references"]
    indices = {atom["turn"]: index for index, atom in enumerate(atoms) if "turn" in atom}
    row = payload["turns"][-1]
    if damage == "newer_version":
        payload["schema_version"] = 99
    elif damage == "boolean_version":
        payload["schema_version"] = True
    elif damage == "unknown_encoding":
        payload["context_encoding"] = "unsupported-codec"
    elif damage == "extra_root":
        payload["invented_policy"] = "not historical evidence"
    elif damage == "extra_turn":
        row["invented_selection"] = []
    elif damage == "missing_dictionary":
        del payload["context_references"]
    elif damage == "atom_extra":
        atoms[0]["invented"] = True
    elif damage == "atom_hash":
        atoms[0]["hash"] = "0" * 64
    elif damage == "atom_turn_negative":
        atoms[0]["turn"] = -1
    elif damage == "atom_turn_boolean":
        atoms[0]["turn"] = False
    elif damage == "atom_turn_missing":
        atoms[0]["turn"] = len(record.turns)
    elif damage == "atom_turn_future":
        atoms[0] = {"turn": len(record.turns) - 1,
                    "hash": hashlib.sha256(record.turns[-1].text.encode()).hexdigest()}
    elif damage == "literal_automatic_smuggling":
        first = payload["turns"][1]
        del first["context_selection"]
        refs = _references(record, record.turns[:2])
        first["context_opaque"] = {"hashes": [digest for digest, _locator in refs],
                                   "locators": [locator for _digest, locator in refs]}
    elif damage == "mixed_modes":
        row["context_legacy"] = {"hashes": [], "locators": []}
    elif damage == "range_negative":
        row["context_selection"] = [[-1, 2]]
    elif damage == "range_boolean":
        row["context_selection"] = [[False, 2]]
    elif damage == "range_missing":
        row["context_selection"] = [[len(atoms), 1]]
    elif damage == "range_zero":
        row["context_selection"] = [[0, 0]]
    elif damage == "range_negative_count":
        row["context_selection"] = [[0, -1]]
    elif damage == "range_boolean_count":
        row["context_selection"] = [[0, True]]
    elif damage == "range_past_end":
        row["context_selection"] = [[0, len(atoms) + 1]]
    elif damage == "range_excessive":
        row["context_selection"] = [[0, 1017]]
    elif damage == "range_short_shape":
        row["context_selection"] = [[0]]
    elif damage == "range_long_shape":
        row["context_selection"] = [[0, 2, 1]]
    elif damage == "selection_order":
        row["context_selection"] = [[indices[2], 2], [indices[0], 2]]
    elif damage == "selection_duplicate":
        row["context_selection"] = [[indices[0], 2], [indices[0], 2]]
    elif damage == "selection_unpaired":
        row["context_selection"] = [[indices[0], 1]]
    else:
        payload["turns"][1]["context_selection"] = [[indices[0], 2]]
    corrupted = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    path.write_bytes(corrupted)
    with pytest.raises(StateError):
        store.read_conversation(None, record.conversation_id)
    assert path.read_bytes() == corrupted
    path.write_bytes(original)
    assert store.read_conversation(None, record.conversation_id) == record


@pytest.mark.parametrize("failure", ["fsync", "replace", "quota"])
def test_failed_v1_conversion_retains_prior_file_and_receipt(tmp_path, monkeypatch, failure):
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import ConversationWrites

    store = history_store(tmp_path)
    record = _record(4)
    path, original = _seed_v1(store, record)
    writes = ConversationWrites(record)
    updated = _append(record, _references(record, record.turns))
    if failure == "quota":
        store.configure_history(enabled=True, limits=dict(store.history_policy()["limits"], record_bytes=1))
    else:
        def fail(*_args):
            raise OSError("Synthetic conversion failure")
        monkeypatch.setattr(f"core.llm.state.os.{failure}", fail)
    with pytest.raises(StateError, match="history_record_limit|state_storage_unavailable"):
        writes.save(store, updated)
    assert path.read_bytes() == original
    assert writes.committed == record
    assert store.read_conversation(None, record.conversation_id) == record
    assert not list(path.parent.glob(".llm-*"))


def test_compact_physical_quota_and_stale_conversion_revision_remain_atomic(tmp_path):
    store = history_store(tmp_path)
    record = _record(10)
    path, _original = _seed_v1(store, record)
    concurrent = replace(record, title="Explicit concurrent change")
    revision = store.save_conversation(concurrent, expected_revision=record.revision)
    before = path.read_bytes()
    assert json.loads(before)["schema_version"] == 2
    with pytest.raises(StateError, match="history_revision_changed_or_deleted"):
        store.save_conversation(record, expected_revision=record.revision)
    assert path.read_bytes() == before
    store.configure_history(enabled=True, limits=dict(store.history_policy()["limits"], record_bytes=len(before)))
    assert store.save_conversation(concurrent, expected_revision=revision) == revision
    larger = replace(concurrent, turns=(*concurrent.turns[:-1],
        replace(concurrent.turns[-1], text=concurrent.turns[-1].text + "x")))
    with pytest.raises(StateError, match="history_record_limit"):
        store.save_conversation(larger, expected_revision=revision)
    assert path.read_bytes() == before
    assert store.read_conversation(None, record.conversation_id) == concurrent


def test_five_hundred_short_exchanges_preserve_full_provenance_within_original_quota(tmp_path):
    store = history_store(tmp_path)
    record = Conversation.new()
    for _ in range(500):
        record = adaptive_exchange(record)
    repeated_reference_bytes = sum(len(digest.encode()) + len(locator.encode())
        for turn in record.turns for digest, locator in zip(turn.context_hashes, turn.context_locators, strict=True))
    assert repeated_reference_bytes > 1024 * 1024
    revision = store.save_conversation(record)
    path = store._history_path(None, record.conversation_id)
    assert path.stat().st_size <= 1024 * 1024
    assert len(record.turns) == 1000 and len(record.turns[-1].context_hashes) == 998
    assert store.read_conversation(None, record.conversation_id) == record
    assert store.save_conversation(record, expected_revision=revision) == revision
    with pytest.raises(StateError, match="invalid_history_record"):
        store.save_conversation(_append(record), expected_revision=revision)


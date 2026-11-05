"""User model preferences use existing typed state, CAS and route identities."""
import json
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.profiles import (
    decode_contract,
    encode_contract,
    favorite_models,
    with_favorite_models,
)
from core.llm.state import StateError, StateStore
from tests.test_llm_profile_configuration import manager

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("schema", [2, 3])
def test_compaction_policy_revision_legacy_settings_and_migration(tmp_path, schema):
    from tests.test_llm_profiles import locations

    store = StateStore(locations(tmp_path))
    path = store.locations.user / "settings.json"
    path.parent.mkdir()
    legacy = store.empty(c.StateOwner.USER)
    if schema == 3:
        legacy.update(schema_version=3, history_policy={"limits": {
            "retention_days": 30, "conversations": 100, "total_bytes": 32 * 1024 * 1024,
            "record_bytes": 1024 * 1024}, "scopes": {}})
    path.write_text(json.dumps(legacy), encoding="utf-8")
    raw = path.read_bytes()
    assert store.compaction_policy() == (c.CompactionConfirmation.SESSION, 0)
    assert path.read_bytes() == raw
    store.set_compaction_confirmation(c.CompactionConfirmation.SESSION)
    assert path.read_bytes() == raw
    store.set_compaction_confirmation(c.CompactionConfirmation.EACH)
    assert StateStore(store.locations).compaction_policy() == (c.CompactionConfirmation.EACH, 1)
    assert store.read(c.StateOwner.USER)["schema_version"] == schema
    if schema == 2:
        prior = path.read_bytes()
        store.migrate(c.StateOwner.USER, target_version=3)
        assert path.with_suffix(".v2.backup.json").read_bytes() == prior
        assert store.compaction_policy() == (c.CompactionConfirmation.EACH, 1)


def test_compaction_policy_revision_is_authoritative_on_save_import_and_cas(tmp_path):
    store = manager(tmp_path).state
    other = StateStore(store.locations)
    before = store.profile_configuration()
    snapshot = store.export(c.StateOwner.USER)
    mode, revision = store.compaction_policy()
    other.set_compaction_confirmation(c.CompactionConfirmation.EACH)
    store.import_state(c.StateOwner.USER, snapshot)
    assert other.compaction_policy() == (mode, revision + 2)
    with pytest.raises(StateError, match="profile_configuration_changed"):
        store.change_profile(before, default_id="fixture")
    stale_user, _ = before
    store.save(c.StateOwner.USER, stale_user)
    assert other.compaction_policy() == (mode, revision + 2)
    supplied = dict(stale_user, compaction_policy_revision=revision + 999)
    other.import_state(c.StateOwner.USER, json.dumps(supplied))
    assert store.compaction_policy() == (mode, revision + 2)
    for invalid in (-1, True, "1"):
        with pytest.raises(StateError, match="invalid_compaction_policy_revision"):
            store.save(c.StateOwner.USER, dict(stale_user, compaction_policy_revision=invalid))
    assert other.compaction_policy() == (mode, revision + 2)


def test_compaction_policy_revision_tracks_profile_privacy_and_references(tmp_path):
    store = manager(tmp_path).state
    _, revision = store.compaction_policy()
    expected = store.profile_configuration()
    data, project = store.change_profile(expected, default_id="fixture", allow_remote=True)
    assert (data, project) == store.profile_configuration()
    assert store.compaction_policy()[1] == revision + 1
    reference = c.CredentialReference(c.CredentialStore.ENVIRONMENT, "SYNTHETIC_API_KEY")
    store.put(reference)
    store.put(reference)
    assert store.compaction_policy()[1] == revision + 2
    scope = c.DeletionScope(c.StateContract(c.StateOwner.USER, c.StateCategory.CREDENTIAL_REFERENCES),
        "references:SYNTHETIC_API_KEY")
    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    assert store.compaction_policy()[1] == revision + 3
    review = store.review_storage_permissions()
    receipt = store.update_storage_permissions(review, user_permitted=True)
    assert receipt == store.review_storage_permissions()
    assert store.compaction_policy()[1] == revision + 4


def test_compaction_policy_revision_concurrent_writers_and_failed_commit(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    store = manager(tmp_path).state
    other = StateStore(store.locations)
    mode, revision = other.compaction_policy()
    writing, release = Event(), Event()
    write = store._write
    def paused(path, data):
        writing.set()
        assert release.wait(5)
        write(path, data)
    monkeypatch.setattr(store, "_write", paused)
    with ThreadPoolExecutor(max_workers=1) as pool:
        job = pool.submit(store.set_compaction_confirmation, c.CompactionConfirmation.EACH)
        try:
            assert writing.wait(5)
            assert other.compaction_policy() == (mode, revision)
            with pytest.raises(StateError, match="locked"):
                other.set_compaction_confirmation(c.CompactionConfirmation.SESSION)
        finally:
            release.set()
        job.result(timeout=5)
    assert other.compaction_policy() == (c.CompactionConfirmation.EACH, revision + 1)
    def fail(*_):
        raise StateError("state_storage_unavailable")
    monkeypatch.setattr(store, "_write", fail)
    with pytest.raises(StateError, match="state_storage_unavailable"):
        store.set_compaction_confirmation(mode)
    assert other.compaction_policy() == (c.CompactionConfirmation.EACH, revision + 1)
    other.set_compaction_confirmation(mode)
    assert store.compaction_policy() == (mode, revision + 2)


@pytest.mark.parametrize("schema", [1, 2])
def test_project_policy_revision_legacy_reads_and_explicit_migration(tmp_path, schema):
    from tests.test_llm_profiles import locations

    store = StateStore(locations(tmp_path))
    path = store.locations.project / "settings.json"
    assert store.strict_compaction_policy()[1].project == 0
    assert not path.parent.exists()
    path.parent.mkdir(parents=True)
    legacy = {"schema_version": schema, "selection": {"profile": "fixture"}}
    if schema == 2:
        legacy["context_policy"] = {"allow_remote": False}
    path.write_text(json.dumps(legacy), encoding="utf-8")
    raw = path.read_bytes()
    if schema == 1:
        with pytest.raises(StateError, match="migration_required"):
            store.strict_compaction_policy()
        assert path.read_bytes() == raw
        store.migrate(c.StateOwner.PROJECT)
        assert path.with_suffix(".v1.backup.json").read_bytes() == raw
        raw = path.read_bytes()
    assert store.strict_compaction_policy()[1].project == 0
    assert path.read_bytes() == raw


def test_project_policy_revision_save_import_stale_writer_and_deletion(tmp_path):
    store = manager(tmp_path).state
    other = StateStore(store.locations)
    project = c.StateOwner.PROJECT
    _, initial = store.strict_compaction_policy()
    original = other.read(project)
    other.save(project, dict(original, context_policy={"allow_remote": True}))
    assert store.strict_compaction_policy()[1] == initial  # Explicit default is idempotent.
    allowed = other.export(project)
    denied = dict(other.read(project), context_policy={"allow_remote": False})
    other.save(project, denied)
    assert store.strict_compaction_policy()[1] == replace(initial, project=1)
    store.import_state(project, allowed)
    assert other.strict_compaction_policy()[1] == replace(initial, project=2)
    other.save(project, dict(denied, compaction_policy_revision=900))
    assert store.strict_compaction_policy()[1] == replace(initial, project=3)
    scope = c.DeletionScope(c.StateContract(project, c.StateCategory.PROJECT_SELECTION_CONTEXT),
        "context_policy:allow_remote", project=str(store.locations.project.parent.parent))
    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    assert other.read(project)["context_policy"] == {}
    assert StateStore(store.locations).strict_compaction_policy()[1] == replace(initial, project=4)
    changed = dict(other.read(project), context_policy={"persistent_payloads": False})
    other.save(project, changed)
    store.save(project, original)
    assert other.strict_compaction_policy()[1] == replace(initial, project=6)


@pytest.mark.parametrize("invalid", [True, -1, "1"])
def test_project_policy_revision_rejects_corrupt_metadata(tmp_path, invalid):
    store = manager(tmp_path).state
    project = c.StateOwner.PROJECT
    settings = store.read(project)
    store.save(project, settings)
    path = store.locations.project / "settings.json"
    raw = path.read_bytes()
    invalid_settings = dict(settings, compaction_policy_revision=invalid)
    with pytest.raises(StateError, match="invalid_compaction_policy_revision"):
        store.import_state(project, json.dumps(invalid_settings))
    assert path.read_bytes() == raw
    path.write_text(json.dumps(invalid_settings), encoding="utf-8")
    with pytest.raises(StateError, match="invalid_compaction_policy_revision"):
        store.strict_compaction_policy()


def test_strict_policy_read_rejects_user_change_across_project_snapshot(tmp_path, monkeypatch):
    store = manager(tmp_path).state
    other = StateStore(store.locations)
    read = store.read
    def change_user_during_project_read(owner):
        if owner is c.StateOwner.PROJECT:
            other.set_compaction_confirmation(c.CompactionConfirmation.EACH)
            other.set_compaction_confirmation(c.CompactionConfirmation.SESSION)
        return read(owner)
    monkeypatch.setattr(store, "read", change_user_during_project_read)
    with pytest.raises(StateError, match="stale_preparation"):
        store.strict_compaction_policy()


def test_historical_profile_and_route_scoped_favorites_survive_reopen(tmp_path):
    service = manager(tmp_path)
    old = encode_contract(service.profile("fixture"))
    old.pop("model_shortlists")
    assert favorite_models(decode_contract(c.ResolvedProfile, old)) == ()
    before = service.state.read(c.StateOwner.PROJECT)
    value = service.save(replace(service.draft("fixture"), favorites=("manual-model", "missing-model")), original="fixture")
    reopened = StateStore(service.state.locations)
    assert favorite_models(reopened.selected_profile("fixture")[0]) == ("manual-model", "missing-model")
    assert service.state.read(c.StateOwner.PROJECT) == before
    assert favorite_models(replace(value, generation=replace(value.generation, model=c.ModelIdentity("next")))) == favorite_models(value)
    other = replace(value, generation=replace(value.generation,
        runtime=replace(value.generation.runtime, endpoint="http://127.0.0.1:9999")))
    assert favorite_models(other) == ()
    other = with_favorite_models(other, ("other-model",))
    assert len(other.model_shortlists) == 2
    original_route = replace(other, generation=value.generation)
    assert favorite_models(original_route) == favorite_models(value)
    service.duplicate("fixture", "another")
    service.save(replace(service.draft("another"), favorites=("isolated",)), original="another")
    assert favorite_models(service.profile("fixture")) == ("manual-model", "missing-model")


@pytest.mark.parametrize("models", [("bad model",), ("https://invalid.test/model",), ("x", "x"), tuple(f"m{i}" for i in range(33))])
def test_favorite_bounds_fail_before_write(tmp_path, models):
    service = manager(tmp_path)
    before = service.state.export(c.StateOwner.USER)
    with pytest.raises((ValueError, TypeError)):
        service.save(replace(service.draft("fixture"), favorites=models), original="fixture")
    assert service.state.export(c.StateOwner.USER) == before


def test_favorite_cas_and_atomic_failure_preserve_state(tmp_path, monkeypatch):
    first = manager(tmp_path)
    from gui.pyxcybsim_workbench.services.llm_profile_service import ProfileConfiguration
    second = ProfileConfiguration(first.assistance)
    first.save(replace(first.draft("fixture"), favorites=("saved",)), original="fixture")
    with pytest.raises(StateError, match="changed"):
        second.save(replace(second.draft("fixture"), favorites=("stale",)), original="fixture")
    before = first.state.export(c.StateOwner.USER)
    def fail(*_):
        raise StateError("state_storage_unavailable")
    monkeypatch.setattr(first.state, "_write", fail)
    with pytest.raises(StateError):
        first.save(replace(first.draft("fixture"), favorites=("failed",)), original="fixture")
    assert first.state.export(c.StateOwner.USER) == before


def test_embedding_only_profile_preserves_dormant_shortlist(tmp_path):
    service = manager(tmp_path)
    service.save(replace(service.draft("fixture"), favorites=("saved",)), original="fixture")
    draft = service.draft("fixture")
    value = service.save(replace(draft, generation=replace(draft.generation, enabled=False), favorites=None), original="fixture")
    assert value.generation is None and value.model_shortlists
    value = service.save(service.draft("fixture"), original="fixture")
    assert value.generation is None and value.model_shortlists


def test_profile_output_default_legacy_and_request_precedence(tmp_path):
    service = manager(tmp_path)
    value = service.save(replace(service.draft("fixture"), parameters=c.ProfileParameters(max_output_tokens=4096)), original="fixture")
    assert service.assistance.request("Question", request_id="default", profile_id="fixture").max_output_tokens == 4096
    assert service.assistance.request("Question", request_id="override", profile_id="fixture", max_output_tokens=1234).max_output_tokens == 1234
    raw = encode_contract(value)
    raw["parameters"].pop("max_output_tokens")
    old = decode_contract(c.ResolvedProfile, raw)
    service.state.put(old)
    assert service.assistance.request("Question", request_id="legacy", profile_id="fixture").max_output_tokens == 800
    from core.llm.config import LLMConfig
    from core.llm.profiles import profile_config
    assert profile_config(old, LLMConfig(max_output_tokens=2048)).max_output_tokens == 2048
    for invalid in (0, -1, 100001, True):
        with pytest.raises((ValueError, TypeError)):
            c.ProfileParameters(max_output_tokens=invalid)


def test_history_usage_counts_physical_copies_without_payload_reads(tmp_path, monkeypatch):
    from core.llm.client import CancellationToken
    from core.llm.state import Conversation
    from tests.test_llm_history import history_store
    store = history_store(tmp_path)
    record = Conversation.new()
    store.save_conversation(record, profile_id="fixture")
    path = store._history_path(None, record.conversation_id)
    original = path.read_bytes()
    temporary = path.parent / f".llm-{record.conversation_id}-interrupted"
    temporary.write_bytes(b"synthetic temporary")
    before = store.export(c.StateOwner.USER)
    monkeypatch.setattr(store, "_read_conversation", lambda *_a, **_k: pytest.fail("Usage must not read payloads"))
    usage = store.history_storage_usage()
    assert usage["global_bytes"] == usage["scope_bytes"] == len(original) + temporary.stat().st_size
    assert usage["temporary_bytes"] == temporary.stat().st_size
    assert usage["scope_conversations"] == usage["global_conversations"] == 1
    assert store.export(c.StateOwner.USER) == before and path.read_bytes() == original
    assert store.history_storage_usage(tmp_path / "other")["scope_bytes"] == 0
    token = CancellationToken()
    token.cancel()
    with pytest.raises(StateError, match="cancelled"):
        store.history_storage_usage(cancellation=token)


def test_empty_shortlist_does_not_consume_a_route_slot(tmp_path):
    service = manager(tmp_path)
    full = replace(service.profile("fixture"), model_shortlists=tuple(
        c.ModelShortlist(f"{index:064x}", (f"m{index}",)) for index in range(16)))
    assert with_favorite_models(full, ()) == full

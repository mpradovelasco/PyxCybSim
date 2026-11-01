"""User model preferences use existing typed state, CAS and route identities."""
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

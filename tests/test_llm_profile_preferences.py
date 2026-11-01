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

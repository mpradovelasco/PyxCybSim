"""Synthetic installed/user/project state and profile policy tests."""
from __future__ import annotations

from dataclasses import replace
import json
import pytest
from core.llm import contracts as c
from core.llm.profiles import resolve_profile, encode_contract, decode_contract, reject_secrets
from core.llm.providers.base import capabilities
from core.llm.state import StateLocations, StateStore, StateError

pytestmark = pytest.mark.sandbox


def route(operation=c.Operation.GENERATION, remote=False, endpoint=None):
    return c.RouteIdentity(operation, c.ProviderIdentity("local", "1", "chat/completions"),
        c.RuntimeIdentity("fixture", "1", endpoint or ("https://example.test" if remote else "http://127.0.0.1:8080"),
            c.Locality.REMOTE if remote else c.Locality.LOCAL, "fixture trust",
            not remote, remote), c.ModelIdentity("model"), capabilities("local"))


def profile(gen_remote=False, emb_remote=False, **changes):
    kind = c.ProfileKind.CLOUD if gen_remote and emb_remote else c.ProfileKind.HYBRID if gen_remote != emb_remote else c.ProfileKind.LOCAL
    result = c.ResolvedProfile("fixture", "1", kind, route(remote=gen_remote),
                              route(c.Operation.EMBEDDING, emb_remote),
                              allow_remote_egress=gen_remote or emb_remote)
    return replace(result, **changes)


@pytest.mark.parametrize("g,e", [(False,False),(True,False),(False,True),(True,True)])
def test_four_profile_combinations_and_immutable_snapshots(g,e):
    value, scope = resolve_profile(shipped=profile(g,e), allow_remote=True)
    assert c.profile_policy(value).allowed
    assert scope is c.SelectionScope.SHIPPED
    assert decode_contract(c.ResolvedProfile, encode_contract(value)) == value


def test_local_unknown_forwarding_and_remote_rejected():
    base = profile()
    for runtime in (replace(base.generation.runtime, locality=c.Locality.UNKNOWN),
                    replace(base.generation.runtime, no_cloud_forwarding=False),
                    replace(base.generation.runtime, endpoint="https://8.8.8.8")):
        with pytest.raises(ValueError):
            resolve_profile(shipped=replace(base, generation=replace(base.generation, runtime=runtime)))
    with pytest.raises(ValueError):
        resolve_profile(shipped=profile(True, False), allow_remote=False)


def test_precedence_and_permission_intersection():
    base = profile()
    values = [replace(base, profile_id=n) for n in ("shipped","user","project","request")]
    for count, scope in [(0,c.SelectionScope.SHIPPED),(1,c.SelectionScope.USER),
                         (2,c.SelectionScope.PROJECT),(3,c.SelectionScope.REQUEST)]:
        kwargs = dict(zip(("user","project","request"), values[1:count+1]))
        result, selected = resolve_profile(shipped=values[0], project_selected=True, **kwargs)
        assert result.profile_id == values[count].profile_id
        assert selected == scope
    result, scope = resolve_profile(shipped=base, project=values[2], project_selected=False)
    assert scope is c.SelectionScope.SHIPPED
    result, _ = resolve_profile(shipped=replace(base, persistent_payloads=True), allow_persistence=False)
    assert not result.persistent_payloads


def locations(tmp_path, project=True):
    installed, user, root = (tmp_path / n for n in ("installed","user","project"))
    installed.mkdir()
    root.mkdir()
    return StateLocations.resolve(user_root=user, project_root=root if project else None, installation_root=installed)


def test_state_paths_no_project_cwd_upgrade_and_custom_defaults(tmp_path, monkeypatch):
    loc = locations(tmp_path, False)
    store = StateStore(loc)
    assert store.read(c.StateOwner.USER)["privacy"]["persistent_payloads"] is False
    assert not loc.user.exists()
    value = profile(profile_id="custom")
    store.put(value)
    data = store.read(c.StateOwner.USER)
    data["defaults"]["profile"] = "custom"
    store.save(c.StateOwner.USER, data)
    monkeypatch.chdir(loc.installation)
    assert store.resolve(shipped=profile())[0].profile_id == "custom"
    assert store.selected_profile()[0].profile_id == "custom"
    assert store.selected_profile("custom")[0].profile_id == "custom"
    upgraded = StateStore(StateLocations.resolve(user_root=loc.user, installation_root=tmp_path / "new-install"))
    assert upgraded.resolve(shipped=profile(version="2"))[0] == value
    with pytest.raises(StateError, match="explicit"):
        store.read(c.StateOwner.PROJECT)
    assert not list(loc.installation.iterdir())


def test_project_selection_and_restrictive_privacy(tmp_path):
    loc = locations(tmp_path)
    store = StateStore(loc)
    cloud = profile(True, True, profile_id="cloud")
    store.put(cloud)
    user = store.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    store.save(c.StateOwner.USER, user)
    project = store.read(c.StateOwner.PROJECT)
    project["selection"]["profile"] = "cloud"
    project["context_policy"]["allow_remote"] = False
    store.save(c.StateOwner.PROJECT, project)
    with pytest.raises(ValueError):
        store.resolve(shipped=profile())
    project["context_policy"]["allow_remote"] = True
    store.save(c.StateOwner.PROJECT, project)
    value, scope = store.resolve(shipped=profile())
    assert value == cloud and scope is c.SelectionScope.PROJECT


def test_migration_is_explicit_recoverable_and_newer_schema_blocks(tmp_path):
    loc = locations(tmp_path)
    store = StateStore(loc)
    loc.user.mkdir()
    path = loc.user / "settings.json"
    old = {"schema_version": 1, "profiles": {"custom": encode_contract(profile())},
           "personas": {}, "references": {}}
    raw = json.dumps(old)
    path.write_text(raw)
    with pytest.raises(StateError, match="migration_required"):
        store.read(c.StateOwner.USER)
    store.migrate(c.StateOwner.USER)
    assert path.with_suffix(".v1.backup.json").read_text() == raw
    assert store.read(c.StateOwner.USER)["profiles"] == old["profiles"]
    data = store.read(c.StateOwner.USER)
    data["schema_version"] = 99
    path.write_text(json.dumps(data))
    before = path.read_bytes()
    with pytest.raises(StateError, match="unknown_or_newer"):
        store.read(c.StateOwner.USER)
    with pytest.raises(StateError):
        store.save(c.StateOwner.USER, store.empty(c.StateOwner.USER))
    assert path.read_bytes() == before


@pytest.mark.parametrize("malicious", ["sk-synthetic12345678", "Bearer synthetic123", "api_key=synthetic",
    "https://user:secret@example.test", "https://example.test?key=synthetic"])
def test_secret_export_rejected_in_arbitrary_fields(tmp_path, malicious):
    store = StateStore(locations(tmp_path))
    with pytest.raises(ValueError):
        store.put(profile(profile_id=malicious))
    with pytest.raises(ValueError):
        reject_secrets({"innocent": [malicious]})
    with pytest.raises(ValueError):
        encode_contract(profile(profile_id="opaque-secret"), known_secrets=("opaque-secret",))


def test_persona_references_export_and_explicit_deletion(tmp_path):
    loc = locations(tmp_path)
    store = StateStore(loc)
    persona = c.Persona("custom", "1", "Custom", "Explain carefully", tuple(c.Intent),
                        "selected only", "review", c.Provenance("user","custom","hash"))
    reference = c.CredentialReference(c.CredentialStore.ENVIRONMENT, "SYNTHETIC_API_KEY")
    store.put(persona)
    store.put(reference)
    exported = store.export(c.StateOwner.USER)
    assert "SYNTHETIC_API_KEY" in exported and "Explain carefully" in exported
    assert decode_contract(c.Persona, json.loads(exported)["personas"]["custom"]) == persona
    scope = c.DeletionScope(c.StateContract(c.StateOwner.USER, c.StateCategory.CREDENTIAL_REFERENCES), "references:SYNTHETIC_API_KEY")
    with pytest.raises(StateError):
        store.delete(scope, confirmed_scope_hash="wrong")
    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    assert not store.read(c.StateOwner.USER)["references"]
    assert store.read(c.StateOwner.USER)["personas"]
    source = loc.project.parent.parent / "source.modelspec"
    source.write_text("source")
    from core.llm.cache import DiskCache, CacheRecord
    cache = DiskCache(store.cache_root(), scope="generation")
    embed = DiskCache(store.cache_root(), scope="embedding")
    cache.set("one", CacheRecord("local","m","a",{}))
    embed.set("two", CacheRecord("local","m","b",{}))
    scope = c.DeletionScope(c.StateContract(c.StateOwner.USER, c.StateCategory.CACHE_INDEX), "generation")
    store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
    assert cache.get("one") is None and embed.get("two")
    assert source.read_text() == "source"


def test_storage_readonly_and_installation_refused(tmp_path, monkeypatch):
    loc = locations(tmp_path)
    with pytest.raises(StateError):
        StateLocations.resolve(user_root=loc.installation / "user", installation_root=loc.installation)
    with pytest.raises(StateError):
        StateLocations.resolve(user_root="relative")
    store = StateStore(loc)
    def denied(*args, **kwargs):
        raise PermissionError("synthetic secret should not escape")
    monkeypatch.setattr(type(tmp_path), "mkdir", denied)
    with pytest.raises(StateError, match="storage_unavailable"):
        store.put(profile())
    assert not loc.user.exists()

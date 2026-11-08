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


def test_worktrees_share_user_profiles_but_keep_project_selections_and_policy(tmp_path, monkeypatch):
    from core.llm.ipython import NativeAssistant
    from gui.pyxcybsim_workbench.services.llm_profile_service import ProfileConfiguration

    primary, feature = tmp_path / "primary", tmp_path / "feature"
    primary.mkdir()
    feature.mkdir()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local-app-data"))
    author = NativeAssistant(project_root=primary)
    state = author.service.state
    state.put(profile(profile_id="local-default"))
    cloud = profile(True, True, profile_id="author-cloud")
    state.put(cloud)
    user = state.read(c.StateOwner.USER)
    user["defaults"]["profile"] = "local-default"
    user["privacy"]["allow_remote"] = True
    state.save(c.StateOwner.USER, user)
    project = state.read(c.StateOwner.PROJECT)
    project["selection"]["profile"] = "author-cloud"
    state.save(c.StateOwner.PROJECT, project)

    monkeypatch.chdir(feature)
    candidate = NativeAssistant(project_root=feature)
    other = candidate.service.state
    assert other.locations.user == state.locations.user
    assert other.locations.project == feature / ".pyxcybsim" / "llm"
    assert state.selected_profile() == (cloud, c.SelectionScope.PROJECT)
    assert other.selected_profile()[0].profile_id == "local-default"
    assert other.selected_profile("author-cloud") == (cloud, c.SelectionScope.REQUEST)
    assert set(ProfileConfiguration(candidate.service).names) == {"local-default", "author-cloud"}
    assert not other.locations.project.exists()
    project["context_policy"]["allow_remote"] = False
    state.save(c.StateOwner.PROJECT, project)
    with pytest.raises(ValueError, match="remote_egress_disabled"):
        state.selected_profile("author-cloud")
    assert other.selected_profile("author-cloud")[0] == cloud

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "restricted-launch"))
    restricted = NativeAssistant(project_root=feature)
    assert not restricted.selections()["profiles"]
    with pytest.raises(StateError, match="selected_profile_missing"):
        restricted.service.state.selected_profile("author-cloud")
    explicit = NativeAssistant(user_root=state.locations.user, project_root=feature)
    assert explicit.selections()["profiles"] == candidate.selections()["profiles"]
    assert explicit.service.state.selected_profile("author-cloud")[0] == cloud
    assert not restricted.service.state.locations.user.exists()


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


def storage_fixture(tmp_path, *, project=True):
    store = StateStore(locations(tmp_path, project))
    store.put(profile())
    store.put(profile(profile_id="other", persistent_payloads=True))
    store.put(c.CredentialReference(c.CredentialStore.ENVIRONMENT, "SYNTHETIC_API_KEY"))
    data = store.read(c.StateOwner.USER)
    data["defaults"]["profile"] = "fixture"
    store.save(c.StateOwner.USER, data)
    return store


@pytest.mark.parametrize("project", [True, False])
@pytest.mark.parametrize("user_flag,profile_flag", [(None, True), (True, None), (True, True), (False, False)])
def test_storage_review_exact_fields_and_revocation(tmp_path, project, user_flag, profile_flag):
    store = storage_fixture(tmp_path, project=project)
    before = store.read(c.StateOwner.USER)
    disk = store._path(c.StateOwner.USER).read_bytes()
    review = store.review_storage_permissions()
    assert not review.effective_permitted and not review.history_enabled
    assert store._path(c.StateOwner.USER).read_bytes() == disk
    changed = ((user_flag is not None and user_flag != before["privacy"]["persistent_payloads"])
        or (profile_flag is not None and profile_flag != before["profiles"]["fixture"]["persistent_payloads"]))
    result = store.update_storage_permissions(review, user_permitted=user_flag, profile_permitted=profile_flag)
    if user_flag is not None:
        before["privacy"]["persistent_payloads"] = user_flag
    if profile_flag is not None:
        before["profiles"]["fixture"]["persistent_payloads"] = profile_flag
    before["compaction_policy_revision"] += int(changed)
    assert store.read(c.StateOwner.USER) == before
    assert result == store.review_storage_permissions()
    assert result.effective_permitted == bool(user_flag and profile_flag)
    assert not store.history_policy()["enabled"]
    store.update_storage_permissions(result, user_permitted=False, profile_permitted=False)
    assert not store.selected_profile()[0].persistent_payloads
    assert not store.read(c.StateOwner.USER)["privacy"]["allow_remote"]


@pytest.mark.parametrize("change", ["user", "profile", "project", "association", "selection"])
def test_storage_review_conflicts_preserve_intervening_changes(tmp_path, change):
    store = storage_fixture(tmp_path)
    review = store.review_storage_permissions()
    if change == "association":
        store = StateStore(StateLocations.resolve(user_root=store.locations.user,
            installation_root=store.locations.installation))
    elif change == "profile":
        store.put(profile(version="2"))
    else:
        owner = c.StateOwner.PROJECT if change == "project" else c.StateOwner.USER
        data = store.read(owner)
        if change == "project":
            data["context_policy"]["persistent_payloads"] = False
        elif change == "selection":
            data["defaults"]["profile"] = "other"
        else:
            data["privacy"]["allow_remote"] = True
        store.save(owner, data)
    current = store._path(c.StateOwner.USER).read_bytes()
    with pytest.raises(StateError, match="storage_review_changed"):
        store.update_storage_permissions(review, user_permitted=True, profile_permitted=True)
    assert store._path(c.StateOwner.USER).read_bytes() == current


def test_storage_review_project_denial_and_history_preserved(tmp_path):
    store = storage_fixture(tmp_path)
    data = store.read(c.StateOwner.PROJECT)
    data["context_policy"]["persistent_payloads"] = False
    store.save(c.StateOwner.PROJECT, data)
    project_bytes = store._path(c.StateOwner.PROJECT).read_bytes()
    store.migrate(c.StateOwner.USER, target_version=3)
    store.configure_history(store.locations.project.parent.parent, enabled=True)
    history = store.read(c.StateOwner.USER)["history_policy"]
    result = store.update_storage_permissions(store.review_storage_permissions(), user_permitted=True, profile_permitted=True)
    assert result.user_permitted and result.profile_permitted and not result.effective_permitted
    assert store._path(c.StateOwner.PROJECT).read_bytes() == project_bytes
    assert store.read(c.StateOwner.USER)["history_policy"] == history
    assert result.history_enabled


@pytest.mark.parametrize("failure", ["write", "user_lock", "project_lock", "corrupt", "newer", "missing", "invalid"])
def test_storage_review_fail_closed_and_atomic(tmp_path, monkeypatch, failure):
    import core.llm.state as state_module
    store = storage_fixture(tmp_path)
    review = store.review_storage_permissions()
    path = store._path(c.StateOwner.USER)
    if failure == "corrupt":
        path.write_text("{invalid")
    elif failure == "newer":
        data = store.read(c.StateOwner.USER)
        data["schema_version"] = 999
        path.write_text(json.dumps(data))
    elif failure in {"missing", "invalid"}:
        data = store.read(c.StateOwner.USER)
        if failure == "missing":
            del data["profiles"]["fixture"]
        else:
            data["profiles"]["fixture"]["generation"] = None
        path.write_text(json.dumps(data))
    elif failure.endswith("lock"):
        owner = c.StateOwner.USER if failure == "user_lock" else c.StateOwner.PROJECT
        lock = store._path(owner).with_suffix(".lock")
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text("")
    else:
        def denied(*args):
            raise PermissionError("synthetic-private-message")
        monkeypatch.setattr(state_module.os, "replace", denied)
    before = path.read_bytes()
    with pytest.raises((StateError, ValueError)) as caught:
        store.update_storage_permissions(review, user_permitted=True, profile_permitted=True)
    assert "synthetic-private-message" not in str(caught.value)
    assert path.read_bytes() == before


def test_storage_review_concurrent_writer_and_project_lock(tmp_path, monkeypatch):
    store = storage_fixture(tmp_path)
    first = store.review_storage_permissions()
    second = store.review_storage_permissions()
    original = store._write
    attempted = []
    def write(path, data):
        other = StateStore(store.locations)
        with pytest.raises(StateError, match="locked"):
            other.save(c.StateOwner.PROJECT, other.read(c.StateOwner.PROJECT))
        attempted.append(True)
        original(path, data)
    monkeypatch.setattr(store, "_write", write)
    store.update_storage_permissions(first, user_permitted=True)
    with pytest.raises(StateError, match="storage_review_changed"):
        store.update_storage_permissions(second, profile_permitted=True)
    assert attempted == [True]
    assert store.read(c.StateOwner.USER)["privacy"]["persistent_payloads"]
    assert not store.read(c.StateOwner.USER)["profiles"]["fixture"]["persistent_payloads"]


def test_storage_review_parallel_writers_and_retained_caches(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from core.llm.cache import CacheRecord, DiskCache

    store = storage_fixture(tmp_path)
    review = store.review_storage_permissions()
    barrier = Barrier(2)
    def writer(flag):
        other = StateStore(store.locations)
        barrier.wait(timeout=3)
        try:
            other.update_storage_permissions(review, **{flag: True})
            return True
        except StateError:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(writer, ("user_permitted", "profile_permitted")))
    assert sum(results) == 1
    current = store.review_storage_permissions()
    assert current.user_permitted != current.profile_permitted
    enabled = store.update_storage_permissions(current, user_permitted=True, profile_permitted=True)
    caches = [DiskCache(store.cache_root(), scope=scope) for scope in ("generation", "embedding", "index")]
    for cache in caches:
        cache.set("fixture", CacheRecord("local", "fixture", "synthetic retained payload", {}))
    store.update_storage_permissions(enabled, user_permitted=False, profile_permitted=False)
    assert all(cache.get("fixture").text == "synthetic retained payload" for cache in caches)
    assert not store.selected_profile()[0].persistent_payloads

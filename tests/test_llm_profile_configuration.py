"""UX2-B synthetic configuration; no SDK/network/credential access."""
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.assistance import AssistanceService
from core.llm.profiles import decode_contract, encode_contract
from core.llm.state import StateError, StateStore
from gui.pyxcybsim_workbench.services.llm_profile_service import (
    ProfileConfiguration,
    ProfileDraft,
    RouteDraft,
)
from tests.test_llm_profiles import locations, profile

pytestmark = pytest.mark.sandbox


def manager(tmp_path, project=True):
    store = StateStore(locations(tmp_path, project))
    store.put(profile())
    return ProfileConfiguration(AssistanceService(state=store))


@pytest.mark.parametrize("project", [True, False])
def test_crud_preserves_unrelated_state_and_precedence(tmp_path, project):
    service = manager(tmp_path, project)
    store = service.state
    before = store.read(c.StateOwner.USER)
    draft = replace(service.draft("fixture"), name="created", copy_from="fixture")
    created = service.save(draft)
    assert created.profile_id == "created"
    assert created.generation == profile().generation
    service.select("created")
    assert store.selected_profile()[0].profile_id == "created"
    if project:
        data = store.read(c.StateOwner.PROJECT)
        data["selection"]["profile"] = "fixture"
        store.save(c.StateOwner.PROJECT, data)
        service.refresh()
        assert store.selected_profile()[0].profile_id == "fixture"
        assert store.selected_profile("created")[0].profile_id == "created"
    service.save(replace(service.draft("created"), parameters=c.ProfileParameters(0.4, None, 5.0, 10.0)), original="created")
    service.duplicate("created", "duplicate")
    assert replace(service.profile("duplicate"), profile_id="created") == service.profile("created")
    service.delete("duplicate", confirmed=True)
    after = store.read(c.StateOwner.USER)
    assert after["profiles"]["fixture"] == before["profiles"]["fixture"]
    for key in ("personas", "references", "privacy", "schema_version"):
        assert after[key] == before[key]


@pytest.mark.parametrize("change", ["user", "project", "lock", "write"])
def test_cas_locks_and_atomic_failure(tmp_path, monkeypatch, change):
    service = manager(tmp_path)
    store = service.state
    if change in {"user", "project"}:
        owner = c.StateOwner.USER if change == "user" else c.StateOwner.PROJECT
        data = store.read(owner)
        if change == "user":
            data["defaults"]["persona"] = "external"
        else:
            data["context_policy"]["allow_remote"] = False
        store.save(owner, data)
    elif change == "lock":
        store.locations.project.mkdir(parents=True, exist_ok=True)
        (store.locations.project / "settings.lock").touch()
    else:
        def fail(*_):
            raise StateError("state_storage_unavailable")
        monkeypatch.setattr(store, "_write", fail)
    before = store._path(c.StateOwner.USER).read_bytes()
    with pytest.raises(StateError):
        service.duplicate("fixture", "copy")
    assert store._path(c.StateOwner.USER).read_bytes() == before
    assert not (store.locations.user / "settings.lock").exists()


@pytest.mark.parametrize("reference", ["user", "project", "active"])
def test_delete_confirmed_and_in_use(tmp_path, reference):
    service = manager(tmp_path)
    if reference == "active":
        service.active_id = "fixture"
    else:
        owner = c.StateOwner.USER if reference == "user" else c.StateOwner.PROJECT
        data = service.state.read(owner)
        data["defaults" if reference == "user" else "selection"]["profile"] = "fixture"
        service.state.save(owner, data)
        service.refresh()
    with pytest.raises(StateError, match="confirmation"):
        service.delete("fixture")
    with pytest.raises(StateError, match="in_use"):
        service.delete("fixture", confirmed=True)


@pytest.mark.parametrize("kind,g_remote,e_remote", [("LOCAL", False, False), ("CLOUD", True, True),
    ("HYBRID", True, False), ("HYBRID", False, True)])
def test_independent_routes_validated_without_provider(tmp_path, kind, g_remote, e_remote):
    service = manager(tmp_path)
    def route(remote):
        return RouteDraft(True, "local", "explicit-model", "https://fixture.invalid" if remote else
            "http://127.0.0.1:8080", "remote" if remote else "local", True)
    value = service.build(ProfileDraft("new", kind, route(g_remote), route(e_remote), remote=g_remote or e_remote))
    assert c.profile_policy(value).allowed
    assert value.generation.model.resolved is None
    assert "qualification UNKNOWN" in service.describe("fixture")


@pytest.mark.parametrize("mutation", ["hybrid", "groq", "unknown", "secret", "model", "attestation", "endpoint"])
def test_invalid_routes_rejected_without_write(tmp_path, mutation):
    service = manager(tmp_path)
    draft = replace(service.draft("fixture"), name="new", copy_from="fixture")
    if mutation == "hybrid":
        draft = replace(draft, kind="HYBRID")
    elif mutation == "groq":
        draft = replace(draft, embedding=replace(draft.embedding, adapter="groq", locality="remote",
            endpoint="https://api.groq.com/openai/v1", credential_name="SYNTHETIC_KEY"), remote=True)
    elif mutation == "unknown":
        base = service.profile("fixture")
        service.state.put(replace(base, generation=replace(base.generation,
            capabilities=replace(base.generation.capabilities, generation=c.Support.UNKNOWN))))
        service.refresh()
    else:
        field, value = {"secret": ("credential_name", "sk-synthetic123456789"),
            "model": ("model", ""), "attestation": ("attested", False),
            "endpoint": ("endpoint", "https://user:private@fixture.invalid")}[mutation]
        draft = replace(draft, generation=replace(draft.generation, **{field: value}))
    before = service.state._path(c.StateOwner.USER).read_bytes()
    with pytest.raises((ValueError, TypeError, StateError)):
        service.save(draft)
    assert service.state._path(c.StateOwner.USER).read_bytes() == before


def test_parameters_backward_compatible_and_applied(tmp_path):
    service = manager(tmp_path)
    raw = encode_contract(service.profile("fixture"))
    raw.pop("parameters")
    assert decode_contract(c.ResolvedProfile, raw).parameters is None
    service.save(replace(service.draft("fixture"), parameters=c.ProfileParameters(0.3, 0.8, 4.0, 9.0)), original="fixture")
    request = service.assistance.request("Synthetic question", request_id="synthetic", profile_id="fixture")
    cfg, _ = service.assistance._config(request)
    assert (cfg.temperature, cfg.top_p, cfg.timeout_s, cfg.deadline_s) == (0.3, 0.8, 4.0, 9.0)


def test_project_denial_visible_not_bypassed(tmp_path):
    service = manager(tmp_path)
    data = service.state.read(c.StateOwner.PROJECT)
    data["context_policy"]["allow_remote"] = False
    service.state.save(c.StateOwner.PROJECT, data)
    service.refresh()
    cloud = replace(service.draft("fixture"), name="cloud", kind="CLOUD", remote=True,
        generation=RouteDraft(True, "local", "model", "https://fixture.invalid", "remote", True),
        embedding=RouteDraft())
    service.save(cloud, allow_remote=True)
    assert "project=False" in service.describe("cloud")
    with pytest.raises(ValueError):
        service.state.selected_profile("cloud")


def test_concurrent_profile_editors_have_one_winner(tmp_path):
    from threading import Barrier, Thread
    service = manager(tmp_path)
    other = ProfileConfiguration(service.assistance)
    barrier, results = Barrier(2), []
    def save(editor, name):
        barrier.wait(timeout=3)
        try:
            editor.duplicate("fixture", name)
            results.append("saved")
        except StateError:
            results.append("blocked")
    threads = [Thread(target=save, args=(editor, name)) for editor, name in ((service, "a"), (other, "b"))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)
        assert not thread.is_alive()
    assert sorted(results) == ["blocked", "saved"]
    assert len(service.state.read(c.StateOwner.USER)["profiles"]) == 2


def test_profile_parameters_change_revokes_authorized_preview(tmp_path):
    from core.llm.assistance import AssistanceError
    from core.llm.client import CancellationToken
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    from tests.gui.test_workbench_llm_execution import setup
    adapter, calls = setup(tmp_path)
    prepared = adapter.prepare(LlmQuestionInput("Keep the original question"))
    auth = adapter.service.authorize(prepared.shared, explicit_action=True)
    editor = ProfileConfiguration(adapter.service)
    editor.save(replace(editor.draft("fixture"), parameters=c.ProfileParameters(0.2)), original="fixture")
    with pytest.raises(AssistanceError, match="^stale_preparation$"):
        adapter.execute(prepared, auth, cancellation=CancellationToken())
    assert not calls


def test_project_access_denial_does_not_fall_back_to_no_project(tmp_path, monkeypatch):
    import core.llm.state as state_module
    service = manager(tmp_path)
    before = service.state.export(c.StateOwner.USER)
    project_lock = service.state.locations.project / "settings.lock"
    native_open = state_module.os.open
    def denied(path, *args, **kwargs):
        if path == project_lock:
            raise PermissionError("synthetic project denial")
        return native_open(path, *args, **kwargs)
    monkeypatch.setattr(state_module.os, "open", denied)
    with pytest.raises(StateError, match="unavailable_or_locked"):
        service.duplicate("fixture", "copy")
    assert service.state.export(c.StateOwner.USER) == before
    assert service.state.locations.project is not None

"""Offline contract for USER-owned, versioned research preferences."""
import json
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.research_settings import ResearchSettings, ResearchSettingsError
from core.llm.state import HISTORY_SCHEMA, StateError, StateLocations, StateStore

pytestmark = pytest.mark.sandbox


@pytest.fixture
def store(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    return StateStore(StateLocations.resolve(user_root=tmp_path / "user", project_root=project))


def test_legacy_settings_and_project_policy_stay_separate(store):
    assert store.research_configuration() == (ResearchSettings(), 0)
    assert not store.locations.user.exists()
    project = store.read(c.StateOwner.PROJECT)
    project["context_policy"]["allow_remote"] = False
    store.save(c.StateOwner.PROJECT, project)
    path = store.locations.project / "settings.json"
    project_bytes = path.read_bytes()
    user = store.read(c.StateOwner.USER)
    settings = ResearchSettings(general_backend="searxng", scholarly_backend="pubmed",
        searxng_instance="https://Search.Example.org/", searxng_engine="duckduckgo",
        search_language="es-ES", max_results=5)
    assert store.set_research_settings(settings)

    reopened = StateStore(store.locations)
    assert reopened.research_configuration() == (settings, 1)
    assert reopened.research_settings().searxng_instance == "https://search.example.org"
    assert path.read_bytes() == project_bytes
    saved_user = reopened.read(c.StateOwner.USER)
    assert {key: value for key, value in saved_user.items() if key != "research"} == user
    assert set(saved_user["research"]["preferences"]) == {
        "schema_version", "general_backend", "scholarly_backend", "searxng_instance",
        "searxng_engine", "search_language", "max_results",
    }
    with pytest.raises(StateError, match="invalid_state_schema"):
        store.save(c.StateOwner.PROJECT, dict(project, research=saved_user["research"]))


def test_revision_survives_aba_generic_save_and_history_migration(store):
    original = store.research_configuration()
    old_user = store.read(c.StateOwner.USER)
    choice = replace(original[0], scholarly_backend="pubmed")
    assert store.set_research_settings(choice, expected=original)
    assert store.set_research_settings(original[0], expected=(choice, 1))
    with pytest.raises(StateError, match="research_settings_changed"):
        store.set_research_settings(choice, expected=original)
    assert not store.set_research_settings(original[0], expected=(original[0], 2))
    old_user["privacy"]["allow_remote"] = True
    store.save(c.StateOwner.USER, old_user)
    store.migrate(c.StateOwner.USER, target_version=HISTORY_SCHEMA)
    assert store.research_configuration() == (original[0], 2)
    assert store.read(c.StateOwner.USER)["privacy"]["allow_remote"]


def test_import_rebases_research_revision_and_legacy_import_keeps_preferences(store):
    choice = ResearchSettings(scholarly_backend="pubmed")
    store.set_research_settings(choice)
    export = json.loads(store.export(c.StateOwner.USER))
    legacy = dict(export)
    legacy.pop("research")
    store.set_research_settings(ResearchSettings())
    store.import_state(c.StateOwner.USER, json.dumps(export))
    assert store.research_configuration() == (choice, 3)
    store.import_state(c.StateOwner.USER, json.dumps(legacy))
    assert store.research_configuration() == (choice, 3)


@pytest.mark.parametrize("url", [
    "https://example.org:443", "http://example.org", "https://127.0.0.1", "https://[::1]",
    "https://local.localhost", "https://example.org/path", "https://example.org/?api_key=secret",
    "https://example.org/#", "https://user:password@example.org", "https://example.org\\@another.org",
])
def test_noncanonical_or_private_instance_settings_are_rejected(url):
    with pytest.raises(ResearchSettingsError, match="invalid_searxng_instance"):
        ResearchSettings(general_backend="searxng", searxng_instance=url, searxng_engine="bing")


@pytest.mark.parametrize("change", [
    {"schema_version": True}, {"max_results": True}, {"max_results": 9},
    {"general_backend": "ddgs"}, {"search_language": "en-us"},
    {"searxng_engine": "auto"}, {"searxng_engine": "bing,google"}, {"searxng_engine": "bing  google"},
])
def test_unqualified_settings_are_rejected(change):
    with pytest.raises(ResearchSettingsError):
        ResearchSettings(**change)


def test_newer_or_unrecognized_research_blocks_fail_closed(store):
    store.set_research_settings(ResearchSettings(scholarly_backend="pubmed"))
    user = store.read(c.StateOwner.USER)
    user["research"]["preferences"]["permission_enabled"] = True
    (store.locations.user / "settings.json").write_text(json.dumps(user), encoding="utf-8")
    with pytest.raises(StateError, match="invalid_research_settings"):
        store.research_settings()

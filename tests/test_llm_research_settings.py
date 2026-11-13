"""Offline contract for USER-owned, versioned research preferences."""
import json
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.research import (
    ResearchChannel,
    ResearchError,
    ResearchOperation,
    ResearchSession,
    ResearchStatus,
    configured_backend,
)
from core.llm.research_request import interpret_research, prepare_public_request
from core.llm.research_settings import PDFLimits, ResearchSettings, ResearchSettingsError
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


@pytest.mark.parametrize(("provider", "destination"), [
    ("marginalia", "https://api2.marginalia-search.com"),
    ("mwmbl", "https://api.mwmbl.org"),
])
def test_public_web_provider_persists_without_enabling_research(store, provider, destination):
    with pytest.raises(ResearchError, match="research_general_backend_unavailable"):
        configured_backend(store.research_settings(), ResearchChannel.WEB)
    preferences = ResearchSettings(general_backend=provider, max_results=5)
    store.set_research_settings(preferences)
    reopened = StateStore(store.locations)
    assert reopened.research_configuration() == (preferences, 1)
    assert not reopened.read(c.StateOwner.USER)["privacy"]["allow_remote"]
    route = configured_backend(reopened.research_settings(), ResearchChannel.WEB).route
    assert route.backend_id == provider and route.limits.results == 5
    assert route.destination == destination
    assert configured_backend(reopened.research_settings(), ResearchChannel.SCHOLARLY).route.backend_id == "europe-pmc"


def test_user_pdf_limits_persist_and_legacy_documents_keep_legacy_bounds(store):
    original = store.research_configuration()
    assert original[0].pdf_limits == PDFLimits()
    limits = PDFLimits(download_bytes=4 * 1024 * 1024, max_pages=55, max_characters=90_000,
                       extraction_seconds=7, max_evidence_characters=8_000)
    updated = replace(original[0], pdf_limits=limits)
    assert store.set_research_settings(updated, expected=original)
    reopened = StateStore(store.locations)
    assert reopened.research_configuration() == (updated, 1)
    assert reopened.pdf_configuration() == (limits, 1)
    route = configured_backend(updated, ResearchChannel.WEB, "https://example.org/paper.pdf", defer_pdf=True).route
    assert route.limits_for(ResearchOperation.DOCUMENT, expect_pdf=True).response_bytes == limits.download_bytes
    assert route.limits_for(ResearchOperation.DOCUMENT).response_bytes == 512 * 1024
    legacy = configured_backend(updated, ResearchChannel.WEB, "https://example.org/paper.pdf").route
    assert legacy.limits_for(ResearchOperation.DOCUMENT, expect_pdf=True).response_bytes == 512 * 1024
    with pytest.raises(ResearchSettingsError, match="invalid_pdf_download_bytes"):
        PDFLimits(download_bytes=8 * 1024 * 1024 + 1)
    assert reopened.set_research_settings(original[0], expected=(updated, 1))
    assert reopened.research_configuration() == (original[0], 2)
    assert reopened.pdf_configuration() == (original[0].pdf_limits, 2)


def test_named_marginalia_preview_and_grant_are_stale_after_route_change(store):
    user = store.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    store.save(c.StateOwner.USER, user)
    alternatives = ResearchSettings(general_backend="searxng",
                                    searxng_instance="https://search.example.org", searxng_engine="brave")
    store.set_research_settings(alternatives)
    session = ResearchSession(store, backend_factory=configured_backend)
    request = interpret_research("Search Marginalia for OpenModelica")
    named_mwmbl = interpret_research("Busca en Mwmbl sobre OpenModelica")
    assert named_mwmbl.provider_id == "mwmbl" and named_mwmbl.target == "OpenModelica"
    with pytest.raises(ResearchError, match="research_destination_not_permitted"):
        prepare_public_request(session, request, review_disabled=True)
    with pytest.raises(ResearchError, match="research_destination_not_permitted"):
        prepare_public_request(session, named_mwmbl, review_disabled=True)
    with pytest.raises(ResearchError, match="research_destination_not_permitted"):
        interpret_research("Search DDGS for OpenModelica")

    store.set_research_settings(ResearchSettings(general_backend="marginalia"))
    preview = prepare_public_request(session, request, review_disabled=True)
    assert preview.route.backend_id == "marginalia"
    grant = session.grant_public(explicit=True, preview=preview)
    authorization = session.authorize(preview, explicit=True, expected_grant_id=grant.grant_id)
    store.set_research_settings(alternatives)
    result = session.execute(preview, authorization)
    assert result.receipt.status is ResearchStatus.STALE
    assert result.receipt.attempted_at is None
    assert session.grant_status is None

    store.set_research_settings(ResearchSettings(general_backend="mwmbl"))
    preview = prepare_public_request(session, named_mwmbl, review_disabled=True)
    assert preview.route.backend_id == "mwmbl"
    assert preview.target.outbound_url == "https://api.mwmbl.org/api/v2/search/?q=OpenModelica"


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
    {"general_backend": "ddgs"}, {"general_backend": "auto"}, {"general_backend": "marginalia,searxng"},
    {"search_language": "en-us"},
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

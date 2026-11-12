"""Shared routing and authorization regressions, using only in-process transports."""

import json
from dataclasses import replace
from urllib.parse import parse_qs, urlsplit

import pytest

from core.llm import contracts as c
from core.llm.ipython import NativeAssistant
from core.llm.research import (
    Disclosure,
    ResearchChannel,
    ResearchError,
    ResearchOperation,
    ResearchStatus,
    SourceStatus,
)
from core.llm.research_documents import PublicDocument
from core.llm.research_europe_pmc import EuropePMC
from core.llm.research_http import HTTPPayload
from core.llm.research_providers import PubMed, SearXNG
from core.llm.research_request import interpret_research
from core.llm.research_settings import ResearchSettings

pytestmark = pytest.mark.sandbox


class Fixture:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def get(self, url, limits, *, cancelled, before_send, on_response):
        before_send()
        self.calls.append(url)
        on_response()
        return self.payload


def test_native_selected_routes_and_exact_page_authorization(tmp_path, monkeypatch):
    url = "https://docs.example.org/openmodelica"
    search = Fixture(json.dumps({"results": [{"url": url, "title": "OpenModelica fixture",
        "engine": "brave", "engines": ["brave"], "content": "Discovery snippet"}]}).encode())
    page = Fixture(HTTPPayload(b"<h1>Example docs</h1><script>do not load</script><p>Use the API.</p>", "text/html"))
    science = Fixture(b'{"esearchresult":{"count":"1","idlist":["11237011"]}}')
    monkeypatch.setattr("core.llm.research_providers.PubMed", lambda **options: PubMed(fixture=science, **options))
    monkeypatch.setattr("core.llm.research_providers.SearXNG", lambda *args, **options: SearXNG(
        *args, fixture=search, **options))
    monkeypatch.setattr("core.llm.research_documents.PublicDocument", lambda *args: PublicDocument(*args, fixture=page))
    monkeypatch.setattr("core.llm.research_europe_pmc.EuropePMC", lambda **options: EuropePMC(
        fixture=Fixture(b""), **options))

    native = NativeAssistant(user_root=tmp_path / "user")
    state = native.service.state
    user = state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    state.save(c.StateOwner.USER, user)
    prefs = ResearchSettings(general_backend="searxng", searxng_instance="https://search.example.org",
                             searxng_engine="brave", scholarly_backend="pubmed", max_results=3)
    state.set_research_settings(prefs)
    session = native.research
    assert not session.enabled
    with pytest.raises(ResearchError, match="destination_not_permitted"):
        native.prepare_research_request("Search Europe PMC for PBPK", review_disabled=True)
    with pytest.raises(ResearchError, match="destination_not_permitted"):
        native.prepare_research_request("Search Europe PMC for PBPK and analyze their abstracts", review_disabled=True)
    named = native.prepare_research_request("Search PubMed for PBPK", review_disabled=True)
    assert named.route.backend_id == "pubmed"
    with pytest.raises(ResearchError, match="research_full_text_provider_unsupported"):
        native.prepare_research_request("Get the full text of PMID 11237011", review_disabled=True)
    with pytest.raises(ResearchError, match="research_choose_one_document"):
        native.prepare_research_request("Localiza esta página y resume su contenido.", review_disabled=True)

    preview = native.prepare_research_request("Busca documentación sobre la API de OpenModelica.",
                                              review_disabled=True)
    assert preview.channel is ResearchChannel.WEB
    assert "operator may forward" in preview.review()
    assert not search.calls
    with pytest.raises(ResearchError, match="research_disabled"):
        session.authorize(preview, explicit=True)
    default_grant = session.grant_public(explicit=True, preview=preview)
    assert not default_grant.allow_selected_documents
    web_grant = session.grant_public(explicit=True, preview=preview, allow_selected_documents=True)
    result = session.execute(preview, session.authorize(preview, explicit=True, use_grant=True))
    assert result.sources[0].status is SourceStatus.DISCOVERED
    assert not result.sources[0].selectable
    assert parse_qs(urlsplit(search.calls[0]).query)["engines"] == ["brave"]

    discovered = result.sources[0]
    preview = native.prepare_research_request(f"Read {url}")
    assert not web_grant.matches(preview)
    with pytest.raises(ResearchError, match="grant_unavailable"):
        session.authorize(preview, explicit=True, use_grant=True)
    preview = session.prepare(ResearchOperation.DOCUMENT, discovered,
                              disclosure=Disclosure.PROJECT, channel=ResearchChannel.WEB)
    assert not web_grant.matches(preview)
    with pytest.raises(ResearchError, match="project_disclosure_required"):
        session.authorize(preview, explicit=True)

    preview = native.prepare_research_request("Localiza esta página y resume su contenido.", source=discovered)
    assert web_grant.matches(preview)
    result = session.execute(preview, session.authorize(preview, explicit=True, use_grant=True))
    assert page.calls == [url]
    assert session.grant_status.remaining == 3
    assert result.receipt.grant_id == web_grant.grant_id
    assert f"Exact GET {url}" in result.receipt.audit() and result.receipt.attempted_at
    assert result.sources[0].selectable and "do not load" not in result.sources[0].excerpt
    assert session.select(result.sources).citations(f"[{result.sources[0].handle}]")[0] == result.sources
    first_capture = result.sources[0]
    preview = native.prepare_research_request("Read this page", source=discovered)
    auth = session.authorize(preview, explicit=True, use_grant=True)
    session.revoke()
    with pytest.raises(ResearchError, match="current_approval_required"):
        session.execute(preview, auth)
    assert page.calls == [url]
    preview = native.prepare_research_request(f"Read {url}")
    page_grant = session.grant_public(explicit=True, preview=preview)
    assert (page_grant.target_url, page_grant.remaining) == (url, 1)
    repeated = session.execute(preview, session.authorize(preview, explicit=True, use_grant=True))
    assert repeated.sources[0].identity != first_capture.identity
    with pytest.raises(ResearchError, match="duplicate_citation_marker"):
        session.select((first_capture, repeated.sources[0]))

    preview = native.prepare_research_request("Read https://docs.example.org/wiki/Modelica_(language)")
    assert preview.target.outbound_url.endswith("/wiki/Modelica_(language)")
    preview = native.prepare_research_request("Read the PDF at https://docs.example.org/download")
    assert preview.expect_pdf and preview.target.outbound_url == "https://docs.example.org/download"
    with pytest.raises(ResearchError, match="research_choose_one_document"):
        native.prepare_research_request("Read this PDF")
    with pytest.raises(ResearchError, match="research_choose_one_document"):
        native.prepare_research_request("Read the PDF for PMID 11237011", source=discovered)
    assert interpret_research("Show me how to create a PDF") is None

    preview = native.prepare_research_request("Find the article PMID 11237011")
    assert preview.route.backend_id == "pubmed"
    assert preview.target.effective_query == "11237011[uid]"
    session.grant_public(explicit=True, preview=preview)
    auth = session.authorize(preview, explicit=True, use_grant=True)
    state.set_research_settings(replace(prefs, scholarly_backend="europe-pmc"))
    state.set_research_settings(prefs)
    stale = session.execute(preview, auth)
    assert stale.receipt.status is ResearchStatus.STALE
    assert stale.receipt.attempted_at is None
    assert not science.calls
    assert session.grant_status is None

"""Offline public PDF parsing and evidence admission through the shared research path."""
from __future__ import annotations

import io
import json
from dataclasses import replace
from email.message import Message
from hashlib import sha256
from pathlib import Path
from threading import Event
from time import monotonic

import pytest
from test_llm_assistance import setup
from test_llm_research import (
    TARGET_ARTICLE,
    TARGET_CORE,
    FixtureHTTP,
    result_bytes,
    send,
    set_remote,
)
from test_llm_research_adapters import preview, run

from core.llm import research_documents, research_pdf
from core.llm.prompts import ContextBudget
from core.llm.research import (
    Disclosure,
    ResearchChannel,
    ResearchError,
    ResearchLimits,
    ResearchOperation,
    ResearchSession,
    ResearchStatus,
    SourceStatus,
)
from core.llm.research_documents import PublicDocument, extract_document
from core.llm.research_europe_pmc import EuropePMC
from core.llm.research_http import HTTPPayload, read_response
from core.llm.research_providers import Mwmbl
from core.llm.research_request import ResearchRequest, prepare_public_request
from core.llm.research_settings import PDFLimits

pytestmark = pytest.mark.sandbox
PDF = "https://docs.example.org/openmodelica/manual.pdf"
MANUAL = (Path(__file__).parent / "fixtures" / "research_manual.pdf").read_bytes()
PDF_MEDIA = "application/pdf"
DEFAULT_LIMITS = ResearchLimits()


@pytest.fixture
def pypdf():
    if not research_pdf.pdf_parser_available():
        pytest.skip("The optional qualified public PDF parser is unavailable")
    return pytest.importorskip("pypdf")


def _extract(body, *, media=PDF_MEDIA, limits=DEFAULT_LIMITS, cancelled=lambda: False):
    return extract_document(HTTPPayload(body, media), url=PDF, limits=limits, cancelled=cancelled)


def test_pdf_pages_are_current_exact_citations_and_consume_context_budget(tmp_path, pypdf):
    fixture = FixtureHTTP(HTTPPayload(b"<html>Sign in to view the PDF</html>", "text/html"))
    service, model_calls = setup(tmp_path)
    set_remote(service.state)
    session = ResearchSession(service.state,
        backend_factory=lambda _settings, _channel, url: PublicDocument(url, fixture=fixture))
    session.enable(True)

    def read():
        return send(session, ResearchOperation.DOCUMENT, PDF, channel=ResearchChannel.WEB,
                    disclosure=Disclosure.PUBLIC)

    wrong_media = read()
    assert wrong_media.receipt.status is ResearchStatus.FAILED and wrong_media.receipt.preview.expect_pdf
    assert wrong_media.receipt.diagnostic == "research_pdf_expected" and not wrong_media.sources
    fixture.response = HTTPPayload(MANUAL[:100], PDF_MEDIA)
    failed = read()
    assert failed.receipt.status is ResearchStatus.FAILED and failed.receipt.response_received
    assert failed.receipt.diagnostic == "research_pdf_malformed" and not failed.sources
    fixture.response = HTTPPayload(MANUAL, PDF_MEDIA)
    result = read()
    assert fixture.calls == [PDF, PDF, PDF]
    assert result.receipt.status is ResearchStatus.COMPLETED
    document, = result.sources
    assert document.status is SourceStatus.DOCUMENT and not document.selectable
    assert document.canonical_url == document.final_url == PDF
    assert document.content_sha256 == sha256(MANUAL).hexdigest()
    assert document.observed_at == result.receipt.completed_at
    assert document.receipt_id == result.receipt.preview.preview_id
    assert tuple(section.heading for section in document.sections) == ("PDF page 1", "PDF page 2")
    first, second = document.section_capture(1), document.section_capture(2)
    assert first.handle != second.handle and first.excerpt != second.excerpt
    assert "1e-6" in first.excerpt and "µmol/L" in first.excerpt
    assert "getVersion()" in second.excerpt

    with pytest.raises(ResearchError, match="research_select_current_evidence"):
        session.select((document,))
    with pytest.raises(ResearchError, match="research_select_current_evidence"):
        session.select((replace(first, excerpt="Changed"),))
    with pytest.raises(ResearchError, match="research_selection_over_budget"):
        session.select((first,), budget=ContextBudget(max_item_chars=60))
    selected = session.select((second,))
    evidence, = selected.context(service.state, session=session, conversation_id=session.conversation_id)
    supplied = json.loads(evidence.text)
    assert supplied["section"] == "PDF page 2" and supplied["excerpt"] == second.excerpt
    assert supplied["url"] == supplied["final_url"] == PDF
    assert supplied["content_sha256"] == document.content_sha256
    assert "1e-6" not in evidence.text
    citations, diagnostics = selected.citations(f"[{second.handle}] [{first.handle}]")
    assert citations == (second,)
    assert diagnostics == ("unknown_or_unsupplied_research_citation",)
    assert not model_calls


@pytest.mark.parametrize(("payload", "media", "diagnostic"), [
    (b"<html>Sign in</html>", PDF_MEDIA, "research_pdf_signature_invalid"),
    (b"%PDF-1.7\n", "text/plain", "research_pdf_mime_mismatch"),
    (MANUAL[:100], PDF_MEDIA, "research_pdf_malformed"),
    (b"%PDF-1.7\nBad xref\nstartxref\n0\n%%EOF\n", PDF_MEDIA, "research_pdf_malformed"),
])
def test_pdf_mime_signature_and_structure(payload, media, diagnostic, request):
    if b"Bad xref" in payload:
        request.getfixturevalue("pypdf")
    with pytest.raises(ResearchError, match=diagnostic):
        _extract(payload, media=media)


def test_pdf_download_bound_and_unavailable_parser(monkeypatch):
    with pytest.raises(ResearchError, match="research_response_too_large"):
        _extract(MANUAL, limits=ResearchLimits(response_bytes=len(MANUAL) - 1))
    monkeypatch.setattr(research_pdf, "pdf_parser_available", lambda: False)
    with pytest.raises(ResearchError, match="research_pdf_parser_unavailable"):
        _extract(MANUAL)
    with pytest.raises(ResearchError, match="research_cancelled"):
        _extract(MANUAL, cancelled=lambda: True)


@pytest.mark.parametrize(("rows", "expected"), [
    ([{"availability": "Free", "documentStyle": "pdf", "url": PDF}], PDF),
    ([{"availability": "Subscription required", "documentStyle": "pdf", "url": PDF}], None),
    ([{"availability": "Free", "documentStyle": "html", "url": PDF}], None),
    ([{"availability": "Free", "documentStyle": "pdf", "url": PDF + "?token=secret"}], None),
    ([{"availability": "Free", "documentStyle": "pdf", "url": PDF},
      {"availability": "Free", "documentStyle": "pdf", "url": PDF + "2"}], None),
])
def test_indexed_pdf_is_a_distinct_unretrieved_link(rows, expected):
    record = dict(TARGET_CORE, fullTextUrlList={"fullTextUrl": rows}, isOpenAccess="N")
    fixture = FixtureHTTP(result_bytes(record))
    backend = EuropePMC(fixture=fixture)
    source, = run(backend, preview(backend, ResearchOperation.RETRIEVE, TARGET_ARTICLE))
    assert source.publisher_pdf_url == expected
    assert source.status is SourceStatus.ABSTRACT
    assert source.excerpt == TARGET_CORE["abstractText"]
    assert not source.publication.full_text_eligible and len(fixture.calls) == 1
    if expected:
        assert "indexed_pdf_link_not_retrieved" in source.omissions


def _write(writer):
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def _workbench_pdf(url, fixture, settings):
    return PublicDocument(url, fixture=fixture, defer_pdf=True, pdf_limits=settings.pdf_limits)


def test_workbench_pdf_download_range_and_evidence_are_separate(tmp_path, pypdf):
    service, model_calls = setup(tmp_path)
    set_remote(service.state)
    fixture = FixtureHTTP(HTTPPayload(MANUAL, PDF_MEDIA))
    session = ResearchSession(service.state, backend_factory=lambda settings, _channel, url:
        _workbench_pdf(url, fixture, settings))
    session.enable(True)
    prepared = session.prepare(ResearchOperation.DOCUMENT, PDF, channel=ResearchChannel.WEB)
    assert prepared.route.limits_for(prepared.operation, expect_pdf=True).response_bytes == PDFLimits().download_bytes
    approval = session.authorize(prepared, explicit=True)
    result = session.execute(prepared, approval, defer_publication=True)
    source, = result.sources
    assert source.pdf_page_count == 2 and not source.sections and not source.selectable
    with pytest.raises(ResearchError, match="research_pdf_source_not_current"):
        session.pdf_bytes(source)
    assert session.publish(result) and session.pdf_bytes(source) == MANUAL
    with pytest.raises(ResearchError, match="research_pdf_source_not_current"):
        session.pdf_bytes(replace(source, receipt_id="other"))

    extraction = session.extract_pdf_selection(source, 2, 2)
    assert extraction.complete and not extraction.blank_pages and not extraction.omitted_pages
    page, = extraction.pages
    assert page.page_number == 2 and "getVersion()" in page.text and "1e-6" not in page.text
    assert session.retained_sources == (source,)
    evidence, = session.stage_pdf_selection(extraction)
    selected = session.select((evidence,))
    context = json.loads(evidence.context().text)
    assert context["pdf_page"] == 2 and context["pdf_selected_range"] == [2, 2]
    assert context["content_sha256"] == sha256(MANUAL).hexdigest()
    assert context["retrieval_receipt"] == prepared.preview_id and context["excerpt"] == page.text
    assert fixture.calls == [PDF] and not model_calls
    settings = service.state.research_settings()
    service.state.set_research_settings(replace(settings, max_results=settings.max_results - 1))
    assert session.has_source(evidence)
    service.state.set_research_settings(replace(settings, pdf_limits=PDFLimits(max_pages=23)))
    assert not session.has_source(evidence)
    with pytest.raises(ResearchError, match="research_select_current_evidence"):
        session.check_selection(selected, service.state, session.conversation_id)
    with pytest.raises(ResearchError, match="research_pdf_selection_stale"):
        session.stage_pdf_selection(extraction)
    service.state.set_research_settings(settings)
    assert not session.has_source(evidence)

    session.invalidate_pdf_selection(source)
    with pytest.raises(ResearchError, match="research_select_current_evidence"):
        session.check_selection(selected, service.state, session.conversation_id)
    with pytest.raises(ResearchError, match="research_pdf_selection_stale"):
        session.stage_pdf_selection(extraction)
    session.close()
    with pytest.raises(ResearchError, match="research_pdf_source_not_current"):
        session.pdf_bytes(source)


def test_workbench_pdf_limits_report_omissions_and_block_evidence(tmp_path, pypdf):
    from pypdf.generic import DecodedStreamObject, NameObject

    writer = pypdf.PdfWriter()
    original = pypdf.PdfReader(io.BytesIO(MANUAL))
    writer.add_blank_page(200, 200)
    for _ in range(4):
        writer.add_page(original.pages[0])
    # Put text above the admission limit on a single page without exceeding extraction bounds.
    page = writer.pages[1]
    content = DecodedStreamObject()
    content.set_data(b"BT /F1 10 Tf 20 100 Td (" + b"q" * 1400 + b") Tj ET")
    page[NameObject("/Contents")] = writer._add_object(content)
    body = _write(writer)
    service, _ = setup(tmp_path)
    set_remote(service.state)
    settings = service.state.research_settings()
    service.state.set_research_settings(replace(settings, pdf_limits=PDFLimits(max_pages=3,
        max_characters=256_000, max_evidence_characters=1000)))
    fixture = FixtureHTTP(HTTPPayload(body, PDF_MEDIA))
    session = ResearchSession(service.state, backend_factory=lambda prefs, _channel, url:
        _workbench_pdf(url, fixture, prefs))
    session.enable(True)
    result = send(session, ResearchOperation.DOCUMENT, PDF, channel=ResearchChannel.WEB)
    source, = result.sources
    assert source.pdf_page_count == 5
    extraction = session.extract_pdf_selection(source, 1, 5)
    assert not extraction.complete
    assert extraction.blank_pages == (1,) and extraction.omitted_pages == (4, 5)
    assert "pdf_page_limit_reached" in extraction.omissions
    assert "pdf_pages_without_text" in extraction.omissions
    with pytest.raises(ResearchError, match="research_pdf_evidence_over_budget"):
        session.stage_pdf_selection(extraction)
    pages = session.stage_pdf_selection(extraction, pages=(3,))
    assert tuple(page.section for page in pages) == (3,)
    with pytest.raises(ResearchError, match="research_pdf_range_invalid"):
        session.extract_pdf_selection(source, 5, 6)


def test_indexed_workbench_pdf_retains_bibliographic_origin(tmp_path, pypdf):
    service, _ = setup(tmp_path)
    set_remote(service.state)
    record = dict(TARGET_CORE, fullTextUrlList={"fullTextUrl": [
        {"availability": "Free", "documentStyle": "pdf", "url": PDF}]})
    fixture = FixtureHTTP(result_bytes(record))
    pdf_fixture = FixtureHTTP(HTTPPayload(MANUAL, PDF_MEDIA))
    session = ResearchSession(service.state, backend_factory=lambda settings, _channel, url:
        EuropePMC(fixture=fixture) if url is None else _workbench_pdf(url, pdf_fixture, settings))
    session.enable(True)
    source, = send(session, ResearchOperation.RETRIEVE, TARGET_ARTICLE).sources
    request = ResearchRequest(ResearchOperation.DOCUMENT, PDF, channel=ResearchChannel.WEB, expect_pdf=True)
    prepared = prepare_public_request(session, request, source=source)
    assert prepared.target.source_revision == source.identity and prepared.discovery_grant_id is None
    result = session.execute(prepared, session.authorize(prepared, explicit=True))
    document, = result.sources
    assert document.canonical_url == document.final_url == PDF
    assert document.pmid == source.pmid and document.doi == source.doi
    assert document.title == source.title and document.publication == source.publication
    evidence, = session.stage_pdf_selection(session.extract_pdf_selection(document, 2, 2))
    assert evidence.handle.endswith("-S2") and "PMID" not in evidence.handle


def test_search_result_license_is_not_inherited_by_downloaded_pdf(tmp_path, pypdf):
    service, _ = setup(tmp_path)
    set_remote(service.state)
    search = FixtureHTTP(json.dumps({"query": "OpenModelica", "number_of_results": 1,
        "results": [{"url": PDF, "title": "Manual", "content": "Discovery metadata"}]}).encode())
    pdf_fixture = FixtureHTTP(HTTPPayload(MANUAL, PDF_MEDIA))
    session = ResearchSession(service.state, backend_factory=lambda settings, _channel, url:
        Mwmbl(fixture=search) if url is None else _workbench_pdf(url, pdf_fixture, settings))
    session.enable(True)
    discovered, = send(session, ResearchOperation.SEARCH, "OpenModelica", channel=ResearchChannel.WEB).sources
    assert discovered.license_url is not None
    document, = send(session, ResearchOperation.DOCUMENT, discovered, channel=ResearchChannel.WEB).sources
    assert document.title == discovered.title and document.license_url is None
    evidence, = session.stage_pdf_selection(session.extract_pdf_selection(document, 2, 2))
    assert json.loads(evidence.context().text)["license"] is None


def test_unexpected_pdf_mime_refused_before_body_read(monkeypatch):
    class Response:
        status = 200
        headers = Message()

        def read1(self, _amount):
            pytest.fail("unexpected PDF body must not be read")

    response = Response()
    response.headers["Content-Type"] = PDF_MEDIA
    response.headers["Content-Length"] = "100000"

    def exchange(_host, _request, limits, *, accepted, rejected, unsupported_media, **_callbacks):
        return read_response(response, limits.response_bytes, None, accepted, rejected, unsupported_media)

    monkeypatch.setattr(research_documents, "exchange", exchange)
    url = "https://docs.example.org/download"
    backend = PublicDocument(url, defer_pdf=True, pdf_limits=PDFLimits(download_bytes=64 * 1024))
    prepared = preview(backend, ResearchOperation.DOCUMENT, url)
    with pytest.raises(ResearchError, match="research_pdf_explicit_download_required"):
        run(backend, prepared)


def test_pdf_embedded_unicode_map_in_fresh_worker(pypdf):
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = pypdf.PdfWriter()
    page = writer.add_blank_page(200, 200)
    cmap = DecodedStreamObject()
    cmap.set_data(b"1 beginbfchar\n<41> <03B1>\nendbfchar\n")
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
                NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
                NameObject("/ToUnicode"): writer._add_object(cmap),
            }),
        }),
    })
    content = DecodedStreamObject()
    content.set_data(b"BT /F1 12 Tf 20 20 Td (A) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(content)

    capture = _extract(_write(writer))
    section, = capture.sections
    assert section.heading == "PDF page 1"
    assert section.text == "\u03b1"


def test_pdf_scanned_page_has_identity_and_no_admissible_evidence(pypdf):
    from pypdf.generic import DecodedStreamObject, NameObject

    writer = pypdf.PdfWriter()
    page = writer.add_blank_page(200, 200)
    image = DecodedStreamObject()
    image.set_data(b"q 100 0 0 100 0 0 cm BI /W 1 /H 1 /CS /RGB /BPC 8 ID \x00\x00\x00 EI Q")
    page[NameObject("/Contents")] = writer._add_object(image)
    data = _write(writer)
    capture = _extract(data)
    assert capture.content_sha256 == sha256(data).hexdigest()
    assert "pdf_no_readable_text" in capture.omissions and not capture.sections
    assert not capture.selectable
    with pytest.raises(ResearchError, match="research_select_current_evidence"):
        capture.context()


def test_pdf_does_not_run_actions_extract_attachments_or_inherit_secrets(tmp_path, monkeypatch, pypdf):
    from pypdf.actions import JavaScript

    writer = pypdf.PdfWriter(clone_from=io.BytesIO(MANUAL))
    secret_path = tmp_path / "private-context.txt"
    secret_path.write_text("Private project text", encoding="utf-8")
    monkeypatch.setenv("PYX_TEST_PRIVATE_CONTEXT", "Fixture provider key")
    writer.add_open_action(JavaScript(
        f'app.openDoc({json.dumps(str(secret_path))}); app.launchURL("https://hidden.example.org/");'
    ))
    writer.add_attachment("private.txt", b"Synthetic attachment body")
    fixture = FixtureHTTP(HTTPPayload(_write(writer), PDF_MEDIA))
    backend = PublicDocument(PDF, fixture=fixture)
    capture, = run(backend, preview(backend, ResearchOperation.DOCUMENT, PDF))
    assert fixture.calls == [PDF]
    for page in (capture.section_capture(1), capture.section_capture(2)):
        text = page.context().text
        for marker in ("hidden.example.org", "private-context", "Private project text",
                       "Fixture provider key", "Synthetic attachment body"):
            assert marker not in text
    assert list(tmp_path.iterdir()) == [secret_path]


def test_pdf_password_rejected_even_when_empty(pypdf):
    writer = pypdf.PdfWriter(clone_from=io.BytesIO(MANUAL))
    writer.encrypt(user_password="", owner_password="fixture-owner")
    with pytest.raises(ResearchError, match="research_pdf_encrypted"):
        _extract(_write(writer))


def test_pdf_page_and_character_limits_are_reported(pypdf):
    writer = pypdf.PdfWriter()
    original = pypdf.PdfReader(io.BytesIO(MANUAL))
    for _ in range(13):
        writer.add_page(original.pages[0])
    capture = _extract(_write(writer), limits=ResearchLimits(excerpt_characters=35))
    assert len(capture.sections) == 12
    assert "pdf_additional_pages_omitted" in capture.omissions
    page = capture.section_capture(12)
    assert page.section_heading == "PDF page 12"
    assert len(page.excerpt) == 35 and "excerpt_truncated" in page.omissions


def test_pdf_decompression_budget_is_enforced(pypdf):
    from pypdf.generic import DecodedStreamObject, NameObject

    writer = pypdf.PdfWriter(clone_from=io.BytesIO(MANUAL))
    page = writer.pages[0]
    stream = DecodedStreamObject()
    stream.set_data(b"% fixture\n" * 300_000)
    page[NameObject("/Contents")] = writer._add_object(stream.flate_encode())
    with pytest.raises(ResearchError, match="research_pdf_resource_limit"):
        _extract(_write(writer))


@pytest.mark.parametrize("cancel", [True, False])
def test_pdf_worker_is_reaped_when_cancelled_or_timed_out(cancel):
    killed = Event()
    reading = Event()

    class Output(io.BytesIO):
        def read(self, size=-1):
            reading.set()
            killed.wait(1)
            return super().read(size)

    class Worker:
        stdin = io.BytesIO()
        stdout = Output()

        def poll(self):
            return 1 if killed.is_set() else None

        def kill(self):
            killed.set()

        def wait(self, timeout=None):
            assert killed.is_set()
            return 1

    diagnostic = "research_cancelled" if cancel else "research_pdf_timeout"
    with pytest.raises(ResearchError, match=diagnostic):
        research_pdf._exchange(Worker(), MANUAL, deadline=monotonic() + .25,
                               cancelled=lambda: cancel and reading.is_set())
    assert killed.is_set()

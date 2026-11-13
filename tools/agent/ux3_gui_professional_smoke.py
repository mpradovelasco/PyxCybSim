"""Open the UX3-GUI Workbench offline. Use --six-page-pdf for the Context Preview walkthrough."""

from __future__ import annotations

import argparse
import json
import runpy
import sys
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "research_manual.pdf"
QUERY = "OpenModelica Scripting API"


def fixture_pdf(*, six_pages: bool = False) -> bytes:
    """Return the PDF served by the smoke's in-memory document route."""
    original = FIXTURE.read_bytes()
    if not six_pages:
        return original

    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject

    writer = PdfWriter(clone_from=BytesIO(original))
    for _ in range(4):
        writer.add_page(writer.pages[0])

    # Keep the original page-2 text and add lines for the narrow-layout scroll check.
    page = writer.pages[1]
    original_text = page.get_contents().get_data()
    lines = [f"(Context Preview scroll check - line {line:02}.) Tj T*" for line in range(1, 19)]
    scroll_text = "\nBT /F1 10 Tf 40 260 Td 12 TL\n" + "\n".join(lines) + "\nET\n"
    text_stream = DecodedStreamObject()
    text_stream.set_data(original_text + scroll_text.encode("ascii"))
    page.replace_contents(text_stream)

    target = BytesIO()
    writer.write(target)
    return target.getvalue()


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--six-page-pdf", action="store_true")
    options, launch_args = parser.parse_known_args()
    body = fixture_pdf(six_pages=options.six_page_pdf)
    page_count = 6 if options.six_page_pdf else 2
    digest = sha256(body).hexdigest()

    # Reuse the qualified native launch, disposable state, and egress guards.
    smoke = runpy.run_path(str(Path(__file__).with_name("ux3_web_research_smoke.py")))
    launcher = smoke["main"]
    make_service = smoke["make_service"]
    emit = smoke["emit"]
    pdf_url = smoke["PDF"]

    class ProfessionalFixtures(smoke["OfflineFixtures"]):
        def backend(self, settings, channel, document_url):
            from core.llm.research import ResearchChannel
            from core.llm.research_documents import PublicDocument
            from core.llm.research_providers import Mwmbl

            if document_url is not None:
                return PublicDocument(document_url, fixture=self, pdf_limits=settings.pdf_limits, defer_pdf=True)
            if channel is ResearchChannel.WEB and settings.general_backend == "mwmbl":
                return Mwmbl(results=settings.max_results, fixture=self)
            return super().backend(settings, channel, document_url)

        def get(self, url, limits, *, cancelled, before_send, on_response):
            from core.llm.research import ResearchError
            from core.llm.research_http import HTTPPayload
            from core.llm.research_providers import MWMBL_HOST, MWMBL_PATH

            parsed = urlsplit(url)
            if options.six_page_pdf and url == pdf_url:
                if cancelled():
                    raise ResearchError("research_cancelled")
                before_send()
                self.call("Public PDF", parsed.hostname, path=parsed.path)
                on_response()
                return HTTPPayload(body, "application/pdf")
            if parsed.hostname == MWMBL_HOST and parsed.path == MWMBL_PATH:
                if cancelled():
                    raise ResearchError("research_cancelled")
                query = parse_qs(parsed.query)["q"][0]
                rows = [
                    {"url": pdf_url, "title": "OpenModelica manual · PDF fixture", "content": "PDF link only"},
                    {"url": smoke["PAGE"], "title": "OpenModelica API · HTML fixture", "content": "Search snippet only"},
                ][:limits.results]
                before_send()
                self.call("Mwmbl search", parsed.hostname, path=parsed.path)
                on_response()
                return json.dumps({"query": query, "number_of_results": len(rows), "results": rows}).encode()
            return super().get(url, limits, cancelled=cancelled, before_send=before_send, on_response=on_response)

    def make_professional_service(root, fixtures, *, seed):
        from core.llm.research_settings import ResearchSettings
        from gui import pyxcybsim_workbench as workbench

        origin = Path(workbench.__file__).resolve()
        if not origin.is_relative_to(ROOT):
            raise RuntimeError("Workbench does not import from this candidate worktree.")
        project, service = make_service(root, fixtures, seed=seed)
        if seed:
            service.state.set_research_settings(ResearchSettings(general_backend="mwmbl", max_results=5))
        emit(event="smoke_fixture", workbench=str(origin), pdf_url=pdf_url, pdf_fixture=str(FIXTURE),
             pdf_page_count=page_count, document_sha256=digest, query=QUERY)
        return project, service

    def check(service):
        from core.llm.ipython import NativeAssistant
        from core.llm.research import ResearchStatus
        from gui.pyxcybsim_workbench.widgets.assistant_pdf_render import render_pdf_page

        assistant = NativeAssistant(service)
        session = assistant.research
        session.enable(True)

        def dispatch(question):
            preview = assistant.prepare_research_request(question)
            if not preview.route.fixture:
                raise RuntimeError("The smoke attempted to use a nonfixture route.")
            result = session.execute(preview, session.authorize(preview, explicit=True))
            if result.receipt.status is not ResearchStatus.COMPLETED:
                raise RuntimeError(f"Smoke research did not complete: {result.receipt.diagnostic}")
            return result.sources

        hits = dispatch(f"Search Mwmbl for {QUERY}")
        if len(hits) != 2 or hits[0].canonical_url != pdf_url:
            raise RuntimeError("The search did not discover the fixture PDF.")
        document, = dispatch(f"Read this PDF {pdf_url}")
        downloaded = session.pdf_bytes(document)
        if (downloaded != body or document.content_sha256 != digest or document.pdf_page_count != page_count
                or document.selectable or document.sections or document.excerpt):
            raise RuntimeError("Downloading the PDF did not retain only its exact bytes and document metadata.")

        pages = []
        for number in (1, 2):
            width, height, rgb = render_pdf_page(downloaded, number, document.pdf_page_count)
            if width < 1 or height < 1 or len(rgb) != width * height * 3 or len(set(rgb)) < 2:
                raise RuntimeError(f"The PDF renderer did not return a visible page {number}.")
            pages.append({"page": number, "width": width, "height": height, "sha256": sha256(rgb).hexdigest()})
        if pages[0]["sha256"] == pages[1]["sha256"]:
            raise RuntimeError("The PDF renderer did not show two different pages.")

        whole_document = session.extract_pdf_selection(document, 1, document.pdf_page_count)
        if (tuple(page.page_number for page in whole_document.pages) != tuple(range(1, page_count + 1))
                or not whole_document.complete):
            raise RuntimeError("Whole-document selection did not review both fixture pages.")
        extraction = session.extract_pdf_selection(document, 2, 2)
        if (tuple(page.page_number for page in extraction.pages) != (2,)
                or not extraction.complete):
            raise RuntimeError("Page-range extraction did not review just the requested fixture page.")
        page, = session.stage_pdf_selection(extraction)
        if page.section_heading != "PDF page 2" or "getVersion()" not in page.excerpt:
            raise RuntimeError("The selection did not contain the expected physical page and text.")
        if options.six_page_pdf and "Context Preview scroll check - line 18." not in page.excerpt:
            raise RuntimeError("The second page did not contain the complete scroll fixture.")
        prepared = assistant.prepare_research_answer("How do I inspect the version?", (page,))
        evidence, = prepared.supplied_context
        context = json.loads(evidence.text)
        if (prepared.research.sources != (page,) or evidence.handle != page.handle
                or context["section"] != "PDF page 2" or context["content_sha256"] != digest
                or context["url"] != pdf_url or context["excerpt"] != page.excerpt):
            raise RuntimeError("Assistant Preview does not match the explicitly added page evidence.")
        result = assistant.execute(prepared, assistant.authorize(prepared, explicit_action=True))
        if result.research_citations != (page,):
            raise RuntimeError("The fixture answer did not cite the supplied page.")
        emit(event="smoke_pdf", url=pdf_url, document_sha256=digest, rendered_pages=pages,
             reviewed_whole_document_pages=len(whole_document.pages), selected_page=page.section_heading,
             evidence_handle=page.handle, excerpt_characters=len(page.excerpt))

    mode = "UX3-FINAL" if options.six_page_pdf else "UX3-GUI"
    with patch.object(sys, "argv", [sys.argv[0], *launch_args]), patch.dict(launcher.__globals__, {
        "__doc__": __doc__,
        "MARKER": "ux3-final-six-page-smoke-v1\n" if options.six_page_pdf else "ux3-gui-professional-smoke-v1\n",
        "TITLE": f"PyxCybSim Workbench · {mode} offline smoke",
        "OfflineFixtures": ProfessionalFixtures,
        "make_service": make_professional_service,
        "check_fixtures": check,
    }):
        return launcher()


if __name__ == "__main__":
    raise SystemExit(main())

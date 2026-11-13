"""Exercise the prepared Context Preview through the Workbench with a real PDF."""

import io
import json
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from threading import Event

import pytest

from core.llm import contracts as c
from core.llm.providers.base import LLMResponse
from core.llm.research_documents import PublicDocument
from core.llm.research_http import HTTPPayload
from core.llm.research_settings import PDFLimits
from gui.pyxcybsim_workbench.services.llm_assist_service import WorkbenchAssistance
from tests.gui.test_workbench_llm_attachment_recovery import attach
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import FakeProvider, setup, until, widget
from tests.gui.test_workbench_llm_execution import qt as qt
from tools.agent.ux3_web_research_smoke import PDF, OfflineFixtures, make_service

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("no_network")]
QUESTION = "Which call reads the OpenModelica version?"
MANUAL = Path(__file__).resolve().parents[1] / "fixtures" / "research_manual.pdf"


def six_page_manual(*, long_first_page):
    pypdf = pytest.importorskip("pypdf")
    from pypdf.generic import DecodedStreamObject, NameObject

    original = pypdf.PdfReader(MANUAL)
    writer = pypdf.PdfWriter()
    first = writer.add_page(original.pages[0])
    if long_first_page:
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 10 Tf 20 100 Td (" + b"q" * 4300 + b") Tj ET")
        first[NameObject("/Contents")] = writer._add_object(content)
    writer.add_page(original.pages[1])
    writer.add_blank_page(width=200, height=200)
    for _ in range(3):
        writer.add_page(original.pages[0])
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


class PDFProvider(OfflineFixtures):
    def __init__(self, body):
        super().__init__()
        self.body = body

    def backend(self, settings, channel, document_url):
        if document_url is not None:
            return PublicDocument(document_url, fixture=self, defer_pdf=True, pdf_limits=settings.pdf_limits)
        return super().backend(settings, channel, document_url)

    def get(self, url, limits, *, cancelled, before_send, on_response):
        assert url == PDF and not cancelled()
        before_send()
        self.call("Public PDF", url)
        on_response()
        return HTTPPayload(self.body, "application/pdf")


@pytest.fixture(params=[False, True], ids=["single-page", "partial-extraction"])
def pdf_assistant(qt, tmp_path, monkeypatch, request):
    from gui.pyxcybsim_workbench.widgets import assistant_pdf_render

    partial = request.param
    fixtures = PDFProvider(six_page_manual(long_first_page=partial))
    _, service = make_service(tmp_path, fixtures, seed=True)
    if partial:
        prefs = service.state.research_settings()
        service.state.set_research_settings(replace(prefs, pdf_limits=PDFLimits(max_pages=4)))
    # Exercise pypdf inspection and extraction in the worker. PDFium display is
    # covered by the separate native smoke and need not be installed for this test.
    monkeypatch.setattr(assistant_pdf_render, "render_pdf_page", lambda *_args, **_kwargs: (2, 2, b"\xff" * 12))
    panel = widget(WorkbenchAssistance(service))
    panel.resize(505, 735)
    panel.show()
    ui = panel.execution
    try:
        yield ui, fixtures, partial
    finally:
        if ui.research_page._pdf_dialog is not None:
            ui.research_page._pdf_dialog.reject()
        panel.close()


def download_manual(qt, ui, fixtures):
    research = ui.research_page
    ui.question.setPlainText(f"Read this PDF {PDF}")
    ui.normal_send_button.click()
    assert research.chat_grant.isVisible() and not fixtures.counts
    research.chat_grant.click()
    until(qt, lambda: not ui.property("execution_active"), timeout=10)
    assert fixtures.counts == {"Public PDF": 1}
    assert not research.has_selection()
    if not research.chat_view_sources.isChecked():
        research.chat_view_sources.click()
    assert research.chat_pdf_viewer.isVisible()
    research.chat_pdf_viewer.click()
    reader = research._pdf_dialog
    assert reader.isVisible() and reader.page.maximum() == 6
    return reader


def choose_range(reader, first, last):
    reader.scope.setCurrentIndex(1)
    reader.last.setValue(last)
    reader.first.setValue(first)
    assert reader.selected_range() == (first, last)


def prepare(qt, ui):
    ui.prepared_context_button.click()
    assert ui.tabs.currentWidget() is ui.prepared_context_page
    assert ui.prepared_context_prepare.isVisible()
    ui.prepared_context_prepare.click()
    until(qt, lambda: not ui.property("execution_active"))
    assert ui.prepared is not None, ui.status.text()
    assert not ui.prepared.preview.diagnostics
    return ui.prepared


def assert_exact_evidence(ui, prepared, fixtures, pages):
    text = ui.prepared_context_text.toPlainText()
    assert ui.prepared is prepared
    assert prepared.preview.preview_hash in text
    assert PDF in text and sha256(fixtures.body).hexdigest() in text
    assert "physical pages" in text and "6" in text
    sources = prepared.inputs.research.sources
    assert tuple(source.section for source in sources) == pages
    ui.prepared_context_exact.click()
    assert ui.audit_details.currentWidget() is ui.preview
    exact_text = ui.preview.toPlainText()
    assert prepared.preview.preview_hash in exact_text
    serialized = exact_text.split("EXACT SERIALIZED PAYLOAD\n", 1)[1].splitlines()[0]
    evidence = tuple(json.loads(entry["text"]) for entry in json.loads(json.loads(serialized)["user"])["context"]
                     if entry["handle"].startswith("research:"))
    assert tuple(item["pdf_page"] for item in evidence) == pages
    for item in evidence:
        assert item["excerpt"].strip() in text and item["citation"] in text
        assert item["url"] == PDF and item["content_sha256"] == sha256(fixtures.body).hexdigest()
    assert ui.prepared is prepared
    assert fixtures.counts == {"Public PDF": 1}
    return text


def test_pdf_context_preview_uses_current_exact_preparation(qt, pdf_assistant):
    from PySide6.QtCore import Qt

    ui, fixtures, partial = pdf_assistant
    assert ui.prepared_context_button.isVisible()
    ui.prepared_context_button.click()
    assert ui.tabs.currentWidget() is ui.prepared_context_page
    assert "prepare" in ui.prepared_context_text.toPlainText().lower()
    assert ui.prepared is None and not fixtures.counts
    ui.chat_button.click()

    reader = download_manual(qt, ui, fixtures)
    if not partial:
        choose_range(reader, 2, 2)
    assert not reader.add.isEnabled()
    reader.extract.click()
    until(qt, reader.add.isEnabled, timeout=10)
    assert not ui.research_page.has_selection() and ui.prepared is None
    if partial:
        last_extracted = reader.review_pages.item(2)
        assert last_extracted.text().startswith("Page 4")
        last_extracted.setCheckState(Qt.CheckState.Unchecked)
    reader.add.click()
    ui.profile.setCurrentText("fixture-remote")
    ui.question.setPlainText(QUESTION)
    first = prepare(qt, ui)
    assert first.preview.routes[0].runtime.locality is c.Locality.REMOTE
    ui.prepared_context_button.click()
    assert ui.tabs.currentWidget() is ui.prepared_context_page
    visible = assert_exact_evidence(ui, first, fixtures, (1, 2) if partial else (2,))
    assert "getVersion()" in visible and "not yet sent" in ui.prepared_context_status.text().lower()
    if partial:
        assert "shortened" in visible.lower()
        assert "no readable text" in visible.lower()
        assert "omitted" in visible.lower()
        assert "Extracted, excluded from request: page 4" in visible
        assert "Omitted by extraction limits: pages 5–6" in visible
        return
    assert "Selected for extraction: page 2 of 6" in visible
    assert "Prepared for this request: page 2" in visible
    assert "Outside selected range: pages 1 and 3–6" in visible

    ui.chat_button.click()
    ui.research_button.click()
    assert ui.research_page.pdf_library.isVisible()
    ui.research_page.pdf_library.click()
    reader = ui.research_page._pdf_dialog
    assert reader.isVisible() and ui.prepared is first
    assert reader.selected_range() == (2, 2)
    reader.reject()
    assert ui.prepared is first and ui.research_page.has_selection()
    ui.research_page.pdf_library.click()
    reader = ui.research_page._pdf_dialog
    assert reader.isVisible()
    assert first.preview.preview_hash in ui.prepared_context_text.toPlainText()
    choose_range(reader, 1, 1)
    assert ui.prepared is None and not ui.research_page.has_selection()
    assert first.preview.preview_hash not in ui.prepared_context_text.toPlainText()
    assert "getVersion()" not in ui.prepared_context_text.toPlainText()
    assert not ui.preview.toPlainText()
    assert not reader.add.isEnabled()
    reader.extract.click()
    until(qt, reader.add.isEnabled, timeout=10)
    reader.add.click()
    assert ui.question.toPlainText() == QUESTION
    current = prepare(qt, ui)
    assert current.preview.preview_hash != first.preview.preview_hash
    ui.prepared_context_button.click()
    visible = assert_exact_evidence(ui, current, fixtures, (1,))
    assert "getVersion()" not in visible
    assert first.preview.preview_hash not in visible

    ui.chat_button.click()
    ui.normal_send_button.click()
    assert ui._consent_prepared is current and ui.consent_decline.isVisible()
    ui.prepared_context_button.click()
    assert ui.prepared is current and ui._consent_prepared is current
    assert current.preview.preview_hash in ui.prepared_context_text.toPlainText()
    ui.chat_button.click()
    ui.research_button.click()
    ui.research_page.pdf_library.click()
    assert ui.research_page._pdf_dialog is None and ui._consent_prepared is current
    ui.prepared_context_button.click()
    assert fixtures.counts == {"Public PDF": 1}
    ui.consent_decline.click()
    assert ui.question.toPlainText() == QUESTION
    assert ui.prepared is None and ui._consent_prepared is None
    assert not ui.preview.toPlainText() and current.preview.preview_hash not in ui.prepared_context_text.toPlainText()
    assert ui._generation_consent.status() is None and not ui.conversation.turns
    assert fixtures.counts == {"Public PDF": 1}


def test_context_preview_displays_admitted_file_and_clears_after_dispatch(qt, tmp_path, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    calls = []
    dispatched, release = Event(), Event()

    class DelayedProvider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            dispatched.set()
            assert release.wait(10)
            return LLMResponse("Fixture observation summary", kwargs["model"], {})

    adapter, _ = setup(tmp_path, factory=lambda route: DelayedProvider(route, calls))
    path = adapter.project / "observation.txt"
    excerpt = "Synthetic observation for the prepared request.\n" * 45
    path.write_bytes(excerpt.encode("utf-8"))
    panel = widget(adapter)
    panel.resize(455, 645)
    panel.show()
    ui = panel.execution
    try:
        attach(qt, monkeypatch, ui, [path])
        ui.question.setPlainText("Summarize the attached observation")
        prepared = prepare(qt, ui)
        shown = ui.prepared_context_text
        assert shown.isReadOnly()
        assert path.name in shown.toPlainText() and excerpt.strip() in shown.toPlainText()
        assert prepared.preview.preview_hash in shown.toPlainText()
        assert shown.verticalScrollBar().maximum() > 0
        assert not calls and not ui.conversation.turns

        ui.chat_button.click()
        ui.normal_send_button.click()
        until(qt, dispatched.is_set)
        ui.prepared_context_button.setFocus()
        QTest.keyClick(ui.prepared_context_button, Qt.Key.Key_Space)
        assert ui.tabs.currentWidget() is ui.prepared_context_page
        until(qt, lambda: "Model request started" in ui.prepared_context_status.text())
        assert ui.prepared is prepared and prepared.preview.preview_hash in shown.toPlainText()
        assert len(calls) == 1 and not ui.conversation.turns
        release.set()
        until(qt, lambda: not ui.property("execution_active"))
        assert len(ui.conversation.turns) == 2
        assert ui.prepared is None and excerpt.strip() not in shown.toPlainText()
        assert prepared.preview.preview_hash not in shown.toPlainText()
    finally:
        release.set()
        panel.close()

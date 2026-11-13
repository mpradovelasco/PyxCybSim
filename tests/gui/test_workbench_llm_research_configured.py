"""Exercise both configured search routes through the Workbench composer."""
from dataclasses import replace

import pytest
from test_workbench_llm_execution import qt, until, widget  # noqa: F401

from core.llm.research_pdf import pdf_parser_available
from gui.pyxcybsim_workbench.services.llm_assist_service import WorkbenchAssistance
from tools.agent.ux3_web_research_smoke import (
    PAGE,
    PDF,
    OfflineFixtures,
    make_service,
)

pytestmark = pytest.mark.sandbox


def test_pdf_reader_changes_range_before_explicit_add(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtWidgets import QComboBox, QLabel, QPushButton, QSpinBox

    from core.llm.research_documents import PublicDocument
    from gui.pyxcybsim_workbench.widgets import assistant_pdf_render

    if not pdf_parser_available():
        pytest.skip("Optional PDF parser is not installed")
    monkeypatch.setattr(assistant_pdf_render, "render_pdf_page",
                        lambda *_args, **_kwargs: (2, 2, b"\xff" * 12))

    class Fixtures(OfflineFixtures):
        def backend(self, settings, channel, document_url):
            if document_url is not None:
                return PublicDocument(document_url, fixture=self, defer_pdf=True, pdf_limits=settings.pdf_limits)
            return super().backend(settings, channel, document_url)

    fixtures = Fixtures()
    _, service = make_service(tmp_path, fixtures, seed=True)
    panel = widget(WorkbenchAssistance(service))
    panel.resize(630, 740)
    panel.show()
    ui, page = panel.execution, panel.execution.research_page
    try:
        ui.question.setPlainText(f"Read this PDF {PDF}")
        ui.normal_send_button.click()
        assert page.chat_grant.isVisible() and not fixtures.counts
        page.chat_grant.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert fixtures.counts == {"Public PDF": 1}
        assert not page.has_selection() and not page._chat_source.sections
        if not page.chat_view_sources.isChecked():
            page.chat_view_sources.click()
        page.chat_pdf_viewer.click()
        reader = page._pdf_dialog
        assert reader.isVisible()
        assert not page.has_selection()
        assert any("2 physical pages" in label.text() for label in reader.findChildren(QLabel))
        extract = reader.findChild(QPushButton, "assistant_pdf_extract")
        add = reader.findChild(QPushButton, "assistant_pdf_add")
        assert not add.isEnabled()
        extract.click()
        until(qt, add.isEnabled)
        assert not page.has_selection() and fixtures.counts == {"Public PDF": 1}
        reader.findChild(QComboBox, "assistant_pdf_range_mode").setCurrentIndex(1)
        reader.findChild(QSpinBox, "assistant_pdf_range_first").setValue(2)
        assert not add.isEnabled()
        extract.click()
        until(qt, add.isEnabled)
        add.click()
        assert page.has_selection()
        source, = page.selection().sources
        assert source.section_heading == "PDF page 2" and source.pdf_selected_range == (2, 2)
        assert fixtures.counts == {"Public PDF": 1}
    finally:
        if page._pdf_dialog is not None:
            page._pdf_dialog.reject()
        panel.close()


def test_general_conversation_search_document_and_settings(qt, tmp_path):  # noqa: F811
    from PySide6.QtCore import QCoreApplication, QEvent

    fixtures = OfflineFixtures()
    _, service = make_service(tmp_path, fixtures, seed=True)
    prefs = replace(service.state.research_settings(), general_backend="marginalia", scholarly_backend="pubmed")
    service.state.set_research_settings(prefs)
    panel = widget(WorkbenchAssistance(service))
    panel.resize(620, 740)
    panel.show()
    ui, page = panel.execution, panel.execution.research_page

    def ask(text):
        ui.question.setPlainText(text)
        ui.normal_send_button.click()
        until(qt, lambda: not ui.property("execution_active"))

    def approve():
        assert page.chat_grant.isVisible()
        page.chat_grant.click()
        until(qt, lambda: not ui.property("execution_active"))

    try:
        ui.navigate(0)
        ask("Search the web for OpenModelica API")
        assert not fixtures.counts and "public links from searches under this permission" in page.chat_status.text()
        approve()
        assert fixtures.counts == {"Marginalia search": 1}
        assert "4 research requests left" in page.chat_permission.text()
        page.chat_view_sources.click()
        page.chat_records.setCurrentIndex(1)
        assert "Search snippet" in page.chat_excerpt.text()
        assert not page.chat_answer.isVisible()
        page.chat_abstract.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert not page.chat_grant.isVisible() and PAGE in page.chat_status.text()
        assert fixtures.counts["Public HTML"] == 1
        assert "OMCSessionZMQ" in page.chat_excerpt.text()
        assert "unexpected.invalid" not in page.chat_excerpt.text()
        page.chat_answer.click()
        ask("How do I inspect the version?")
        assert fixtures.counts["Generation"] == 1
        assert not page.has_selection() and "1 source used · 3 research requests left" in page.chat_permission.text()
        assert PAGE in ui.session.model.turns[-1].research_attribution

        if not page.chat_view_sources.isChecked():
            page.chat_view_sources.click()
        page.chat_records.setCurrentIndex(2)
        assert "PDF link found" in page.chat_excerpt.text()
        assert page.chat_abstract.text() == "Download public PDF"
        page.chat_abstract.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert fixtures.counts["Public PDF"] == 1
        assert "2 research requests left" in page.chat_permission.text()
        assert not page.has_selection()
        if pdf_parser_available():
            assert "Text extracted" in page.chat_status.text()
            page.chat_sections.setCurrentIndex(1)
            assert page.chat_answer.text() == "Add PDF page to question"
            page.chat_answer.click()
            ask("Which setting does the manual describe?")
            assert "PDF page 1" in ui.session.model.turns[-1].research_attribution
            assert PDF in ui.session.model.turns[-1].research_attribution
            ask("What else should I remember?")
            assert fixtures.counts["Generation"] == 3
            assert not page.has_selection()
        else:
            assert "PDF text extraction is unavailable" in page.chat_status.text()
            assert not page.chat_sections.count()

        ask("Get the abstract of PMID 11237011.")
        approve()
        assert fixtures.counts["PubMed abstract"] == 1
        assert "Synthetic PubMed record" in page.chat_excerpt.text()

        ui.research_button.click()
        page.settings.click()
        assert page._settings_dialog.isVisible()
        page._settings_dialog.close()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        page.settings.click()
        assert page._settings_dialog.isVisible()
        assert service.state.research_settings() == prefs
        page._settings_dialog.close()
    finally:
        panel.close()


def test_floating_research_controls_follow_live_theme_and_show_staged_context(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QAction, QPalette
    from PySide6.QtWidgets import QCheckBox, QWidget
    from test_workbench_llm_ux1 import workbench

    window, adapter, model_calls = workbench(tmp_path, monkeypatch, remote=True)
    fixtures = OfflineFixtures()
    adapter.service._research_backend_factory = fixtures.backend
    window.resize(1150, 850)
    window.show()
    window._toggle_assistant(True)
    dock = window._assistant_dock
    dock.setFloating(True)
    dock.resize(475, 800)
    ui = window._llm_assist_panel.execution
    page = ui.research_page
    try:
        ui.research_button.click()
        page.details.setChecked(True)
        page.settings.click()
        advanced, = page._settings_dialog.findChildren(QCheckBox)
        for theme in ("light", "dark", "light", "dark"):
            window.findChild(QAction, f"action_theme_{theme}").trigger()
            dark = theme == "dark"
            until(qt, lambda dark=dark: all(
                (control.palette().color(QPalette.ColorRole.WindowText).lightness() > 127) is dark
                for control in (page.details, page.enabled, advanced)
            ))
        page._settings_dialog.close()
        ui.navigate(0)
        ui.question.setPlainText("Get the abstract of PMID 11237011.")
        ui.normal_send_button.click()
        assert page.chat_grant.isVisible()
        page.chat_grant.click()
        until(qt, lambda: not ui.property("execution_active"))
        page.chat_view_sources.click()
        page.chat_answer.click()
        qt.processEvents()

        context = ui.context_summary_button
        assert context.text() == "Context (1)" and context.isVisible()
        assert context.width() >= context.minimumSizeHint().width()
        assert not context.visibleRegion().isEmpty()
        surface = ui.findChild(QWidget, "conversation_research")
        point = surface.mapTo(ui, QPoint(2, 2))
        image = ui.grab().toImage()
        ratio = image.devicePixelRatio()
        background = image.pixelColor(round(point.x() * ratio), round(point.y() * ratio))
        assert background.lightness() < 90
        assert page.chat_permission.palette().color(QPalette.ColorRole.WindowText).lightness() > 170
        assert fixtures.counts == {"Europe PMC record": 1} and not model_calls
    finally:
        window.close()

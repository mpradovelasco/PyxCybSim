"""UX2-A product interactions, synthetic sources/providers and private Qt state."""
import json
import socket

import pytest

from core.llm.providers.base import LLMResponse
from tests.gui.test_workbench_llm_execution import FakeProvider, setup, until, widget
from tests.gui.test_workbench_llm_memory import capture_approve, dialog, seed
from tests.gui.test_workbench_source_context import write_source
from tests.gui.test_workbench_sources_ux1 import choose
from tests.gui.test_workbench_sources_ux1 import qt as qt  # noqa: F401

pytestmark = pytest.mark.sandbox


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("UX2-A must not contact a real provider")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


def test_selected_sources_remove_revokes_exact_preview_and_inline_consent(qt, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    adapter, calls = setup(tmp_path, remote=True)
    write_source(adapter, "core/a.py", "# Selected A\n")
    write_source(adapter, "core/b.py", "# Selected B\n")
    panel = widget(adapter)
    panel.resize(540, 850)
    panel.show()
    ui, page = panel.execution, panel.execution.sources_page
    try:
        page.set_discovery(adapter.discover_sources())
        choose(page, "core/a.py")
        choose(page, "core/b.py")
        ui.consult_project_sources()
        until(qt, lambda: ui._job is None)
        ui.question.setPlainText("Compare the selected sources")
        ui.chat_send()
        until(qt, lambda: ui._consent_prepared is not None)
        old = ui.prepared
        assert ui.selected_sources.count() == 2 and not calls
        ui.selected_sources.setCurrentIndex(0)
        ui.remove_selected_source_button.setFocus()
        QTest.keyClick(ui.remove_selected_source_button, Qt.Key.Key_Space)
        assert page.counts() == (1, 1, 0, 0)
        assert ui.prepared is None and ui._consent_prepared is None
        assert not ui.preview.toPlainText() and not ui.egress.isChecked()
        assert len(page.observations) == 2 and ui.selected_sources.hasFocus()
        ui.accept_remote()  # A queued stale acceptance cannot reuse the old stage.
        assert not calls
        ui.chat_send()
        until(qt, lambda: ui._consent_prepared is not None)
        assert ui.prepared.preview.preview_hash != old.preview.preview_hash
        ui.consent_accept.click()
        until(qt, lambda: ui._job is None)
        assert [x["text"] for x in json.loads(calls[0][1]["user"])["context"]
                if x["role"] == "selected_source"] == ["# Selected B\n"]
    finally:
        panel.close()
        qt.processEvents()


@pytest.mark.parametrize("remote", [False, True])
@pytest.mark.parametrize("answer", ["Synthetic answer", ""])
def test_review_send_returns_to_conversation_with_result_or_recovery(qt, tmp_path, remote, answer):
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(kwargs)
            return LLMResponse(answer, kwargs["model"], {})
    calls = []
    adapter, _ = setup(tmp_path, remote=remote, factory=lambda r: Provider(r, calls))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText("Synthetic question")
        ui.prepare_request()
        until(qt, lambda: ui._job is None)
        ui.show_exact_preview()
        exact = ui.preview.toPlainText()
        ui.confirm_and_send()
        if remote:
            assert not calls and ui._consent_prepared is ui.prepared
            ui.consent_accept.click()
        assert ui.tabs.currentIndex() == 0
        until(qt, lambda: ui._job is None)
        assert len(calls) == 1 and ui.question.hasFocus()
        assert ui.session.model.turns[-1].role == ("assistant" if answer else "user")
        if not answer:
            assert ui.notice.isVisible() and ui.restore_draft_button.isVisible()
            ui.restore_draft_button.click()
            assert ui.question.toPlainText() == "Synthetic question"
        ui.show_audit_records()
        assert ui.audit_details.currentWidget() is ui.audit_session
        assert exact and ui.result.toPlainText()
    finally:
        panel.close()
        qt.processEvents()


def test_memory_identity_is_on_demand_and_approval_fidelity_remain_visible(qt, tmp_path):
    from PySide6.QtWidgets import QPushButton
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        seed(ui)
        d = dialog(ui, qt)
        identity = capture_approve(qt, ui, d)
        until(qt, lambda: d.records.model().rowCount() == 1)
        d.records.setCurrentRow(0)
        d.inspect_record()
        revision = ui._memory_owner.snapshot()[0].head(identity).revision_hash
        assert identity not in d.info.text() and revision not in d.info.text()
        assert "unverified" in d.info.text() and "verbatim" in d.info.text()
        assert "approved" in d.info.text().lower()
        assert revision[:16] not in d.versions.currentText()
        assert revision in d.provenance.toPlainText() and not d.provenance.isVisible()
        next(b for b in d.findChildren(QPushButton) if b.text() == "Scientific details…").click()
        assert d.provenance.isVisible()
        assert d.buttons['Approve revision'].toolTip() and not calls
        d.close()
    finally:
        panel.close()
        qt.processEvents()


def test_missing_prerequisites_and_keyboard_help_are_visible(qt, tmp_path, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QWhatsThis
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    help_text = []
    monkeypatch.setattr(QWhatsThis, "showText", lambda position, text, target: help_text.append(text))
    try:
        ui.consult_project_sources()
        assert "check" in ui.sources_page.guidance.text().lower()
        ui.check_project_sources()
        assert "Read" in ui.status.text()
        ui.review_sources_preview()
        assert "Read checked" in ui.status.text()
        ui.output_preset.setFocus()
        panel.activateWindow()
        qt.processEvents()
        QTest.keyClick(ui.output_preset, Qt.Key.Key_F1)
        assert help_text and "reasoning" in help_text[0]
        assert not calls and ui.prepared is None
    finally:
        panel.close()
        qt.processEvents()

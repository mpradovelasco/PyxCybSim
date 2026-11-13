"""UX2-A product interactions, synthetic sources/providers and private Qt state."""
import json
import socket
import threading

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
        ui.show_effective_context()
        context_dialog = ui._effective_context_dialog
        assert revision in context_dialog.audit_context_text.toPlainText()
        ui.invalidate()
        assert not context_dialog.context_text.toPlainText()
        assert not context_dialog.audit_context_text.toPlainText()
    finally:
        panel.close()
        qt.processEvents()


def test_missing_prerequisites_and_keyboard_help_are_visible(qt, tmp_path, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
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
        assert "Conversation" in ui.workflow_help_dialog.windowTitle()
        assert "Usual sequence" in ui.workflow_help_dialog.help_text.toPlainText()
        ui.workflow_help_dialog.close()
        assert not calls and ui.prepared is None
    finally:
        panel.close()
        qt.processEvents()


@pytest.mark.parametrize("change", ["question", "discard", "send", "exact"])
def test_compact_review_uses_same_preparation_and_remote_consent(qt, tmp_path, change):
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText("Review this synthetic request")
        ui.prepare_request()
        until(qt, lambda: ui._job is None)
        prepared = ui.prepared
        assert ui.compact_review.isVisible()
        assert prepared.preview.preview_hash not in ui.compact_summary.text()
        assert "fixture.invalid" in ui.compact_summary.text()
        assert "Preparing this stage sent nothing" in ui.compact_summary.text()
        assert not calls and not ui.egress.isChecked()
        if change == "question":
            ui.question.setPlainText("Changed question")
        elif change == "discard":
            ui.compact_discard.click()
        else:
            if change == "exact":
                ui.compact_exact.click()
                assert ui.audit_details.currentWidget() is ui.preview
                assert prepared.preview.preview_hash in ui.preview.toPlainText()
                ui.navigate(0)
            ui.compact_send.click()
            assert ui._consent_prepared is prepared and ui.prepared is prepared and not calls
            ui.consent_accept.click()
            until(qt, lambda: ui._job is None)
            assert len(calls) == 1 and ui.tabs.currentIndex() == 0
            assert calls[0][1]["user"] == prepared.shared.composition.user
        assert ui.prepared is None and not ui.compact_review.isVisible()
        if change in {"question", "discard"}:
            assert not calls and not ui._consent_prepared
    finally:
        panel.close()
        qt.processEvents()


def test_display_pause_resume_is_manual_local_and_keeps_faithful_copy(qt, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QMessageBox

    from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript
    from gui.pyxcybsim_workbench.widgets.assistant_rendering import RenderedAnswer
    entered, release = threading.Event(), threading.Event()
    calls = []
    text = r"$$\begin{bmatrix} A_c \\ A_p \end{bmatrix}$$"

    def render(value, token, **kwargs):
        calls.append(value)
        if len(calls) == 1:
            entered.set()
            assert release.wait(4)
        return RenderedAnswer("<p>Safe fallback</p>", diagnostics=("math_unsupported_syntax",))

    monkeypatch.setattr(transcript, "render_answer", render)
    view = transcript.create_transcript()
    view.resize(540, 700)
    view.show()
    try:
        view.append_turn("matrix", "assistant", text)
        until(qt, entered.is_set)
        view.cancel_render()
        qt.processEvents()
        row = view.rows[0]
        assert row.resume.isVisible() and "paused" in row.render_notice.text()
        assert view.copy_turn(0) == view.copy_turn(0, "response") == text
        row.resume.setFocus()
        QTest.keyClick(row.resume, Qt.Key.Key_Space)
        assert len(calls) == 1  # Occupied worker is retained until acknowledgement.
        release.set()
        until(qt, lambda: len(calls) == 2 and view.job is None)
        until(qt, lambda: view.rows[0].stamp[1])
        assert row.resume.isVisible() and row.resume.text() == "Display details…"
        assert not row.render_notice.isVisible()
        assert view.copy_turn(0) == text

        def terminal_details(dialog):
            assert dialog.detailedText() == "math_unsupported_syntax"
            assert "Copy original Markdown preserves the complete answer" in dialog.text()
            assert all(button.text() != "Retry display" for button in dialog.buttons())

        monkeypatch.setattr(QMessageBox, "exec", terminal_details)
        row.resume.click()
        qt.processEvents()
        assert len(calls) == 2 and view.job is None
    finally:
        release.set()
        view.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_product_review_sources_and_keyboard_in_actual_window(qt, tmp_path, monkeypatch, theme):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction, QPalette
    from PySide6.QtTest import QTest

    from gui.pyxcybsim_workbench.app import create_workbench_window
    from gui.pyxcybsim_workbench.services import llm_assist_service

    adapter, calls = setup(tmp_path, remote=True)
    write_source(adapter, body="# Selected saved source\n")
    monkeypatch.setattr(llm_assist_service, "create_assistance_service", lambda root: adapter.service)
    window = create_workbench_window(project_root=adapter.project)
    window.show()
    try:
        window.findChild(QAction, "action_theme_" + theme).trigger()
        window.findChild(QAction, "action_llm_assist").trigger()
        ui, dock = window._llm_assist_panel.execution, window._assistant_dock
        dock.setFloating(True)
        dock.resize(540, 900)
        dock.activateWindow()
        page = ui.sources_page
        page.set_discovery(adapter.discover_sources())
        choose(page, "core/main.py")
        ui.consult_project_sources()
        until(qt, lambda: ui._job is None)
        ui.question.setPlainText("Explain the selected source")
        ui.prepare_request()
        until(qt, lambda: ui._job is None)
        assert ui.compact_review.isVisible() and ui.selected_sources.isVisible()
        assert ui.compact_send.isEnabled() and not ui.compact_send.isDefault()
        foreground = ui.question.palette().color(QPalette.ColorRole.Text)
        assert foreground.lightness() > 160 if theme == "dark" else foreground.lightness() < 100
        capture = tmp_path / f"ux2a-{theme}-{qt.platformName()}.png"
        assert dock.grab().save(str(capture))
        print("UX2A_PRODUCT_CAPTURE=" + str(capture))
        print("UX2A_PRODUCT_SIZE=" + str((dock.width(), dock.height())))
        ui.compact_exact.setFocus()
        QTest.keyClick(ui.compact_exact, Qt.Key.Key_Space)
        assert ui.audit_details.currentWidget() is ui.preview and not calls
        QTest.keyClick(ui.chat_button, Qt.Key.Key_Left, Qt.KeyboardModifier.AltModifier)
        assert ui.tabs.currentIndex() == 0
        ui.compact_send.click()
        assert ui.consent.isVisible() and not calls
        ui.consent_decline.click()
        assert ui.prepared is None and ui.question.toPlainText() == "Explain the selected source"
        assert not ui.egress.isChecked() and not calls
    finally:
        window.close()
        qt.processEvents()


def test_budget_guidance_separates_selection_capacity_and_automatic_target(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.output_preset.setCurrentIndex(3)
        ui.output_mode.setCurrentIndex(1)
        assert ui.output.value() == 8192  # Guidance changes no numerical setting.
        assert "800 tokens for Question" in ui.output_mode.toolTip()
        assert "reasoning" in ui.output_mode.toolTip()
        ui.show_error("explicit_context_budget_exceeded;items=1/16;characters=409600/128000;per_item=96000")
        assert "per-item" in ui.notice.text() and "model capacity" in ui.notice.text()
        assert "409600" not in ui.notice.text() and not calls
    finally:
        panel.close()
        qt.processEvents()

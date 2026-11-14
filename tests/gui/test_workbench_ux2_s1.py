"""Integrated smoke remediation: synthetic state, guarded network, native-capable Qt."""
import json
import threading
from dataclasses import replace

import httpx
import pytest
from test_workbench_llm_attachment_recovery import case as case
from test_workbench_llm_attachment_recovery import no_network as no_network
from test_workbench_llm_execution import FakeProvider, execute, setup, until, widget
from test_workbench_llm_workflows import structured
from test_workbench_sources_ux1 import qt as qt

from core.llm import contracts as c
from core.llm.providers.base import LLMResponse, ModelList, ProviderDiagnostic
from gui.pyxcybsim_workbench.services.llm_assist_service import format_assistance_outcome
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("result, expected", [
    (ModelList(("new-model",)), "Listing succeeded: 1"),
    (ModelList(()), "returned no models"),
    (NotImplementedError(), "does not implement"),
    (httpx.HTTPStatusError("private", request=httpx.Request("GET", "https://fixture.invalid"),
        response=httpx.Response(403)), "Listing denied"),
    (httpx.ConnectError("private"), "transport error"),
    (httpx.HTTPStatusError("private", request=httpx.Request("GET", "https://fixture.invalid"),
        response=httpx.Response(404)), "Listing unavailable at this endpoint"),
    (ProviderDiagnostic("provider_invalid_response"), "incompatible model list"),
    (TimeoutError("private"), "timed out"),
])
def test_model_listing_diagnosis_preserves_selection_and_draft(qt, tmp_path, result, expected):
    calls = []
    class Provider(FakeProvider):
        def list_models(self, **kwargs):
            calls.append(kwargs)
            if isinstance(result, Exception):
                raise result
            return result
    adapter, _ = setup(tmp_path, factory=lambda r: Provider(r, calls))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.model.setEditText("manual-selection")
        ui.question.setPlainText("Private unsent question")
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.refresh_favorites()
        until(qt, lambda: len(calls) == 1 and editor._worker is None)
        assert ui.model.currentText() == "manual-selection"
        assert ui.question.toPlainText() == "Private unsent question"
        feedback = editor.feedback.text() + editor.favorite_status.text()
        assert (expected in feedback if isinstance(result, Exception) else
            f"{len(result.models)} models listed" in feedback)
        assert not ui.prepared and not ui._consent_prepared
        assert all("user" not in call and "system" not in call for call in calls)
    finally:
        panel.close()


def test_remote_listing_decline_has_no_provider_activity(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    ui = panel.execution
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.No)
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.refresh_favorites()
        until(qt, lambda: editor._worker is None)
        assert "cancelled" in editor.feedback.text() and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_conversations_narrow_long_titles_saved_unsaved_keyboard(case, qt, theme, floating, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest
    window, ui, _, calls = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    dock = window._assistant_dock
    dock.setFloating(floating)
    dock.resize(480, 850)
    ui.conversation = replace(ui.conversation, title="A distinct very long title " * 8)
    ui._history_writes.committed = ui.conversation
    first = ui.conversation.conversation_id
    ui.clear_session()
    ui.conversation = replace(ui.conversation, title="Another very long title " * 8)
    ui.refresh_session_selector()
    qt.processEvents()
    assert "(2)" in ui.conversations_label.text()
    assert "saved" in ui.session_selector.itemText(0)
    assert "unsaved" in ui.session_selector.itemText(1)
    assert "Another very long title" in ui.session_selector.toolTip()
    assert len(ui.session_selector.itemData(0, Qt.ItemDataRole.ToolTipRole)) > 200
    assert ui.session_selector.visibleRegion().boundingRect().width() >= 160
    ui.session_selector.setFocus()
    QTest.keyClick(ui.session_selector, Qt.Key.Key_Up)
    qt.processEvents()
    assert ui.conversation.conversation_id == first
    assert ui.session_selector.maxVisibleItems() == 8
    assert ui.session_selector.accessibleName().startswith("Switch conversation; 2 active")
    path = tmp_path / f"s1a-{theme}-{floating}-{qt.platformName()}.png"
    assert ui.grab().save(str(path))
    print(f"S1_NATIVE_CAPTURE={path}")
    assert not calls


def test_false_model_reference_never_creates_transmission_evidence(qt, tmp_path):
    data = json.loads(structured(candidate=None))
    data["answer"] = 'I read core/llm/assistance.py; source: core/llm/assistance.py'
    data["citations"] = ["core/llm/assistance.py"]
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            self.calls.append(kwargs)
            return LLMResponse(json.dumps(data), kwargs["model"], {})
    calls = []
    adapter, _ = setup(tmp_path, factory=lambda r: Provider(r, calls))
    target = adapter.project / "chosen.py"
    target.write_text("# Only selected target\n", encoding="utf-8")
    prepared = adapter.prepare(LlmQuestionInput("Review this", target_path=target, intent=c.Intent.TECHNICAL_REVIEW,
        output_mode=c.OutputMode.PROMPT_ONLY_JSON))
    preview = adapter.preview_text(prepared)
    assert "Persona provenance" in preview and "not a selected or read file" in preview
    outcome = execute(adapter, prepared)
    assert "unknown_or_unsupplied_citation" in outcome.diagnostics
    assert not outcome.assistance.source_transmissions
    assert not outcome.result.citations
    text = format_assistance_outcome(outcome)
    assert "Recorded source transmissions for this operation: none" in text
    assert "Model references and citations are unvalidated claims" in text
    assert "core/llm/assistance.py" not in calls[0]["user"]
    assert "core/llm/assistance.py" in outcome.result.answer


@pytest.mark.parametrize("focus_name", ["chat_button", "cancel_button"])
def test_f1_tracks_visible_page_with_different_focused_controls(case, qt, focus_name):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    window, ui, _, calls = case
    texts = []
    for index, page in ((0, "Conversation"), (2, "Review / Audit"), (1, "Settings"),
                        (7, "Sources"), (4, "History"), (5, "Context")):
        ui.navigate(index)
        until(qt, lambda: ui._job is None)
        ui.window().activateWindow()
        control = getattr(ui, focus_name)
        control.setFocus()
        qt.processEvents()
        QTest.keyClick(control, Qt.Key.Key_F1)
        help_dialog = ui.workflow_help_dialog
        text = help_dialog.help_text.toPlainText()
        assert page in help_dialog.windowTitle()
        assert "Available now:" in text and "Purpose:" in text and "Next:" in text
        texts.append(text)
        help_dialog.close()
        qt.processEvents()
    assert len(set(texts)) == 6 and not calls
    ui.show_workflow_page_help("Compaction")
    assert "RAM" in ui.workflow_help_dialog.help_text.toPlainText()
    ui.workflow_help_dialog.close()


def test_context_overview_unknown_capacity_then_exact_preparation(case, qt):
    from test_workbench_llm_attachment_recovery import send_to_consent
    _, ui, _, calls = case
    assert "No Preview prepared" in ui.context_summary_button.toolTip()
    assert "no budget assessment" in ui.request_context_summary.text()
    assert "RAM-only" in ui.request_context_summary.text()
    ui.question.setPlainText("Question with optional context")
    ui.context.setPlainText("An explicit local note")
    send_to_consent(qt, ui)
    assert ui.prepared and not calls
    text = ui.request_context_summary.text()
    assert "Preview ready; not sent" in text
    assert "Model capacity unknown" in text and "approximately" in text
    assert "%" not in text
    assert "Effective output:" in text and "Omissions:" in text
    ui.question.setPlainText("Changed unsent draft")
    assert ui.prepared is None
    assert "No Preview prepared" in ui.request_context_summary.text()
    assert not calls


def test_context_capacity_declaration_remains_an_estimate(case, qt, monkeypatch):
    from PySide6.QtWidgets import QDialog, QSpinBox
    from test_workbench_llm_attachment_recovery import send_to_consent
    _, ui, _, calls = case
    def accept(dialog):
        for spin in dialog.findChildren(QSpinBox):
            spin.setValue(64000)
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(QDialog, "exec", accept)
    ui.declare_capacity()
    ui.question.setPlainText("Question within declared capacity")
    send_to_consent(qt, ui)
    text = ui.request_context_summary.text()
    assert "model window DECLARED" in text
    assert "Approximation" in text and "%" not in text
    assert not calls


def test_context_state_never_says_not_sent_during_authorized_dispatch(qt, tmp_path):
    entered, release = threading.Event(), threading.Event()
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            assert release.wait(4)
            return LLMResponse("Completed synthetic operation", kwargs["model"], {})
    adapter, _ = setup(tmp_path, factory=lambda r: Provider(r, []))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText("Explicitly dispatched question")
        ui.chat_send()
        until(qt, entered.is_set)
        assert "Authorized operation active" in ui.context_summary_button.toolTip()
        assert "Preview ready; not sent" not in ui.request_context_summary.text()
        release.set()
        until(qt, lambda: ui._job is None)
        assert "No Preview prepared" in ui.context_summary_button.toolTip()
    finally:
        release.set()
        panel.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_action_hierarchy_tooltips_palette_and_no_default_consent(case, qt, theme, tmp_path):
    from PySide6.QtGui import QAction
    window, ui, _, calls = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    for control in (ui.normal_send_button, ui.prepare_button, ui.history_open, ui.sources_page.consult):
        assert control.property("assistant_action_role") == "primary"
        assert "palette(highlight)" in control.styleSheet()
        assert control.toolTip() and control.accessibleDescription()
    assert ui.manage_profiles_button.property("assistant_action_role") == "secondary"
    assert ui.manage_profiles_button.toolTip() and ui.manage_profiles_button.accessibleDescription()
    assert ui.cancel_button.property("assistant_action_role") == "cancel"
    assert ui.history_delete_selected.property("assistant_action_role") == "destructive"
    assert not ui.consent_accept.isDefault() and not ui.consent_accept.autoDefault()
    ui.question.setFocus()
    qt.processEvents()
    path = tmp_path / f"s1b-actions-{theme}-{qt.platformName()}.png"
    assert ui.grab().save(str(path))
    print(f"S1_NATIVE_CAPTURE={path}")
    assert not calls


def test_audit_horizontal_navigation_optional_wrap_preserves_exact_payload(case, qt):
    from PySide6.QtGui import QTextCursor
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QPlainTextEdit
    window, ui, _, calls = case
    exact = '{"payload": "' + "Long synthetic technical line " * 4000 + '"}\nSecond line'
    ui.preview.setPlainText(exact)
    ui.navigate(2)
    ui.audit_details.setCurrentWidget(ui.preview)
    qt.processEvents()
    assert ui.preview.lineWrapMode() == QPlainTextEdit.LineWrapMode.NoWrap
    cursor = ui.preview.textCursor()
    cursor.setPosition(14)
    cursor.setPosition(34, QTextCursor.MoveMode.KeepAnchor)
    ui.preview.setTextCursor(cursor)
    selected = cursor.selectedText()
    for width in (480, 520, 560, 520, 480):
        window._assistant_dock.resize(width, 850)
        QTest.qWait(8)
    QTest.qWait(80)
    assert not ui.preview._resize_layout_timer.isActive()
    assert ui.preview.textCursor().selectedText() == selected
    assert ui.preview.horizontalScrollBar().maximum() > 0
    ui.preview.horizontalScrollBar().setValue(ui.preview.horizontalScrollBar().maximum())
    assert ui.preview.toPlainText() == exact
    ui.audit_wrap.setChecked(True)
    assert ui.preview.lineWrapMode() == QPlainTextEdit.LineWrapMode.WidgetWidth
    assert ui.preview.toPlainText() == exact
    ui.audit_wrap.setChecked(False)
    assert ui.preview.toPlainText() == exact and not calls


def test_transcript_resize_retains_follow_scroll_content_focus_and_bounded_rows(case, qt):
    from PySide6.QtTest import QTest
    from test_workbench_llm_chat import settle_transcript

    from gui.pyxcybsim_workbench.widgets.assistant_transcript import MAX_ROWS
    window, ui, _, calls = case
    transcript = ui.session
    text = "Long synthetic scientific explanation " * 80 + r"\(x^2\)"
    for index in range(80):
        transcript.append_turn(str(index), "assistant" if index % 2 else "user", text)
    settle_transcript(qt, transcript)
    ui.question.setFocus()
    for width in (480, 520, 560, 600, 560, 520, 480) * 2:
        window._assistant_dock.resize(width, 850)
        QTest.qWait(15)
    settle_transcript(qt, transcript)
    assert transcript._follow
    assert transcript.verticalScrollBar().value() == transcript.verticalScrollBar().maximum()
    assert 79 in transcript.rows and len(transcript.pool) <= MAX_ROWS
    assert transcript.rows[79].browser.toPlainText()
    assert transcript.model.turns[-1].markdown == text
    assert ui.question.hasFocus() and not calls

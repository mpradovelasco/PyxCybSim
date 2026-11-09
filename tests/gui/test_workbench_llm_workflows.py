"""L5 U1–U10: offscreen behavior, not human/manual product acceptance."""
from __future__ import annotations

import json
import os
import threading
from dataclasses import replace
from pathlib import Path

import pytest
from test_workbench_llm_execution import (
    FakeProvider,
    execute,
    preview,
    rag_inputs,
    send,
    setup,
    until,
    widget,
)
from test_workbench_llm_execution import qt as _qt_fixture

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.providers.base import LLMResponse
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput


def test_workbench_format_selector_reprepares_native_workflow(qt, tmp_path):
    from tests.test_llm_structured_outputs import structured_workbench

    adapter, inputs, calls, _ = structured_workbench(tmp_path, "local")
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        label = ui.settings_form.labelForField(ui.workflow_format)
        assert label.text() == "Response format"
        assert not ui.settings_form.isRowVisible(ui.workflow_format)
        assert not ui.workflow_controls.isAncestorOf(ui.workflow_format)
        ui.intent.setCurrentText("Explain")
        ui.target.setText(str(inputs.target_path))
        ui.question.setPlainText(inputs.question)
        assert ui.settings_form.isRowVisible(ui.workflow_format)
        strict = preview(qt, ui)
        assert strict.preview.output_format.mode is c.OutputMode.JSON_SCHEMA and not calls
        assert "response_format" in ui.preview.toPlainText()
        assert "Response format · Provider JSON Schema" in ui.review_summary.text()
        ui.navigate(1)
        qt.processEvents()
        assert ui.tabs.currentWidget() is ui.settings_scroll and label.isVisible() and ui.workflow_format.isVisible()
        ui.workflow_format.setCurrentText("Provider JSON object")
        assert ui.prepared is None and not ui.send_button.isEnabled() and not calls
        prepared = preview(qt, ui)
        assert prepared.preview.preview_hash != strict.preview.preview_hash
        send(qt, ui)
        assert len(calls) == 1
        assert json.loads(calls[0][1])["response_format"] == {"type": "json_object"}
        assert "Synthetic café report" in ui.result.toPlainText()
        ui.intent.setCurrentText("Question")
        assert not ui.settings_form.isRowVisible(ui.workflow_format)
    finally:
        panel.close()


def test_ux3_2s_r1_explain_picker_format_and_remote_consent(qt, tmp_path, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QFileDialog, QPushButton

    from tests.test_llm_structured_outputs import structured_workbench

    adapter, inputs, calls, made = structured_workbench(tmp_path, "openai")
    extra = adapter.project / "background.py"
    extra.write_text("# Optional context\n", encoding="utf-8")
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args, **kwargs: ([str(extra)], ""))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        assert "Text. Ordinary text generation." in ui.workflow_format_details.text()
        ui.intent.setCurrentText("Explain")
        ui.question.setPlainText(inputs.question)
        attach = next(button for button in ui.findChildren(QPushButton) if button.text() == "Attach…")
        QTest.mouseClick(attach, Qt.MouseButton.LeftButton)
        until(qt, lambda: ui._job is None)
        assert len(ui._attachments) == 1 and ui.inputs().target_path is None
        ui.prepare_button.click()
        assert ui._job is None and ui.prepared is None and not ui.preview.toPlainText()
        assert "Select a source file to explain" in ui.notice.text()
        assert "Optional context" in ui.notice.text() and "Nothing was sent" in ui.status.text()
        assert ui.workflow_target_recovery.isVisible() and ui.workflow_target_recovery.text() == "Select source file…"
        assert not calls and not made

        monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args, **kwargs: (str(inputs.target_path), ""))
        QTest.mouseClick(ui.workflow_target_recovery, Qt.MouseButton.LeftButton)
        assert ui.inputs().target_path == inputs.target_path and ui.workflow_target_recovery.isHidden()
        assert "review.py" in ui.settings_workflow_target.text()
        assert ui.settings_workflow_target.toolTip() == str(inputs.target_path)
        assert "Source file selected locally." in ui.status.text()
        strict = preview(qt, ui)
        schema_name = strict.preview.output_format.schema_name
        assert schema_name == "pyxcybsim_workflow_report_v1"
        assert strict.preview.request.target.handle == str(inputs.target_path)
        assert any(item.handle == "workflow_source" for item in strict.preview.context.items)
        assert any(item.role == "explicit_attachment" for item in strict.preview.context.items)
        assert schema_name in ui.workflow_format_details.text()
        assert schema_name in ui.compact_summary.text() and "asked to enforce" in ui.review_summary.text()
        assert "Preparing this stage sent nothing." in ui.review_summary.text()
        audit = ui.preview.toPlainText()
        exact = json.loads("{" + audit.split("\n\nEXACT SERIALIZED PAYLOAD", 1)[0].split("\n{", 1)[1])
        wire = json.loads(audit.split("\n\nEXACT NATIVE PROVIDER BODY", 1)[1].split("\n", 1)[1])
        assert exact["output_format"]["schema_name"] == wire["text"]["format"]["name"] == schema_name
        assert wire["text"]["format"]["type"] == "json_schema"
        assert not calls and not made

        ui.confirm_and_send()
        assert ui._consent_prepared is strict and not calls and not made
        ui.workflow_format.setCurrentText("Provider JSON object")
        assert ui.prepared is None and ui._consent_prepared is None and ui.consent.isHidden()
        assert not ui.preview.toPlainText() and not ui.send_button.isEnabled()
        assert "asked for a JSON object" in ui.workflow_format_details.text()
        json_object = preview(qt, ui)
        assert json_object.preview.output_format.mode is c.OutputMode.JSON_OBJECT
        assert schema_name not in ui.review_summary.text()
        ui.workflow_format.setCurrentText("Prompt-only JSON")
        assert ui.prepared is None and "without provider enforcement" in ui.workflow_format_details.text()
        assert preview(qt, ui).preview.output_format.mode is c.OutputMode.PROMPT_ONLY_JSON
        assert "without provider enforcement" in ui.review_summary.text()
        assert not calls and not made
    finally:
        panel.close()


def test_ux3_2s_r1_create_uses_new_destination_picker(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    adapter, _, calls = workflow_setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.mode.setCurrentText("advanced")
        ui.intent.setCurrentText("Create")
        ui.question.setPlainText("Propose a new file.")
        ui.workflow_format.setCurrentText("Prompt-only JSON")
        assert ui.workflow_picker.text() == ui.settings_workflow_picker.text() == "Choose new destination…"
        ui.prepare_button.click()
        assert ui.prepared is None and "Choose a new destination" in ui.notice.text()
        target = adapter.project / "new.py"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: (str(target), ""))
        ui.workflow_target_recovery.click()
        assert ui.inputs().target_path == target and "New destination · new.py" in ui.settings_workflow_target.text()
        assert not ui.user_owned.isChecked()
        ui.user_owned.setChecked(True)
        assert preview(qt, ui).workflow.original_source is None
        assert not target.exists() and not calls
    finally:
        panel.close()


def test_ux3_2s_r1_audit_describes_active_workflow_dispatch(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    from tests.test_llm_structured_outputs import structured_workbench

    entered, release = threading.Event(), threading.Event()

    def hold_response(_):
        entered.set()
        assert release.wait(10)

    adapter, inputs, calls, _ = structured_workbench(tmp_path, "local", edit_envelope=hold_response)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args, **kwargs: (str(inputs.target_path), ""))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.intent.setCurrentText("Explain")
        ui.target.setText(str(inputs.target_path))
        ui.question.setPlainText(inputs.question)
        prepared = preview(qt, ui)
        assert not calls and "Current prepared stage" in ui.audit_state.text()

        ui.send_button.click()
        until(qt, entered.is_set)
        assert len(calls) == 1 and ui.property("execution_active")
        ui.navigate(2)
        qt.processEvents()
        assert ui.audit_state.isVisible() and "Authorized operation active" in ui.audit_state.text()
        assert ui.review_summary.isVisible() and "Preparing this stage sent nothing." in ui.review_summary.text()
        assert "has not been sent" not in ui.review_summary.text()

        ui.navigate(1)
        execution_status = ui.status.text()
        ui.settings_workflow_picker.click()
        assert ui.prepared is prepared and ui.property("execution_active")
        assert ui.status.text() == execution_status

        release.set()
        until(qt, lambda: not ui.property("execution_active"))
        assert len(calls) == 1 and "Synthetic café report" in ui.result.toPlainText()
        assert "No current prepared request" in ui.audit_state.text()
    finally:
        release.set()
        panel.close()


def test_ux3_2s_r1_source_action_accessibility_tracks_task(qt, tmp_path):
    from PySide6.QtGui import QAccessible

    adapter, inputs, calls = workflow_setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.target.setText(str(inputs.target_path))
        for task, pick_label, pick_help, clear_label, clear_help in (
            ("Question", "Select artifact…", "explicit artifact", "Remove source", "source selected"),
            ("Explain", "Select source file…", "saved file", "Remove source", "source selected"),
            ("Create", "Choose new destination…", "new proposal", "Clear destination", "path selected for the proposal"),
            ("Question", "Select artifact…", "explicit artifact", "Remove source", "source selected"),
        ):
            ui.intent.setCurrentText(task)
            for button, name, help_text in (
                (ui.workflow_picker, pick_label, pick_help),
                (ui.settings_workflow_picker, pick_label, pick_help),
                (ui.remove_source_button, clear_label, clear_help),
            ):
                interface = QAccessible.queryAccessibleInterface(button)
                assert interface.text(QAccessible.Text.Name) == button.text() == name
                description = interface.text(QAccessible.Text.Description)
                assert description == button.toolTip() and help_text in description
        assert not calls
    finally:
        panel.close()


pytestmark = pytest.mark.sandbox


@pytest.fixture
def qt(monkeypatch, tmp_path):
    application = _qt_fixture.__wrapped__(monkeypatch, tmp_path)
    # Windows offscreen plugin does not always enumerate system fonts.
    from PySide6.QtGui import QFont, QFontDatabase
    font_path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeui.ttf"
    if font_path.is_file():
        font_id = QFontDatabase.addApplicationFont(str(font_path))
        families = QFontDatabase.applicationFontFamilies(font_id)
        if families:
            application.setFont(QFont(families[0], 9))
    return application


def structured(candidate="x = 2\n"):
    return json.dumps(dict(answer='<img src="https://invalid.test/a"> untrusted answer',
        candidate=candidate, technical_findings=["Technical finding"],
        scientific_findings=["Scientific interpretation"], assumptions=["Assumption"],
        scientific_questions=["Scientific question?"], unsupported_claims=["Unsupported claim"], citations=[]))


def test_r1_completed_refine_card_marks_changed_source(qt, tmp_path):
    """Pre-fix reproduction: retained result must visibly expire after completion."""
    from PySide6.QtWidgets import QLabel

    adapter, inputs, calls = workflow_setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    ui.mode.setCurrentText("advanced")
    ui.intent.setCurrentText("Refine")
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(inputs.target_path))
    ui.user_owned.setChecked(True)
    ui.question.setPlainText(inputs.question)
    preview(qt, ui)
    send(qt, ui)
    card = ui._session_cards[-1]
    ui.show_audit_records()
    _expand_sections(card)
    original = [x.toPlainText() for x in card.findChildren(type(ui.result))]
    assert any("+x = 2" in text for text in original)
    inputs.target_path.write_text("x = 99\n", encoding="utf-8")
    try:
        # Showing retained history must refresh without a preparation/provider call.
        panel.hide()
        panel.show()
        qt.processEvents()
        assert any(label.isVisible() and "STALE" in label.text()
                   for label in card.findChildren(QLabel))
        assert [x.toPlainText() for x in card.findChildren(type(ui.result))] == original
        assert len(calls) == 1
    finally:
        panel.close()


def workflow_setup(tmp_path, *, remote=False, persistent=False):
    calls = []
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(("generation", kwargs))
            return LLMResponse(structured(), kwargs["model"], {})
    adapter, _ = setup(tmp_path, remote=remote, persistent=persistent,
                       factory=lambda route: Provider(route, calls))
    source = adapter.project / "experiments" / "tutorial" / "user.py"
    source.parent.mkdir(parents=True)
    source.write_text("x = 1\n", encoding="utf-8")
    inputs = LlmQuestionInput("Refine source", c.Mode.ADVANCED, target_path=source,
                              intent=c.Intent.REFINE, user_owned=True, output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    return adapter, inputs, calls


def test_u2_u3_u4_u6_u7_u8_u9_repeated_session_with_automatic_untrusted_dialogue(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    adapter, inputs, calls = workflow_setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    assert ui.tabs.currentWidget() is ui.session
    assert ui.question.isVisible() and not ui.sources.isVisible()
    assert "Settings" in ui.tabs.tabText(1)
    ui.mode.setCurrentText("advanced")
    ui.intent.setCurrentText("Refine")
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(inputs.target_path))
    ui.user_owned.setChecked(True)
    ui.question.setPlainText(inputs.question)
    prepared = preview(qt, ui)
    assert not calls
    ui.show_audit_records()
    _expand_sections(ui.audit_session)
    texts = [x.toPlainText() for x in ui.audit_session.findChildren(type(ui.preview))]
    assert any("Profile:" in text and "Remote egress:" in text for text in texts)
    assert any(prepared.preview.serialized_messages in text for text in texts)
    send(qt, ui)
    assert len(calls) == 1 and ui.tabs.currentIndex() == 0
    assert ui.audit_details.currentWidget() is ui.audit_session
    ui.chat_button.click()
    assert ui.tabs.currentWidget() is ui.session
    assert "Technical findings" in ui.result.toPlainText()
    assert "Deterministic validation" in ui.result.toPlainText()
    assert "Candidate — NOT APPLIED" in ui.result.toPlainText()
    assert "+x = 2" in ui.result.toPlainText()
    assert "<img" in ui.result.toPlainText()  # literal text, never a loaded resource
    assert inputs.target_path.read_text() == "x = 1\n"
    completed = ui.conversation.turns
    first_card_count = len(ui._session_cards)
    ui.question.setPlainText("Second contextual request")
    second = preview(qt, ui)
    payload = json.loads(json.loads(second.preview.serialized_messages)["user"])
    assert [(item["role"], item["text"]) for item in payload["context"] if item["role"] in {"user", "assistant"}] == [
        (t.role, t.text) for t in completed]
    assert payload["question"] == "Second contextual request"
    assert "untrusted data" in payload["task"]["conversation"]["authority"]
    assert len(ui._session_cards) > first_card_count
    send(qt, ui)
    assert len(calls) == 2
    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.StandardButton.Discard)
    ui.clear_button.click()
    assert not ui._session_cards and not ui.question.toPlainText()
    assert not list(adapter.project.rglob("*history*"))
    panel.close()


@pytest.mark.parametrize("intent", [c.Intent.CREATE, c.Intent.REFINE, c.Intent.EXPLAIN,
                                   c.Intent.TECHNICAL_REVIEW, c.Intent.SCIENTIFIC_REVIEW])
def test_destination_vs_required_source_and_generated_protection(tmp_path, intent):
    adapter, inputs, calls = workflow_setup(tmp_path)
    absent = adapter.project / "new.py"
    current = replace(inputs, intent=intent, target_path=absent)
    if intent is c.Intent.CREATE:
        prepared = adapter.prepare(current)
        assert prepared.workflow.original_source is None and not absent.exists()
        absent.write_text("appeared", encoding="utf-8")
        with pytest.raises(AssistanceError):
            execute(adapter, prepared)
    else:
        with pytest.raises(AssistanceError, match="unavailable"):
            adapter.prepare(current)
    source = adapter.project / "generated.py"
    source.write_text("# generated; do not edit\nx = 1", encoding="utf-8")
    source.with_suffix(".experimentspec").write_text("authoritative", encoding="utf-8")
    with pytest.raises(AssistanceError, match="generated|new_destination"):
        adapter.prepare(replace(current, target_path=source))
    assert not calls


def test_workflow_remote_rag_stages_exact_authority(tmp_path):
    adapter, inputs, calls = workflow_setup(tmp_path, remote=True, persistent=True)
    evidence = adapter.project / "evidence.md"
    evidence.write_text("Explicit evidence", encoding="utf-8")
    inputs = replace(rag_inputs(adapter, evidence), intent=inputs.intent, mode=inputs.mode,
                     target_path=inputs.target_path, user_owned=True, output_mode=inputs.output_mode)
    documents = adapter.prepare(inputs)
    with pytest.raises(AssistanceError):
        adapter.service.authorize(documents.shared, explicit_action=True)
    assert not calls
    built = execute(adapter, documents, remote=True)
    query = adapter.prepare(inputs, previous=documents, outcome=built)
    assert query.preview.action is c.Action.QUERY_EMBEDDING
    queried = execute(adapter, query, remote=True)
    generation = adapter.prepare(inputs, previous=query, outcome=queried)
    assert generation.preview.action is c.Action.SEND and generation.workflow is not None
    assert generation.preview.context.retrieval_manifest_hash
    with pytest.raises(AssistanceError):
        adapter.service.authorize(generation.shared, explicit_action=True)
    result = execute(adapter, generation, remote=True)
    assert result.result.candidate.text == "x = 2\n" and len(calls) == 3
    assert result.validation[0].status is c.ValidationStatus.PASS
    with pytest.raises(AssistanceError, match="stage_not_completed"):
        adapter.prepare(inputs, previous=documents, outcome=replace(built, status=c.CompletionStatus.FAILED))
    with pytest.raises(AssistanceError, match="index_missing"):
        adapter.prepare(inputs, previous=documents, outcome=replace(built, index=None))


def test_u1_u5_persistent_workspace_artifact_selection_and_layout(qt, tmp_path, monkeypatch):
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QSplitter, QTreeView

    from gui.pyxcybsim_workbench.main_window import _layout_settings, create_main_window
    from gui.pyxcybsim_workbench.widgets.project_tree import select_relative_path
    adapter, inputs, calls = workflow_setup(tmp_path)
    # Standard tree intentionally filters ordinary Python; select a declarative source.
    selected = inputs.target_path.with_suffix(".experimentspec")
    selected.write_text("EXPERIMENT: selected\n", encoding="utf-8")
    inputs = replace(inputs, target_path=selected)
    monkeypatch.setattr("gui.pyxcybsim_workbench.services.llm_assist_service.create_assistance_service",
                        lambda root: adapter.service)
    window = create_main_window(project_root=adapter.project)
    window.show()
    action = window.findChild(QAction, "action_llm_assist")
    action.trigger()
    panel = window._llm_assist_panel
    ui = panel.execution
    assert not panel.isWindow() and panel.isVisible()
    root = window.findChild(QSplitter, "workbench_root_splitter")
    assert root.count() == 3 and all(root.widget(i).isVisible() for i in range(3))
    tree = window.findChild(QTreeView, "project_tree")
    until(qt, lambda: not window.property("project_tree_refresh_running")
          and select_relative_path(tree, inputs.target_path.relative_to(adapter.project)))
    ui.current_button.click()
    assert ui.target.text() == str(inputs.target_path) and not calls
    ui.question.setPlainText("Ask about selected source")
    preview(qt, ui)
    window.setProperty("selected_artifact_path", str(adapter.project / "other.py"))
    ui.poll()
    assert ui.prepared is None and not calls
    from PySide6.QtCore import Qt
    window.resizeDocks([window._assistant_dock], [420], Qt.Orientation.Horizontal)
    action.trigger()
    assert window._assistant_host.isHidden() and window._llm_assist_panel is panel
    action.trigger()
    assert window._llm_assist_panel is panel
    window.close()
    settings = _layout_settings()
    assert settings.value("main_window/assistant_v1/visible", type=bool)
    assert settings.value("main_window/assistant_v1/docked_width") is not None
    other = create_main_window(project_root=adapter.project)
    other.show()
    assert other._llm_assist_panel.isVisible() and not other._llm_assist_panel.execution._session_cards
    other.close()


@pytest.mark.parametrize("ending", ["cancel", "replacement", "hide", "close", "destroy"])
def test_u10_late_workflow_result_is_detached(qt, tmp_path, ending):
    entered, release = threading.Event(), threading.Event()
    completed = threading.Event()
    class Blocking(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            release.wait(5)
            completed.set()
            return LLMResponse(structured(), kwargs["model"], {})
    adapter, _ = setup(tmp_path, factory=lambda route: Blocking(route, []))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    ui.mode.setCurrentText("advanced")
    ui.intent.setCurrentText("Create")
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(adapter.project / "new.py"))
    ui.user_owned.setChecked(True)
    ui.question.setPlainText("Create")
    preview(qt, ui)
    ui.send_button.click()
    until(qt, entered.is_set)
    job = ui._job
    try:
        if ending == "destroy":
            import shiboken6
            shiboken6.delete(panel)
        elif ending == "replacement":
            ui.cancel()
            ui.question.setPlainText("Replacement")
        elif ending == "hide":
            panel.hide()
        elif ending == "close":
            panel.close()
        else:
            ui.cancel_button.click()
        assert job.token.cancelled
        release.set()
        until(qt, completed.is_set)
        if ending != "destroy":
            assert ui.prepared is None and not ui.result.toPlainText()
            panel.close()
    finally:
        release.set()


def test_workflow_validation_runs_off_gui_thread(qt, tmp_path, monkeypatch):
    import core.llm.workflows as workflows
    adapter, inputs, _ = workflow_setup(tmp_path)
    main = threading.get_ident()
    observed = []
    original = workflows.validate_candidate
    def validation(*args, **kwargs):
        observed.append(threading.get_ident())
        return original(*args, **kwargs)
    monkeypatch.setattr(workflows, "validate_candidate", validation)
    panel = widget(adapter)
    ui = panel.execution
    ui.mode.setCurrentText("advanced")
    ui.intent.setCurrentText("Refine")
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(inputs.target_path))
    ui.user_owned.setChecked(True)
    ui.question.setPlainText(inputs.question)
    preview(qt, ui)
    send(qt, ui)
    assert observed and main not in observed
    panel.close()


def test_selected_source_change_at_l1_checkpoint_remains_enforced(tmp_path):
    adapter, inputs, _ = workflow_setup(tmp_path)
    def changed(route):
        inputs.target_path.write_text("changed = 4\n", encoding="utf-8")
        return FakeProvider(route, [])
    adapter.service._route_factory = changed
    prepared = adapter.prepare(inputs)
    authorization = adapter.service.authorize(prepared.shared, explicit_action=True)
    # Core preserves the sanitized L1 failure, instead of masking it after validation.
    result = adapter.execute(prepared, authorization, cancellation=CancellationToken())
    assert result.result.status is c.CompletionStatus.FAILED
    assert result.result.candidate is None
    assert "execution_consistency_failed" in result.diagnostics


def test_workflow_timeout_and_project_change(qt, tmp_path):
    entered, release = threading.Event(), threading.Event()
    class Blocking(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            release.wait(3)
            return LLMResponse(structured(), kwargs["model"], {})
    adapter, _ = setup(tmp_path, factory=lambda route: Blocking(route, []))
    adapter.service.config = replace(adapter.service.config, timeout_s=.05, deadline_s=.15)
    inputs = LlmQuestionInput("Create", mode=c.Mode.ADVANCED, intent=c.Intent.CREATE,
                              user_owned=True, target_path=adapter.project / "new.py",
                              output_mode=c.OutputMode.PROMPT_ONLY_JSON)
    try:
        result = execute(adapter, adapter.prepare(inputs))
        assert result.result.status is c.CompletionStatus.FAILED
        assert result.result.candidate is None and not result.validation
        assert entered.is_set()
    finally:
        release.set()
    panel = widget(adapter)
    ui = panel.execution
    ui.question.setPlainText("Question")
    preview(qt, ui)
    ui.project.setText("")
    assert ui.prepared is None and not ui.send_button.isEnabled()
    panel.close()


def test_generated_notebook_cannot_claim_user_ownership(tmp_path):
    adapter, inputs, calls = workflow_setup(tmp_path)
    path = adapter.project / "derived.ipynb"
    path.write_text('{"cells":[]}', encoding="utf-8")
    path.with_name("derived.simulationbuilder.json").write_text("{}", encoding="utf-8")
    with pytest.raises(AssistanceError, match="generated_artifact_redirect"):
        adapter.prepare(replace(inputs, target_path=path))
    assert not calls


def test_offscreen_visual_evidence(qt, tmp_path, monkeypatch):
    """Optional saved raster of an actual constructed UI; never manual acceptance."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction

    from gui.pyxcybsim_workbench.main_window import create_main_window
    adapter, inputs, calls = workflow_setup(tmp_path)
    monkeypatch.setattr("gui.pyxcybsim_workbench.services.llm_assist_service.create_assistance_service",
                        lambda root: adapter.service)
    window = create_main_window(project_root=adapter.project)
    window.resize(1440, 900)
    window.show()
    window.findChild(QAction, "action_llm_assist").trigger()
    ui = window._llm_assist_panel.execution
    ui.mode.setCurrentText("advanced")
    ui.intent.setCurrentText("Refine")
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(inputs.target_path))
    ui.user_owned.setChecked(True)
    ui.question.setPlainText("Explain the proposed change and provide a reviewable candidate.")
    window.resizeDocks([window._assistant_dock], [480], Qt.Orientation.Horizontal)
    preview(qt, ui)
    send(qt, ui)
    qt.processEvents()
    assert ui.question.isVisible() and ui.normal_send_button.isVisible() and calls
    target = os.environ.get("PYXCYBSIM_L5_SCREENSHOT")
    if target:
        path = Path(target)
        assert path.is_absolute() and path.parent.is_dir()
        assert window.grab().save(str(path))
    window.close()


def _expand_sections(widget):
    from PySide6.QtWidgets import QToolButton
    for toggle in widget.findChildren(QToolButton):
        if toggle.isCheckable():
            toggle.setChecked(True)


def _r1_complete(qt, ui, inputs):
    ui.mode.setCurrentText(inputs.mode.value)
    ui.intent.setCurrentIndex(ui.intent.findData(inputs.intent.value))
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(inputs.target_path))
    ui.user_owned.setChecked(inputs.user_owned)
    ui.question.setPlainText(inputs.question)
    preview(qt, ui)
    send(qt, ui)
    card = ui._session_cards[-1]
    ui.show_audit_records()
    until(qt, card.source_status.isVisible)
    return card


@pytest.mark.parametrize("intent", [c.Intent.REFINE, c.Intent.EXPLAIN,
                                   c.Intent.TECHNICAL_REVIEW, c.Intent.SCIENTIFIC_REVIEW])
def test_r1_missing_source_and_report_intents(qt, tmp_path, intent):
    from gui.pyxcybsim_workbench.services.llm_assist_service import SourceFreshness

    adapter, inputs, calls = workflow_setup(tmp_path)
    if intent is not c.Intent.REFINE:
        class Report(FakeProvider):
            def generate(self, **kwargs):
                return LLMResponse(structured(None), kwargs["model"], {})
        adapter.service._route_factory = lambda route: Report(route, calls)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    card = _r1_complete(qt, ui, replace(inputs, intent=intent))
    original = card.workflow
    assert card.freshness is SourceFreshness.CURRENT
    inputs.target_path.unlink()
    ui.refresh_retained_cards()
    assert card.freshness is SourceFreshness.STALE_SOURCE_MISSING
    assert card.source_status.isVisible() and "SOURCE MISSING" in card.source_status.text()
    assert card.workflow is original and card in ui._session_cards
    panel.close()


def test_r1_create_destination_appears_without_read_or_overwrite(qt, tmp_path, monkeypatch):
    from gui.pyxcybsim_workbench.services.llm_assist_service import SourceFreshness

    adapter, inputs, calls = workflow_setup(tmp_path)
    destination = adapter.project / "new.py"
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    card = _r1_complete(qt, ui, replace(inputs, intent=c.Intent.CREATE, target_path=destination))
    original = card.workflow
    assert card.freshness is SourceFreshness.CURRENT and original.source_hash is None
    destination.write_bytes(b"unreadable-as-utf8\xff")
    def no_read(*args, **kwargs):
        raise AssertionError("CREATE freshness must not open the appeared destination")
    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", no_read)
        ui.refresh_retained_cards()
    assert card.freshness is SourceFreshness.STALE_DESTINATION_NOW_EXISTS
    assert "DESTINATION NOW EXISTS" in card.source_status.text() and card.source_status.isVisible()
    assert card.workflow is original and len(calls) == 1
    assert destination.read_bytes() == b"unreadable-as-utf8\xff"
    panel.close()


def test_r1_multiple_snapshots_restore_and_candidate_independence(qt, tmp_path):
    from gui.pyxcybsim_workbench.services.llm_assist_service import SourceFreshness

    adapter, inputs, calls = workflow_setup(tmp_path)
    other = inputs.target_path.with_name("other.py")
    other.write_text("b = 1\n", encoding="utf-8")
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    a = _r1_complete(qt, ui, inputs)
    b = _r1_complete(qt, ui, replace(inputs, target_path=other))
    inputs.target_path.write_text("x = 3\n", encoding="utf-8")
    third = _r1_complete(qt, ui, inputs)
    records = tuple(card.workflow for card in (a, b, third))
    assert records[0].source_hash != records[2].source_hash
    inputs.target_path.write_text("x = 99\n", encoding="utf-8")
    # New preparation state must not be the source of retained-card identity.
    ui.question.setPlainText("Unrelated active question")
    ui.target.clear()
    ui.refresh_retained_cards()
    assert [card.freshness for card in (a, b, third)] == [
        SourceFreshness.STALE_SOURCE_CHANGED, SourceFreshness.CURRENT, SourceFreshness.STALE_SOURCE_CHANGED]
    for card, original in zip((a, b, third), records, strict=True):
        assert card.workflow is original
        assert original.validation[0].status is c.ValidationStatus.PASS
        assert original.validation[0].is_current(original.result.candidate.text)
        assert not original.validation[0].is_current("different candidate")
    inputs.target_path.write_text("x = 3\n", encoding="utf-8")
    ui.refresh_retained_cards()
    assert a.freshness is SourceFreshness.STALE_SOURCE_CHANGED
    assert third.freshness is SourceFreshness.CURRENT
    assert tuple(card.workflow for card in (a, b, third)) == records and len(calls) == 3
    panel.close()


def test_r1_late_validated_result_delivery_rechecks_source(qt, tmp_path):
    """Validation/result delivery is atomic; delay its UI delivery, not L1 checks."""
    from PySide6.QtWidgets import QLabel

    from gui.pyxcybsim_workbench.services.llm_assist_service import SourceFreshness

    adapter, inputs, _ = workflow_setup(tmp_path)
    entered, release = threading.Event(), threading.Event()
    original_execute = adapter.execute
    def delayed(*args, **kwargs):
        result = original_execute(*args, **kwargs)
        entered.set()  # After actual execution-time freshness/validation checks.
        release.wait(5)
        return result
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    ui.mode.setCurrentText("advanced")
    ui.intent.setCurrentText("Refine")
    ui.workflow_format.setCurrentText("Prompt-only JSON")
    ui.target.setText(str(inputs.target_path))
    ui.user_owned.setChecked(True)
    ui.question.setPlainText(inputs.question)
    preview(qt, ui)
    # widget() creates its own adapter around the same shared service.
    ui.adapter.execute = delayed
    ui.send_button.click()
    try:
        until(qt, entered.is_set)
        inputs.target_path.write_text("x = 99\n", encoding="utf-8")
        release.set()
        until(qt, lambda: ui._job is None)
        card = ui._session_cards[-1]
        ui.show_audit_records()
        until(qt, card.source_status.isVisible)
        assert card.freshness is SourceFreshness.STALE_SOURCE_CHANGED
        assert "STALE" in card.source_status.text() and card.source_status.isVisible()
        validation = card.findChild(QLabel, "llm_card_candidate_validation")
        assert validation.isVisible() and "PASS" in validation.text()
        assert card.workflow.validation[0].is_current(card.workflow.result.candidate.text)
        ui.refresh_retained_cards()
        assert card.freshness is SourceFreshness.STALE_SOURCE_CHANGED
    finally:
        release.set()
        panel.close()


def test_r1_direct_answer_does_no_freshness_io(qt, tmp_path, monkeypatch):
    adapter, _ = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    ui.question.setPlainText("Ordinary question")
    preview(qt, ui)
    send(qt, ui)
    assert all(card.workflow is None for card in ui._session_cards)
    def forbidden(*args, **kwargs):
        raise AssertionError("Direct answer has no filesystem source freshness")
    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", forbidden)
        patch.setattr(Path, "stat", forbidden)
        patch.setattr(Path, "lstat", forbidden)
        ui.refresh_retained_cards()
    panel.close()


def test_r1_bounded_timer_not_execution_poll_and_safe_destruction(qt, tmp_path, monkeypatch):
    import shiboken6

    from gui.pyxcybsim_workbench.services.llm_assist_service import SourceFreshness

    adapter, inputs, _ = workflow_setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    card = _r1_complete(qt, ui, inputs)
    observed = []
    original = card.refresh_source
    def refresh():
        observed.append(True)
        original()
    monkeypatch.setattr(card, "refresh_source", refresh)
    assert ui.freshness_timer.interval() == 5000 and ui.timer.interval() == 20
    for _ in range(100):
        ui.poll()
    assert not observed
    inputs.target_path.write_text("changed = 99\n", encoding="utf-8")
    # Real low-frequency event, without driving a test-only refresh hook.
    until(qt, lambda: card.freshness is SourceFreshness.STALE_SOURCE_CHANGED, timeout=7)
    assert observed
    panel.hide()
    assert not ui.freshness_timer.isActive()
    panel.show()
    timer = ui.freshness_timer
    timer.start(1)  # Pending timer event must die with its QObject parent.
    count = len(observed)
    shiboken6.delete(panel)
    qt.processEvents()
    assert not shiboken6.isValid(timer) and len(observed) == count


@pytest.mark.parametrize("failure", [PermissionError, UnicodeError])
def test_r1_unreadable_source_is_safe_and_distinct(qt, tmp_path, monkeypatch, failure):
    from gui.pyxcybsim_workbench.services.llm_assist_service import SourceFreshness

    adapter, inputs, _ = workflow_setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    card = _r1_complete(qt, ui, inputs)
    def denied(*args, **kwargs):
        raise failure("private raw filesystem error")
    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", denied)
        ui.refresh_retained_cards()
    assert card.freshness is SourceFreshness.STALE_SOURCE_UNREADABLE
    assert "SOURCE UNREADABLE" in card.source_status.text()
    assert "private" not in card.source_status.text()
    panel.close()

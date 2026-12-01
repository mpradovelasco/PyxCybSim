"""Exercise the existing Workbench with an offline deterministic app-server."""

import os
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest
from test_experiment_spec_parser import CANONICAL_SPEC
from test_model_spec_parser_linear import COMPLETE_LINEAR_SPEC

from core.llm.codex_agent import CodexSession, WorkspaceGrant
from core.llm._codex_frames import Notice, ProtocolError
from core.llm._codex_workspace import WorkspaceReview
from gui.pyxcybsim_workbench.main_window import create_main_window
from gui.pyxcybsim_workbench.services.agent_workspace_changes import restore_change
from gui.pyxcybsim_workbench.widgets.assistant_workspace_agent import WorkspaceAgentBinding, _TurnText, _Worker
from tests.gui.test_workbench_a1_source_authoring import no_network as no_network
from tests.gui.test_workbench_llm_execution import qt as offscreen_qt
from tests.gui.test_workbench_llm_execution import until

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("no_network"),
              pytest.mark.skipif(os.name != "nt", reason="Windows file authority")]

MODEL = Path("models/models_py/two_comp_depot.modelspec")
STUDY = Path("experiments/dose_grid.experimentspec")

_VERIFY = """
import sys
from pathlib import Path
from core.models_py.specs import parse_model_spec_file
from core.models_py.specs.validator import validate_linear_model_spec
from core.scenarios.experiment_specs import parse_experiment_spec_file, validate_experiment_spec
assert validate_linear_model_spec(parse_model_spec_file(Path(sys.argv[1]))).ok
report = validate_experiment_spec(parse_experiment_spec_file(Path(sys.argv[2])))
assert report.ok, report.diagnostics
print("Host validators returned valid model and experiment declarations")
"""

_PEER = r"""
import json
import subprocess
import sys
from pathlib import Path

home, model, study, validator, git, fail_delete = sys.argv[1:]
mod = Path(model)
exp = Path(study)
saved_thread = Path(home, "saved-thread")
retained_id = "00000000-0000-4000-8000-000000000001"
def frame(method, **params):
    print(json.dumps({"method": method, "params": params}), flush=True)

turn = 0
for line in sys.stdin:
    request = json.loads(line)
    method = request["method"]
    params = request.get("params") or {}
    reply = {}
    if method == "initialize":
        reply = {"codexHome": home, "platformOs": "fixture", "platformFamily": "test", "userAgent": "fixture"}
    elif method == "initialized":
        continue
    elif method == "thread/start":
        assert Path(params["cwd"]) == Path.cwd()
        assert "K[dest" in params["developerInstructions"]
        selected = "workspace-thread" if params["ephemeral"] else retained_id
        if not params["ephemeral"]:
            saved_thread.touch()
        reply = {"thread": {"id": selected}}
    elif method in {"thread/read", "thread/resume"}:
        assert saved_thread.is_file()
        assert params["threadId"] == retained_id
        if method == "thread/read":
            assert params["includeTurns"] is False
        else:
            assert params["excludeTurns"] is True
        reply = {"thread": {"id": retained_id, "cwd": str(Path.cwd()), "ephemeral": False}}
    elif method == "thread/delete":
        assert params["threadId"] == retained_id
        if fail_delete:
            print(json.dumps({"id": request["id"], "error": {"code": -32600, "message": "Fixture denial"}}),
                  flush=True)
            continue
        saved_thread.unlink()
    elif method == "turn/start":
        task = params["input"][0]["text"]
        if params["threadId"] == retained_id:
            saved_thread.touch()
        turn += 1
        turn_id = str(turn)
        identity = dict(threadId=params["threadId"], turnId=turn_id, itemId="verify-" + turn_id)
        reading = {"id":identity["itemId"], "type":"commandExecution"}
        frame("item/started", item=reading, **identity)
        status = "completed"
        if task == "Approval fixture":
            print(json.dumps({"id": "approval", "method": "item/commandExecution/requestApproval",
                              "params": identity}), flush=True)
            assert json.loads(sys.stdin.readline()) == {"id": "approval", "result": {"decision": "decline"}}
        if task in {"Improve the workspace", "Cancel the workspace", "Fail after edit"}:
            mod.write_text(mod.read_text(encoding="utf-8").replace("CL = 1.2", "CL = 1.4"), encoding="utf-8")
            if task == "Improve the workspace":
                exp.write_bytes(Path(home, "experiment.txt").read_bytes())
                checked = subprocess.run([sys.executable, "-I", "-c", validator, model, study],
                                         capture_output=True, text=True, timeout=30)
                frame("item/commandExecution/outputDelta", delta=checked.stdout + checked.stderr, **identity)
                status = "completed" if checked.returncode == 0 else "failed"
                if git:
                    git_status = subprocess.run([git, "--no-optional-locks", "status", "--porcelain"],
                                                capture_output=True, text=True, check=True, timeout=10)
                    frame("item/commandExecution/outputDelta", delta=git_status.stdout, **identity)
            elif task == "Fail after edit":
                status = "failed"
        frame("item/completed", item=reading, **identity)
        frame("item/agentMessage/delta", delta="Fixture task " + task, **identity)
        reply = {"turn": {"id": turn_id}}
        if task != "Cancel the workspace":
            final = {"id": identity["itemId"], "type": "agentMessage", "text": "Fixture task " + task}
            frame("turn/completed", threadId=params["threadId"],
                  turn={"id": turn_id, "status": status, "itemsView": "summary", "items": [final]})
    elif method == "turn/interrupt":
        frame("turn/completed", threadId=params["threadId"], turn={"id": params["turnId"], "status": "interrupted"})
    else:
        raise ValueError(method)
    print(json.dumps({"id": request["id"], "result": reply}), flush=True)
"""


@pytest.fixture
def qt(monkeypatch, tmp_path):
    if os.environ.get("PYXCYBSIM_A1_NATIVE_GUI") != "1":
        return offscreen_qt.__wrapped__(monkeypatch, tmp_path)
    from PySide6.QtCore import QSettings

    from gui.pyxcybsim_workbench.app import create_application

    monkeypatch.setenv("QT_QPA_PLATFORM", "windows")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "qt"))
    monkeypatch.setattr("gui.pyxcybsim_workbench.main_window._layout_settings",
                        lambda: QSettings(str(tmp_path / "layout.ini"), QSettings.Format.IniFormat))
    application = create_application(["a1-native-smoke"])
    assert application.platformName() == "windows"
    return application


@pytest.fixture
def open_workspace(qt, tmp_path, monkeypatch):
    windows = []
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "user"))

    def open_workspace(*, git=False, retention_scope=None, reopen=False, delayed_delete=False, fail_delete=False,
                       native_managed=False):
        project = tmp_path / "workspace"
        home = tmp_path / "fixture-profile"
        home.mkdir(exist_ok=reopen)
        for path in (MODEL, STUDY):
            (project / path).parent.mkdir(parents=True, exist_ok=True)
        if not reopen:
            (project / MODEL).write_bytes(COMPLETE_LINEAR_SPEC.encode())
            (project / "unrelated.txt").write_bytes(b"unchanged\n")
            (home / "experiment.txt").write_bytes(CANONICAL_SPEC.encode())
        executable = shutil.which("git") if git else None
        if git:
            if executable is None:
                pytest.skip("local Git is unavailable")
            for argv in (["init", "-q"], ["add", "--", MODEL.as_posix()]):
                subprocess.run([executable, *argv], cwd=project, check=True, capture_output=True)

        @contextmanager
        def launch():
            args = [sys.executable, "-I", "-u", "-c", _PEER, str(home),
                    str(MODEL), str(STUDY), _VERIFY, executable or "", "1" if fail_delete else ""]
            with subprocess.Popen(args, cwd=project, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE) as process:
                try:
                    yield process
                finally:
                    if delayed_delete and not (home / "saved-thread").exists():
                        from time import sleep
                        sleep(0.2)
                    process.stdin.close()
                    try:
                        process.wait(2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(2)

        def session(grant, notify):
            return CodexSession.for_fixture(launch, grant, codex_home=home, on_approval=notify)

        binding = WorkspaceAgentBinding(WorkspaceGrant(project, writable=True),
                                        (MODEL, STUDY, Path("unrelated.txt")), session, ("modelspec_linear",),
                                        retention_scope=retention_scope, verify_edit_evidence=False,
                                        native_managed=native_managed)
        window = create_main_window(project_root=project, explicit_project_root=True, workspace_agent_binding=binding)
        window.show()
        window._toggle_assistant(True)
        windows.append(window)
        ui = window._llm_assist_panel.execution
        return window, ui, ui.workspace_agent_page, project

    yield open_workspace
    for window in windows:
        panel = window._llm_assist_panel
        panel.execution.workspace_agent_page.shutdown()
        window.close()
        qt.processEvents()


def test_agent_mode_preserves_assistant_controls_and_exposes_tool_denial(qt, open_workspace):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    window, ui, agent, _ = open_workspace()
    ui.question.setPlainText("Approval fixture")
    selected_task = ui.intent.currentData()
    draft_document = ui.question.document()
    assert ui.status.isVisible() and "Inputs changed" in ui.status.text()
    ui.agent_mode_button.click()
    window.activateWindow()
    qt.processEvents()
    assert ui.agent_mode_button.isChecked() and not ui.chat_button.isChecked()
    assert agent.project.text().startswith("workspace ·") and agent.status.text() == "Ready"
    assert ui.question.document() is draft_document and ui.question.isVisible()
    assert not any(control.isVisible() for control in (ui.intent, ui.model, ui.continuity_controls,
        ui.prepared_context_button, ui.status, ui.normal_send_button, ui.more_button))
    assert not agent.review.isVisible() and not agent.activity.isVisible()
    assert agent.run_button.isVisible() and agent.run_button.accessibleName() == "Run instruction"
    ui.question.setFocus()
    until(qt, ui.question.hasFocus)
    QTest.keyClick(ui.question, Qt.Key.Key_Tab)
    assert agent.run_button.hasFocus()
    ui.question.setFocus()
    QTest.keyClick(ui.question, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
    until(qt, agent.approval.isVisible)
    until(qt, lambda: not agent.active)
    assert "approval declined" in agent.approval.text() and not agent.activity.isVisible()
    assert "Fixture task Approval fixture" in agent.output.toPlainText()
    assert "requestApproval" not in agent.output.toPlainText()
    agent.activity_toggle.click()
    assert agent.activity.isVisible() and "requestApproval" in agent.activity.toPlainText()
    ui.chat_button.click()
    assert ui.chat_button.isChecked() and not ui.agent_mode_button.isChecked()
    assert ui.intent.isVisible() and ui.intent.currentData() == selected_task
    assert ui.normal_send_button.isVisible() and ui.prepared_context_button.isVisible()
    assert ui.question.document() is draft_document and ui.question.toPlainText() == "Approval fixture"
    assert not ui.question.tabChangesFocus()
    ui.agent_mode_button.click()
    assert agent.approval.isVisible()


@pytest.mark.parametrize("git", [False, True])
def test_multi_file_static_validation_diff_sync_and_undo(qt, open_workspace, git):
    from PySide6.QtWidgets import QPlainTextEdit, QTreeView

    from gui.pyxcybsim_workbench.widgets.project_tree import select_relative_path

    window, ui, agent, project = open_workspace(git=git)
    window._open_workbench_artifact_path(project / MODEL, explicit=True)
    editor = window.findChild(QPlainTextEdit, "source_editor_text")
    assert editor is not None
    ui.question.setPlainText("Improve the workspace")
    agent.run_button.click()
    until(qt, lambda: not agent.active, timeout=25)
    assert agent.status.text().startswith("completed · 2"), agent.output.toPlainText()
    assert "Host validators returned valid model and experiment declarations" in agent.activity.toPlainText()
    assert "CL = 1.4" in editor.toPlainText()
    tree = window.findChild(QTreeView, "project_tree")
    until(qt, lambda: select_relative_path(tree, STUDY))
    assert ui.question.toPlainText() == "Improve the workspace"
    assert "Local turn receipt" in str(ui._audit_records[-1])
    assert (project / "unrelated.txt").read_bytes() == b"unchanged\n"
    if git:
        assert "AM models/models_py/two_comp_depot.modelspec" in agent.activity.toPlainText()
        assert (project / ".git" / "index").exists()
    agent.files.setCurrentRow(1)
    assert "+EXPERIMENT:" in agent.diff.toPlainText()
    agent.restore_button.click()
    assert not (project / STUDY).exists(), agent.status.text()
    agent.files.setCurrentRow(0)
    assert "+CL = 1.4 L/h" in agent.diff.toPlainText()
    agent.restore_button.click()
    assert (project / MODEL).read_bytes() == COMPLETE_LINEAR_SPEC.encode(), agent.status.text()
    assert "CL = 1.2" in editor.toPlainText()
    ui.question.setPlainText("Inspect again")
    agent.run_button.click()
    until(qt, lambda: not agent.active)
    assert "Fixture task Inspect again" in agent.output.toPlainText()


def test_cancellation_reports_partial_changes_and_undo_detects_new_revision(qt, open_workspace):
    _, ui, agent, project = open_workspace()
    ui.question.setPlainText("Cancel the workspace")
    agent.run_button.click()
    until(qt, lambda: "Fixture task Cancel" in agent.output.toPlainText())
    agent.cancel_button.click()
    until(qt, lambda: not agent.active)
    assert agent.status.text().startswith("interrupted · 1")
    assert "CL = 1.4" in (project / MODEL).read_text(encoding="utf-8")
    (project / MODEL).write_text("New user revision", encoding="utf-8")
    agent.restore_button.click()
    assert "Undo unavailable" in agent.status.text()
    assert (project / MODEL).read_text(encoding="utf-8") == "New user revision"


def test_failing_turn_reports_changes_and_preserves_dirty_editor(qt, open_workspace):
    from PySide6.QtWidgets import QPlainTextEdit, QWidget

    window, ui, agent, project = open_workspace()
    window._open_workbench_artifact_path(project / MODEL, explicit=True)
    widget = window.findChild(QWidget, "source_editor")
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    ui.question.setPlainText("Fail after edit")
    editor.insertPlainText("user draft")
    agent.run_button.click()
    assert "unsaved editor" in agent.status.text()
    editor.setPlainText(COMPLETE_LINEAR_SPEC)
    widget.setProperty("document_dirty", False)
    agent.run_button.click()
    editor.insertPlainText("new unsaved draft")
    until(qt, lambda: not agent.active)
    assert agent.status.text().startswith("failed · 1")
    assert "new unsaved draft" in editor.toPlainText()
    assert not agent.restore_button.isEnabled()
    assert "CL = 1.4" in (project / MODEL).read_text(encoding="utf-8")
    widget.setProperty("document_dirty", False)


def test_switch_conversation_disconnects_workspace_peer(qt, open_workspace):
    _, ui, agent, _ = open_workspace()
    ui.agent_mode_button.click()
    previous = ui.conversation.conversation_id
    ui.question.setPlainText("First conversation fixture")
    agent.run_button.click()
    until(qt, lambda: not agent.active)
    old_worker = agent.worker
    agent.new_conversation.trigger()
    assert ui.conversation.conversation_id != previous
    assert ui.tabs.currentWidget() is agent
    until(qt, lambda: agent.worker is None)
    assert old_worker.closed.is_set() and not agent.cleanup_failed
    assert agent.output.isHidden()
    ui.question.setPlainText("Second conversation fixture")
    agent.run_button.click()
    until(qt, lambda: not agent.active)
    assert agent.worker is not old_worker
    assert "Second conversation fixture" in agent.output.toPlainText()
    assert "First conversation fixture" not in agent.output.toPlainText()


def test_opt_in_thread_retention_resume_and_delete(qt, open_workspace, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    first, ui, agent, project = open_workspace(retention_scope="a" * 64)
    assert not agent.retain_thread.isChecked()
    agent.retain_thread.setChecked(True)
    ui.question.setPlainText("Retain the synthetic run")
    agent.run_button.click()
    until(qt, lambda: not agent.active)
    assert agent.status.text().startswith("completed · 0")
    _, second_ui, second_agent, _ = open_workspace(retention_scope="a" * 64, reopen=True, delayed_delete=True)
    assert not second_agent.retain_thread.isChecked() and second_agent.attach_thread.isEnabled()
    monkeypatch.setattr(QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Yes)
    second_agent.attach_thread.trigger()
    assert "busy" in second_agent.status.text() and not second_agent.retain_thread.isChecked()
    agent.disconnect_action.trigger()
    until(qt, lambda: agent.worker is None)
    assert agent.delete_thread.isEnabled()
    first.close()
    ui, agent = second_ui, second_agent
    assert not agent.retain_thread.isChecked() and agent.attach_thread.isEnabled()
    agent.attach_thread.trigger()
    assert agent.retain_thread.isChecked() and not agent.attach_thread.isEnabled()
    ui.question.setPlainText("Resume the synthetic run")
    agent.run_button.click()
    until(qt, lambda: not agent.active)
    assert agent.status.text().startswith("completed · 0")
    assert "Resumed retained agent thread." in agent.activity.toPlainText()
    agent.disconnect_action.trigger()
    until(qt, lambda: agent.worker is None)
    agent.delete_thread.trigger()
    until(qt, lambda: agent.worker is None)
    assert agent.status.text() == "Retained agent thread deleted."
    assert not agent.retain_thread.isChecked() and not agent.delete_thread.isEnabled()
    assert not (project.parent / "fixture-profile" / "saved-thread").exists()


def test_retention_scope_rejects_another_profile(qt, open_workspace):
    first, ui, agent, _ = open_workspace(retention_scope="a" * 64)
    agent.retain_thread.setChecked(True)
    ui.question.setPlainText("Retain in the first profile")
    agent.run_button.click()
    until(qt, lambda: not agent.active)
    assert agent.status.text().startswith("completed · 0")
    agent.disconnect_action.trigger()
    until(qt, lambda: agent.worker is None)
    first.close()
    _, _, other, _ = open_workspace(retention_scope="b" * 64, reopen=True)
    assert not other.attach_thread.isEnabled() and not other.delete_thread.isEnabled()


def test_failed_delete_releases_slot_and_keeps_reference(qt, open_workspace, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    _, ui, agent, project = open_workspace(retention_scope="c" * 64, fail_delete=True)
    agent.retain_thread.setChecked(True)
    ui.question.setPlainText("Retain before denied deletion")
    agent.run_button.click()
    until(qt, lambda: not agent.active)
    assert agent.status.text().startswith("completed · 0")
    agent.disconnect_action.trigger()
    until(qt, lambda: agent.worker is None)
    monkeypatch.setattr(QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Yes)
    agent.delete_thread.trigger()
    assert not agent.cancel_button.isEnabled()
    until(qt, lambda: agent.worker is None)
    assert "did not confirm deletion" in agent.status.text()
    assert agent.retention_lock is None and agent.forget_thread.isEnabled()
    assert (project.parent / "fixture-profile" / "saved-thread").is_file()


def test_partial_workspace_review_keeps_verified_changes(qt, open_workspace):
    from core.llm._codex_workspace import MAX_FILE_BYTES

    _, ui, agent, project = open_workspace()
    ui.question.setPlainText("Cancel the workspace")
    agent.run_button.click()
    until(qt, lambda: "Fixture task Cancel" in agent.output.toPlainText())
    (project / "unrelated.txt").write_bytes(b"z" * (MAX_FILE_BYTES + 1))
    agent.cancel_button.click()
    until(qt, lambda: not agent.active)
    assert "1 verified changes" in agent.status.text()
    assert "unrelated.txt" in agent.status.text()
    assert agent.restore_button.isEnabled()
    agent.restore_button.click()
    assert (project / MODEL).read_text(encoding="utf-8") == COMPLETE_LINEAR_SPEC
    assert not agent.run_button.isEnabled()
    assert agent.dismiss_button.isEnabled()


def test_undo_preserves_current_editor_save_during_agent_turn(qt, open_workspace):
    from PySide6.QtWidgets import QPlainTextEdit, QPushButton, QWidget

    window, ui, agent, project = open_workspace()
    window._open_workbench_artifact_path(project / MODEL, explicit=True)
    widget = window.findChild(QWidget, "source_editor")
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    ui.question.setPlainText("Cancel the workspace")
    agent.run_button.click()
    until(qt, lambda: "Fixture task Cancel" in agent.output.toPlainText())
    updated = COMPLETE_LINEAR_SPEC.replace("CL = 1.2", "CL = 1.9")
    editor.setPlainText(updated)
    save = widget.findChild(QPushButton, "source_editor_save")
    interact_source_conflict(qt, save, confirm=True, expected_disk="CL = 1.4")
    assert not widget.property("document_dirty")
    agent.cancel_button.click()
    until(qt, lambda: not agent.active)
    assert "Preserved editor or disk conflict" in agent.status.text()
    assert not agent.restore_button.isEnabled()
    assert (project / MODEL).read_text(encoding="utf-8") == updated


def interact_source_conflict(qt, save, *, confirm, expected_disk=None, before_decision=None):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QPlainTextEdit, QPushButton

    observations = []

    def choose():
        dialog = qt.activeModalWidget()
        try:
            assert isinstance(dialog, QDialog) and dialog.objectName() == "source_save_conflict"
            diff = dialog.findChild(QPlainTextEdit, "source_save_conflict_diff")
            assert diff.isReadOnly()
            if expected_disk is not None:
                assert expected_disk in diff.toPlainText()
            cancel = dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Cancel)
            replace = dialog.findChild(QPushButton, "source_save_conflict_confirm")
            assert cancel.isDefault() and not replace.isDefault()
            if before_decision is not None:
                before_decision()
            if confirm:
                replace.click()
            else:
                QTest.keyClick(dialog, Qt.Key.Key_Escape)
            observations.append(None)
        except Exception as error:
            observations.append(error)
            if isinstance(dialog, QDialog):
                dialog.reject()

    QTimer.singleShot(0, choose)
    save.click()
    assert observations, "The expected Source conflict dialog never opened"
    if observations[0] is not None:
        raise observations[0]


@pytest.mark.parametrize("after_terminal", [False, True])
def test_source_does_not_overwrite_third_writer_under_review(qt, open_workspace, after_terminal):
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QPushButton, QWidget

    window, ui, agent, project = open_workspace()
    path = project / MODEL
    window._open_workbench_artifact_path(path, explicit=True)
    widget = window.findChild(QWidget, "source_editor")
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    save = widget.findChild(QPushButton, "source_editor_save")
    status = widget.findChild(QLabel, "source_editor_save_status")
    task = "Fail after edit" if after_terminal else "Cancel the workspace"
    ui.question.setPlainText(task)
    agent.run_button.click()
    until(qt, lambda: f"Fixture task {task}" in agent.output.toPlainText())
    if after_terminal:
        until(qt, lambda: not agent.active and bool(agent.revisions))
    assert agent.active != after_terminal
    external = path.read_bytes().replace(b"CL = 1.4", b"CL = 1.6")
    path.write_bytes(external)
    draft = COMPLETE_LINEAR_SPEC.replace("CL = 1.2", "CL = 1.9")
    editor.setPlainText(draft)
    interact_source_conflict(qt, save, confirm=False, expected_disk="CL = 1.6")
    assert path.read_bytes() == external
    assert widget.property("document_dirty") and save.isEnabled()
    assert editor.toPlainText() == draft
    assert "changed on disk" in status.text() and not status.text().startswith("Saved")
    assert MODEL not in agent.editor_saves
    if agent.active:
        agent.cancel_button.click()
        until(qt, lambda: not agent.active)
    widget.setProperty("document_dirty", False)


def test_source_saves_known_revision_during_active_agent_turn(qt, open_workspace):
    from PySide6.QtWidgets import QPlainTextEdit, QPushButton, QWidget

    window, ui, agent, project = open_workspace()
    path = project / MODEL
    ui.question.setPlainText("Cancel the workspace")
    agent.run_button.click()
    until(qt, lambda: "Fixture task Cancel" in agent.output.toPlainText())
    window._open_workbench_artifact_path(path, explicit=True)
    widget = window.findChild(QWidget, "source_editor")
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    draft = editor.toPlainText().replace("CL = 1.4", "CL = 1.8")
    assert draft != editor.toPlainText()
    editor.setPlainText(draft)
    widget.findChild(QPushButton, "source_editor_save").click()
    assert not widget.property("document_dirty")
    assert MODEL in agent.editor_saves
    assert path.read_text(encoding="utf-8") == draft
    agent.cancel_button.click()
    until(qt, lambda: not agent.active)
    assert not agent.restore_button.isEnabled()


def test_window_close_waits_for_workspace_disconnect(qt, open_workspace):
    window, ui, agent, _ = open_workspace()
    ui.question.setPlainText("Cancel the workspace")
    agent.run_button.click()
    until(qt, lambda: "Fixture task Cancel" in agent.output.toPlainText())
    worker = agent.worker
    assert not window.close()
    assert window.isVisible()
    until(qt, lambda: not window.isVisible(), timeout=10)
    assert worker.closed.is_set() and not worker.cleanup_failed


def test_agent_message_terminal_summary_reconciles_text_and_detects_conflict():
    worker = _Worker.__new__(_Worker)
    worker.reply_text = _TurnText()
    identity = ("thread", "turn", "message")
    worker.reply_text.accept(identity, "Cafe")
    full = "Cafe\u0301 🧪\n"

    def terminal(text, items_view="summary"):
        items = [{"type": "agentMessage", "id": "message", "text": text}] if items_view == "summary" else []
        return Notice("turn/completed", {"threadId": "thread", "turn": {
            "id": "turn", "status": "completed", "items": items, "itemsView": items_view,
        }})

    with pytest.raises(ProtocolError, match="workbench_turn_text_unconfirmed"):
        worker._event(terminal(None, "notLoaded"))
    worker._event(terminal(full))
    assert worker.reply_text.snapshot() == "\nCodex\n" + full
    worker._event(terminal(full))
    assert worker.reply_text.snapshot() is None
    with pytest.raises(ProtocolError, match="workbench_turn_text_after_completion"):
        worker._event(terminal("Different message"))


def test_general_turn_rolls_completed_preview_without_an_item_quota(monkeypatch):
    monkeypatch.setattr(_TurnText, "MAX_BYTES", 256)
    turn = _TurnText(rolling=True)
    for index in range(100):
        turn.accept(("thread", "turn", str(index)), f"Snapshot {index}", final=True)
    last = ("thread", "turn", "last")
    turn.accept(last, "x" * 110)
    turn.accept(last, "y" * 110)
    finished = "integral terminal text"
    turn.accept(last, finished, final=True)
    turn.require_final()
    assert turn.metrics()["finalized"] == 101 and turn.metrics()["peak_bytes"] <= 256
    assert "Earlier Codex output omitted" in turn.snapshot()
    turn.accept(last, finished, final=True)
    assert turn.snapshot() is None


def test_review_restore_after_rename_and_new_conflicting_file(tmp_path):
    old, new = tmp_path / "old.txt", tmp_path / "new.txt"
    old.write_bytes(b"recover exact bytes\r\n")
    grant = WorkspaceGrant(tmp_path, writable=True)
    journal = WorkspaceReview(grant, [old.name, new.name])
    old.rename(new)
    removed, created = journal.changes()
    assert removed.after is None and created.before is None
    old.write_bytes(b"someone recreated this file")
    with pytest.raises(ValueError, match="agent_revision_conflict"):
        restore_change(grant, removed)
    assert old.read_bytes() == b"someone recreated this file"
    old.unlink()
    assert restore_change(grant, removed) is None
    assert restore_change(grant, created) is None
    assert old.read_bytes() == b"recover exact bytes\r\n"
    assert not new.exists()



def test_siwc_scientific_publication_keeps_last_valid_monitor_result(qt, tmp_path):
    from queue import SimpleQueue
    from threading import Event
    from types import SimpleNamespace

    from PySide6.QtWidgets import QPushButton

    from gui.pyxcybsim_workbench.services.experiment_execution_service import (
        run_internal_experiment_spec,
    )
    from gui.pyxcybsim_workbench.viewmodels.execution import ExperimentExecutionRequest
    from tests.gui.test_workbench_scientific_worker import LTI

    current = tmp_path / "success.experimentspec"
    current.write_bytes(LTI.read_bytes())
    invalid = tmp_path / "failure.experimentspec"
    invalid.write_text("invalid experiment source\n", encoding="utf-8")
    valid, failed = (run_internal_experiment_spec(ExperimentExecutionRequest(path)) for path in (current, invalid))
    assert valid.ok and not failed.ok
    consent = object()

    def check(received):
        if received is not consent:
            raise ProtocolError("stale fixture consent")

    fixture = SimpleNamespace(ordinary_pilot=object(), installed_pilot=False, check=check, revoke=lambda: None)
    binding = WorkspaceAgentBinding(
        WorkspaceGrant(tmp_path, writable=True), (Path(current.name),), None, siwc_fixture=fixture,
    )
    window = create_main_window(project_root=tmp_path, explicit_project_root=True, workspace_agent_binding=binding)
    window.show()
    window._toggle_assistant(True)
    assistant = window._llm_assist_panel.execution
    page = assistant.workspace_agent_page
    page.worker = SimpleNamespace(science_results=SimpleQueue(), cancelled=Event())
    page.active = True
    page.session_owner = assistant.conversation.conversation_id
    try:
        assert page._owns_context()
        experiment = window._experiment_workspace_widget
        monitor = window._monitor_workspace_widget
        page.worker.science_results.put((consent, "run", valid))
        page.poll_scientific_results()
        assert monitor._last_execution_result is valid
        assert experiment.property("last_isolated_terminal") == "succeeded"

        page.worker.science_results.put((consent, "run", failed))
        page.poll_scientific_results()
        assert experiment.property("last_isolated_terminal") == "failed"
        assert experiment.property("last_execution_failure_kind") == "parse"
        assert monitor._last_execution_result is valid
        assert monitor.property("last_execution_artifact_count") == 5
        assert monitor.findChild(QPushButton, "monitor_save_artifacts").isEnabled()

        page.worker.science_results.put((object(), "run", valid))
        page.poll_scientific_results()
        assert experiment.property("last_isolated_terminal") == "failed"
        assert monitor._last_execution_result is valid
    finally:
        page.active = False
        page.worker = None
        window.close()

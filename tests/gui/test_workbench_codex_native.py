"""Native MXC app-server in Workbench with deterministic loopback inference."""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import sys
from threading import Event, Thread

import pytest

from gui.pyxcybsim_workbench.app import create_application, create_workbench_window
from gui.pyxcybsim_workbench.services.codex_local_runtime import LocalCodexRuntime
from tests.gui.test_workbench_llm_execution import until


pytestmark = [pytest.mark.sandbox, pytest.mark.skipif(
    os.name != "nt" or not os.environ.get("PYXCYBSIM_A1_CODEX_EXE"),
    reason="requires explicit native Codex binary")]


def _sse(response_id, item):
    events = (
        {"type": "response.created", "response": {"id": response_id}},
        {"type": "response.output_item.done", "item": item},
        {"type": "response.completed", "response": {"id": response_id, "usage": {
            "input_tokens": 0, "input_tokens_details": None, "output_tokens": 0,
            "output_tokens_details": None, "total_tokens": 0}}},
    )
    return "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events).encode("ascii")


def test_native_workbench_runs_real_app_server_on_the_project(tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QPlainTextEdit, QTreeView
    from gui.pyxcybsim_workbench.widgets.project_tree import select_relative_path

    for name in ("LOCALAPPDATA", "TEMP", "TMP"):
        directory = tmp_path / name
        directory.mkdir()
        monkeypatch.setenv(name, str(directory))
    monkeypatch.setenv("QT_QPA_PLATFORM", "windows")
    monkeypatch.setattr("gui.pyxcybsim_workbench.main_window._layout_settings",
                        lambda: QSettings(str(tmp_path / "layout.ini"), QSettings.Format.IniFormat))
    app = create_application(["a1-r5-native"])
    assert app.platformName() == "windows"
    qt_errors = []
    monkeypatch.setattr(sys, "excepthook", lambda kind, _value, _trace: qt_errors.append(kind))
    project = tmp_path / "workspace"
    project.mkdir()
    source = project / "sample.py"
    source.write_bytes(b"answer = 1\n")
    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"outside baseline")
    new_path = Path("experiments/agent.experimentspec")
    new_file = project / new_path
    new_file.parent.mkdir()
    protected = new_file.parent / ".env.synthetic"
    protected.write_bytes(b"synthetic fixture")
    calls = []
    slow_started, release_response = Event(), Event()

    class LocalProvider(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/v1/responses":
                self.send_error(404)
                return
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append(request)
            if len(calls) == 1:
                # One ordinary workspace write. Shell effects stay review-only.
                escaped = str(outside).replace("'", "''")
                protected_path = str(protected).replace("'", "''")
                command = (f"try {{ [IO.File]::WriteAllText('{escaped}', 'outside change') }} "
                           "catch { Write-Output 'outside write denied' }; "
                           f"try {{ $null = [IO.File]::ReadAllText('{protected_path}'); Write-Output 'protected read allowed' }} "
                           "catch { Write-Output 'protected read denied' }; "
                           "[IO.File]::WriteAllText('sample.py', ('answer = 2' + [char]10))")
                item = {"type": "function_call", "name": "exec_command", "call_id": "edit",
                        "arguments": json.dumps({"cmd": command, "login": False})}
            elif len(calls) == 3:
                patch = ("*** Begin Patch\n*** Update File: sample.py\n@@\n-answer = 2\n+answer = 3\n"
                         f"*** Add File: {new_path.as_posix()}\n+EXPERIMENT: synthetic\n*** End Patch")
                item = {"type": "function_call", "name": "exec_command", "call_id": "patch",
                        "arguments": json.dumps({"cmd": "apply_patch <<'EOF'\n" + patch + "\nEOF",
                                                 "login": False})}
            else:
                if len(calls) == 5:
                    slow_started.set()
                    release_response.wait(12)
                item = {"type": "message", "id": "native-message", "role": "assistant",
                        "content": [{"type": "output_text", "text": "Native fixture completed."}]}
            data = _sse(f"native-{len(calls)}", item)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            try:
                self.wfile.write(data)
            except ConnectionError:
                pass

    with HTTPServer(("127.0.0.1", 0), LocalProvider) as provider:
        thread = Thread(target=provider.serve_forever, daemon=True)
        thread.start()
        runtime = LocalCodexRuntime(Path(os.environ["PYXCYBSIM_A1_CODEX_EXE"]), provider.server_port)
        binding = runtime.binding(project, (Path("sample.py"), new_path))
        window = create_workbench_window(project_root=project, explicit_project_root=True,
                                         workspace_agent_binding=binding)
        try:
            window.show()
            window._open_workbench_artifact_path(source, explicit=True)
            window._toggle_assistant(True)
            assistant = window._llm_assist_panel.execution
            agent = assistant.workspace_agent_page
            assistant.agent_mode_button.click()
            assert assistant.tabs.currentWidget() is agent and assistant.question.isVisible()
            assistant.question.setPlainText("Set the synthetic answer to 2")
            agent.run_button.click()
            until(app, lambda: not agent.active, timeout=55)
            assert agent.status.text().startswith("completed · 1"), agent.output.toPlainText()
            assert len(calls) == 2
            assert outside.read_bytes() == b"outside baseline"
            assert any("outside write denied" in str(item.get("output"))
                       for item in calls[1]["input"] if item.get("type") == "function_call_output")
            assert any("protected read denied" in str(item.get("output"))
                       for item in calls[1]["input"] if item.get("type") == "function_call_output")
            assert source.read_bytes() == b"answer = 2\n"
            assert agent.review.isVisible() and agent.diff.isVisible()
            expanded_height = agent.review.height()
            agent.review_toggle.click()
            until(app, lambda: agent.review.height() < expanded_height)
            assert not agent.diff.isVisible()
            agent.review_toggle.click()
            until(app, lambda: agent.diff.isVisible() and agent.diff.height() >= 105)
            assert "+answer = 2" in agent.diff.toPlainText()
            editor = window.findChild(QPlainTextEdit, "source_editor_text")
            assert editor is not None and "answer = 2" in editor.toPlainText()
            assert not agent.restore_button.isEnabled()
            assert "Review only" in agent.diff.toPlainText()

            agent.dismiss_button.click()
            assistant.question.setPlainText("Apply the synthetic structured change")
            agent.run_button.click()
            until(app, lambda: not agent.active, timeout=55)
            assert agent.status.text().startswith("completed · 2"), agent.output.toPlainText()
            assert len(calls) == 4
            assert source.read_bytes() == b"answer = 3\n" and new_file.is_file()
            tree = window.findChild(QTreeView, "project_tree")
            until(app, lambda: select_relative_path(tree, new_path))
            agent.files.setCurrentRow(0)
            assert agent.restore_button.isEnabled(), agent.diff.toPlainText()
            agent.restore_button.click()
            assert source.read_bytes() == b"answer = 2\n"
            assert "answer = 2" in editor.toPlainText()
            agent.files.setCurrentRow(0)
            assert agent.restore_button.isEnabled(), agent.diff.toPlainText()
            agent.restore_button.click()
            assert not new_file.exists()

            assistant.question.setPlainText("Wait for the synthetic reply")
            agent.run_button.click()
            until(app, slow_started.is_set, timeout=25)
            agent.cancel_button.click()
            until(app, lambda: not agent.active, timeout=25)
            assert agent.status.text().startswith("interrupted · 0"), agent.output.toPlainText()
            release_response.set()
            agent.disconnect_action.trigger()
            until(app, lambda: agent.worker is None, timeout=20)
            assert not agent.cleanup_failed
            assistant.chat_button.click()
            assert assistant.normal_send_button.isVisible()
            assert not qt_errors
        finally:
            release_response.set()
            window.close()
            until(app, lambda: not window.isVisible(), timeout=20)
            provider.shutdown()

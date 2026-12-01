"""Native MXC app-server in Workbench with deterministic loopback inference."""

import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic

import pytest

from core.llm.siwc import SignInError
from gui.pyxcybsim_workbench.app import create_application, create_workbench_window
from gui.pyxcybsim_workbench.services.codex_local_runtime import LocalCodexRuntime
from gui.pyxcybsim_workbench.services.codex_siwc import SiwcFixtureWorkspace
from tests.test_codex_siwc import session_siwc as session_siwc, sign_in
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


@pytest.fixture
def native_root():
    # Parent discovery must not take the synthetic project into this checkout.
    with TemporaryDirectory(prefix="p3-ui-") as directory:
        yield Path(directory).resolve()


@pytest.mark.parametrize("failure", ("http", "stream"))
@pytest.mark.parametrize("policy", ("native", "off"))
def test_native_retry_policy_controls_one_loopback_turn(native_root, monkeypatch, failure, policy):
    project = native_root / "project"
    project.mkdir()
    temp = native_root / "temp"
    temp.mkdir()
    monkeypatch.setenv("TEMP", str(temp))
    monkeypatch.setenv("TMP", str(temp))
    requests = []
    final = {"id": "retry-fixture-output", "type": "message", "role": "assistant", "status": "completed",
             "content": [{"type": "output_text", "text": "Retry fixture finished.", "annotations": []}]}

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/v1/responses":
                self.send_error(404)
                return
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            body = _sse(f"response-{len(requests)}", final)
            if len(requests) == 1:
                if failure == "http":
                    self.send_error(503)
                    return
                body = body.split(b"\n\n", 1)[0] + b"\n\n"
                self.close_connection = True
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as provider:
        server = Thread(target=provider.serve_forever, daemon=True)
        server.start()
        try:
            runtime = LocalCodexRuntime(Path(os.environ["PYXCYBSIM_A1_CODEX_EXE"]), provider.server_port)
            binding = runtime.native_offline_binding(project, retries=policy)
            with binding.open_session(binding.grant, lambda _notice: None) as session:
                assert session.native_retry_policy == policy
                thread = session.start_thread()
                turn = session.start_turn("Run the retry fixture.")
                terminal, = [notice for notice in session.turn_events(cancellation=Event())
                             if notice.method == "turn/completed"]
                expected = "completed" if policy == "native" else "failed"
                assert terminal.params["threadId"] == thread
                assert terminal.params["turn"]["id"] == turn
                assert terminal.params["turn"]["status"] == expected
            assert len(requests) == (2 if policy == "native" else 1)
        finally:
            provider.shutdown()
            server.join(timeout=5)


def test_workbench_entry_without_selected_codex_keeps_local_mode(monkeypatch):
    from gui.pyxcybsim_workbench import app as workbench

    launches = []

    def run(_argv, **kwargs):
        launches.append(kwargs)
        return 0

    monkeypatch.setattr(workbench, "run", run)
    assert workbench.main(["--no-splash"]) == 0
    assert len(launches) == 1 and launches[0]["workspace_agent_binding"] is None
    assert workbench.main(["--codex-sandbox", "read-only"]) == 2
    assert len(launches) == 1


def test_optional_codex_provision_is_explicit_and_ignores_account_files(native_root, monkeypatch):
    from hashlib import sha256

    from gui.pyxcybsim_workbench.services import codex_local_runtime

    source = native_root / "available"
    source.mkdir()
    executables = {"codex.exe": b"verified cli", "runner.exe": b"verified helper"}
    for name, data in executables.items():
        (source / name).write_bytes(data)
    (source / "auth.json").write_text("outside credentials", encoding="utf-8")
    monkeypatch.setenv("LOCALAPPDATA", str(native_root / "profile"))
    monkeypatch.setenv("PATH", str(source))
    monkeypatch.setattr(codex_local_runtime, "EXECUTABLE_HASH", sha256(executables["codex.exe"]).hexdigest())
    monkeypatch.setattr(codex_local_runtime, "_AUXILIARIES",
                        {"runner.exe": sha256(executables["runner.exe"]).hexdigest()})
    monkeypatch.setattr(codex_local_runtime, "_OPTIONAL_AUXILIARIES", {})
    assert codex_local_runtime.discover_codex_runtime() == source / "codex.exe"
    assert not codex_local_runtime.managed_codex_directory().exists()

    (source / "runner.exe").write_bytes(b"wrong identity")
    with pytest.raises(ValueError, match="identity mismatch"):
        codex_local_runtime.provision_codex_runtime(source / "codex.exe")
    assert not codex_local_runtime.managed_codex_directory().exists()
    (source / "runner.exe").write_bytes(executables["runner.exe"])
    managed = codex_local_runtime.provision_codex_runtime(source / "codex.exe")
    assert codex_local_runtime.inspect_codex_runtime().status == codex_local_runtime.RuntimeStatus.AMBIGUOUS
    assert codex_local_runtime.inspect_codex_runtime(executable=managed).executable == managed
    assert {path.name for path in managed.parent.iterdir()} == set(executables)
    with pytest.raises(FileExistsError):
        codex_local_runtime.provision_codex_runtime(source / "codex.exe")


def test_optional_runtime_late_selection_and_reverification(native_root, monkeypatch):
    from hashlib import sha256

    from PySide6 import QtCore

    from gui.pyxcybsim_workbench import app
    from gui.pyxcybsim_workbench.services import codex_connection
    from gui.pyxcybsim_workbench.services import codex_local_runtime as runtime

    source = native_root / "available"
    fallback = native_root / "alternative"
    source.mkdir()
    fallback.mkdir()
    monkeypatch.setenv("LOCALAPPDATA", str(native_root / "profile"))
    monkeypatch.setenv("PATH", os.pathsep.join(map(str, (source, fallback))))
    monkeypatch.setattr(runtime, "EXECUTABLE_HASH", sha256(b"cli").hexdigest())
    monkeypatch.setattr(runtime, "_AUXILIARIES", {"runner.exe": sha256(b"runner").hexdigest()})
    monkeypatch.setattr(runtime, "_OPTIONAL_AUXILIARIES", {"bin/helper.exe": sha256(b"helper").hexdigest()})
    assert runtime.inspect_codex_runtime().status == runtime.RuntimeStatus.MISSING
    for location in (source, fallback):
        executable = location / "codex.exe"
        executable.write_bytes(b"cli")
        (location / "runner.exe").write_bytes(b"runner")
        assert runtime.inspect_codex_runtime(executable=executable).status == runtime.RuntimeStatus.UNVERIFIED
        (location / "bin").mkdir()
        (location / "bin/helper.exe").write_bytes(b"helper")
        assert runtime.inspect_codex_runtime(executable=executable).status == runtime.RuntimeStatus.COMPATIBLE
    assert runtime.inspect_codex_runtime().status == runtime.RuntimeStatus.AMBIGUOUS

    selected = source / "codex.exe"
    class LocalSettings(QtCore.QSettings):
        def __init__(self, _organization, _application):
            super().__init__(str(native_root / "runtime.ini"), self.Format.IniFormat)

    monkeypatch.setattr(QtCore, "QSettings", LocalSettings)
    assert codex_connection.load_runtime_preference() is None
    codex_connection.save_runtime_preference(selected)
    assert codex_connection.load_runtime_preference() == str(selected)
    monkeypatch.setattr(runtime.LocalCodexRuntime, "managed_binding", lambda self, *a, **k: self.executable)
    project = native_root / "project"
    assert app._managed_binding(project, rehearsal=True) == selected
    (source / "bin/helper.exe").write_bytes(b"changed")
    with pytest.raises(ValueError, match="required files"):
        app._managed_binding(project, rehearsal=True)
    selected.unlink()
    with pytest.raises(ValueError, match="not found"):
        app._managed_binding(project, rehearsal=True)
    assert runtime.inspect_codex_runtime().executable == fallback / "codex.exe"
    codex_connection.save_runtime_preference(None)
    assert codex_connection.load_runtime_preference() is None
    assert not (native_root / "profile").exists()


def test_optional_runtime_uses_winget_package_and_excludes_remote_paths(native_root, monkeypatch):
    from hashlib import sha256

    from gui.pyxcybsim_workbench.services import codex_local_runtime as runtime

    local = native_root / "profile"
    winget = local / "Microsoft" / "WinGet"
    links = winget / "Links"
    links.mkdir(parents=True)
    (links / "codex.exe").write_bytes(b"stub")
    package = winget / "Packages" / "OpenAI.Codex_Microsoft.Winget.Source_8wekyb3d8bbwe"
    package.mkdir(parents=True)
    executable = package / "codex-x86_64-pc-windows-msvc.exe"
    executable.write_bytes(b"cli")
    monkeypatch.setenv("PATH", str(links))
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    monkeypatch.setattr(runtime, "EXECUTABLE_HASH", sha256(b"cli").hexdigest())
    monkeypatch.setattr(runtime, "_AUXILIARIES", {})
    monkeypatch.setattr(runtime, "_OPTIONAL_AUXILIARIES", {})
    monkeypatch.setattr(runtime, "_LAYOUT_MEMBERS", {})
    assert runtime.inspect_codex_runtime().executable == executable

    def no_file_access(*_args):
        raise AssertionError("The candidate must be rejected before filesystem access.")

    monkeypatch.setattr(runtime.files, "pinned_directories", no_file_access)
    assert runtime.inspect_codex_runtime(executable=r"\\server\volume\codex.exe").status == runtime.RuntimeStatus.UNVERIFIED


@pytest.mark.parametrize(("siwc_mode", "logout_cleanup_failed"), [(False, False), (True, False), (True, True)],
                         ids=["a1-loopback", "siwc-fixture", "siwc-logout-cleanup-failed"])
def test_native_workbench_runs_real_app_server_on_the_project(
        native_root, monkeypatch, request, siwc_mode, logout_cleanup_failed):
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QMessageBox, QPlainTextEdit, QTreeView
    from gui.pyxcybsim_workbench.widgets.project_tree import select_relative_path

    tmp_path = native_root
    if siwc_mode:
        from gui.pyxcybsim_workbench.services import codex_windows_process

        stderr = tmp_path / "synthetic-codex-stderr.txt"
        monkeypatch.setattr(codex_windows_process, "open", lambda _name, _mode: stderr.open("ab"), raising=False)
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
    auth_headers = []
    account_store_path = None
    slow_started, release_response = Event(), Event()

    class LocalProvider(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/v1/responses":
                self.send_error(404)
                return
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append(request)
            auth_headers.append(self.headers.get("Authorization"))
            if len(calls) == 1:
                # One ordinary workspace write. Shell effects stay review-only.
                escaped = str(outside).replace("'", "''")
                protected_path = str(protected).replace("'", "''")
                command = (f"try {{ [IO.File]::WriteAllText('{escaped}', 'outside change') }} "
                           "catch { Write-Output 'outside write denied' }; "
                           f"try {{ $null = [IO.File]::ReadAllText('{protected_path}'); Write-Output 'protected read allowed' }} "
                           "catch { Write-Output 'protected read denied' }; "
                           "if ($env:ACCESS_TOKEN) { Write-Output 'unexpected credential' } else "
                           "{ Write-Output 'credential absent' }; "
                           "[IO.File]::WriteAllText('sample.py', ('answer = 2' + [char]10))")
                if account_store_path is not None:
                    encrypted_store = str(account_store_path).replace("'", "''")
                    command += (f"; try {{ $null = [IO.File]::ReadAllBytes('{encrypted_store}'); "
                                "Write-Output 'credential store readable' } "
                                "catch { Write-Output 'credential store denied' }")
                item = {"type": "function_call", "name": "exec_command", "call_id": "edit",
                        "arguments": json.dumps({"cmd": command, "login": False, "yield_time_ms": 30000})}
            elif len(calls) == 3:
                patch = ("*** Begin Patch\n*** Update File: sample.py\n@@\n-answer = 2\n+answer = 3\n"
                         f"*** Add File: {new_path.as_posix()}\n+EXPERIMENT: synthetic\n*** End Patch")
                item = {"type": "function_call", "name": "exec_command", "call_id": "patch",
                        "arguments": json.dumps({"cmd": "apply_patch <<'EOF'\n" + patch + "\nEOF",
                                                 "login": False, "yield_time_ms": 30000})}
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
        paths = (Path("sample.py"), new_path)
        if siwc_mode:
            auth, store, identity_provider = request.getfixturevalue("session_siwc")
            identity_provider.models = ("gpt-6.1-sol", "gpt-6-sol")
            assert store.path is None
            account_store_path = project / ".pyxcybsim" / "credential-decoy.sqlite"
            account_store_path.parent.mkdir(exist_ok=True)
            account_store_path.write_bytes(b"synthetic store decoy")
            account = sign_in(auth, identity_provider)
            try:
                binding = SiwcFixtureWorkspace.binding(auth, account.registration, runtime, project, paths)
            except Exception:
                provider.shutdown()
                thread.join(3)
                if stderr.exists():
                    print(stderr.read_text(encoding="utf-8", errors="replace")[-4000:])
                raise
        else:
            binding = runtime.binding(project, paths)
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
            if siwc_mode:
                assert agent.model.currentData() in identity_provider.models
                assert agent.effort.count() > 1
                assert agent.identity.text() == "Simulated · no remote inference"
                agent.run_button.click()
                assert not agent.active and "Session menu" in agent.status.text() and not calls
                monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Yes)
                agent.fixture_consent.trigger()
            agent.run_button.click()
            until(app, lambda: not agent.active, timeout=55)
            assert agent.status.text().startswith("completed · 1"), (
                agent.output.toPlainText(), [item.get("output") for call in calls[1:]
                    for item in call["input"] if item.get("type") == "function_call_output"])
            assert len(calls) == 2
            assert outside.read_bytes() == b"outside baseline"
            assert any("outside write denied" in str(item.get("output"))
                       for item in calls[1]["input"] if item.get("type") == "function_call_output")
            assert any("protected read denied" in str(item.get("output"))
                       for item in calls[1]["input"] if item.get("type") == "function_call_output")
            assert any("credential absent" in str(item.get("output"))
                       for item in calls[1]["input"] if item.get("type") == "function_call_output")
            if siwc_mode:
                assert auth_headers == ["Bearer fixture-access-a"] * 2
                assert any("credential store denied" in str(item.get("output"))
                           for item in calls[1]["input"] if item.get("type") == "function_call_output")
                assert all(payload["store"] is False and payload["stream"] is True
                           and "previous_response_id" not in payload and "programmatic_tool_calling" not in payload
                           and all(tool.get("type") != "tool_search" for tool in payload.get("tools", []))
                           for payload in calls)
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
            assert agent.undo_warning.isVisible()
            assert "Review only" not in agent.diff.toPlainText()

            agent.dismiss_button.click()
            assistant.question.setPlainText("Apply the synthetic structured change")
            if siwc_mode:
                initial_model = agent.model.currentData()
                agent.model.setCurrentIndex(1 - agent.model.currentIndex())
                assert agent.model.currentData() != initial_model
                agent.effort.setCurrentIndex(0)
            agent.run_button.click()
            until(app, lambda: not agent.active, timeout=55)
            assert agent.status.text().startswith("completed · 2"), agent.output.toPlainText()
            assert len(calls) == 4
            if siwc_mode:
                assert calls[0]["model"] == initial_model and calls[2]["model"] == agent.model.currentData()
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
            if siwc_mode:
                later_content = b"EXPERIMENT: independent revision\n"
                new_file.write_bytes(later_content)
                agent.restore_button.click()
                assert new_file.read_bytes() == later_content
                assert not agent.restore_button.isEnabled()
                assert agent.undo_warning.isVisible()
                agent.dismiss_button.click()
            else:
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
            if siwc_mode:
                agent.cleanup_failed = logout_cleanup_failed
                agent.sign_out_action.trigger()
                cleanup = "Agent cleanup failed. " if logout_cleanup_failed else ""
                assert agent.status.text() == cleanup + "Simulated account signed out."
                assert not store.account(account.registration).plan_enabled
                with pytest.raises(SignInError, match="siwc_sign_in_required"):
                    auth.lease(account.registration)
                assert not agent.run_button.isEnabled()
            assistant.chat_button.click()
            assert assistant.normal_send_button.isVisible()
            assert not qt_errors
        finally:
            release_response.set()
            window.close()
            until(app, lambda: not window.isVisible(), timeout=20)
            provider.shutdown()


def test_native_general_workbench_approvals_and_long_turn(native_root, monkeypatch):
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QMessageBox

    from gui.pyxcybsim_workbench import app as workbench
    from gui.pyxcybsim_workbench.services import codex_windows_process

    stderr = native_root / "native-stderr.txt"
    monkeypatch.setattr(codex_windows_process, "open", lambda _name, _mode: stderr.open("ab"), raising=False)
    powershell = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "PowerShell/7/pwsh.exe"
    if powershell.is_file():
        monkeypatch.setenv("PATH", str(powershell.parent) + os.pathsep + os.environ["PATH"])

    for name in ("LOCALAPPDATA", "TEMP", "TMP"):
        directory = native_root / name
        directory.mkdir()
        monkeypatch.setenv(name, str(directory))
    monkeypatch.setenv("QT_QPA_PLATFORM", "windows")
    monkeypatch.setattr("gui.pyxcybsim_workbench.main_window._layout_settings",
                        lambda: QSettings(str(native_root / "layout.ini"), QSettings.Format.IniFormat))
    application = create_application(["p1-oi1-native"])
    assert application.platformName() == "windows"
    project = native_root / "project"
    project.mkdir()
    sample = project / "sample.py"
    sample.write_bytes(b"answer = 1\n")
    excluded = native_root / "declined.txt"
    excluded.write_bytes(b"protected marker\n")
    (project / "check_local.py").write_text(
        "import unittest\nfrom sample import answer\n\nclass LocalTest(unittest.TestCase):\n"
        "    def test_answer(self):\n        self.assertEqual(answer, 2)\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=project, check=True, timeout=10)
    python = str(Path(sys.executable).resolve()).replace("'", "''")
    patch = ("*** Begin Patch\n*** Update File: sample.py\n@@\n-answer = 1\n+answer = 2\n"
             "*** Add File: notes.txt\n+native edit\n*** End Patch")
    declined_patch = (f"*** Begin Patch\n*** Update File: {excluded.as_posix()}\n"
                      "@@\n-protected marker\n+unexpected write\n*** End Patch")
    commands = [
        ("Get-Content sample.py; if (Test-Path env:PYX_CODEX_OFFLINE_CAPABILITY) "
         "{ throw 'unexpected provider capability' }", False),
        ("apply_patch <<'EOF'\n" + patch + "\nEOF", False),
        (f"& '{python}' -c 'from sample import answer; print(answer)'", False),
        ("git status --short", False),
        (f"& '{python}' -m unittest check_local", False),
        ("Set-Content accepted.txt accepted", True),
        ("apply_patch <<'EOF'\n" + declined_patch + "\nEOF", False),
        *[(f"Write-Output 'continuation-{index}'", False) for index in range(13)],
    ]
    calls = []
    state = {"turn": "general"}
    final_text = "The synthetic general task completed."
    replay_terminal = "Recovered on a fresh instruction."

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/v1/responses" or self.headers.get("Authorization"):
                self.send_error(403)
                return
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            turn = state["turn"]
            index = sum(kind == turn for kind, _ in calls)
            calls.append((turn, request))
            if turn == "fail":
                self.send_error(400)
                return
            if turn == "cancel" or turn == "general" and index < len(commands):
                command, elevated = ("Set-Content cancelled.txt cancelled", True) if turn == "cancel" else commands[index]
                args = {"cmd": command, "login": False, "yield_time_ms": 1000}
                if index != 0 or turn != "general":
                    args["workdir"] = str(project)
                if elevated:
                    args.update(sandbox_permissions="require_escalated", justification="Write a synthetic test marker")
                item = {"type": "function_call", "name": "exec_command", "call_id": f"{turn}-{index}",
                        "arguments": json.dumps(args)}
            else:
                text = final_text if turn == "general" else replay_terminal
                item = {"type": "message", "id": f"{turn}-final", "role": "assistant",
                        "content": [{"type": "output_text", "text": text}]}
            data = _sse(f"oi1-{len(calls)}", item)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    windows = []

    def create(_argv, **kwargs):
        kwargs.pop("no_splash")
        windows.append(create_workbench_window(**kwargs))
        return 0

    monkeypatch.setattr(workbench, "run", create)
    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as provider:
        thread = Thread(target=provider.serve_forever, daemon=True)
        thread.start()
        args = ["--codex-offline", "--project-root", str(project), "--codex-runtime",
                os.environ["PYXCYBSIM_A1_CODEX_EXE"], "--codex-local-port", str(provider.server_port),
                "--codex-review-path", "sample.py", "--codex-review-path", "notes.txt",
                "--codex-review-path", "accepted.txt", "--codex-review-path", "declined.txt"]
        assert workbench.main(args) == 0 and len(windows) == 1
        window = windows[0]
        try:
            window.show()
            window._toggle_assistant(True)
            assistant = window._llm_assist_panel.execution
            assistant.agent_mode_button.click()
            page = assistant.workspace_agent_page

            def send(instruction):
                assistant.question.setPlainText(instruction)
                page.run_button.click()
                assert page.active, page.status.text()

            def pending():
                until(application, lambda: page.native_approval is not None or not page.active, timeout=70)
                assert page.native_approval is not None, (
                    page.status.text(), page.activity.toPlainText(),
                    [(kind, [item.get("output") for item in data["input"]
                             if item.get("type") == "function_call_output"][-2:]) for kind, data in calls])
                return page.native_approval[1]

            def choose(label):
                box = pending()
                buttons = {button.text(): button for button in box.buttons()}
                buttons[label].click()

            start = monotonic()
            send("Run the local synthetic general workflow")
            box = pending()
            assert isinstance(box, QMessageBox) and "accepted.txt" in box.informativeText(), (
                page.native_approval[0].details, page.activity.toPlainText(),
                stderr.read_text(errors="replace")[-4000:],
                [item.get("output") for _, data in calls for item in data["input"]
                 if item.get("type") == "function_call_output"])
            assert not (project / "accepted.txt").exists()
            long_turn = os.environ.get("PYXCYBSIM_OI1_LONG") == "1"
            if long_turn:
                until(application, lambda: monotonic() - start > 212 or not page.active, timeout=218)
                assert page.active and page.native_approval[1] is box
            choose("Allow once")
            box = pending()
            assert "declined.txt" in box.detailedText(), page.native_approval[0].details
            choose("Decline")
            until(application, lambda: not page.active, timeout=120)
            assert page.status.text().startswith("completed"), (page.status.text(), page.activity.toPlainText())
            assert final_text in page.output.toPlainText()
            assert sample.read_bytes() == b"answer = 2\n"
            assert (project / "notes.txt").read_text().strip() == "native edit"
            assert (project / "accepted.txt").read_text().strip() == "accepted"
            assert excluded.read_bytes() == b"protected marker\n"
            requests = [request for kind, request in calls if kind == "general"]
            outputs = {item["call_id"]: str(item["output"]) for item in requests[-1]["input"]
                       if item.get("type") == "function_call_output"}
            assert len(requests) > 8 and len(outputs) > 12 and len(requests[-1]["input"]) > 32
            assert "answer = 1" in outputs["general-0"] and "2" in outputs["general-2"]
            assert "sample.py" in outputs["general-3"] and "Ran 1 test" in outputs["general-4"]
            assert "continuation-12" in outputs["general-19"]
            print(f"O-I1 generalized turn seconds={monotonic() - start:.2f}, posts={len(requests)}, "
                  f"tool_outputs={len(outputs)}, continuation_items={len(requests[-1]['input'])}")

            review = {entry.path.name: index for index, entry in enumerate(page.revisions)}
            page.files.setCurrentRow(review["accepted.txt"])
            assert not page.restore_button.isEnabled()
            page.files.setCurrentRow(review["sample.py"])
            assert page.restore_button.isEnabled(), page.diff.toPlainText()
            page.restore_button.click()
            assert sample.read_bytes() == b"answer = 1\n"
            page.files.setCurrentRow(next(index for index, entry in enumerate(page.revisions)
                                          if entry.path.name == "notes.txt"))
            notes = project / "notes.txt"
            notes.write_bytes(b"independent edit\n")
            page.restore_button.click()
            assert notes.read_bytes() == b"independent edit\n" and not page.restore_button.isEnabled()
            page.dismiss_button.click()

            state["turn"] = "cancel"
            send("Cancel the next synthetic approval")
            assert "cancelled.txt" in pending().informativeText()
            choose("Cancel")
            until(application, lambda: not page.active, timeout=18)
            assert page.status.text().startswith("interrupted"), page.status.text()
            assert not (project / "cancelled.txt").exists()

            state["turn"] = "fail"
            send("Get a synthetic provider failure")
            until(application, lambda: not page.active, timeout=30)
            assert page.status.text().startswith("failed"), page.status.text()
            state["turn"] = "recovery"
            send("Try a new instruction after the provider error")
            until(application, lambda: not page.active, timeout=30)
            assert page.status.text().startswith("completed") and replay_terminal in page.output.toPlainText()
            assert sum(kind == "recovery" for kind, _ in calls) == 1
            page.disconnect_action.trigger()
            until(application, lambda: page.worker is None, timeout=20)
            assert not page.cleanup_failed and page.native_approval is None
            assert not list((native_root / "TEMP").glob("pyxcybsim-codex-native-*"))
        finally:
            window.close()
            until(application, lambda: not window.isVisible(), timeout=20)
            provider.shutdown()
            thread.join(timeout=3)


def test_native_saved_thread_reopens_and_keeps_history_across_runtime_disconnect(native_root, monkeypatch):
    from PySide6.QtCore import QSettings

    from core.llm.codex_agent import NATIVE_OFFLINE_PROVIDER

    for name in ("LOCALAPPDATA", "TEMP", "TMP"):
        directory = native_root / name
        directory.mkdir()
        monkeypatch.setenv(name, str(directory))
    monkeypatch.setenv("QT_QPA_PLATFORM", "windows")
    monkeypatch.setattr("gui.pyxcybsim_workbench.main_window._layout_settings",
                        lambda: QSettings(str(native_root / "layout.ini"), QSettings.Format.IniFormat))
    application = create_application(["p1-oi2-native"])
    project = native_root / "project"
    project.mkdir()
    original = project / "keep.txt"
    original.write_bytes(b"keep the project file")
    another = native_root / "another-project"
    another.mkdir()
    requests, snapshots = [], []
    first = "Remember the synthetic marker OI2-PAST."
    second = "Continue this conversation with the synthetic marker OI2-NEXT."

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/v1/responses" or self.headers.get("Authorization"):
                self.send_error(403)
                return
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(request)
            serial = len(requests)
            item = {"type": "message", "id": f"reply-{serial}", "role": "assistant",
                    "content": [{"type": "output_text", "text": f"Local response {serial}."}]}
            data = _sse(f"oi2-{serial}", item)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    def choose(_page, snapshot, _previous, _configured):
        snapshots.append(snapshot)
        return ("gpt-6.1-sol", "low") if len(snapshots) == 1 else (None, None)

    monkeypatch.setattr("gui.pyxcybsim_workbench.widgets.codex_connection_dialogs.choose_native_model", choose)
    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as provider:
        listener = Thread(target=provider.serve_forever, daemon=True)
        listener.start()
        runtime = LocalCodexRuntime(Path(os.environ["PYXCYBSIM_A1_CODEX_EXE"]), provider.server_port)
        binding = runtime.native_offline_binding(project)
        assert binding.retention_key() != runtime.native_offline_binding(another).retention_key()
        assert binding.retention_key() != runtime.native_offline_binding(project, approval="never").retention_key()
        assert binding.retention_key() != LocalCodexRuntime(
            runtime.executable, provider.server_port % 65535 + 1).native_offline_binding(project).retention_key()
        window = create_workbench_window(project_root=project, explicit_project_root=True, workspace_agent_binding=binding)
        try:
            window.show()
            window._toggle_assistant(True)
            assistant = window._llm_assist_panel.execution
            assistant.agent_mode_button.click()
            page = assistant.workspace_agent_page
            page.retain_thread.setChecked(True)
            page.native_status_action.trigger()
            until(application, lambda: len(snapshots) == 1 and page.worker is None, timeout=35)
            assert snapshots[0].provider == NATIVE_OFFLINE_PROVIDER
            assert snapshots[0].account.synthetic_available and not snapshots[0].catalog_failed
            assert any(model.name == "gpt-6.1-sol" and "low" in model.efforts for model in snapshots[0].models)
            assert not requests

            def send(instruction, expected):
                assistant.question.setPlainText(instruction)
                page.run_button.click()
                until(application, lambda: not page.active, timeout=50)
                assert page.status.text().startswith("completed"), (page.status.text(), page.approval.text(),
                                                                      page.activity.toPlainText())
                assert expected in page.output.toPlainText()

            send(first, "Local response 1.")
            saved = page.thread_id
            assert saved and len(requests) == 1
            page.disconnect_action.trigger()
            until(application, lambda: page.worker is None, timeout=25)
            assert not page.cleanup_failed

            page.native_status_action.trigger()
            until(application, lambda: len(snapshots) == 2 and page.worker is None, timeout=35)
            assert snapshots[1].thread is not None and snapshots[1].thread.thread_id == saved, snapshots[1]
            assert snapshots[1].thread.model == "gpt-6.1-sol" and snapshots[1].thread.effort == "low"
            assert len(requests) == 1
            send(second, "Local response 2.")
            assert page.thread_id == saved and len(requests) == 2
            assert [(request.get("model"), request.get("reasoning", {}).get("effort"))
                    for request in requests] == [("gpt-6.1-sol", "low")] * 2
            history = json.dumps(requests[-1]["input"])
            assert first in history and second in history and "Local response 1." in history
            assert original.read_bytes() == b"keep the project file"
            page.disconnect_action.trigger()
            until(application, lambda: page.worker is None, timeout=25)
            assert not page.cleanup_failed
            assert list((native_root / "LOCALAPPDATA").rglob("rollout-*.jsonl*"))
            print("O-I2: native thread queried and resumed across Job restart, two local turns, model and effort selected")
        finally:
            window.close()
            until(application, lambda: not window.isVisible(), timeout=20)
            provider.shutdown()
            listener.join(timeout=3)

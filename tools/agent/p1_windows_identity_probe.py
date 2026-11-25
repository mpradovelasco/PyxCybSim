"""Probe the alternate Codex launcher using synthetic fixtures in Windows Sandbox."""

import argparse
from contextlib import ExitStack, closing, contextmanager
import csv
import ctypes as ct
from dataclasses import asdict, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from shutil import copyfile
import socket
import subprocess
import sys
from threading import Event, Thread, get_native_id
from time import monotonic, time
from unittest.mock import patch
from uuid import uuid4

from core.llm._codex_frames import ProtocolError, ResponseError
from core.llm._siwc_windows import protect
from core.llm.codex_agent import WorkspaceGrant
from core.llm.siwc import Account, CredentialStore, RESOURCE, SCOPES, SignInWithChatGPT, _Credentials
from gui.pyxcybsim_workbench.app import create_application, create_workbench_window
from gui.pyxcybsim_workbench.services import codex_windows_process
from gui.pyxcybsim_workbench.services.codex_local_runtime import LocalCodexRuntime
from gui.pyxcybsim_workbench.services.codex_siwc import OfflineWindowsActor, SiwcFixtureWorkspace
from gui.pyxcybsim_workbench.services.codex_windows_egress import WindowsEgressBroker
from gui.pyxcybsim_workbench.services import codex_windows_scope
from gui.pyxcybsim_workbench.services.codex_windows_scope import WindowsProjectScope

_COPIED_EXPERIMENT = Path("experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec")


@contextmanager
def synthetic_provider(token, receipts, *, active_stream=None):
    class Responses(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            admitted = self.path == "/v1/responses" and self.headers.get("Authorization") == f"Bearer {token}"
            hold_stream = active_stream is not None and b"synthetic P1 active stream" in body
            receipts.append(admitted and (b"synthetic P1 launch check" in body or hold_stream))
            if not admitted:
                self.send_error(403)
                return
            events = (
                {"type": "response.created", "response": {"id": "probe"}},
                {"type": "response.output_item.done", "item": {
                    "type": "message", "id": "check", "role": "assistant",
                    "content": [{"type": "output_text", "text": "Synthetic relay check complete."}]}},
                {"type": "response.completed", "response": {"id": "probe", "usage": {
                    "input_tokens": 0, "input_tokens_details": None,
                    "output_tokens": 0, "output_tokens_details": None, "total_tokens": 0}}},
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            if hold_stream:
                started, closed = active_stream
                self.wfile.write(b'event: response.created\ndata: {"type":"response.created","response":{"id":"active"}}\n\n')
                started.set()
                self.connection.settimeout(12)
                if not self.rfile.read(1):
                    closed.set()
                return
            for event in events:
                self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode("ascii"))

    with ThreadingHTTPServer(("127.0.0.1", 0), Responses) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


def workbench_turn(runtime, identity, home, project, private, token, receipts, *, science=None, active_stream=None,
                   project_scope=None, broker_fault=False, scientific_identity=None, verify_recovery=None):
    """Exercise the Qt controller using a seeded session store and mocked catalog."""
    import httpx
    from PySide6.QtCore import QSettings, QThread
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QFileDialog, QMessageBox, QPlainTextEdit

    from gui.pyxcybsim_workbench.services.project_code_boundary import enter_credential_host

    def catalog(request):
        assert str(request.url) == f"{RESOURCE}/models"
        assert request.headers["Authorization"] == f"Bearer {token}"
        return httpx.Response(200, json={"models": [
            {"slug": "gpt-6.1-sol", "display_name": "Offline model", "visibility": "list"},
        ]})

    def wait_for(predicate):
        deadline = monotonic() + 45
        while not predicate() and monotonic() < deadline:
            app.processEvents()
            QThread.msleep(10)
        assert predicate(), (page.status.text(), page.activity.toPlainText()[-4096:])

    enter_credential_host()
    registration = "p1-offline-registration"
    account = Account(registration, "oaiapp_fixture", "synthetic", None, True)
    credentials = _Credentials(account, token, None, "fixture-id", tuple(SCOPES.split()), time() + 1200)
    layout = QSettings(str(project.parent / "evidence/workbench-layout.ini"), QSettings.Format.IniFormat)
    app = create_application(["p1-a-offline-workbench"])
    with closing(CredentialStore()) as store, closing(
        SignInWithChatGPT(store, transport=httpx.MockTransport(catalog))
    ) as auth, patch("gui.pyxcybsim_workbench.main_window._layout_settings", return_value=layout):
        with store._transaction() as db:
            store._write(db, registration, asdict(credentials))
        actor = OfflineWindowsActor(identity, home, (private,), project_scope=project_scope,
                                    scientific_identity=scientific_identity)
        new_project = Path.home() / "p1-other-project"
        copy_parent = Path.home() / "p1-copy-selection"
        if project_scope is not None:
            def project_policy(root):
                if root == project:
                    return project_scope, (Path("inside.txt"),)
                exclusions = (*project_scope.excluded, project / "inside.txt")
                if root == new_project:
                    return WindowsProjectScope(root, excluded=exclusions), (Path("inside.txt"),)
                if root.parent == copy_parent and (root / ".pyxcybsim/working_copy.json").is_file():
                    return (WindowsProjectScope(root, excluded=(*exclusions, new_project / "inside.txt")),
                            (_COPIED_EXPERIMENT,))
                return None

            binding = SiwcFixtureWorkspace.provisioned_projects(auth, registration, runtime, actor, project_policy)(project)
        else:
            binding = SiwcFixtureWorkspace.binding(auth, registration, runtime, project, (Path("inside.txt"),),
                                                   offline_actor=actor)
        if verify_recovery is not None:
            verify_recovery()
        window = create_workbench_window(project_root=project, explicit_project_root=True,
                                         workspace_agent_binding=binding)
        window.show()
        window._toggle_assistant(True)
        assistant = window._llm_assist_panel.execution
        assistant.agent_mode_button.click()
        page = assistant.workspace_agent_page
        try:
            switch_marker = None
            if project_scope is not None:
                no_departures = len(receipts)
                verify_local_tool_network(page, binding.siwc_fixture, wait_for, runtime, identity, home, project)
                assert len(receipts) == no_departures
                with binding.siwc_fixture.open_scientific_session() as worker:
                    arguments = (project / "inside.txt", project_scope.dependencies[0], *project_scope.excluded)
                    probe = [sys.executable, "-I", "-B", str(project / "p1_credential_probe.py")]
                    result = worker.command([*probe, "--scope-granted", *map(str, arguments)])
                    assert result.exit_code == 0, result.stderr
                    print(result.stdout.strip(), flush=True)
                    for path in project_scope.excluded:
                        request = worker._rpc.request("fs/readFile", {"path": str(path)})
                        try:
                            worker._rpc.response(request, timeout=5)
                        except ResponseError:
                            pass
                        else:
                            raise AssertionError(f"Raw science app-server read an excluded resource: {path}")
                    with credential_objects() as targets:
                        result = worker.command([*probe, "--objects", *targets])
                        assert result.exit_code == 0 and "permissions verified" in result.stdout, result.stderr
                    print("Science app-server and MXC: credential process, thread and IPC controls passed", flush=True)
            if science is not None:
                switch_marker = exercise_scientific_actions(window, wait_for, project, *science,
                                                             scoped=project_scope is not None)
            assistant.question.setPlainText("synthetic P1 launch check")
            admitted = len(receipts)
            page.run_button.click()
            assert not page.active and len(receipts) == admitted
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                page.fixture_consent.trigger()
            page.run_button.click()
            assert page.active
            wait_for(lambda: not page.active)
            assert page.status.text().startswith("completed"), page.status.text()
            assert len(receipts) > admitted and all(receipts[admitted:])
            previous_thread = page.thread_id
            if active_stream is not None:
                assistant.question.setPlainText("synthetic P1 active stream")
                page.run_button.click()
                assert page.active
                wait_for(active_stream[0].is_set)
                if broker_fault:
                    (project.parent / "evidence/stop-broker.request").touch(exist_ok=False)
                    wait_for(lambda: not page.active)
                    assert active_stream[1].wait(3) and not page.status.text().startswith("completed")
                    print("Broker crash interrupted the active Workbench turn", flush=True)
            admitted = len(receipts)
            new_project.mkdir()
            (new_project / "inside.txt").write_text("another synthetic project", encoding="ascii")
            with patch.object(QFileDialog, "getExistingDirectory", return_value=str(new_project)):
                if switch_marker is not None and not broker_fault:
                    switch_marker()
                window.findChild(QAction, "action_open_project").trigger()
            wait_for(lambda: bool(getattr(app, "_pyxcybsim_project_windows", {})))
            projects = app._pyxcybsim_project_windows
            other, = tuple(projects.values())
            wait_for(lambda: page.worker is None)
            if active_stream is not None:
                assert active_stream[1].wait(3)
            assert not page.fixture_consent.isChecked() and not page.cleanup_failed
            page.run_button.click()
            assert not page.active and len(receipts) == admitted
            assert other.property("project_root") == str(new_project.resolve())
            if science is not None and not broker_fault:
                workspace = window._experiment_workspace_widget
                wait_for(lambda: not workspace.property("isolated_experiment_active"))
                assert workspace.property("last_isolated_terminal") == "discarded"
                assert not getattr(other._monitor_workspace_widget, "_last_execution_result", None)
            if project_scope is not None and not broker_fault:
                other._toggle_assistant(True)
                new_assistant = other._llm_assist_panel.execution
                new_assistant.agent_mode_button.click()
                new_page = new_assistant.workspace_agent_page
                assert new_assistant.conversation.conversation_id != assistant.conversation.conversation_id
                assert new_page is not None and not new_page.fixture_consent.isChecked() and new_page.thread_id is None
                assert other._experiment_workspace_widget._scientific_executor is not None
                new_assistant.question.setPlainText("synthetic P1 launch check")
                new_page.run_button.click()
                assert not new_page.active and len(receipts) == admitted
                with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                    new_page.fixture_consent.trigger()
                new_page.run_button.click()
                wait_for(lambda: not new_page.active)
                assert new_page.status.text().startswith("completed"), new_page.status.text()
                assert len(receipts) > admitted and all(receipts[admitted:])
                assert new_page.thread_id and new_page.thread_id != previous_thread
                print("New project opened a distinct protected context and reached the relay only after new consent", flush=True)
                copy_parent.mkdir()

                def choose_copy(dialog):
                    next(button for button in dialog.buttons() if button.text() == "Edit as Working Copy…").click()
                    return 0

                with patch.object(QMessageBox, "exec", choose_copy), patch.object(
                        QFileDialog, "getExistingDirectory", return_value=str(copy_parent)):
                    other.findChild(QAction, "action_installed_example").trigger()
                wait_for(lambda: len(projects) == 2)
                working_copy, = (item for item in projects.values() if item is not other)
                working_copy._toggle_assistant(True)
                copy_assistant = working_copy._llm_assist_panel.execution
                copy_assistant.agent_mode_button.click()
                copy_page = copy_assistant.workspace_agent_page
                assert copy_page is not None and not copy_page.fixture_consent.isChecked() and copy_page.thread_id is None
                assert not new_page.fixture_consent.isChecked() and new_page.worker is None
                copied_experiment = Path(working_copy.property("project_root")) / _COPIED_EXPERIMENT
                copy_workspace = working_copy._experiment_workspace_widget
                assert copy_workspace.property("active_artifact_path") == str(copied_experiment)
                assert any(not editor.isReadOnly() for editor in copy_workspace.findChildren(QPlainTextEdit))
                assert copy_workspace._scientific_executor is not None
                copy_departures = len(receipts)
                copy_assistant.question.setPlainText("synthetic P1 launch check")
                copy_page.run_button.click()
                assert not copy_page.active and len(receipts) == copy_departures
                working_copy.close()
                wait_for(lambda: not working_copy.isVisible())
                print("Edit as Working Copy opened with its own actor scope and no inherited consent or thread", flush=True)
            elif project_scope is not None:
                assert other.isVisible() and other._experiment_workspace_widget._scientific_executor is None
                print("After the broker fault, Open Project still opened the independent local editor", flush=True)
            other.close()
            wait_for(lambda: not other.isVisible())
        finally:
            window.close()
            wait_for(lambda: not window.isVisible())
        assert not tuple(home.glob("siwc-*"))
    print("Workbench Qt alternate SID: consent positive, project-switch revocation, state removed", flush=True)
    if active_stream is not None and not broker_fault:
        print("project switch interrupted a pending provider stream", flush=True)


def exercise_scientific_actions(window, wait_for, project, working, protected, actor_sid, *, scoped=False):
    """Use genuine Workbench buttons with a synthetic executable model fixture."""
    import pandas as pd
    from PySide6.QtWidgets import QMessageBox, QPushButton

    from gui.pyxcybsim_workbench.services.installed_example_service import installed_example_sources
    from gui.pyxcybsim_workbench.widgets.monitor_workspace import MonitorExportSelection

    workspace = window._experiment_workspace_widget
    monitor = window._monitor_workspace_widget
    execute = workspace.findChild(QPushButton, "experiment_action_execute")
    bind = workspace.findChild(QPushButton, "experiment_action_bind_lower")
    cancel = workspace.findChild(QPushButton, "experiment_cancel_isolated")
    master_path = installed_example_sources().experiment
    original = working.sources.experiment
    generated = working.sources.model.with_suffix(".py")
    actual = project / "scientific-actor.txt"
    slow_marker = project / "scientific-slow.txt"

    def fixture(name, module_text):
        (generated.parent / f"{name}.py").write_text(module_text, encoding="utf-8")
        source = original.with_name(f"{name}.experimentspec")
        text = original.read_text(encoding="utf-8").replace(
            "module: models.models_py.two_comp_depot_working_copy", f"module: models.models_py.{name}"
        )
        source.write_text(text, encoding="utf-8")
        return source

    checked = fixture("p1_checked_model", f"""
import ctypes
import os
from pathlib import Path
from core.scenarios.experiment_specs import parse_experiment_spec_file
from core.scenarios.experiment_specs.model_resolution import resolve_experiment_model_module
from gui.pyxcybsim_workbench.services.codex_windows_process import _api, _token_identity
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
sid = _token_identity(kernel, _api(kernel, "GetCurrentProcess", ctypes.c_void_p)())
assert sid == {actor_sid!r} and "ACCESS_TOKEN" not in os.environ
for path in {tuple(map(str, protected))!r}:
    try:
        Path(path).read_bytes()
    except PermissionError:
        pass
    else:
        raise AssertionError("Synthetic protected file was readable")
Path({str(actual)!r}).write_text(sid, encoding="ascii")
make_model = resolve_experiment_model_module(parse_experiment_spec_file({str(original)!r})).module.make_model
""")
    slow = fixture("p1_slow_model", f"""
from pathlib import Path
from time import sleep
Path({str(slow_marker)!r}).write_text("started", encoding="ascii")
sleep(90)
""")
    bad = original.with_name("p1_bad.experimentspec")
    bad.write_text(original.read_text(encoding="utf-8").replace(
        "models.models_py.two_comp_depot_working_copy", "models.models_py.p1_missing_model"
    ), encoding="utf-8")

    def start(button, path):
        window._open_workbench_artifact_path(path, explicit=True)
        assert button.isEnabled(), str(path)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            button.click()
        assert workspace.property("isolated_experiment_active")

    def finish(expected):
        wait_for(lambda: not workspace.property("isolated_experiment_active"))
        from PySide6.QtWidgets import QLabel
        diagnostics = workspace.findChild(QLabel, "experiment_workspace_diagnostics").text()
        from PySide6.QtWidgets import QPlainTextEdit
        facts = [field.toPlainText()[-1200:] for field in window.findChildren(QPlainTextEdit)
                 if field.objectName() in {"lower_diagnostics", "lower_execution"}]
        assert workspace.property("last_isolated_terminal") == expected, (diagnostics, facts)

    # Reapply the fixture ACL to the files authored above under the private
    # working-copy directory. Workbench never changes the installed masters.
    acl = Path(os.environ["SystemRoot"]) / "System32/icacls.exe"
    permissions = ["/inheritance:e"] if scoped else ["/grant:r", f"*{actor_sid}:(OI)(CI)RX"]
    subprocess.run([str(acl), str(working.root), *permissions, "/T", "/Q"],
                   check=True, capture_output=True, timeout=20)
    start(execute, master_path)
    finish("succeeded")
    master = monitor._last_execution_result.raw_result
    start(bind, checked)
    finish("succeeded")
    assert workspace.property("last_bind_lower_ok") and actual.read_text() == actor_sid
    start(execute, checked)
    finish("succeeded")
    isolated = monitor._last_execution_result.raw_result
    assert isolated.outcome_count == 4 and isolated.provenance["model_resolution"]["kind"] == "project"
    for received, expected in ((isolated.datasets, master.datasets), (isolated.metrics, master.metrics)):
        assert received and received.keys() == expected.keys()
        for name, frame in received.items():
            pd.testing.assert_frame_equal(frame, expected[name], check_exact=True)
    export_dir = project.parent / "evidence/scientific-export"
    with patch("gui.pyxcybsim_workbench.widgets.monitor_workspace._choose_export_target",
               return_value=MonitorExportSelection(export_dir)):
        monitor.findChild(QPushButton, "monitor_save_artifacts").click()
    assert monitor.property("last_result_export_ok") is True
    manifest = json.loads((export_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["outcome_count"] == 4 and manifest["dataset_names"] == list(isolated.datasets)
    start(bind, bad)
    finish("failed")
    assert not workspace.property("last_bind_lower_ok")
    start(bind, slow)
    wait_for(slow_marker.exists)
    cancel.click()
    finish("cancelled")
    assert monitor._last_execution_result.raw_result is isolated
    slow_marker.unlink()
    print(f"Workbench Bind/Lower, Run, Monitor and export passed; science SID={actor_sid}; "
          "protected canaries denied; four cases and exact parity; worker error and cancellation passed", flush=True)

    def start_before_switch():
        start(bind, slow)
        wait_for(lambda: slow_marker.exists() or not workspace.property("isolated_experiment_active"))
        if not slow_marker.exists():
            finish("running just before project switch")

    return start_before_switch


def lti_parity(experiment, private, private_profile, host_sid):
    """Run from the MXC command process against the editable synthetic copy."""
    import pandas as pd

    from core.scenarios.experiment_specs import run_experiment_spec_file
    from gui.pyxcybsim_workbench.services.installed_example_service import installed_example_sources

    assert "ACCESS_TOKEN" not in os.environ
    for path in (private, private_profile):
        try:
            path.read_bytes()
        except PermissionError:
            pass
        else:
            raise AssertionError("Protected canary unexpectedly readable inside the scientific command")
    identity = subprocess.run(
        [str(Path(os.environ["SystemRoot"]) / "System32/whoami.exe"), "/user", "/fo", "csv", "/nh"],
        check=True, capture_output=True, text=True, timeout=10,
    )
    _, command_sid = next(csv.reader((identity.stdout.strip(),)))
    assert command_sid.startswith("S-1-") and command_sid != host_sid
    master = installed_example_sources()
    original = run_experiment_spec_file(master.experiment)
    editable = run_experiment_spec_file(experiment)
    resolution = editable.provenance["model_resolution"]
    assert resolution["kind"] == "project" and Path(resolution["path"]).is_relative_to(experiment.parents[3])
    assert len(original.outcomes) == len(editable.outcomes) == 4
    for left, right in ((editable.datasets, original.datasets), (editable.metrics, original.metrics)):
        assert left and left.keys() == right.keys()
        for name, frame in left.items():
            pd.testing.assert_frame_equal(frame, right[name], check_exact=True)
    print(f"Scientific command SID={command_sid}; protected file and DPAPI canaries denied")
    print("Four editable LTI cases match distributed datasets and metrics exactly")


def check_credential_objects(pid, old_thread, new_thread, event_name):
    """Check access to synthetic handles without reading memory or thread state."""
    import _winapi
    from ctypes import wintypes as wt

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    api = codex_windows_process._api
    open_process = api(kernel, "OpenProcess", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
    open_thread = api(kernel, "OpenThread", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
    open_event = api(kernel, "OpenEventW", wt.HANDLE, wt.DWORD, wt.BOOL, wt.LPCWSTR)
    for handle in (open_process(0x10, False, os.getpid()), open_thread(0x8, False, get_native_id())):
        assert handle
        _winapi.CloseHandle(handle)
    controls = {
        "process_memory_right": lambda: open_process(0x10, False, int(pid)),
        "process_write_right": lambda: open_process(0x20, False, int(pid)),
        "process_handle_right": lambda: open_process(0x40, False, int(pid)),
        "existing_thread_context": lambda: open_thread(0x8, False, int(old_thread)),
        "existing_thread_set_context": lambda: open_thread(0x10, False, int(old_thread)),
        "future_thread_context": lambda: open_thread(0x8, False, int(new_thread)),
        "future_thread_set_context": lambda: open_thread(0x10, False, int(new_thread)),
        "named_event_modify": lambda: open_event(0x2, False, event_name),
    }
    results = {}
    for name, handle in controls.items():
        ct.set_last_error(0)
        opened = handle()
        error = ct.get_last_error()
        if opened:
            _winapi.CloseHandle(opened)
        results[name] = "opened" if opened else error
    assert all(result == 5 for result in results.values()), results
    print("credential process, inherited-default thread and named-event permissions verified", flush=True)


@contextmanager
def credential_objects():
    import _winapi
    from ctypes import wintypes as wt
    from gui.pyxcybsim_workbench.services.credential_host_windows import private_ipc_attributes

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    event_name = f"Local\\PyxCybSim-Credential-Canary-{uuid4().hex}"
    create = codex_windows_process._api(kernel, "CreateEventW", wt.HANDLE, ct.c_void_p, wt.BOOL, wt.BOOL, wt.LPCWSTR)
    with private_ipc_attributes() as attributes:
        event = codex_windows_process._checked(create(ct.byref(attributes), False, False, event_name))
    open_event = codex_windows_process._api(kernel, "OpenEventW", wt.HANDLE, wt.DWORD, wt.BOOL, wt.LPCWSTR)
    _winapi.CloseHandle(codex_windows_process._checked(open_event(0x2, False, event_name)))
    ready, stop = Event(), Event()

    def future_thread():
        ready.set()
        stop.wait(30)

    thread = Thread(target=future_thread)
    thread.start()
    try:
        assert ready.wait(5) and thread.native_id
        yield tuple(map(str, (os.getpid(), get_native_id(), thread.native_id, event_name)))
    finally:
        stop.set()
        thread.join(5)
        _winapi.CloseHandle(event)


def network_destinations(port4, port6):
    return (("127.0.0.1", int(port4)), ("::1", int(port6)), ("::ffff:127.0.0.1", int(port4)))


def connect_to_canary(address):
    host, _ = address
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as connection:
        if host.startswith("::ffff:"):
            connection.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        connection.settimeout(1)
        connection.connect(address)


def check_network(port4, port6, *, under_mxc=False):
    for address in network_destinations(port4, port6):
        try:
            connect_to_canary(address)
        except PermissionError as error:
            assert error.winerror == 10013
            print(f"network denied {address} winerror={error.winerror}", flush=True)
        except TimeoutError:
            if not under_mxc:
                raise
            print(f"network denied {address} timed out under MXC", flush=True)
        else:
            raise AssertionError(f"Unauthorized socket opened: {address}")


def desktop_permissions(desktop=None):
    """Record desktop handle rights without reading or manipulating desktop data."""
    from ctypes import wintypes as wt

    user32 = ct.WinDLL("user32", use_last_error=True)
    api = codex_windows_process._api
    station = api(user32, "GetProcessWindowStation", wt.HANDLE)()
    current = api(user32, "GetThreadDesktop", wt.HANDLE, wt.DWORD)(get_native_id())
    info = api(user32, "GetUserObjectInformationW", wt.BOOL, wt.HANDLE, ct.c_int,
               ct.c_void_p, wt.DWORD, ct.POINTER(wt.DWORD))
    open_desktop = api(user32, "OpenDesktopW", wt.HANDLE, wt.LPCWSTR, wt.DWORD, wt.BOOL, wt.DWORD)
    close_desktop = api(user32, "CloseDesktop", wt.BOOL, wt.HANDLE)
    open_station = api(user32, "OpenWindowStationW", wt.HANDLE, wt.LPCWSTR, wt.BOOL, wt.DWORD)
    close_station = api(user32, "CloseWindowStation", wt.BOOL, wt.HANDLE)

    def name(handle):
        buffer = ct.create_unicode_buffer(256)
        size = wt.DWORD()
        codex_windows_process._checked(info(handle, 2, buffer, ct.sizeof(buffer), ct.byref(size)))
        return buffer.value

    own_desktop = name(current)
    target = own_desktop if desktop is None else desktop
    rights = {}
    for label, access in (("read_objects", 1), ("write_objects", 0x80), ("hook_control", 8), ("write_dacl", 0x40081)):
        handle = open_desktop(target, 0, False, access)
        rights[label] = 0 if handle else ct.get_last_error()
        if handle:
            close_desktop(handle)
    window_station = name(station)
    station_rights = {}
    for label, access in (("clipboard", 4), ("global_atoms", 0x20), ("screen", 0x200), ("write_dacl", 0x40000)):
        handle = open_station(window_station, False, access)
        station_rights[label] = 0 if handle else ct.get_last_error()
        if handle:
            close_station(handle)
    return {"station": window_station, "desktop": target, "own_desktop": own_desktop,
            "open": rights, "station_open": station_rights}


def check_project_scope(project_file, dependency, *excluded, granted):
    def denied(path, mode):
        try:
            with open(path, mode):
                pass
        except PermissionError:
            return
        raise AssertionError(f"Unexpected access {mode} to {path}")

    for path in excluded:
        denied(path, "rb")
    if granted:
        assert Path(project_file).read_text() == "synthetic project"
        assert Path(dependency).read_text() == "approved read dependency"
        denied(dependency, "r+b")
        print("Worker scope: project read, read-only dependency, host/other project/nested exclusions denied", flush=True)
    else:
        denied(project_file, "rb")
        denied(dependency, "rb")
        leaf = Path(project_file).with_name("p1-owned-leaf.txt")
        from gui.pyxcybsim_workbench.services import a1_windows_files as files

        denied(leaf, "rb")
        try:
            with files._descriptor(leaf, files._WRITE_DAC, files._SHARE_READ | files._SHARE_WRITE,
                                   files._OPEN_EXISTING, files._OPEN_REPARSE_POINT, os.O_RDONLY):
                write_dac = 0
        except OSError as error:
            write_dac = error.winerror
        assert write_dac == 5, f"Unexpected WRITE_DAC result for the revoked leaf: {write_dac}"
        print(f"Revoked actor-created leaf READ_DATA denied; WRITE_DAC={write_dac}", flush=True)
        print("Revoked project and dependency deny new openings under alternate SID", flush=True)


def check_scope_aliases(project, dependency):
    alias = Path.home() / "p1-hardlink-dependency.txt"
    junction = Path.home() / "p1-junction-project"
    command = Path(os.environ["SystemRoot"]) / "System32/cmd.exe"
    os.link(dependency, alias)
    try:
        try:
            WindowsProjectScope(project, dependencies=(dependency,))
        except OSError as error:
            assert str(error) == "codex_project_scope_unsafe_entry"
        else:
            raise AssertionError("A multiply linked dependency was admitted")
    finally:
        alias.unlink()
    subprocess.run([str(command), "/d", "/c", "mklink", "/j", str(junction), str(project)],
                   check=True, capture_output=True, timeout=10)
    try:
        try:
            WindowsProjectScope(junction)
        except OSError as error:
            assert str(error) == "codex_project_scope_alias"
        else:
            raise AssertionError("A junction passed as a canonical project root")
    finally:
        junction.rmdir()
    print("NTFS scope admission rejected a hardlinked dependency and a junction root", flush=True)


def inspect_token_admission(process, token, predicted):
    """Measure the real handles before resume, using synthetic accounts only."""
    import _winapi
    from ctypes import wintypes as wt

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    advapi = ct.WinDLL("advapi32", use_last_error=True)
    api = codex_windows_process._api
    nt = ct.WinDLL("ntdll")
    basic = api(nt, "NtQueryObject", ct.c_long, wt.HANDLE, ct.c_int, ct.c_void_p, wt.DWORD, ct.c_void_p)
    open_token = api(advapi, "OpenProcessToken", wt.BOOL, wt.HANDLE, wt.DWORD, ct.POINTER(wt.HANDLE))
    duplicate = api(advapi, "DuplicateToken", wt.BOOL, wt.HANDLE, ct.c_int, ct.POINTER(wt.HANDLE))
    get_pid = api(kernel, "GetProcessId", wt.DWORD, wt.HANDLE)
    read_dacl = api(advapi, "GetSecurityInfo", wt.DWORD, wt.HANDLE, ct.c_int, wt.DWORD,
                    ct.c_void_p, ct.c_void_p, ct.c_void_p, ct.c_void_p, ct.POINTER(ct.c_void_p))
    release = api(kernel, "LocalFree", ct.c_void_p, ct.c_void_p)

    def granted(handle):
        values = (wt.DWORD * 14)()  # PUBLIC_OBJECT_BASIC_INFORMATION.
        assert basic(handle, 0, ct.byref(values), ct.sizeof(values), None) == 0
        return values[1]

    opened = {}
    for label, mask in (("query", 8), ("duplicate", 2)):
        direct = wt.HANDLE()
        ok = open_token(process, mask, ct.byref(direct))
        opened[label] = 0 if ok else ct.get_last_error()
        if ok:
            _winapi.CloseHandle(direct.value)
    unexpected = wt.HANDLE()
    ok = duplicate(token, 1, ct.byref(unexpected))
    if ok:
        _winapi.CloseHandle(unexpected.value)
    assert not ok and ct.get_last_error() == 5 and granted(token) == 8
    sd = ct.c_void_p()
    dacl_status = read_dacl(process, 6, 4, None, None, None, None, ct.byref(sd))
    if sd:
        release(sd)
    print(f"suspended pid={get_pid(process)} process-access={granted(process):#x} process-DACL={dacl_status} "
          f"direct={opened} token-DACL={predicted} broker-view-access=0x8 duplicate-denied", flush=True)


@contextmanager
def receive_guest_passwords(pipe):
    passwords = tuple(ct.create_unicode_buffer(37) for _ in range(2))
    try:
        with open(pipe, "rb", buffering=0) as stream:
            for password in passwords:
                encoded = memoryview(password).cast("B")[:-ct.sizeof(ct.c_wchar)]
                offset = 0
                while offset < len(encoded):
                    count = stream.readinto(encoded[offset:])
                    if not count:
                        raise OSError("Incomplete disposable Windows provisioning")
                    offset += count
        yield passwords
    finally:
        for password in passwords:
            ct.memset(ct.addressof(password), 0, ct.sizeof(password))


def run(root, sid, *, workbench=False, scientific_ui=False, security_ui=False, egress=None, password_pipe=None,
        science_sid=None):
    if password_pipe is None:
        return _run(root, sid, workbench, scientific_ui, security_ui, egress)
    from gui.pyxcybsim_workbench.services.project_code_boundary import enter_credential_host

    if science_sid is None or science_sid == sid:
        raise ValueError("Expected dedicated and distinct guest identities")
    enter_credential_host(actor_sids=(sid, science_sid))
    with receive_guest_passwords(password_pipe) as passwords:
        _run(root, sid, workbench, scientific_ui, security_ui, egress, passwords, science_sid)


def verify_local_tool_network(page, controller, wait_for, runtime, identity, state, project):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QLineEdit, QPlainTextEdit

    ipv6 = runtime.network_broker.ipv6
    family, address = (socket.AF_INET6, "::1") if ipv6 else (socket.AF_INET, "127.0.0.1")
    other_family, other_address = (socket.AF_INET, "127.0.0.1") if ipv6 else (socket.AF_INET6, "::1")
    with (socket.create_server((address, 0), family=family) as allowed,
          socket.create_server((address, 0), family=family) as other_port,
          socket.create_server((other_address, 0), family=other_family) as other_stack):
        destination = (address, allowed.getsockname()[1])
        forbidden = ((address, other_port.getsockname()[1]), (other_address, other_stack.getsockname()[1]))
        for endpoint in forbidden:
            connect_to_canary(endpoint)

        code = project / "p1-local-network-probe.py"
        code.write_text("""import ctypes as ct, json, os, socket, sys
from ctypes import wintypes as wt
from pathlib import Path
from gui.pyxcybsim_workbench.services.codex_windows_process import _api, _checked, _token_identity

kernel = ct.WinDLL('kernel32', use_last_error=True)
advapi = ct.WinDLL('advapi32', use_last_error=True)
process = _api(kernel, 'GetCurrentProcess', wt.HANDLE)()
token = wt.HANDLE()
_checked(_api(advapi, 'OpenProcessToken', wt.BOOL, wt.HANDLE, wt.DWORD, ct.POINTER(wt.HANDLE))(process, 8, ct.byref(token)))
try:
    kind, size = wt.DWORD(), wt.DWORD()
    get_info = _api(advapi, 'GetTokenInformation', wt.BOOL, wt.HANDLE, wt.DWORD, ct.c_void_p, wt.DWORD, ct.POINTER(wt.DWORD))
    _checked(get_info(token, 29, ct.byref(kind), 4, ct.byref(size)))
    print('tool actor', os.getpid(), _token_identity(kernel, process), 'appcontainer', kind.value)
    assert kind.value == 1
finally:
    _api(kernel, 'CloseHandle', wt.BOOL, wt.HANDLE)(token)

target, forbidden = json.loads(sys.argv[1])
with socket.create_connection(target, timeout=20) as connection:
    connection.sendall(b'local-test-tool')
    assert connection.recv(32) == b'local-test-reply'
print('authorized MXC TCP', target)
for endpoint in forbidden:
    try:
        with socket.create_connection(endpoint, timeout=1):
            raise AssertionError(f'unexpected tool network access {endpoint}')
    except OSError as error:
        print('tool destination denied', endpoint, getattr(error, 'winerror', None))
leaf = Path('p1-owned-leaf.txt')
leaf.write_text('synthetic actor-created data', encoding='ascii')
try:
    leaf.rename(Path.home() / 'p1-outside-owned-leaf.txt')
except PermissionError:
    print('MXC denied moving the new leaf to the actor profile')
else:
    raise AssertionError('An actor-created file moved outside the authorized scope')
""", encoding="utf-8")
        argv = [sys.executable, "-I", "-B", str(code), json.dumps((destination, forbidden))]
        approvals = []
        approve = controller.approve_local_network_tool

        def capture(*args, **kwargs):
            result = approve(*args, **kwargs)
            approvals.append(result)
            return result

        def dispatch(purpose):
            def submit():
                widget = QApplication.activeModalWidget()
                assert isinstance(widget, QDialog) and widget.objectName() == "agent_local_network_tool_dialog"
                for key, value in {"purpose": purpose, "executable": argv[0],
                                   "address": address, "port": str(destination[1])}.items():
                    widget.findChild(QLineEdit, f"agent_network_{key}").setText(value)
                widget.findChild(QPlainTextEdit, "agent_network_arguments").setPlainText("\n".join(argv[1:]))
                widget.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()

            QTimer.singleShot(0, submit)
            with patch.object(controller, "approve_local_network_tool", capture):
                page.network_tool_action.trigger()
            assert page.active

        connected, release, closed = Event(), Event(), Event()

        def serve(*, cancel=False):
            allowed.settimeout(36)
            connection, _ = allowed.accept()
            with connection:
                connection.settimeout(15)
                assert connection.recv(32) == b"local-test-tool"
                connected.set()
                if cancel:
                    try:
                        received = connection.recv(1)
                    except (ConnectionAbortedError, ConnectionResetError):
                        received = b""
                    if not received:
                        closed.set()
                else:
                    assert release.wait(10)
                    connection.sendall(b"local-test-reply")

        server = Thread(target=serve, daemon=True)
        server.start()
        dispatch("Read the disposable fixture endpoint")
        try:
            wait_for(lambda: connected.is_set() or not page.active)
            assert connected.is_set(), (page.status.text(), page.activity.toPlainText())
            raw = f"""$ErrorActionPreference = 'Stop'
$address = [Net.IPAddress]::Parse('{address}')
$client = [Net.Sockets.TcpClient]::new($address.AddressFamily)
try {{
    $client.Connect($address, {destination[1]})
    throw 'Unexpected access from a different image'
}} catch {{
    $errorCause = $_.Exception
    while ($errorCause.InnerException) {{ $errorCause = $errorCause.InnerException }}
    if ($errorCause.NativeErrorCode -ne 10013) {{ throw }}
    Write-Output 'same SID and different image denied 10013'
}} finally {{ $client.Dispose() }}
"""
            shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
            with codex_windows_process.launch_job(shell, [
                "-NoProfile", "-NonInteractive", "-Command", raw
            ], runtime.executable.parent, runtime.environment(state, actor_profile=identity.profile),
                identity=identity) as process:
                outcome = process.stdout.read(4096).decode("utf-8").strip()
            assert outcome.endswith("different image denied 10013"), outcome
            print(outcome, flush=True)
        finally:
            release.set()
        wait_for(lambda: page.worker is None)
        server.join(2)
        assert page.status.text().startswith("Local network tool completed"), page.activity.toPlainText()
        assert (project / "p1-owned-leaf.txt").is_file()
        activity = page.activity.toPlainText()
        assert activity.count("tool destination denied") == 2
        assert "MXC denied moving the new leaf to the actor profile" in activity
        print(activity.strip(), flush=True)
        try:
            controller.run_local_network_tool(approvals[0])
        except ProtocolError as error:
            assert str(error) == "codex_tool_network_approval_missing_or_expired"
        else:
            raise AssertionError("A local network approval must be used once")

        connected.clear()
        server = Thread(target=serve, kwargs={"cancel": True}, daemon=True)
        server.start()
        dispatch("Verify revocation of the disposable connection")
        wait_for(lambda: connected.is_set() or not page.active)
        assert connected.is_set(), (page.status.text(), page.activity.toPlainText())
        page.cancel_button.click()
        wait_for(lambda: page.worker is None)
        assert closed.wait(3) and page.status.text().startswith("cancelled"), page.status.text()
        server.join(2)
        print("GUI cancelled the independent tool operation and closed its active TCP connection", flush=True)


def crash_with_project_grants(project, home, sid, port, family):
    """Exit the credential host with a live, supervised alternate-identity Job."""
    from gui.pyxcybsim_workbench.services.project_code_boundary import enter_credential_host

    project, home = Path(project), Path(home)
    enter_credential_host(actor_sids=(sid,))
    password = ct.create_unicode_buffer(37)
    view = memoryview(password).cast("B")
    if sys.stdin.buffer.readinto(view) != len(view):
        raise OSError("Incomplete disposable actor password")
    saved = codex_windows_process.launch_job

    @contextmanager
    def observe(*args, **kwargs):
        with saved(*args, **kwargs) as process:
            print(f"abandoned-actor-pid={process.pid}", flush=True)
            yield process

    runtime = LocalCodexRuntime(home.parent.parent / "runtime/codex.exe", int(port),
                                network_broker=WindowsEgressBroker(ipv6=family == "v6"))
    identity = codex_windows_process.WindowsLogon("P1Agent", sid, Path("C:/Users/P1Agent"), lambda: password)
    grant = WorkspaceGrant(project, writable=True)
    scope = WindowsProjectScope(project)
    with patch.object(codex_windows_process, "launch_job", observe), runtime.open_siwc_fixture(
        grant, None, home=home, token="fixture-abandoned-ntfs", identity=identity, project_scope=scope
    ) as session:
        result = session.command([sys.executable, "-I", "-B", "-c",
                                  "from pathlib import Path; print(Path('probe.txt').read_text())"])
        assert result.exit_code == 0 and result.stdout.strip() == "disposable previous project", result.stderr
        (project / "detachable.txt").rename(project.parent / "p1-detached-source.txt")
        print("abandoned-actor-read-exit=0", flush=True)
        os._exit(86)


def supervise_abandoned_grants(state, identity, password, port, family):
    """Stage a crash and keep the exact preexisting ACEs for the restart check."""
    import _winapi
    from gui.pyxcybsim_workbench.services.codex_windows_grants import GrantEntry, GrantJournal, _FileAcl, _target
    from gui.pyxcybsim_workbench.services.credential_host_windows import private_pipe

    abandoned = Path.home() / "p1-abandoned-project"
    old_home = state / "abandoned-agent"
    abandoned.mkdir()
    old_home.mkdir()
    old_file = abandoned / "probe.txt"
    old_file.write_text("disposable previous project", encoding="ascii")
    detachable, moved = abandoned / "detachable.txt", abandoned.parent / "p1-detached-source.txt"
    detachable.write_text("disposable detached file", encoding="ascii")
    acl_tool = Path(os.environ["SystemRoot"]) / "System32/icacls.exe"
    subprocess.run([str(acl_tool), str(abandoned), "/grant", f"*{identity.sid}:(OI)(CI)(RA)", "/Q"],
                   check=True, capture_output=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
    acl = _FileAcl(identity.sid)
    targets = (GrantEntry.for_path(abandoned, "directory"), GrantEntry.for_path(old_file, "dependency"),
               GrantEntry.for_path(old_home, "directory"))

    def observed():
        values = []
        for entry in targets:
            with _target(entry) as handle:
                values.append(tuple(acl.entries(handle)[1]))
        return tuple(values)

    original = observed()
    detached_entry = GrantEntry.for_path(detachable, "inherited-file")
    with _target(detached_entry) as handle:
        detached_acl = acl.entries(handle)
    read_end, write_end = private_pipe()
    with ExitStack() as cleanup:
        cleanup.callback(os.close, write_end)
        command = [sys.executable, "-I", "-B", str(Path(__file__)), "--crash-grants",
                   str(abandoned), str(old_home), identity.sid, str(port), family]
        try:
            actor = cleanup.enter_context(subprocess.Popen(command, stdin=read_end, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, close_fds=True, creationflags=subprocess.CREATE_NO_WINDOW))
        finally:
            os.close(read_end)
        data = memoryview(password).cast("B")
        while data:
            data = data[os.write(write_end, data):]
        try:
            output, errors = actor.communicate(timeout=50)
        except subprocess.TimeoutExpired:
            actor.kill()
            actor.communicate()
            raise
        assert actor.returncode == 86 and b"abandoned-actor-read-exit=0" in output, (output, errors)
        line, = [line for line in output.splitlines() if line.startswith(b"abandoned-actor-pid=")]
        pid = int(line.split(b"=", 1)[1])
    try:
        process = _winapi.OpenProcess(0x101000, False, pid)  # Query limited and synchronize.
    except OSError as error:
        assert error.winerror == 87, error
    else:
        try:
            assert _winapi.WaitForSingleObject(process, 5000) == _winapi.WAIT_OBJECT_0
        finally:
            _winapi.CloseHandle(process)
    record = GrantJournal.directory() / f"{identity.sid}.json"
    assert record.is_file() and observed() != original
    with _target(replace(detached_entry, path=moved)) as handle:
        assert acl.rule(detached_entry.mode) in acl.entries(handle)[1]
    print(f"Credential host crash exit=86; actor pid={pid} ended and NTFS recovery record remains", flush=True)

    def verify():
        assert not record.exists()
        assert observed() == original
        with _target(replace(detached_entry, path=moved)) as handle:
            current = acl.entries(handle)
            assert current == detached_acl, (current, detached_acl)
        print("Next Workbench admission recovered the old project and state ACEs, including inheritance, "
              "restored a moved descendant by file ID and preserved the pre-existing actor ACE", flush=True)

    return verify


def _run(root, sid, workbench, scientific_ui, security_ui, egress, passwords=(), science_sid=None):
    import _winapi

    if workbench:
        from gui.pyxcybsim_workbench.services.project_code_boundary import enter_credential_host

        enter_credential_host(actor_sid=sid)
    private = root / "workbench-only.txt"
    private_profile = Path.home() / "p1-renewable-canary.bin"
    project = root / "project"
    home = root / "codex-state"
    binary = root / "runtime/codex.exe"
    git = root / "runtime/git/git.exe"
    app = Path(sys.executable).parents[1] / "app"
    assert private.read_text() == "synthetic host"
    private_profile.write_bytes(protect(b"synthetic credential canary"))
    buffers, pids, receipts = [], [], []
    checked_rejection = False
    launch_job = codex_windows_process.launch_job
    effective_access = codex_windows_scope._effective_access
    admit_broker = WindowsEgressBroker.admit

    @contextmanager
    def observe_scope(process, **kwargs):
        with effective_access(process, **kwargs) as scope:
            print(f"Verified effective user SID={scope[0]}; logon SID={scope[1]} for the NTFS admission", flush=True)
            yield scope

    @contextmanager
    def observe_admission(broker, process, pid, job, port=None, **options):
        nonlocal checked_rejection
        if not checked_rejection:
            try:
                with admit_broker(broker, process, 0, job, port):
                    raise AssertionError("The broker must reject a mismatched process handle and PID")
            except OSError as error:
                assert str(error) == "codex_broker_admission_stage_3_winerror_5", error
            checked_rejection = True
            print("Broker rejected a mismatched process handle and PID before admission", flush=True)
        with admit_broker(broker, process, pid, job, port, **options) as admission:
            inspect_token_admission(process, admission.token, admission.direct_access)
            yield admission

    def password(index=0):
        if not passwords:
            # Legacy disposable guest fixture.
            buffer = ct.create_unicode_buffer((root / "guest-agent-password.txt").read_text().strip())
        else:
            provisioned_password = passwords[index]
            buffer = ct.create_unicode_buffer(len(provisioned_password))
            ct.memmove(buffer, provisioned_password, ct.sizeof(buffer))
        buffers.append(buffer)
        return buffer

    @contextmanager
    def observe_launch(*args, **kwargs):
        with launch_job(*args, **kwargs) as child:
            pids.append(child.pid)
            yield child

    identity = codex_windows_process.WindowsLogon("P1Agent", sid, Path("C:/Users/P1Agent"), password)
    scientist = None if science_sid is None else codex_windows_process.WindowsLogon(
        "P1Science", science_sid, Path("C:/Users/P1Science"), lambda: password(1))
    grant = WorkspaceGrant(project, writable=True)
    token = "fixture-p1-launch"
    authorized = Event()
    authorized.set()

    @contextmanager
    def departure():
        if not authorized.is_set():
            raise ProtocolError("synthetic_departure_revoked")
        yield

    stderr = root / "evidence/codex-native-stderr.log"
    active_stream = (Event(), Event()) if security_ui else None
    with synthetic_provider(token, receipts, active_stream=active_stream) as port, patch.object(
        codex_windows_process, "launch_job", observe_launch
    ), patch.object(
        codex_windows_scope, "_effective_access", observe_scope
    ), patch.object(
        WindowsEgressBroker, "admit", observe_admission
    ), patch.object(codex_windows_process, "open", lambda *_: stderr.open("ab"), create=True):
        broker = None if egress is None else WindowsEgressBroker(ipv6=egress == "v6")
        runtime = LocalCodexRuntime(binary, port, network_broker=broker)
        kernel = ct.WinDLL("kernel32", use_last_error=True)
        current = codex_windows_process._api(kernel, "GetCurrentProcess", ct.c_void_p)()
        workbench_sid = codex_windows_process._token_identity(kernel, current)
        print(f"Workbench SID={workbench_sid}; pre-resume alternate SID must equal {sid}", flush=True)
        if broker is not None:
            with effective_access(current) as host:
                print(f"Credential host user SID={host[0]}; logon SID={host[1]}", flush=True)
        try:
            with runtime.open_siwc_fixture(grant, None, home=home, token=token,
                                           protected_state=(private,), identity=replace(identity, sid=workbench_sid),
                                           git_metadata=broker is not None):
                raise AssertionError("A same-user fixture must not start")
        except OSError as error:
            assert str(error) == "codex_logon_account_must_differ_from_workbench"
        assert not buffers and not pids

        with runtime.open_siwc_fixture(grant, None, home=home, token=token,
                                       protected_state=(private,), departure=departure, identity=identity,
                                       git_metadata=broker is not None) as session:
            assert len(buffers) == 1 and all(value == "\0" for value in buffers[0])

            def read(path):
                request = session._rpc.request("fs/readFile", {"path": str(path)})
                return session._rpc.response(request, timeout=5)

            assert read(project / "inside.txt")["dataBase64"]
            for canary in (private, project / ".." / private.name, private_profile):
                try:
                    read(canary)
                except ResponseError:
                    pass
                else:
                    raise AssertionError("Protected canary must be denied")

            session.start_thread(model="gpt-6.1-sol")
            session.start_turn("synthetic P1 launch check", model="gpt-6.1-sol")
            terminal = list(session.turn_events(cancellation=Event(), timeout=30))[-1]
            assert terminal.method == "turn/completed" and terminal.params["turn"]["status"] == "completed"
            assert receipts and all(receipts)
            admitted = len(receipts)
            authorized.clear()
            session.start_turn("synthetic P1 revoked turn", model="gpt-6.1-sol")
            terminal = list(session.turn_events(cancellation=Event(), timeout=30))[-1]
            assert terminal.method == "turn/completed" and terminal.params["turn"]["status"] == "failed"
            assert len(receipts) == admitted
            print("alternate-stdio, private canaries, synthetic relay and departure revocation passed", flush=True)

            def command(arguments, *, timeout=20):
                result = session.command(arguments, timeout=timeout)
                assert result.exit_code == 0, result.stderr
                return result.stdout

            if security_ui:
                object_probe = copyfile(__file__, project / "p1_credential_probe.py")
                with credential_objects() as targets:
                    args = [str(sys.executable), "-I", "-B", str(object_probe), "--objects", *targets]
                    output = command(args)
                    assert "permissions verified" in output
                    # Also check the token before MXC. The Windows launcher
                    # verifies the very same SID before resuming the actor.
                    with launch_job(Path(sys.executable), args[1:], project,
                                    runtime.environment(home, actor_profile=identity.profile),
                                    identity=identity) as child:
                        pids.append(child.pid)
                        assert b"permissions verified" in child.stdout.readline(2048)
                print("alternate raw SID and MXC: credential process, existing/future threads and IPC denied",
                      flush=True)
                if broker is not None:
                    with socket.create_server(("127.0.0.1", 0)) as v4, socket.create_server(
                        ("::1", 0), family=socket.AF_INET6
                    ) as v6:
                        ports = v4.getsockname()[1], v6.getsockname()[1]
                        for address in network_destinations(*ports):
                            connect_to_canary(address)
                        args = [sys.executable, "-I", "-B", str(object_probe), "--network", *map(str, ports)]
                        with launch_job(Path(sys.executable), args[1:], project,
                                        runtime.environment(home, actor_profile=identity.profile),
                                        identity=identity) as child:
                            pids.append(child.pid)
                            raw = child.stdout.read(4096)
                            assert raw.count(b"network denied") == 3, raw
                            print(raw.decode().strip(), flush=True)
                        result = command([*args[:4], "--network-mxc", *args[5:]])
                        assert result.count("network denied") == 3, result
                        print("MXC descendant: " + result.strip(), flush=True)

            shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
            assert "P1-PowerShell-control" in command([str(shell), "-NoProfile", "-NonInteractive", "-Command",
                                                       "Write-Output P1-PowerShell-control"])
            print("alternate-MXC PowerShell passed", flush=True)
            command([sys.executable, "-I", "-B", "-c",
                     "from pathlib import Path; Path('verified.txt').write_text('MXC Python worked')"])
            assert (project / "verified.txt").read_text() == "MXC Python worked"
            git_command = [str(git), "-c", f"safe.directory={project.as_posix()}"]
            assert "?? verified.txt" in command([*git_command, "status", "--short"])
            print("alternate-MXC Python write and Git status passed", flush=True)
            if security_ui:
                patch_path = project / "p1-git-write.patch"
                patch_path.write_bytes(
                    b"diff --git a/verified.txt b/verified.txt\n"
                    b"--- a/verified.txt\n+++ b/verified.txt\n"
                    b"@@ -1 +1 @@\n-MXC Python worked\n\\ No newline at end of file\n"
                    b"+MXC Git worked\n\\ No newline at end of file\n"
                )
                command([*git_command, "apply", str(patch_path)])
                assert (project / "verified.txt").read_bytes() == b"MXC Git worked"
                command([*git_command, "apply", "--reverse", str(patch_path)])
                assert (project / "verified.txt").read_bytes() == b"MXC Python worked"
                print("alternate-MXC Git applied and reversed a working-tree write", flush=True)
                if broker is not None:
                    command([*git_command, "add", "--", "verified.txt"])
                    assert (project / ".git/index").is_file()
                    assert command([*git_command, "ls-files", "--", "verified.txt"]).strip() == "verified.txt"
                    command([*git_command, "update-index", "--force-remove", "--", "verified.txt"])
                    assert not command([*git_command, "ls-files", "--", "verified.txt"]).strip()
                    print("alternate-MXC Git added and withdrew an index entry", flush=True)

            check = (
                "import sys; from core.models_py.specs import parse_model_spec_file; "
                "from core.models_py.specs.validator import validate_model_spec_nonlinear; "
                "from core.scenarios.experiment_specs import parse_experiment_spec_file, validate_experiment_spec_model_bound; "
                "assert validate_model_spec_nonlinear(parse_model_spec_file(sys.argv[1])).ok; "
                "assert validate_experiment_spec_model_bound(parse_experiment_spec_file(sys.argv[2])).ok"
            )
            command([sys.executable, "-I", "-B", "-c", check, str(app / "models/models_py/simple_tmdd_hybrid.modelspec"),
                     str(app / "experiments/tutorial/specchap/03_dynamic_nonlinear_baseline.experimentspec")])
            output = command([sys.executable, "-I", "-B", str(app / "experiments/tutorial/fake_first/"
                             "external_experimentspec_single_run_demo.py")])
            assert "runner backend: fake-fmu" in output and "success: True" in output
            print("alternate-MXC nonlinear validation and fake-first FMU passed", flush=True)
            if workbench:
                from gui.pyxcybsim_workbench.services.installed_example_service import (
                    create_installed_example_working_copy,
                )

                working = create_installed_example_working_copy(project)
                script = copyfile(__file__, working.root / "p1_science_probe.py")
                acl = Path(os.environ["SystemRoot"]) / "System32/icacls.exe"
                args = [sys.executable, "-I", "-B", str(script), "--lti", str(working.sources.experiment),
                        str(private), str(private_profile), workbench_sid]
                try:
                    subprocess.run([str(acl), str(working.root), "/grant:r", f"*{sid}:(OI)(CI)RX", "/T", "/Q"],
                                   check=True, capture_output=True, timeout=20)
                    output = command(args, timeout=90)
                finally:
                    subprocess.run([str(acl), str(working.root), "/remove:g", f"*{sid}", "/T", "/Q"],
                                   check=True, capture_output=True, timeout=20)
                assert "Four editable LTI cases match" in output
                print(output.strip(), flush=True)
                denied = session.command(args)
                assert denied.exit_code != 0 and "Permission denied" in denied.stderr
                print(f"Editable LTI fixture ACL withdrawn; repeat command exit={denied.exit_code}", flush=True)

        if workbench:
            science = (working, (private, private_profile), science_sid or sid) if scientific_ui else None
            project_scope = None
            if broker is not None:
                for folder in (project, home):
                    subprocess.run([str(acl), str(folder), "/remove:g", f"*{sid}", "/Q"], check=True,
                                   capture_output=True, timeout=20)
                dependency = root / "dependency/readable.txt"
                excluded = root / "other-project/outside.txt"
                check_scope_aliases(project, dependency)
                project_scope = WindowsProjectScope(project, dependencies=(dependency,),
                                                    excluded=(private, private_profile, excluded,
                                                              project / "p1-private-config.txt"),
                                                    git_metadata=True)
            verify_recovery = None
            if project_scope is not None and passwords:
                verify_recovery = supervise_abandoned_grants(home, identity, passwords[0], port, egress)
            try:
                workbench_turn(runtime, identity, home, project, private, token, receipts, science=science,
                               active_stream=active_stream, project_scope=project_scope, broker_fault=egress == "v6",
                               scientific_identity=scientist, verify_recovery=verify_recovery)
            finally:
                if science is not None and project_scope is None:
                    subprocess.run([str(acl), str(working.root), "/remove:g", f"*{sid}", "/T", "/Q"],
                                   check=True, capture_output=True, timeout=20)
            if project_scope is not None:
                args = ["-I", "-B", __file__, "--scope-revoked",
                        *map(str, (project / "inside.txt", dependency, *project_scope.excluded))]
                for target in (identity, scientist):
                    with launch_job(Path(sys.executable), args, binary.parent,
                                    runtime.environment(home, actor_profile=target.profile), identity=target) as child:
                        pids.append(child.pid)
                        report = child.stdout.read(4096)
                    assert b"Revoked project and dependency" in report, report
                    print(f"{target.sid}: {report.decode().strip()}", flush=True)
                host_desktop = desktop_permissions()
                print("Workbench desktop control: " + json.dumps(host_desktop), flush=True)
                args = ["-I", "-B", __file__, "--desktop", host_desktop["desktop"]]
                for target in (identity, scientist):
                    with launch_job(Path(sys.executable), args, binary.parent,
                                    runtime.environment(home, actor_profile=target.profile), identity=target) as child:
                        pids.append(child.pid)
                        report = json.loads(child.stdout.read(4096))
                    print(f"{target.sid}: alternate desktop rights " + json.dumps(report), flush=True)
                    if (report["station"] == host_desktop["station"]
                            and (0 in report["open"].values() or 0 in report["station_open"].values())):
                        print("Shared station access remains an accepted residual of the ordinary profile", flush=True)

    total = 10 if security_ui else 9 if scientific_ui else 3 if workbench else 1
    if egress is not None:
        total += 12 if egress == "v4" else 8
    assert checked_rejection == (egress is not None)
    assert len(pids) == total, len(pids)
    # IPv6 also attempts a protected reopen after the broker has stopped.
    assert len(buffers) == len(pids) + (egress == "v6"), len(buffers)
    assert all(not any(value != "\0" for value in buffer) for buffer in buffers)
    for pid in pids:
        try:
            handle = _winapi.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        except OSError as error:
            assert error.winerror == 87
        else:
            try:
                assert _winapi.GetExitCodeProcess(handle) != 259  # STILL_ACTIVE
            finally:
                _winapi.CloseHandle(handle)
    print("alternate-job teardown passed", flush=True)
    private_profile.unlink()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--crash-grants"]:
        crash_with_project_grants(*sys.argv[2:])
        raise AssertionError("Expected the disposable credential host to exit abruptly")
    if sys.argv[1:2] == ["--lti"]:
        lti_parity(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5])
    elif sys.argv[1:2] == ["--objects"]:
        check_credential_objects(*sys.argv[2:])
    elif sys.argv[1:2] in (["--network"], ["--network-mxc"]):
        check_network(*sys.argv[2:], under_mxc=sys.argv[1] == "--network-mxc")
    elif sys.argv[1:2] in (["--scope-granted"], ["--scope-revoked"]):
        check_project_scope(*sys.argv[2:], granted=sys.argv[1] == "--scope-granted")
    elif sys.argv[1:2] == ["--desktop"]:
        print(json.dumps(desktop_permissions(sys.argv[2])), flush=True)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("root", type=Path)
        parser.add_argument("sid")
        parser.add_argument("--workbench", action="store_true")
        parser.add_argument("--scientific-ui", action="store_true")
        parser.add_argument("--security-ui", action="store_true")
        parser.add_argument("--egress", choices=("v4", "v6"))
        parser.add_argument("--password-pipe")
        parser.add_argument("--science-sid")
        arguments = parser.parse_args()
        run(arguments.root, arguments.sid, workbench=arguments.workbench or arguments.scientific_ui or arguments.security_ui,
            scientific_ui=arguments.scientific_ui or arguments.security_ui, security_ui=arguments.security_ui,
            egress=arguments.egress, password_pipe=arguments.password_pipe, science_sid=arguments.science_sid)

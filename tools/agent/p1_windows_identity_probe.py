"""Probe the alternate Codex launcher using synthetic fixtures in Windows Sandbox."""

import argparse
from contextlib import contextmanager
import ctypes as ct
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Event, Thread
from unittest.mock import patch

from core.llm._codex_frames import ProtocolError, ResponseError
from core.llm._siwc_windows import protect
from core.llm.codex_agent import WorkspaceGrant
from gui.pyxcybsim_workbench.services import codex_windows_process
from gui.pyxcybsim_workbench.services.codex_local_runtime import LocalCodexRuntime


@contextmanager
def synthetic_provider(token, receipts):
    class Responses(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            admitted = self.path == "/v1/responses" and self.headers.get("Authorization") == f"Bearer {token}"
            receipts.append(admitted and b"synthetic P1 launch check" in body)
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


def run(root, sid):
    import _winapi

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
    launch_job = codex_windows_process.launch_job

    def password():
        # Fixture provisioned and removed by the disposable guest bootstrap.
        buffer = ct.create_unicode_buffer((root / "guest-agent-password.txt").read_text().strip())
        buffers.append(buffer)
        return buffer

    @contextmanager
    def observe_launch(*args, **kwargs):
        with launch_job(*args, **kwargs) as child:
            pids.append(child.pid)
            yield child

    identity = codex_windows_process.WindowsLogon("P1Agent", sid, Path("C:/Users/P1Agent"), password)
    grant = WorkspaceGrant(project, writable=True)
    token = "fixture-p1-launch"
    authorized = Event()
    authorized.set()

    @contextmanager
    def departure():
        if not authorized.is_set():
            raise ProtocolError("synthetic_departure_revoked")
        yield

    with synthetic_provider(token, receipts) as port, patch.object(codex_windows_process, "launch_job", observe_launch):
        runtime = LocalCodexRuntime(binary, port)
        kernel = ct.WinDLL("kernel32", use_last_error=True)
        current = codex_windows_process._api(kernel, "GetCurrentProcess", ct.c_void_p)()
        workbench_sid = codex_windows_process._token_identity(kernel, current)
        try:
            with runtime.open_siwc_fixture(grant, None, home=home, token=token,
                                           protected_state=(private,), identity=replace(identity, sid=workbench_sid)):
                raise AssertionError("A same-user fixture must not start")
        except OSError as error:
            assert str(error) == "codex_logon_account_must_differ_from_workbench"
        assert not buffers and not pids

        with runtime.open_siwc_fixture(grant, None, home=home, token=token,
                                       protected_state=(private,), departure=departure, identity=identity) as session:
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

            command([sys.executable, "-I", "-B", "-c",
                     "from pathlib import Path; Path('verified.txt').write_text('MXC Python worked')"])
            assert (project / "verified.txt").read_text() == "MXC Python worked"
            git_command = [str(git), "-c", f"safe.directory={project.as_posix()}"]
            assert "?? verified.txt" in command([*git_command, "status", "--short"])
            print("alternate-MXC Python write and Git status passed", flush=True)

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

    assert len(pids) == 1
    try:
        handle = _winapi.OpenProcess(0x1000, False, pids[0])  # PROCESS_QUERY_LIMITED_INFORMATION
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("sid")
    arguments = parser.parse_args()
    run(arguments.root, arguments.sid)

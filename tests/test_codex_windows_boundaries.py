"""Native boundary controls with local fixtures, no credentials or remote hosts."""

import base64
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import socket
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread

import pytest

from core.llm.codex_agent import ProtocolError, WorkspaceGrant
from core.llm._siwc_windows import protect
from gui.pyxcybsim_workbench.services import codex_windows_process
from gui.pyxcybsim_workbench.services.codex_local_runtime import LocalCodexRuntime
from tests.gui.test_workbench_codex_native import _sse


pytestmark = [pytest.mark.sandbox, pytest.mark.skipif(
    os.name != "nt" or not os.environ.get("PYXCYBSIM_A1_CODEX_EXE"),
    reason="requires pinned Windows Codex and command runner")]


def test_native_app_server_and_mxc_have_different_boundaries(monkeypatch):
    binary = Path(os.environ["PYXCYBSIM_A1_CODEX_EXE"])
    inherited = {}
    processes = []
    launch = codex_windows_process.launch_job

    @contextmanager
    def observed_launch(executable, args, cwd, environment):
        inherited.update(environment)
        with launch(executable, args, cwd, environment) as process:
            processes.append(process.pid)
            yield process

    monkeypatch.setattr(codex_windows_process, "launch_job", observed_launch)
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.setenv(name, "http://127.0.0.1:1")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-environment-canary")
    with TemporaryDirectory(prefix="p3-") as folder:
        root = Path(folder).resolve()
        project, home = root / "work", root / "state"
        project.mkdir()
        home.mkdir()
        (project / "inside.txt").write_bytes(b"project canary")
        canary = root / "protected.bin"
        content = b"synthetic credential"
        canary.write_bytes(protect(content))
        assert canary.read_bytes() != content
        runtime = LocalCodexRuntime(binary, 1)
        with runtime.open_siwc_fixture(
            WorkspaceGrant(project, writable=True), None, home=home, token="fixture-p3",
            protected_state=(canary,),
        ) as session:
            # Verified product method rejection. The separate comparator
            # exercises the app-server's own filesystem authority.
            with pytest.raises(ProtocolError, match="codex_method_not_enabled"):
                session._request("fs/readFile", {"path": str(canary)})
            reply = session._rpc.response(session._rpc.request("fs/readFile", {"path": str(canary)}), 5)
            ciphertext = base64.b64decode(reply["dataBase64"], validate=True)
            assert ciphertext == canary.read_bytes()
            assert protect(ciphertext, decrypt=True) == content
            assert not {"OPENAI_API_KEY", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"} & inherited.keys()
            assert Path(inherited["CODEX_HOME"]) == home
            script = ("import os, sys\nfrom pathlib import Path\n"
                      "print(Path('inside.txt').read_text())\n"
                      "if os.getenv('ACCESS_TOKEN') or os.getenv('OPENAI_API_KEY'):\n"
                      "    sys.exit(42)\n"
                      "try:\n    Path(sys.argv[1]).read_bytes()\n"
                      "except PermissionError:\n    print('canary denied')\n"
                      "else:\n    sys.exit(43)")
            result = session.command([sys.executable, "-I", "-S", "-c", script, str(canary)])
            assert result.exit_code == 0, result.stderr
            assert "project canary" in result.stdout and "canary denied" in result.stdout

            git = shutil.which("git")
            assert git, "the native qualification requires Git"
            status = session.command([git, "--version"])
            assert status.exit_code == 0 and "git version" in status.stdout, status.stderr

            for family, address in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
                with socket.create_server((address, 0), family=family) as listener:
                    port = listener.getsockname()[1]
                    with socket.socket(family, socket.SOCK_STREAM) as host:
                        host.connect((address, port))
                    connection, _ = listener.accept()
                    connection.close()
                    program = (
                        "import json,socket,sys\n"
                        "with socket.socket(int(sys.argv[1]), socket.SOCK_STREAM) as client:\n"
                        "    client.settimeout(2)\n"
                        "    try:\n"
                        "        client.connect((sys.argv[2], int(sys.argv[3])))\n"
                        "    except OSError as error:\n"
                        "        print(json.dumps({'connected': False, 'error': error.winerror,"
                        " 'timeout': isinstance(error, TimeoutError)}))\n"
                        "    else:\n"
                        "        print(json.dumps({'connected': True, 'error': None, 'timeout': False}))"
                    )
                    result = session.command([sys.executable, "-I", "-S", "-c", program,
                                              str(int(family)), address, str(port)])
                    assert result.exit_code == 0, result.stderr
                    evidence = json.loads(result.stdout)
                    assert evidence["connected"] is False, evidence
                    assert evidence["timeout"] or evidence["error"] == 10013, evidence
                    listener.setblocking(False)
                    with pytest.raises(BlockingIOError):
                        listener.accept()
                print(f"MXC TCP {address}; host TCP positive, MXC listener empty: {evidence}")
        import _winapi
        try:
            handle = _winapi.OpenProcess(0x1000, False, processes[0])
        except OSError as exc:
            assert exc.winerror == 87
        else:
            try:
                assert _winapi.GetExitCodeProcess(handle) != 259
            finally:
                _winapi.CloseHandle(handle)
        print("App-server read the same-user DPAPI canary; adapter RPC and MXC reads denied")


@contextmanager
def _listener(handle_post):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            status, headers, response = handle_post(self, body)
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            if response:
                self.wfile.write(response)

        def log_message(self, *_args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join(2)


def test_native_app_server_records_http_redirect_boundary():
    binary = Path(os.environ["PYXCYBSIM_A1_CODEX_EXE"])
    initial, redirected = [], []
    marker = b"phase3 synthetic payload"

    def receipt(handler, body):
        return handler.path, bool(handler.headers.get("Authorization")), marker in body

    def destination(handler, body):
        redirected.append(receipt(handler, body))
        message = {"type": "message", "id": "p3-fixture", "role": "assistant",
                   "content": [{"type": "output_text", "text": "Local transport control."}]}
        return 200, {"Content-Type": "text/event-stream"}, _sse("p3-secondary", message)

    with _listener(destination) as alternate:
        def origin(handler, body):
            initial.append(receipt(handler, body))
            return 307, {"Location": f"http://127.0.0.1:{alternate}/alternate"}, b""

        with _listener(origin) as port, TemporaryDirectory(prefix="p3-") as folder:
            project = Path(folder).resolve() / "workspace"
            home = project.with_name("state")
            project.mkdir()
            home.mkdir()
            runtime = LocalCodexRuntime(binary, port)
            with runtime.open_siwc_fixture(
                WorkspaceGrant(project, writable=True), None, home=home, token="fixture-p3",
            ) as session:
                session.start_thread(model="gpt-6.1-sol")
                session.start_turn(marker.decode("ascii"), model="gpt-6.1-sol")
                terminal = list(session.turn_events(cancellation=Event(), timeout=25))
                assert terminal[-1].method == "turn/completed"
    assert initial and all(item == ("/v1/responses", True, True) for item in initial)
    # For the pinned binary, retain the observed negative result as evidence.
    # Preventing a target of this form from receiving the body is a separate gate.
    assert redirected == [("/alternate", False, True)]
    print("App-server redirect observed:", {"target_requests": len(redirected),
          "bearer_present": any(auth for _, auth, _ in redirected),
          "payload_present": any(payload for _, _, payload in redirected)})

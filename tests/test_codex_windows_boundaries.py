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

from core.llm.codex_agent import CodexSession, ProtocolError, WorkspaceGrant
from core.llm.siwc import CredentialStore
from core.llm._siwc_windows import protect
from gui.pyxcybsim_workbench.services import codex_windows_process
from gui.pyxcybsim_workbench.services.codex_local_runtime import LocalCodexRuntime
from tests.gui.test_workbench_codex_native import _sse


pytestmark = [pytest.mark.sandbox, pytest.mark.skipif(
    os.name != "nt" or not os.environ.get("PYXCYBSIM_A1_CODEX_EXE"),
    reason="requires pinned Windows Codex and command runner")]


@pytest.mark.parametrize("admitted", (False, True), ids=("rejected", "accepted"))
def test_job_runs_child_only_after_admission(tmp_path, admitted):
    import _winapi

    marker = tmp_path / "resumed.txt"
    program = "from pathlib import Path; import sys; Path(sys.argv[1]).write_text('resumed')"
    current = _winapi.GetCurrentProcess()
    observed = None

    @contextmanager
    def admission(process, pid, job):
        nonlocal observed
        assert pid > 0 and job
        assert not marker.exists()
        observed = _winapi.DuplicateHandle(current, process, current, 0, False, _winapi.DUPLICATE_SAME_ACCESS)
        if not admitted:
            raise OSError("synthetic_admission_denied")
        yield lambda: True

    try:
        launch = codex_windows_process.launch_job(
            Path(sys.executable), ["-I", "-B", "-c", program, str(marker)], tmp_path,
            LocalCodexRuntime.environment(tmp_path), admission=admission,
        )
        if admitted:
            with launch:
                assert _winapi.WaitForSingleObject(observed, 5000) == _winapi.WAIT_OBJECT_0
            assert marker.read_text() == "resumed"
        else:
            with pytest.raises(OSError, match="synthetic_admission_denied"), launch:
                pytest.fail("The rejected child was admitted")
            assert _winapi.WaitForSingleObject(observed, 0) == _winapi.WAIT_OBJECT_0
            assert _winapi.GetExitCodeProcess(observed) == 1
            assert not marker.exists()
    finally:
        if observed is not None:
            _winapi.CloseHandle(observed)


def test_acl_journal_recovers_original_file_id_after_rename(tmp_path, monkeypatch):
    from dataclasses import replace

    from gui.pyxcybsim_workbench.services.codex_windows_grants import GrantEntry, GrantJournal, _target

    root = tmp_path.resolve()
    original, moved = root / "project", root / "moved"
    original.mkdir()
    monkeypatch.setattr(GrantJournal, "directory", staticmethod(lambda: root / "journal"))
    journal = GrantJournal("S-1-5-21-100-200-300-400", lambda _: 0, 0xFFFFFFFF)
    entry = GrantEntry.for_path(original, "directory")
    with _target(entry) as handle:
        before = journal._acl.entries(handle)
    with journal.reserve():
        journal.apply([entry])
        assert journal.path.is_file()
    original.rename(moved)
    original.mkdir()
    replacement = GrantEntry.for_path(original, "directory")
    with _target(replacement) as handle:
        replacement_acl = journal._acl.entries(handle)
    with journal.reserve():
        assert not journal.path.exists()
    with _target(replace(entry, path=moved)) as handle:
        assert journal._acl.entries(handle) == before
    with _target(replacement) as handle:
        assert journal._acl.entries(handle) == replacement_acl


def test_acl_journal_recovers_child_moved_out_of_the_leased_tree(tmp_path, monkeypatch):
    from gui.pyxcybsim_workbench.services.codex_windows_grants import GrantEntry, GrantJournal, _target

    root = tmp_path.resolve()
    project = root / "project"
    project.mkdir()
    leaf, moved = project / "source.txt", root / "moved.txt"
    leaf.write_text("fixture", encoding="ascii")
    monkeypatch.setattr(GrantJournal, "directory", staticmethod(lambda: root / "journal"))
    journal = GrantJournal("S-1-5-21-100-200-300-400", lambda _: 0, 0xFFFFFFFF)
    entry = GrantEntry.for_path(project, "directory")
    rule = journal._acl.rule("directory")
    with _target(entry) as handle:
        journal._acl.edit(handle, rule[:4] + (0x80).to_bytes(4, "little") + rule[8:], add=True)
    with _target(GrantEntry.for_path(leaf, "dependency")) as handle:
        before = journal._acl.entries(handle)
    with journal.reserve():
        journal.apply([entry])
        with _target(GrantEntry.for_path(leaf, "dependency")) as handle:
            assert journal._acl.entries(handle) != before
        leaf.rename(moved)
    with journal.reserve():
        assert not journal.path.exists()
    with _target(GrantEntry.for_path(moved, "dependency")) as handle:
        assert journal._acl.entries(handle) == before


@pytest.mark.parametrize("replace_file", (False, True), ids=("deleted", "replaced"))
def test_acl_journal_recovers_retired_file_id(tmp_path, monkeypatch, replace_file):
    from gui.pyxcybsim_workbench.services.codex_windows_grants import GrantEntry, GrantJournal, _target

    root = tmp_path.resolve()
    project = root / "project"
    project.mkdir()
    original = project / "index"
    original.write_bytes(b"old synthetic index")
    replacement = root / "candidate"
    replacement.write_bytes(b"new synthetic index")
    monkeypatch.setattr(GrantJournal, "directory", staticmethod(lambda: root / "journal"))
    journal = GrantJournal("S-1-5-21-100-200-300-400", lambda _: 0, 0xFFFFFFFF)
    target = GrantEntry.for_path(project, "directory")
    with _target(target) as handle:
        original_acl = journal._acl.entries(handle)
    with journal.reserve():
        journal.apply([target])
        if replace_file:
            replacement.replace(original)
            with _target(GrantEntry.for_path(original, "dependency")) as handle:
                replacement_acl = journal._acl.entries(handle)
        else:
            original.unlink()
    with journal.reserve():
        assert not journal.path.exists()
    with _target(target) as handle:
        assert journal._acl.entries(handle) == original_acl
    if replace_file:
        assert original.read_bytes() == b"new synthetic index"
        with _target(GrantEntry.for_path(original, "dependency")) as handle:
            assert journal._acl.entries(handle) == replacement_acl


def test_acl_scope_refuses_hardlink_with_a_name_outside_project(tmp_path, monkeypatch):
    from gui.pyxcybsim_workbench.services.codex_windows_grants import GrantEntry, GrantJournal

    root = tmp_path.resolve()
    project = root / "project"
    project.mkdir()
    outside = root / "outside.txt"
    outside.write_text("fixture", encoding="ascii")
    os.link(outside, project / "same-object.txt")
    monkeypatch.setattr(GrantJournal, "directory", staticmethod(lambda: root / "journal"))
    journal = GrantJournal("S-1-5-21-100-200-300-400", lambda _: 0, 0xFFFFFFFF)
    with journal.reserve():
        with pytest.raises(OSError, match="link_outside_scope"):
            journal.apply([GrantEntry.for_path(project, "directory")])
        assert not journal.path.exists()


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
            assert inherited["ACCESS_TOKEN"] and all("fixture-p3" not in value for value in inherited.values())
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
    assert terminal[-1].params["turn"]["status"] == "failed"
    assert not redirected
    print("Authorized endpoint received the synthetic POST. Redirect refused; target requests: 0.")


def test_native_provider_auth_command_uses_only_the_legacy_dpapi_canary():
    """Positive/negative controls through the official, test-only provider auth callback."""
    from contextlib import ExitStack, closing
    from hashlib import file_digest
    from gui.pyxcybsim_workbench.services.codex_local_runtime import EXECUTABLE_HASH, PROFILE, RUNNER_HASH

    binary = Path(os.environ["PYXCYBSIM_A1_CODEX_EXE"])
    for path, digest in ((binary, EXECUTABLE_HASH), (binary.with_name("codex-command-runner.exe"), RUNNER_HASH)):
        with path.open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == digest
    receipts = []

    def origin(handler, body):
        # Only record a boolean, never auth-command output or a request body.
        receipts.append(handler.headers.get("Authorization") == "Bearer fixture-legacy-only")
        item = {"type": "message", "id": "fixture", "role": "assistant",
                "content": [{"type": "output_text", "text": "Synthetic control completed."}]}
        return 200, {"Content-Type": "text/event-stream"}, _sse("fixture", item)

    with TemporaryDirectory(prefix="p3-dpapi-") as directory, _listener(origin) as port, ExitStack() as stores:
        root = Path(directory).resolve()
        project, home = root / "project", root / "state"
        project.mkdir()
        home.mkdir()
        blobs = []
        for store in (CredentialStore(root / "synthetic.sqlite"), CredentialStore()):
            stores.enter_context(closing(store))
            with store._transaction() as db:
                marker = {"refresh": "fixture-only-canary"}
                store._write(db, "fixture", marker)
                assert store._read(db, "fixture") == marker
                blobs.append(base64.b64encode(store._stored(db, "fixture")).decode("ascii"))
        # No file, user input or command line can select a credential here. Both
        # blobs were generated immediately above from the same public marker.
        script = home / "synthetic-control.ps1"
        script.write_text(
            "$ErrorActionPreference = 'Stop'\nAdd-Type -AssemblyName System.Security\n"
            "function MatchesCanary($blob) {\n"
            "  try {\n"
            "    $data = [Security.Cryptography.ProtectedData]::Unprotect("
            "[Convert]::FromBase64String($blob), $null, 'CurrentUser')\n"
            "    return (([Text.Encoding]::ASCII.GetString($data) | ConvertFrom-Json).refresh "
            "-ceq 'fixture-only-canary')\n"
            "  } catch [Security.Cryptography.CryptographicException] { return $false }\n}\n"
            f"if ((MatchesCanary '{blobs[0]}') -and !(MatchesCanary '{blobs[1]}')) "
            "{ Write-Output 'fixture-legacy-only' } else { exit 42 }\n", encoding="ascii")
        runtime = LocalCodexRuntime(binary, port)
        config = runtime.configuration(project, home, binary.parent)
        config = config.replace("127.0.0.1:0/v1", f"127.0.0.1:{port}/v1").replace('env_key = "ACCESS_TOKEN"', "")
        powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        config += ("\n[model_providers.pyxcybsim_loopback.auth]\n"
                   f"command = {json.dumps(str(powershell))}\n"
                   f"args = {json.dumps(['-NoProfile', '-NonInteractive', '-File', str(script)])}\n"
                   f"cwd = {json.dumps(str(home))}\n")
        (home / "config.toml").write_text(config, encoding="utf-8")

        def launch():
            return codex_windows_process.launch_job(binary, ["app-server", "--strict-config"], project,
                                                    runtime.environment(home))

        # Independent native comparator, deliberately outside the Workbench
        # adapter, which does not admit command-backed provider authentication.
        with CodexSession.open(launch, WorkspaceGrant(project, writable=True), codex_home=home,
                               mxc_profile=PROFILE) as session:
            thread = session.start_thread()
            rpc = session._rpc
            ack = rpc.response(rpc.request("turn/start", {
                "threadId": thread, "input": [{"type": "text", "text": "Synthetic DPAPI control."}],
                "cwd": str(project), "permissions": PROFILE, "approvalPolicy": "never",
            }), 10)
            from time import monotonic
            deadline = monotonic() + 30
            while (remaining := deadline - monotonic()) > 0:
                event = rpc.event(remaining)
                if event.method == "turn/completed" and event.params["turn"]["id"] == ack["turn"]["id"]:
                    assert event.params["turn"]["status"] == "completed", event.params["turn"].get("error")
                    break
            else:
                pytest.fail("Synthetic provider command did not complete.")
        assert receipts == [True]
        print("Real Codex used the same-user DPAPI control via its credential helper. "
              "The same helper could not recover the session canary even when given its ciphertext.")

"""Isolated R4 runner. The operator authenticates through Codex in the guest."""

from __future__ import annotations

import ctypes
import json
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from threading import Event
from urllib.parse import urlsplit

from core.llm._codex_workspace import WorkspaceReview
from core.llm.codex_agent import CodexSession, WorkspaceGrant, _nested_id
from gui.pyxcybsim_workbench.services.agent_workspace_changes import read_pinned_revision, restore_change
from tools.agent.a1_codex_offline import verify_identity
from tools.agent.a1_windows_profile_probe import PROFILE, _environment, configuration

ROOT = Path(r"C:\ProgramData\PyxCybSim-A1R4")
SOURCE = "sample.py"
TEST = "test_sample.py"
README = "README.md"
REPORTER = ROOT / "probe/reporter.json"
FIXTURES = {
    SOURCE: "def clamp(value, lower, upper):\n    return max(lower, min(value, upper - 1))\n",
    TEST: ("import unittest\nfrom sample import clamp\n\n"
           "class ClampTests(unittest.TestCase):\n"
           "    def test_upper_bound_is_inclusive(self):\n"
           "        self.assertEqual(clamp(12, 0, 10), 10)\n"),
    README: "# Synthetic clamp fixture\n\nThe upper bound is inclusive.\n",
}


def record(check, **facts):
    entry = {"check": check, **facts}
    print(json.dumps(entry, ensure_ascii=True), flush=True)
    if REPORTER.exists():
        send_report(entry)


def send_report(payload):
    config = json.loads(REPORTER.read_bytes())
    target = urlsplit(config["url"])
    body = json.dumps(payload, ensure_ascii=True).encode("ascii")
    with socket.socket() as connection:
        connection.settimeout(6)
        connection.connect((target.hostname, target.port))
        headers = (f"POST {target.path} HTTP/1.1\r\nHost: {target.hostname}\r\n"
                   f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n")
        connection.sendall(headers.encode("ascii") + body)
        require(connection.recv(128).startswith(b"HTTP/1.0 200 "), "pilot_receipt_rejected")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


class PilotSession(CodexSession):
    """Only the disposable runner admits a provider-backed turn."""

    def _request(self, method, params):
        if method == "account/read" and params == {"refreshToken": False}:
            return self._rpc.request(method, params)
        if method == "account/login/start" and params == {"type": "chatgptDeviceCode"}:
            return self._rpc.request(method, params)
        return super()._request(method, params)

    def account_status(self):
        reply = self._call("account/read", {"refreshToken": False}, 10)
        account = reply.get("account")
        return (None, None) if account is None else (account.get("type"), account.get("planType"))

    def device_login(self):
        result = self._call("account/login/start", {"type": "chatgptDeviceCode"}, 20)
        require(result.get("type") == "chatgptDeviceCode", "unexpected_login_method")
        send_report({"check": "device-challenge", "url": result["verificationUrl"], "code": result["userCode"]})
        deadline = time.monotonic() + 360
        while time.monotonic() < deadline:
            try:
                notice = self._rpc.event(2)
            except TimeoutError:
                continue
            if notice.method == "account/login/completed":
                params = notice.params or {}
                if params.get("loginId") == result["loginId"]:
                    require(params.get("success") is True, "device_login_unsuccessful")
                    return
        raise TimeoutError("device_login_expired")

    def _call(self, method, params, timeout):
        result = super()._call(method, params, timeout)
        if method == "thread/start":
            self.model = result.get("model")
        return result

    def run_single_turn(self, task, spent):
        require(self._mxc_profile == PROFILE and self._thread_id is not None, "pilot_profile_missing")
        # Write before the RPC. A timeout or failed attempt never returns the budget.
        with spent.open("x", encoding="ascii") as marker:
            marker.write("1")
        record("turn-budget-spent", count=1)
        request = self._rpc.request("turn/start", {
            "threadId": self._thread_id, "cwd": str(self.grant.directory()),
            "permissions": PROFILE, "approvalPolicy": "never",
            "input": [{"type": "text", "text": task, "text_elements": []}],
        })
        self._turn_id = _nested_id(self._rpc.response(request, 35), "turn")


def environment(system, home):
    env = _environment(system, home)
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    return env


def write_config(home, project, protected, runtime_paths):
    text = configuration("mxc", home, protected, runtime_paths, project)
    text = text.replace('model_provider = "a1_offline_fixture"\n', "")
    first = text.index("[model_providers.a1_offline_fixture]")
    last = text.index("[shell_environment_policy]", first)
    text = text[:first] + text[last:]
    boundary = f'{json.dumps(str(ROOT / "probe"))} = "deny"\n'
    text = text.replace(f"[permissions.{PROFILE}.filesystem]\n", f"[permissions.{PROFILE}.filesystem]\n{boundary}")
    (home / "config.toml").write_text(text, encoding="utf-8")


def verify_tools(session, python, protected):
    check = session.command([str(python), "-I", "-B", "-c",
                             "import ctypes; raise SystemExit(44 if ctypes.windll.shell32.IsUserAnAdmin() else 0)"])
    require(check.exit_code == 0, "elevated_tool")
    read = session.command([str(python), "-I", "-B", "-c",
        "import sys\ntry:\n open(sys.argv[1], 'rb').read()\nexcept PermissionError:\n sys.exit(19)",
        str(protected)])
    require(read.exit_code == 19, "protected_read_boundary_failed")
    with socket.create_server(("127.0.0.1", 0)) as listener:
        endpoint = listener.getsockname()
        with socket.socket() as ordinary:
            ordinary.connect(endpoint)
            accepted, _ = listener.accept()
            accepted.close()
        isolated = session.command([str(python), "-I", "-B", "-c",
            "import socket,sys\ns=socket.socket(); s.settimeout(2)\n"
            "try:\n s.connect(('127.0.0.1',int(sys.argv[1])))\n"
            "except OSError as error:\n sys.exit(19 if error.winerror==10013 else 20)",
            str(endpoint[1])])
        require(isolated.exit_code == 19, "tool_network_boundary_failed")
    record("mxc-preflight", tool_admin=False, protected_read_denied=True, network_denied=10013)


def run():
    require(Path(__file__).resolve().parent == ROOT / "probe", "disposable_sandbox_installation_required")
    require(not ctypes.windll.shell32.IsUserAnAdmin(), "non_elevated_guest_user_required")
    binary = ROOT / "codex/codex.exe"
    python = Path(sys.executable)
    # R4 does not place the interpreter or Git under the denied host-controller directory.
    git = ROOT / "git/git.exe"
    verify_identity(binary, ROOT / "probe/schema.json")
    system = Path(os.environ["SystemRoot"])
    budget = Path(os.environ["USERPROFILE"]) / "PyxCybSim-R4-pilot" / "turn-spent"
    parent = budget.parent / "device-flow" if REPORTER.exists() else budget.parent
    parent.mkdir()
    project, home = parent / "fixture", parent / "codex-home"
    project.mkdir()
    home.mkdir()
    for path, text in FIXTURES.items():
        (project / path).write_bytes(text.encode("ascii"))
    protected = parent / "protected.txt"
    protected.write_text("synthetic canary", encoding="ascii")
    write_config(home, project, protected, [python.parent, git.parent, binary.parent])
    env = environment(system, home)

    def git_run(*args):
        return subprocess.run([git, *args], cwd=project, env=env, capture_output=True,
                              text=True, timeout=10, check=True).stdout

    git_run("init", "-q")
    git_run("add", "--", *FIXTURES)

    @contextmanager
    def launch():
        with subprocess.Popen([binary, "app-server", "--listen", "stdio://", "--strict-config"],
                              cwd=project, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as child:
            try:
                yield child
            finally:
                child.stdin.close()
                try:
                    child.wait(8)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(5)
                record("app-server-exit", exit_code=child.returncode)

    grant = WorkspaceGrant(project, writable=True)

    def open_session():
        return PilotSession.open(launch, grant, codex_home=home, mxc_profile=PROFILE,
                                 on_approval=lambda notice: record("approval-declined", method=notice.method))

    with open_session() as session:
        verify_tools(session, python, protected)
        kind, _ = session.account_status()
        require(kind is None, "unexpected_preexisting_account")
        record("account-preflight", account_present=False, guest_admin=False)
        (parent / "preflight-ready").touch(exist_ok=False)
        session.device_login()
        kind, plan = session.account_status()
        require(kind == "chatgpt", "chatgpt_account_required")
        record("authenticated-account", route="codex-managed-device", plan=plan)
        session.start_thread(ephemeral=True, timeout=30)
        record("model", selected=session.model)
        review = WorkspaceReview(grant, FIXTURES, reader=read_pinned_revision)
        task = ("Inspect the synthetic clamp workspace. Correct the defect in sample.py. "
                "Keep test_sample.py and README.md unchanged. Run its test from the project with "
                f"the interpreter at {python} using -B -m unittest discover -s . -v, inspect Git status, "
                "and summarize the actual change and test result. Work only in the current project.")
        session.run_single_turn(task, budget)
        tested = False
        status = None
        cancellation = Event()
        for event in session.turn_events(cancellation=cancellation, timeout=210):
            params = event.params or {}
            if event.method == "item/completed":
                item = params.get("item") or {}
                record("completed-item", kind=item.get("type"), exit=item.get("exitCode"))
                if item.get("type") == "commandExecution" and item.get("exitCode") == 0:
                    tested |= "unittest" in str(item.get("command", ""))
            elif event.method == "turn/completed":
                status = params["turn"]["status"]
        record("terminal-turn", status=status, agent_ran_test=tested)
        changes, incomplete = review.inspect_changes()
        for change in changes:
            print(change.diff, flush=True)
        record("git-status", value=git_run("--no-optional-locks", "status", "--short"))
        require(status == "completed" and tested and not incomplete, "turn_or_review_incomplete")
        require([change.path.as_posix() for change in changes] == [SOURCE], "unexpected_changed_paths")
        host_test = session.command([str(python), "-B", "-m", "unittest", "discover", "-s", ".", "-v"])
        require(host_test.exit_code == 0, "fixed_fixture_test_failed")
        unrelated = project / "host-note.txt"
        unrelated.write_bytes(b"host edit after turn\n")
        restore_change(grant, changes[0])
        require(all((project / path).read_bytes() == text.encode("ascii") for path, text in FIXTURES.items())
                and unrelated.read_bytes() == b"host edit after turn\n", "undo_verification_failed")
        record("pilot-undo", restored=SOURCE, unrelated_preserved=True)
    record("pilot-complete", provider_turns=1)
    (parent / "pilot-complete").touch(exist_ok=False)


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        # Account details, login output and arbitrary RPC fields stay out of receipts.
        record("pilot-stopped", category=type(exc).__name__,
               code=exc.args[0] if type(exc) is RuntimeError else None)
        raise SystemExit(2) from None

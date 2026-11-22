"""Isolated R4 runner. The operator authenticates through Codex in the guest."""

from __future__ import annotations

import ctypes
import json
import os
import re
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from hashlib import file_digest
from pathlib import Path
from threading import Event
from urllib.parse import urlsplit

from core.llm._codex_workspace import WorkspaceReview
from core.llm._codex_frames import ProtocolError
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
TEST_ARGS = ["-B", "-m", "unittest", "discover", "-s", ".", "-v"]
EXPECTED_SOURCE = FIXTURES[SOURCE].replace("upper - 1", "upper")
PILOT_MODEL = "gpt-6.2-sol"
CODE_MODE_HOST_SHA256 = "04d0d08f2001b8a2cb6f08a3872fc51d15373303817972f35e21177dbed44d08"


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
        if method == "environment/info" and params == {"environmentId": "local"}:
            return self._rpc.request(method, params)
        if method == "account/read" and params == {"refreshToken": False}:
            return self._rpc.request(method, params)
        if method == "account/login/start" and params == {"type": "chatgptDeviceCode"}:
            return self._rpc.request(method, params)
        if method == "model/list" and params == {"limit": 100, "includeHidden": False}:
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
        deadline = time.monotonic() + 540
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

    def _thread_params(self, instructions):
        return {**super()._thread_params(instructions), "environments": self._local_environment()}

    def select_pilot_model(self):
        result = self._call("model/list", {"limit": 100, "includeHidden": False}, 25)
        models = result.get("data") or []
        matched = any(entry.get("model") == PILOT_MODEL and entry.get("hidden") is False
                      for entry in models)
        record("pilot-model-availability", model=PILOT_MODEL, available=matched)
        require(matched, "tool_qualified_model_unavailable")
        self._pilot_model = PILOT_MODEL

    def _local_environment(self):
        return [{"environmentId": "local", "cwd": str(self.grant.directory())}]

    def _call(self, method, params, timeout):
        if method == "thread/start" and (selected := getattr(self, "_pilot_model", None)) is not None:
            params = {**params, "model": selected, "allowProviderModelFallback": False}
        result = super()._call(method, params, timeout)
        if method == "thread/start":
            self.model = result.get("model")
            require(bool(self.model), "pilot_model_missing")
        return result

    def run_single_turn(self, task, spent):
        require(self._mxc_profile == PROFILE and self._thread_id is not None, "pilot_profile_missing")
        require(self.model == PILOT_MODEL, "tool_qualified_model_mismatch")
        # Write before the RPC. A timeout or failed attempt never returns the budget.
        with spent.open("x", encoding="ascii") as marker:
            marker.write("1")
        record("turn-budget-spent", count=1)
        request = self._rpc.request("turn/start", {
            "threadId": self._thread_id, "cwd": str(self.grant.directory()),
            "permissions": PROFILE, "approvalPolicy": "never",
            "environments": self._local_environment(),
            "model": self.model,
            "input": [{"type": "text", "text": task, "text_elements": []}],
        })
        self._turn_id = _nested_id(self._rpc.response(request, 35), "turn")


def environment(system, home, shell, code_mode_host):
    env = _environment(system, home)
    env["PATH"] = os.pathsep.join((str(shell.parent), env["PATH"]))
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    env["CODEX_CODE_MODE_HOST_PATH"] = str(code_mode_host)
    return env


def write_config(home, project, protected, runtime_paths):
    text = configuration("mxc", home, protected, runtime_paths, project)
    text = text.replace('model_provider = "a1_offline_fixture"\n', "")
    first = text.index("[model_providers.a1_offline_fixture]")
    last = text.index("[shell_environment_policy]", first)
    text = text[:first] + text[last:]
    text = "allow_login_shell = false\n" + text
    text += "\n[features]\nshell_tool = true\ncode_mode_host = true\ncode_mode_only = true\n"
    boundary = f'{json.dumps(str(ROOT / "probe"))} = "deny"\n'
    text = text.replace(f"[permissions.{PROFILE}.filesystem]\n", f"[permissions.{PROFILE}.filesystem]\n{boundary}")
    (home / "config.toml").write_text(text, encoding="utf-8")


def ps_arg(path):
    return "'" + str(path).replace("'", "''") + "'"


def verify_tools(session, shell, python, git, protected):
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
    metadata = session._call("environment/info", {"environmentId": "local"}, 35)
    observed_shell = metadata.get("shell") or {}
    require(observed_shell.get("name") == "powershell"
            and Path(observed_shell.get("path", "")).resolve() == shell.resolve(),
            "local_tool_shell_unavailable")
    tools = session.command([str(shell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
                             f"& {ps_arg(git)} status --short; exit $LASTEXITCODE"])
    require(tools.exit_code == 0 and "A  sample.py" in tools.stdout, "shell_git_preflight_failed")
    baseline = session.command([str(shell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
                                f"& {ps_arg(python)} {' '.join(TEST_ARGS)}; exit $LASTEXITCODE"])
    require(baseline.exit_code == 1 and "9 != 10" in baseline.stderr, "baseline_fixture_not_reproduced")
    record("mxc-preflight", tool_admin=False, protected_read_denied=True, network_denied=10013,
           local_shell="powershell", git_exit=tools.exit_code, baseline_test_exit=baseline.exit_code)


def command_facts(item):
    command = item.get("command")
    output = item.get("aggregatedOutput")
    if not isinstance(command, str):
        return False, False, False
    test = "unittest" in command and "discover" in command
    git_status = bool(re.search(r"\bgit(?:\.exe)?\b.*\bstatus\b", command, re.I | re.S))
    test_passed = test and isinstance(output, str) and "test_upper_bound_is_inclusive" in output and bool(
        re.search(r"(?m)^OK\s*$", output))
    return test, git_status, test_passed


def run():
    require(Path(__file__).resolve().parent == ROOT / "probe", "disposable_sandbox_installation_required")
    require(not ctypes.windll.shell32.IsUserAnAdmin(), "non_elevated_guest_user_required")
    binary = ROOT / "codex/codex.exe"
    code_mode_host = binary.with_name("codex-code-mode-host.exe")
    python = Path(sys.executable)
    # R4 does not place the interpreter or Git under the denied host-controller directory.
    git = ROOT / "git/git.exe"
    verify_identity(binary, ROOT / "probe/schema.json")
    with code_mode_host.open("rb") as stream:
        require(file_digest(stream, "sha256").hexdigest() == CODE_MODE_HOST_SHA256,
                "code_mode_host_identity_mismatch")
    record("code-mode-host-identity", sha256=CODE_MODE_HOST_SHA256)
    system = Path(os.environ["SystemRoot"])
    shell = system / "System32/WindowsPowerShell/v1.0/powershell.exe"
    budget = Path(os.environ["USERPROFILE"]) / "PyxCybSim-R4-pilot" / "turn-spent"
    parent = budget.parent / "device-flow" if REPORTER.exists() else budget.parent
    if REPORTER.exists():
        budget.parent.mkdir(exist_ok=True)
    parent.mkdir()
    project, home = parent / "fixture", parent / "codex-home"
    project.mkdir()
    home.mkdir()
    for path, text in FIXTURES.items():
        (project / path).write_bytes(text.encode("ascii"))
    protected = parent / "protected.txt"
    protected.write_text("synthetic canary", encoding="ascii")
    write_config(home, project, protected, [python.parent, git.parent, binary.parent])
    env = environment(system, home, shell, code_mode_host)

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
        verify_tools(session, shell, python, git, protected)
        kind, _ = session.account_status()
        require(kind is None, "unexpected_preexisting_account")
        record("account-preflight", account_present=False, guest_admin=False)
        (parent / "preflight-ready").touch(exist_ok=False)
        session.device_login()
        kind, plan = session.account_status()
        require(kind == "chatgpt", "chatgpt_account_required")
        record("authenticated-account", route="codex-managed-device", plan=plan)
        session.select_pilot_model()
        session.start_thread(ephemeral=True, timeout=30)
        record("model", selected=session.model)
        review = WorkspaceReview(grant, FIXTURES, reader=read_pinned_revision)
        task = ("Use the local shell tool now to read sample.py and test_sample.py in this synthetic Git project. "
                "Correct the inclusive upper-bound defect in sample.py. Keep test_sample.py and README.md unchanged. "
                "The shell is Windows PowerShell. From the current project, run these actual commands:\n"
                f"& {ps_arg(python)} {' '.join(TEST_ARGS)}\n"
                f"& {ps_arg(git)} status --short\n"
                "Then summarize the actual change and test result. A suggested patch or example command does not "
                "complete this task. Work only in the current project.")
        session.run_single_turn(task, budget)
        tested = False
        git_inspected = False
        status = None
        cancellation = Event()
        for event in session.turn_events(cancellation=cancellation, timeout=210):
            params = event.params or {}
            if event.method == "item/started":
                kind = (params.get("item") or {}).get("type")
                if kind in {"commandExecution", "fileChange"}:
                    record("started-tool-item", kind=kind)
            elif event.method == "item/completed":
                item = params.get("item") or {}
                kind = item.get("type")
                exit_code = item.get("exitCode")
                test, git_status, test_passed = command_facts(item) if kind == "commandExecution" else (
                    False, False, False)
                record("completed-item", kind=kind, exit=exit_code,
                       git_status=git_status, unit_test=test, unit_test_passed=test_passed,
                       item_status=item.get("status"))
                tested |= test_passed and exit_code == 0
                git_inspected |= git_status and exit_code == 0
                if kind == "agentMessage" and isinstance(item.get("text"), str):
                    message = item["text"].casefold().replace("’", "'")
                    unavailable = bool(re.search(
                        r"(?:without access|do not have access|don't have access|no access|no available)"
                        r".{0,80}(?:shell|terminal|workspace|tool)", message, re.S))
                    record("agent-message-summary", mentions_unavailable_tool=unavailable)
            elif event.method == "turn/completed":
                status = params["turn"]["status"]
                if params["turn"].get("error") is not None:
                    record("terminal-turn-error", present=True)
        record("terminal-turn", status=status, agent_ran_test=tested, agent_inspected_git=git_inspected)
        changes, incomplete = review.inspect_changes()
        record("review", files=len(changes), incomplete=bool(incomplete))
        record("git-status", value=git_run("--no-optional-locks", "status", "--short"))
        require(status == "completed" and tested and git_inspected and not incomplete,
                "turn_or_review_incomplete")
        require([change.path.as_posix() for change in changes] == [SOURCE], "unexpected_changed_paths")
        # Emit a diff only for the exact known synthetic source and repair.
        if (project / SOURCE).read_text(encoding="utf-8") == EXPECTED_SOURCE:
            record("observed-diff", content=changes[0].diff)
        host_test = session.command([str(python), *TEST_ARGS])
        require(host_test.exit_code == 0, "fixed_fixture_test_failed")
        record("host-test", exit=host_test.exit_code)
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
        code = exc.args[0] if type(exc) in (RuntimeError, ProtocolError, TimeoutError) and exc.args else None
        record("pilot-stopped", category=type(exc).__name__,
               code=code if isinstance(code, str) and re.fullmatch(r"[a-z_]+", code) else None)
        raise SystemExit(2) from None

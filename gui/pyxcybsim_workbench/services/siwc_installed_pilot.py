"""Qualification entry point for an explicitly provisioned disposable Windows installation."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from re import fullmatch
import subprocess
import sys
from tempfile import TemporaryDirectory
from secrets import token_hex, token_urlsafe
from threading import Event, Lock, Thread
from time import monotonic, sleep

from core.llm._codex_frames import ProtocolError
from core.llm._codex_workspace import FileChange
from core.llm.siwc import CredentialStore, SignInError, SignInWithChatGPT
from .codex_local_runtime import InstalledSiwcRuntime
from .codex_siwc import SiwcFixtureWorkspace
from .codex_windows_process import launch_job
from .agent_workspace_changes import read_pinned_revision, restore_change
from .siwc_pilot_preflight import check_guest, preflight


_FILES = {
    "sample.py": "def double(value):\n    return value + 1\n",
    "test_sample.py": ("import unittest\nfrom sample import double\n\n"
                       "class DoubleTest(unittest.TestCase):\n"
                       "    def test_double(self):\n        self.assertEqual(double(4), 8)\n"),
    "README.md": "# Synthetic doubling example\n\nThe function returns twice its input.\n",
}
_PILOT_MODEL = "gpt-6.1-sol"
_CHANGE_NOTE = "experiments/change_note.ipynb"
_TEST_ARGUMENTS = ("-B", "-m", "unittest", "discover", "-s", ".", "-p", "test_sample.py", "-v")


class _Receipt:
    def __init__(self, path):
        self.path = path
        self.lock = Lock()
        self.trace_ref = token_hex(8)
        self.started = monotonic()
        self.completed = 0
        self.last_provider_request = None
        self.effective_model = None
        self.test_command = self.git_command = False

    def __call__(self, check, **facts):
        with self.lock, self.path.open("a", encoding="utf-8") as stream:
            if check == "relay-upstream-start":
                self.last_provider_request = facts["request_ref"]
                self.effective_model = None
            elif check == "response.completed":
                self.completed += 1
                if self.last_provider_request == facts["request_ref"]:
                    self.effective_model = facts.get("model")
            if check == "agent-command" and facts["success"]:
                self.test_command |= facts["unittest"]
                self.git_command |= facts["git_diff"]
            record = dict(check=check, trace_ref=self.trace_ref, trace_ms=int((monotonic() - self.started) * 1000))
            stream.write(json.dumps({**record, **facts}, ensure_ascii=True) + "\n")


def _until(app, predicate, *, seconds, cancel=lambda: False):
    deadline = monotonic() + seconds
    while not predicate():
        app.processEvents()
        if cancel() or monotonic() >= deadline:
            raise ProtocolError("siwc_pilot_cancelled_or_timed_out")
        sleep(0.03)
    app.processEvents()


@contextmanager
def _guest_browser(url):
    """Only a single-use loopback navigation address appears on the browser command line."""
    from core.llm.siwc import AUTHORIZE
    from urllib.parse import urlsplit
    target = urlsplit(url)
    if target._replace(query="", fragment="").geturl() != AUTHORIZE or not target.query or target.fragment:
        raise ProtocolError("siwc_browser_destination_changed")
    path = "/" + token_urlsafe(32)
    class Navigate(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if (self.path != path or self.headers.get_all("Host") != [f"127.0.0.1:{self.server.server_port}"]):
                self.send_error(404)
                return
            with self.server.lock:
                if self.server.used.is_set():
                    self.send_error(410)
                    return
                self.server.used.set()
            self.send_response(303)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Location", url)
            self.end_headers()

    edge = next((Path(os.environ[name]) / "Microsoft/Edge/Application/msedge.exe"
                 for name in ("ProgramFiles(x86)", "ProgramFiles") if name in os.environ
                 and (Path(os.environ[name]) / "Microsoft/Edge/Application/msedge.exe").is_file()), None)
    if edge is None:
        raise ProtocolError("siwc_guest_browser_unavailable")
    with TemporaryDirectory(prefix="siwc-browser-") as profile, ThreadingHTTPServer(("127.0.0.1", 0), Navigate) as server:
        server.lock, server.used = Lock(), Event()
        thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR", "SystemDrive", "TEMP", "TMP",
                   "USERPROFILE", "LOCALAPPDATA", "APPDATA", "PATH", "ProgramFiles", "ProgramFiles(x86)")
                   if name in os.environ}
            args = [f"--user-data-dir={profile}", "--inprivate", "--no-first-run", "--disable-sync",
                    "--disable-extensions", f"http://127.0.0.1:{server.server_port}{path}"]
            with launch_job(edge, args, Path(profile), env):
                yield server.used
        finally:
            server.shutdown()
            thread.join()


def _account(app, auth, dialog, report):
    pending = auth.start_browser_sign_in()
    try:
        _until(app, pending.authorization.done, seconds=60, cancel=dialog.wasCanceled)
        url = pending.authorization.result().url
        with _guest_browser(url) as navigating:
            _until(app, navigating.is_set, seconds=45, cancel=dialog.wasCanceled)
            report("official-browser-open")
            dialog.setLabelText("Continue with ChatGPT in the guest browser. Return here after authorization.")
            _until(app, pending.completed.done, seconds=300, cancel=dialog.wasCanceled)
        report("browser-profile-removed")
        return pending.completed.result()
    except BaseException:
        pending.cancel()
        if pending.completed.done() and pending.completed.exception() is None:
            report("logout-after-browser-error", revoked=auth.sign_out(pending.completed.result().registration))
        raise
    finally:
        pending.cancel()


def _git(git, project, *args):
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    return subprocess.run([str(git), *args], cwd=project, env=env, capture_output=True, timeout=15, check=True)


def _select_pilot_model(picker):
    index = picker.findData(_PILOT_MODEL)
    if index < 0:
        raise ProtocolError("siwc_pilot_model_unavailable")
    picker.setCurrentIndex(index)


def _review_only(page):
    return page.undo_warning.isVisible() and not page.restore_button.isEnabled()


def _exercise(app, project, binding, runtime, git, report):
    from ..app import create_workbench_window
    from ..widgets.project_tree import select_relative_path
    from PySide6.QtWidgets import QPlainTextEdit, QTreeView

    window = create_workbench_window(project_root=project, explicit_project_root=True, workspace_agent_binding=binding)
    window.show()
    page = None
    try:
        source = project / "sample.py"
        window._open_workbench_artifact_path(source, explicit=True)
        window._toggle_assistant(True)
        assistant = window._llm_assist_panel.execution
        assistant.agent_mode_button.click()
        page = assistant.workspace_agent_page
        python = Path(sys.executable).with_name("python.exe")
        task = ("Inspect sample.py and its test, then fix double() in sample.py with apply_patch. "
                f"Create {_CHANGE_NOTE} with apply_patch as a valid Jupyter notebook with one Markdown cell "
                "explaining the corrected behavior in one sentence. "
                "Leave the Git index, README and test unchanged. "
                f"Use the shell to run & '{python}' {' '.join(_TEST_ARGUMENTS)} and "
                f"& '{git}' diff -- sample.py. Summarize the test result.")
        assistant.question.setPlainText(task)
        _select_pilot_model(page.model)
        # This driver has one pre-authorized synthetic task, scoped to the generated project.
        binding.siwc_fixture.consent(assistant.conversation.conversation_id, True)
        page.fixture_consent.setChecked(True)
        report("model-selected", model=page.model.currentData(), effort=page.effort.currentData())
        page.run_button.click()
        if not page.active:
            raise ProtocolError("siwc_workbench_turn_not_started")
        report("workbench-wait", deadline_ms=235000)
        try:
            _until(app, lambda: not page.active, seconds=235)
        except ProtocolError:
            report("workbench-wait-expired")
            raise
        status = page.status.text().split(" · ", 1)[0]
        editor = window.findChild(QPlainTextEdit, "source_editor_text")
        tool_events = page.activity.toPlainText()
        data, _ = read_pinned_revision(source, grant=binding.grant)
        updated = (data or b"").decode("utf-8").replace("\r\n", "\n")
        modified = updated != _FILES["sample.py"]
        editor_updated = editor is not None and editor.toPlainText() == updated
        diff_visible = bool(page.diff.toPlainText().strip()) and page.diff.isVisible()
        report("workbench-turn", status=status if status in ("completed", "failed", "interrupted") else "other",
               model=report.effective_model if status == "completed" else None, responses_completed=report.completed,
               command="item/completed: commandExecution" in tool_events,
               file_change="item/completed: fileChange" in tool_events,
               disk=modified, editor=editor_updated, diff=diff_visible)
        if status != "completed" or not report.completed or not modified or not diff_visible or not editor_updated:
            raise ProtocolError("siwc_installed_turn_unqualified")
        tree = window.findChild(QTreeView, "project_tree")
        try:
            _until(app, lambda: tree is not None and select_relative_path(tree, _CHANGE_NOTE), seconds=8)
        except ProtocolError:
            report("tree-synchronized", new_file_visible=False)
            raise ProtocolError("siwc_project_tree_not_synchronized") from None
        report("tree-synchronized", new_file_visible=True)
        test_data, _ = read_pinned_revision(project / "test_sample.py", grant=binding.grant)
        if (test_data or b"").decode("utf-8").replace("\r\n", "\n") != _FILES["test_sample.py"]:
            raise ProtocolError("siwc_fixture_baseline_changed")
        from .codex_local_runtime import LocalCodexRuntime
        inspector = LocalCodexRuntime(runtime.executable, 1)
        with inspector.open(binding.grant, None) as session:
            result = session.command([str(python), *_TEST_ARGUMENTS])
            git_result = session.command([str(git), "diff", "--no-ext-diff", "--no-textconv", "--", "sample.py"])
            git_status = session.command([str(git), "status", "--porcelain=v1", "--untracked-files=all"])
            test_lines = (result.stderr + "\n" + result.stdout).splitlines()
            one_test = any(fullmatch(r"Ran 1 test in [0-9.]+s", line) for line in test_lines)
            test_ok = result.exit_code == 0 and one_test and "OK" in test_lines
            git_ok = git_result.exit_code == 0 and "diff --git" in git_result.stdout
            expected = ["A  README.md", "AM sample.py", "A  test_sample.py", f"?? {_CHANGE_NOTE}"]
            status_lines = git_status.stdout.splitlines()
            status_ok = git_status.exit_code == 0 and sorted(status_lines) == sorted(expected)
            report("host-verification-mxc", test_passed=test_ok, test_exit_code=result.exit_code,
                   test_reported_one=one_test, git_diff=git_ok, git_status=status_ok, git_status_entries=len(status_lines))
            if not test_ok or not git_ok or not status_ok:
                raise ProtocolError("siwc_mxc_verification_failed")
        from PySide6.QtCore import Qt
        notes = page.files.findItems(str(Path(_CHANGE_NOTE)), Qt.MatchFlag.MatchExactly)
        if len(notes) != 1:
            raise ProtocolError("siwc_change_note_missing")
        page.files.setCurrentItem(notes[0])
        note = project / _CHANGE_NOTE
        saved, revision = read_pinned_revision(note, grant=binding.grant, inspect_undo_metadata=True)
        if not saved:
            raise ProtocolError("siwc_change_note_missing")
        note_review_only = _review_only(page)
        expected_note = saved
        if not note_review_only:
            if revision is None or not page.restore_button.isEnabled():
                raise ProtocolError("siwc_change_note_recovery_unverified")
            expected_note = saved + b"\n"
            restore_change(binding.grant, FileChange(Path(_CHANGE_NOTE), expected_note, saved, revision),
                           require_plain=True)
        page.restore_button.click()
        after, _ = read_pinned_revision(note, grant=binding.grant)
        note_preserved = after == expected_note and _review_only(page)
        sources = page.files.findItems("sample.py", Qt.MatchFlag.MatchExactly)
        if len(sources) != 1:
            raise ProtocolError("siwc_sample_change_missing")
        page.files.setCurrentItem(sources[0])
        page.restore_button.click()
        restored_data, _ = read_pinned_revision(source, grant=binding.grant)
        restored = restored_data == _FILES["sample.py"].encode("utf-8")
        source_review_only = restored_data == data and _review_only(page)
        report("recovery", restored=restored, source_review_only=source_review_only,
               note_review_only=note_review_only and note_preserved,
               concurrent_change_preserved=not note_review_only and note_preserved)
        if not (restored or source_review_only) or not note_preserved or not report.test_command or not report.git_command:
            raise ProtocolError("siwc_installed_tools_or_undo_unqualified")
        if not report.effective_model:
            raise ProtocolError("siwc_provider_model_unconfirmed")
    finally:
        if page is not None:
            page.disconnect()
            _until(app, lambda: page.worker is None, seconds=20)
            report("workspace-disconnected", cleanup=not page.cleanup_failed)
            if page.cleanup_failed:
                raise ProtocolError("siwc_agent_cleanup_failed")
        window.close()
        app.processEvents()


def run_installed_pilot(form, executable, *, preflight_only):
    from ..app import create_application
    from .project_code_boundary import ProjectCodeBoundaryError, enter_credential_host
    from PySide6.QtWidgets import QProgressDialog

    report = None
    try:
        check_guest(form, executable)
        state = Path(os.environ["LOCALAPPDATA"]) / "PyxCybSim" / "siwc-pilot" / form
        state.mkdir(parents=True, exist_ok=True)
        report = _Receipt(state / "pilot.jsonl")
        budget = state / "turn-reserved"
        if not preflight_only and budget.exists():
            raise ProtocolError("siwc_pilot_turn_spent")
        if not preflight_only:
            enter_credential_host()
        with ExitStack() as stack:
            store = stack.enter_context(closing(CredentialStore.for_workbench(state)))
            auth = stack.enter_context(closing(SignInWithChatGPT.for_installed_pilot(store)))
            preflight(form, executable, auth, report)
            if preflight_only:
                return 0
            app = create_application(["PyxCybSim Workbench"])
            dialog = QProgressDialog("Preparing Sign in with ChatGPT…", "Cancel", 0, 0)
            dialog.setWindowTitle(f"PyxCybSim · {form} synthetic pilot")
            dialog.show()
            stack.callback(dialog.close)
            account = _account(app, auth, dialog, report)

            def sign_out():
                revoked = auth.sign_out(account.registration)
                report("logout", revoked=revoked)
                if not revoked:
                    raise ProtocolError("siwc_revocation_unconfirmed")

            stack.callback(sign_out)
            report("authenticated", plan_permission=account.plan_enabled)
            if not account.plan_enabled:
                raise ProtocolError("siwc_plan_permission_unavailable")
            project = Path(stack.enter_context(TemporaryDirectory(prefix="PyxCybSim-Synthetic-", dir=Path.home())))
            (project / _CHANGE_NOTE).parent.mkdir()
            for name, value in _FILES.items():
                (project / name).write_text(value, encoding="utf-8", newline="\n")
            git = executable.parent / "git/git.exe"
            _git(git, project, "init", "-q")
            _git(git, project, "add", "--", *_FILES)
            runtime = InstalledSiwcRuntime(executable=executable, port=None, report=report, budget=budget)
            dialog.setLabelText("Loading models available to this ChatGPT account…")
            with ThreadPoolExecutor(1) as pool:
                future = pool.submit(SiwcFixtureWorkspace.binding, auth, account.registration, runtime,
                                     project, tuple(Path(name) for name in (*_FILES, _CHANGE_NOTE)))
                _until(app, future.done, seconds=70, cancel=dialog.wasCanceled)
                binding = future.result()
            report("model-catalog", available=len(binding.model_choices))
            if not binding.model_choices:
                raise ProtocolError("siwc_no_compatible_account_models")
            dialog.hide()
            _exercise(app, project, binding, runtime, git, report)
        report("finished")
        return 0
    except Exception as exc:
        # OAuth responses, callback URLs, user identities and provider payloads must never enter pilot receipts.
        detail = (str(exc) if isinstance(exc, (ProtocolError, SignInError, ProjectCodeBoundaryError))
                  else type(exc).__name__)
        code = detail if fullmatch(r"[A-Za-z0-9_]{1,96}", detail) else "siwc_pilot_failed"
        if report is not None:
            report("failure", code=code)
        print(code, file=sys.stderr)
        return 1

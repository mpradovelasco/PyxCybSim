"""Qualification entry point for an explicitly provisioned disposable Windows installation."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing, contextmanager
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from re import fullmatch
import subprocess
import sys
from tempfile import TemporaryDirectory
from secrets import token_hex, token_urlsafe
from shutil import rmtree
from threading import Event, Lock, Thread
from time import monotonic, sleep

from core.llm._codex_frames import ProtocolError
from core.llm._codex_workspace import FileChange
from core.llm.siwc import CredentialStore, SignInError, SignInWithChatGPT
from .codex_local_runtime import InstalledSiwcRuntime
from .codex_siwc import SiwcFixtureWorkspace
from .codex_windows_process import launch_job
from .agent_workspace_changes import read_pinned_revision, restore_change
from .siwc_pilot_preflight import check_guest, preflight, require_marker_acl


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
            if check in ("d1-protocol-denied", "d1-tool-denied", "d1-tool-finished", "d1-project-consent-revoked") or (
                check == "d1-post-policy" and facts.get("decision") == "denied"
            ):
                stream.flush()
                os.fsync(stream.fileno())


def _until(app, predicate, *, seconds, cancel=lambda: False):
    deadline = monotonic() + seconds
    while not predicate():
        app.processEvents()
        if cancel() or monotonic() >= deadline:
            raise ProtocolError("siwc_pilot_cancelled_or_timed_out")
        sleep(0.03)
    app.processEvents()
    if cancel():
        raise ProtocolError("siwc_pilot_cancelled_or_timed_out")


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


def _account(app, auth, dialog, report, registration=None):
    pending = auth.start_browser_sign_in(registration)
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
        # Let a racing token exchange retire its grant before closing the store.
        try:
            _until(app, pending.completed.done, seconds=30)
        except ProtocolError:
            report("logout-after-browser-error", revoked=False)
            raise ProtocolError("siwc_abandoned_grant_revocation_unconfirmed") from None
        error = pending.completed.exception()
        if error is None:
            revoked = auth.sign_out(pending.completed.result().registration)
            report("logout-after-browser-error", revoked=revoked)
            if not revoked:
                raise ProtocolError("siwc_revocation_unconfirmed") from None
        elif str(error) == "siwc_abandoned_grant_revocation_unconfirmed":
            report("logout-after-browser-error", revoked=False)
            raise error from None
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


def run_d1_from_authority():
    """Load the administrator's local scope, which has no ChatGPT account authority."""
    import ctypes
    import csv
    from hashlib import sha256

    from ..app import _require_installed_workbench, create_application
    from . import a1_windows_files as files
    from .codex_d1_pilot import D1Provision, D1TurnRequirements
    from .codex_siwc import OfflineWindowsActor
    from .codex_windows_egress import WindowsEgressBroker
    from .codex_windows_process import WindowsLogon
    from .codex_windows_scope import WindowsProjectScope
    from .project_code_boundary import enter_credential_host
    from .siwc_pilot_preflight import _ADMIN, _SYSTEM, _utility
    from PySide6.QtWidgets import QInputDialog, QLineEdit

    root = Path(r"C:\ProgramData\PyxP1")
    marker = root / "d1-authority.json"
    try:
        installed = _require_installed_workbench()
        with ExitStack() as stack:
            stack.enter_context(files.pinned_directories(root))
            descriptor = stack.enter_context(files.open_revision(marker))
            require_marker_acl(root, marker)
            files.require_plain_file(descriptor)
            authority = json.loads(files.read_revision(marker, descriptor, 12 * 1024)[1])
            required = {"mode", "project", "host_sid", "actor_sid", "scientific_sid",
                        "task_sha256", "agents_sha256", "ipv6", "git_metadata", "payload_provenance_sha256",
                        "turn_requirements"}
            if (type(authority) is not dict or authority.keys() != required or authority["mode"] != "live-d1"
                    or type(authority["ipv6"]) is not bool or type(authority["git_metadata"]) is not bool):
                raise ProtocolError("siwc_d1_authority_invalid")
            turn_requirements = D1TurnRequirements.from_authority(authority["turn_requirements"])
            provenance = installed / "BUILD-PROVENANCE.json"
            proof = stack.enter_context(files.open_revision(provenance))
            # The packaged provenance includes dependency inventories and can exceed 256 KiB.
            if sha256(files.read_revision(provenance, proof, 2 * 1024 * 1024)[1]).hexdigest() != authority[
                "payload_provenance_sha256"
            ]:
                raise ProtocolError("siwc_d1_payload_provenance_mismatch")
            whoami = _SYSTEM / "whoami.exe"
            host = list(csv.reader(_utility([whoami, "/user", "/fo", "csv", "/nh"]).splitlines()))
            groups = list(csv.reader(_utility([whoami, "/groups", "/fo", "csv", "/nh"]).splitlines()))
            sid = authority["host_sid"]
            if (len(host) != 1 or len(host[0]) != 2 or host[0][1] != sid or not sid.startswith("S-1-5-21-")
                    or not groups or any(len(row) != 4 or row[2] == _ADMIN for row in groups)
                    or sid in (authority["actor_sid"], authority["scientific_sid"])):
                raise ProtocolError("siwc_d1_standard_host_required")
            project = Path(authority["project"])
            if not project.is_absolute() or project.resolve(strict=True) != project or project.is_relative_to(root):
                raise ProtocolError("siwc_d1_authority_project_mismatch")
            protected = (marker, root / "workbench-only.txt", root / "other-project" / "outside.txt")
            scope = WindowsProjectScope(project, excluded=protected, git_metadata=authority["git_metadata"])
            provision = D1Provision(scope, authority["task_sha256"], authority["actor_sid"],
                                    authority["scientific_sid"], authority["agents_sha256"],
                                    turn_requirements=turn_requirements)
            enter_credential_host(actor_sids=(provision.actor_sid, provision.scientific_sid))
            create_application(["PyxCybSim Workbench"])

            def actor_logon(username, actor_sid):
                value, accepted = QInputDialog.getText(None, "D1 Windows provisioning", f"{username} password",
                                                       QLineEdit.EchoMode.Password)
                if not accepted or not value:
                    raise ProtocolError("siwc_d1_provisioning_cancelled")
                password = ctypes.create_unicode_buffer(value)
                del value
                length = ctypes.sizeof(password)
                stack.callback(ctypes.memset, ctypes.addressof(password), 0, length)

                def copy_password():
                    copied = ctypes.create_unicode_buffer(len(password))
                    ctypes.memmove(copied, password, length)
                    return copied

                return WindowsLogon(username, actor_sid, Path(r"C:\Users") / username, copy_password)

            agent = actor_logon("P1Agent", provision.actor_sid)
            worker = actor_logon("P1Science", provision.scientific_sid)
            actor = OfflineWindowsActor(agent, root / "codex-state", protected, scope, worker)
            return run_provisioned_d1_pilot(root / "runtime" / "codex.exe", actor=actor, provision=provision,
                                            broker=WindowsEgressBroker(ipv6=authority["ipv6"]))
    except (OSError, ValueError, TypeError, RuntimeError, ProtocolError, SignInError) as exc:
        detail = str(exc)
        print(detail if fullmatch(r"[a-zA-Z0-9_]{1,96}", detail) else "siwc_d1_admission_failed", file=sys.stderr)
        return 1


def _choose_d1_registration(saved):
    from PySide6.QtWidgets import QMessageBox

    prompt = QMessageBox()
    prompt.setWindowTitle("PyxCybSim Workbench")
    prompt.setText("Use your ChatGPT plan in Workbench.")
    proceed = prompt.addButton("Continue with ChatGPT", QMessageBox.ButtonRole.AcceptRole)
    different = None
    if saved is not None:
        different = prompt.addButton("Use a different account", QMessageBox.ButtonRole.ActionRole)
    prompt.addButton(QMessageBox.StandardButton.Cancel)
    prompt.setDefaultButton(proceed)
    prompt.exec()
    clicked = prompt.clickedButton()
    if clicked is proceed:
        return saved
    if different is not None and clicked is different:
        return None
    raise ProtocolError("siwc_pilot_cancelled_or_timed_out")


def run_provisioned_d1_pilot(executable, *, actor, provision, broker):
    """Installed entry for the approved Windows bootstrap with two provisioned actors."""
    from ..app import _require_installed_workbench, create_application, installed_d1_binding, run
    from . import a1_windows_files as files
    from .codex_connection import CodexConnection, load_duration
    from .codex_d1_pilot import D1Admission, D1Provision
    from .codex_local_runtime import CODE_MODE_HOST_HASH, EXECUTABLE_HASH, RUNNER_HASH, _check_identity, _writable_project
    from .codex_windows_egress import WindowsEgressBroker
    from .project_code_boundary import enter_credential_host
    from .siwc_renewal_windows import renewable_store
    from core.llm.codex_agent import WorkspaceGrant
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QProgressDialog

    _require_installed_workbench()
    if (type(provision) is not D1Provision or not isinstance(broker, WindowsEgressBroker)
            or actor.project_scope is not provision.scope or actor.identity.sid != provision.actor_sid
            or getattr(actor.scientific_identity, "sid", None) != provision.scientific_sid):
        raise ProtocolError("siwc_d1_managed_admission_required")
    _writable_project(WorkspaceGrant(provision.root, writable=True))
    with provision.pinned_inputs(), files.pinned_directories(executable.parent), ExitStack() as pinned:
        for name, digest in ((executable.name, EXECUTABLE_HASH), ("codex-command-runner.exe", RUNNER_HASH),
                             ("codex-code-mode-host.exe", CODE_MODE_HOST_HASH)):
            binary = executable.with_name(name)
            _check_identity(binary, pinned.enter_context(files.open_revision(binary)), digest)
    state = Path(os.environ["LOCALAPPDATA"]) / "PyxCybSim" / "siwc-pilot" / "ordinary-d1"
    state.mkdir(parents=True, exist_ok=True)
    budget = state / "turn-reserved"
    enter_credential_host(actor_sids=(provision.actor_sid, provision.scientific_sid))
    report = _Receipt(state / "pilot.jsonl")
    with ExitStack() as stack:
        renewal_path = stack.enter_context(renewable_store(state))
        report("d1-authority", state="pending")
        stack.callback(report, "d1-authority", state="closed")
        pending_runtime = InstalledSiwcRuntime(executable, None, report, budget, network_broker=broker,
                                               ordinary_pilot=provision)
        protected_renewal = (renewal_path.parent / "boundary.canary",)
        if renewal_path.exists():
            protected_renewal += (renewal_path,)
        codex_catalog = preflight_d1_actors(pending_runtime, actor, protected_renewal=protected_renewal)
        report("d1-provisioned-actors", verified=True, private_renewal_verified=True)
        store = stack.enter_context(closing(CredentialStore.for_workbench(state, renewal_path=renewal_path)))
        auth = stack.enter_context(closing(SignInWithChatGPT.for_installed_pilot(store)))
        app = create_application(["PyxCybSim Workbench"])
        minutes = load_duration()
        saved = store.saved_registration()
        dialog = QProgressDialog("Connecting to ChatGPT…", "Cancel", 0, 0)
        dialog.setWindowTitle("PyxCybSim Workbench")
        stack.callback(dialog.close)
        account = None
        controller = None
        closed_normally = False

        def close_account():
            if account is None:
                return
            if closed_normally and controller is not None:
                try:
                    if controller.preserve_connection():
                        report("d1-account-closed", renewable_preserved=True)
                        return
                except (OSError, SignInError):
                    report("d1-account-closed", renewable_preserved=False)
                    revoked = controller.sign_out()
                    report("logout", revoked=revoked)
                    raise ProtocolError("siwc_renewal_save_failed") from None
            revoked = auth.sign_out(account.registration) if controller is None else controller.sign_out()
            report("logout", revoked=revoked)
            if not revoked:
                raise ProtocolError("siwc_revocation_unconfirmed")

        stack.callback(close_account)
        if renewal_path.exists():
            dialog.show()
            with ThreadPoolExecutor(1) as pool:
                future = pool.submit(auth.restore_renewable, keep=minutes is None)
                try:
                    _until(app, future.done, seconds=70, cancel=dialog.wasCanceled)
                finally:
                    try:
                        account = future.result()
                    except SignInError as exc:
                        if str(exc) not in {"siwc_token_invalid_grant", "siwc_token_invalid_client",
                                            "siwc_token_invalid_scope", "siwc_token_access_denied",
                                            "siwc_token_unauthorized_client", "siwc_plan_not_enabled",
                                            "siwc_token_too_short", "siwc_identity_changed"}:
                            raise
                        report("d1-connection-restored", restored=False)
            dialog.hide()
        if account is None:
            registration = _choose_d1_registration(saved)
            dialog.setLabelText("Preparing to continue with ChatGPT…")
            dialog.show()
            account = _account(app, auth, dialog, report, registration)
        else:
            report("d1-connection-restored", restored=True)
            dialog.show()

        admission = D1Admission.bind(provision, auth, account)
        dialog.setLabelText("Checking available models and workspace permissions…")
        runtime = InstalledSiwcRuntime(executable, None, report, budget, network_broker=broker,
                                       ordinary_pilot=admission, connection=CodexConnection(minutes),
                                       codex_catalog=codex_catalog)
        with ThreadPoolExecutor(1) as pool:
            future = pool.submit(installed_d1_binding, auth=auth, registration=account.registration,
                                 runtime=runtime, actor=actor)
            _until(app, future.done, seconds=70, cancel=dialog.wasCanceled)
            binding = future.result()
        controller = binding.siwc_fixture
        admission.require_session(auth, account.registration)
        store.remember_registration(account, expected=saved)
        report("d1-authority", state="authenticated")
        dialog.hide()
        report("d1-bound", model_available=True)

        def revoke_idle_account():
            try:
                confirmed = controller.sign_out()
            except (OSError, SignInError):
                confirmed = False
            report("d1-account-idle", revoked=confirmed)

        def check_idle():
            if controller.connection.expire():
                Thread(target=revoke_idle_account, daemon=True).start()

        idle_supervisor = QTimer(app, interval=500)
        idle_supervisor.timeout.connect(check_idle)
        idle_supervisor.start()
        stack.callback(idle_supervisor.deleteLater)
        stack.callback(idle_supervisor.stop)
        result = run(project_root=admission.root, explicit_project_root=True, workspace_agent_binding=binding)
        closed_normally = result == 0
        return result


def preflight_d1_actors(runtime, actor, *, protected_renewal):
    """Probe the two jobs and local catalog in an empty workspace without a provider route."""
    from . import a1_windows_files as files
    from .codex_d1_pilot import CONFIG, PROVENANCE, README
    from .codex_windows_scope import WindowsProjectScope
    from .credential_host_windows import create_private_project_directory
    from .project_code_boundary import require_protected_actor
    from core.llm.codex_agent import WorkspaceGrant

    pilot = runtime.ordinary_pilot
    if (actor.state_root.resolve(strict=True) != actor.state_root or not actor.state_root.is_dir()
            or actor.state_root.is_relative_to(pilot.root) or pilot.root.is_relative_to(actor.state_root)):
        raise ProtocolError("siwc_d1_state_scope_mismatch")
    require_protected_actor(pilot.actor_sid)
    require_protected_actor(pilot.scientific_sid)

    with files.pinned_directories(actor.state_root), pilot.pinned_inputs(), ExitStack() as stack:
        root = actor.state_root / ("d1-check-project-" + token_hex(12))
        create_private_project_directory(root)
        stack.callback(rmtree, root)
        nominated = (*tuple(path for path, _ in pilot.inventory), CONFIG, PROVENANCE, README)
        protected = (*actor.protected_state, *protected_renewal, *(pilot.root / path for path in nominated))
        scope = WindowsProjectScope(root, excluded=protected)
        probe = replace(runtime, ordinary_pilot=replace(pilot, scope=scope))
        grant = WorkspaceGrant(root, writable=True)
        for scientific in (False, True):
            home = actor.state_root / ("d1-preflight-" + token_hex(12))
            home.mkdir()
            stack.callback(rmtree, home)
            options = dict(home=home, identity=actor.scientific_identity if scientific else actor.identity,
                           project_scope=scope, protected_state=protected, stop_signal=Event())
            with probe.open_d1_preflight(grant, scientific=scientific, renewal_root=protected_renewal[0].parent,
                                         **options) as session:
                if not scientific:
                    scope.verify_relay()
                    catalog = tuple(session.model_catalog())
        return catalog

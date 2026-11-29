import subprocess
import sys
from contextlib import contextmanager
from threading import Event
from unittest.mock import Mock

import pytest

from core.llm._codex_frames import Disconnected, Notice, ProtocolError, ResponseError
from core.llm._codex_workspace import WorkspaceReview
from core.llm.codex_agent import NATIVE_OFFLINE_PROVIDER, CodexSession, WorkspaceGrant

pytestmark = pytest.mark.sandbox


def _native_session(root, rpc):
    session = CodexSession.__new__(CodexSession)
    session.grant = WorkspaceGrant(root, writable=True)
    session._native_policy = ("workspace-write", "on-request")
    session._mxc_profile = None
    session._siwc_fixture = False
    session._thread_id = session._turn_id = None
    session._threads = {}
    session._file_change_requests = {}
    session._verify_native_offline = Mock()
    session._call = Mock(side_effect=rpc)
    return session


@pytest.mark.parametrize("has_terminal", (True, False))
def test_native_interrupt_rejection_keeps_waiting_for_authoritative_terminal(tmp_path, monkeypatch, has_terminal):
    from core.llm import codex_agent

    session = _native_session(tmp_path, None)
    session._thread_id, session._turn_id = "thread", "turn"
    session._request = Mock(return_value=17)
    session._rpc = Mock()
    session._rpc.flow_metrics.return_value = {}
    session._rpc.response_ready.return_value = True
    session._rpc.response.side_effect = ResponseError(-32600)
    terminal = Notice("turn/completed", {"threadId": "thread", "turn": {"id": "turn", "status": "completed"}})
    session._rpc.event.return_value = terminal if has_terminal else None
    elapsed = [0]

    def clock():
        elapsed[0] += .05
        return elapsed[0]

    monkeypatch.setattr(codex_agent, "monotonic", clock)
    cancel = Event()
    cancel.set()
    diagnostic = Mock()
    notices = session.turn_events(cancellation=cancel, on_diagnostic=diagnostic, timeout=10)
    if has_terminal:
        assert list(notices) == [terminal] and session._turn_id is None
    else:
        with pytest.raises(TimeoutError, match="codex_interrupt_deadline"):
            list(notices)
    session._request.assert_called_once_with("turn/interrupt", {"threadId": "thread", "turnId": "turn"})
    assert any(call.args == ("app-server-interrupt-rejected",) for call in diagnostic.call_args_list)


@pytest.mark.parametrize(("account", "requires", "error"), [
    (None, True, "codex_native_account_required"),
    ({"type": "chatgpt", "email": "fixture-secret@example.invalid", "workspaceName": "fixture"}, False,
     "codex_native_identity_unverified"),
    ({"type": "apiKey", "apiKey": "fixture-secret"}, False, "codex_native_identity_unverified"),
])
def test_account_fixture_projection_blocks_restart_resume_and_turn(tmp_path, account, requires, error):
    state = {"account": account, "requiresOpenaiAuth": requires, "accessToken": "fixture-secret"}

    def rpc(method, args, _timeout):
        assert method == "account/read" and args == {"refreshToken": False}
        return state

    session = _native_session(tmp_path, rpc)
    assert "fixture-secret" not in repr(session.native_account())
    thread_id = "00000000-0000-4000-8000-000000000001"
    with pytest.raises(ProtocolError, match=error):
        session.start_thread(ephemeral=False)
    with pytest.raises(ProtocolError, match=error):
        session.open_retained_thread(thread_id)
    session._thread_id = thread_id
    with pytest.raises(ProtocolError, match=error):
        session.start_turn("Do not send this")
    assert session._turn_id is None


@pytest.mark.parametrize(("provider", "status"), [("changed", "idle"),
                                                  (NATIVE_OFFLINE_PROVIDER, "active"),
                                                  (NATIVE_OFFLINE_PROVIDER, "systemError")])
def test_native_thread_preflight_rejects_stale_provider_or_busy_thread(tmp_path, provider, status):
    thread_id = "00000000-0000-4000-8000-000000000001"

    def rpc(method, args, _timeout):
        if method == "account/read":
            return {"account": None, "requiresOpenaiAuth": False}
        assert method == "thread/read" and args == {"threadId": thread_id, "includeTurns": False}
        return {"thread": {"id": thread_id, "cwd": str(tmp_path), "ephemeral": False,
                           "modelProvider": provider, "status": {"type": status}}}

    session = _native_session(tmp_path, rpc)
    session._request = Mock(side_effect=AssertionError("resume must not be dispatched"))
    with pytest.raises(ProtocolError, match="codex_native_thread_(scope_mismatch|not_idle)"):
        session.open_retained_thread(thread_id)
    session._request.assert_not_called()


def test_account_change_during_saved_thread_check_blocks_resume(tmp_path):
    thread_id = "00000000-0000-4000-8000-000000000001"
    session = _native_session(tmp_path, None)
    session._call.side_effect = [
        {"account": None, "requiresOpenaiAuth": False},
        {"thread": {"id": thread_id, "cwd": str(tmp_path), "ephemeral": False,
                    "modelProvider": NATIVE_OFFLINE_PROVIDER, "status": {"type": "notLoaded"}}},
        {"account": {"type": "apiKey"}, "requiresOpenaiAuth": False},
    ]
    session._request = Mock()
    with pytest.raises(ProtocolError, match="codex_native_identity_unverified"):
        session.open_retained_thread(thread_id)
    session._request.assert_not_called()


def test_native_catalog_validation_and_projection_beyond_eight_pages(tmp_path):
    def rpc(method, args, _timeout):
        if method == "account/read":
            return {"account": None, "requiresOpenaiAuth": False}
        assert method == "model/list" and args["includeHidden"] is False
        index = int(args["cursor"] or 0)
        return {"data": [{"model": f"synthetic-{index}", "supportedReasoningEfforts": [
            {"reasoningEffort": "low", "description": "fixture-secret"}], "defaultReasoningEffort": "low",
            "description": "fixture-secret"}], "nextCursor": str(index + 1) if index < 9 else None}

    session = _native_session(tmp_path, rpc)
    models = session.native_models()
    assert len(models) == 10 and models[-1].name == "synthetic-9"
    assert "fixture-secret" not in repr(models)
    session.check_native_selection("synthetic-9", "low")
    with pytest.raises(ProtocolError, match="codex_native_model_unavailable"):
        session.check_native_selection("synthetic-9", "high")
    session._call.side_effect = [{"account": None, "requiresOpenaiAuth": False}, ResponseError(-32600)]
    with pytest.raises(ResponseError):
        session.native_models()


@pytest.mark.parametrize("operation", ["open_retained_thread", "delete_retained_thread"])
def test_retained_thread_rejects_foreign_workspace_without_resuming_or_deleting(tmp_path, operation):
    workspace = tmp_path / "active"
    workspace.mkdir()
    thread_id = "00000000-0000-4000-8000-000000000001"
    session = CodexSession.__new__(CodexSession)
    session._turn_id = None
    session.grant = WorkspaceGrant(workspace)
    session._call = Mock(return_value={
        "thread": {"id": thread_id, "cwd": str(tmp_path / "other"), "ephemeral": False},
    })
    with pytest.raises(ProtocolError, match="retained_thread_scope_mismatch"):
        getattr(session, operation)(thread_id)
    session._call.assert_called_once_with("thread/read", {"threadId": thread_id, "includeTurns": False}, 10)


_SERVER = r"""
import base64
import json
import os
import pathlib
import sys

mxc = sys.argv[2]
profile = "pyxcybsim-development"

def emit(message):
    print(json.dumps(message), flush=True)

def notice(method, **params):
    emit(dict(method=method, params=params))

for line in sys.stdin:
    request = json.loads(line)
    params = request.get("params", {})
    method = request.get("method")
    ident = request.get("id")
    result = {}
    if method == "initialize":
        result = dict(codexHome=sys.argv[1], platformFamily="test",
                      platformOs="windows" if mxc else "fixture", userAgent="fixture")
    elif method == "initialized":
        continue
    elif method == "config/read":
        assert mxc
        config = dict(windows={"sandbox": "unelevated" if mxc == "wrong-backend" else "mxc"},
                      default_permissions=profile, approval_policy="never")
        result = {"config": config}
    elif method == "windowsSandbox/readiness":
        result = {"status": "updateRequired" if mxc == "not-ready" else "ready"}
    elif method == "thread/start":
        assert pathlib.Path(params["cwd"]) == pathlib.Path.cwd()
        if params["developerInstructions"] == "disconnect fixture":
            sys.exit(9)
        if params["developerInstructions"] == "bad frame fixture":
            print("{malformed}", flush=True)
            continue
        result = {"thread":{"id":"thread-a"}}
        if mxc:
            assert params["permissions"] == profile and "sandbox" not in params
            chosen = "different-profile" if mxc == "wrong-thread-profile" else profile
            result["activePermissionProfile"] = {"id": chosen}
    elif method == "thread/resume":
        result = {"thread":{"id":params["threadId"]}}
    elif method == "turn/start":
        assert params["input"][0]["type"] == "text"
        assert params["sandboxPolicy"]["networkAccess"] is False
        emit({"id":"approval-a", "method":"item/commandExecution/requestApproval",
              "params":{"threadId":"thread-a","turnId":"turn-a"}})
        approval = json.loads(sys.stdin.readline())
        assert approval == {"id":"approval-a","result":{"decision":"decline"}}
        notice("item/agentMessage/delta", threadId="other-thread", turnId="turn-a", itemId="x", delta="stale")
        notice("item/agentMessage/delta", threadId="thread-a", turnId="turn-a", itemId="a", delta="working")
        notice("item/started", threadId="thread-a", turnId="turn-a", item={"type":"commandExecution", "id":"cmd"})
        result = {"turn":{"id":"turn-a"}}
    elif method == "turn/interrupt":
        notice("turn/completed", threadId=params["threadId"], turn=dict(id=params["turnId"], status="interrupted"))
    elif method == "command/exec":
        if mxc:
            assert params["permissionProfile"] == profile and "sandboxPolicy" not in params
        else:
            policy = params["sandboxPolicy"]
            assert policy["networkAccess"] is False
        workspace = pathlib.Path(params["cwd"])
        action = params["command"][0]
        if action == "write-fixtures":
            assert policy["type"] == "workspaceWrite"
            assert pathlib.Path(policy["writableRoots"][0]) == workspace
            assert policy["excludeSlashTmp"] and policy["excludeTmpdirEnvVar"]
            (workspace / "model.modelspec").write_bytes(b"changed model\n")
            (workspace / "study.experimentspec").write_bytes(b"created experiment\n")
        if action == "wait":
            cancel = json.loads(sys.stdin.readline())
            assert cancel["method"] == "command/exec/terminate"
            assert cancel["params"]["processId"] == params["processId"]
            emit({"id":cancel["id"], "result":{}})
        if params["streamStdoutStderr"]:
            for pid in ("late-process", params["processId"]):
                notice("command/exec/outputDelta", processId=pid, stream="stdout", capReached=False,
                       deltaBase64=base64.b64encode(b"fixture output").decode())
        result = dict(exitCode=125 if action == "wait" else 0, stdout="", stderr="")
    else:
        raise AssertionError(request)
    emit({"id":ident, "result":result})
"""


@pytest.fixture
def peer(tmp_path, request):
    root = tmp_path / "project"
    root.mkdir()
    home = tmp_path / "fixture-home"
    home.mkdir()
    processes = []

    @contextmanager
    def launch():
        with subprocess.Popen([sys.executable, "-I", "-u", "-c", _SERVER, str(home), getattr(request, "param", "")],
                              cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as process:
            processes.append(process)
            try:
                yield process
            finally:
                process.stdin.close()
                try:
                    process.wait(2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(2)

    return launch, root, home, processes


def test_general_turn_lifecycle_and_denied_approval(peer):
    launch, root, home, processes = peer
    approvals = []
    with CodexSession.for_fixture(launch, WorkspaceGrant(root, writable=True), codex_home=home,
                                  on_approval=approvals.append) as agent:
        thread = agent.start_thread(ephemeral=False)
        assert agent.resume_thread(thread) == thread
        assert agent.start_turn("Inspect and improve two project files") == "turn-a"
        cancellation = Event()
        events = agent.turn_events(cancellation=cancellation)
        assert next(events).params["delta"] == "working"
        assert next(events).params["item"]["type"] == "commandExecution"
        cancellation.set()
        assert next(events).params["turn"]["status"] == "interrupted"
        assert list(events) == []
        assert [(notice.request_id, notice.thread_id, notice.turn_id) for notice in approvals] == [
            ("approval-a", thread, "turn-a"),
        ]
    assert processes[0].returncode == 0


def test_real_mode_has_no_provider_turn_and_rejects_cwd_outside(peer):
    launch, root, home, processes = peer
    with CodexSession.open(launch, WorkspaceGrant(root), codex_home=home) as agent:
        agent.start_thread()
        with pytest.raises(ProtocolError, match="method_not_enabled"):
            agent.start_turn("This must never be sent")
        with pytest.raises(ProtocolError, match="cwd_outside_workspace"):
            agent.command(["never-run"], cwd="..")
        with pytest.raises(ProtocolError, match="thread_not_resumable"):
            agent.resume_thread("foreign-thread")
    assert processes[0].returncode == 0


def test_general_tool_stream_and_actual_file_changes(peer):
    launch, root, home, _ = peer
    model = root / "model.modelspec"
    model.write_bytes(b"original model\n")
    unused = root / "untouched.txt"
    unused.write_bytes(b"unrelated\n")
    grant = WorkspaceGrant(root, writable=True)
    review = WorkspaceReview(grant, [model.name, "study.experimentspec", unused.name])
    output = []
    with CodexSession.open(launch, grant, codex_home=home) as agent:
        result = agent.command(["write-fixtures"], on_output=output.append)
    assert result.exit_code == 0
    assert [(event.stream, event.data) for event in output] == [("stdout", b"fixture output")]
    model_change, study_change = review.changes()
    assert "-original model\n+changed model\n" in model_change.diff
    assert study_change.before is None
    assert "+created experiment\n" in study_change.diff
    assert unused.read_bytes() == b"unrelated\n"


def test_running_command_cancel_is_correlated(peer):
    launch, root, home, _ = peer
    with CodexSession.open(launch, WorkspaceGrant(root), codex_home=home) as agent:
        cancel = Event()
        # False at admission, true at the next transport poll.
        cancel.is_set = iter((False, True)).__next__
        result = agent.command(["wait"], cancellation=cancel)
    assert result.cancellation_requested
    assert result.exit_code == 125


@pytest.mark.parametrize("peer", ["ready"], indirect=True)
def test_verified_mxc_uses_named_profile_and_streams(peer):
    launch, root, home, _ = peer
    with CodexSession.open(launch, WorkspaceGrant(root, writable=True), codex_home=home,
                           mxc_profile="pyxcybsim-development") as agent:
        assert agent.start_thread() == "thread-a"
        output = []
        assert agent.command(["inspect"], on_output=output.append).exit_code == 0
        assert [event.data for event in output] == [b"fixture output"]


@pytest.mark.parametrize("peer,error", [
    ("wrong-backend", "mxc_profile_configuration_mismatch"),
    ("not-ready", "mxc_not_ready"),
    ("wrong-thread-profile", "mxc_thread_profile_mismatch"),
], indirect=["peer"])
def test_mxc_rejects_unverified_backend_or_profile(peer, error):
    launch, root, home, processes = peer
    with pytest.raises(ProtocolError, match=error):
        with CodexSession.open(launch, WorkspaceGrant(root, writable=True), codex_home=home,
                               mxc_profile="pyxcybsim-development") as agent:
            agent.start_thread()
    assert processes[0].returncode == 0


@pytest.mark.parametrize("instructions,error,code", [
    ("disconnect fixture", Disconnected, 9),
    ("bad frame fixture", ProtocolError, 0),
])
def test_failing_peer_is_closed(peer, instructions, error, code):
    launch, root, home, processes = peer
    with pytest.raises(error):
        with CodexSession.open(launch, WorkspaceGrant(root), codex_home=home) as agent:
            agent.start_thread(instructions=instructions, timeout=2)
    assert processes[0].returncode == code


@pytest.mark.parametrize("path", ["../outside", ".git/index", ".env.local", "token.pem", "source:secret", "CON.txt"])
def test_review_never_reads_outside_or_protected_metadata(tmp_path, path):
    with pytest.raises(ValueError, match="unsafe_codex_review"):
        WorkspaceReview(WorkspaceGrant(tmp_path), [path])


@pytest.mark.parametrize("event,observed,after_event,verified", [
    ("completed", b"new\n", None, True),
    ("completed", b"new\nexternal\n", None, False),
    ("completed", b"new\n", b"external\n", False),
    ("completed", b"new\n", b"new\n", False),
    ("failed", b"new\n", None, False),
    ("shell", b"new\n", None, False),
])
def test_review_corroborates_completed_patch_without_inferring_shell_authorship(
        tmp_path, event, observed, after_event, verified):
    source = tmp_path / "sample.py"
    source.write_bytes(b"old\n")
    grant = WorkspaceGrant(tmp_path, writable=True)
    caller_revision = [1]

    def reader(path):
        return path.read_bytes(), (caller_revision[0],)

    review = WorkspaceReview(grant, ["sample.py"], reader=reader)
    source.write_bytes(observed)
    caller_revision[0] += 1
    if event != "shell":
        review.record_patch({"status": event, "changes": [{
            "path": str(source), "kind": {"type": "update"}, "diff": "@@ -1 +1 @@\n-old\n+new\n",
        }]})
    if after_event is not None:
        source.write_bytes(after_event)
        caller_revision[0] += 1
    changes, incomplete = review.inspect_changes()
    assert len(changes) == 1 and not incomplete
    assert bool(review.verified_changes(changes)) is verified


def test_review_never_offers_single_path_undo_for_delete_or_rename(tmp_path):
    source = tmp_path / "old.txt"
    dest = tmp_path / "new.txt"
    source.write_text("old\n", encoding="ascii")
    review = WorkspaceReview(WorkspaceGrant(tmp_path, writable=True), ["old.txt", "new.txt"])
    source.rename(dest)
    review.record_patch({"status": "completed", "changes": [{
        "path": str(source), "kind": {"type": "update", "move_path": str(dest)},
        "diff": "@@ -1 +1 @@\n-old\n+old\n",
    }]})
    changes, incomplete = review.inspect_changes()
    assert len(changes) == 2 and not incomplete
    assert not review.verified_changes(changes)

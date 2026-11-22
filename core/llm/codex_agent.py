"""Codex app-server workspace sessions. Real provider turns are disabled."""

from __future__ import annotations

import base64
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from time import monotonic
from uuid import uuid4

from ._codex_frames import Notice, ProtocolError, ServerRequest
from ._codex_stdio import StdioRpc

_CONTROL_METHODS = frozenset({
    "initialize", "thread/start", "thread/resume", "command/exec",
    "command/exec/terminate", "turn/interrupt",
})
_APPROVALS = {
    "item/commandExecution/requestApproval": {"decision": "decline"},
    "item/fileChange/requestApproval": {"decision": "decline"},
    "item/permissions/requestApproval": {"permissions": {}, "scope": "turn"},
}
_TURN_EVENTS = frozenset({
    "turn/started", "turn/completed", "item/started", "item/completed",
    "item/agentMessage/delta", "item/commandExecution/outputDelta", "item/fileChange/outputDelta",
})
_POLL_SECONDS = 0.1


@dataclass(frozen=True)
class WorkspaceGrant:
    """Authority selected by the host, independent of instructions and RPC text."""

    root: Path
    writable: bool = False

    def __post_init__(self):
        root = Path(self.root).resolve(strict=True)
        if not root.is_dir() or root == root.parent:
            raise ValueError("invalid_codex_workspace")
        info = root.stat()
        object.__setattr__(self, "root", root)
        object.__setattr__(self, "_identity", (info.st_dev, info.st_ino))

    def directory(self, path=None) -> Path:
        info = self.root.lstat()
        if ((info.st_dev, info.st_ino) != self._identity or self.root.resolve() != self.root
                or not stat.S_ISDIR(info.st_mode)):
            raise ProtocolError("workspace_identity_changed")
        directory = (self.root if path is None else self.root / path).resolve(strict=True)
        if not directory.is_relative_to(self.root) or not directory.is_dir():
            raise ProtocolError("cwd_outside_workspace")
        return directory

    def sandbox_policy(self) -> dict:
        if self.writable:
            return {"type": "workspaceWrite", "networkAccess": False, "writableRoots": [str(self.root)],
                    "excludeSlashTmp": True, "excludeTmpdirEnvVar": True}
        return {"type": "readOnly", "networkAccess": False}


@dataclass(frozen=True)
class ApprovalNotice:
    request_id: str | int
    method: str
    thread_id: str | None
    turn_id: str | None


@dataclass(frozen=True)
class CommandOutput:
    stream: str
    data: bytes
    cap_reached: bool | None


@dataclass(frozen=True)
class CommandResult:
    exit_code: int
    stdout: str
    stderr: str
    cancellation_requested: bool


class CodexSession:
    """One controller per connection. Launch and containment belong to the host."""

    def __init__(self, reader, writer, grant, *, fixture=False, on_approval=None):
        self.grant = grant
        self._fixture = fixture
        self._on_approval = on_approval
        self._rpc = StdioRpc(reader, writer, on_server_request=self._deny_request)
        self._threads: dict[str, bool] = {}
        self._thread_id = None
        self._turn_id = None
        self._platform_os = None

    @classmethod
    @contextmanager
    def open(cls, launch, grant, *, codex_home, on_approval=None, timeout=10):
        """Attach to a host-provided process context that owns shutdown and containment."""
        with cls._open(launch, grant, codex_home, on_approval, timeout, fixture=False) as session:
            yield session

    @classmethod
    @contextmanager
    def for_fixture(cls, launch, grant, *, codex_home, on_approval=None, timeout=10):
        """Exercise turn mapping with a deterministic protocol peer in tests."""
        with cls._open(launch, grant, codex_home, on_approval, timeout, fixture=True) as session:
            yield session

    @classmethod
    @contextmanager
    def _open(cls, launch, grant, codex_home, on_approval, timeout, *, fixture):
        session = None
        try:
            with launch() as child:
                session = cls(child.stdout, child.stdin, grant, fixture=fixture, on_approval=on_approval)
                session._initialize(codex_home, timeout)
                yield session
        finally:
            if session is not None:
                session._rpc.close()

    def _initialize(self, expected_home, timeout):
        reply = self._call("initialize", {
            "clientInfo": {"name": "pyxcybsim", "version": "1"},
            "capabilities": {"experimentalApi": False, "explicitGatewayOauth": True},
        }, timeout)
        if (not isinstance(reply, dict)
                or any(not isinstance(reply.get(key), str) or not reply[key]
                       for key in ("codexHome", "userAgent", "platformOs", "platformFamily"))
                or Path(reply["codexHome"]).resolve() != Path(expected_home).resolve()):
            raise ProtocolError("unexpected_initialized_scope")
        self._platform_os = reply["platformOs"]
        self._rpc.initialized()

    def _request(self, method, params):
        if method not in _CONTROL_METHODS and (method != "turn/start" or not self._fixture):
            raise ProtocolError("codex_method_not_enabled")
        return self._rpc.request(method, params)

    def _call(self, method, params, timeout):
        return self._rpc.response(self._request(method, params), timeout)

    def _deny_request(self, request: ServerRequest):
        decision = _APPROVALS.get(request.method)
        if decision is not None and self._on_approval is not None:
            params = request.params or {}
            self._on_approval(ApprovalNotice(request.request_id, request.method,
                                             _id(params, "threadId"), _id(params, "turnId")))
        return decision

    def _thread_params(self, instructions):
        return {"cwd": str(self.grant.directory()),
                "sandbox": "workspace-write" if self.grant.writable else "read-only",
                "approvalPolicy": "on-request" if self._fixture else "never",
                "developerInstructions": instructions}

    def _require_idle(self):
        if self._turn_id is not None:
            raise ProtocolError("codex_turn_active")

    def start_thread(self, *, instructions=None, ephemeral=True, timeout=10) -> str:
        self._require_idle()
        if len(self._threads) >= 64:
            raise ProtocolError("codex_thread_limit")
        result = self._call("thread/start", {**self._thread_params(instructions), "ephemeral": ephemeral}, timeout)
        thread_id = _nested_id(result, "thread")
        if thread_id in self._threads:
            raise ProtocolError("duplicate_codex_thread")
        self._threads[thread_id] = ephemeral
        self._thread_id = thread_id
        return thread_id

    def resume_thread(self, thread_id, *, instructions=None, timeout=10) -> str:
        self._require_idle()
        if self._threads.get(thread_id) is not False:
            raise ProtocolError("codex_thread_not_resumable")
        reply = self._call("thread/resume", {**self._thread_params(instructions), "threadId": thread_id}, timeout)
        if _nested_id(reply, "thread") != thread_id:
            raise ProtocolError("codex_resume_identity_changed")
        self._thread_id = thread_id
        return thread_id

    def start_turn(self, text, *, timeout=10) -> str:
        self._require_idle()
        if self._thread_id is None or not isinstance(text, str) or not text.strip():
            raise ProtocolError("codex_turn_requires_thread_and_input")
        result = self._call("turn/start", {
            "threadId": self._thread_id, "input": [{"type": "text", "text": text, "text_elements": []}],
            "cwd": str(self.grant.directory()), "sandboxPolicy": self.grant.sandbox_policy(),
        }, timeout)
        self._turn_id = _nested_id(result, "turn")
        return self._turn_id

    def interrupt_turn(self, *, timeout=5):
        if self._turn_id is not None:
            self._call("turn/interrupt", {"threadId": self._thread_id, "turnId": self._turn_id}, timeout)

    def turn_events(self, *, cancellation: Event, timeout=60) -> Iterator[Notice]:
        if self._turn_id is None:
            raise ProtocolError("codex_turn_not_active")
        deadline = monotonic() + timeout
        interrupted = False
        while (remaining := deadline - monotonic()) > 0:
            if cancellation.is_set() and not interrupted:
                self.interrupt_turn(timeout=min(remaining, 5))
                interrupted = True
            try:
                notice = self._rpc.event(min(remaining, _POLL_SECONDS))
            except TimeoutError:
                continue
            if notice.method not in _TURN_EVENTS:
                continue
            params = notice.params or {}
            if _id(params, "threadId") != self._thread_id:
                continue
            terminal = notice.method == "turn/completed"
            if terminal or notice.method == "turn/started":
                turn_id = _nested_id(params, "turn")
            else:
                turn_id = _id(params, "turnId")
            if turn_id != self._turn_id:
                continue
            if terminal:
                if params["turn"].get("status") not in ("completed", "interrupted", "failed"):
                    raise ProtocolError("invalid_codex_terminal_status")
                self._turn_id = None
            elif notice.method == "item/agentMessage/delta" and (
                    not isinstance(params.get("delta"), str) or not _id(params, "itemId")):
                raise ProtocolError("invalid_codex_agent_message")
            yield notice
            if terminal:
                return
        raise TimeoutError("codex_turn_deadline")

    def command(self, argv, *, cwd=None, on_output=None, cancellation=None, timeout=15) -> CommandResult:
        """Run an explicit host-selected argv through the Codex command sandbox."""
        self._require_idle()
        if (not isinstance(argv, (list, tuple)) or not argv
                or any(not isinstance(arg, str) or "\0" in arg for arg in argv)
                or not argv[0] or not 0 < timeout <= 300):
            raise ValueError("invalid_codex_command")
        if cancellation is not None and cancellation.is_set():
            raise InterruptedError("codex_command_cancelled_before_start")
        # The pinned Windows sandbox supports buffered commands only. Keep the
        # transport frame limit even when the server owns the output cap.
        windows = self._platform_os == "windows"
        process_id = uuid4().hex
        params = {"command": argv, "cwd": str(self.grant.directory(cwd)),
                  "sandboxPolicy": self.grant.sandbox_policy(), "timeoutMs": max(1, int(timeout * 1000))}
        if not windows:
            params.update(processId=process_id, streamStdoutStderr=on_output is not None, outputBytesCap=64 * 1024)
        elif cancellation is not None:
            raise ProtocolError("windows_buffered_command_requires_deadline")
        request = self._request("command/exec", params)
        terminate_request = None

        def on_notice(notice):
            if on_output is not None and notice.method == "command/exec/outputDelta":
                output = _command_output(notice.params or {}, process_id)
                if output is not None:
                    on_output(output)

        def on_poll():
            nonlocal terminate_request
            if terminate_request is None and cancellation is not None and cancellation.is_set():
                terminate_request = self._request("command/exec/terminate", {"processId": process_id})

        result = self._rpc.response(request, timeout + 2, on_notice=on_notice, on_poll=on_poll)
        if terminate_request is not None:
            self._rpc.response(terminate_request, 2)
        if (not isinstance(result, dict) or type(result.get("exitCode")) is not int
                or not all(isinstance(result.get(key), str) for key in ("stdout", "stderr"))):
            raise ProtocolError("invalid_codex_command_response")
        if windows and on_output is not None:
            for stream in ("stdout", "stderr"):
                if result[stream]:
                    on_output(CommandOutput(stream, result[stream].encode("utf-8"), None))
        return CommandResult(result["exitCode"], result["stdout"], result["stderr"], terminate_request is not None)


def _command_output(params, process_id):
    if _id(params, "processId") != process_id:
        return None
    stream = params.get("stream")
    cap_reached = params.get("capReached")
    if stream not in ("stdout", "stderr") or type(cap_reached) is not bool:
        raise ProtocolError("invalid_codex_command_output")
    try:
        data = base64.b64decode(params["deltaBase64"], validate=True)
    except (ValueError, TypeError, KeyError):
        raise ProtocolError("invalid_codex_command_output") from None
    return CommandOutput(stream, data, cap_reached)


def _id(obj, key):
    value = obj.get(key) if isinstance(obj, dict) else None
    return value if isinstance(value, str) and value else None


def _nested_id(obj, key):
    item = obj.get(key) if isinstance(obj, dict) else None
    result = _id(item, "id")
    if result is None:
        raise ProtocolError(f"invalid_codex_{key}_identity")
    return result

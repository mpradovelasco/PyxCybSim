"""Codex app-server workspace sessions with explicit turn authority."""

from __future__ import annotations

import base64
import stat
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from re import fullmatch
from threading import Event
from time import monotonic
from uuid import uuid4

from ._codex_frames import Notice, ProtocolError, ServerRequest
from ._codex_stdio import StdioRpc

_CONTROL_METHODS = frozenset({
    "initialize", "thread/start", "thread/read", "thread/resume", "thread/delete", "command/exec",
    "command/exec/terminate", "turn/interrupt",
})
_MXC_PROFILES = frozenset({"pyxcybsim-development", "pyxcybsim-confidential"})
LOCAL_TOOL_NETWORK_PROFILE = "pyxcybsim-local-network-tool"
_MXC_PREFLIGHT_METHODS = frozenset({"config/read", "windowsSandbox/readiness"})
_APPROVALS = {
    "item/commandExecution/requestApproval": {"decision": "decline"},
    "item/fileChange/requestApproval": {"decision": "decline"},
    "item/permissions/requestApproval": {"permissions": {}, "scope": "turn"},
}
_TURN_EVENTS = frozenset({
    "turn/started", "turn/completed", "item/started", "item/completed",
    "item/agentMessage/delta", "item/commandExecution/outputDelta", "item/fileChange/outputDelta", "model/rerouted",
})
_POLL_SECONDS = 0.1


_TURN_ERROR_CODES = frozenset({
    "contextWindowExceeded", "sessionBudgetExceeded", "usageLimitExceeded", "rateLimitExceeded",
    "flexUnavailable", "serverOverloaded", "modelNotFound", "policyCapacityUnavailable",
    "cyberPolicy", "misalignmentPolicyViolation", "tooManyDenials", "internalServerError",
    "unauthorized", "badRequest", "threadRollbackFailed", "sandboxError", "other",
})
_HTTP_TURN_ERRORS = frozenset({
    "httpConnectionFailed", "responseStreamConnectionFailed", "responseStreamDisconnected",
    "responseTooManyFailedAttempts",
})
TURN_ERROR_CATEGORIES = _TURN_ERROR_CODES | _HTTP_TURN_ERRORS | {"activeTurnNotSteerable", "none", "unclassified"}


def turn_error_facts(error):
    """Project only the structured v2 CodexErrorInfo fields used for diagnostics."""
    info = error.get("codexErrorInfo") if isinstance(error, dict) else None
    code = "none" if error is None else "unclassified"
    http_status = None
    if isinstance(info, str) and info in _TURN_ERROR_CODES:
        code = info
    elif isinstance(info, dict) and len(info) == 1:
        variant, detail = next(iter(info.items()))
        if variant in _HTTP_TURN_ERRORS and isinstance(detail, dict):
            code = variant
            status = detail.get("httpStatusCode")
            if type(status) is int and 100 <= status <= 599:
                http_status = status
        elif variant == "activeTurnNotSteerable":
            code = variant
    return {"codex_error": code, "codex_http_status": http_status}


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

    siwc_provider = "pyxcybsim_siwc_fixture"

    def __init__(self, reader, writer, grant, *, fixture=False, on_approval=None, mxc_profile=None,
                 loopback_port=None, siwc_fixture=False, ipv6=False):
        accepted_profile = mxc_profile in _MXC_PROFILES or siwc_fixture and mxc_profile == LOCAL_TOOL_NETWORK_PROFILE
        if mxc_profile is not None and (not accepted_profile or not grant.writable or fixture):
            raise ValueError("invalid_mxc_workspace_profile")
        self.grant = grant
        self._fixture = fixture
        self._mxc_profile = mxc_profile
        self._loopback_port = loopback_port
        self._loopback_host = "[::1]" if ipv6 else "127.0.0.1"
        self._siwc_fixture = siwc_fixture
        self.session_model = None
        self._on_approval = on_approval
        self._rpc = StdioRpc(reader, writer, on_server_request=self._deny_request)
        self._threads: dict[str, bool] = {}
        self._thread_id = None
        self._turn_id = None
        self._platform_os = None

    @classmethod
    @contextmanager
    def open(cls, launch, grant, *, codex_home, on_approval=None, timeout=10, mxc_profile=None):
        """Use a host-managed process and, optionally, its explicitly provisioned MXC profile."""
        with cls._open(launch, grant, codex_home, on_approval, timeout,
                       fixture=False, mxc_profile=mxc_profile) as session:
            yield session

    @classmethod
    @contextmanager
    def for_loopback(cls, launch, grant, *, codex_home, port, mxc_profile, on_approval=None, timeout=20):
        """Admit turns only with a checked local provider and effective MXC profile."""
        if (mxc_profile not in _MXC_PROFILES or type(port) is not int or not 1 <= port <= 65535):
            raise ValueError("invalid_codex_loopback_authority")
        with cls._open(launch, grant, codex_home, on_approval, timeout,
                       fixture=False, mxc_profile=mxc_profile, loopback_port=port) as session:
            yield session

    @classmethod
    @contextmanager
    def for_fixture(cls, launch, grant, *, codex_home, on_approval=None, timeout=10):
        """Exercise turn mapping with a deterministic protocol peer in tests."""
        with cls._open(launch, grant, codex_home, on_approval, timeout, fixture=True) as session:
            yield session

    @classmethod
    @contextmanager
    def for_siwc_fixture(cls, launch, grant, *, codex_home, port, mxc_profile, on_approval=None, timeout=20,
                         ipv6=False):
        """Exercise the SIWC provider shape against a synthetic loopback listener."""
        if (mxc_profile not in (*_MXC_PROFILES, LOCAL_TOOL_NETWORK_PROFILE)
                or type(port) is not int or not 1 <= port <= 65535):
            raise ValueError("invalid_siwc_loopback_authority")
        with cls._open(launch, grant, codex_home, on_approval, timeout, fixture=False,
                       mxc_profile=mxc_profile, loopback_port=port, siwc_fixture=True, ipv6=ipv6) as session:
            yield session

    @classmethod
    @contextmanager
    def _open(cls, launch, grant, codex_home, on_approval, timeout, *, fixture, mxc_profile=None,
              loopback_port=None, siwc_fixture=False, ipv6=False):
        session = None
        try:
            with launch() as child:
                session = cls(child.stdout, child.stdin, grant, fixture=fixture,
                              on_approval=on_approval, mxc_profile=mxc_profile, loopback_port=loopback_port,
                              siwc_fixture=siwc_fixture, ipv6=ipv6)
                session._initialize(codex_home, timeout)
                yield session
        finally:
            if session is not None:
                session._rpc.close()

    def _initialize(self, expected_home, timeout):
        client_info = ({"name": "PyxCybSim", "title": "PyxCybSim", "version": "1"}
                       if self._siwc_fixture else {"name": "pyxcybsim", "version": "1"})
        reply = self._call("initialize", {
            "clientInfo": client_info,
            "capabilities": {"experimentalApi": self._mxc_profile is not None, "explicitGatewayOauth": True},
        }, timeout)
        if (not isinstance(reply, dict)
                or any(not isinstance(reply.get(key), str) or not reply[key]
                       for key in ("codexHome", "userAgent", "platformOs", "platformFamily"))
                or Path(reply["codexHome"]).resolve() != Path(expected_home).resolve()):
            raise ProtocolError("unexpected_initialized_scope")
        self._platform_os = reply["platformOs"]
        self._rpc.initialized()
        if self._mxc_profile is not None:
            self._verify_mxc(timeout)

    def _verify_mxc(self, timeout):
        if self._platform_os != "windows":
            raise ProtocolError("mxc_requires_windows")
        reply = self._call("config/read", {"cwd": str(self.grant.directory()), "includeLayers": False}, timeout)
        config = reply.get("config") if isinstance(reply, dict) else None
        windows = config.get("windows") if isinstance(config, dict) else None
        if (not isinstance(windows, dict) or windows.get("sandbox") != "mxc"
                or config.get("default_permissions") != self._mxc_profile
                or config.get("approval_policy") != "never"):
            raise ProtocolError("mxc_profile_configuration_mismatch")
        if _id(self._call("windowsSandbox/readiness", {}, timeout), "status") != "ready":
            raise ProtocolError("mxc_not_ready")
        if self._loopback_port is not None:
            providers = config.get("model_providers")
            name = self.siwc_provider if self._siwc_fixture else "pyxcybsim_loopback"
            provider = providers.get(name) if isinstance(providers, dict) else None
            if (config.get("model_provider") != name
                    or not isinstance(provider, dict)
                    or provider.get("base_url") != f"http://{self._loopback_host}:{self._loopback_port}/v1"
                    or provider.get("requires_openai_auth") is not False
                    or provider.get("env_key") != "ACCESS_TOKEN"
                    or provider.get("supports_websockets") is not False
                    or provider.get("wire_api") != "responses"
                    or any(provider.get(key) for key in ("auth", "aws", "gateway_oauth", "http_headers",
                                                         "env_http_headers", "query_params", "model_catalog_url"))
                    or provider.get("experimental_bearer_token") is not None):
                raise ProtocolError("codex_local_provider_mismatch")

    def _request(self, method, params):
        if (method not in _CONTROL_METHODS
                and not (method == "turn/start" and (self._fixture or getattr(self, "_loopback_port", None)))
                and not (method == "model/list" and (self._fixture or getattr(self, "_siwc_fixture", False)))
                and not (method in _MXC_PREFLIGHT_METHODS and self._mxc_profile is not None)):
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
        authority = ({"permissions": self._mxc_profile} if self._mxc_profile is not None else
                     {"sandbox": "workspace-write" if self.grant.writable else "read-only"})
        params = {"cwd": str(self.grant.directory()),
                **authority,
                "approvalPolicy": "on-request" if self._fixture else "never",
                "developerInstructions": instructions}
        if self._loopback_port is not None:
            params["environments"] = [{"environmentId": "local", "cwd": params["cwd"]}]
        return params

    def _require_thread_profile(self, reply):
        if self._mxc_profile is not None:
            active = reply.get("activePermissionProfile") if isinstance(reply, dict) else None
            if _id(active, "id") != self._mxc_profile:
                raise ProtocolError("mxc_thread_profile_mismatch")
        if self._siwc_fixture and _id(reply, "modelProvider") != self.siwc_provider:
            raise ProtocolError("siwc_thread_provider_mismatch")
        self.session_model = _id(reply, "model")

    def _resume_params(self, thread_id, instructions):
        params = self._thread_params(instructions)
        # These selections apply to thread/start in the pinned v2 schema.
        params.pop("environments", None)
        params.pop("allowProviderModelFallback", None)
        return {**params, "threadId": thread_id}

    def model_catalog(self, *, timeout=10):
        self._require_idle()
        rows, cursor, seen = [], None, set()
        for _ in range(8):
            reply = self._call("model/list", {"includeHidden": False, "limit": 100, "cursor": cursor}, timeout)
            data = reply.get("data") if isinstance(reply, dict) else None
            if not isinstance(data, list) or len(data) > 100 or not all(isinstance(row, dict) for row in data):
                raise ProtocolError("invalid_codex_model_catalog")
            rows.extend(data)
            cursor = reply.get("nextCursor")
            if cursor is None:
                return tuple(rows)
            if not isinstance(cursor, str) or not cursor or len(cursor) > 1024 or cursor in seen:
                break
            seen.add(cursor)
        raise ProtocolError("invalid_codex_model_pagination")

    def _require_idle(self):
        if self._turn_id is not None:
            raise ProtocolError("codex_turn_active")

    def start_thread(self, *, instructions=None, ephemeral=True, timeout=10, model=None,
                     dispatch=nullcontext, on_poll=None) -> str:
        self._require_idle()
        if len(self._threads) >= 64:
            raise ProtocolError("codex_thread_limit")
        params = {**self._thread_params(instructions), "ephemeral": ephemeral}
        if model is not None:
            params["model"] = model
        with dispatch():
            request = self._request("thread/start", params)
        result = self._rpc.response(request, timeout, on_poll=on_poll)
        self._require_thread_profile(result)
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
        reply = self._call("thread/resume", self._resume_params(thread_id, instructions), timeout)
        self._require_thread_profile(reply)
        if _nested_id(reply, "thread") != thread_id:
            raise ProtocolError("codex_resume_identity_changed")
        self._thread_id = thread_id
        return thread_id

    def inspect_retained_thread(self, thread_id, *, timeout=10):
        """Validate metadata without loading the server-owned conversation."""
        self._require_idle()
        if not isinstance(thread_id, str) or not fullmatch(
                r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", thread_id):
            raise ProtocolError("invalid_retained_thread_id")
        root = self.grant.directory()
        reply = self._call("thread/read", {"threadId": thread_id, "includeTurns": False}, timeout)
        self._require_retained_thread(reply, thread_id, root)

    @staticmethod
    def _require_retained_thread(reply, thread_id, root):
        if _nested_id(reply, "thread") != thread_id:
            raise ProtocolError("retained_thread_identity_changed")
        thread = reply["thread"]
        cwd = _id(thread, "cwd")
        if (thread.get("ephemeral") is not False or cwd is None or not Path(cwd).is_absolute()
                or Path(cwd) != root):
            raise ProtocolError("retained_thread_scope_mismatch")

    def open_retained_thread(self, thread_id, *, instructions=None, timeout=10,
                             dispatch=nullcontext, on_poll=None) -> str:
        """Reattach only a host-selected, persisted thread in the bound project."""
        self.inspect_retained_thread(thread_id, timeout=timeout)
        with dispatch():
            request = self._request("thread/resume", {**self._resume_params(thread_id, instructions),
                                                      "excludeTurns": True})
        reply = self._rpc.response(request, timeout, on_poll=on_poll)
        self._require_thread_profile(reply)
        self._require_retained_thread(reply, thread_id, self.grant.directory())
        self._threads[thread_id] = False
        self._thread_id = thread_id
        return thread_id

    def delete_retained_thread(self, thread_id, *, timeout=10):
        """Delete a persisted thread after validating ownership against the current grant."""
        self.inspect_retained_thread(thread_id, timeout=timeout)
        if self._call("thread/delete", {"threadId": thread_id}, timeout) != {}:
            raise ProtocolError("invalid_retained_thread_delete_response")
        self._threads.pop(thread_id, None)
        if self._thread_id == thread_id:
            self._thread_id = None

    def start_turn(self, text, *, timeout=10, model=None, effort=None, dispatch=nullcontext, on_poll=None) -> str:
        self._require_idle()
        if self._thread_id is None or not isinstance(text, str) or not text.strip():
            raise ProtocolError("codex_turn_requires_thread_and_input")
        cwd = str(self.grant.directory())
        if self._loopback_port is not None:
            self._verify_mxc(timeout)
            authority = {"permissions": self._mxc_profile, "approvalPolicy": "never",
                         "environments": [{"environmentId": "local", "cwd": cwd}]}
        else:
            authority = {"sandboxPolicy": self.grant.sandbox_policy()}
        if model is not None:
            authority["model"] = model
        if effort is not None:
            authority["effort"] = effort
        params = {
            "threadId": self._thread_id, "input": [{"type": "text", "text": text, "text_elements": []}],
            "cwd": cwd, **authority,
        }
        with self._turn_dispatch_context(dispatch, params):
            request = self._request("turn/start", params)
        result = self._rpc.response(request, timeout, on_poll=on_poll)
        self._turn_id = _nested_id(result, "turn")
        return self._turn_id

    def _turn_dispatch_context(self, dispatch, _params):
        return dispatch()

    def interrupt_turn(self, *, timeout=5):
        if self._turn_id is not None:
            self._call("turn/interrupt", {"threadId": self._thread_id, "turnId": self._turn_id}, timeout)

    def turn_events(self, *, cancellation: Event, timeout=60, on_poll=None, on_diagnostic=None) -> Iterator[Notice]:
        try:
            with ExitStack() as pending:
                yield from self._turn_events(cancellation=cancellation, timeout=timeout, on_poll=on_poll,
                                             on_diagnostic=on_diagnostic, pending=pending)
        finally:
            if on_diagnostic is not None:
                on_diagnostic("app-server-jsonl-flow", **self._rpc.flow_metrics())

    def _turn_events(self, *, cancellation, timeout, on_poll, on_diagnostic, pending):
        if self._turn_id is None:
            raise ProtocolError("codex_turn_not_active")
        deadline = monotonic() + timeout
        interrupt_request = None
        interrupt_deadline = None
        awaiting_terminal_ack = None
        reported_mismatches = set()
        while (remaining := deadline - monotonic()) > 0:
            if on_poll is not None:
                on_poll()
            if cancellation.is_set() and interrupt_deadline is None:
                if on_diagnostic is not None:
                    on_diagnostic("app-server-interrupt-started")
                interrupt_request = self._request("turn/interrupt", {
                    "threadId": self._thread_id, "turnId": self._turn_id,
                })
                pending.callback(self._rpc.abandon_response, interrupt_request)
                interrupt_deadline = min(deadline, monotonic() + 5)
            if interrupt_request is not None and self._rpc.response_ready(interrupt_request):
                self._rpc.response(interrupt_request, timeout=0)
                interrupt_request = None
                if on_diagnostic is not None:
                    on_diagnostic("app-server-interrupt-ack")
                if awaiting_terminal_ack is not None:
                    yield awaiting_terminal_ack
                    return
            if interrupt_request is not None and monotonic() >= interrupt_deadline:
                raise TimeoutError("codex_interrupt_deadline")
            try:
                poll = min(remaining, _POLL_SECONDS)
                if interrupt_request is None:
                    notice = self._rpc.event(poll)
                else:
                    notice = self._rpc.event(poll, until_response=interrupt_request)
            except TimeoutError:
                continue
            if notice is None or awaiting_terminal_ack is not None:
                continue
            error_notice = notice.method == "error" and on_diagnostic is not None
            if notice.method not in _TURN_EVENTS and not error_notice:
                continue
            params = notice.params or {}
            if _id(params, "threadId") != self._thread_id:
                if on_diagnostic and "thread" not in reported_mismatches:
                    on_diagnostic("app-server-correlation", mismatch="thread")
                    reported_mismatches.add("thread")
                continue
            terminal = notice.method == "turn/completed"
            if terminal or notice.method == "turn/started":
                turn_id = _nested_id(params, "turn")
            else:
                turn_id = _id(params, "turnId")
            if turn_id != self._turn_id:
                if on_diagnostic and "turn" not in reported_mismatches:
                    on_diagnostic("app-server-correlation", mismatch="turn")
                    reported_mismatches.add("turn")
                continue
            if error_notice:
                retry = params.get("willRetry")
                on_diagnostic("app-server-error", will_retry=retry if type(retry) is bool else None,
                              **turn_error_facts(params.get("error")))
                continue
            if terminal:
                turn = params["turn"]
                if turn.get("status") not in ("completed", "interrupted", "failed"):
                    raise ProtocolError("invalid_codex_terminal_status")
                self._turn_id = None
                if on_diagnostic:
                    on_diagnostic("app-server-terminal", status=turn["status"], **turn_error_facts(turn.get("error")))
                if interrupt_request is not None:
                    awaiting_terminal_ack = notice
                    continue
            elif notice.method == "item/agentMessage/delta" and (
                    not isinstance(params.get("delta"), str) or not _id(params, "itemId")):
                raise ProtocolError("invalid_codex_agent_message")
            elif notice.method == "model/rerouted" and not all(_id(params, key) for key in ("fromModel", "toModel")):
                raise ProtocolError("invalid_codex_model_reroute")
            yield notice
            if terminal:
                return
        raise TimeoutError("codex_turn_deadline")

    def command(self, argv, *, cwd=None, on_output=None, cancellation=None, timeout=15,
                output_bytes_cap=64 * 1024, dispatch=nullcontext) -> CommandResult:
        """Run an explicit host-selected argv through the Codex command sandbox."""
        self._require_idle()
        if (not isinstance(argv, (list, tuple)) or not argv
                or any(not isinstance(arg, str) or "\0" in arg for arg in argv)
                or not argv[0] or not 0 < timeout <= 300
                or type(output_bytes_cap) is not int or not 1 <= output_bytes_cap <= 16 * 1024 * 1024
                or on_output is None and output_bytes_cap > 64 * 1024):
            raise ValueError("invalid_codex_command")
        if cancellation is not None and cancellation.is_set():
            raise InterruptedError("codex_command_cancelled_before_start")
        # Legacy Windows backends are buffered; verified MXC supports streaming
        # and process control with the same bounded transport as other platforms.
        buffered = self._platform_os == "windows" and self._mxc_profile is None
        authority = ({"permissionProfile": self._mxc_profile} if self._mxc_profile is not None else
                     {"sandboxPolicy": self.grant.sandbox_policy()})
        process_id = uuid4().hex
        params = {"command": argv, "cwd": str(self.grant.directory(cwd)),
                  **authority, "timeoutMs": max(1, int(timeout * 1000))}
        if not buffered:
            params.update(processId=process_id, streamStdoutStderr=on_output is not None,
                          outputBytesCap=output_bytes_cap)
        elif cancellation is not None:
            raise ProtocolError("windows_buffered_command_requires_deadline")
        with dispatch():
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
        if buffered and on_output is not None:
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

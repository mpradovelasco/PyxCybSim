"""Codex app-server workspace sessions with explicit turn authority."""

from __future__ import annotations

import base64
import stat
from collections.abc import Iterator
from concurrent.futures import Future
from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from re import fullmatch
from threading import Event
from time import monotonic
from uuid import uuid4

from ._codex_frames import Notice, ProtocolError, ResponseError, ServerRequest
from ._codex_stdio import MAX_PENDING, StdioRpc
from .codex_usage import UsageAccountDisplay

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
_NORMAL_DECISIONS = ("accept", "acceptForSession", "decline", "cancel")
_NATIVE_SANDBOXES = {"read-only": "readOnly", "workspace-write": "workspaceWrite"}
_NATIVE_APPROVAL_POLICIES = frozenset({"on-request", "untrusted", "never"})
NATIVE_OFFLINE_PROVIDER = "pyxcybsim_native_offline"
_NATIVE_STATUS_METHODS = frozenset({"config/read", "account/read", "model/list"})
_TURN_EVENTS = frozenset({
    "turn/started", "turn/completed", "item/started", "item/completed",
    "item/agentMessage/delta", "item/commandExecution/outputDelta", "item/fileChange/outputDelta", "model/rerouted",
})
_POLL_SECONDS = 0.1
_INTERRUPT_SECONDS = 5


def native_bootstrap_approval(policy):
    """Codex 0.167.1 accepts untrusted in thread RPCs but rejects it in TOML."""
    return "on-request" if policy == "untrusted" else policy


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
class NativeApproval:
    """One pending decision from app-server, with exactly the native wire choices."""

    method: str
    details: dict
    choices: tuple[tuple[str, dict], ...]
    reply: Future


@dataclass(frozen=True)
class NativeToolCall:
    thread_id: str
    turn_id: str
    call_id: str
    namespace: str | None
    tool: str
    arguments: object


def _native_choices(method, params):
    if method == "item/permissions/requestApproval":
        permissions = params.get("permissions")
        if not isinstance(permissions, dict):
            raise ProtocolError("invalid_codex_permission_request")
        return (("Allow for this turn", {"permissions": permissions, "scope": "turn"}),
                ("Allow for this session", {"permissions": permissions, "scope": "session"}),
                ("Decline", _APPROVALS[method]))
    labels = dict(zip(_NORMAL_DECISIONS, ("Allow once", "Allow for this session", "Decline", "Cancel")))
    proposed = {}
    if method == "item/commandExecution/requestApproval":
        amendment = params.get("proposedExecpolicyAmendment")
        if isinstance(amendment, dict):
            proposed["acceptWithExecpolicyAmendment"] = (
                "Allow and update command policy", "execpolicy_amendment", [amendment])
        amendments = params.get("proposedNetworkPolicyAmendments")
        if isinstance(amendments, list):
            proposed["applyNetworkPolicyAmendment"] = (
                "Apply network policy", "network_policy_amendment", amendments)
    offered = params.get("availableDecisions")
    if offered is None:
        offered = list(_NORMAL_DECISIONS)
        for name, (_, wire, values) in proposed.items():
            offered.extend({name: {wire: value}} for value in values if isinstance(value, dict))
    if not isinstance(offered, list):
        raise ProtocolError("invalid_codex_approval_decisions")
    choices = []
    for decision in offered:
        if isinstance(decision, str) and decision in labels:
            choices.append((labels[decision], {"decision": decision}))
        elif isinstance(decision, dict) and len(decision) == 1:
            name, data = next(iter(decision.items()))
            if name in proposed and isinstance(data, dict):
                label, wire, values = proposed[name]
                amendment = data.get(wire)
                if isinstance(amendment, dict) and amendment in values:
                    subject = amendment.get("host") or amendment.get("command")
                    action = amendment.get("action")
                    description = ": ".join(str(part) for part in (label, action, subject) if part)
                    choices.append((description, {"decision": decision}))
    return tuple(choices)


def _cancelled_native_approval(method, choices):
    if method == "item/permissions/requestApproval":
        return _APPROVALS[method]
    for decision in ("cancel", "decline"):
        for _, reply in choices:
            if reply.get("decision") == decision:
                return reply
    raise ProtocolError("codex_approval_has_no_negative_decision")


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


@dataclass(frozen=True)
class NativeAccountStatus:
    kind: str | None
    requires_authentication: bool
    managed_available: bool = False
    display: UsageAccountDisplay | None = None

    @property
    def synthetic_available(self):
        return self.kind is None and not self.requires_authentication

    @property
    def available(self):
        return self.synthetic_available or self.managed_available


@dataclass(frozen=True)
class NativeModel:
    name: str
    efforts: tuple[str, ...]
    default_effort: str


@dataclass(frozen=True)
class NativeThreadStatus:
    thread_id: str
    provider: str
    model: str | None
    effort: str | None
    status: str


class CodexSession:
    """One controller per connection. Launch and containment belong to the host."""

    siwc_provider = "pyxcybsim_siwc_fixture"
    native_provider = NATIVE_OFFLINE_PROVIDER
    experimental_account = False
    _native_policy = None
    _native_tools = None
    _consume_notice = None
    _stop_native_tools = None
    native_retry_policy = "native"

    def __init__(self, reader, writer, grant, *, fixture=False, on_approval=None, mxc_profile=None,
                 loopback_port=None, siwc_fixture=False, ipv6=False, native_policy=None,
                 native_tools=None, native_retry_policy="native"):
        accepted_profile = mxc_profile in _MXC_PROFILES or siwc_fixture and mxc_profile == LOCAL_TOOL_NETWORK_PROFILE
        if mxc_profile is not None and (not accepted_profile or not grant.writable or fixture):
            raise ValueError("invalid_mxc_workspace_profile")
        self.grant = grant
        self._fixture = fixture
        self._mxc_profile = mxc_profile
        self._loopback_port = loopback_port
        self._loopback_host = "[::1]" if ipv6 else "127.0.0.1"
        self._siwc_fixture = siwc_fixture
        self._native_policy = native_policy
        self._native_tools = native_tools
        self.native_retry_policy = native_retry_policy
        self._tool_replies: set[Future] = set()
        self._starting_tools = None
        self._stop_native_tools = None
        self._accept_native_tools = False
        self.session_model = None
        self._on_approval = on_approval
        self._rpc = StdioRpc(reader, writer, on_server_request=(
            self._native_request if native_policy is not None else self._deny_request),
            consume_notice=self._consume_notice)
        self._threads: dict[str, bool] = {}
        self._thread_id = None
        self._turn_id = None
        self._starting_approvals = None
        self._file_change_requests = {}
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
    def for_native_offline(cls, launch, grant, *, codex_home, port, sandbox, approval, on_approval,
                           native_tools=None, native_retry_policy="native", timeout=20):
        """Use native policies over a verified synthetic provider and isolated Codex home."""
        if (sandbox not in _NATIVE_SANDBOXES or approval not in _NATIVE_APPROVAL_POLICIES
                or type(port) is not int or not 1 <= port <= 65535 or not callable(on_approval)
                or native_retry_policy not in ("native", "finite", "off")):
            raise ValueError("invalid_codex_native_offline_authority")
        with cls._open(launch, grant, codex_home, on_approval, timeout, fixture=False, loopback_port=port,
                       native_policy=(sandbox, approval), native_tools=native_tools,
                       native_retry_policy=native_retry_policy) as session:
            yield session

    @classmethod
    @contextmanager
    def _open(cls, launch, grant, codex_home, on_approval, timeout, *, fixture, mxc_profile=None,
              loopback_port=None, siwc_fixture=False, ipv6=False, native_policy=None, native_tools=None,
              native_retry_policy="native"):
        session = None
        try:
            with launch() as child:
                session = cls(child.stdout, child.stdin, grant, fixture=fixture,
                              on_approval=on_approval, mxc_profile=mxc_profile, loopback_port=loopback_port,
                              siwc_fixture=siwc_fixture, ipv6=ipv6, native_policy=native_policy,
                              native_tools=native_tools, native_retry_policy=native_retry_policy)
                try:
                    session._initialize(codex_home, timeout)
                    yield session
                finally:
                    session._cancel_native_tools()
        finally:
            if session is not None:
                session._rpc.close()

    def _initialize(self, expected_home, timeout):
        client_info = ({"name": "PyxCybSim", "title": "PyxCybSim", "version": "1"}
                       if self._siwc_fixture else {"name": "pyxcybsim", "version": "1"})
        reply = self._call("initialize", {
            "clientInfo": client_info,
            "capabilities": {"experimentalApi": (self._mxc_profile is not None or self._native_tools is not None
                                                 or self.experimental_account),
                             "explicitGatewayOauth": True},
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
        elif self._native_policy is not None:
            self._verify_native_config(timeout)

    def _verify_native_config(self, timeout):
        self._verify_native_offline(timeout)

    def _verify_native_retry_policy(self, config):
        if self.native_retry_policy == "native":
            return
        features = config.get("features")
        if not isinstance(features, dict) or features.get("unbounded_connection_retries") is not False:
            raise ProtocolError("codex_native_retry_policy_mismatch")

    def _verify_native_offline(self, timeout):
        reply = self._call("config/read", {"cwd": str(self.grant.directory()), "includeLayers": False}, timeout)
        config = reply.get("config") if isinstance(reply, dict) else None
        if not isinstance(config, dict):
            raise ProtocolError("invalid_codex_native_config")
        providers = config.get("model_providers")
        name = NATIVE_OFFLINE_PROVIDER
        provider = providers.get(name) if isinstance(providers, dict) else None
        sandbox, approval = self._native_policy
        windows = config.get("windows")
        if (self._platform_os != "windows" or config.get("model_provider") != name
                or config.get("sandbox_mode") != sandbox
                or config.get("approval_policy") != native_bootstrap_approval(approval)
                or not isinstance(windows, dict) or windows.get("sandbox") != "mxc"
                or not isinstance(provider, dict)
                or provider.get("base_url") != f"http://127.0.0.1:{self._loopback_port}/v1"
                or provider.get("wire_api") != "responses" or provider.get("requires_openai_auth") is not False
                or provider.get("supports_websockets") is not False
                or any(provider.get(key) is not None for key in
                       ("auth", "aws", "gateway_oauth", "experimental_bearer_token", "model_catalog_url"))
                or any(provider.get(key) for key in ("http_headers", "env_http_headers", "query_params"))
                or provider.get("env_key") != "PYX_CODEX_OFFLINE_CAPABILITY"):
            raise ProtocolError("codex_native_offline_config_mismatch")
        self._verify_native_retry_policy(config)
        if self.native_retry_policy == "off" and any(
                type(provider.get(key)) is not int or provider[key] != 0
                for key in ("request_max_retries", "stream_max_retries")):
            raise ProtocolError("codex_native_retry_policy_mismatch")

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
                and not (method in _MXC_PREFLIGHT_METHODS and self._mxc_profile is not None)
                and not (method in _NATIVE_STATUS_METHODS and self._native_policy is not None)):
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

    def _native_request(self, request: ServerRequest):
        params = request.params or {}
        method = request.method
        if method == "item/tool/call" and self._native_tools is not None:
            return self._native_tool_request(params)
        if method not in _APPROVALS:
            return None
        turn_id, item_id = _id(params, "turnId"), _id(params, "itemId")
        if (_id(params, "threadId") != self._thread_id or not turn_id or not item_id
                or (turn_id != self._turn_id and self._starting_approvals is None)):
            raise ProtocolError("codex_approval_identity_mismatch")
        choices = _native_choices(method, params)
        if not choices:
            raise ProtocolError("codex_approval_decisions_unsupported")
        if self._stop_native_tools is not None and self._stop_native_tools.is_set():
            return _cancelled_native_approval(method, choices)
        reply = Future()
        details = params
        if method == "item/fileChange/requestApproval" and item_id in self._file_change_requests:
            details = {**params, "changes": self._file_change_requests[item_id]}
        approval = NativeApproval(method, details, choices, reply)
        if self._starting_approvals is not None:
            if len(self._starting_approvals) >= MAX_PENDING:
                raise ProtocolError("codex_starting_approval_overflow")
            self._starting_approvals.append((turn_id, approval))
        else:
            self._on_approval(approval)
        return reply

    def _native_tool_request(self, params):
        thread, turn = _id(params, "threadId"), _id(params, "turnId")
        call, name = _id(params, "callId"), _id(params, "tool")
        namespace, arguments = params.get("namespace"), params.get("arguments")
        if (not thread or thread != self._thread_id or not turn or not call or not name
                or (namespace is not None and not isinstance(namespace, str))
                or (turn != self._turn_id and self._starting_tools is None)):
            raise ProtocolError("invalid_native_tool_call")
        if (not self._accept_native_tools or
                self._stop_native_tools is not None and self._stop_native_tools.is_set()):
            return {"success": False, "contentItems": [{"type": "inputText", "text": "Turn cancelled."}]}
        invocation = NativeToolCall(thread, turn, call, namespace, name, arguments)
        self._tool_replies = {reply for reply in self._tool_replies if not reply.done()}
        reply = Future()
        if self._starting_tools is not None:
            if len(self._starting_tools) >= MAX_PENDING:
                raise ProtocolError("codex_starting_tool_overflow")
            self._starting_tools.append((invocation, reply))
        else:
            self._native_tools.dispatch(invocation, reply, self._stop_native_tools)
        self._tool_replies.add(reply)
        return reply

    def _cancel_native_tools(self):
        if self._native_tools is None:
            return
        self._accept_native_tools = False
        for reply in self._tool_replies:
            reply.cancel()
        self._tool_replies.clear()

    def _thread_params(self, instructions):
        if self._native_policy is not None:
            sandbox, approval = self._native_policy
            return {"cwd": str(self.grant.directory()), "sandbox": sandbox, "approvalPolicy": approval,
                    "approvalsReviewer": "user", "developerInstructions": instructions}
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
        if self._native_policy is not None:
            sandbox, approval = self._native_policy
            cwd = _id(reply, "cwd")
            if (_id(reply, "modelProvider") != self.native_provider
                    or _id(reply, "approvalPolicy") != approval or _id(reply, "approvalsReviewer") != "user"
                    or not self._native_thread_policy_matches(reply, sandbox)
                    or cwd is None or not Path(cwd).is_absolute() or Path(cwd).resolve() != self.grant.directory()):
                raise ProtocolError("codex_native_effective_policy_mismatch")
        if self._mxc_profile is not None:
            active = reply.get("activePermissionProfile") if isinstance(reply, dict) else None
            if _id(active, "id") != self._mxc_profile:
                raise ProtocolError("mxc_thread_profile_mismatch")
        if self._siwc_fixture and _id(reply, "modelProvider") != self.siwc_provider:
            raise ProtocolError("siwc_thread_provider_mismatch")
        self.session_model = _id(reply, "model")

    def _native_thread_policy_matches(self, reply, sandbox):
        effective = reply.get("sandbox") if isinstance(reply, dict) else None
        return (_id(effective, "type") == _NATIVE_SANDBOXES[sandbox]
                and effective.get("networkAccess") is False)

    def _resume_params(self, thread_id, instructions):
        params = self._thread_params(instructions)
        # These selections apply to thread/start in the pinned v2 schema.
        params.pop("environments", None)
        params.pop("allowProviderModelFallback", None)
        return {**params, "threadId": thread_id}

    def model_catalog(self, *, timeout=10):
        self._require_idle()
        rows, cursor, seen = [], None, set()
        deadline = monotonic() + timeout
        while self._native_policy is not None or len(seen) < 8:
            remaining = deadline - monotonic() if self._native_policy is not None else timeout
            if remaining <= 0:
                raise TimeoutError("codex_model_pagination_deadline")
            reply = self._call("model/list", {"includeHidden": False, "limit": 100, "cursor": cursor}, remaining)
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

    def native_account(self, *, timeout=10):
        self._require_idle()
        if self._native_policy is None:
            raise ProtocolError("codex_native_status_unavailable")
        self._verify_native_config(timeout)
        reply, kind, requires = self._read_native_account(timeout)
        return NativeAccountStatus(kind, requires)

    def _read_native_account(self, timeout):
        reply = self._call("account/read", {"refreshToken": False}, timeout)
        requires = reply.get("requiresOpenaiAuth") if isinstance(reply, dict) else None
        if type(requires) is not bool:
            raise ProtocolError("invalid_codex_native_account")
        account = reply.get("account")
        kind = _id(account, "type")
        if account is not None and kind not in ("apiKey", "chatgpt", "amazonBedrock", "gcp"):
            raise ProtocolError("invalid_codex_native_account")
        return reply, kind, requires

    def _require_native_account(self, timeout):
        state = self.native_account(timeout=timeout)
        if not state.synthetic_available:
            raise ProtocolError("codex_native_identity_unverified" if state.kind else "codex_native_account_required")

    def native_models(self, *, timeout=10):
        self._require_native_account(timeout)
        choices = {}
        for entry in self.model_catalog(timeout=timeout):
            name, default = _id(entry, "model"), _id(entry, "defaultReasoningEffort")
            options = entry.get("supportedReasoningEfforts")
            if entry.get("hidden") is True:
                continue
            if (name is None or default is None or not isinstance(options, list)
                    or not all(_id(option, "reasoningEffort") for option in options)):
                raise ProtocolError("invalid_codex_native_model")
            efforts = tuple(dict.fromkeys(option["reasoningEffort"] for option in options))
            if default not in efforts or name in choices:
                raise ProtocolError("invalid_codex_native_model")
            choices[name] = NativeModel(name, efforts, default)
        return tuple(choices.values())

    def check_native_selection(self, model, effort, *, timeout=10):
        if model is None:
            if effort is not None:
                raise ProtocolError("codex_effort_requires_model")
            return
        choice = next((entry for entry in self.native_models(timeout=timeout) if entry.name == model), None)
        if choice is None or (effort is not None and effort not in choice.efforts):
            raise ProtocolError("codex_native_model_unavailable")

    def _require_idle(self):
        if self._turn_id is not None:
            raise ProtocolError("codex_turn_active")

    def start_thread(self, *, instructions=None, ephemeral=True, timeout=10, model=None,
                     dispatch=nullcontext, on_poll=None) -> str:
        self._require_idle()
        if self._native_policy is not None:
            self._require_native_account(timeout)
            self.check_native_selection(model, None, timeout=timeout)
        if len(self._threads) >= 64:
            raise ProtocolError("codex_thread_limit")
        params = {**self._thread_params(instructions), "ephemeral": ephemeral}
        if self._native_tools is not None:
            params["dynamicTools"] = self._native_tools.specs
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
        if self._native_policy is not None:
            return self.open_retained_thread(thread_id, instructions=instructions, timeout=timeout)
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
        if self._native_policy is not None:
            self._require_native_account(timeout)
        reply = self._call("thread/read", {"threadId": thread_id, "includeTurns": False}, timeout)
        self._require_retained_thread(reply, thread_id, root)
        if self._native_policy is not None:
            return self._read_native_thread(reply, thread_id)

    def native_thread(self, *, timeout=10):
        """Query the attached thread without hydrating its transcript into the client."""
        self._require_native_account(timeout)
        if self._thread_id is None:
            return None
        reply = self._call("thread/read", {"threadId": self._thread_id, "includeTurns": False}, timeout)
        return self._read_native_thread(reply, self._thread_id, resumable=False)

    def _read_native_thread(self, reply, thread_id, *, resumable=True):
        if _nested_id(reply, "thread") != thread_id:
            raise ProtocolError("retained_thread_identity_changed")
        thread = reply["thread"]
        provider, cwd = _id(thread, "modelProvider"), _id(thread, "cwd")
        status = _id(thread.get("status"), "type")
        if (provider != self.native_provider or cwd is None or not Path(cwd).is_absolute()
                or Path(cwd).resolve() != self.grant.directory()):
            raise ProtocolError("codex_native_thread_scope_mismatch")
        if status not in ("idle", "notLoaded") and (resumable or status not in ("active", "systemError")):
            raise ProtocolError("codex_native_thread_not_idle")
        return NativeThreadStatus(thread_id, provider, _id(thread, "model"),
                                  _id(thread, "reasoningEffort"), status)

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
        if self._native_policy is not None:
            self._require_native_account(timeout)
        with dispatch():
            request = self._request("thread/resume", {**self._resume_params(thread_id, instructions),
                                                      "excludeTurns": True})
        reply = self._rpc.response(request, timeout, on_poll=on_poll)
        self._require_thread_profile(reply)
        self._require_retained_thread(reply, thread_id, self.grant.directory())
        if self._native_policy is not None:
            self._read_native_thread(reply, thread_id)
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

    def start_turn(self, text, *, timeout=10, model=None, effort=None, dispatch=nullcontext, on_poll=None,
                   cancellation=None) -> str:
        self._require_idle()
        if self._thread_id is None or not isinstance(text, str) or not text.strip():
            raise ProtocolError("codex_turn_requires_thread_and_input")
        cwd = str(self.grant.directory())
        if self._native_policy is not None:
            self._require_native_account(timeout)
            self.check_native_selection(model, effort, timeout=timeout)
            authority = {}
        elif self._loopback_port is not None:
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
        queued = []
        if self._native_policy is not None:
            self._file_change_requests.clear()
            self._starting_approvals = queued
        self._starting_tools = [] if self._native_tools is not None else None
        self._stop_native_tools = cancellation
        self._accept_native_tools = self._native_tools is not None
        try:
            with self._turn_dispatch_context(dispatch, params):
                if cancellation is not None and cancellation.is_set():
                    raise InterruptedError("codex_turn_cancelled_before_start")
                request = self._request("turn/start", params)
            result = self._rpc.response(request, timeout, on_poll=on_poll)
            self._turn_id = _nested_id(result, "turn")
            if any(turn_id != self._turn_id for turn_id, _ in queued):
                raise ProtocolError("codex_approval_identity_mismatch")
            if any(call.turn_id != self._turn_id for call, _ in self._starting_tools or ()):
                raise ProtocolError("codex_tool_turn_mismatch")
            for _, approval in queued:
                if not approval.reply.done():
                    if cancellation is not None and cancellation.is_set():
                        approval.reply.cancel()
                    else:
                        self._on_approval(approval)
            for invocation, reply in self._starting_tools or ():
                if cancellation is not None and cancellation.is_set():
                    reply.cancel()
                elif not reply.done():
                    self._native_tools.dispatch(invocation, reply, cancellation)
        except Exception:
            for _, approval in queued:
                approval.reply.cancel()
            self._cancel_native_tools()
            raise
        finally:
            self._starting_approvals = None
            self._starting_tools = None
        return self._turn_id

    def _turn_dispatch_context(self, dispatch, _params):
        return dispatch()

    def interrupt_turn(self, *, timeout=5):
        if self._turn_id is not None:
            self._call("turn/interrupt", {"threadId": self._thread_id, "turnId": self._turn_id}, timeout)

    def turn_events(self, *, cancellation: Event, timeout=60, on_poll=None, on_diagnostic=None) -> Iterator[Notice]:
        if self._native_policy is not None:
            timeout = None
        try:
            with ExitStack() as pending:
                yield from self._turn_events(cancellation=cancellation, timeout=timeout, on_poll=on_poll,
                                             on_diagnostic=on_diagnostic, pending=pending)
        finally:
            self._cancel_native_tools()
            if on_diagnostic is not None:
                on_diagnostic("app-server-jsonl-flow", **self._rpc.flow_metrics())

    def _turn_events(self, *, cancellation, timeout, on_poll, on_diagnostic, pending):
        if self._turn_id is None:
            raise ProtocolError("codex_turn_not_active")
        deadline = float("inf") if timeout is None else monotonic() + timeout
        interrupt_request = None
        interrupt_deadline = None
        awaiting_terminal_ack = None
        reported_mismatches = set()
        while (remaining := deadline - monotonic()) > 0:
            if on_poll is not None and not cancellation.is_set():
                on_poll()
            if cancellation.is_set() and interrupt_deadline is None:
                self._cancel_native_tools()
                if on_diagnostic is not None:
                    on_diagnostic("app-server-interrupt-started")
                interrupt_request = self._request("turn/interrupt", {
                    "threadId": self._thread_id, "turnId": self._turn_id,
                })
                pending.callback(self._rpc.abandon_response, interrupt_request)
                interrupt_deadline = min(deadline, monotonic() + _INTERRUPT_SECONDS)
            if interrupt_request is not None and self._rpc.response_ready(interrupt_request):
                try:
                    self._rpc.response(interrupt_request, timeout=0)
                except ResponseError:
                    if self._native_policy is None:
                        raise
                    # Codex may already have finished when it handles the
                    # interrupt. Only its correlated turn event is terminal.
                    if on_diagnostic is not None:
                        on_diagnostic("app-server-interrupt-rejected")
                else:
                    if on_diagnostic is not None:
                        on_diagnostic("app-server-interrupt-ack")
                interrupt_request = None
                if awaiting_terminal_ack is not None:
                    yield awaiting_terminal_ack
                    return
            if interrupt_deadline is not None and monotonic() >= interrupt_deadline and (
                    interrupt_request is not None or self._native_policy is not None):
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
                if interrupt_request is not None and self._native_policy is None:
                    awaiting_terminal_ack = notice
                    continue
            elif notice.method == "item/agentMessage/delta" and (
                    not isinstance(params.get("delta"), str) or not _id(params, "itemId")):
                raise ProtocolError("invalid_codex_agent_message")
            elif notice.method == "model/rerouted" and not all(_id(params, key) for key in ("fromModel", "toModel")):
                raise ProtocolError("invalid_codex_model_reroute")
            if self._native_policy is not None and notice.method in ("item/started", "item/completed"):
                item = params.get("item")
                item_id = _id(item, "id")
                if item_id is not None and _id(item, "type") == "fileChange":
                    if notice.method == "item/started" and len(self._file_change_requests) < MAX_PENDING:
                        self._file_change_requests[item_id] = item.get("changes")
                    else:
                        self._file_change_requests.pop(item_id, None)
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

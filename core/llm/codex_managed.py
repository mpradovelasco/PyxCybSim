"""The pinned Codex app-server's managed ChatGPT account route."""

from contextlib import contextmanager
from hashlib import sha256
from hmac import digest
import json
from secrets import token_bytes
from time import monotonic
from urllib.parse import urlsplit

from ._codex_frames import ProtocolError, ResponseError
from .codex_agent import CodexSession, NativeAccountStatus, _id, native_bootstrap_approval
from .codex_usage import USAGE_METHOD, USAGE_NOTICE, UsageAccountDisplay, UsageSubscription


_READ_ONLY = {
    "initialize", "config/read", "account/read",
}
_ACCOUNT_ACTIONS = {"account/login/start", "account/login/cancel", "account/logout"}
MANAGED_PERMISSION_PROFILE = "pyxcybsim-managed"


class ManagedCodexSession(CodexSession):
    native_provider = "openai"
    experimental_account = True
    rehearsal = False
    _ephemeral_identity_used = False
    usage = None

    @classmethod
    @contextmanager
    def connect(cls, launch, grant, *, codex_home, sandbox, approval, on_approval,
                native_tools, identity_store, scope, rehearsal, native_retry_policy="native"):
        # Account actions are explicit and occur after the common initialization.
        session_type = _RehearsalSession if rehearsal else cls
        if native_retry_policy not in ("native", "finite"):
            raise ValueError("codex_managed_retry_policy_not_supported")
        with session_type._open(launch, grant, codex_home, on_approval, 20, fixture=False,
                                native_policy=(sandbox, approval), native_tools=native_tools,
                                native_retry_policy=native_retry_policy) as session:
            session._identity_store = identity_store
            session._scope = scope
            session._account_identity = None
            session._attached_identity = None
            session._operation_identity = None
            yield session

    def _verify_native_config(self, timeout):
        reply = self._call("config/read", {"cwd": str(self.grant.directory()), "includeLayers": False}, timeout)
        config = reply.get("config") if isinstance(reply, dict) else None
        _, approval = self._native_policy
        if (not isinstance(config, dict) or self._platform_os != "windows"
                or config.get("model_provider") != self.native_provider
                or config.get("default_permissions") != MANAGED_PERMISSION_PROFILE
                or config.get("approval_policy") != native_bootstrap_approval(approval)
                or _id(config.get("windows"), "sandbox") != "mxc"
                or config.get("model_providers") or config.get("openai_base_url")):
            raise ProtocolError("codex_managed_configuration_mismatch")
        self._verify_native_retry_policy(config)

    def _thread_params(self, instructions):
        params = super()._thread_params(instructions)
        del params["sandbox"]
        params["permissions"] = MANAGED_PERMISSION_PROFILE
        return params

    def _native_thread_policy_matches(self, reply, _sandbox):
        active = reply.get("activePermissionProfile") if isinstance(reply, dict) else None
        return _id(active, "id") == MANAGED_PERMISSION_PROFILE

    def _request(self, method, params):
        if method in _ACCOUNT_ACTIONS or method in ("turn/start", USAGE_METHOD):
            return self._rpc.request(method, params)
        return super()._request(method, params)

    def enable_usage(self, publish):
        self.usage = UsageSubscription(self._rpc, self._request, publish)
        return self.usage

    def _consume_notice(self, notice):
        if self.usage is not None:
            if notice.method == "account/updated":
                self.usage.account_changed()
            elif notice.method == USAGE_NOTICE:
                self.usage.notice(notice.params)
                return True
        return False

    def poll_account_notifications(self):
        """Pump the existing connection when there is no active RPC driver."""
        try:
            self._rpc.event(0.05)
        except TimeoutError:
            pass
        if self.usage.needs_account:
            try:
                self.native_account()
            except (ResponseError, TimeoutError):
                self.usage.select(None)

    def native_account(self, *, timeout=10):
        self._require_idle()
        self._verify_native_config(timeout)
        reply, kind, requires = self._read_native_account(timeout)
        if self.rehearsal and (kind is not None or not requires):
            raise ProtocolError("codex_rehearsal_unexpected_account")
        email = _id(reply.get("account"), "email") if kind == "chatgpt" else None
        routing = reply.get("workspaceRouting")
        workspace = tuple(_id(routing, key) for key in
                          ("chatgptAccountId", "backendOrigin", "accountRoutingOverride"))
        workspace = workspace if all(workspace) else None
        # Display names are not stable workspace identifiers. They never authorize
        # a retained thread. The private store receives only the local binding.
        self._account_identity = (email, workspace) if email else None
        available = kind == "chatgpt" and bool(email) and not self.rehearsal
        display = UsageAccountDisplay.from_verified_account(email, reply["account"]) if available else None
        if self.usage is not None:
            self.usage.select(self._account_identity, account=display)
        return NativeAccountStatus(kind, requires, available, display)

    def _require_native_account(self, timeout):
        state = self.native_account(timeout=timeout)
        if not state.managed_available:
            raise ProtocolError("codex_managed_account_required")
        expected = self._operation_identity
        if expected is None and self._thread_id is not None:
            expected = self._attached_identity
        if expected is not None and expected != self._account_identity:
            raise ProtocolError("codex_managed_account_changed")

    def start_thread(self, *, ephemeral=True, **kwargs):
        self._require_native_account(kwargs.get("timeout", 10))
        if not ephemeral:
            self._binding()
        self._operation_identity = self._account_identity
        try:
            thread_id = super().start_thread(ephemeral=ephemeral, **kwargs)
        finally:
            self._operation_identity = None
        self._attached_identity = self._account_identity
        if not ephemeral:
            self._identity_store.remember(thread_id, self._binding())
        return thread_id

    def inspect_retained_thread(self, thread_id, *, timeout=10):
        self._require_native_account(timeout)
        self._identity_store.require(thread_id, self._binding())
        return super().inspect_retained_thread(thread_id, timeout=timeout)

    def open_retained_thread(self, *args, **kwargs):
        self._require_native_account(kwargs.get("timeout", 10))
        self._operation_identity = self._account_identity
        try:
            thread_id = super().open_retained_thread(*args, **kwargs)
        finally:
            self._operation_identity = None
        self._attached_identity = self._account_identity
        return thread_id

    def _binding(self):
        if not self._account_identity or not self._account_identity[1]:
            raise ProtocolError("codex_managed_retention_identity_unavailable")
        return json.dumps([self._scope, *self._account_identity], ensure_ascii=True).encode("ascii")

    def start_turn(self, text, **kwargs):
        self._require_native_account(kwargs.get("timeout", 10))
        if not self._account_identity[1]:
            if self._ephemeral_identity_used:
                raise ProtocolError("codex_managed_new_session_required_for_unverified_scope")
            self._ephemeral_identity_used = True
        return super().start_turn(text, **kwargs)

    def sign_in(self, open_browser, cancellation, *, timeout=10):
        self._require_idle()
        if self.rehearsal:
            raise ProtocolError("codex_rehearsal_no_dispatch")
        if cancellation.is_set():
            return "cancelled"
        if self.native_account(timeout=timeout).kind is not None:
            raise ProtocolError("codex_managed_sign_out_first")
        if cancellation.is_set():
            return "cancelled"
        request = self._request("account/login/start", {"type": "chatgpt"})
        early = []

        def capture(notice):
            if notice.method == "account/login/completed":
                early[:] = [notice]

        reply = self._rpc.response(request, timeout, on_notice=capture)
        login_id, url = _id(reply, "loginId"), _id(reply, "authUrl")
        if _id(reply, "type") != "chatgpt" or login_id is None or url is None:
            raise ProtocolError("codex_managed_invalid_login")
        try:
            try:
                origin = urlsplit(url)
                if (origin.scheme, origin.netloc) != ("https", "auth.openai.com"):
                    raise ValueError
            except ValueError:
                raise ProtocolError("codex_managed_invalid_login_origin") from None
            if not cancellation.is_set():
                open_browser(url)
            while not cancellation.is_set():
                try:
                    notice = early.pop() if early else self._rpc.event(0.1)
                except TimeoutError:
                    continue
                if notice.method == "account/updated":
                    # Only the correlated completion plus a fresh account/read
                    # can admit this connection. An update has no login ID.
                    continue
                if notice.method != "account/login/completed" or _id(notice.params, "loginId") != login_id:
                    continue
                if notice.params.get("success") is not True:
                    return "failed"
                return "available" if self.native_account(timeout=timeout).managed_available else "failed"
        except (OSError, ProtocolError, ValueError):
            try:
                self._cancel_login(login_id, timeout)
            except (OSError, ProtocolError):
                pass  # The worker closes this connection after the original failure.
            raise
        return self._cancel_login(login_id, timeout)

    def _cancel_login(self, login_id, timeout):
        reply = self._call("account/login/cancel", {"loginId": login_id}, timeout)
        status = _id(reply, "status")
        if status not in ("canceled", "notFound"):
            raise ProtocolError("codex_managed_invalid_cancel")
        if status == "notFound" and self.native_account(timeout=timeout).managed_available:
            return "available"
        return "cancelled"

    def sign_out(self, *, timeout=10):
        self._require_idle()
        if self._call("account/logout", {}, timeout) != {}:
            raise ProtocolError("codex_managed_invalid_logout")
        self._threads.clear()
        self._thread_id = None
        self._attached_identity = None
        if self.native_account(timeout=timeout).kind is not None:
            raise ProtocolError("codex_managed_logout_unconfirmed")


class _RehearsalSession(ManagedCodexSession):
    rehearsal = True

    def _request(self, method, params):
        if method not in _READ_ONLY or (method == "account/read" and params != {"refreshToken": False}):
            raise ProtocolError("codex_rehearsal_no_dispatch")
        return super()._request(method, params)


class ThreadIdentityStore:
    def __init__(self, directory):
        self.directory = directory

    def _path(self, thread_id):
        from uuid import UUID

        try:
            if str(UUID(thread_id)) != thread_id:
                raise ValueError
        except (ValueError, AttributeError, TypeError):
            raise ProtocolError("invalid_retained_thread_id") from None
        path = self.directory / thread_id
        if path.resolve() != path:
            raise ProtocolError("codex_managed_linked_thread_identity")
        return path

    def _digest(self, thread_id, binding):
        key_path = self.directory / "local-binding-key"
        if key_path.resolve() != key_path:
            raise ProtocolError("codex_managed_linked_thread_identity")
        try:
            with key_path.open("xb") as stream:
                stream.write(token_bytes(32))
        except FileExistsError:
            pass
        with key_path.open("rb") as stream:
            key = stream.read(33)
        if len(key) != 32:
            raise ProtocolError("codex_managed_invalid_binding_key")
        return digest(key, thread_id.encode("ascii") + b"\0" + binding, sha256)

    def remember(self, thread_id, binding):
        path = self._path(thread_id)
        expected = self._digest(thread_id, binding)
        with path.open("xb") as stream:
            stream.write(expected)

    def require(self, thread_id, binding):
        try:
            with self._path(thread_id).open("rb") as stream:
                current = stream.read(33)
        except FileNotFoundError:
            current = None
        if current != self._digest(thread_id, binding):
            raise ProtocolError("codex_managed_retained_identity_mismatch")

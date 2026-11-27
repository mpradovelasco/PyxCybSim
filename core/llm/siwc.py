"""Sign in with ChatGPT for the workspace agent and its installed synthetic pilot."""

from __future__ import annotations

from base64 import urlsafe_b64decode, urlsafe_b64encode
from concurrent.futures import Future
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from hmac import compare_digest
from http.client import HTTPException, HTTPSConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from re import fullmatch
from secrets import token_bytes, token_urlsafe
import socket
import sqlite3
import ssl
from threading import Event, Lock, Thread, Timer
from time import monotonic, sleep, time
from typing import Callable
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4

from ._siwc_windows import protect, verify_rs256

ISSUER = "https://auth.openai.com"
RESOURCE = "https://api.openai.com/v1"
APP_NAME = "PyxCybSim"
PLAN = "chatgpt.tokens.use.direct"
SCOPES = f"openid profile email offline_access resource.invoke {PLAN}"
DISCOVERY = f"{ISSUER}/.well-known/openid-configuration"
TOKEN = f"{ISSUER}/api/accounts/oauth/token"
AUTHORIZE = f"{ISSUER}/api/accounts/authorize"
JWKS = f"{ISSUER}/.well-known/jwks.json"
REVOKE = f"{ISSUER}/api/accounts/oauth/revoke"
_PILOT_ENDPOINTS = {("GET", DISCOVERY), ("GET", JWKS), ("POST", TOKEN),
                    ("POST", REVOKE), ("GET", f"{RESOURCE}/models")}
_MAX_RESPONSE = 1024 * 1024


class SignInError(ValueError):
    """Sanitized failure code. OAuth responses and credentials are never interpolated."""


def _decode(value):
    if not isinstance(value, str) or not fullmatch(r"[A-Za-z0-9_-]{1,32768}", value):
        raise SignInError("invalid_siwc_encoding")
    try:
        result = urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except ValueError:
        raise SignInError("invalid_siwc_encoding") from None
    if urlsafe_b64encode(result).rstrip(b"=").decode("ascii") != value:
        raise SignInError("invalid_siwc_encoding")
    return result


def _object(data):
    def pairs(entries):
        result = dict(entries)
        if len(result) != len(entries):
            raise SignInError("duplicate_siwc_json_key")
        return result

    try:
        obj = json.loads(data, object_pairs_hook=pairs)
    except (UnicodeError, ValueError, RecursionError):
        raise SignInError("invalid_siwc_json") from None
    if not isinstance(obj, dict):
        raise SignInError("invalid_siwc_json")
    return obj


def _string(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value or len(value) > 32768:
        raise SignInError("invalid_siwc_response")
    return value


def _bearer(obj, key):
    value = _string(obj, key)
    if not fullmatch(r"[A-Za-z0-9._~+/-]+=*", value):
        raise SignInError("invalid_siwc_token")
    return value


def _issued_client(value):
    if not isinstance(value, str) or not fullmatch(r"oaiapp_[A-Za-z0-9_-]{1,240}", value):
        raise SignInError("invalid_siwc_client")
    return value


def _issuer_endpoint(value):
    parsed = urlsplit(value)
    if (parsed.scheme, parsed.netloc) != ("https", "auth.openai.com") or parsed.query or parsed.fragment:
        raise SignInError("invalid_siwc_endpoint")
    return value


@dataclass(frozen=True)
class Account:
    registration: str
    client_id: str
    subject: str
    email: str | None
    plan_enabled: bool


def _subject_sha256(subject):
    try:
        return sha256(subject.encode("utf-8")).hexdigest()
    except UnicodeError:
        raise SignInError("invalid_siwc_subject") from None


@dataclass(frozen=True)
class RegisteredAccount:
    """Reauthorization reference. The subject is meaningful within the issued client."""

    client_id: str = field(repr=False)
    subject_sha256: str = field(repr=False)

    def __post_init__(self):
        _issued_client(self.client_id)
        if not isinstance(self.subject_sha256, str) or not fullmatch(r"[0-9a-f]{64}", self.subject_sha256):
            raise SignInError("invalid_siwc_registration")

    @classmethod
    def from_account(cls, account: Account):
        return cls(account.client_id, _subject_sha256(account.subject))

    def matches(self, client_id, subject):
        return client_id == self.client_id and compare_digest(self.subject_sha256, _subject_sha256(subject))


@dataclass(frozen=True)
class _Credentials:
    account: Account
    access: str = field(repr=False)
    refresh: str | None = field(repr=False)
    identity: str = field(repr=False)
    scopes: tuple[str, ...]
    expires_at: float


@dataclass(frozen=True)
class _RenewableGrant:
    account: Account = field(repr=False)
    refresh: str = field(repr=False)
    scopes: tuple[str, ...]


@dataclass(frozen=True)
class AccessLease:
    access: str = field(repr=False)
    version: bytes = field(repr=False)
    expires_at: float


@dataclass(frozen=True)
class BrowserAuthorization:
    url: str = field(repr=False)
    callback: str


@dataclass(frozen=True)
class PendingBrowserSignIn:
    """The GUI polls these futures on its own thread and cancels explicitly."""

    authorization: Future[BrowserAuthorization]
    completed: Future[Account]
    cancel: Callable[[], None] = field(repr=False)


@dataclass
class _Attempt:
    callback: str
    state: str = field(repr=False)
    nonce: str = field(repr=False)
    verifier: str = field(repr=False)
    deadline: float
    account: RegisteredAccount | None
    version: bytes | None
    cancelled: Event = field(repr=False)
    claimed: bool = False


class CredentialStore:
    """Serialized credential rotation. Workspace agents require a session store.

    The file-backed variant is retained for standalone synthetic OAuth tests.
    """

    def __init__(self, path: Path | None = None):
        """Without a path the renewable store lives only in this Workbench session."""
        self.path = Path(path).absolute() if path is not None else None
        self._entropy = token_bytes(32) if self.path is None else b""
        self._lock = Lock()
        self._memory = (sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
                        if self.path is None else None)
        self.persistent_host_id = None
        self._workbench_metadata = None
        self._renewal_path = None
        self._durable_registration = None
        self._blocked_registration = None
        self._retired_registration = None

    @classmethod
    def for_workbench(cls, state_directory, *, renewal_path=None):
        """Use an in-memory lease store and optionally a locked, host-private renewal store."""
        path = Path(state_directory) / "siwc-host-id.sqlite"
        with closing(cls(path)) as metadata:
            host_id = metadata.host_id()
        store = cls()
        store.persistent_host_id = host_id
        store._workbench_metadata = path
        store._renewal_path = renewal_path
        return store

    @contextmanager
    def _registration_metadata(self):
        if self._workbench_metadata is None:
            raise SignInError("siwc_pilot_requires_workbench_store")
        with closing(CredentialStore(self._workbench_metadata)) as metadata, metadata._transaction() as db:
            if metadata._read(db, "host") != {"id": self.persistent_host_id}:
                raise SignInError("siwc_host_registration_changed")
            yield metadata, db

    def saved_registration(self):
        """Read the returning sign-in reference without activating an account."""
        with self._registration_metadata() as (metadata, db):
            value = metadata._read(db, "saved-registration")
        if value is None:
            return None
        try:
            return RegisteredAccount(**value)
        except TypeError:
            raise SignInError("invalid_siwc_registration") from None

    def remember_registration(self, account: Account, *, expected: RegisteredAccount | None):
        """Save only the issued client and its verified subject fingerprint."""
        with self._transaction() as session:
            if not account.plan_enabled or self._account(session, account.registration) != account:
                raise SignInError("siwc_registration_not_verified")
            with self._registration_metadata() as (metadata, db):
                previous = None if expected is None else asdict(expected)
                if metadata._read(db, "saved-registration") != previous:
                    raise SignInError("siwc_registration_changed")
                metadata._write(db, "saved-registration", asdict(RegisteredAccount.from_account(account)))

    def preserve_renewable(self, registration):
        if self._renewal_path is None:
            raise SignInError("siwc_renewal_store_unavailable")
        with self._transaction() as session:
            self._require_unblocked(registration)
            current = self._credentials(session, registration)
            if (not current.refresh or "offline_access" not in current.scopes or not current.account.plan_enabled
                    or self.saved_registration() != RegisteredAccount.from_account(current.account)):
                raise SignInError("siwc_renewal_not_authorized")
            previous = self._read_renewable()
            if previous is not None and previous != self._ready_entry(current):
                raise SignInError("siwc_renewal_already_present")
            self._write_renewable(current, "ready")
            self._durable_registration = registration

    def discard_renewable(self, registration):
        """Remove persistence while retaining the verified lease in this process."""
        with self._transaction() as db:
            if self._durable_registration != registration:
                return
            try:
                self._require_unblocked(registration)
                self._require_current_renewable(self._credentials(db, registration))
                self._clear_renewable()
            except (SignInError, OSError):
                self._blocked_registration = registration
                raise

    def _require_unblocked(self, registration):
        if self._blocked_registration == registration:
            raise SignInError("siwc_renewal_requires_recovery")

    @staticmethod
    def _ready_entry(current):
        return "ready", _RenewableGrant(current.account, current.refresh, current.scopes)

    def _require_current_renewable(self, current):
        if self._read_renewable() != self._ready_entry(current):
            raise SignInError("siwc_renewal_requires_recovery")

    def _write_renewable(self, current, phase):
        with closing(CredentialStore(self._renewal_path)) as renewal, renewal._transaction() as db:
            db.execute("PRAGMA secure_delete = ON")
            renewal._write(db, "renewable", {
                "schema": 1, "phase": phase, "issuer": ISSUER, "resource": RESOURCE, "host": self.host_id(),
                "account": asdict(current.account), "refresh": current.refresh, "scopes": current.scopes,
            })

    def _clear_renewable(self):
        with closing(CredentialStore(self._renewal_path)) as renewal, renewal._transaction() as db:
            db.execute("PRAGMA secure_delete = ON")
            db.execute("DELETE FROM entries WHERE key = 'renewable'")
        self._durable_registration = None

    def _read_renewable(self):
        if self._renewal_path is None:
            raise SignInError("siwc_renewal_store_unavailable")
        if not self._renewal_path.exists():
            return None
        with closing(CredentialStore(self._renewal_path)) as renewal, renewal._transaction() as db:
            value = renewal._read(db, "renewable")
        if value is None:
            return None
        phase = value.get("phase")
        if (value.get("schema") != 1 or value.get("issuer") != ISSUER or value.get("resource") != RESOURCE
                or value.get("host") != self.host_id() or phase not in ("ready", "rotating", "revoking")):
            raise SignInError("siwc_renewal_scope_changed")
        try:
            account = Account(**value["account"])
        except (KeyError, TypeError):
            raise SignInError("invalid_siwc_renewal") from None
        saved = self.saved_registration()
        scopes = value.get("scopes")
        if (saved is None or not isinstance(account.subject, str) or not saved.matches(account.client_id, account.subject)
                or self._registration_id(account.client_id, account.subject) != account.registration
                or account.plan_enabled is not True or not isinstance(scopes, list)
                or any(not isinstance(scope, str) for scope in scopes)
                or not {PLAN, "resource.invoke", "offline_access"}.issubset(scopes)):
            raise SignInError("siwc_renewal_registration_changed")
        return phase, _RenewableGrant(account, _bearer(value, "refresh"), tuple(scopes))

    @staticmethod
    def _registration_id(client, subject):
        return sha256(json.dumps([ISSUER, client, subject]).encode("ascii")).hexdigest()

    def close(self):
        with self._lock:
            if self._memory is not None:
                self._memory.close()
                self._memory = None
                self._entropy = b""

    @contextmanager
    def _transaction(self):
        if self.path is None:
            with self._lock:
                if self._memory is None:
                    raise SignInError("siwc_store_closed")
                with self._database(self._memory) as db:
                    yield db
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.resolve() != self.path or any(
                self.path.with_name(self.path.name + suffix).exists()
                and self.path.with_name(self.path.name + suffix).resolve() != self.path.with_name(self.path.name + suffix)
                for suffix in ("-journal", "-wal", "-shm")):
            raise SignInError("unsafe_siwc_store_path")
        try:
            connection = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        except sqlite3.Error:
            raise SignInError("siwc_store_unavailable") from None
        with closing(connection):
            with self._database(connection) as db:
                yield db

    @staticmethod
    @contextmanager
    def _database(db):
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS entries (key TEXT PRIMARY KEY, value BLOB NOT NULL)")
                yield db
        except sqlite3.Error:
            raise SignInError("siwc_store_unavailable") from None

    def _read(self, db, key):
        value = CredentialStore._stored(db, key)
        return _object(protect(value, decrypt=True, entropy=self._entropy)) if value is not None else None

    @staticmethod
    def _stored(db, key):
        row = db.execute("SELECT value FROM entries WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    @staticmethod
    def _version(db, key):
        value = CredentialStore._stored(db, key)
        return sha256(value).digest() if value is not None else None

    def _write(self, db, key, value):
        encrypted = protect(json.dumps(value, ensure_ascii=True, allow_nan=False).encode("ascii"),
                            entropy=self._entropy)
        db.execute("INSERT OR REPLACE INTO entries VALUES (?, ?)", (key, encrypted))

    def host_id(self):
        if self.persistent_host_id is not None:
            return self.persistent_host_id
        with self._transaction() as db:
            value = self._read(db, "host")
            if value is None:
                value = {"id": uuid4().urn}
                self._write(db, "host", value)
            return _string(value, "id")

    def account(self, registration):
        with self._transaction() as db:
            return self._account(db, registration)

    def accounts(self):
        with self._transaction() as db:
            return tuple(self._account(db, key) for (key,) in
                         db.execute("SELECT key FROM entries WHERE key != 'host' ORDER BY key"))

    def _account(self, db, registration):
        value = self._read(db, registration)
        if value is None:
            return None
        if self._blocked_registration == registration:
            value["account"]["plan_enabled"] = False
        return Account(**value["account"])

    def _credentials(self, db, registration):
        value = self._read(db, registration)
        if not value or "access" not in value:
            raise SignInError("siwc_sign_in_required")
        value["account"] = Account(**value["account"])
        value["scopes"] = tuple(value["scopes"])
        return _Credentials(**value)


class SignInWithChatGPT:
    """Offline by default. Explicit pilot construction enables the official endpoints."""

    def __init__(self, store: CredentialStore, *, transport=None, clock=time):
        self.store = store
        self.clock = clock
        self._attempt = None
        self._lock = Lock()
        self._http = None
        self._tls = None
        self._closed = False
        if transport is not None:
            import httpx

            if type(transport) is not httpx.MockTransport:
                raise SignInError("siwc_real_transport_disabled")
            self._http = httpx.Client(transport=transport, trust_env=False, follow_redirects=False, timeout=10)

    @classmethod
    def for_installed_pilot(cls, store: CredentialStore):
        if store.path is not None or store.persistent_host_id is None:
            raise SignInError("siwc_pilot_requires_workbench_store")
        result = cls(store)
        # Use the standard Windows trust store without proxy or SSLKEYLOGFILE
        # inheritance. Only the endpoint-specific requests below use this context.
        result._tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        result._tls.load_default_certs()
        return result

    @property
    def installed_pilot(self):
        return self._tls is not None

    def verify_installed_endpoints(self):
        """Public OIDC preflight, safe to run before starting the browser."""
        if not self.installed_pilot:
            raise SignInError("siwc_installed_pilot_required")
        self._discovery()
        keys = self._json("GET", JWKS).get("keys")
        if not isinstance(keys, list) or not any(isinstance(key, dict) and key.get("kty") == "RSA"
                                                 and key.get("kid") for key in keys):
            raise SignInError("invalid_siwc_jwks")

    def close(self):
        with self._lock:
            self._closed = True
        self.cancel()
        if self._http is not None:
            self._http.close()

    def _require_transport(self):
        if self._http is None and not self.installed_pilot:
            raise SignInError("siwc_real_transport_disabled")
        if self._closed:
            raise SignInError("siwc_service_closed")

    def begin(self, port: int, registration: str | None = None) -> BrowserAuthorization:
        if self.installed_pilot:
            raise SignInError("siwc_reserved_browser_callback_required")
        return self._begin(port, registration, monotonic() + 300, Event())

    def _begin(self, port, registration, deadline, cancelled):
        self._require_transport()
        if type(port) is not int or not 1 <= port <= 65535:
            raise SignInError("invalid_siwc_callback_port")
        account = hint = version = None
        if isinstance(registration, RegisteredAccount):
            account = registration
        elif registration is not None:
            with self.store._transaction() as db:
                value = self.store._read(db, registration)
                if value is None:
                    raise SignInError("unknown_siwc_registration")
                account = RegisteredAccount.from_account(Account(**value["account"]))
                hint = value.get("identity")
                version = self.store._version(db, registration)
        host_id = self.store.host_id()
        callback = f"http://127.0.0.1:{port}/auth/callback"
        with self._lock:
            self._require_transport()
            if cancelled.is_set():
                raise SignInError("cancelled_siwc_attempt")
            now = monotonic()
            if deadline <= now:
                raise SignInError("expired_siwc_attempt")
            if self._attempt and self._attempt.deadline > now:
                raise SignInError("siwc_login_in_progress")
            attempt = _Attempt(callback, token_urlsafe(32), token_urlsafe(32), token_urlsafe(48),
                               deadline, account, version, cancelled)
            query = {"response_type": "code", "redirect_uri": callback, "scope": SCOPES, "resource": RESOURCE,
                     "state": attempt.state, "nonce": attempt.nonce, "code_challenge_method": "S256",
                     "ext_agent_host_id": host_id, "client_id": account.client_id if account else
                     "dynamic_agent_client",
                     "code_challenge": urlsafe_b64encode(sha256(attempt.verifier.encode("ascii")).digest()
                                                         ).rstrip(b"=").decode("ascii")}
            if account is None:
                query["agent_name_hint"] = APP_NAME
            elif hint:
                query["id_token_hint"] = hint
            self._attempt = attempt
        return BrowserAuthorization(f"{AUTHORIZE}?{urlencode(query)}", callback)

    def cancel(self):
        self._cancel_attempt()

    def _cancel_attempt(self, cancelled=None):
        with self._lock:
            attempt = self._attempt
            if cancelled is not None:
                cancelled.set()
            if attempt is not None and (cancelled is None or attempt.cancelled is cancelled):
                attempt.cancelled.set()
                self._attempt = None

    def start_fixture_sign_in(self, registration=None, *, timeout=300) -> PendingBrowserSignIn:
        if self.installed_pilot:
            raise SignInError("siwc_fixture_transport_required")
        return self._start_sign_in(registration, timeout)

    def start_browser_sign_in(self, registration: str | RegisteredAccount | None = None, *,
                              timeout=300) -> PendingBrowserSignIn:
        """Reserve the callback before the UI opens the official URL in the system browser."""
        if not self.installed_pilot:
            raise SignInError("siwc_installed_pilot_required")
        return self._start_sign_in(registration, timeout)

    def _start_sign_in(self, registration, timeout):
        self._require_transport()
        cancelled = Event()
        authorization = Future()
        completed = Future()
        authorization.set_running_or_notify_cancel()
        completed.set_running_or_notify_cancel()

        def exchange():
            try:
                if self.installed_pilot:
                    self.verify_installed_endpoints()
                with self._loopback(registration, timeout, cancelled) as (browser, receive):
                    authorization.set_result(browser)
                    account = receive()
            except Exception as error:
                if not authorization.done():
                    authorization.set_exception(error)
                completed.set_exception(error)
            else:
                completed.set_result(account)

        Thread(target=exchange, name="siwc-sign-in", daemon=True).start()
        return PendingBrowserSignIn(authorization, completed, lambda: self._cancel_attempt(cancelled))

    def loopback(self, registration=None, *, timeout=300):
        """Expose the synchronous fixture callback for callers with a worker."""
        if self.installed_pilot:
            raise SignInError("siwc_reserved_browser_callback_required")
        return self._loopback(registration, timeout, Event())

    @contextmanager
    def _loopback(self, registration, timeout, cancelled):
        self._require_transport()
        if not 0 < timeout <= 300:
            raise SignInError("invalid_siwc_callback_timeout")
        callback = None
        auth = self
        deadline = monotonic() + timeout

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def setup(self):
                super().setup()
                self.server.connections += 1
                self.cutoff = Timer(max(0, min(2, deadline - monotonic())), self.close_connection_socket)
                self.cutoff.daemon = True
                self.cutoff.start()

            def close_connection_socket(self):
                try:
                    self.request.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

            def finish(self):
                try:
                    super().finish()
                finally:
                    self.cutoff.cancel()

            def do_GET(self):
                target = self.requestline.split()[1]
                authority = f"127.0.0.1:{self.server.server_port}"
                if (self.headers.get_all("Host") != [authority] or not target.startswith("/auth/callback?")
                        or len(target) > 8192 or not all(33 <= ord(char) <= 126 for char in target)):
                    self.send_error(400, "Invalid callback")
                    return
                candidate = f"http://{authority}{target}"
                try:
                    with auth._lock:
                        auth._callback_query(auth._attempt, candidate)
                except SignInError:
                    self.send_error(400, "Invalid callback")
                    return
                nonlocal callback
                callback = candidate
                message = b"Callback received. Return to PyxCybSim for the result."
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(message)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(message)

        class CallbackServer(HTTPServer):
            allow_reuse_address = False
            connections = 0

            def server_bind(self):
                if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                    self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                super().server_bind()

            def handle_error(self, _request, _address):
                pass

        with CallbackServer(("127.0.0.1", 0), Handler) as server:
            browser = self._begin(server.server_port, registration, deadline, cancelled)

            def receive():
                while server.connections < 16:
                    with self._lock:
                        attempt = self._attempt
                        if attempt is None or attempt.cancelled is not cancelled or cancelled.is_set():
                            raise SignInError("cancelled_siwc_attempt")
                    remaining = deadline - monotonic()
                    if remaining <= 0:
                        raise SignInError("expired_siwc_attempt")
                    server.timeout = min(0.25, remaining)
                    server.handle_request()
                    if callback is not None and monotonic() < deadline:
                        server.server_close()
                        return self.finish(callback)
                raise SignInError("siwc_callback_connection_limit")

            try:
                yield browser, receive
            finally:
                with self._lock:
                    if self._attempt is not None and self._attempt.cancelled is cancelled:
                        self._attempt = None

    @staticmethod
    def _callback_query(attempt, callback):
        if attempt is None or attempt.claimed or attempt.deadline <= monotonic():
            raise SignInError("expired_siwc_attempt")
        if (not isinstance(callback, str) or len(callback) > 8192
                or not all(33 <= ord(char) <= 126 for char in callback)):
            raise SignInError("invalid_siwc_callback")
        try:
            url = urlsplit(callback)
            query = parse_qs(url.query, strict_parsing=True, keep_blank_values=True, max_num_fields=12)
        except ValueError:
            raise SignInError("invalid_siwc_callback") from None
        state = query.get("state", [""])
        if (url._replace(query="", fragment="").geturl() != attempt.callback or url.fragment
                or any(len(values) != 1 for values in query.values())
                or not state[0].isascii() or not compare_digest(state[0], attempt.state)):
            raise SignInError("invalid_siwc_callback")
        return query

    def finish(self, callback: str) -> Account:
        self._require_transport()
        with self._lock:
            attempt = self._attempt
            query = self._callback_query(attempt, callback)
            attempt.claimed = True
        try:
            return self._exchange_callback(attempt, query)
        finally:
            with self._lock:
                if self._attempt is attempt:
                    self._attempt = None

    def _require_attempt(self, attempt):
        if self._attempt is not attempt or attempt.cancelled.is_set() or self._closed:
            raise SignInError("cancelled_siwc_attempt")
        if monotonic() >= attempt.deadline:
            raise SignInError("expired_siwc_attempt")

    def _exchange_callback(self, attempt, query):
        if "error" in query:
            error = query["error"][0]
            if error == "access_denied":
                raise SignInError("siwc_consent_declined")
            if error in ("unauthorized_client", "invalid_client", "invalid_scope", "temporarily_unavailable"):
                raise SignInError(f"siwc_authorization_{error}")
            raise SignInError("siwc_authorization_failed")
        code = query.get("code", [""])[0]
        if not code:
            raise SignInError("invalid_siwc_callback")
        client = _issued_client(query.get("client_id", [attempt.account.client_id if attempt.account else None])[0])
        if attempt.account and client != attempt.account.client_id:
            raise SignInError("siwc_client_changed")
        reply = self._json("POST", TOKEN, attempt=attempt, data={"grant_type": "authorization_code", "code": code,
                           "client_id": client, "code_verifier": attempt.verifier,
                           "redirect_uri": attempt.callback, "resource": RESOURCE})
        try:
            with self._lock:
                self._require_attempt(attempt)
            return self._activate(attempt, client, reply)
        except Exception:
            # The provider can issue a renewable grant before local admission
            # (including while cancellation is waiting on the HTTP exchange).
            if self.installed_pilot and "refresh_token" in reply:
                try:
                    self._pilot_request("POST", REVOKE, data={"client_id": client,
                        "token": _bearer(reply, "refresh_token"), "token_type_hint": "refresh_token"})
                except SignInError:
                    raise SignInError("siwc_abandoned_grant_revocation_unconfirmed") from None
            raise

    def _activate(self, attempt, client, reply):
        claims = self._claims(_string(reply, "id_token"), client, nonce=attempt.nonce, attempt=attempt)
        subject = _string(claims, "sub")
        if attempt.account and not attempt.account.matches(client, subject):
            raise SignInError("siwc_identity_changed")
        registration = self.store._registration_id(client, subject)
        email = claims.get("email")
        account = Account(registration, client, subject, email if isinstance(email, str) else None, False)
        credentials = self._token_set(reply, account)
        with self.store._transaction() as db:
            with self._lock:
                self._require_attempt(attempt)
                if self.store._version(db, registration) != attempt.version:
                    raise SignInError("siwc_registration_changed")
                self.store._write(db, registration, asdict(credentials))
                # Cancellation and the final commit have one ordering point.
                db.commit()
                if self.store._blocked_registration == registration:
                    self.store._blocked_registration = None
                if self.store._retired_registration == registration:
                    self.store._retired_registration = None
        return credentials.account

    def _json(self, method, url, **kwargs):
        return _object(self._request(method, url, **kwargs))

    def _request(self, method, url, *, attempt=None, **kwargs):
        if attempt is not None:
            with self._lock:
                self._require_attempt(attempt)
        self._require_transport()
        if self.installed_pilot:
            content = self._pilot_request(method, url, **kwargs)
        else:
            import httpx

            try:
                response = self._http.request(method, url, **kwargs)
            except httpx.HTTPError:
                raise SignInError("siwc_exchange_unavailable") from None
            except RuntimeError:
                if self._closed:
                    raise SignInError("siwc_service_closed") from None
                raise
            if response.status_code != 200 or len(response.content) > _MAX_RESPONSE:
                raise SignInError("siwc_exchange_denied")
            content = response.content
        if attempt is not None and not (self.installed_pilot and method == "POST" and url == TOKEN):
            with self._lock:
                self._require_attempt(attempt)
        return content

    def _pilot_request(self, method, url, *, data=None, headers=None):
        if (method, url) not in _PILOT_ENDPOINTS:
            raise SignInError("siwc_pilot_endpoint_not_allowed")
        target = urlsplit(url)
        request_headers = {"Accept": "application/json", **(headers or {})}
        body = None
        if data is not None:
            request_headers["Content-Type"] = "application/x-www-form-urlencoded"
            body = urlencode(data).encode("ascii")
        try:
            with closing(HTTPSConnection(target.hostname, timeout=10, context=self._tls)) as conn:
                conn.request(method, target.path, body=body, headers=request_headers)
                with conn.getresponse() as response:
                    if 300 <= response.status < 400:
                        raise SignInError("siwc_pilot_redirect_refused")
                    if response.status != 200:
                        if url == TOKEN and response.status in (400, 401, 403):
                            try:
                                code = _object(response.read(4096)).get("error")
                            except SignInError:
                                code = None
                            if code in ("invalid_grant", "invalid_client", "invalid_scope",
                                        "access_denied", "unauthorized_client"):
                                raise SignInError(f"siwc_token_{code}")
                        raise SignInError(f"siwc_endpoint_http_{response.status}")
                    content = response.read(_MAX_RESPONSE + 1)
        except ssl.SSLError:
            raise SignInError("siwc_tls_verification_failed") from None
        except (OSError, HTTPException):
            raise SignInError("siwc_exchange_unavailable") from None
        if len(content) > _MAX_RESPONSE:
            raise SignInError("siwc_response_too_large")
        return content

    def _discovery(self, *, attempt=None):
        discovery = self._json("GET", DISCOVERY, attempt=attempt)
        if discovery.get("issuer") != ISSUER:
            raise SignInError("invalid_siwc_issuer")
        if self.installed_pilot:
            expected = {"authorization_endpoint": AUTHORIZE, "token_endpoint": TOKEN,
                        "jwks_uri": JWKS, "revocation_endpoint": REVOKE}
            signing = discovery.get("id_token_signing_alg_values_supported")
            if (any(discovery.get(name) != value for name, value in expected.items())
                    or not isinstance(signing, list) or "RS256" not in signing):
                raise SignInError("siwc_pilot_discovery_mismatch")
        return discovery

    def _claims(self, token, client, *, nonce=None, attempt=None):
        if len(token) > 32768 or token.count(".") != 2:
            raise SignInError("invalid_siwc_id_token")
        header, body, tag = token.split(".")
        header_data = _object(_decode(header))
        if header_data.get("alg") != "RS256" or set(header_data) - {"alg", "kid", "typ"}:
            raise SignInError("unsupported_siwc_id_token")
        kid = _string(header_data, "kid")
        jwks = self._json("GET", _issuer_endpoint(_string(self._discovery(attempt=attempt), "jwks_uri")),
                          attempt=attempt).get("keys")
        if not isinstance(jwks, list) or len(jwks) > 128:
            raise SignInError("invalid_siwc_jwks")
        keys = [key for key in jwks if isinstance(key, dict) and key.get("kid") == kid]
        if len(keys) != 1:
            raise SignInError("unknown_siwc_key")
        key = keys[0]
        if (key.get("kty") != "RSA" or key.get("alg", "RS256") != "RS256" or key.get("use", "sig") != "sig"
                or key.get("key_ops", ["verify"]) != ["verify"]):
            raise SignInError("invalid_siwc_key")
        modulus, exponent, signature = _decode(key.get("n")), _decode(key.get("e")), _decode(tag)
        if (not 256 <= len(modulus) <= 512 or modulus[0] < 128 or not 1 <= len(exponent) <= 4
                or int.from_bytes(exponent, "big") < 3 or len(signature) != len(modulus)
                or not verify_rs256(modulus, exponent, f"{header}.{body}".encode("ascii"), signature)):
            raise SignInError("invalid_siwc_signature")
        claims = _object(_decode(body))
        expires = claims.get("exp")
        if (claims.get("iss") != ISSUER or claims.get("aud") not in (client, [client])
                or claims.get("azp", client) != client or type(expires) is not int or expires <= self.clock()
                or nonce is not None and claims.get("nonce") != nonce):
            raise SignInError("invalid_siwc_claims")
        return claims

    def _token_set(self, reply, account, previous=None):
        lifetime = reply.get("expires_in")
        if (str(reply.get("token_type", "")).lower() != "bearer"
                or type(lifetime) is not int or not 1 <= lifetime <= 86400):
            raise SignInError("invalid_siwc_token_response")
        scopes = tuple(_string(reply, "scope").split()) if "scope" in reply or previous is None else previous.scopes
        identity = _string(reply, "id_token") if "id_token" in reply or previous is None else previous.identity
        refresh = _bearer(reply, "refresh_token") if "refresh_token" in reply else None
        if ("offline_access" in scopes and not refresh) or (PLAN in scopes and "resource.invoke" not in scopes):
            raise SignInError("invalid_siwc_grant")
        account = Account(account.registration, account.client_id, account.subject, account.email, PLAN in scopes)
        return _Credentials(account, _bearer(reply, "access_token"), refresh, identity, scopes, self.clock() + lifetime)

    def _refresh(self, current, *, retire_new=None):
        account = current.account
        reply = self._json("POST", TOKEN, data={"grant_type": "refresh_token", "client_id":
                           account.client_id, "refresh_token": current.refresh, "resource": RESOURCE})
        try:
            if "id_token" in reply:
                claims = self._claims(_string(reply, "id_token"), account.client_id)
                if claims.get("sub") != account.subject:
                    raise SignInError("siwc_identity_changed")
            return self._token_set(reply, account, current)
        except SignInError:
            if self.installed_pilot and "refresh_token" in reply:
                refresh = _bearer(reply, "refresh_token")
                revoked = (self._revoke_refresh(account.client_id, refresh) if retire_new is None else
                           retire_new(_RenewableGrant(account, refresh, current.scopes)))
                if not revoked:
                    raise SignInError("siwc_abandoned_grant_revocation_unconfirmed") from None
            raise

    def restore_renewable(self, *, keep):
        """Restore with the issued client and current provider authorization, before admission."""
        self._require_transport()
        with self.store._transaction() as db:
            saved = self.store._read_renewable()
            if saved is None:
                return None
            phase, parked = saved
            account = parked.account
            if self.store._stored(db, account.registration) is not None:
                raise SignInError("siwc_renewal_account_already_active")
            if not keep or phase != "ready":
                if not self._revoke_renewable(parked):
                    raise SignInError("siwc_revocation_unconfirmed")
                return None
            previous = _Credentials(account, "", parked.refresh, "", parked.scopes, 0)
            current = self._rotate_renewable(previous, 90)
            self.store._durable_registration = account.registration
            try:
                self.store._write(db, account.registration, asdict(current))
                db.commit()
            except (SignInError, OSError, sqlite3.Error):
                self.store._blocked_registration = account.registration
                if not self._revoke_renewable(self.store._ready_entry(current)[1]):
                    raise SignInError("siwc_revocation_unconfirmed") from None
                raise
        return current.account

    def _revoke_renewable(self, grant):
        try:
            self.store._write_renewable(grant, "revoking")
        except (SignInError, OSError):
            if self._revoke_refresh(grant.account.client_id, grant.refresh):
                self.store._clear_renewable()
                self.store._retired_registration = grant.account.registration
                return True
            raise SignInError("siwc_local_revocation_unconfirmed") from None
        if not self._revoke_refresh(grant.account.client_id, grant.refresh):
            return False
        self.store._clear_renewable()
        self.store._retired_registration = grant.account.registration
        return True

    def _rotate_renewable(self, previous, minimum_lifetime):
        self.store._require_current_renewable(previous)
        parked = _RenewableGrant(previous.account, previous.refresh, previous.scopes)
        self.store._write_renewable(parked, "rotating")
        try:
            current = self._refresh(previous, retire_new=self._revoke_renewable)
        except SignInError as exc:
            # A transport error may follow a write. Keep the previous grant only
            # for retirement, and never attempt the same rotation on restart.
            definitive = {"siwc_token_invalid_grant", "siwc_token_invalid_client", "siwc_token_invalid_scope",
                          "siwc_token_access_denied", "siwc_token_unauthorized_client", "siwc_identity_changed"}
            if (str(exc) in definitive and self.store._read_renewable() is not None
                    and not self._revoke_renewable(parked)):
                raise SignInError("siwc_revocation_unconfirmed") from None
            raise
        rotated = (_RenewableGrant(previous.account, current.refresh, previous.scopes)
                   if current.refresh else parked)
        if not current.account.plan_enabled or not current.refresh or "offline_access" not in current.scopes:
            if not self._revoke_renewable(rotated):
                raise SignInError("siwc_revocation_unconfirmed")
            raise SignInError("siwc_plan_not_enabled")
        if current.expires_at <= self.clock() + minimum_lifetime:
            if not self._revoke_renewable(rotated):
                raise SignInError("siwc_revocation_unconfirmed")
            raise SignInError("siwc_token_too_short")
        try:
            self.store._write_renewable(current, "ready")
        except (SignInError, OSError):
            if not self._revoke_renewable(rotated):
                raise SignInError("siwc_revocation_unconfirmed") from None
            raise
        return current

    def lease(self, registration, *, minimum_lifetime=90, allow_refresh=True):
        """Return a process lease. Refresh once across instances and never retry a turn."""
        self._require_transport()
        with self.store._transaction() as db:
            self.store._require_unblocked(registration)
            current = self.store._credentials(db, registration)
            if not current.account.plan_enabled:
                raise SignInError("siwc_plan_not_enabled")
            if current.expires_at <= self.clock() + minimum_lifetime:
                if not allow_refresh or not current.refresh:
                    raise SignInError("siwc_sign_in_required")
                if self.store._durable_registration == registration:
                    try:
                        current = self._rotate_renewable(current, minimum_lifetime)
                        self.store._write(db, registration, asdict(current))
                        db.commit()
                    except (SignInError, OSError, sqlite3.Error):
                        self.store._blocked_registration = registration
                        raise
                else:
                    current = self._refresh(current)
                    self.store._write(db, registration, asdict(current))
            version = self.store._version(db, registration)
        if not current.account.plan_enabled:
            raise SignInError("siwc_plan_not_enabled")
        if current.expires_at <= self.clock() + minimum_lifetime:
            raise SignInError("siwc_token_too_short")
        return AccessLease(current.access, version, current.expires_at)

    @contextmanager
    def unchanged_lease(self, registration, lease):
        """Serialize admission against credentials being rotated or removed."""
        with self.store._transaction() as db:
            self.store._require_unblocked(registration)
            if self.store._version(db, registration) != lease.version or self.clock() >= lease.expires_at:
                raise SignInError("siwc_account_lease_expired_or_revoked")
            yield

    def models(self, registration):
        return self.catalog(registration, self.lease(registration))

    def catalog(self, registration, current):
        with self.unchanged_lease(registration, current):
            reply = self._json("GET", f"{RESOURCE}/models", headers={"Authorization": f"Bearer {current.access}"})
        rows = reply.get("models")
        if not isinstance(rows, list) or len(rows) > 1024:
            raise SignInError("invalid_siwc_catalog")
        return tuple((_string(row, "slug"), _string(row, "display_name")) for row in rows
                     if isinstance(row, dict) and row.get("visibility") == "list")

    def _revoke_refresh(self, client, refresh) -> bool:
        if not refresh:
            return False
        try:
            url = _issuer_endpoint(_string(self._discovery(), "revocation_endpoint"))
            payload = {"token": refresh, "token_type_hint": "refresh_token", "client_id": client}
            try:
                self._request("POST", url, data=payload)
            except SignInError as error:
                if (not self.installed_pilot or str(error) != "siwc_exchange_unavailable"
                        and not str(error).startswith("siwc_endpoint_http_5")):
                    raise
                sleep(0.25)
                self._request("POST", url, data=payload)
            return True
        except SignInError:
            return False

    def sign_out(self, registration) -> bool:
        """Clear this account's local credentials even when revocation is unconfirmed."""
        self._require_transport()
        self.cancel()
        with self.store._transaction() as db:
            if self.store._durable_registration == registration:
                self.store._blocked_registration = registration
                saved = self.store._read_renewable()
                revoked = False
                try:
                    account = self.store._account(db, registration)
                    if account is not None:
                        self._disable_account(db, account)
                        db.commit()
                finally:
                    if saved is not None:
                        revoked = self._revoke_renewable(saved[1])
                if revoked:
                    self.store._blocked_registration = None
                return revoked
            if self.store._retired_registration == registration:
                self.store._blocked_registration = registration
                return True
            current = self.store._credentials(db, registration)
            self._disable_account(db, current.account)
            db.commit()
            return self._revoke_refresh(current.account.client_id, current.refresh)

    def _disable_account(self, db, account):
        self.store._write(db, account.registration, {"account": asdict(Account(
            account.registration, account.client_id, account.subject, account.email, False))})

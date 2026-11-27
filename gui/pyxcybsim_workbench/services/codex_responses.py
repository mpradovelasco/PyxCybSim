"""One session's Responses route, with a host-owned upstream and authorization."""

from contextlib import ExitStack, closing, contextmanager, nullcontext
from functools import partial
from hashlib import sha256
from hmac import compare_digest
from http.client import HTTPConnection, HTTPException, HTTPSConnection, IncompleteRead
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from secrets import token_urlsafe
import socket
import ssl
import json
from re import fullmatch
from threading import BoundedSemaphore, Lock, Thread
from time import monotonic

from core.llm._codex_frames import ProtocolError
from .codex_d1_content import D1Post, MAX_BYTES as D1_MAX_POST
from .codex_d1_stream import D1ResponseStream, require_http_model
from .codex_response_diagnostics import (
    MAX_SECONDS, MAX_STREAM, RequestTrace, StreamObserver, error_code, error_param, probe_sse_start, response_headers,
)
from .codex_response_protocol import CONTRACT, D1ProtocolError, strict_json


PILOT_READ_TIMEOUT = 60
_RESPONSES_HOST = "api.openai.com"


class _Server(ThreadingHTTPServer):
    daemon_threads = False
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def process_request(self, connection, address):
        with self.lock:
            accepted = not self.revoked() and self.slots.acquire(blocking=False)
            if accepted:
                self.active.add(connection)
        if not accepted:
            self.shutdown_request(connection)
            return
        super().process_request(connection, address)

    def service_actions(self):
        if self.stop_signal is not None and self.stop_signal.is_set():
            self.stop_connections()

    def revoked(self):
        return self.stopping or (self.stop_signal is not None and self.stop_signal.is_set())

    def stop_connections(self):
        with self.lock:
            if self.stopping:
                return
            self.stopping = True
            connections = tuple(self.active)
        for connection in connections:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def process_request_thread(self, connection, address):
        try:
            super().process_request_thread(connection, address)
        finally:
            with self.lock:
                self.active.discard(connection)
            self.slots.release()


class _IPv6Server(_Server):
    address_family = socket.AF_INET6

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        super().server_bind()


def responses_route(port, access, *, departure=nullcontext, stop_signal=None, ipv6=False, scoped=False):
    """Issue a local capability. Only the host can attach the upstream bearer."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid_synthetic_provider_port")
    return _route(lambda: HTTPConnection("127.0.0.1", port, timeout=2), access, departure,
                  stop_signal=stop_signal, ipv6=ipv6, scoped=scoped)


def _official_connection():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    return HTTPSConnection(_RESPONSES_HOST, 443, timeout=10, context=context)


def _authenticated_responses_tls(wire):
    return (isinstance(wire, ssl.SSLSocket) and wire.server_hostname == _RESPONSES_HOST
            and wire.context.check_hostname and wire.context.verify_mode == ssl.CERT_REQUIRED
            and bool(wire.getpeercert()))


def verify_responses_endpoint():
    """Perform a bodyless, credential-free request. A redirect never passes preflight."""
    with closing(_official_connection()) as connection:
        connection.connect()
        tls = connection.sock.version()
        connection.request("GET", "/v1/responses")
        with connection.getresponse() as response:
            if response.status not in (401, 405):
                raise ProtocolError(f"siwc_responses_preflight_http_{response.status}")
            return {"host": "api.openai.com", "port": 443, "tls": tls, "status": response.status}


def installed_responses_route(access, *, departure, report=None, stop_signal=None, ipv6=False, approve_body=None,
                              require_d1_post=False):
    if not isinstance(access, str) or not fullmatch(r"[A-Za-z0-9._~+/=-]{1,32768}", access):
        raise ProtocolError("siwc_invalid_access_lease")
    return _route(_official_connection, access, departure, official=True, report=report,
                  stop_signal=stop_signal, ipv6=ipv6, approve_body=approve_body, require_d1_post=require_d1_post)


def disabled_responses_route(*, stop_signal=None, ipv6=False):
    """Bind a local endpoint with no route to a provider."""
    @contextmanager
    def denied():
        raise ProtocolError("siwc_scientific_session_has_no_provider_authority")
        yield

    return _route(None, None, denied, stop_signal=stop_signal, ipv6=ipv6)


@contextmanager
def _route(connect, access, departure, *, official=False, report=None, stop_signal=None, ipv6=False, scoped=False,
           approve_body=None, require_d1_post=False):
    if approve_body is not None and (not official or stop_signal is None):
        raise ValueError("siwc_post_approval_requires_managed_relay")
    if require_d1_post and (approve_body is None or report is None):
        raise ValueError("siwc_response_evidence_requires_managed_relay")
    capability = token_urlsafe(32)
    relay_host = "[::1]" if ipv6 else "127.0.0.1"

    class Responses(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *_):
            pass

        def do_POST(self):
            self.trace = RequestTrace(report)
            self.trace.emit("relay-request")
            try:
                self.proxy_post()
            except ProtocolError as error:
                if require_d1_post and getattr(self, "local_capability_verified", False):
                    trace = self.trace
                    facts = (error.facts() if isinstance(error, D1ProtocolError) else {
                        "contract": CONTRACT, "direction": "post_out", "item_family": "request",
                        "rule": "siwc_d1_post_denied", "tool_intent": False,
                    })
                    facts["tool_intent"] |= trace.tool_intent
                    trace.emit("d1-protocol-denied", **facts, upstream_connected=trace.upstream_connected,
                               upstream_tls_verified=trace.upstream_tls_verified,
                               upstream_write_started=trace.upstream_write_started, terminal=trace.terminal,
                               provider_terminal=trace.provider_terminal, accepted_terminal=trace.accepted_terminal)
                    if trace.downstream_headers_written:
                        trace.reason = "scope_denied"
                        stop_signal.set()
                        return
                try:
                    self.refuse(403, "scope_denied", "Turn authorization expired")
                except OSError:
                    # Revocation may already have closed the downstream socket.
                    pass
            except (OSError, HTTPException) as error:
                stage = self.trace.stage
                if self.server.stopping:
                    reason = "shutdown"
                elif isinstance(error, TimeoutError):
                    reason = "timeout"
                elif isinstance(error, IncompleteRead):
                    reason = "truncated"
                else:
                    reason = "transport_error"
                self.trace.reason = reason
                if self.trace.status is None and stage != "downstream":
                    try:
                        self.refuse(408 if stage == "admission" else 502, reason)
                    except OSError:
                        pass
            finally:
                self.trace.finish()

        def refuse(self, status, reason, message=None):
            self.trace.status, self.trace.reason = status, reason
            try:
                self.send_error(status, message)
            except OSError:
                self.trace.stage = "downstream"
                raise
            finally:
                if (approve_body is not None and getattr(self, "local_capability_verified", False)
                        and reason in {"scope_denied", "request_shape", "request_size", "request_truncated"}):
                    stop_signal.set()

        def end_headers(self):
            super().end_headers()
            if hasattr(self, "trace") and self.request_version != "HTTP/0.9":
                self.trace.downstream_headers_written = True

        def proxy_post(self):
            trace = self.trace
            if (self.requestline.split()[1] != "/v1/responses" or self.headers.get_all("Host") !=
                    [f"{relay_host}:{self.server.server_port}"]):
                self.refuse(404, "route_denied")
                return
            credentials = self.headers.get_all("Authorization", [])
            if len(credentials) != 1 or not compare_digest(
                    credentials[0].encode("latin-1"), f"Bearer {capability}".encode("ascii")):
                self.refuse(403, "capability_denied")
                return
            self.local_capability_verified = True
            if require_d1_post:
                with self.server.lock:
                    self.server.ordinal += 1
                    trace.ordinal = self.server.ordinal
            lengths = self.headers.get_all("Content-Length", [])
            max_post = D1_MAX_POST if require_d1_post else 16 * 1024 * 1024
            if (self.headers.get("Transfer-Encoding") is not None or len(lengths) != 1
                    or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 8
                    or not 0 < int(lengths[0]) <= max_post):
                self.refuse(413, "request_size")
                return
            body = self.rfile.read(int(lengths[0]))
            if len(body) != int(lengths[0]):
                self.refuse(400, "request_truncated")
                return
            headers = {"Content-Type": "application/json", "Accept": "text/event-stream", "Accept-Encoding": "identity"}
            if access is not None:
                headers["Authorization"] = f"Bearer {access}"
            if not official and not scoped:
                scope = departure
            else:
                try:
                    request = strict_json(body.decode("utf-8"))
                    if (not isinstance(request, dict) or request.get("store") is not False
                            or request.get("stream") is not True or not isinstance(request.get("input"), list)
                            or "previous_response_id" in request or "conversation" in request):
                        raise ValueError()
                except (ValueError, UnicodeError, RecursionError):
                    self.refuse(400, "request_shape", "Invalid SIWC Responses request")
                    return
                threads = self.headers.get_all("thread-id", [])
                lite = self.headers.get_all("x-openai-internal-codex-responses-lite", [])
                if len(threads) != 1 or lite not in ([], ["true"]):
                    self.refuse(403, "scope_denied", "Invalid Codex request scope")
                    return
                if official:
                    headers.update({"User-Agent": "PyxCybSim/1.2.0", "originator": "PyxCybSim"})
                    if lite:
                        headers["x-openai-internal-codex-responses-lite"] = "true"
                scope = partial(departure, threads[0], request.get("model"))
            with ExitStack() as resources:
                wire = None
                post = None
                try:
                    approved = None
                    if approve_body is not None:
                        deadline = monotonic() + 8
                        while not self.server.post_lane.acquire(timeout=0.05):
                            if self.server.revoked() or monotonic() >= deadline:
                                trace.emit("relay-post-lane-closed", reason=(
                                    "cancelled" if self.server.revoked() else "deadline"))
                                raise ProtocolError("siwc_d1_post_lane_deadline")
                        resources.callback(self.server.post_lane.release)
                        with scope():
                            if self.server.revoked():
                                raise ProtocolError("responses_route_revoked")
                        # The reviewer may wait for Qt. The consent and turn locks
                        # are held only during the authority checks, never here.
                        approved = approve_body(threads[0], request, body)
                        if require_d1_post:
                            if type(approved) is not D1Post or type(approved.body) is not bytes:
                                raise ProtocolError("siwc_post_body_not_approved")
                            post = approved
                            body, approved = post.body, post.digest
                            post.content.verify_post(post)
                        if approved != sha256(body).hexdigest():
                            raise ProtocolError("siwc_post_body_not_approved")
                        replayed = post.replayed_reasoning_items if post is not None else 0
                        trace.emit("relay-body-approved", body_bytes=len(body), replayed_reasoning_items=replayed,
                                   **({} if replayed else {"sha256": approved}))
                    with scope():
                        if self.server.revoked():
                            raise ProtocolError("responses_route_revoked")
                    trace.stage = "upstream"
                    trace.emit("relay-upstream-start")
                    upstream = resources.enter_context(closing(connect()))
                    if report is not None:
                        selected = request.get("model")
                        if isinstance(selected, str) and fullmatch(r"[A-Za-z0-9./:_-]{1,128}", selected):
                            trace.model = selected
                    try:
                        upstream.connect()
                    except ssl.SSLCertVerificationError:
                        if post is None:
                            raise
                        raise D1ProtocolError("siwc_d1_replay_transport", "actor_echo", "request", "headers") from None
                    trace.upstream_connected = True
                    wire = upstream.sock
                    with self.server.lock:
                        if self.server.revoked():
                            trace.reason = "shutdown"
                            return
                        self.server.active.add(wire)
                    # A connect can finish after project or account revocation.
                    with scope():
                        if (self.server.revoked()
                                or approve_body is not None and sha256(body).hexdigest() != approved):
                            raise ProtocolError("responses_route_revoked")
                        if post is not None:
                            trace.upstream_tls_verified = _authenticated_responses_tls(wire)
                            post.content.verify_post(post, dispatch=True, authenticated_tls=trace.upstream_tls_verified)
                        trace.upstream_write_started = True
                        upstream.request("POST", "/v1/responses", body=body, headers=headers)
                        trace.upstream_write_completed = True
                    wire.settimeout(PILOT_READ_TIMEOUT if official else 30)
                    with upstream.getresponse() as response:
                        trace.upstream_headers = True
                        self.forward_response(response, scope, post)
                finally:
                    if post is not None:
                        post.content.release_post(post)
                    with self.server.lock:
                        self.server.active.discard(wire)

        def forward_response(self, response, scope, post):
            trace = self.trace
            mime, encoding = response_headers(response.headers)
            trace.emit("responses-http", status=response.status, mime=mime, encoding=encoding)
            if 300 <= response.status < 400:
                self.refuse(403, "redirect", "Provider redirect refused")
                return
            if response.status != 200:
                code = "unclassified"
                param = None
                if official and mime == "application/json" and encoding == "identity":
                    try:
                        problem = json.loads(response.read(16385))
                    except (UnicodeError, ValueError, RecursionError):
                        problem = None
                    if isinstance(problem, dict):
                        code = error_code(problem.get("error"))
                        param = error_param(problem.get("error")) or error_param(problem)
                        if code == "unclassified":
                            code = error_code(problem)
                trace.emit("responses-error", code=code, param=param)
                status = response.status if 400 <= response.status < 600 else 502
                if not official:
                    self.refuse(status, "upstream_http_error")
                else:
                    trace.status, trace.reason = status, "upstream_http_error"
                    trace.stage = "downstream"
                    data = json.dumps({"error": {"code": code, "param": param,
                                                 "message": "Provider request failed."}}).encode()
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    trace.stage = "upstream"
                return
            prefix = b""
            if post is not None:
                require_http_model(response.headers, trace.model)
            if mime == "missing" and encoding == "identity" and official:
                buffered, outcome = probe_sse_start(response)
                trace.emit("relay-media-probe", media_probe=outcome, prefix_bytes=len(buffered))
                if outcome == "sse":
                    prefix = buffered
            if mime != "text/event-stream" and not prefix:
                self.refuse(502, "unexpected_mime")
                return
            if encoding != "identity":
                self.refuse(502, "unsupported_encoding")
                return
            trace.status, trace.stage = 200, "downstream"
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            observer = StreamObserver(trace) if report is not None else None
            if post is not None:
                self.forward_d1_stream(response, prefix, scope, post)
                return
            while True:
                trace.stage = "upstream"
                chunk = prefix or response.read1(16384)
                prefix = b""
                if not chunk:
                    if self.server.stopping:
                        trace.reason = "shutdown"
                    elif trace.id_match is False:
                        trace.reason = "response_id_mismatch"
                    elif response.length or observer is not None and observer.incomplete():
                        trace.reason = "truncated"
                    elif report is not None and trace.inspection_limited and not trace.terminal:
                        trace.reason = "inspection_partial"
                    else:
                        trace.reason = "finished" if trace.terminal or report is None else "eof_before_terminal"
                    return
                trace.bytes += len(chunk)
                if observer is not None:
                    if trace.bytes > MAX_STREAM or monotonic() - trace.started >= MAX_SECONDS:
                        trace.inspection_limited = True
                        observer = None
                    else:
                        observer.feed(chunk)
                trace.stage = "downstream"
                self.wfile.write(chunk)

        def forward_d1_stream(self, response, prefix, scope, post):
            trace = self.trace
            gate = D1ResponseStream(post, trace.model, report=trace.emit)
            denial = None

            def observe(data, event_name, start, end):
                nonlocal denial
                if denial is not None:
                    gate.inspect_after_denial(data, event_name)
                    return
                try:
                    gate.observe(data, event_name, start, end)
                except D1ProtocolError as error:
                    denial = error

            observer = StreamObserver(gate, observe=observe, wire_positions=True)
            while True:
                trace.stage = "upstream"
                chunk = prefix or response.read1(16384)
                prefix = b""
                if self.server.revoked():
                    trace.reason = "shutdown"
                    return
                if not chunk:
                    gate.require_terminal()
                    return
                trace.bytes += len(chunk)
                if trace.bytes > MAX_STREAM or monotonic() - trace.started >= MAX_SECONDS:
                    gate.inspection_limited = True
                gate.require_within_limit()
                try:
                    observer.feed(chunk)
                finally:
                    trace.tool_intent = gate.requested_tool
                    trace.provider_terminal = gate.observed_terminal
                if denial is not None:
                    raise denial
                gate.require_within_limit(observer.bytes_read if gate.terminal is None else None)
                if gate.terminal == "response.completed":
                    try:
                        with scope():
                            gate.seal()
                    except D1ProtocolError:
                        raise
                    except (OSError, ProtocolError):
                        raise D1ProtocolError("siwc_d1_stream_terminal_authority", "provider_item", "stream",
                                              "response") from None
                trace.accepted_terminal = gate.terminal
                for data, event_name in gate.drain():
                    if self.server.revoked():
                        trace.reason = "shutdown"
                        return
                    frame = b"data: " + b"\ndata: ".join(data.split(b"\n")) + b"\n\n"
                    trace.stage = "downstream"
                    self.wfile.write(frame)
                    trace.observe(data, event_name)
                if gate.terminal is not None:
                    trace.reason = "finished"
                    return

    server_type, address = (_IPv6Server, "::1") if ipv6 else (_Server, "127.0.0.1")
    with server_type((address, 0), Responses) as server:
        server.active = set()
        server.lock = Lock()
        server.slots = BoundedSemaphore(4)
        server.stopping = False
        server.post_lane = Lock()
        server.ordinal = 0
        server.stop_signal = stop_signal
        thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            yield server.server_port, capability
        finally:
            server.stop_connections()
            server.shutdown()
            thread.join()

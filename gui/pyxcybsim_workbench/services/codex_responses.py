"""One session's Responses route, with a host-owned upstream and authorization."""

from contextlib import contextmanager, nullcontext
from hmac import compare_digest
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from secrets import token_urlsafe
import socket
import ssl
import json
from re import fullmatch
from threading import BoundedSemaphore, Lock, Thread

from core.llm._codex_frames import ProtocolError


class _Server(ThreadingHTTPServer):
    daemon_threads = False
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def process_request(self, connection, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(connection)
            return
        with self.lock:
            self.active.add(connection)
        super().process_request(connection, address)

    def process_request_thread(self, connection, address):
        try:
            super().process_request_thread(connection, address)
        finally:
            with self.lock:
                self.active.discard(connection)
            self.slots.release()


def responses_route(port, access, *, departure=nullcontext):
    """Issue a local capability. Only the host can attach the upstream bearer."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid_synthetic_provider_port")
    return _route(lambda: HTTPConnection("127.0.0.1", port, timeout=2), access, departure)


def _official_connection():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    return HTTPSConnection("api.openai.com", 443, timeout=10, context=context)


def verify_responses_endpoint():
    """Perform a bodyless, credential-free request. A redirect never passes preflight."""
    from contextlib import closing
    with closing(_official_connection()) as connection:
        connection.connect()
        tls = connection.sock.version()
        connection.request("GET", "/v1/responses")
        with connection.getresponse() as response:
            if response.status not in (401, 405):
                raise ProtocolError(f"siwc_responses_preflight_http_{response.status}")
            return {"host": "api.openai.com", "port": 443, "tls": tls, "status": response.status}


def installed_responses_route(access, *, departure, report):
    if not isinstance(access, str) or not fullmatch(r"[A-Za-z0-9._~+/=-]{1,32768}", access):
        raise ProtocolError("siwc_invalid_access_lease")
    return _route(_official_connection, access, departure, report=report)


@contextmanager
def _route(connect, access, departure, *, report=None):
    capability = token_urlsafe(32)

    class Responses(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *_):
            pass

        def do_POST(self):
            if (self.requestline.split()[1] != "/v1/responses" or self.headers.get_all("Host") !=
                    [f"127.0.0.1:{self.server.server_port}"]):
                self.send_error(404)
                return
            credentials = self.headers.get_all("Authorization", [])
            if len(credentials) != 1 or not compare_digest(
                    credentials[0].encode("latin-1"), f"Bearer {capability}".encode("ascii")):
                self.send_error(403)
                return
            lengths = self.headers.get_all("Content-Length", [])
            if (self.headers.get("Transfer-Encoding") is not None or len(lengths) != 1
                    or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 8
                    or not 0 < int(lengths[0]) <= 16 * 1024 * 1024):
                self.send_error(413)
                return
            body = self.rfile.read(int(lengths[0]))
            if len(body) != int(lengths[0]):
                self.send_error(400)
                return
            if report is not None:
                try:
                    request = json.loads(body)
                    if (not isinstance(request, dict) or request.get("store") is not False
                            or request.get("stream") is not True or not isinstance(request.get("input"), list)
                            or "previous_response_id" in request):
                        raise ValueError()
                except (ValueError, UnicodeError, RecursionError):
                    self.send_error(400, "Invalid SIWC Responses request")
                    return
                threads = self.headers.get_all("thread-id", [])
                lite = self.headers.get_all("x-openai-internal-codex-responses-lite", [])
                if len(threads) != 1 or lite not in ([], ["true"]):
                    self.send_error(403, "Invalid Codex request scope")
                    return
            upstream = connect()
            wire = None
            streaming = False
            try:
                headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
                if access is not None:
                    headers["Authorization"] = f"Bearer {access}"
                if report is not None:
                    headers.update({"User-Agent": "PyxCybSim/1.2.0", "originator": "PyxCybSim"})
                    if lite:
                        headers["x-openai-internal-codex-responses-lite"] = "true"
                    scope = departure(threads[0], request.get("model"))
                else:
                    scope = departure()
                with scope:
                    upstream.connect()
                    wire = upstream.sock
                    with self.server.lock:
                        if self.server.stopping:
                            return
                        self.server.active.add(wire)
                    upstream.request("POST", "/v1/responses", body=body, headers=headers)
                wire.settimeout(60 if report is not None else 30)
                with upstream.getresponse() as response:
                    if report is not None:
                        report("responses-http", status=response.status)
                    if 300 <= response.status < 400:
                        self.send_error(403, "Provider redirect refused")
                        return
                    if response.status != 200:
                        if report is not None and response.headers.get_content_type() == "application/json":
                            try:
                                problem = json.loads(response.read(16384))
                            except (UnicodeError, ValueError, RecursionError):
                                problem = None
                            error = problem.get("error") if isinstance(problem, dict) else None
                            if isinstance(error, dict):
                                code = error.get("code") or error.get("type")
                                known = ("model_not_found", "invalid_request_error", "invalid_api_key",
                                         "insufficient_scope", "subscription_sharing_usage_limit_exceeded",
                                         "subscription_sharing_usage_unavailable", "rate_limit_exceeded")
                                report("responses-error", code=code if code in known else "unclassified")
                        self.send_error(response.status if 400 <= response.status < 600 else 502)
                        return
                    if response.headers.get_content_type() != "text/event-stream":
                        self.send_error(502)
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    streaming = True
                    if report is None:
                        while chunk := response.read1(16384):
                            self.wfile.write(chunk)
                    else:
                        self.stream_pilot(response)
            except ProtocolError:
                self.send_error(403, "Turn authorization expired")
            except (OSError, HTTPException):
                if not streaming:
                    self.send_error(502)
            finally:
                with self.server.lock:
                    self.server.active.discard(wire)
                upstream.close()

        def stream_pilot(self, response):
            # Forward SSE unchanged. Inspect bounded, complete single-line
            # Responses events solely for status and service-reported model.
            continuation = False
            while line := response.readline(262144):
                if not continuation and line.endswith(b"\n") and line.startswith(b"data:"):
                    try:
                        event = json.loads(line[5:])
                    except (ValueError, UnicodeError, RecursionError):
                        event = None
                    if isinstance(event, dict) and event.get("type") in (
                            "response.completed", "response.failed", "response.incomplete"):
                        obj = event.get("response")
                        model = obj.get("model") if isinstance(obj, dict) else None
                        report(event["type"], model=model if isinstance(model, str)
                               and fullmatch(r"[A-Za-z0-9_./:-]{1,128}", model) else None)
                continuation = not line.endswith(b"\n")
                self.wfile.write(line)

    with _Server(("127.0.0.1", 0), Responses) as server:
        server.active = set()
        server.lock = Lock()
        server.slots = BoundedSemaphore(4)
        server.stopping = False
        thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            yield server.server_port, capability
        finally:
            with server.lock:
                server.stopping = True
            server.shutdown()
            with server.lock:
                for connection in server.active:
                    try:
                        connection.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
            thread.join()

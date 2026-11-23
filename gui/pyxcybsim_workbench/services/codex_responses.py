"""One session's Responses route to its authorized synthetic provider."""

from contextlib import contextmanager, nullcontext
from hmac import compare_digest
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from secrets import token_urlsafe
import socket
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


@contextmanager
def responses_route(port, access, *, departure=nullcontext):
    """Issue a local capability. Only the host can attach the upstream bearer."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid_synthetic_provider_port")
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
            upstream = HTTPConnection("127.0.0.1", port, timeout=2)
            wire = None
            streaming = False
            try:
                headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
                if access is not None:
                    headers["Authorization"] = f"Bearer {access}"
                with departure():
                    upstream.connect()
                    wire = upstream.sock
                    with self.server.lock:
                        if self.server.stopping:
                            return
                        self.server.active.add(wire)
                    upstream.request("POST", "/v1/responses", body=body, headers=headers)
                wire.settimeout(30)
                with upstream.getresponse() as response:
                    if 300 <= response.status < 400:
                        self.send_error(403, "Provider redirect refused")
                        return
                    if response.status != 200:
                        self.send_error(response.status if 400 <= response.status < 600 else 502)
                        return
                    if response.headers.get_content_type() != "text/event-stream":
                        self.send_error(502)
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    streaming = True
                    while chunk := response.read1(16384):
                        self.wfile.write(chunk)
            except ProtocolError:
                self.send_error(403, "Turn authorization expired")
            except (OSError, HTTPException):
                if not streaming:
                    self.send_error(502)
            finally:
                with self.server.lock:
                    self.server.active.discard(wire)
                upstream.close()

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

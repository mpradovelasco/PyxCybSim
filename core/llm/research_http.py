"""Direct bounded HTTPS for research routes with an already approved exact URL."""
from __future__ import annotations

import http.client
import io
import ipaddress
import re
import socket
import ssl
from collections import deque
from contextlib import suppress
from dataclasses import dataclass, replace
from queue import Empty, Queue
from threading import BoundedSemaphore, Event, Lock, Thread
from time import monotonic
from urllib.parse import urlsplit

from .research import ResearchError

_DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_PUBLIC_PATH = re.compile(r"(?:/[A-Za-z0-9._~!$&'()*+,;=:@%-]*)*")
_SPECIAL_NETWORKS = tuple(map(ipaddress.IPv4Network, ("192.0.0.0/24", "192.88.99.0/24")))
_WORKERS = BoundedSemaphore(4)


def public_document_url(value):
    """Allow exact public HTTPS links without signed queries, userinfo or fragments."""
    if (type(value) is not str or not value.isascii() or len(value) > 800
            or not value.startswith("https://") or re.search(r"[\x00-\x20\x7f?#\\]", value)):
        raise ResearchError("research_invalid_url")
    try:
        parsed = urlsplit(value)
    except ValueError:
        raise ResearchError("research_invalid_url") from None
    host = parsed.netloc.lower()
    labels = host.split(".")
    if (len(host) > 253 or len(labels) < 2
            or any(not _DNS_LABEL.fullmatch(label) for label in labels)
            or not labels[-1][0].isalpha()
            or labels[-1] in {"localhost", "local", "internal", "lan", "home", "onion"}):
        raise ResearchError("research_forbidden_endpoint")
    path = parsed.path or "/"
    if (path.startswith("//") or not _PUBLIC_PATH.fullmatch(path) or re.search(r"%(?![0-9a-fA-F]{2})", path)
            or re.search(r"%(?:[01][0-9a-f]|2e|2f|5c|7f)", path, re.I)
            or any(part in {".", ".."} for part in path.split("/"))):
        raise ResearchError("research_invalid_url")
    return f"https://{host}{path}"


def approved_target(backend, preview):
    """Rebuild the exact target before any I/O to catch mutated routes or inputs."""
    target = backend.target(preview.operation, preview.target.value, pmcid=preview.target.pmcid)
    if preview.route != backend.route or replace(target, source_revision=preview.target.source_revision) != preview.target:
        raise ResearchError("research_target_changed")
    return target


class RateLimit:
    def __init__(self, clock=monotonic, *, requests=20, window_seconds=60):
        self.clock = clock
        self.requests = requests
        self.window_seconds = window_seconds
        self._requests = deque()
        self._lock = Lock()

    def claim(self):
        with self._lock:
            now = self.clock()
            while self._requests and now - self._requests[0] >= self.window_seconds:
                self._requests.popleft()
            if len(self._requests) >= self.requests:
                raise ResearchError("research_rate_limited")
            self._requests.append(now)


def numeric_address(host, resolver, sockets=socket):
    answers = resolver(host, 443, sockets.AF_INET, sockets.SOCK_STREAM, sockets.IPPROTO_TCP)
    if not 1 <= len(answers) <= 16:
        raise ResearchError("research_dns_invalid")
    for family, kind, protocol, _, address in answers:
        if (family, kind, protocol) != (sockets.AF_INET, sockets.SOCK_STREAM, sockets.IPPROTO_TCP):
            raise ResearchError("research_dns_invalid")
        ip = ipaddress.IPv4Address(address[0])
        if (address[1] != 443 or not ip.is_global or ip.is_reserved or ip.is_multicast
                or any(ip in network for network in _SPECIAL_NETWORKS)):
            raise ResearchError("research_forbidden_address")
    # One checked numeric address. No DNS re-resolution or alternate on failure.
    return answers[0][4]


class _Deadline:
    def __init__(self, seconds, cancelled, sockets, tls_api):
        self.end = monotonic() + seconds
        self.cancelled = cancelled
        self.sockets = sockets
        self.tls_api = tls_api
        self._stopped = Event()
        self._socket = None
        self._lock = Lock()

    def remaining(self):
        if self._stopped.is_set() or self.cancelled():
            raise ResearchError("research_cancelled")
        left = self.end - monotonic()
        if left <= 0:
            raise ResearchError("research_timeout")
        return left

    def attach(self, sock):
        with self._lock:
            sock.settimeout(self.remaining())
            self._socket = sock

    def secure(self, raw, host):
        tls_api = self.tls_api
        # A bare SSLContext ignores SSLKEYLOGFILE and uses platform trust roots.
        context = tls_api.SSLContext(tls_api.PROTOCOL_TLS_CLIENT)
        context.verify_mode = tls_api.CERT_REQUIRED
        context.check_hostname = True
        context.load_default_certs(tls_api.Purpose.SERVER_AUTH)
        with self._lock:
            raw.settimeout(self.remaining())
            tls = context.wrap_socket(raw, server_hostname=host, do_handshake_on_connect=False)
            self._socket = tls
        return tls

    def abort(self):
        self._stopped.set()
        with self._lock:
            if self._socket is not None:
                with suppress(OSError):
                    self._socket.shutdown(self.sockets.SHUT_RDWR)


class _HTTPStream(io.RawIOBase):
    def __init__(self, tls, limit, deadline):
        super().__init__()
        self._tls = tls
        self._remaining = limit
        self._deadline = deadline

    def makefile(self, _mode):
        return io.BufferedReader(self)

    def readable(self):
        return True

    def readinto(self, buffer):
        if not buffer:
            return 0
        self._tls.settimeout(self._deadline.remaining())
        received = self._tls.recv_into(buffer, min(len(buffer), self._remaining + 1))
        self._deadline.remaining()
        if received > self._remaining:
            raise ResearchError("research_http_response_too_large")
        self._remaining -= received
        return received


@dataclass(frozen=True, slots=True)
class HTTPPayload:
    body: bytes
    media_type: str


def request_bytes(host, path_and_query, accept):
    if (not path_and_query.startswith("/") or path_and_query.startswith("//")
            or not path_and_query.isascii() or re.search(r"[\x00-\x20\x7f#\\]", path_and_query)):
        raise ResearchError("research_forbidden_endpoint")
    return (f"GET {path_and_query} HTTP/1.1\r\n"
            f"Host: {host}\r\nAccept: {accept}\r\nAccept-Encoding: identity\r\n"
            "Connection: close\r\nUser-Agent: PyxCybSim-Research/1\r\n\r\n").encode("ascii")


def exchange(host, request, limits, *, cancelled, before_send, on_response,
             rate, accepted, rejected=None, unsupported_media=None, sockets=socket, tls_api=ssl):
    """Send one guarded request, pin DNS to one checked address and refuse redirects."""
    deadline = _Deadline(limits.seconds, cancelled, sockets, tls_api)
    deadline.remaining()
    if not _WORKERS.acquire(blocking=False):
        raise ResearchError("research_transport_busy")
    result = Queue(maxsize=1)

    def run():
        try:
            deadline.remaining()
            address = numeric_address(host, sockets.getaddrinfo, sockets)
            deadline.remaining()
            with sockets.socket(sockets.AF_INET, sockets.SOCK_STREAM, sockets.IPPROTO_TCP) as raw:
                deadline.attach(raw)
                raw.connect(address)
                with deadline.secure(raw, host) as tls:
                    tls.do_handshake()
                    deadline.remaining()
                    before_send()
                    tls.settimeout(deadline.remaining())
                    tls.sendall(request)
                    stream = _HTTPStream(tls, limits.http_bytes, deadline)
                    with http.client.HTTPResponse(stream, method="GET") as response:
                        response.begin()
                        on_response()
                        payload = read_response(response, limits.response_bytes, deadline, accepted,
                                                rejected, unsupported_media)
            result.put_nowait((payload, None))
        except ResearchError as exc:
            result.put_nowait((None, exc.code))
        except TimeoutError:
            result.put_nowait((None, "research_timeout"))
        except (ValueError, http.client.HTTPException):
            result.put_nowait((None, "research_invalid_http_response"))
        except OSError:
            result.put_nowait((None, "research_network_unavailable"))
        except Exception:
            result.put_nowait((None, "research_transport_failed"))
        finally:
            _WORKERS.release()

    try:
        rate.claim()
        Thread(target=run, name="pyx-research-https", daemon=True).start()
    except BaseException:
        _WORKERS.release()
        raise
    try:
        while True:
            wait = min(deadline.remaining(), 0.025)
            try:
                payload, error = result.get(timeout=wait)
            except Empty:
                continue
            deadline.remaining()
            if error:
                raise ResearchError(error)
            return payload
    finally:
        deadline.abort()


def read_response(response, limit, deadline, accepted, rejected=None, unsupported_media=None):
    status = response.status
    if 300 <= status < 400:
        raise ResearchError("research_redirect_forbidden")
    if status == 429:
        raise ResearchError("research_quota_or_rate_limit")
    if rejected and status in rejected:
        raise ResearchError(rejected[status])
    if status != 200:
        raise ResearchError("research_http_rejected")

    headers = response.headers
    media = headers.get_all("Content-Type") or []
    encoding = headers.get_all("Content-Encoding") or []
    lengths = headers.get_all("Content-Length") or []
    transfers = headers.get_all("Transfer-Encoding") or []
    media_type = headers.get_content_type()
    if len(media) == 1 and unsupported_media and media_type in unsupported_media:
        raise ResearchError(unsupported_media[media_type])
    if (len(media) != 1 or media_type not in accepted
            or headers.get_content_charset() not in {None, "utf-8"}
            or [item.lower() for item in encoding] not in ([], ["identity"])):
        raise ResearchError("research_content_type_unsupported")
    if (len(lengths) > 1 or (lengths and not re.fullmatch(r"[0-9]{1,16}", lengths[0]))
            or [item.lower() for item in transfers] not in ([], ["chunked"])
            or (lengths and transfers)):
        raise ResearchError("research_invalid_http_response")
    length = int(lengths[0]) if lengths else None
    if length is not None and length > limit:
        raise ResearchError("research_response_too_large")

    body = bytearray()
    while True:
        deadline.remaining()
        part = response.read1(min(8192, limit + 1 - len(body)))
        if not part:
            break
        body.extend(part)
        if len(body) > limit:
            raise ResearchError("research_response_too_large")
    if length is not None and len(body) != length:
        raise ResearchError("research_invalid_http_response")
    return HTTPPayload(bytes(body), media_type)

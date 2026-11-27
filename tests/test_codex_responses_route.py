"""Checks on the host's Responses admission and HTTP forwarding boundary."""

from contextlib import contextmanager, nullcontext
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread

import pytest

from core.llm._codex_frames import ProtocolError
from gui.pyxcybsim_workbench.services import codex_responses
from gui.pyxcybsim_workbench.services.codex_responses import responses_route

pytestmark = pytest.mark.sandbox


@contextmanager
def listener(action, *, accepted=None, tls=None):
    class Server(ThreadingHTTPServer):
        def get_request(self):
            connection = super().get_request()
            if accepted is not None:
                accepted.append(True)
            return connection

    class Origin(BaseHTTPRequestHandler):
        def do_POST(self):
            action(self, self.rfile.read(int(self.headers["Content-Length"])))

        def log_message(self, *_):
            pass

    with Server(("127.0.0.1", 0), Origin) as server:
        if tls is not None:
            server.socket = tls.wrap_socket(server.socket, server_side=True)
        thread = Thread(target=server.serve_forever, args=(0.03,), daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


def post(port, token, path="/v1/responses", *, body=b"synthetic payload", **extra):
    client = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        client.request("POST", path, body=body,
                       headers={"Authorization": f"Bearer {token}", **extra})
        with client.getresponse() as response:
            return response.status, response.getheader("Location"), response.read()
    finally:
        client.close()


def test_redirect_matrix_and_relay_admission():
    destinations = []
    controls = []
    accepted = []
    consent = Event()

    @contextmanager
    def departure():
        if not consent.is_set():
            raise ProtocolError("test_revoked")
        yield

    def unexpected(handler, body):
        destinations.append(body)
        handler.send_error(403)

    def origin(handler, body):
        controls.append((handler.path, handler.headers.get("Authorization"), body))
        handler.send_response(status)
        handler.send_header("Location", target)
        handler.end_headers()

    with listener(unexpected) as other, listener(origin, accepted=accepted) as port:
        with responses_route(port, "fixture-upstream", departure=departure) as (route, token):
            # These rejections happen before the relay reads the body. Test
            # the status without racing Windows TCP close against a body write.
            for path in ("/alternate", "//v1/responses", "/v1/responses?extra", f"http://127.0.0.1:{other}/"):
                assert post(route, token, path, body=b"")[0] == 404
            assert post(route, token, Host="invalid.example", body=b"")[0] == 404
            assert post(route, "fixture-upstream", body=b"")[0] == 403
            assert post(route, token)[0] == 403
            assert not controls and not accepted
            consent.set()
            for status in (300, 301, 302, 303, 304, 307, 308):
                for target in ("/alternate", f"http://127.0.0.1:{other}/alternate"):
                    code, location, message = post(route, token)
                    assert (code, location) == (403, None)
                    assert b"Provider redirect refused" in message
            consent.clear()
            assert post(route, token)[0] == 403
        assert controls == [("/v1/responses", "Bearer fixture-upstream", b"synthetic payload")] * 14
        assert len(accepted) == 14
        assert destinations == []


def test_revocation_between_connect_and_post_denies_the_body():
    connected, revoked = Event(), Event()
    received = []

    class DelayedConnection(HTTPConnection):
        def connect(self):
            super().connect()
            connected.set()
            assert revoked.wait(2)

    @contextmanager
    def departure():
        if revoked.is_set():
            raise ProtocolError("test_revoked")
        yield

    with listener(lambda _handler, body: received.append(body)) as port:
        with codex_responses._route(lambda: DelayedConnection("127.0.0.1", port), None, departure) as (relay, token):
            with ThreadPoolExecutor(1) as client:
                result = client.submit(post, relay, token)
                try:
                    assert connected.wait(2)
                finally:
                    revoked.set()
                assert result.result(3)[0] == 403
    assert received == []


def test_scoped_relay_accepts_only_one_current_thread_and_unambiguous_input():
    received, accepted = [], []

    @contextmanager
    def departure(thread, model):
        if (thread, model) != ("current-thread", "fixture-model"):
            raise ProtocolError("fixture_scope_changed")
        yield

    def origin(handler, body):
        received.append(body)
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()

    request = b'{"input":[],"store":false,"stream":true,"model":"fixture-model"}'
    with listener(origin, accepted=accepted) as port:
        with responses_route(port, None, departure=departure, scoped=True) as (relay, capability):
            assert post(relay, capability, body=request, **{"thread-id": "previous-thread"})[0] == 403
            for extra in (b'"store":false,', b'"previous_response_id":"old",', b'"conversation":"old",'):
                assert post(relay, capability, body=b"{" + extra + request[1:],
                            **{"thread-id": "current-thread"})[0] == 400
            assert not accepted
            assert post(relay, capability, body=request, **{"thread-id": "current-thread"})[0] == 200
    assert received == [request] and accepted == [True]


def test_stop_signal_interrupts_the_active_route_before_teardown():
    from contextlib import closing

    closed, revoke = Event(), Event()

    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        handler.wfile.write(b"data: first\n\n")
        handler.connection.settimeout(4)
        if not handler.rfile.read(1):
            closed.set()

    with listener(origin) as port, responses_route(port, None, stop_signal=revoke) as (relay, token):
        with closing(HTTPConnection("127.0.0.1", relay, timeout=3)) as client:
            client.request("POST", "/v1/responses", body=b"synthetic",
                           headers={"Authorization": f"Bearer {token}"})
            with client.getresponse() as response:
                assert response.readline() == b"data: first\n"
                revoke.set()
                assert response.read() == b"\n"
                assert closed.wait(2)
            with pytest.raises(OSError):
                post(relay, token)


@pytest.mark.parametrize("pilot", [False, True], ids=["local-fixture", "installed-relay"])
def test_stream_delivers_first_event_and_closes_pending_upstream(monkeypatch, pilot):
    upstream_closed = Event()

    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        handler.wfile.write(b"data: first\n\n")
        handler.connection.settimeout(4)
        if not handler.rfile.read(1):
            upstream_closed.set()

    with listener(origin) as port:
        body = b'{"model":"synthetic","store":false,"stream":true,"input":[]}'
        facts = []
        if pilot:
            monkeypatch.setattr(codex_responses, "_official_connection", lambda: HTTPConnection("127.0.0.1", port))
            relay = codex_responses.installed_responses_route("synthetic", departure=lambda *_: nullcontext(),
                        report=lambda event, **fields: facts.append((event, fields)))
        else:
            relay = responses_route(port, None)
        with relay as (route, token):
            client = HTTPConnection("127.0.0.1", route, timeout=3)
            try:
                client.request("POST", "/v1/responses", body=body, headers={"Authorization": f"Bearer {token}",
                                                                            "thread-id": "synthetic-thread"})
                response = client.getresponse()
                assert response.status == 200 and response.readline() == b"data: first\n"
                assert "relay-finished" not in dict(facts)
            finally:
                client.close()
        assert upstream_closed.wait(1)
        response.close()
        with pytest.raises(OSError):
            post(route, token)

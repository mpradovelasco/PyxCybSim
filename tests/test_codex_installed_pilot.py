from concurrent.futures import Future
from contextlib import closing, contextmanager, nullcontext
from http.client import HTTPConnection
import json
from pathlib import Path
import re
from socketserver import _SocketWriter
import ssl
from threading import Event
from types import SimpleNamespace

import pytest

from core.llm._codex_frames import ProtocolError
from gui.pyxcybsim_workbench import app
from gui.pyxcybsim_workbench.services import codex_responses as route
from gui.pyxcybsim_workbench.services import codex_response_diagnostics as diag
from gui.pyxcybsim_workbench.services import siwc_installed_pilot
from gui.pyxcybsim_workbench.services.codex_local_runtime import InstalledSiwcRuntime, LocalCodexRuntime
from gui.pyxcybsim_workbench.services.codex_siwc import SiwcFixtureWorkspace
from tests.test_codex_responses_route import listener


pytestmark = pytest.mark.sandbox


def test_browser_cancel_retires_an_account_returned_while_closing(monkeypatch):
    authorized, completed = Future(), Future()
    authorized.set_result(SimpleNamespace(url="fixture"))
    order = []
    browser = SimpleNamespace(authorization=authorized, completed=completed,
                              cancel=lambda: order.append("cancel"))
    auth = SimpleNamespace(start_browser_sign_in=lambda _: browser,
                           sign_out=lambda registration: order.append(registration) or True)
    dialog = SimpleNamespace(setLabelText=lambda _: None, wasCanceled=lambda: False)

    @contextmanager
    def navigation(_):
        ready = Event()
        ready.set()
        yield ready

    def until(_app, predicate, *, seconds, cancel=None):
        if seconds == 300:
            raise ProtocolError("siwc_pilot_cancelled_or_timed_out")
        if seconds == 30:
            assert order == ["cancel"]
            completed.set_result(SimpleNamespace(registration="fixture-revoked"))
        assert predicate()

    monkeypatch.setattr(siwc_installed_pilot, "_guest_browser", navigation)
    monkeypatch.setattr(siwc_installed_pilot, "_until", until)
    with pytest.raises(ProtocolError, match="cancelled_or_timed_out"):
        siwc_installed_pilot._account(None, auth, dialog, lambda *_args, **_facts: None)
    assert order == ["cancel", "fixture-revoked", "cancel"]


@pytest.mark.parametrize("installed", [False, True], ids=["ordinary-local", "installed-pilot"])
def test_alternate_logon_requires_an_offline_siwc_fixture(tmp_path, installed):
    missing = tmp_path / "unused-codex.exe"
    runtime = (InstalledSiwcRuntime(missing, None, report=None, budget=tmp_path / "unused-budget")
               if installed else LocalCodexRuntime(missing, 1))
    token = "fixture-unused" if installed else None
    with pytest.raises(ValueError, match="codex_alternate_logon_requires_offline_fixture"):
        with runtime._open(None, None, tmp_path, fixture_token=token, identity=object()):
            pytest.fail("Alternate credentials must not be admitted by this runtime")


def test_future_sse_types_and_explicit_default_message():
    trace = diag.RequestTrace(None)
    observer = diag.StreamObserver(trace)
    observer.feed(b'event: response.future\ndata: {"type":"response.future"}\n\n')
    assert trace.unknown_events == 1 and trace.last_event == "other" and trace.malformed == 0
    observer.feed(b'event: message\ndata: {"type":"response.completed","response":{"id":"fixture"}}\n\n')
    assert trace.terminal == "response.completed" and trace.malformed == 0


@pytest.mark.parametrize("observe", [True, False], ids=["with-reporter", "without-reporter"])
def test_installed_route_preserves_stream_and_confirms_provider_model(monkeypatch, observe):
    facts = []
    contact = []
    @contextmanager
    def departure(thread, model):
        if (thread, model) != ("root", "configured-synthetic"):
            raise ProtocolError("outside_root_turn")
        yield
    def origin(handler, body):
        contact.append((handler.path, handler.headers.get("Authorization"), body,
                        handler.headers.get("x-openai-internal-codex-responses-lite")))
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        handler.wfile.write(b'data: {"type":"response.completed","response":{"id":"ref","model":"configured-synthetic-2026-01-01"}}\n\n')
    request = b'{"model":"configured-synthetic","store":false,"stream":true,"input":[]}'
    def report(event, **data):
        facts.append((event, data))

    with listener(origin) as port:
        monkeypatch.setattr(route, "_official_connection", lambda: HTTPConnection("127.0.0.1", port))
        with route.installed_responses_route("fixture-pilot", departure=departure,
                report=report if observe else None) as (local, cap):
            client = HTTPConnection("127.0.0.1", local)
            try:
                client.request("POST", "/v1/responses", b'{"store":true}', {"Authorization": f"Bearer {cap}"})
                assert client.getresponse().status == 400
                headers = {"Authorization": f"Bearer {cap}", "x-openai-internal-codex-responses-lite": "true"}
                for scope in ({}, {"thread-id": "child"}, {"thread-id": "root",
                              "x-openai-internal-codex-responses-lite": "unexpected"}):
                    client.request("POST", "/v1/responses", request, {**headers, **scope})
                    with client.getresponse() as rejected:
                        assert rejected.status == 403
                        rejected.read()
                client.request("POST", "/v1/responses", request, {**headers, "thread-id": "root"})
                with client.getresponse() as reply:
                    assert reply.status == 200 and b"configured-synthetic-2026-01-01" in reply.read()
            finally:
                client.close()
    assert contact == [("/v1/responses", "Bearer fixture-pilot", request, "true")]
    if not observe:
        assert not facts
        return
    requests = [data["request_ref"] for check, data in facts if check == "relay-request"]
    assert len(requests) == len(set(requests)) == 5
    assert [data["request_ref"] for check, data in facts if check == "relay-upstream-start"] == [requests[-1]]
    for ref in requests:
        assert re.fullmatch(r"[0-9a-f]{16}", ref)
        rows = [(kind, fields) for kind, fields in facts if fields["request_ref"] == ref]
        times = [fields["elapsed_ms"] for _, fields in rows]
        assert times == sorted(times) and rows[-1][0] == "relay-finished"
        if ref == requests[-1]:
            assert [kind for kind, _ in rows] == ["relay-request", "relay-upstream-start", "responses-http",
                                                   "response.completed", "relay-finished"]
    finishes = [row for event, row in facts if event == "relay-finished"]
    assert [row["reason"] for row in finishes] == ["request_shape", "scope_denied", "scope_denied",
                                                    "scope_denied", "finished"]
    assert [(row["status"], row["mime"], row["encoding"]) for kind, row in facts
            if kind == "responses-http"] == [(200, "text/event-stream", "identity")]
    assert [row["model"] for kind, row in facts if kind == "response.completed"] == ["configured-synthetic-2026-01-01"]


def test_preflight_requires_authenticated_tls_and_refuses_redirect(monkeypatch, tmp_path):
    keylog = tmp_path / "keys"
    monkeypatch.setenv("SSLKEYLOGFILE", str(keylog))
    connection = route._official_connection()
    assert connection.host == "api.openai.com" and connection.port == 443
    assert connection._context.check_hostname and connection._context.verify_mode == ssl.CERT_REQUIRED
    assert not keylog.exists()
    calls = []
    class Connection:
        sock = type("TLS", (), {"version": lambda self: "TLSv1.3"})()
        def connect(self): pass
        def close(self): pass
        def request(self, *args): calls.append(args)
        def getresponse(self): return nullcontext(type("Reply", (), {"status": 307})())
    monkeypatch.setattr(route, "_official_connection", Connection)
    with pytest.raises(ProtocolError, match="307"):
        route.verify_responses_endpoint()
    assert calls == [("GET", "/v1/responses")]


@pytest.mark.parametrize("at_connection_factory", [True, False], ids=["create-tls-context", "connect"])
def test_authorized_request_identified_even_when_connect_fails(monkeypatch, at_connection_factory):
    calls, facts = [], []

    class NoNetwork:
        def connect(self):
            calls.append("connect")
            raise OSError("private diagnostic")

        def request(self, *_args, **_kwargs):
            pytest.fail("Unexpected upstream request")

        def close(self):
            calls.append("close")

    def create():
        calls.append("create")
        if at_connection_factory:
            raise OSError("private context diagnostic")
        return NoNetwork()

    monkeypatch.setattr(route, "_official_connection", create)
    with route.installed_responses_route("fixture-synthetic", departure=lambda *_: nullcontext(),
            report=lambda check, **fields: facts.append((check, fields))) as (local, cap):
        with closing(HTTPConnection("127.0.0.1", local, timeout=3)) as client:
            client.request("POST", "/v1/responses", b'{"model":"synthetic","store":false,"stream":true,"input":[]}',
                           {"Authorization": "Bearer " + cap, "thread-id": "synthetic"})
            with client.getresponse() as response:
                assert response.status == 502 and b"private" not in response.read()
    assert calls == (["create"] if at_connection_factory else ["create", "connect", "close"])
    assert [check for check, _ in facts] == ["relay-request", "relay-upstream-start", "relay-finished"]
    assert len({fields["request_ref"] for _, fields in facts}) == 1
    end = facts[-1][1]
    assert (end["stage"], end["reason"], end["status"]) == ("upstream", "transport_error", 502)
    assert not any(end[field] for field in ("upstream_write_started", "upstream_write_completed", "upstream_headers"))


def relay_exchange(monkeypatch, origin):
    facts = []
    body = b'{"model":"synthetic","store":false,"stream":true,"input":[]}'
    with listener(origin) as port:
        monkeypatch.setattr(route, "_official_connection", lambda: HTTPConnection("127.0.0.1", port, timeout=3))
        with route.installed_responses_route("fixture-lease-private", departure=lambda *_: nullcontext(),
                report=lambda check, **fields: facts.append((check, fields))) as (local, key):
            with closing(HTTPConnection("127.0.0.1", local, timeout=5)) as client:
                client.request("POST", "/v1/responses", body, {"Authorization": f"Bearer {key}", "thread-id": "private-id"})
                with client.getresponse() as reply:
                    status, headers, wire = reply.status, reply.headers, reply.read()
    assert facts[0][0] == "relay-request" and facts[-1][0] == "relay-finished"
    assert len({fields["request_ref"] for _, fields in facts}) == 1
    assert "private" not in json.dumps(facts)
    return status, headers, wire, facts


@pytest.mark.parametrize("mime,encoding,up_status,expected,reason", [
    ("application/json", None, 200, 502, "unexpected_mime"),
    ("text/event-stream", "gzip", 200, 502, "unsupported_encoding"),
    ("private-mime", "private-encoding", 200, 502, "unexpected_mime"),
    ("application/json", None, 307, 403, "redirect"),
    ("application/json", None, 429, 429, "upstream_http_error"),
])
def test_upstream_error_metadata_and_sanitized_downstream(monkeypatch, mime, encoding, up_status, expected, reason):
    def origin(handler, _):
        handler.send_response(up_status)
        handler.send_header("Content-Type", mime)
        handler.send_header("Location", "https://private.example/")
        if encoding:
            handler.send_header("Content-Encoding", encoding)
        handler.end_headers()
        handler.wfile.write(b'{"error":{"code":"rate_limit_exceeded","message":"private details","param":"tools[0].private"}}')

    status, headers, wire, facts = relay_exchange(monkeypatch, origin)
    assert status == expected and headers.get("Location") is None and b"private" not in wire
    http = dict(facts)["responses-http"]
    assert (http["status"], http["mime"], http["encoding"]) == (
        up_status, "other" if mime == "private-mime" else mime,
        "other" if encoding == "private-encoding" else encoding or "identity")
    assert facts[-1][1]["reason"] == reason and facts[-1][1]["status"] == expected
    if up_status == 429:
        assert dict(facts)["responses-error"]["code"] == json.loads(wire)["error"]["code"] == "rate_limit_exceeded"
        assert dict(facts)["responses-error"]["param"] == json.loads(wire)["error"]["param"] == "tools"


@pytest.mark.parametrize(("body", "outcome"), [
    (b"\xef\xbb\xbf: keepalive\r\n\r\n"
     b'event: response.created\r\ndata: {"type":"response.created","response":{"id":"private-ref"}}\r\n\r\n'
     b'data: {"type":"response.completed","response":{"id":"private-ref","model":"synthetic"}}\n\n', "sse"),
    (b'data: {"type":"error","code":"rate_limit_exceeded","message":"private body"}\n\n', "sse"),
    (b'{"status":"private body"}', "unrecognized"),
    (b'event: response.created\ndata: {"type":"response.created"}\n\n', "unrecognized"),
    (b'event: response.created\ndata: {"type":"response.created","response":{"id":"private-ref"}}\n', "unrecognized"),
    (b'data: broken\n\ndata: {"type":"error","code":"rate_limit_exceeded"}\n\n', "unrecognized"),
    (b"", "empty"),
    (b": keepalive\n\n" * 64, "limit"),
])
def test_missing_content_type_requires_recognized_sse_prefix(monkeypatch, body, outcome):
    monkeypatch.setattr(diag, "MAX_EVENT", 256)

    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)

    status, headers, wire, facts = relay_exchange(monkeypatch, origin)
    http = dict(facts)["responses-http"]
    probe = dict(facts)["relay-media-probe"]
    assert http["mime"] == "missing" and http["status"] == 200
    assert probe["media_probe"] == outcome and probe["prefix_bytes"] <= diag.MAX_EVENT
    if outcome == "sse":
        assert status == 200 and headers["Content-Type"] == "text/event-stream" and wire == body
        assert facts[-1][1]["terminal"] in ("response.completed", "error")
    else:
        assert status == 502 and facts[-1][1]["reason"] == "unexpected_mime"
        assert probe["prefix_bytes"] == min(len(body), diag.MAX_EVENT)


@pytest.mark.parametrize("event,terminal,code", [
    ({"type": "error", "error": {"code": "rate_limit_exceeded", "message": "private detail",
                                "param": "tools[2].private"}}, "error", "rate_limit_exceeded"),
    ({"type": "error", "code": "server_error"}, "error", "server_error"),
    ({"type": "response.failed", "response": {"error": {"code": "private-unknown", "param": "private-input"},
                                            "model": "private-model"}},
     "response.failed", "unclassified"),
    ({"type": "response.incomplete", "response": {"incomplete_details": {"reason": "max_output_tokens"}}},
     "response.incomplete", "max_output_tokens"),
    ({"type": "response.completed", "response": {"id": "private-fixture", "model": "synthetic"}}, "response.completed", None),
])
def test_sse_terminals_and_byte_exact_forwarding(monkeypatch, event, terminal, code):
    # Deliberately split JSON across data lines and mix legal CR and CRLF delimiters.
    original = b"\xef\xbb\xbf: comment\r\n" + b"\r".join(b"data: " + row for row in
                                      json.dumps(event, indent=2).encode("utf-8").splitlines()) + b"\r\n\r\n"
    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream; charset=UTF-8")
        handler.end_headers()
        handler.wfile.write(original)

    status, _, received, facts = relay_exchange(monkeypatch, origin)
    assert status == 200 and received == original
    result = dict(facts)[terminal]
    assert result.get("code") == code
    assert result.get("param") == ("tools" if code == "rate_limit_exceeded" else None)
    assert result["model"] == ("synthetic" if terminal == "response.completed" else None)
    end = facts[-1][1]
    assert (end["terminal"], end["sse_events"], end["sse_bytes"], end["reason"]) == (terminal, 1, len(original), "finished")


@pytest.mark.parametrize("frame,reason,malformed", [
    (b'data: {"type":"response.created"}\n\n', "eof_before_terminal", 0),
    (b'data: {"type":"response.completed"}\n\n', "eof_before_terminal", 1),
    (b'data: {"type":"response.completed","response":{}}\n\n', "eof_before_terminal", 1),
    (b'data: {"type":"response.completed","response":{"id":""}}\n\n', "eof_before_terminal", 1),
    (b'event: response.completed\ndata: {"response":{}}\n\n', "eof_before_terminal", 1),
    (b'event: error\ndata: {"type":"response.completed","response":{}}\n\n', "eof_before_terminal", 1),
    (b"data: " + '{"type":"response.completed","response":{}}'.encode("utf-16-le") + b"\n\n", "eof_before_terminal", 1),
    (b'data: {"type":"response.completed","response":{}}\n', "truncated", 0),
])
def test_sse_terminal_requires_complete_utf8_envelope(monkeypatch, frame, reason, malformed):
    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        handler.wfile.write(frame)

    status, _, wire, facts = relay_exchange(monkeypatch, origin)
    assert status == 200 and wire == frame
    end = facts[-1][1]
    assert (end["reason"], end["terminal"], end["malformed_events"]) == (reason, None, malformed)


def test_oversize_event_skips_only_inspection(monkeypatch):
    monkeypatch.setattr(diag, "MAX_EVENT", 96)
    oversized = b"data: " + b"x" * 512 + b"\r\n\r\n"
    normal = b'data: {"type":"response.completed","response":{"id":"ref","model":"synthetic"}}\n\n'
    frames = oversized + normal
    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        handler.wfile.write(frames)

    status, _, wire, facts = relay_exchange(monkeypatch, origin)
    assert status == 200 and wire == frames and facts[-1][1]["inspection_limited"]
    assert dict(facts)["response.completed"]["model"] == "synthetic"


@pytest.mark.parametrize("same", [True, False])
def test_correlates_response_id_without_retaining_identifiers(monkeypatch, same):
    values = [
        {"type": "response.created", "response": {"id": "private-initial"}},
        {"type": "response.in_progress"}, {"type": "response.output_item.added"}, {"type": "private-kind"},
        {"type": "response.completed", "response": {"model": "synthetic",
                                                    "id": "private-initial" if same else "private-other"}},
    ]
    frames = b"".join(b"data: " + json.dumps(v).encode() + b"\r\n\r\n" for v in values)
    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        handler.wfile.write(frames)

    status, _, wire, facts = relay_exchange(monkeypatch, origin)
    assert wire == frames and status == 200
    end = facts[-1][1]
    assert end["id_match"] is same and ("response.completed" in dict(facts)) == same
    assert end["observed_created"] and end["observed_in_progress"] and end["observed_output"]
    assert end["last_event"] == "response.completed"
    assert end["unknown_events"] == 1 and end["sse_events"] == 5
    assert end["reason"] == ("finished" if same else "response_id_mismatch")
    assert all(end[key] for key in ("upstream_write_started", "upstream_write_completed", "upstream_headers",
                                    "downstream_headers_written"))


@pytest.mark.parametrize("limit", ["bytes", "time"])
def test_scan_budget_preserves_the_complete_stream(monkeypatch, limit):
    monkeypatch.setattr(route, "MAX_STREAM" if limit == "bytes" else "MAX_SECONDS", 0)
    frame = b'data: {"type":"response.completed","response":{"id":"ref","model":"synthetic"}}\n\n'
    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        handler.wfile.write(frame)

    status, _, wire, facts = relay_exchange(monkeypatch, origin)
    end = facts[-1][1]
    assert status == 200 and wire == frame and end["inspection_limited"]
    assert end["reason"] == "inspection_partial" and end["terminal"] is None


def test_upstream_idle_timeout_is_distinguishable_from_eof(monkeypatch):
    monkeypatch.setattr(route, "PILOT_READ_TIMEOUT", 0.15)
    release = Event()
    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        release.wait(4)

    try:
        status, _, wire, facts = relay_exchange(monkeypatch, origin)
    finally:
        release.set()
    end = facts[-1][1]
    assert status == 200 and not wire and end["reason"] == "timeout" and end["stage"] == "upstream"


def test_incomplete_http_body_and_downstream_delivery_error_are_distinct(monkeypatch):
    frame = b": first\n\n"
    def origin(handler, _):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.send_header("Content-Length", str(len(frame) + 100))
        handler.end_headers()
        handler.wfile.write(frame)

    _, _, wire, facts = relay_exchange(monkeypatch, origin)
    assert wire == frame and facts[-1][1]["reason"] == "truncated" and facts[-1][1]["stage"] == "upstream"
    original = _SocketWriter.write
    def fail_at_client(writer, data):
        # Both servers are local. Only the relay is writing to a downstream app-server.
        if data == frame and writer._sock.getsockname()[1] == relay_port[0]:
            raise BrokenPipeError()
        return original(writer, data)

    relay_port = []
    dispatch = route.installed_responses_route
    @contextmanager
    def capture(*args, **kwargs):
        with dispatch(*args, **kwargs) as binding:
            relay_port.append(binding[0])
            yield binding

    monkeypatch.setattr(route, "installed_responses_route", capture)
    monkeypatch.setattr(_SocketWriter, "write", fail_at_client)
    _, _, wire, facts = relay_exchange(monkeypatch, origin)
    assert not wire and facts[-1][1]["reason"] == "transport_error" and facts[-1][1]["stage"] == "downstream"


def test_installed_budget_survives_restart_and_prevents_second_turn(tmp_path):
    events = []
    for attempt in range(2):
        runtime = InstalledSiwcRuntime(tmp_path / "codex.exe", None,
                                       lambda event, **facts: events.append(event), tmp_path / "spent")
        if attempt == 0:
            runtime.reserve_turn()
        else:
            with pytest.raises(ProtocolError, match="turn_spent"):
                runtime.reserve_turn()
    assert events == ["turn-reserved"]


def test_pilot_entry_rejects_existing_projects_before_oauth(tmp_path):
    assert app.main(["--codex-siwc-pilot", "D1", "--codex-runtime", str(Path("codex.exe")),
                     "--project-root", str(tmp_path)]) == 2


def test_tool_receipt_requires_runtime_result_in_selected_workspace(tmp_path):
    observations = []
    runtime = SimpleNamespace(report=lambda event, **data: observations.append(data))
    pilot = SimpleNamespace(installed_pilot=True, _runtime=runtime,
                            _grant=SimpleNamespace(directory=lambda: tmp_path))
    item = {"type": "commandExecution", "status": "completed", "exitCode": 0,
            "cwd": str(tmp_path), "command": "python -B -m unittest -v test_sample",
            "aggregatedOutput": "Ran 1 test in 0.001s\n\nOK\n"}
    SiwcFixtureWorkspace.record_tool(pilot, item)
    SiwcFixtureWorkspace.record_tool(pilot, {**item, "aggregatedOutput": "command mentioned unittest"})
    SiwcFixtureWorkspace.record_tool(pilot, {**item, "cwd": str(tmp_path.parent)})
    SiwcFixtureWorkspace.record_tool(pilot, {**item, "command": "git diff -- sample.py",
                                             "aggregatedOutput": "diff --git a/sample.py b/sample.py\n"})
    assert observations == [
        {"success": True, "unittest": True, "git_diff": False},
        {"success": True, "unittest": False, "git_diff": False},
        {"success": False, "unittest": True, "git_diff": False},
        {"success": True, "unittest": False, "git_diff": True},
    ]

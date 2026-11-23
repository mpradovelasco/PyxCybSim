from contextlib import contextmanager, nullcontext
from http.client import HTTPConnection
from pathlib import Path
import ssl
from types import SimpleNamespace

import pytest

from core.llm._codex_frames import ProtocolError
from gui.pyxcybsim_workbench import app
from gui.pyxcybsim_workbench.services import codex_responses as route
from gui.pyxcybsim_workbench.services.codex_local_runtime import InstalledSiwcRuntime
from gui.pyxcybsim_workbench.services.codex_siwc import SiwcFixtureWorkspace
from tests.test_codex_responses_route import listener


pytestmark = pytest.mark.sandbox


def test_installed_route_preserves_stream_and_confirms_provider_model(monkeypatch):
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
        handler.wfile.write(b'data: {"type":"response.completed","response":{"model":"actual-synthetic"}}\n\n')
    request = b'{"model":"configured-synthetic","store":false,"stream":true,"input":[]}'
    with listener(origin) as port:
        monkeypatch.setattr(route, "_official_connection", lambda: HTTPConnection("127.0.0.1", port))
        with route.installed_responses_route("fixture-pilot", departure=departure,
                report=lambda event, **data: facts.append((event, data))) as (local, cap):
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
                    assert reply.status == 200 and b"actual-synthetic" in reply.read()
            finally:
                client.close()
    assert contact == [("/v1/responses", "Bearer fixture-pilot", request, "true")]
    assert facts == [("responses-http", {"status": 200}), ("response.completed", {"model": "actual-synthetic"})]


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

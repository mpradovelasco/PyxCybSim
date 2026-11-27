"""Offline checks for the evidence exported from one installed pilot turn."""

import json
import re
from io import StringIO
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.llm._codex_frames import Disconnected, Notice, ProtocolError, ResponseError
from core.llm.codex_agent import CodexSession, turn_error_facts
from gui.pyxcybsim_workbench.services.codex_siwc import _Session
from gui.pyxcybsim_workbench.services.siwc_installed_pilot import _Receipt, _select_pilot_model
from tools.agent.export_siwc_turn_trace import export

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("index", [2, -1])
def test_installed_pilot_requires_requested_model(index):
    picker = Mock()
    picker.findData.return_value = index
    if index < 0:
        with pytest.raises(ProtocolError, match="siwc_pilot_model_unavailable"):
            _select_pilot_model(picker)
        picker.setCurrentIndex.assert_not_called()
    else:
        _select_pilot_model(picker)
        picker.setCurrentIndex.assert_called_once_with(index)
    picker.findData.assert_called_once_with("gpt-6.1-sol")


def pilot_for_peer(path, notices):
    session = CodexSession.__new__(CodexSession)
    session._rpc = Mock()
    session._rpc.flow_metrics.return_value = {}
    session._thread_id, session._turn_id = "private-thread", "private-turn"
    session._rpc.event.side_effect = notices
    receipt = _Receipt(path)
    owner = SimpleNamespace(installed_pilot=True, ordinary_pilot=None, _runtime=SimpleNamespace(report=receipt))
    pilot = _Session(owner, None, None, None)
    pilot.session = session
    pilot._poll = lambda: None
    return pilot


@pytest.mark.parametrize("status", ["completed", "failed", "interrupted"])
def test_only_correlated_codex_events_enter_receipt(tmp_path, status):
    path = tmp_path / "pilot.jsonl"
    error = dict(message="private-message", additionalDetails="private-details",
                 codexErrorInfo={"responseStreamDisconnected": {"httpStatusCode": 502, "hint": "private-hint"}})
    params = dict(threadId="private-thread", turnId="private-turn", error=error, willRetry=False)
    turn = dict(id="private-turn", status=status, error=error if status == "failed" else None)
    notices = [Notice("error", dict(params, threadId="private-foreign-thread")),
               Notice("error", dict(params, turnId="private-foreign-turn")),
               Notice("error", params), Notice("turn/completed", dict(threadId="private-thread", turn=turn))]
    pilot = pilot_for_peer(path, notices)
    assert [e.method for e in pilot.turn_events(cancellation=Event())] == ["turn/completed"]
    raw = path.read_text(encoding="utf-8")
    assert "private-" not in raw
    records = [json.loads(line) for line in raw.splitlines()]
    assert [r["check"] for r in records] == [
        "app-server-wait", "app-server-correlation", "app-server-correlation", "app-server-error",
        "app-server-terminal", "app-server-jsonl-flow",
    ]
    assert records[0]["deadline_ms"] == 210000
    assert [r["mismatch"] for r in records[1:3]] == ["thread", "turn"]
    assert records[3]["codex_error"] == "responseStreamDisconnected"
    assert records[3]["codex_http_status"] == 502 and records[3]["will_retry"] is False
    assert records[4]["status"] == status
    assert records[4]["codex_error"] == ("responseStreamDisconnected" if status == "failed" else "none")
    refs = {r["trace_ref"] for r in records}
    assert len(refs) == 1 and re.fullmatch("[0-9a-f]{16}", refs.pop())
    assert [r["trace_ms"] for r in records] == sorted(r["trace_ms"] for r in records)
    assert _Receipt(path).trace_ref != records[0]["trace_ref"]
    projected = StringIO()
    export(path, projected)
    assert [json.loads(line) for line in projected.getvalue().splitlines()] == [dict(r, trace_ref=1) for r in records]
    assert records[0]["trace_ref"] not in projected.getvalue()


def test_late_tool_response_cannot_supply_the_final_requests_model(tmp_path):
    receipt = _Receipt(tmp_path / "pilot.jsonl")
    earlier, final = "1" * 16, "2" * 16
    receipt("relay-upstream-start", request_ref=earlier)
    receipt("response.completed", request_ref=earlier, model="first")
    assert receipt.effective_model == "first"
    receipt("relay-upstream-start", request_ref=final)
    assert receipt.effective_model is None
    receipt("response.failed", request_ref=final, model="second")
    assert receipt.effective_model is None
    # An overlapping, older POST may finish after the later POST is admitted.
    receipt = _Receipt(tmp_path / "overlap.jsonl")
    receipt("relay-upstream-start", request_ref=earlier)
    receipt("relay-upstream-start", request_ref=final)
    receipt("response.completed", request_ref=final, model="second")
    receipt("response.completed", request_ref=earlier, model="first")
    assert receipt.effective_model == "second" and receipt.completed == 2


def test_flow_projection_keeps_only_fixed_categories_and_numeric_metrics(tmp_path):
    path = tmp_path / "pilot.jsonl"
    _Receipt(path)("app-server-jsonl-flow",
                   decoded={"turn/completed": 1, "rpc_reply": "private", "private-method": 1},
                   incoming={"peak_depth": 64, "private": 3, "peak_bytes": True},
                   notifications={"max_age_ms": 25, "bytes": -1}, flow_failure="stdio_backpressure_deadline")
    projected = StringIO()
    export(path, projected)
    exported = json.loads(projected.getvalue())
    assert "private" not in projected.getvalue()
    assert exported["decoded"] == {"turn/completed": 1}
    assert exported["incoming"] == {"peak_depth": 64}
    assert exported["notifications"] == {"max_age_ms": 25}
    assert exported["flow_failure"] == "stdio_backpressure_deadline"


def test_guest_export_omits_unapproved_text_and_unrelated_records(tmp_path):
    path = tmp_path / "pilot.jsonl"
    receipt = _Receipt(path)
    receipt("responses-http", status=200, mime="application/json", encoding="private-encoding")
    receipt("relay-media-probe", media_probe="empty", prefix_bytes=0, data="private body")
    receipt("relay-finished", stage="upstream", reason="private-reason", terminal=None, id_match=False,
            request_ref="a" * 16, sse_events=3, message="private-message", code="private-code")
    receipt("private-check", content="private-content")
    output = StringIO()
    export(path, output)
    raw = output.getvalue()
    assert "private" not in raw
    first, probe, last = map(json.loads, raw.splitlines())
    assert first["mime"] == "application/json" and first["status"] == 200
    assert probe["media_probe"] == "empty" and probe["prefix_bytes"] == 0
    assert last["sse_events"] == 3 and last["request_ref"] == 1 and ("a" * 16) not in raw
    assert last["id_match"] is False and last["terminal"] is None


@pytest.mark.parametrize(("error", "reason", "code"), [
    (Disconnected("private-detail"), "stdio_closed", None),
    (ResponseError(-32602, "private-detail"), "rpc_error", -32602),
    (ProtocolError("private-detail"), "protocol_error", None),
])
def test_local_transport_errors_are_not_turn_completion(tmp_path, error, reason, code):
    path = tmp_path / "pilot.jsonl"
    pilot = pilot_for_peer(path, [error])
    with pytest.raises(type(error)):
        list(pilot.turn_events(cancellation=Event()))
    raw = path.read_text(encoding="utf-8")
    record = json.loads(raw.splitlines()[-1])
    assert (record["check"], record["stage"], record["reason"], record["rpc_code"]) == (
        "app-server-wait-failed", "turn_events", reason, code)
    assert "app-server-terminal" not in raw and "private-detail" not in raw


def test_turn_deadline_and_future_codex_errors_are_safe(tmp_path):
    path = tmp_path / "pilot.jsonl"
    with pytest.raises(TimeoutError):
        list(pilot_for_peer(path, []).turn_events(cancellation=Event(), timeout=0))
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [r["check"] for r in records] == ["app-server-wait", "app-server-jsonl-flow", "app-server-wait-failed"]
    assert records[-1]["reason"] == "deadline"
    for info in ("private-code", {"private-variant": {}}, [], {"httpConnectionFailed": "private"}):
        assert turn_error_facts(dict(codexErrorInfo=info)) == {"codex_error": "unclassified", "codex_http_status": None}
    for status in (True, "private", 999):
        assert turn_error_facts({"codexErrorInfo": {"httpConnectionFailed": {"httpStatusCode": status}}}) == {
            "codex_error": "httpConnectionFailed", "codex_http_status": None}

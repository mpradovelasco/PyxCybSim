"""Responses-independent stress cases for the app-server's JSONL boundary."""

from io import BytesIO
from concurrent.futures import Future
import json
from threading import Event, get_ident
from time import monotonic, sleep

import pytest

from core.llm import _codex_stdio
from core.llm import codex_agent
from core.llm._codex_frames import Disconnected, ProtocolError
from core.llm._codex_stdio import MAX_BUFFERED, MAX_BUFFERED_BYTES, StdioRpc
from core.llm.codex_agent import CodexSession, WorkspaceGrant

pytestmark = pytest.mark.sandbox


def frame(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8") + b"\n"


def notice(method, **params):
    return {"method": method, "params": params}


def delta(text, *, item="item", turn="turn", thread="thread"):
    return notice("item/agentMessage/delta", threadId=thread, turnId=turn, itemId=item, delta=text)


def terminal(turn="turn", thread="thread"):
    return notice("turn/completed", threadId=thread, turn={"id": turn, "status": "completed"})


class FiniteBurst(BytesIO):
    """Separate the burst from EOF so the consumer can start deterministically."""

    def __init__(self, events):
        super().__init__(b"".join(map(frame, events)))
        self.resume = Event()
        self.start = Event()
        self.drained = Event()
        self.read_frames = 0

    def readline(self, size=-1):
        self.start.wait(5)
        data = super().readline(size)
        if data:
            self.read_frames += 1
        else:
            self.drained.set()
            self.resume.wait(5)
        return data


def test_jsonl_burst_keeps_reply_and_terminal():
    pieces = ["e", "\u0301", "🙂", "\n"] * 81
    wire = FiniteBurst([*(delta(part) for part in pieces), {"id": 1, "result": {"ok": True}}, terminal()])
    rpc = StdioRpc(wire, BytesIO())
    try:
        request = rpc.request("synthetic/request", {})
        wire.start.set()
        # The reader has either reached the end or failed at the exact
        # saturated enqueue. The consumer has not started draining it yet.
        assert wire.drained.wait(0.5) or rpc._failure is not None
        print(f"BURST raw_frames={wire.read_frames} queued={rpc._incoming.qsize()}")
        assert rpc.response(request, 3) == {"ok": True}
        observed = []
        while (event := rpc.event(3)).method != "turn/completed":
            observed.append(event.params["delta"])
        assert "".join(observed) == "".join(pieces)
        assert event.params["turn"]["status"] == "completed"
        facts = rpc.flow_metrics()
        assert facts["decoded"]["item/agentMessage/delta"] == len(pieces)
        assert facts["decoded"]["turn/completed"] == facts["terminal_taken"] == 1
        assert sum(facts[key]["merged"] for key in ("incoming", "notifications")) == len(pieces) - len(observed)
        print("FLOW", json.dumps(facts, sort_keys=True))
    finally:
        wire.start.set()
        wire.resume.set()
        rpc.close()


def wait_for_pressure(rpc):
    deadline = monotonic() + 3
    while monotonic() < deadline:
        if rpc.flow_metrics()["incoming"]["producer_waits"]:
            return
        sleep(0.005)
    raise AssertionError("reader did not reach its bounded queue")


def test_mixed_lossless_burst_pauses_reader_and_handles_server_request():
    work = [notice("command/exec/outputDelta", processId="p", stream="stderr" if n % 2 else "stdout",
                   deltaBase64="4piD", capReached=n == 511) for n in range(512)]
    server_call = {"id": 1, "method": "item/tool/call", "params": {"callId": "synthetic"}}
    wire = FiniteBurst([*work[:170], server_call, *work[170:], terminal(), {"id": 1, "result": "ack"}])
    output, handled, seen = BytesIO(), [], []
    controller = get_ident()

    def handle(request):
        assert get_ident() == controller
        handled.append((request.method, request.request_id))
        return {"success": True}

    rpc = StdioRpc(wire, output, on_server_request=handle)
    try:
        request = rpc.request("synthetic/mixed")
        wire.start.set()
        wait_for_pressure(rpc)
        sleep(0.03)
        assert rpc.response(request, 5, on_notice=seen.append) == "ack"
        assert handled == [("item/tool/call", 1)]
        assert [{"method": item.method, "params": item.params} for item in seen] == [*work, terminal()]
        facts = rpc.flow_metrics()
        assert facts["incoming"]["peak_depth"] == MAX_BUFFERED
        assert facts["incoming"]["producer_wait_ms"] >= 20
        assert facts["incoming"]["merged"] == 0
        assert facts["terminal_taken"] == 1
        print("MIXED", json.dumps(facts, sort_keys=True))
    finally:
        wire.resume.set()
        rpc.close()
    assert json.loads(output.getvalue().splitlines()[-1]) == {"id": 1, "result": {"success": True}}


def test_byte_budget_and_eof_preserve_terminal():
    body = "n" * (192 * 1024)
    wire = FiniteBurst([*(notice("synthetic/essential", output=body) for _ in range(46)), terminal()])
    wire.resume.set()
    rpc = StdioRpc(wire, BytesIO())
    try:
        wire.start.set()
        wait_for_pressure(rpc)
        for _ in range(46):
            assert rpc.event(3).params["output"] == body
        assert rpc.event(3).method == "turn/completed"
        with pytest.raises(Disconnected, match="stdio_eof"):
            rpc.event(3)
        stats = rpc.flow_metrics()["incoming"]
        assert stats["peak_depth"] < MAX_BUFFERED
        assert MAX_BUFFERED_BYTES - len(body) - 120 < stats["peak_bytes"] <= MAX_BUFFERED_BYTES
    finally:
        rpc.close()


@pytest.mark.parametrize("tool_expires", [False, True])
def test_pressure_during_serial_tool_callback(monkeypatch, tool_expires):
    monkeypatch.setattr(_codex_stdio, "MAX_BACKPRESSURE", 0.10)
    monkeypatch.setattr(_codex_stdio, "TOOL_CALLBACK_BUDGET", 0.15 if tool_expires else 2)
    tool = {"method": "item/tool/call", "id": "server-tool", "params": {}}
    method = "item/reasoning/summaryTextDelta"
    wire = FiniteBurst([tool, *(notice(method, index=n) for n in range(90)), terminal()])
    wire.resume.set()
    observed = []

    def service(request):
        observed.append(request.request_id)
        wait_for_pressure(rpc)
        if tool_expires:
            rpc._threads[0].join(1)
        else:
            sleep(0.25)
        return {"success": True}

    rpc = StdioRpc(wire, BytesIO(), on_server_request=service)
    try:
        wire.start.set()
        if tool_expires:
            with pytest.raises(ProtocolError, match="stdio_backpressure_deadline"):
                rpc.event(2)
        else:
            assert [rpc.event(2).params["index"] for _ in range(90)] == list(range(90))
            assert rpc.event(2).method == "turn/completed"
            assert rpc.flow_metrics()["server_callback_max_ms"] >= 250
        assert observed == ["server-tool"]
        assert rpc.flow_metrics()["incoming"]["peak_depth"] == MAX_BUFFERED
    finally:
        rpc.close()


def test_unanswered_approval_keeps_draining_and_expires_at_its_terminal():
    approval = {"id": "approval", "method": "item/commandExecution/requestApproval",
                "params": {"threadId": "thread", "turnId": "turn"}}
    pressure = [notice("synthetic/essential", index=index) for index in range(140)]
    wire = FiniteBurst([approval, *pressure, terminal(), terminal("next")])
    output = BytesIO()
    answer = Future()
    rpc = StdioRpc(wire, output, on_server_request=lambda _request: answer)
    try:
        wire.start.set()
        wait_for_pressure(rpc)
        assert [rpc.event(2).params["index"] for _ in pressure] == list(range(len(pressure)))
        assert not answer.done()
        assert rpc.event(2).params["turn"]["id"] == "turn"
        assert answer.cancelled()
        assert rpc.event(2).params["turn"]["id"] == "next"
    finally:
        wire.resume.set()
        rpc.close()
    assert output.getvalue() == b""


def test_native_cancel_ack_without_terminal_fails_boundedly(tmp_path, monkeypatch):
    monkeypatch.setattr(codex_agent, "_INTERRUPT_SECONDS", 0.2)
    wire = FiniteBurst([{"id": 1, "result": {}}])
    session = CodexSession(wire, BytesIO(), WorkspaceGrant(tmp_path),
                           native_policy=("workspace-write", "on-request"))
    session._thread_id, session._turn_id = "thread", "turn"
    cancellation = Event()
    cancellation.set()
    try:
        wire.start.set()
        with pytest.raises(TimeoutError, match="codex_interrupt_deadline"):
            list(session.turn_events(cancellation=cancellation))
    finally:
        wire.resume.set()
        session._rpc.close()


@pytest.mark.parametrize("expire", [False, True])
def test_backpressure_is_bounded_and_close_wakes_reader(monkeypatch, expire):
    monkeypatch.setattr(_codex_stdio, "MAX_BACKPRESSURE", 0.12 if expire else 4)
    wire = FiniteBurst([*(notice("synthetic/essential", index=n) for n in range(130)), terminal()])
    rpc = StdioRpc(wire, BytesIO())
    try:
        wire.start.set()
        wait_for_pressure(rpc)
        if expire:
            rpc._threads[0].join(2)
            with pytest.raises(ProtocolError, match="stdio_backpressure_deadline"):
                rpc.event(1)
            assert not rpc._threads[0].is_alive()
        assert rpc.flow_metrics()["decoded"].get("turn/completed", 0) == 0
    finally:
        wire.resume.set()
        rpc.close()
    assert not any(thread.is_alive() for thread in rpc._threads)


@pytest.mark.parametrize("terminal_before_ack", [False, True])
def test_cancel_ack_behind_fragmented_text_and_next_turn(tmp_path, terminal_before_ack):
    fragments = ["🧪", "a", "\u0308"] * 100
    events = [delta("late", turn="old"), delta("foreign", thread="other"),
              *(delta(piece, item=f"item-{n}") for n, piece in enumerate(fragments)),
              *([terminal(), {"id": 1, "result": {}}] if terminal_before_ack
                else [{"id": 1, "result": {}}, terminal()]),
              delta("second run", turn="new"), terminal("new")]
    wire = FiniteBurst(events)
    output = BytesIO()
    session = CodexSession(wire, output, WorkspaceGrant(tmp_path))
    cancellation = Event()
    cancellation.set()
    session._thread_id, session._turn_id = "thread", "turn"
    try:
        wire.start.set()
        first = list(session.turn_events(cancellation=cancellation, timeout=5))
        assert first[-1].method == "turn/completed"
        assert "".join(item.params["delta"] for item in first[:-1]) == "".join(fragments)
        cancellation.clear()
        session._turn_id = "new"
        second = list(session.turn_events(cancellation=cancellation, timeout=5))
        assert [row.method for row in second] == ["item/agentMessage/delta", "turn/completed"]
        assert second[0].params["delta"] == "second run"
    finally:
        wire.resume.set()
        session._rpc.close()
    assert [json.loads(line)["method"] for line in output.getvalue().splitlines()] == ["turn/interrupt"]

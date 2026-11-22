"""Deterministic app-server transport evidence using anonymous host pipes."""

import json
import os
from contextlib import ExitStack

import pytest

from core.llm._codex_frames import MAX_FRAME, Notice, ProtocolError, decode_frame
from tools.agent._a1_codex_stdio import Disconnected, ResponseError, StdioRpc
from tools.agent import a1_codex_offline as offline
from tools.agent._a1_windows_isolation import IsolationError, launch_registry_diagnostic
from tools.agent.a1_codex_offline import connection_outcome, control_request

pytestmark = pytest.mark.sandbox


@pytest.fixture
def wire():
    with ExitStack() as handles:
        client_in, peer_out = os.pipe()
        peer_in, client_out = os.pipe()
        host_reader = handles.enter_context(os.fdopen(client_in, "rb"))
        host_writer = handles.enter_context(os.fdopen(client_out, "wb"))
        peer_reader = handles.enter_context(os.fdopen(peer_in, "rb"))
        peer_writer = handles.enter_context(os.fdopen(peer_out, "wb"))
        rpc = StdioRpc(host_reader, host_writer)
        try:
            yield rpc, peer_reader, peer_writer
        finally:
            peer_writer.close()
            peer_reader.close()
            rpc.close()


def send(pipe, *messages):
    pipe.write(b"".join(json.dumps(message).encode("ascii") + b"\n" for message in messages))
    pipe.flush()


def delta(thread_id, turn_id):
    return {"method": "item/agentMessage/delta", "params": {
        "threadId": thread_id, "turnId": turn_id, "itemId": "item", "delta": "inert fixture",
    }}


def terminal(thread_id, turn_id, status):
    return {"method": "turn/completed", "params": {
        "threadId": thread_id, "turn": {"id": turn_id, "status": status, "items": [], "error": None},
    }}


def test_handshake_and_interleaved_response_correlation(wire):
    rpc, peer_in, peer_out = wire
    init = rpc.request("initialize", {"clientInfo": {"name": "fixture", "version": "1"}})
    assert json.loads(peer_in.readline()) == {"id": 1, "method": "initialize",
        "params": {"clientInfo": {"name": "fixture", "version": "1"}}}
    send(peer_out, {"id": init, "result": {"platformOs": "windows"}})
    assert rpc.response(init, 2) == {"platformOs": "windows"}
    rpc.initialized()
    assert json.loads(peer_in.readline()) == {"method": "initialized"}
    first = rpc.request("thread/start", {"ephemeral": True})
    second = rpc.request("offline/unknown")
    assert [json.loads(peer_in.readline())["id"] for _ in range(2)] == [first, second]
    send(peer_out, {"id": second, "error": {"code": -32601, "message": "fixture"}},
         delta("foreign", "foreign"), {"jsonrpc": "2.0", "id": first, "result": {"thread": {"id": "t"}}})
    assert rpc.response(first, 2) == {"thread": {"id": "t"}}
    with pytest.raises(ResponseError, match="32601"):
        rpc.response(second, 2)


def test_turn_event_identity_cancel_and_late_event_quarantine(wire):
    rpc, peer_in, peer_out = wire
    request = rpc.request("turn/start", {"threadId": "t", "input": []})
    assert not json.loads(peer_in.readline())["params"]["input"]
    send(peer_out, {"id": request, "result": {"turn": {"id": "a"}}},
         delta("foreign", "a"), delta("t", "other"), delta("t", "a"))
    assert rpc.response(request, 2)["turn"]["id"] == "a"
    assert rpc.turn_event("t", "a", 2) == Notice("item/agentMessage/delta", delta("t", "a")["params"])
    interrupt = rpc.request("turn/interrupt", {"threadId": "t", "turnId": "a"})
    assert json.loads(peer_in.readline())["params"] == {"threadId": "t", "turnId": "a"}
    send(peer_out, terminal("foreign", "a", "completed"),
         terminal("t", "a", "interrupted"), {"id": interrupt, "result": {}},
         delta("t", "a"), terminal("t", "a", "completed"), terminal("t", "b", "completed"))
    assert rpc.response(interrupt, 2) == {}
    assert rpc.turn_event("t", "a", 2).params["turn"]["status"] == "interrupted"
    with pytest.raises(ProtocolError, match="already_terminal"):
        rpc.turn_event("t", "a", 2)
    assert rpc.turn_event("t", "b", 2).params["turn"]["id"] == "b"


def test_timeout_id_not_reused_and_late_reply_cannot_bind(wire):
    rpc, peer_in, peer_out = wire
    expired = rpc.request("offline/unknown")
    with pytest.raises(TimeoutError, match="deadline"):
        rpc.response(expired, 0)
    fresh = rpc.request("offline/unknown")
    assert [json.loads(peer_in.readline())["id"] for _ in range(2)] == [expired, fresh]
    send(peer_out, {"id": expired, "result": "stale"}, {"id": fresh, "result": "current"})
    assert rpc.response(fresh, 2) == "current"
    assert rpc.late_replies == 1


def test_disconnected_peer_is_terminal(wire):
    rpc, peer_in, peer_out = wire
    pending = rpc.request("offline/unknown")
    assert json.loads(peer_in.readline())["id"] == pending
    peer_out.close()
    with pytest.raises(Disconnected, match="stdio_eof"):
        rpc.response(pending, 2)
    with pytest.raises(Disconnected):
        rpc.request("offline/unknown")


def test_server_tool_request_fails_closed(wire):
    rpc, peer_in, peer_out = wire
    pending = rpc.request("offline/unknown")
    assert json.loads(peer_in.readline())["id"] == pending
    send(peer_out, {"id": 17, "method": "item/commandExecution/requestApproval", "params": {}})
    with pytest.raises(ProtocolError, match="unexpected_server_request"):
        rpc.response(pending, 2)
    with pytest.raises(ProtocolError, match="unexpected_server_request"):
        rpc.initialized()


def test_nonterminal_turn_status_cannot_close_a_turn(wire):
    rpc, _, peer_out = wire
    send(peer_out, terminal("t", "a", "inProgress"))
    with pytest.raises(ProtocolError, match="invalid_turn_notification"):
        rpc.turn_event("t", "a", 2)


@pytest.mark.parametrize("frame", [
    b"[]\n", b'{"id":true,"result":{}}\n', b'{"id":1,"id":2,"result":null}\n',
    b'{"method":"event","params":15}\n', b'{"id":1,"result":1e9000}\n',
    b'{"method":"event","result":{}}\n',
    b'{"id":1,"result":NaN}\n', b'{"id":1,"result":null,"error":null}\n',
    b'{"id":1,"result":"\xff"}\n', b'{"id":2,"result":null}', b" " * MAX_FRAME + b"\n",
])
def test_rejects_invalid_or_unbounded_wire_messages(frame):
    with pytest.raises(ProtocolError):
        decode_frame(frame)


def test_notification_extensions_are_inert_and_cannot_change_the_request_kind():
    assert decode_frame(b'{"method":"event","params":{},"metadata":{"turnId":"elsewhere"}}\n') == Notice("event", {})
    with pytest.raises(ProtocolError, match="unexpected_server_request"):
        decode_frame(b'{"method":"event","params":{},"metadata":{},"id":1}\n')


@pytest.mark.parametrize("method", ["turn/start", "account/login/start", "command/exec", "thread/start"])
def test_real_binary_control_allowlist_rejects_turn_auth_and_execution(method):
    with pytest.raises(ProtocolError, match="offline_control_method_not_allowed"):
        control_request(None, method, {})


@pytest.mark.parametrize(("startup", "socket_error", "connect_error", "expected"), [
    (0, -1, -1, "endpoint_unavailable"),
    (10107, 10093, -1, "winsock_startup_failed"),
    (0, 10013, -1, "socket_access_denied"),
    (0, 10047, -1, "socket_creation_failed"),
    (0, 0, -2, "probe_connect_deadline_elapsed"),
    (0, 0, 10013, "connect_access_denied"),
    (0, 0, 10051, "network_unreachable"),
    (0, 0, 10065, "host_unreachable"),
    (0, 0, 10060, "connect_timed_out"),
    (0, 0, 10061, "connect_refused"),
    (0, 0, 0, "connected"),
])
def test_winsock_diagnostic_distinguishes_failure_stage(startup, socket_error, connect_error, expected):
    assert connection_outcome(startup, socket_error, connect_error) == expected


def test_connect_setup_failure_is_not_classified_as_a_connection_denial():
    assert connection_outcome(0, 0, -1, prepare_error=10013) == "connect_setup_failed"


@pytest.mark.parametrize("mode", ["registry_read", "ordinary_app_container"])
def test_registry_diagnostic_refuses_codex_binary(tmp_path, mode):
    with pytest.raises(IsolationError, match="diagnostic_registry_probe_required"):
        with launch_registry_diagnostic(None, tmp_path / "codex.exe", cwd=tmp_path, environment={}, mode=mode):
            pytest.fail("diagnostic capability reached Codex")


def test_registry_diagnostic_rejects_other_capability_modes(tmp_path):
    with pytest.raises(IsolationError, match="unknown_registry_diagnostic_mode"):
        with launch_registry_diagnostic(None, tmp_path / "a1-native-probe.exe",
                                        cwd=tmp_path, environment={}, mode="internetClient"):
            pytest.fail("diagnostic network capability was admitted")


@pytest.mark.skipif(os.name != "nt", reason="Windows offline qualification entry point")
@pytest.mark.parametrize(("machine", "diagnose", "port"), [
    ("ordinary-host", True, 49177),
    (offline.GUEST_HOSTNAME, False, 49177),
    (offline.GUEST_HOSTNAME, True, 443),
])
def test_private_endpoint_rejects_wrong_machine_mode_or_port(tmp_path, monkeypatch, machine, diagnose, port):
    monkeypatch.setenv("COMPUTERNAME", machine)
    with pytest.raises(IsolationError, match="private_peer_requires_a1_guest_diagnostic"):
        offline.qualify(tmp_path, None, None, None, None, "", diagnose_winsock=diagnose, peer_port=port)


@pytest.mark.parametrize(("startup", "socket_error", "connect_error", "expected_error"), [
    (0, 10013, -1, None),
    (10107, 10093, -1, "private_peer_socket_denial_not_demonstrated"),
    (0, 0, 10061, "private_peer_socket_denial_not_demonstrated"),
    (0, 0, 0, "unexpected_diagnostic_connection"),
])
def test_private_peer_requires_native_socket_denial(monkeypatch, startup, socket_error, connect_error, expected_error):
    result = {
        "bits": 64, "system_ws2_32": 1, "requested": 514, "reported": 514 if startup == 0 else 0,
        "catalog_api_count": 14, "startup": startup, "ipv4_socket": socket_error,
        "ipv4_prepare": -1 if socket_error else 0,
        "ipv4_connect": connect_error, "ipv6_socket": -1, "ipv6_prepare": -1, "ipv6_connect": -1,
        "protocol_open_for_set": 5, "namespace_open_for_set": 5,
    }
    output = (json.dumps(result) + "\n{}\n").encode()
    monkeypatch.setattr(offline, "_check_isolation_canaries", lambda *args, **kwargs: None)
    if expected_error is None:
        offline._diagnostic_result("registry_read", output, 0, {}, peer_port=49177)
    else:
        with pytest.raises(IsolationError, match=expected_error):
            offline._diagnostic_result("registry_read", output, 0, {}, peer_port=49177)


def test_private_peer_requires_ordinary_guest_positive_control():
    output = json.dumps({
        "bits": 64, "system_ws2_32": 1, "requested": 514, "reported": 514, "startup": 0,
        "ipv4_socket": 0, "ipv4_prepare": 0, "ipv4_connect": 10061,
        "ipv6_socket": -1, "ipv6_prepare": -1, "ipv6_connect": -1,
    }).encode()
    with pytest.raises(IsolationError, match="private_peer_positive_control_failed"):
        offline._diagnostic_result("host", output, 0, {}, peer_port=49177)


@pytest.mark.skipif(os.name != "nt", reason="Windows offline qualification entry point")
def test_loopback_pass_alone_cannot_start_real_codex(tmp_path, monkeypatch):
    from contextlib import nullcontext

    (tmp_path / "notes").mkdir()
    monkeypatch.setattr(offline, "verify_identity", lambda *args: None)
    monkeypatch.setattr(offline, "ephemeral_profile", nullcontext)
    monkeypatch.setattr(offline, "_provision_capsule", lambda *args: (
        tmp_path / "codex.exe", tmp_path, tmp_path, {}))
    for name in ("_build_canary", "_bootstrap", "_canary"):
        monkeypatch.setattr(offline, name, lambda *args, **kwargs: None)
    monkeypatch.setattr(offline, "_real_binary", lambda *args: pytest.fail("real Codex launched"))
    with pytest.raises(IsolationError, match="independent_non_loopback_isolation_evidence_required"):
        offline.qualify(tmp_path, None, None, None, None, "")

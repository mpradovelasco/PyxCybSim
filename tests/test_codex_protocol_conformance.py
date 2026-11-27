"""Codex/Responses conformance cases authored independently of the relay projection."""

from contextlib import closing, nullcontext
from copy import deepcopy
from dataclasses import replace
from email.message import Message
from hashlib import sha256
from http.client import HTTPConnection
from io import StringIO
import json
from multiprocessing import get_context
import os
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import pytest

from core.llm._codex_frames import ProtocolError
from gui.pyxcybsim_workbench.services import codex_responses
from gui.pyxcybsim_workbench.services.codex_d1_content import D1TurnContent
from gui.pyxcybsim_workbench.services.codex_d1_stream import D1ResponseStream
from gui.pyxcybsim_workbench.services.codex_response_diagnostics import StreamObserver
from gui.pyxcybsim_workbench.services.codex_response_protocol import CONTRACT, D1ProtocolError, decode_item
from gui.pyxcybsim_workbench.services.codex_siwc import _Session
from gui.pyxcybsim_workbench.services.siwc_installed_pilot import _Receipt
from tests.test_codex_d1_recovery import project_post, seal
from tools.agent.export_siwc_turn_trace import export


pytestmark = pytest.mark.sandbox
CORPUS = json.loads((Path(__file__).parent / "fixtures/codex_responses_0_167_1.json").read_text(encoding="utf-8"))
CALL_FIELDS = json.loads((Path(__file__).parent / "fixtures/codex_d1_function_call_fields.json")
                         .read_text(encoding="utf-8"))
READ = CORPUS["samples"][1]["output"][1]
RESULT = CORPUS["standalone"]["local-result"]
MODEL = "gpt-6.1-sol"


@pytest.mark.parametrize("fields", [
    {}, {"status": None, "caller": None, "async": None, "namespace": None},
    {"status": "completed", "caller": {"type": "direct"}, "async": False, "namespace": ""},
    {"namespace": "functions", "encrypted_function_args": [], "internal_chat_message_metadata_passthrough": {}},
    {"namespace": "functions", "encrypted_function_args": None, "internal_chat_message_metadata_passthrough": None},
    {"internal_chat_message_metadata_passthrough": CALL_FIELDS["pinned_empty_metadata"]},
])
def test_auxiliary_variants_keep_the_same_tool_and_egress(project_post, fields):
    request, context = project_post
    content = D1TurnContent()
    content.project(request, **context)
    call = {key: READ[key] for key in ("type", "call_id", "name", "arguments")}
    seal(content, [{**call, **fields}])
    assert content.tool_started(call["name"], call["call_id"], {"artifact": "model"})
    content.tool_finished(call["call_id"], '{"ok":true}')
    actor = {**{key: call[key] for key in reversed(call)}, "arguments": '{"artifact":"model"}'}
    result = content.project({**request, "input": [*request["input"], actor, RESULT]}, **context)
    assert json.loads(result.body)["input"][-2:] == [
        call, {"type": "function_call_output", "call_id": call["call_id"], "output": '{"ok":true}'},
    ]


@pytest.mark.parametrize("variant", sorted(CORPUS["call_mutations"]))
def test_operational_mutations_have_no_claim(project_post, variant):
    request, context = project_post
    content = D1TurnContent()
    content.project(request, **context)
    with pytest.raises(D1ProtocolError) as denied:
        seal(content, [{**READ, **CORPUS["call_mutations"][variant]}])
    assert not content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})
    facts = denied.value.facts()
    assert facts["contract"] == CONTRACT and facts["tool_intent"]
    if variant == "unknown":
        assert (facts["field_family"], facts["field_shape"]) == ("unknown_field", "object")
        assert facts["field_key"] == "unknown_fixture_extension"
        assert "synthetic" not in json.dumps(facts)


@pytest.mark.parametrize("extra", CALL_FIELDS["extensions_without_contract"], ids=lambda row: row["key"])
def test_unknown_objects_preserve_only_a_safe_key_and_shape(extra):
    call = {**CALL_FIELDS["public_call"], extra["key"]: extra["object"]}
    with pytest.raises(D1ProtocolError, match="tool_fields") as provider:
        decode_item(call, origin="provider_item")
    assert provider.value.facts()["field_shape"] == "object"
    assert provider.value.facts().get("field_key") == extra["expected_report_key"]
    assert "synthetic-" not in repr(provider.value.facts())
    with pytest.raises(D1ProtocolError) as actor:
        decode_item(call, origin="actor_echo")
    assert "field_key" not in actor.value.facts()


@pytest.mark.parametrize("metadata", [
    {"turn_id": "fixture-other-turn"},
    {"content_item_kinds": []},
    {"tool_calls_complete": None},
    {"fixture_extension": None},
])
def test_present_metadata_requires_more_than_the_empty_option_equivalence(metadata):
    call = {**CALL_FIELDS["public_call"], "internal_chat_message_metadata_passthrough": metadata}
    with pytest.raises(D1ProtocolError, match="tool_private_metadata"):
        decode_item(call, origin="provider_item")


@pytest.mark.parametrize("variant", ["order", "swapped-result", "crossed-id", "foreign-name", "changed-call", "omit-id"])
def test_echo_cannot_substitute_calls_or_results(project_post, variant):
    request, context = project_post
    content = D1TurnContent()
    content.project(request, **context)
    other = {**READ, "id": "fc_second", "call_id": "read-other",
             "arguments": '{"artifact":"experiment"}'}
    seal(content, [READ, other])
    for item, artifact, result in ((other, "experiment", "other result"), (READ, "model", '{"ok":true}')):
        assert content.tool_started(item["name"], item["call_id"], {"artifact": artifact})
        content.tool_finished(item["call_id"], result)
    first_result = {"type": "function_call_output", "call_id": READ["call_id"], "output": '{"ok":true}'}
    second_result = {"type": "function_call_output", "call_id": other["call_id"], "output": "other result"}
    items = [dict(READ), dict(other), first_result, second_result]
    if variant == "order":
        items[-2:] = reversed(items[-2:])
    elif variant == "swapped-result":
        first_result["output"], second_result["output"] = second_result["output"], first_result["output"]
    elif variant == "crossed-id":
        second_result["call_id"] = READ["call_id"]
    elif variant == "foreign-name":
        first_result["name"] = "pyxcybsim_run"
    elif variant == "changed-call":
        items[0]["arguments"] = '{"artifact":"generated"}'
    else:
        items[0].pop("id")
    with pytest.raises(ProtocolError, match="provider_history"):
        content.project({**request, "input": [*request["input"], *items]}, **context)


def test_call_id_cannot_recur_after_an_authorized_continuation(project_post):
    request, context = project_post
    content = D1TurnContent()
    content.project(request, **context)
    seal(content, [READ])
    assert content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})
    content.tool_finished(READ["call_id"], '{"ok":true}')
    content.project({**request, "input": [*request["input"], READ, RESULT]}, **context)
    with pytest.raises(D1ProtocolError, match="call_reuse"):
        seal(content, [{**READ, "id": "fc_new"}])
    assert not content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})


def sse(event):
    return b"data: " + json.dumps(event, ensure_ascii=True).encode("ascii") + b"\r\n\r\n"


CREATED = {"type": "response.created", "response": {"id": "resp_fixture"}}
DONE = {"type": "response.output_item.done", "output_index": 0, "item": READ}
COMPLETE = {"type": "response.completed", "response": {
    "id": "resp_fixture", "model": MODEL, "status": "completed", "output": [READ],
}}


@pytest.mark.parametrize("split", [1, 7, 173, 4096])
def test_sse_partial_frames_and_equivalent_terminal_snapshot(project_post, split):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate)
    for value in (CREATED, {"type": "response.output_item.added", "output_index": 0,
                            "item": {**READ, "arguments": "", "status": "in_progress"}},
                  {"type": "response.function_call_arguments.delta", "output_index": 0,
                   "item_id": READ["id"], "delta": '{"artifact":'}, DONE):
        frame = sse(value)
        for start in range(0, len(frame), split):
            observer.feed(frame[start:start + split])
    assert not content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})
    assert not any(json.loads(data)["type"] == DONE["type"] for data, _ in gate.drain())
    terminal = deepcopy(COMPLETE)
    terminal["response"]["output"] = [
        {key: READ[key] for key in ("type", "call_id", "name", "arguments", "id")}
    ]
    terminal["response"]["headers"] = {"OpenAI-Model": [MODEL]}
    observer.feed(sse(terminal))
    gate.seal()
    assert content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})
    assert [json.loads(data)["type"] for data, _ in gate.drain()] == [DONE["type"], COMPLETE["type"]]


@pytest.mark.parametrize("mutation", ["malformed", "duplicate", "mismatched", "snapshot", "truncated", "rerouted", "status"])
def test_sse_never_releases_calls_after_terminal_fault(project_post, mutation):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate)
    observer.feed(sse(CREATED) + sse(DONE))
    gate.drain()
    terminal = deepcopy(COMPLETE)
    if mutation == "mismatched":
        terminal["response"]["id"] = "wrong"
    elif mutation == "snapshot":
        terminal["response"]["output"][0]["arguments"] = '{"artifact":"experiment"}'
    elif mutation == "rerouted":
        terminal["response"]["headers"] = {"x-OpenAI-MODEL": ["alternate-fixture"]}
    elif mutation == "status":
        terminal["response"]["status"] = "incomplete"
    frame = sse(terminal)
    if mutation == "truncated":
        frame = frame[:-2]
    elif mutation == "malformed":
        frame = b"data: invalid\r\n\r\n"
    elif mutation == "duplicate":
        frame = frame.replace(b'"id":', b'"id":"ambiguous","id":', 1)
    with pytest.raises(D1ProtocolError):
        observer.feed(frame)
        gate.require_terminal()
    assert gate.drain() == []
    assert not content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})


@pytest.mark.parametrize("case", ["delivered", "received-only", "never-read"])
def test_d1_terminal_observation_is_separate_from_delivery(monkeypatch, project_post, case):
    request, context = project_post
    content, facts = D1TurnContent(), []
    call = dict(CALL_FIELDS["public_call"])
    if case != "delivered":
        extra = CALL_FIELDS["extensions_without_contract"][0]
        call[extra["key"]] = extra["object"]
    frame = sse(CREATED) + sse({**DONE, "item": call})
    terminal = sse({**COMPLETE, "response": {**COMPLETE["response"], "output": [call]}})
    chunks = iter([frame, terminal] if case == "never-read" else [frame + terminal])
    read_sizes = []

    class Response:
        status = 200
        headers = Message()
        headers["Content-Type"] = "text/event-stream"

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read1(self, size):
            read_sizes.append(size)
            return next(chunks, b"")

    class Socket:
        def settimeout(self, _):
            pass

    peer = SimpleNamespace(sock=Socket(), connect=lambda: None, close=lambda: None,
                           request=lambda *_args, **_options: None, getresponse=Response)
    monkeypatch.setattr(codex_responses, "_official_connection", lambda: peer)
    with codex_responses.installed_responses_route(
        "fixture-token", departure=lambda *_: nullcontext(),
        report=lambda event, **fields: facts.append((event, fields)), stop_signal=Event(),
        approve_body=lambda *_: content.project(request, **context), require_d1_post=True,
    ) as (port, key):
        with closing(HTTPConnection("127.0.0.1", port, timeout=5)) as client:
            client.request("POST", "/v1/responses", json.dumps(request).encode(), {
                "Authorization": f"Bearer {key}", "thread-id": context["thread"],
            })
            delivered = client.getresponse().read()
    final, = [info for name, info in facts if name == "relay-finished"]
    assert len(read_sizes) == 1
    assert final["provider_terminal"] == (None if case == "never-read" else "response.completed")
    observed = "response.completed" if case == "delivered" else None
    assert final["accepted_terminal"] == final["terminal"] == observed
    assert (b"response.completed" in delivered) is (case == "delivered")
    assert content.tool_started(call["name"], call["call_id"], {"artifact": "model"}) is (case == "delivered")


@pytest.mark.parametrize("form", ["hash-only", "recreated-permit"])
def test_egress_requires_the_actual_host_permit_before_connect(monkeypatch, project_post, form):
    request, context = project_post
    post = D1TurnContent().project(request, **context)
    body = json.dumps(request).encode("ascii")
    permit = sha256(body).hexdigest() if form == "hash-only" else replace(post)
    facts = []

    def no_connect():
        pytest.fail("Relay connected without the original D1 permit")

    monkeypatch.setattr(codex_responses, "_official_connection", no_connect)
    with codex_responses.installed_responses_route(
        "fixture-token", departure=lambda *_: nullcontext(), report=lambda event, **fields: facts.append((event, fields)),
        stop_signal=Event(), approve_body=lambda *_: permit, require_d1_post=True,
    ) as (port, key):
        with closing(HTTPConnection("127.0.0.1", port, timeout=5)) as client:
            client.request("POST", "/v1/responses", body, {
                "Authorization": f"Bearer {key}", "thread-id": context["thread"],
            })
            assert client.getresponse().status == 403
    denial, = [info for name, info in facts if name == "d1-protocol-denied"]
    assert denial["upstream_connected"] is False and denial["upstream_write_started"] is False


def test_tool_exception_is_attributed_to_the_current_call_and_receipt(tmp_path, project_post, monkeypatch):
    request, context = project_post
    content = D1TurnContent()
    content.project(request, **context)
    receipt = _Receipt(tmp_path / "trace.jsonl")
    session = _Session(SimpleNamespace(d1_diagnostic=receipt), None, None, None)
    session.request = SimpleNamespace(model=MODEL)
    session._d1_turn_id = context["turn"]
    session._turn_content = content
    monkeypatch.setattr(session, "_provider_departure", lambda *_: nullcontext())
    # Reuse the actual relay and policy receipts. Only the workspace operation is injected.
    def broken_operation(*_):
        raise KeyError("private-tool-output")

    monkeypatch.setattr(session, "_workspace_tool", broken_operation)
    seal(content, [READ])
    metadata = request["client_metadata"]
    response = session._project_call(READ["name"], READ["call_id"], {"artifact": "model"},
                                     metadata["thread_id"], metadata["turn_id"])
    assert response["success"] is False
    assert not content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})
    output = StringIO()
    export(receipt.path, output)
    raw = output.getvalue()
    assert all(value in raw for value in ('"check":"d1-tool-finished"', '"outcome":"local_error"', '"request_ordinal":1'))
    assert "private-tool-output" not in raw


def test_sanitized_denial_remains_readable_after_an_interrupted_append(tmp_path):
    receipt = _Receipt(tmp_path / "trace.jsonl")
    with pytest.raises(D1ProtocolError) as denied:
        decode_item({**READ, **CORPUS["call_mutations"]["unknown"]}, origin="provider_item")
    receipt("d1-protocol-denied", **denied.value.facts(), request_ordinal=1, turn_ordinal=1,
            upstream_connected=True, upstream_write_started=True)
    with receipt.path.open("ab") as stream:
        stream.write(b'{"check":"private-incomplete')
    output = StringIO()
    export(receipt.path, output)
    row = json.loads(output.getvalue())
    assert row["item_family"] == "function_call" and row["field_family"] == "unknown_field"
    assert row["field_key"] == "unknown_fixture_extension" and row["field_shape"] == "object"
    assert row["trace_ref"] == row["request_ordinal"] == row["turn_ordinal"] == 1
    assert row["upstream_write_started"] and row["upstream_connected"] and row["tool_intent"]
    assert "private" not in output.getvalue()


def _end_qt_process_after_denial(path):
    from PySide6.QtCore import QCoreApplication, QTimer

    app = QCoreApplication([])

    def stop_abruptly():
        try:
            decode_item(CORPUS["standalone"]["reference"], origin="provider_item")
        except D1ProtocolError as error:
            _Receipt(path)("d1-protocol-denied", **error.facts(), request_ordinal=1, turn_ordinal=1)
            os._exit(19)

    QTimer.singleShot(0, stop_abruptly)
    app.exec()


def test_protocol_denial_is_durable_after_abrupt_qt_process_exit(tmp_path):
    path = tmp_path / "qt-denial.jsonl"
    process = get_context("spawn").Process(target=_end_qt_process_after_denial, args=(path,))
    process.start()
    try:
        process.join(15)
        assert process.exitcode == 19
    finally:
        if process.is_alive():
            process.terminate()
            process.join(5)
        process.close()
    output = StringIO()
    export(path, output)
    row = json.loads(output.getvalue())
    assert row["rule"] == "siwc_d1_content_unattributed" and row["item_family"] == "context"

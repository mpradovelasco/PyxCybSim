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
from tests.d1_reasoning_fixtures import text_events
from tests.test_codex_d1_recovery import project_post, seal
from tools.agent.export_siwc_turn_trace import export


pytestmark = pytest.mark.sandbox
CORPUS = json.loads((Path(__file__).parent / "fixtures/codex_responses_0_167_1.json").read_text(encoding="utf-8"))
CALL_FIELDS = json.loads((Path(__file__).parent / "fixtures/codex_d1_function_call_fields.json")
                         .read_text(encoding="utf-8"))
EXTENSIONS = json.loads((Path(__file__).parent / "fixtures/codex_d1_function_call_extensions.json")
                        .read_text(encoding="utf-8"))
MESSAGES = json.loads((Path(__file__).parent / "fixtures/codex_d1_message_fields.json").read_text(encoding="utf-8"))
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


@pytest.mark.parametrize("variant", sorted(CORPUS["call_mutations"].keys() - {"unknown"}))
def test_operational_mutations_have_no_claim(project_post, variant):
    request, context = project_post
    content = D1TurnContent()
    content.project(request, **context)
    with pytest.raises(D1ProtocolError) as denied:
        seal(content, [{**READ, **CORPUS["call_mutations"][variant]}])
    assert not content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})
    facts = denied.value.facts()
    assert facts["contract"] == CONTRACT and facts["tool_intent"]
    assert "field_key" not in facts


@pytest.mark.parametrize("extra", EXTENSIONS["suggestive"])
def test_actor_extensions_reject_without_field_names_or_values(extra):
    call = {**EXTENSIONS["call"], **extra}
    with pytest.raises(D1ProtocolError, match="tool_fields") as actor:
        decode_item(call, origin="actor_echo")
    facts = actor.value.facts()
    assert facts["field_family"] == "unknown_field" and "field_key" not in facts
    assert next(iter(extra)) not in json.dumps(facts, ensure_ascii=False)
    assert "fixture-extension-canary" not in repr(facts)


@pytest.mark.parametrize("variant", CALL_FIELDS["invalid_metadata"])
def test_metadata_with_rust_type_errors_remains_denied(variant):
    metadata = CALL_FIELDS["invalid_metadata"][variant]
    call = {**CALL_FIELDS["public_call"], "internal_chat_message_metadata_passthrough": metadata}
    with pytest.raises(D1ProtocolError, match="tool_metadata_shape"):
        decode_item(call, origin="provider_item")


def test_function_metadata_is_removed_at_every_boundary(project_post):
    request, context = project_post
    content = D1TurnContent()
    observations = []
    gate = D1ResponseStream(content.project(request, **context), MODEL,
                            report=lambda event, **facts: observations.append((event, facts)))
    observer = StreamObserver(gate, wire_positions=True)
    name = "internal_chat_message_metadata_passthrough"
    options = CALL_FIELDS["pinned_populated_metadata"]
    source = {**EXTENSIONS["call"], name: {**options, **EXTENSIONS["ignored_metadata"]}}
    added = {**DONE, "type": "response.output_item.added",
             "item": {**source, "status": "in_progress", "arguments": "", name: []}}
    done = {**DONE, "item": source}
    terminal = {**COMPLETE, "response": {**COMPLETE["response"],
                                       "output": [{**source, name: CALL_FIELDS["defaulted_metadata"]}]}}
    observer.feed(sse(CREATED) + sse(added) + sse(done) + sse(terminal))
    assert [json.loads(data) for data, _ in gate.drain()] == [CREATED]
    assert not content.tool_started(source["name"], source["call_id"], {"artifact": "model"})
    gate.seal()
    delivered = [json.loads(data) for data, _ in gate.drain()]
    assert delivered[0]["item"] == {**EXTENSIONS["call"], "status": "in_progress", "arguments": ""}
    assert delivered[1]["item"] == delivered[2]["response"]["output"][0] == EXTENSIONS["call"]
    assert [(event, row["item_position"], row["item_phase"], row["decoded"],
             row["operation_validated"], row["metadata_present"], row["metadata_projected"])
            for event, row in observations] == [
        ("d1-function-item", 0, "added", True, False, True, True),
        ("d1-function-item", 0, "done", True, True, True, True),
        ("d1-function-item", 0, "terminal", True, True, True, True),
    ]
    assert "fixture-attribution-canary" not in json.dumps(observations)
    assert content.tool_started(source["name"], source["call_id"], {"artifact": "model"})
    result = {"type": "function_call_output", "call_id": source["call_id"], "output": "fixture-result"}
    content.tool_finished(source["call_id"], result["output"])
    echo = {**EXTENSIONS["call"], name: options}
    post = content.project({**request, "input": [*request["input"], echo, result]}, **context)
    assert json.loads(post.body)["input"][-2]["arguments"] == source["arguments"]
    assert name not in json.dumps(json.loads(post.body)["input"])
    other = {**EXTENSIONS["call"], "id": "fc_next", "call_id": "next"}
    seal(content, [other])
    assert content.tool_started(other["name"], other["call_id"], {"artifact": "model"})
    content.tool_finished(other["call_id"], "next-result")
    prefix = [*request["input"], {**echo, name: {"turn_id": "changed-fixture-attribution"}}, result]
    output = {"type": "function_call_output", "call_id": other["call_id"], "output": "next-result"}
    with pytest.raises(ProtocolError, match="changed_history"):
        content.project({**request, "input": [*prefix[:-2], {**prefix[-2], "arguments": "{}"}, result, other, output]},
                        **context)
    post = content.project({**request, "input": [*prefix, other, output]}, **context)
    assert name not in json.dumps(json.loads(post.body)["input"])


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


@pytest.mark.parametrize(("fault", "rule"), [
    ("delta-id", "item_text"), ("delta-text", "item_text"), ("delta-part", "item_text"),
    ("phase", "item_identity"), ("role", "model_output"), ("content-kind", "model_output"),
    ("annotations-type", "model_output"), ("terminal-null-array", "terminal_output"),
    ("terminal-annotation-bool", "terminal_output"), ("terminal-decimal", "terminal_output"),
    ("reordered-deltas", "item_text"),
])
def test_final_message_correlation_cannot_unlock_held_call(project_post, fault, rule):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    message = deepcopy(MESSAGES["final"])
    block, = message["content"]
    block["logprobs"] = [{"score": "decimal_original", "flag": True}]
    terminal = deepcopy(message)
    events = list(text_events(message, 1))
    if fault == "delta-id":
        events[1]["item_id"] = "msg_other"
    elif fault == "delta-text":
        events[1]["delta"] = "misleading bounded fixture"
    elif fault == "delta-part":
        events[1]["content_index"] = 1
    elif fault == "phase":
        message["phase"] = "partial_answer"
    elif fault == "role":
        message["role"] = "developer"
        events[0]["item"]["role"] = "developer"
    elif fault == "content-kind":
        block["type"] = "input_audio"
    elif fault == "annotations-type":
        block["annotations"] = {"not": "a Rust option vector"}
    elif fault == "terminal-null-array":
        terminal["content"][0]["logprobs"] = None
    elif fault == "terminal-annotation-bool":
        terminal["content"][0]["logprobs"][0]["flag"] = 1
    elif fault == "terminal-decimal":
        terminal["content"][0]["logprobs"][0]["score"] = "decimal_changed"
    elif fault == "reordered-deltas":
        message["content"].append({"type": "output_text", "text": "Second block."})
        events = list(text_events(message, 1))
        events[1:7] = events[4:7] + events[1:4]
    frames = [
        CREATED, DONE, *events, {**DONE, "output_index": 1, "item": message},
        {**COMPLETE, "response": {**COMPLETE["response"], "output": [READ, terminal]}},
    ]
    wire = b"".join(map(sse, frames)).replace(b'"decimal_original"', b"0.123456789012345678901")
    wire = wire.replace(b'"decimal_changed"', b"0.123456789012345678902")
    with pytest.raises(D1ProtocolError, match=rule):
        StreamObserver(gate, wire_positions=True).feed(wire)
    assert [json.loads(data) for data, _ in gate.drain()] == [CREATED]
    assert not content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})


@pytest.mark.parametrize(("item", "rule"), [
    (MESSAGES["final"], "message_metadata_continuity"),
    ({**MESSAGES["final"], "content": [{"type": "output_text", "text": "Example.",
      "logprobs": [{"token": "\u200d", "logprob": -0.5}]}]}, "message_metadata_continuity"),
    ({"type": "reasoning", "id": "rs_incomplete", "summary": [],
      "encrypted_content": "synthetic-unsealed", "status": "incomplete"}, "item_status"),
])
def test_untransmissible_item_prevents_tool_release(project_post, item, rule):
    request, context = project_post
    content = D1TurnContent(replay_reasoning=True)
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate, wire_positions=True)
    frames = [
        CREATED, DONE, {**DONE, "output_index": 1, "item": item},
        {**COMPLETE, "response": {**COMPLETE["response"], "output": [READ, item]}},
    ]
    with pytest.raises(D1ProtocolError, match=rule):
        observer.feed(b"".join(map(sse, frames)))
        gate.seal()
    assert [json.loads(data) for data, _ in gate.drain()] == [CREATED]
    assert not content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})

@pytest.mark.parametrize("extension", [
    *EXTENSIONS["auxiliary"], *EXTENSIONS["suggestive"], CORPUS["call_mutations"]["unknown"],
    {f"assay_{index:02x}_sample": {"label": "fixture-extension-canary"} for index in range(32)},
    {"large_observation": "fixture-extension-canary" * 3000},
])
def test_discards_open_extensions_in_added_done_and_snapshot_before_codex(project_post, extension):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate, wire_positions=True)
    base = EXTENSIONS["call"]
    call = {**base, **extension, "caller": {"type": "direct"}, "async": False}
    added = {**call, "status": "in_progress", "arguments": ""}
    terminal_call = {**base, "calibration_note": {"visible": None}}
    names = ("response.output_item.added", "response.output_item.done", "response.completed")
    frames = (
        {"type": names[0], "output_index": 0, "sequence_number": 17, "item": added},
        {"type": names[1], "output_index": 0, "sequence_number": 18, "item": call},
        {**COMPLETE, "sequence_number": 19, "response": {**COMPLETE["response"], "output": [terminal_call]}},
    )
    observer.feed(sse(CREATED) + b"".join(sse(event) for event in frames))
    assert [json.loads(data) for data, _ in gate.drain()] == [CREATED]
    assert not content.tool_started(base["name"], base["call_id"], {"artifact": "model"})
    gate.seal()
    drained = [json.loads(data) for data, _ in gate.drain()]
    assert [event["type"] for event in drained] == list(names)
    assert [event["sequence_number"] for event in drained] == [17, 18, 19]
    assert drained[0]["item"] == {**base, "status": "in_progress", "arguments": ""}
    assert drained[1]["item"] == drained[2]["response"]["output"][0] == base
    assert drained[0]["output_index"] == drained[1]["output_index"] == 0
    assert content.tool_started(base["name"], base["call_id"], {"artifact": "model"})
    result = "fixture-output"
    content.tool_finished(base["call_id"], result)
    with pytest.raises(D1ProtocolError, match="tool_fields"):
        decode_item(call, origin="actor_echo")
    continuation = content.project({**request, "input": [*request["input"], base,
        {"type": "function_call_output", "call_id": base["call_id"], "output": result}]}, **context)
    wire = json.loads(continuation.body)["input"]
    assert wire[-2]["arguments"] == base["arguments"] and wire[-2]["call_id"] == base["call_id"]
    assert not (extension.keys() & wire[-2].keys())


@pytest.mark.parametrize("kind", ["response.failed", "response.incomplete", "error"])
def test_terminal_without_seal_never_releases_calls_or_incomplete_snapshots(project_post, kind):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate, wire_positions=True)
    call = {**EXTENSIONS["call"], **EXTENSIONS["auxiliary"][0]}
    partial = {**call, "status": "incomplete"}
    terminal = {"type": kind, "response": {**CREATED["response"], "output": [partial]}}
    observer.feed(sse(CREATED) + sse({**DONE, "item": call}) + sse(terminal))
    gate.seal()
    assert [json.loads(data) for data, _ in gate.drain()] == [CREATED, {
        **terminal, "response": {**CREATED["response"], "output": []},
    }]
    assert not content.tool_started(call["name"], call["call_id"], {"artifact": "model"})


@pytest.mark.parametrize("fault", ["crossed-delta", "wrong-name", "literal-argument-mismatch", "missing-done-id", "invalid-added"])
def test_function_progress_cannot_change_the_final_operation(project_post, fault):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate, wire_positions=True)
    base = EXTENSIONS["call"]
    added = {"type": "response.output_item.added", "output_index": 0,
             "item": {**base, "status": "in_progress", "arguments": ""}}
    args = {"type": "response.function_call_arguments.done", "output_index": 0,
            "item_id": base["id"], "arguments": base["arguments"]}
    call = dict(base)
    if fault == "crossed-delta":
        args.update(type="response.function_call_arguments.delta", item_id="fc_other", delta="{}")
    elif fault == "wrong-name":
        args["name"] = "pyxcybsim_bind"
    elif fault == "literal-argument-mismatch":
        args["arguments"] = '{"artifact":"model"}'
    elif fault == "missing-done-id":
        del call["id"]
    else:
        del added["item"]["name"]
    observer.feed(sse(CREATED))
    assert len(gate.drain()) == 1
    with pytest.raises(D1ProtocolError):
        observer.feed(sse(added) + sse(args) + sse({**DONE, "item": call}))
    assert gate.drain() == []
    assert not content.tool_started(base["name"], base["call_id"], {"artifact": "model"})


@pytest.mark.parametrize("limit", ["depth", "single-event", "original-buffer"])
def test_discarded_extensions_still_count_against_ingress_limits(project_post, limit):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate, wire_positions=True)
    base = EXTENSIONS["call"]
    extra = "x" * (270 * 1024 if limit == "original-buffer" else 512 * 1024)
    if limit == "depth":
        extra = None
        for _ in range(128):
            extra = [extra]
    call = {**base, "auxiliary_measurement": extra}
    observer.feed(sse(CREATED))
    assert len(gate.drain()) == 1
    with pytest.raises(D1ProtocolError, match="stream_(json|limit)"):
        observer.feed(sse({**DONE, "item": call}))
        gate.require_within_limit()
        observer.feed(sse({**COMPLETE, "response": {**COMPLETE["response"], "output": [call]}}))
    assert gate.drain() == []
    assert not content.tool_started(base["name"], base["call_id"], {"artifact": "model"})


@pytest.mark.parametrize("terminal_type", ["response.completed", "response.failed"])
def test_retention_limit_measures_sse_framing_and_failure_terminal(project_post, terminal_type):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate, wire_positions=True)
    observer.feed(sse(CREATED) + sse(DONE))
    assert len(gate.drain()) == 1
    first = b": " + b"x" * (250 * 1024) + b"\r"
    second = b"\n\r\n: " + b"y" * (270 * 1024) + b"\r\n\r\n"
    observer.feed(first)
    observer.feed(second)
    with pytest.raises(D1ProtocolError, match="stream_limit"):
        observer.feed(sse({**COMPLETE, "type": terminal_type}))
    assert gate.drain() == []


@pytest.mark.parametrize("suffix", ["delta", "done"])
def test_native_custom_tool_progress_cannot_cross_the_scoped_relay(project_post, suffix):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate, wire_positions=True)
    observer.feed(sse(CREATED))
    assert len(gate.drain()) == 1
    with pytest.raises(D1ProtocolError, match="tool_unsupported"):
        observer.feed(sse({"type": "response.custom_tool_call_input." + suffix,
                           "item_id": "fixture-item", "delta": "fixture-inert-data"}))
    assert gate.drain() == []


@pytest.mark.parametrize("split", [1, 7, 173, 4096])
def test_sse_partial_frames_and_equivalent_terminal_snapshot(project_post, split):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate, wire_positions=True)
    for value in (CREATED, {"type": "response.output_item.added", "output_index": 0,
                            "item": {**READ, "arguments": "", "status": "in_progress"}},
                  {"type": "response.function_call_arguments.delta", "output_index": 0,
                   "item_id": READ["id"], "delta": '{ "artifact" :'}, DONE):
        frame = sse(value)
        for start in range(0, len(frame), split):
            observer.feed(frame[start:start + split])
    assert not content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})
    assert [json.loads(data)["type"] for data, _ in gate.drain()] == [CREATED["type"]]
    terminal = deepcopy(COMPLETE)
    terminal["response"]["output"] = [
        {key: READ[key] for key in ("type", "call_id", "name", "arguments", "id")}
    ]
    terminal["response"]["headers"] = {"OpenAI-Model": [MODEL]}
    observer.feed(sse(terminal))
    assert gate.drain() == []
    gate.seal()
    assert content.tool_started(READ["name"], READ["call_id"], {"artifact": "model"})
    assert [json.loads(data)["type"] for data, _ in gate.drain()] == [
        "response.output_item.added", "response.function_call_arguments.delta", DONE["type"], COMPLETE["type"],
    ]


@pytest.mark.parametrize("mutation", ["malformed", "duplicate", "mismatched", "snapshot", "argument-string",
                                      "truncated", "rerouted", "status"])
def test_sse_never_releases_calls_after_terminal_fault(project_post, mutation):
    request, context = project_post
    content = D1TurnContent()
    gate = D1ResponseStream(content.project(request, **context), MODEL)
    observer = StreamObserver(gate, wire_positions=True)
    observer.feed(sse(CREATED) + sse(DONE))
    gate.drain()
    terminal = deepcopy(COMPLETE)
    if mutation == "mismatched":
        terminal["response"]["id"] = "wrong"
    elif mutation == "snapshot":
        terminal["response"]["output"][0]["arguments"] = '{"artifact":"experiment"}'
    elif mutation == "argument-string":
        terminal["response"]["output"][0]["arguments"] = '{"artifact":"model"}'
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
        call.update(CORPUS["call_mutations"]["programmatic"])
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
        decode_item({**READ, **EXTENSIONS["suggestive"][0]}, origin="actor_echo")
    receipt("d1-protocol-denied", **denied.value.facts(), request_ordinal=1, turn_ordinal=1,
            upstream_connected=True, upstream_write_started=True)
    with receipt.path.open("ab") as stream:
        stream.write(b'{"check":"private-incomplete')
    output = StringIO()
    export(receipt.path, output)
    row = json.loads(output.getvalue())
    assert row["item_family"] == "function_call" and row["field_family"] == "unknown_field"
    assert "field_key" not in row and row["field_shape"] == "object"
    assert "execution_context" not in output.getvalue()
    assert row["trace_ref"] == row["request_ordinal"] == row["turn_ordinal"] == 1
    assert row["upstream_write_started"] and row["upstream_connected"] and row["tool_intent"]
    assert "private" not in output.getvalue() and "fixture-extension-canary" not in output.getvalue()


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

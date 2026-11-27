"""Compare the pinned Windows SIWC app-server's actual HTTP requests with a local provider."""
from contextlib import contextmanager
from hashlib import file_digest
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
from time import sleep
import tomllib
from uuid import UUID, uuid4

import pytest

from core.llm import codex_agent
from core.llm.codex_agent import WorkspaceGrant, turn_error_facts
from core.llm._codex_frames import ProtocolError
from gui.pyxcybsim_workbench.services import codex_responses
from gui.pyxcybsim_workbench.services.codex_d1_content import D1TurnContent
from gui.pyxcybsim_workbench.services.codex_local_runtime import InstalledSiwcRuntime, PROFILE, _D1PilotSession
from tests.d1_loopback_tls import create_tls_fixture, local_https, server_context
from tests.d1_reasoning_fixtures import (
    add_reasoning, assert_reasoning_replay, eight_post_samples, partial_reasoning, pressure_fragments, text_events,
)
from tests.test_codex_responses_route import listener


pytestmark = [pytest.mark.sandbox, pytest.mark.skipif(
    os.name != "nt" or not os.environ.get("PYXCYBSIM_A1_CODEX_EXE"),
    reason="requires the explicitly selected, pinned Windows Codex installation",
)]

# This reproduces the catalog selection from the RC2 pilots in a synthetic test.
MODEL = "gpt-6.1-sol"
GUIDE = "Use the synthetic demonstration project."
REQUEST = "Read the local fixture with a tool and report the result."
MARKER = "synthetic-workspace-marker"
CORPUS_PATH = Path(__file__).parent / "fixtures" / "codex_responses_0_167_1.json"
REPLAY_PATH = CORPUS_PATH.with_name("codex_d1_reasoning_replay.json")
CALL_FIELDS_PATH = CORPUS_PATH.with_name("codex_d1_function_call_fields.json")
EXTENSIONS_PATH = CORPUS_PATH.with_name("codex_d1_function_call_extensions.json")
MESSAGES_PATH = CORPUS_PATH.with_name("codex_d1_message_fields.json")


def send_events(handler, events, *, include_content_type=True, http_model=None):
    data = "".join(
        f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events
    ).encode("utf-8")
    handler.send_response(200)
    if include_content_type:
        handler.send_header("Content-Type", "text/event-stream")
    if http_model is not None:
        handler.send_header("OpenAI-Model", http_model)
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def completed(index, *items, end_turn=None, full=False):
    response = {"id": f"fixture-{index}", "model": MODEL, "usage": {
        "input_tokens": 0, "input_tokens_details": None,
        "output_tokens": 0, "output_tokens_details": None, "total_tokens": 0,
    }}
    if end_turn is not None:
        response["end_turn"] = end_turn
    if full:
        response.update(status="completed", output=list(items))
    return [
        {"type": "response.created", "response": {"id": response["id"]}},
        *({"type": "response.output_item.done", "item": item, **({"output_index": i} if full else {})}
          for i, item in enumerate(items)),
        {"type": "response.completed", "response": response},
    ]


def run_native(monkeypatch, provider, *, scientific_call=None, d1_call=None, reject_terminal_scope=False,
               tls=None, direct_fixture=False, native_inputs=None, observe_raw=False, flow_pressure=None):
    requests = []
    facts = []
    scopes = []
    headers = []

    def on_post(handler, body):
        request = json.loads(body)
        requests.append(request)
        if direct_fixture and native_inputs is not None:
            native_inputs.append(request["input"])
        headers.append((handler.path, handler.headers.get("Authorization") == "Bearer fixture-no-account",
                        handler.headers.get("x-openai-internal-codex-responses-lite")))
        provider(handler, request, len(requests))

    @contextmanager
    def authorized(thread, model):
        scopes.append((thread, model))
        if reject_terminal_scope and len(scopes) == 4:
            raise ProtocolError("fixture_authority_expired")
        yield

    context = server_context(tls) if tls is not None else None
    with TemporaryDirectory(prefix="siwc-wire-") as directory, listener(on_post, tls=context) as port:
        def connection():
            if tls is not None:
                return local_https("127.0.0.1", port, tls)
            return HTTPConnection("127.0.0.1", port)

        monkeypatch.setattr(codex_responses, "_official_connection", connection)
        if scientific_call is not None or d1_call is not None:
            monkeypatch.setattr(InstalledSiwcRuntime, "session_type", _D1PilotSession)
        if d1_call is not None and direct_fixture:
            # Reference arm. The loopback fixture goes through the byte-exact
            # relay, never through the D1 parser or the continuation projector.
            # The only handler is the same inert fixture used in both arms.
            def tool(name, call, values, thread, turn):
                assert bool(thread and turn)
                return {"success": True, "contentItems": [{"type": "inputText", "text": d1_call(name, call, values)}]}

        elif d1_call is not None:
            content = D1TurnContent(replay_reasoning=tls is not None)
            stop = Event()

            def approve_post(thread_id, actor_request, _):
                if native_inputs is not None:
                    native_inputs.append(actor_request["input"])
                meta = actor_request["client_metadata"]
                return content.project(actor_request, thread=thread_id, turn=meta["turn_id"], effort="low",
                                       guide=GUIDE, question=REQUEST, model=MODEL)

            def scoped_route(runtime, access, departure, **_):
                return codex_responses.installed_responses_route(
                    access, departure=departure, report=runtime.report, stop_signal=stop, approve_body=approve_post,
                    require_d1_post=True,
                )

            def tool(name, call, values, thread, turn):
                assert bool(thread and turn) and content.tool_started(name, call, values)
                text = d1_call(name, call, values)
                content.tool_finished(call, text)
                return {"success": True, "contentItems": [{"type": "inputText", "text": text}]}

            monkeypatch.setattr(InstalledSiwcRuntime, "_responses", scoped_route)
        root = Path(directory).resolve()
        project, home, scratch = root / "project", root / "codex-home", root / "tool-temp"
        for path in (project, home, scratch):
            path.mkdir()
        (project / "sample.txt").write_text(MARKER, encoding="ascii")
        monkeypatch.setenv("TMP", str(scratch))
        monkeypatch.setenv("TEMP", str(scratch))
        runtime = InstalledSiwcRuntime(Path(os.environ["PYXCYBSIM_A1_CODEX_EXE"]), None,
                                      lambda name, **data: facts.append((name, data)), root / "budget")
        grant = WorkspaceGrant(project, writable=True)
        with runtime.open_siwc_pilot(grant, None, home=home, token="fixture-no-account",
                                     departure=authorized) as session:
            if scientific_call is not None:
                session.set_scientific_call(scientific_call)
            if d1_call is not None:
                session.set_project_call(tool)
            if observe_raw:
                original_params = session._thread_params
                monkeypatch.setattr(session, "_thread_params", lambda instructions: {
                    **original_params(instructions), "experimentalRawEvents": True,
                })
                monkeypatch.setattr(codex_agent, "_TURN_EVENTS",
                                    codex_agent._TURN_EVENTS | {"rawResponseItem/completed"})
            with (home / "config.toml").open("rb") as source:
                config = tomllib.load(source)
            assert config["windows"]["sandbox"] == "mxc"
            assert config["default_permissions"] == PROFILE
            assert config["permissions"][PROFILE]["network"]["enabled"] is False
            profile = config["model_providers"][config["model_provider"]]
            assert profile["wire_api"] == "responses"
            assert profile["supports_websockets"] is False and profile["requires_openai_auth"] is False
            thread = session.start_thread(instructions=GUIDE, model=MODEL, ephemeral=d1_call is not None)
            session.start_turn(REQUEST, model=MODEL, effort="low" if d1_call is not None else None)
            def pause_consumer():
                if flow_pressure.is_set():
                    flow_pressure.clear()
                    sleep(0.20)

            flow = {"on_poll": pause_consumer, "on_diagnostic": runtime.report} if flow_pressure is not None else {}
            notices = list(session.turn_events(cancellation=Event(), timeout=35, **flow))
            if tls is not None:
                assert not list((home / "sessions").rglob("*.jsonl"))
    assert headers == [("/v1/responses", True, "true")] * len(requests)
    # Each forwarded request is checked before connecting and again at write.
    if d1_call is None:
        assert scopes == [(thread, MODEL)] * (2 * len(requests))
    else:
        assert scopes and all(scope == (thread, MODEL) for scope in scopes)
    assert not root.exists()
    assert notices[-1].method == "turn/completed"
    return requests, facts, notices


def test_native_raw_and_normalized_calls_are_equivalent(monkeypatch, tmp_path):
    executable = Path(os.environ["PYXCYBSIM_A1_CODEX_EXE"])
    with executable.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == "c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3"
    create_tls_fixture(tmp_path, Path(sys.prefix) / "Library" / "bin" / "openssl.exe")
    corpus = json.loads(EXTENSIONS_PATH.read_text(encoding="utf-8"))
    values = ({"label": "fixture-extension-canary"}, [True, None], "fixture-extension-canary", 3.25, False, None)
    variants = [
        *({f"fixture_{uuid4().hex}": value} for value in values),
        {key: value for extra in corpus["suggestive"] for key, value in extra.items()},
        {"large_sample": "fixture-extension-canary" * 2048},
    ]
    raw_calls = [
        {**corpus["call"], **extra, "id": f"fc_extension_probe_{i}", "call_id": f"extension-probe-{i}",
         "caller": {"type": "direct"}, "async": False}
        for i, extra in enumerate(variants)
    ]
    name = "internal_chat_message_metadata_passthrough"
    fields = json.loads(CALL_FIELDS_PATH.read_text(encoding="utf-8"))
    populated = fields["pinned_populated_metadata"]
    variants_metadata = [
        populated, fields["pinned_empty_metadata"], fields["defaulted_metadata"], [],
        [populated[key] for key in ("turn_id", "create_time", "content_item_kinds", "content_item_metadata")],
        None, {**corpus["ignored_metadata"], "cell_id": "fixture-attribution-canary"},
    ]
    for call, metadata in zip(raw_calls, variants_metadata):
        call[name] = metadata
    expected = [(row["name"], row["call_id"], json.loads(row["arguments"])) for row in raw_calls]

    def provider(handler, _request, ordinal):
        # Multiple calls, more than one continuation and a deterministic
        # actor-side oracle for the exact present IDs and argument strings.
        sample = raw_calls[(ordinal - 1) * 4:ordinal * 4]
        if not sample:
            final = {"type": "message", "role": "assistant", "id": "msg_extension_probe",
                     "content": [{"type": "output_text", "text": "Fixture completed."}]}
            return send_events(handler, completed(ordinal, final, end_turn=True, full=True))
        first, *done, terminal = completed(ordinal, *sample, full=True)
        events = [first]
        for index, (call, finished) in enumerate(zip(sample, done, strict=True)):
            partial = {**call, "status": "in_progress", "arguments": ""}
            reference = {"output_index": index, "item_id": call["id"]}
            events.extend([
                {"type": "response.output_item.added", "item": partial, **reference},
                {"type": "response.function_call_arguments.delta", "delta": call["arguments"][:7], **reference},
                {"type": "response.function_call_arguments.delta", "delta": call["arguments"][7:], **reference},
                {"type": "response.function_call_arguments.done", "arguments": call["arguments"], **reference},
                finished,
            ])
        events.append(terminal)
        send_events(handler, events)

    def execute(direct):
        invocations, inputs = [], []

        def inert_tool(name, call, values):
            invocations.append((name, call, values))
            return f"fixture-result:{call}"

        with monkeypatch.context() as patch:
            posts, diagnostics, notices = run_native(patch, provider, d1_call=inert_tool,
                                                     direct_fixture=direct, native_inputs=inputs, tls=tmp_path,
                                                     observe_raw=True)
        assert len(posts) == len(inputs) == 3
        assert sorted(invocations, key=lambda row: row[1]) == expected
        assert notices[-1].params["turn"]["status"] == "completed"
        assert "fixture-extension-canary" not in json.dumps(diagnostics)
        assert "fixture-attribution-canary" not in json.dumps(diagnostics)
        recorded = [notice.params["item"] for notice in notices if notice.method == "rawResponseItem/completed"
                    and notice.params["item"]["type"] == "function_call"]
        assert [item["call_id"] for item in recorded] == [call["call_id"] for call in raw_calls]
        for item in recorded:
            assert not {"cell_id", "executed_tool_calls", "tool_calls_complete", "future_attribution"} & item.get(name, {}).keys()
        for index in (0, 4):
            attribution = recorded[index].get(name, {})
            if direct:
                assert all(attribution[key] == populated[key] for key in (
                    "turn_id", "create_time", "content_item_kinds", "content_item_metadata",
                ))
            else:
                assert not {"create_time", "content_item_kinds", "content_item_metadata"} & attribution.keys()
                assert attribution.get("turn_id") != populated["turn_id"]
        assert not {"content_item_kinds", "content_item_metadata"} & recorded[2].get(name, {}).keys()
        histories = [[item for item in history if item["type"] in ("function_call", "function_call_output")]
                     for history in inputs]
        assert "fixture-extension-canary" not in json.dumps(histories)
        assert all(name not in item for history in histories for item in history)
        if not direct:
            assert "fixture-extension-canary" not in json.dumps(posts)
            assert all(name not in item for post in posts for item in post["input"] if item["type"] == "function_call")
            decoded = [row for event, row in diagnostics if event == "d1-function-item"]
            assert len(decoded) == 3 * len(raw_calls)
            assert sum(row["metadata_projected"] for row in decoded) == 3 * len(variants_metadata)
            assert sum(row["operation_validated"] for row in decoded) == 2 * len(raw_calls)
            assert sum(row["function_items_delivered"] for event, row in diagnostics if event == "relay-finished") == len(raw_calls)
        generated = {}
        comparable = []
        for history in histories:
            rows = []
            for item in history:
                assert all(not (extra.keys() & item.keys()) for extra in variants)
                if item["type"] == "function_call_output":
                    ident = item["id"]
                    call = item["call_id"]
                    assert ident.startswith("fco_") and str(UUID(ident[4:])) == ident[4:]
                    assert generated.setdefault(call, ident) == ident
                    item = {**item, "id": call}
                rows.append(item)
            comparable.append(rows)
        assert len(set(generated.values())) == len(generated) == len(raw_calls)
        return comparable

    direct_history = execute(True)
    normalized_history = execute(False)
    assert normalized_history == direct_history
    calls = [item for item in normalized_history[-1] if item["type"] == "function_call"]
    for source, call in zip(raw_calls, calls, strict=True):
        assert all(call[key] == source[key] for key in ("id", "call_id", "name", "arguments", "namespace"))
    results = [item for item in normalized_history[-1] if item["type"] == "function_call_output"]
    assert [item["call_id"] for item in results] == [source["call_id"] for source in raw_calls]
    assert [item["output"] for item in results] == [f"fixture-result:{source['call_id']}" for source in raw_calls]


@pytest.mark.parametrize("under_pressure", [False, True])
def test_native_eight_posts_preserve_typed_messages_and_last_text(monkeypatch, tmp_path, under_pressure):
    create_tls_fixture(tmp_path, Path(sys.prefix) / "Library" / "bin" / "openssl.exe")
    messages = json.loads(MESSAGES_PATH.read_text(encoding="utf-8"))
    pressure = Event() if under_pressure else None
    pieces = pressure_fragments() if under_pressure else None
    if pieces is not None:
        messages["final"]["content"][0]["text"] = "".join(pieces)
    base = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))["samples"]
    replay = json.loads(REPLAY_PATH.read_text(encoding="utf-8"))
    replay["expected"].extend([replay["expected"][-1]] * 2)
    samples = add_reasoning(eight_post_samples(base, messages), replay)
    summary = next(item for item in samples[1]["output"] if item.get("id") == "rs_p1_fixture")
    summary["summary"][0]["future_summary_property"] = [{"type": "tool_search_call"}]
    summary["future_reasoning_property"] = {"ignored": ["ciphertext is not an instruction"]}
    partial = next(item for item in samples[3]["output"] if item["type"] == "message")
    del partial["phase"]  # The native fallback must be preserved too.
    partial["content"].append({"type": "output_text", "text": " Bind/Lower follows."})

    def provider(handler, _request, ordinal):
        sample = samples[ordinal - 1]
        events = completed(ordinal, *sample["output"], end_turn=sample["end_turn"], full=True)
        for index in reversed(range(len(sample["output"]))):
            item = sample["output"][index]
            if item["type"] == "message":
                events[index + 1:index + 1] = text_events(item, index, fragments=pieces if ordinal == 8 else None)
        if pressure is not None and ordinal == 8:
            pressure.set()
        send_events(handler, events)

    def observed(direct):
        effects, native_inputs = [], []

        def tool(name, call, values):
            effects.append((name, call, values))
            return "fixture-evidence"

        with monkeypatch.context() as patch:
            posts, facts, notices = run_native(patch, provider, d1_call=tool, direct_fixture=direct,
                                               native_inputs=native_inputs, tls=tmp_path, observe_raw=True,
                                               flow_pressure=pressure)
        assert len(posts) == 8 and len(effects) == 7
        assert notices[-1].params["turn"]["status"] == "completed"
        completed_responses = [row for event, row in facts if event == "response.completed"]
        assert len(completed_responses) == 8
        if not direct:
            assert [row["request_ordinal"] for row in completed_responses] == list(range(1, 9))
        items = [notice.params["item"] for notice in notices if notice.method == "rawResponseItem/completed"
                 and notice.params["item"].get("id") in {item["id"] for item in messages.values()} | {partial["id"]}]
        assert len(items) == 3
        for item in items:
            metadata = item.pop("internal_chat_message_metadata_passthrough", {})
            if item["id"] == messages["progress"]["id"]:
                assert metadata["turn_id"] == "fixture-output-turn"
                assert metadata["content_item_kinds"] == ["unknown"] and "future_attribution" not in metadata
        deltas = [notice.params["delta"] for notice in notices if notice.method == "item/agentMessage/delta"
                  and notice.params["itemId"] == messages["final"]["id"]]
        assert "".join(deltas) == messages["final"]["content"][0]["text"]
        histories = [[item for item in request if item.get("role") == "assistant"] for request in native_inputs]
        progress = messages["progress"]["content"][0]
        assert histories[-1][0]["content"] == [{key: progress[key] for key in ("type", "text", "annotations", "logprobs")}]
        assert histories[-1][0]["phase"] == "commentary" and "phase" not in histories[-1][-1]
        if not direct:
            for ordinal, post in enumerate(posts, 1):
                assert_reasoning_replay(post["input"], replay, ordinal)
            assert not any("future_" in json.dumps(post) for post in posts)
        if pressure is not None:
            stats, = [row for event, row in facts if event == "app-server-jsonl-flow"]
            assert stats["decoded"]["item/agentMessage/delta"] > 4 * 64
            assert stats["incoming"]["merged"] > 0
            assert stats["terminal_taken"] == stats["incoming"]["terminal_enqueued"] == 1
            print("NATIVE_JSONL", json.dumps(stats, sort_keys=True))
        return items, histories, effects

    assert observed(True) == observed(False)


def test_native_text_only_without_phase_matches_reference(monkeypatch):
    message = json.loads(MESSAGES_PATH.read_text(encoding="utf-8"))["final"]
    del message["phase"]

    def provider(handler, _request, ordinal):
        events = completed(ordinal, message, end_turn=True, full=True)
        events[1:1] = text_events(message, 0)
        send_events(handler, events)

    def no_tools(*args):
        raise AssertionError("Text alone cannot dispatch an operation")

    for direct in (True, False):
        with monkeypatch.context() as patch:
            posts, _, notices = run_native(patch, provider, d1_call=no_tools, direct_fixture=direct, observe_raw=True)
        assert len(posts) == 1 and notices[-1].params["turn"]["status"] == "completed"
        recorded, = [notice.params["item"] for notice in notices if notice.method == "rawResponseItem/completed"
                     and notice.params["item"].get("id") == message["id"]]
        assert recorded["id"] == message["id"] and "phase" not in recorded
        assert recorded["content"][0]["text"] == message["content"][0]["text"]


def test_native_raw_decoder_rejects_malformed_attribution(monkeypatch):
    fields = json.loads(CALL_FIELDS_PATH.read_text(encoding="utf-8"))
    calls = [
        {**fields["public_call"], "id": f"fc_invalid_{index}", "call_id": f"invalid-{index}",
         "internal_chat_message_metadata_passthrough": metadata}
        for index, metadata in enumerate(fields["invalid_metadata"].values())
    ]
    final = {"type": "message", "role": "assistant", "id": "msg_decoder_probe",
             "content": [{"type": "output_text", "text": "Fixture completed."}]}

    def provider(handler, _request, index):
        assert index == 1
        send_events(handler, completed(index, *calls, final, end_turn=True, full=True))

    effects = []

    def tool(*call):
        effects.append(call)
        return "unexpected fixture effect"

    requests, _, notices = run_native(monkeypatch, provider, d1_call=tool, direct_fixture=True, observe_raw=True)
    assert not effects and len(requests) == 1
    assert notices[-1].params["turn"]["status"] == "completed"
    recorded = [notice.params["item"] for notice in notices if notice.method == "rawResponseItem/completed"]
    assert any(item.get("id") == final["id"] for item in recorded)
    assert all(item["type"] != "function_call" for item in recorded)


def test_native_d1_shared_corpus_through_scoped_relay(monkeypatch):
    samples = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))["samples"]
    effects = {}

    def invoke(name, call, values):
        assert call not in effects
        effects[call] = (name, values)
        return json.dumps({"verified_fixture_result": call})

    def provider(handler, request, index):
        assert len(request["input"]) >= 2 and request["parallel_tool_calls"] is False
        assert request["store"] is False and request["stream"] is True
        assert "tools" not in request
        namespace, = declared_tools(request)
        assert namespace["type"] == "namespace" and namespace["name"] == "functions"
        assert {tool["name"] for tool in namespace["tools"]} == {
            "pyxcybsim_read", "pyxcybsim_bind", "pyxcybsim_check", "pyxcybsim_run", "pyxcybsim_note",
        }
        sample = samples[index - 1]
        events = completed(index, *sample["output"], end_turn=sample["end_turn"], full=True)
        if index == 1:
            partial = {**sample["output"][0], "content": [], "status": "in_progress"}
            events[1:1] = [
                {"type": "response.output_item.added", "output_index": 0, "item": partial},
                {"type": "response.output_text.delta", "item_id": partial["id"], "output_index": 0,
                 "content_index": 0, "delta": "Checking the working copy."},
            ]
        send_events(handler, events)

    requests, facts, notices = run_native(monkeypatch, provider, d1_call=invoke)
    assert len(requests) == len(samples)
    assert notices[-1].params["turn"]["status"] == "completed"
    last_input = requests[-1]["input"]
    expected_calls = [item for sample in samples for item in sample["output"] if item["type"] == "function_call"]
    assert effects == {item["call_id"]: (item["name"], json.loads(item["arguments"])) for item in expected_calls}
    for item in last_input:
        if item["type"] == "function_call_output":
            assert json.loads(item["output"]) == {"verified_fixture_result": item["call_id"]}
    assert sum(item["type"] == "function_call_output" for item in last_input) == len(effects)
    assert [item["call_id"] for item in last_input if item["type"] == "function_call_output"] == [
        item["call_id"] for item in expected_calls
    ]
    wire = json.dumps(requests)
    assert all(value not in wire for value in ("synthetic-provider-call-envelope", "reasoning.encrypted_content",
                                              "<environment_context>", "internal_chat_message_metadata_passthrough"))
    assert [record["request_ordinal"] for name, record in facts if name == "response.completed"] == list(
        range(1, len(samples) + 1)
    )
    assert any(n.method == "item/agentMessage/delta" for n in notices)


def test_native_d1_replays_completed_ciphertext_through_verified_tls(monkeypatch, tmp_path):
    create_tls_fixture(tmp_path, Path(sys.prefix) / "Library" / "bin" / "openssl.exe")
    reasoning = json.loads(REPLAY_PATH.read_text(encoding="utf-8"))
    samples = add_reasoning(json.loads(CORPUS_PATH.read_text(encoding="utf-8"))["samples"], reasoning)
    field_corpus = json.loads(CALL_FIELDS_PATH.read_text(encoding="utf-8"))
    call = next(item for item in samples[1]["output"] if item["type"] == "function_call")
    call["internal_chat_message_metadata_passthrough"] = field_corpus["pinned_populated_metadata"]
    call.update(json.loads(EXTENSIONS_PATH.read_text(encoding="utf-8"))["suggestive"][-1])
    effects = {}

    def invoke(name, call, values):
        assert call not in effects
        effects[call] = (name, values)
        return json.dumps({"verified_fixture_result": call})

    def provider(handler, request, index):
        sample = samples[index - 1]
        events = completed(index, *sample["output"], end_turn=sample["end_turn"], full=True)
        if index == 2:
            events.insert(1, partial_reasoning(sample["output"][0], reasoning["partial_ciphertext"]))
        send_events(handler, events)

    requests, facts, notices = run_native(monkeypatch, provider, d1_call=invoke, tls=tmp_path)
    assert len(requests) == len(samples)
    assert notices[-1].params["turn"]["status"] == "completed"
    counts = [len(ids) for ids in reasoning["expected"]]
    for index, request in enumerate(requests, start=1):
        assert request["store"] is False and request["stream"] is True
        assert not {"previous_response_id", "conversation", "include", "tools"} & request.keys()
        assert_reasoning_replay(request["input"], reasoning, index)
        assert reasoning["partial_ciphertext"] not in json.dumps(request)
    assert len(effects) == 7
    for item in requests[-1]["input"]:
        if item["type"] == "function_call_output":
            assert json.loads(item["output"]) == {"verified_fixture_result": item["call_id"]}
    assert [data["replayed_reasoning_items"] for name, data in facts if name == "relay-body-approved"] == counts
    assert all("sha256" not in data for name, data in facts
               if name == "relay-body-approved" and data["replayed_reasoning_items"])
    assert len([data for name, data in facts if name == "relay-finished" and data["upstream_tls_verified"]]) == len(samples)
    assert "fixture-seal::" not in json.dumps(facts)


@pytest.mark.parametrize(("scenario", "rule"), [
    ("native-name", "content_tool_name"),
    ("native-custom", "content_tool_unsupported"),
    ("arguments", "content_tool_artifact"),
    ("duplicate-json", "content_tool_arguments"),
    ("scope", "content_tool_namespace"),
    ("async", "content_tool_async"),
    ("programmatic", "content_tool_caller"),
    ("status", "content_item_status"),
    ("invalid-id", "content_item_identity"),
    ("ciphertext-args", "content_tool_encrypted_arguments"),
    ("malformed-metadata", "content_tool_metadata_shape"),
    ("duplicate-call", "content_call_reuse"),
    ("duplicate-item", "content_item_reuse"),
    ("terminal-call-id", "stream_terminal_output"),
    ("opaque-continuity", "content_reasoning_opaque_continuity"),
    ("terminal", "stream_terminal_shape"),
    ("http-model", "stream_model_mismatch"),
    ("terminal-unicode", "stream_json"),
    ("terminal-depth", "stream_json"),
    ("terminal-authority", "stream_terminal_authority"),
])
def test_native_d1_blocks_provider_variants_before_dispatch(monkeypatch, scenario, rule):
    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    call = corpus["samples"][1]["output"][1]
    items = [{**call, "call_id": "valid-control"}]
    if scenario == "native-custom":
        items.append(corpus["standalone"][scenario])
    elif scenario == "opaque-continuity":
        items.insert(0, corpus["standalone"]["opaque-reasoning"])
    elif scenario == "duplicate-call":
        items.append({**items[0], "id": "fc_duplicate"})
    elif scenario == "duplicate-item":
        items.append({**items[0], "call_id": "duplicate-item"})
    elif scenario in corpus["call_mutations"]:
        items.append({**call, "id": "fc_invalid", "call_id": "invalid", **corpus["call_mutations"][scenario]})

    def provider(handler, _request, index):
        events = completed(index, *items, full=True)
        if scenario == "terminal-call-id":
            events[-1]["response"]["output"][0] = {**items[0], "call_id": "changed-call"}
        if scenario == "terminal":
            events[-1]["response"]["usage"]["input_tokens"] = True
        elif scenario == "terminal-unicode":
            events[-1]["response"]["fixture_extension"] = "\ud800"
        elif scenario == "terminal-depth":
            deep = None
            for _ in range(128):
                deep = [deep]
            events[-1]["response"]["fixture_extension"] = deep
        send_events(handler, events, http_model="alternate-fixture" if scenario == "http-model" else None)

    effects = []

    def unexpected(*call):
        effects.append(call)
        return "unexpected-tool-effect"

    requests, facts, notices = run_native(monkeypatch, provider, d1_call=unexpected,
                                          reject_terminal_scope=scenario == "terminal-authority")
    assert not effects
    assert len(requests) == 1 and notices[-1].params["turn"]["status"] == "failed"
    denial, = [info for name, info in facts if name == "d1-protocol-denied"]
    assert denial["direction"] == "provider_in" and denial["request_ordinal"] == 1
    assert denial["rule"] == f"siwc_d1_{rule}"
    assert denial["accepted_terminal"] is None and denial["terminal"] is None
    assert denial["upstream_write_started"] is True
    if scenario == "http-model":
        assert denial["rule"] == "siwc_d1_stream_model_mismatch" and denial["field_family"] == "headers"
    if scenario in ("terminal-unicode", "terminal-depth"):
        assert denial["rule"] == "siwc_d1_stream_json" and denial["tool_intent"] is True
    if scenario in ("terminal-authority", "opaque-continuity"):
        assert denial["provider_terminal"] == "response.completed" and denial["terminal"] is None
    if scenario in ("malformed-metadata", "native-name"):
        checks = [facts for name, facts in facts if name == "d1-function-item"]
        assert [(row["item_position"], row["decoded"], row["operation_validated"]) for row in checks] == [
            (0, True, True), (1, scenario == "native-name", False),
        ]
    assert not any(n.method in ("item/started", "item/completed")
                   and n.params["item"].get("type") in ("commandExecution", "dynamicToolCall")
                   for n in notices)
    assert "synthetic-private-value" not in json.dumps(facts)
    assert "alternate-fixture" not in json.dumps(facts)


def declared_tools(request):
    tools = list(request.get("tools", []))
    for item in request["input"]:
        if item.get("type") == "additional_tools":
            assert item.get("role") == "developer"
            tools.extend(item["tools"])
    return tools


def test_native_dynamic_scientific_call_roundtrip(monkeypatch):
    seen = []
    expected = "synthetic scientific result"

    def science(operation, thread, turn):
        seen.append((operation, bool(thread and turn)))
        return {"success": True, "contentItems": [{"type": "inputText", "text": expected}]}

    def provider(handler, request, index):
        if index == 1:
            tools = declared_tools(request)
            direct = any(tool.get("name") == "pyxcybsim_bind" for tool in tools)
            item = ({"type": "function_call", "name": "pyxcybsim_bind", "call_id": "d1-bind", "arguments": "{}"}
                    if direct else {"type": "custom_tool_call", "namespace": "functions", "name": "exec",
                                    "call_id": "d1-bind", "input": "text(await tools.pyxcybsim_bind({}));"})
        else:
            item = {"type": "message", "role": "assistant", "id": "d1-finished",
                    "content": [{"type": "output_text", "text": "Synthetic check complete."}]}
        send_events(handler, completed(index, item))

    requests, _facts, notices = run_native(monkeypatch, provider, scientific_call=science)
    assert notices[-1].params["turn"]["status"] == "completed"
    assert len(requests) == 2 and seen == [("bind", True)]
    assert any(expected in str(item.get("output", "")) for item in requests[-1]["input"])
    turn_id = notices[-1].params["turn"]["id"]
    for request in requests:
        metadata = request["client_metadata"]
        assert metadata["thread_id"] == notices[-1].params["threadId"]
        assert metadata["turn_id"] == metadata["root_turn_id"] == turn_id
    print("D1 v2 dynamic tool roundtrip", json.dumps({
        "input_roles": [item.get("role") for item in requests[0]["input"] if item.get("type") == "message"],
        "has_environment_context": any(part.get("text", "").startswith("<environment_context>")
                                       for item in requests[0]["input"] if item.get("role") == "user"
                                       for part in item["content"]),
        "history_prefix": requests[1]["input"][:len(requests[0]["input"])] == requests[0]["input"],
        "request_types": [sorted({item["type"] for item in request["input"]}) for request in requests],
        "client_metadata_keys": sorted(requests[0].get("client_metadata", {})),
    }))


@pytest.mark.parametrize("include_content_type", [True, False], ids=["sse-header", "missing-header"])
def test_native_preview_profile_and_tool_history(monkeypatch, include_content_type):
    def provider(handler, _request, index):
        if index == 1:
            commentary = {"type": "message", "role": "assistant", "phase": "commentary", "id": "progress",
                          "content": [{"type": "output_text", "text": "Checking the synthetic fixture."}]}
            command = {"cmd": "if ($env:ACCESS_TOKEN) { exit 9 }; Get-Content -LiteralPath sample.txt",
                       "login": False}
            item = {"type": "custom_tool_call", "namespace": "functions", "name": "exec",
                    "call_id": "synthetic-command",
                    "input": f"text(await tools.exec_command({json.dumps(command)}));"}
            send_events(handler, completed(index, commentary, item), include_content_type=include_content_type)
        else:
            item = {"type": "message", "role": "assistant", "id": "synthetic-summary", "phase": "final_answer",
                    "content": [{"type": "output_text", "text": "The synthetic check completed."}]}
            send_events(handler, completed(index, item), include_content_type=include_content_type)

    requests, facts, notices = run_native(monkeypatch, provider)
    assert notices[-1].params["turn"]["status"] == "completed"
    assert len(requests) == 2
    # Official SIWC preview limitations for HTTP. client_metadata and prompt_cache_key
    # are distinct from metadata and prompt_cache_retention.
    excluded = {"background", "conversation", "max_output_tokens", "max_tool_calls", "metadata", "moderation",
                "multi_agent", "previous_response_id", "prompt", "prompt_cache_retention", "safety_identifier",
                "temperature", "top_logprobs", "top_p", "truncation", "user"}
    for request in requests:
        assert request["model"] == MODEL and request["store"] is False and request["stream"] is True
        assert not excluded.intersection(request)
        messages = [item for item in request["input"] if item["type"] == "message"]
        assert all(item["role"] != "system" for item in messages)
        assert any(item["role"] == "developer" and GUIDE in json.dumps(item["content"]) for item in messages)
        assert any(item["role"] == "user" and REQUEST in json.dumps(item["content"]) for item in messages)
        tools = declared_tools(request)
        assert all(tool["type"] == "namespace" for tool in tools)
        assert all(child["type"] in {"custom", "function"} for tool in tools for child in tool["tools"])
        assert any(tool["name"] == "functions" and any(child["name"] == "exec" for child in tool["tools"])
                   for tool in tools)
    output = next(item for item in requests[1]["input"] if item["type"] == "custom_tool_call_output")
    assert output["call_id"] == "synthetic-command"
    assert any(block["type"] == "input_text" and MARKER in block["text"] for block in output["output"])
    assert [item.get("phase") for item in requests[1]["input"] if item.get("role") == "assistant"] == ["commentary"]
    assert any(n.method == "item/completed" and n.params["item"].get("type") == "commandExecution"
               and n.params["item"]["exitCode"] == 0 for n in notices)
    assert [data["model"] for name, data in facts if name == "response.completed"] == [MODEL, MODEL]
    assert [data["media_probe"] for name, data in facts if name == "relay-media-probe"] == (
        [] if include_content_type else ["sse", "sse"]
    )
    # Keep evidence structural. Values of client metadata, headers, instructions and IDs stay out of output.
    print("native synthetic success", json.dumps({
        "request_keys": sorted(requests[0]), "tool_namespaces": [tool["name"] for tool in declared_tools(requests[0])],
        "first_input_types": [item["type"] for item in requests[0]["input"]],
        "second_input_types": [item["type"] for item in requests[1]["input"]],
        "reasoning_keys": sorted(requests[0].get("reasoning", {})),
        "client_metadata_fields": len(requests[0]["client_metadata"]), "shell_result_seen": True}))


@pytest.mark.parametrize("rejection", ["field-http-400", "tool-sse-error"])
def test_native_turn_with_synthetic_provider_rejection(monkeypatch, rejection):
    # The fixture rejects a feature actually present in the request. This is
    # differential evidence about the reporting path, not a provider limitation.
    def provider(handler, request, index):
        has_exec = any(tool.get("name") == "functions" and any(t["name"] == "exec" for t in tool["tools"])
                       for tool in declared_tools(request))
        if ((rejection == "field-http-400" and "client_metadata" not in request)
                or (rejection == "tool-sse-error" and not has_exec)):
            send_events(handler, completed(index, {
                "type": "message", "role": "assistant", "id": "fixture-accepted",
                "content": [{"type": "output_text", "text": "No fixture restriction matched."}]}))
            return
        if rejection == "field-http-400":
            # The fixed runtime sends client_metadata. The SIWC preview does not
            # explicitly identify it as forbidden. Only this fixture rejects it.
            error = {"error": {"type": "invalid_request_error", "code": "unsupported_parameter",
                               "param": "client_metadata", "message": "Synthetic unsupported field"}}
            data = json.dumps(error).encode("ascii")
            handler.send_response(400)
            handler.send_header("Content-Type", "application/json")
            handler.send_header("Content-Length", str(len(data)))
            handler.end_headers()
            handler.wfile.write(data)
        else:
            send_events(handler, [{"type": "error", "code": "invalid_request_error",
                                   "param": "input[0].tools", "message": "Synthetic unsupported tool"}])

    requests, facts, notices = run_native(monkeypatch, provider)
    assert len(requests) == 1
    assert notices[-1].params["turn"]["status"] == "failed"
    assert not any(name == "response.completed" for name, _data in facts)
    assert not any(n.method == "item/completed" and n.params["item"].get("type") == "commandExecution"
                   for n in notices)
    if rejection == "field-http-400":
        assert "client_metadata" in requests[0]
        error_event, code, param, status = "responses-error", "unsupported_parameter", "client_metadata", 400
    else:
        assert any(tool["name"] == "functions" for tool in declared_tools(requests[0]))
        error_event, code, param, status = "error", "invalid_request_error", "input", 200
    http = [data for name, data in facts if name == "responses-http"]
    errors = [data for name, data in facts if name == error_event]
    assert len(http) == len(errors) == 1
    assert http[0]["status"] == status and errors[0]["code"] == code
    assert errors[0]["param"] == param
    assert errors[0]["request_ref"] == http[0]["request_ref"]
    print("native synthetic rejection", rejection, status, code, param,
          turn_error_facts(notices[-1].params["turn"]["error"]))

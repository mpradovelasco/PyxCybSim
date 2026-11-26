"""Compare the pinned Windows SIWC app-server's actual HTTP requests with a local provider."""
from contextlib import contextmanager
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import tomllib

import pytest

from core.llm.codex_agent import WorkspaceGrant, turn_error_facts
from gui.pyxcybsim_workbench.services import codex_responses
from gui.pyxcybsim_workbench.services.codex_local_runtime import InstalledSiwcRuntime, PROFILE, _D1PilotSession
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


def send_events(handler, events, *, include_content_type=True):
    data = "".join(
        f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events
    ).encode("utf-8")
    handler.send_response(200)
    if include_content_type:
        handler.send_header("Content-Type", "text/event-stream")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def completed(index, *items):
    response = {"id": f"fixture-{index}", "model": MODEL, "usage": {
        "input_tokens": 0, "input_tokens_details": None,
        "output_tokens": 0, "output_tokens_details": None, "total_tokens": 0,
    }}
    return [
        {"type": "response.created", "response": {"id": response["id"]}},
        *({"type": "response.output_item.done", "item": item} for item in items),
        {"type": "response.completed", "response": response},
    ]


def run_native(monkeypatch, provider, *, scientific_call=None):
    requests = []
    facts = []
    scopes = []
    headers = []

    def on_post(handler, body):
        request = json.loads(body)
        requests.append(request)
        headers.append((handler.path, handler.headers.get("Authorization") == "Bearer fixture-no-account",
                        handler.headers.get("x-openai-internal-codex-responses-lite")))
        provider(handler, request, len(requests))

    @contextmanager
    def authorized(thread, model):
        scopes.append((thread, model))
        yield

    with TemporaryDirectory(prefix="siwc-wire-") as directory, listener(on_post) as port:
        monkeypatch.setattr(codex_responses, "_official_connection", lambda: HTTPConnection("127.0.0.1", port))
        if scientific_call is not None:
            monkeypatch.setattr(InstalledSiwcRuntime, "session_type", _D1PilotSession)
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
            with (home / "config.toml").open("rb") as source:
                config = tomllib.load(source)
            assert config["windows"]["sandbox"] == "mxc"
            assert config["default_permissions"] == PROFILE
            assert config["permissions"][PROFILE]["network"]["enabled"] is False
            profile = config["model_providers"][config["model_provider"]]
            assert profile["wire_api"] == "responses"
            assert profile["supports_websockets"] is False and profile["requires_openai_auth"] is False
            thread = session.start_thread(instructions=GUIDE, model=MODEL)
            session.start_turn(REQUEST, model=MODEL)
            notices = list(session.turn_events(cancellation=Event(), timeout=35))
    assert headers == [("/v1/responses", True, "true")] * len(requests)
    # Each forwarded request is checked before connecting and again at write.
    assert scopes == [(thread, MODEL)] * (2 * len(requests))
    assert not root.exists()
    assert notices[-1].method == "turn/completed"
    return requests, facts, notices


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

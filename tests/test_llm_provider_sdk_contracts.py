"""Offline SDK wire and parsing evidence. Every call uses a mock transport."""

import json
from contextlib import contextmanager

import httpx
import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from core.llm.providers.base import IncompleteGeneration
from core.llm.providers.openai_provider import OpenAIProvider

pytestmark = pytest.mark.sandbox

BASE = "https://api.openai.com/v1"
MODEL = "gpt-6-luna"


class SyntheticRate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    unit: str
    rate: float


@contextmanager
def sdk(handler):
    openai = pytest.importorskip("openai")
    with openai.OpenAI(api_key="offline-synthetic-reference", base_url=BASE, max_retries=0,
            http_client=httpx.Client(transport=httpx.MockTransport(handler),
                                     trust_env=False, follow_redirects=False)) as client:
        yield client


def completed(content):
    return {
        "id": "resp_fixture", "object": "response", "created_at": 0,
        "status": "completed", "model": MODEL,
        "output": [{"id": "msg_fixture", "type": "message", "role": "assistant",
                    "status": "completed", "content": [content]}],
    }


def test_sdk_json_object_mode_wire_identity():
    calls = []
    content = {"type": "output_text", "text": '{"unit":"h^-1","rate":0.5}', "annotations": []}

    def handler(request):
        calls.append((request.method, str(request.url), json.loads(request.content)))
        return httpx.Response(200, json=completed(content))

    with sdk(handler) as client:
        response = client.responses.create(model=MODEL, input="Return a synthetic JSON object.",
            max_output_tokens=64, store=False, text={"format": {"type": "json_object"}})
    assert json.loads(response.output_text) == {"unit": "h^-1", "rate": 0.5}
    assert calls == [("POST", BASE + "/responses", {
        "model": MODEL, "input": "Return a synthetic JSON object.",
        "max_output_tokens": 64, "store": False, "text": {"format": {"type": "json_object"}},
    })]


@pytest.mark.parametrize("content, valid", [
    ('{"unit":"h^-1","rate":0.5}', True),
    ('{"unit":"h^-1"}', False),
    ('{"unit":"h^-1","rate":"0.5"}', False),
    ('{"unit":"h^-1","rate":', False),
    ('{"unit":"h^-1","rate":0.5,"extra":true}', False),
])
def test_sdk_strict_schema_serialization_and_local_postvalidation(content, valid):
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200, json=completed(
            {"type": "output_text", "text": content, "annotations": []}))

    with sdk(handler) as client:
        def parse():
            return client.responses.parse(model=MODEL, input="Use the synthetic schema.",
                max_output_tokens=64, store=False, text_format=SyntheticRate)

        if valid:
            assert parse().output_parsed == SyntheticRate(unit="h^-1", rate=0.5)
        else:
            with pytest.raises(ValidationError):
                parse()
    assert len(calls) == 1
    wire_format = calls[0]["text"]["format"]
    assert wire_format["type"] == "json_schema" and wire_format["strict"] is True
    assert wire_format["schema"]["additionalProperties"] is False
    assert set(wire_format["schema"]["required"]) == {"unit", "rate"}


def test_sdk_typed_refusal_is_not_parsed_as_data():
    with sdk(lambda _: httpx.Response(200, json=completed(
            {"type": "refusal", "refusal": "Synthetic refusal."}))) as client:
        response = client.responses.parse(model=MODEL, input="Use the synthetic schema.",
            max_output_tokens=64, store=False, text_format=SyntheticRate)
    assert response.output_parsed is None
    assert response.output_text == ""
    assert response.output[0].content[0].type == "refusal"


@pytest.mark.parametrize(("failure", "error"), [
    (400, "BadRequestError"),
    (401, "AuthenticationError"),
    (403, "PermissionDeniedError"),
    (404, "NotFoundError"),
    (429, "RateLimitError"),
    (503, "InternalServerError"),
    ("read-timeout", "APITimeoutError"),
])
def test_sdk_schema_rejection_and_transport_failures_send_once(failure, error):
    openai = pytest.importorskip("openai")
    attempts = []

    def handler(request):
        attempts.append(str(request.url))
        if failure == "read-timeout":
            raise httpx.ReadTimeout("offline timeout fixture", request=request)
        return httpx.Response(failure, json={"error": {"message": "offline rejection fixture"}})

    with sdk(handler) as client, pytest.raises(getattr(openai, error)):
        client.responses.parse(model=MODEL, input="Use the synthetic schema.",
            max_output_tokens=64, store=False, text_format=SyntheticRate)
    assert attempts == [BASE + "/responses"]


def test_adapter_reports_sdk_incomplete_and_keeps_schema_control_unwired():
    calls = []
    response = completed({"type": "output_text", "text": '{"rate":', "annotations": []})
    response.update(status="incomplete", incomplete_details={"reason": "max_output_tokens"},
        usage={"input_tokens": 42, "output_tokens": 16, "total_tokens": 58,
               "input_tokens_details": {"cached_tokens": 0},
               "output_tokens_details": {"reasoning_tokens": 8}})

    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200, json=response)

    with sdk(handler) as client, pytest.raises(IncompleteGeneration) as caught:
        OpenAIProvider(client=client).generate(model=MODEL, system="Synthetic fixture.",
            user="Return JSON.", max_output_tokens=16, temperature=None, top_p=None,
            stop_sequences=None, timeout_s=1)
    diagnostic = caught.value.diagnostic
    assert diagnostic.reason == "max_output_tokens" and diagnostic.usage.reasoning_tokens == 8
    assert len(calls) == 1
    assert calls[0]["max_output_tokens"] == 16 and calls[0]["store"] is False
    assert set(calls[0]).isdisjoint({"text", "tools", "reasoning"})

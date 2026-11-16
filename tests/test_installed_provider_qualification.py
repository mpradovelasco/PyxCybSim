"""Offline contract tests of qualification guards; never real-provider evidence."""
from __future__ import annotations

from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

pytestmark = pytest.mark.sandbox


@pytest.fixture
def harness():
    path = Path(__file__).resolve().parents[1] / "packaging" / "installed_provider_qualification.py"
    spec = importlib.util.spec_from_file_location("installed_provider_qualification", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Budget:
    def __init__(self, events):
        self.events = events

    def reserve(self, endpoint, raw, *, product, purpose):
        self.events.append(("reserve", endpoint, product, purpose))
        return "reserved"

    def complete(self, reservation, **data):
        self.events.append(("complete", reservation, data))


def generation(harness):
    return httpx.Request("POST", harness.API + "/responses", json={
        "model": harness.GENERATION_MODEL, "input": harness.QUESTION,
        "store": False, "max_output_tokens": 192, "reasoning": {"effort": "none"}})


def transport(harness, tmp_path, *, enabled=False):
    events = []
    guard = harness.CheckedTransport(Budget(events), product="D1", state_root=tmp_path,
                                     allow_billable=enabled)

    def original(_transport, request):
        assert guard.network_active
        assert events[0][0] == "reserve"
        events.append(("network",))
        return httpx.Response(200, json={"model": harness.GENERATION_MODEL,
            "service_tier": "default", "output": "private-response-not-retained",
            "usage": {"input_tokens": 42, "output_tokens": 3, "unapproved": "secret"}})

    guard.original = original
    return guard, events


def test_defaults_and_exact_body_fail_before_reservation(harness, tmp_path):
    guard, events = transport(harness, tmp_path)
    request = generation(harness)
    with pytest.raises(harness.QualificationError, match="final_request_preview_mismatch"):
        guard.send(None, request)
    with pytest.raises(harness.QualificationError, match="billable_execution_not_enabled"):
        with guard.operation(str(request.url), request.content, "synthetic"):
            guard.send(None, request)
    assert events == [] and guard.calls == []
    guard.allow_billable = True
    with pytest.raises(harness.QualificationError, match="final_request_preview_mismatch"):
        with guard.operation(str(request.url), request.content + b" ", "synthetic"):
            guard.send(None, request)
    assert events == []


def test_reservation_precedes_real_delegate_and_safe_usage(harness, tmp_path):
    guard, events = transport(harness, tmp_path, enabled=True)
    request = generation(harness)
    with guard.operation(str(request.url), request.content, "cloud-generation"):
        response = guard.send(None, request)
    assert response.status_code == 200
    assert [item[0] for item in events] == ["reserve", "network", "complete"]
    assert events[-1][2] == dict(status_code=200, usage={"input_tokens": 42, "output_tokens": 3}, tier="default")
    serialized = json.dumps(guard.calls)
    assert "private-response" not in serialized and "unapproved" not in serialized
    assert not guard.network_active
    # A second physical attempt cannot inherit the previous authorization.
    with pytest.raises(harness.QualificationError, match="final_request_preview_mismatch"):
        guard.send(None, request)
    assert len(guard.calls) == 1


def test_transport_error_retains_reservation_without_exception_body(harness, tmp_path):
    guard, events = transport(harness, tmp_path, enabled=True)
    def fail(_transport, request):
        events.append(("network",))
        raise OSError("credential-looking-private-exception")
    guard.original = fail
    request = generation(harness)
    with pytest.raises(OSError):
        with guard.operation(str(request.url), request.content, "cloud-generation"):
            guard.send(None, request)
    assert [item[0] for item in events] == ["reserve", "network", "complete"]
    assert events[-1][2] == {"error": "transport_exception_body_omitted"}
    assert "credential-looking" not in json.dumps(guard.calls)


@pytest.mark.parametrize("payload", [
    {"tools": [{"type": "web_search"}]}, {"store": True},
    {"max_output_tokens": 800}, {"reasoning": {"effort": "high"}},
])
def test_unapproved_generation_options_never_reserve(harness, tmp_path, payload):
    guard, events = transport(harness, tmp_path, enabled=True)
    data = json.loads(generation(harness).content)
    data.update(payload)
    request = httpx.Request("POST", harness.API + "/responses", json=data)
    with pytest.raises(harness.QualificationError, match="generation_not_bounded"):
        with guard.operation(str(request.url), request.content, "synthetic"):
            guard.send(None, request)
    assert events == []


def test_payload_secret_and_path_rejected_without_reservation(harness, tmp_path, monkeypatch):
    guard, events = transport(harness, tmp_path, enabled=True)
    for value, diagnostic in (("value-never-to-send", "credential_in_payload"),
                              (str(tmp_path), "path_in_payload")):
        monkeypatch.setenv("OPENAI_API_KEY", "value-never-to-send")
        data = json.loads(generation(harness).content)
        data["input"] += value
        request = httpx.Request("POST", harness.API + "/responses", json=data)
        with pytest.raises(harness.QualificationError, match=diagnostic):
            with guard.operation(str(request.url), request.content, "synthetic"):
                guard.send(None, request)
    assert events == []


def test_embedding_wire_is_derived_from_exact_preview(harness):
    cloud, hybrid = harness.profiles("http://127.0.0.1:11434", "nomic-embed-text:latest", "existing")
    for profile in (cloud, hybrid):
        data = dict(texts=[harness.EVIDENCE], prefix="", task_type=None)
        prepared = SimpleNamespace(preview=SimpleNamespace(
            routes=(profile.embedding,), serialized_messages=json.dumps(data)))
        endpoint, raw = harness.expected_request(prepared)
        body = json.loads(raw)
        assert body["input"] == [harness.EVIDENCE]
        assert body["model"] == profile.embedding.model.requested
        assert ("encoding_format" in body) == (profile is cloud)
        assert raw.startswith(b'{"input":' if profile is cloud else b'{"model":')
        assert endpoint.endswith("/v1/embeddings")
    data["texts"] = ["arbitrary repository content"]
    prepared.preview.serialized_messages = json.dumps(data)
    with pytest.raises(harness.QualificationError, match="embedding_not_synthetic"):
        harness.expected_request(prepared)


def test_locality_does_not_admit_public_or_credential_urls(harness):
    assert harness.local_endpoint("http://192.168.30.4:11434") == "http://192.168.30.4:11434"
    for value in ("http://8.8.8.8:11434", "http://public.example:11434",
                  "http://user:secret@127.0.0.1:11434", "http://127.0.0.1:11434?key=secret"):
        with pytest.raises(harness.QualificationError):
            harness.local_endpoint(value)


def test_account_listing_retains_only_selected_model_membership(harness):
    cloud, _hybrid = harness.profiles("http://127.0.0.1:11434", "nomic-embed-text:latest", "existing")
    prepared = object()
    class Service:
        def prepare_model_listing(self, profile_id):
            assert profile_id == "r4-cloud"
            return prepared
        def authorize(self, value, **consent):
            assert value is prepared and consent == dict(explicit_action=True, remote_egress_confirmed=True)
            return "authorized"
        def execute_model_listing(self, value, authorization):
            assert value is prepared and authorization == "authorized"
            return SimpleNamespace(models=(harness.GENERATION_MODEL, "private-model-inventory"),
                                   endpoint=harness.API + "/models", preview_hash="preview")
    class Transport:
        @contextmanager
        def operation(self, endpoint, raw, purpose, *, method):
            assert method == "GET" and raw == b"" and endpoint == harness.API + "/models"
            yield
    result = harness.account_check(SimpleNamespace(service=Service()), cloud, Transport())
    assert result["selected_models"] == {harness.GENERATION_MODEL: True, harness.EMBEDDING_MODEL: False}
    assert "private-model-inventory" not in json.dumps(result)


def test_safe_response_metadata_preserves_snapshot_and_bounded_usage(harness):
    assert harness.safe_model("gpt-6-luna-2026-11-09") == "gpt-6-luna-2026-11-09"
    assert harness.safe_model("text-embedding-3-small") == "text-embedding-3-small"
    for value in ("private-id", "gpt-6-luna-sk-secret", "gpt-6-luna\nheader", None):
        assert harness.safe_model(value) is None
    assert harness.safe_usage({"input_tokens": 43, "output_tokens": 5,
        "input_tokens_details": {"cached_tokens": 20, "private": "omitted"},
        "output_tokens_details": {"reasoning_tokens": 0}, "private": "omitted"}) == {
            "input_tokens": 43, "output_tokens": 5,
            "input_tokens_details": {"cached_tokens": 20}, "output_tokens_details": {"reasoning_tokens": 0}}
    assert harness.safe_usage({"input_tokens": True, "output_tokens": -1, "prompt_tokens": "42"}) is None


def test_sdk_absent_probe_reaches_serializer_without_sdk_dependent_effort(harness, tmp_path, monkeypatch):
    from core.llm import assistance
    from core.llm.providers import base

    versions = (("openai", None), ("groq", None), ("google-genai", None), ("httpx", "0.28.1"))
    monkeypatch.setattr(base, "installed_openai_version", lambda: None)
    monkeypatch.setattr(base, "installed_transport_versions", lambda: versions)
    monkeypatch.setattr(assistance, "installed_transport_versions", lambda: versions)
    attempts = []
    def reject_send(*args, **kwargs):
        attempts.append(True)
        raise AssertionError("SDK-absence inspection must not dispatch")
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", reject_send)
    cloud, hybrid = harness.profiles("http://127.0.0.1:11434", "nomic-embed-text:latest", "existing")
    native, _corpus = harness.make_native(tmp_path, cloud, hybrid)
    # Reproduce the installed-product failure: a request's explicit effort is
    # checked before serialization when the optional SDK evidence is missing.
    with pytest.raises(harness.AssistanceError, match="reasoning_effort_unavailable"):
        native.prepare(harness.request(native, cloud))
    assert harness.missing_sdk_preflight(native, cloud) == "message_serializer_unqualified; zero dispatch"
    assert attempts == []

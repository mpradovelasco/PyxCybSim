"""Provider fixture qualification; all sockets forbidden, SDK clients injected."""
from __future__ import annotations

from types import SimpleNamespace as NS
import socket
import pytest
import httpx
from core.llm.providers.openai_provider import OpenAIProvider
from core.llm.providers.groq_provider import GroqProvider
from core.llm.providers.gemini_provider import GeminiProvider
from core.llm.providers.local_http_provider import LocalHTTPConfig, LocalHTTPProvider

pytestmark = pytest.mark.sandbox


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*a, **k):
        raise AssertionError("unexpected socket")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


def params(**changes):
    return dict(model="fixture", system="system", user="user", max_output_tokens=20,
                temperature=None, top_p=None, stop_sequences=None, timeout_s=0.2, **changes)


def test_openai_parameters_usage_order_and_unsupported_stop():
    calls = []
    def create(**kw):
        calls.append(kw)
        return NS(output_text="answer", model="resolved", status="completed",
                  usage=NS(input_tokens=2, output_tokens=3))
    client = NS(responses=NS(create=create), embeddings=NS(create=lambda **kw:
                NS(model="fixture", data=[NS(index=1, embedding=[3,4]), NS(index=0, embedding=[1,2])])))
    provider = OpenAIProvider(client=client)
    response = provider.generate(**params())
    assert response.model == "resolved" and response.meta["input_tokens"] == 2
    assert calls[0]["timeout"] == .2 and calls[0]["store"] is False
    assert "temperature" not in calls[0] and "top_p" not in calls[0]
    assert provider.embed(model="fixture", texts=["one","two"], timeout_s=.2) == [[1,2],[3,4]]
    p = params()
    p["stop_sequences"] = ["stop"]
    with pytest.raises(ValueError, match="stop_sequences"):
        provider.generate(**p)
    assert len(calls) == 1
    with pytest.raises(ValueError):
        provider.embed(model="fixture", texts=["one"], timeout_s=.2, task_type="query")


def test_groq_timeout_null_omission_and_embedding_rejection():
    calls = []
    def create(**kw):
        calls.append(kw)
        return NS(model="resolved", choices=[NS(finish_reason="stop", message=NS(content="answer"))])
    provider = GroqProvider(client=NS(chat=NS(completions=NS(create=create))))
    result = provider.generate(**params())
    assert calls[0]["timeout"] == .2
    assert "stop" not in calls[0] and "temperature" not in calls[0]
    assert result.meta["cost"] is None
    with pytest.raises(NotImplementedError):
        provider.embed(model="m", texts=["t"], timeout_s=1)
    with pytest.raises(NotImplementedError):
        provider.default_embedding_model()


def test_gemini_current_sdk_shape_timeout_and_task():
    calls = []
    def generate(**kw):
        calls.append(kw)
        return NS(text="answer", candidates=[NS(finish_reason="STOP")], model_version="revision",
                  usage_metadata=NS(prompt_token_count=3, candidates_token_count=2))
    def embed(**kw):
        calls.append(kw)
        return NS(embeddings=[NS(values=[1,2]),NS(values=[3,4])])
    provider = GeminiProvider(client=NS(models=NS(generate_content=generate, embed_content=embed)))
    assert provider.generate(**params()).model == "revision"
    assert calls[0]["config"]["http_options"] == {"timeout":200,"retry_options":{"attempts":1}}
    assert calls[0]["config"]["automatic_function_calling"] == {"disable":True}
    assert "temperature" not in calls[0]["config"]
    assert provider.embed(model="fixture", texts=["a","b"], timeout_s=.2, task_type="RETRIEVAL_QUERY") == [[1,2],[3,4]]
    assert calls[1]["config"]["task_type"] == "RETRIEVAL_QUERY"
    with pytest.raises(ValueError):
        provider.embed(model="fixture", texts=["a"], timeout_s=1, task_type="invalid")


def test_current_google_config_validates_offline_without_legacy_sdk():
    types = pytest.importorskip("google.genai.types")
    cfg = types.GenerateContentConfig(http_options={"timeout":200, "retry_options":{"attempts":1}},
                                      automatic_function_calling={"disable":True})
    assert cfg.http_options.retry_options.attempts == 1
    assert types.EmbedContentConfig(task_type="RETRIEVAL_QUERY").task_type == "RETRIEVAL_QUERY"


def local(handler, **cfg):
    client = httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False)
    return LocalHTTPProvider(LocalHTTPConfig(base_url="http://127.0.0.1:8080/v1", **cfg), client=client)


def test_local_nulls_no_cleanup_no_discovery_and_close():
    calls = []
    def handler(request):
        import json
        calls.append((request.url, json.loads(request.content)))
        return httpx.Response(200,json={"choices":[{"message":{"content":"assistant\n<|im_end|> unchanged"}}]})
    provider = local(handler)
    assert provider.generate(**params()).text == "assistant\n<|im_end|> unchanged"
    assert str(calls[0][0]) == "http://127.0.0.1:8080/v1/chat/completions"
    assert "temperature" not in calls[0][1] and "stop" not in calls[0][1]
    with pytest.raises(ValueError, match="explicit"):
        provider.default_embedding_model()
    provider.close()
    assert provider._client.is_closed


@pytest.mark.parametrize("content, expected", [
    ("synthetic-partial-body", "incomplete_generation_response"),
    ({"unexpected": "shape"}, "provider_invalid_response"),
])
def test_local_length_preserves_attempts_without_publishing_or_retrying(tmp_path, content, expected):
    from core.llm import LLMClient, LLMConfig
    from core.llm.client import LLMExecutionError

    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={
            "choices": [{"message": {"content": content}, "finish_reason": "length"}],
            "usage": {"prompt_tokens": 12, "completion_tokens": 1},
        })

    provider = local(handler, endpoint_fallbacks=("completions",))
    cfg = LLMConfig(provider="local", model="fixture", cache_dir=tmp_path, max_retries=2)
    with LLMClient(cfg, provider=provider) as client:
        with pytest.raises(LLMExecutionError, match=expected) as caught:
            client.ask("q", max_output_tokens=1)
        error = caught.value
        assert calls == ["/v1/chat/completions"]
        assert error.meta["endpoint_attempts"] == ["chat"]
        assert not client.cache.path.exists()
        if expected == "incomplete_generation_response":
            assert error.incomplete.reason == "max_output_tokens"
            assert error.incomplete.usage.input_tokens == 12
            assert error.incomplete.usage.output_tokens == 1
            assert not error.incomplete.visible_text
            assert error.provenance.actual == error.provenance.attempted[0]
        else:
            assert error.provenance.actual is None


@pytest.mark.parametrize("status", [401,403,429,500,404,501])
def test_local_no_silent_fallback(status):
    calls = []
    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(status,json={"error":"synthetic"})
    provider = local(handler)
    with pytest.raises(httpx.HTTPStatusError):
        provider.generate(**params())
    assert len(calls) == 1


@pytest.mark.parametrize("status", [404,501])
def test_explicit_fallback_records_attempts(status):
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if len(calls) == 1:
            return httpx.Response(status)
        return httpx.Response(200,json={"choices":[{"text":"legacy"}]})
    provider = local(handler, endpoint_fallbacks=("completions",))
    result = provider.generate(**params())
    assert result.text == "legacy"
    assert result.meta["endpoint_attempts"] == ["chat","completions"]
    assert result.meta["actual_endpoint"] == "completions"


def test_responses_errors_not_swallowed_and_redirect_not_followed():
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(302, headers={"Location":"https://unapproved.example/"})
    provider = local(handler, use_responses=True, endpoint_fallbacks=("chat",))
    with pytest.raises(httpx.HTTPStatusError):
        provider.generate(**params())
    assert len(calls) == 1


@pytest.mark.parametrize("data", [
    {"data":[{"index":0,"embedding":[1,2]},{"index":0,"embedding":[3,4]}]},
    {"data":[{"index":0,"embedding":[1,2]}]},
    {"data":[{"index":0,"embedding":[1]},{"index":1,"embedding":[2,3]}]},
    {"data":[{"index":0,"embedding":["secret"]},{"index":1,"embedding":[2]}]},
    {"data":[{"index":1,"embedding":[1]},{"embedding":[2]}]},
    {"model":"other","data":[{"index":0,"embedding":[1]},{"index":1,"embedding":[2]}]},
])
def test_local_malformed_embeddings_rejected(data):
    provider = local(lambda request: httpx.Response(200,json=data))
    with pytest.raises((ValueError,TypeError)):
        provider.embed(model="fixture", texts=["a","b"], timeout_s=.2)


def test_local_embedding_order_and_unsupported():
    provider = local(lambda request: httpx.Response(200,json={"data":[
        {"index":1,"embedding":[3,4]},{"index":0,"embedding":[1,2]}]}))
    assert provider.embed(model="fixture", texts=["a","b"], timeout_s=.2) == [[1,2],[3,4]]
    with pytest.raises(NotImplementedError):
        local(lambda request: httpx.Response(501)).embed(model="m",texts=["a"],timeout_s=.2)


@pytest.mark.parametrize("base,path", [
    ("http://u:p@127.0.0.1", "/v1/embeddings"),
    ("https://example.test?key=secret", "/v1/embeddings"),
    ("http://example.test", "/v1/embeddings"),
    ("http://127.0.0.1", "//evil.test/embeddings"),
    ("http://127.0.0.1", "/../escape"),
    ("http://127.0.0.1", "/v1/embeddings?key=secret"),
])
def test_local_endpoint_scope_refused(base,path):
    with pytest.raises(ValueError):
        LocalHTTPConfig(base_url=base, embeddings_path=path)


def test_constructed_transports_disable_proxy_redirect_and_sdk_retries(monkeypatch):
    import sys
    seen = []
    class Client:
        def __init__(self, **kwargs):
            seen.append(kwargs)
    monkeypatch.setitem(sys.modules, "openai", NS(OpenAI=Client))
    monkeypatch.setitem(sys.modules, "groq", NS(Groq=Client))
    OpenAIProvider(api_key="synthetic")
    GroqProvider(api_key="synthetic")
    assert all(call["max_retries"] == 0 for call in seen)
    assert all(call["http_client"]._trust_env is False and call["http_client"].follow_redirects is False for call in seen)
    for call in seen:
        call["http_client"].close()


@pytest.mark.parametrize("code,expected,attempts", [
    ("insufficient_quota", "quota_exhausted", 1), ("rate_limit_exceeded", "rate_limit", 2)])
@pytest.mark.parametrize("fallback", [False, True])
def test_structured_http_error_controls_retry_and_provider_fallback(tmp_path, code, expected, attempts, fallback):
    from dataclasses import replace
    from core.llm.client import LLMClient, LLMExecutionError
    from test_llm_client import product_cfg, preview_for, ask_payload, auth
    from test_llm_profiles import profile, route
    second = replace(route(), runtime=replace(route().runtime, endpoint="http://127.0.0.1:9999"))
    config = product_cfg(tmp_path, profile(fallback_routes=(second,) if fallback else ()), max_retries=1)
    calls, constructed = [], []
    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(429, json={"error": {"code": code, "message": "Bearer synthetic-private-body"}})
    def factory(r):
        constructed.append(r)
        provider = local(handler)
        provider.route_identity = r
        return provider
    client = LLMClient(config, route_factory=factory)
    routes = (config.profile.generation, second) if fallback else (config.profile.generation,)
    preview = preview_for(config, ask_payload(config), routes=routes)
    with pytest.raises(LLMExecutionError) as caught:
        client.ask("question", preview=preview, authorization=auth(preview))
    error = caught.value
    assert error.code == expected
    assert len(calls) == attempts
    assert len(constructed) == (2 if fallback and attempts == 2 else 1)
    assert len(error.provenance.attempted) == attempts
    assert error.meta["endpoint_attempts"] == ["chat"] * attempts
    assert isinstance(error.__cause__, httpx.HTTPStatusError)
    assert error.__cause__.response.status_code == 429
    assert "synthetic-private-body" not in str(error) + repr(error.meta) + repr(error.provenance)
    client.close()


@pytest.mark.parametrize("terminal", ["http", "schema"])
def test_failed_endpoint_fallback_preserves_history_and_cause(tmp_path, terminal):
    from core.llm import LLMClient, LLMConfig
    from core.llm.client import LLMExecutionError
    from core.llm.providers.base import ProviderDiagnostic
    calls = []
    def handler(request):
        calls.append(request.url.path)
        return (httpx.Response(404) if request.url.path.endswith("responses") else
                httpx.Response(401, json={"error":"private"}) if terminal == "http" else httpx.Response(200, json={}))
    provider = local(handler, use_responses=True, endpoint_fallbacks=("chat",))
    client = LLMClient(LLMConfig(provider="local", model="fixture", cache_dir=tmp_path, max_retries=2), provider=provider)
    with pytest.raises(LLMExecutionError) as caught:
        client.ask("q")
    error = caught.value
    assert error.meta["endpoint_attempts"] == ["responses", "chat"]
    assert len(error.provenance.attempted) == 1 and error.provenance.actual is None
    assert error.code == ("authentication_or_permission" if terminal == "http" else "provider_invalid_response")
    assert isinstance(error.__cause__, httpx.HTTPStatusError if terminal == "http" else ProviderDiagnostic)
    assert len(calls) == 2 and not client.cache.path.exists()
    client.close()


def test_endpoint_history_accumulates_across_coordinator_retry(tmp_path):
    from core.llm import LLMClient, LLMConfig
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if request.url.path.endswith("responses"):
            return httpx.Response(404)
        if len(calls) == 2:
            return httpx.Response(503)
        return httpx.Response(200, json={"choices":[{"message":{"content":"answer"}}]})
    provider = local(handler, use_responses=True, endpoint_fallbacks=("chat",))
    config = LLMConfig(provider="local", model="fixture", cache_dir=tmp_path, max_retries=1, backoff_base_s=0)
    client = LLMClient(config, provider=provider)
    result = client.ask("q")
    assert result.meta["endpoint_attempts"] == ["responses", "chat", "responses", "chat"]
    assert result.meta["actual_endpoint"] == "chat"
    assert len(result.provenance.attempted) == 2
    hit = client.ask("q")
    assert hit.meta["origin_meta"]["endpoint_attempts"] == result.meta["endpoint_attempts"]
    assert hit.provenance.attempted == () and len(calls) == 4
    client.close()


@pytest.mark.parametrize("data", [
    {}, {"error":{"code":"bad","message":"private"}}, {"status":"completed"},
    {"status":"completed","output":{}}, {"status":"completed","output":[None]},
    {"status":"completed","output":[{"type":"tool_call","content":[]}]},
    {"status":"completed","output":[{"type":"message","role":"assistant","content":"bad"}]},
    {"status":"completed","output":[{"type":"message","role":"assistant","content":[{"type":"output_text","text":1}]}]},
    {"status":"completed","output":[{"type":"message","role":"assistant","content":[{"type":"unknown"}]}]},
])
def test_malformed_responses_never_succeed_fallback_or_cache(tmp_path, data):
    from core.llm import LLMClient, LLMConfig
    from core.llm.client import LLMExecutionError
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=data)
    provider = local(handler, use_responses=True, endpoint_fallbacks=("chat",))
    client = LLMClient(LLMConfig(provider="local", model="fixture", cache_dir=tmp_path), provider=provider)
    with pytest.raises(LLMExecutionError, match="provider_invalid_response") as caught:
        client.ask("q")
    assert caught.value.meta["endpoint_attempts"] == ["responses"]
    assert len(caught.value.provenance.attempted) == 1
    assert len(calls) == 1 and not client.cache.path.exists()
    client.close()


@pytest.mark.parametrize("content,text,condition", [
    ([{"type":"output_text","text":"answer"}], "answer", "text"),
    ([{"type":"refusal","refusal":"not available"}], "", "refusal"), ([], "", "empty")])
def test_responses_recognized_text_refusal_and_empty(content, text, condition):
    data = {"object":"response", "status":"completed", "output":[
        {"type":"message", "role":"assistant", "content":content}]}
    provider = local(lambda request: httpx.Response(200, json=data), use_responses=True)
    result = provider.generate(**params())
    assert result.text == text and result.meta["response_condition"] == condition
    provider.close()


def test_structured_error_reader_is_bounded_and_allowlisted():
    from core.llm.providers.base import structured_error_code
    error = RuntimeError("private")
    error.body = {"error":{"code":"insufficient_quota", "message":"private"}}
    assert structured_error_code(error) == "quota_exhausted"
    error.body = {"error":{"code":"private-unrecognized"}}
    assert structured_error_code(error) is None
    del error.body
    error.response = httpx.Response(429, content=b" " * 17000)
    assert structured_error_code(error) is None


@pytest.mark.parametrize("name,constructor", [("openai", OpenAIProvider), ("groq", GroqProvider), ("google", GeminiProvider)])
def test_sdk_constructor_configuration_error_has_safe_code(monkeypatch, name, constructor):
    import sys
    from core.llm.providers.base import ProviderDiagnostic
    def fail(**kwargs):
        if "http_client" in kwargs:
            kwargs["http_client"].close()
        raise ValueError("Bearer synthetic-private-error")
    fake = NS(OpenAI=fail, Groq=fail, genai=NS(Client=fail))
    monkeypatch.setitem(sys.modules, name, fake)
    with pytest.raises(ProviderDiagnostic, match="provider_configuration_invalid") as caught:
        constructor(api_key="synthetic")
    assert isinstance(caught.value.__cause__, ValueError)
    assert "private" not in str(caught.value)

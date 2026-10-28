"""Explicit model discovery: synthetic credentials, MockTransport, no sockets."""
import json
import socket
from dataclasses import replace
from types import SimpleNamespace

import httpx
import pytest
from test_llm_assistance import setup

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.cache import DiskCache
from core.llm.client import CancellationToken, LLMClient, LLMExecutionError
from core.llm.context import BudgetError, assess_budget
from core.llm.providers import base
from core.llm.providers.gemini_provider import GeminiProvider
from core.llm.providers.groq_provider import GroqProvider
from core.llm.providers.local_http_provider import LocalHTTPConfig, LocalHTTPProvider
from core.llm.providers.openai_provider import OpenAIProvider

pytestmark = pytest.mark.sandbox


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail('Unexpected real network')
    monkeypatch.setattr(socket.socket, 'connect', denied)
    monkeypatch.setattr(socket.socket, 'connect_ex', denied)


@pytest.mark.parametrize('provider', ['openai', 'groq', 'gemini', 'local', 'ollama'])
def test_actual_listing_adapter_serialization(provider):
    calls = []
    def respond(request):
        calls.append(request)
        data = ({'models': [{'name': 'models/fixture'}], 'nextPageToken': 'another-page'} if provider == 'gemini' else
                {'models': [{'name': 'fixture:latest'}]} if provider == 'ollama' else
                {'object': 'list', 'data': [{'id': 'fixture', 'object': 'model', 'created': 0, 'owned_by': 'synthetic'}]})
        return httpx.Response(200, json=data)
    http = httpx.Client(transport=httpx.MockTransport(respond), trust_env=False, follow_redirects=False)
    runtime = None
    if provider == 'openai':
        from openai import OpenAI
        adapter = OpenAIProvider(client=OpenAI(api_key='fixture', http_client=http, max_retries=0))
        endpoint = 'https://api.openai.com/v1/models'
    elif provider == 'groq':
        from groq import Groq
        adapter = GroqProvider(client=Groq(api_key='fixture', http_client=http, max_retries=0))
        endpoint = 'https://api.groq.com/openai/v1/models'
    elif provider == 'gemini':
        from google import genai
        adapter = GeminiProvider(client=genai.Client(api_key='fixture', vertexai=False,
            http_options={'api_version': 'v1beta', 'client_args': {'transport': httpx.MockTransport(respond),
                          'trust_env': False, 'follow_redirects': False}, 'retry_options': {'attempts': 1}}))
        endpoint = 'https://generativelanguage.googleapis.com/v1beta/models'
    else:
        adapter = LocalHTTPProvider(LocalHTTPConfig('http://127.0.0.1:8080/v1'), client=http)
        runtime = c.RuntimeIdentity(provider, None, 'http://127.0.0.1:8080/v1', c.Locality.LOCAL)
        endpoint = 'http://127.0.0.1:8080/' + ('api/tags' if provider == 'ollama' else 'v1/models')
    try:
        result = adapter.list_models(timeout_s=1, runtime=runtime)
        assert len(calls) == 1 and result.models
        assert str(calls[0].url).split('?')[0] == endpoint
        assert calls[0].method == 'GET' and calls[0].content == b''
        assert result.more_available is (provider == 'gemini')
    finally:
        adapter.close()
        http.close()


def test_listing_authorization_no_cache_no_fallback_no_context(tmp_path, monkeypatch):
    service, calls = setup(tmp_path, persistent=True)
    class Provider:
        def __init__(self, route):
            self.route_identity = route
        def list_models(self, **kwargs):
            calls.append(kwargs)
            return base.ModelList(('next-model',))
    service._route_factory = Provider
    monkeypatch.setattr(DiskCache, 'get', lambda *a: pytest.fail('Listing accessed cache'))
    before = service.state.export(c.StateOwner.USER)
    prepared = service.prepare_model_listing()
    payload = json.loads(prepared.preview.serialized_messages)
    assert set(payload) == {'operation', 'purpose', 'method', 'endpoint', 'cache'}
    assert not prepared.preview.context.items and not calls
    with pytest.raises(AssistanceError, match='authorization_rejected'):
        service.execute_model_listing(prepared, None)
    auth = service.authorize(prepared, explicit_action=True)
    result = service.execute_model_listing(prepared, auth)
    assert result.models == ('next-model',) and len(calls) == 1 and result.fetched_at
    assert service.state.export(c.StateOwner.USER) == before
    token = CancellationToken()
    token.cancel()
    with pytest.raises(LLMExecutionError, match='cancelled'):
        client = LLMClient(replace(service.config, profile=prepared.preview.request.profile), route_factory=Provider)
        client.list_models(preview=prepared.preview, authorization=auth, cancellation=token)
    assert len(calls) == 1
    with pytest.raises(LLMExecutionError, match='operation_mismatch'):
        client.ask('not listing', preview=prepared.preview, authorization=auth)
    service.config = replace(service.config, timeout_s=1)
    with pytest.raises(AssistanceError, match='stale_preparation'):
        service.execute_model_listing(prepared, auth)
    assert len(calls) == 1


def test_session_model_preserves_routes_state_and_invalidates_consent(tmp_path):
    service, calls = setup(tmp_path)
    before = service.state.export(c.StateOwner.USER)
    request = service.request('Question', request_id='q')
    original = service.prepare(request)
    changed = service.request('Question', request_id='q', model_id='next-model')
    assert changed.profile.generation.runtime == request.profile.generation.runtime
    assert changed.profile.embedding == request.profile.embedding
    assert changed.profile.fallback_routes == request.profile.fallback_routes
    prepared = service.prepare(changed)
    old = service.authorize(original, explicit_action=True)
    assert service.execute(prepared, old).result.status is c.CompletionStatus.FAILED
    assert not calls
    auth = service.authorize(prepared, explicit_action=True)
    assert service.execute(prepared, auth).result.status is c.CompletionStatus.COMPLETED
    assert calls[-1]['model'] == 'next-model'
    assert service.state.export(c.StateOwner.USER) == before


def test_explicit_unknown_attempt_auto_never_overrides_known_fallback(tmp_path):
    service, _ = setup(tmp_path)
    route = service.request('Q', request_id='q').profile.generation
    smaller = replace(route, runtime=replace(route.runtime, endpoint='http://127.0.0.1:9090'))
    caps = (*base.effective_capabilities(route, service.config), *base.effective_capabilities(smaller, service.config))
    policy = c.BudgetPolicy(expanded_selection=True, output_mode='auto', allow_unverified_capacity=True)
    assessment = assess_budget('s', 'u', caps, policy=policy, ceiling=8192)
    assert assessment.effective_output_tokens == 800 and not assessment.capacity_complete
    assert all(row.context_window is None for row in assessment.routes)
    declaration = c.CapacityDeclaration(c.contract_hash(smaller), caps[1].endpoint, caps[1].api_flavor, 100)
    with pytest.raises(BudgetError):
        assess_budget('s', 'u', caps, policy=replace(policy, declarations=(declaration,)), ceiling=800)


@pytest.mark.parametrize('values', [['bad\nmodel'], ['sk-syntheticsecret123456'], ['x' * 257], ['x'] * 1001,
    ['models/../../other'], ['https://other.invalid/model']])
def test_untrusted_listing_bounded(values):
    with pytest.raises(base.ProviderDiagnostic):
        base.model_list(values)


def test_gemini_never_iterates_more_pages():
    class Page:
        page = [SimpleNamespace(name='models/fixture')]
        config = {'page_token': 'next'}
        def __iter__(self):
            pytest.fail('Automatic pagination')
    adapter = GeminiProvider(client=SimpleNamespace(models=SimpleNamespace(list=lambda **k: Page())))
    assert adapter.list_models(timeout_s=1).more_available

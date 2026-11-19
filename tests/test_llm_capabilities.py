"""RDX-2 offline evidence/transport tests; never real-provider qualification."""
import json
import socket
from dataclasses import replace
from types import SimpleNamespace as NS

import httpx
import pytest

from core.llm import contracts as c
from core.llm.config import LLMConfig
from core.llm.providers import base
from core.llm.providers.openai_provider import OpenAIProvider

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("llm_evidence_date")]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("unexpected network")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


def luna():
    return c.RouteIdentity(c.Operation.GENERATION,
        c.ProviderIdentity("openai", "l1-1", "responses"),
        c.RuntimeIdentity("openai", None, "https://api.openai.com/v1", c.Locality.REMOTE,
                          "official service", remote_tls_verified=True),
        c.ModelIdentity("gpt-6-luna"), base.capabilities("openai"))


def params(**changes):
    return dict(model="gpt-6-luna", system="system", user="question",
        max_output_tokens=800, temperature=None, top_p=None, stop_sequences=None,
        timeout_s=1) | changes


def test_supported_evidence_is_exact_stable_and_unqualified():
    first = base.effective_capabilities(luna())[0]
    assert first == base.effective_capabilities(luna())[0]
    assert first.identity == base.effective_capabilities(luna())[0].identity
    assert first.adapter_effort is first.documented_effort is first.route_effort is c.Support.SUPPORTED
    assert first.qualification is c.Support.UNKNOWN
    assert first.evidence.effort_values == ("none", "low", "medium", "high", "xhigh", "max")
    assert first.evidence.sdk_version == base.installed_openai_version()
    assert first.evidence.context_window == 1_050_000
    assert first.evidence.output_limit == 128_000


def test_saved_openai_api_runtime_is_evidenced_with_original_identity():
    original = luna()
    saved = replace(original, runtime=replace(original.runtime, runtime="openai-api"))
    item, = base.effective_capabilities(saved)
    assert item.route_effort is c.Support.SUPPORTED and item.qualification is c.Support.UNKNOWN
    assert item.evidence.route == saved and item.identity != base.effective_capabilities(original)[0].identity
    assert item.evidence.historically_accepted_efforts == ("none", "low")
    assert item.evidence.effort_values == base.LUNA_EFFORTS and item.evidence.default_effort == "medium"
    for other in (
        replace(saved, provider=replace(saved.provider, version="1")),
        replace(saved, provider=replace(saved.provider, api_flavor="chat/completions")),
        replace(saved, runtime=replace(saved.runtime, runtime="OpenAI-API")),
        replace(saved, runtime=replace(saved.runtime, version="1")),
        replace(saved, runtime=replace(saved.runtime, endpoint="https://proxy.invalid/v1")),
        replace(saved, runtime=replace(saved.runtime, remote_tls_verified=False)),
        replace(saved, model=c.ModelIdentity("gpt-6-luna", revision="unknown")),
    ):
        result, = base.effective_capabilities(other)
        assert result.route_effort is c.Support.UNKNOWN and result.evidence is None


@pytest.mark.parametrize("sdk", [None, "unreviewed"])
def test_openai_api_sdk_absent_or_unreviewed_is_not_selectable(monkeypatch, sdk):
    monkeypatch.setattr(base, "installed_openai_version", lambda: sdk)
    route = luna()
    saved = replace(route, runtime=replace(route.runtime, runtime="openai-api"))
    result, = base.effective_capabilities(saved)
    assert result.documented_effort is c.Support.SUPPORTED and result.route_effort is c.Support.UNKNOWN
    assert result.reason == "sdk_serialization_not_verified"
    assert base.explicit_effort_options((result,)) == ()


@pytest.mark.parametrize("settings", [{"temperature": .4}, {"top_p": .7}, {"temperature": 0, "top_p": 1}])
def test_default_medium_sampling_conflict_and_explicit_none(settings):
    route = luna()
    sampling = dict(temperature=None, top_p=None) | settings
    for effort in (None, "low", "medium", "high", "xhigh", "max"):
        with pytest.raises(base.GenerationParameterError, match="reasoning_effort_sampling_conflict"):
            base.assess_generation_parameters((route,), LLMConfig(), reasoning_effort=effort,
                stop_sequences=None, **sampling)
    effort, evidence = base.assess_generation_parameters((route,), LLMConfig(), reasoning_effort="none",
        stop_sequences=None, **sampling)
    assert effort == "none" and base.explicit_effort_options(evidence, **sampling) == ("none",)


@pytest.mark.parametrize("change", ["model", "resolved", "revision", "adapter_version",
    "flavor", "endpoint", "runtime", "runtime_version", "operation", "sdk", "expired"])
def test_mismatch_never_promotes_support(change, monkeypatch):
    route = luna()
    if change == "model":
        route = replace(route, model=c.ModelIdentity("gpt-6-other"))
    elif change == "resolved":
        route = replace(route, model=replace(route.model, resolved="gpt-6-other"))
    elif change == "revision":
        route = replace(route, model=replace(route.model, revision="unreviewed"))
    elif change == "adapter_version":
        route = replace(route, provider=replace(route.provider, version="unreviewed"))
    elif change == "flavor":
        route = replace(route, provider=replace(route.provider, api_flavor="chat/completions"))
    elif change == "endpoint":
        route = replace(route, runtime=replace(route.runtime, endpoint="https://proxy.invalid/v1"))
    elif change == "runtime":
        route = replace(route, runtime=replace(route.runtime, runtime="proxy"))
    elif change == "runtime_version":
        route = replace(route, runtime=replace(route.runtime, version="unreviewed"))
    elif change == "operation":
        route = replace(route, operation=c.Operation.EMBEDDING)
    elif change == "sdk":
        monkeypatch.setattr(base, "installed_openai_version", lambda: "future")
    else:
        monkeypatch.setattr(base, "EVIDENCE_REVIEW_UNTIL", "2000-01-01")
    result = base.effective_capabilities(route)[0]
    assert result.route_effort is c.Support.UNKNOWN and result.evidence is None


@pytest.mark.parametrize("adapter", ["local", "groq", "gemini", "missing"])
def test_adapter_and_model_support_are_distinct(adapter):
    route = replace(luna(), provider=c.ProviderIdentity(adapter, "l1-1", "responses"))
    result = base.effective_capabilities(route)[0]
    expected = c.Support.UNKNOWN if adapter == "missing" else c.Support.UNSUPPORTED
    assert result.adapter_effort is result.route_effort is expected
    assert result.documented_effort is c.Support.UNKNOWN
    assert result.evidence is None


def test_profile_declaration_can_only_restrict():
    route = replace(luna(), capabilities=c.ProviderCapabilities())
    assert base.effective_capabilities(route)[0].route_effort is c.Support.UNKNOWN
    route = replace(route, capabilities=replace(route.capabilities, generation=c.Support.UNSUPPORTED))
    assert base.effective_capabilities(route)[0].route_effort is c.Support.UNSUPPORTED


@pytest.mark.parametrize("field", ["adapter_version", "runtime_case", "runtime_version", "flavor_case"])
def test_installed_transport_legacy_metadata_aliases_have_separate_evidence_identity(field):
    original = luna()
    route = original
    if field == "adapter_version":
        route = replace(route, provider=replace(route.provider, version="1"))
    elif field == "runtime_case":
        route = replace(route, runtime=replace(route.runtime, runtime="OpenAI"))
    elif field == "runtime_version":
        route = replace(route, runtime=replace(route.runtime, version="1"))
    else:
        route = replace(route, provider=replace(route.provider, api_flavor="Responses"))
    assessment = base.effective_capabilities(route)[0]
    assert assessment.route_effort is c.Support.SUPPORTED
    assert assessment.api_flavor == "responses" and assessment.qualification is c.Support.UNKNOWN
    assert assessment.evidence.route == route
    assert assessment.identity != base.effective_capabilities(original)[0].identity


def test_sdk_feature_evidence_failure_does_not_promote_model_or_route(monkeypatch):
    monkeypatch.setattr(base, "openai_serialization_compatible", lambda version: False)
    assessment = base.effective_capabilities(luna())[0]
    assert assessment.route_effort is c.Support.UNKNOWN and assessment.evidence is None
    assert assessment.reason == "sdk_serialization_not_verified"


def test_uninstalled_sdk_version_cannot_reuse_current_serialization_evidence():
    assert base.openai_serialization_compatible(base.installed_openai_version())
    assert not base.openai_serialization_compatible("not-installed")


@pytest.mark.parametrize("effort", [None, *base.LUNA_EFFORTS])
def test_installed_sdk_serialization_matches_exact_official_mapping(effort):
    from openai import OpenAI
    calls = []
    def handler(request):
        calls.append((str(request.url), json.loads(request.content)))
        return httpx.Response(200, json=dict(id="fixture", object="response", created_at=0,
            model="gpt-6-luna", status="completed", output=[dict(type="message", id="m",
                role="assistant", status="completed", content=[dict(type="output_text",
                    text="answer", annotations=[])])], usage=dict(input_tokens=2, output_tokens=3,
                        total_tokens=5, input_tokens_details=dict(cached_tokens=0),
                        output_tokens_details=dict(reasoning_tokens=1))))
    with OpenAI(api_key="offline-fixture", base_url="https://api.openai.com/v1", max_retries=0,
                http_client=httpx.Client(transport=httpx.MockTransport(handler), trust_env=False)) as sdk:
        answer = OpenAIProvider(client=sdk).generate(**params(reasoning_effort=effort))
    assert answer.text == "answer" and len(calls) == 1
    endpoint, body = calls[0]
    assert endpoint == "https://api.openai.com/v1/responses"
    assert body["store"] is False and body["max_output_tokens"] == 800
    assert ("reasoning" not in body) if effort is None else body["reasoning"] == {"effort": effort}
    assert "temperature" not in body and "top_p" not in body


@pytest.mark.parametrize("effort,model,temperature,top_p", [
    ("minimal", "gpt-6-luna", None, None), ("high", "gpt-6-other", None, None),
    ("high", "gpt-6-luna", .5, None), ("high", "gpt-6-luna", None, .5),
    ("", "gpt-6-luna", None, None)])
def test_invalid_effort_or_sampling_never_reaches_sdk(effort, model, temperature, top_p):
    provider = OpenAIProvider(client=NS())
    with pytest.raises(ValueError):
        provider.generate(**params(reasoning_effort=effort, model=model, temperature=temperature, top_p=top_p))


@pytest.mark.parametrize("adapter", ["local", "groq", "gemini"])
def test_unsupported_adapters_reject_before_io(adapter):
    from core.llm.providers.gemini_provider import GeminiProvider
    from core.llm.providers.groq_provider import GroqProvider
    from core.llm.providers.local_http_provider import LocalHTTPConfig, LocalHTTPProvider
    provider = ({"gemini": GeminiProvider, "groq": GroqProvider}[adapter](client=NS())
                if adapter != "local" else LocalHTTPProvider(
                    LocalHTTPConfig(base_url="http://127.0.0.1:8080"), client=NS()))
    with pytest.raises(ValueError, match="unsupported_by_adapter"):
        provider.generate(**params(reasoning_effort="none"))


def test_fallback_and_actual_endpoint_flavors_are_assessed():
    primary = luna()
    fallback = replace(primary, runtime=replace(primary.runtime, runtime="another-runtime"))
    with pytest.raises(ValueError, match="reasoning_effort_unavailable"):
        base.assess_generation_parameters((primary, fallback), LLMConfig(),
            reasoning_effort="high", temperature=None, top_p=None, stop_sequences=None)
    local = replace(primary, provider=c.ProviderIdentity("local", "1", "declared-label"),
                    runtime=replace(primary.runtime, endpoint="http://127.0.0.1:8080/v1"))
    results = base.effective_capabilities(local, LLMConfig(local_use_responses=True,
        local_endpoint_fallbacks=("chat", "completions")))
    assert tuple(a.api_flavor for a in results) == ("responses", "chat", "completions")
    assert tuple(a.endpoint for a in results) == tuple("http://127.0.0.1:8080/v1/" + p
        for p in ("responses", "chat/completions", "completions"))


def test_shared_normalization_preview_execution_and_freshness(tmp_path):
    from test_llm_assistance import setup

    from core.llm.assistance import AssistanceError
    service, calls = setup(tmp_path)
    route = luna()
    profile = c.ResolvedProfile("luna", "1", c.ProfileKind.CLOUD, route, None, allow_remote_egress=True)
    service.state.put(profile)
    user = service.state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    service.state.save(c.StateOwner.USER, user)
    request = service.request("Question", request_id="effort", profile_id="luna", reasoning_effort=" HIGH ")
    prepared = service.prepare(request)
    assert prepared.preview.request.reasoning_effort == "high"
    assert json.loads(prepared.preview.serialized_messages)["parameters"]["reasoning_effort"] == "high"
    assert service.prepare(request) == prepared and not calls
    auth = service.authorize(prepared, explicit_action=True, remote_egress_confirmed=True)
    result = service.execute(prepared, auth)
    assert result.result.status is c.CompletionStatus.COMPLETED and calls[0]["reasoning_effort"] == "high"
    changed = service.prepare(replace(request, reasoning_effort="none"))
    assert not c.authorization_policy(changed.preview, auth).allowed
    assert changed.preview.config_hash != prepared.preview.config_hash
    with pytest.raises(AssistanceError):
        service.prepare(replace(request, reasoning_effort="minimal"))


@pytest.mark.parametrize("rejected", ["primary", "fallback"])
def test_execution_preflight_rejection_preserves_terminal_contract(tmp_path, monkeypatch, rejected):
    from test_llm_client import Fake, ask_payload, auth, bound, preview_for, product_cfg
    from test_llm_profiles import profile

    from core.llm.client import CancellationToken, LLMClient, LLMExecutionError

    selected = profile()
    incompatible = replace(selected.generation, capabilities=replace(
        selected.generation.capabilities, parameter_constraints=("temperature:unsupported",)))
    selected = (replace(selected, generation=incompatible) if rejected == "primary" else
                replace(selected, fallback_routes=(incompatible,)))
    config = product_cfg(tmp_path, selected, max_retries=3)
    fake = Fake()
    client = LLMClient(config, provider=bound(fake, config))
    payload = ask_payload(config)
    payload["parameters"]["temperature"] = .4
    preview = preview_for(config, payload, routes=(selected.generation, *selected.fallback_routes))

    def denied(*args, **kwargs):
        raise AssertionError("unexpected cache or provider access")

    monkeypatch.setattr(client, "_new_cache", denied)
    monkeypatch.setattr(client, "_provider", denied)
    with pytest.raises(LLMExecutionError, match="authorization_rejected"):
        client.ask("question", temperature=.4, preview=preview)
    token = CancellationToken()
    token.cancel()
    with pytest.raises(LLMExecutionError, match="^cancelled$"):
        client.ask("question", temperature=.4, preview=preview, authorization=auth(preview), cancellation=token)
    with pytest.raises(LLMExecutionError, match="^invalid_request_or_response$") as caught:
        client.ask("question", temperature=.4, preview=preview, authorization=auth(preview))
    error = caught.value
    assert isinstance(error.__cause__, base.GenerationParameterError)
    assert error.meta["parameter_diagnostic"] == "unsupported_model_parameter:temperature"
    assert error.meta["capability_identity"] == base.effective_capabilities(incompatible, config)[0].identity
    assert error.meta["terminal_code"] == error.code
    assert error.meta["attempt_count"] == 0 and error.meta["attempt_seconds"] == 0.0
    assert error.meta["lookup_seconds"] == 0.0 and error.meta["endpoint_attempts"] == []
    assert error.provenance == c.RouteProvenance() and not fake.calls


def test_preflight_does_not_convert_caller_or_programming_errors(tmp_path, monkeypatch):
    from test_llm_client import Fake, cfg

    from core.llm import client as module

    fake = Fake()
    client = module.LLMClient(cfg(tmp_path, use_cache=False), provider=fake)
    with pytest.raises(ValueError, match="invalid_reasoning_effort"):
        client.ask("question", reasoning_effort="minimal")
    with pytest.raises(TypeError, match="user prompt"):
        client.ask(None)

    def bug(*args, **kwargs):
        raise ValueError("programming defect fixture")

    monkeypatch.setattr(module, "assess_generation_parameters", bug)
    with pytest.raises(ValueError, match="programming defect fixture"):
        client.ask("question")
    assert not fake.calls


def test_legacy_cache_binds_normalized_effort_and_evidence(tmp_path, monkeypatch):
    from test_llm_client import Fake

    from core.llm.client import LLMClient

    fake = Fake()
    config = LLMConfig(provider="openai", model="gpt-6-luna", cache_dir=tmp_path)
    client = LLMClient(config, route_factory=lambda route: fake)
    first = client.ask("question", reasoning_effort=" HIGH ")
    assert not first.cached and fake.calls[-1]["reasoning_effort"] == "high"
    assert client.ask("question", reasoning_effort="high").cached
    assert not client.ask("question", reasoning_effort="none").cached
    assert not client.ask("question").cached
    assert "reasoning_effort" not in fake.calls[-1]
    monkeypatch.setattr(base, "EVIDENCE_REVIEW_UNTIL", "2026-12-18")
    assert not client.ask("question", reasoning_effort="high").cached
    assert len(fake.calls) == 4


def test_changed_evidence_invalidates_prepared_execution(tmp_path, monkeypatch):
    from test_llm_assistance import setup

    service, calls = setup(tmp_path)
    selected = c.ResolvedProfile("luna", "1", c.ProfileKind.CLOUD, luna(), None, allow_remote_egress=True)
    service.state.put(selected)
    user = service.state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    service.state.save(c.StateOwner.USER, user)
    prepared = service.prepare(service.request("Question", request_id="evidence-change",
                                               profile_id="luna", reasoning_effort="high"))
    authorization = service.authorize(prepared, explicit_action=True, remote_egress_confirmed=True)
    monkeypatch.setattr(base, "EVIDENCE_REVIEW_UNTIL", "2026-12-18")
    outcome = service.execute(prepared, authorization)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.diagnostics == ("stale_preparation",)
    assert not calls


@pytest.mark.parametrize("visible", ["", "partial visible prose", "x" * 5000, "Bearer synthetic-sensitive-value"])
def test_incomplete_is_bounded_terminal_not_success_or_cache(tmp_path, visible):
    from core.llm.client import LLMClient, LLMExecutionError

    calls = []
    def create(**kwargs):
        calls.append(kwargs)
        return NS(status="incomplete", output_text=visible, model="gpt-6-luna",
            incomplete_details=NS(reason="max_output_tokens"),
            output=[NS(type="reasoning", text="hidden reasoning must never appear")],
            usage=NS(input_tokens=10, output_tokens=800, output_tokens_details=NS(reasoning_tokens=700)))
    provider = OpenAIProvider(client=NS(responses=NS(create=create)))
    client = LLMClient(LLMConfig(model="gpt-6-luna", cache_dir=tmp_path, max_retries=3), provider=provider)
    with pytest.raises(LLMExecutionError, match="^incomplete_generation_response$") as caught:
        client.ask("question")
    error = caught.value
    assert error.meta["attempt_count"] == 1 and len(calls) == 1
    assert error.incomplete.reason == "max_output_tokens"
    assert error.incomplete.usage.output_tokens == 800 and error.incomplete.usage.reasoning_tokens == 700
    assert error.incomplete.visible_text == ("" if visible.startswith("Bearer") else visible[:4096])
    assert "hidden reasoning" not in repr(error.incomplete)
    assert not client.cache.path.exists()

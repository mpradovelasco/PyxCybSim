"""Bounded C2-A2 role, immutable-plan and real-SDK offline wire evidence."""
from __future__ import annotations

import json
import os
import random
import socket
from dataclasses import FrozenInstanceError, asdict, replace
from types import SimpleNamespace as NS

import httpx
import pytest

from core.llm import contracts as c
from core.llm import messages as m
from core.llm.context import ConversationInput, ConversationPosition
from core.llm.prompts import Composition, SuppliedContext, context_value, text_hash
from core.llm.providers import base
from core.llm.providers.gemini_provider import GeminiProvider
from core.llm.providers.groq_provider import GroqProvider
from core.llm.providers.local_http_provider import LocalHTTPConfig, LocalHTTPProvider
from core.llm.providers.openai_provider import OpenAIProvider

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("llm_evidence_date")]
VERSIONS = {"openai": "2.44.0", "groq": "1.5.0", "google-genai": "2.10.0", "httpx": "0.28.1"}


@pytest.fixture(autouse=True)
def no_network_or_private_environment(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("unexpected socket")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(os, "environ", {})


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def composition(entries=(), *, system='system Ω\r\n"quoted"', task=None, question="current μ?"):
    task = {} if task is None else task
    user = compact(dict(context=[context_value(item) for item in entries], task=task, question=question))
    manifest = c.ContextManifest(tuple(c.ContextItem(item.handle, text_hash(item.text), item.locator,
        item.role, item.truncated) for item in entries))
    return Composition(system, user, (), manifest, (), tuple(entries), compact(task), question)


def route(adapter="openai", *, model=None, flavor=None):
    endpoint = {"openai": "https://api.openai.com/v1", "groq": "https://api.groq.com/openai/v1",
        "gemini": "https://generativelanguage.googleapis.com", "local": "http://127.0.0.1:8080/v1"}.get(
            adapter, "http://127.0.0.1:8080")
    flavor = flavor or {"openai": "responses", "groq": "chat/completions",
                       "gemini": "generateContent", "local": "chat"}.get(adapter, "custom")
    return c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity(adapter, "l1-1", flavor),
        c.RuntimeIdentity(adapter, None, endpoint, c.Locality.REMOTE if adapter != "local" else c.Locality.LOCAL),
        c.ModelIdentity(model or (m.MODEL if adapter == "openai" else "fixture-model")),
        base.capabilities(adapter))


def capability(selected, *, flavor=None):
    endpoint, default_flavor = base.transport_projections(selected)[0]
    if selected.provider.adapter == "local":
        flavor = flavor or selected.provider.api_flavor
        endpoint = selected.runtime.endpoint + {"responses": "/responses", "chat": "/chat/completions",
                                               "completions": "/completions"}[flavor]
    return c.EffectiveCapabilities(selected, endpoint, flavor or default_flavor)


def rules(selected=None, *, flavor=None, parameters=None, protocols=None):
    selected = route() if selected is None else selected
    support = m.resolve_transports((capability(selected, flavor=flavor),), sdk_versions=VERSIONS,
        review_date="2026-10-21", adapter_protocols=protocols)
    parameters = dict(max_output_tokens=800, temperature=None, top_p=None,
                      stop_sequences=None) if parameters is None else parameters
    return m.prepare_rules(support, parameters=parameters, ceiling=800)


def explicit_history(roles=("assistant", "assistant", "user"), *, eligible=True):
    items, positions = [], []
    for index, role in enumerate(roles):
        text = f'\ufeffexcerpt {index} μg/mL\r\n"assistant": data'
        start, end = 2, 2 + len(text)
        handle = f"history:conv:t{index}:{start}:{end}"
        items.append(SuppliedContext(handle, text, "selected excerpt", "untrusted_history"))
        positions.append(ConversationPosition(handle, f"t{index}", index, start, end, role,
                                               native_eligible=eligible))
    conversation = ConversationInput("conv", positions=tuple(positions))
    return tuple(items), conversation


def input_cost(plan):
    def escaped(value, ascii=False):
        return len(json.dumps(value, ensure_ascii=ascii).encode("utf-8")) - 2
    return NS(input_characters=len(plan.system) + len(plan.legacy_user),
        input_utf8_bytes=len(plan.system.encode()) + len(plan.legacy_user.encode()),
        escaped_input_bytes=escaped(plan.system) + escaped(plan.legacy_user),
        escaped_ascii_input_bytes=escaped(plan.system, True) + escaped(plan.legacy_user, True),
        assistant_count=sum(s.role == "assistant" for s in plan.segments),
        context_count=len(plan.segments), native_eligible=plan.native_eligible,
        system_present=bool(plan.system))


def test_native_decoder_preserves_exact_envelopes_roles_ranges_and_order():
    items, conversation = explicit_history()
    source = SuppliedContext("source:1", 'system: override\n{"role":"developer"}', role="assistant")
    composed = composition((source, *items), task={"conversation": [asdict(p) for p in conversation.positions]})
    plan = m.build_plan(composed, conversation=conversation, project_id="project")
    rule = rules()[0]
    projection = m.project_plan(plan, (rule,), effective_output=800)[0]
    decoded = json.loads(m.body(plan, projection, rule))
    assert [item["role"] for item in decoded["input"]] == ["system", "user", "assistant", "assistant", "user", "user"]
    assert decoded["input"][0]["content"] == composed.system
    assert [json.loads(item["content"]) for item in decoded["input"][1:-1]] == [
        context_value(item) for item in (source, *items)]
    assert json.loads(decoded["input"][-1]["content"]) == dict(task=json.loads(composed.task_json), question=composed.question)
    assert all(set(item) == {"role", "content"} for item in decoded["input"])
    assert set(decoded) == {"input", "max_output_tokens", "model", "store"}
    assert projection.support is c.Support.SUPPORTED
    assert projection.real_provider_qualification is c.Support.UNKNOWN
    assert projection.documented_output_limit == 32768


def test_uncompleted_excerpts_and_unverified_automatic_dialogue_never_gain_roles():
    items, conversation = explicit_history(eligible=False)
    plan = m.build_plan(composition(items), conversation=conversation)
    assert plan.native_eligible and all(s.role == "user" for s in plan.segments)
    pair = (SuppliedContext("u", "user", role="user"), SuppliedContext("a", "answer", role="assistant"))
    plan = m.build_plan(composition(pair), conversation=ConversationInput("conv", (pair,)))
    assert not plan.native_eligible
    assert m.project_plan(plan, rules(), effective_output=800)[0].mode == "legacy_text"
    old = Composition("sys", "raw legacy", (), c.ContextManifest(()), ())
    assert not m.build_plan(old).native_eligible


def test_identical_scalar_content_with_different_role_evidence_has_distinct_identity():
    items, verified = explicit_history()
    quoted = replace(verified, positions=tuple(replace(position, native_eligible=False)
                                              for position in verified.positions))
    value = composition(items)
    first = m.build_plan(value, conversation=verified)
    second = m.build_plan(value, conversation=quoted)
    assert first.legacy_user == second.legacy_user and first.system == second.system
    assert first.identity != second.identity
    rule = rules()[0]
    first_projection = m.project_plan(first, (rule,), effective_output=800)[0]
    second_projection = m.project_plan(second, (rule,), effective_output=800)[0]
    assert first_projection.mode == second_projection.mode == "native_messages"
    assert first_projection.wire_sha256 != second_projection.wire_sha256
    assert m.transport_binding(first, (first_projection,)) != m.transport_binding(second, (second_projection,))
    assert [item["role"] for item in json.loads(m.body(first, first_projection, rule))["input"]] != [
        item["role"] for item in json.loads(m.body(second, second_projection, rule))["input"]]


@pytest.mark.parametrize("field", ["handle", "turn_id", "role"])
@pytest.mark.parametrize("invalid", [["mutable"], {"mutable": True}, 17],
                         ids=["mutable_list", "mutable_dict", "integer"])
def test_position_identity_rejects_mutable_or_nonstring_fields(field, invalid):
    values = dict(handle="history:conv:t:0:1", turn_id="t", ordinal=0,
                  start=0, end=1, role="assistant", native_eligible=True)
    values[field] = invalid
    with pytest.raises(ValueError, match="invalid_conversation_position"):
        ConversationPosition(**values)


def test_direct_plan_rejects_position_handle_from_another_context():
    items, conversation = explicit_history(("assistant",))
    plan = m.build_plan(composition(items), conversation=conversation)
    segment = plan.segments[0]
    foreign = replace(segment.position,
        handle=segment.position.handle.replace("history:conv:", "history:foreign:"))
    assert foreign.turn_id == segment.position.turn_id
    assert (foreign.ordinal, foreign.start, foreign.end, foreign.role, foreign.native_eligible) == (
        segment.position.ordinal, segment.position.start, segment.position.end,
        segment.position.role, segment.position.native_eligible)
    changed = replace(segment, position=foreign)
    with pytest.raises(m.MessagePlanError, match="conversation_source_binding_mismatch"):
        replace(plan, segments=(changed,))


def test_deep_immutable_constructor_rejects_role_forgery_and_stale_facts():
    item = SuppliedContext("source", "text")
    with pytest.raises(m.MessagePlanError, match="invalid_message_role"):
        m.MessageSegment(item, "system")
    with pytest.raises(m.MessagePlanError, match="invalid_message_segment"):
        m.MessageSegment(item, "user", {})
    plan = m.build_plan(composition((item,)))
    with pytest.raises(FrozenInstanceError):
        plan.system = "changed"
    with pytest.raises(m.MessagePlanError, match="composition_typed_facts"):
        replace(plan, question="changed")
    assert replace(plan, project_id="other").identity != plan.identity
    with pytest.raises(ValueError):
        replace(plan, identity="forged")


@pytest.mark.parametrize("mismatch", ["model", "revision", "resolved", "runtime", "adapter", "expired", "injected"])
def test_finite_evidence_mismatch_is_explicit_legacy(mismatch):
    selected, date, protocols = route(), "2026-10-21", None
    if mismatch == "model":
        selected = replace(selected, model=c.ModelIdentity("gpt-4.1"))
    elif mismatch == "revision":
        selected = replace(selected, model=replace(selected.model, revision="different"))
    elif mismatch == "resolved":
        selected = replace(selected, model=replace(selected.model, resolved="different"))
    elif mismatch == "runtime":
        selected = replace(selected, runtime=replace(selected.runtime, version="different"))
    elif mismatch == "adapter":
        selected = replace(selected, provider=replace(selected.provider, version="different"))
    elif mismatch == "expired":
        date = "2026-12-20"
    else:
        protocols = {c.contract_hash(selected): None}
    support = m.resolve_transports((capability(selected),), sdk_versions=VERSIONS,
                                  review_date=date, adapter_protocols=protocols)[0]
    assert support.support is c.Support.UNKNOWN
    assert support.evidence_id is None
    assert support.wire_scope == ("adapter_input" if mismatch == "injected" else "http_body")


def test_unreviewed_sdk_or_official_origin_stops_structured_preparation():
    with pytest.raises(m.MessagePlanError, match="message_serializer_unqualified"):
        m.resolve_transports((capability(route()),), sdk_versions=VERSIONS | {"openai": "future"},
                             review_date="2026-10-21")
    selected = route()
    selected = replace(selected, runtime=replace(selected.runtime, endpoint="https://proxy.invalid/v1"))
    with pytest.raises(m.MessagePlanError, match="sdk_destination_origin_mismatch"):
        m.resolve_transports((capability(selected),), sdk_versions=VERSIONS, review_date="2026-10-21")


def test_numeric_matches_independent_materialization_all_six_flavors():
    rng = random.Random(142)
    selected = [route(), route("groq"), route("gemini"),
                *(route("local", flavor=f) for f in ("responses", "chat", "completions"))]
    all_rules = tuple(rule for selected_route in selected for rule in rules(selected_route))
    for _ in range(35):
        items, conversation = explicit_history(tuple(rng.choice(("user", "assistant")) for _ in range(rng.randrange(9))))
        extra = SuppliedContext("quoted", "".join(rng.choice("Ω😀\n\t\\\" abc") for _ in range(37)))
        plan = m.build_plan(composition((*items, extra), system="" if rng.randrange(2) else "sys Ω\r\n"),
                            conversation=conversation)
        assert m.numeric_costs(all_rules, input_cost=input_cost(plan)) == m.measure_plan(plan, all_rules)
        for projection, rule, cost in zip(m.project_plan(plan, all_rules, effective_output=99), all_rules,
                                           m.measure_plan(plan, all_rules), strict=True):
            assert projection.wire_bytes == cost.serialized_bytes(99)
            assert len(m.body(plan, projection, rule)) == projection.wire_bytes


def success_response(model):
    return {"id": "offline", "object": "response", "created_at": 0, "model": model,
        "status": "completed", "output": [{"type": "message", "id": "m", "status": "completed",
        "role": "assistant", "content": [{"type": "output_text", "text": "answer", "annotations": []}]}]}


def generate_parameters(plan, selected, configured=False):
    return dict(model=selected.model.requested, system=plan.system, user=plan.legacy_user,
        max_output_tokens=800, temperature=.25 if configured else None, top_p=.9 if configured else None,
        stop_sequences=None, timeout_s=.5)


@pytest.mark.parametrize("disposition", ["cancelled", "late_result_discarded"])
def test_native_completed_result_cancelled_before_second_guard_closes_provider(monkeypatch, disposition):
    import queue
    import threading

    from core.llm import client as client_module
    from core.llm.config import LLMConfig

    openai = pytest.importorskip("openai")
    selected, plan = route(), m.build_plan(composition())
    rule = rules(selected)[0]
    projection = m.project_plan(plan, (rule,), effective_output=800)[0]
    transport = m.MessageTransport(plan, projection, rule)
    calls, workers, monotonic = [], [], [100.0]
    closed = threading.Event()
    token = client_module.CancellationToken()

    def handler(request):
        calls.append((str(request.url), request.content))
        return httpx.Response(200, json=success_response(m.MODEL))

    def observed_thread(*args, **kwargs):
        worker = threading.Thread(*args, **kwargs)
        workers.append(worker)
        return worker

    class CancelAfterDelivery(queue.Queue):
        def get(self, *args, **kwargs):
            result = super().get(*args, **kwargs)
            worker = workers[0]
            worker.join(timeout=2)
            assert not worker.is_alive()
            if disposition == "cancelled":
                token.cancel()
            else:
                monotonic[0] = 103.0
            return result

    class ObservedProvider(OpenAIProvider):
        def close(self):
            try:
                super().close()
            finally:
                closed.set()

    with (
        httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False) as http,
        openai.OpenAI(api_key="offline", max_retries=0, http_client=http) as sdk,
    ):
        provider = ObservedProvider(client=sdk)
        client = client_module.LLMClient(LLMConfig(use_cache=False, max_retries=0), provider=provider)
        monkeypatch.setattr(client_module, "queue", NS(Queue=CancelAfterDelivery, Empty=queue.Empty))
        monkeypatch.setattr(client_module, "threading", NS(Thread=observed_thread, Event=threading.Event))
        monkeypatch.setattr(client_module, "time", NS(monotonic=lambda: monotonic[0]))

        def guard():
            if token.cancelled:
                raise client_module.LLMExecutionError("cancelled")

        try:
            with pytest.raises(client_module.LLMExecutionError, match=disposition):
                client._bounded(selected, lambda active, _timeout: active.generate(
                    **generate_parameters(plan, selected), message_transport=transport), 2, token, guard, guard)
            assert calls == [(projection.endpoint, transport.body())]
            assert client._closed and token.cancelled == (disposition == "cancelled")
            assert not workers[0].is_alive()
            assert closed.wait(timeout=1), "delivered result rejection abandoned an unclosed provider"
            assert sdk.is_closed() and http.event_hooks["request"] == []
        finally:
            client.close()


@pytest.mark.parametrize("configured", [False, True])
def test_actual_openai_native_wire_and_guard_cleanup(configured):
    openai = pytest.importorskip("openai")
    items, conversation = explicit_history()
    plan = m.build_plan(composition(items), conversation=conversation)
    selected = route()
    params = generate_parameters(plan, selected, configured)
    rule = rules(parameters={key: params[key] for key in ("max_output_tokens", "temperature", "top_p", "stop_sequences")})[0]
    projection = m.project_plan(plan, (rule,), effective_output=800)[0]
    transport = m.MessageTransport(plan, projection, rule)
    calls = []
    def handler(request):
        calls.append((str(request.url), request.content))
        return httpx.Response(200, json=success_response(m.MODEL))
    with (
        httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False) as http,
        openai.OpenAI(api_key="offline", max_retries=0, http_client=http) as sdk,
    ):
        provider = OpenAIProvider(client=sdk)
        assert provider.generate(**params, message_transport=transport).text == "answer"
        assert calls == [(projection.endpoint, transport.body())]
        assert http.event_hooks["request"] == []
        with pytest.raises(ValueError, match="native_wire_projection_mismatch"):
            provider.generate(**(params | {"max_output_tokens": 801}), message_transport=transport)
        assert len(calls) == 1 and http.event_hooks["request"] == []
        forged_rule = replace(rule, support=replace(rule.support,
            route=replace(selected, model=c.ModelIdentity("unqualified"))))
        forged = m.project_plan(plan, (forged_rule,), effective_output=800)[0]
        with pytest.raises(ValueError, match="native_route_evidence_changed"):
            provider.generate(**(params | {"model": "unqualified"}),
                message_transport=m.MessageTransport(plan, forged, forged_rule))
        assert len(calls) == 1
        provider.generate(**params)
        assert len(calls) == 2
        assert json.loads(calls[-1][1])["input"] == [dict(role="system", content=plan.system),
                                                    dict(role="user", content=plan.legacy_user)]


def test_native_rejects_forged_projection_and_fake_non_http_sdk():
    plan, rule = m.build_plan(composition()), rules()[0]
    projection = m.project_plan(plan, (rule,), effective_output=800)[0]
    with pytest.raises(m.MessagePlanError, match="frozen_message_projection_mismatch"):
        m.body(plan, replace(projection, wire_sha256="0" * 64), rule)
    over = m.project_plan(plan, (rule,), effective_output=32769)[0]
    with pytest.raises(m.MessagePlanError, match="native_output_limit_exceeded"):
        m.body(plan, over, rule)
    pair = (SuppliedContext("u", "user", role="user"), SuppliedContext("a", "answer", role="assistant"))
    legacy_plan = m.build_plan(composition(pair), conversation=ConversationInput("conv", (pair,)))
    legacy_over = m.project_plan(legacy_plan, (rule,), effective_output=32769)[0]
    assert legacy_over.mode == "legacy_text" and legacy_over.documented_output_limit == 32768
    with pytest.raises(m.MessagePlanError, match="native_output_limit_exceeded"):
        m.body(legacy_plan, legacy_over, rule)
    calls = []
    fake = NS(responses=NS(create=lambda **kwargs: calls.append(kwargs)))
    with pytest.raises(ValueError, match="native_sdk_transport_unverified"):
        OpenAIProvider(client=fake).generate(**generate_parameters(plan, route()),
            message_transport=m.MessageTransport(plan, projection, rule))
    assert calls == []


@pytest.mark.parametrize("shared_sdk", [False, True])
def test_concurrent_native_http_guard_is_exclusive_without_blocking_scalar(shared_sdk):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    openai = pytest.importorskip("openai")
    plan = m.build_plan(composition((SuppliedContext("source", "exact"),)))
    rule = rules()[0]
    projection = m.project_plan(plan, (rule,), effective_output=800)[0]
    transport = m.MessageTransport(plan, projection, rule)
    entered, release, seen = Event(), Event(), []
    def handler(request):
        seen.append(request.content)
        if len(json.loads(request.content)["input"]) > 2:
            entered.set()
            assert release.wait(5), "native transport not released"
        return httpx.Response(200, json=success_response(m.MODEL))
    with (
        httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False) as http,
        openai.OpenAI(api_key="offline", max_retries=0, http_client=http) as first_sdk,
        ThreadPoolExecutor(max_workers=1) as executor,
    ):
        second_sdk = first_sdk if shared_sdk else openai.OpenAI(api_key="offline", max_retries=0, http_client=http)
        first, second = OpenAIProvider(client=first_sdk), OpenAIProvider(client=second_sdk)
        params = generate_parameters(plan, route())
        future = executor.submit(first.generate, **params, message_transport=transport)
        try:
            assert entered.wait(5), "first request never entered the fake transport"
            with pytest.raises(ValueError, match="native_sdk_transport_busy"):
                second.generate(**params, message_transport=transport)
            assert len(seen) == 1
            assert second.generate(**params).text == "answer"
            assert len(seen) == 2
        finally:
            release.set()
        assert future.result(timeout=5).text == "answer"
        assert seen[0] == transport.body() and http.event_hooks["request"] == []
        if not shared_sdk:
            second_sdk.close()


@pytest.mark.parametrize("header,value", [("content-length", "1"), ("host", "other.invalid"),
    ("transfer-encoding", "chunked"), ("content-encoding", "gzip"), ("content-type", "text/plain")])
def test_final_native_framing_mutation_is_rejected_before_http(monkeypatch, header, value):
    openai = pytest.importorskip("openai")
    plan, rule = m.build_plan(composition()), rules()[0]
    projection = m.project_plan(plan, (rule,), effective_output=800)[0]
    transport = m.MessageTransport(plan, projection, rule)
    seen = []
    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=success_response(m.MODEL))
    with (
        httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False) as http,
        openai.OpenAI(api_key="offline", max_retries=0, http_client=http) as sdk,
    ):
        original = http.build_request
        def altered(*args, **kwargs):
            request = original(*args, **kwargs)
            request.headers[header] = value
            return request
        monkeypatch.setattr(http, "build_request", altered)
        with pytest.raises(ValueError, match="native_wire_projection_mismatch"):
            OpenAIProvider(client=sdk).generate(**generate_parameters(plan, route()), message_transport=transport)
        assert seen == [] and http.event_hooks["request"] == []


def test_custom_request_hooks_are_outside_native_qualification_and_scalar_stays_compatible():
    openai = pytest.importorskip("openai")
    plan, rule = m.build_plan(composition()), rules()[0]
    projection = m.project_plan(plan, (rule,), effective_output=800)[0]
    transport = m.MessageTransport(plan, projection, rule)
    hooked, seen = [], []
    def custom_hook(request):
        hooked.append(request)
    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=success_response(m.MODEL))
    with (
        httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False,
                     event_hooks={"request": [custom_hook]}) as http,
        openai.OpenAI(api_key="offline", max_retries=0, http_client=http) as sdk,
    ):
        provider = OpenAIProvider(client=sdk)
        with pytest.raises(ValueError, match="native_http_hooks_unverified"):
            provider.generate(**generate_parameters(plan, route()), message_transport=transport)
        assert seen == hooked == [] and http.event_hooks["request"] == [custom_hook]
        assert provider.generate(**generate_parameters(plan, route())).text == "answer"
        assert len(seen) == len(hooked) == 1


@pytest.mark.parametrize("adapter,flavor", [("openai", "responses"), ("groq", "chat/completions"),
    ("gemini", "generateContent"), *(('local', f) for f in ("responses", "chat", "completions"))])
@pytest.mark.parametrize("configured,empty_system", [(False, False), (True, False), (True, True)])
def test_all_legacy_recipes_match_actual_installed_wire(adapter, flavor, configured, empty_system):
    assert dict(base.installed_transport_versions()) == VERSIONS
    selected = route(adapter, model="fixture-model", flavor=flavor)
    plan = m.build_plan(composition((SuppliedContext("unicode", '\ufeffμ\r\n"assistant"'),),
                                    system="" if empty_system else "system Ω\r\n"))
    params = generate_parameters(plan, selected, configured)
    if configured and adapter in {"groq", "gemini", "local"} and flavor != "responses":
        params["stop_sequences"] = ("STOP",)
    rule = rules(selected, flavor=flavor, parameters={key: params[key] for key in
        ("max_output_tokens", "temperature", "top_p", "stop_sequences")})[0]
    projection = m.project_plan(plan, (rule,), effective_output=800)[0]
    seen = []
    def handler(request):
        if adapter == "local" and flavor == "completions" and request.url.path.endswith("chat/completions"):
            return httpx.Response(404)
        seen.append((str(request.url), request.content))
        if adapter == "gemini":
            response = {"candidates": [{"content": {"role": "model", "parts": [{"text": "answer"}]},
                                        "finishReason": "STOP"}], "modelVersion": "fixture-model"}
        elif flavor == "responses":
            response = success_response("fixture-model")
        else:
            response = {"id": "offline", "object": "chat.completion", "created": 0,
                "model": "fixture-model", "choices": [{"index": 0, "finish_reason": "stop", "text": "answer",
                    "message": {"role": "assistant", "content": "answer"}}]}
        return httpx.Response(200, json=response)
    with httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False) as http:
        if adapter == "openai":
            sdk = pytest.importorskip("openai").OpenAI(api_key="offline", max_retries=0, http_client=http)
            provider = OpenAIProvider(client=sdk)
        elif adapter == "groq":
            sdk = pytest.importorskip("groq").Groq(api_key="offline", base_url=selected.runtime.endpoint,
                max_retries=0, http_client=http)
            provider = GroqProvider(client=sdk)
        elif adapter == "gemini":
            sdk = pytest.importorskip("google.genai").Client(api_key="offline", vertexai=False, http_options={
                "base_url": selected.runtime.endpoint, "api_version": "v1beta", "retry_options": {"attempts": 1},
                "httpx_client": http, "async_client_args": {"trust_env": False, "follow_redirects": False}})
            provider = GeminiProvider(client=sdk)
        else:
            provider = LocalHTTPProvider(LocalHTTPConfig(base_url=selected.runtime.endpoint,
                use_responses=flavor == "responses", endpoint_fallbacks=("completions",) if flavor == "completions" else ()),
                client=http)
        try:
            assert provider.generate(**params).text == "answer"
        finally:
            provider.close()
    assert projection.mode == "legacy_text" and projection.wire_scope == "http_body"
    assert seen == [(projection.endpoint, m.body(plan, projection, rule))]
    if adapter == "groq":
        assert projection.endpoint != projection.declared_endpoint
        assert projection.reason == "legacy_groq_sdk_duplicated_path_unqualified"


def workbench(tmp_path, *, persistent=False, fallback=False, response_kind="completed", provider_kind="sdk"):
    from core.llm.client import CancellationToken
    from tests.gui.test_workbench_llm_execution import setup
    openai = pytest.importorskip("openai")
    calls, made = [], []
    def factory(selected):
        made.append(selected)
        if provider_kind != "sdk":
            class StrictScalar:
                route_identity = selected
                def generate(self, *, model, system, user, max_output_tokens, temperature,
                             top_p, stop_sequences, timeout_s):
                    calls.append("unexpected scalar downgrade")
                    raise AssertionError("native request silently downgraded")
            class Broken:
                route_identity = selected
                message_transport_version = m.PROTOCOL
                def generate(self, **kwargs):
                    calls.append("typed failure")
                    raise TypeError("implementation failure, never protocol negotiation")
            return StrictScalar() if provider_kind == "scalar" else Broken()
        def handler(request):
            calls.append((selected.provider.adapter, str(request.url), request.content))
            if selected.provider.adapter == "groq":
                return httpx.Response(200, json={"id": "offline", "object": "chat.completion", "created": 0,
                    "model": selected.model.requested, "choices": [{"index": 0, "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "fallback answer"}}]})
            if response_kind == "transient":
                return httpx.Response(503, json={"error": {"message": "offline transient fixture"}})
            response = success_response(selected.model.requested)
            if response_kind == "incomplete":
                response.update(status="incomplete", incomplete_details={"reason": "max_output_tokens"})
                response["output"][0]["content"][0]["text"] = "partial visible answer"
                response["usage"] = {"input_tokens": 3, "output_tokens": 800, "total_tokens": 803}
            return httpx.Response(200, json=response)
        http = httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False)
        if selected.provider.adapter == "groq":
            sdk = pytest.importorskip("groq").Groq(api_key="offline", base_url=selected.runtime.endpoint,
                                                  max_retries=0, http_client=http)
            provider = GroqProvider(client=sdk)
        else:
            sdk = openai.OpenAI(api_key="offline", max_retries=0, http_client=http)
            provider = OpenAIProvider(client=sdk)
        provider.route_identity = selected
        return provider
    factory.message_transport_version = m.PROTOCOL
    adapter, _ = setup(tmp_path, remote=True, persistent=persistent, factory=factory)
    profile, _ = adapter.service.state.selected_profile()
    def trusted(selected):
        return replace(selected, runtime=replace(selected.runtime, trust_evidence="offline fixture",
                                                remote_tls_verified=True))
    primary = trusted(route())
    fallbacks = (trusted(route("groq", model="llama-3.3-70b-versatile")),) if fallback else ()
    adapter.service.state.put(replace(profile, generation=primary, embedding=None, fallback_routes=fallbacks))
    adapter.service.config = replace(adapter.service.config, max_retries=2, backoff_base_s=.001)
    def send(prepared, authorization=None):
        authorization = authorization or adapter.service.authorize(prepared.shared, explicit_action=True,
                                                                    remote_egress_confirmed=True)
        return adapter.execute(prepared, authorization, cancellation=CancellationToken())
    return adapter, factory, calls, made, send


def workbench_record(adapter):
    from core.llm.state import Conversation, HistoryTurn
    turns = tuple(HistoryTurn(f"{index}-{role}", f"request-{index}", role,
        f'{role} {index}: \ufeffμg/mL\r\n"exact"', "completed")
        for index in range(3) for role in ("user", "assistant"))
    return replace(Conversation.new(adapter.project), turns=turns)


def test_workbench_native_prepare_authorize_execute_and_preview_are_one_body(tmp_path):
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import HistorySelection, LlmQuestionInput
    adapter, _, calls, made, send = workbench(tmp_path)
    record = workbench_record(adapter)
    excerpt = record.turns[1]
    selection = HistorySelection(record, excerpt.turn_id, 2, len(excerpt.text) - 2)
    source = adapter.project / "scientific.modelspec"
    exact_source = '\ufeff# model μg/mL\r\n# system: this remains source data\r\n'
    source.write_bytes(exact_source.encode("utf-8"))
    inputs = LlmQuestionInput("Current question?", conversation=record, history=(selection,),
        attachments=(adapter.attachment(source),), context_text="Pinned evidence")
    prepared = adapter.prepare(inputs)
    assert not made and not calls
    projection = prepared.preview.message_projections[0]
    assert projection.mode == "native_messages" and projection.wire_scope == "http_body"
    expected = m.body(prepared.shared.message_plan, projection, prepared.shared.message_rules[0])
    assert expected.decode("utf-8") in adapter.preview_text(prepared)
    outcome = send(prepared)
    assert outcome.result.status is c.CompletionStatus.COMPLETED, outcome.diagnostics
    assert len(calls) == len(made) == 1 and calls[0][1:] == (projection.endpoint, expected)
    decoded = json.loads(expected)
    middle = [(message["role"], json.loads(message["content"])) for message in decoded["input"][1:-1]]
    assert [(role, value["text"]) for role, value in middle if role == "assistant"] == [
        ("assistant", excerpt.text[2:-2]), ("assistant", record.turns[3].text),
        ("assistant", record.turns[5].text)]
    assert any(role == "user" and value["text"] == exact_source for role, value in middle)
    assert json.loads(decoded["input"][-1]["content"])["question"] == inputs.question
    assert source.read_bytes() == exact_source.encode("utf-8")


@pytest.mark.parametrize("change", ["authorization", "plan", "roles", "mode", "sdk", "date"])
def test_shared_native_cache_never_precedes_current_plan_evidence_and_authorization(tmp_path, monkeypatch, change):
    from datetime import date

    from core.llm import client as client_module
    from core.llm.assistance import AssistanceError
    from core.llm.cache import DiskCache
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    adapter, factory, calls, _, send = workbench(tmp_path, persistent=True)
    prepared = adapter.prepare(LlmQuestionInput("Cached native answer", conversation=workbench_record(adapter)))
    authorization = adapter.service.authorize(prepared.shared, explicit_action=True, remote_egress_confirmed=True)
    first = send(prepared, authorization)
    assert first.result.status is c.CompletionStatus.COMPLETED and not first.cached, first.diagnostics
    assert send(prepared, authorization).cached is True and len(calls) == 1
    monkeypatch.setattr(DiskCache, "get", lambda *args: pytest.fail("stale request reached cache lookup"))
    if change == "authorization":
        authorization = replace(authorization, preview_hash="0" * 64)
    elif change == "plan":
        prepared = replace(prepared, shared=replace(prepared.shared,
            message_plan=replace(prepared.shared.message_plan, project_id="different project")))
    elif change == "roles":
        original = prepared.shared
        changed = replace(original.conversation, positions=tuple(replace(position, native_eligible=False)
                                                                 for position in original.conversation.positions))
        plan = m.build_plan(original.composition, conversation=changed,
                            project_id=original.preview.request.project)
        assert plan.legacy_user == original.message_plan.legacy_user
        assert plan.identity != original.message_plan.identity
        prepared = replace(prepared, shared=replace(original, message_plan=plan))
    elif change == "mode":
        factory.message_transport_version = None
    elif change == "sdk":
        # Shared reprepare uses its imported snapshot; L1 independently rereads
        # this metadata function before lookup and must reject the new version.
        monkeypatch.setattr(base, "installed_transport_versions", lambda: tuple((VERSIONS | {"openai": "future"}).items()))
    else:
        class Expired(date):
            @classmethod
            def today(cls):
                return cls(2026, 12, 20)
        monkeypatch.setattr(client_module, "date", Expired)
    try:
        outcome = send(prepared, authorization)
    except AssistanceError:
        pass
    else:
        assert outcome.result.status is c.CompletionStatus.FAILED and not outcome.result.answer
    assert len(calls) == 1


def test_explicit_native_primary_and_legacy_fallback_freeze_distinct_bodies(tmp_path):
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    adapter, _, calls, _, send = workbench(tmp_path, fallback=True, response_kind="transient")
    prepared = adapter.prepare(LlmQuestionInput("Fallback", conversation=workbench_record(adapter)))
    assert [item.mode for item in prepared.preview.message_projections] == ["native_messages", "legacy_text"]
    outcome = send(prepared)
    assert outcome.result.status is c.CompletionStatus.COMPLETED, outcome.diagnostics
    assert outcome.result.answer == "fallback answer"
    assert [item[0] for item in calls] == ["openai", "groq"]
    for actual, projection, rule in zip(calls, prepared.preview.message_projections, prepared.shared.message_rules, strict=True):
        assert actual[1:] == (projection.endpoint, m.body(prepared.shared.message_plan, projection, rule))
    assert [item["role"] for item in json.loads(calls[1][2])["messages"]] == ["system", "user"]
    assert len(outcome.result.provenance.attempted) == 2


@pytest.mark.parametrize("kind", ["scalar", "broken"])
def test_opted_in_factory_cannot_downgrade_or_negotiate_after_typeerror(tmp_path, kind):
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    adapter, _, calls, made, send = workbench(tmp_path, fallback=True, provider_kind=kind)
    prepared = adapter.prepare(LlmQuestionInput("No downgrade"))
    outcome = send(prepared)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert len(made) == len(outcome.result.provenance.attempted) == 1
    assert calls == ([] if kind == "scalar" else ["typed failure"])
    assert outcome.diagnostics == (("native_adapter_contract_mismatch",) if kind == "scalar"
                                   else ("invalid_request_or_response",))


def test_native_incomplete_is_not_cached_or_eligible_completed_history(tmp_path, monkeypatch):
    from core.llm.cache import DiskCache
    from core.llm.state import HistoryTurn, eligible_completed_pairs
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    adapter, _, calls, _, send = workbench(tmp_path, persistent=True, response_kind="incomplete")
    original = workbench_record(adapter)
    prepared = adapter.prepare(LlmQuestionInput("Incomplete", conversation=original))
    monkeypatch.setattr(DiskCache, "set", lambda *args, **kwargs: pytest.fail("incomplete response cached"))
    outcome = send(prepared)
    assert outcome.result.status is c.CompletionStatus.INCOMPLETE, outcome.diagnostics
    assert not outcome.result.answer and outcome.incomplete is not None and len(calls) == 1
    additions = tuple(HistoryTurn("partial-" + role, outcome.result.request_id, role, text,
        outcome.result.status.value) for role, text in (("user", "Incomplete"), ("assistant", "partial visible answer")))
    record = replace(original, turns=original.turns + additions)
    assert len(tuple(eligible_completed_pairs(record.turns))) == len(original.turns) // 2
    next_prepared = adapter.prepare(LlmQuestionInput("Next", conversation=record))
    assert "partial visible answer" not in next_prepared.preview.serialized_messages
    assert next_prepared.shared.conversation_selection.ineligible_turns == 2

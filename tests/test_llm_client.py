"""Deterministic L1 execution tests. Unexpected construction/network fails."""
from __future__ import annotations

from dataclasses import replace
import builtins
import json
import socket
import subprocess
import sys
import threading
import time
from types import SimpleNamespace as NS
import pytest
from core.llm import LLMClient, LLMConfig
from core.llm import contracts as c
from core.llm.client import CancellationToken, LLMExecutionError, _is_retryable_error, serialized_payload
from core.llm.profiles import bind_settings
from core.llm.providers.base import LLMResponse
from core.llm.state import StateLocations
from test_llm_profiles import profile, route

REAL_MAKE_PROVIDER = LLMClient._make_provider

pytestmark = pytest.mark.sandbox


def test_r1_consistency_callback_is_not_transport_polling(tmp_path, monkeypatch):
    entered, release, polled = threading.Event(), threading.Event(), threading.Event()
    checks, outcomes, errors = [], [], []
    class Blocked(Fake):
        def generate(self, **kwargs):
            entered.set()
            assert release.wait(5)
            return super().generate(**kwargs)
    client = LLMClient(cfg(tmp_path, use_cache=False), provider=Blocked())
    original_guard = client._guard
    polls = []
    def guard(*args):
        if entered.is_set() and not release.is_set():
            polls.append(1)
            if len(polls) >= 10:
                polled.set()
        return original_guard(*args)
    monkeypatch.setattr(client, "_guard", guard)
    def run():
        try:
            outcomes.append(client.ask("question", consistency_check=lambda: checks.append(1)))
        except BaseException as exc:
            errors.append(exc)
    worker = threading.Thread(target=run)
    worker.start()
    try:
        assert entered.wait(5)
        before = len(checks)
        assert polled.wait(5)
        assert len(checks) == before
    finally:
        release.set()
        worker.join(5)
    assert not worker.is_alive() and not errors
    assert outcomes[0].text == "answer" and len(checks) > before


def test_r1_consistency_failure_is_terminal_sanitized_and_zero_attempt_float(tmp_path):
    fake = Fake()
    client = LLMClient(cfg(tmp_path, use_cache=False, max_retries=3), provider=fake)
    def inconsistent():
        raise ValueError("private source location and secret fixture")
    with pytest.raises(LLMExecutionError, match="^execution_consistency_failed$") as caught:
        client.ask("question", consistency_check=inconsistent)
    assert not fake.calls
    assert caught.value.meta["attempt_count"] == 0
    assert caught.value.meta["attempt_seconds"] == 0.0
    assert type(caught.value.meta["attempt_seconds"]) is float
    assert "private" not in repr(caught.value.meta)


@pytest.fixture(autouse=True)
def no_hidden_io(monkeypatch):
    def denied(*a, **k):
        raise AssertionError("unexpected socket/provider construction")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)
    monkeypatch.setattr(LLMClient, "_make_provider", denied)


class Fake:
    name = "fixture"
    def __init__(self):
        self.calls = []
        self.closed = False
    def generate(self, **kwargs):
        self.calls.append(kwargs)
        return LLMResponse("answer", kwargs["model"], {})
    def embed(self, **kwargs):
        self.calls.append(kwargs)
        return [[float(i+1),2.0] for i in range(len(kwargs["texts"]))]
    def close(self):
        self.closed = True


def bound(fake, config):
    """Explicit trusted fixture binding; injection alone grants no product identity."""
    fake.route_identity = lambda operation: (config.profile.generation if operation is c.Operation.GENERATION
                                              else config.profile.embedding)
    return fake


def cfg(tmp_path, **changes):
    return LLMConfig(provider="local", model="model", embedding_model="model", cache_dir=tmp_path,
                     backoff_base_s=0, **changes)


def product_cfg(tmp_path, p=None, **changes):
    base = cfg(tmp_path, **changes)
    return replace(base, profile=bind_settings(p or profile(), base))


def preview_for(config, payload, operation=c.Operation.GENERATION, routes=None, state_locations=None):
    persona = c.Persona("teacher","1","Teacher","Explain",tuple(c.Intent),"explicit","review",c.Provenance("user","custom","hash"))
    request = c.AssistanceRequest("request",c.Intent.QUESTION,"question",persona,config.profile)
    primary = config.profile.generation if operation is c.Operation.GENERATION else config.profile.embedding
    return c.PreparedAssistance(request,serialized_payload(operation,payload),c.ContextManifest(),
        ("prompt-hash",),routes or (primary,),c.Action.SEND if operation is c.Operation.GENERATION else c.Action.QUERY_EMBEDDING,
        "session",cache_plan_hash=LLMClient(config, state_locations=state_locations).cache_plan(operation, payload["cache"]))


def auth(preview):
    return c.ExecutionAuthorization(True,preview.action,preview.preview_hash,preview.context_hash,
        preview.config_hash,preview.authorization_epoch,preview.routes,True)


def ask_payload(config, user="question"):
    return {"system":config.system,"user":user,"model":"model", "cache":bool(config.use_cache and config.profile.persistent_payloads),"parameters":{
        "max_output_tokens":config.max_output_tokens,"temperature":None,"top_p":None,"stop_sequences":None}}


@pytest.mark.parametrize("text", ["", " \n\t"])
@pytest.mark.parametrize("historical", [False, True, "corrupt_metadata"])
def test_r2_empty_generation_is_terminal_even_with_cache_and_fallback(tmp_path, monkeypatch, text, historical):
    fallback = replace(route(), runtime=replace(route().runtime, endpoint="http://127.0.0.1:9999"))
    config = product_cfg(tmp_path, profile(persistent_payloads=True, fallback_routes=(fallback,)),
                         use_cache=True, max_retries=3)
    calls, keys = [], []
    class Response(Fake):
        def generate(self, **kwargs):
            calls.append(self.route_identity)
            return LLMResponse("original valid" if historical else text, kwargs["model"], {})
    def factory(r):
        fake = Response()
        fake.route_identity = r
        return fake
    locations = StateLocations.resolve(user_root=tmp_path / "user", installation_root=tmp_path / "install")
    client = LLMClient(config, route_factory=factory, state_locations=locations)
    original_get = client.cache.get
    def get(key, **kwargs):
        keys.append(key)
        return original_get(key, **kwargs)
    monkeypatch.setattr(client.cache, "get", get)
    preview = preview_for(config, ask_payload(config), routes=(config.profile.generation, fallback),
                          state_locations=locations)
    if historical:
        client.ask("question", preview=preview, authorization=auth(preview))
        record = original_get(keys[-1])
        if historical == "corrupt_metadata":
            record = replace(record, meta={})
        assert client.cache.set(keys[-1], replace(record, text=text))
        calls.clear()
    keys.clear()
    with pytest.raises(LLMExecutionError):
        client.ask("question", preview=preview, authorization=None)
    assert not keys and not calls  # Denied before lookup, including a historical hit.
    code = "empty_cached_generation_response" if historical else "empty_generation_response"
    with pytest.raises(LLMExecutionError, match="^" + code + "$") as caught:
        client.ask("question", preview=preview, authorization=auth(preview))
    assert len(calls) == (0 if historical else 1)
    assert caught.value.meta["attempt_count"] == len(calls)
    if historical:
        assert original_get(keys[-1]).text == text  # No deletion/migration/rewrite.
        if historical is True:
            assert caught.value.provenance.cache_origin
            assert caught.value.provenance.actual == config.profile.generation
    else:
        assert original_get(keys[-1]) is None
    client.close()


def test_r2_valid_generation_text_is_not_normalized(tmp_path):
    text = " \n```python\n    result = 2 ** 3  # β\\\\\n```\n$x^2$\t "
    class Literal(Fake):
        def generate(self, **kwargs):
            return LLMResponse(text, kwargs["model"], {})
    client = LLMClient(cfg(tmp_path, use_cache=True), provider=Literal())
    assert client.ask("question").text == text
    assert client.ask("question").text == text
    client.close()


def test_unused_routes_and_disabled_cache_are_lazy(tmp_path):
    client = LLMClient(cfg(tmp_path, use_cache=False, use_embed_cache=False), generate_provider=Fake())
    assert client._embedding is None and client._embed_cache is None and client._cache is None
    assert client.ask("question").text == "answer"
    assert client._embedding is None and client._cache is None
    assert not list(tmp_path.iterdir())
    client = LLMClient(cfg(tmp_path, use_cache=False, use_embed_cache=False), embed_provider=Fake())
    assert client.embed(["a"]) == [[1,2]]
    assert client._generation is None


@pytest.mark.parametrize("g,e", [(False,False),(False,True),(True,False),(True,True)])
def test_four_routes_independently_dispatch_and_require_preview(tmp_path,g,e):
    config = product_cfg(tmp_path, profile(g,e))
    constructed = []
    def factory(r):
        constructed.append(r)
        fake = Fake()
        fake.route_identity = r
        return fake
    client = LLMClient(config, route_factory=factory)
    preview = preview_for(config, ask_payload(config))
    assert not constructed
    client.ask("question",preview=preview,authorization=auth(preview))
    assert constructed == [config.profile.generation]
    payload = {"texts":["one","two"],"model":"model","task_type":None,"prefix":"","dimension":None,
               "normalization":"none","preprocessing":"identity-v1", "cache":False}
    embed_preview = preview_for(config,payload,c.Operation.EMBEDDING)
    assert client.embed(["one","two"],preview=embed_preview,authorization=auth(embed_preview)) == [[1,2],[2,2]]
    assert constructed == [config.profile.generation,config.profile.embedding]
    assert not list(tmp_path.iterdir())


def test_injection_overrides_and_per_call_settings(tmp_path):
    one,two,override = Fake(),Fake(),Fake()
    client = LLMClient(cfg(tmp_path,use_cache=False,use_embed_cache=False),
                       provider=override,generate_provider=one,embed_provider=two)
    client.ask("q",model="override",system="s",max_output_tokens=7,temperature=.5)
    client.embed(["x"],model="embed-override")
    assert not one.calls and not two.calls
    assert override.calls[0]["model"] == "override" and override.calls[0]["temperature"] == .5
    assert override.calls[1]["model"] == "embed-override"


def test_stale_authorization_payload_and_settings_block_before_construction(tmp_path):
    config = product_cfg(tmp_path)
    client = LLMClient(config)
    preview = preview_for(config,ask_payload(config))
    with pytest.raises(LLMExecutionError,match="missing"):
        client.ask("question")
    with pytest.raises(LLMExecutionError,match="payload"):
        client.ask("changed",preview=preview,authorization=auth(preview))
    changed = replace(preview,authorization_epoch="different")
    with pytest.raises(LLMExecutionError,match="stale_authorization"):
        client.ask("question",preview=changed,authorization=auth(preview))
    with pytest.raises(ValueError,match="bound"):
        LLMClient(replace(config,timeout_s=1))
    with pytest.raises(LLMExecutionError,match="model_override"):
        client.ask("question",model="changed",preview=preview,authorization=auth(preview))


@pytest.mark.parametrize("status,message,retry", [(401,"secret",False),(403,"secret",False),
    (429,"insufficient_quota",False),(429,"rate limit",True),(500,"bad",True),(400,"bad",False)])
def test_error_classification_response_status(status,message,retry):
    error = RuntimeError(message)
    error.response = NS(status_code=status)
    assert _is_retryable_error(error) is retry


def test_retry_then_success_and_honest_unknown_usage(tmp_path):
    fake = Fake()
    original = fake.generate
    count = [0]
    def flaky(**kw):
        count[0] += 1
        if count[0] == 1:
            error = RuntimeError("synthetic response")
            error.response = NS(status_code=503,headers={})
            raise error
        return original(**kw)
    fake.generate = flaky
    result = LLMClient(cfg(tmp_path,use_cache=False,max_retries=1),provider=fake).ask("q")
    assert count[0] == 2 and result.meta["attempt_count"] == 2
    assert len(result.provenance.attempted) == 2
    assert result.usage.cost is None and result.usage.input_tokens is None
    assert result.usage.wall_seconds >= result.usage.attempt_seconds


def test_auth_and_quota_not_retried_diagnostics_sanitized_cause_retained(tmp_path):
    for status,message in [(401,"Bearer secret"),(429,"insufficient_quota sk-synthetic12345678")]:
        fake = Fake()
        error = RuntimeError(message)
        error.response = NS(status_code=status,headers={})
        def fail(**kw):
            fake.calls.append(kw)
            raise error
        fake.generate = fail
        with pytest.raises(LLMExecutionError) as caught:
            LLMClient(cfg(tmp_path,use_cache=False),provider=fake).ask("q")
        assert len(fake.calls) == 1 and message not in str(caught.value)
        assert caught.value.__cause__ is error


def test_retry_after_cannot_exceed_total_deadline(tmp_path):
    fake = Fake()
    def fail(**kw):
        error = RuntimeError("rate limit")
        error.response = NS(status_code=429,headers={"retry-after":"3600"})
        raise error
    fake.generate = fail
    with pytest.raises(LLMExecutionError,match="retry_budget"):
        LLMClient(cfg(tmp_path,use_cache=False,deadline_s=.1),provider=fake).ask("q")


@pytest.mark.parametrize("cancel", [False,True])
def test_deadline_cancel_and_late_result_never_cached(tmp_path,cancel):
    entered,release,done = threading.Event(),threading.Event(),threading.Event()
    fake = Fake()
    def blocked(**kw):
        entered.set()
        release.wait(2)
        done.set()
        return LLMResponse("late","model",{})
    fake.generate = blocked
    token = CancellationToken()
    client = LLMClient(cfg(tmp_path,timeout_s=.08,deadline_s=.12,max_retries=3),provider=fake)
    def cancellation():
        entered.wait(1)
        token.cancel()
    helper = threading.Thread(target=cancellation) if cancel else None
    if helper:
        helper.start()
    start = time.monotonic()
    try:
        with pytest.raises(LLMExecutionError,match="cancelled|deadline"):
            client.ask("q",cancellation=token)
        assert time.monotonic() - start < .8
    finally:
        release.set()
        done.wait(1)
        if helper:
            helper.join(1)
    assert not client.cache.path.exists()


def test_cancel_before_attempt_and_client_close(tmp_path):
    token = CancellationToken()
    token.cancel()
    client = LLMClient(cfg(tmp_path,use_cache=False),provider=Fake())
    with pytest.raises(LLMExecutionError,match="cancelled"):
        client.ask("q",cancellation=token)
    assert not client._route_providers
    client.close()
    with pytest.raises(LLMExecutionError,match="closed"):
        client.ask("q")


@pytest.mark.parametrize("texts", ["text",[],[""],["a"," "],["a",3],["a\x00"]])
def test_embedding_inputs_not_silently_filtered(tmp_path,texts):
    with pytest.raises((TypeError,ValueError)):
        LLMClient(cfg(tmp_path),provider=Fake()).embed(texts)


@pytest.mark.parametrize("vectors", [[],[[1]],[[1],[2,3]],[[float("nan")],[1]],
                                        [[float("inf")],[1]],[[True],[1]],[["1"],[1]]])
def test_embedding_integrity_prevents_partial_cache(tmp_path,vectors):
    fake = Fake()
    fake.embed = lambda **kw: vectors
    client = LLMClient(cfg(tmp_path),provider=fake)
    with pytest.raises(LLMExecutionError,match="invalid"):
        client.embed(["a","b"])
    assert not client._embed_cache.path.exists()


def test_embedding_order_task_prefix_dimension_and_cached_provenance(tmp_path):
    fake = Fake()
    client = LLMClient(cfg(tmp_path),provider=fake)
    assert client.embed([" a ","b"],dimension=2,prefix="query:") == [[1,2],[2,2]]
    assert fake.calls[0]["texts"] == ["query: a ","query:b"]
    assert client.embed([" a ","b"],dimension=2,prefix="query:") == [[1,2],[2,2]]
    assert len(fake.calls) == 1
    assert client.last_embed_meta["provenance"].cache_origin
    client.embed([" a ","b"],dimension=2,prefix="document:")
    assert len(fake.calls) == 2
    with pytest.raises(LLMExecutionError):
        client.embed([" a ","b"],dimension=3,prefix="document:")


def test_cache_endpoint_and_context_collisions_and_current_authorization(tmp_path):
    fake = Fake()
    first = LLMClient(cfg(tmp_path),provider=fake)
    assert not first.ask("q").cached
    hit = first.ask("q")
    assert hit.cached and hit.provenance.attempted == () and hit.provenance.cache_origin
    assert hit.usage.cost is None and hit.usage.attempt_seconds == 0.0
    second = LLMClient(replace(first.cfg,local_base_url="http://127.0.0.1:8888"),provider=fake)
    assert not second.ask("q").cached
    config = product_cfg(tmp_path,profile(persistent_payloads=True))
    loc = StateLocations.resolve(user_root=tmp_path / "user",installation_root=tmp_path / "install")
    client = LLMClient(config,provider=bound(fake,config),state_locations=loc)
    preview = preview_for(config,ask_payload(config),state_locations=loc)
    client.ask("question",preview=preview,authorization=auth(preview))
    assert client.ask("question",preview=preview,authorization=auth(preview)).cached
    with pytest.raises(LLMExecutionError):
        client.ask("question",preview=preview)
    context = replace(preview,context=c.ContextManifest((c.ContextItem("source","changed","1","context"),)))
    assert not client.ask("question",preview=context,authorization=auth(context)).cached


def test_only_explicit_fallback_and_attempted_actual_provenance(tmp_path):
    fallback = replace(route(),runtime=replace(route().runtime,endpoint="http://127.0.0.1:9999"))
    config = product_cfg(tmp_path,profile(fallback_routes=(fallback,)),max_retries=1)
    calls = []
    def factory(r):
        calls.append(r)
        fake = Fake()
        fake.route_identity = r
        if r == config.profile.generation:
            def fail(**kw):
                raise ConnectionError("synthetic")
            fake.generate = fail
        return fake
    client = LLMClient(config,route_factory=factory)
    preview = preview_for(config,ask_payload(config),routes=(config.profile.generation,fallback))
    result = client.ask("question",preview=preview,authorization=auth(preview))
    assert result.provenance.attempted == (config.profile.generation,fallback)
    assert result.provenance.actual == fallback and calls == list(preview.routes)
    client = LLMClient(config,route_factory=factory)
    primary_only = preview_for(config,ask_payload(config))
    with pytest.raises(LLMExecutionError):
        client.ask("question",preview=primary_only,authorization=auth(primary_only))


def test_optional_imports_absent_in_fresh_interpreter():
    code = """
import builtins
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name.split('.')[0] in {'openai','groq','google','httpx','IPython','ipywidgets','PySide6','numpy'}:
        raise AssertionError('optional import: ' + name)
    return original(name,*args,**kwargs)
builtins.__import__ = guarded
import core.llm
import core.llm.contracts
import core.llm.profiles
import core.llm.state
import core.runtime_detection
assert 'AINavigator' in core.llm.__all__
"""
    result = subprocess.run([sys.executable,"-c",code],capture_output=True,text=True,timeout=20)
    assert result.returncode == 0, result.stderr


def test_changed_retention_destination_requires_new_authorization(tmp_path):
    config = product_cfg(tmp_path,profile(persistent_payloads=True))
    first = StateLocations.resolve(user_root=tmp_path / "one",installation_root=tmp_path / "install")
    second = StateLocations.resolve(user_root=tmp_path / "two",installation_root=tmp_path / "install")
    preview = preview_for(config,ask_payload(config),state_locations=first)
    client = LLMClient(config,provider=Fake(),state_locations=second)
    with pytest.raises(LLMExecutionError,match="stale_cache_plan"):
        client.ask("question",preview=preview,authorization=auth(preview))
    with pytest.raises(LLMExecutionError,match="payload"):
        client.ask("question",cache=False,preview=preview,authorization=auth(preview))


def test_cancel_during_cache_commit_rolls_back(tmp_path, monkeypatch):
    token = CancellationToken()
    client = LLMClient(cfg(tmp_path),provider=Fake())
    original = client.cache._connect
    def connect(**kwargs):
        conn = original(**kwargs)
        if conn is not None:
            conn.set_trace_callback(lambda sql: token.cancel() if sql.startswith("INSERT OR REPLACE") else None)
        return conn
    monkeypatch.setattr(client.cache,"_connect",connect)
    with pytest.raises(LLMExecutionError,match="cancelled"):
        client.ask("question",cancellation=token)
    import sqlite3
    with sqlite3.connect(client.cache.path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM records").fetchone()[0] == 0


def test_embedding_retries_and_task_identity_are_independent(tmp_path):
    fake = Fake()
    calls = []
    def embedding(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise TimeoutError("synthetic")
        return [[1,2]]
    fake.embed = embedding
    client = LLMClient(cfg(tmp_path,max_retries=1),provider=fake)
    client.embed(["q"],task_type="RETRIEVAL_QUERY")
    assert len(calls) == 2
    client.embed(["q"],task_type="RETRIEVAL_QUERY")
    assert len(calls) == 2
    client.embed(["q"],task_type="RETRIEVAL_DOCUMENT")
    assert len(calls) == 3


def test_explicit_fake_probe_uses_authorization_and_synthetic_payload(tmp_path):
    from core.runtime_detection import probe_llm
    base = cfg(tmp_path,use_cache=False,use_embed_cache=False,max_output_tokens=16)
    base = replace(base,system="Return OK.")
    config = replace(base,profile=bind_settings(profile(),base))
    fake = Fake()
    client = LLMClient(config,provider=bound(fake,config))
    preview = preview_for(config,ask_payload(config,"PyxCybSim capability probe"))
    assert not probe_llm(client,preview,None).ok
    assert not fake.calls
    assert probe_llm(client,preview,auth(preview)).ok
    assert fake.calls[0]["user"] == "PyxCybSim capability probe"


def test_known_unsupported_model_parameter_has_no_call(tmp_path):
    base_profile = profile()
    route = replace(base_profile.generation,capabilities=replace(base_profile.generation.capabilities,
        parameter_constraints=("temperature:unsupported",)))
    config = product_cfg(tmp_path,replace(base_profile,generation=route))
    fake = Fake()
    client = LLMClient(config,provider=bound(fake,config))
    payload = ask_payload(config)
    payload["parameters"]["temperature"] = .4
    preview = preview_for(config,payload)
    with pytest.raises(LLMExecutionError,match="invalid"):
        client.ask("question",temperature=.4,preview=preview,authorization=auth(preview))
    assert not fake.calls


@pytest.mark.parametrize("operation", ["generation", "embedding"])
@pytest.mark.parametrize("terminal", ["cancelled", "total_deadline_exceeded"])
def test_storage_failure_still_enforces_terminal_state(tmp_path, monkeypatch, operation, terminal):
    import core.llm.client as client_module
    now = [10.0]
    monkeypatch.setattr(client_module, "time", NS(monotonic=lambda: now[0], time=time.time))
    token = CancellationToken()
    client = LLMClient(cfg(tmp_path, deadline_s=1), provider=Fake())
    store = client._new_cache(c.Operation(operation))
    if operation == "generation":
        client._cache = store
    else:
        client._embed_cache = store
    connect = store._connect
    def failing_storage(*, create=False, **kwargs):
        if create:
            now[0] += 2.0 if terminal == "total_deadline_exceeded" else .5
            if terminal == "cancelled":
                token.cancel()
            raise OSError("synthetic storage failure")
        return connect(create=create, **kwargs)
    monkeypatch.setattr(store, "_connect", failing_storage)
    with pytest.raises(LLMExecutionError) as caught:
        if operation == "generation":
            client.ask("q", cancellation=token)
        else:
            client.embed(["q"], cancellation=token)
    error = caught.value
    assert error.code == terminal
    assert error.meta["terminal_code"] == terminal
    assert error.meta["wall_seconds"] == now[0] - 10.0
    assert error.meta["attempt_count"] == 1
    assert len(error.provenance.attempted) == 1
    assert error.provenance.actual == error.provenance.attempted[0]
    assert not store.path.exists()
    assert store.diagnostics == ["cache_storage_unavailable"]


@pytest.mark.parametrize("failed", [False, True])
def test_wall_time_includes_successful_or_suppressed_persistence(tmp_path, monkeypatch, failed):
    import core.llm.client as client_module
    now = [10.0]
    monkeypatch.setattr(client_module, "time", NS(monotonic=lambda: now[0], time=time.time))
    client = LLMClient(cfg(tmp_path), provider=Fake())
    connect = client.cache._connect
    def delayed_storage(*, create=False, **kwargs):
        if create:
            now[0] += .25
            if failed:
                raise OSError("synthetic")
        return connect(create=create, **kwargs)
    monkeypatch.setattr(client.cache, "_connect", delayed_storage)
    assert client.ask("q").usage.wall_seconds == .25


@pytest.mark.parametrize("operation", ["generation", "embedding"])
@pytest.mark.parametrize("terminal", ["cancelled", "total_deadline_exceeded"])
def test_terminal_after_store_retracts_exact_record(tmp_path, monkeypatch, operation, terminal):
    import core.llm.client as client_module
    import sqlite3
    now = [10.0]
    monkeypatch.setattr(client_module, "time", NS(monotonic=lambda: now[0], time=time.time))
    token = CancellationToken()
    client = LLMClient(cfg(tmp_path, deadline_s=1), provider=Fake())
    store = client._new_cache(c.Operation(operation))
    if operation == "generation":
        client._cache = store
    else:
        client._embed_cache = store
    original = store.set
    writes = []
    def finish_then_cancel(*args, **kwargs):
        stored = original(*args, **kwargs)
        assert stored
        writes.append(stored)
        if terminal == "cancelled":
            token.cancel()
        else:
            now[0] += 2
        return stored
    monkeypatch.setattr(store, "set", finish_then_cancel)
    with pytest.raises(LLMExecutionError, match=terminal) as caught:
        if operation == "generation":
            client.ask("q", cancellation=token)
        else:
            client.embed(["q"], cancellation=token)
    assert store.get(writes[0].key) is None
    store.discard_write(writes[0])  # physical cleanup can be deferred after expiry
    with sqlite3.connect(store.path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM records").fetchone()[0] == 0
    assert caught.value.meta["terminal_code"] == terminal


@pytest.mark.parametrize("operation", ["generation", "embedding"])
@pytest.mark.parametrize("terminal", ["cancelled", "total_deadline_exceeded"])
def test_postcommit_contention_cannot_replay_terminal_result(tmp_path, monkeypatch, operation, terminal):
    import core.llm.client as client_module
    import sqlite3
    from core.llm.cache import DiskCache
    now = [10.0]
    monkeypatch.setattr(client_module, "time", NS(monotonic=lambda: now[0], time=time.time))
    token = CancellationToken()
    client = LLMClient(cfg(tmp_path, deadline_s=1), provider=Fake())
    store = client._new_cache(c.Operation(operation))
    if operation == "generation":
        client._cache = store
    else:
        client._embed_cache = store
    original = store.set
    writes, lockers = [], []
    def commit_then_lock(*args, **kwargs):
        write = original(*args, **kwargs)
        assert write
        writes.append(write)
        locker = sqlite3.connect(store.path, timeout=0)
        assert locker.execute("SELECT completed FROM records WHERE key=?", (write.key,)).fetchone() == (0,)
        locker.execute("BEGIN IMMEDIATE")
        lockers.append(locker)
        if terminal == "cancelled":
            token.cancel()
        else:
            now[0] += 2
        return write
    monkeypatch.setattr(store, "set", commit_then_lock)
    started = time.perf_counter()
    try:
        with pytest.raises(LLMExecutionError) as caught:
            if operation == "generation":
                client.ask("q", cancellation=token)
            else:
                client.embed(["q"], cancellation=token)
        assert time.perf_counter() - started < 1
        error = caught.value
        assert error.code == error.meta["terminal_code"] == terminal
        assert error.meta["attempt_count"] == 1
        assert error.provenance.actual == error.provenance.attempted[0]
        assert error.provenance.actual.operation.value == operation
        assert error.meta["wall_seconds"] == now[0] - 10
        assert "provider_failure" not in str(error)
        assert error.meta["cache_diagnostics"][-1] == (
            "cache_cleanup_deferred" if terminal == "cancelled" else "cache_cleanup_budget_exhausted")
        assert not store.discard_write(writes[0])  # real SQLite contention, even after expired budget
        reader = DiskCache(tmp_path if operation == "generation" else tmp_path / "embeddings", scope=operation)
        assert reader.get(writes[0].key) is None
        assert not reader.complete_write(writes[0])
    finally:
        for locker in lockers:
            locker.rollback()
            locker.close()
    assert reader.get(writes[0].key) is None  # no restart/new-instance replay
    assert reader.discard_write(writes[0])
    with sqlite3.connect(store.path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM records").fetchone()[0] == 0
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_injected_effective_identity_defaults_capabilities_and_cache_separation(tmp_path):
    from core.llm.providers.base import capabilities as adapter_capabilities
    class EmbeddingProvider(Fake):
        name = "custom-embedding"
        capabilities = adapter_capabilities("local")
        def default_embedding_model(self):
            return "custom-default"
    config = replace(cfg(tmp_path), provider="groq", embedding_model=None)
    one, two = EmbeddingProvider(), EmbeddingProvider()
    two.name = "second-embedding"
    client = LLMClient(config, embed_provider=one, generate_provider=two)
    assert client.embed(["q"]) == [[1, 2]]
    assert one.calls[0]["model"] == "custom-default"
    route_used = client.last_embed_meta["provenance"].actual
    assert route_used.provider.adapter == "custom-embedding"
    assert route_used.capabilities.embeddings is c.Support.SUPPORTED
    assert route_used.runtime.locality is c.Locality.UNKNOWN
    assert client.ask("q").provider == "second-embedding"
    assert not client.ask("q").provenance.attempted  # same-client cache hit
    other = LLMClient(config, provider=two)
    other.embed(["q"])
    assert not other.last_embed_meta["cached"]
    assert other.last_embed_meta["provenance"].actual.provider.adapter == "second-embedding"
    assert other.last_embed_meta["semantic_key"] != client.last_embed_meta["semantic_key"]


def test_product_injection_must_match_exact_authorized_descriptor(tmp_path):
    config = product_cfg(tmp_path)
    preview = preview_for(config, ask_payload(config))
    for declared in (None, replace(config.profile.generation, model=c.ModelIdentity("other"))):
        fake = Fake()
        fake.route_identity = declared
        with pytest.raises(LLMExecutionError, match="provider_configuration_invalid") as caught:
            LLMClient(config, provider=fake).ask("question", preview=preview, authorization=auth(preview))
        assert not fake.calls
        assert caught.value.meta["attempt_count"] == 1


@pytest.mark.parametrize("name,module,env", [
    ("openai", "openai", "OPENAI_API_KEY"), ("groq", "groq", "GROQ_API_KEY"),
    ("gemini", "google", "GEMINI_API_KEY")])
@pytest.mark.parametrize("missing", ["sdk", "credential"])
def test_selected_missing_sdk_or_credential_is_explicit(tmp_path, monkeypatch, name, module, env, missing):
    monkeypatch.setattr(LLMClient, "_make_provider", REAL_MAKE_PROVIDER)
    monkeypatch.setenv(env, "synthetic")
    if missing == "credential":
        monkeypatch.delenv(env)
    original = builtins.__import__
    imports = []
    def block_sdk(import_name, *args, **kwargs):
        if import_name.split(".")[0] in {"openai", "groq", "google"}:
            imports.append(import_name)
            raise ModuleNotFoundError("synthetic secret import text")
        return original(import_name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", block_sdk)
    config = replace(cfg(tmp_path, use_cache=False, max_retries=3), provider=name)
    with pytest.raises(LLMExecutionError) as caught:
        LLMClient(config).ask("q")
    expected = "provider_sdk_unavailable" if missing == "sdk" else "credential_missing"
    assert caught.value.code == expected
    assert caught.value.meta["attempt_count"] == 1
    assert caught.value.__cause__.code == expected
    if missing == "sdk":
        assert isinstance(caught.value.__cause__.__cause__, ModuleNotFoundError)
        assert imports == [module]
    else:
        assert imports == []
    assert "secret" not in str(caught.value) + repr(caught.value.meta)

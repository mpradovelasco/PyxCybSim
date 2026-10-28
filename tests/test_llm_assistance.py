"""Fake-first shared preparation/authorization/execution and state boundaries."""
import json
import subprocess
import sys
import threading
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.assistance import DEFAULT_PERSONA, AssistanceError, AssistanceService
from core.llm.client import CancellationToken, serialized_payload
from core.llm.config import LLMConfig
from core.llm.prompts import SuppliedContext
from core.llm.providers.base import LLMResponse, capabilities
from core.llm.state import StateLocations, StateStore

pytestmark = pytest.mark.sandbox


class FakeProvider:
    name = "local"

    def __init__(self, route, calls):
        self.route_identity = route
        self.calls = calls

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        return LLMResponse("reviewable answer", kwargs["model"], {})

    def embed(self, **kwargs):
        pytest.fail("hidden embedding")


def setup(tmp_path, *, project=False, persistent=False, factory=None):
    project_root = tmp_path / "project"
    project_root.mkdir(exist_ok=True)
    locations = StateLocations.resolve(user_root=tmp_path / "user", installation_root=tmp_path / "install",
        project_root=project_root if project else None)
    state = StateStore(locations)
    route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("local", "1", "chat/completions"),
        c.RuntimeIdentity("fixture", "1", "http://127.0.0.1:8080", c.Locality.LOCAL, "fake trust", True),
        c.ModelIdentity("model"), capabilities("local"))
    profile = c.ResolvedProfile("fixture", "1", c.ProfileKind.LOCAL, route,
        replace(route, operation=c.Operation.EMBEDDING, model=c.ModelIdentity("embed-model")),
        persistent_payloads=persistent)
    state.put(profile)
    user = state.read(c.StateOwner.USER)
    user["defaults"]["profile"] = profile.profile_id
    user["privacy"]["persistent_payloads"] = persistent
    state.save(c.StateOwner.USER, user)
    calls = []
    service = AssistanceService(state=state, config=LLMConfig(use_cache=persistent, max_retries=0),
        route_factory=factory or (lambda route: FakeProvider(route, calls)))
    return service, calls


def test_prepare_exact_payload_then_execute_no_hidden_embeddings(tmp_path):
    service, calls = setup(tmp_path)
    request = service.request("Explain this", request_id="q", context_handles=("source",))
    prepared = service.prepare(request, context=(SuppliedContext("source", "explicit text"),))
    assert not calls
    assert service.selections()["profiles"] == ("fixture",)
    auth = service.authorize(prepared, explicit_action=True)
    outcome = service.execute(prepared, auth)
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    assert len(calls) == 1
    call = calls[0]
    payload = dict(system=call["system"], user=call["user"], model=call["model"], cache=False,
        parameters={k: call[k] for k in ("max_output_tokens", "temperature", "top_p", "stop_sequences")})
    from core.llm.messages import body, transport_binding
    projection = prepared.preview.message_projections[0]
    assert projection.mode == "legacy_text" and projection.wire_scope == "adapter_input"
    assert json.loads(body(prepared.message_plan, projection, prepared.message_rules[0])) == {
        key: value for key, value in payload.items() if key != "cache"}
    payload["transport"] = transport_binding(prepared.message_plan, prepared.preview.message_projections)
    assert prepared.preview.serialized_messages == serialized_payload(c.Operation.GENERATION, payload)
    assert outcome.result.provenance.attempted == (request.profile.generation,)
    assert outcome.result.provenance.actual == request.profile.generation
    assert outcome.cached is False and outcome.resolved_model == "model"
    assert outcome.result.usage.wall_seconds >= 0
    assert outcome.result.usage.input_tokens is outcome.result.usage.cost is None
    assert outcome.result.validation == ()
    assert outcome.result.granted_actions == () and not outcome.result.scientific_validation_granted


@pytest.mark.parametrize("rag,caller,abort", [
    (False, False, None), (False, True, None), (True, False, None), (True, True, None),
    (False, True, "caller"), (True, False, "rag"),
    (True, True, "caller"), (True, True, "rag")])
def test_l4_r1_shared_consistency_composition(tmp_path, monkeypatch, rag, caller, abort):
    from core.llm import assistance
    from core.llm.client import LLMClient
    from core.llm.context import ModelBudget
    from core.llm.rag import EmbeddingRecipe, SourceSelection, collect, retrieve
    generated, callbacks, checks = [], [], []
    class Provider(FakeProvider):
        def embed(self, **kwargs):
            return [[1.0, 1.0] for _ in kwargs["texts"]]
        def generate(self, **kwargs):
            generated.append(1)
            return super().generate(**kwargs)
    service, _ = setup(tmp_path, project=True, factory=lambda r: Provider(r, []))
    service.config = replace(service.config, max_retries=2)
    request = service.request("Question", request_id="r1", rag_requested=rag)
    evidence = None
    if rag:
        root = tmp_path / "project"
        path = root / "evidence.md"
        path.write_text("Explicit evidence", encoding="utf-8")
        corpus = collect((SourceSelection(str(root), "r1", str(root), path.name, approved_document=True),))
        documents = service.prepare_index(request, corpus, recipe=EmbeddingRecipe(2))
        built = service.execute_evidence(documents, service.authorize(documents, explicit_action=True))
        assert built.status is c.CompletionStatus.COMPLETED
        query = service.prepare_query(request, built.index)
        queried = service.execute_evidence(query, service.authorize(query, explicit_action=True))
        assert queried.status is c.CompletionStatus.COMPLETED
        evidence = retrieve(built.index, queried.query)
    prepared = service.prepare(request, evidence=evidence,
        model_budget=ModelBudget(request.profile.generation.model, 64000) if rag else None)
    original_fresh, original_ask = assistance.ensure_fresh, LLMClient.ask
    def caller_check():
        checks.append("caller")
        if generated and abort == "caller":
            raise TimeoutError("private callback secret; must not retry")
    def rag_check(corpus):
        checks.append("rag")
        if generated and abort == "rag":
            raise TimeoutError("private evidence secret; must not retry")
        original_fresh(corpus)
    def ask(client, *args, **kwargs):
        callbacks.append(kwargs.get("consistency_check"))
        return original_ask(client, *args, **kwargs)
    monkeypatch.setattr(assistance, "ensure_fresh", rag_check)
    monkeypatch.setattr(LLMClient, "ask", ask)
    options = {"consistency_check": caller_check} if caller else {}
    outcome = service.execute(prepared, service.authorize(prepared, explicit_action=True), **options)
    assert len(callbacks) == 1
    assert (callbacks[0] is None) == (not rag and not caller)
    assert ("caller" in checks) == caller and ("rag" in checks) == rag
    assert len(generated) == 1
    assert outcome.result.status is (c.CompletionStatus.FAILED if abort else c.CompletionStatus.COMPLETED)
    if abort:
        assert outcome.diagnostics == ("execution_consistency_failed",)
        assert not outcome.result.answer and not outcome.result.citations
        assert "private" not in repr(outcome) and "secret" not in repr(outcome)


@pytest.mark.parametrize("transition", ["hit", "publication"])
def test_l4_r1_shared_callback_rejects_cache_success(tmp_path, monkeypatch, transition):
    from core.llm.cache import DiskCache
    service, calls = setup(tmp_path, persistent=True)
    service.config = replace(service.config, max_retries=2)
    prepared = service.prepare(service.request("Question", request_id="r1-cache"))
    auth = service.authorize(prepared, explicit_action=True)
    if transition == "hit":
        assert service.execute(prepared, auth).result.status is c.CompletionStatus.COMPLETED
        calls.clear()
    stale, seen = [], []
    method = "get" if transition == "hit" else "set"
    original = getattr(DiskCache, method)
    def boundary(cache, *args, **kwargs):
        result = original(cache, *args, **kwargs)
        assert result is not None
        seen.append((cache, args[0]))
        stale.append(True)
        return result
    monkeypatch.setattr(DiskCache, method, boundary)
    def check():
        if stale:
            raise TimeoutError("private callback failure must be sanitized")
    outcome = service.execute(prepared, auth, consistency_check=check)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.diagnostics == ("execution_consistency_failed",)
    assert not outcome.result.answer and "private" not in repr(outcome)
    assert len(calls) == (0 if transition == "hit" else 1) and len(seen) == 1
    if transition == "publication":
        cache, key = seen[0]
        assert cache.get(key) is None


@pytest.mark.parametrize("field", ["question", "persona", "custom_system", "context", "profile", "model",
    "temperature", "top_p", "stop_sequences", "max_output_tokens", "timeout_s", "deadline_s", "max_retries",
    "cache_ttl_s", "cache_quota_bytes", "use_cache", "family", "payload", "state"])
def test_every_meaningful_edit_rejects_old_consent_before_provider(tmp_path, field):
    service, calls = setup(tmp_path)
    request = service.request("Question", request_id="q")
    prepared = service.prepare(request)
    auth = service.authorize(prepared, explicit_action=True)
    if field in {"question", "custom_system"}:
        prepared = service.prepare(replace(request, **{field: "changed"}))
    elif field == "persona":
        prepared = service.prepare(replace(request, persona=replace(request.persona, system_text="changed")))
    elif field == "context":
        prepared = service.prepare(replace(request, context_handles=("x",)), context=(SuppliedContext("x", "data"),))
    elif field in {"profile", "model"}:
        profile = replace(request.profile, profile_id="changed") if field == "profile" else replace(
            request.profile, generation=replace(request.profile.generation, model=c.ModelIdentity("changed")))
        prepared = service.prepare(replace(request, profile=profile))
    elif field == "max_output_tokens":
        prepared = service.prepare(replace(request, max_output_tokens=55))
    elif field == "family":
        prepared = service.prepare(request, family="study")
    elif field == "payload":
        prepared = replace(prepared, preview=replace(prepared.preview, serialized_messages="forged"))
    elif field == "state":
        service.state.put(replace(DEFAULT_PERSONA, persona_id="custom"))
    else:
        values = dict(temperature=0.2, top_p=0.8, stop_sequences=("END",), timeout_s=3.0, deadline_s=4.0,
                      max_retries=1, cache_ttl_s=90.0, cache_quota_bytes=500, use_cache=True)
        service.config = replace(service.config, **{field: values[field]})
    outcome = service.execute(prepared, auth)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert not calls


def test_cache_hit_still_requires_current_authorization(tmp_path, monkeypatch):
    service, calls = setup(tmp_path, persistent=True)
    prepared = service.prepare(service.request("Question", request_id="q"))
    auth = service.authorize(prepared, explicit_action=True)
    assert service.execute(prepared, auth).cached is False
    assert service.execute(prepared, auth).cached is True
    assert len(calls) == 1
    from core.llm.cache import DiskCache
    monkeypatch.setattr(DiskCache, "get", lambda *a: pytest.fail("unauthorized lookup"))
    outcome = service.execute(prepared, None)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.cached is None


def test_sanitized_failure_uses_l1_terminal_metadata(tmp_path):
    class Failing(FakeProvider):
        def generate(self, **kwargs):
            raise RuntimeError("secret provider body not for display")
    service, _ = setup(tmp_path, factory=lambda r: Failing(r, []))
    prepared = service.prepare(service.request("Question", request_id="q"))
    outcome = service.execute(prepared, service.authorize(prepared, explicit_action=True))
    assert outcome.diagnostics == ("provider_failure",)
    assert "secret provider" not in repr(outcome)
    assert outcome.result.usage.wall_seconds >= 0
    assert outcome.result.provenance.actual is None
    assert len(outcome.result.provenance.attempted) == 1


def test_cancel_discards_late_result_and_next_request_uses_fresh_client(tmp_path):
    entered, release, ended = threading.Event(), threading.Event(), threading.Event()
    providers = []
    class Blocking(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            try:
                assert release.wait(3)
                return super().generate(**kwargs)
            finally:
                ended.set()
    def factory(route):
        provider = Blocking(route, []) if not providers else FakeProvider(route, [])
        providers.append(provider)
        return provider
    service, _ = setup(tmp_path, persistent=True, factory=factory)
    prepared = service.prepare(service.request("Question", request_id="q"))
    auth = service.authorize(prepared, explicit_action=True)
    token, outcomes = CancellationToken(), []
    thread = threading.Thread(target=lambda: outcomes.append(service.execute(prepared, auth, cancellation=token)))
    thread.start()
    try:
        assert entered.wait(2)
        service.cancel(token)
        thread.join(2)
        assert not thread.is_alive()
        assert outcomes[0].result.status is c.CompletionStatus.CANCELLED
        release.set()
        assert ended.wait(2)
        outcome = service.execute(prepared, auth)
        assert outcome.result.status is c.CompletionStatus.COMPLETED and outcome.cached is False
        assert len(providers) == 2
    finally:
        release.set()
        thread.join(3)


def test_persona_precedence_no_project_and_upgrade_preservation(tmp_path, monkeypatch):
    service, _ = setup(tmp_path, project=True)
    for name in ("user", "project", "request"):
        service.state.put(replace(DEFAULT_PERSONA, persona_id=name))
    user = service.state.read(c.StateOwner.USER)
    user["defaults"]["persona"] = "user"
    service.state.save(c.StateOwner.USER, user)
    project = service.state.read(c.StateOwner.PROJECT)
    project["selection"]["persona"] = "project"
    service.state.save(c.StateOwner.PROJECT, project)
    assert service.request("Q", request_id="q").persona.persona_id == "project"
    assert service.request("Q", request_id="q", persona_id="request").persona.persona_id == "request"
    before = service.state.export(c.StateOwner.USER)
    loc = service.state.locations
    service.state = StateStore(StateLocations.resolve(user_root=loc.user, installation_root=tmp_path / "upgraded"))
    monkeypatch.chdir(tmp_path)
    request = service.request("Q", request_id="q")
    assert request.persona.persona_id == "user" and request.project is None
    service.prepare(request)
    assert service.state.export(c.StateOwner.USER) == before
    assert not (tmp_path / "upgraded").exists()


@pytest.mark.parametrize("kind,ownership,mode,allowed,family", [
    (c.ArtifactKind.PYTHON, c.ArtifactOwnership.USER, c.Mode.STANDARD, False, "python"),
    (c.ArtifactKind.PYTHON, c.ArtifactOwnership.USER, c.Mode.ADVANCED, True, "python"),
    (c.ArtifactKind.MODELSPEC, c.ArtifactOwnership.DECLARATIVE, c.Mode.STANDARD, True, "modelspec_linear"),
    (c.ArtifactKind.PYTHON, c.ArtifactOwnership.GENERATED, c.Mode.ADVANCED, False, "python"),
])
def test_source_policy_unchanged(tmp_path, kind, ownership, mode, allowed, family):
    service, calls = setup(tmp_path)
    request = service.request("Draft", request_id="q", intent=c.Intent.CREATE, mode=mode,
                              target=c.ArtifactTarget("selected", kind, ownership))
    prepared = service.prepare(request, family=family)
    if allowed:
        assert service.authorize(prepared, explicit_action=True).explicit_action
    else:
        with pytest.raises(AssistanceError):
            service.authorize(prepared, explicit_action=True)
    assert not calls


@pytest.mark.parametrize("suffix,kind,intent,gui_mode,family,diagnostic", [
    (".modelspec", c.ArtifactKind.MODELSPEC, c.Intent.TECHNICAL_REVIEW, "review", "python", "target_prompt_family_mismatch"),
    (".modelspec", c.ArtifactKind.MODELSPEC, c.Intent.CREATE, "create", "python", "target_prompt_family_mismatch"),
    (".experimentspec", c.ArtifactKind.EXPERIMENTSPEC, c.Intent.CREATE, "create", "python", "target_prompt_family_mismatch"),
    (".experimentspec", c.ArtifactKind.EXPERIMENTSPEC, c.Intent.TECHNICAL_REVIEW, "review", "python", "target_prompt_family_mismatch"),
    (".ipynb", c.ArtifactKind.NOTEBOOK, c.Intent.CREATE, "create", "python", "target_prompt_family_mismatch"),
    (".ipynb", c.ArtifactKind.NOTEBOOK, c.Intent.REFINE, "modify", "python", "target_prompt_family_mismatch"),
    (".ipynb", c.ArtifactKind.NOTEBOOK, c.Intent.CREATE, "create", "question", "target_prompt_intent_mismatch"),
    (".ipynb", c.ArtifactKind.NOTEBOOK, c.Intent.REFINE, "modify", "question", "target_prompt_intent_mismatch"),
    (".modelspec", c.ArtifactKind.MODELSPEC, c.Intent.TECHNICAL_REVIEW, "review", None, "explicit_model_family_required"),
    (".ipynb", c.ArtifactKind.NOTEBOOK, c.Intent.EXPLAIN, "explain", "python", "target_prompt_family_mismatch"),
])
def test_core_workbench_reject_same_incompatible_selection(
        tmp_path, monkeypatch, suffix, kind, intent, gui_mode, family, diagnostic):
    import socket

    from gui.pyxcybsim_workbench.services.llm_assist_service import plan_llm_draft
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmAssistRequest, LlmDraftStatus

    def forbidden(*args, **kwargs):
        pytest.fail("provider, credential or network during preparation")

    service, calls = setup(tmp_path, factory=forbidden)
    service._credential_resolver = forbidden
    monkeypatch.setattr(socket, "create_connection", forbidden)
    path = tmp_path / ("selected" + suffix)
    path.write_text("{}", encoding="utf-8")
    owner = (c.ArtifactOwnership.USER if kind is c.ArtifactKind.NOTEBOOK
             else c.ArtifactOwnership.DECLARATIVE)
    request = service.request("Draft/review", request_id="q", intent=intent, mode=c.Mode.ADVANCED,
        target=c.ArtifactTarget(str(path), kind, owner))
    with pytest.raises(AssistanceError) as error:
        service.prepare(request, **({} if family is None else {"family": family}))
    result = plan_llm_draft(LlmAssistRequest(mode=gui_mode, target_path=path,
        prompt_family=family, assistance_mode=c.Mode.ADVANCED, target_ownership=owner))
    assert result.status is LlmDraftStatus.BLOCKED
    assert result.diagnostics == (error.value.code,) == (diagnostic,)
    assert result.metadata["provider_execution"] is False
    assert not calls


@pytest.mark.parametrize("kind,suffix,owner,mode,family", [
    (c.ArtifactKind.MODELSPEC, ".modelspec", c.ArtifactOwnership.DECLARATIVE, c.Mode.STANDARD, "modelspec_linear"),
    (c.ArtifactKind.MODELSPEC, ".modelspec", c.ArtifactOwnership.DECLARATIVE, c.Mode.STANDARD, "modelspec_nonlinear"),
    (c.ArtifactKind.EXPERIMENTSPEC, ".experimentspec", c.ArtifactOwnership.DECLARATIVE, c.Mode.STANDARD, "experimentspec"),
    (c.ArtifactKind.EXPERIMENTSPEC, ".experimentspec", c.ArtifactOwnership.DECLARATIVE, c.Mode.STANDARD, "experimentspec_baseline"),
    (c.ArtifactKind.PYTHON, ".py", c.ArtifactOwnership.USER, c.Mode.ADVANCED, "python"),
    (c.ArtifactKind.PYTHON, ".py", c.ArtifactOwnership.USER, c.Mode.ADVANCED, None),
    (c.ArtifactKind.EXPERIMENTSPEC, ".experimentspec", c.ArtifactOwnership.DECLARATIVE, c.Mode.STANDARD, None),
])
@pytest.mark.parametrize("intent,gui_mode", [
    (c.Intent.CREATE, "create"), (c.Intent.REFINE, "modify"),
    (c.Intent.TECHNICAL_REVIEW, "review"), (c.Intent.EXPLAIN, "explain"),
    (c.Intent.SCIENTIFIC_REVIEW, "analyze"),
])
def test_core_workbench_valid_artifact_intent_matrix(tmp_path, kind, suffix, owner, mode, family, intent, gui_mode):
    from gui.pyxcybsim_workbench.services.llm_assist_service import plan_llm_draft
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmAssistRequest
    service, calls = setup(tmp_path)
    path = tmp_path / ("selected" + suffix)
    path.write_text("selected source text", encoding="utf-8")
    request = service.request("Draft/review", request_id="q", intent=intent, mode=mode,
        target=c.ArtifactTarget(str(path), kind, owner))
    prepared = service.prepare(request, **({} if family is None else {"family": family}))
    result = plan_llm_draft(LlmAssistRequest(mode=gui_mode, target_path=path,
        prompt_family=family, assistance_mode=mode, target_ownership=owner))
    assert not prepared.preview.diagnostics
    assert service.authorize(prepared, explicit_action=True).explicit_action
    assert result.ok and not result.diagnostics
    assert tuple(p.label for p in prepared.composition.prompts) == tuple(
        p.label for p in result.plan.prompt_bundle.prompt_layers)
    assert not calls


@pytest.mark.parametrize("intent,gui_mode", [
    (c.Intent.TECHNICAL_REVIEW, "review"), (c.Intent.EXPLAIN, "explain"),
    (c.Intent.SCIENTIFIC_REVIEW, "analyze"),
])
def test_core_workbench_notebook_read_only_question_family(tmp_path, intent, gui_mode):
    from gui.pyxcybsim_workbench.services.llm_assist_service import plan_llm_draft
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmAssistRequest
    service, calls = setup(tmp_path)
    path = tmp_path / "selected.ipynb"
    path.write_text('{"cells": []}', encoding="utf-8")
    request = service.request("Review notebook text", request_id="q", intent=intent, mode=c.Mode.ADVANCED,
        target=c.ArtifactTarget(str(path), c.ArtifactKind.NOTEBOOK, c.ArtifactOwnership.USER))
    prepared = service.prepare(request, family=None)
    result = plan_llm_draft(LlmAssistRequest(mode=gui_mode, target_path=path,
        assistance_mode=c.Mode.ADVANCED, target_ownership=c.ArtifactOwnership.USER))
    assert result.ok and not prepared.preview.diagnostics
    assert service.authorize(prepared, explicit_action=True).explicit_action
    assert [p.label for p in prepared.composition.prompts] == ["project_contract"]
    assert [p.label for p in result.plan.prompt_bundle.prompt_layers] == ["project_contract"]
    assert not calls


@pytest.mark.parametrize("mode,owner,diagnostic", [
    (c.Mode.STANDARD, c.ArtifactOwnership.USER, "advanced_user_owned_target_required"),
    (c.Mode.ADVANCED, c.ArtifactOwnership.UNKNOWN, "advanced_user_owned_target_required"),
    (c.Mode.ADVANCED, c.ArtifactOwnership.GENERATED, "generated_artifact_redirect_to_source"),
])
def test_core_workbench_share_l0_ownership_disposition(tmp_path, mode, owner, diagnostic):
    from gui.pyxcybsim_workbench.services.llm_assist_service import plan_llm_draft
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmAssistRequest, LlmDraftStatus
    service, calls = setup(tmp_path)
    path = tmp_path / "selected.py"
    path.write_text("# selected source", encoding="utf-8")
    request = service.request("Draft", request_id="q", intent=c.Intent.REFINE, mode=mode,
        target=c.ArtifactTarget(str(path), c.ArtifactKind.PYTHON, owner))
    prepared = service.prepare(request, family="python")
    result = plan_llm_draft(LlmAssistRequest(mode="modify", target_path=path,
        prompt_family="python", assistance_mode=mode, target_ownership=owner))
    assert result.status is LlmDraftStatus.BLOCKED
    assert result.diagnostics == prepared.preview.diagnostics == (diagnostic,)
    with pytest.raises(AssistanceError, match="authorization_rejected"):
        service.authorize(prepared, explicit_action=True)
    assert not calls


@pytest.mark.parametrize("kind,family", [
    (c.ArtifactKind.MODELSPEC, "modelspec_linear"),
    (c.ArtifactKind.EXPERIMENTSPEC, "experimentspec"),
])
def test_new_destination_core_preview_equals_executed_payload(tmp_path, kind, family):
    constructed, calls = [], []

    def factory(route):
        constructed.append(route)
        return FakeProvider(route, calls)

    service, _ = setup(tmp_path, factory=factory)
    path = tmp_path / ("new." + kind.value)
    assert not path.exists()
    request = service.request("Propose new declaration", request_id="q", intent=c.Intent.CREATE,
        target=c.ArtifactTarget(str(path), kind, c.ArtifactOwnership.DECLARATIVE))
    prepared = service.prepare(request, family=family)
    assert not constructed and not calls and not path.exists()
    payload = json.loads(prepared.preview.serialized_messages)
    assert json.loads(payload["user"])["context"] == []
    outcome = service.execute(prepared, service.authorize(prepared, explicit_action=True))
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    assert len(constructed) == len(calls) == 1
    sent = dict(system=calls[0]["system"], user=calls[0]["user"], model=calls[0]["model"], cache=False,
        parameters={k: calls[0][k] for k in ("max_output_tokens", "temperature", "top_p", "stop_sequences")})
    from core.llm.messages import body, transport_binding
    projection = prepared.preview.message_projections[0]
    assert projection.mode == "legacy_text" and projection.wire_scope == "adapter_input"
    assert json.loads(body(prepared.message_plan, projection, prepared.message_rules[0])) == {
        key: value for key, value in sent.items() if key != "cache"}
    sent["transport"] = transport_binding(prepared.message_plan, prepared.preview.message_projections)
    assert serialized_payload(c.Operation.GENERATION, sent) == prepared.preview.serialized_messages
    assert not path.exists()


def test_forbidden_persona_actions_rag_and_missing_context(tmp_path):
    service, _ = setup(tmp_path)
    request = service.request("Q", request_id="q")
    widening = replace(request, persona=replace(request.persona, requested_actions=(c.Action.INVOKE_TOOL,)))
    with pytest.raises(AssistanceError):
        service.authorize(service.prepare(widening), explicit_action=True)
    for changed in (replace(request, rag_requested=True), replace(request, context_handles=("missing",))):
        with pytest.raises(AssistanceError):
            service.prepare(changed)


def test_preview_selection_no_factory_credential_network_or_payload_storage(tmp_path, monkeypatch):
    service, _ = setup(tmp_path, persistent=True)
    def forbidden(*args, **kwargs):
        pytest.fail("hidden provider, credential or network operation")
    service._route_factory = forbidden
    service._credential_resolver = forbidden
    import socket
    monkeypatch.setattr(socket, "create_connection", forbidden)
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.is_file())
    service.selections()
    request = service.request("Q", request_id="q")
    service.prepare(request)
    after = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.is_file())
    assert before == after


def test_project_privacy_revocation_invalidates_authorization(tmp_path):
    service, calls = setup(tmp_path, project=True, persistent=True)
    request = service.request("Q", request_id="q")
    prepared = service.prepare(request)
    auth = service.authorize(prepared, explicit_action=True)
    project = service.state.read(c.StateOwner.PROJECT)
    project["context_policy"]["persistent_payloads"] = False
    service.state.save(c.StateOwner.PROJECT, project)
    assert service.execute(prepared, auth).result.status is c.CompletionStatus.FAILED
    assert not calls
    refreshed = service.prepare(request)
    assert json.loads(refreshed.preview.serialized_messages)["cache"] is False


def test_hybrid_generation_requires_explicit_remote_consent_and_no_embeddings(tmp_path):
    service, calls = setup(tmp_path)
    request = service.request("Q", request_id="q")
    route = replace(request.profile.generation, runtime=c.RuntimeIdentity("fixture", "1",
        "https://example.test", c.Locality.REMOTE, "fixture trust", False, True))
    profile = replace(request.profile, generation=route, kind=c.ProfileKind.HYBRID, allow_remote_egress=True)
    user = service.state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = True
    service.state.save(c.StateOwner.USER, user)
    prepared = service.prepare(replace(request, profile=profile))
    with pytest.raises(AssistanceError):
        service.authorize(prepared, explicit_action=True)
    outcome = service.execute(prepared, service.authorize(prepared, explicit_action=True, remote_egress_confirmed=True))
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    assert len(calls) == 1 and prepared.preview.routes == (route,)


def test_product_injection_descriptor_must_match_authorized_route(tmp_path):
    service, _ = setup(tmp_path, factory=lambda route: FakeProvider(
        replace(route, model=c.ModelIdentity("other")), []))
    prepared = service.prepare(service.request("Q", request_id="q"))
    result = service.execute(prepared, service.authorize(prepared, explicit_action=True))
    assert result.diagnostics == ("provider_configuration_invalid",)


def test_core_import_without_optional_interfaces_or_sdks():
    code = '''
import importlib.abc, sys, socket
class Reject(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'PySide6','PyQt6','IPython','ipywidgets','jupyter_ai','openai','groq','google','httpx'}:
            raise AssertionError(fullname)
sys.meta_path.insert(0, Reject())
socket.socket = lambda *a, **k: (_ for _ in ()).throw(AssertionError('network'))
from core.llm import AssistanceService, AINavigator
from core.llm.prompts import PromptCatalog
from core.llm.contracts import Intent
PromptCatalog().list_families()
PromptCatalog().select('python', Intent.QUESTION)
AINavigator(model='explicit-model')
'''
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr

"""Deliberate connection tests reuse authorization/client with fake providers."""
import json
from dataclasses import replace
from uuid import uuid4

import pytest

from core.llm import contracts as c
from core.llm.client import CancellationToken
from core.llm.prompts import PromptResource
from core.llm.providers.base import IncompleteGeneration, ProviderDiagnostic
from core.llm.state import StateError
from tests.gui.test_workbench_llm_execution import FakeProvider, setup

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("selection", ["user", "project"])
def test_r1_connection_payload_excludes_selected_persona(tmp_path, selection):
    """Inspect the provider input, not just the dialog's description."""
    adapter, calls = setup(tmp_path)
    service = adapter.service
    for name in ("user", "project"):
        value = c.Persona(name, "1", name + " persona", "PRIVATE_" + name.upper() + "_PERSONA",
            (c.Intent.QUESTION,), "PRIVATE_CONTEXT_POLICY", "PRIVATE_OUTPUT_POLICY",
            c.Provenance("synthetic", "fixture", "synthetic"))
        service.state.put(value)
    user = service.state.read(c.StateOwner.USER)
    user["defaults"]["persona"] = "user"
    service.state.save(c.StateOwner.USER, user)
    if selection == "project":
        project = service.state.read(c.StateOwner.PROJECT)
        project["selection"]["persona"] = "project"
        service.state.save(c.StateOwner.PROJECT, project)
    assert service.request("Ordinary question", request_id="control").persona.persona_id == selection
    before = service._state_snapshot()
    prepared = service.prepare_connection("fixture", "generation")
    auth = service.authorize(prepared, explicit_action=True)
    result = service.execute_connection(prepared, auth)
    assert "test completed" in result
    assert len(calls) == 1
    operation, actual = calls[0]
    wire = json.dumps(actual)
    (tmp_path / "r1-provider-input.json").write_text(wire, encoding="utf-8")
    print("R1_PROVIDER_INPUT=" + str(tmp_path / "r1-provider-input.json"))
    assert "PRIVATE_" not in wire
    preview = json.loads(prepared.preview.serialized_messages)
    assert (operation, actual["model"], actual["system"], actual["user"]) == (
        "generation", preview["model"], preview["system"], preview["user"])
    assert service._state_snapshot() == before


@pytest.mark.parametrize("operation", ["generation", "embedding"])
def test_r1_connection_fixed_content_and_preview_wire_identity(tmp_path, operation):
    from core.llm.state import Conversation, HistoryTurn

    adapter, calls = setup(tmp_path, persistent=True)
    service = adapter.service
    source = adapter.project / "private.py"
    source.write_text("PRIVATE_SOURCE_ATTACHMENT_ARTIFACT", encoding="utf-8")
    evidence = adapter.project / "private-evidence.md"
    evidence.write_text("PRIVATE_RAG_EVIDENCE", encoding="utf-8")
    # Real saved history is present, but is never a test input.
    service.state.migrate(c.StateOwner.USER, target_version=3)
    service.state.configure_history(adapter.project, enabled=True)
    record = replace(Conversation.new(adapter.project), turns=(
        HistoryTurn(str(uuid4()), "history", "user", "PRIVATE_HISTORY", "completed"),
        HistoryTurn(str(uuid4()), "history", "assistant", "PRIVATE_SCIENTIFIC_MEMORY_ORIGIN", "completed")))
    service.state.save_conversation(record)
    service.config = replace(service.config, system="PRIVATE_CUSTOM_SYSTEM", stop_sequences=("PRIVATE_STOP",))
    class PrivateCatalog:
        def select(self, *_):
            return (PromptResource("private", "private", "private", "private", "PRIVATE_TASK_PROMPT"),)
    service.catalog = PrivateCatalog()
    before = service._state_snapshot()
    history_before = service.state.read_conversation(adapter.project, record.conversation_id)
    prepared = service.prepare_connection("fixture", operation)
    assert prepared == service.prepare_connection("fixture", operation)
    request = prepared.preview.request
    assert request.persona.persona_id == "connection_test"
    assert request.custom_system == "" and request.context_handles == () and request.target is None
    assert not request.rag_requested and prepared.preview.context.items == ()
    if operation == "generation":
        generation = prepared.generation
        assert generation.supplied_context == generation.sources == ()
        assert generation.memory is generation.conversation is generation.evidence is None
        assert generation.composition.prompts == ()
    assert not calls
    result = service.execute_connection(prepared, service.authorize(prepared, explicit_action=True))
    assert "test completed" in result
    assert len(calls) == 1
    actual_operation, actual = calls[0]
    preview = json.loads(prepared.preview.serialized_messages)
    assert actual_operation == operation and actual["model"] == preview["model"]
    expected_route = request.profile.generation if operation == "generation" else request.profile.embedding
    assert prepared.preview.routes[0] == expected_route
    assert actual["model"] == ("fixture" if operation == "generation" else "vectors")
    if operation == "generation":
        assert {key: actual[key] for key in ("system", "user")} == {key: preview[key] for key in ("system", "user")}
        assert {key: actual.get(key) for key in preview["parameters"]} == preview["parameters"]
        assert json.loads(actual["user"])["context"] == []
    else:
        assert actual["texts"] == preview["texts"] == ["PyxCybSim connection test."]
    assert "PRIVATE_" not in json.dumps(actual) + prepared.preview.serialized_messages
    receipt = dict(operation=operation, preview=preview, actual=actual,
        route_endpoint=expected_route.runtime.endpoint, model=expected_route.model.requested,
        preview_hash=prepared.preview.preview_hash)
    (tmp_path / "r1-exact-preview-provider.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("R1_EXACT_PREVIEW_PROVIDER=" + str(tmp_path / "r1-exact-preview-provider.json"))
    assert service._state_snapshot() == before
    assert service.state.read_conversation(adapter.project, record.conversation_id) == history_before


def test_r1_connection_content_ignores_persona_changes_and_shadowed_builtin(tmp_path):
    adapter, _ = setup(tmp_path, project=False)
    service = adapter.service
    first = service.prepare_connection("fixture", "generation")
    for identity in ("connection_test", "scientific_assistant"):
        service.state.put(c.Persona(identity, "1", "Private", "PRIVATE_SHADOWED_PERSONA",
            (c.Intent.QUESTION,), "PRIVATE_CONTEXT", "PRIVATE_OUTPUT", c.Provenance("synthetic", "fixture", "hash")))
    user = service.state.read(c.StateOwner.USER)
    user["defaults"]["persona"] = "connection_test"
    service.state.save(c.StateOwner.USER, user)
    before = service._state_snapshot()
    second = service.prepare_connection("fixture", "generation")
    assert first.preview.serialized_messages == second.preview.serialized_messages
    assert first.preview.authorization_epoch != second.preview.authorization_epoch
    assert second.preview.request.persona.system_text != "PRIVATE_SHADOWED_PERSONA"
    assert service._state_snapshot() == before


@pytest.mark.parametrize("remote", [False, True])
@pytest.mark.parametrize("operation", ["generation", "embedding"])
def test_probe_consent_independent_routes_and_no_persistence(tmp_path, remote, operation):
    adapter, calls = setup(tmp_path, persistent=True, remote=remote, project=False)
    service = adapter.service
    before = service.state.export(c.StateOwner.USER)
    prepared = service.prepare_connection("fixture", operation)
    assert not calls
    assert '"cache":false' in prepared.preview.serialized_messages
    assert prepared.preview.context.items == ()
    if remote:
        with pytest.raises(ValueError, match="authorization"):
            service.authorize(prepared, explicit_action=True)
    with pytest.raises(ValueError, match="authorization"):
        service.execute_connection(prepared, None)
    assert not calls
    auth = service.authorize(prepared, explicit_action=True, remote_egress_confirmed=remote)
    result = service.execute_connection(prepared, auth)
    assert "test completed" in result, result
    assert "unqualified" in result
    assert [call[0] for call in calls] == [operation]
    if operation == "generation":
        assert json.loads(prepared.preview.serialized_messages)["parameters"]["max_output_tokens"] == 32
        assert calls[0][1]["max_output_tokens"] == 32
    assert service.state.export(c.StateOwner.USER) == before
    assert not service.state.cache_root().exists()


@pytest.mark.parametrize("reason, expected", [
    ("max_output_tokens", "Connection verified."),
    ("content_filter", "Connection test did not complete."),
    ("unspecified", "Connection test did not complete."),
])
def test_probe_output_limit_distinguishes_response_from_completion(tmp_path, reason, expected):
    calls = []

    class Truncated(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            raise IncompleteGeneration(reason=reason,
                usage=c.Usage(output_tokens=kwargs["max_output_tokens"]), visible_text="Synthetic partial answer")

    adapter, _ = setup(tmp_path, factory=lambda route: Truncated(route, calls))
    service = adapter.service
    prepared = service.prepare_connection("fixture", "generation")
    result = service.execute_connection(prepared, service.authorize(prepared, explicit_action=True))
    assert result.startswith(expected)
    if reason == "max_output_tokens":
        assert "output limit" in result and "before completing" in result
    assert "Synthetic partial answer" not in result
    assert len(calls) == 1 and calls[0]["max_output_tokens"] == 32


@pytest.mark.parametrize("operation", ["generation", "embedding"])
@pytest.mark.parametrize("transition", ["cancel", "profile", "project", "failure", "construct"])
def test_probe_cancellation_stale_denial_and_safe_failure(tmp_path, operation, transition):
    calls = []
    class Failure(FakeProvider):
        def generate(self, **kwargs):
            raise ProviderDiagnostic("credential_missing")
        def embed(self, **kwargs):
            raise ProviderDiagnostic("credential_missing")
    adapter, _ = setup(tmp_path, remote=True, factory=lambda r: Failure(r, calls) if transition == "failure" else FakeProvider(r, calls))
    service = adapter.service
    prepared = service.prepare_connection("fixture", operation)
    auth = service.authorize(prepared, explicit_action=True, remote_egress_confirmed=True)
    token = CancellationToken()
    if transition == "cancel":
        token.cancel()
    elif transition == "profile":
        p, _ = service.state.selected_profile()
        service.state.put(replace(p, generation=replace(p.generation, model=c.ModelIdentity("changed"))))
    elif transition == "project":
        data = service.state.read(c.StateOwner.PROJECT)
        data["context_policy"]["allow_remote"] = False
        service.state.save(c.StateOwner.PROJECT, data)
    elif transition == "construct":
        def factory(route):
            p, _ = service.state.selected_profile()
            service.state.put(replace(p, embedding=replace(p.embedding, model=c.ModelIdentity("changed"))))
            return FakeProvider(route, calls)
        service._route_factory = factory
    if transition in {"profile", "project"}:
        with pytest.raises((ValueError, StateError)):
            service.execute_connection(prepared, auth, cancellation=token)
    else:
        result = service.execute_connection(prepared, auth, cancellation=token)
        assert "did not complete" in result, result
    assert not calls


@pytest.mark.parametrize("operation", ["generation", "embedding"])
def test_provider_exception_does_not_leak_into_test_result_or_logs(tmp_path, caplog, operation):
    secret = "Bearer synthetic-sensitive-not-real"
    class Failure(FakeProvider):
        def generate(self, **kwargs):
            raise RuntimeError(secret)
        def embed(self, **kwargs):
            raise RuntimeError(secret)
    adapter, _ = setup(tmp_path, factory=lambda r: Failure(r, []))
    service = adapter.service
    prepared = service.prepare_connection("fixture", operation)
    result = service.execute_connection(prepared, service.authorize(prepared, explicit_action=True))
    assert "did not complete" in result
    assert secret not in result + caplog.text + service.state.export(c.StateOwner.USER)

"""Deliberate connection tests reuse authorization/client with fake providers."""
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.client import CancellationToken
from core.llm.providers.base import ProviderDiagnostic
from core.llm.state import StateError
from tests.gui.test_workbench_llm_execution import FakeProvider, setup

pytestmark = pytest.mark.sandbox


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
    assert service.state.export(c.StateOwner.USER) == before
    assert not service.state.cache_root().exists()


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

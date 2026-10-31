"""Synthetic references, fake resolver boundaries and exact native test targets."""
import sys
from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

import pytest

from core.llm import contracts as c
from core.llm.credentials import (
    MAX_BLOB,
    CredentialError,
    WindowsCredentialStore,
    credential_availability,
    resolve_credential,
)
from core.llm.providers.base import LLMResponse, ProviderDiagnostic
from tests.gui.test_workbench_llm_execution import setup

pytestmark = pytest.mark.sandbox


def test_environment_reference_and_unknown_os_presence(monkeypatch):
    reference = c.CredentialReference(c.CredentialStore.ENVIRONMENT, "PYX_SYNTHETIC")
    monkeypatch.delenv(reference.name, raising=False)
    assert "missing" in credential_availability(reference)
    with pytest.raises(ProviderDiagnostic, match="credential_missing"):
        resolve_credential(reference)
    monkeypatch.setenv(reference.name, "synthetic-not-real")
    assert "present" in credential_availability(reference)
    assert resolve_credential(reference) == "synthetic-not-real"
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(CredentialError, match="unavailable"):
        WindowsCredentialStore()
    reference = replace(reference, store=c.CredentialStore.OS_STORE)
    assert "unavailable" in credential_availability(reference)
    with pytest.raises(ProviderDiagnostic, match="credential_missing"):
        resolve_credential(reference)
    with pytest.raises(ProviderDiagnostic, match="configuration"):
        resolve_credential(replace(reference, store=c.CredentialStore.APPROVED_STORE))


def test_native_windows_synthetic_roundtrip_and_cleanup():
    if sys.platform != "win32":
        pytest.skip("Native Windows Credential Manager only; other platforms explicitly unavailable")
    store = WindowsCredentialStore()
    reference = c.CredentialReference(c.CredentialStore.OS_STORE, "tests/ux2b-" + uuid4().hex)
    try:
        with pytest.raises(CredentialError, match="missing"):
            store.read(reference)
        store.write(reference, "synthetic-αβ-never-a-real-secret")
        assert store.read(reference) == "synthetic-αβ-never-a-real-secret"
        store.write(reference, "synthetic-updated")
        assert store.read(reference) == "synthetic-updated"
        with pytest.raises(CredentialError, match="confirmation"):
            store.delete(reference, confirmed_name="wrong")
        assert store.read(reference) == "synthetic-updated"
        for value in ("", "a\x00b", "x" * (MAX_BLOB + 1), "α" * (MAX_BLOB // 2 + 1)):
            with pytest.raises(CredentialError):
                store.write(reference, value)
    finally:
        store.delete(reference, confirmed_name=reference.name)
    with pytest.raises(CredentialError, match="missing"):
        store.read(reference)


def test_store_write_failure_safe_and_buffer_cleared():
    reference = c.CredentialReference(c.CredentialStore.OS_STORE, "tests/negative")
    store = object.__new__(WindowsCredentialStore)
    observed = []
    def write(pointer, flags):
        observed.append(pointer._obj.CredentialBlob)
        return False
    store._api = SimpleNamespace(CredWriteW=write)
    with pytest.raises(CredentialError, match="^credential_store_write_failed$"):
        store.write(reference, "synthetic-value")
    # The native function's buffer is scrubbed even on failure.
    assert bytes(observed[0][:15]) == b"\x00" * 15


def test_resolver_only_after_authorization_no_secret_in_state_payload_result(tmp_path, monkeypatch, caplog):
    import core.llm.credentials as credentials
    import core.llm.providers as providers
    adapter, _ = setup(tmp_path)
    service = adapter.service
    service._route_factory = None
    p, _ = service.state.selected_profile()
    reference = c.CredentialReference(c.CredentialStore.OS_STORE, "tests/synthetic")
    service.state.put(replace(p, generation=replace(p.generation, credential=reference)))
    events = []
    secret = "synthetic-unique-not-real"
    class Store:
        def read(self, ref):
            assert ref == reference
            events.append("resolve")
            return secret
    class Provider:
        def __init__(self, cfg):
            assert cfg.api_key == secret
            events.append("construct")
        def generate(self, **kwargs):
            assert secret not in str(kwargs)
            events.append("generate")
            return LLMResponse("OK", kwargs["model"], {})
        def close(self):
            pass
    monkeypatch.setattr(credentials, "WindowsCredentialStore", Store)
    monkeypatch.setattr(providers, "LocalHTTPProvider", Provider)
    prepared = service.prepare_connection("fixture", "generation")
    assert events == []
    with pytest.raises(ValueError, match="authorization"):
        service.execute_connection(prepared, None)
    assert events == []
    result = service.execute_connection(prepared, service.authorize(prepared, explicit_action=True))
    assert "completed" in result, result
    assert events == ["resolve", "construct", "generate"]
    for value in (service.state.export(c.StateOwner.USER), str(prepared.preview), result, caplog.text):
        assert secret not in value

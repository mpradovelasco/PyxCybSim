"""Exercise the optional OpenAI SDK in a disposable installed product without network I/O."""

from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import ssl
import sys
from unittest.mock import patch

import core
import httpx
from core.llm import contracts as c
from core.llm.assistance import AssistanceError, AssistanceService
from core.llm.config import LLMConfig
from core.llm.context import ModelBudget
from core.llm.ipython import NativeAssistant
from core.llm.providers.base import ProviderDiagnostic, capabilities
from core.llm.providers.openai_provider import OpenAIProvider
from core.llm.rag import EmbeddingRecipe, SourceSelection, collect, retrieve
from core.llm.state import StateLocations, StateStore


CLOUD = "https://api.openai.com/v1"
LOCAL = "http://127.0.0.1:19431"
GENERATION_MODEL = "gpt-6-luna"
EMBEDDING_MODEL = "text-embedding-3-small"
EVIDENCE = "In this fictional experiment the recorded value of signal ORION is 42.\n"
QUESTION = "What is the recorded value of signal ORION? Cite the selected evidence if present."
FIXTURE_KEY = "offline-fixture-key"


def deny_network(event, _args):
    if event.startswith("socket."):
        raise AssertionError(f"The receipt forbids network I/O ({event})")


def profile(kind):
    runtime = c.RuntimeIdentity("openai", None, CLOUD, c.Locality.REMOTE,
                                "official OpenAI SDK endpoint", remote_tls_verified=True)
    credential = c.CredentialReference(c.CredentialStore.ENVIRONMENT, "OPENAI_API_KEY")
    generation = c.RouteIdentity(
        c.Operation.GENERATION, c.ProviderIdentity("openai", "l1-1", "responses"),
        runtime, c.ModelIdentity(GENERATION_MODEL), capabilities("openai"), credential,
    )
    if kind is c.ProfileKind.CLOUD:
        embedding = c.RouteIdentity(
            c.Operation.EMBEDDING, c.ProviderIdentity("openai", "l1-1", "embeddings"),
            runtime, c.ModelIdentity(EMBEDDING_MODEL), capabilities("openai"), credential,
        )
    else:
        embedding = c.RouteIdentity(
            c.Operation.EMBEDDING, c.ProviderIdentity("local", "httpx-0.28.1", "embeddings"),
            c.RuntimeIdentity("ollama", "0.40.7", LOCAL, c.Locality.LOCAL,
                              "isolated Ollama fixture", no_cloud_forwarding=True),
            c.ModelIdentity("nomic-embed-text:latest"), capabilities("local"),
        )
    return c.ResolvedProfile(f"r3-{kind.value.lower()}", "1", kind, generation, embedding,
                             allow_remote_egress=True)


class OfflineTransport:
    def __init__(self):
        self.calls = []
        self.fail = False

    def send(self, request):
        endpoint = str(request.url)
        payload = request.read()
        body = json.loads(payload)
        assert request.method == "POST"
        assert FIXTURE_KEY.encode() not in payload
        assert len(payload) <= 16_000
        self.calls.append({"endpoint": endpoint, "model": body["model"], "bytes": len(payload),
                           "sha256": sha256(payload).hexdigest(), "body": body})
        if endpoint == CLOUD + "/responses":
            assert body["model"] == GENERATION_MODEL
            assert body["max_output_tokens"] == 192 and body["store"] is False
            assert "tools" not in body and QUESTION.encode() in payload
            if self.fail:
                return httpx.Response(503, json={"error": {"message": "synthetic outage"}})
            response = {"id": "offline", "object": "response", "created_at": 0,
                        "model": GENERATION_MODEL, "status": "completed",
                        "output": [{"type": "message", "id": "m", "status": "completed",
                                    "role": "assistant", "content": [{"type": "output_text",
                                        "text": "42", "annotations": []}]}]}
        else:
            assert endpoint in (CLOUD + "/embeddings", LOCAL + "/v1/embeddings")
            is_remote = endpoint.startswith(CLOUD)
            assert body["model"] == (EMBEDDING_MODEL if is_remote else "nomic-embed-text:latest")
            assert len(body["input"]) == 1 and (
                EVIDENCE in body["input"][0] or QUESTION in body["input"][0]
            )
            response = {"object": "list", "model": body["model"], "data": [
                {"index": 0, "object": "embedding", "embedding": [1.0, 0.0]}]}
        return httpx.Response(200, json=response)


def execute(native, prepared, calls):
    route, = prepared.preview.routes
    remote = route.runtime.locality is c.Locality.REMOTE
    count = len(calls)
    if remote:
        try:
            native.authorize(prepared, explicit_action=True, remote_egress_confirmed=False)
        except AssistanceError as exc:
            assert exc.code == "authorization_rejected"
        else:
            raise AssertionError("An unconfirmed remote operation was authorized")
        assert len(calls) == count
    consent = native.authorize(prepared, explicit_action=True, remote_egress_confirmed=remote)
    output = native.execute(prepared, consent)
    result = getattr(output, "result", output)
    if result.status is c.CompletionStatus.COMPLETED:
        assert len(calls) == count + 1
        assert result.provenance.actual.operation == route.operation
        assert result.provenance.actual.provider.adapter == route.provider.adapter
        assert result.provenance.actual.runtime.endpoint == route.runtime.endpoint
        assert result.provenance.actual.model.requested == route.model.requested
    return result


def exercise(root, *, without_sdk):
    project = root / "synthetic"
    project.mkdir(parents=True)
    (project / "orion.md").write_text(EVIDENCE, encoding="utf-8", newline="\n")
    state = StateStore(StateLocations.resolve(user_root=root / "user", project_root=project))
    cloud, hybrid = map(profile, (c.ProfileKind.CLOUD, c.ProfileKind.HYBRID))
    state.change_profile(state.profile_configuration(), value=cloud, allow_remote=True)
    state.change_profile(state.profile_configuration(), value=hybrid)
    native = NativeAssistant(AssistanceService(state=state, config=LLMConfig(
        timeout_s=3, deadline_s=10, max_retries=0, use_cache=False, use_embed_cache=False,
    )))
    corpus = collect((SourceSelection(str(project), "r3", str(project), "orion.md",
                                      approved_document=True),))
    transport = OfflineTransport()
    calls = transport.calls
    with (
        patch.dict(os.environ, {"OPENAI_API_KEY": FIXTURE_KEY}),
        patch.object(httpx.HTTPTransport, "handle_request",
                     lambda _transport, request: transport.send(request)),
    ):
        request = native.request(QUESTION, profile_id=cloud.profile_id, max_output_tokens=192)
        if without_sdk:
            try:
                native.prepare(request)
            except AssistanceError as exc:
                assert exc.code == "message_serializer_unqualified"
            else:
                raise AssertionError("The cloud message serializer accepted an unavailable SDK")
            assert diagnostic(FIXTURE_KEY) == "provider_sdk_unavailable" and not calls
            return {"missing_sdk": "provider_sdk_unavailable",
                    "preview_rejected": "message_serializer_unqualified", "http_calls": 0}
        assert diagnostic("") == "credential_missing"
        result = execute(native, native.prepare(request), calls)
        assert result.status is c.CompletionStatus.COMPLETED and result.answer == "42"

        for selected in (cloud, hybrid):
            request = native.request(QUESTION, profile_id=selected.profile_id, rag_requested=True,
                                     max_output_tokens=192)
            batch = native.prepare_index(request, corpus, recipe=EmbeddingRecipe(2))
            indexed = execute(native, batch, calls)
            assert indexed.status is c.CompletionStatus.COMPLETED
            if selected is cloud:
                continue
            queried = execute(native, native.prepare_query(request, indexed.index), calls)
            assert queried.status is c.CompletionStatus.COMPLETED
            evidence = retrieve(indexed.index, queried.query)
            assert len(evidence.hits) == 1
            prepared = native.prepare(request, evidence=evidence,
                                      model_budget=ModelBudget(hybrid.generation.model, 12_000))
            assert EVIDENCE.strip() in prepared.preview.serialized_messages
            answer = execute(native, prepared, calls)
            assert answer.status is c.CompletionStatus.COMPLETED and not answer.granted_actions

        transport.fail = True
        prepared = native.prepare(request, evidence=evidence,
                                  model_budget=ModelBudget(hybrid.generation.model, 12_000))
        result = execute(native, prepared, calls)
        assert result.status is c.CompletionStatus.FAILED
        assert len(result.provenance.attempted) == 1 and result.provenance.actual is None

    assert [call["endpoint"] for call in calls] == [
        CLOUD + "/responses", CLOUD + "/embeddings", LOCAL + "/v1/embeddings",
        LOCAL + "/v1/embeddings", CLOUD + "/responses", CLOUD + "/responses",
    ]
    assert EVIDENCE.strip() not in json.dumps(calls[0]["body"])
    assert EVIDENCE.strip() in json.dumps(calls[4]["body"])
    assert all(str(root).lower() not in json.dumps(call["body"]).lower()
               and str(root).lower().replace("\\", "\\\\") not in json.dumps(call["body"]).lower()
               for call in calls)
    assert FIXTURE_KEY not in json.dumps(state.read(c.StateOwner.USER))
    return {"http_calls_intercepted": calls, "consent_denial": True,
            "hybrid_retrieval": True, "missing_credential": "credential_missing",
            "single_transient_attempt": True}


def diagnostic(api_key):
    try:
        OpenAIProvider(api_key=api_key)
    except ProviderDiagnostic as exc:
        return exc.code
    raise AssertionError("An incomplete provider configuration was accepted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True, help="Fresh disposable directory")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--without-sdk", action="store_true")
    args = parser.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    product = Path(sys.executable).resolve().parents[1]
    app = product / "app"
    assert (product / "BUILD-PROVENANCE.json").is_file()
    assert Path(core.__file__).resolve().is_relative_to(app)
    assert Path(httpx.__file__).resolve().is_relative_to(app)
    sdk = importlib.util.find_spec("openai")
    assert (sdk is None) == args.without_sdk
    if sdk:
        from importlib.metadata import version

        assert Path(sdk.origin).resolve().is_relative_to(app)
        assert version("openai") == "2.44.0" and httpx.__version__ == "0.28.1"
    sys.addaudithook(deny_network)
    state = args.state.resolve()
    assert not state.is_relative_to(product)
    state.mkdir()
    report = exercise(state, without_sdk=args.without_sdk)
    report.update({"class": "offline-real-sdk-mocked-http", "python": sys.version.split()[0],
                   "openssl": ssl.OPENSSL_VERSION, "interpreter": str(sys.executable),
                   "core": core.__file__, "sdk": sdk.origin if sdk else None})
    with args.report.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    main()

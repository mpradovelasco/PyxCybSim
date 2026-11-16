"""Bounded real-provider qualification through a disposable installed product.

The default is offline preflight. ``--account-check`` permits only the ordinary
authorized model-listing GET. Billable POSTs additionally require the explicit
``--execute-authorized-real-calls`` switch and a shared campaign budget ledger.
Run with the product's embedded ``python.exe -I -B``; no checkout imports occur.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
from importlib import metadata
import importlib.util
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import runpy
import sys
from unittest.mock import patch
from urllib.parse import urlsplit

import core
import httpx
from core.llm import contracts as c
from core.llm.assistance import AssistanceError, AssistanceService
from core.llm.config import LLMConfig
from core.llm.context import ModelBudget
from core.llm.ipython import NativeAssistant
from core.llm.messages import body as message_body
from core.llm.providers.base import ProviderDiagnostic
from core.llm.providers.openai_provider import OpenAIProvider
from core.llm.rag import EmbeddingRecipe, SourceSelection, collect, retrieve
from core.llm.state import StateLocations, StateStore
from core.runtime_detection import check_llm


_FIXTURES = runpy.run_path(str(Path(__file__).with_name("installed_cloud_acceptance.py")))
API = _FIXTURES["CLOUD"]
GENERATION_MODEL = _FIXTURES["GENERATION_MODEL"]
EMBEDDING_MODEL = _FIXTURES["EMBEDDING_MODEL"]
EVIDENCE = _FIXTURES["EVIDENCE"]
QUESTION = _FIXTURES["QUESTION"]
AUTHORIZATION = "L7-R4 section 7; synthetic installed-product qualification"


class QualificationError(RuntimeError):
    """A fixed diagnostic; never includes an exception body or credential."""


def require(condition, code):
    if not condition:
        raise QualificationError(code)


def local_endpoint(value):
    parts = urlsplit(value)
    require(parts.scheme == "http" and not parts.username and not parts.password
            and not parts.query and not parts.fragment and parts.path in ("", "/v1")
            and parts.port is not None, "local_endpoint_invalid")
    try:
        address = ipaddress.ip_address(parts.hostname)
    except ValueError:
        require(parts.hostname == "localhost", "local_endpoint_not_private")
    else:
        require((address.is_loopback or address.is_private) and not address.is_unspecified,
                "local_endpoint_not_private")
    return value.rstrip("/")


def profiles(endpoint, local_model, local_version):
    cloud = replace(_FIXTURES["profile"](c.ProfileKind.CLOUD), profile_id="r4-cloud")
    hybrid = _FIXTURES["profile"](c.ProfileKind.HYBRID)
    embedding = replace(hybrid.embedding, model=c.ModelIdentity(local_model), runtime=replace(
        hybrid.embedding.runtime, version=local_version, endpoint=local_endpoint(endpoint),
        trust_evidence="Author-owned existing Ollama; explicit private endpoint; no cloud forwarding"))
    return cloud, replace(hybrid, profile_id="r4-hybrid", embedding=embedding)


def safe_usage(value):
    """Keep bounded numeric billing evidence, never provider content."""
    if not isinstance(value, dict):
        return None
    result = {key: value[key] for key in ("input_tokens", "prompt_tokens", "output_tokens", "total_tokens")
              if type(value.get(key)) is int and 0 <= value[key] <= 10_000_000}
    for key, child in (("input_tokens_details", "cached_tokens"),
                       ("output_tokens_details", "reasoning_tokens")):
        details = value.get(key)
        if isinstance(details, dict) and type(details.get(child)) is int and 0 <= details[child] <= 10_000_000:
            result[key] = {child: details[child]}
    return result or None


def safe_model(value):
    if isinstance(value, str) and re.fullmatch(
            r"(?:gpt-6-luna|text-embedding-3-small)(?:-[0-9]{4}-[0-9]{2}-[0-9]{2})?"
            r"|nomic-embed-text:latest", value):
        return value
    return None


def expected_request(prepared):
    preview = prepared.preview
    route, = preview.routes
    if route.operation is c.Operation.GENERATION:
        projection, = preview.message_projections
        rule, = prepared.message_rules
        raw = message_body(prepared.message_plan, projection, rule)
        require(sha256(raw).hexdigest() == projection.wire_sha256, "preview_projection_mismatch")
        return projection.endpoint, raw
    data = json.loads(preview.serialized_messages)
    texts = data["texts"]
    require(data["prefix"] == "" and data["task_type"] is None and len(texts) == 1
            and texts[0] in (EVIDENCE, QUESTION), "embedding_not_synthetic")
    if route.provider.adapter == "openai":
        # openai 2.44.0 Embeddings.create constructs input before model.
        body = {"input": texts, "model": route.model.requested, "encoding_format": "float"}
    else:
        body = {"model": route.model.requested, "input": texts}
    endpoint = route.runtime.endpoint.rstrip("/")
    endpoint += "/embeddings" if endpoint.endswith("/v1") else "/v1/embeddings"
    return endpoint, httpx.Request("POST", endpoint, json=body).content


class CheckedTransport:
    """Observe final HTTPX bytes, reserve, then delegate the original transport.

    No SDK hooks, fake responses, alternate provider or route factory is used.
    The guard is armed only during one explicitly authorized product operation.
    """

    def __init__(self, budget, *, product, state_root, allow_billable=False):
        self.budget, self.product = budget, product
        self.state_root = Path(state_root)
        self.allow_billable = allow_billable
        self.expected = None
        self.purpose = None
        self.calls = []
        self.network_active = False
        self.original = httpx.HTTPTransport.handle_request

    def audit(self, event, _values):
        if event.startswith("socket.") and not self.network_active:
            raise QualificationError("network_outside_authorized_transport")
        if event in {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn"}:
            raise QualificationError("subprocess_forbidden")

    @contextmanager
    def installed(self):
        # _native_create itself owns its per-request verification hook.
        def send(transport, request):
            return self.send(transport, request)
        with patch.object(httpx.HTTPTransport, "handle_request", send):
            yield self

    @contextmanager
    def operation(self, endpoint, raw, purpose, *, method="POST"):
        require(self.expected is None, "transport_already_armed")
        self.expected = (method, endpoint, raw)
        self.purpose = purpose
        count = len(self.calls)
        try:
            yield
            require(len(self.calls) == count + 1, "single_attempt_not_observed")
        finally:
            self.expected = self.purpose = None

    def send(self, transport, request):
        raw = request.read()
        endpoint = str(request.url)
        require(self.expected == (request.method, endpoint, raw), "final_request_preview_mismatch")
        # Disarm before network: any retry or unexpected secondary request fails.
        self.expected = None
        require(len(raw) <= 16_000, "payload_limit")
        secret = os.environ.get("OPENAI_API_KEY", "")
        require(not secret or secret.encode() not in raw, "credential_in_payload")
        decoded = raw.decode("utf-8")
        state = str(self.state_root)
        require(state.casefold() not in decoded.casefold()
                and json.dumps(state)[1:-1].casefold() not in decoded.casefold(), "path_in_payload")
        remote = endpoint.startswith(API + "/")
        reservation = None
        if request.method == "GET":
            require(endpoint == API + "/models" and not raw, "get_route_not_authorized")
        else:
            data = json.loads(raw)
            require(data.get("model") in {GENERATION_MODEL, EMBEDDING_MODEL, "nomic-embed-text:latest"},
                    "model_not_authorized")
            if endpoint.endswith("/responses"):
                require(set(data) <= {"model", "input", "max_output_tokens", "store", "reasoning"}
                        and data.get("max_output_tokens") == 192 and data.get("store") is False
                        and data.get("reasoning") == {"effort": "none"}
                        and QUESTION in decoded, "generation_not_bounded")
            if remote:
                require(self.allow_billable and self.budget is not None, "billable_execution_not_enabled")
                reservation = self.budget.reserve(endpoint, raw, product=self.product, purpose=self.purpose)
        record = dict(method=request.method, endpoint=endpoint, payload_bytes=len(raw),
                      payload_sha256=sha256(raw).hexdigest(), purpose=self.purpose,
                      role="generation" if endpoint.endswith("/responses") else
                           "model_listing" if request.method == "GET" else "embedding",
                      locality="REMOTE" if remote else "LOCAL", authorization=AUTHORIZATION,
                      reservation=reservation, retry_count=0)
        self.calls.append(record)
        self.network_active = True
        try:
            response = self.original(transport, request)
            response.read()
            record["http_status"] = response.status_code
            if request.method != "GET":
                try:
                    data = response.json()
                except ValueError:
                    data = {}
                usage = safe_usage(data.get("usage")) if isinstance(data, dict) else None
                tier = data.get("service_tier") if isinstance(data, dict) else None
                tier = tier if tier in {"default", "standard", "flex", "priority", "fast"} else None
                record.update(usage=usage, processing_tier=tier,
                              response_model=safe_model(data.get("model")) if isinstance(data, dict) else None)
                if reservation:
                    self.budget.complete(reservation, status_code=response.status_code, usage=usage, tier=tier)
            return response
        except Exception:
            if reservation and "http_status" not in record:
                self.budget.complete(reservation, error="transport_exception_body_omitted")
            raise
        finally:
            self.network_active = False


def make_native(root, cloud, hybrid):
    project = root / "synthetic"
    project.mkdir(parents=True)
    (project / "orion.md").write_text(EVIDENCE, encoding="utf-8", newline="\n")
    state = StateStore(StateLocations.resolve(user_root=root / "user", project_root=project))
    state.change_profile(state.profile_configuration(), value=cloud, allow_remote=True)
    state.change_profile(state.profile_configuration(), value=hybrid)
    native = NativeAssistant(AssistanceService(state=state, config=LLMConfig(
        timeout_s=40, deadline_s=55, max_retries=0, use_cache=False, use_embed_cache=False)))
    corpus = collect((SourceSelection(str(project), "r4", str(project), "orion.md",
                                      approved_document=True),))
    return native, corpus


def request(native, profile, *, rag=False):
    return native.request(QUESTION if rag else EVIDENCE + QUESTION,
                          profile_id=profile.profile_id, rag_requested=rag,
                          max_output_tokens=192, reasoning_effort="none")


def missing_sdk_preflight(native, cloud):
    # SDK absence is a serializer gate. An explicit reasoning choice would
    # instead fail the earlier capability gate before checking serialization.
    try:
        native.prepare(replace(request(native, cloud), reasoning_effort=None))
    except AssistanceError as exc:
        require(exc.code == "message_serializer_unqualified", "optional_sdk_wrong_diagnostic")
        return "message_serializer_unqualified; zero dispatch"
    raise QualificationError("optional_sdk_absence_not_enforced")


def preview_receipt(native, prepared):
    p = prepared.preview
    context, exact = native.review(prepared), native.review(prepared, exact=True)
    require(p.preview_hash in context and p.preview_hash in exact
            and json.dumps(p.serialized_messages, ensure_ascii=True) in exact,
            "native_preview_identity_missing")
    endpoint, raw = expected_request(prepared)
    return dict(preview_sha256=p.preview_hash, context_sha256=p.context_hash,
                context_preview_sha256=sha256(context.encode()).hexdigest(),
                exact_preview_sha256=sha256(exact.encode()).hexdigest(),
                wire_sha256=sha256(raw).hexdigest(), wire_bytes=len(raw), endpoint=endpoint,
                operation=p.routes[0].operation.value, model=p.routes[0].model.requested,
                profile=p.request.profile.kind.value)


def route_receipt(route):
    return dict(operation=route.operation.value, provider=route.provider.adapter,
                adapter_version=route.provider.version, endpoint=route.runtime.endpoint,
                locality=route.runtime.locality.value, requested_model=route.model.requested,
                resolved_model=safe_model(route.model.resolved))


def execute(native, prepared, transport, receipts, purpose):
    receipt = preview_receipt(native, prepared)
    route, = prepared.preview.routes
    remote = route.runtime.locality is c.Locality.REMOTE
    if remote:
        try:
            native.authorize(prepared, explicit_action=True, remote_egress_confirmed=False)
        except AssistanceError as exc:
            require(exc.code == "authorization_rejected", "consent_denial_wrong_diagnostic")
        else:
            raise QualificationError("remote_consent_not_required")
    consent = native.authorize(prepared, explicit_action=True, remote_egress_confirmed=remote)
    endpoint, raw = expected_request(prepared)
    with transport.operation(endpoint, raw, purpose):
        outcome = native.execute(prepared, consent)
    result = getattr(outcome, "result", outcome)
    receipt.update(purpose=purpose, completion=result.status.value,
                   attempted_routes=[route_receipt(x) for x in result.provenance.attempted],
                   actual_route=route_receipt(result.provenance.actual) if result.provenance.actual else None,
                   diagnostics=list(getattr(outcome, "diagnostics", ())))
    receipts.append(receipt)
    require(result.status is c.CompletionStatus.COMPLETED, "product_operation_not_completed")
    actual = result.provenance.actual
    require(actual is not None and actual.operation is route.operation
            and actual.provider.adapter == route.provider.adapter
            and actual.runtime.endpoint == route.runtime.endpoint
            and actual.model.requested == route.model.requested, "actual_route_identity_mismatch")
    if route.operation is c.Operation.GENERATION:
        require(bool(result.answer) and not result.granted_actions, "generation_answer_invalid")
        receipt.update(answer_sha256=sha256(result.answer.encode()).hexdigest(),
                       contains_orion_value="42" in result.answer,
                       citations=len(result.citations))
        require(receipt["contains_orion_value"], "synthetic_answer_value_missing")
    return outcome


def account_check(native, cloud, transport):
    service = native.service
    prepared = service.prepare_model_listing(cloud.profile_id)
    consent = service.authorize(prepared, explicit_action=True, remote_egress_confirmed=True)
    with transport.operation(API + "/models", b"", "account-model-availability", method="GET"):
        outcome = service.execute_model_listing(prepared, consent)
    selected = {model: model in outcome.models for model in (GENERATION_MODEL, EMBEDDING_MODEL)}
    return dict(selected_models=selected, endpoint=outcome.endpoint,
                preview_sha256=outcome.preview_hash, other_model_ids="not_recorded")


def qualify(native, corpus, cloud, hybrid, transport, receipts, product_label, local_dimension):
    # Establish the existing private local route before spending on cloud calls.
    # A guest firewall/reachability problem must consume zero paid requests.
    hybrid_request = request(native, hybrid, rag=True)
    hybrid_indexed = execute(native, native.prepare_index(hybrid_request, corpus,
                             recipe=EmbeddingRecipe(local_dimension)), transport, receipts,
                             "hybrid-local-document-embedding")
    hybrid_queried = execute(native, native.prepare_query(hybrid_request, hybrid_indexed.index), transport, receipts,
                             "hybrid-local-query-embedding")
    hybrid_evidence = retrieve(hybrid_indexed.index, hybrid_queried.query)
    require(len(hybrid_evidence.hits) == 1, "hybrid_retrieval_missing")
    execute(native, native.prepare(request(native, cloud)), transport, receipts, "cloud-direct-generation")
    cloud_request = request(native, cloud, rag=True)
    indexed = execute(native, native.prepare_index(cloud_request, corpus, recipe=EmbeddingRecipe(1536)),
                      transport, receipts, "cloud-document-embedding")
    if product_label == "D1":
        queried = execute(native, native.prepare_query(cloud_request, indexed.index), transport, receipts,
                          "cloud-query-embedding")
        evidence = retrieve(indexed.index, queried.query)
        execute(native, native.prepare(cloud_request, evidence=evidence,
                model_budget=ModelBudget(cloud.generation.model, 12_000)), transport, receipts,
                "cloud-rag-generation")
    execute(native, native.prepare(hybrid_request, evidence=hybrid_evidence,
            model_budget=ModelBudget(hybrid.generation.model, 12_000)), transport, receipts,
            "hybrid-generation")


def product_identity(expected_build, expected_source, artifact_sha256):
    product = Path(sys.executable).resolve().parents[1]
    require(__debug__ and sys.flags.isolated and sys.dont_write_bytecode
            and Path(sys.executable).name.lower() == "python.exe", "embedded_isolated_interpreter_required")
    provenance = (product / "BUILD-PROVENANCE.json").read_bytes()
    require(sha256(provenance).hexdigest() == expected_build, "build_identity_mismatch")
    source = json.loads(provenance)["source"]
    require(source["head"] == expected_source and source["status"] == "", "source_identity_mismatch")
    app = product / "app"
    for entry in sys.path:
        require(bool(entry) and Path(entry).resolve().is_relative_to(product), "foreign_sys_path")
    require(Path(core.__file__).resolve().is_relative_to(app)
            and Path(httpx.__file__).resolve().is_relative_to(app), "foreign_product_import")
    sdk = importlib.util.find_spec("openai")
    if sdk:
        require(Path(sdk.origin).resolve().is_relative_to(app)
                and metadata.version("openai") == "2.44.0", "optional_sdk_identity_mismatch")
    require(httpx.__version__ == "0.28.1", "httpx_identity_mismatch")
    return product, dict(source_revision=expected_source, build_provenance_sha256=expected_build,
                        artifact_sha256=artifact_sha256, interpreter=str(sys.executable),
                        core_origin=core.__file__, httpx_version=httpx.__version__,
                        sdk_version=metadata.version("openai") if sdk else None,
                        sdk_origin=sdk.origin if sdk else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True, help="New disposable synthetic state directory")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--product-label", choices=("D1", "D2"), required=True)
    parser.add_argument("--expected-build-sha256", required=True)
    parser.add_argument("--expected-source", required=True)
    parser.add_argument("--artifact-sha256", required=True, help="Independently verified frozen artifact digest")
    parser.add_argument("--local-endpoint", default="http://127.0.0.1:11434")
    parser.add_argument("--local-model", choices=("nomic-embed-text:latest",), default="nomic-embed-text:latest")
    parser.add_argument("--local-version", required=True)
    parser.add_argument("--local-dimension", type=int, default=768)
    parser.add_argument("--account-check", action="store_true", help="Authorized nonbillable GET /models")
    parser.add_argument("--execute-authorized-real-calls", action="store_true")
    parser.add_argument("--budget-ledger", type=Path)
    args = parser.parse_args()
    if args.execute_authorized_real_calls and not (args.account_check and args.budget_ledger):
        parser.error("Real calls require --account-check and --budget-ledger")
    report = dict(status="FAIL", evidence_class="offline-installed-preflight", calls=[], previews=[])
    logging.disable(logging.CRITICAL)
    with args.report.open("x", encoding="utf-8", newline="\n") as output:
        try:
            require(all(re.fullmatch(r"[a-f0-9]{64}", value) for value in
                        (args.expected_build_sha256, args.artifact_sha256)), "artifact_digest_invalid")
            require(re.fullmatch(r"[a-f0-9]{40}", args.expected_source), "source_revision_invalid")
            product, identity = product_identity(args.expected_build_sha256, args.expected_source, args.artifact_sha256)
            report.update(identity=identity, product_label=args.product_label, authorization=AUTHORIZATION,
                          payload_class="Synthetic ORION and reviewed shipped prompt resources only",
                          billing_status="Estimates only; provider invoice unavailable")
            state = args.state.resolve()
            require(not state.is_relative_to(product) and not args.report.resolve().is_relative_to(product),
                    "evidence_must_be_outside_product")
            state.mkdir()
            budget = None
            if args.execute_authorized_real_calls:
                budget = runpy.run_path(str(Path(__file__).with_name("provider_qualification_budget.py")))[
                    "QualificationBudget"](args.budget_ledger)
            transport = CheckedTransport(budget, product=args.product_label + ":" + args.artifact_sha256,
                                         state_root=state,
                                         allow_billable=args.execute_authorized_real_calls)
            report["calls"] = transport.calls
            sys.addaudithook(transport.audit)
            cloud, hybrid = profiles(args.local_endpoint, args.local_model, args.local_version)
            native, corpus = make_native(state, cloud, hybrid)
            report["preflight"] = {profile.kind.value: [dict(name=x.name, ok=x.ok, detail=x.detail)
                for x in check_llm(profile)] for profile in (cloud, hybrid)}
            prepared = native.prepare(request(native, cloud)) if identity["sdk_version"] else None
            if prepared:
                report["previews"].append(preview_receipt(native, prepared))
                try:
                    native.authorize(prepared, explicit_action=True, remote_egress_confirmed=False)
                except AssistanceError as exc:
                    require(exc.code == "authorization_rejected", "preflight_consent_wrong_diagnostic")
                else:
                    raise QualificationError("preflight_remote_consent_not_required")
                report["remote_consent_denial"] = "authorization_rejected; zero dispatch"
                native.cancel()
                try:
                    native.execute(prepared, None)
                except AssistanceError as exc:
                    require(exc.code == "native_stale_preparation", "pre_cancel_wrong_diagnostic")
                else:
                    raise QualificationError("pre_cancel_not_enforced")
                report["pre_cancel"] = "native_stale_preparation; zero dispatch"
            else:
                report["optional_sdk_absent"] = missing_sdk_preflight(native, cloud)
            try:
                OpenAIProvider(api_key="")
            except ProviderDiagnostic as exc:
                require(exc.code == "credential_missing", "missing_credential_wrong_diagnostic")
                report["missing_credential"] = exc.code
            with transport.installed():
                if args.account_check:
                    require(identity["sdk_version"] is not None, "optional_sdk_missing")
                    report["account"] = account_check(native, cloud, transport)
                    report["evidence_class"] = "installed-account-get-only"
                if args.execute_authorized_real_calls:
                    require(all(report["account"]["selected_models"].values()), "selected_model_unavailable")
                    require(all(x["ok"] for checks in report["preflight"].values() for x in checks),
                            "installed_preflight_failed")
                    report["evidence_class"] = "real-installed-product-provider"
                    qualify(native, corpus, cloud, hybrid, transport, report["previews"],
                            args.product_label, args.local_dimension)
            report["status"] = "PASS"
        except Exception as exc:
            # Neither SDK exceptions nor tracebacks may expose request headers.
            report["error"] = str(exc) if isinstance(exc, QualificationError) else "qualification_failed_body_omitted"
            report["error_class"] = type(exc).__name__
        json.dump(report, output, indent=2, ensure_ascii=True)
        output.write("\n")
    print(json.dumps(dict(status=report["status"], evidence_class=report["evidence_class"],
                          transport_attempts=len(report["calls"]))))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

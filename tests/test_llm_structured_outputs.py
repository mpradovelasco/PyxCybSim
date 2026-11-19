"""UX3-2S workflow and exact adapter-body checks. Mock HTTP only."""
import hashlib
import json
import socket
from dataclasses import replace

import httpx
import pytest

from core.llm import contracts as c
from core.llm import messages, workflows
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.ipython import NativeAssistant
from core.llm.providers.base import LUNA_EFFORTS, capabilities
from core.llm.providers.local_http_provider import LocalHTTPConfig, LocalHTTPProvider
from core.llm.providers.openai_provider import OpenAIProvider
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_execution import execute, setup

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("llm_evidence_date")]


def structured_report(candidate=None):
    return dict(answer="Synthetic café report", candidate=candidate, technical_findings=["Shape only"],
        scientific_findings=["Hypothesis"], assumptions=[], scientific_questions=[],
        unsupported_claims=[], citations=["workflow_source"])


def structured_workbench(tmp_path, adapter, *, raw=None, condition="complete", edit_envelope=None):
    calls, made = [], []
    remote = adapter == "openai"
    text = json.dumps(structured_report()) if raw is None else raw
    if remote:
        openai = pytest.importorskip("openai")
        runtime = c.RuntimeIdentity("openai-api", None, "https://api.openai.com/v1", c.Locality.REMOTE,
            "offline fixture", remote_tls_verified=True)
        provider = c.ProviderIdentity("openai", "l1-1", "responses")
        model = c.ModelIdentity("gpt-6-luna")
    else:
        runtime = c.RuntimeIdentity("ollama", "0.40.7", "http://127.0.0.1:11434", c.Locality.LOCAL,
            "offline fixture", no_cloud_forwarding=True)
        provider = c.ProviderIdentity("local", "ollama-smoke-1", "chat/completions")
        model = c.ModelIdentity("phi4", revision=messages.OLLAMA_PHI4_DIGEST)

    def handler(request):
        calls.append((str(request.url), request.content))
        if condition == "timeout":
            raise httpx.ReadTimeout("synthetic private diagnostic", request=request)
        if condition == "rejected":
            return httpx.Response(400, json={"error": {"type": "invalid_request_error",
                "message": "synthetic private diagnostic"}})
        incomplete, refusal = condition == "incomplete", condition == "refusal"
        if remote:
            part = ({"type": "refusal", "refusal": "synthetic private diagnostic"} if refusal else
                    {"type": "output_text", "text": text, "annotations": []})
            envelope = dict(id="offline", object="response", created_at=0,
                status="incomplete" if incomplete else "completed", model=model.requested,
                output=[dict(id="message", type="message", role="assistant", content=[part],
                    status="incomplete" if incomplete else "completed")],
                incomplete_details={"reason": "max_output_tokens"} if incomplete else None,
                usage={"input_tokens": 13, "output_tokens": 21, "total_tokens": 34})
        else:
            envelope = dict(model=model.requested,
                choices=[{"finish_reason": "length" if incomplete else "content_filter" if refusal else "stop",
                          "message": {"content": text}}],
                usage={"prompt_tokens": 13, "completion_tokens": 21})
        if edit_envelope is not None:
            edit_envelope(envelope)
        return httpx.Response(200, json=envelope)

    def factory(route):
        made.append(route)
        http = httpx.Client(transport=httpx.MockTransport(handler), trust_env=False, follow_redirects=False)
        if remote:
            client = openai.OpenAI(api_key="synthetic-fixture", base_url=runtime.endpoint, max_retries=0,
                                   http_client=http)
            result = OpenAIProvider(client=client)
        else:
            result = LocalHTTPProvider(LocalHTTPConfig(runtime.endpoint), client=http)
        result.route_identity = route
        return result

    factory.message_transport_version = messages.PROTOCOL
    workbench, _ = setup(tmp_path, remote=remote, factory=factory)
    service = workbench.service
    profile, _ = service.state.selected_profile()
    route = c.RouteIdentity(c.Operation.GENERATION, provider, runtime, model, capabilities(adapter))
    service.state.put(replace(profile, generation=route, embedding=None))
    target = workbench.project / "review.py"
    target.write_text("# Synthetic µg/mL\nx = 1\n", encoding="utf-8")
    inputs = LlmQuestionInput("Explain the selected source.", target_path=target, intent=c.Intent.EXPLAIN)
    return workbench, inputs, calls, made


@pytest.fixture(autouse=True)
def no_sockets(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("structured-output regression tried a real socket")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


@pytest.mark.parametrize("adapter", ["openai", "local"])
@pytest.mark.parametrize("mode", [c.OutputMode.JSON_SCHEMA, c.OutputMode.JSON_OBJECT, c.OutputMode.PROMPT_ONLY_JSON])
def test_workbench_workflow_format_and_exact_dispatch(tmp_path, adapter, mode):
    workbench, inputs, calls, made = structured_workbench(tmp_path, adapter)
    prepared = workbench.prepare(replace(inputs, output_mode=mode))
    p = prepared.preview
    rule, = prepared.shared.message_rules
    projection, = p.message_projections
    expected = messages.body(prepared.shared.message_plan, projection, rule)
    assert not made and not calls
    assert p.output_format.mode is mode and projection.wire_sha256 == hashlib.sha256(expected).hexdigest()
    assert projection.wire_bytes == len(expected)
    assert json.loads(p.serialized_messages)["output_format"]["mode"] == mode
    audit = workbench.preview_text(prepared)
    assert p.output_format.review_label in workbench.preview_summary(prepared)
    body = json.loads(expected)
    format_field = body.get("text", {}).get("format") if adapter == "openai" else body.get("response_format")
    if mode is c.OutputMode.PROMPT_ONLY_JSON:
        assert projection.format_evidence is None and format_field is None
    else:
        assert projection.format_evidence and expected.decode() in audit
        assert format_field["type"] == mode
    if mode is c.OutputMode.JSON_SCHEMA:
        specification = format_field if adapter == "openai" else format_field["json_schema"]
        assert specification["strict"] is True
        assert specification["name"] == p.output_format.schema_name == "pyxcybsim_workflow_report_v1"
        assert specification["schema"] == json.loads(p.output_format.schema_json)
        assert specification["schema"]["properties"]["candidate"] == {"type": "null"}
        assert set(specification["schema"]["required"]) == set(structured_report())
        assert specification["schema"]["additionalProperties"] is False
        assert projection.input_utf8_bytes >= len(p.output_format.schema_json.encode())
    if adapter == "openai":
        assert body["store"] is False
        with pytest.raises(AssistanceError, match="authorization_rejected"):
            workbench.service.authorize(prepared.shared, explicit_action=True)
        assert not made and not calls
    outcome = execute(workbench, prepared, remote=adapter == "openai")
    assert outcome.result.status is c.CompletionStatus.COMPLETED, outcome.diagnostics
    assert outcome.result.answer == structured_report()["answer"]
    assert not outcome.result.scientific_validation_granted
    assert calls == [(projection.endpoint, expected)] and len(made) == 1


@pytest.mark.parametrize("condition,code,status", [
    ("incomplete", "incomplete_generation_response", c.CompletionStatus.INCOMPLETE),
    ("refusal", "provider_refusal", c.CompletionStatus.FAILED),
    ("timeout", "timeout", c.CompletionStatus.FAILED),
    ("rejected", "provider_configuration_invalid", c.CompletionStatus.FAILED),
])
@pytest.mark.parametrize("adapter", ["local", "openai"])
def test_native_format_provider_failures_are_terminal(tmp_path, adapter, condition, code, status):
    workbench, inputs, calls, _ = structured_workbench(tmp_path, adapter, raw='{"answer":', condition=condition)
    outcome = execute(workbench, workbench.prepare(inputs), remote=adapter == "openai")
    assert outcome.result.status is status and outcome.result.candidate is None
    assert code in outcome.diagnostics and len(calls) == 1
    assert "synthetic private diagnostic" not in repr(outcome)
    if status is c.CompletionStatus.INCOMPLETE:
        assert outcome.assistance.incomplete.reason == "max_output_tokens"
        assert not outcome.assistance.incomplete.visible_text


@pytest.mark.parametrize("status", ["failed", "cancelled", "queued", "in_progress", "unknown", "missing"])
def test_openai_native_format_rejects_unusable_status(tmp_path, status):
    def edit_envelope(envelope):
        if status == "missing":
            del envelope["status"]
        else:
            envelope["status"] = status

    workbench, inputs, calls, _ = structured_workbench(tmp_path, "openai", edit_envelope=edit_envelope)
    outcome = execute(workbench, workbench.prepare(inputs), remote=True)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.diagnostics == ("provider_invalid_response",) and len(calls) == 1
    assert outcome.assistance.incomplete is None and not outcome.result.answer


@pytest.mark.parametrize("adapter", ["local", "openai"])
def test_native_format_rejects_error_envelope_with_success_output(tmp_path, adapter):
    def edit_envelope(envelope):
        envelope["error"] = {"code": "server_error", "message": "synthetic private diagnostic"}

    workbench, inputs, calls, _ = structured_workbench(tmp_path, adapter, edit_envelope=edit_envelope)
    outcome = execute(workbench, workbench.prepare(inputs), remote=adapter == "openai")
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.diagnostics == ("provider_invalid_response",) and len(calls) == 1
    assert outcome.assistance.incomplete is None and not outcome.result.answer
    assert "synthetic private diagnostic" not in repr(outcome)


@pytest.mark.parametrize("mode,status,diagnostics", [
    (c.OutputMode.JSON_SCHEMA, c.CompletionStatus.FAILED, ("provider_invalid_response",)),
    (c.OutputMode.PROMPT_ONLY_JSON, c.CompletionStatus.COMPLETED, ()),
])
def test_openai_completed_response_with_incomplete_details(tmp_path, mode, status, diagnostics):
    def edit_envelope(envelope):
        envelope["incomplete_details"] = {"reason": "max_output_tokens"}

    workbench, inputs, calls, _ = structured_workbench(tmp_path, "openai", edit_envelope=edit_envelope)
    outcome = execute(workbench, workbench.prepare(replace(inputs, output_mode=mode)), remote=True)
    assert outcome.result.status is status and outcome.diagnostics == diagnostics
    assert len(calls) == 1 and outcome.assistance.incomplete is None
    assert outcome.result.answer == (structured_report()["answer"] if status is c.CompletionStatus.COMPLETED else "")


@pytest.mark.parametrize("message_status", ["incomplete", "in_progress"])
def test_openai_native_completed_response_rejects_unfinished_message(tmp_path, message_status):
    def edit_envelope(envelope):
        envelope["output"][0]["status"] = message_status

    workbench, inputs, calls, _ = structured_workbench(tmp_path, "openai", edit_envelope=edit_envelope)
    outcome = execute(workbench, workbench.prepare(inputs), remote=True)
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.diagnostics == ("provider_invalid_response",) and len(calls) == 1
    assert outcome.assistance.incomplete is None and not outcome.result.answer


@pytest.mark.parametrize("refusal", [None, "synthetic private diagnostic"])
def test_local_native_length_with_null_content_preserves_incomplete(tmp_path, refusal):
    def edit_envelope(envelope):
        envelope["choices"][0]["message"] = {"content": None, "refusal": refusal}

    workbench, inputs, calls, _ = structured_workbench(tmp_path, "local",
        condition="incomplete", edit_envelope=edit_envelope)
    outcome = execute(workbench, workbench.prepare(inputs))
    assert outcome.result.status is c.CompletionStatus.INCOMPLETE
    assert not outcome.result.answer and outcome.result.candidate is None and len(calls) == 1
    assert outcome.assistance.endpoint_attempts == ("chat",)
    incomplete = outcome.assistance.incomplete
    assert incomplete.reason == "max_output_tokens" and not incomplete.visible_text
    assert incomplete.usage.input_tokens == 13 and incomplete.usage.output_tokens == 21
    assert "synthetic private diagnostic" not in repr(outcome)


@pytest.mark.parametrize("raw", [
    '{"answer":',
    '{"answer": "duplicated", ' + json.dumps(structured_report())[1:],
    json.dumps({key: value for key, value in structured_report().items() if key != "answer"}),
    json.dumps(dict(structured_report(), extra="field")),
    json.dumps(dict(structured_report(), scientific_findings=[1])),
    json.dumps(dict(structured_report(), answer=float("nan"))),
])
def test_native_schema_is_independently_validated(tmp_path, raw):
    workbench, inputs, calls, _ = structured_workbench(tmp_path, "local", raw=raw)
    result = execute(workbench, workbench.prepare(inputs))
    assert result.result.status is c.CompletionStatus.FAILED and result.result.candidate is None
    assert result.diagnostics == ("malformed_workflow_response",) and len(calls) == 1


@pytest.mark.parametrize("field", ["answer", "candidate", *workflows.REPORT_ARRAY_FIELDS])
def test_native_schema_rejects_non_utf8_decoded_report_strings(tmp_path, field):
    report = structured_report()
    report[field] = ["\ud800"] if field in workflows.REPORT_ARRAY_FIELDS else "\ud800"
    workbench, inputs, calls, _ = structured_workbench(tmp_path, "local", raw=json.dumps(report))
    if field == "candidate":
        inputs = replace(inputs, intent=c.Intent.REFINE, mode=c.Mode.ADVANCED, user_owned=True)
    outcome = execute(workbench, workbench.prepare(inputs))
    assert outcome.result.status is c.CompletionStatus.FAILED and outcome.result.candidate is None
    assert outcome.diagnostics == ("malformed_workflow_response",) and len(calls) == 1
    assert "\\ud800" in outcome.result.answer


def test_native_schema_preserves_valid_utf8_in_candidate(tmp_path):
    candidate = "measurement = 'µg/mL 🧪'\n"
    workbench, inputs, calls, _ = structured_workbench(
        tmp_path, "local", raw=json.dumps(structured_report(candidate)))
    inputs = replace(inputs, intent=c.Intent.REFINE, mode=c.Mode.ADVANCED, user_owned=True)
    outcome = execute(workbench, workbench.prepare(inputs))
    assert outcome.result.status is c.CompletionStatus.COMPLETED and len(calls) == 1
    assert outcome.result.candidate.text == candidate
    assert outcome.candidate_hash == hashlib.sha256(candidate.encode("utf-8")).hexdigest()
    assert outcome.validation[0].status is c.ValidationStatus.PASS


def test_ipython_schema_mode_changes_invalidate_authorization_and_source(tmp_path, monkeypatch):
    workbench, inputs, calls, made = structured_workbench(tmp_path, "local")
    native = NativeAssistant(workbench.service)
    request = native.request("Review", intent=c.Intent.EXPLAIN,
        target=c.ArtifactTarget("review.py", c.ArtifactKind.PYTHON, c.ArtifactOwnership.USER))
    source = inputs.target_path.read_text(encoding="utf-8")

    def current_source():
        if inputs.target_path.read_text(encoding="utf-8") != source:
            raise AssistanceError("source_changed")

    strict = native.prepare_workflow(request, source=source, consistency_check=current_source)
    assert "pyxcybsim_workflow_report_v1" in native.review(strict)
    assert "response_format" in native.review(strict, exact=True)
    authorized = native.authorize(strict, explicit_action=True)
    object_mode = native.prepare_workflow(request, source=source, consistency_check=current_source,
        output_mode=c.OutputMode.JSON_OBJECT)
    assert object_mode.preview.preview_hash != strict.preview.preview_hash
    with pytest.raises(AssistanceError, match="native_stale_preparation"):
        native.execute(strict, authorized)
    auth = native.authorize(object_mode, explicit_action=True)
    assert native.execute(object_mode, auth).result.status is c.CompletionStatus.COMPLETED
    assert len(calls) == 1

    strict = native.prepare_workflow(request, source=source, consistency_check=current_source)
    authorized = native.authorize(strict, explicit_action=True)
    inputs.target_path.write_text("x = 2\n", encoding="utf-8")
    outcome = native.execute(strict, authorized)
    assert outcome.result.status is c.CompletionStatus.FAILED and len(calls) == len(made) == 1

    strict = native.prepare_workflow(request, source=source, consistency_check=lambda: None)
    authorized = native.authorize(strict, explicit_action=True)
    original_format = workflows.workflow_output_format
    monkeypatch.setattr(workflows, "workflow_output_format", lambda intent, mode:
        replace(original_format(intent, mode), schema_name="workflow_new_v2"))
    with pytest.raises(AssistanceError, match="workflow_snapshot_mismatch"):
        native.execute(strict, authorized)
    assert len(calls) == 1


@pytest.mark.parametrize("mismatch,diagnostic", [
    ("model", "structured_output_route_unqualified"),
    ("revision", "structured_output_route_unqualified"),
    ("missing_runtime_version", "structured_output_route_unqualified"),
    ("missing_model_revision", "structured_output_route_unqualified"),
    ("endpoint_fallback", "structured_output_route_unqualified"),
    ("transport", "structured_output_transport_unverified"),
    ("stop_sequences", "structured_output_stop_sequences_incompatible"),
    ("unsupported_adapter", "structured_output_adapter_unsupported"),
    ("unsupported_schema", "structured_schema_not_supported"),
])
def test_unqualified_native_format_stops_before_provider_construction(tmp_path, monkeypatch, mismatch, diagnostic):
    adapter = "openai" if mismatch in {"unsupported_adapter", "unsupported_schema"} else "local"
    workbench, inputs, calls, made = structured_workbench(tmp_path, adapter)
    service = workbench.service
    profile, _ = service.state.selected_profile()
    route = profile.generation
    if mismatch == "model":
        inputs = replace(inputs, model_id="other-model")
    elif mismatch == "revision":
        service.state.put(replace(profile, generation=replace(route, model=replace(route.model, revision="other"))))
    elif mismatch == "missing_runtime_version":
        service.state.put(replace(profile, generation=replace(route, runtime=replace(route.runtime, version=None))))
    elif mismatch == "missing_model_revision":
        service.state.put(replace(profile, generation=replace(route, model=replace(route.model, revision=None))))
    elif mismatch == "endpoint_fallback":
        service.config = replace(service.config, local_endpoint_fallbacks=("responses",))
    elif mismatch == "transport":
        monkeypatch.delattr(service._route_factory, "message_transport_version")
    elif mismatch == "stop_sequences":
        service.config = replace(service.config, stop_sequences=("stop",))
    elif mismatch == "unsupported_adapter":
        fallback = replace(route, provider=c.ProviderIdentity("groq", "l1-1", "chat/completions"),
            runtime=replace(route.runtime, endpoint="https://api.groq.com/openai/v1"), capabilities=capabilities("groq"))
        service.state.put(replace(profile, fallback_routes=(fallback,)))
    else:
        inputs = replace(inputs, reasoning_effort="low")
        original = workflows.workflow_output_format
        def unsupported(intent, mode):
            fmt = original(intent, mode)
            schema = json.loads(fmt.schema_json)
            schema["properties"]["answer"]["maxLength"] = 8
            return replace(fmt, schema_json=json.dumps(schema, separators=(",", ":")))
        monkeypatch.setattr(workflows, "workflow_output_format", unsupported)
    with pytest.raises(AssistanceError, match=diagnostic):
        workbench.prepare(inputs)
    assert not calls and not made


@pytest.mark.parametrize("intent,mode", [(c.Intent.QUESTION, c.OutputMode.TEXT),
                                         (c.Intent.EXPLAIN, c.OutputMode.PROMPT_ONLY_JSON)])
def test_unpinned_ollama_route_accepts_explicit_compatible_formats(tmp_path, intent, mode):
    workbench, inputs, calls, _ = structured_workbench(tmp_path, "local")
    service = workbench.service
    profile, _ = service.state.selected_profile()
    route = profile.generation
    service.state.put(replace(profile, generation=replace(route,
        runtime=replace(route.runtime, version=None), model=replace(route.model, revision=None))))
    prepared = workbench.prepare(replace(inputs, intent=intent,
        output_mode=None if intent is c.Intent.QUESTION else mode))
    assert prepared.preview.output_format.mode is mode and not calls
    assert execute(workbench, prepared).result.status is c.CompletionStatus.COMPLETED
    assert len(calls) == 1 and "response_format" not in json.loads(calls[0][1])


def test_question_and_cancellation_do_not_dispatch_a_structured_format(tmp_path):
    workbench, inputs, calls, made = structured_workbench(tmp_path, "local")
    p = workbench.prepare(replace(inputs, intent=c.Intent.QUESTION))
    assert p.preview.output_format.mode is c.OutputMode.TEXT
    assert "output_format" not in json.loads(p.preview.serialized_messages)
    rule, = p.shared.message_rules
    projection, = p.preview.message_projections
    assert "response_format" not in json.loads(messages.body(p.shared.message_plan, projection, rule))
    p = workbench.prepare(inputs)
    auth = workbench.service.authorize(p.shared, explicit_action=True)
    token = CancellationToken()
    token.cancel()
    outcome = workflows.WorkflowService(workbench.service).execute(p.workflow, auth, cancellation=token)
    assert outcome.result.status is c.CompletionStatus.CANCELLED and not calls and not made


@pytest.mark.parametrize("effort", [None, *LUNA_EFFORTS])
def test_openai_effort_and_schema_share_one_exact_reviewed_body(tmp_path, effort):
    workbench, inputs, calls, _ = structured_workbench(tmp_path, "openai")
    # Product Default omits effort even with a legacy client default in config.
    workbench.service.config = replace(workbench.service.config, reasoning_effort="high")
    if effort == "none":
        workbench.service.config = replace(workbench.service.config, temperature=0, top_p=.8)
    prepared = workbench.prepare(replace(inputs, reasoning_effort=effort))
    p = prepared.preview
    rule, = prepared.shared.message_rules
    projection, = p.message_projections
    expected = messages.body(prepared.shared.message_plan, projection, rule)
    assert not calls and p.request.reasoning_effort == effort
    assert execute(workbench, prepared, remote=True).result.status is c.CompletionStatus.COMPLETED
    assert calls == [(projection.endpoint, expected)]
    payload = json.loads(expected)
    assert payload["text"]["format"]["name"] == p.output_format.schema_name
    if effort is None:
        assert "reasoning" not in payload
    else:
        assert payload["reasoning"] == {"effort": effort}
    if effort == "none":
        assert payload["temperature"] == 0 and payload["top_p"] == .8


def test_changed_reasoning_and_fallback_never_reuse_remote_consent(tmp_path):
    workbench, inputs, calls, made = structured_workbench(tmp_path, "openai")
    service = workbench.service
    p = workbench.prepare(replace(inputs, reasoning_effort="low"))
    authorization = service.authorize(p.shared, explicit_action=True, remote_egress_confirmed=True)
    changed = workbench.prepare(replace(inputs, reasoning_effort="high"))
    result = workbench.execute(changed, authorization, cancellation=CancellationToken())
    assert result.result.status is c.CompletionStatus.FAILED and not made and not calls
    assert result.diagnostics == ("authorization_rejected",)

    profile, _ = service.state.selected_profile()
    route = profile.generation
    fallback = replace(route, model=c.ModelIdentity("unverified-fallback"))
    service.state.put(replace(profile, fallback_routes=(fallback,)))
    with pytest.raises(AssistanceError, match="reasoning_effort_unavailable"):
        workbench.prepare(replace(inputs, reasoning_effort="low"))
    with pytest.raises(AssistanceError, match="structured_output_route_unqualified"):
        workbench.prepare(inputs)
    assert not made and not calls

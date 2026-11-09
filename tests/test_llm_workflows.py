"""L5 deterministic/static evidence. No real providers or external runtimes."""
from __future__ import annotations

import json
from dataclasses import replace

import pytest
from test_experiment_spec_validator import VALID_SPEC_TEXT
from test_llm_assistance import setup
from test_model_spec_parser_hybrid import HYBRID_SPEC
from test_model_spec_parser_linear import COMPLETE_LINEAR_SPEC
from test_model_spec_parser_nonlinear import NONLINEAR_SPEC

from core.llm import contracts as c
from core.llm.assistance import AssistanceError
from core.llm.client import CancellationToken
from core.llm.prompts import SuppliedContext, text_hash
from core.llm.providers.base import LLMResponse
from core.llm.workflows import (
    RESPONSE_CONTRACT,
    WORKFLOW_INTENTS,
    WorkflowService,
    interpret_workflow,
    validate_candidate,
)

pytestmark = pytest.mark.sandbox
PROMPT_JSON = c.OutputMode.PROMPT_ONLY_JSON


def notebook(source="x = 1\n"):
    return json.dumps(dict(nbformat=4, nbformat_minor=5, metadata={"purpose": "fixture"}, cells=[
        dict(id="code-one", cell_type="code", metadata={"tags": ["preserve"]},
             source=source, outputs=[], execution_count=None),
        dict(id="text-two", cell_type="markdown", metadata={}, source="Fixture")]))


def report(candidate=None):
    return json.dumps(dict(answer="Review, not scientific validation.", candidate=candidate,
        technical_findings=["Check shape"], scientific_findings=["Unverified interpretation"],
        assumptions=["Assumed time unit"], scientific_questions=["Which evidence supports this?"],
        unsupported_claims=["Efficacy is not established"], citations=["workflow_source", "invented"]))


def workflow(tmp_path, kind=c.ArtifactKind.PYTHON, intent=c.Intent.REFINE, *, source="x = 1\n",
             candidate="x = 2\n", family=None, persistent=False, mode=c.Mode.ADVANCED):
    calls = []
    class Provider:
        def __init__(self, route):
            self.route_identity = route
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse(report(candidate), kwargs["model"], {})
    service, _ = setup(tmp_path, persistent=persistent, factory=Provider)
    owner = (c.ArtifactOwnership.DECLARATIVE if kind in {
        c.ArtifactKind.MODELSPEC, c.ArtifactKind.EXPERIMENTSPEC} else c.ArtifactOwnership.USER)
    request = service.request("Propose or review", request_id="workflow", intent=intent, mode=mode,
        target=c.ArtifactTarget("explicit-target", kind, owner))
    engine = WorkflowService(service)
    prepared = engine.prepare(request, source=source, family=family, output_mode=PROMPT_JSON)
    return engine, prepared, calls


MATRIX = [
    (c.ArtifactKind.MODELSPEC, "modelspec_linear", COMPLETE_LINEAR_SPEC, c.Mode.STANDARD),
    (c.ArtifactKind.MODELSPEC, "modelspec_nonlinear", NONLINEAR_SPEC, c.Mode.STANDARD),
    (c.ArtifactKind.MODELSPEC, "modelspec_nonlinear", HYBRID_SPEC, c.Mode.ADVANCED),
    (c.ArtifactKind.EXPERIMENTSPEC, "experimentspec", VALID_SPEC_TEXT, c.Mode.STANDARD),
    (c.ArtifactKind.EXPERIMENTSPEC, "experimentspec_baseline", VALID_SPEC_TEXT, c.Mode.ADVANCED),
    (c.ArtifactKind.PYTHON, "python", "x = 2\n", c.Mode.ADVANCED),
    (c.ArtifactKind.NOTEBOOK, None, notebook(), c.Mode.ADVANCED),
]


@pytest.mark.parametrize("intent", [c.Intent.EXPLAIN, c.Intent.TECHNICAL_REVIEW, c.Intent.SCIENTIFIC_REVIEW])
def test_readonly_workflow_does_not_grant_source_ownership(tmp_path, intent):
    engine, original, calls = workflow(tmp_path, intent=intent, candidate=None, mode=c.Mode.STANDARD)
    service = engine.assistance
    target = c.ArtifactTarget("explicit.py", c.ArtifactKind.PYTHON, c.ArtifactOwnership.UNKNOWN)
    request = replace(original.preview.request, target=target)
    prepared = engine.prepare(request, source="x = 1\r\n", output_mode=PROMPT_JSON)
    assert prepared.preview.request.target.ownership is c.ArtifactOwnership.UNKNOWN
    assert not c.request_policy(request).diagnostics and not calls
    for mutation in (c.Intent.CREATE, c.Intent.REFINE):
        with pytest.raises(AssistanceError, match="advanced_user_owned_target_required"):
            engine.prepare(replace(request, intent=mutation), source=None if mutation is c.Intent.CREATE else "x=1")
    result = engine.execute(prepared, service.authorize(prepared.shared, explicit_action=True)).result
    assert result.status is c.CompletionStatus.COMPLETED and len(calls) == 1
    assert result.candidate is None and not result.validation and not result.granted_actions
    assert not result.scientific_validation_granted


@pytest.mark.parametrize("kind,family,text,mode", MATRIX, ids=["linear", "nonlinear", "hybrid", "experiment", "baseline", "python", "notebook"])
@pytest.mark.parametrize("intent", WORKFLOW_INTENTS)
def test_workflow_matrix_exact_preview_and_separated_evidence(tmp_path, kind, family, text, mode, intent):
    candidate = text if intent in {c.Intent.CREATE, c.Intent.REFINE} else None
    engine, prepared, calls = workflow(tmp_path, kind, intent, source=None if intent is c.Intent.CREATE else text,
                                      candidate=candidate, family=family, mode=mode)
    assert not calls
    payload = json.loads(prepared.preview.serialized_messages)
    assert json.loads(payload["user"])["task"]["response_contract"] == RESPONSE_CONTRACT
    authorization = engine.assistance.authorize(prepared.shared, explicit_action=True)
    outcome = engine.execute(prepared, authorization)
    assert outcome.result.status is c.CompletionStatus.COMPLETED
    assert calls[0]["user"] == payload["user"] and calls[0]["system"] == payload["system"]
    assert outcome.intent is intent and outcome.target == prepared.preview.request.target
    assert {f.kind for f in outcome.result.findings} == set(c.FindingKind)
    assert outcome.unsupported_claims and "unknown_or_unsupplied_citation" in outcome.diagnostics
    assert not outcome.result.scientific_validation_granted and not outcome.result.granted_actions
    if candidate is not None:
        assert outcome.candidate_hash == text_hash(text)
        assert outcome.validation[0].status is c.ValidationStatus.PASS
        assert outcome.validation[0].is_current(text)
        assert not outcome.validation[0].is_current(text + "changed")
        if kind is c.ArtifactKind.EXPERIMENTSPEC:
            assert outcome.validation[1].status is c.ValidationStatus.DEFERRED
    else:
        assert outcome.result.candidate is None and not outcome.validation


@pytest.mark.parametrize("kind,text,api", [
    (c.ArtifactKind.MODELSPEC, COMPLETE_LINEAR_SPEC, "validate_linear_model_spec"),
    (c.ArtifactKind.MODELSPEC, NONLINEAR_SPEC, "validate_nonlinear_model_spec"),
    (c.ArtifactKind.MODELSPEC, HYBRID_SPEC, "validate_nonlinear_model_spec"),
    (c.ArtifactKind.EXPERIMENTSPEC, VALID_SPEC_TEXT, "validate_experiment_spec"),
    (c.ArtifactKind.PYTHON, "def broken(:", "ast.parse"),
    (c.ArtifactKind.NOTEBOOK, notebook("def broken(:"), "code cells"),
])
def test_static_invalid_and_family_dispatch(kind, text, api):
    if kind is c.ArtifactKind.MODELSPEC:
        text = text.replace("mg/h", "mg").replace("mg/day", "mg")
    elif kind is c.ArtifactKind.EXPERIMENTSPEC:
        text = text.replace("dt = 0.25 h", "dt = -0.25 h")
    result = validate_candidate(kind, text)[0]
    assert result.status is c.ValidationStatus.FAIL and api in result.api
    assert result.candidate_hash == text_hash(text) and result.diagnostics


def test_family_mismatch_and_no_candidate_execution(tmp_path):
    assert validate_candidate(c.ArtifactKind.MODELSPEC, NONLINEAR_SPEC,
                              family="modelspec_linear")[0].status is c.ValidationStatus.FAIL
    marker = tmp_path / "must-not-exist"
    source = f"from pathlib import Path\nPath({str(marker)!r}).write_text('executed')\n"
    assert validate_candidate(c.ArtifactKind.PYTHON, source)[0].status is c.ValidationStatus.PASS
    assert validate_candidate(c.ArtifactKind.NOTEBOOK, notebook(source))[0].status is c.ValidationStatus.PASS
    assert not marker.exists()


def test_experiment_static_never_calls_model_binding_or_tools(monkeypatch):
    import subprocess

    from core.scenarios.experiment_specs import model_binding
    def forbidden(*args, **kwargs):
        pytest.fail("candidate tried model import or execution")
    monkeypatch.setattr(model_binding, "validate_experiment_spec_model_bound", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    result = validate_candidate(c.ArtifactKind.EXPERIMENTSPEC, VALID_SPEC_TEXT)
    assert result[0].status is c.ValidationStatus.PASS
    assert result[1].status is c.ValidationStatus.DEFERRED


@pytest.mark.parametrize("change", ["metadata", "reorder", "fabricated", "id", "type", "count", "top"])
def test_notebook_preservation_rejects_structural_or_output_changes(change):
    original = notebook()
    candidate = json.loads(original)
    if change == "metadata":
        candidate["cells"][0]["metadata"] = {}
    elif change == "reorder":
        candidate["cells"].reverse()
    elif change == "fabricated":
        candidate["cells"][0]["source"] = "x = 9"
        candidate["cells"][0]["outputs"] = [{"text": "fabricated"}]
    elif change == "id":
        candidate["cells"][0]["id"] = "changed"
    elif change == "type":
        candidate["cells"][0]["cell_type"] = "markdown"
    elif change == "count":
        candidate["cells"].pop()
    else:
        candidate["metadata"] = {}
    assert validate_candidate(c.ArtifactKind.NOTEBOOK, json.dumps(candidate),
                              original=original)[0].status is c.ValidationStatus.FAIL
    assert validate_candidate(c.ArtifactKind.NOTEBOOK, notebook("x = 3"),
                              original=original)[0].status is c.ValidationStatus.PASS


@pytest.mark.parametrize("change", ["intent", "target", "source", "mode", "question", "custom", "context", "contract"])
def test_changed_input_never_reuses_consent(tmp_path, change):
    engine, prepared, calls = workflow(tmp_path)
    auth = engine.assistance.authorize(prepared.shared, explicit_action=True)
    request, source, context = prepared.preview.request, prepared.original_source, ()
    if change == "source":
        source += "y = 3\n"
    elif change == "context":
        context = (SuppliedContext("explicit", "different"),)
    elif change == "contract":
        forged = replace(prepared, shared=replace(prepared.shared, response_contract="forged"))
        with pytest.raises(AssistanceError, match="snapshot"):
            engine.execute(forged, auth)
        return
    else:
        updates = {"intent": dict(intent=c.Intent.EXPLAIN),
            "target": dict(target=replace(request.target, handle="other")),
            "mode": dict(mode=c.Mode.STANDARD), "question": dict(question="other"),
            "custom": dict(custom_system="other")}
        request = replace(request, **updates[change])
    if change == "mode":
        with pytest.raises(AssistanceError, match="advanced"):
            engine.prepare(request, source=source)
    else:
        new = engine.prepare(request, source=source, context=context, output_mode=PROMPT_JSON)
        assert engine.execute(new, auth).result.status is c.CompletionStatus.FAILED
    assert not calls


@pytest.mark.parametrize("owner,mode", [(c.ArtifactOwnership.GENERATED, c.Mode.ADVANCED),
    (c.ArtifactOwnership.USER, c.Mode.STANDARD), (c.ArtifactOwnership.UNKNOWN, c.Mode.ADVANCED)])
@pytest.mark.parametrize("intent", WORKFLOW_INTENTS)
def test_ownership_and_mode_boundaries(tmp_path, owner, mode, intent):
    engine, prepared, calls = workflow(tmp_path)
    request = replace(prepared.preview.request, mode=mode, intent=intent,
                      target=replace(prepared.preview.request.target, ownership=owner))
    if owner is c.ArtifactOwnership.GENERATED or intent in {c.Intent.CREATE, c.Intent.REFINE}:
        with pytest.raises(AssistanceError):
            engine.prepare(request, source=None if intent is c.Intent.CREATE else "source")
    else:
        # R2 aligns read-only workflows with request_policy, without granting ownership.
        readonly = engine.prepare(request, source="source", output_mode=PROMPT_JSON)
        assert readonly.preview.request.target.ownership is owner
        assert readonly.preview.request.mode is mode
        assert readonly.original_source == "source"
    assert not calls


@pytest.mark.parametrize("raw", ["not JSON", "{}", "[]", '{"answer":null}',
    '{"answer":"a","answer":"b"}', report()])
def test_malformed_provider_response_is_not_candidate_or_validation(tmp_path, raw):
    engine, prepared, _ = workflow(tmp_path)
    base = engine.assistance.execute(prepared.shared, engine.assistance.authorize(prepared.shared, explicit_action=True))
    outcome = interpret_workflow(prepared, replace(base, result=replace(base.result, answer=raw)))
    assert outcome.result.status is c.CompletionStatus.FAILED
    assert outcome.result.candidate is None and not outcome.validation


def test_cache_still_requires_consent_and_cancellation_has_no_candidate(tmp_path):
    engine, prepared, calls = workflow(tmp_path, persistent=True)
    auth = engine.assistance.authorize(prepared.shared, explicit_action=True)
    assert engine.execute(prepared, auth).result.candidate is not None
    assert engine.execute(prepared, None).result.status is c.CompletionStatus.FAILED
    assert len(calls) == 1
    cached = engine.execute(prepared, auth)
    assert cached.assistance.cached and len(calls) == 1
    token = CancellationToken()
    token.cancel()
    cancelled = engine.execute(prepared, auth, cancellation=token)
    assert cancelled.result.status is c.CompletionStatus.CANCELLED and cancelled.result.candidate is None

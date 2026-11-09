"""Bounded review orchestration over shared assistance; no source I/O or execution.

Callers supply trusted ownership and an exact source snapshot, and retain source
freshness responsibility through the shared consistency callback. Provider JSON
is data only. A static PASS never certifies model meaning or runtime behavior.
"""
from __future__ import annotations

import ast
import difflib
import json
import math
import re
from dataclasses import dataclass, replace

from . import contracts as c
from .assistance import AssistanceError, AssistanceOutcome, AssistanceService, PreparedQuestion
from .client import CancellationToken
from .prompts import SuppliedContext, text_hash, validate_prompt_compatibility

MAX_RESPONSE_CHARS = 200_000
WORKFLOW_INTENTS = tuple(intent for intent in c.Intent if intent is not c.Intent.QUESTION)
CANDIDATE_INTENTS = frozenset({c.Intent.CREATE, c.Intent.REFINE})
REPORT_FINDINGS = {"technical_findings": c.FindingKind.TECHNICAL,
                   "scientific_findings": c.FindingKind.SCIENTIFIC,
                   "assumptions": c.FindingKind.ASSUMPTION, "scientific_questions": c.FindingKind.QUESTION}
REPORT_ARRAY_FIELDS = (*REPORT_FINDINGS, "unsupported_claims", "citations")
MAX_REPORT_ITEMS = 100
MAX_REPORT_ITEM_CHARS = 12000
RESPONSE_CONTRACT = """Return one JSON object, without markdown fences, with exactly:
answer: string; candidate: full source string or null;
technical_findings, scientific_findings, assumptions, scientific_questions,
unsupported_claims: arrays of strings; citations: array of supplied context handles.
CREATE/REFINE require a complete candidate. EXPLAIN and reviews require candidate=null.
All findings are unvalidated interpretation. Never claim scientific/runtime acceptance.
Missing parameters and evidence must remain explicit assumptions/questions.
Never run tools or apply changes. Do not return executable tool actions.
Notebook candidate is a JSON-encoded nbformat 4 document, not a code fence.
For REFINE preserve top-level metadata, cell count/order/IDs/types and metadata;
change only cell source. Clear outputs and execution_count for changed code cells;
retain unchanged outputs exactly. CREATE requires empty outputs and null execution_count.
No fabricated outputs. Cell additions/reordering require a later bounded design.
"""


def workflow_output_format(intent, mode):
    if not isinstance(mode, c.OutputMode) or mode is c.OutputMode.TEXT:
        raise AssistanceError("workflow_json_format_required")
    if mode is not c.OutputMode.JSON_SCHEMA:
        return c.OutputFormat(mode)
    candidate = intent in CANDIDATE_INTENTS
    properties = {
        "answer": {"type": "string"},
        "candidate": {"type": "string" if candidate else "null"},
        **{name: {"type": "array", "items": {"type": "string"}, "maxItems": MAX_REPORT_ITEMS}
           for name in REPORT_ARRAY_FIELDS},
    }
    schema = dict(type="object", properties=properties, required=list(properties),
                  additionalProperties=False)
    name = "pyxcybsim_workflow_candidate_v1" if candidate else "pyxcybsim_workflow_report_v1"
    return c.OutputFormat(mode, name, json.dumps(schema, ensure_ascii=False, separators=(",", ":")))


@dataclass(frozen=True)
class PreparedWorkflow:
    shared: PreparedQuestion
    original_source: str | None

    @property
    def preview(self):
        return self.shared.preview


@dataclass(frozen=True)
class StaticValidation:
    candidate_hash: str
    kind: c.ValidationKind
    api: str
    status: c.ValidationStatus
    diagnostics: tuple[str, ...] = ()

    def is_current(self, candidate: str) -> bool:
        return self.candidate_hash == text_hash(candidate)


@dataclass(frozen=True)
class WorkflowOutcome:
    assistance: AssistanceOutcome
    intent: c.Intent
    target: c.ArtifactTarget
    original_source: str | None
    source_hash: str | None
    candidate_hash: str | None = None
    diff: str = ""
    validation: tuple[StaticValidation, ...] = ()
    unsupported_claims: tuple[str, ...] = ()
    diagnostics: tuple[str, ...] = ()

    @property
    def result(self):
        return self.assistance.result


def check_workflow(request, source: str | None, *, family=None):
    """Source absence is CREATE only; destination existence is owned by the caller."""
    target = request.target
    if request.intent not in WORKFLOW_INTENTS or target is None:
        raise AssistanceError("explicit_workflow_target_required")
    if target.ownership is c.ArtifactOwnership.GENERATED:
        raise AssistanceError("generated_artifact_redirect_to_source")
    if target.kind in {c.ArtifactKind.MODELSPEC, c.ArtifactKind.EXPERIMENTSPEC}:
        if target.ownership is not c.ArtifactOwnership.DECLARATIVE:
            raise AssistanceError("declarative_authority_required")
    elif target.kind in {c.ArtifactKind.PYTHON, c.ArtifactKind.NOTEBOOK}:
        if (request.intent in {c.Intent.CREATE, c.Intent.REFINE}
                and (request.mode is not c.Mode.ADVANCED or target.ownership is not c.ArtifactOwnership.USER)):
            raise AssistanceError("advanced_user_owned_target_required")
    else:
        raise AssistanceError("unsupported_workflow_artifact")
    if request.intent is c.Intent.CREATE:
        if source is not None:
            raise AssistanceError("create_requires_new_destination")
    elif source is None:
        raise AssistanceError("workflow_source_required")
    if family is None and target.kind is c.ArtifactKind.NOTEBOOK:
        family = "notebook"
    selection = validate_prompt_compatibility(request, family=family)
    if selection.diagnostics:
        raise AssistanceError(selection.diagnostics[0])
    return selection.family


class WorkflowService:
    """No second authorization, cache, state, provider or retry implementation."""

    def __init__(self, assistance: AssistanceService):
        self.assistance = assistance

    def prepare(self, request, *, source=None, context=(), family=None,
                evidence=None, model_budget=None, conversation=None, memory=None, sources=(),
                output_mode=c.OutputMode.JSON_SCHEMA) -> PreparedWorkflow:
        family = check_workflow(request, source, family=family)
        # The source used for comparison must be the source actually sent.
        context = tuple(context)
        if any(item.handle == "workflow_source" for item in context):
            raise AssistanceError("reserved_workflow_context_handle")
        if source is not None:
            context = (SuppliedContext("workflow_source", source, request.target.handle), *context)
        request = replace(request, context_handles=tuple(item.handle for item in context))
        shared = self.assistance.prepare(request, family=family, context=context,
            evidence=evidence, model_budget=model_budget, response_contract=RESPONSE_CONTRACT,
            output_format=workflow_output_format(request.intent, output_mode),
            conversation=conversation, **({} if memory is None else {"memory": memory}),
            **({} if not sources else {"sources": sources}))
        return PreparedWorkflow(shared, source)

    def execute(self, prepared, authorization, *, cancellation=None, consistency_check=None):
        token = cancellation or CancellationToken()
        p = prepared.preview
        # Recheck source/result identity even for callers outside Workbench.
        source_items = tuple(x for x in prepared.shared.supplied_context if x.handle == "workflow_source")
        if ((prepared.original_source is None and source_items)
                or (prepared.original_source is not None and (
                    len(source_items) != 1 or source_items[0].text != prepared.original_source))
                or prepared.shared.response_contract != RESPONSE_CONTRACT
                or p.output_format != workflow_output_format(p.request.intent, p.output_format.mode)):
            raise AssistanceError("workflow_snapshot_mismatch")
        check_workflow(p.request, prepared.original_source, family=prepared.shared.family)
        outcome = self.assistance.execute(prepared.shared, authorization,
            cancellation=token, consistency_check=consistency_check)
        if outcome.result.status is not c.CompletionStatus.COMPLETED:
            return _envelope(prepared, outcome, diagnostics=outcome.diagnostics)
        result = interpret_workflow(prepared, outcome)
        if token.cancelled:
            cancelled = replace(outcome, result=replace(outcome.result,
                status=c.CompletionStatus.CANCELLED, answer=""))
            return _envelope(prepared, cancelled, diagnostics=("cancelled",))
        if consistency_check is not None:
            consistency_check()
        return result


def _envelope(prepared, outcome, **kwargs):
    return WorkflowOutcome(outcome, prepared.preview.request.intent,
        prepared.preview.request.target, prepared.original_source,
        None if prepared.original_source is None else text_hash(prepared.original_source), **kwargs)


def _json_object(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate_json_key")
            result[key] = value
        return result
    def nonfinite(_):
        raise ValueError("nonfinite_json")

    def finite_float(token):
        value = float(token)
        return value if math.isfinite(value) else nonfinite(token)

    value = json.loads(text, object_pairs_hook=pairs, parse_constant=nonfinite, parse_float=finite_float)
    if not isinstance(value, dict):
        raise ValueError("json_object_required")
    return value


def interpret_workflow(prepared: PreparedWorkflow, outcome: AssistanceOutcome) -> WorkflowOutcome:
    """Parse an untrusted report. Only local checks create validation evidence."""
    if outcome.result.status is not c.CompletionStatus.COMPLETED:
        return _envelope(prepared, outcome, diagnostics=outcome.diagnostics)
    p = prepared.preview
    try:
        if len(outcome.result.answer) > MAX_RESPONSE_CHARS:
            raise ValueError("response_limit")
        data = _json_object(outcome.result.answer)
        if set(data) != {"answer", "candidate", *REPORT_ARRAY_FIELDS}:
            raise ValueError("report_fields")
        if not isinstance(data["answer"], str):
            raise ValueError("answer_type")
        # JSON escapes can decode to isolated surrogates.
        data["answer"].encode("utf-8")
        for name in REPORT_ARRAY_FIELDS:
            items = data[name]
            if not isinstance(items, list) or len(items) > MAX_REPORT_ITEMS:
                raise ValueError("report_array")
            for item in items:
                if not isinstance(item, str) or len(item) > MAX_REPORT_ITEM_CHARS:
                    raise ValueError("report_array")
                item.encode("utf-8")
        creating = p.request.intent in CANDIDATE_INTENTS
        if creating:
            if not isinstance(data["candidate"], str) or not data["candidate"].strip():
                raise ValueError("candidate_required")
            data["candidate"].encode("utf-8")
        elif data["candidate"] is not None:
            raise ValueError("report_cannot_propose_candidate")
    except (ValueError, TypeError, RecursionError):
        # Preserve bounded raw text for inspection; it never becomes a candidate.
        raw = outcome.result.answer[:MAX_RESPONSE_CHARS].encode("utf-8", errors="backslashreplace").decode("utf-8")
        failed = replace(outcome, result=replace(outcome.result, status=c.CompletionStatus.FAILED,
                         answer=raw[:MAX_RESPONSE_CHARS]))
        return _envelope(prepared, failed, diagnostics=("malformed_workflow_response",))
    known = {item.handle: item for item in p.context.items}
    citations = tuple(known[handle] for handle in dict.fromkeys(data["citations"]) if handle in known)
    diagnostics = list(outcome.diagnostics)
    if any(handle not in known for handle in data["citations"]):
        diagnostics.append("unknown_or_unsupplied_citation")
    findings = tuple(c.Finding(kind, text) for name, kind in REPORT_FINDINGS.items() for text in data[name])
    candidate = None if not creating else c.Candidate(p.request.target, data["candidate"])
    checks = () if candidate is None else validate_candidate(
        candidate.target.kind, candidate.text, original=prepared.original_source,
        family=prepared.shared.family)
    result = replace(outcome.result, answer=data["answer"], candidate=candidate,
        findings=findings, citations=tuple(dict.fromkeys((*outcome.result.citations, *citations))),
        validation=tuple(c.ValidationEvidence(v.kind, v.candidate_hash, v.status, v.api,
            "local static; no model import or runtime", "in-memory:" + v.candidate_hash) for v in checks))
    return _envelope(prepared, replace(outcome, result=result),
        candidate_hash=None if candidate is None else text_hash(candidate.text),
        diff="" if candidate is None else source_diff(prepared.original_source, candidate.text,
                                                      p.request.target.kind),
        validation=checks, unsupported_claims=tuple(data["unsupported_claims"]),
        diagnostics=tuple(diagnostics))


def _notebook(text):
    doc = _json_object(text)
    if (type(doc.get("nbformat")) is not int or doc["nbformat"] != 4
            or type(doc.get("nbformat_minor")) is not int or not 0 <= doc["nbformat_minor"] <= 5
            or not isinstance(doc.get("metadata"), dict) or not isinstance(doc.get("cells"), list)):
        raise ValueError("notebook_structure")
    ids = []
    for cell in doc["cells"]:
        if (not isinstance(cell, dict) or cell.get("cell_type") not in {"code", "markdown", "raw"}
                or not isinstance(cell.get("metadata"), dict)):
            raise ValueError("notebook_cell_structure")
        source = cell.get("source")
        if not (isinstance(source, str) or isinstance(source, list) and all(isinstance(x, str) for x in source)):
            raise ValueError("notebook_cell_source")
        identity = cell.get("id")
        if identity is not None:
            if not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", identity) or identity in ids:
                raise ValueError("notebook_cell_identity")
            ids.append(identity)
        elif doc["nbformat_minor"] >= 5:
            raise ValueError("notebook_cell_identity")
        if cell["cell_type"] != "code" and ("outputs" in cell or "execution_count" in cell):
            raise ValueError("notebook_noncode_outputs")
        if cell["cell_type"] == "code" and ("execution_count" not in cell or not isinstance(cell.get("outputs"), list)
                or cell.get("execution_count") is not None and type(cell["execution_count"]) is not int):
            raise ValueError("notebook_outputs_structure")
    return doc


def _validate_notebook(text, original):
    doc = _notebook(text)
    old = None if original is None else _notebook(original)
    if old is not None and ({k: v for k, v in doc.items() if k != "cells"}
                != {k: v for k, v in old.items() if k != "cells"}
                or len(doc["cells"]) != len(old["cells"])):
        raise ValueError("notebook_structure_or_metadata_changed")
    for index, cell in enumerate(doc["cells"]):
        prior = None if old is None else old["cells"][index]
        if prior is not None and ({k: v for k, v in cell.items() if k not in {"source", "outputs", "execution_count"}}
                != {k: v for k, v in prior.items() if k not in {"source", "outputs", "execution_count"}}):
            raise ValueError("notebook_cell_structure_or_metadata_changed")
        changed = prior is None or cell["source"] != prior["source"]
        if cell["cell_type"] == "code":
            if changed and (cell["outputs"] or cell.get("execution_count") is not None):
                raise ValueError("notebook_changed_code_requires_unexecuted_outputs")
            if not changed and (cell["outputs"] != prior["outputs"]
                                or cell.get("execution_count") != prior.get("execution_count")):
                raise ValueError("notebook_unchanged_outputs_modified")
            ast.parse("".join(cell["source"]))
    return doc


def validate_candidate(kind, text, *, original=None, family=None) -> tuple[StaticValidation, ...]:
    """Existing declarative parsers/validators; Python syntax only; never binding."""
    identity = text_hash(text)
    api = "bounded candidate input"
    try:
        if len(text) > MAX_RESPONSE_CHARS:
            raise ValueError("candidate_size_limit")
        if kind is c.ArtifactKind.MODELSPEC:
            from core.models_py.specs.ir import LinearModelSpec
            from core.models_py.specs.parser import parse_model_spec
            from core.models_py.specs.validator import (
                validate_linear_model_spec,
                validate_nonlinear_model_spec,
            )
            api = "parse_model_spec"
            spec = parse_model_spec(text)
            linear = isinstance(spec, LinearModelSpec)
            validator = validate_linear_model_spec if linear else validate_nonlinear_model_spec
            api += " + " + validator.__name__
            if family is not None and (family == "modelspec_linear") != linear:
                raise ValueError("candidate_model_family_mismatch")
            report = validator(spec, raise_on_error=False)
            diagnostics = tuple(issue.code for issue in report.errors)
        elif kind is c.ArtifactKind.EXPERIMENTSPEC:
            from core.scenarios.experiment_specs.parser import parse_experiment_spec
            from core.scenarios.experiment_specs.validator import validate_experiment_spec
            api = "parse_experiment_spec + validate_experiment_spec (static only)"
            report = validate_experiment_spec(parse_experiment_spec(text, source_name="candidate"))
            diagnostics = tuple("experiment_static_error:" + str(issue.section) for issue in report.errors)
        elif kind is c.ArtifactKind.PYTHON:
            api = "ast.parse"
            ast.parse(text)
            diagnostics = ()
        elif kind is c.ArtifactKind.NOTEBOOK:
            api = "JSON notebook structure/metadata/output comparison + ast.parse code cells"
            _validate_notebook(text, original)
            diagnostics = ()
        else:
            raise ValueError("unsupported_static_candidate")
        status = c.ValidationStatus.FAIL if diagnostics else c.ValidationStatus.PASS
    except SyntaxError as exc:
        status, diagnostics = c.ValidationStatus.FAIL, (f"syntax_error:line_{exc.lineno}",)
    except Exception:
        # Parsers can echo supplied source: do not export exception strings.
        status, diagnostics = c.ValidationStatus.FAIL, ("candidate_parse_structure_or_validation_failed",)
    checks = (StaticValidation(identity, c.ValidationKind.STATIC, api, status, diagnostics),)
    if kind is c.ArtifactKind.EXPERIMENTSPEC:
        checks += (StaticValidation(identity, c.ValidationKind.BINDING,
            "validate_experiment_spec_model_bound (not invoked)", c.ValidationStatus.DEFERRED,
            ("model_binding_may_import_user_code",)),)
    return checks


def source_diff(original, candidate, kind):
    """Derived comparison, never a provider-controlled patch application."""
    if kind is c.ArtifactKind.NOTEBOOK:
        try:
            def cells(text):
                if text is None:
                    return []
                return [line for i, cell in enumerate(_notebook(text)["cells"])
                        for line in (f"CELL {cell.get('id', i)} [{cell['cell_type']}]\n",
                                     "".join(cell["source"]) + "\n")]
            before, after = cells(original), cells(candidate)
            cell_diff = "".join(difflib.unified_diff(before, after, fromfile="original cells",
                                                    tofile="candidate cells (not applied)"))
            raw_diff = "".join(difflib.unified_diff((original or "").splitlines(True), candidate.splitlines(True),
                                                  fromfile="original JSON", tofile="candidate JSON (not applied)"))
            return cell_diff + "\nFull notebook comparison (including metadata and outputs):\n" + raw_diff
        except (ValueError, TypeError, KeyError, RecursionError):
            before, after = (original or "").splitlines(True), candidate.splitlines(True)
    else:
        before, after = (original or "").splitlines(True), candidate.splitlines(True)
    return "".join(difflib.unified_diff(before, after, fromfile="original", tofile="candidate (not applied)"))

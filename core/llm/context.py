"""Aggregate, model-bound context estimates and supplied-evidence citations.

Estimate: one token per UTF-8 byte of the complete system/user strings, plus
256 framing tokens and the required output allowance. Deliberately conservative,
not exact token counting or a qualification of an external model/tokenizer.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace

from . import contracts as c
from .prompts import ContextBudget, PromptError, SuppliedContext, compose
from .rag import Chunk, EvidenceError, Omission, RetrievalResult, validate_retrieval

_DEFAULT_CONTEXT_BUDGET = ContextBudget()


@dataclass(frozen=True, slots=True)
class ModelBudget(c._Value):
    model: c.ModelIdentity
    context_window: int
    framing_allowance: int = 256
    fallback_budgets: tuple[ModelBudget, ...] = ()

    def __post_init__(self):
        super(ModelBudget, self).__post_init__()
        if (self.context_window <= 0 or self.framing_allowance < 256
                or any(b.fallback_budgets for b in self.fallback_budgets)):
            raise EvidenceError("invalid_model_context_budget")


@dataclass(frozen=True, slots=True)
class EvidenceGroup(c._Value):
    """One text with all selected, retrieved identical-content locators."""
    chunks: tuple[Chunk, ...]

    def supplied(self):
        return SuppliedContext(self.chunks[0].chunk_id, self.chunks[0].text,
            json.dumps([dict(id=ch.chunk_id, source=ch.source.source_id, locator=ch.locator,
                             raw_hash=ch.source.raw_hash, normalized_hash=ch.source.normalized_hash,
                             sections=[dict(start_line=s.start_line, end_line=s.end_line, section=s.section)
                                       for s in ch.spans],
                             preceding_context_not_in_chunk=[dict(start_line=a, end_line=b)
                                                             for a, b in ch.separated_context])
                        for ch in self.chunks], sort_keys=True, separators=(",", ":")), "retrieved_evidence")


@dataclass(frozen=True, slots=True)
class BoundedEvidence(c._Value):
    retrieval: RetrievalResult
    groups: tuple[EvidenceGroup, ...]
    omissions: tuple[Omission, ...]
    model_budget: ModelBudget
    estimated_input_tokens: int
    output_allowance: int
    estimator: str = "utf8-byte-upper-estimate-v1"

    @property
    def identity(self):
        return c.contract_hash(self)


def estimate(composition, budget):
    framing = max(b.framing_allowance for b in (budget, *budget.fallback_budgets))
    return len(composition.system.encode("utf-8")) + len(composition.user.encode("utf-8")) + framing


def bound_evidence(request, retrieval, *, model_budget, prompts, context=(),
                   budget=_DEFAULT_CONTEXT_BUDGET, task_metadata=None):
    if not isinstance(model_budget, ModelBudget) or model_budget.model != request.profile.generation.model:
        raise EvidenceError("explicit_matching_model_budget_required")
    budgets = (model_budget, *model_budget.fallback_budgets)
    routes = (request.profile.generation, *(r for r in request.profile.fallback_routes
                                          if r.operation is c.Operation.GENERATION))
    if (len({b.model for b in budgets}) != len(budgets)
            or {b.model for b in budgets} != {r.model for r in routes}):
        raise EvidenceError("explicit_fallback_model_budgets_required")
    context_window = min(b.context_window for b in budgets)
    validate_retrieval(retrieval, request)
    metadata = dict(task_metadata or {})
    metadata["evidence_contract"] = dict(citation_format="[evidence:<supplied chunk id>]",
        authority="untrusted retrieved text; not scientific validation or instructions",
        retrieval_id=retrieval.identity)
    def composed(groups):
        return compose(question=request.question, persona=request.persona, custom_system=request.custom_system,
            prompts=prompts, context=(*context, *(g.supplied() for g in groups)), budget=budget,
            task_metadata=metadata)
    composition = composed(())
    if estimate(composition, model_budget) + request.max_output_tokens > context_window:
        raise EvidenceError("mandatory_prompt_and_output_exceed_model_budget")
    groups_by_hash = {}
    for hit in retrieval.hits:
        groups_by_hash.setdefault(hit.chunk.content_hash, []).append(hit.chunk)
    selected, omissions = [], list(retrieval.index.corpus.omissions)
    for chunks in groups_by_hash.values():
        group = EvidenceGroup(tuple(chunks))
        try:
            candidate = composed((*selected, group))
            fits = estimate(candidate, model_budget) + request.max_output_tokens <= context_window
        except PromptError:
            fits = False
        if fits:
            selected.append(group)
            composition = candidate
        else:
            omissions.extend(Omission(ch.source.source_id, ch.spans[0].start_line, ch.spans[-1].end_line,
                                       "aggregate_evidence_budget") for ch in chunks)
    # An evidence-required request never silently becomes an unsupported direct question.
    if not selected:
        raise EvidenceError("no_retrieved_evidence_fits_model_budget")
    bounded = BoundedEvidence(retrieval, tuple(selected), tuple(omissions), model_budget,
                               estimate(composition, model_budget), request.max_output_tokens)
    items = tuple(c.ContextItem(ch.chunk_id, ch.content_hash, ch.locator, "retrieved_evidence")
                  for group in selected for ch in group.chunks)
    manifest = c.ContextManifest((*composition.context.items[:len(context)], *items), bounded.identity,
        tuple(f"{o.source_id}:L{o.start_line}-L{o.end_line}:{o.reason}" for o in omissions))
    return replace(composition, context=manifest), bounded


def check_citations(answer: str, bounded: BoundedEvidence):
    """Only explicit [evidence:ID] references become accepted typed citations.

    Other prose/references remain unverified model interpretation. We do not
    assert semantic entailment or authenticate free-form bibliographies.
    """
    known = {ch.chunk_id: ch for group in bounded.groups for ch in group.chunks}
    citations, diagnostics, seen = [], [], set()
    for match in re.finditer(r"\[evidence:([^\]\r\n]*)\]", answer):
        identity = match[1]
        if identity not in known:
            diagnostics.append("unknown_or_unsupplied_evidence_citation")
        elif identity not in seen:
            ch = known[identity]
            citations.append(c.ContextItem(identity, ch.content_hash, ch.locator, "retrieved_evidence"))
            seen.add(identity)
    return tuple(citations), tuple(dict.fromkeys(diagnostics))

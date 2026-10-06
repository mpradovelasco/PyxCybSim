"""Shared assistance: explicit input -> preview -> consent -> L1 -> review.

No Qt/notebook dependency, source actions or implicit model discovery.
PreparedQuestion holds immutable input snapshots; execute re-prepares against
current resources, settings and user/project state before any L1 cache access.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, replace

from . import contracts as c
from .client import CancellationToken, LLMClient, LLMExecutionError, serialized_payload
from .config import LLMConfig
from .context import BoundedEvidence, ModelBudget, bound_evidence, check_citations
from .profiles import bind_settings, decode_contract, digest, reject_secrets
from .prompts import (
    Composition,
    ContextBudget,
    PromptCatalog,
    PromptError,
    SuppliedContext,
    compose,
    text_hash,
    validate_prompt_compatibility,
)
from .providers.base import endpoint_history, validate_parameters
from .rag import EvidenceError, RetrievalResult, ensure_fresh, execute_embedding, prepare_embedding
from .state import StateError, StateLocations, StateStore

_DEFAULT_PERSONA_TEXT = "Explain clearly; distinguish technical findings, assumptions and scientific questions."
_DEFAULT_CONTEXT_BUDGET = ContextBudget()
DEFAULT_PERSONA = c.Persona("scientific_assistant", "1", "Scientific assistant",
    _DEFAULT_PERSONA_TEXT,
    tuple(c.Intent), "Explicit supplied context only", "Reviewable text; no validation claims",
    c.Provenance("PyxCybSim", "core/llm/assistance.py", text_hash(_DEFAULT_PERSONA_TEXT)))


class AssistanceError(ValueError):
    """Safe bounded diagnostic; original storage/vendor messages never escape."""
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class PreparedQuestion:
    preview: c.PreparedAssistance
    composition: Composition
    supplied_context: tuple[SuppliedContext, ...]
    family: str
    evidence: RetrievalResult | None = None
    model_budget: ModelBudget | None = None
    bounded_evidence: BoundedEvidence | None = None
    response_contract: str = ""


@dataclass(frozen=True)
class AssistanceOutcome:
    result: c.AssistanceResult
    cached: bool | None = None
    resolved_model: str | None = None
    diagnostics: tuple[str, ...] = ()
    endpoint_attempts: tuple[str, ...] = ()


class AssistanceService:
    def __init__(self, *, state: StateStore | None = None, config: LLMConfig | None = None,
                 catalog: PromptCatalog | None = None, budget: ContextBudget = _DEFAULT_CONTEXT_BUDGET,
                 route_factory=None, credential_resolver=None):
        self.state = state or StateStore(StateLocations.resolve())
        self.config = config or LLMConfig(use_cache=False, use_embed_cache=False)
        self.catalog = catalog or PromptCatalog()
        self.budget = budget
        self._route_factory = route_factory
        self._credential_resolver = credential_resolver

    def _state_snapshot(self):
        user = self.state.read(c.StateOwner.USER)
        project = (self.state.read(c.StateOwner.PROJECT)
                   if self.state.locations.project is not None else None)
        return user, project

    def selections(self) -> dict[str, tuple[str, ...]]:
        """Read user-owned names only; no SDK, credentials, network or writes."""
        user, _ = self._state_snapshot()
        return dict(profiles=tuple(user["profiles"]),
                    personas=(DEFAULT_PERSONA.persona_id, *user["personas"]),
                    families=self.catalog.list_families())

    def request(self, question: str, *, request_id: str, profile_id=None, persona_id=None,
                intent=c.Intent.QUESTION, mode=c.Mode.STANDARD, target=None,
                custom_system="", context_handles=(), max_output_tokens=800,
                rag_requested=False) -> c.AssistanceRequest:
        """Resolve request > project > user > shipped through the existing L1 store."""
        try:
            profile, _ = self.state.selected_profile(profile_id)
            user, project = self._state_snapshot()
            selected = c.resolve_selection(request=persona_id,
                project=None if project is None else project["selection"].get("persona"),
                user=user["defaults"].get("persona"), shipped=DEFAULT_PERSONA.persona_id,
                project_selected=project is not None)
            if selected.value in user["personas"]:
                persona = decode_contract(c.Persona, user["personas"][selected.value])
            elif selected.value == DEFAULT_PERSONA.persona_id:
                persona = DEFAULT_PERSONA
            else:
                raise AssistanceError("selected_persona_missing")
            project_root = self.state.locations.project
            return c.AssistanceRequest(request_id, intent, question, persona, profile, mode, target,
                None if project_root is None else str(project_root.parent.parent), custom_system,
                tuple(context_handles), rag_requested, max_output_tokens)
        except (StateError, ValueError, TypeError) as exc:
            if isinstance(exc, AssistanceError):
                raise
            raise AssistanceError("request_state_or_selection_invalid") from None

    def _config(self, request):
        # Even explicit immutable request profiles are subject to current privacy.
        profile, _ = self.state.resolve(shipped=request.profile, request=request.profile)
        cfg = replace(self.config, profile=None, max_output_tokens=request.max_output_tokens)
        profile = bind_settings(profile, cfg)
        return replace(cfg, profile=profile), replace(request, profile=profile)

    def prepare(self, request: c.AssistanceRequest, *, family=None, context=(),
                evidence=None, model_budget=None, response_contract="") -> PreparedQuestion:
        try:
            context = tuple(context)
            if request.rag_requested != (evidence is not None):
                raise AssistanceError("explicit_rag_evidence_required")
            if not request.rag_requested and model_budget is not None:
                raise AssistanceError("rag_model_budget_without_evidence")
            if tuple(x.handle for x in context) != request.context_handles:
                raise AssistanceError("explicit_context_manifest_mismatch")
            root = self.state.locations.project
            if request.project != (None if root is None else str(root.parent.parent)):
                raise AssistanceError("explicit_project_mismatch")
            cfg, effective = self._config(request)
            selection = validate_prompt_compatibility(effective, family=family)
            family = selection.family
            diagnostics = (*selection.diagnostics, *c.profile_policy(effective.profile).diagnostics)
            if effective.profile.generation is None:
                raise AssistanceError("generation_route_required")
            selected = self.catalog.select(family, request.intent)
            task_metadata = dict(intent=request.intent.value, mode=request.mode.value,
                    target=None if request.target is None else dict(handle=request.target.handle,
                        kind=request.target.kind.value, ownership=request.target.ownership.value,
                        source=request.target.source_handle))
            if response_contract:
                task_metadata["response_contract"] = response_contract
            bounded = None
            if request.rag_requested:
                composition, bounded = bound_evidence(effective, evidence, model_budget=model_budget,
                    prompts=selected, context=context, budget=self.budget, task_metadata=task_metadata)
            else:
                composition = compose(question=request.question, persona=request.persona,
                    custom_system=request.custom_system, prompts=selected, context=context, budget=self.budget,
                    task_metadata=task_metadata)
            params = dict(max_output_tokens=cfg.max_output_tokens, temperature=cfg.temperature,
                          top_p=cfg.top_p, stop_sequences=cfg.stop_sequences)
            validate_parameters(**params, timeout_s=cfg.timeout_s)
            caching = bool(cfg.use_cache and effective.profile.persistent_payloads)
            payload = dict(system=composition.system, user=composition.user,
                           model=effective.profile.generation.model.requested, parameters=params, cache=caching)
            reject_secrets(payload)
            client = LLMClient(cfg, state_locations=self.state.locations)
            routes = (effective.profile.generation, *(r for r in effective.profile.fallback_routes
                                                     if r.operation is c.Operation.GENERATION))
            preview = c.PreparedAssistance(effective, serialized_payload(c.Operation.GENERATION, payload),
                composition.context, composition.prompt_hashes, routes, c.Action.SEND,
                digest(self._state_snapshot()), client.cache_plan(c.Operation.GENERATION, caching),
                token_estimate=None if bounded is None else bounded.estimated_input_tokens,
                diagnostics=tuple(diagnostics))
            return PreparedQuestion(preview, composition, context, family, evidence, model_budget,
                                    bounded, response_contract)
        except AssistanceError:
            raise
        except PromptError as exc:
            raise AssistanceError(str(exc)) from None
        except EvidenceError as exc:
            raise AssistanceError(str(exc)) from None
        except (StateError, ValueError, TypeError):
            raise AssistanceError("preparation_state_policy_or_input_invalid") from None

    def prepare_index(self, request, corpus, *, recipe, persist_index_metadata=False):
        """Explicit document embedding preview; does not construct providers."""
        return prepare_embedding(self, request, corpus=corpus, recipe=recipe,
                                 persist_index_metadata=persist_index_metadata)

    def prepare_query(self, request, index):
        """Query embeddings have a separate action, role and authorization."""
        return prepare_embedding(self, request, index=index)

    def execute_evidence(self, prepared, authorization, *, cancellation=None):
        return execute_embedding(self, prepared, authorization, cancellation=cancellation)

    @staticmethod
    def authorize(prepared: PreparedQuestion, *, explicit_action: bool,
                  remote_egress_confirmed: bool = False) -> c.ExecutionAuthorization:
        p = prepared.preview
        auth = c.ExecutionAuthorization(explicit_action, p.action, p.preview_hash, p.context_hash,
            p.config_hash, p.authorization_epoch, p.routes, remote_egress_confirmed)
        if not c.authorization_policy(p, auth).allowed:
            raise AssistanceError("authorization_rejected")
        return auth

    @staticmethod
    def cancel(token: CancellationToken) -> None:
        token.cancel()

    def execute(self, prepared: PreparedQuestion, authorization: c.ExecutionAuthorization | None,
                *, cancellation: CancellationToken | None = None,
                consistency_check: Callable[[], None] | None = None) -> AssistanceOutcome:
        """Compose caller and evidence invariants at existing bounded L1 checkpoints.

        Callbacks must be thread-safe, read-only and independent of UI objects.
        L1 sanitizes failures and owns terminal classification, retries and cache.
        """
        p = prepared.preview
        try:
            if not c.authorization_policy(p, authorization).allowed:
                raise AssistanceError("authorization_rejected")
            current = self.prepare(p.request, family=prepared.family, context=prepared.supplied_context,
                                   evidence=prepared.evidence, model_budget=prepared.model_budget,
                                   response_contract=prepared.response_contract)
            if current != prepared:
                raise AssistanceError("stale_preparation")
            cfg, _ = self._config(p.request)
            payload = json.loads(p.serialized_messages)
            # A fresh L1 client per execution avoids reuse after cancellation.
            client = LLMClient(cfg, state_locations=self.state.locations,
                               route_factory=self._route_factory, credential_resolver=self._credential_resolver)
            execution_check = consistency_check
            if prepared.evidence is not None:
                def execution_check():
                    if consistency_check is not None:
                        consistency_check()
                    ensure_fresh(prepared.evidence.index.corpus)
            try:
                answer = client.ask(payload["user"], system=payload["system"], model=payload["model"],
                    cache=payload["cache"], **payload["parameters"], preview=p,
                    authorization=authorization, cancellation=cancellation,
                    consistency_check=execution_check)
            finally:
                # In-flight cancellation is closed asynchronously by L1; do not
                # block waiting for a provider whose transport ignores cancellation.
                if not client._closed:
                    client.close()
            citations, diagnostics = ((), ()) if prepared.bounded_evidence is None else check_citations(
                answer.text, prepared.bounded_evidence)
            return AssistanceOutcome(c.AssistanceResult(p.request.request_id, p.preview_hash,
                c.CompletionStatus.COMPLETED, answer.text, citations=citations,
                provenance=answer.provenance, usage=answer.usage),
                answer.cached, answer.model, diagnostics,
                endpoint_attempts=endpoint_history(answer.meta.get("endpoint_attempts")))
        except LLMExecutionError as exc:
            status = c.CompletionStatus.CANCELLED if exc.code == "cancelled" else c.CompletionStatus.FAILED
            usage = c.Usage(**{k: exc.meta.get(k) for k in ("wall_seconds", "attempt_seconds", "lookup_seconds")})
            return AssistanceOutcome(c.AssistanceResult(p.request.request_id, p.preview_hash, status,
                provenance=exc.provenance, usage=usage), diagnostics=(exc.code,),
                endpoint_attempts=endpoint_history(exc.meta.get("endpoint_attempts")))
        except AssistanceError as exc:
            return AssistanceOutcome(c.AssistanceResult(p.request.request_id, p.preview_hash,
                c.CompletionStatus.FAILED), diagnostics=(exc.code,))
        except Exception:
            return AssistanceOutcome(c.AssistanceResult(p.request.request_id, p.preview_hash,
                c.CompletionStatus.FAILED), diagnostics=("assistance_execution_failed",))

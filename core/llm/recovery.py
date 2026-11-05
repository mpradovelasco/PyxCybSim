"""Pure cause-specific recovery choices; no execution, I/O or permission grants."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ContextRecoveryDecision:
    cause: str
    message: str
    actions: tuple[str, ...]

    @property
    def permits_loss_proposal(self):
        return "loss" in self.actions


def classify(diagnostic):
    code = diagnostic.split(";", 1)[0]
    if code == "continuity_pending_needs_space":
        return ContextRecoveryDecision("request capacity", "Compaction could not free enough space for this question. "
            "Reduce the response maximum or choose a route with more capacity. If you selected documents, consider smaller excerpts.",
            ("settings", "documents", "details"))
    if code in {"explicit_context_budget_exceeded", "attachment_selection_limit"}:
        return ContextRecoveryDecision("selection", "The selected documents exceed per-item, item-count or total selection limits. "
            "This is local admission, not evidence of model capacity exhaustion. Choose smaller excerpts, partial retrieval "
            "or staged reading, or review the document preset. Nothing was sent.", ("documents", "settings", "details"))
    if code in {"attachment_file_size_limit", "attachment_collection_size_limit"}:
        return ContextRecoveryDecision("acquisition", "The explicit files exceed the local acquisition resource envelope. "
            "Use the Documents preset within its measured limits or select smaller saved inert files. "
            "A larger model cannot change this local read bound.", ("documents", "settings", "details"))
    if code in {"source_size_limit", "source_collection_size_limit", "collection_size_limit",
            "collection_chunk_limit", "embedding_batch_limit_or_empty_evidence", "embedding_payload_size_limit"}:
        return ContextRecoveryDecision("retrieval resources", "The independent Sources/RAG acquisition or embedding envelope cannot admit this evidence. "
            "The Documents preset does not raise those limits. Select smaller explicit saved sources, exact excerpts or individually reviewed stages; "
            "conversation compaction cannot fix this limit. No partial retrieval is an exhaustive analysis.", ("documents", "details"))
    if code == "continuity_mandatory_context_exceeds_budget":
        return ContextRecoveryDecision("mandatory documents", "Mandatory documents and the reserved response cannot fit the effective request budget. "
            "Conversation compaction cannot recover their space. Select excerpts, partial retrieval or staged analysis, "
            "or review the output allowance and a suitable qualified route. Your question is preserved.", ("documents", "settings", "details"))
    if code in {"mandatory_prompt_and_output_exceed_model_budget", "auto_output_below_floor",
            "complete_prompt_exceeds_input_budget", "canonical_serialized_request_limit"}:
        return ContextRecoveryDecision("request capacity", "The complete input and response reservation exceed an effective route or application budget. "
            "Review output/model details or choose excerpts, partial retrieval or stages. All authorized fallbacks must fit.", ("settings", "documents", "details"))
    if code in {"complete_route_capacity_required", "explicit_matching_model_budget_required",
            "explicit_generation_model_windows_required", "explicit_fallback_model_budgets_required",
            "explicit_fallback_route_capacities_required"}:
        return ContextRecoveryDecision("unknown capacity", "Model capacity unknown for at least one effective route. "
            "Review route evidence and the bounded unverified-attempt policy; no free-window percentage is established.", ("settings", "details"))
    if code in {"continuity_no_eligible_old_exchanges", "continuity_originals_exceed_budget"}:
        return ContextRecoveryDecision("no eligible history", "No eligible old exchanges can recover enough space under this plan. "
            "Compact now cannot shrink documents or recent complete turns. Choose document ranges/stages or review model/output settings.", ("documents", "settings", "details"))
    if code == "continuity_required_detail_exceeds_target":
        return ContextRecoveryDecision("strict infeasible", "Required scientific quantities cannot fit this strict summary target. "
            "Try Light in Settings, retain full history with another context strategy, or explicitly review reduced-fidelity compaction. "
            "No quantity will be silently dropped from a strict summary.", ("settings", "retry", "loss", "details"))
    if code == "continuity_parameter_or_unit_missing":
        return ContextRecoveryDecision("scientific fidelity", "The summary omitted or changed required numeric values or units. "
            "Try Light then Compact now, another model, or separately review permitted information loss. Originals remain authoritative.", ("settings", "retry", "loss", "details"))
    if code in {"continuity_mandatory_pins_exceed_target", "continuity_mandatory_pin_missing"}:
        return ContextRecoveryDecision("mandatory pins", "Mandatory protected quotations cannot be retained in this result or target. "
            "No admissible lossy summary is available under these constraints. Choose Light, a different plan or preserve full information.", ("settings", "documents", "details"))
    if code == "continuity_scientific_quantity_invented":
        return ContextRecoveryDecision("invented quantity", "The summary introduced a scientific quantity absent from its historical input. "
            "Information-loss consent cannot authorize invented facts. Retry Compact now or choose another model.", ("retry", "settings", "details"))
    if code in {"continuity_missing_summary_structure", "continuity_invalid_summary_size_or_format", "continuity_summary_too_generic"}:
        return ContextRecoveryDecision("summary format", "The summary format, length or specific detail failed admission. "
            "Try Light then Compact now, or choose another model. Reduced fidelity cannot accept malformed output.", ("retry", "settings", "details"))
    if code.startswith("continuity_generation_incomplete"):
        return ContextRecoveryDecision("incomplete output", "The provider did not finish a usable complete summary. "
            "Review response allowance and finish reason in Audit, then retry Compact now or choose another model.", ("settings", "retry", "details"))
    if code == "continuity_provider_failed":
        return ContextRecoveryDecision("provider failure", "The provider could not generate the summary. "
            "Check connection/model settings and Audit before explicitly retrying Compact now.", ("settings", "retry", "details"))
    if code in {"stale_preparation", "request_invalidated", "request_changed_prepare_again"} or "changed" in code or "stale" in code:
        return ContextRecoveryDecision("stale input", "The source or configuration changed. Re-select or re-consult the intended source, "
            "then prepare and review again. Stale content will not be sent or applied.", ("documents", "settings", "details"))
    if "authorization" in code or "consent" in code or "loss_decision" in code:
        return ContextRecoveryDecision("permission", "The operation's authorization or loss decision is missing, revoked or expired. "
            "Review the current scope and explicitly authorize a fresh operation; your question is preserved.", ("settings", "details"))
    return ContextRecoveryDecision("other", "The operation stopped. Review Audit and the current inputs before choosing another method.", ("details",))

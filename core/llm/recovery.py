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
        return ContextRecoveryDecision("request capacity", "The pending question still needs more context space. "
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
    if code in {"continuity_no_eligible_old_exchanges", "continuity_history_too_small"}:
        return ContextRecoveryDecision("no eligible history",
            "There is not enough older conversation to compact usefully yet. Your messages are unchanged.", ())
    if code in {"continuity_summary_not_beneficial", "continuity_summary_does_not_admit_request"}:
        return ContextRecoveryDecision("no benefit", "This summary would not free enough space to help. "
            "Your messages are unchanged.", ())
    if code == "continuity_originals_exceed_budget":
        return ContextRecoveryDecision("compaction input limit", "The compaction input limit cannot fit a complete older exchange "
            "or the current summary. Reduce the response maximum if you need room for the pending question.", ("settings", "documents", "details"))
    if code == "continuity_recovery_exhausted":
        return ContextRecoveryDecision("request capacity", "Compaction has reached its attempt limit for this question. "
            "Reduce the response maximum to free context space.", ("settings", "documents", "details"))
    if code == "continuity_required_detail_exceeds_target":
        return ContextRecoveryDecision("strict infeasible", "Required scientific quantities exceed the strict summary size limit. "
            "Keep the original exchanges and review the response maximum if you need more room.", ("settings", "loss", "details"))
    if code == "continuity_parameter_or_unit_missing":
        return ContextRecoveryDecision("scientific fidelity", "The summary omitted or changed required numeric values or units. "
            "Review the model before compacting again.", ("settings", "retry", "loss", "details"))
    if code == "continuity_mandatory_pins_exceed_target":
        return ContextRecoveryDecision("mandatory pins", "The protected quotations cannot fit within this summary's size limit. "
            "Keep the original exchanges.", ("details",))
    if code == "continuity_mandatory_pin_missing":
        return ContextRecoveryDecision("mandatory pins", "The summary omitted or altered a protected quotation. "
            "Keep the originals and review the model before trying again.", ("settings", "details"))
    if code == "continuity_scientific_quantity_invented":
        return ContextRecoveryDecision("invented quantity", "The summary introduced a scientific quantity absent from the older exchanges. "
            "Review the model before compacting again.", ("settings", "details"))
    if code == "continuity_summary_exceeds_limit":
        return ContextRecoveryDecision("summary size", "The provider returned a summary above the application's character limit. "
            "Review the compaction level or model before trying again.", ("settings", "details"))
    if code in {"continuity_missing_summary_structure", "continuity_invalid_summary_size_or_format", "continuity_summary_too_generic"}:
        return ContextRecoveryDecision("summary format", "The summary had an invalid format or lacked the required sections or detail. "
            "Retry compaction or choose another model.", ("retry", "settings", "details"))
    if code == "continuity_generation_incomplete":
        return ContextRecoveryDecision("incomplete output", "The provider stopped before finishing the summary. "
            "Review the model and response length setting before trying again.", ("settings", "details"))
    if code == "continuity_generation_incomplete_or_mismatched":
        return ContextRecoveryDecision("summary identity", "The returned summary could not be matched to the prepared conversation. "
            "Review the operation in Audit.", ("details",))
    if code == "continuity_provider_failed":
        return ContextRecoveryDecision("provider failure", "The provider could not generate the summary. "
            "Check the selected model or connection.", ("settings", "details"))
    if code == "compaction_authorization_declined":
        return ContextRecoveryDecision("permission", "You declined remote compaction. Your messages and draft are unchanged.", ("details",))
    if code in {"compaction_approval_expired", "compaction_session_consent_required", "compaction_loss_decision_expired"}:
        return ContextRecoveryDecision("permission", "Compaction approval expired or the route changed. "
            "Prepare compaction again to review the current scope.", ("retry", "details"))
    if code in {"stale_preparation", "request_invalidated", "request_changed_prepare_again"} or "changed" in code or "stale" in code:
        return ContextRecoveryDecision("stale input", "The source or configuration changed. Re-select or re-consult the intended source, "
            "then prepare and review again. Stale content will not be sent or applied.", ("documents", "settings", "details"))
    if "authorization" in code or "consent" in code or "loss_decision" in code:
        return ContextRecoveryDecision("permission", "The operation's authorization or loss decision is missing, revoked or expired. "
            "Review the current scope and explicitly authorize a fresh operation; your question is preserved.", ("settings", "details"))
    return ContextRecoveryDecision("other", "The operation stopped. Review Audit and the current inputs before choosing another method.", ("details",))

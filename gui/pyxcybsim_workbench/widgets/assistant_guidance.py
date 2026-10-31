"""Assistant presentation guidance; no state, provider or authorization owner."""


def model_listing_feedback(code):
    """Allowlisted diagnostics only; never display transport exception text."""
    cause = code.removeprefix("model_listing_")
    reasons = {
        "unsupported": "Listing unavailable: this adapter has no model-list operation.",
        "unsupported_capability": "Listing unavailable: the provider does not implement model listing.",
        "listing_endpoint_unavailable": "Listing unavailable at this endpoint (HTTP 404/405/501). Check adapter and endpoint in Manage LLM profiles, or enter a model identifier manually.",
        "authentication_or_permission": "Listing denied: check this profile's account, credential reference and permissions.",
        "credential_missing": "Listing unavailable: this profile's credential reference cannot be resolved.",
        "provider_sdk_unavailable": "Listing unavailable: this provider integration is not installed in om_env.",
        "connection_unavailable": "Listing transport error: the configured server is unreachable. Check its address and availability.",
        "timeout": "Listing timed out. Check server availability before trying Refresh again.",
        "total_deadline_exceeded": "Listing timed out. Check server availability before trying Refresh again.",
        "provider_configuration_invalid": "Listing rejected: review the endpoint and adapter in Manage LLM profiles.",
        "provider_invalid_response": "Listing failed: the endpoint returned an incompatible model list. Review its adapter and endpoint.",
        "invalid_request_or_response": "Listing failed: the endpoint or response is incompatible with this adapter.",
        "rate_limit": "Listing rate limited: wait before requesting another refresh.",
        "quota_exhausted": "Listing denied by account quota. Check the account before retrying.",
        "transient_http": "Listing server error: retry later or check server status.",
        "remote_egress_not_permitted": "Listing blocked by effective remote permissions. Review the profile and project policy.",
        "generation_route_required": "Listing unavailable: this profile has no generation route. Edit it in Manage LLM profiles.",
        "stale_preparation": "Listing cancelled because configuration changed. Review the current profile before refreshing.",
    }
    return (reasons.get(cause, "Listing failed; the cause is unclassified. Inspect the safe diagnostic in Audit and review this profile.")
        + " Current model preserved. No conversation or files were sent. Manage LLM profiles to review configuration.")

"""Offline Workbench forms over the shared profile/state contracts."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
from urllib.parse import urlsplit

from core.llm import contracts as c
from core.llm.profiles import (
    API_ENDPOINTS,
    decode_contract,
    favorite_models,
    model_identifier,
    validate_profile_routes,
    with_favorite_models,
)
from core.llm.providers.base import capabilities, effective_capabilities
from core.llm.state import StateError


def evidence_review_note(evidence, *, today=None):
    """Display-only maintenance metadata; never part of availability or consent."""
    if evidence is None:
        return ""
    note = (f"Last evidence review: {evidence.checked_date}. "
            f"Maintenance review recommended by {evidence.review_until}. "
            "Capabilities do not expire by calendar.")
    try:
        due = date.fromisoformat(evidence.review_until)
    except (TypeError, ValueError):
        return note
    if (date.today() if today is None else today) > due:
        note += " Maintenance review is due."
    return note


def effort_reason_text(code):
    return {
        "adapter_effort_not_implemented": "This provider integration cannot set reasoning effort; use Default.",
        "model_effort_not_documented": "Reasoning effort is not evidenced for this model; use Default or a compatible model.",
        "profile_api_flavor_must_be_responses": "The profile API flavor must be Responses for this effort control.",
        "official_openai_endpoint_required": "Reasoning evidence applies only to the official OpenAI endpoint.",
        "runtime_identity_not_verified": "The runtime declaration does not match a qualified official OpenAI Responses route.",
        "adapter_contract_version_not_verified": "The profile declares an unreviewed adapter version. Use Default or review the profile.",
        "runtime_version_not_verified": "The profile declares an unreviewed runtime version. Use Default or review the profile.",
        "sdk_serialization_not_verified": "The installed SDK and HTTP transport have no verified effort serialization for this route.",
        "capability_evidence_review_expired": "Maintenance review is recommended; capability availability follows technical compatibility.",
        "model_revision_not_verified": "This model revision has not been reviewed for explicit effort. Use Default.",
        "stored_route_restricts_support": "This profile restricts generation support. Select an enabled profile.",
        "offline_tested_not_provider_qualified": "Documented model/API and offline adapter serialization support effort; real-provider qualification remains unknown.",
        "offline_tested_with_historical_acceptance": "Documented model/API and offline adapter serialization support effort. UX3-2 recorded acceptance for none and low.",
    }.get(code, "Reasoning unavailable for this route; use Default and review route evidence.")


@dataclass(frozen=True)
class RouteDraft:
    enabled: bool = False
    adapter: str = "local"
    model: str = ""
    endpoint: str = "http://127.0.0.1:8080"
    locality: str = "local"
    attested: bool = False
    credential_store: str = "environment"
    credential_name: str = ""


@dataclass(frozen=True)
class ProfileDraft:
    name: str
    kind: str
    generation: RouteDraft
    embedding: RouteDraft
    remote: bool = False
    persistent: bool = False
    keep_fallback: bool = True
    parameters: c.ProfileParameters | None = None
    copy_from: str | None = None
    favorites: tuple[str, ...] | None = None


class ProfileConfiguration:
    """One editor session, with conditional mutations and no provider access."""

    def __init__(self, assistance, *, active_id=None):
        self.assistance = assistance
        self.state = assistance.state
        self.active_id = active_id
        self.refresh()

    def refresh(self):
        self.snapshot = self.state.profile_configuration()

    @property
    def names(self):
        return tuple(self.snapshot[0]["profiles"])

    def profile(self, name):
        return decode_contract(c.ResolvedProfile, self.snapshot[0]["profiles"][name])

    def draft(self, name):
        profile = self.profile(name)
        def route(value):
            if value is None:
                return RouteDraft()
            return RouteDraft(True, value.provider.adapter, value.model.requested,
                value.runtime.endpoint, value.runtime.locality.value,
                bool(value.runtime.trust_evidence and (value.runtime.no_cloud_forwarding
                    if value.runtime.locality is c.Locality.LOCAL else value.runtime.remote_tls_verified)),
                "environment" if value.credential is None else value.credential.store.value,
                "" if value.credential is None else value.credential.name)
        return ProfileDraft(profile.profile_id, profile.kind.value, route(profile.generation),
            route(profile.embedding), profile.allow_remote_egress, profile.persistent_payloads,
            True, profile.parameters, favorites=favorite_models(profile))

    def build(self, draft, *, original=None):
        source = original or draft.copy_from
        base = None if source is None else self.profile(source)
        name = draft.name.strip()
        if not name or len(name) > 200:
            raise ValueError("profile_name_required")
        if original is not None and name != original or original is None and name in self.names:
            raise ValueError("profile_name_in_use_or_rename")
        def route(item, operation, previous):
            if not item.enabled:
                return None
            model_identifier(item.model.strip())
            endpoint = item.endpoint.strip().rstrip("/")
            parts = urlsplit(endpoint)
            if parts.scheme not in {"http", "https"} or not parts.hostname:
                raise ValueError("http_endpoint_required")
            if not item.attested:
                raise ValueError("runtime_declaration_required")
            locality = c.Locality(item.locality)
            if locality is c.Locality.UNKNOWN:
                raise ValueError("runtime_declaration_required")
            credential = (None if not item.credential_name.strip() else
                c.CredentialReference(c.CredentialStore(item.credential_store), item.credential_name.strip()))
            adapter = item.adapter
            if adapter not in {"local", *API_ENDPOINTS}:
                raise ValueError("unknown_adapter")
            if adapter != "local" and credential is None:
                raise ValueError("credential_reference_required")
            runtime = c.RuntimeIdentity(adapter, None, endpoint, locality,
                "user-declared destination; not model qualification",
                locality is c.Locality.LOCAL, locality is c.Locality.REMOTE)
            support = capabilities(adapter)
            provider = c.ProviderIdentity(adapter, "l1-1",
                "responses" if adapter == "openai" else "generateContent" if adapter == "gemini" else "chat/completions")
            model = c.ModelIdentity(item.model.strip())
            if previous is not None and previous.provider.adapter == adapter:
                support, provider = previous.capabilities, previous.provider
                if previous.model.requested == model.requested:
                    model = previous.model
                if previous.runtime.endpoint == endpoint and previous.runtime.locality is locality:
                    runtime = previous.runtime
            return c.RouteIdentity(operation, provider, runtime, model, support, credential)
        value = c.ResolvedProfile(name, "1", c.ProfileKind(draft.kind),
            route(draft.generation, c.Operation.GENERATION, None if base is None else base.generation),
            route(draft.embedding, c.Operation.EMBEDDING, None if base is None else base.embedding),
            allow_remote_egress=draft.remote, persistent_payloads=draft.persistent,
            fallback_routes=() if base is None or not draft.keep_fallback else base.fallback_routes,
            parameters=draft.parameters)
        if base is not None:
            value = replace(base, profile_id=name, generation=value.generation, embedding=value.embedding,
                kind=value.kind, allow_remote_egress=value.allow_remote_egress,
                persistent_payloads=value.persistent_payloads, fallback_routes=value.fallback_routes,
                parameters=value.parameters, execution_settings_hash="", retention_policy_hash="")
        if draft.favorites is not None and (value.generation is not None or draft.favorites):
            value = with_favorite_models(value, draft.favorites)
        decision = c.profile_policy(value)
        if not decision.allowed:
            raise ValueError(decision.diagnostics[0])
        validate_profile_routes(value)
        return value

    def save(self, draft, *, original=None, allow_remote=None):
        value = self.build(draft, original=original)
        self.snapshot = self.state.change_profile(self.snapshot, value=value, allow_remote=allow_remote)
        return value

    def duplicate(self, original, name):
        if not name.strip() or name in self.names:
            raise ValueError("profile_name_in_use_or_rename")
        value = replace(self.profile(original), profile_id=name.strip(), execution_settings_hash="",
            retention_policy_hash="")
        self.snapshot = self.state.change_profile(self.snapshot, value=value)
        return value

    def select(self, name):
        self.snapshot = self.state.change_profile(self.snapshot, default_id=name)

    def delete(self, name, *, confirmed=False):
        if not confirmed:
            raise StateError("profile_deletion_confirmation_required")
        self.snapshot = self.state.change_profile(self.snapshot, delete_id=name, active_id=self.active_id)

    def describe(self, name):
        """Readable raw/effective policy; invalid configuration remains repairable."""
        user, project = self.snapshot
        value = self.profile(name)
        from core.llm.profiles import profile_config
        cfg = profile_config(value, self.assistance.config)
        policy = {} if project is None else project["context_policy"]
        lines = [f"User default: {user['defaults'].get('profile', 'not set')}",
            f"Profile default output ceiling: {800 if value.parameters is None or value.parameters.max_output_tokens is None else value.parameters.max_output_tokens:,} total tokens. "
            "Conversation override takes precedence; preparation determines route headroom/effective output. Reasoning may share this allowance.",
            f"Project selection (inherited): {None if project is None else project['selection'].get('profile')}",
            "Request selection takes precedence. Conversation remains open.",
            f"Remote permission: profile={value.allow_remote_egress}, user={user['privacy']['allow_remote']}, "
            f"project={policy.get('allow_remote', True)}; consent is still required for each remote operation.",
            f"Persistent payloads effective: {value.persistent_payloads and user['privacy']['persistent_payloads'] and policy.get('persistent_payloads', True)}. "
            "History opt-in and cache settings remain separate."]
        for route in (value.generation, value.embedding, *value.fallback_routes):
            if route is None:
                continue
            support = route.capabilities.generation if route.operation is c.Operation.GENERATION else route.capabilities.embeddings
            lines.append(f"{route.operation.value}: {route.provider.adapter} / {route.model.requested} / "
                f"{route.runtime.endpoint} · adapter {support.value}; model qualification UNKNOWN")
            from core.llm.credentials import credential_availability
            lines.append(credential_availability(route.credential))
            for item in effective_capabilities(route, cfg):
                lines.append(f"Effort: {item.route_effort.value}; qualification: {item.qualification.value}; "
                    + effort_reason_text(item.reason) + f" ({item.reason})")
        if cfg.temperature is not None or cfg.top_p is not None:
            lines.append("Sampling defaults (temperature/top-p) conflict with active reasoning; remove them or choose explicit none on a supported route.")
        lines.append("Every configured fallback must support the selected effort. Model names and favorites establish no support.")
        lines.append(f"Fallback: {len(value.fallback_routes)} explicitly configured routes; none added automatically.")
        return "\n".join(lines)

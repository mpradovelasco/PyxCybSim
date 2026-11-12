"""Pure LLM V1 value and policy contracts; no execution or persistence.

Inputs describe facts established by trusted callers, not by model responses.
Hashes bind snapshots; they are not signatures, secret scanners or proof that
an endpoint is local. Existing package eager imports remain outside this module.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, fields
from enum import StrEnum
from functools import lru_cache
from types import UnionType
from typing import get_args, get_origin, get_type_hints
from urllib.parse import urlsplit

PRODUCT_OUTPUT_LIMIT = 100_000


def _matches(value: object, annotation: object) -> bool:
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is UnionType:
        return any(_matches(value, arg) for arg in args)
    if origin is tuple:
        return type(value) is tuple and all(_matches(item, args[0]) for item in value)
    if annotation in (str, int, bool, float, type(None)):
        return type(value) is annotation
    return isinstance(value, annotation)


@lru_cache(maxsize=128)
def _validation_fields(contract_type: type) -> tuple[tuple[str, object], ...]:
    """Reuse static schema metadata, never values or validation decisions."""
    hints = get_type_hints(contract_type)
    return tuple((item.name, hints[item.name]) for item in fields(contract_type))


@dataclass(frozen=True, slots=True)
class _Value:
    """Reject mutable containers and mistyped policy values at construction."""

    def __post_init__(self) -> None:
        for name, annotation in _validation_fields(type(self)):
            if not _matches(getattr(self, name), annotation):
                raise TypeError(f"{type(self).__name__}.{name}: invalid contract type")


def _plain(value: object) -> object:
    if isinstance(value, _Value):
        return {item.name: _plain(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, tuple):
        return [_plain(item) for item in value]
    return value


def contract_hash(value: _Value) -> str:
    """Hash the entire typed snapshot, without I/O or credential resolution."""
    payload = {"type": type(value).__name__, "schema": 1, "value": _plain(value)}
    return hashlib.sha256(json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


class Mode(StrEnum):
    STANDARD = "standard"
    ADVANCED = "advanced"


class Intent(StrEnum):
    QUESTION = "question"
    CREATE = "create"
    REFINE = "refine"
    TECHNICAL_REVIEW = "technical_review"
    SCIENTIFIC_REVIEW = "scientific_review"
    EXPLAIN = "explain"


class OutputMode(StrEnum):
    TEXT = "text"
    JSON_OBJECT = "json_object"
    JSON_SCHEMA = "json_schema"
    PROMPT_ONLY_JSON = "prompt_only_json"


@dataclass(frozen=True, slots=True)
class OutputFormat(_Value):
    """Versioned schema name and exact immutable JSON for a prepared response."""

    mode: OutputMode = OutputMode.TEXT
    schema_name: str | None = None
    schema_json: str | None = None

    def __post_init__(self):
        super(OutputFormat, self).__post_init__()
        if self.mode is not OutputMode.JSON_SCHEMA:
            if self.schema_name is not None or self.schema_json is not None:
                raise ValueError("schema_requires_json_schema_mode")
            return
        if (self.schema_name is None or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", self.schema_name)
                or self.schema_json is None):
            raise ValueError("structured_schema_identity_required")
        schema = json.loads(self.schema_json)
        if not isinstance(schema, dict) or self.schema_json != json.dumps(
                schema, ensure_ascii=False, separators=(",", ":"), allow_nan=False):
            raise ValueError("invalid_structured_schema_json")

    @property
    def native(self) -> bool:
        return self.mode in {OutputMode.JSON_OBJECT, OutputMode.JSON_SCHEMA}

    @property
    def review_label(self) -> str:
        if self.mode is OutputMode.JSON_SCHEMA:
            return f"Provider JSON Schema · {self.schema_name} · {contract_hash(self)}"
        return {
            OutputMode.TEXT: "Text",
            OutputMode.JSON_OBJECT: "Provider JSON object",
            OutputMode.PROMPT_ONLY_JSON: "Prompt-only JSON · lower assurance",
        }[self.mode]


TEXT_OUTPUT_FORMAT = OutputFormat()


class ArtifactKind(StrEnum):
    MODELSPEC = "modelspec"
    EXPERIMENTSPEC = "experimentspec"
    PYTHON = "python"
    NOTEBOOK = "notebook"
    DATASET = "dataset"
    METRICS = "metrics"


class ArtifactOwnership(StrEnum):
    DECLARATIVE = "declarative"
    USER = "user"
    GENERATED = "generated"
    UNKNOWN = "unknown"


class Action(StrEnum):
    SEND = "send"
    LIST_MODELS = "list_models"
    BUILD_INDEX = "build_index"
    QUERY_EMBEDDING = "query_embedding"
    EXECUTE_CODE = "execute_code"
    MUTATE_SOURCE = "mutate_source"
    INVOKE_TOOL = "invoke_tool"


class ProfileKind(StrEnum):
    LOCAL = "LOCAL"
    HYBRID = "HYBRID"
    CLOUD = "CLOUD"


class Locality(StrEnum):
    LOCAL = "local"
    REMOTE = "remote"
    UNKNOWN = "unknown"


class Operation(StrEnum):
    GENERATION = "generation"
    EMBEDDING = "embedding"


class Support(StrEnum):
    SUPPORTED = "supported"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class PolicyDecision(_Value):
    diagnostics: tuple[str, ...] = ()

    @property
    def allowed(self) -> bool:
        return not self.diagnostics


@dataclass(frozen=True, slots=True)
class Provenance(_Value):
    author: str
    source: str
    content_hash: str


@dataclass(frozen=True, slots=True)
class Persona(_Value):
    persona_id: str
    version: str
    display_name: str
    system_text: str
    scope: tuple[Intent, ...]
    context_policy: str
    output_policy: str
    provenance: Provenance
    requested_actions: tuple[Action, ...] = ()
    requested_remote_egress: bool = False


@dataclass(frozen=True, slots=True)
class ArtifactTarget(_Value):
    handle: str
    kind: ArtifactKind
    ownership: ArtifactOwnership
    source_handle: str | None = None
    cell_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ContextItem(_Value):
    handle: str
    content_hash: str
    locator: str
    role: str
    truncated: bool = False


@dataclass(frozen=True, slots=True)
class ContextManifest(_Value):
    items: tuple[ContextItem, ...] = ()
    retrieval_manifest_hash: str | None = None
    omissions: tuple[str, ...] = ()


class CredentialStore(StrEnum):
    ENVIRONMENT = "environment"
    OS_STORE = "os_store"
    APPROVED_STORE = "approved_store"


@dataclass(frozen=True, slots=True)
class CredentialReference(_Value):
    """A lookup name only; never a key value or a resolved credential."""

    store: CredentialStore
    name: str

    def __post_init__(self) -> None:
        super(CredentialReference, self).__post_init__()
        if not self.name or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-/" for c in self.name):
            raise ValueError("credential reference requires a symbolic lookup name")


@dataclass(frozen=True, slots=True)
class ProviderIdentity(_Value):
    adapter: str
    version: str | None
    api_flavor: str


@dataclass(frozen=True, slots=True)
class RuntimeIdentity(_Value):
    runtime: str
    version: str | None
    endpoint: str
    locality: Locality
    trust_evidence: str | None = None
    no_cloud_forwarding: bool = False
    remote_tls_verified: bool = False

    def __post_init__(self) -> None:
        super(RuntimeIdentity, self).__post_init__()
        url = urlsplit(self.endpoint)
        if (url.scheme not in {"http", "https"} or not url.hostname
                or url.username is not None or url.password is not None
                or url.query or url.fragment):
            raise ValueError("endpoint must be a sanitized HTTP(S) address without credentials")


@dataclass(frozen=True, slots=True)
class ModelIdentity(_Value):
    requested: str
    resolved: str | None = None
    revision: str | None = None


@dataclass(frozen=True, slots=True)
class ProviderCapabilities(_Value):
    generation: Support = Support.UNKNOWN
    embeddings: Support = Support.UNKNOWN
    streaming: Support = Support.UNKNOWN
    model_listing: Support = Support.UNKNOWN
    usage_metadata: Support = Support.UNKNOWN
    evidence: str | None = None
    parameter_constraints: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class RouteIdentity(_Value):
    operation: Operation
    provider: ProviderIdentity
    runtime: RuntimeIdentity
    model: ModelIdentity
    capabilities: ProviderCapabilities
    credential: CredentialReference | None = None


@dataclass(frozen=True, slots=True)
class CapabilityEvidence(_Value):
    """Reviewed, ephemeral evidence; never a persisted profile assertion."""

    route: RouteIdentity
    endpoint: str
    api_flavor: str
    adapter_contract: str
    sdk_version: str | None
    source_urls: tuple[str, ...]
    checked_date: str
    review_until: str
    kind: str
    effort_values: tuple[str, ...] = ()
    default_effort: str | None = None
    context_window: int | None = None
    output_limit: int | None = None
    historically_accepted_efforts: tuple[str, ...] = ()

    @property
    def identity(self) -> str:
        return contract_hash(self)


@dataclass(frozen=True, slots=True)
class EffectiveCapabilities(_Value):
    route: RouteIdentity
    endpoint: str
    api_flavor: str
    adapter_effort: Support = Support.UNKNOWN
    documented_effort: Support = Support.UNKNOWN
    route_effort: Support = Support.UNKNOWN
    qualification: Support = Support.UNKNOWN
    evidence: CapabilityEvidence | None = None
    reason: str = "capability_not_verified"

    @property
    def identity(self) -> str:
        return contract_hash(self)


@dataclass(frozen=True, slots=True)
class CapacityDeclaration(_Value):
    """Session assertion for one exact transport; never runtime qualification."""

    route_hash: str
    endpoint: str
    api_flavor: str
    context_window: int
    framing_allowance: int = 256

    def __post_init__(self):
        super(CapacityDeclaration, self).__post_init__()
        if self.context_window <= 0 or self.framing_allowance < 256:
            raise ValueError("invalid_declared_capacity")


@dataclass(frozen=True, slots=True)
class DocumentResourcePolicy(_Value):
    """Installation-bounded document resources, not model token capacity.

    Defaults are the measured large-document preset. Callers may lower each
    bound. No route declaration or user setting can raise these hard maxima.
    """
    file_bytes: int = 8_388_608
    collection_bytes: int = 16_777_216
    item_characters: int = 512_000
    selected_characters: int = 512_000
    input_characters: int = 640_000
    serialized_bytes: int = 4_194_304
    version: str = "document-resources-v1"

    def __post_init__(self):
        super(DocumentResourcePolicy, self).__post_init__()
        maxima = (8_388_608, 16_777_216, 512_000, 512_000, 640_000, 4_194_304)
        values = (self.file_bytes, self.collection_bytes, self.item_characters,
                  self.selected_characters, self.input_characters, self.serialized_bytes)
        if (self.version != "document-resources-v1"
                or any(not 0 < value <= maximum for value, maximum in zip(values, maxima, strict=True))
                or self.file_bytes > self.collection_bytes
                or not self.item_characters <= self.selected_characters <= self.input_characters):
            raise ValueError("invalid_document_resources")


@dataclass(frozen=True, slots=True)
class BudgetPolicy(_Value):
    expanded_selection: bool = False
    output_mode: str = "manual"
    declarations: tuple[CapacityDeclaration, ...] = ()
    version: str = "rdx2-budget-v1"
    allow_unverified_capacity: bool = False
    documents: DocumentResourcePolicy | None = None

    def __post_init__(self):
        super(BudgetPolicy, self).__post_init__()
        if self.output_mode not in {"manual", "auto"} or self.version != "rdx2-budget-v1":
            raise ValueError("invalid_budget_policy")


@dataclass(frozen=True, slots=True)
class RouteBudgetAssessment(_Value):
    capability: EffectiveCapabilities
    context_window: int | None
    capacity_provenance: str
    output_limit: int | None
    framing_units: int
    margin_units: int
    estimated_input_units: int


@dataclass(frozen=True, slots=True)
class BudgetAssessment(_Value):
    policy: BudgetPolicy
    routes: tuple[RouteBudgetAssessment, ...]
    input_characters: int
    input_utf8_bytes: int
    serialized_request_bytes: int
    selected_characters: int
    selected_count: int
    selected_handles: tuple[str, ...]
    output_ceiling: int
    effective_output_tokens: int
    capacity_complete: bool
    limiting_route_identity: str | None
    omissions: tuple[str, ...] = ()
    notices: tuple[str, ...] = ()
    estimator: str = "utf8-byte-upper-estimate-v1"
    margin_policy: str = "max-256-ceil-5-percent-v1"
    operation: Operation = Operation.GENERATION
    dialogue_count: int = 0
    dialogue_characters: int = 0
    dialogue_handles: tuple[str, ...] = ()

    @property
    def identity(self) -> str:
        return contract_hash(self)


_DEFAULT_BUDGET_POLICY = BudgetPolicy()


@dataclass(frozen=True, slots=True)
class ProfileParameters(_Value):
    """Optional user defaults; request output/effort controls retain precedence."""

    temperature: float | None = None
    top_p: float | None = None
    timeout_s: float = 60.0
    deadline_s: float = 120.0
    max_output_tokens: int | None = None

    def __post_init__(self):
        import math

        super(ProfileParameters, self).__post_init__()
        if self.max_output_tokens is not None and not 1 <= self.max_output_tokens <= PRODUCT_OUTPUT_LIMIT:
            raise ValueError("invalid_profile_parameters")
        if (any(not math.isfinite(x) or x <= 0 for x in (self.timeout_s, self.deadline_s))
                or self.temperature is not None and not 0 <= self.temperature <= 2
                or self.top_p is not None and not 0 < self.top_p <= 1):
            raise ValueError("invalid_profile_parameters")


@dataclass(frozen=True, slots=True)
class ModelShortlist(_Value):
    """User choices for one generation destination; never capability evidence."""

    route_key: str
    models: tuple[str, ...] = ()

    def __post_init__(self):
        super(ModelShortlist, self).__post_init__()
        from .profiles import model_identifier
        if (len(self.route_key) != 64 or any(ch not in "0123456789abcdef" for ch in self.route_key)
                or len(self.models) > 32 or len(set(self.models)) != len(self.models)):
            raise ValueError("invalid_model_shortlist")
        for model in self.models:
            model_identifier(model)


@dataclass(frozen=True, slots=True)
class ResolvedProfile(_Value):
    profile_id: str
    version: str
    kind: ProfileKind
    generation: RouteIdentity | None
    embedding: RouteIdentity | None
    allow_remote_egress: bool = False
    fallback_routes: tuple[RouteIdentity, ...] = ()
    persistent_payloads: bool = False
    policy_version: str = "1"
    execution_settings_hash: str = ""
    retention_policy_hash: str = ""
    parameters: ProfileParameters | None = None
    model_shortlists: tuple[ModelShortlist, ...] = ()

    def __post_init__(self):
        super(ResolvedProfile, self).__post_init__()
        if (len(self.model_shortlists) > 16
                or len({item.route_key for item in self.model_shortlists}) != len(self.model_shortlists)):
            raise ValueError("invalid_model_shortlists")


@dataclass(frozen=True, slots=True)
class AssistanceRequest(_Value):
    request_id: str
    intent: Intent
    question: str
    persona: Persona
    profile: ResolvedProfile
    mode: Mode = Mode.STANDARD
    target: ArtifactTarget | None = None
    project: str | None = None
    custom_system: str = ""
    context_handles: tuple[str, ...] = ()
    rag_requested: bool = False
    max_output_tokens: int = 800
    reasoning_effort: str | None = None
    budget_policy: BudgetPolicy = _DEFAULT_BUDGET_POLICY

    def __post_init__(self) -> None:
        super(AssistanceRequest, self).__post_init__()
        if not self.request_id.strip() or not self.question.strip() or self.max_output_tokens <= 0:
            raise ValueError("request requires identity, question and positive output budget")


def request_policy(request: AssistanceRequest) -> PolicyDecision:
    """Authorize reviewable text only; prose never widens structured policy."""
    reasons: list[str] = []
    persona = request.persona
    if request.intent not in persona.scope:
        reasons.append("persona_scope")
    if persona.requested_actions:
        reasons.append("persona_action_widening")
    if persona.requested_remote_egress and not request.profile.allow_remote_egress:
        reasons.append("persona_egress_widening")
    if request.intent in {Intent.CREATE, Intent.REFINE}:
        target = request.target
        if target is None:
            reasons.append("explicit_target_required")
        elif target.ownership is ArtifactOwnership.GENERATED:
            reasons.append("generated_artifact_redirect_to_source")
        elif target.kind in {ArtifactKind.MODELSPEC, ArtifactKind.EXPERIMENTSPEC}:
            if target.ownership is not ArtifactOwnership.DECLARATIVE:
                reasons.append("declarative_authority_required")
        elif target.kind in {ArtifactKind.PYTHON, ArtifactKind.NOTEBOOK}:
            if request.mode is not Mode.ADVANCED or target.ownership is not ArtifactOwnership.USER:
                reasons.append("advanced_user_owned_target_required")
        else:
            reasons.append("artifact_owner_retains_authority")
    return PolicyDecision(tuple(reasons))


def profile_policy(profile: ResolvedProfile) -> PolicyDecision:
    reasons: list[str] = []
    active = tuple(r for r in (profile.generation, profile.embedding) if r is not None)
    if not active:
        reasons.append("no_active_route")
    if profile.generation and profile.generation.operation is not Operation.GENERATION:
        reasons.append("generation_route_mismatch")
    if profile.embedding and profile.embedding.operation is not Operation.EMBEDDING:
        reasons.append("embedding_route_mismatch")
    localities = {r.runtime.locality for r in active}
    if profile.kind is ProfileKind.HYBRID and localities != {Locality.LOCAL, Locality.REMOTE}:
        reasons.append("hybrid_requires_local_and_remote_operations")
    if profile.kind is ProfileKind.CLOUD and localities != {Locality.REMOTE}:
        reasons.append("cloud_requires_remote_operations")
    for route in active + profile.fallback_routes:
        runtime = route.runtime
        if not runtime.trust_evidence:
            reasons.append("runtime_trust_required")
        if runtime.locality is Locality.UNKNOWN:
            reasons.append("unknown_execution_locality")
        if profile.kind is ProfileKind.LOCAL and runtime.locality is not Locality.LOCAL:
            reasons.append("local_only")
        if profile.kind is ProfileKind.CLOUD and runtime.locality is not Locality.REMOTE:
            reasons.append("cloud_only")
        if runtime.locality is Locality.LOCAL and not runtime.no_cloud_forwarding:
            reasons.append("local_forwarding_not_excluded")
        if runtime.locality is Locality.REMOTE:
            if not profile.allow_remote_egress:
                reasons.append("remote_egress_disabled")
            if not runtime.remote_tls_verified:
                reasons.append("remote_tls_required")
            url = urlsplit(runtime.endpoint)
            if url.scheme != "https" and url.hostname not in {"localhost", "127.0.0.1", "::1"}:
                reasons.append("remote_transport_requires_https")
        support = (route.capabilities.generation if route.operation is Operation.GENERATION
                   else route.capabilities.embeddings)
        if support is not Support.SUPPORTED:
            reasons.append(f"capability_{support.value}")
    return PolicyDecision(tuple(dict.fromkeys(reasons)))


@dataclass(frozen=True, slots=True)
class RouteMessageProjection(_Value):
    """Frozen transport facts; source bodies stay in the shared semantic plan."""

    route_hash: str
    declared_endpoint: str
    endpoint: str
    api_flavor: str
    mode: str
    support: Support
    reason: str
    adapter_contract: str
    sdk_version: str | None
    serializer_version: str
    evidence_id: str | None
    review_until: str | None
    plan_hash: str
    max_output_tokens: int
    input_characters: int
    input_utf8_bytes: int
    wire_bytes: int
    wire_sha256: str
    wire_scope: str = "http_body"
    adapter_support: Support = Support.UNKNOWN
    documented_support: Support = Support.UNKNOWN
    route_support: Support = Support.UNKNOWN
    real_provider_qualification: Support = Support.UNKNOWN
    documented_output_limit: int | None = None
    format_evidence: str | None = None

    def __post_init__(self):
        super(RouteMessageProjection, self).__post_init__()
        if (self.mode not in {"native_messages", "legacy_text"}
                or self.wire_scope not in {"http_body", "adapter_input"}
                or self.max_output_tokens <= 0
                or min(self.input_characters, self.input_utf8_bytes, self.wire_bytes) < 0
                or any(len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value)
                       for value in (self.route_hash, self.plan_hash, self.wire_sha256))
                or (self.documented_output_limit is not None and self.documented_output_limit <= 0)):
            raise ValueError("invalid_message_projection")


@dataclass(frozen=True, slots=True)
class PreparedAssistance(_Value):
    """Exact serialized message bytes and selected destinations for one stage.

    Embedding stages use their own payload/preview before generation. The
    caller owns serialization and safe context selection; this value does no
    harvesting, retrieval, secret detection or provider construction.
    """

    request: AssistanceRequest
    serialized_messages: str
    context: ContextManifest
    prompt_hashes: tuple[str, ...]
    routes: tuple[RouteIdentity, ...]
    action: Action
    authorization_epoch: str
    cache_plan_hash: str = ""
    token_estimate: int | None = None
    diagnostics: tuple[str, ...] = ()
    effective_capabilities: tuple[EffectiveCapabilities, ...] = ()
    budget_assessment: BudgetAssessment | None = None
    message_plan_hash: str = ""
    message_projections: tuple[RouteMessageProjection, ...] = ()
    output_format: OutputFormat = TEXT_OUTPUT_FORMAT

    @property
    def preview_hash(self) -> str:
        return contract_hash(self)

    @property
    def context_hash(self) -> str:
        return contract_hash(self.context)

    @property
    def config_hash(self) -> str:
        return contract_hash(self.request.profile)


@dataclass(frozen=True, slots=True)
class ExecutionAuthorization(_Value):
    """Caller-recorded explicit user action, never a bearer tool permission."""

    explicit_action: bool
    action: Action
    preview_hash: str
    context_hash: str
    config_hash: str
    authorization_epoch: str
    allowed_routes: tuple[RouteIdentity, ...]
    remote_egress_confirmed: bool = False


class CompactionConfirmation(StrEnum):
    """Interaction preference for strict remote compaction."""

    EACH = "each"
    SESSION = "session"


class RemoteGenerationConfirmation(StrEnum):
    """USER interaction preference for ordinary remote model requests."""

    EACH = "each"
    SESSION = "session"


@dataclass(frozen=True, slots=True)
class CompactionPolicyRevisions(_Value):
    user: int
    project: int | None


@dataclass(frozen=True, slots=True)
class CompactionConsent(_Value):
    """Ephemeral purpose grant; cannot authorize ordinary generation or tools."""
    session_id: str
    conversation_id: str
    project: str | None
    profile_hash: str
    destination_hash: str
    authorization_epoch: str
    policy_revisions: CompactionPolicyRevisions
    purpose: str = "conversation-continuity-v1"
    content_scope: str = "eligible-pairs-and-prior-summary-only"


def authorization_policy(
    preview: PreparedAssistance, authorization: ExecutionAuthorization | None,
) -> PolicyDecision:
    reasons = list(request_policy(preview.request).diagnostics)
    reasons.extend(profile_policy(preview.request.profile).diagnostics)
    if preview.diagnostics:
        reasons.append("preview_has_blocking_diagnostics")
    if preview.action not in {Action.SEND, Action.LIST_MODELS, Action.BUILD_INDEX, Action.QUERY_EMBEDDING}:
        reasons.append("product_action_forbidden")
    operation = Operation.GENERATION if preview.action in {Action.SEND, Action.LIST_MODELS} else Operation.EMBEDDING
    profile = preview.request.profile
    primary = profile.generation if operation is Operation.GENERATION else profile.embedding
    configured = (primary,) + profile.fallback_routes
    if not preview.routes or preview.routes[0] != primary:
        reasons.append("primary_route_required")
    if any(r not in configured or r.operation is not operation for r in preview.routes):
        reasons.append("unconfigured_destination_or_capability")
    if preview.action is Action.LIST_MODELS and (preview.routes != (primary,) or preview.context.items):
        reasons.append("listing_primary_only_without_context")
    if authorization is None:
        reasons.append("explicit_authorization_required")
    else:
        if not authorization.explicit_action or authorization.action is not preview.action:
            reasons.append("explicit_action_mismatch")
        if (authorization.preview_hash != preview.preview_hash
                or authorization.context_hash != preview.context_hash
                or authorization.config_hash != preview.config_hash
                or authorization.authorization_epoch != preview.authorization_epoch):
            reasons.append("stale_authorization")
        if authorization.allowed_routes != preview.routes:
            reasons.append("authorized_manifest_mismatch")
        if any(r.runtime.locality is Locality.REMOTE for r in preview.routes) and not authorization.remote_egress_confirmed:
            reasons.append("explicit_remote_egress_required")
    return PolicyDecision(tuple(dict.fromkeys(reasons)))


class CompletionStatus(StrEnum):
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"
    PARTIAL = "partial"
    INCOMPLETE = "incomplete"


class ValidationStatus(StrEnum):
    NOT_RUN = "not_run"
    PASS = "pass"
    FAIL = "fail"
    DEFERRED = "deferred"


class ValidationKind(StrEnum):
    PARSER = "parser"
    STATIC = "static"
    BINDING = "binding"
    TEST = "test"
    RUNTIME = "runtime"
    HUMAN_REVIEW = "human_review"


class FindingKind(StrEnum):
    TECHNICAL = "technical"
    SCIENTIFIC = "scientific"
    ASSUMPTION = "assumption"
    QUESTION = "question"


@dataclass(frozen=True, slots=True)
class Finding(_Value):
    kind: FindingKind
    text: str
    sources: tuple[ContextItem, ...] = ()


@dataclass(frozen=True, slots=True)
class ValidationEvidence(_Value):
    """Independent evidence supplied by a validator/reviewer, never parsed from LLM text."""

    kind: ValidationKind
    artifact_hash: str
    status: ValidationStatus
    command_or_api: str
    environment: str
    log_identity: str


@dataclass(frozen=True, slots=True)
class Candidate(_Value):
    target: ArtifactTarget
    text: str
    is_diff: bool = False


@dataclass(frozen=True, slots=True)
class RouteProvenance(_Value):
    attempted: tuple[RouteIdentity, ...] = ()
    actual: RouteIdentity | None = None
    cache_origin: str | None = None

    def __post_init__(self) -> None:
        super(RouteProvenance, self).__post_init__()
        if self.actual is not None and self.actual not in self.attempted and not self.cache_origin:
            raise ValueError("actual route requires an attempt or explicit cache origin")


@dataclass(frozen=True, slots=True)
class Usage(_Value):
    wall_seconds: float | None = None
    attempt_seconds: float | None = None
    lookup_seconds: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost: float | None = None
    currency: str | None = None
    pricing_source_and_date: str | None = None
    reasoning_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class IncompleteDiagnostic(_Value):
    reason: str
    usage: Usage
    visible_text: str = ""


@dataclass(frozen=True, slots=True)
class AssistanceResult(_Value):
    request_id: str
    preview_hash: str
    status: CompletionStatus
    answer: str = ""
    candidate: Candidate | None = None
    findings: tuple[Finding, ...] = ()
    citations: tuple[ContextItem, ...] = ()
    provenance: RouteProvenance = RouteProvenance()
    usage: Usage = Usage()
    validation: tuple[ValidationEvidence, ...] = ()

    @property
    def granted_actions(self) -> tuple[Action, ...]:
        return ()

    @property
    def scientific_validation_granted(self) -> bool:
        return False


@dataclass(frozen=True, slots=True)
class SemanticCacheIdentity(_Value):
    """Identity requirements only; no lookup, storage or consent replay."""

    operation: Operation
    route: RouteIdentity
    messages_or_normalized_text_hash: str
    settings_hash: str
    persona_hash: str
    prompt_hashes: tuple[str, ...]
    profile_policy_hash: str
    context_hash: str
    request_provenance_hash: str
    retrieval_index_hash: str | None = None
    embedding_task: str | None = None
    preprocessing_version: str | None = None
    dimension: int | None = None
    normalization: str | None = None
    schema_version: int = 1


class StateOwner(StrEnum):
    INSTALLATION = "installation"
    USER = "user"
    PROJECT = "project"


class SelectionScope(StrEnum):
    REQUEST = "request"
    PROJECT = "project"
    USER = "user"
    SHIPPED = "shipped"


@dataclass(frozen=True, slots=True)
class ResolvedSelection(_Value):
    value: str
    scope: SelectionScope


def resolve_selection(
    *, request: str | None = None, project: str | None = None,
    user: str | None = None, shipped: str, project_selected: bool = False,
) -> ResolvedSelection:
    """Pure precedence, not policy override; no ambient project/CWD inference."""
    for value, scope in ((request, SelectionScope.REQUEST),
                         (project if project_selected else None, SelectionScope.PROJECT),
                         (user, SelectionScope.USER), (shipped, SelectionScope.SHIPPED)):
        if value is not None:
            return ResolvedSelection(value, scope)
    raise ValueError("shipped default required")


class StateCategory(StrEnum):
    DEFAULT_RESOURCES = "default_resources"
    PROFILES_PERSONAS_PRIVACY = "profiles_personas_privacy"
    CREDENTIAL_REFERENCES = "credential_references"
    PROJECT_SELECTION_CONTEXT = "project_selection_context"
    CACHE_INDEX = "cache_index"
    HISTORY_DRAFTS = "history_drafts"


@dataclass(frozen=True, slots=True)
class StateContract(_Value):
    owner: StateOwner
    category: StateCategory
    schema_version: int = 1

    def __post_init__(self) -> None:
        super(StateContract, self).__post_init__()
        if self.schema_version < 1:
            raise ValueError("positive schema version required")
        if (self.category is StateCategory.DEFAULT_RESOURCES) != (self.owner is StateOwner.INSTALLATION):
            raise ValueError("installation owns versioned defaults only")
        if self.category is StateCategory.PROJECT_SELECTION_CONTEXT and self.owner is not StateOwner.PROJECT:
            raise ValueError("explicit project owns selection/context state")
        if self.category in {StateCategory.PROFILES_PERSONAS_PRIVACY, StateCategory.CREDENTIAL_REFERENCES} and self.owner is not StateOwner.USER:
            raise ValueError("user owns custom configuration and credential references")

    @property
    def preserve_on_upgrade_or_uninstall(self) -> bool:
        return self.owner is not StateOwner.INSTALLATION


def state_write_policy(
    state: StateContract, *, project_selected: bool, storage_writable: bool,
) -> PolicyDecision:
    if state.owner is StateOwner.INSTALLATION:
        return PolicyDecision(("immutable_installation_defaults",))
    if state.owner is StateOwner.PROJECT and not project_selected:
        return PolicyDecision(("explicit_project_required",))
    return PolicyDecision(() if storage_writable else ("storage_unavailable_no_payload_fallback",))


def migration_policy(
    *, saved_version: int, supported_version: int, migration_available: bool,
    recoverable_copy: bool,
) -> PolicyDecision:
    if saved_version < 1 or supported_version < 1 or saved_version > supported_version:
        return PolicyDecision(("unknown_or_newer_schema",))
    if saved_version != supported_version and not (migration_available and recoverable_copy):
        return PolicyDecision(("recoverable_versioned_migration_required",))
    return PolicyDecision()


@dataclass(frozen=True, slots=True)
class DeletionScope(_Value):
    state: StateContract
    selection_id: str
    project: str | None = None


def deletion_policy(scope: DeletionScope, *, confirmed_scope_hash: str | None) -> PolicyDecision:
    if scope.state.owner is StateOwner.INSTALLATION or not scope.selection_id:
        return PolicyDecision(("explicit_user_or_project_scope_required",))
    if scope.state.owner is StateOwner.PROJECT and not scope.project:
        return PolicyDecision(("explicit_project_required",))
    if confirmed_scope_hash != contract_hash(scope):
        return PolicyDecision(("scoped_deletion_confirmation_required",))
    return PolicyDecision()


def export_policy(*, contains_secret_values: bool, contains_payloads: bool) -> PolicyDecision:
    """Policy for profile export/Git; flags require trusted input classification.

    Credential references are allowed. This function does not scan free text;
    names, custom text and selected context still require L1/L2 boundary checks.
    Removing a reference never authorizes deletion of the external secret.
    """
    reasons = ()
    if contains_secret_values:
        reasons += ("secret_values_forbidden_in_exports_and_git",)
    if contains_payloads:
        reasons += ("payloads_excluded_from_profile_export_and_git",)
    return PolicyDecision(reasons)


class DistributionCategory(StrEnum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"


class Disposition(StrEnum):
    BUNDLED = "bundled"
    OPTIONAL_INSTALLER = "optional_installer_component"
    POST_INSTALL = "post_install_optional_dependency"
    DEVELOPER_ONLY = "notebook_developer_only"
    DEFERRED = "deferred_not_selected"
    EXTERNAL = "external"


class GateStatus(StrEnum):
    UNASSESSED = "unassessed"
    BLOCKED = "blocked"
    LEGAL_REVIEW_REQUIRED = "LEGAL REVIEW REQUIRED"
    PASS = "pass"


@dataclass(frozen=True, slots=True)
class RedistributionApproval(_Value):
    """Externally supplied author decision; runtime and weight rights are separate."""

    component: str
    version: str
    licence: str
    redistribution_terms: str
    runtime: str
    artifact_identity: str
    author_decision: str

    def __post_init__(self) -> None:
        super(RedistributionApproval, self).__post_init__()
        if any(not getattr(self, item.name).strip() for item in fields(self)):
            raise ValueError("exact redistribution identity, rights and author decision required")


@dataclass(frozen=True, slots=True)
class ComponentDecision(_Value):
    component: str
    version_or_candidate: str
    category: DistributionCategory
    disposition: Disposition
    shipped: bool
    optional: bool
    external: bool
    licence_consequence: str
    closure_and_size: str
    evidence_or_unresolved: str
    owner_phase: str
    release_claim: str
    early_gate: GateStatus = GateStatus.UNASSESSED
    separate_redistribution_approval: RedistributionApproval | None = None


def component_commitment_policy(decision: ComponentDecision) -> PolicyDecision:
    """Gate a proposed selection, not an audit or legal determination."""
    reasons: list[str] = []
    if decision.disposition is Disposition.DEFERRED:
        reasons.append("component_unselected")
    if decision.early_gate is not GateStatus.PASS:
        reasons.append(decision.early_gate.value)
    if not all((decision.component, decision.version_or_candidate, decision.licence_consequence,
                decision.closure_and_size, decision.evidence_or_unresolved,
                decision.owner_phase, decision.release_claim)):
        reasons.append("incomplete_component_decision")
    if decision.shipped != (decision.disposition in {Disposition.BUNDLED, Disposition.OPTIONAL_INSTALLER}):
        reasons.append("shipped_disposition_mismatch")
    if decision.category is DistributionCategory.D and (decision.shipped or not decision.external):
        reasons.append("cloud_service_external_sdk_separate")
    if decision.category in {DistributionCategory.C, DistributionCategory.E} and decision.shipped and not decision.separate_redistribution_approval:
        reasons.append("exact_runtime_or_weight_approval_required")
    approval = decision.separate_redistribution_approval
    if approval and (approval.component != decision.component or approval.version != decision.version_or_candidate):
        reasons.append("redistribution_approval_identity_mismatch")
    return PolicyDecision(tuple(reasons))


@dataclass(frozen=True, slots=True)
class InstalledProductContract(_Value):
    """Requirements, not delivered capability claims; L7 proves exact artifacts."""

    @property
    def mandatory_interfaces(self) -> tuple[str, ...]:
        return ("workbench", "python", "native_ipython")

    @property
    def forbidden_operational_prerequisites(self) -> tuple[str, ...]:
        return ("developer_checkout", "conda", "repository_tools", "jupyter_ai")

    @property
    def final_gate_requirements(self) -> tuple[str, ...]:
        return (
            "exact_direct_transitive_native_inventory", "licence_texts_and_obligations",
            "notices_source_availability_replaceability", "artifact_provenance_hashes_size",
            "d1_portable_acceptance", "d2_exact_payload_correspondence",
            "installed_workflow_acceptance", "state_lifecycle_acceptance",
            "qualified_interpretation_resolved",
        )

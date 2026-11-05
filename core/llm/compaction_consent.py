"""Revocable, thread-safe RAM consent for one active conversation session."""
from dataclasses import dataclass, replace
from threading import Lock
from uuid import uuid4

from . import contracts as c
from .compaction import CompactionError


def _purpose(prepared, fidelity):
    from .continuity import QUESTION, Plan, persona
    if (type(prepared.original) is not Plan or prepared.original.fidelity != fidelity
            or prepared.preview.action is not c.Action.SEND
            or prepared.preview.request.persona != persona(prepared.original)
            or prepared.preview.request.question != QUESTION
            or prepared.preview.request.intent is not c.Intent.QUESTION
            or prepared.preview.request.project != prepared.original.project
            or prepared.generation.supplied_context != (prepared.original.supplied(),)
            or prepared.generation.memory is not None or prepared.generation.sources
            or prepared.generation.evidence is not None or prepared.generation.conversation is not None
            or prepared.preview.request.rag_requested or prepared.preview.request.custom_system
            or prepared.preview.request.target is not None):
        raise CompactionError("compaction_consent_purpose_mismatch")


def scope(prepared, session_id):
    _purpose(prepared, "strict")
    p = prepared.preview
    # All concrete endpoint/flavor alternatives, including fallback projections.
    destinations = (p.routes, tuple((cap.route, cap.endpoint, cap.api_flavor) for cap in p.effective_capabilities))
    return c.CompactionConsent(session_id, prepared.original.conversation_id,
        prepared.original.project, c.contract_hash(replace(p.request.profile, execution_settings_hash="")),
        c.contract_hash(destinations), p.authorization_epoch, prepared.compaction_policy_revisions)


@dataclass(frozen=True, slots=True)
class ReducedFidelityProposal(c._Value):
    session_id: str
    owner_epoch: str
    conversation_id: str
    project: str | None
    plan_hash: str
    preview_hash: str
    context_hash: str
    config_hash: str
    authorization_epoch: str
    routes_hash: str
    pins_hash: str
    target_characters: int
    purpose: str = "conversation-continuity-reduced-once-v1"


@dataclass(frozen=True, slots=True)
class LossDecision(c._Value):
    proposal: ReducedFidelityProposal
    authorization: c.ExecutionAuthorization
    decision_id: str


def loss_scope(prepared, session_id, owner_epoch):
    """Exact one-operation proposal. No content, bearer permission or disk state."""
    from dataclasses import asdict
    _purpose(prepared, "reduced")
    p = prepared.preview
    return ReducedFidelityProposal(session_id, owner_epoch, prepared.original.conversation_id,
        prepared.original.project, prepared.original.identity, p.preview_hash, p.context_hash, p.config_hash,
        p.authorization_epoch, c.contract_hash((p.routes, p.effective_capabilities)),
        c.contract_hash(tuple(asdict(pin) for pin in prepared.original.pins)), prepared.original.target_characters)


class ConsentOwner:
    def __init__(self):
        self.session_id = uuid4().hex
        self._lock = Lock()
        self._grant = None
        self._loss_epoch = uuid4().hex
        self._loss = None
        self._loss_started = False

    def grant(self, prepared, *, explicit):
        if not explicit:
            raise CompactionError("compaction_session_consent_required")
        value = scope(prepared, self.session_id)
        with self._lock:
            self._grant = value
        return value

    def revoke(self):
        with self._lock:
            self._grant = None
            self._invalidate_loss()

    def revoke_strict(self):
        """Clear the strict session grant independently of a D3 loss decision."""
        with self._lock:
            self._grant = None

    @property
    def has_grant(self):
        """Report a recorded grant for presentation. Use check for authorization."""
        with self._lock:
            return self._grant is not None

    def _invalidate_loss(self):
        self._loss_epoch = uuid4().hex
        self._loss = None
        self._loss_started = False

    def invalidate_loss(self):
        """Draft/context changes invalidate loss only; strict session grant survives."""
        with self._lock:
            self._invalidate_loss()

    def propose_loss(self, prepared):
        with self._lock:
            return loss_scope(prepared, self.session_id, self._loss_epoch)

    def approve_loss(self, service, prepared, proposal, *, explicit_loss, remote_confirmed=False):
        if not explicit_loss:
            raise CompactionError("compaction_explicit_loss_acceptance_required")
        # Loss acceptance and transmission permission are independent facts.
        authorization = service.authorize(prepared, explicit_action=True,
            remote_egress_confirmed=remote_confirmed)
        with self._lock:
            if proposal != loss_scope(prepared, self.session_id, self._loss_epoch):
                raise CompactionError("compaction_loss_decision_expired")
            decision = LossDecision(proposal, authorization, uuid4().hex)
            self._loss, self._loss_started = decision, False
        return decision

    def _check_loss(self, prepared, decision, authorization):
        if (type(decision) is not LossDecision or self._loss != decision
                or decision.authorization != authorization
                or decision.proposal != loss_scope(prepared, self.session_id, self._loss_epoch)):
            raise CompactionError("compaction_loss_decision_expired")

    def begin_loss(self, prepared, decision, authorization):
        with self._lock:
            self._check_loss(prepared, decision, authorization)
            if self._loss_started:
                raise CompactionError("compaction_loss_decision_already_used")
            self._loss_started = True

    def check_loss(self, prepared, decision, authorization):
        with self._lock:
            self._check_loss(prepared, decision, authorization)
            if not self._loss_started:
                raise CompactionError("compaction_loss_not_started")

    def finish_loss(self, decision):
        with self._lock:
            if self._loss == decision:
                self._invalidate_loss()

    def check(self, prepared):
        value = scope(prepared, self.session_id)
        with self._lock:
            if self._grant != value:
                self._grant = None
                raise CompactionError("compaction_session_consent_required")

    def authorize(self, service, prepared, *, explicit_once=False):
        # Local automatic operations still pass every existing operation policy.
        remote = any(r.runtime.locality is c.Locality.REMOTE for r in prepared.preview.routes)
        if remote and explicit_once is not True:
            self.check(prepared)
        else:
            scope(prepared, self.session_id)
        service.ensure_compaction_policy_current(prepared)
        return service.authorize(prepared, explicit_action=True, remote_egress_confirmed=remote)

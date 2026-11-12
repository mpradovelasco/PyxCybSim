"""Bounded, in-memory consent for deliberate public conversation questions."""

import re
from dataclasses import dataclass, replace
from threading import Lock
from time import monotonic
from uuid import uuid4

from . import contracts as c
from .assistance import DEFAULT_PERSONA, AssistanceError
from .profiles import digest

MAX_GENERATION_REQUESTS = 5
GENERATION_LIFETIME_SECONDS = 15 * 60
_PROTECTED_QUESTION = re.compile(
    r"\b(?:confidential|confidencial|patient records|historias clínicas|"
    r"private (?:data|project|source|file|dataset)|datos privados)\b", re.I)


def public_question_candidate(text):
    """Recognize explicit protection markers before offering public consent."""
    return _PROTECTED_QUESTION.search(text) is None


@dataclass(frozen=True, slots=True)
class GenerationScope:
    profile_id: str
    profile_hash: str
    route: c.RouteIdentity
    endpoint: str
    api_flavor: str
    instruction_hash: str
    authorization_epoch: str


@dataclass(frozen=True, slots=True)
class GenerationGrant:
    scope: GenerationScope
    remaining: int
    expires_at: float


@dataclass(frozen=True, slots=True)
class GenerationPermit:
    owner_id: str
    preview_hash: str
    identity: str


class GenerationConsent:
    """Only this live conversation owner may reserve a logical Send."""

    def __init__(self, conversation_id, project, *, clock=monotonic):
        self.conversation_id = conversation_id
        self.project = project
        self._owner_id = uuid4().hex
        self._clock = clock
        self._lock = Lock()
        self._grant = self._permit = None
        self._turns = set()
        self._dispatched = False

    def _scope(self, prepared):
        p = prepared.preview
        request, plan = p.request, prepared.message_plan
        if (p.action is not c.Action.SEND or request.intent is not c.Intent.QUESTION
                or p.output_format != c.TEXT_OUTPUT_FORMAT or p.diagnostics
                or prepared.family != "question" or request.persona != DEFAULT_PERSONA
                or request.custom_system or request.target is not None or request.rag_requested
                or prepared.response_contract or prepared.supplied_context or prepared.memory is not None
                or prepared.evidence is not None or prepared.sources or prepared.research is not None
                or plan is None or request.project != self.project or plan.project_id != self.project
                or plan.conversation_id != self.conversation_id or not plan.question
                or not public_question_candidate(plan.question)
                or len(p.routes) != 1 or p.routes[0].runtime.locality is not c.Locality.REMOTE
                or len(p.effective_capabilities) != 1):
            return None
        cap = p.effective_capabilities[0]
        if cap.route != p.routes[0]:
            return None
        return GenerationScope(request.profile.profile_id,
            c.contract_hash(replace(request.profile, execution_settings_hash="")),
            cap.route, cap.endpoint, cap.api_flavor,
            digest((plan.system, p.prompt_hashes)), p.authorization_epoch)

    def _admitted(self, prepared):
        # Every re-used turn must be a byte-identical member of an exchange
        # completed under this grant. Old local/saved/protected turns cannot
        # become eligible merely by moving into the automatic recent suffix.
        return all(segment.position is not None and segment.position.native_eligible
            and (segment.position.turn_id, segment.role, digest(segment.item.text)) in self._turns
            for segment in prepared.message_plan.segments)

    def _revoke(self):
        self._grant = self._permit = None
        self._turns.clear()
        self._dispatched = False

    def _current(self, epoch=None):
        if self._grant is not None and (self._clock() >= self._grant.expires_at
                or epoch is not None and epoch != self._grant.scope.authorization_epoch):
            self._revoke()
        return self._grant

    def status(self, *, epoch=None):
        with self._lock:
            return self._current(epoch)

    def revoke(self):
        with self._lock:
            self._revoke()

    def choice(self, prepared):
        """Return 'reuse', 'offer', or None for exact-stage consent."""
        scope = self._scope(prepared)
        if scope is None:
            return None
        with self._lock:
            grant = self._current(scope.authorization_epoch)
            if grant is not None and grant.scope != scope:
                self._revoke()
                grant = None
            if grant is not None and self._admitted(prepared):
                return "reuse" if grant.remaining else "offer"
            return "offer" if not prepared.message_plan.segments else None

    def begin(self, prepared, *, explicit_action, approve=False):
        if explicit_action is not True:
            raise AssistanceError("remote_generation_explicit_send_required")
        scope = self._scope(prepared)
        with self._lock:
            grant = self._current(None if scope is None else scope.authorization_epoch)
            if scope is None or self._permit is not None:
                raise AssistanceError("remote_generation_session_permission_required")
            if approve is True and (not prepared.message_plan.segments
                    or grant is not None and grant.scope == scope and self._admitted(prepared)):
                if grant is None or grant.scope != scope:
                    self._revoke()
                grant = GenerationGrant(scope, MAX_GENERATION_REQUESTS,
                                        self._clock() + GENERATION_LIFETIME_SECONDS)
            if grant is None or grant.scope != scope or not grant.remaining or not self._admitted(prepared):
                raise AssistanceError("remote_generation_session_permission_required")
            self._grant = replace(grant, remaining=grant.remaining - 1)
            self._permit = GenerationPermit(self._owner_id, prepared.preview.preview_hash, uuid4().hex)
            self._dispatched = False
            return self._permit

    def _check_permit(self, permit, prepared, epoch):
        grant = self._current(epoch)
        if (grant is None or self._permit is None or self._permit != permit
                or permit.preview_hash != prepared.preview.preview_hash):
            raise AssistanceError("remote_generation_session_permission_expired")
        return grant

    def check(self, permit, prepared, *, epoch):
        with self._lock:
            self._check_permit(permit, prepared, epoch)

    def commit_dispatch(self, permit, prepared, *, epoch, route):
        """Bound each approved Send to one invocation of its declared route."""
        with self._lock:
            grant = self._check_permit(permit, prepared, epoch)
            if route != grant.scope.route or self._dispatched:
                raise AssistanceError("remote_generation_dispatch_not_authorized")
            self._dispatched = True

    def remember_exchange(self, permit, user, answer):
        """Retain only identity and content hashes of a confirmed provider reply."""
        with self._lock:
            if self._current() is not None and self._permit == permit and self._dispatched:
                self._turns.update((turn.turn_id, turn.role, digest(turn.text)) for turn in (user, answer))

    def finish(self, permit):
        with self._lock:
            if self._permit == permit:
                self._permit = None

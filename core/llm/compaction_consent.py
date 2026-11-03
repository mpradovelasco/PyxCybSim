"""Revocable, thread-safe RAM consent for one active conversation session."""
from dataclasses import replace
from threading import Lock
from uuid import uuid4

from . import contracts as c
from .compaction import CompactionError


def scope(prepared, session_id):
    from .continuity import QUESTION, Plan, persona
    if (type(prepared.original) is not Plan or prepared.preview.action is not c.Action.SEND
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
    p = prepared.preview
    # All concrete endpoint/flavor alternatives, including fallback projections.
    destinations = (p.routes, tuple((cap.route, cap.endpoint, cap.api_flavor) for cap in p.effective_capabilities))
    return c.CompactionConsent(session_id, prepared.original.conversation_id,
        prepared.original.project, c.contract_hash(replace(p.request.profile, execution_settings_hash="")),
        c.contract_hash(destinations), p.authorization_epoch)


class ConsentOwner:
    def __init__(self):
        self.session_id = uuid4().hex
        self._lock = Lock()
        self._grant = None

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

    def check(self, prepared):
        value = scope(prepared, self.session_id)
        with self._lock:
            if self._grant != value:
                self._grant = None
                raise CompactionError("compaction_session_consent_required")

    def authorize(self, service, prepared):
        # Local automatic operations still pass every existing operation policy.
        remote = any(r.runtime.locality is c.Locality.REMOTE for r in prepared.preview.routes)
        if remote:
            self.check(prepared)
        else:
            scope(prepared, self.session_id)
        return service.authorize(prepared, explicit_action=True, remote_egress_confirmed=remote)

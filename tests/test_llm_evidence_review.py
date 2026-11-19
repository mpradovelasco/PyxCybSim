"""Calendar-independent capabilities; offline SDK, never account qualification."""
from dataclasses import asdict
from datetime import date
import socket

import pytest

from core.llm import contracts as c, messages
from core.llm.providers import base
from test_llm_capabilities import luna
from test_llm_message_transport import capability, route, VERSIONS

pytestmark = pytest.mark.sandbox


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("Evidence review must remain offline")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


@pytest.mark.parametrize("day", ["2000-01-01", "2026-11-17", "2026-12-19", "2026-12-20", "2031-01-01"])
def test_calendar_does_not_change_support_or_frozen_identity(day, monkeypatch):
    effort, = base.effective_capabilities(luna())
    class CalendarDate(date):
        @classmethod
        def today(cls):
            return cls.fromisoformat(day)
    # Local regression probe for a reintroduced provider clock lookup, not a qualification fixture.
    monkeypatch.setattr(base, "date", CalendarDate, raising=False)
    later_effort, = base.effective_capabilities(luna())
    original, = messages.resolve_transports((capability(route()),), sdk_versions=VERSIONS,
                                            review_date="2026-11-19")
    later, = messages.resolve_transports((capability(route()),), sdk_versions=VERSIONS, review_date=day)
    assert effort.route_effort is original.support is later.support is c.Support.SUPPORTED
    assert original == later
    assert later_effort == effort and later_effort.identity == effort.identity
    assert effort.qualification is c.Support.UNKNOWN


def test_changed_evidence_record_keeps_distinct_snapshot_identity(monkeypatch):
    identities = []
    for recommended in ("2026-11-17", "2026-12-19"):
        monkeypatch.setattr(base, "EVIDENCE_REVIEW_UNTIL", recommended)
        monkeypatch.setattr(messages, "REVIEW_UNTIL", recommended)
        effort, = base.effective_capabilities(luna())
        transport, = messages.resolve_transports((capability(route()),), sdk_versions=VERSIONS,
                                                review_date="2031-01-01")
        assert effort.evidence is not None and transport.support is c.Support.SUPPORTED
        identities.append((effort.identity, c.contract_hash(asdict(transport))))
    assert all(old != new for old, new in zip(*identities))


def test_review_note_is_display_only_before_and_after_recommended_date():
    from gui.pyxcybsim_workbench.services.llm_profile_service import evidence_review_note
    effort, = base.effective_capabilities(luna())
    identity = effort.identity
    before = evidence_review_note(effort.evidence, today=date(2026, 12, 19))
    after = evidence_review_note(effort.evidence, today=date(2031, 1, 1))
    assert "Maintenance review is due." not in before
    assert "Maintenance review is due." in after
    assert "Capabilities do not expire by calendar." in before and "2026-11-19" in before
    assert effort.identity == identity and base.effective_capabilities(luna())[0] == effort


def test_calendar_passage_keeps_preparation_consent_and_cache_valid(tmp_path, monkeypatch):
    from core.llm import assistance, client
    from core.llm.providers import openai_provider
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    from test_llm_message_transport import workbench, workbench_record

    adapter, _, calls, _, send = workbench(tmp_path, persistent=True)
    prepared = adapter.prepare(LlmQuestionInput("Calendar stability", conversation=workbench_record(adapter)))
    consent = adapter.service.authorize(prepared.shared, explicit_action=True, remote_egress_confirmed=True)
    first = send(prepared, consent)
    assert first.result.status is c.CompletionStatus.COMPLETED and not first.cached
    class Later(date):
        @classmethod
        def today(cls):
            return cls(2031, 1, 1)
    for module in (assistance, client, openai_provider):
        monkeypatch.setattr(module, "date", Later)
    later = send(prepared, consent)
    assert later.result.status is c.CompletionStatus.COMPLETED and later.cached
    assert len(calls) == 1

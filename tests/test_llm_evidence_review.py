"""Dated evidence boundaries; offline SDK serialization, never account qualification."""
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


@pytest.mark.parametrize(("until", "day", "supported"), [
    ("2026-11-17", "2026-11-18", False),
    ("2026-12-19", "2026-11-19", True),
    ("2026-12-19", "2026-12-19", True),
    ("2026-12-19", "2026-12-20", False),
])
def test_both_evidence_windows_keep_inclusive_expiry(monkeypatch, until, day, supported):
    class ReviewDate(date):
        @classmethod
        def today(cls):
            return cls.fromisoformat(day)
    monkeypatch.setattr(base, "date", ReviewDate)
    monkeypatch.setattr(base, "EVIDENCE_REVIEW_UNTIL", until)
    monkeypatch.setattr(messages, "REVIEW_UNTIL", until)
    effort, = base.effective_capabilities(luna())
    transport, = messages.resolve_transports((capability(route()),), sdk_versions=VERSIONS, review_date=day)
    assert (effort.route_effort is c.Support.SUPPORTED) is supported
    assert (transport.support is c.Support.SUPPORTED) is supported
    if not supported:
        assert effort.reason == "capability_evidence_review_expired"
        assert transport.reason == "native_evidence_expired"
        assert effort.evidence is None and transport.evidence_id is None


def test_renewal_changes_both_frozen_evidence_identities(monkeypatch, llm_evidence_date):
    # An old preparation cannot reuse its previous evidence hash or consent.
    class HistoricalDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 11, 16)
    monkeypatch.setattr(base, "date", HistoricalDate)
    identities = []
    for until in ("2026-11-17", "2026-12-19"):
        monkeypatch.setattr(base, "EVIDENCE_REVIEW_UNTIL", until)
        monkeypatch.setattr(messages, "REVIEW_UNTIL", until)
        effort, = base.effective_capabilities(luna())
        transport, = messages.resolve_transports((capability(route()),), sdk_versions=VERSIONS,
                                                review_date="2026-11-16")
        assert effort.evidence is not None and transport.support is c.Support.SUPPORTED
        identities.append((effort.identity, c.contract_hash(asdict(transport))))
    assert all(old != new for old, new in zip(*identities))


def test_production_uses_actual_calendar_and_fails_closed_after_review():
    assert base.date is date
    effort, = base.effective_capabilities(luna())
    transport, = messages.resolve_transports((capability(route()),), sdk_versions=VERSIONS,
                                            review_date=date.today().isoformat())
    assert (effort.route_effort is c.Support.SUPPORTED) is (date.today().isoformat() <= base.EVIDENCE_REVIEW_UNTIL)
    assert (transport.support is c.Support.SUPPORTED) is ("2026-10-21" <= date.today().isoformat() <= messages.REVIEW_UNTIL)

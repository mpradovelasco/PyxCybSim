"""Pytest configuration.

Ensure the repository root is importable so tests can import `PyxCybSim` without
requiring an installed editable package.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture
def llm_evidence_date(monkeypatch):
    """Opt-in LLM clock; leave wall time, timers and production expiry intact."""
    from datetime import date
    from core.llm import assistance, client
    from core.llm.providers import base, openai_provider

    class ReviewedDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 11, 19)

    for module in (base, assistance, client, openai_provider):
        monkeypatch.setattr(module, "date", ReviewedDate)
    return ReviewedDate


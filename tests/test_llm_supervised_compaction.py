"""Supervised compaction with synthetic adversarial History and fake providers."""
import pytest

from core.llm import compaction as m
from core.llm.state import Conversation
from tests.test_llm_history import adaptive_exchange

pytestmark = pytest.mark.sandbox


def test_detection_bounded_short_long_omission_and_defaults():
    short = adaptive_exchange(Conversation.new())
    assert not m.detect(short).recommended and not m.default_turns(short)
    long = short
    for _ in range(15):
        long = adaptive_exchange(long)
    advice = m.detect(long)
    assert advice.recommended and advice.sampled_pairs == 16
    selected = m.default_turns(long)
    assert len(selected) <= m.MAX_EXCERPTS
    assert not set(t.turn_id for t in selected).intersection(t.turn_id for t in long.turns[-4:])
    medium = adaptive_exchange(adaptive_exchange(short))
    assert not m.detect(medium).recommended
    assert m.detect(medium, budget_omission=True).recommended
    for _ in range(100):
        long = adaptive_exchange(long)
    assert m.detect(long).partial and m.detect(long).sampled_pairs <= m.DETECTION_TURNS // 2

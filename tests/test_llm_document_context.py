"""Synthetic resource/coverage tests; no provider qualification."""
import hashlib
import tracemalloc
from dataclasses import replace

import pytest

from core.llm import contracts as c
from core.llm.client import CancellationToken
from core.llm.context import BudgetError, assess_budget, serialized_size_assessment
from core.llm.document_context import DocumentError, DocumentSelectionPlan, capture, staged_plan

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("seed", ["abc\r\n", "μ漢😀\r\n", '\\"\t\n'])
def test_streaming_exact_ranges_and_hashes(tmp_path, seed):
    path = tmp_path / "unicode.txt"
    text = "\ufeff" + seed * 180_000
    raw = text.encode("utf-8")
    path.write_bytes(raw)
    ranges = ((1, 65539), (70000, 90000))
    tracemalloc.start()
    value = capture(path, ranges, byte_limit=8_388_608, selection_limit=100_000)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert value.selections == tuple(text[a:b] for a, b in ranges)
    assert value.raw_hash == value.text_hash == hashlib.sha256(raw).hexdigest()
    assert value.byte_count == len(raw) and value.total_characters == len(text)
    assert len(value.checkpoints) <= len(raw) // 65536 + 3
    assert peak < 4_000_000  # No complete raw/decoded copies for small excerpts.


def test_bounds_and_cancellation_are_local(tmp_path):
    path = tmp_path / "a.txt"
    path.write_bytes(b"a" * 600_000)
    token = CancellationToken()
    token.cancel()
    with pytest.raises(DocumentError, match="cancelled"):
        capture(path, ((0, 10),), byte_limit=1_000_000, selection_limit=100, cancellation=token)
    with pytest.raises(DocumentError, match="file_size"):
        capture(path, ((0, 10),), byte_limit=512000, selection_limit=100)
    with pytest.raises(DocumentError, match="selection_limit"):
        capture(path, ((0, None),), byte_limit=1_000_000, selection_limit=100)
    path.write_bytes(b"ok\n\xff")
    with pytest.raises(DocumentError, match="utf8"):
        capture(path, ((0, 2),), byte_limit=100, selection_limit=100)
    path.write_bytes(b"ok\n\x00")
    with pytest.raises(DocumentError, match="binary"):
        capture(path, ((0, 2),), byte_limit=100, selection_limit=100)


def test_staged_coverage_is_exact_and_never_inferred(tmp_path):
    path = tmp_path / "stages.txt"
    path.write_bytes(b"a" * 600_000)
    captured = capture(path, ((0, 1),), byte_limit=1_000_000, selection_limit=100)
    plan = staged_plan(captured, characters=120_000)
    assert plan.complete and len(plan.ranges) == 5
    assert plan.coverage((0, 0, 4)) == (240_000, 600_000)
    assert plan.coverage(tuple(range(5))) == (600_000, 600_000)
    partial = DocumentSelectionPlan(plan.source_hash, 600_000, ((10, 40),), "retrieved")
    assert not partial.complete and partial.coverage((0,)) == (30, 600_000)
    with pytest.raises(DocumentError, match="incomplete"):
        replace(partial, strategy="staged")


@pytest.mark.parametrize("change", [dict(file_bytes=9_000_000), dict(input_characters=100),
    dict(serialized_bytes=5_000_000), dict(collection_bytes=100), dict(item_characters=0)])
def test_resource_policy_has_hard_maxima(change):
    with pytest.raises((ValueError, TypeError)):
        c.DocumentResourcePolicy(**change)


def test_unknown_capacity_is_not_a_capacity_promise():
    policy = c.BudgetPolicy(documents=c.DocumentResourcePolicy())
    with pytest.raises(BudgetError, match="capacity_required"):
        assess_budget("", "x" * 200_000, (), policy=policy, ceiling=800)
    assessment = assess_budget("", "x" * 200_000, (),
        policy=replace(policy, allow_unverified_capacity=True), ceiling=800)
    assert not assessment.capacity_complete and "explicit_bounded_attempt_provider_may_reject" in assessment.notices
    serialized_size_assessment(assessment, 2_000_000)
    with pytest.raises(BudgetError, match="serialized"):
        serialized_size_assessment(assessment, 4_194_305)
    with pytest.raises(BudgetError, match="input_budget"):
        assess_budget("", "x" * 640_001, (), policy=policy, ceiling=800)


def test_qualified_capacity_intersects_every_fallback(tmp_path):
    from core.llm.providers.base import effective_capabilities
    from tests.gui.test_workbench_llm_execution import setup
    adapter, _ = setup(tmp_path)
    profile, _ = adapter.service.state.selected_profile()
    routes = (profile.generation, replace(profile.generation, model=c.ModelIdentity("smaller-fallback")))
    caps = []
    for route, window in zip(routes, (2_000_000, 80_000), strict=True):
        cap = effective_capabilities(route, adapter.service.config)[0]
        evidence = c.CapabilityEvidence(route, cap.endpoint, cap.api_flavor, "synthetic-test-contract",
            None, (), "2026-11-04", "2026-11-05", "synthetic-test-only", context_window=window, output_limit=4096)
        caps.append(replace(cap, qualification=c.Support.SUPPORTED, evidence=evidence))
    policy = c.BudgetPolicy(documents=c.DocumentResourcePolicy())
    accepted = assess_budget("", "x" * 200_000, (caps[0],), policy=policy, ceiling=800)
    assert accepted.capacity_complete and accepted.routes[0].context_window == 2_000_000
    with pytest.raises(BudgetError, match="model_budget"):
        assess_budget("", "x" * 200_000, tuple(caps), policy=policy, ceiling=800)

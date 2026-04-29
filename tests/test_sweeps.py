import pytest

pytestmark = pytest.mark.sandbox

import numpy as np


def test_grid_node_cartesian_product():
    from core.scenarios.sweeps import GridNode, SweepPlan, generate_cases

    plan = SweepPlan(GridNode("grid", {"a": [1, 2], "b": [10, 20, 30]}))
    cases = list(generate_cases(plan, seed=0))
    assert len(cases) == 2 * 3
    assert {c.overrides["a"] for c in cases} == {1, 2}
    assert {c.overrides["b"] for c in cases} == {10, 20, 30}
    return cases

def test_nested_plan_crossover_structure():
    from core.scenarios.sweeps import GridNode, SequenceNode, nest, generate_cases

    plan = nest(
        GridNode("group", {"group": ["G1", "G2"]}),
        nest(
            SequenceNode("subject", values=[0, 1, 2], key="subject_id"),
            nest(SequenceNode("therapy", values=["T1", "T2"], key="therapy_id")),
        ),
    ) 
    cases = list(generate_cases(plan, seed=0))
    # 2 groups * 3 subjects * 2 therapies
    assert len(cases) == 12

    # each case has a 3-level path
    assert all(len(c.meta["path"]) == 3 for c in cases)

    # check that for each (group, subject) we get both therapies
    keys = {}
    for c in cases:
        k = (c.overrides["group"], c.overrides["subject_id"])
        keys.setdefault(k, set()).add(c.overrides["therapy_id"])
    assert all(v == {"T1", "T2"} for v in keys.values())
    return cases


def test_montecarlo_node_is_reproducible():
    from core.scenarios.sweeps import MonteCarloNode, SweepPlan, generate_cases

    def sampler(rng, ctx, i):
        # deterministic given rng
        return {"x": float(rng.normal())}

    plan = SweepPlan(MonteCarloNode("mc", n=5, sampler=sampler))
    cases1 = list(generate_cases(plan, seed=123))
    cases2 = list(generate_cases(plan, seed=123))
    assert [c.overrides["x"] for c in cases1] == [c.overrides["x"] for c in cases2]
    return cases1


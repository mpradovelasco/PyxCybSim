from __future__ import annotations

from dataclasses import dataclass
from types import ModuleType, SimpleNamespace
import sys

import numpy as np
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

from core.scenarios.runners import (
    RunnerSpec,
    UnknownOverrideKeysError,
    run_cases,
)
from core.scenarios.study_api import StudyPlan, cohort, expert, grid, run_study, subjects
from core.scenarios.study_compile import compile_study_to_sweep_plan
from core.scenarios.sweeps import (
    Case,
    GridNode,
    MonteCarloNode,
    MonteCarloSamplerError,
    SweepPlan,
    generate_cases,
)


@dataclass(frozen=True)
class DummyParams:
    CL: float = 1.0
    V: float = 10.0


class FakeLinearManager:
    variant_default = "extended"

    def __init__(self, model):
        self.model = model
        self.closed = False
        self.run_calls = []
        self.run_one_calls = []

    def run(self, jobs, spec, **kwargs):
        self.run_calls.append((jobs, spec, kwargs))
        return [dict(job.overrides or {}) for job in jobs]

    def run_one(self, overrides, spec, **kwargs):
        self.run_one_calls.append((overrides, spec, kwargs))
        return dict(overrides or {})

    def close(self):
        self.closed = True


@pytest.fixture
def fake_linear_engine_module(monkeypatch):
    engines_pkg = ModuleType("core.scenarios.engines")
    sim_mod = ModuleType("core.scenarios.engines.simulation_manager")

    @dataclass(frozen=True)
    class SimJob:
        overrides: dict | None
        variant: str = "extended"
        tag: str | None = None

    sim_mod.SimJob = SimJob
    monkeypatch.setitem(sys.modules, "core.scenarios.engines", engines_pkg)
    monkeypatch.setitem(sys.modules, "core.scenarios.engines.simulation_manager", sim_mod)
    return sim_mod


@pytest.fixture
def fake_linear_context(monkeypatch, fake_linear_engine_module):
    from core.scenarios import runners

    model = SimpleNamespace(params=DummyParams())
    mgr = FakeLinearManager(model)

    def _fake_make_manager(_model, _runner_spec):
        return "lin", mgr

    monkeypatch.setattr(runners, "_make_manager", _fake_make_manager)
    return runners, model, mgr


def test_montecarlo_node_rejects_empty_draw():
    node = MonteCarloNode(
        name="subjects",
        n=2,
        sampler=lambda rng, ctx, i: ({}, {}),
    )

    with pytest.raises(MonteCarloSamplerError, match="empty overrides and empty metadata"):
        list(node.iter_items({}, rng=np.random.default_rng(0)))


def test_montecarlo_node_accepts_empty_draw_when_enabled():
    node = MonteCarloNode(
        name="subjects",
        n=2,
        sampler=lambda rng, ctx, i: ({}, {}),
        allow_empty_draw=True,
        subject_id_key="subject_id",
    )

    items = list(node.iter_items({}, rng=np.random.default_rng(0)))
    assert len(items) == 2
    od0, md0 = items[0]
    assert od0 == {}
    assert md0["level"] == "subjects"
    assert md0["subject_id"] == 0


def test_run_cases_raises_on_unknown_override_keys(fake_linear_context):
    runners, model, mgr = fake_linear_context
    cases = [Case(overrides={"CL": 2.5, "CLL": 99.0}, meta={"case_id": "mc-0"})]

    with pytest.raises(UnknownOverrideKeysError, match="Unknown override keys"):
        run_cases(
            model,
            cases,
            sim_spec=object(),
            runner_spec=RunnerSpec(unknown_override_policy="error"),
        )

    assert mgr.run_calls == []
    assert mgr.run_one_calls == []
    assert mgr.closed is True


def test_run_cases_warns_and_strips_unknown_override_keys(fake_linear_context):
    runners, model, mgr = fake_linear_context
    cases = [Case(overrides={"CL": 2.5, "CLL": 99.0}, meta={"case_id": "mc-1"})]

    with pytest.warns(UserWarning, match="Unknown override keys"):
        outcomes = run_cases(
            model,
            cases,
            sim_spec=object(),
            runner_spec=RunnerSpec(unknown_override_policy="warn"),
        )

    assert len(outcomes) == 1
    assert outcomes[0].result == {"CL": 2.5}
    assert len(mgr.run_calls) == 1
    jobs, _spec, _kwargs = mgr.run_calls[0]
    assert jobs[0].overrides == {"CL": 2.5}


def test_study_api_propagates_allow_empty_draw():
    study = StudyPlan(
        levels=(
            cohort(
                "root",
                children=(
                    subjects(
                        3,
                        sampler=lambda rng, ctx, i: ({}, {"label": f"s{i}"}),
                        allow_empty_draw=True,
                    ),
                ),
            ),
        ),
    )

    plan = compile_study_to_sweep_plan(study)
    mc_node = plan.children[0].node
    assert isinstance(mc_node, MonteCarloNode)
    assert mc_node.allow_empty_draw is True


def test_study_expert_matches_cv07_cartesian_product():
    values = {"x": [1, 2], "y": [3, 4, 5]}
    node = GridNode("g", values)
    expected_pairs = [(1, 3), (1, 4), (1, 5), (2, 3), (2, 4), (2, 5)]

    direct = list(generate_cases(SweepPlan(node)))
    ordinary_plan = compile_study_to_sweep_plan(StudyPlan(levels=(grid("g", values),)))
    assert list(generate_cases(ordinary_plan)) == direct
    assert len(direct) == len(expected_pairs)

    for index, (case, (x, y)) in enumerate(zip(direct, expected_pairs)):
        overrides = {"x": x, "y": y}
        label = f"x={x},y={y}"
        assert case.overrides == overrides
        assert case.meta == {
            "level": "g",
            "values": overrides,
            "label": label,
            "path": [("g", index, label)],
            "case_id": case.meta["case_id"],
        }

    case_ids = [case.meta["case_id"] for case in direct]
    assert all(isinstance(case_id, str) and case_id for case_id in case_ids)
    assert len(set(case_ids)) == len(expected_pairs)

    expert_plan = compile_study_to_sweep_plan(StudyPlan(levels=(expert(node),)))
    assert expert_plan.node is node
    assert list(generate_cases(expert_plan)) == direct


def test_study_expert_accepts_custom_node_in_nested_study():
    class CustomNode:
        name = "custom"

        def iter_items(self, ctx, *, rng):
            yield {"CL": ctx["base_cl"]}, {"label": "draw"}

    node = CustomNode()
    root = cohort("root", meta={"base_cl": 2.5}, children=(expert(node, name="alias"),))
    plan = compile_study_to_sweep_plan(StudyPlan(levels=(root,)))

    assert plan.children[0].node is node
    [case] = generate_cases(plan)
    assert case.overrides == {"CL": 2.5}
    assert case.meta["path"] == [("root", 0, None), ("custom", 0, "draw")]


@pytest.mark.parametrize(
    "node",
    [
        pytest.param(SimpleNamespace(iter_items=lambda ctx, *, rng: ()), id="missing-name"),
        pytest.param(SimpleNamespace(name=1, iter_items=lambda ctx, *, rng: ()), id="invalid-name"),
        pytest.param(SimpleNamespace(name="broken"), id="missing-iter-items"),
        pytest.param(SimpleNamespace(name="broken", iter_items=None), id="noncallable-iter-items"),
    ],
)
def test_study_expert_rejects_invalid_payload_at_compilation(node):
    study = StudyPlan(levels=(expert(node),))

    with pytest.raises(TypeError, match="Expert level payload must provide"):
        compile_study_to_sweep_plan(study)


def test_study_expert_preserves_strict_override_validation(fake_linear_context):
    _, model, mgr = fake_linear_context
    node = GridNode("g", {"CL": [2.5], "CLL": [99.0]})
    study = StudyPlan(levels=(expert(node),))

    with pytest.raises(UnknownOverrideKeysError, match="Unknown override keys.*CLL"):
        run_study(model, study, sim_spec=object(), runner_spec=RunnerSpec())

    assert mgr.run_calls == []
    assert mgr.run_one_calls == []
    assert mgr.closed is True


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
from core.scenarios.study_api import StudyPlan, cohort, subjects
from core.scenarios.study_compile import compile_study_to_sweep_plan
from core.scenarios.sweeps import Case, MonteCarloNode, MonteCarloSamplerError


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


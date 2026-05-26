from __future__ import annotations

import pytest

pytestmark = pytest.mark.sandbox

from dataclasses import dataclass

import numpy as np

from core.models_py.linmodels import LinMatrices, LinModel
from core.models_py.hybridmodels import HybridLinNLModel
from core.models_py.nolinmodels import NonLinModel
from core.ownSetting.units import ureg
from core.scenarios.engines.simulation_manager import SimJob, SimSpec, SimulationManager
from core.scenarios.engines.simulation_manager_split import (
    SimJobSplit,
    SimulationManagerSplit,
    SplitSpec,
)
from core.scenarios.engines.simulation_manager_nl import SimSpecNL, SimulationManagerNL
from core.scenarios.runners import ResultCase, RunnerSpec, run_cases
from core.scenarios.sweeps import Case


@dataclass(frozen=True)
class _LinParams:
    k: float = 0.5


def _lin_builder(p: _LinParams) -> LinMatrices:
    return LinMatrices(
        K=np.array([[-float(p.k)]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        C=np.array([[2.0]], dtype=float),
        D=np.array([[0.0]], dtype=float),
        meta={
            "variant": "extended",
            "t_unit": ureg.hour,
            "A_unit": ureg.mg,
            "state_names": ("A",),
            "input_names": ("u",),
        "u_unit": ureg.mg / ureg.hour,
            "u_unit": ureg.mg / ureg.hour,
        },
    )


@dataclass(frozen=True)
class _NLParams:
    k: float = 0.5


def _hybrid_builder(p: _LinParams):
    mats = _lin_builder(p)

    def g(A, t, u):
        return np.zeros_like(np.asarray(A, dtype=float))

    return mats, g


def _nl_builder(p: _NLParams):
    def rhs(A, t, u):
        A0 = np.asarray(A, dtype=float)
        u0 = np.asarray(u, dtype=float).reshape(-1)
        return np.array([-float(p.k) * A0[0] + u0[0]], dtype=float)

    meta = {
        "t_unit": ureg.hour,
        "A_unit": ureg.mg,
        "state_names": ("A",),
        "input_names": ("u",),
        "u_unit": ureg.mg / ureg.hour,
    }
    return rhs, meta


def _time_grid():
    return np.array([0.0, 1.0, 2.0]) * ureg.hour


def _A0():
    return np.array([1.0]) * ureg.mg


def _u0():
    return 0.0 * ureg.mg / ureg.hour


def test_linear_run_one_returns_effective_mats_only_when_requested():
    model = LinModel(name="lin-test", params=_LinParams(), builder=_lin_builder)
    mgr = SimulationManager(model, backend="serial")
    spec = SimSpec(t=_time_grid(), A0=_A0(), u=_u0(), method="odeint")

    res_default = mgr.run_one(spec)
    assert res_default.mats is None

    res_with_mats = mgr.run_one(spec, return_mats=True)
    assert res_with_mats.mats is not None
    assert np.allclose(res_with_mats.mats.C, np.array([[2.0]]))
    assert np.allclose(res_with_mats.mats.B, np.array([[1.0]]))


def test_split_run_returns_effective_mats_when_requested():
    model = HybridLinNLModel(name="split-test", params=_LinParams(), builder=_hybrid_builder)
    mgr = SimulationManagerSplit(model, backend="serial")
    spec = SplitSpec(
        t=_time_grid(),
        A0=_A0(),
        u=_u0(),
        zoh_policy="uniform",
        dt=0.5 * ureg.hour,
    )

    jobs = [SimJobSplit(overrides=None, tag="job-0")]
    res = mgr.run(jobs, spec, return_mats=True, t_unit=ureg.hour)[0]

    assert res.mats is not None
    assert np.allclose(res.mats.C, np.array([[2.0]]))
    assert np.allclose(res.mats.B, np.array([[1.0]]))


def test_nl_run_one_keeps_uniform_api_but_mats_is_none():
    model = NonLinModel(
        name="nl-test",
        params=_NLParams(),
        builder=_nl_builder,
        state_names=("A",),
        input_names=("u",),
        u_dim=1,
    )
    mgr = SimulationManagerNL(model, backend="serial")
    spec = SimSpecNL(t=_time_grid(), A0=_A0(), u=_u0())

    res = mgr.run_one(spec, return_mats=True, t_unit=ureg.hour)

    assert res.mats is None
    assert res.params is not None


def test_runners_propagate_return_mats_to_linear_manager():
    model = LinModel(name="lin-test", params=_LinParams(), builder=_lin_builder)
    spec = SimSpec(t=_time_grid(), A0=_A0(), u=_u0(), method="odeint")
    cases = [Case(overrides={}, meta={"case_id": "c0"})]
    runner_spec = RunnerSpec(backend="serial", n_workers=1)

    outcomes = run_cases(
        model,
        cases,
        spec,
        runner_spec,
        return_params=True,
        return_mats=True,
    )

    assert len(outcomes) == 1
    assert isinstance(outcomes[0], ResultCase)
    assert outcomes[0].result.mats is not None
    assert np.allclose(outcomes[0].result.mats.C, np.array([[2.0]]))


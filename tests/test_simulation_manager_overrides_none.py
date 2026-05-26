from __future__ import annotations

import pytest

pytestmark = pytest.mark.sandbox

from dataclasses import dataclass

import numpy as np

from core.models_py.hybridmodels import HybridLinNLModel
from core.models_py.linmodels import LinMatrices, LinModel
from core.models_py.nolinmodels import NonLinModel
from core.scenarios.engines.simulation_manager import SimJob, SimSpec, SimulationManager
from core.scenarios.engines.simulation_manager_nl import SimJobNL, SimSpecNL, SimulationManagerNL
from core.scenarios.engines.simulation_manager_split import SimJobSplit, SplitSpec, SimulationManagerSplit


@dataclass(frozen=True)
class Params:
    k: float = 1.5


def _lin_builder(p: Params) -> LinMatrices:
    return LinMatrices(
        K=np.array([[-float(p.k)]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"t_unit": None, "A_unit": None},
    )


def _nl_builder(p: Params):
    def rhs(A, t, u):
        return np.array([-float(p.k) * A[0]], dtype=float)

    return rhs, {"t_unit": "h", "A_unit": None, "u_dim": 1}


def _hybrid_builder(p: Params):
    mats = LinMatrices(
        K=np.array([[-float(p.k)]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"t_unit": "h", "A_unit": None},
    )

    def g(A, t, u):
        return np.zeros_like(A, dtype=float)

    return mats, g


def test_linear_run_one_accepts_none_overrides() -> None:
    model = LinModel(name="lin", params=Params(), builder=_lin_builder)
    mgr = SimulationManager(model, backend="serial", cache_mats=False, cache_zoh=False)
    spec = SimSpec(t=np.array([0.0, 1.0]), A0=np.array([1.0]), u=0.0, method="odeint")

    res = mgr.run_one(None, spec, return_params=True)

    assert res.job.overrides == {}
    assert res.params.k == model.params.k
    assert res.A.shape == (2, 1)


def test_linear_batch_job_accepts_none_overrides() -> None:
    model = LinModel(name="lin", params=Params(), builder=_lin_builder)
    mgr = SimulationManager(model, backend="serial", cache_mats=False, cache_zoh=False)
    spec = SimSpec(t=np.array([0.0, 1.0]), A0=np.array([1.0]), u=0.0, method="odeint")

    res = mgr.run([SimJob(overrides=None)], spec, return_params=True)

    assert len(res) == 1
    assert res[0].job.overrides is None
    assert res[0].params.k == model.params.k


def test_nl_run_one_accepts_none_overrides() -> None:
    model = NonLinModel(name="nl", params=Params(), builder=_nl_builder, u_dim=1)
    mgr = SimulationManagerNL(model, backend="serial", cache_systems=False)
    spec = SimSpecNL(t=np.array([0.0, 1.0]), A0=np.array([1.0]), u=0.0)

    res = mgr.run_one(spec, SimJobNL(overrides=None), return_params=True)

    assert res.job.overrides is None
    assert res.params.k == model.params.k
    assert res.A.shape == (2, 1)


def test_nl_system_cache_key_handles_none_overrides() -> None:
    model = NonLinModel(name="nl", params=Params(), builder=_nl_builder, u_dim=1)
    mgr = SimulationManagerNL(model, backend="serial", cache_systems=True)

    sys1 = mgr._get_system(None)
    sys2 = mgr._get_system({})

    assert sys1 is sys2
    assert sys1.params.k == model.params.k


def test_split_batch_job_accepts_none_overrides() -> None:
    model = HybridLinNLModel(name="hyb", params=Params(), builder=_hybrid_builder)
    mgr = SimulationManagerSplit(model, backend="serial", cache_systems=False, cache_zoh=False)
    spec = SplitSpec(
        t=np.array([0.0, 1.0]),
        A0=np.array([1.0]),
        u=0.0,
        method="zoh",
        zoh_policy="uniform",
        dt=1.0,
    )

    res = mgr.run([SimJobSplit(overrides=None)], spec, return_params=True)

    assert len(res) == 1
    assert res[0].job.overrides is None
    assert res[0].params.k == model.params.k
    assert res[0].A.shape == (2, 1)


def test_split_system_cache_key_handles_none_overrides() -> None:
    model = HybridLinNLModel(name="hyb", params=Params(), builder=_hybrid_builder)
    mgr = SimulationManagerSplit(model, backend="serial", cache_systems=True, cache_zoh=False)

    sys1 = mgr._get_system(None)
    sys2 = mgr._get_system({})

    assert sys1 is sys2
    assert sys1.params.k == model.params.k


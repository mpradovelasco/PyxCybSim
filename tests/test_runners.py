from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

import numpy as np
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

from core.models_py.linmodels import LinMatrices, LinModel
from core.scenarios.engines import SimSpec
from core.scenarios.runners import FailedCase, ResultCase, RunnerSpec, run_plan
from core.scenarios.sweeps import SequenceNode, nest


@dataclass(frozen=True)
class LinParams:
    k: float = 1.0


def _lin_builder(p: LinParams) -> LinMatrices:
    # 1-state toy LTI: dA/dt = -k A + u
    K = np.array([[-float(p.k)]])
    B = np.array([[1.0]])
    return LinMatrices(K=K, B=B)


def test_run_plan_linear_ok() -> None:
    model = LinModel(name="toy_lin", params=LinParams(k=1.0), builder=_lin_builder)

    plan = nest(SequenceNode(name="k", values=[0.5, 1.0, 2.0], key="k"))

    spec = SimSpec(t=np.linspace(0, 2.0, 11), A0=np.array([0.0]), u=1.0, method="zoh", dt=0.1)
    rs = RunnerSpec(backend="serial", n_workers=1)

    out = run_plan(model, plan, spec, rs, seed=0)

    assert len(out) == 3
    assert all(isinstance(x, ResultCase) for x in out)
    for oc in out:
        r = oc.result
        assert np.asarray(r.A).shape[0] == len(spec.t)


def test_run_plan_failure_isolated_when_fail_fast_false() -> None:
    model = LinModel(name="toy_lin", params=LinParams(k=1.0), builder=_lin_builder)

    plan = nest(SequenceNode(name="k", values=[0.5, "bad", 2.0], key="k"))

    spec = SimSpec(t=np.linspace(0, 1.0, 6), A0=np.array([0.0]), u=1.0, method="zoh", dt=0.1)
    rs = RunnerSpec(backend="serial", n_workers=1, fail_fast=False)

    out = run_plan(model, plan, spec, rs, seed=0)

    assert len(out) == 3
    assert isinstance(out[0], ResultCase)
    assert isinstance(out[1], FailedCase)
    assert isinstance(out[2], ResultCase)


def test_run_plan_nl_ok_if_available() -> None:
    # Non-linear path requires optional deps (pint in this repo).
    nolin = pytest.importorskip("core.models_py.nolinmodels")
    sim_nl = pytest.importorskip("core.scenarios.engines.simulation_manager_nl")

    NonLinModel = nolin.NonLinModel
    SimSpecNL = sim_nl.SimSpecNL

    @dataclass(frozen=True)
    class NLParams:
        k: float = 1.0

    def _nl_builder(p: NLParams):
        k = float(p.k)

        def rhs(A: np.ndarray, t: float, u: np.ndarray) -> np.ndarray:
            return np.array([-k * A[0] + float(u[0])], dtype=float)

        meta: Dict[str, Any] = {}
        return rhs, meta

    model = NonLinModel(name="toy_nl", params=NLParams(k=1.0), builder=_nl_builder)

    plan = nest(SequenceNode(name="k", values=[0.5, 1.0], key="k"))

    spec = SimSpecNL(t=np.linspace(0, 2.0, 21), A0=np.array([0.0]), u=1.0, method="odeint")
    rs = RunnerSpec(backend="serial", n_workers=1)

    out = run_plan(model, plan, spec, rs, seed=0)

    assert len(out) == 2
    assert all(isinstance(x, ResultCase) for x in out)


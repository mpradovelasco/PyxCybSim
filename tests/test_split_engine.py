from __future__ import annotations

import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

from dataclasses import dataclass

import numpy as np


def test_split_engine_matches_odeint_for_weak_nonlinearity() -> None:
    """Split-ZOH should approximate odeint well when the NL term is weak."""

    from core.models_py.linmodels import LinMatrices
    from core.models_py.hybridmodels import HybridLinNLModel
    from core.scenarios.engines.simulation_manager_split import (
        SimulationManagerSplit,
        SimJobSplit,
        SplitSpec,
    )
    from scipy.integrate import odeint

    @dataclass(frozen=True)
    class P:
        k: float = 1.0
        alpha: float = 0.1

    def builder(p: P):
        K = np.array([[-float(p.k)]])
        B = np.array([[1.0]])

        def g(A: np.ndarray, t: float, u: np.ndarray) -> np.ndarray:
            # additive NL correction (weak)
            return np.array([-p.alpha * float(A[0]) ** 2])

        return LinMatrices(K=K, B=B), g

    model = HybridLinNLModel(name="toy_hybrid", params=P(), builder=builder)

    t = np.linspace(0.0, 1.0, 101)
    A0 = np.array([0.0])
    u = 1.0

    spec = SplitSpec(
        t=t,
        A0=A0,
        u=u,
        zoh_policy="uniform",
        dt=0.01,
        nl_method="heun",
        nl_substeps=1,
    )

    with SimulationManagerSplit(model, backend="serial", n_workers=1, cache_systems=True, cache_zoh=True) as mgr:
        res = mgr.run([SimJobSplit(overrides={})], spec)[0]

    # Reference: full ODE integration (no dependency on pint / project units)
    mats, g0 = builder(P())
    K0 = np.asarray(mats.K, dtype=float)
    B0 = np.asarray(mats.B, dtype=float)
    u0 = float(u)

    def rhs(A: np.ndarray, ti: float) -> np.ndarray:
        A1 = A.reshape(-1)
        ut = np.array([u0], dtype=float)
        return (K0 @ A1) + (B0 @ ut) + np.asarray(g0(A1, ti, ut), dtype=float)

    A_ref = odeint(rhs, A0.reshape(-1), t)

    err = float(np.max(np.abs(A_ref[:, 0] - np.asarray(res.A)[:, 0])))
    assert err < 5e-3


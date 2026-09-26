from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

from core.models_py.linmodels import LinMatrices, LinModel, as_float_matrix
from core.models_py.hybridmodels import HybridLinNLModel
from core.scenarios.engines.simulation_manager import SimSpec, SimulationManager
from core.scenarios.engines.simulation_manager_split import SplitSpec, SimulationManagerSplit
from core.ownSetting.units import ureg


def _mag(x):
    return np.asarray(getattr(x, "magnitude", x), dtype=float)


def _u_timevarying(t: float):
    return np.array([1.0 + 0.4 * t], dtype=float) * (ureg.mg / ureg.day)


def _g_small(A: np.ndarray, t: float, u: np.ndarray) -> np.ndarray:
    a0, a1 = float(A[0]), float(A[1])
    return np.array(
        [
            -0.03 * a0 + 0.01 * np.tanh(a1),
            0.02 * a0 - 0.015 * a1,
        ],
        dtype=float,
    )


@dataclass(frozen=True)
class _Params:
    t_unit: any = ureg.day
    A_unit: any = ureg.mg
    u_unit: any = ureg.mg / ureg.day


def _build_linear_mats(p: _Params) -> LinMatrices:
    K = np.array(
        [
            [-0.9, 0.25],
            [0.30, -0.55],
        ],
        dtype=float,
    ) / p.t_unit

    B = np.array(
        [
            [1.0],
            [0.0],
        ],
        dtype=float,
    )

    return LinMatrices(
        K=as_float_matrix(K, name="K"),
        B=as_float_matrix(B, name="B"),
        meta={
            "t_unit": p.t_unit,
            "A_unit": p.A_unit,
            "u_unit": p.u_unit,
        },
    )


def _build_hybrid(p: _Params):
    mats = _build_linear_mats(p)
    return mats, _g_small


def _make_jump_vec(p: _Params):
    dv = np.zeros(2, dtype=float) * p.A_unit
    dv[1] = 7.5 * p.A_unit
    return dv


def _assert_prejump_equal_and_postjump_diff(
    t_out,
    A_ref,
    A_jump,
    *,
    jump_time,
    atol_pre: float = 1e-12,
    atol_post: float = 1e-8,
) -> None:
    t_f = _mag(t_out)
    A_ref_f = _mag(A_ref)
    A_jump_f = _mag(A_jump)
    tj = float(jump_time.to(ureg.day).magnitude) if hasattr(jump_time, "to") else float(jump_time)

    pre = t_f < (tj - 1e-12)
    post = t_f > (tj + 1e-12)

    assert np.any(pre), "test setup error: no pre-jump output samples"
    assert np.any(post), "test setup error: no post-jump output samples"

    np.testing.assert_allclose(A_ref_f[pre], A_jump_f[pre], rtol=0.0, atol=atol_pre)

    max_post_diff = float(np.max(np.abs(A_ref_f[post] - A_jump_f[post])))
    assert max_post_diff > atol_post, (
        "test is not discriminative: post-jump trajectories are too similar"
    )


def test_linear_state_jump_does_not_change_prejump_trajectory_when_uniform_dt_is_implicit():
    p = _Params()
    model = LinModel(name="lin-regression", params=p, builder=_build_linear_mats)

    t_report = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 5.0]) * ureg.day
    jump_time = 2.3 * ureg.day
    A0 = np.array([12.0, 1.0]) * p.A_unit
    jump_vec = _make_jump_vec(p)

    spec_base = SimSpec(
        t=t_report,
        A0=A0,
        u=_u_timevarying,
        method="zoh",
        zoh_policy="uniform",
        dt=None,
    )

    spec_jump = SimSpec(
        t=t_report,
        A0=A0,
        u=_u_timevarying,
        method="zoh",
        zoh_policy="uniform",
        dt=None,
        state_jumps=[(jump_time, jump_vec)],
    )

    with SimulationManager(model, backend="serial", n_workers=1, cache_zoh=True, verbose=0) as mgr:
        res_base = mgr.run_one(spec_base, tag="no-jump")
        res_jump = mgr.run_one(spec_jump, tag="with-jump")

    _assert_prejump_equal_and_postjump_diff(
        res_base.t,
        res_base.A,
        res_jump.A,
        jump_time=jump_time,
    )


def test_split_state_jump_does_not_change_prejump_trajectory_when_uniform_dt_is_implicit():
    p = _Params()
    model = HybridLinNLModel(name="split-regression", params=p, builder=_build_hybrid)

    t_report = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 5.0]) * ureg.day
    jump_time = 2.3 * ureg.day
    A0 = np.array([12.0, 1.0]) * p.A_unit
    jump_vec = _make_jump_vec(p)

    spec_base = SplitSpec(
        t=t_report,
        A0=A0,
        u=_u_timevarying,
        method="zoh",
        zoh_policy="uniform",
        dt=None,
        nl_method="heun",
        nl_substeps=1,
        nl_clip_nonneg=True,
    )

    spec_jump = SplitSpec(
        t=t_report,
        A0=A0,
        u=_u_timevarying,
        method="zoh",
        zoh_policy="uniform",
        dt=None,
        nl_method="heun",
        nl_substeps=1,
        nl_clip_nonneg=True,
        state_jumps=[(jump_time, jump_vec)],
    )

    with SimulationManagerSplit(model, backend="serial", n_workers=1, cache_zoh=True, verbose=0) as mgr:
        res_base = mgr.run_one(spec_base, tag="no-jump")
        res_jump = mgr.run_one(spec_jump, tag="with-jump")

    _assert_prejump_equal_and_postjump_diff(
        res_base.t,
        res_base.A,
        res_jump.A,
        jump_time=jump_time,
    )


@pytest.mark.parametrize("dt", [0.125 * ureg.day, 3.0 * ureg.hour])
def test_linear_uniform_jump_step_converts_quantity_to_canonical_time(dt):
    """A unitful explicit step must preserve the dimensionless canonical route."""
    from dataclasses import replace
    from scipy.linalg import expm

    p = _Params()
    model = LinModel(name="lin-unitful-step", params=p, builder=_build_linear_mats)
    # Binary-exact grid isolates unit conversion from reporting-grid rounding.
    t = np.linspace(0.0, 4.0, 17) * ureg.day
    a0 = np.array([12.0, 1.0]) * ureg.mg
    jump_time = 2.0 * ureg.day
    jump = _make_jump_vec(p)
    spec = SimSpec(t=t, A0=a0, u=0.0, method="zoh", dt=dt,
                   state_jumps=[(jump_time, jump)])
    with SimulationManager(model, backend="serial", n_workers=1) as mgr:
        actual = mgr.run_one(spec)
        canonical = mgr.run_one(replace(spec, dt=0.125))
        baseline = mgr.run_one(replace(spec, state_jumps=None))
    np.testing.assert_allclose(_mag(actual.A), _mag(canonical.A), rtol=0, atol=1e-11)
    k = _build_linear_mats(p).K
    exact = np.array([
        expm(k * ti) @ a0.magnitude
        + (expm(k * (ti - 2.0)) @ jump.magnitude if ti >= 2.0 else 0)
        for ti in t.magnitude
    ])
    np.testing.assert_allclose(_mag(actual.A), exact, rtol=0, atol=1e-11)
    np.testing.assert_allclose(_mag(actual.A)[:8], _mag(baseline.A)[:8], rtol=0, atol=1e-11)
    np.testing.assert_allclose(_mag(actual.A)[8] - _mag(baseline.A)[8], jump.magnitude,
                               rtol=0, atol=1e-11)

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pytest
from scipy.integrate import solve_ivp

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

from core.models_py.linmodels import LinMatrices, LinModel, as_float_matrix
from core.models_py.hybridmodels import HybridLinNLModel
from core.models_py.nolinmodels import NonLinModel, NonLinSystem
from core.scenarios.engines.simulation_manager import SimSpec, SimulationManager
from core.scenarios.engines.simulation_manager_nl import SimSpecNL, SimulationManagerNL
from core.scenarios.engines.simulation_manager_split import SplitSpec, SimulationManagerSplit
from core.ownSetting.units import ureg
from models.models_py.straubeNL import make_model as make_straube_nl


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


_CV04_MG_PER_NMOL = 0.149


@pytest.fixture(scope="module")
def cv04_reference():
    # PB01-E2-0154: independent Straube equations in nmol and days.
    def amount_rhs(_day, amount):
        drug, receptor, complex_, peripheral, depot = amount
        association = 1.01 * drug * receptor / 1.6
        dissociation = 1.98 * complex_
        exchange = 4.3 * (drug / 1.6 - peripheral / 4.41)
        uptake = 0.31 * depot
        binding = association - dissociation
        return np.array([
            -binding - 0.10 * drug + 0.42 * uptake - exchange,
            -binding + 0.99 * 1.6 - 0.90 * receptor,
            binding - 0.167 * complex_,
            exchange,
            -uptake,
        ])

    initial = np.array([0.0, 1.474, 0.0, 0.0, 90.0 / _CV04_MG_PER_NMOL])
    jump = np.array([0.0, 0.0, 0.0, 0.0, 30.0 / _CV04_MG_PER_NMOL])
    options = dict(method="DOP853", rtol=2e-13, atol=1e-14, dense_output=True)
    left = solve_ivp(amount_rhs, (0.0, 5.0), initial, **options)
    assert left.success, left.message
    right = solve_ivp(amount_rhs, (5.0, 60.0), left.y[:, -1] + jump, **options)
    assert right.success, right.message
    return left.sol, right.sol


@pytest.mark.parametrize(
    "intervals,report_event,first_post_h,reference_mg",
    [
        pytest.param(2000, False, 120.24, 48.950336152733, id="historical-off-grid"),
        pytest.param(2000, True, 120.24, 48.950336152733, id="event-on-grid"),
        pytest.param(8000, False, 120.06, 49.064278090464, id="refined-off-grid"),
    ],
)
def test_cv04_nl_propagates_from_physical_jump(
    monkeypatch, cv04_reference, intervals, report_event, first_post_h, reference_mg,
):
    model = make_straube_nl()
    assert model.state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    initial = np.array([0.0, 1.474, 0.0, 0.0, 0.0]) * ureg.nmol
    initial[-1] = (90.0 * ureg.mg / model.params.MWD).to(ureg.nmol)
    jump = np.zeros(5) * ureg.nmol
    jump[-1] = (30.0 * ureg.mg / model.params.MWD).to(ureg.nmol)
    days = np.linspace(0.0, 60.0, intervals + 1)
    if report_event:
        days = np.insert(days, np.searchsorted(days, 5.0), 5.0)
    spec = SimSpecNL(
        t=days * ureg.day,
        A0=initial,
        A_out_unit=ureg.nmol,
        u=0.0,
        state_jumps=[(120.0 * ureg.hour, jump)],
        odeint_kwargs={"rtol": 1e-9, "atol": 1e-18},
    )

    segments = []
    simulate = NonLinSystem.simulate

    def trace_segment(system, **kwargs):
        result = simulate(system, **kwargs)
        segments.append((kwargs, result[1]))
        return result

    monkeypatch.setattr(NonLinSystem, "simulate", trace_segment)
    result = SimulationManagerNL(model).run_one(spec, overrides={"Vc": 1.6 * ureg.L})

    assert result.t.units == ureg.day
    assert result.A.units == ureg.nmol
    np.testing.assert_array_equal(result.t.magnitude, days)
    actual = result.A.magnitude
    assert actual.shape == (len(days), 5)

    hours = result.t.to(ureg.hour).magnitude
    pre = days < 5.0
    first_post = np.searchsorted(days, 5.0, side="right")
    assert hours[first_post] == pytest.approx(first_post_h, rel=0, abs=1e-12)
    depot_mg = actual[:, -1] * _CV04_MG_PER_NMOL
    analytical_mg = 90.0 * np.exp(-0.31 * days)
    analytical_mg[~pre] += 30.0 * np.exp(-0.31 * (days[~pre] - 5.0))
    left, right = cv04_reference
    expected = np.empty_like(actual)
    expected[pre] = left(days[pre]).T
    expected[~pre] = right(days[~pre]).T
    print(
        f"CV04 at {first_post_h} h: depot {depot_mg[first_post]:.12f} mg, "
        f"analytical {analytical_mg[first_post]:.12f} mg; "
        f"max absolute error by state (nmol) {np.max(np.abs(actual - expected), axis=0)}"
    )
    assert depot_mg[first_post] == pytest.approx(reference_mg, rel=0, abs=1e-7)
    np.testing.assert_allclose(depot_mg, analytical_mg, rtol=0, atol=1e-7)

    # The per-state budgets are rounded up from the CV04 on-grid errors.
    atol_nmol = (3e-7, 1.2e-8, 1e-8, 7.5e-7, 7e-7)
    for i, (name, atol) in enumerate(zip(model.state_names, atol_nmol)):
        np.testing.assert_allclose(actual[:, i], expected[:, i], rtol=0, atol=atol, err_msg=name)

    (before, left_amount), (after, _) = segments
    for options in (before, after):
        assert options["t_unit"] == ureg.hour
        assert options["A_out_unit"] == ureg.mol
        assert options["odeint_kwargs"] == spec.odeint_kwargs
    left_hours = _mag(before["t"].to(ureg.hour) if hasattr(before["t"], "to") else before["t"])
    right_hours = _mag(after["t"].to(ureg.hour) if hasattr(after["t"], "to") else after["t"])
    assert left_hours[-1] == right_hours[0] == 120.0
    np.testing.assert_array_equal(left_hours, np.r_[hours[pre], 120.0])
    np.testing.assert_array_equal(right_hours, np.r_[120.0, hours[first_post:]])
    np.testing.assert_array_equal(after["A0"], left_amount[-1].magnitude + jump.to(ureg.mol).magnitude)
    if report_event:
        np.testing.assert_array_equal(actual[first_post - 1], (after["A0"] * ureg.mol).to(ureg.nmol).magnitude)


def test_nl_integrates_between_jumps_without_reports_and_preserves_boundary_samples():
    def build_decay(params):
        return lambda amount, _time, _input: -amount, {"t_unit": params.t_unit}

    model = NonLinModel(name="nl-decay", params=_Params(), builder=build_decay)
    times = np.arange(4) * 0.1
    spec = SimSpecNL(
        t=times,
        A0=np.array([2.0]),
        state_jumps=[(0.0, [3.0]), (0.125, [5.0]), (0.175, [7.0]), (0.3, [11.0])],
    )
    result = SimulationManagerNL(model).run_one(spec)
    expected = 5.0 * np.exp(-times)
    expected[2:] += 5.0 * np.exp(-(times[2:] - 0.125)) + 7.0 * np.exp(-(times[2:] - 0.175))
    expected[-1] += 11.0
    np.testing.assert_array_equal(result.t, times)
    np.testing.assert_allclose(result.A[:, 0], expected, rtol=1e-7, atol=0)

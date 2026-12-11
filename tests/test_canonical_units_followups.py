import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

import numpy as np
from types import SimpleNamespace

from core.ownSetting.units import ureg
from core.models_py import linmodels, nolinmodels
from core.scenarios.engines import simulation_manager as sim_lin
from core.scenarios.engines import simulation_manager_nl as sim_nl
from core.scenarios.input_compiler import compile_from_events
from core.scenarios.input_options import InputOptions
from core.scenarios.dose_events import ev

mg = ureg.mg
g = ureg.g
h = ureg.h
day = ureg.day
L = ureg.L


def test_linear_manager_propagates_spec_a_out_unit_without_state_jumps():
    params = SimpleNamespace(t_unit=h)
    model = linmodels.LinModel(
        name='lin',
        params=params,
        builder=lambda p: linmodels.LinMatrices(
            K=np.array([[0.0]], dtype=float),
            B=np.array([[1.0]], dtype=float),
            meta={'A_unit': mg, 'u_unit': mg / h, 't_unit': h},
        ),
    )
    mgr = sim_lin.SimulationManager(model)
    spec = sim_lin.SimSpec(
        t=np.array([0.0, 1.0]) * h,
        A0=np.array([1.0]) * g,
        A_out_unit=mg,
        u=np.array([100.0]) * (mg / h),
        method='odeint',
    )
    res = mgr.run_one({}, spec)
    assert res.A.units == mg
    np.testing.assert_allclose(res.A.magnitude, np.array([[1000.0], [1100.0]]), rtol=1e-8, atol=1e-10)


def test_nonlinear_manager_run_one_and_alias_a_unit_map_to_a_out_unit():
    def rhs_user(A, t, u):
        return u

    model = nolinmodels.NonLinModel(
        name='nl',
        params=SimpleNamespace(),
        builder=lambda p: (rhs_user, {'A_unit': mg, 't_unit': h}),
    )
    mgr = sim_nl.SimulationManagerNL(model)
    spec = sim_nl.SimSpecNL(
        t=np.array([0.0, 1.0]) * h,
        A0=np.array([1.0]) * g,
        u=np.array([100.0]) * (mg / h),
    )
    res = mgr.run_one(spec, sim_nl.SimJobNL(overrides={}), A_unit=g)
    assert res.A.units == g
    np.testing.assert_allclose(res.A.magnitude, np.array([[1.0], [1.1]]), rtol=1e-8, atol=1e-10)


def test_compile_from_events_converts_event_units_to_requested_canonical_units():
    events = [
        ev(time=1.0, amt=1.0, cmt=1, time_unit='day', amt_unit='gram'),
        ev(time=2.0, rate=2.0, tinf=12.0, cmt=1, time_unit='hour', rate_unit='gram/day'),
    ]
    ci = compile_from_events(
        events,
        options=InputOptions(bolus_mode='state_jump'),
        m=1,
        n_state=1,
        t_unit=h,
        u_unit=mg / h,
        A_unit=mg,
    )

    assert ci.state_jumps
    t_jump, dv = ci.state_jumps[0]
    assert t_jump == 24.0
    np.testing.assert_allclose(dv, np.array([1000.0]), rtol=1e-12, atol=1e-12)

    assert ci.pw_times is not None and ci.pw_values is not None
    np.testing.assert_allclose(ci.pw_times, np.array([2.0, 14.0]), rtol=1e-12, atol=1e-12)
    expected_rate = (2.0 * g / day).to(mg / h).magnitude
    np.testing.assert_allclose(ci.pw_values[:, 0], np.array([expected_rate, 0.0]), rtol=1e-12, atol=1e-12)


@pytest.mark.parametrize(
    ('event_time_unit', 'bolus_dt', 'hours_per_event_unit'),
    [
        pytest.param('h', 0.1, 1.0, id='hours'),
        pytest.param('min', 6.0, 1 / 60, id='minutes'),
        pytest.param('s', 360.0, 1 / 3600, id='seconds'),
        pytest.param('day', 1 / 240, 24.0, id='days'),
    ],
)
@pytest.mark.parametrize(
    ('model_time_unit', 'hours_per_model_unit', 'start_h'),
    [
        pytest.param(h, 1.0, 0.0, id='hour_model'),
        pytest.param(day, 24.0, 12.0, id='day_model'),
    ],
)
def test_short_infusion_preserves_physical_dose(
    event_time_unit, bolus_dt, hours_per_event_unit, model_time_unit, hours_per_model_unit, start_h,
):
    event = ev(
        time=start_h / hours_per_event_unit,
        amt=60.0,
        cmt=2,
        bolus_dt=bolus_dt,
        time_unit=event_time_unit,
        amt_unit='mg',
    )
    ci = compile_from_events(
        [event],
        options=InputOptions(bolus_mode='short_infusion'),
        m=2,
        n_state=2,
        t_unit=model_time_unit,
        u_unit=mg / model_time_unit,
        canonical_A_unit=mg,
    )

    assert ci.state_jumps == ()
    assert ci.pw_times is not None and ci.pw_values is not None
    np.testing.assert_array_equal(ci.u_change_times, ci.pw_times)
    knots_h = ci.pw_times * hours_per_model_unit
    rates_mg_h = ci.pw_values / hours_per_model_unit
    np.testing.assert_allclose(rates_mg_h, [[0.0, 600.0], [0.0, 0.0]], rtol=1e-12, atol=0)
    width_h = knots_h[1] - knots_h[0]
    amount_mg = rates_mg_h[0, 1] * width_h
    np.testing.assert_allclose(
        knots_h, [start_h, start_h + 0.1], rtol=0, atol=1e-12,
        err_msg=f'Integrated amount: {amount_mg:.12g} mg',
    )
    assert width_h == pytest.approx(0.1, rel=0, abs=1e-12)
    assert amount_mg == pytest.approx(60.0, rel=0, abs=1e-8)


@pytest.mark.parametrize(('event_time_unit', 'units_per_hour'), [('h', 1.0), ('min', 60.0)])
@pytest.mark.parametrize(
    ('tag', 'event_dt_h', 'expected_dt_h'),
    [
        pytest.param('loading', 0.1, 0.1, id='event'),
        pytest.param('loading', None, 0.2, id='tag'),
        pytest.param('unlisted', None, 0.3, id='default'),
    ],
)
def test_short_infusion_keeps_duration_precedence(
    event_time_unit, units_per_hour, tag, event_dt_h, expected_dt_h,
):
    event = ev(
        time=0.0,
        amt=60.0,
        tag=tag,
        bolus_dt=None if event_dt_h is None else event_dt_h * units_per_hour,
        time_unit=event_time_unit,
        amt_unit='mg',
    )
    ci = compile_from_events(
        [event],
        options=InputOptions(
            bolus_mode='short_infusion',
            default_bolus_dt=0.3 * units_per_hour,
            bolus_dt_by_tag={'loading': 0.2 * units_per_hour},
        ),
        m=1,
        n_state=1,
        t_unit=h,
        canonical_A_unit=mg,
    )

    np.testing.assert_allclose(ci.pw_times, [0.0, expected_dt_h], rtol=0, atol=1e-12)
    np.testing.assert_allclose(ci.pw_values, [[60.0 / expected_dt_h], [0.0]], rtol=1e-12, atol=0)


def test_short_infusion_keeps_unitless_duration():
    ci = compile_from_events(
        [ev(time=3.0, amt=60.0)],
        options=InputOptions(bolus_mode='short_infusion', default_bolus_dt=0.25),
        m=1,
        n_state=1,
    )

    np.testing.assert_array_equal(ci.pw_times, [3.0, 3.25])
    np.testing.assert_array_equal(ci.pw_values, [[240.0], [0.0]])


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


import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

import numpy as np

from core.scenarios.dose_events import bolus
from core.scenarios.input_options import InputOptions
from core.scenarios.input_compiler import compile_from_events

from core.models_py.linmodels import LinModel, LinMatrices
from core.scenarios.engines.simulation_manager import SimulationManager, SimSpec, SimJob


def _builder_simple(params):
    k = float(params['k'])
    K = np.array([[-k]], dtype=float)
    B = np.array([[0.0]], dtype=float)  # no continuous input
    return LinMatrices(K=K, B=B, meta={'t_unit': 1.0, 'A_unit': 1.0})


def test_compile_bolus_as_state_jump():
    events = [bolus(time=0.0, amt=10.0, cmt=1)]
    opts = InputOptions(bolus_mode='state_jump')
    ci = compile_from_events(events, options=opts, m=1, n_state=1)
    assert ci.pw_times is None
    assert len(ci.state_jumps) == 1
    t, dv = ci.state_jumps[0]
    assert t == 0.0
    assert np.allclose(dv, np.array([10.0]))


def test_linear_manager_applies_state_jump_post_convention():
    model = LinModel(name='one', params={'k': 1.0}, builder=_builder_simple, state_names=('A',), input_names=('u',))
    with SimulationManager(model, backend='serial', cache_zoh=True, verbose=0) as mgr:
        events = [bolus(time=0.0, amt=10.0, cmt=1)]
        opts = InputOptions(bolus_mode='state_jump')
        ci = compile_from_events(events, options=opts, m=1, n_state=1)

        # u(t)=0
        u0 = lambda t: 0.0
        t = np.array([0.0, 1.0, 2.0], dtype=float)
        spec = SimSpec(t=t, A0=np.array([0.0]), u=u0, method='odeint', state_jumps=list(ci.state_jumps))
        res = mgr.run_one({}, spec, tag='test', return_params=False)

    # At t=0, state is post-jump (10)
    assert np.allclose(res.A[0, 0], 10.0)
    # Exponential decay with k=1
    assert np.allclose(res.A[1, 0], 10.0 * np.exp(-1.0), rtol=1e-5, atol=1e-8)
    assert np.allclose(res.A[2, 0], 10.0 * np.exp(-2.0), rtol=1e-5, atol=1e-8)


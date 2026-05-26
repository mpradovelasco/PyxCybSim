import numpy as np
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

from core.ownSetting.units import (
    input_to_float_array_in_unit,
    resolve_input_rate_unit,
    ureg,
)
from core.models_py.linmodels import LinMatrices, LinModel, normalize_u
from core.models_py.nolinmodels import make_rhs
from core.scenarios.dose_events import DoseEvent
from core.scenarios.grouping import grouping_by_regimen_for_runner
from core.scenarios.input_compiler import (
    compile_from_events,
    compile_from_function,
    compile_inputs,
)
from core.scenarios.input_options import InputOptions
from core.scenarios.sweeps import Case
from core.scenarios.engines.simulation_manager_nl import SimSpecNL


# -----------------------------------------------------------------------------
# Small helpers
# -----------------------------------------------------------------------------


def _q(value, unit):
    return value * unit


# -----------------------------------------------------------------------------
# units.py
# -----------------------------------------------------------------------------


def test_resolve_input_rate_unit_prefers_explicit_canonical_u_unit():
    unit = resolve_input_rate_unit(
        canonical_u_unit=ureg.milligram / ureg.hour,
        A_unit=ureg.milligram,
        t_unit=ureg.day,
    )
    assert str(unit) == str(ureg.milligram / ureg.hour)



def test_resolve_input_rate_unit_derives_from_A_over_t_when_u_unit_missing():
    unit = resolve_input_rate_unit(
        A_unit=ureg.milligram,
        t_unit=ureg.day,
    )
    assert str(unit) == str(ureg.milligram / ureg.day)



def test_input_to_float_array_in_unit_converts_quantity_vector():
    arr = input_to_float_array_in_unit(
        np.array([1.0, 2.0]) * (ureg.milligram / ureg.hour),
        ureg.milligram / ureg.day,
        name="u",
    )
    np.testing.assert_allclose(arr, [24.0, 48.0])



def test_input_to_float_array_in_unit_rejects_quantity_without_target_unit():
    with pytest.raises(ValueError, match="canonical target unit"):
        input_to_float_array_in_unit(_q(1.0, ureg.milligram / ureg.hour), None, name="u")


# -----------------------------------------------------------------------------
# linmodels.normalize_u
# -----------------------------------------------------------------------------


def test_normalize_u_constant_quantity_uses_explicit_u_unit():
    u_fun = normalize_u(
        _q(2.0, ureg.milligram / ureg.hour),
        m=1,
        u_unit=ureg.milligram / ureg.day,
    )
    out = u_fun(0.0)
    np.testing.assert_allclose(out, [48.0])



def test_normalize_u_constant_quantity_falls_back_to_A_over_t():
    u_fun = normalize_u(
        _q(2.0, ureg.milligram / ureg.hour),
        m=1,
        A_unit=ureg.milligram,
        t_unit=ureg.day,
    )
    out = u_fun(0.0)
    np.testing.assert_allclose(out, [48.0])



def test_normalize_u_callable_quantity_falls_back_to_A_over_t():
    u_fun = normalize_u(
        lambda t: _q(1.0 + t, ureg.milligram / ureg.hour),
        m=1,
        A_unit=ureg.milligram,
        t_unit=ureg.day,
    )
    np.testing.assert_allclose(u_fun(0.0), [24.0])
    np.testing.assert_allclose(u_fun(2.0), [72.0])


# -----------------------------------------------------------------------------
# nolinmodels.make_rhs
# -----------------------------------------------------------------------------


def test_make_rhs_converts_quantity_input_with_fallback_A_over_t():
    K = np.array([[-1.0]])
    B = np.array([[1.0]])
    rhs = make_rhs(
        K=K,
        B=B,
        u=_q(2.0, ureg.milligram / ureg.hour),
        A_unit=ureg.milligram,
        t_unit=ureg.day,
    )
    # dA/dt = -A + u ; with A=10 mg and u=48 mg/day in canonical units.
    out = rhs(np.array([10.0]), 0.0)
    np.testing.assert_allclose(out, [38.0])



def test_make_rhs_callable_quantity_is_converted_before_rhs_user_receives_it():
    seen = {}

    def rhs_user(A, t, u):
        seen["u"] = np.array(u, copy=True)
        return np.zeros_like(A)

    rhs = make_rhs(
        u=lambda t: _q(3.0, ureg.milligram / ureg.hour),
        rhs_user=rhs_user,
        additive=False,
        m_expected=1,
        A_unit=ureg.milligram,
        t_unit=ureg.day,
    )
    rhs(np.array([0.0]), 0.0)
    np.testing.assert_allclose(seen["u"], [72.0])


# -----------------------------------------------------------------------------
# input_compiler.py
# -----------------------------------------------------------------------------


def test_compile_from_function_converts_quantity_callable_with_fallback_A_over_t():
    ci = compile_from_function(
        lambda t: _q(1.0 + t, ureg.milligram / ureg.hour),
        grid=[0.0, 0.5, 1.0],
        m=1,
        t_unit=ureg.day,
        canonical_A_unit=ureg.milligram,
    )
    assert ci.pw_times is not None
    assert ci.pw_values is not None
    np.testing.assert_allclose(ci.pw_times, [0.0, 0.5, 1.0])
    np.testing.assert_allclose(ci.pw_values.ravel(), [24.0, 36.0, 48.0])
    assert str(ci.meta["u_unit"]) == str(ureg.milligram / ureg.day)



def test_compile_from_events_infusion_uses_derived_input_unit_when_u_unit_missing():
    events = [
        DoseEvent(
            time=0.0,
            cmt=1,
            rate=1.0,
            tinf=6.0,
            amt=6.0,
            time_unit="hour",
            rate_unit="milligram / hour",
            amt_unit="milligram",
        )
    ]
    ci = compile_from_events(
        events,
        options=InputOptions(bolus_mode="short_infusion"),
        m=1,
        n_state=1,
        t_unit=ureg.day,
        canonical_A_unit=ureg.milligram,
    )
    assert ci.pw_times is not None
    assert ci.pw_values is not None
    # 1 mg/h = 24 mg/day ; duration 6 h = 0.25 day.
    np.testing.assert_allclose(ci.pw_times, [0.0, 0.25])
    np.testing.assert_allclose(ci.pw_values[:, 0], [24.0, 0.0])



def test_compile_from_events_state_jump_converts_bolus_amount_to_canonical_A_unit():
    events = [
        DoseEvent(
            time=0.0,
            cmt=1,
            amt=1.0,
            time_unit="day",
            amt_unit="gram",
        )
    ]
    ci = compile_from_events(
        events,
        options=InputOptions(bolus_mode="state_jump"),
        m=1,
        n_state=1,
        t_unit=ureg.day,
        canonical_A_unit=ureg.milligram,
    )
    assert len(ci.state_jumps) == 1
    tj, dv = ci.state_jumps[0]
    assert tj == pytest.approx(0.0)
    np.testing.assert_allclose(dv, [1000.0])



def test_compile_inputs_merges_function_and_events_in_same_canonical_input_space():
    ci = compile_inputs(
        u=lambda t: _q(1.0, ureg.milligram / ureg.hour),
        grid=[0.0, 0.5, 1.0],
        events=[
            DoseEvent(
                time=0.5,
                cmt=1,
                rate=2.0,
                tinf=12.0,
                amt=24.0,
                time_unit="hour",
                rate_unit="milligram / hour",
                amt_unit="milligram",
            )
        ],
        options=InputOptions(bolus_mode="short_infusion"),
        m=1,
        n_state=1,
        t_unit=ureg.day,
        canonical_A_unit=ureg.milligram,
    )
    assert ci.pw_times is not None
    assert ci.pw_values is not None
    # Base: 24 mg/day everywhere. Event: from 0.5 h = 1/48 day to 12.5 h = 25/48 day, +48 mg/day.
    # Union grid is event knots and sampling grid.
    times = ci.pw_times
    vals = ci.pw_values[:, 0]
    idx_before = np.where(np.isclose(times, 0.0))[0][0]
    idx_during = np.where(np.isclose(times, 0.5 / 24.0))[0][0]
    idx_after = np.where(np.isclose(times, 12.5 / 24.0))[0][0]
    assert vals[idx_before] == pytest.approx(24.0)
    assert vals[idx_during] == pytest.approx(72.0)
    assert vals[idx_after] == pytest.approx(24.0)


# -----------------------------------------------------------------------------
# grouping.py: runner-aware regimen grouping must preserve unit conversions
# -----------------------------------------------------------------------------


def _dummy_nl_builder(params):
    def rhs_user(A, t, u):
        return -A + u

    return rhs_user, {"t_unit": ureg.day, "A_unit": ureg.milligram}


class _DummyNLMgr:
    def __init__(self):
        self.model = type("DummyModel", (), {"u_dim": 1, "input_names": ("u",)})()



def test_grouping_by_regimen_for_runner_nl_compiles_base_u_with_unit_conversion():
    mgr = _DummyNLMgr()
    case = Case(overrides={}, meta={"dose_events": [], "dose_input_options": None})
    spec = SimSpecNL(
        t=np.array([0.0, 1.0]) * ureg.day,
        A0=np.array([0.0]) * ureg.milligram,
        u=lambda t: _q(2.0, ureg.milligram / ureg.hour),
        method="odeint",
    )

    policy = grouping_by_regimen_for_runner(
        engine_kind="nl",
        mgr=mgr,
        cases=[case],
        sim_spec=spec,
    )
    key = policy.group_key(case)
    spec2 = policy.group_spec_builder(key, spec)

    out = spec2.u(0.0)
    np.testing.assert_allclose(np.asarray(out).reshape(-1), [48.0])


# -----------------------------------------------------------------------------
# Optional smoke test for direct simulation path (linear)
# -----------------------------------------------------------------------------


def _lin_builder(_params):
    return LinMatrices(
        K=np.array([[-1.0]]),
        B=np.array([[1.0]]),
        meta={"t_unit": ureg.day, "A_unit": ureg.milligram},
    )



def test_linear_direct_simulation_smoke_with_quantity_input_fallback_A_over_t():
    model = LinModel(name="lin1", params=object(), builder=_lin_builder)
    sys = model.build()
    t = np.array([0.0, 1.0]) * ureg.day
    A0 = np.array([0.0]) * ureg.milligram
    u = lambda tt: _q(1.0, ureg.milligram / ureg.hour)
    t_out, A_out = sys.simulate(method="odeint", t=t, A0=A0, u=u)
    assert hasattr(A_out, "to")
    assert str(A_out.units) == str(ureg.milligram)
    # Exact solution of dA/dt = -A + 24 with A(0)=0 over one day.
    expected = 24.0 * (1.0 - np.exp(-1.0))
    np.testing.assert_allclose(A_out.to(ureg.milligram).magnitude[-1, 0], expected, rtol=1e-6)


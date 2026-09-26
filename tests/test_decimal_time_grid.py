"""Decimal-grid sampling and post-jump semantics against scalar exact solutions."""
from dataclasses import dataclass

import numpy as np
import pytest

from core.models_py.linmodels import LinMatrices, LinModel, simulate_zoh_hybrid
from core.models_py.hybridmodels import HybridLinNLModel
from core.ownSetting.units import ureg
from core.scenarios.engines.simulation_manager import SimJob, SimSpec, SimulationManager
from core.scenarios.engines.simulation_manager_split import SimJobSplit, SplitSpec, SimulationManagerSplit

pytestmark = [pytest.mark.sandbox, pytest.mark.integration]


@dataclass(frozen=True)
class Params:
    rate: float = 0.7


def matrices(p):
    return LinMatrices(K=np.array([[-p.rate]]), B=np.ones((1, 1)),
                       meta=dict(t_unit=ureg.day, A_unit=ureg.mg, u_unit=ureg.mg / ureg.day))


def zero_nonlinear(a, t, u):
    return np.zeros_like(a)


def hybrid(p):
    return matrices(p), zero_nonlinear


def run(route, t, dt, jumps=None, policy="uniform", rate=0.7, backend="serial"):
    p = Params(rate)
    kwargs = dict(t=t, A0=np.array([2.0]), u=0.0, method="zoh", dt=dt, state_jumps=jumps,
                  zoh_policy=policy, dt_base=0.05)
    if route == "direct":
        model = LinModel(name="decimal", params=p, builder=matrices)
        if policy == "uniform":
            _, a = model.build().simulate(t=t, A0=kwargs["A0"], u=0.0,
                                         method="zoh", dt=dt)
        else:
            _, a = simulate_zoh_hybrid(model.build().mats, t=t, A0=kwargs["A0"],
                                       u=0.0, dt_base=0.05)
    elif route == "linear":
        model = LinModel(name="decimal", params=p, builder=matrices)
        with SimulationManager(model, backend=backend, n_workers=1) as mgr:
            a = mgr.run_one(SimSpec(**kwargs)).A
    else:
        model = HybridLinNLModel(name="decimal", params=p, builder=hybrid)
        with SimulationManagerSplit(model, backend=backend, n_workers=1) as mgr:
            a = mgr.run_one(SplitSpec(**kwargs)).A
    return np.asarray(getattr(a, "magnitude", a))[:, 0]


@pytest.mark.parametrize("route", ["direct", "linear", "split"])
@pytest.mark.parametrize("step", [0.1, 0.05, 0.2])
@pytest.mark.parametrize("implicit", [False, True])
def test_decimal_control(route, step, implicit):
    t = np.arange(round(2.4 / step) + 1) * step
    actual = run(route, t, None if implicit else step)
    np.testing.assert_allclose(actual, 2 * np.exp(-0.7 * t), rtol=0, atol=2e-12)


@pytest.mark.parametrize("route", ["linear", "split"])
@pytest.mark.parametrize("step,jump", [(0.1, 0.3), (0.05, 0.6), (0.1, 1.1), (0.1, 2.1), (0.2, 0.6)])
@pytest.mark.parametrize("implicit", [False, True])
@pytest.mark.parametrize("units", ["float", "day", "hour"])
def test_decimal_jump_matrix(route, step, jump, implicit, units):
    count = round(2.4 / step)
    outputs = []
    for t in (np.arange(count + 1) * step, np.linspace(0.0, 2.4, count + 1)):
        original = t.copy()
        tj, dt = jump, step
        supplied = t
        if units != "float":
            unit = getattr(ureg, units)
            supplied = (t * ureg.day).to(unit)
            tj = (jump * ureg.day).to(unit)
            dt = (step * ureg.day).to(unit)
        actual = run(route, supplied, None if implicit else dt, [(tj, np.array([3.0]))])
        j = round(jump / step)
        expected = 2 * np.exp(-0.7 * t)
        expected[j:] += 3 * np.exp(-0.7 * (t[j:] - jump))
        np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-12)
        np.testing.assert_array_equal(t, original)
        assert actual[j] - 2 * np.exp(-0.7 * t[j]) == pytest.approx(3.0, abs=2e-12)
        outputs.append(actual)
    np.testing.assert_allclose(*outputs, rtol=0, atol=2e-12)


@pytest.mark.parametrize("route", ["linear", "split"])
def test_decimal_final_jump(route):
    t = np.arange(4) * 0.1
    actual = run(route, t, 0.1, [(0.3, np.array([3.0]))])
    expected = 2 * np.exp(-0.7 * t)
    expected[-1] += 3
    np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-12)


@pytest.mark.parametrize("route", ["linear", "split"])
@pytest.mark.parametrize("offset", [0.05, 4e-13])
@pytest.mark.parametrize("policy", ["uniform", "hybrid", "exact_pwconst"])
def test_off_grid_jump_is_not_reported_early(route, offset, policy):
    # Zero dynamics make this independent of the existing off-grid ZOH sampling policy.
    t = np.array([0.0, 0.3, 0.6])
    actual = run(route, t, 0.05, [(0.3 + offset, np.array([3.0]))], rate=0.0, policy=policy)
    np.testing.assert_array_equal(actual, [2.0, 2.0, 5.0])


@pytest.mark.parametrize("route", ["direct", "linear", "split"])
def test_native_hybrid_control(route):
    t = np.arange(25) * 0.1
    np.testing.assert_allclose(run(route, t, None, policy="hybrid"),
                               2 * np.exp(-0.7 * t), rtol=0, atol=2e-12)


@pytest.mark.parametrize("route", ["linear", "split"])
@pytest.mark.parametrize("policy", ["uniform", "hybrid", "exact_pwconst"])
def test_separate_close_jumps_have_separate_reporting_samples(route, policy):
    t = np.array([0.0, 0.3, 0.3 + 4e-13, 0.6])
    jumps = [(t[1], np.array([3.0])), (t[2], np.array([7.0]))]
    # An explicit step avoids deriving an impractically tiny step from this grid.
    actual = run(route, t, 0.1, jumps, rate=0, policy=policy)
    np.testing.assert_array_equal(actual, [2, 5, 12, 12])


@pytest.mark.parametrize("route", ["linear", "split"])
@pytest.mark.parametrize("policy", ["uniform", "hybrid", "exact_pwconst"])
@pytest.mark.parametrize("jump", [0.0, 0.3, 0.35, 0.6])
def test_segment_boundaries_and_off_grid_propagation(route, policy, jump):
    t = np.arange(7) * 0.1
    actual = run(route, t, 0.05, [(jump, np.array([3.0]))], policy=policy)
    expected = 2 * np.exp(-0.7 * t)
    post = np.arange(7) >= int(np.ceil(jump * 10))
    expected[post] += 3 * np.exp(-0.7 * (t[post] - jump))
    np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-12)


@pytest.mark.parametrize("route", ["linear", "split"])
@pytest.mark.parametrize("origin", [-2.0, 0.0, 1e6])
def test_offset_origin_and_duplicate_events(route, origin):
    t = origin + np.arange(25) * 0.1
    jump = origin + 0.3
    actual = run(route, t, 0.05, [(jump, np.array([1.])), (jump, np.array([2.]))])
    expected = 2 * np.exp(-0.7 * (t - origin))
    expected[3:] += 3 * np.exp(-0.7 * (t[3:] - jump))
    # Subtraction of large absolute origins loses precision in elapsed times.
    np.testing.assert_allclose(actual, expected, rtol=0, atol=3e-9 if origin == 1e6 else 2e-12)


@pytest.mark.parametrize("route", ["linear", "split"])
@pytest.mark.parametrize("jump", [0.125, 0.5, 0.1])
def test_equivalent_event_units(route, jump):
    t = np.arange(81) * 0.025 * ureg.day
    a = run(route, t, 0.025 * ureg.day, [(jump * ureg.day, np.array([3.]))])
    b = run(route, t.to(ureg.hour), 0.6 * ureg.hour,
            [(jump * 24 * ureg.hour, np.array([3.]))])
    np.testing.assert_allclose(a, b, rtol=0, atol=2e-12)


def test_float_evidence():
    grid = np.arange(25) * 0.1
    step = np.min(np.diff(grid))
    converted = (2.4 * ureg.hour).to(ureg.day).magnitude
    for name, value in [("literal", 0.3), ("grid[3]", grid[3]),
                        ("implicit dt", step), ("0.1 day", 0.1), ("2.4 hour in days", converted)]:
        print(name, repr(float(value)), float(value).hex())
    assert grid[3] != 0.3
    assert converted != 0.1


@pytest.mark.parametrize("route", ["linear", "split"])
def test_decimal_parallel_determinism(route):
    if route == "linear":
        model = LinModel(name="decimal-parallel", params=Params(), builder=matrices)
        manager, spec_type, job_type = SimulationManager, SimSpec, SimJob
    else:
        model = HybridLinNLModel(name="decimal-parallel", params=Params(), builder=hybrid)
        manager, spec_type, job_type = SimulationManagerSplit, SplitSpec, SimJobSplit
    spec = spec_type(t=np.arange(25) * 0.1, A0=np.array([2.]), u=0., method="zoh",
                     state_jumps=[(0.3, np.array([3.]))])
    jobs = [job_type(overrides={"rate": rate}) for rate in (0.5, 0.7)]
    results = []
    for backend in ("serial", "joblib"):
        with manager(model, backend=backend, n_workers=2) as mgr:
            results.append(mgr.run(jobs, spec))
    for serial, parallel in zip(*results):
        # Joblib deserialization may use a separate Pint registry.
        assert str(serial.A.units) == str(parallel.A.units)
        np.testing.assert_array_equal(serial.A.magnitude, parallel.A.magnitude)


@pytest.mark.parametrize("scale", [1e-9, 1., 24., 86400.])
def test_event_matching_scale_and_adjacent_nodes(scale):
    from core.models_py._time_grid import _matching_time_indices

    grid = np.array([0., 0.3, 0.3 + 4e-13, 0.6]) * scale
    np.testing.assert_array_equal(_matching_time_indices(grid, grid.copy()), np.arange(4))
    assert _matching_time_indices(grid, np.array([(0.3 + 2e-13) * scale]))[0] == -1
    # Near zero uses the grid's scale, with no unit-dependent absolute epsilon.
    assert _matching_time_indices(grid, np.array([4e-13 * scale]))[0] == -1


@pytest.mark.parametrize("route", ["linear", "split"])
@pytest.mark.parametrize("policy", ["uniform", "hybrid", "exact_pwconst"])
def test_close_event_physical_propagation(route, policy):
    t = np.array([0., 0.3, 0.3 + 4e-13, 0.6])
    jumps = [(t[1], np.array([3.])), (t[2], np.array([7.]))]
    actual = run(route, t, 0.1, jumps, rate=1e12, policy=policy)
    expected = [2., 3., 3 * np.exp(-1e12 * (t[2] - t[1])) + 7, 0.]
    np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-12)


@pytest.mark.parametrize("route", ["linear", "split"])
def test_multiple_events_with_equivalent_unit_expressions(route):
    t = np.arange(13) * 0.05
    jumps = [(0.1 * ureg.day, np.array([1.])), (2.4 * ureg.hour, np.array([2.]))]
    actual = run(route, t, 0.05, jumps)
    expected = 2 * np.exp(-0.7 * t)
    expected[2:] += 3 * np.exp(-0.7 * (t[2:] - 0.1))
    np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-12)


@pytest.mark.parametrize("jump", [0.3, 0.35, 0.6])
@pytest.mark.filterwarnings("error::scipy.integrate.ODEintWarning")
def test_linear_odeint_segment_boundaries(jump):
    t = np.arange(7) * 0.1
    model = LinModel(name="decimal-odeint", params=Params(), builder=matrices)
    spec = SimSpec(t=t * ureg.day, A0=np.array([2.]), u=0., method="odeint",
                   state_jumps=[(jump * ureg.day, np.array([3.]))],
                   odeint_kwargs=dict(rtol=1e-11, atol=1e-12))
    with SimulationManager(model) as mgr:
        actual = mgr.run_one(spec).A.magnitude[:, 0]
    expected = 2 * np.exp(-0.7 * t)
    post = np.arange(7) >= int(np.ceil(jump * 10))
    expected[post] += 3 * np.exp(-0.7 * (t[post] - jump))
    np.testing.assert_allclose(actual, expected, rtol=0, atol=3e-10)

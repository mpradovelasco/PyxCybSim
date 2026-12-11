"""M1 independent oracles (M0.F T05-T08/T18, tolerance categories A-E).

A: rational, well-conditioned matrix cases, rtol=1e-10/atol=1e-12 after
restoring output scale. B: quadrature <=1e-10 and refined ODE <=2e-8, with
analytic finite-tail bounds. C: explicit endpoint trapezoids or interpolation
antiderivatives; smooth convolution grid error is separately bounded/refined.
D/E: exact exponential tail areas and independently centered log regression.
"""
from inspect import signature

import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp

from core.metrics import ltimetrics as lm
from core.metrics import moments as mm
from core.ownSetting.units import ureg

pytestmark = pytest.mark.sandbox


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=1e-10, atol=1e-12)


def test_public_surface_and_internal_helpers():
    import core.api as api
    import core.metrics as metrics
    for name, module in (("MRT_system_matrix", lm), ("MRT_observable_matrix", lm),
                         ("MRT_partition_matrix", lm), ("MRT_moments", mm)):
        assert getattr(api, name) is getattr(metrics, name) is getattr(module, name)
        assert name in api.__all__ and name in metrics.__all__
    for name in ("_input_mean", "_region_residence_balance", "_profile_moment_pair",
                 "_legacy_dynamic_moments"):
        assert not hasattr(api, name) and not hasattr(metrics, name)
    assert str(signature(lm.MRT_system_matrix)) == "(K, B, *, u=None, j=1, eps=1e-12)"
    assert str(signature(lm.MRT_observable_matrix)) == (
        "(K, B, V1=None, *, C=None, central_idx=None, u=None, j=1, eps=1e-12)")
    assert str(signature(lm.MRT_partition_matrix)) == "(K, B, regions, *, u=None, j=1, eps=1e-12)"
    assert str(signature(mm.MRT_moments)) == (
        "(t, c, *, method='luld', tail=True, tail_method='fraction', tail_fraction=0.75, "
        "tail_fraction_grid=None, min_tail_points=3, max_auc_extrap_fraction=None, "
        "max_aumc_extrap_fraction=None, input_mrt=None, assume_lti=False, return_info=False)")


@pytest.mark.parametrize("scale", [1e-14, 1.0, 1e14])
def test_scalar_and_diagonal_amount_observable_distinction(scale):
    close(lm.MRT_system_matrix([[-0.25]], [scale]), 4)
    # A=(e^-t,e^-2t): amount area=3/2, input amount=2.
    k, b = np.diag([-1., -2.]), scale * np.ones(2)
    close(lm.MRT_system_matrix(k, b), 3/4)
    close(lm.MRT_observable_matrix(k, b, C=[1., 0.]), 1.)
    close(lm.MRT_observable_matrix(k, b, C=[0., 1.]), 1/2)
    close(lm.MRT_observable_matrix(k, b, C=[1., 1.]), 5/6)
    # Loss row (1,2): H0=2, H1=3/2, equality with amount residence.
    close(lm.MRT_observable_matrix(k, b, C=[1., 2.]), 3/4)


@pytest.mark.parametrize("j", [1, 2])
@pytest.mark.parametrize("c", [[.1, 0.], [0., .2], [.1, .2]])
@pytest.mark.parametrize("scale", [1e-14, 1., 1e14])
def test_two_state_exponential_oracle_and_input_direction(j, c, scale):
    k = np.array([[-2., 1.], [1., -2.]])
    # For entry 1: A1=(e^-t+e^-3t)/2, A2=(e^-t-e^-3t)/2;
    # exchange states for entry 2. Total amount=e^-t, independent of entry.
    c1, c2 = c if j == 1 else c[::-1]
    expected = ((c1+c2)/2 + (c1-c2)/18) / ((c1+c2)/2 + (c1-c2)/6)
    close(lm.MRT_system_matrix(k, scale*np.eye(2), j=j), 1.)
    close(lm.MRT_observable_matrix(k, np.eye(2), C=scale*np.array(c), j=j), expected)
    close(lm.MRT_observable_matrix(k, scale*np.eye(2), C=c, j=j), expected)
    u = np.eye(2)[:, j-1] * 7
    close(lm.MRT_observable_matrix(k, np.eye(2), C=c, u=u, j=None), expected)


def test_combined_channels_keep_l2_impulse_scale():
    # d=diag(2,3)*(3,4)/5=(1.2,2.4); direct exponential integrals.
    k, b = np.diag([-1., -2.]), np.diag([2., 3.])
    result = lm.MRT_partition_matrix(k, b, [[1], [2]], u=[3., 4.], j=None)
    close(result["entry_amount"], [1.2, 2.4])
    close(result["amount_area"], [1.2, 1.2])
    close(result["mrt_system"], 2/3)
    close(lm.MRT_observable_matrix(k, b, C=[1., 1.], u=[3., 4.], j=None), 3/4)
    with pytest.raises(ValueError, match="exactly one"):
        lm.MRT_system_matrix(k, b, u=[1., 0.])


def test_matrix_time_units_and_central_equivalence():
    k, b = np.array([[-2., 1.], [1., -2.]]), np.eye(2)
    close(lm.MRT_system_matrix(k/ureg.hour, b), 1.)
    close(lm.MRT_system_matrix((k/ureg.hour).to(1/ureg.minute), b)/60, 1.)
    close(lm.MRT_observable_matrix(k, b, 10*ureg.L, j=2), 4/3)
    close(lm.MRT_observable_matrix(k/60, b, C=[.1, 0.], j=2)/60, 4/3)


@pytest.mark.parametrize("k,b", [([[0.]], [1.]), ([[1.]], [1.]),
    ([[-1., 2.], [2., -1.]], [1., 0.]),  # synthesis, unstable
    ([[-2., -1.], [0., -2.]], [1., 0.]),  # signed transfer
    ([[-1., 0.], [2., -3.]], [1., 0.]),  # stable synthesis
    ([[-1.]], [-1.]), ([[-1.]], [0.]), ([[-1.]], [np.nan]),
    ([[np.nan]], [1.]), ([[np.inf]], [1.])])
def test_invalid_physical_matrix_domains(k, b):
    for fn, kwargs in ((lm.MRT_system_matrix, {}),
                       (lm.MRT_observable_matrix, {"V1": 1}),
                       (lm.MRT_partition_matrix, {"regions": [list(range(1, len(k)+1))]})):
        with pytest.raises(ValueError):
            fn(k, b, **kwargs)


@pytest.mark.parametrize("kwargs", [{"C": [0, 0]}, {"C": [-1, 1]},
    {"C": [[1], [0]]}, {"C": [1, 0], "V1": 1},
    {"C": [1, 0], "central_idx": 1}, {"C": [0, 1]},
    {"C": np.array([1, 0])/ureg.L}, {}])
def test_observable_selection_and_undefined_exposure(kwargs):
    with pytest.raises(ValueError):
        lm.MRT_observable_matrix(np.diag([-1., -2.]), [1., 0.], **kwargs)


@pytest.mark.parametrize("entry", [1, 2])
@pytest.mark.parametrize("scale", [1e-14, 1., 1e14])
def test_jump_chain_visits_holding_times_recirculation(entry, scale):
    # r1=4, r2=5; p=3/4, q=4/5; pq=3/5. Geometric visit series,
    # multiplied by independent exponential holding means 1/4 and 1/5.
    p, q = 3/4, 4/5
    visits = np.array([1., p] if entry == 1 else [q, 1.])/(1-p*q)
    holding = np.array([1/4, 1/5])
    k = np.array([[-4., 4.], [3., -5.]])
    assert np.linalg.cond(k) < 11
    result = lm.MRT_partition_matrix(k, scale*np.eye(2), [[2], [1]], j=entry)
    assert set(result) == {"regions", "mtt", "mrn", "mrt", "entry_amount",
                           "amount_area", "visited", "mrt_system"}
    assert result["regions"] == ((2,), (1,))
    assert result["visited"].tolist() == [True, True]
    close(result["mrn"], visits[::-1])
    close(result["mtt"], holding[::-1])
    close(result["mrt"], (visits*holding)[::-1])
    close(result["entry_amount"]/scale, visits[::-1])
    close(result["amount_area"]/scale, (visits*holding)[::-1])
    assert np.all(result["mrn"] > 1)
    close(result["mrt_system"], sum(visits*holding))
    whole = lm.MRT_partition_matrix(k, scale*np.eye(2), [[1, 2]], j=entry)
    close(whole["mrn"], [1])
    close(whole["mtt"], [sum(visits*holding)])
    # Independent boundary/amount ODE integral (B), 45 slow lifetimes.
    def rhs(t, x):
        a, b = x[:2]
        return [-4*a+4*b, 3*a-5*b, a, b, 4*b, 3*a]
    initial = [float(entry == 1), float(entry == 2), 0, 0, 0, 0]
    errors = []
    for tol in [1e-8, 1e-10]:
        sol = solve_ivp(rhs, [0, 45], initial, rtol=tol, atol=tol/100, method="DOP853")
        assert sol.success
        expected_area = visits*holding
        errors.append(max(abs(sol.y[2:4, -1]-expected_area)))
        np.testing.assert_allclose(sol.y[2:4, -1], expected_area, rtol=2e-8, atol=1e-10)
        np.testing.assert_allclose(sol.y[4:6, -1]+initial[:2], visits, rtol=2e-8, atol=1e-10)
    assert errors[-1] <= 2e-9


@pytest.mark.parametrize("entry,visits,areas", [(1, [7/6, 1/2], [2/3, 1/6]),
                                              (2, [5/4, 3/4], [1/2, 1/4])])
def test_multistate_regions_and_aggregation(entry, visits, areas):
    # S={1,2}: internal p12*p21=1/6. First S visit entering state 1:
    # holding time 3/5, exit-to-3 probability 2/5. Entering state 2:
    # time 2/5, exit probability 3/5. State 3 returns to 2 with p=1/3,
    # giving return-cycle probability 1/5, hence the rational oracles above.
    k = np.array([[-3., 1., 0.], [2., -4., 1.], [0., 2., -3.]])
    result = lm.MRT_partition_matrix(k, np.eye(3), [[1, 2], [3]], j=entry)
    close(result["mrn"], visits)
    close(result["mrt"], areas)
    close(result["mtt"], np.array(areas)/visits)
    close(result["mrt_system"], sum(areas))
    whole = lm.MRT_partition_matrix(k, np.eye(3), [[3, 1, 2]], j=entry)
    close(whole["mtt"], [sum(areas)])
    close(whole["mrn"], [1])
    if entry == 1:
        single = lm.MRT_partition_matrix(k, np.eye(3), [[1], [2], [3]])
        close(single["mrn"], [5/4, 1, 1/2])
        close(single["mtt"], [1/3, 1/4, 1/3])
        close(sum(single["mrt"][:2]), 2/3)
        assert sum(single["mrn"][:2]) != pytest.approx(visits[0])


def test_unvisited_and_small_reachable_regions():
    k = np.array([[-1., 0., 0.], [1e-20, -2., 0.], [0., 0., -3.]])
    result = lm.MRT_partition_matrix(k, [1., 0., 0.], [[1], [2], [3]])
    assert result["visited"].tolist() == [True, True, False]
    close(result["mtt"][:2], [1, .5])
    assert np.isnan(result["mtt"][2])
    assert result["mrn"][2] == result["mrt"][2] == 0
    close(result["mrn"][1]/1e-20, 1)
    close(result["mrt"][1]/1e-20, .5)


def test_ordered_range_partition_and_matrix_shape_errors():
    result = lm.MRT_partition_matrix(-np.eye(2), [1., 0.], [range(1, 3)])
    assert result["regions"] == ((1, 2),)
    close(result["mtt"], [1])
    for b in [1, np.ones((2, 1, 1)), np.empty((2, 0))]:
        with pytest.raises(ValueError):
            lm.MRT_system_matrix(-np.eye(2), b)
    with pytest.raises(ValueError):
        lm.MRT_system_matrix(np.array([[-1+1j]]), [1])


@pytest.mark.parametrize("regions", [[], [[1]], [[1], []], [[1, 1], [2]],
    [[1, 2], [2]], [[0], [1, 2]], [[1], [3]], [[True], [2]],
    [[1.0], [2]], [["1"], [2]], {1, 2}, [{1}, {2}], [1, 2]])
def test_invalid_partitions(regions):
    with pytest.raises(ValueError):
        lm.MRT_partition_matrix(-np.eye(2), [1., 0.], regions)


def test_q07_temporal_input_centroids_from_independent_integrals():
    # Dirac input is a unit atom at 0: integral q=1, integral t*q=0.
    close(lm._input_mean("bolus"), np.dot([1.], [0.])/sum([1.]))
    for duration in [0.01, 2., 4., 12.]:
        q0, e0 = quad(lambda t: 1/duration, 0, duration, epsabs=1e-12)
        q1, e1 = quad(lambda t: t/duration, 0, duration, epsabs=1e-12)
        assert max(e0, e1) < 1e-10
        close(q0, 1)
        close(q1/q0, duration/2)
        close(lm._input_mean("infusion", t_inf=duration), q1/q0)
    for ka in [.1, 1., 3.]:
        q0, e0 = quad(lambda t: ka*np.exp(-ka*t), 0, np.inf, epsabs=1e-12, epsrel=1e-12)
        q1, e1 = quad(lambda t: t*ka*np.exp(-ka*t), 0, np.inf, epsabs=1e-12, epsrel=1e-12)
        assert max(e0, e1) < 1e-10
        close(q1/q0, 1/ka)
        close(lm._input_mean("first_order", ka=ka), q1/q0)


@pytest.mark.parametrize("duration", [2., 4.])
def test_q07_infusion_centroid_piecewise_quadrature_and_refined_ode(duration):
    k = np.log(2)/8  # Source parameter only; no printed decimal oracle.
    response = lambda t: -np.expm1(-k*min(t, duration))/(k*duration)*np.exp(-k*max(t-duration, 0))
    areas = []
    for m in [0, 1]:
        left, e1 = quad(lambda t: t**m*response(t), 0, duration, epsabs=1e-10, epsrel=1e-12)
        right, e2 = quad(lambda t: t**m*response(t), duration, np.inf, epsabs=1e-10, epsrel=1e-12)
        assert e1+e2 < 1e-8
        areas.append(left+right)
    close(areas, [1/k, (1/k)*(1/k+duration/2)])
    # Integrate amount and both moments with an explicit infusion stop.
    for tol in [1e-8, 1e-10]:
        def rhs(rate):
            return lambda t, x: [rate-k*x[0], x[0], t*x[0]]
        first = solve_ivp(rhs(1/duration), [0, duration], [0., 0., 0.],
                          rtol=tol, atol=tol/100, method="DOP853")
        last = solve_ivp(rhs(0), [duration, duration+40/k], first.y[:, -1],
                         rtol=tol, atol=tol/100, method="DOP853")
        assert first.success and last.success
        # Omitted area/moment bounded by exp(-40) times a polynomial in horizon.
        np.testing.assert_allclose(last.y[1:, -1], areas, rtol=2e-8, atol=1e-9)
        close(k*last.y[1, -1]+last.y[0, -1], 1.)
    errors = []
    for step in [.1, .05]:
        t = np.arange(0, duration+30/k, step)
        c = np.array([response(x) for x in t])
        result = mm.MRT_moments(t, c, input_mrt=duration/2, assume_lti=True)
        errors.append(abs(result-1/k))
    assert errors[1] < errors[0]/3
    assert errors[1] < 2e-4  # C: second-order rise-segment error, separate from B.


@pytest.mark.parametrize("ka", [.5, 1., 2.])
def test_first_order_convolution_including_rate_coincidence(ka):
    k = 1.
    response = (lambda t: t*np.exp(-t)) if ka == k else (
        lambda t: ka*(np.exp(-k*t)-np.exp(-ka*t))/(ka-k))
    auc = quad(response, 0, np.inf, epsabs=1e-11)[0]
    aumc = quad(lambda t: t*response(t), 0, np.inf, epsabs=1e-11)[0]
    close(auc, 1/k)
    close(aumc/auc, 1/k+1/ka)
    errors = []
    for step in [.04, .02]:
        t = np.arange(0, 50., step)
        c = response(t)
        value = mm.MRT_moments(t, c, assume_lti=True, input_mrt=1/ka)
        errors.append(abs(value-1/k))
    assert errors[1] < errors[0]/3
    assert errors[1] < 1e-4  # C/D: refined discretization; tail starts beyond 37.


@pytest.mark.parametrize("kind,kwargs", [("unknown", {}), ("bolus", {"t_inf": 1}),
    ("bolus", {"ka": 1}), ("infusion", {}), ("infusion", {"t_inf": 1, "ka": 1}),
    ("first_order", {}), ("first_order", {"ka": -1}),
    ("first_order", {"ka": 1, "t_inf": 1}), ("infusion", {"t_inf": np.inf}),
    ("infusion", {"t_inf": 1*ureg.hour})])
def test_invalid_temporal_shapes(kind, kwargs):
    with pytest.raises(ValueError):
        lm._input_mean(kind, **kwargs)


@pytest.mark.parametrize("start,tail", [(0., True), (2., True), (0., False), (2., False)])
def test_exponential_actual_origin_horizon_and_tail(start, tail):
    k, end = .4, 12.
    t = np.linspace(start, end, 41)
    c = 3*np.exp(-k*t)
    value, info = mm.MRT_moments(t, c, tail=tail, return_info=True)
    auc = 3*np.exp(-k*start)/k
    aumc = auc*(start+1/k)
    if not tail:
        auc -= 3*np.exp(-k*end)/k
        aumc -= 3*np.exp(-k*end)*(end/k+1/k**2)
    close(value, aumc/auc)
    close(info["auc"], auc)
    close(info["aumc"], aumc)
    assert info["integration_start"] == start and info["integration_end"] == end
    assert info["truncated_start"] == (start > 0)
    assert info["estimand"] == "MRT_y" and info["mrt_y_system"] is None
    if tail:
        close(info["auc_extrap_fraction"], 3*np.exp(-k*end)/k/auc)
        close(info["aumc_extrap_fraction"], 3*np.exp(-k*end)*(end/k+1/k**2)/aumc)


def test_trapezoids_preserve_t_times_c_endpoint_rule():
    # c rises linearly from 1 to 3 on [2,4]; AUC=4. Endpoint t*c
    # trapezoids give AUMC=14; exact integration of t*c gives 38/3.
    close(mm.MRT_moments([2., 4.], [1., 3.], method="trapezoid", tail=False), 3.5)
    close(mm.MRT_moments([2., 4.], [1., 3.], tail=False), 19/6)
    close(mm._legacy_dynamic_moments([2., 4.], [1., 3.], 8), [2, 3.5, 7])


@pytest.mark.parametrize("tail_method", ["fraction", "adaptive"])
def test_one_shared_tail_and_independent_regression(monkeypatch, tail_method):
    t = np.linspace(0, 10, 21)
    c = 2*np.exp(-.3*t + .002*np.sin(t))
    counts = []
    original = mm._luld_segments
    def counted(*args, **kwargs):
        counts.append(args[2] if len(args) > 2 else kwargs.get("moment_order", 0))
        return original(*args, **kwargs)
    monkeypatch.setattr(mm, "_luld_segments", counted)
    value, info = mm.MRT_moments(t, c, tail_method=tail_method, return_info=True)
    assert counts == [0, 1]
    idx = info["tail_indices"]
    x, z = t[idx], np.log(c[idx])
    slope = np.dot(x-x.mean(), z-z.mean())/sum((x-x.mean())**2)
    close(info["lambda_z_num"], -slope)
    close(info["auc"]-original(t, c, 0), c[-1]/(-slope))
    close(info["aumc"]-original(t, c, 1), c[-1]*(t[-1]/(-slope)+1/slope**2))
    close(value, info["aumc"]/info["auc"])


@pytest.mark.parametrize("kwargs", [{"method": "bad"}, {"method": "trapezoid"},
    {"min_tail_points": 2}, {"min_tail_points": 3.5}, {"min_tail_points": True},
    {"tail_fraction": 1}, {"tail_method": "bad"}, {"max_auc_extrap_fraction": -1},
    {"max_auc_extrap_fraction": 0}, {"max_aumc_extrap_fraction": 0},
    {"tail_method": "adaptive", "max_auc_extrap_fraction": 0}])
def test_invalid_methods_and_tail_acceptance(kwargs):
    t = np.arange(12.)
    with pytest.raises(ValueError):
        mm.MRT_moments(t, np.exp(-.1*t), **kwargs)


@pytest.mark.parametrize("t,c", [([0, 1], [1, .5]), ([0, 1, 2, 3], [4, 3, 2, 0]),
    (list(range(12)), list(range(1, 13))), ([0, 1, 1], [3, 2, 1]),
    ([0, 1, np.nan], [3, 2, 1]), ([0, 1, 2], [3, -2, 1]), ([0, 1], [0, 0])])
def test_invalid_profiles_and_missing_tail(t, c):
    with pytest.raises(ValueError):
        mm.MRT_moments(t, c)


@pytest.mark.parametrize("method", ["fraction", "adaptive"])
@pytest.mark.parametrize("scale", [1., 3., 1e-14])
def test_constant_tail_is_not_decline(method, scale):
    with pytest.raises(ValueError):
        mm.MRT_moments(np.arange(20.), np.full(20, scale), tail_method=method)


@pytest.mark.parametrize("kwargs", [{"input_mrt": 0}, {"input_mrt": 0, "tail": False},
    {"input_mrt": -1, "assume_lti": True}, {"input_mrt": 10, "assume_lti": True},
    {"input_mrt": np.nan, "assume_lti": True},
    {"input_mrt": 1*ureg.hour, "assume_lti": True}])
def test_invalid_corrections(kwargs):
    t = np.arange(20.)
    with pytest.raises(ValueError):
        mm.MRT_moments(t, np.exp(-.5*t), **kwargs)


def test_truncated_origin_correction_rejected_even_near_zero():
    for start in [1., 1e-15]:
        t = np.linspace(start, 10., 21)
        with pytest.raises(ValueError, match="origin"):
            mm.MRT_moments(t, np.exp(-t), input_mrt=0., assume_lti=True)


def test_sampled_units_defaults_conversions_and_diagnostics():
    t, c = np.arange(20.), np.exp(-.5*np.arange(20.))
    value, info = mm.MRT_moments(t*ureg.hour, c*ureg.mg/ureg.L,
                               input_mrt=30*ureg.minute, assume_lti=True, return_info=True)
    close(value.to(ureg.hour).magnitude, 1.5)
    close(info["mrt_y"].to(ureg.hour).magnitude, 2)
    assert info["estimand"] == "MRT_y,system"
    close(mm.MRT_moments(t*60*ureg.minute, c/1000*ureg.g/ureg.L,
                        input_mrt=.5*ureg.hour, assume_lti=True).to(ureg.hour).magnitude, 1.5)
    for times, conc in [(t, c*ureg.mg/ureg.L), (t*ureg.hour, c)]:
        close(mm.MRT_moments(times, conc).to(ureg.hour).magnitude, 2)
    with pytest.raises(ValueError, match="compatible time units"):
        mm.MRT_moments(t*ureg.hour, c, input_mrt=1*ureg.mg, assume_lti=True)
    with pytest.raises(ValueError, match="time units"):
        mm.MRT_moments(t*ureg.mg, c)


def test_short_tail_is_rejected_and_finite_tuple_and_origin_filter_are_preserved():
    t, c = np.arange(4.), np.exp(-.5*np.arange(4.))
    finite = mm.Vss_moments(t, c, 10, tail=False, t_inf=.2)
    # The default fraction selects one point and cannot support an infinite result.
    with pytest.raises(ValueError, match="fewer_than_min_tail_points"):
        mm.Vss_moments(t, c, 10, t_inf=.2)
    close(finite[3], 2-3/(np.exp(1.5)-1)-.1)
    with pytest.raises(ValueError, match="terminal tail"):
        mm.MRT_moments(t, c)
    filtered = mm.Vss_moments(t, c, 10, tail=False, iv_bolus=True)
    close(filtered[3], 3-2/(np.exp(1)-1))
    with pytest.raises(ValueError, match="fewer than 2 samples"):
        mm.Vss_moments(t[:2], c[:2], 10, iv_bolus=True)
    with pytest.raises(TypeError):
        mm.VCLz_moments(t, c, t, c)


def test_saved_lymph_model_route_and_free_central_observable():
    from models.models_py.straubeLTI_lymph import build_matrices, nominal_params, with_absorption_preset
    p = with_absorption_preset(nominal_params(), "simplified")
    core = build_matrices(p).meta["core"]
    assert core["state_names"] == ("D_c", "DR_c", "D_p", "Lymph")
    b = np.array([[0.], [0.], [0.], [1.]])  # saved study B_override
    k, c = core["K"], core["Cs"]["D_c"]
    old = lm.AUC_AUMC_impulse_matrix(k, b, p.Vc, central_idx=1)
    close(lm.MRT_observable_matrix(k, b, C=c), old[1]/old[0])
    close(lm.MRT_observable_matrix(k, b, p.Vc), old[1]/old[0])
    result = lm.MRT_partition_matrix(k, b, [[1, 2, 3], [4]])
    # Lymph has one irreversible onward/loss exit; entry counted once.
    close(result["mrn"][1], 1)
    close(result["mtt"][1], 1/(-k[3, 3]))
    close(core["B"].ravel(), [1, 0, 0, 0])  # do not mutate model-central B

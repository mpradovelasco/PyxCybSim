"""M2 independent evidence, M0.F T09-T13/T16 (categories A-E).

A: well-conditioned algebra, rtol=1e-10, atol=1e-12 for dimensionless ratios.
B: independent quadrature <=1e-10; ODE refinement 1e-8 -> 1e-11 with
   separate <=2e-8 ratio budget; explicit dose-train and horizon bounds.
C: segment antiderivatives; smooth-profile grid refinement budget <=2e-4.
D/E: exponential tail integral and independently centered log regression.
No PDF decimal or production helper supplies an acceptance oracle.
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


def test_exact_api_exports_and_internal_boundary():
    import core.api as api
    import core.metrics as metrics
    signatures = {
        "Rbar_matrix": "(K, B, V1=None, *, tau, C=None, central_idx=None, input_kind='bolus', t_inf=0.0, ka=None, u=None, j=1, eps=1e-12)",
        "R_matrix": "(K, B, V1=None, *, tau, phase, C=None, central_idx=None, input_kind='bolus', t_inf=0.0, ka=None, side='right', u=None, j=1, eps=1e-12)",
        "Rbar_moments": "(t, c, tau, *, mode='single_dose', t_ss=None, c_ss=None, method='luld', tail=True, tail_method='fraction', tail_fraction=0.75, tail_fraction_grid=None, min_tail_points=3, max_auc_extrap_fraction=None, max_aumc_extrap_fraction=None, assume_lti=False, steady_state=False, return_info=False)",
        "R_from_profiles": "(t, c, t_ss, c_ss, tau, phase, *, method='luld', side='right', steady_state=False, return_info=False)",
    }
    for name, expected in signatures.items():
        module = lm if name.endswith("matrix") else mm
        assert getattr(api, name) is getattr(metrics, name) is getattr(module, name)
        assert name in api.__all__ and name in metrics.__all__
        assert str(signature(getattr(module, name))) == expected
    for name in ("_moment_interval", "_profile_at_phase", "_single_dose_response",
                 "_periodic_response", "_first_dose_auc"):
        assert not hasattr(api, name) and not hasattr(metrics, name)


@pytest.mark.parametrize("tau", [1e-9, .2, 1., 10., 100.])
@pytest.mark.parametrize("phase_fraction,side", [(0., "right"), (.37, "left"), (1., "left")])
def test_scalar_bolus_positive_geometric_sign_and_limits(tau, phase_fraction, side):
    expected = 1/-np.expm1(-.7*tau)
    close(lm.Rbar_matrix([[-.7]], [1.], 3., tau=tau), expected)
    close(lm.R_matrix([[-.7]], [1.], 3., tau=tau, phase=phase_fraction*tau, side=side), expected)
    assert expected >= 1  # the erroneous I-exp(-K*tau) would be negative


@pytest.mark.parametrize("scale", [1e-20, 1., 1e20])
@pytest.mark.parametrize("row", [[.1, 0.], [0., .2], [.1, .2]])
@pytest.mark.parametrize("entry", [1, 2])
def test_multistate_noncentral_compound_observable_and_input_scale(scale, row, entry):
    k = np.array([[-2., 1.], [1., -2.]])
    assert np.linalg.cond(k) < 4
    tau, phase = 1.3, .47
    c1, c2 = row if entry == 1 else row[::-1]
    weights, rates = np.array([(c1+c2)/2, (c1-c2)/2]), np.array([1., 3.])
    sd = np.sum(weights*np.exp(-rates*phase))
    ss = np.sum(weights*np.exp(-rates*phase)/(-np.expm1(-rates*tau)))
    rb = np.sum(weights/rates)/np.sum(weights*(-np.expm1(-rates*tau))/rates)
    for b, c in ((np.eye(2)*scale, row), (np.eye(2), np.array(row)*scale)):
        close(lm.Rbar_matrix(k, b, C=c, j=entry, tau=tau), rb)
        close(lm.R_matrix(k, b, C=c, j=entry, tau=tau, phase=phase), ss/sd)
    direction = 7*np.eye(2)[:, entry-1]
    close(lm.R_matrix(k, np.eye(2), C=row, u=direction, j=None, tau=tau, phase=phase), ss/sd)


def test_diagonal_combined_channels_and_no_universal_mrt_coefficient():
    # d=diag(2,3)*(3,4)/5=(1.2,2.4); independent diagonal exponential integrals.
    tau, phase = .8, .35
    rates, weights = np.array([1., 2.]), np.array([1.2, 2.4])
    expected = sum(weights/rates)/sum(weights*(-np.expm1(-rates*tau))/rates)
    close(lm.Rbar_matrix(-np.diag(rates), np.diag([2., 3.]), C=[1., 1.],
                         u=[3., 4.], j=None, tau=tau), expected)
    close(lm.R_matrix(-np.diag(rates), weights, C=[1., 1.], tau=tau, phase=phase),
          sum(weights*np.exp(-rates*phase)/(-np.expm1(-rates*tau)))/sum(weights*np.exp(-rates*phase)))
    # h=e^-t+e^-2t: H0/h(0)=3/4, observable MRT=5/6 (Q-02/Q-06).
    small_tau = 1e-6
    rb = lm.Rbar_matrix(np.diag([-1., -2.]), [1., 1.], C=[1., 1.], tau=small_tau)
    assert abs(rb*small_tau-.75) < 1e-6
    assert abs(rb*small_tau-5/6) > .08


@pytest.mark.parametrize("kind,T,ka", [("bolus", 0., None), ("infusion", .4, None),
                                     ("first_order", 0., .6)])
def test_time_coordinate_transforms(kind, T, ka):
    k = np.array([[-2., 1.], [1., -2.]])
    kw = dict(C=[.1, .2], tau=1.3, input_kind=kind, t_inf=T, ka=ka)
    converted = dict(kw, tau=kw["tau"]*60, t_inf=T*60, ka=None if ka is None else ka/60)
    close(lm.Rbar_matrix(k/ureg.hour, [0., 1.], **kw),
          lm.Rbar_matrix((k/ureg.hour).to(1/ureg.minute), [0., 1.], **converted))
    close(lm.R_matrix(k, [0., 1.], phase=.3, **kw),
          lm.R_matrix(k/60, [0., 1.], phase=18., **converted))


def test_bounded_causal_dose_sum_and_phase_variation():
    # Delayed central response h=e^-t-e^-2t, from noncentral input.
    k, d, row = [[-2., 1.], [0., -1.]], [0., 1.], [.1, 0.]
    tau, n = .7, 48
    values = []
    for phase in (.1, .3, .65):
        ages = phase+tau*np.arange(n)
        sd = .1*(np.exp(-phase)-np.exp(-2*phase))
        finite_sum = np.sum(.1*(np.exp(-ages)-np.exp(-2*ages)))
        bound = .1*np.exp(-phase-n*tau)/(-np.expm1(-tau))
        actual = lm.R_matrix(k, d, C=row, tau=tau, phase=phase)
        assert bound/sd < 1e-12
        assert abs(actual-finite_sum/sd) <= bound/sd+1e-12
        values.append(actual)
    assert np.ptp(values) > 1
    with pytest.raises(ValueError, match="denominator"):
        lm.R_matrix(k, d, C=row, tau=tau, phase=0)


def test_q05_fixed_phase_peaks_troughs_and_ratio_extrema_are_distinct():
    # h=1.2e^-t-e^-3t, physically K=[[-3,1],[0,-1]], d=(.2,2.4), C=(1,0).
    # Independent stationary points from differentiating the two exponentials.
    tau = 1.
    a, b = 1.2/-np.expm1(-tau), 1/-np.expm1(-3*tau)
    sd = lambda t: 1.2*np.exp(-t)-np.exp(-3*t)
    ss = lambda t: a*np.exp(-t)-b*np.exp(-3*t)
    peak_sd, peak_ss = np.log(3/1.2)/2, np.log(3*b/a)/2
    assert abs(peak_sd-peak_ss) > .1
    ratio_of_maxima = ss(peak_ss)/sd(peak_sd)
    ratio_of_minima = min(ss(0), ss(tau))/min(sd(0), sd(tau))
    trough = ss(tau)/sd(tau)
    fixed = lm.R_matrix([[-3., 1.], [0., -1.]], [.2, 2.4], C=[1., 0.], tau=tau, phase=.3)
    close(fixed, ss(.3)/sd(.3))
    # R=(a-b*z)/(1.2-z), z=e^-2t; its derivative has one strict sign.
    assert a-1.2*b > 0
    ratio_max, ratio_min = ss(0)/sd(0), trough
    objects = [fixed, ratio_of_maxima, ratio_of_minima, trough, ratio_max]
    assert min(abs(x-y) for i, x in enumerate(objects) for y in objects[i+1:]) > .01
    assert ratio_min != pytest.approx(ratio_of_maxima)
    assert ratio_of_maxima != pytest.approx(ss(peak_sd)/sd(peak_sd))
    assert ratio_of_maxima != pytest.approx(ss(peak_ss)/sd(peak_ss))


def infusion_sd(t, k, T):
    return -np.expm1(-k*min(t, T))/(k*T)*np.exp(-k*max(t-T, 0.))


@pytest.mark.parametrize("T", [.2, 2., 4., 12.])
def test_q07_infusion_quadrature_stopped_ode_refinement_mass_and_periodic_area(T):
    k, tau = np.log(2)/8, 12.
    # Independent scalar formula, not corrected-PDF printed decimal values.
    finite = (1-(-np.expm1(-k*T)/(k*T))*np.exp(-k*(tau-T)))/k
    expected = (1/k)/finite
    q_on, err_on = quad(lambda t: infusion_sd(t, k, T), 0, T, epsabs=1e-12)
    q_off, err_off = quad(lambda t: infusion_sd(t, k, T), T, tau, epsabs=1e-12)
    assert err_on+err_off < 1e-10
    close(q_on+q_off, finite)
    close(lm.Rbar_matrix([[-k]], [1.], C=[1.], tau=tau, input_kind="infusion", t_inf=T), expected)
    # Independent scalar cycle solution from on/off balance, not matrix helper.
    pre = infusion_sd(tau, k, T)/(-np.expm1(-k*tau))
    ss = lambda t: pre*np.exp(-k*t)+infusion_sd(t, k, T)
    cycle = quad(ss, 0, T, epsabs=1e-12)[0]+quad(ss, T, tau, epsabs=1e-12)[0]
    close(cycle, 1/k)
    for phase in (T/2, T, (T+tau)/2):
        side = "left" if phase == tau else "right"
        close(lm.R_matrix([[-k]], [1.], C=[1.], tau=tau, phase=phase, side=side,
                          input_kind="infusion", t_inf=T), ss(phase)/infusion_sd(phase, k, T))
    errors = []
    for rtol in (1e-8, 1e-11):
        def segment(state, duration, rate):
            if duration == 0:
                return state
            result = solve_ivp(lambda t, z: [-k*z[0]+rate, z[0], rate, k*z[0]],
                               (0, duration), state, rtol=rtol, atol=rtol/100, method="DOP853")
            assert result.success
            return result.y[:, -1]
        on = segment(np.zeros(4), T, 1/T)  # exact stop event at T
        first = segment(on, tau-T, 0)
        horizon = T+40/k
        full = segment(first, horizon-tau, 0)
        tail_bound = np.exp(-40)/k  # remaining area <= this; amount <= exp(-40)
        assert tail_bound < 1e-15
        assert abs(full[2]-1) < 1e-12
        assert abs(full[0]+full[3]-full[2]) < 1e-10
        # Independent finite dose train only as oracle, with explicit bound.
        state = np.zeros(4)
        n = 40
        for _ in range(n):
            state[1:] = 0
            state = segment(state, T, 1/T)
            state = segment(state, tau-T, 0)
        omitted_area_bound = tau*np.exp(-k*((n-1)*tau-T))/(-np.expm1(-k*tau))
        assert omitted_area_bound < 1e-14
        error = max(abs(full[1]/first[1]-expected), abs(state[1]/first[1]-expected))
        errors.append(error)
    assert errors[1] < 2e-8
    assert errors[1] < errors[0]+1e-12


def test_infusion_bolus_limit_and_full_period_constant_ss():
    k, tau = .7, 2.
    bolus = 1/-np.expm1(-k*tau)
    errors = [abs(lm.Rbar_matrix([[-k]], [1.], 1., tau=tau, input_kind="infusion", t_inf=T)-bolus)
              for T in (1e-3, 1e-5, 1e-7)]
    assert errors[2] < errors[1]/50 < errors[0]/2500
    assert errors[2] < 2e-8
    for phase in (.2, 1., tau):
        value = lm.R_matrix([[-k]], [1.], 1., tau=tau, phase=phase, side="left",
                            input_kind="infusion", t_inf=tau)
        close(value*infusion_sd(phase, k, tau), 1/(k*tau))


def absorption_sd(t, k, ka):
    if ka == k:
        return k*t*np.exp(-k*t)
    return ka/(ka-k)*(np.exp(-k*t)-np.exp(-ka*t))


@pytest.mark.parametrize("ka", [.2, 1., 3.])
def test_first_order_infinite_support_coincidence_and_bounded_series(ka):
    k, tau, phase, n = 1., 1.3, .37, 150
    sd = absorption_sd(phase, k, ka)
    area, err = quad(lambda t: absorption_sd(t, k, ka), 0, tau, epsabs=1e-12)
    assert err < 1e-11
    if ka == k:
        e = np.exp(-k*tau)
        ss = k*np.exp(-k*phase)*(phase/(1-e)+tau*e/(1-e)**2)
        close(area, (1-(1+k*tau)*np.exp(-k*tau))/k)
        omitted = k*np.exp(-k*(phase+n*tau))*((phase+n*tau)/(1-e)+tau*e/(1-e)**2)
    else:
        ss = ka/(ka-k)*(np.exp(-k*phase)/(-np.expm1(-k*tau))
                       -np.exp(-ka*phase)/(-np.expm1(-ka*tau)))
        omitted = abs(ka/(ka-k))*(np.exp(-k*(phase+n*tau))/(-np.expm1(-k*tau))
                                +np.exp(-ka*(phase+n*tau))/(-np.expm1(-ka*tau)))
    summed = sum(absorption_sd(phase+i*tau, k, ka) for i in range(n))
    assert omitted/sd < 1e-12
    close(summed, ss)
    close(lm.Rbar_matrix([[-k]], [1.], C=[1.], tau=tau, input_kind="first_order", ka=ka), 1/(k*area))
    close(lm.R_matrix([[-k]], [1.], C=[1.], tau=tau, phase=phase,
                      input_kind="first_order", ka=ka), ss/sd)
    cycle, err = quad(lambda t: sum(absorption_sd(t+i*tau, k, ka) for i in range(n)), 0, tau)
    close(cycle, 1/k)
    assert np.exp(-ka*tau) > 0  # unabsorbed input explicitly remains after tau
    if ka == .2:
        # A tau-truncated input misses substantial exposure each cycle.
        assert np.exp(-ka*tau) > .7
        assert abs(cycle-(1-np.exp(-ka*tau))/k) > .7


def test_coincident_rate_continuity_and_independent_absorption_ode():
    tau, phase = 2., .7
    expected = 1/(1-(1+tau)*np.exp(-tau))
    for ka in (1-1e-9, 1., 1+1e-9):
        actual = lm.Rbar_matrix([[-1.]], [1.], 1., tau=tau, input_kind="first_order", ka=ka)
        assert abs(actual-expected) < 2e-9
    # Integrate actual exponential forcing, not an augmented production filter.
    errors = []
    for tol in (1e-7, 1e-10):
        sol = solve_ivp(lambda t, z: [-z[0]+np.exp(-t), z[0]], (0, tau), [0., 0.],
                        rtol=tol, atol=tol/100, dense_output=True)
        assert sol.success
        errors.append(abs(1/sol.y[1, -1]-expected))
        assert abs(sol.sol(phase)[0]-phase*np.exp(-phase)) < 1e-7
    assert errors[1] < errors[0] and errors[1] < 1e-8


@pytest.mark.parametrize("kwargs", [dict(tau=0), dict(tau=-1), dict(tau=np.inf),
    dict(tau=1*ureg.hour), dict(phase=.5*ureg.hour), dict(t_inf=1*ureg.hour),
    dict(ka=1/ureg.hour), dict(t_inf=.2), dict(ka=1), dict(input_kind="bad"),
    dict(input_kind="infusion"), dict(input_kind="infusion", t_inf=-1),
    dict(input_kind="infusion", t_inf=3), dict(input_kind="infusion", t_inf=1, ka=2),
    dict(input_kind="first_order"), dict(input_kind="first_order", ka=0),
    dict(input_kind="first_order", ka=-1), dict(input_kind="first_order", ka=np.nan),
    dict(input_kind="first_order", ka=1, t_inf=.1), dict(tau=True), dict(tau="2"),
    dict(phase=-.1), dict(phase=3), dict(side="bad"), dict(phase=0, side="left"),
    dict(phase=2, side="right")])
def test_invalid_timing_and_side_contract(kwargs):
    kw = dict(tau=2., phase=.5)
    kw.update(kwargs)
    with pytest.raises(ValueError):
        lm.R_matrix([[-1.]], [1.], 1., **kw)
    if "phase" not in kwargs and "side" not in kwargs:
        kw.pop("phase")
        with pytest.raises(ValueError):
            lm.Rbar_matrix([[-1.]], [1.], 1., **kw)


@pytest.mark.parametrize("k,d,c", [([[0.]], [1.], [1.]), ([[1.]], [1.], [1.]),
    ([[-1.]], [-1.], [1.]), ([[-1.]], [0.], [1.]), ([[-1.]], [1.], [0.]),
    ([[-1.]], [1.], [-1.]), (np.diag([-1., -2.]), [1., 0.], [0., 1.]),
    ([[-1., 0.], [2., -3.]], [1., 0.], [1., 1.])])
def test_invalid_domain_and_undefined_denominators(k, d, c):
    for fn, extra in ((lm.Rbar_matrix, {}), (lm.R_matrix, {"phase": .5})):
        with pytest.raises(ValueError):
            fn(k, d, C=c, tau=1., **extra)


@pytest.mark.parametrize("phase,side", [(0., "right"), (.5, "right"), (.5, "left"), (1., "left")])
def test_bolus_endpoints_and_central_selection(phase, side):
    for kwargs in ({"V1": 10.}, {"V1": 10., "central_idx": 1}, {"C": [.1]}):
        close(lm.R_matrix([[-1.]], [1.], tau=1., phase=phase, side=side, **kwargs), 1/-np.expm1(-1))
    with pytest.raises(ValueError):
        lm.R_matrix([[-1.]], [1.], 10., C=[.1], tau=1., phase=phase, side=side)


@pytest.mark.parametrize("method", ["luld", "trapezoid"])
def test_off_grid_interval_and_phase_analytic_segments(method):
    t, c = np.array([0., 1., 3., 5.]), np.array([1., 3., 3/np.e**2, 0.])
    if method == "luld":
        close(mm._profile_at_phase(t, c, 2., method=method), 3/np.e)
        close(mm._moment_interval(t, c, .5, 2., method=method), 1.25+3*(1-1/np.e))
        close(mm._moment_interval(t, c, 1.5, 2.5, method=method), 3*(np.exp(-.5)-np.exp(-1.5)))
    else:
        v2 = (c[1]+c[2])/2
        close(mm._profile_at_phase(t, c, 2., method=method), v2)
        close(mm._moment_interval(t, c, .5, 2., method=method), 1.25+(3+v2)/2)
    close(mm._profile_at_phase(t, c, 4., method=method), c[2]/2)
    close(mm._moment_interval([0., 2.], [1., 3.], .5, 1.5, method=method), 2.)
    # Preserve the legacy trapezoidal t*c endpoint convention, not exact t*linear-c.
    close(mm._moment_interval([0., 2.], [1., 3.], 0, 2, moment_order=1, method="trapezoid"), 6)
    close(mm._moment_interval([0., 2.], [1., 3.], 0, 2, moment_order=1), 14/3)


@pytest.mark.parametrize("tail_method", ["fraction", "adaptive"])
@pytest.mark.parametrize("scale", [1e-20, 1., 1e20])
def test_sampled_single_dose_off_grid_tau_tail_selection_and_burden(tail_method, scale):
    t = np.linspace(0, 8, 81)
    c = scale*np.exp(-.4*t)
    tau = 1.37
    value, info = mm.Rbar_moments(t, c, tau, assume_lti=True, tail_method=tail_method, return_info=True)
    close(value, 1/-np.expm1(-.4*tau))
    close(info["numerator"]/scale, 2.5)
    close(info["denominator"]/scale, -np.expm1(-.4*tau)/.4)
    close(info["auc_extrap_fraction"], np.exp(-.4*t[-1]))
    assert info["mode"] == "single_dose" and info["assume_lti"]
    assert info["coverage"] == ((0., 8.),) and not info["assumptions_verified"]
    # Independent log-regression slope for fraction suffix; D/E tail evidence.
    suffix = t[60:]
    logs = np.log(c[60:])
    slope = np.dot(suffix-suffix.mean(), logs-logs.mean())/sum((suffix-suffix.mean())**2)
    close(slope, -.4)
    close(c[-1]/(-slope)/scale, np.exp(-.4*t[-1])/.4)


@pytest.mark.parametrize("method", ["luld", "trapezoid"])
def test_sampled_observed_cycles_offgrid_phase_and_diagnostics(method):
    t = np.array([0., 1., 2., 4.])
    # Linear increasing profiles: exact by both approved methods.
    c, ss = 1+t, 3+2*t
    tau, phase = 1.7, .37
    value, info = mm.Rbar_moments(t, c, tau, mode="observed_cycles", t_ss=t, c_ss=ss,
                                 method=method, tail=False, steady_state=True, return_info=True)
    close(value, (3*tau+tau**2)/(tau+tau**2/2))
    assert info["coverage"] == ((0., 4.), (0., 4.))
    assert not info["assume_lti"] and info["integration_horizon"] == (0., tau)
    result, details = mm.R_from_profiles(t, c, t, ss, tau, phase, method=method,
                                       steady_state=True, return_info=True)
    close(result, (3+2*phase)/(1+phase))
    assert details["phase"] == phase and details["side"] == "right"
    assert details["estimand"] == "R(phase)" and details["mode"] == "observed_cycles"


def test_sampled_falling_offgrid_and_paired_unit_conversion():
    t = np.linspace(0, 4, 17)
    c, ss = np.exp(-t), 2*np.exp(-.5*t)
    value = mm.R_from_profiles(t, c, t, ss, 2.3, .37, steady_state=True)
    close(value, 2*np.exp(.37/2))
    for fn in ("phase", "average"):
        if fn == "phase":
            actual, info = mm.R_from_profiles(t*ureg.hour, c*ureg.mg/ureg.L,
                t*60*ureg.minute, ss*1000*ureg.ug/ureg.L, 2.3, .37,
                steady_state=True, return_info=True)
            close(actual, value)
        else:
            actual, info = mm.Rbar_moments(t*ureg.hour, c*ureg.mg/ureg.L, 2.3*ureg.hour,
                mode="observed_cycles", t_ss=t*60*ureg.minute, c_ss=ss*1000*ureg.ug/ureg.L,
                tail=False, steady_state=True, return_info=True)
            close(actual, 4*(-np.expm1(-.5*2.3))/(-np.expm1(-2.3)))
        assert isinstance(actual, float)
        assert info["source_units"] == ("hour", "milligram / liter", "minute", "microgram / liter")


@pytest.mark.parametrize("case", ["partial", "partial_both", "wrong_time", "wrong_output", "quantity_tau_numeric"])
def test_paired_unit_errors(case):
    t, c = np.array([0., 1., 2.]), np.array([2., 1., .5])
    args = [t*ureg.hour, c*ureg.mg/ureg.L, t*ureg.hour, c*ureg.mg/ureg.L]
    tau = 1.5
    if case == "partial":
        args[2] = t
    elif case == "partial_both":
        args[1], args[3] = c, c
    elif case == "wrong_time":
        args[2] = t*ureg.L
    elif case == "wrong_output":
        args[3] = c*ureg.mg
    else:
        args, tau = [t, c, t, c], 1.5*ureg.hour
    with pytest.raises(ValueError):
        mm.R_from_profiles(*args, tau, .5, steady_state=True)
    with pytest.raises(ValueError):
        mm.Rbar_moments(args[0], args[1], tau, mode="observed_cycles",
                       t_ss=args[2], c_ss=args[3], tail=False, steady_state=True)


@pytest.mark.parametrize("kwargs", [dict(assume_lti=False), dict(tail=False), dict(method="trapezoid"),
    dict(t_ss=[0, 1]), dict(c_ss=[1, 1]), dict(mode="bad"), dict(tau=10), dict(tau=0),
    dict(min_tail_points=2), dict(max_auc_extrap_fraction=.001), dict(tail_fraction=.99)])
def test_single_dose_invalid_assumptions_coverage_and_tail_controls(kwargs):
    t = np.linspace(0, 4, 41)
    kw = dict(tau=1.37, assume_lti=True)
    kw.update(kwargs)
    with pytest.raises(ValueError):
        mm.Rbar_moments(t, np.exp(-t), **kw)


@pytest.mark.parametrize("case", ["origin", "duplicate", "negative", "nan", "last_zero", "flat", "rising", "short_tail"])
def test_invalid_sampled_profiles_and_tails(case):
    t = np.linspace(0, 4, 41)
    c = np.exp(-t)
    if case == "origin":
        t += .1
    elif case == "duplicate":
        t[1] = 0
    elif case == "negative":
        c[1] = -.1
    elif case == "nan":
        c[1] = np.nan
    elif case == "last_zero":
        c[-1] = 0
    elif case == "flat":
        c[:] = 1
    elif case == "rising":
        c = 1+t
    else:
        t, c = t[:4], c[:4]
    with pytest.raises(ValueError):
        mm.Rbar_moments(t, c, .2, assume_lti=True)


@pytest.mark.parametrize("case", ["assertion", "tail", "missing", "start", "end", "second_end"])
def test_observed_cycles_required_alignment_and_assertions(case):
    t, c = np.array([0., 1., 2.]), np.array([2., 1., .5])
    tss = t.copy()
    kw = dict(mode="observed_cycles", steady_state=True, tail=False)
    if case == "assertion":
        kw["steady_state"] = False
    elif case == "tail":
        kw["tail"] = True
    elif case == "missing":
        tss = None
    elif case == "start":
        t = t+.1
    elif case == "end":
        t = t/2
    else:
        tss = tss/2
    with pytest.raises(ValueError):
        mm.Rbar_moments(t, c, 1.5, t_ss=tss, c_ss=c, **kw)


@pytest.mark.parametrize("phase,side", [(0., "right"), (.4, "left"), (.4, "right"), (2., "left")])
def test_sampled_phase_sides(phase, side):
    close(mm.R_from_profiles([0, 1, 2], [2, 1, .5], [0, 1, 2], [4, 2, 1],
                              2, phase, side=side, steady_state=True), 2)


@pytest.mark.parametrize("extra", [dict(steady_state=False), dict(phase=0, side="left"),
    dict(phase=2, side="right"), dict(phase=3), dict(phase=-1), dict(side="bad"), dict(tau=3)])
def test_sampled_phase_rejections(extra):
    kw = dict(tau=2, phase=.4, steady_state=True)
    kw.update(extra)
    with pytest.raises(ValueError):
        mm.R_from_profiles([0, 1, 2], [2, 1, .5], [0, 1, 2], [4, 2, 1], **kw)


def test_zero_sampled_denominator_and_no_baseline_subtraction():
    with pytest.raises(ValueError, match="denominator"):
        mm.R_from_profiles([0, 1, 2], [0, 1, 2], [0, 1, 2], [1, 2, 3], 2, 0, steady_state=True)
    with pytest.raises(ValueError, match="denominator"):
        mm.Rbar_moments([0, 1, 2], [0, 0, 0], 2, mode="observed_cycles",
                       t_ss=[0, 1, 2], c_ss=[1, 1, 1], tail=False, steady_state=True)
    close(mm.R_from_profiles([0, 1, 2], [1, 1, 1], [0, 1, 2], [3, 3, 3], 2, .5, steady_state=True), 3)


def test_sampled_grid_refinement_separate_from_tail_fit_budget():
    tau, phase = 1.37, .413
    # Two positive exponential modes: tail slow-mode contamination <= exp(-30).
    rb = 1.5/(-np.expm1(-tau)-np.expm1(-2*tau)/2)
    sd = lambda t: np.exp(-t)+np.exp(-2*t)
    ss = lambda t: np.exp(-t)/(-np.expm1(-tau))+np.exp(-2*t)/(-np.expm1(-2*tau))
    exact_r = ss(phase)/sd(phase)
    errors = []
    for step in (.04, .02):
        t = np.arange(0, 40+step/2, step)
        a = mm.Rbar_moments(t, sd(t), tau, assume_lti=True)
        r = mm.R_from_profiles(t, sd(t), t, ss(t), tau, phase, steady_state=True)
        errors.append(max(abs(a-rb), abs(r-exact_r)))
    assert errors[1] < errors[0] and errors[1] < 2e-4


@pytest.mark.parametrize("kind,T,ka", [("infusion", .4, None), ("first_order", 0., 1.)])
@pytest.mark.parametrize("scale", [1e-20, 1., 1e20])
def test_temporal_shapes_diagonal_oracles_and_scale(kind, T, ka, scale):
    rates, weights = np.array([1., 2.]), np.array([.3, .7])
    tau, phase = 1.3, .2
    if kind == "infusion":
        sd = lambda t: sum(w*infusion_sd(t, k, T) for k, w in zip(rates, weights))
        ss = sum(w*(infusion_sd(tau, k, T)/(-np.expm1(-k*tau))*np.exp(-k*phase)
                    +infusion_sd(phase, k, T)) for k, w in zip(rates, weights))
        area = quad(sd, 0, T, epsabs=1e-12)[0]+quad(sd, T, tau, epsabs=1e-12)[0]
    else:
        sd = lambda t: sum(w*absorption_sd(t, k, ka) for k, w in zip(rates, weights))
        # Bound omitted past responses by polynomial*exp(-150*tau), <1e-80.
        ss = sum(sd(phase+i*tau) for i in range(150))
        area = quad(sd, 0, tau, epsabs=1e-12)[0]
    for b, row in ((scale*weights, [1., 1.]), (weights, scale*np.ones(2))):
        kw = dict(C=row, tau=tau, input_kind=kind, t_inf=T, ka=ka)
        close(lm.Rbar_matrix(-np.diag(rates), b, **kw), sum(weights/rates)/area)
        close(lm.R_matrix(-np.diag(rates), b, phase=phase, **kw), ss/sd(phase))


@pytest.mark.parametrize("method", ["luld", "trapezoid"])
def test_paired_profiles_scale_missing_windows_and_unresolved_duplicate_jumps(method):
    t, c = np.array([0., 1., 2.]), np.array([2., 1., .5])
    for scale in (1e-20, 1e20):
        close(mm.R_from_profiles(t, scale*c, t, 3*scale*c, 1.7, .3,
                                 method=method, steady_state=True), 3)
        close(mm.Rbar_moments(t, scale*c, 1.7, mode="observed_cycles", t_ss=t,
                             c_ss=3*scale*c, method=method, tail=False, steady_state=True), 3)
    for times in ([.1, 1, 2], [0, .5, 1], [0, 1, 1]):
        with pytest.raises(ValueError):
            mm.R_from_profiles(t, c, times, c, 1.7, .3, method=method, steady_state=True)
    for a, b in ((-.1, 1), (0, 3)):
        with pytest.raises(ValueError):
            mm._moment_interval(t, c, a, b, method=method)
    for phase in (-.1, 3):
        with pytest.raises(ValueError):
            mm._profile_at_phase(t, c, phase, method=method)

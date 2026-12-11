from __future__ import annotations

import math
from functools import partial

import numpy as np
import pytest
from scipy.integrate import quad

import core.metrics.moments as sampled_moments
from core.metrics.moments import (
    CL_moments,
    MRT_moments,
    Rbar_moments,
    VCLz_moments,
    Vss_moments,
    auc,
    aumc,
    moment,
)
from core.ownSetting.units import ureg


def _mono_profile() -> tuple[np.ndarray, np.ndarray, float]:
    t = np.array([0.0, 1.0, 2.0, 4.0, 8.0, 12.0, 24.0], dtype=float)
    c = 100.0 * np.exp(-0.35 * t)
    dose = 250.0
    return t, c, dose


def _rise_then_fall_profile() -> tuple[np.ndarray, np.ndarray, float]:
    t = np.array([0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0], dtype=float)
    c = np.array([0.5, 2.5, 5.0, 7.0, 5.8, 4.3, 3.1, 1.8, 1.0, 0.45], dtype=float)
    dose = 100.0
    return t, c, dose


@pytest.mark.sandbox
def test_cl_moments_tail_method_fraction_matches_existing_behavior():
    t, c, dose = _mono_profile()
    cl_default = CL_moments(t, c, dose, tail=True, tail_fraction=0.5)
    cl_fraction = CL_moments(t, c, dose, tail=True, tail_method="fraction", tail_fraction=0.5)
    assert float(cl_default) == pytest.approx(float(cl_fraction))
    assert float(cl_default) == pytest.approx(dose * 0.35 / c[0])


@pytest.mark.sandbox
def test_cl_moments_adaptive_returns_finite_info_on_monoexponential_profile():
    t, c, dose = _mono_profile()
    cl, info = CL_moments(t, c, dose, tail=True, tail_method="adaptive", return_info=True)
    assert np.isfinite(float(cl)) and float(cl) > 0.0
    assert info["tail_method"] == "adaptive"
    assert info["n_tail_points"] >= 3
    assert len(info["tail_indices"]) == info["n_tail_points"]
    assert np.isfinite(info["lambda_z_num"]) and info["lambda_z_num"] > 0.0
    assert np.isfinite(info["adj_r_squared"])


@pytest.mark.sandbox
def test_vss_moments_adaptive_returns_finite_and_preserves_tuple_shape():
    t, c, dose = _mono_profile()
    result = Vss_moments(t, c, dose, tail=True, tail_method="adaptive")
    assert len(result) == 5
    assert all(np.isfinite(float(value)) and float(value) > 0.0 for value in result)


@pytest.mark.sandbox
def test_adaptive_tail_starts_after_tmax_on_distributive_profile():
    t, c, dose = _rise_then_fall_profile()
    _, info = CL_moments(t, c, dose, tail=True, tail_method="adaptive", return_info=True)
    assert info["tail_indices"][0] > int(np.argmax(c))


@pytest.mark.sandbox
def test_adaptive_tail_rejects_non_positive_terminal_slopes():
    t = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 5.0], dtype=float)
    c = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], dtype=float)
    with pytest.raises(ValueError, match="Adaptive tail selection found no valid terminal suffix"):
        CL_moments(t, c, 100.0, tail=True, tail_method="adaptive")


@pytest.mark.sandbox
def test_adaptive_tail_respects_min_tail_points_and_raises_when_unavailable():
    t, c, dose = _mono_profile()
    with pytest.raises(ValueError, match="fewer_than_min_tail_points"):
        CL_moments(t, c, dose, tail=True, tail_method="adaptive", min_tail_points=5)


@pytest.mark.sandbox
def test_adaptive_tail_with_iv_bolus_excludes_t0_preserves_units_and_inputs():
    t = np.array([0.0, 1.0, 2.0, 4.0, 8.0, 12.0], dtype=float) * ureg.hour
    c = 100.0 * np.exp(-0.4 * t.magnitude) * ureg.mg / ureg.L
    dose = 200.0 * ureg.mg
    t_before = t.copy()
    c_before = c.copy()

    cl, info = CL_moments(
        t,
        c,
        dose,
        tail=True,
        tail_method="adaptive",
        iv_bolus=True,
        return_info=True,
    )

    assert cl.check("[length] ** 3 / [time]")
    assert info["tail_indices"][0] >= 1
    assert np.allclose(t.magnitude, t_before.magnitude)
    assert np.allclose(c.magnitude, c_before.magnitude)


@pytest.mark.sandbox
def test_vss_moments_adaptive_preserves_pint_volume_units():
    t, c, dose = _mono_profile()
    result = Vss_moments(
        t * ureg.hour,
        c * ureg.mg / ureg.L,
        dose * ureg.mg,
        tail=True,
        tail_method="adaptive",
    )
    assert result[0].check("[length] ** 3")
    assert result[-1].check("[length] ** 3 / [time]")


@pytest.mark.sandbox
def test_adaptive_tail_sensitivity_analysis_is_backward_compatible_and_finite():
    t, c, dose = _mono_profile()
    cl, sensitivity = CL_moments(
        t,
        c,
        dose,
        tail=True,
        tail_method="adaptive",
        iv_bolus=True,
        sensitivity_analysis=True,
        sensitivity_k=1,
    )
    assert np.isfinite(float(cl)) and float(cl) > 0.0
    assert np.isfinite(float(sensitivity))


@pytest.mark.sandbox
def test_adaptive_tail_return_info_contains_required_fields():
    t, c, dose = _mono_profile()
    _, info = CL_moments(
        t,
        c,
        dose,
        tail=True,
        tail_method="adaptive",
        tail_fraction_grid=(0.01, 0.5, 0.75),
        return_info=True,
    )
    required = {
        "tail_method",
        "tail_fraction_selected",
        "n_tail_points",
        "tail_indices",
        "lambda_z",
        "adj_r_squared",
        "sensitivity",
        "auc_extrap_fraction",
        "aumc_extrap_fraction",
    }
    assert required.issubset(info.keys())


@pytest.mark.sandbox
def test_adaptive_tail_candidate_grid_is_deduplicated_after_index_mapping():
    t, c, dose = _mono_profile()
    _, info = CL_moments(
        t,
        c,
        dose,
        tail=True,
        tail_method="adaptive",
        tail_fraction_grid=(0.7, 0.71, 0.75, 0.8),
        return_info=True,
    )
    assert info["tail_candidate_count"] < 4


@pytest.mark.sandbox
def test_adaptive_tail_max_auc_extrap_fraction_can_reject_candidate_selection():
    t, c, dose = _mono_profile()
    with pytest.raises(ValueError, match="Adaptive tail selection found no valid terminal suffix"):
        CL_moments(
            t,
            c,
            dose,
            tail=True,
            tail_method="adaptive",
            max_auc_extrap_fraction=1e-8,
        )


@pytest.mark.sandbox
def test_fraction_tail_acceptance_criteria_raise_explicitly_when_requested():
    t, c, dose = _mono_profile()
    with pytest.raises(ValueError, match="aumc_extrap_fraction_exceeds_max"):
        Vss_moments(
            t,
            c,
            dose,
            tail=True,
            tail_method="fraction",
            tail_fraction=0.5,
            max_aumc_extrap_fraction=0.001,
        )


@pytest.mark.sandbox
def test_adaptive_tail_info_reports_quality_class_and_flags():
    t, c, dose = _mono_profile()
    _, info = CL_moments(
        t,
        c,
        dose,
        tail=True,
        tail_method="adaptive",
        tail_fraction_grid=(0.01, 0.5, 0.75),
        return_info=True,
    )
    assert info["tail_quality_class"] in {"high", "moderate", "low"}
    assert isinstance(info["tail_quality_flags"], tuple)


@pytest.mark.sandbox
def test_adaptive_tail_fallback_before_tmax_is_visible_in_info():
    t = np.array([0.0, 1.0, 2.0, 4.0], dtype=float)
    c = np.array([10.0, 5.0, 2.5, 1.25], dtype=float)
    dose = 100.0
    _, info = CL_moments(
        t,
        c,
        dose,
        tail=True,
        tail_method="adaptive",
        tail_fraction_grid=(0.01, 0.5, 0.75),
        return_info=True,
    )
    assert info["tail_fallback_used"] is True
    assert info["tail_starts_after_tmax"] is False
    assert info["tail_valid_post_tmax_candidate_count"] == 0
    assert info["tail_valid_candidate_count"] == 1


@pytest.fixture
def cv08():
    t = np.arange(16.0)
    positive = np.exp(-t / 5)
    terminal_zero = positive.copy()
    terminal_zero[-1] = 0.0
    return t, positive, terminal_zero


@pytest.mark.sandbox
@pytest.mark.parametrize("estimate", [
    *(pytest.param(partial(moment, moment_order=order), id=f"moment-{order}")
      for order in range(4)),
    pytest.param(auc, id="auc"),
    pytest.param(aumc, id="aumc"),
    *(pytest.param(partial(metric, tail_method=method, **kwargs), id=f"{metric.__name__}-{method}")
      for metric, kwargs in (
          (CL_moments, {"dose": 100.0}), (Vss_moments, {"dose": 100.0}),
          (MRT_moments, {}), (Rbar_moments, {"tau": 2.0, "assume_lti": True}),
      ) for method in ("fraction", "adaptive")),
])
def test_cv08_rejects_terminal_zero_in_all_infinite_routes(cv08, estimate):
    t, _, terminal_zero = cv08
    try:
        value = estimate(t, terminal_zero)
    except ValueError as exc:
        assert "positive final sample" in str(exc)
    else:
        pytest.fail(f"CV08 terminal zero yielded an infinite-horizon estimate: {value!r}")


@pytest.mark.sandbox
@pytest.mark.parametrize("order, observed", tuple(enumerate((
    4.72635471818652, 19.658849499418352, 138.88481306807043, 1244.8412955633396,
))))
def test_cv08_finite_and_positive_moments_match_c2(cv08, order, observed):
    t, positive, terminal_zero = cv08
    # Unrounded CV08.json references obtained by integrating the observed
    # interpolant and the synthetic exponential independently.
    assert moment(t, terminal_zero, moment_order=order, tail=False) == pytest.approx(
        observed, rel=2e-11, abs=1e-13,
    )
    assert moment(t, positive, moment_order=order) == pytest.approx(
        math.factorial(order) * 5 ** (order + 1), rel=2e-11, abs=1e-13,
    )
    if order < 2:
        wrapper = (auc, aumc)[order]
        assert wrapper(t, terminal_zero, tail=False) == pytest.approx(observed, rel=2e-11, abs=1e-13)


@pytest.mark.sandbox
@pytest.mark.parametrize("method", ["fraction", "adaptive"])
def test_cv08_dependent_metrics_match_c2(cv08, method):
    t, positive, terminal_zero = cv08
    finite = (88.00462005610534, 4.72635471818652, 19.658849499418352,
              4.159410512243855, 21.15795490660285)
    infinite = (100., 5., 25., 5., 20.)
    for c, tail, expected in ((terminal_zero, False, finite), (positive, True, infinite)):
        options = dict(tail=tail, tail_method=method)
        assert CL_moments(t, c, 100, **options) == pytest.approx(expected[-1], rel=2e-11, abs=1e-13)
        assert Vss_moments(t, c, 100, **options) == pytest.approx(expected, rel=2e-11, abs=1e-13)
        assert MRT_moments(t, c, **options) == pytest.approx(expected[3], rel=2e-11, abs=1e-13)
    assert Rbar_moments(t, positive, 2, assume_lti=True, tail_method=method) == pytest.approx(
        1 / -np.expm1(-2 / 5), rel=2e-11, abs=1e-13,
    )
    assert Rbar_moments(t, terminal_zero, 2, mode="observed_cycles", t_ss=t,
                        c_ss=2 * terminal_zero, tail=False, steady_state=True) == pytest.approx(2)


@pytest.mark.sandbox
def test_cv08_vclz_keeps_its_independent_fitting_contract(cv08):
    t, positive, terminal_zero = cv08
    for c in (positive, terminal_zero):
        volume, clearance, flip_flop = VCLz_moments(t, c, t, c, CLz=2.0)
        assert volume == pytest.approx(10, rel=2e-11, abs=1e-13)
        assert clearance == 2.0
        assert flip_flop is False


@pytest.mark.sandbox
@pytest.mark.parametrize("estimate", [
    pytest.param(partial(CL_moments, dose=100.0), id="cl"),
    pytest.param(partial(Vss_moments, dose=100.0), id="vss"),
    pytest.param(MRT_moments, id="mrt"),
    pytest.param(partial(Rbar_moments, tau=2.0, assume_lti=True), id="rbar"),
])
@pytest.mark.parametrize("options", [{"tail_fraction": 0.25},
                                    {"tail_method": "adaptive", "tail_fraction_grid": (0.25,)}])
def test_candidate_with_interior_zero_is_rejected(estimate, options):
    t = np.arange(9.0)
    c = np.exp(-t / 5)
    c[4] = 0.0
    with pytest.raises(ValueError, match="non_positive_terminal_points"):
        estimate(t, c, return_info=True, **options)


@pytest.mark.sandbox
@pytest.mark.parametrize("options", [{"tail_fraction": 0.6},
                                    {"tail_method": "adaptive", "tail_fraction_grid": (0.25, 0.6)}])
def test_later_suffix_preserves_the_full_observed_integral(options):
    t = np.arange(9.0)
    c = np.exp(-t / 5)
    c[[0, 4]] = 0.0
    original = c.copy()

    def profile(x):
        if x < 1:
            return c[1] * x
        if 3 <= x <= 4:
            return c[3] * (4 - x)
        if 4 < x <= 5:
            return c[5] * (x - 4)
        return math.exp(-x / 5)

    observed_auc = quad(profile, 0, 8, points=(1, 3, 4, 5))[0]
    observed_aumc = quad(lambda x: x * profile(x), 0, 8, points=(1, 3, 4, 5))[0]
    expected_auc = observed_auc + 5 * c[-1]
    expected_aumc = observed_aumc + 5 * c[-1] * (8 + 5)
    _, area, first_moment, centroid, clearance, info = Vss_moments(t, c, 100, return_info=True, **options)
    assert area == pytest.approx(expected_auc, rel=2e-11)
    assert first_moment == pytest.approx(expected_aumc, rel=2e-11)
    assert clearance == pytest.approx(100 / expected_auc, rel=2e-11)
    assert info["tail_indices"] == [5, 6, 7, 8]
    assert info["integration_start"] == 0
    assert info["integration_end"] == 8
    assert info["extrapolation_start"] == 8
    if options.get("tail_method") == "adaptive":
        rejected = info["tail_candidates"][0]
        assert rejected["tail_indices"] == [2, 3, 4, 5, 6, 7, 8]
        assert rejected["rejection_reason"] == "non_positive_terminal_points"

    mrt, mrt_info = MRT_moments(t, c, return_info=True, **options)
    ratio, ratio_info = Rbar_moments(t, c, 2, assume_lti=True, return_info=True, **options)
    assert mrt == pytest.approx(centroid, rel=2e-11)
    assert mrt_info["auc"] == pytest.approx(expected_auc, rel=2e-11)
    assert ratio == pytest.approx(expected_auc / quad(profile, 0, 2, points=(1,))[0], rel=2e-11)
    assert ratio_info["tail_indices"] == [5, 6, 7, 8]
    assert np.array_equal(c, original)


@pytest.mark.sandbox
@pytest.mark.parametrize("options", [{"tail_fraction": 0.5},
                                    {"tail_method": "adaptive", "tail_fraction_grid": (0.5,)}])
def test_one_fit_and_measured_amplitude_supply_moments_and_diagnostics(monkeypatch, options):
    t = np.arange(6.0)
    c = np.array([24., 16., 12., 8., 4., 3.])
    rate = math.log(8 / 3) / 2
    tails = (3 / rate, (3 / rate) * (5 + 1 / rate))
    observed = [
        sum(quad(lambda s: (left + s)**order * c[left] * (c[left + 1] / c[left])**s, 0, 1)[0]
            for left in range(5))
        for order in (0, 1)
    ]
    expected = [area + tail for area, tail in zip(observed, tails, strict=True)]
    calls = []
    original_fit = sampled_moments._linear_regression_log

    def record_fit(times, values):
        calls.append(tuple(times))
        return original_fit(times, values)

    monkeypatch.setattr(sampled_moments, "_linear_regression_log", record_fit)

    _, area, first_moment, _, cl, info = Vss_moments(t, c, 100, return_info=True, **options)
    assert calls == [(3., 4., 5.)]
    assert [area, first_moment] == pytest.approx(expected, rel=2e-11)
    assert info["tail_start_time"] == 3
    assert info["tail_end_time"] == info["integration_end"] == info["extrapolation_start"] == 5
    assert info["extrapolation_amplitude"] == 3
    assert info["extrapolation_amplitude_source"] == "observed_endpoint"
    assert info["lambda_z_num"] == pytest.approx(rate, rel=2e-11)
    assert math.exp(info["intercept"] - 5 * rate) == pytest.approx(2.8039657956, rel=2e-10)
    assert info["auc_extrap_fraction"] == pytest.approx(tails[0] / expected[0], rel=2e-11)
    assert info["aumc_extrap_fraction"] == pytest.approx(tails[1] / expected[1], rel=2e-11)
    if options.get("tail_method") == "adaptive":
        assert info["tail_selection_differs_from_cl"] is False
        assert info["cl_tail_info"]["tail_indices"] == info["tail_indices"]

    calls.clear()
    actual_cl, cl_info = CL_moments(t, c, 100, return_info=True, **options)
    assert calls == [(3., 4., 5.)]
    assert actual_cl == pytest.approx(cl, rel=2e-11)
    assert cl_info["aumc_extrap_fraction"] == pytest.approx(info["aumc_extrap_fraction"], rel=2e-11)


@pytest.mark.sandbox
@pytest.mark.parametrize("method", ["fraction", "adaptive"])
def test_equivalent_time_and_concentration_units(cv08, method):
    t, c, _ = cv08
    hours, concentration = t * ureg.hour, c * ureg.mg / ureg.L
    minutes, dilute = hours.to("minute"), concentration.to("g/L")
    dose = 100 * ureg.mg
    result = Vss_moments(minutes, dilute, dose.to("g"), tail_method=method, return_info=True)
    reference = Vss_moments(hours, concentration, dose, tail_method=method)
    for equivalent, expected in zip(result[:-1], reference, strict=True):
        assert equivalent.to(expected.units).magnitude == pytest.approx(expected.magnitude, rel=2e-11)
    info = result[-1]
    assert info["lambda_z"].to("1/hour").magnitude == pytest.approx(0.2, rel=2e-11)
    assert info["extrapolation_start"].to("hour").magnitude == 15
    assert info["extrapolation_amplitude"].to("mg/L").magnitude == pytest.approx(c[-1], rel=2e-11)
    if method == "fraction":
        # A higher raw moment uses the same boundary and retains its dimensions.
        higher = moment(minutes, dilute, moment_order=3).to("mg/L * hour**4")
        assert higher.magnitude == pytest.approx(3750, rel=2e-11)


@pytest.mark.sandbox
def test_unrestricted_fraction_remains_admissible_for_small_positive_concentrations(cv08):
    t, positive, _ = cv08
    cl, info = CL_moments(t, positive * 1e-14, 1e-14, return_info=True)
    assert cl == pytest.approx(0.2, rel=2e-11)
    assert info["lambda_z_num"] == pytest.approx(0.2, rel=2e-11)
    assert info["auc_extrap_fraction"] == pytest.approx(math.exp(-3), rel=2e-11)


@pytest.mark.sandbox
@pytest.mark.parametrize("estimate", [CL_moments, Vss_moments])
@pytest.mark.parametrize("options", [{"tail_fraction": 0.5},
                                    {"tail_method": "adaptive", "tail_fraction_grid": (0.5,)}])
def test_metric_sensitivity_uses_only_admissible_perturbations(estimate, options):
    t = np.arange(6.0)
    c = np.array([20., 16., 3.5, 8., 4., 3.])
    dose = 100.
    with pytest.raises(ValueError, match="non_positive_lambda_z"):
        estimate(t[:-1], c[:-1], dose, **options)
    valid = [estimate(np.delete(t, drop), np.delete(c, drop), dose, **options) for drop in (3, 4)]
    if estimate is Vss_moments:
        valid = [result[0] for result in valid]

    result = estimate(t, c, dose, sensitivity_analysis=True, return_info=True, **options)
    base = estimate(t, c, dose, **options)
    if estimate is Vss_moments:
        assert result[:-2] == pytest.approx(base, rel=2e-11)
        base = base[0]
    else:
        assert result[:-2] == pytest.approx((base,), rel=2e-11)
    assert result[-2] == pytest.approx(abs(valid[0] - valid[1]) / base, rel=2e-11)
    assert result[-1]["sensitivity"] == result[-2]


@pytest.mark.sandbox
@pytest.mark.parametrize("estimate", [CL_moments, Vss_moments])
@pytest.mark.parametrize("options", [{"tail_fraction": 0.55},
                                    {"tail_method": "adaptive", "tail_fraction_grid": (0.55,)}])
def test_no_admissible_sensitivity_perturbation_preserves_base(estimate, options):
    t = np.arange(8.0)
    c = np.exp(-t / 5)
    c[3] = 0.0  # After each removal, the same fraction starts at this zero.
    *base, sensitivity = estimate(t, c, 100, sensitivity_analysis=True, **options)
    expected = estimate(t, c, 100, **options)
    assert base == pytest.approx(expected if isinstance(expected, tuple) else (expected,))
    assert math.isnan(sensitivity)


@pytest.mark.sandbox
@pytest.mark.parametrize("estimate", [CL_moments, Vss_moments])
@pytest.mark.parametrize("method", ["fraction", "adaptive"])
@pytest.mark.parametrize("failure, reason", [
    ("negative_final", "positive final sample"),
    ("flat", "constant_terminal_samples"),
    ("nonfinite", "finite"),
])
def test_inadmissible_base_raises_with_sensitivity(cv08, estimate, method, failure, reason):
    t, c, _ = cv08
    if failure == "negative_final":
        c[-1] = -1
    elif failure == "flat":
        c[:] = 3
    else:
        c[1] = np.nan
    with pytest.raises(ValueError, match=reason):
        estimate(t, c, 100, tail_method=method, sensitivity_analysis=True, return_info=True)

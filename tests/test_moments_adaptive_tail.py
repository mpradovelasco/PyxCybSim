from __future__ import annotations

import numpy as np
import pytest

from core.metrics.moments import CL_moments, Vss_moments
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
    cl_default = CL_moments(t, c, dose, tail=True, tail_fraction=0.75)
    cl_fraction = CL_moments(t, c, dose, tail=True, tail_method="fraction", tail_fraction=0.75)
    assert float(cl_default) == pytest.approx(float(cl_fraction))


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
    t = np.array([0.0, 1.0, 2.0, 3.0], dtype=float)
    c = np.array([4.0, 2.0, 0.0, 0.0], dtype=float)
    with pytest.raises(ValueError, match="min_tail_points positive finite samples"):
        CL_moments(t, c, 100.0, tail=True, tail_method="adaptive", min_tail_points=3)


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
    with pytest.raises(ValueError, match="Fixed tail_fraction did not satisfy"):
        Vss_moments(
            t,
            c,
            dose,
            tail=True,
            tail_method="fraction",
            tail_fraction=0.75,
            max_aumc_extrap_fraction=0.1,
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

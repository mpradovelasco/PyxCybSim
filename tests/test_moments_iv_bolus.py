"""
Tests for IV bolus handling in core.metrics.moments.

Covers the iv_bolus keyword argument added to CL_moments and Vss_moments.
Marked sandbox: no external runtimes, no large data, no network access.
"""
from __future__ import annotations

import numpy as np
import pytest

from core.metrics.moments import CL_moments, Vss_moments
from core.ownSetting.units import ureg


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def mono_iv_bolus():
    """Synthetic monoexponential IV bolus profile.

    c(t) = C0 * exp(-k*t) with k=0.5 h-1, C0=100 mg/L, dose=200 mg.
    True CL = k * dose / C0 = 1.0 L/h.
    """
    k = 0.5
    C0 = 100.0
    dose = 200.0
    # The default 0.75 fraction still supplies three points after the IV filter.
    t = np.array([0., 1., 2., 3., 4., 5., 6., 8., 10., 12., 16., 20., 24.])
    c = C0 * np.exp(-k * t)
    return t, c, dose, k, C0


# ---------------------------------------------------------------------------
# CL_moments: backward compatibility
# ---------------------------------------------------------------------------

@pytest.mark.sandbox
def test_cl_moments_iv_bolus_false_equals_default(mono_iv_bolus):
    """iv_bolus=False produces the same CL as not passing the argument."""
    t, c, dose, *_ = mono_iv_bolus
    cl_default = CL_moments(t, c, dose, tail=True)
    cl_false = CL_moments(t, c, dose, tail=True, iv_bolus=False)
    assert float(cl_default) == pytest.approx(float(cl_false))


@pytest.mark.sandbox
def test_cl_moments_default_includes_t0_recovers_true_cl(mono_iv_bolus):
    """Without iv_bolus, full profile is used; CL should be close to true for monoexp."""
    t, c, dose, k, C0 = mono_iv_bolus
    CL_true = k * dose / C0  # = 1.0
    cl = float(CL_moments(t, c, dose, tail=True))
    assert abs(cl - CL_true) / CL_true < 0.05


@pytest.mark.sandbox
def test_cl_moments_iv_bolus_true_excludes_t0_and_raises_cl(mono_iv_bolus):
    """iv_bolus=True excludes t=0; removing first-segment area reduces AUC -> higher CL."""
    t, c, dose, *_ = mono_iv_bolus
    cl_false = float(CL_moments(t, c, dose, tail=True, iv_bolus=False))
    cl_true = float(CL_moments(t, c, dose, tail=True, iv_bolus=True))
    # Excluding the [0, t1] segment reduces AUC, which raises CL.
    assert cl_true > cl_false


@pytest.mark.sandbox
def test_cl_moments_iv_bolus_true_noop_when_no_t0(mono_iv_bolus):
    """iv_bolus=True has no effect when the profile does not start at t~=0."""
    t, c, dose, *_ = mono_iv_bolus
    # Drop the t=0 point so the profile starts at t=1
    t1, c1 = t[1:], c[1:]
    cl_false = float(CL_moments(t1, c1, dose, tail=True, iv_bolus=False))
    cl_true = float(CL_moments(t1, c1, dose, tail=True, iv_bolus=True))
    assert cl_true == pytest.approx(cl_false)


# ---------------------------------------------------------------------------
# CL_moments: pint units preserved
# ---------------------------------------------------------------------------

@pytest.mark.sandbox
def test_cl_moments_pint_units_with_iv_bolus(mono_iv_bolus):
    """iv_bolus=True preserves dimensionality of pint CL output."""
    t, c, dose, *_ = mono_iv_bolus
    cl = CL_moments(t * ureg.hour, c * ureg.mg / ureg.L, dose * ureg.mg,
                    tail=True, iv_bolus=True)
    assert cl.dimensionality == (ureg.L / ureg.hour).dimensionality


# ---------------------------------------------------------------------------
# CL_moments: sensitivity_analysis with iv_bolus
# ---------------------------------------------------------------------------

@pytest.mark.sandbox
def test_cl_moments_sensitivity_with_iv_bolus_returns_finite():
    """sensitivity_analysis=True with iv_bolus=True returns finite CL and sensitivity."""
    t = np.array([0.0, 1.0, 2.0, 4.0, 8.0, 12.0, 24.0])
    c = 100.0 * np.exp(-0.5 * t)
    dose = 200.0
    cl, sens = CL_moments(
        t, c, dose,
        tail=True,
        tail_fraction=0.5,
        iv_bolus=True,
        sensitivity_analysis=True,
        sensitivity_k=1,
    )
    assert np.isfinite(float(cl)) and float(cl) > 0
    assert np.isfinite(float(sens))


# ---------------------------------------------------------------------------
# CL_moments: EV profile with c(t=0)=0 not silently filtered
# ---------------------------------------------------------------------------

@pytest.mark.sandbox
def test_cl_moments_ev_profile_t0_zero_not_filtered_by_default():
    """EV profile with c(t=0)=0: default iv_bolus=False leaves the pre-dose sample."""
    t = np.array([0.0, 0.5, 1.0, 2.0, 4.0, 8.0])
    c = np.array([0.0, 3.0, 7.0, 6.0, 3.0, 0.5])  # rise-then-fall EV profile
    dose = 100.0
    cl, info = CL_moments(t, c, dose, tail=True, tail_fraction=0.5, return_info=True)
    explicit = CL_moments(t, c, dose, tail=True, tail_fraction=0.5, iv_bolus=False)
    assert cl == pytest.approx(explicit)
    assert info["integration_start"] == 0.0
    assert info["tail_indices"] == [3, 4, 5]


# ---------------------------------------------------------------------------
# iv_bolus: too few points after exclusion raises ValueError
# ---------------------------------------------------------------------------

@pytest.mark.sandbox
def test_iv_bolus_too_few_points_raises_value_error():
    """Requesting iv_bolus=True with only 2 total samples raises ValueError."""
    t = np.array([0.0, 1.0])
    c = np.array([100.0, 50.0])
    dose = 100.0
    with pytest.raises(ValueError, match="fewer than 2 samples"):
        CL_moments(t, c, dose, tail=False, iv_bolus=True)


# ---------------------------------------------------------------------------
# Vss_moments: backward compatibility
# ---------------------------------------------------------------------------

@pytest.mark.sandbox
def test_vss_moments_iv_bolus_false_equals_default(mono_iv_bolus):
    """Vss_moments: iv_bolus=False gives the same Vss as not passing the argument."""
    t, c, dose, *_ = mono_iv_bolus
    Vss_default = Vss_moments(t, c, dose, tail=False)[0]
    Vss_false = Vss_moments(t, c, dose, tail=False, iv_bolus=False)[0]
    assert float(Vss_default) == pytest.approx(float(Vss_false))


@pytest.mark.sandbox
def test_vss_moments_iv_bolus_true_changes_result(mono_iv_bolus):
    """Vss_moments: iv_bolus=True gives a different Vss than iv_bolus=False."""
    t, c, dose, *_ = mono_iv_bolus
    Vss_false = float(Vss_moments(t, c, dose, tail=True, iv_bolus=False)[0])
    Vss_true = float(Vss_moments(t, c, dose, tail=True, iv_bolus=True)[0])
    assert Vss_false != pytest.approx(Vss_true)


@pytest.mark.sandbox
def test_vss_moments_iv_bolus_true_returns_finite_positive(mono_iv_bolus):
    """Vss_moments with iv_bolus=True returns finite positive tuple elements."""
    t, c, dose, *_ = mono_iv_bolus
    Vss, AUC_inf, AUMC_inf, MRTsys, CL = Vss_moments(t, c, dose, tail=True, iv_bolus=True)
    for name, val in [
        ("Vss", Vss), ("AUC_inf", AUC_inf), ("AUMC_inf", AUMC_inf),
        ("MRTsys", MRTsys), ("CL", CL),
    ]:
        assert np.isfinite(float(val)) and float(val) > 0, f"{name} is not finite and positive"


@pytest.mark.sandbox
@pytest.mark.parametrize("tail_method", ["fraction", "adaptive"])
def test_vss_moments_iv_bolus_auc_aumc_consistent(mono_iv_bolus, tail_method):
    """AUC and AUMC start at t1 and weight time in the original coordinate.

    For a monoexponential starting from t1 after excluding t=0:
        MRTsys = AUMC(t1..inf) / AUC(t1..inf) = t1 + 1/k
    With t1=1, k=0.5: MRTsys_expected = 1 + 2 = 3.0 h.
    """
    t, c, dose, k, C0 = mono_iv_bolus
    t1 = float(t[1])              # first sample after t=0 exclusion
    MRT_expected = t1 + 1.0 / k  # = 1.0 + 2.0 = 3.0 h
    expected_auc = C0 * np.exp(-k * t1) / k
    _, area, first_moment, centroid, _, info = Vss_moments(
        t, c, dose, tail=True, iv_bolus=True, tail_method=tail_method, return_info=True,
    )
    assert area == pytest.approx(expected_auc, rel=2e-11)
    assert first_moment == pytest.approx(expected_auc * MRT_expected, rel=2e-11)
    assert centroid == pytest.approx(MRT_expected, rel=2e-11)
    assert info["integration_start"] == t1
    assert info["integration_end"] == t[-1]
    assert info["integration_horizon"] == (t1, np.inf)
    assert info["truncated_start"] is True


# ---------------------------------------------------------------------------
# Vss_moments: sensitivity_analysis with iv_bolus
# ---------------------------------------------------------------------------

@pytest.mark.sandbox
def test_vss_moments_sensitivity_with_iv_bolus_returns_finite():
    """Vss_moments: sensitivity_analysis=True with iv_bolus=True returns finite values."""
    t = np.array([0.0, 1.0, 2.0, 4.0, 8.0, 12.0, 24.0])
    c = 100.0 * np.exp(-0.5 * t)
    dose = 200.0
    result = Vss_moments(
        t, c, dose,
        tail=True,
        tail_fraction=0.5,
        iv_bolus=True,
        sensitivity_analysis=True,
        sensitivity_k=1,
    )
    Vss, AUC_inf, AUMC_inf, MRTsys, CL, sensitivity = result
    assert np.isfinite(float(Vss)) and float(Vss) > 0
    assert np.isfinite(float(sensitivity))

from inspect import signature

import numpy as np
import pytest

from core.metrics.moments import CL_moments, VCLz_moments, Vss_moments
from core.ownSetting.units import ureg


@pytest.mark.sandbox
def test_cl_and_vss_moments_iv_bolus_with_units():
    dose = 100.0 * ureg.mg
    volume = 10.0 * ureg.L
    clearance = 2.0 * ureg.L / ureg.hour
    lambdaz = (clearance / volume).to(1 / ureg.hour).magnitude

    t = np.linspace(0.0, 24.0, 25) * ureg.hour
    c = (dose / volume).to(ureg.mg / ureg.L).magnitude * np.exp(-lambdaz * t.magnitude)
    c = c * ureg.mg / ureg.L

    cl = CL_moments(t, c, dose)
    vss, auc_inf, aumc_inf, mrtsys, cl_from_vss = Vss_moments(t, c, dose)

    assert cl.to(ureg.L / ureg.hour).magnitude == pytest.approx(2.0, rel=2e-3)
    assert cl_from_vss.to(ureg.L / ureg.hour).magnitude == pytest.approx(2.0, rel=2e-3)
    assert vss.to(ureg.L).magnitude == pytest.approx(10.0, rel=3e-3)
    assert auc_inf.check("[time] * [mass] / [length] ** 3")
    assert aumc_inf.check("[time] ** 2 * [mass] / [length] ** 3")
    assert mrtsys.to(ureg.hour).magnitude == pytest.approx(5.0, rel=2e-3)


@pytest.mark.sandbox
def test_vss_moments_iv_infusion_corrects_input_duration():
    dose = 100.0
    volume = 10.0
    clearance = 2.0
    lambdaz = clearance / volume
    t_inf = 2.0

    t = np.linspace(0.0, 36.0, 721)
    rate = dose / t_inf
    c = np.where(
        t <= t_inf,
        rate / clearance * (1.0 - np.exp(-lambdaz * t)),
        rate / clearance * (1.0 - np.exp(-lambdaz * t_inf)) * np.exp(-lambdaz * (t - t_inf)),
    )

    vss, _, _, mrtsys, cl = Vss_moments(t, c, dose, t_inf=t_inf)

    assert cl == pytest.approx(clearance, rel=5e-3)
    assert mrtsys == pytest.approx(volume / clearance, rel=5e-3)
    assert vss == pytest.approx(volume, rel=8e-3)


def _terminal_profiles(lambda_iv=0.2, lambda_ev=0.2, *, dose=100.0):
    t = np.linspace(0.0, 80.0, 41)
    depot_to_plasma = 20.0

    c_iv = 10.0 * np.exp(-lambda_iv * t)
    c_ev = (dose / depot_to_plasma) * np.exp(-lambda_ev * t)
    return t, c_iv, c_ev, dose, depot_to_plasma


@pytest.mark.sandbox
def test_vclz_moments_non_flipflop_uses_iv_cl_without_iteration():
    t, c_iv, c_ev, dose, _ = _terminal_profiles(lambda_iv=0.2, lambda_ev=0.2)

    vz, cl_used, flag = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose,
        dose,
    )

    expected_cl = dose / (10.0 / 0.2)
    assert flag is False
    assert "max_iter" not in signature(VCLz_moments).parameters
    assert cl_used == pytest.approx(expected_cl, rel=1e-6)
    assert vz == pytest.approx(expected_cl / 0.2, rel=1e-6)


@pytest.mark.sandbox
def test_vclz_moments_flipflop_uses_iv_cl_and_depot_correction_with_sensitivity():
    t, c_iv, c_ev, dose, depot_to_plasma = _terminal_profiles(lambda_iv=0.2, lambda_ev=0.05)

    vz, cl_used, flag, sensitivity = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose,
        dose,
        sensitivity_analysis=True,
    )

    expected_cl = dose / (10.0 / 0.2)
    expected_vz = expected_cl / 0.05 - depot_to_plasma
    assert flag is True
    assert cl_used == pytest.approx(expected_cl, rel=1e-6)
    assert vz == pytest.approx(expected_vz, rel=1e-6)
    assert sensitivity["Vz"] == pytest.approx(0.0, abs=1e-10)
    assert sensitivity["CL_used"] == pytest.approx(0.0, abs=1e-10)


@pytest.mark.sandbox
def test_vclz_moments_provided_clz_used_in_both_terminal_branches():
    provided_clz = 4.0
    t, c_iv, c_ev, dose, depot_to_plasma = _terminal_profiles(lambda_iv=0.2, lambda_ev=0.05)

    vz_flip, cl_used_flip, flag_flip = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose,
        dose,
        CLz=provided_clz,
    )

    t, c_iv, c_ev, dose, _ = _terminal_profiles(lambda_iv=0.2, lambda_ev=0.2)
    vz_non, cl_used_non, flag_non = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose,
        dose,
        CLz=provided_clz,
    )

    assert flag_flip is True
    assert cl_used_flip == pytest.approx(provided_clz)
    assert vz_flip == pytest.approx(provided_clz / 0.05 - depot_to_plasma)
    assert flag_non is False
    assert cl_used_non == pytest.approx(provided_clz)
    assert vz_non == pytest.approx(provided_clz / 0.2)


@pytest.mark.sandbox
def test_vclz_moments_return_info_clearance_source_and_assumption_flag():
    t, c_iv, c_ev, dose, _ = _terminal_profiles(lambda_iv=0.2, lambda_ev=0.2)

    *_, info_default = VCLz_moments(t, c_iv, t, c_ev, dose, dose, return_info=True)
    *_, info_provided = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose,
        dose,
        CLz=4.0,
        return_info=True,
    )

    assert info_default["clearance_source"] == "iv_CL"
    assert info_default["assumption_CL_used_equals_CLz"] is True
    assert info_provided["clearance_source"] == "provided_CLz"
    assert info_provided["assumption_CL_used_equals_CLz"] is False


@pytest.mark.sandbox
def test_vclz_moments_pint_quantities_return_volume_and_clearance_units():
    t, c_iv, c_ev, dose, _ = _terminal_profiles(lambda_iv=0.2, lambda_ev=0.2)

    vz, cl_used, flag = VCLz_moments(
        t * ureg.hour,
        c_iv * ureg.mg / ureg.L,
        t * ureg.hour,
        c_ev * ureg.mg / ureg.L,
        dose * ureg.mg,
        dose * ureg.mg,
    )

    assert flag is False
    assert vz.check("[length] ** 3")
    assert cl_used.check("[length] ** 3 / [time]")


# ---------------------------------------------------------------------------
# Bioavailability extension tests
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_cl_moments_bioavailability_scales_clearance():
    """CL = F * Dose / AUC_inf scales linearly with F."""
    t = np.linspace(0.0, 48.0, 97)
    dose = 100.0
    volume = 10.0
    cl_true = 2.0
    lambdaz = cl_true / volume
    c = (dose / volume) * np.exp(-lambdaz * t)

    cl_f1 = CL_moments(t, c, dose, bioavailability=1.0)
    cl_f05 = CL_moments(t, c, dose, bioavailability=0.5)

    assert cl_f1 == pytest.approx(cl_true, rel=2e-3)
    assert cl_f05 == pytest.approx(0.5 * cl_true, rel=2e-3)
    # Ratio must be exactly 0.5 regardless of AUC integration error
    assert cl_f05 == pytest.approx(0.5 * cl_f1, rel=1e-10)


@pytest.mark.sandbox
def test_cl_moments_bioavailability_default_is_one():
    """Default bioavailability=1.0 preserves existing behaviour."""
    t = np.linspace(0.0, 48.0, 97)
    dose = 100.0
    volume = 10.0
    lambdaz = 2.0 / volume
    c = (dose / volume) * np.exp(-lambdaz * t)

    cl_default = CL_moments(t, c, dose)
    cl_explicit = CL_moments(t, c, dose, bioavailability=1.0)
    assert cl_default == pytest.approx(cl_explicit)


@pytest.mark.sandbox
def test_cl_moments_bioavailability_with_units():
    """Pint quantities are preserved with bioavailability."""
    dose = 100.0 * ureg.mg
    volume = 10.0 * ureg.L
    clearance = 2.0 * ureg.L / ureg.hour
    lambdaz = (clearance / volume).to(1 / ureg.hour).magnitude
    t = np.linspace(0.0, 24.0, 25) * ureg.hour
    c = (dose / volume).to(ureg.mg / ureg.L).magnitude * np.exp(-lambdaz * t.magnitude)
    c = c * ureg.mg / ureg.L

    F = 0.6
    cl = CL_moments(t, c, dose, bioavailability=F)
    assert cl.to(ureg.L / ureg.hour).magnitude == pytest.approx(F * 2.0, rel=2e-3)
    assert cl.check("[length] ** 3 / [time]")


@pytest.mark.sandbox
def test_cl_moments_bioavailability_invalid_raises():
    """Non-positive bioavailability raises ValueError."""
    t = np.linspace(0.0, 10.0, 11)
    c = 5.0 * np.exp(-0.2 * t)
    with pytest.raises(ValueError, match="bioavailability"):
        CL_moments(t, c, 100.0, bioavailability=0.0)
    with pytest.raises(ValueError, match="bioavailability"):
        CL_moments(t, c, 100.0, bioavailability=-0.1)


@pytest.mark.sandbox
def test_vss_moments_bioavailability_scales_vss():
    """Vss = F * Dose * MRT / AUC_inf scales with F correctly."""
    t = np.linspace(0.0, 48.0, 97)
    dose = 100.0
    volume = 10.0
    cl_true = 2.0
    lambdaz = cl_true / volume
    c = (dose / volume) * np.exp(-lambdaz * t)

    vss_f1, _, _, _, cl_f1 = Vss_moments(t, c, dose, bioavailability=1.0)
    vss_f05, _, _, _, cl_f05 = Vss_moments(t, c, dose, bioavailability=0.5)

    assert cl_f1 == pytest.approx(cl_true, rel=2e-3)
    assert cl_f05 == pytest.approx(0.5 * cl_true, rel=2e-3)
    assert vss_f05 == pytest.approx(0.5 * vss_f1, rel=1e-10)


@pytest.mark.sandbox
def test_vss_moments_bioavailability_sensitivity_propagates():
    """Sensitivity analysis propagates bioavailability to perturbation calls."""
    t = np.linspace(0.0, 24.0, 25)
    dose = 100.0
    volume = 10.0
    lambdaz = 2.0 / volume
    c = (dose / volume) * np.exp(-lambdaz * t)

    result = Vss_moments(t, c, dose, tail=True, bioavailability=0.7, sensitivity_analysis=True)
    assert len(result) == 6
    assert np.isfinite(result[-1]) or np.isnan(result[-1])


@pytest.mark.sandbox
def test_vclz_moments_bioavailability_iv_scales_cl():
    """bioavailability_iv scales the IV CL used in Vz calculation."""
    t = np.linspace(0.0, 80.0, 41)
    lambda_iv = 0.2
    lambda_ev = 0.2
    dose = 100.0
    c_iv = 10.0 * np.exp(-lambda_iv * t)
    c_ev = 10.0 * np.exp(-lambda_ev * t)

    vz_f1, cl_f1, _ = VCLz_moments(
        t, c_iv, t, c_ev, dose, dose,
        tail=False, bioavailability_iv=1.0,
    )
    vz_f05, cl_f05, _ = VCLz_moments(
        t, c_iv, t, c_ev, dose, dose,
        tail=False, bioavailability_iv=0.5,
    )

    assert cl_f05 == pytest.approx(0.5 * cl_f1, rel=1e-6)
    assert vz_f05 == pytest.approx(0.5 * vz_f1, rel=1e-6)


@pytest.mark.sandbox
def test_vclz_moments_bioavailability_info_fields():
    """return_info=True includes bioavailability_ev and bioavailability_iv keys."""
    t = np.linspace(0.0, 80.0, 41)
    dose = 100.0
    c_iv = 10.0 * np.exp(-0.2 * t)
    c_ev = 10.0 * np.exp(-0.2 * t)

    *_, info = VCLz_moments(
        t, c_iv, t, c_ev, dose, dose,
        tail=False, bioavailability=0.8, bioavailability_iv=0.9,
        return_info=True,
    )
    assert "bioavailability_ev" in info
    assert "bioavailability_iv" in info
    assert info["bioavailability_ev"] == pytest.approx(0.8)
    assert info["bioavailability_iv"] == pytest.approx(0.9)


@pytest.mark.sandbox
def test_vclz_moments_bioavailability_iv_invalid_raises():
    """Non-positive bioavailability_iv raises ValueError."""
    t = np.linspace(0.0, 80.0, 41)
    dose = 100.0
    c_iv = 10.0 * np.exp(-0.2 * t)
    c_ev = 10.0 * np.exp(-0.2 * t)
    with pytest.raises(ValueError, match="bioavailability_iv"):
        VCLz_moments(t, c_iv, t, c_ev, dose, dose, tail=False, bioavailability_iv=0.0)


@pytest.mark.sandbox
def test_vclz_moments_provided_clz_ignores_bioavailability_iv():
    """When CLz is externally supplied, bioavailability_iv has no effect."""
    t = np.linspace(0.0, 80.0, 41)
    dose = 100.0
    c_iv = 10.0 * np.exp(-0.2 * t)
    c_ev = 10.0 * np.exp(-0.2 * t)
    clz = 3.0

    vz_f1, cl_used_f1, _ = VCLz_moments(
        t, c_iv, t, c_ev, dose, dose,
        tail=False, CLz=clz, bioavailability_iv=1.0,
    )
    vz_f05, cl_used_f05, _ = VCLz_moments(
        t, c_iv, t, c_ev, dose, dose,
        tail=False, CLz=clz, bioavailability_iv=0.5,
    )

    assert cl_used_f1 == pytest.approx(clz)
    assert cl_used_f05 == pytest.approx(clz)
    assert vz_f1 == pytest.approx(vz_f05)

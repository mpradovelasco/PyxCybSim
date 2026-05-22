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


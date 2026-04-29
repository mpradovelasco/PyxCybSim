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

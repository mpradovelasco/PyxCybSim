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


@pytest.mark.sandbox
def test_vclz_moments_terminal_iteration_and_sensitivity():
    t = np.linspace(0.0, 80.0, 41)
    dose = 100.0
    lambda_iv = 0.2
    lambda_ev = 0.05
    depot_to_plasma = 20.0

    c_iv = 10.0 * np.exp(-lambda_iv * t)
    c_ev = (dose / depot_to_plasma) * np.exp(-lambda_ev * t)

    vz, clz, flag, sensitivity = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose,
        dose,
        sensitivity_analysis=True,
    )

    expected_clz = dose / (10.0 / lambda_iv)
    expected_vz = expected_clz / lambda_ev - depot_to_plasma
    assert flag is False
    assert clz == pytest.approx(expected_clz, rel=1e-6)
    assert vz == pytest.approx(expected_vz, rel=1e-6)
    assert sensitivity["Vz"] == pytest.approx(0.0, abs=1e-10)
    assert sensitivity["CLz"] == pytest.approx(0.0, abs=1e-10)

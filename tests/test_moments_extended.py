import math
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


def _vclz_profiles(
    *,
    lambda_iv: float = 0.25,
    lambda_ev: float = 0.10,
    c0_iv: float = 10.0,
    c0_ev: float = 6.0,
):
    t = np.linspace(0.0, 48.0, 49)
    c_iv = c0_iv * np.exp(-lambda_iv * t)
    c_ev = c0_ev * np.exp(-lambda_ev * t)
    return t, c_iv, c_ev


def _vclz_profiles_with_absorption_default_cl():
    t = np.linspace(0.0, 48.0, 49)
    c_iv = 10.0 * np.exp(-0.25 * t)
    c_ev = 12.0 * (np.exp(-0.10 * t) - np.exp(-0.50 * t))
    return t, c_iv, c_ev


def _rectangular_eta_expected(lambda_ev: float, t_abs: float, t_lag: float = 0.0) -> float:
    x = lambda_ev * t_abs
    eta = math.expm1(x) / x
    return float(math.exp(lambda_ev * t_lag) * eta)


def _vss_ref_from_eta(clz: float, lambda_ev: float, s_ctrl: float, cp_z0: float, eta: float) -> float:
    return clz / lambda_ev - s_ctrl * eta / cp_z0


@pytest.mark.sandbox
def test_vclz_signature_keeps_legacy_shape_and_adds_no_max_iter():
    params = signature(VCLz_moments).parameters
    assert "max_iter" not in params
    for name in (
        "depot_effective_dose",
        "depot_shape",
        "depot_eta",
        "depot_t_abs",
        "depot_t_lag",
        "Vss_ref",
        "vss_anchor_mode",
        "eta_bolus_rtol",
        "eta_incompatible_tol",
        "enforce_vz_ge_vss",
        "fallback_to_vss",
    ):
        assert name in params


@pytest.mark.sandbox
def test_vclz_back_compatible_flipflop_bolus_correction_is_preserved():
    t, c_iv, c_ev = _vclz_profiles_with_absorption_default_cl()
    dose_ev = 100.0
    F = 0.7

    Vz, CL_used, flag, info = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev,
        bioavailability=F,
        return_info=True,
    )

    expected = CL_used / info["lambda_z_ev"] - F * dose_ev / info["cp_z0_ev"]
    assert flag is True
    assert float(Vz) == pytest.approx(float(expected), rel=1e-8)
    assert float(info["depot_to_plasma"]) == pytest.approx(float(F * dose_ev / info["cp_z0_ev"]), rel=1e-8)


@pytest.mark.sandbox
def test_vclz_aggregated_controlling_depots_use_effective_dose_without_extra_bioavailability():
    t, c_iv, c_ev = _vclz_profiles()
    CLz_known = 1.8
    S_ctrl = 70.0

    Vz, CL_used, flag, info = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev=None,
        CLz=CLz_known,
        depot_effective_dose=S_ctrl,
        return_info=True,
    )

    expected = CLz_known / info["lambda_z_ev"] - S_ctrl / info["cp_z0_ev"]
    assert flag is True
    assert CL_used == pytest.approx(CLz_known)
    assert float(Vz) == pytest.approx(float(expected), rel=1e-8)
    assert float(info["depot_effective_dose"]) == pytest.approx(S_ctrl)


@pytest.mark.sandbox
def test_vclz_rectangular_known_duration_uses_rectangular_eta():
    t, c_iv, c_ev = _vclz_profiles()
    CLz_known = 1.8
    S_ctrl = 70.0
    T_abs = 1.0
    T_lag = 0.25

    Vz, _, flag, info = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev=None,
        CLz=CLz_known,
        depot_effective_dose=S_ctrl,
        depot_shape="rectangular",
        depot_t_abs=T_abs,
        depot_t_lag=T_lag,
        return_info=True,
    )

    eta = _rectangular_eta_expected(info["lambda_z_ev"], T_abs, T_lag)
    expected = CLz_known / info["lambda_z_ev"] - S_ctrl * eta / info["cp_z0_ev"]
    assert flag is True
    assert info["depot_shape_used"] == "rectangular"
    assert info["eta_used"] == pytest.approx(eta, rel=1e-10)
    assert float(Vz) == pytest.approx(float(expected), rel=1e-8)


@pytest.mark.sandbox
def test_vclz_direct_eta_applies_requested_terminal_shape_factor():
    t, c_iv, c_ev = _vclz_profiles()
    CLz_known = 1.8
    S_ctrl = 70.0
    eta = 1.35

    Vz, _, flag, info = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev=None,
        CLz=CLz_known,
        depot_effective_dose=S_ctrl,
        depot_shape="eta",
        depot_eta=eta,
        return_info=True,
    )

    expected = CLz_known / info["lambda_z_ev"] - S_ctrl * eta / info["cp_z0_ev"]
    assert flag is True
    assert info["depot_shape_used"] == "eta"
    assert info["eta_used"] == pytest.approx(eta)
    assert float(Vz) == pytest.approx(float(expected), rel=1e-8)


@pytest.mark.sandbox
def test_vclz_vss_diagnostic_mode_reports_eta_without_overriding_requested_correction():
    t, c_iv, c_ev = _vclz_profiles()
    CLz_known = 1.8
    S_ctrl = 70.0
    eta_used = 1.35
    eta_vss_target = 1.1
    Vss_ref = _vss_ref_from_eta(CLz_known, 0.10, S_ctrl, 6.0, eta_vss_target)

    Vz, _, flag, info = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev=None,
        CLz=CLz_known,
        depot_effective_dose=S_ctrl,
        depot_shape="eta",
        depot_eta=eta_used,
        Vss_ref=Vss_ref,
        vss_anchor_mode="diagnostic",
        return_info=True,
    )

    expected = CLz_known / info["lambda_z_ev"] - S_ctrl * eta_used / info["cp_z0_ev"]
    assert flag is True
    assert info["theta_vss"] is not None
    assert info["eta_vss"] == pytest.approx(eta_vss_target, rel=1e-8)
    assert float(Vz) == pytest.approx(float(expected), rel=1e-8)
    assert float(Vz) != pytest.approx(Vss_ref)


@pytest.mark.sandbox
def test_vclz_vss_classify_bolus_uses_bolus_correction():
    t, c_iv, c_ev = _vclz_profiles()
    CLz_known = 1.8
    S_ctrl = 70.0
    eta_vss_target = 1.02
    Vss_ref = _vss_ref_from_eta(CLz_known, 0.10, S_ctrl, 6.0, eta_vss_target)

    Vz, _, flag, info = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev=None,
        CLz=CLz_known,
        depot_effective_dose=S_ctrl,
        Vss_ref=Vss_ref,
        vss_anchor_mode="classify",
        return_info=True,
    )

    expected = CLz_known / info["lambda_z_ev"] - S_ctrl / info["cp_z0_ev"]
    assert flag is True
    assert info["vss_anchor_classification"] == "bolus"
    assert info["depot_shape_used"] == "bolus"
    assert info["eta_used"] == pytest.approx(1.0)
    assert float(Vz) == pytest.approx(float(expected), rel=1e-8)


@pytest.mark.sandbox
def test_vclz_vss_classify_rectangular_uses_supplied_duration_not_forced_anchor():
    t, c_iv, c_ev = _vclz_profiles()
    CLz_known = 1.8
    S_ctrl = 70.0
    eta_vss_target = 1.3
    T_abs = 1.0
    Vss_ref = _vss_ref_from_eta(CLz_known, 0.10, S_ctrl, 6.0, eta_vss_target)

    Vz, _, flag, info = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev=None,
        CLz=CLz_known,
        depot_effective_dose=S_ctrl,
        Vss_ref=Vss_ref,
        vss_anchor_mode="classify",
        depot_t_abs=T_abs,
        return_info=True,
    )

    eta_used = _rectangular_eta_expected(info["lambda_z_ev"], T_abs)
    expected = CLz_known / info["lambda_z_ev"] - S_ctrl * eta_used / info["cp_z0_ev"]
    assert flag is True
    assert info["vss_anchor_classification"] == "rectangular"
    assert info["depot_shape_used"] == "rectangular"
    assert info["eta_used"] == pytest.approx(eta_used, rel=1e-10)
    assert float(Vz) == pytest.approx(float(expected), rel=1e-8)
    assert float(Vz) != pytest.approx(Vss_ref)


@pytest.mark.sandbox
def test_vclz_vss_classify_incompatible_eta_below_one_raises_or_falls_back():
    t, c_iv, c_ev = _vclz_profiles()
    CLz_known = 1.8
    S_ctrl = 70.0
    eta_vss_target = 0.8
    Vss_ref = _vss_ref_from_eta(CLz_known, 0.10, S_ctrl, 6.0, eta_vss_target)

    with pytest.raises(ValueError, match="Incompatible flip-flop correction"):
        VCLz_moments(
            t,
            c_iv,
            t,
            c_ev,
            dose_ev=None,
            CLz=CLz_known,
            depot_effective_dose=S_ctrl,
            Vss_ref=Vss_ref,
            vss_anchor_mode="classify",
        )

    Vz, _, flag, info = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev=None,
        CLz=CLz_known,
        depot_effective_dose=S_ctrl,
        Vss_ref=Vss_ref,
        vss_anchor_mode="classify",
        fallback_to_vss=True,
        return_info=True,
    )

    assert flag is True
    assert float(Vz) == pytest.approx(Vss_ref)
    assert info["fallback_used"] is True
    assert isinstance(info["fallback_reason"], str) and info["fallback_reason"]


@pytest.mark.sandbox
def test_vclz_non_flipflop_is_unaffected_by_new_depot_options():
    t, c_iv, c_ev = _vclz_profiles(lambda_ev=0.252)
    CLz_known = 1.8

    Vz, _, flag = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev=None,
        CLz=CLz_known,
        depot_effective_dose=70.0,
        depot_shape="rectangular",
        depot_t_abs=1.0,
        Vss_ref=6.0,
        vss_anchor_mode="classify",
        fallback_to_vss=True,
    )

    assert flag is False
    assert float(Vz) == pytest.approx(CLz_known / 0.252, rel=1e-6)


@pytest.mark.sandbox
def test_vclz_ev_faster_than_iv_remains_incompatible_even_with_fallback():
    t, c_iv, c_ev = _vclz_profiles(lambda_ev=0.35)

    with pytest.raises(ValueError, match="EV terminal slope is faster than IV terminal slope"):
        VCLz_moments(
            t,
            c_iv,
            t,
            c_ev,
            dose_ev=None,
            CLz=1.8,
            depot_effective_dose=70.0,
            Vss_ref=5.0,
            vss_anchor_mode="classify",
            depot_t_abs=1.0,
            fallback_to_vss=True,
        )


@pytest.mark.sandbox
def test_vclz_sensitivity_analysis_propagates_extended_flipflop_parameters():
    t, c_iv, c_ev = _vclz_profiles()
    kwargs = {
        "dose_ev": None,
        "CLz": 1.8,
        "depot_effective_dose": 70.0,
        "depot_shape": "rectangular",
        "depot_t_abs": 1.0,
    }

    Vz0, CL0, flag0 = VCLz_moments(t, c_iv, t, c_ev, **kwargs)
    Vz, CL_used, flag, sensitivity = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        sensitivity_analysis=True,
        **kwargs,
    )

    assert flag is flag0
    assert float(Vz) == pytest.approx(float(Vz0), rel=1e-10)
    assert float(CL_used) == pytest.approx(float(CL0), rel=1e-10)
    assert set(sensitivity) == {"Vz", "CL_used"}


@pytest.mark.sandbox
def test_vclz_return_info_makes_observable_semantics_and_clearance_provenance_explicit():
    t, c_iv, c_ev = _vclz_profiles_with_absorption_default_cl()

    _, _, _, info = VCLz_moments(
        t,
        c_iv,
        t,
        c_ev,
        dose_ev=100.0,
        bioavailability=0.7,
        return_info=True,
    )

    assert info["observable_semantics"] == "sampled_concentration_c_equals_C_A"
    assert info["clearance_observable_reference"] == "same_as_input_concentration"
    assert info["CLz_source"] == "ev_auc_estimate"
    assert info["CLz_terminal_validity"] == "not_guaranteed_for_general_C"
    assert info["c_obs_z0_ev"] == pytest.approx(info["cp_z0_ev"])


@pytest.mark.sandbox
def test_vclz_does_not_enforce_vz_ge_vss_by_default_for_general_observable():
    t, c_iv, c_ev = _vclz_profiles()
    kwargs = {
        "dose_ev": None,
        "CLz": 1.8,
        "depot_effective_dose": 70.0,
        "depot_shape": "eta",
        "depot_eta": 1.35,
        "Vss_ref": 7.5,
    }

    Vz, _, flag = VCLz_moments(t, c_iv, t, c_ev, **kwargs)
    assert flag is True
    assert float(Vz) < kwargs["Vss_ref"]

    with pytest.raises(ValueError, match="Vz is below Vss_ref"):
        VCLz_moments(t, c_iv, t, c_ev, enforce_vz_ge_vss=True, **kwargs)


@pytest.mark.sandbox
def test_vclz_rectangular_units_preserve_volume_and_clearance_units():
    t, c_iv, c_ev = _vclz_profiles()

    Vz, CL_used, flag = VCLz_moments(
        t * ureg.hour,
        c_iv * ureg.mg / ureg.L,
        t * ureg.hour,
        c_ev * ureg.mg / ureg.L,
        dose_ev=None,
        CLz=1.8 * ureg.L / ureg.hour,
        depot_effective_dose=70.0 * ureg.mg,
        depot_shape="rectangular",
        depot_t_abs=1.0 * ureg.hour,
    )

    assert flag is True
    assert Vz.check("[length] ** 3")
    assert CL_used.check("[length] ** 3 / [time]")

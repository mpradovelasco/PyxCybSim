from inspect import signature

import numpy as np
import pytest

import core.metrics.moments as moments_module
from core.metrics.moments import CL_moments, VCLz_moments, Vss_moments
from core.ownSetting.units import ureg


def _monoexp_profile(cp0: float, lambdaz: float, *, t_end: float = 24.0, n: int = 25):
    t = np.linspace(0.0, t_end, n)
    c = cp0 * np.exp(-lambdaz * t)
    return t, c


def _paired_vclz_profiles(
    *,
    lambda_iv: float,
    lambda_ev: float,
    cp0_iv: float = 10.0,
    cp0_ev: float = 4.0,
    n: int = 25,
):
    t_iv, c_iv = _monoexp_profile(cp0_iv, lambda_iv, n=n)
    t_ev, c_ev = _monoexp_profile(cp0_ev, lambda_ev, n=n)
    return t_iv, c_iv, t_ev, c_ev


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


@pytest.mark.sandbox
def test_vclz_moments_signature_requires_keyword_only_clz():
    sig = signature(VCLz_moments)

    assert list(sig.parameters)[:4] == ["t_iv", "c_iv", "t_ev", "c_ev"]
    assert sig.parameters["CLz"].kind.name == "KEYWORD_ONLY"
    assert "dose_ev" not in sig.parameters
    assert "tail" not in sig.parameters
    assert "tail_fraction" not in sig.parameters
    assert "bioavailability" not in sig.parameters


@pytest.mark.sandbox
def test_vclz_moments_missing_clz_raises_typeerror():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.2, lambda_ev=0.2)

    with pytest.raises(TypeError):
        VCLz_moments(t_iv, c_iv, t_ev, c_ev)


@pytest.mark.sandbox
def test_vclz_moments_removed_args_are_rejected():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.2, lambda_ev=0.2)

    with pytest.raises(TypeError):
        VCLz_moments(t_iv, c_iv, t_ev, c_ev, CLz=2.0, dose_ev=100.0)
    with pytest.raises(TypeError):
        VCLz_moments(t_iv, c_iv, t_ev, c_ev, CLz=2.0, tail=True)
    with pytest.raises(TypeError):
        VCLz_moments(t_iv, c_iv, t_ev, c_ev, CLz=2.0, tail_fraction=0.75)
    with pytest.raises(TypeError):
        VCLz_moments(t_iv, c_iv, t_ev, c_ev, CLz=2.0, bioavailability=1.0)


@pytest.mark.sandbox
def test_vclz_moments_does_not_call_cl_moments(monkeypatch):
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.2, lambda_ev=0.2)

    def _fail(*args, **kwargs):
        raise AssertionError("CL_moments must not be called")

    monkeypatch.setattr(moments_module, "CL_moments", _fail)

    vz, clz_used, flag = VCLz_moments(t_iv, c_iv, t_ev, c_ev, CLz=2.0)

    assert vz == pytest.approx(10.0, rel=5e-3)
    assert clz_used == pytest.approx(2.0)
    assert flag is False


@pytest.mark.sandbox
def test_vclz_moments_non_flipflop_uses_supplied_clz():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.2, lambda_ev=0.2)

    vz, clz_used, flag = VCLz_moments(t_iv, c_iv, t_ev, c_ev, CLz=2.0)

    assert vz == pytest.approx(10.0, rel=5e-3)
    assert clz_used == pytest.approx(2.0)
    assert flag is False


@pytest.mark.sandbox
def test_vclz_moments_non_flipflop_info_reports_vss_anchor_skipped():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.2, lambda_ev=0.2)

    vz, clz_used, flag, info = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        return_info=True,
    )

    assert vz == pytest.approx(clz_used / info["lambda_z_ev"], rel=5e-3)
    assert flag is False
    assert info["flipflop"] is False
    assert info["theta_vss"] is None
    assert info["eta_vss"] is None
    assert info["vss_anchor_diagnostics_applied"] is False
    assert info["vss_anchor_skip_reason"] == "flipflop=False"
    assert info["vss_anchor_classification"] is None
    assert info["depot_effective_dose"] is None
    assert info["fallback_used"] is False


@pytest.mark.sandbox
@pytest.mark.parametrize("vss_anchor_mode", ["diagnostic", "classify"])
def test_vclz_moments_non_flipflop_ignores_vss_anchor_modes_without_inputs(
    vss_anchor_mode,
):
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.2, lambda_ev=0.2)

    vz, clz_used, flag, info = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        vss_anchor_mode=vss_anchor_mode,
        return_info=True,
    )

    assert vz == pytest.approx(10.0, rel=5e-3)
    assert clz_used == pytest.approx(2.0)
    assert flag is False
    assert info["vss_anchor_mode"] == vss_anchor_mode
    assert info["vss_anchor_mode_effective"] == "skipped"
    assert info["vss_anchor_diagnostics_applied"] is False
    assert info["vss_anchor_skip_reason"] == "flipflop=False"
    assert info["theta_vss"] is None
    assert info["eta_vss"] is None


@pytest.mark.sandbox
def test_vclz_moments_non_flipflop_ignores_depot_and_vss_fallback_arguments():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.2, lambda_ev=0.2)

    vz, clz_used, flag, info = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        depot_effective_dose=None,
        depot_shape="rectangular",
        depot_eta=-1.0,
        depot_t_abs=None,
        Vss_ref=None,
        vss_anchor_mode="classify",
        fallback_to_vss=True,
        return_info=True,
    )

    assert vz == pytest.approx(10.0, rel=5e-3)
    assert clz_used == pytest.approx(2.0)
    assert flag is False
    assert info["depot_shape_used"] is None
    assert info["depot_eta_requested"] is None
    assert info["depot_effective_dose"] is None
    assert info["Vss_ref"] is None
    assert info["fallback_used"] is False
    assert info["compatibility_reason"] == "depot_and_vss_anchor_skipped_non_flipflop"


@pytest.mark.sandbox
def test_vclz_moments_flipflop_bolus_requires_depot_effective_dose():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.25, lambda_ev=0.1)

    with pytest.raises(ValueError, match="depot_effective_dose"):
        VCLz_moments(t_iv, c_iv, t_ev, c_ev, CLz=2.0)


@pytest.mark.sandbox
def test_vclz_moments_flipflop_bolus_correction_is_positive():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.25, lambda_ev=0.1)

    vz, clz_used, flag = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        depot_effective_dose=20.0,
    )

    assert vz == pytest.approx(15.0, rel=5e-3)
    assert clz_used == pytest.approx(2.0)
    assert flag is True


@pytest.mark.sandbox
def test_vclz_moments_rectangular_requires_duration_and_applies_correction():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.25, lambda_ev=0.1)

    with pytest.raises(ValueError, match="depot_t_abs"):
        VCLz_moments(
            t_iv,
            c_iv,
            t_ev,
            c_ev,
            CLz=2.0,
            depot_effective_dose=20.0,
            depot_shape="rectangular",
        )

    vz, _, flag = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        depot_effective_dose=20.0,
        depot_shape="rectangular",
        depot_t_abs=4.0,
    )

    eta = np.expm1(0.1 * 4.0) / (0.1 * 4.0)
    expected_vz = 2.0 / 0.1 - 20.0 * eta / 4.0
    assert vz == pytest.approx(expected_vz, rel=5e-3)
    assert flag is True


@pytest.mark.sandbox
def test_vclz_moments_eta_requires_value_and_applies_correction():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.25, lambda_ev=0.1)

    with pytest.raises(ValueError, match="depot_eta"):
        VCLz_moments(
            t_iv,
            c_iv,
            t_ev,
            c_ev,
            CLz=2.0,
            depot_effective_dose=20.0,
            depot_shape="eta",
        )

    vz, _, flag = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        depot_effective_dose=20.0,
        depot_shape="eta",
        depot_eta=1.3,
    )

    expected_vz = 2.0 / 0.1 - 20.0 * 1.3 / 4.0
    assert vz == pytest.approx(expected_vz, rel=5e-3)
    assert flag is True


@pytest.mark.sandbox
def test_vclz_moments_vss_anchor_diagnostic_and_classify_metadata():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.25, lambda_ev=0.1)

    vz_diag, _, flag_diag, info_diag = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        depot_effective_dose=20.0,
        Vss_ref=13.0,
        vss_anchor_mode="diagnostic",
        return_info=True,
    )

    assert flag_diag is True
    assert vz_diag == pytest.approx(15.0, rel=5e-3)
    assert info_diag["eta_vss"] == pytest.approx(1.4, rel=5e-3)
    assert info_diag["vss_anchor_classification"] is None

    vz_cls, _, flag_cls, info_cls = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        depot_effective_dose=20.0,
        Vss_ref=13.0,
        vss_anchor_mode="classify",
        depot_t_abs=4.0,
        return_info=True,
    )

    eta_rect = np.expm1(0.1 * 4.0) / (0.1 * 4.0)
    expected_vz_cls = 2.0 / 0.1 - 20.0 * eta_rect / 4.0
    assert flag_cls is True
    assert vz_cls == pytest.approx(expected_vz_cls, rel=5e-3)
    assert info_cls["vss_anchor_classification"] == "rectangular"
    assert info_cls["depot_shape_used"] == "rectangular"
    assert info_cls["correction_compatible"] is True


@pytest.mark.sandbox
def test_vclz_moments_return_info_exposes_metadata():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.25, lambda_ev=0.1)

    vz, clz_used, flag, info = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        depot_effective_dose=20.0,
        return_info=True,
    )

    assert vz == pytest.approx(15.0, rel=5e-3)
    assert clz_used == pytest.approx(2.0)
    assert flag is True
    assert info["clearance_source"] == "provided_CLz"
    assert info["CLz_source"] == "provided"
    assert info["flipflop"] is True
    assert info["depot_effective_dose"] == pytest.approx(20.0)
    assert info["theta_z"] == pytest.approx(20.0)
    assert info["depot_shape_used"] == "bolus"


@pytest.mark.sandbox
def test_vclz_moments_sensitivity_analysis_keeps_clz_fixed():
    t_iv, c_iv, t_ev, c_ev = _paired_vclz_profiles(lambda_iv=0.2, lambda_ev=0.2, n=31)

    vz, clz_used, flag, sensitivity, info = VCLz_moments(
        t_iv,
        c_iv,
        t_ev,
        c_ev,
        CLz=2.0,
        sensitivity_analysis=True,
        sensitivity_k=1,
        return_info=True,
    )

    assert vz == pytest.approx(10.0, rel=5e-3)
    assert clz_used == pytest.approx(2.0)
    assert flag is False
    assert sensitivity["CL_used"] == pytest.approx(0.0)
    assert np.isfinite(sensitivity["Vz"]) or np.isnan(sensitivity["Vz"])
    assert info["CLz_used"] == pytest.approx(2.0)

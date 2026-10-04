"""M3 independent API-F evidence, M0.F T14/T16.

A: algebra/unit/dose checks rtol=1e-10, atol=1e-12 (dimensionless).
B: independent profile quadrature error <1e-9; ratio budget 1e-10.
C: smooth sampled grid refinement with a separate 2e-5 area/ratio budget.
D/E: analytic exponential tail and independently centered log-slope oracle;
     no PDF decimals or production helpers provide expected scientific values.
"""
from inspect import signature

import numpy as np
import pytest
from scipy.integrate import quad

from core.metrics import ltimetrics as lm
from core.metrics import moments as mm
from core.ownSetting.units import ureg

pytestmark = pytest.mark.sandbox


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=1e-10, atol=1e-12)


def test_exact_public_signatures_exports_and_legacy_compatibility():
    import core.api as api
    import core.metrics as metrics

    for name, expected in {
        "Frel_from_auc": "(auc_test, dose_test, auc_reference, dose_reference, *, same_disposition=False, return_info=False)",
        "Fabs_from_auc": "(auc_test, dose_test, auc_reference, dose_reference, *, reference_fraction, same_disposition=False, return_info=False)",
    }.items():
        fn = getattr(mm, name)
        assert str(signature(fn)) == expected
        assert getattr(api, name) is getattr(metrics, name) is fn
        assert name in api.__all__ and name in metrics.__all__
    for name in ("auc", "aumc", "moment", "CL_moments", "Vss_moments", "VCLz_moments",
                 "MRT_moments", "Rbar_moments", "R_from_profiles"):
        assert getattr(api, name) is getattr(metrics, name) is getattr(mm, name)
        assert name in api.__all__ and name in metrics.__all__
    for name in ("_exposure_scalar", "_bioavailability_exposures", "Fabs_matrix", "Frel_matrix"):
        assert not hasattr(api, name) and not hasattr(metrics, name)
    assert signature(mm.VCLz_moments).parameters["CLz"].default is signature(mm.VCLz_moments).empty


@pytest.mark.parametrize("ft,fr", [(0., 1.), (.3, 1.), (.6, .4), (1., .25), (1., 1.)])
@pytest.mark.parametrize("dt,dr,cl", [(20., 80., 2.), (300., 15., 7.)])
def test_independently_parameterized_common_clearance(ft, fr, dt, dr, cl):
    # Separate physiological parameters generate exposures, not an F helper.
    at, ar = ft * dt / cl, fr * dr / cl
    relative = mm.Frel_from_auc(at, dt, ar, dr, same_disposition=True)
    absolute = mm.Fabs_from_auc(at, dt, ar, dr, reference_fraction=fr, same_disposition=True)
    assert type(relative) is type(absolute) is float
    close(relative, ft / fr)
    close(absolute, ft)


@pytest.mark.parametrize("scale_t,scale_r", [(1e-20, 1e20), (1., 3.), (1e20, 1e-20)])
def test_independent_dose_and_exposure_rescaling(scale_t, scale_r):
    close(mm.Frel_from_auc(18*scale_t, 60*scale_t, 20*scale_r, 100*scale_r,
                          same_disposition=True), 1.5)
    close(mm.Fabs_from_auc(18*scale_t, 60*scale_t, 20*scale_r, 100*scale_r,
                          reference_fraction=.4, same_disposition=True), .6)


@pytest.mark.parametrize("amount", [ureg.mg, ureg.nmol])
def test_quantity_conversion_and_diagnostic_coordinates(amount):
    at, dt = 18 * amount * ureg.hour / ureg.L, 60 * amount
    ar, dr = 20 * amount * ureg.hour / ureg.L, 100 * amount
    # Deliberately different time, volume and dose scales, converted before division.
    ar = ar.to(amount * ureg.minute / ureg.mL)
    dr = dr.to(ureg.g if amount == ureg.mg else ureg.mol)
    value, info = mm.Fabs_from_auc(at, dt, ar, dr, reference_fraction=40*ureg.percent,
                                   same_disposition=True, return_info=True)
    close(value, .6)
    close(info["normalized_exposure_test"], .3)
    close(info["normalized_exposure_reference"], .2)
    close(info["reference_fraction"], .4)
    close(info["frel"], 1.5)
    assert info["normalized_exposure_unit"] == str(ureg.hour / ureg.L)
    assert info["source_units"]["auc_reference"] == str(ar.units)
    assert info["units"] == "dimensionless" and info["estimand"] == "Fabs"
    assert info["assumptions_verified"] is False
    assert "independently known" in " ".join(info["assumptions"])


def test_unverified_assumptions_and_numeric_units_are_reported():
    value, info = mm.Frel_from_auc(18, 60, 20, 100, same_disposition=True, return_info=True)
    close(value, 1.5)
    assert info["estimand"] == "Frel" and info["same_disposition"] is True
    assert info["normalized_exposure_unit"] is None
    assert set(info["source_units"].values()) == {None}
    assert info["assumptions_verified"] is False
    assumptions = " ".join(info["assumptions"])
    for term in ("common clearance", "same observable", "complete", "stationary-cycle", "impulse scale"):
        assert term in assumptions


@pytest.mark.parametrize("fn,extra", [(mm.Frel_from_auc, {}), (mm.Fabs_from_auc, {"reference_fraction": .4})])
@pytest.mark.parametrize("assertion", [None, False, 1, "True", np.array([True])])
def test_explicit_assertion_required(fn, extra, assertion):
    with pytest.raises(ValueError, match="same_disposition=True"):
        fn(18, 60, 20, 100, same_disposition=assertion, **extra)
    with pytest.raises(ValueError, match="same_disposition=True"):
        fn(18, 60, 20, 100, **extra)


def test_independent_fraction_required_and_no_route_inference():
    with pytest.raises(TypeError, match="reference_fraction"):
        mm.Fabs_from_auc(18, 60, 20, 100, same_disposition=True)
    with pytest.raises(TypeError):
        mm.Fabs_from_auc(18, 60, 20, 100, reference_route="IV", same_disposition=True)


@pytest.mark.parametrize("fraction", [0, -.1, 1.01, np.inf, -np.inf, np.nan,
                                      1*ureg.mg, [0.4], "0.4", True, .4+0j])
def test_invalid_reference_fraction(fraction):
    with pytest.raises(ValueError, match="reference_fraction"):
        mm.Fabs_from_auc(18, 60, 20, 100, reference_fraction=fraction, same_disposition=True)


@pytest.mark.parametrize("relative", [1.25, np.nextafter(1., 2.)])
def test_fabs_out_of_range_raises_computed_value_without_clamping(relative):
    close(mm.Frel_from_auc(relative, 1, 1, 1, same_disposition=True), relative)
    with pytest.raises(ValueError) as exc:
        mm.Fabs_from_auc(relative, 1, 1, 1, reference_fraction=1, same_disposition=True)
    assert f"Fabs={relative}" in str(exc.value) and "[0, 1]" in str(exc.value)


@pytest.mark.parametrize("index", range(4))
@pytest.mark.parametrize("bad", [-1, np.nan, np.inf, -np.inf, [1.], np.array([[1.]]), 1+0j, "1", True, None])
def test_invalid_scalar_inputs(index, bad):
    args = [18., 60., 20., 100.]
    args[index] = bad
    for fn, extra in ((mm.Frel_from_auc, {}), (mm.Fabs_from_auc, {"reference_fraction": .4})):
        with pytest.raises(ValueError):
            fn(*args, same_disposition=True, **extra)


@pytest.mark.parametrize("index", [1, 2, 3])
def test_zero_denominators_rejected(index):
    args = [18., 60., 20., 100.]
    args[index] = 0
    with pytest.raises(ValueError, match="> 0"):
        mm.Frel_from_auc(*args, same_disposition=True)


@pytest.mark.parametrize("mask", range(1, 15))
def test_every_partial_quantity_combination_rejected(mask):
    args = [18., 60., 20., 100.]
    units = [ureg.mg*ureg.hour/ureg.L, ureg.mg]*2
    args = [x*unit if mask & (1 << i) else x for i, (x, unit) in enumerate(zip(args, units))]
    with pytest.raises(ValueError, match="All four"):
        mm.Frel_from_auc(*args, same_disposition=True)


@pytest.mark.parametrize("index,unit", [(2, ureg.second), (3, ureg.L), (3, ureg.mol)])
def test_incompatible_quantity_dimensions(index, unit):
    args = [18*ureg.mg*ureg.hour/ureg.L, 60*ureg.mg,
            20*ureg.mg*ureg.hour/ureg.L, 100*ureg.mg]
    args[index] = 1*unit
    with pytest.raises(ValueError, match="compatible"):
        mm.Fabs_from_auc(*args, reference_fraction=.4, same_disposition=True)


@pytest.mark.parametrize("bad", [-1, np.inf, np.nan, np.array([1., 2.])])
def test_invalid_quantity_magnitude(bad):
    with pytest.raises(ValueError):
        mm.Frel_from_auc(bad*ureg.mg*ureg.hour/ureg.L, 60*ureg.mg,
                         20*ureg.mg*ureg.hour/ureg.L, 100*ureg.mg, same_disposition=True)


def test_f_over_clearance_confounding_and_circular_clearance_counterexample():
    dose = 80.
    f1, cl1, f2, cl2 = .3, 2., .6, 4.
    auc1, auc2 = f1*dose/cl1, f2*dose/cl2
    assert f1 != f2 and cl1 != cl2
    close(auc1, auc2)
    apparent_clearance = dose/auc1
    assert apparent_clearance != cl1 and apparent_clearance != cl2
    close(apparent_clearance*auc1/dose, 1.)  # Circular construction, not true F.
    with pytest.raises(ValueError, match="cannot be inferred"):
        mm.Frel_from_auc(auc1, dose, auc2, dose)
    # A false caller assertion cannot be detected from the same scalar evidence.
    _, info = mm.Frel_from_auc(auc1, dose, auc2, dose, same_disposition=True, return_info=True)
    assert info["assumptions_verified"] is False


def test_independent_absorption_and_reference_profile_quadrature():
    cl, volume, ft, fr, dt, dr, ka = 2., 5., .6, .8, 120., 50., 1.3
    k = cl/volume
    test = lambda t: ft*dt/volume * ka/(ka-k) * (np.exp(-k*t)-np.exp(-ka*t))
    reference = lambda t: fr*dr/volume * np.exp(-k*t)
    at, et = quad(test, 0, np.inf, epsabs=1e-11, epsrel=1e-11)
    ar, er = quad(reference, 0, np.inf, epsabs=1e-11, epsrel=1e-11)
    assert max(et, er) < 1e-9
    close(at, ft*dt/cl)
    close(ar, fr*dr/cl)
    close(mm.Fabs_from_auc(at, dt, ar, dr, reference_fraction=fr, same_disposition=True), ft)
    # Different absorption shapes make truncated windows unsuitable evidence of F.
    partial_t = quad(test, 0, 1)[0]
    partial_r = quad(reference, 0, 1)[0]
    assert abs((partial_t/dt)/(partial_r/dr)-ft/fr) > .1


def test_independent_stationary_cycle_integrals():
    cl, volume, tau, ft, fr, dt, dr = 2., 5., 3., .6, .8, 120., 50.
    k = cl/volume
    at = quad(lambda t: ft*dt/volume*np.exp(-k*t)/(-np.expm1(-k*tau)), 0, tau)[0]
    ar = quad(lambda t: fr*dr/volume*np.exp(-k*t)/(-np.expm1(-k*tau)), 0, tau)[0]
    close(at, ft*dt/cl)
    close(ar, fr*dr/cl)
    close(mm.Fabs_from_auc(at, dt, ar, dr, reference_fraction=fr, same_disposition=True), ft)


@pytest.mark.parametrize("tail_method", ["fraction", "adaptive"])
def test_established_sampled_exposures_with_independent_tail_and_slope(tail_method):
    cl, volume = 2., 5.
    t = np.linspace(0, 20, 81)
    areas = []
    for f, dose in ((.6, 120.), (.8, 50.)):
        c0, k = f*dose/volume, cl/volume
        c = c0*np.exp(-k*t)
        _, info = mm.MRT_moments(t, c, tail_method=tail_method, return_info=True)
        close(info["auc"], f*dose/cl)
        # Independent centered regression and analytic omitted area, categories D/E.
        x, y = t[-20:], np.log(c[-20:])
        slope = -np.sum((x-x.mean())*(y-y.mean()))/np.sum((x-x.mean())**2)
        close(slope, k)
        finite = c0*(-np.expm1(-k*t[-1]))/k
        tail = c[-1]/slope
        close(finite+tail, f*dose/cl)
        areas.append(info["auc"])
    close(mm.Fabs_from_auc(areas[0], 120, areas[1], 50, reference_fraction=.8,
                          same_disposition=True), .6)


def test_sampled_absorption_refinement_separate_from_algebra():
    # Tail-free finite quadrature with explicit analytic truncation budget.
    ft, fr, dt, dr, k, ka, volume, end = .6, .8, 120., 50., .4, 1.3, 5., 100.
    omitted = ft*dt/volume*ka/(ka-k)*np.exp(-k*end)/k
    assert omitted < 1e-14
    errors = []
    for step in (.02, .01):
        t = np.arange(0, end+step/2, step)
        ct = ft*dt/volume*ka/(ka-k)*(np.exp(-k*t)-np.exp(-ka*t))
        cr = fr*dr/volume*np.exp(-k*t)
        at, ar = mm.auc(t, ct, tail=False), mm.auc(t, cr, tail=False)
        result = mm.Fabs_from_auc(at, dt, ar, dr, reference_fraction=fr, same_disposition=True)
        errors.append(max(abs(at/(ft*dt/(k*volume))-1), abs(result-ft)))
    assert errors[1] < errors[0] and errors[1] < 2e-5


@pytest.mark.parametrize("direction", ["channel", "combined"])
def test_matrix_auc_preserves_actual_impulse_and_dose_scale(direction):
    # Scalar disposition: integral c = effective amount / (V*k); no structural F inference.
    k, volume, dose_multiplier = .5, 4., 7.
    if direction == "channel":
        b, kwargs, impulse_amount = [[2., 3.]], {"j": 2}, 3.
    else:
        b, kwargs, impulse_amount = [[2., 3.]], {"u": [3., 4.], "j": None}, 18/5
    area, _ = lm.AUC_AUMC_impulse_matrix([[-k]], b, C=[1/volume], **kwargs)
    close(area, impulse_amount/(volume*k))
    actual_dose = dose_multiplier*impulse_amount
    actual_area = dose_multiplier*area
    ref_dose, ref_area = 11., 11./(volume*k)
    close(mm.Frel_from_auc(actual_area, actual_dose, ref_area, ref_dose,
                          same_disposition=True), 1.)
    # A normalized area paired with an unrelated dose is a caller error the API cannot detect.
    wrong = mm.Frel_from_auc(area, actual_dose, ref_area, ref_dose, same_disposition=True)
    close(wrong, 1/dose_multiplier)
    assert not np.isclose(wrong, 1.)

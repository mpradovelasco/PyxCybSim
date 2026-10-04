"""M0C scalar observations: independent exponential and amount-balance oracles.

All coefficients use coherent amount/output coordinates. Algebraic fixtures are
well conditioned; the budget is rtol=1e-10, atol=1e-12 in the stated output unit.
No production resolver/solve/eigenvector supplies an expected metric value.
"""
from inspect import Parameter, signature

import numpy as np
import pytest

from core.metrics import ltimetrics as lm
from core.ownSetting.units import ureg

pytestmark = pytest.mark.sandbox

K = np.array([[-2.0, 1.0], [1.0, -2.0]])
B = np.eye(2)
KA = 0.25
# Parallel depots in slots 3 and 4; default controlling slot 4 feeds state 1.
KEXT = np.array([
    [-2.0, 1.0, 0.0, KA],
    [1.0, -2.0, 0.5, 0.0],
    [0.0, 0.0, -0.5, 0.0],
    [0.0, 0.0, 0.0, -KA],
])
API = (
    "AUC_AUMC_impulse_matrix", "Vss_general_matrix", "Vss_channel_matrix",
    "Vz_no_flipflop_matrix", "Vz_flipflop_matrix", "CL_general_matrix",
    "CLz_general_matrix", "clearances_general_matrix",
)


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=1e-10, atol=1e-12)


def call(name, **kwargs):
    fn = getattr(lm, name)
    if name == "Vz_flipflop_matrix":
        return fn(KEXT, **kwargs)
    if name in ("Vz_no_flipflop_matrix", "CLz_general_matrix"):
        return fn(K, **kwargs)
    return fn(K, B, **kwargs)


def row_for(name, row):
    return [*row, 0.0, 0.0] if name == "Vz_flipflop_matrix" else row


def analytic_moments(a, b, c):
    # A1=((a+b)e^-t+(a-b)e^-3t)/2;
    # A2=((a+b)e^-t-(a-b)e^-3t)/2. Integrate e^-rt and t e^-rt.
    c1, c2 = c
    auc = (c1 + c2) * (a + b) / 2 + (c1 - c2) * (a - b) / 6
    aumc = (c1 + c2) * (a + b) / 2 + (c1 - c2) * (a - b) / 18
    return auc, aumc


@pytest.mark.parametrize("name", API)
@pytest.mark.parametrize("central", [1, 2])
def test_equivalent_c_and_legacy_selection(name, central):
    volume = "Vc" if name.startswith("Vz_") else "V1"
    c = [0.0, 0.0]
    c[central - 1] = 0.1
    legacy = call(name, **{volume: 10.0, "central_idx": central})
    explicit = call(name, C=row_for(name, c))
    close(explicit, legacy)
    if central == 1:
        close(call(name, **{volume: 10.0}), legacy)
        close(call(name, **{volume: 10.0, "central_idx": None}), legacy)


@pytest.mark.parametrize("name", API)
@pytest.mark.parametrize("c", [[0.1, 0.0], [0.0, 0.2], [0.1, 0.2]])
def test_all_apis_against_analytic_observations(name, c):
    auc, aumc = analytic_moments(1.0, 0.0, c)
    # Total amount is e^-t, integral 1; terminal eigenvector is (1,1).
    vz = 2.0 / sum(c)
    # Forced core distribution is proportional to (2-ka,1); exclude depots.
    vz_forced = (3.0 - KA) / (c[0] * (2.0 - KA) + c[1])
    expected = {
        "AUC_AUMC_impulse_matrix": (auc, aumc),
        "Vss_general_matrix": 1.0 / auc,
        "Vss_channel_matrix": 1.0 / auc,
        "Vz_no_flipflop_matrix": vz,
        "Vz_flipflop_matrix": vz_forced,
        "CL_general_matrix": 1.0 / auc,
        "CLz_general_matrix": vz,
        "clearances_general_matrix": (1.0 / auc, vz),
    }[name]
    row = row_for(name, c)
    close(call(name, C=row), expected)
    close(call(name, C=np.array([row])), expected)


@pytest.mark.parametrize("name", API)
@pytest.mark.parametrize("c", [[0.1, 0.0], [0.1, 0.2]])
@pytest.mark.parametrize("alpha", [1e-14, 1.0, 1e14])
def test_explicit_c_scaling_against_analytic_expectations(name, c, alpha):
    # Integrating the two exponentials gives AUC=(2*c1+c2)/3 and
    # AUMC=(5*c1+4*c2)/9 for input (1,0). Total area and dose are 1.
    auc = (2.0 * c[0] + c[1]) / 3.0
    aumc = (5.0 * c[0] + 4.0 * c[1]) / 9.0
    terminal = 2.0 / sum(c)  # eigenvector (1,1), elimination (1,1)
    forced = (3.0 - KA) / (c[0] * (2.0 - KA) + c[1])
    expected = {
        "AUC_AUMC_impulse_matrix": (auc, aumc),
        "Vss_general_matrix": 1.0 / auc,
        "Vss_channel_matrix": 1.0 / auc,
        "Vz_no_flipflop_matrix": terminal,
        "Vz_flipflop_matrix": forced,
        "CL_general_matrix": 1.0 / auc,
        "CLz_general_matrix": terminal,
        "clearances_general_matrix": (1.0 / auc, terminal),
    }[name]
    actual = np.asarray(call(name, C=alpha * np.array(row_for(name, c))))
    # Compare in the base output scale, so atol cannot hide tiny-value errors.
    restored = actual / alpha if name == "AUC_AUMC_impulse_matrix" else actual * alpha
    close(restored, expected)


@pytest.mark.parametrize("fn", [lm.CLz_general_matrix, lm.clearances_general_matrix])
@pytest.mark.parametrize("c", [[0.1, 0.0], [0.1, 0.2]])
@pytest.mark.parametrize("alpha", [1e-14, 1.0, 1e14])
def test_forced_clearance_c_scaling_preserves_balance(fn, c, alpha):
    # Noncentral route (0,1): scalar balance equations give w proportional
    # to (1,2-ka). Elimination (1,1) equals input + ka * total forced amount.
    forced = (3.0 - KA) / (c[0] + c[1] * (2.0 - KA))
    expected = forced if fn is lm.CLz_general_matrix else (3.0 / (c[0] + 2*c[1]), forced)
    actual = fn(K, B=B, j=2, ka=KA, C=alpha * np.array(c))
    close(alpha * np.asarray(actual), expected)


@pytest.mark.parametrize("fn", [lm.AUC_AUMC_impulse_matrix, lm.Vss_general_matrix,
                                lm.CL_general_matrix])
@pytest.mark.parametrize("bad_projection", ["negative", "nonfinite"])
def test_finite_admissible_c_still_rejects_invalid_projection(fn, bad_projection):
    if bad_projection == "negative":
        # A1=-t*exp(-t), A2=exp(-t): a stable but nonphysical signed exposure.
        k, b, c = [[-1., -1.], [0., -1.]], [0., 1.], [1., 0.]
    else:
        # Finite inputs, but C * integral(A) overflows: this is not a small C.
        k, b, c = [[-0.5]], [1.], [1e308]
    with np.errstate(over="ignore", invalid="ignore"):
        with pytest.raises(ValueError, match="C projection"):
            fn(k, b, C=c)


def test_legacy_small_positive_exposure_keeps_historical_eps_errors():
    volume = 1e14
    close(np.array(lm.AUC_AUMC_impulse_matrix(K, B, volume)) * volume, (2/3, 5/9))
    with pytest.raises(ZeroDivisionError, match="Denominator"):
        lm.Vss_general_matrix(K, B, volume)
    with pytest.raises(ValueError, match="AUC"):
        lm.CL_general_matrix(K, B, volume)


@pytest.mark.parametrize("name", API)
@pytest.mark.parametrize("bad", ["column", "rows", "width", "negative", "zero", "nan", "inf", "complex", "text"])
def test_invalid_observable_rejected_by_every_api(name, bad):
    n = 4 if name == "Vz_flipflop_matrix" else 2
    c = np.ones(n)
    if bad == "column":
        c = c[:, None]
    elif bad == "rows":
        c = np.ones((2, n))
    elif bad == "width":
        c = np.ones(n + 1)
    elif bad == "negative":
        c[0] = -1
    elif bad == "zero":
        c[:] = 0
    elif bad == "nan":
        c[0] = np.nan
    elif bad == "inf":
        c[0] = np.inf
    elif bad == "complex":
        c = c.astype(complex) + 1j
    else:
        c = ["1"] * n
    with pytest.raises(ValueError, match="C"):
        call(name, C=c)


@pytest.mark.parametrize("name", API)
@pytest.mark.parametrize("selector", ["volume", "central"])
def test_ambiguous_observable_rejected(name, selector):
    volume = "Vc" if name.startswith("Vz_") else "V1"
    kwargs = {volume: 10.0} if selector == "volume" else {"central_idx": 1}
    with pytest.raises(ValueError, match="Explicit C requires"):
        call(name, C=row_for(name, [0.1, 0.0]), **kwargs)


@pytest.mark.parametrize("name", API)
@pytest.mark.parametrize("volume", [None, 0.0, -1.0, np.nan, np.inf])
def test_legacy_requires_positive_finite_volume(name, volume):
    key = "Vc" if name.startswith("Vz_") else "V1"
    with pytest.raises(ValueError, match=key):
        call(name, **{key: volume})


@pytest.mark.parametrize("name", API)
@pytest.mark.parametrize("elementwise", [False, True])
def test_quantity_c_is_rejected_without_stripping(name, elementwise):
    row = row_for(name, [0.1, 0.2])
    c = [x / ureg.L for x in row] if elementwise else np.array(row) / ureg.L
    with pytest.raises(ValueError, match="without quantities"):
        call(name, C=c)


@pytest.mark.parametrize("c", [[0.1, 0.0], [0.0, 0.2], [0.1, 0.2]])
@pytest.mark.parametrize("direction,a,b", [({"j": 1}, 2.0, 0.0), ({"j": 2}, 0.0, 3.0),
                                         ({"u": [3.0, 4.0], "j": None}, 1.2, 2.4)])
def test_input_channel_and_l2_scale_are_independent_of_observation(c, direction, a, b):
    inputs = np.diag([2.0, 3.0])
    auc, aumc = analytic_moments(a, b, c)
    for scale in (1.0, 7.0):
        close(lm.AUC_AUMC_impulse_matrix(K, scale * inputs, C=c, **direction),
              (scale * auc, scale * aumc))
        close(lm.Vss_general_matrix(K, scale * inputs, C=c, **direction), (a + b) / auc)
        close(lm.CL_general_matrix(K, scale * inputs, C=c, **direction), (a + b) / auc)
    if "u" in direction:
        close(lm.AUC_AUMC_impulse_matrix(K, inputs, C=c, u=[30, 40], j=None), (auc, aumc))
    else:
        close(lm.Vss_channel_matrix(K, inputs, None, direction["j"], C=c), (a + b) / auc)


def test_lymph_input_with_central_free_observation_has_independent_oracle():
    # Small route fixture, not a replacement for the saved VdStudy model:
    # state order (free central,Lymph), input=Lymph; L=e^-t,
    # Ac=e^-t-e^-2t, so integral Ac=1/2 and integral t Ac=3/4.
    k = np.array([[-2.0, 1.0], [0.0, -1.0]])
    lymph = np.array([[0.0], [1.0]])
    close(lm.AUC_AUMC_impulse_matrix(k, lymph, C=[0.1, 0.0]), (0.05, 0.075))
    close(lm.Vss_general_matrix(k, lymph, C=[0.1, 0.0]), 30.0)
    close(lm.CL_general_matrix(k, lymph, C=[0.1, 0.0]), 20.0)
    close(lm.Vss_general_matrix(k, lymph, 10.0), 30.0)


@pytest.mark.parametrize("fn", [lm.AUC_AUMC_impulse_matrix, lm.Vss_general_matrix,
                                lm.Vss_channel_matrix, lm.CL_general_matrix,
                                lm.clearances_general_matrix])
def test_unreachable_observable_is_an_explicit_error(fn):
    with pytest.raises(ValueError, match="C projection"):
        fn(np.diag([-1.0, -2.0]), [1.0, 0.0], C=[0.0, 1.0])


def test_legacy_zero_exposure_errors_are_preserved():
    k = np.diag([-1.0, -2.0])
    close(lm.AUC_AUMC_impulse_matrix(k, [0.0, 1.0], 10.0), (0.0, 0.0))
    with pytest.raises(ZeroDivisionError, match="Denominator"):
        lm.Vss_general_matrix(k, [0.0, 1.0], 10.0)
    with pytest.raises(ValueError, match="AUC"):
        lm.CL_general_matrix(k, [0.0, 1.0], 10.0)


@pytest.mark.parametrize("c", [[0.1, 0.0], [0.0, 0.2], [0.1, 0.2]])
@pytest.mark.parametrize("direction,a,b", [({"j": 2}, 0.0, 3.0),
                                         ({"u": [3.0, 4.0], "j": None}, 1.2, 2.4)])
def test_forced_clearance_preserves_dynamic_balance(c, direction, a, b):
    # Solve the two scalar balance equations by elimination, independently.
    den = (1.0 - KA) * (3.0 - KA)
    w1, w2 = ((2.0 - KA) * a + b) / den, (a + (2.0 - KA) * b) / den
    exposure = c[0] * w1 + c[1] * w2
    expected = (a + b + KA * (w1 + w2)) / exposure
    auc, _ = analytic_moments(a, b, c)
    for scale in (1.0, 7.0):
        inputs = scale * np.diag([2.0, 3.0])
        close(lm.CLz_general_matrix(K, C=c, ka=KA, B=inputs, **direction), expected)
        close(lm.clearances_general_matrix(K, inputs, C=c, ka=KA, **direction),
              ((a + b) / auc, expected))
    assert not np.isclose(expected, KA * (w1 + w2) / exposure)
    if c == [0.1, 0.0]:
        close(lm.CLz_general_matrix(K, 10.0, ka=KA, B=np.diag([2., 3.]), **direction), expected)


@pytest.mark.parametrize("fn", [lm.Vz_no_flipflop_matrix, lm.CLz_general_matrix])
@pytest.mark.parametrize("k,c", [(np.diag([-1., -2.]), [0., 1.]),
                                 (-np.eye(2), [1., 1.]),
                                 (np.array([[-1., 1.], [0., -1.]]), [1., 0.])])
def test_terminal_unobservable_or_degenerate_is_rejected(fn, k, c):
    with pytest.raises(ValueError, match="C projection|simple real dominant"):
        fn(k, C=c)


@pytest.mark.parametrize("c", [[0.1, 0., 1., 0.], [0.1, 0., 0., 1.], [0.1, 0.]])
@pytest.mark.parametrize("depot", [3, 4])
def test_flipflop_requires_full_width_and_zero_on_every_depot(c, depot):
    with pytest.raises(ValueError, match="depot|shape"):
        lm.Vz_flipflop_matrix(KEXT, C=c, depot_idx=depot)


@pytest.mark.parametrize("depot,expected", [(3, 2.5 / 0.4), (4, 2.75 / 0.375)])
def test_flipflop_validates_only_selected_parallel_route(depot, expected):
    # Core decay 1; depot 3 has ka=.5 and depot 4 ka=.25. Selecting 3 must
    # ignore the slower unselected 4. Balance gives w proportional to
    # (1,1.5) for route 3 and (1.75,1) for route 4; C=(.1,.2,0,0).
    close(lm.Vz_flipflop_matrix(KEXT, C=[0.1, 0.2, 0., 0.], depot_idx=depot), expected)


def test_flipflop_unselected_tied_depot_does_not_degenerate_selected_route():
    tied = KEXT.copy()
    tied[2, 2] = -KA
    # The selected route still has the simple eigenvalues -.25, -1, -3.
    close(lm.Vz_flipflop_matrix(tied, C=[0.1, 0.2, 0., 0.]), 2.75 / 0.375)


def test_flipflop_projects_with_existing_core_mask_after_state_permutation():
    order = [2, 1, 3, 0]
    c = np.array([0.1, 0.2, 0., 0.])[order]
    close(lm.Vz_flipflop_matrix(KEXT[np.ix_(order, order)], C=c, depot_idx=3),
          (3.0 - KA) / (0.1 * (2.0 - KA) + 0.2))


@pytest.mark.parametrize("ka", [1.0, 1.5])
@pytest.mark.parametrize("depot", [3, 4])
def test_explicit_forced_mode_rejects_resonance_or_nonterminal_rate(ka, depot):
    with pytest.raises(ValueError, match="simple real dominant"):
        lm.CLz_general_matrix(K, C=[0.1, 0.2], B=B, ka=ka)
    kext = KEXT.copy()
    kext[depot - 1, depot - 1] = -ka
    with pytest.raises(ValueError, match="simple real dominant"):
        lm.Vz_flipflop_matrix(kext, C=[0.1, 0.2, 0., 0.], depot_idx=depot)


def test_forced_zero_projection_is_rejected():
    with pytest.raises(ValueError, match="C projection"):
        lm.CLz_general_matrix(np.diag([-1., -2.]), C=[0., 1.], B=[1., 0.], ka=0.25)


def test_flipflop_unobservable_core_is_rejected():
    kext = np.zeros((5, 5))
    kext[:2, :2] = K
    kext[2:4, 2:4] = K
    kext[4, 4] = -KA
    kext[0, 4] = KA
    with pytest.raises(ValueError, match="C projection"):
        lm.Vz_flipflop_matrix(kext, C=[0., 0., 1., 0., 0.])


@pytest.mark.parametrize("c", [[0.25], [[0.25]]])
def test_one_state_numeric_row(c):
    # A=2 exp(-2t); area=1, first moment=1/2, terminal volume=4.
    close(lm.AUC_AUMC_impulse_matrix([[-2.]], [[2.]], C=c), (0.25, 0.125))
    close(lm.Vss_general_matrix([[-2.]], [[2.]], C=c), 4.0)
    close(lm.CL_general_matrix([[-2.]], [[2.]], C=c), 8.0)
    close(lm.Vz_no_flipflop_matrix([[-2.]], C=c), 4.0)
    close(lm.CLz_general_matrix([[-2.]], C=c), 8.0)


@pytest.mark.parametrize("name", API)
def test_quantity_legacy_inputs_and_numeric_c_keep_numeric_returns(name):
    fn = getattr(lm, name)
    k = KEXT if name == "Vz_flipflop_matrix" else K
    args = [k / ureg.hour]
    if name not in ("Vz_flipflop_matrix", "Vz_no_flipflop_matrix", "CLz_general_matrix"):
        args.append(B * ureg.dimensionless)
    close(fn(*args, 10.0 * ureg.L), call(name, C=row_for(name, [0.1, 0.])))
    close(fn(*args, C=row_for(name, [0.1, 0.])), call(name, C=row_for(name, [0.1, 0.])))


def test_clz_rate_unit_behavior_is_preserved():
    c = [0.1, 0.2]
    expected = (3.0 - KA) / (c[0] * (2.0 - KA) + c[1])
    close(lm.CLz_general_matrix(K / ureg.hour, C=c, B=B, ka=6 / ureg.day), expected)
    close(lm.CLz_general_matrix(K, C=c, B=B, ka=6 / ureg.day, rate_unit=1 / ureg.hour), expected)
    with pytest.raises(ValueError, match="rate_unit"):
        lm.CLz_general_matrix(K, C=c, B=B, ka=6 / ureg.day)
    # Preserve the documented wrapper boundary: K is stripped before CLz.
    with pytest.raises(ValueError, match="rate_unit"):
        lm.clearances_general_matrix(K / ureg.hour, B, C=c, ka=6 / ureg.day)
    close(lm.clearances_general_matrix(K / ureg.hour, B, C=c, ka=6 / ureg.day,
                                      rate_unit=1 / ureg.hour), (7.5, expected))


@pytest.mark.parametrize("fn", [lm.AUC_AUMC_impulse_matrix, lm.Vss_general_matrix, lm.CL_general_matrix])
def test_new_physical_path_rejects_invalid_system_or_input(fn):
    for k, b in [(np.diag([0., -1.]), [1., 0.]), (np.diag([1., -1.]), [1., 0.]),
                 (K, [-1., 2.]), (K, [0., 0.])]:
        with pytest.raises(ValueError):
            fn(k, b, C=[0.1, 0.2])
    with pytest.raises(ValueError, match="exactly one"):
        fn(K, B, C=[0.1, 0.2], u=[1., 0.])


@pytest.mark.parametrize("name,expected", [
    ("AUC_AUMC_impulse_matrix", "(K, B, V1=None, *, C=None, central_idx=None, u=None, j=1, eps=1e-12)"),
    ("Vss_general_matrix", "(K, B, V1=None, *, C=None, central_idx=None, u=None, j=1, eps=1e-12)"),
    ("Vss_channel_matrix", "(K, B, V1=None, j=1, *, C=None, central_idx=None, eps=1e-12)"),
    ("Vz_no_flipflop_matrix", "(K, Vc=None, *, C=None, central_idx=None, eps=1e-12, imag_tol=1e-10, require_real_terminal=True)"),
    ("Vz_flipflop_matrix", "(K_ext, Vc=None, *, C=None, central_idx=None, depot_idx=None, eps=1e-12, rcond=1e-12, check_structure=True)"),
    ("CL_general_matrix", "(K, B, V1=None, *, C=None, central_idx=None, u=None, j=1, eps=1e-12)"),
    ("CLz_general_matrix", "(K, V1=None, *, C=None, central_idx=None, ka=None, B=None, u=None, j=1, eps=1e-12, imag_tol=1e-10, check_convention=True, require_real_terminal=True, rate_unit=None)"),
    ("clearances_general_matrix", "(K, B, V1=None, *, C=None, central_idx=None, u=None, j=1, ka=None, eps=1e-12, imag_tol=1e-10, check_convention=True, require_real_terminal=True, rate_unit=None)"),
])
def test_approved_api_c_signature(name, expected):
    sig = signature(getattr(lm, name))
    sig = sig.replace(parameters=[p.replace(annotation=Parameter.empty) for p in sig.parameters.values()],
                      return_annotation=Parameter.empty)
    assert str(sig) == expected

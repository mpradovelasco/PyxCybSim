from __future__ import annotations

import numpy as np
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

from core.ownSetting.units import ureg
from core.models_py.linmodels import LinMatrices, LinModel
from core.models_py.nolinmodels import NonLinModel
from core.models_py.hybridmodels import HybridLinNLModel
from core.scenarios.engines.simulation_manager import SimulationManager, SimJob, SimSpec
from core.scenarios.engines.simulation_manager_nl import (
    SimulationManagerNL,
    SimJobNL,
    SimSpecNL,
)
from core.scenarios.engines.simulation_manager_split import (
    SimulationManagerSplit,
    SimJobSplit,
    SplitSpec,
)
from core.scenarios.grouping import grouping_by_regimen_for_runner
from core.scenarios.sweeps import Case
from core.scenarios.input_options import InputOptions
from core.scenarios.dose_events import DoseEvent


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------


def _q(value, unit):
    return value * unit


class _Params:
    pass


def _build_lin_mats(_params):
    K = np.array([[0.0]], dtype=float)
    B = np.array([[1.0]], dtype=float)
    meta = {
        "t_unit": ureg.day,
        "A_unit": ureg.milligram,
        # Intentionally omit u_unit in some tests to exercise fallback A/t.
        "state_names": ("A1",),
        "input_names": ("u1",),
    }
    return LinMatrices(K=K, B=B, meta=meta)


LIN_MODEL = LinModel(
    name="lin_u_units_e2e",
    params=_Params(),
    builder=_build_lin_mats,
    state_names=("A1",),
    input_names=("u1",),
)


# Pure-input non-linear model: dA/dt = u(t)
def _build_nl_rhs(_params):
    def rhs_user(A, t, u):
        return np.asarray([u[0]], dtype=float)

    meta = {
        "t_unit": ureg.day,
        "A_unit": ureg.milligram,
        "state_names": ("A1",),
        "input_names": ("u1",),
    }
    return rhs_user, meta


NL_MODEL = NonLinModel(
    name="nl_u_units_e2e",
    params=_Params(),
    builder=_build_nl_rhs,
    state_names=("A1",),
    input_names=("u1",),
    u_dim=1,
)


# Hybrid model with zero nonlinear correction: split result should match linear.
def _build_hybrid(_params):
    mats = _build_lin_mats(_params)

    def g(A, t, u):
        return np.zeros_like(A)

    return mats, g


HYBRID_MODEL = HybridLinNLModel(
    name="hybrid_u_units_e2e",
    params=_Params(),
    builder=_build_hybrid,
    state_names=("A1",),
    input_names=("u1",),
)


# -----------------------------------------------------------------------------
# Direct manager end-to-end tests
# -----------------------------------------------------------------------------


def test_simulation_manager_linear_uses_A_over_t_fallback_for_quantity_u():
    mgr = SimulationManager(LIN_MODEL, backend="serial")
    spec = SimSpec(
        t=_q(np.array([0.0, 0.5, 1.0]), ureg.day),
        A0=_q(np.array([0.0]), ureg.milligram),
        u=lambda t: _q(1.0, ureg.milligram / ureg.hour),
        method="odeint",
    )
    res = mgr.run_one(spec)

    # 1 mg/h = 24 mg/day, and dA/dt = u with A(0)=0 => A(1 day)=24 mg.
    A = np.asarray(res.A.to(ureg.milligram).magnitude, dtype=float)
    np.testing.assert_allclose(A[:, 0], [0.0, 12.0, 24.0], rtol=1e-6, atol=1e-6)



def test_simulation_manager_nl_uses_same_canonical_conversion_for_quantity_u():
    mgr = SimulationManagerNL(NL_MODEL, backend="serial")
    spec = SimSpecNL(
        t=_q(np.array([0.0, 0.5, 1.0]), ureg.day),
        A0=_q(np.array([0.0]), ureg.milligram),
        u=lambda t: _q(1.0, ureg.milligram / ureg.hour),
        method="odeint",
        odeint_kwargs={"rtol": 1e-10, "atol": 1e-12, "mxstep": 5000},
    )
    res = mgr.run_one(spec)

    A = np.asarray(res.A.to(ureg.milligram).magnitude, dtype=float)
    np.testing.assert_allclose(A[:, 0], [0.0, 12.0, 24.0], rtol=1e-6, atol=1e-6)



def test_simulation_manager_split_uses_A_over_t_fallback_for_quantity_u():
    mgr = SimulationManagerSplit(HYBRID_MODEL, backend="serial")
    spec = SplitSpec(
        t=_q(np.array([0.0, 0.5, 1.0]), ureg.day),
        A0=_q(np.array([0.0]), ureg.milligram),
        u=lambda t: _q(1.0, ureg.milligram / ureg.hour),
        method="zoh",
        zoh_policy="uniform",
        dt=_q(0.25, ureg.day),
        nl_method="heun",
        nl_substeps=1,
        nl_clip_nonneg=True,
    )
    res = mgr.run_one(spec)

    A = np.asarray(res.A.to(ureg.milligram).magnitude, dtype=float)
    np.testing.assert_allclose(A[:, 0], [0.0, 12.0, 24.0], rtol=1e-6, atol=1e-6)


# -----------------------------------------------------------------------------
# Cross-manager consistency
# -----------------------------------------------------------------------------


def test_linear_and_split_match_when_hybrid_nonlinear_term_is_zero():
    t = _q(np.array([0.0, 0.25, 0.5, 0.75, 1.0]), ureg.day)
    A0 = _q(np.array([0.0]), ureg.milligram)
    u = lambda tt: _q(2.0, ureg.milligram / ureg.hour)

    mgr_lin = SimulationManager(LIN_MODEL, backend="serial")
    mgr_split = SimulationManagerSplit(HYBRID_MODEL, backend="serial")

    res_lin = mgr_lin.run_one(
        SimSpec(t=t, A0=A0, u=u, method="odeint"),
    )
    res_split = mgr_split.run_one(
        SplitSpec(
            t=t,
            A0=A0,
            u=u,
            method="zoh",
            zoh_policy="uniform",
            dt=_q(0.25, ureg.day),
            nl_method="heun",
            nl_substeps=1,
        ),
    )

    A_lin = np.asarray(res_lin.A.to(ureg.milligram).magnitude, dtype=float)
    A_split = np.asarray(res_split.A.to(ureg.milligram).magnitude, dtype=float)
    np.testing.assert_allclose(A_split, A_lin, rtol=1e-8, atol=1e-8)


# -----------------------------------------------------------------------------
# Event-compilation + grouped execution paths
# -----------------------------------------------------------------------------


def test_grouping_builder_linear_regimen_uses_derived_u_unit_for_infusion_events():
    mgr = SimulationManager(LIN_MODEL, backend="serial")
    base_spec = SimSpec(
        t=_q(np.array([0.0, 0.25, 0.5, 1.0]), ureg.day),
        A0=_q(np.array([0.0]), ureg.milligram),
        u=0.0,
        method="zoh",
        zoh_policy="exact_pwconst",
    )

    events = [
        DoseEvent(
            time=0.0,
            cmt=1,
            rate=1.0,
            tinf=6.0,
            amt=6.0,
            time_unit="hour",
            rate_unit="milligram / hour",
            amt_unit="milligram",
        )
    ]
    case = Case(overrides={}, meta={"dose_events": events, "dose_input_options": InputOptions()})

    policy = grouping_by_regimen_for_runner(
        engine_kind="lin",
        mgr=mgr,
        cases=[case],
        sim_spec=base_spec,
    )
    key = policy.group_key(case)
    spec_group = policy.group_spec_builder(key, base_spec)

    assert spec_group.u_change_times is not None
    times = np.asarray(spec_group.u_change_times, dtype=float)
    assert np.any(np.isclose(times, 0.0, atol=1e-12))
    assert np.any(np.isclose(times, 0.25, atol=1e-12))

    # El builder runner-aware añade canales de evento y amplía B
    assert spec_group.B_override is not None
    assert np.asarray(spec_group.B_override).shape[1] == 2

    # Validación fuerte en puntos interiores, no en discontinuidades
    u_mid = np.asarray(spec_group.u(0.1), dtype=float).reshape(-1)    # dentro de infusión
    u_after = np.asarray(spec_group.u(0.3), dtype=float).reshape(-1)  # después de infusión

    assert u_mid.shape == (2,)
    assert u_after.shape == (2,)

    # canal base + canal de evento añadido
    np.testing.assert_allclose(u_mid, [0.0, 24.0], rtol=0, atol=1e-12)
    np.testing.assert_allclose(u_after, [0.0, 0.0], rtol=0, atol=1e-12)
    


def test_grouping_builder_nl_regimen_merges_base_u_and_events_in_same_canonical_space():
    mgr = SimulationManagerNL(NL_MODEL, backend="serial")
    base_spec = SimSpecNL(
        t=_q(np.array([0.0, 0.5, 1.0]), ureg.day),
        A0=_q(np.array([0.0]), ureg.milligram),
        u=lambda t: _q(1.0, ureg.milligram / ureg.hour),
        method="odeint",
        odeint_kwargs={"rtol": 1e-10, "atol": 1e-12, "mxstep": 5000},
    )

    events = [
        DoseEvent(
            time=0.5,
            cmt=1,
            rate=2.0,
            tinf=12.0,
            amt=24.0,
            time_unit="hour",
            rate_unit="milligram / hour",
            amt_unit="milligram",
        )
    ]
    case = Case(overrides={}, meta={"dose_events": events, "dose_input_options": InputOptions()})

    policy = grouping_by_regimen_for_runner(
        engine_kind="nl",
        mgr=mgr,
        cases=[case],
        sim_spec=base_spec,
    )
    key = policy.group_key(case)
    spec_group = policy.group_spec_builder(key, base_spec)

    # Base u = 24 mg/day. Event contribution = +48 mg/day between 0.5h and 12.5h.
    ufun = spec_group.u
    before = np.asarray(ufun(0.0), dtype=float).reshape(-1)
    during = np.asarray(ufun(0.5 / 24.0), dtype=float).reshape(-1)
    after = np.asarray(ufun(12.5 / 24.0), dtype=float).reshape(-1)

    np.testing.assert_allclose(before, [24.0], rtol=0, atol=1e-10)
    np.testing.assert_allclose(during, [72.0], rtol=0, atol=1e-10)
    np.testing.assert_allclose(after, [24.0], rtol=0, atol=1e-10)


# -----------------------------------------------------------------------------
# State jumps remain in canonical amount units when input-rate unit is derived
# -----------------------------------------------------------------------------


def test_grouping_builder_linear_bolus_state_jump_uses_canonical_amount_unit():
    mgr = SimulationManager(LIN_MODEL, backend="serial")
    base_spec = SimSpec(
        t=_q(np.array([0.0, 0.5, 1.0]), ureg.day),
        A0=_q(np.array([0.0]), ureg.milligram),
        u=0.0,
        method="zoh",
        zoh_policy="exact_pwconst",
    )

    events = [
        DoseEvent(
            time=12.0,
            cmt=1,
            amt=3.0,
            time_unit="hour",
            amt_unit="milligram",
        )
    ]
    case = Case(
        overrides={},
        meta={
            "dose_events": events,
            "dose_input_options": InputOptions(bolus_mode="state_jump"),
        },
    )

    policy = grouping_by_regimen_for_runner(
        engine_kind="lin",
        mgr=mgr,
        cases=[case],
        sim_spec=base_spec,
    )
    key = policy.group_key(case)
    spec_group = policy.group_spec_builder(key, base_spec)

    assert spec_group.state_jumps is not None
    assert len(spec_group.state_jumps) == 1
    tj, dv = spec_group.state_jumps[0]
    assert tj == pytest.approx(12.0 / 24.0)
    np.testing.assert_allclose(np.asarray(dv, dtype=float), [3.0], rtol=0, atol=1e-12)


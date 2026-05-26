from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

from core.models_py.linmodels import LinMatrices, LinModel
from core.models_py.nolinmodels import NonLinModel
from core.models_py.hybridmodels import HybridLinNLModel
from core.ownSetting.units import ureg
from core.scenarios.dose_events import DoseEvent
from core.scenarios.grouping import (
    build_sim_spec_from_regimen,
    group_key_from_regimen,
    make_regimen_group_spec_builder,
)
from core.scenarios.input_options import InputOptions
from core.scenarios.input_compiler import compile_from_events
from core.scenarios.sweeps import Case
from core.scenarios.engines.simulation_manager import SimSpec, SimulationManager
from core.scenarios.engines.simulation_manager_nl import SimJobNL, SimSpecNL, SimulationManagerNL
from core.scenarios.engines.simulation_manager_split import SimJobSplit, SplitSpec, SimulationManagerSplit


@dataclass(frozen=True)
class OneCompParams:
    k: float = 0.0


@dataclass(frozen=True)
class ZeroParams:
    dummy: float = 0.0


def _lin_builder(p: OneCompParams) -> LinMatrices:
    return LinMatrices(
        K=np.array([[-float(p.k)]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={
            "t_unit": ureg.h,
            "A_unit": ureg.mg,
            "u_unit": ureg.mg / ureg.h,
        },
    )


def _nl_builder(p: OneCompParams):
    k = float(p.k)

    def rhs(A: np.ndarray, t: float, u: np.ndarray):
        return np.array([-k * float(A[0]) + float(u[0])], dtype=float)

    meta = {
        "t_unit": ureg.h,
        "A_unit": ureg.mg,
        "u_unit": ureg.mg / ureg.h,
        "u_dim": 1,
    }
    return rhs, meta


def _hybrid_builder(p: OneCompParams):
    mats = _lin_builder(p)

    def g(A: np.ndarray, t: float, u: np.ndarray):
        return np.zeros_like(A, dtype=float)

    return mats, g


@pytest.fixture
def lin_model() -> LinModel:
    return LinModel(
        name="one_comp_linear",
        params=OneCompParams(k=1.0),
        builder=_lin_builder,
        state_names=("A",),
        input_names=("u",),
    )


@pytest.fixture
def lin_model_no_elim() -> LinModel:
    return LinModel(
        name="one_comp_linear_zero",
        params=OneCompParams(k=0.0),
        builder=_lin_builder,
        state_names=("A",),
        input_names=("u",),
    )


@pytest.fixture
def nl_model() -> NonLinModel:
    return NonLinModel(
        name="one_comp_nl",
        params=OneCompParams(k=1.0),
        builder=_nl_builder,
        state_names=("A",),
        input_names=("u",),
        u_dim=1,
    )


@pytest.fixture
def hybrid_model() -> HybridLinNLModel:
    return HybridLinNLModel(
        name="one_comp_hybrid",
        params=OneCompParams(k=0.0),
        builder=_hybrid_builder,
        state_names=("A",),
        input_names=("u",),
    )


def _assert_qty_close(x, y, unit, *, rtol=1e-8, atol=1e-10):
    np.testing.assert_allclose(x.to(unit).magnitude, y.to(unit).magnitude, rtol=rtol, atol=atol)


def test_linear_manager_infers_output_unit_from_A0(lin_model: LinModel):
    mgr = SimulationManager(lin_model, backend="serial")
    t = np.array([0.0, 1.0, 2.0]) * ureg.h
    A0 = np.array([1000.0]) * ureg.ug
    spec = SimSpec(t=t, A0=A0, u=0.0, method="odeint")

    res = mgr.run_one({}, spec, variant="extended")

    assert hasattr(res.A, "units")
    assert str(res.A.units) == str(ureg.ug)
    expected = np.array([1000.0, 1000.0 * np.exp(-1.0), 1000.0 * np.exp(-2.0)]) * ureg.ug
    _assert_qty_close(res.A[:, 0], expected, ureg.ug, rtol=5e-6, atol=5e-6)


def test_linear_manager_honors_explicit_A_out_unit(lin_model: LinModel):
    mgr = SimulationManager(lin_model, backend="serial")
    t = np.array([0.0, 1.0]) * ureg.h
    A0 = np.array([1000.0]) * ureg.ug
    spec = SimSpec(t=t, A0=A0, A_out_unit=ureg.mg, u=0.0, method="odeint")

    res = mgr.run_one({}, spec, variant="extended")

    assert str(res.A.units) == str(ureg.mg)
    expected = np.array([1.0, np.exp(-1.0)]) * ureg.mg
    _assert_qty_close(res.A[:, 0], expected, ureg.mg, rtol=5e-6, atol=5e-6)


def test_split_manager_converts_state_jumps_and_outputs_requested_unit(hybrid_model: HybridLinNLModel):
    mgr = SimulationManagerSplit(hybrid_model, backend="serial")
    t = np.array([0.0, 1.0, 2.0]) * ureg.h
    spec = SplitSpec(
        t=t,
        A0=np.array([0.0]) * ureg.ug,
        A_out_unit=ureg.ug,
        u=0.0,
        zoh_policy="uniform",
        dt=0.25 * ureg.h,
        state_jumps=[(1.0 * ureg.h, np.array([1.0]) * ureg.mg)],
    )

    res = mgr.run([SimJobSplit(overrides={}, tag="split-jump")], spec)[0]

    expected = np.array([0.0, 1000.0, 1000.0]) * ureg.ug
    _assert_qty_close(res.A[:, 0], expected, ureg.ug)


def test_nonlinear_manager_accepts_noncanonical_A0_and_preserves_requested_output_unit(nl_model: NonLinModel):
    mgr = SimulationManagerNL(nl_model, backend="serial")
    t = np.array([0.0, 1.0]) * ureg.h
    spec = SimSpecNL(
        t=t,
        A0=np.array([1000.0]) * ureg.ug,
        u=0.0,
        A_out_unit=ureg.ug,
    )

    res = mgr.run_one(spec, SimJobNL(overrides={}, tag="nl-A0"))

    expected = np.array([1000.0, 1000.0 * np.exp(-1.0)]) * ureg.ug
    _assert_qty_close(res.A[:, 0], expected, ureg.ug, rtol=5e-6, atol=5e-6)


def test_grouping_builder_matches_direct_linear_execution_for_bolus_state_jump(lin_model_no_elim: LinModel):
    mgr = SimulationManager(lin_model_no_elim, backend="serial")
    events = [DoseEvent(time=1.0, cmt=1, amt=1000.0, amt_unit="ug", time_unit="h")]
    case = Case(overrides={}, meta={"dose_events": events, "dose_input_options": InputOptions(bolus_mode="state_jump")})
    t = np.array([0.0, 1.0, 2.0]) * ureg.h
    base_spec = SimSpec(t=t, A0=np.array([0.0]) * ureg.ug, u=0.0, method="odeint")

    builder = make_regimen_group_spec_builder(engine_kind="lin", mgr=mgr, cases=[case], sim_spec=base_spec)
    grouped_spec = builder(group_key_from_regimen(case), base_spec)
    grouped_res = mgr.run_one({}, grouped_spec, variant="extended")

    ci = compile_from_events(
        events,
        options=InputOptions(bolus_mode="state_jump"),
        m=1,
        n_state=1,
        t_unit=ureg.h,
        u_unit=ureg.mg / ureg.h,
        A_unit=ureg.mg,
    )
    direct_spec = SimSpec(t=t, A0=np.array([0.0]) * ureg.ug, u=0.0, method="odeint", state_jumps=list(ci.state_jumps))
    direct_res = mgr.run_one({}, direct_spec, variant="extended")

    _assert_qty_close(grouped_res.A[:, 0], direct_res.A[:, 0], ureg.ug)
    expected = np.array([0.0, 1000.0, 1000.0]) * ureg.ug
    _assert_qty_close(grouped_res.A[:, 0], expected, ureg.ug)


def test_grouping_builder_compiles_infusion_using_model_u_unit(lin_model_no_elim: LinModel):
    mgr = SimulationManager(lin_model_no_elim, backend="serial")
    events = [
        DoseEvent(
            time=0.0,
            cmt=1,
            rate=60.0,
            rate_unit="ug/h",
            tinf=2.0,
            time_unit="h",
        )
    ]
    case = Case(overrides={}, meta={"dose_events": events, "dose_input_options": InputOptions(bolus_mode="state_jump")})
    t = np.array([0.0, 1.0, 2.0, 3.0]) * ureg.h
    base_spec = SimSpec(
        t=t,
        A0=np.array([0.0]) * ureg.ug,
        u=0.0,
        method="zoh",
        zoh_policy="uniform",
        dt=0.25 * ureg.h,
    )

    builder = make_regimen_group_spec_builder(engine_kind="lin", mgr=mgr, cases=[case], sim_spec=base_spec)
    spec = builder(group_key_from_regimen(case), base_spec)
    res = mgr.run_one({}, spec, variant="extended")

    expected = np.array([0.0, 60.0, 120.0, 120.0]) * ureg.ug
    _assert_qty_close(res.A[:, 0], expected, ureg.ug, rtol=1e-6, atol=1e-6)


def test_manual_state_jumps_with_quantities_are_merged_in_canonical_units(lin_model_no_elim: LinModel):
    mgr = SimulationManager(lin_model_no_elim, backend="serial")
    t = np.array([0.0, 1.0, 2.0]) * ureg.h
    spec = SimSpec(
        t=t,
        A0=np.array([0.0]) * ureg.ug,
        A_out_unit=ureg.ug,
        u=0.0,
        method="odeint",
        state_jumps=[
            (1.0 * ureg.h, np.array([100.0]) * ureg.ug),
            (1.0 * ureg.h, np.array([0.2]) * ureg.mg),
        ],
    )

    res = mgr.run_one({}, spec, variant="extended")

    expected = np.array([0.0, 300.0, 300.0]) * ureg.ug
    _assert_qty_close(res.A[:, 0], expected, ureg.ug)


def test_public_regimen_builder_preserves_units_when_A0_sets_visible_output_unit():
    events = [DoseEvent(time=1.0, cmt=1, amt=1000.0, amt_unit="ug", time_unit="h")]
    key = (
        ((1.0, 1, 1000.0, None, None, None, None, "h", "ug", None),),
        "state_jump",
        1e-06,
        (),
    )
    t = np.array([0.0, 1.0, 2.0]) * ureg.h
    base_spec = SimSpec(t=t, A0=np.array([0.0]) * ureg.ug, u=0.0, method="odeint")

    spec = build_sim_spec_from_regimen(key, base_spec)

    assert len(spec.state_jumps) == 1
    tj, dv = spec.state_jumps[0]
    assert tj == pytest.approx(1.0)
    np.testing.assert_allclose(np.asarray(dv, dtype=float), np.array([1000.0]))


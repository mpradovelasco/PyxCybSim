"""Regression tests for state-unit handling with real Pint quantities.

These tests target the A_out_unit/state-canonical-unit contract:
- model meta["A_unit"] is the canonical state unit used internally,
- A0 quantities are converted to that canonical unit before integration,
- outputs are returned in A_out_unit when explicitly requested,
  otherwise in the input unit of A0 when A0 carries units,
- state_jumps are interpreted in canonical state units internally.

Note
----
This file is intended for the patched implementation. On an unpatched tree,
some tests will fail because the current code still integrates directly on the
raw magnitude of A0 and/or does not expose A_out_unit on specs.
"""
from __future__ import annotations

from dataclasses import fields, is_dataclass
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

from core.ownSetting.units import ureg
from core.models_py import hybridmodels, linmodels, nolinmodels
from core.scenarios.engines import simulation_manager as sim_lin
from core.scenarios.engines import simulation_manager_nl as sim_nl
from core.scenarios.engines import simulation_manager_split as sim_split


mg = ureg.milligram
g = ureg.gram
h = ureg.hour
L = ureg.liter


def _dataclass_has_field(cls: Any, name: str) -> bool:
    return is_dataclass(cls) and any(f.name == name for f in fields(cls))


def _qty_close(actual: Any, expected: Any, *, rtol: float = 1e-8, atol: float = 1e-12) -> None:
    assert hasattr(actual, "to"), f"Expected quantity-like output, got {type(actual)!r}"
    exp = expected.to(actual.units)
    np.testing.assert_allclose(
        np.asarray(actual.magnitude, dtype=float),
        np.asarray(exp.magnitude, dtype=float),
        rtol=rtol,
        atol=atol,
    )


def _make_linear_model(*, input_gain: float = 1.0):
    params = SimpleNamespace(t_unit=h, A_unit=mg)

    def builder(_p):
        return linmodels.LinMatrices(
            K=np.array([[0.0]], dtype=float),
            B=np.array([[float(input_gain)]], dtype=float),
            meta={"A_unit": mg, "u_unit": mg / h, "t_unit": h},
        )

    return linmodels.LinModel(name="lin-unit-test", params=params, builder=builder)


def _make_nonlinear_model(*, rhs_kind: str = "copy_u"):
    params = SimpleNamespace(t_unit=h, A_unit=mg)

    def rhs_user(A, t, u):
        if rhs_kind == "zero":
            return np.array([0.0], dtype=float)
        return np.asarray(u, dtype=float)

    def builder(_p):
        return rhs_user, {"A_unit": mg, "t_unit": h, "u_dim": 1}

    return nolinmodels.NonLinModel(name="nl-unit-test", params=params, builder=builder)


def _make_split_system(*, nonlinear_zero: bool = True):
    params = SimpleNamespace(t_unit=h, A_unit=mg)
    mats = linmodels.LinMatrices(
        K=np.array([[0.0]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"A_unit": mg, "u_unit": mg / h, "t_unit": h},
    )

    def gfun(A, t, u):
        return np.array([0.0], dtype=float) if nonlinear_zero else np.asarray(u, dtype=float) * 0.0

    model = hybridmodels.HybridLinNLModel(name="split-unit-test", params=params, builder=lambda _p: (mats, gfun))
    return model.build()


def _build_sim_spec_lin(**kwargs):
    spec_kwargs = dict(
        t=np.array([0.0, 1.0, 2.0]) * h,
        A0=np.array([1.0]) * g,
        u=0.0,
        state_jumps=None,
    )
    spec_kwargs.update(kwargs)
    if _dataclass_has_field(sim_lin.SimSpec, "A_out_unit") and "A_out_unit" not in spec_kwargs:
        spec_kwargs["A_out_unit"] = None
    return sim_lin.SimSpec(**spec_kwargs)


def _build_sim_spec_nl(**kwargs):
    spec_kwargs = dict(
        t=np.array([0.0, 1.0, 2.0]) * h,
        A0=np.array([1.0]) * g,
        u=0.0,
        state_jumps=None,
    )
    spec_kwargs.update(kwargs)
    if _dataclass_has_field(sim_nl.SimSpecNL, "A_out_unit") and "A_out_unit" not in spec_kwargs:
        spec_kwargs["A_out_unit"] = None
    return sim_nl.SimSpecNL(**spec_kwargs)


def test_linear_simulate_odeint_converts_a0_to_canonical_and_returns_input_unit_by_default():
    mats = linmodels.LinMatrices(
        K=np.array([[0.0]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"A_unit": mg, "u_unit": mg / h, "t_unit": h},
    )
    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([100.0]) * (mg / h)

    t_out, A = linmodels.simulate_odeint(mats, t=t, A0=A0, u=u)

    _qty_close(t_out, t)
    _qty_close(A, np.array([[1.0], [1.1]]) * g)


def test_linear_simulate_odeint_honors_explicit_a_out_unit():
    mats = linmodels.LinMatrices(
        K=np.array([[0.0]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"A_unit": mg, "u_unit": mg / h, "t_unit": h},
    )
    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([100.0]) * (mg / h)

    kw = {"A_out_unit": mg}
    if "A_out_unit" not in linmodels.simulate_odeint.__code__.co_varnames:
        kw = {"A_unit": mg}
    _, A = linmodels.simulate_odeint(mats, t=t, A0=A0, u=u, **kw)

    _qty_close(A, np.array([[1000.0], [1100.0]]) * mg)


def test_linear_manager_state_jumps_are_applied_in_canonical_units():
    model = _make_linear_model(input_gain=0.0)
    mgr = sim_lin.SimulationManager(model)
    spec_kwargs = dict(
        t=np.array([0.0, 1.0, 2.0]) * h,
        A0=np.array([1.0]) * g,
        u=0.0,
        state_jumps=[(1.0 * h, np.array([500.0]) * mg)],
    )
    if _dataclass_has_field(sim_lin.SimSpec, "A_out_unit"):
        spec_kwargs["A_out_unit"] = g
    spec = sim_lin.SimSpec(**spec_kwargs)

    res = mgr.run_one({}, spec)

    _qty_close(res.A, np.array([[1.0], [1.5], [1.5]]) * g)


def test_nonlinear_simulate_converts_a0_and_returns_requested_units():
    model = _make_nonlinear_model(rhs_kind="copy_u")
    sys_nl = model.build()
    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([100.0]) * (mg / h)

    kw = {"t_unit": h}
    if "A_out_unit" in nolinmodels.simulate_odeint_nl.__code__.co_varnames:
        kw["A_out_unit"] = g
    else:
        kw["A_unit"] = g
    _, A = sys_nl.simulate(t=t, A0=A0, u=u, **kw)

    _qty_close(A, np.array([[1.0], [1.1]]) * g)


def test_nonlinear_manager_state_jumps_are_applied_in_canonical_units():
    model = _make_nonlinear_model(rhs_kind="zero")
    mgr = sim_nl.SimulationManagerNL(model)
    spec_kwargs = dict(
        t=np.array([0.0, 1.0, 2.0]) * h,
        A0=np.array([1.0]) * g,
        u=0.0,
        state_jumps=[(1.0 * h, np.array([500.0]) * mg)],
    )
    if _dataclass_has_field(sim_nl.SimSpecNL, "A_out_unit"):
        spec_kwargs["A_out_unit"] = g
    spec = sim_nl.SimSpecNL(**spec_kwargs)

    # Support both possible run_one conventions during migration.
    try:
        res = mgr.run_one(spec, sim_nl.SimJobNL(overrides={}))
    except TypeError:
        res = mgr.run_one(sim_nl.SimJobNL(overrides={}), spec)

    _qty_close(res.A, np.array([[1.0], [1.5], [1.5]]) * g)


def test_split_solver_respects_canonical_state_units_and_output_unit():
    sys_h = _make_split_system(nonlinear_zero=True)
    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([100.0]) * (mg / h)

    kw = {"t_unit": h, "dt": 1.0 * h}
    if "A_out_unit" in sim_split.simulate_split_zoh.__code__.co_varnames:
        kw["A_out_unit"] = g
    else:
        kw["A_unit"] = g
    _, A = sim_split.simulate_split_zoh(sys_h, t=t, A0=A0, u=u, **kw)

    _qty_close(A, np.array([[1.0], [1.1]]) * g)


def test_quantity_a0_requires_model_canonical_a_unit():
    mats = linmodels.LinMatrices(
        K=np.array([[0.0]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"u_unit": mg / h, "t_unit": h},
    )
    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([0.0]) * (mg / h)

    with pytest.raises(Exception):
        linmodels.simulate_odeint(mats, t=t, A0=A0, u=u)


def test_explicit_incompatible_a_out_unit_raises():
    mats = linmodels.LinMatrices(
        K=np.array([[0.0]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"A_unit": mg, "u_unit": mg / h, "t_unit": h},
    )
    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([0.0]) * (mg / h)

    kw = {"A_out_unit": L}
    if "A_out_unit" not in linmodels.simulate_odeint.__code__.co_varnames:
        kw = {"A_unit": L}

    with pytest.raises(Exception):
        linmodels.simulate_odeint(mats, t=t, A0=A0, u=u, **kw)


def test_linear_simulate_zoh_converts_a0_to_canonical_and_returns_input_unit_by_default():
    mats = linmodels.LinMatrices(
        K=np.array([[0.0]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"A_unit": mg, "u_unit": mg / h, "t_unit": h},
    )
    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([100.0]) * (mg / h)

    _, A = linmodels.simulate_zoh(
        mats,
        t=t,
        A0=A0,
        u=u,
        dt=1.0 * h,
    )

    assert hasattr(A, "units")
    assert A.units == g
    np.testing.assert_allclose(A.magnitude, np.array([[1.0], [1.1]]), rtol=1e-8, atol=1e-10)


def test_linear_simulate_zoh_honors_explicit_a_out_unit():
    mats = linmodels.LinMatrices(
        K=np.array([[0.0]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"A_unit": mg, "u_unit": mg / h, "t_unit": h},
    )
    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([100.0]) * (mg / h)

    _, A = linmodels.simulate_zoh(
        mats,
        t=t,
        A0=A0,
        u=u,
        dt=1.0 * h,
        A_out_unit=mg,
    )

    assert hasattr(A, "units")
    assert A.units == mg
    np.testing.assert_allclose(A.magnitude, np.array([[1000.0], [1100.0]]), rtol=1e-8, atol=1e-10)


def test_split_solver_respects_canonical_state_units_and_output_unit_with_nonzero_input():
    mats = linmodels.LinMatrices(
        K=np.array([[0.0]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"A_unit": mg, "u_unit": mg / h, "t_unit": h},
    )

    def gfun(A, t, u):
        return np.array([0.0], dtype=float)

    params = SimpleNamespace(t_unit=h)
    model = hybridmodels.HybridLinNLModel(
        name="hyb",
        params=params,
        builder=lambda p: (mats, gfun),
    )
    sys_h = model.build()

    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([100.0]) * (mg / h)

    _, A = sim_split.simulate_split_zoh(
        sys_h,
        t=t,
        A0=A0,
        u=u,
        t_unit=h,
        A_out_unit=g,
        dt=1.0 * h,
    )

    assert hasattr(A, "units")
    assert A.units == g
    np.testing.assert_allclose(A.magnitude, np.array([[1.0], [1.1]]), rtol=1e-8, atol=1e-10)


def test_linear_simulate_zoh_rejects_incompatible_explicit_a_out_unit():
    mats = linmodels.LinMatrices(
        K=np.array([[0.0]], dtype=float),
        B=np.array([[1.0]], dtype=float),
        meta={"A_unit": mg, "u_unit": mg / h, "t_unit": h},
    )
    t = np.array([0.0, 1.0]) * h
    A0 = np.array([1.0]) * g
    u = np.array([0.0]) * (mg / h)

    with pytest.raises(Exception):
        linmodels.simulate_zoh(
            mats,
            t=t,
            A0=A0,
            u=u,
            dt=1.0 * h,
            A_out_unit=ureg.L,
        )


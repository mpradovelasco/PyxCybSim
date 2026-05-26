from __future__ import annotations
"""
Este fichero verifica cinco cosas importantes:

 1. La clave de agrupación de régimen es estable aunque el usuario use notación
compacta ii/addl o lista expandida.
 2. NL compone u_base + u_events en el mismo espacio de entrada.
 3. LIN con state_jump no inventa canales adicionales para bolos.
 4. LIN con infusión sí crea el canal adicional y augmenta B.
 5. run_cases() usa ya la política grouping_by_regimen_for_runner(...) en el auto-path 
 y no cae en el camino no agrupado.
 6. Para engine_kind="split" comprueba 
    la infusión no se mezcla “a pelo” con el canal base;
    se crea un canal adicional de eventos;
    B_override se amplía como en lineales;
    u(t) pasa a tener dimensión 2;
    y se activa la vía exact_pwconst.
"""

from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

# Ajusta el prefijo del paquete si en tu repo no es core.scenarios.
try:
    from core.scenarios.dose_events import DoseEvent
    from core.scenarios.grouping import (
        GroupingPolicy,
        group_key_from_regimen,
        grouping_by_regimen_for_runner,
        make_regimen_group_spec_builder,
    )
    from core.scenarios.input_options import InputOptions
    from core.scenarios.runners import ResultCase, RunnerSpec, run_cases
    from core.scenarios.sweeps import Case
except ImportError:  # pragma: no cover
    from scenarios.dose_events import DoseEvent
    from scenarios.grouping import (
        GroupingPolicy,
        group_key_from_regimen,
        grouping_by_regimen_for_runner,
        make_regimen_group_spec_builder,
    )
    from scenarios.input_options import InputOptions
    from scenarios.runners import ResultCase, RunnerSpec, run_cases
    from scenarios.sweeps import Case


# ---------------------------------------------------------------------
# Fakes mínimos
# ---------------------------------------------------------------------


@dataclass(frozen=True)
class _FakeParams:
    ka: float = 1.0
    cl: float = 1.0


@dataclass(frozen=True)
class FakeSimSpec:
    t: Any
    A0: Any
    u: Any = None
    state_jumps: list[Any] = field(default_factory=list)
    zoh_policy: str = "uniform"
    method: str = "zoh"
    B_override: Any = None
    u_change_times: Any = None


class FakeLinModel:
    def __init__(self) -> None:
        self.params = _FakeParams()

    def build(self, **kwargs: Any) -> Any:
        mats = SimpleNamespace(
            K=np.array([[-1.0, 0.0], [0.0, -2.0]], dtype=float),
            B=np.array([[1.0], [0.0]], dtype=float),
        )
        return SimpleNamespace(mats=mats)


class FakeNLModel:
    def __init__(self, u_dim: int = 2) -> None:
        self.u_dim = u_dim
        self.input_names = tuple(f"u{i+1}" for i in range(u_dim))


class FakeMgr:
    def __init__(self, model: Any) -> None:
        self.model = model
        self.variant_default = "default"

    def close(self) -> None:
        pass


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------


def _case(
    *,
    dose_events: list[DoseEvent] | None = None,
    dose_input_options: InputOptions | None = None,
    overrides: dict[str, Any] | None = None,
    meta: dict[str, Any] | None = None,
) -> Case:
    md = dict(meta or {})
    if dose_events is not None:
        md["dose_events"] = list(dose_events)
    if dose_input_options is not None:
        md["dose_input_options"] = dose_input_options
    return Case(overrides=dict(overrides or {}), meta=md)


# ---------------------------------------------------------------------
# 1) Normalización de regimen: compact vs expandido
# ---------------------------------------------------------------------


def test_group_key_from_regimen_normalizes_addl_signature() -> None:
    opts = InputOptions(bolus_mode="state_jump")

    compact = _case(
        dose_events=[
            DoseEvent(time=0.0, cmt=1, amt=10.0, ii=12.0, addl=2),
        ],
        dose_input_options=opts,
    )

    expanded = _case(
        dose_events=[
            DoseEvent(time=0.0, cmt=1, amt=10.0),
            DoseEvent(time=12.0, cmt=1, amt=10.0),
            DoseEvent(time=24.0, cmt=1, amt=10.0),
        ],
        dose_input_options=opts,
    )

    assert group_key_from_regimen(compact) == group_key_from_regimen(expanded)


# ---------------------------------------------------------------------
# 2) Builder NL: u_total = u_base + u_events en el mismo espacio de entradas
# ---------------------------------------------------------------------


def test_make_regimen_group_spec_builder_nl_combines_base_and_events() -> None:
    mgr = FakeMgr(FakeNLModel(u_dim=2))
    sim_spec = FakeSimSpec(
        t=np.array([0.0, 0.5, 1.0, 2.0]),
        A0=np.zeros(2, dtype=float),
        u=lambda t: np.array([1.0, 0.5], dtype=float),
        state_jumps=[],
    )

    case = _case(
        dose_events=[
            DoseEvent(time=0.0, cmt=2, rate=4.0, tinf=1.0),
        ],
        dose_input_options=InputOptions(bolus_mode="state_jump"),
    )

    builder = make_regimen_group_spec_builder(
        engine_kind="nl",
        mgr=mgr,
        cases=[case],
        sim_spec=sim_spec,
    )

    key = group_key_from_regimen(case)
    spec_g = builder(key, sim_spec)

    assert callable(spec_g.u)
    u_mid = np.asarray(spec_g.u(0.5), dtype=float).reshape(-1)
    assert u_mid.shape == (2,)
    assert np.isclose(u_mid[0], 1.0)
    assert u_mid[1] > 0.5
    assert spec_g.B_override is None
    assert isinstance(spec_g.state_jumps, list)


# ---------------------------------------------------------------------
# 3) Builder LIN: bolus en state_jump no debe crear canales extra
# ---------------------------------------------------------------------


def test_make_regimen_group_spec_builder_lin_state_jump_keeps_B_and_adds_jump() -> None:
    mgr = FakeMgr(FakeLinModel())
    sim_spec = FakeSimSpec(
        t=np.array([0.0, 1.0, 2.0]),
        A0=np.zeros(2, dtype=float),
        u=3.0,  # entrada base escalar
        state_jumps=[],
        method="zoh",
        zoh_policy="uniform",
    )

    case = _case(
        dose_events=[
            DoseEvent(time=0.0, cmt=2, amt=5.0),
        ],
        dose_input_options=InputOptions(bolus_mode="state_jump"),
    )

    builder = make_regimen_group_spec_builder(
        engine_kind="lin",
        mgr=mgr,
        cases=[case],
        sim_spec=sim_spec,
    )

    key = group_key_from_regimen(case)
    spec_g = builder(key, sim_spec)

    assert spec_g.B_override is not None
    B = np.asarray(spec_g.B_override, dtype=float)
    assert B.shape == (2, 1)  # sin canales extra

    assert len(spec_g.state_jumps) == 1
    t_jump, dv = spec_g.state_jumps[0]
    assert np.isclose(t_jump, 0.0)
    assert np.allclose(np.asarray(dv, dtype=float), np.array([0.0, 5.0]))


# ---------------------------------------------------------------------
# 4) Builder LIN: una infusión debe añadir canal extra y augmentar B
# ---------------------------------------------------------------------


def test_make_regimen_group_spec_builder_lin_infusion_augments_channels() -> None:
    mgr = FakeMgr(FakeLinModel())
    sim_spec = FakeSimSpec(
        t=np.array([0.0, 0.5, 1.0, 2.0]),
        A0=np.zeros(2, dtype=float),
        u=2.0,  # canal base
        state_jumps=[],
        method="zoh",
        zoh_policy="uniform",
    )

    case = _case(
        dose_events=[
            DoseEvent(time=0.0, cmt=2, rate=4.0, tinf=1.0),
        ],
        dose_input_options=InputOptions(bolus_mode="state_jump"),
    )

    builder = make_regimen_group_spec_builder(
        engine_kind="lin",
        mgr=mgr,
        cases=[case],
        sim_spec=sim_spec,
    )

    key = group_key_from_regimen(case)
    spec_g = builder(key, sim_spec)

    B = np.asarray(spec_g.B_override, dtype=float)
    assert B.shape == (2, 2)  # base + canal de evento
    assert np.allclose(B[:, 0], np.array([1.0, 0.0]))
    assert np.allclose(B[:, 1], np.array([0.0, 1.0]))

    assert callable(spec_g.u)
    u_mid = np.asarray(spec_g.u(0.5), dtype=float).reshape(-1)
    assert u_mid.shape == (2,)
    assert np.isclose(u_mid[0], 2.0)
    assert u_mid[1] > 0.0

    assert spec_g.u_change_times is not None
    assert spec_g.zoh_policy == "exact_pwconst"


# ---------------------------------------------------------------------
# 5) run_cases(): auto_group_by_events debe usar grouping_by_regimen_for_runner
# ---------------------------------------------------------------------


def test_run_cases_auto_grouping_uses_regimen_policy(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: dict[str, Any] = {}

    dummy_mgr = FakeMgr(FakeNLModel(u_dim=1))

    def fake_make_manager(model: Any, runner_spec: Any) -> tuple[str, Any]:
        calls["make_manager"] = True
        return "nl", dummy_mgr

    def fake_grouping_by_regimen_for_runner(*, engine_kind: str, mgr: Any, cases: Any, sim_spec: Any) -> GroupingPolicy:
        calls["policy_called"] = {
            "engine_kind": engine_kind,
            "n_cases": len(cases),
        }

        def _gk(case: Case) -> str:
            return "same-regimen"

        def _gsb(key: Any, base_spec: Any) -> Any:
            return base_spec

        return GroupingPolicy(
            name="regimen",
            group_key=_gk,
            group_spec_builder=_gsb,
            requires_preprocessed_regimen=True,
        )

    def fake_run_nl_grouped(
        mgr: Any,
        cases: Any,
        base_spec: Any,
        runner_spec: Any,
        *,
        group_key: Any,
        group_spec_builder: Any,
        return_params: bool,
        return_mats: bool,
        t_unit: Any,
        A_out_unit: Any,
    ) -> list[ResultCase]:
        assert return_mats is False
        calls["grouped_called"] = True
        assert callable(group_key)
        assert callable(group_spec_builder)
        return [ResultCase(case=c, result={"ok": True, "idx": i}) for i, c in enumerate(cases)]

    def fail_un_grouped(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("No debería entrar en el path no agrupado.")

    # Import local del módulo concreto para monkeypatch robusto
    try:
        import core.scenarios.runners as runners_mod
    except ImportError:  # pragma: no cover
        import scenarios.runners as runners_mod

    monkeypatch.setattr(runners_mod, "_make_manager", fake_make_manager)
    monkeypatch.setattr(runners_mod, "grouping_by_regimen_for_runner", fake_grouping_by_regimen_for_runner)
    monkeypatch.setattr(runners_mod, "_run_nl_grouped", fake_run_nl_grouped)
    monkeypatch.setattr(runners_mod, "_run_nl", fail_un_grouped)

    cases = [
        _case(
            dose_events=[DoseEvent(time=0.0, cmt=1, amt=10.0)],
            dose_input_options=InputOptions(bolus_mode="state_jump"),
        ),
        _case(
            dose_events=[DoseEvent(time=0.0, cmt=1, amt=10.0)],
            dose_input_options=InputOptions(bolus_mode="state_jump"),
        ),
    ]

    out = run_cases(
        model=object(),
        cases=cases,
        sim_spec=FakeSimSpec(t=np.array([0.0, 1.0]), A0=np.zeros(1)),
        runner_spec=RunnerSpec(),
        return_params=True,
    )

    assert calls["make_manager"] is True
    assert calls["policy_called"]["engine_kind"] == "nl"
    assert calls["policy_called"]["n_cases"] == 2
    assert calls["grouped_called"] is True
    assert len(out) == 2
    assert all(isinstance(x, ResultCase) for x in out)
    
    
# ---------------------------------------------------------------------
# 6) Builder SPLIT: una infusión debe añadir canal extra y augmentar B
# ---------------------------------------------------------------------


def test_make_regimen_group_spec_builder_split_infusion_augments_channels() -> None:
    mgr = FakeMgr(FakeLinModel())
    sim_spec = FakeSimSpec(
        t=np.array([0.0, 0.5, 1.0, 2.0]),
        A0=np.zeros(2, dtype=float),
        u=2.0,  # canal base
        state_jumps=[],
        method="zoh",
        zoh_policy="uniform",
    )

    case = _case(
        dose_events=[
            DoseEvent(time=0.0, cmt=2, rate=4.0, tinf=1.0),
        ],
        dose_input_options=InputOptions(bolus_mode="state_jump"),
    )

    builder = make_regimen_group_spec_builder(
        engine_kind="split",
        mgr=mgr,
        cases=[case],
        sim_spec=sim_spec,
    )

    key = group_key_from_regimen(case)
    spec_g = builder(key, sim_spec)

    B = np.asarray(spec_g.B_override, dtype=float)
    assert B.shape == (2, 2)  # base + canal de evento
    assert np.allclose(B[:, 0], np.array([1.0, 0.0]))
    assert np.allclose(B[:, 1], np.array([0.0, 1.0]))

    assert callable(spec_g.u)
    u_mid = np.asarray(spec_g.u(0.5), dtype=float).reshape(-1)
    assert u_mid.shape == (2,)
    assert np.isclose(u_mid[0], 2.0)
    assert u_mid[1] > 0.0

    assert spec_g.u_change_times is not None
    assert spec_g.zoh_policy == "exact_pwconst"

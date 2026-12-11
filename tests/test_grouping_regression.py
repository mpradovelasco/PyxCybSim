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

from dataclasses import dataclass, field, replace
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from scipy.linalg import expm

from core.models_py.nolinmodels import NonLinModel
from core.ownSetting.units import ureg
from core.scenarios.engines import SimSpec, SimSpecNL, SplitSpec
from core.scenarios.grouping import (
    _build_runner_group_spec_from_artifact,
    _make_runner_event_artifact_builder,
)
from core.scenarios.runners import _make_manager, make_pwconst_u
from models.models_py.straubeNL import make_model_hybrid
from models.models_py.two_comp_depot import make_model as make_two_comp_depot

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


# CV06: check the channel in isolation and the automatic runner trajectory.


@pytest.fixture
def r208_linear():
    model = make_two_comp_depot()
    spec = SimSpec(t=np.arange(73.0), A0=[0.0, 0.0], u=0.0, method="zoh")
    runner = RunnerSpec(backend="serial", variant="core")
    bolus = DoseEvent(time=0.0, amt=300.0, cmt=1)
    infusion = DoseEvent(time=24.0, amt=300.0, rate=150.0, tinf=2.0, cmt=1)
    return model, spec, runner, _case(dose_events=[bolus, infusion]), _case(dose_events=[bolus])


@pytest.fixture
def r208_split():
    model = make_model_hybrid()
    p = model.params
    # Keep the CV06 report spacing through the first post-infusion samples.
    times_h = np.linspace(0.0, 1440.0, 4320)
    times_h = times_h[times_h <= 124.0]
    initial = np.zeros(5) * ureg.mol
    initial[1] = (p.Rb() * p.Vc).to("mol")
    synthesis = (p.ksyn * p.Vc).to("mol/h").magnitude
    spec = SplitSpec(
        t=times_h * ureg.hour,
        A0=initial,
        u=lambda t: np.array([0.0, synthesis]),
        zoh_policy="exact_pwconst",
        split_scheme="strang",
        nl_method="heun",
        nl_dt_max=1.0 * ureg.hour,
        nl_clip_nonneg=True,
    )
    amount = (165.0 * ureg.mg / p.MWD).to("nmol").magnitude
    infusion = DoseEvent(
        time=120.0, amt=amount, rate=amount, tinf=1.0, cmt=5,
        time_unit="hour", amt_unit="nmol", rate_unit="nmol/hour",
    )
    return model, spec, RunnerSpec(backend="serial"), _case(dose_events=[infusion])


def _compiled_and_grouped_input(model, spec, runner, case, engine_kind):
    kind, manager = _make_manager(model, runner)
    try:
        assert kind == engine_kind
        build_artifact = _make_runner_event_artifact_builder(
            engine_kind=kind, mgr=manager, cases=[case], sim_spec=spec,
        )
        artifact = build_artifact(case)
        grouped = _build_runner_group_spec_from_artifact(
            engine_kind=kind, artifact=artifact, base_spec=spec,
        )
        return artifact["ci_events"], grouped
    finally:
        manager.close()


def _assert_r208_infusion(
    compiled, grouped, report_times, *, column, interval, rate, amount_mg, mg_per_unit=1.0,
):
    start, stop = interval
    np.testing.assert_array_equal(compiled.pw_times, interval)
    np.testing.assert_allclose(compiled.pw_values, [[rate], [0.0]], rtol=1e-12, atol=0)
    compiled_amount = np.diff(compiled.pw_times) @ compiled.pw_values[:-1, 0]
    assert compiled_amount * mg_per_unit == pytest.approx(amount_mg, rel=0, abs=1e-8)

    knots = np.asarray(grouped.u_change_times)
    np.testing.assert_array_equal(knots, np.union1d(report_times, interval))
    samples = np.union1d(knots, [np.nextafter(start, -np.inf), np.nextafter(stop, -np.inf)])
    grouped_rates = [grouped.u(t)[column] for t in samples]
    expected_rates = np.where((start <= samples) & (samples < stop), rate, 0.0)
    widths = np.diff(knots)
    midpoints = knots[:-1] + widths / 2
    grouped_amount_mg = mg_per_unit * (widths @ [grouped.u(t)[column] for t in midpoints])
    np.testing.assert_allclose(
        grouped_rates, expected_rates, rtol=1e-12, atol=0,
        err_msg=f"Grouped event channel integrated to {grouped_amount_mg:.12g} mg",
    )
    assert grouped_amount_mg == pytest.approx(amount_mg, rel=0, abs=1e-8)


def test_r208_linear_event_channel(r208_linear) -> None:
    model, spec, runner, case, _ = r208_linear
    compiled, grouped = _compiled_and_grouped_input(model, spec, runner, case, "lin")
    np.testing.assert_array_equal(grouped.B_override, [[1.0, 1.0], [0.0, 0.0]])
    np.testing.assert_array_equal([grouped.u(t)[0] for t in spec.t], 0.0)
    _assert_r208_infusion(
        compiled, grouped, spec.t, column=1, interval=(24.0, 26.0), rate=150.0, amount_mg=300.0,
    )


def test_r208_linear_trajectory(r208_linear) -> None:
    model, spec, runner, case, bolus_only = r208_linear
    initial = np.array([300.0, 0.0])
    direct_spec = replace(
        spec, zoh_policy="exact_pwconst",
        u=lambda t: 150.0 if 24.0 <= t < 26.0 else 0.0,
        u_change_times=[24.0, 26.0], state_jumps=[(0.0, initial)],
    )
    direct, = run_cases(model, [_case()], direct_spec, runner, auto_group_by_events=False)
    grouped, control = run_cases(model, [case, bolus_only], spec, runner)

    # Independent constant-forcing solution of the nominal TwoCompDepot core.
    K = np.array([[-0.37, 0.125], [0.25, -0.125]])

    def propagate(amount, dt, central_rate):
        transition = expm(K * dt)
        forcing = (transition - np.eye(2)) @ [central_rate, 0.0]
        return transition @ amount + np.linalg.solve(K, forcing)

    expected = []
    for t in spec.t:
        before = propagate(initial, min(t, 24.0), 0.0)
        during = propagate(before, np.clip(t - 24.0, 0.0, 2.0), 150.0)
        expected.append(propagate(during, max(t - 26.0, 0.0), 0.0))

    linear_tolerance = dict(rtol=1e-10, atol=1e-10)
    np.testing.assert_array_equal(grouped.result.t, spec.t)
    np.testing.assert_allclose(direct.result.A.to("mg").magnitude, expected, **linear_tolerance)
    observed = grouped.result.A.to("mg").magnitude
    assert observed[1, 0] == pytest.approx(210.74888207491563, rel=1e-10, abs=1e-10)
    np.testing.assert_allclose(observed, expected, **linear_tolerance)
    np.testing.assert_allclose(observed[:25], control.result.A.to("mg").magnitude[:25], **linear_tolerance)


def test_r208_split_event_channel(r208_split) -> None:
    model, spec, runner, case = r208_split
    compiled, grouped = _compiled_and_grouped_input(model, spec, runner, case, "split")
    expected_B = np.zeros((5, 3))
    expected_B[4, [0, 2]] = 1.0  # Native depot and event columns.
    expected_B[1, 1] = 1.0  # Receptor synthesis.
    np.testing.assert_array_equal(grouped.B_override, expected_B)
    for t in (0.0, 120.5, 122.0):
        np.testing.assert_allclose(grouped.u(t)[:2], [0.0, 5.5275e-11], rtol=1e-12, atol=0)
    mg_per_mol = 149_000_000.0
    _assert_r208_infusion(
        compiled, grouped, spec.t.to("h").magnitude,
        column=2, interval=(120.0, 121.0), rate=165.0 / mg_per_mol, amount_mg=165.0,
        mg_per_unit=mg_per_mol,
    )


def test_r208_split_trajectory(r208_split) -> None:
    model, spec, runner, case = r208_split
    empty = _case()
    rate = 165.0 / 149_000_000.0
    direct_spec = replace(
        spec, u=lambda t: np.array([rate if 120.0 <= t < 121.0 else 0.0, 5.5275e-11]),
        u_change_times=[120.0, 121.0],
    )
    direct, = run_cases(model, [empty], direct_spec, runner, auto_group_by_events=False)
    grouped, control = run_cases(model, [case, empty], spec, runner)
    times = grouped.result.t.to("h").magnitude
    np.testing.assert_array_equal(times, spec.t.to("h").magnitude)

    # The split correction has no depot component. Solve dD/dt = -ka D + u exactly.
    ka = model.params.ka.to("1/h").magnitude
    infusion_age = np.clip(times - 120.0, 0.0, 1.0)
    washout_age = np.maximum(times - 121.0, 0.0)
    expected_depot = -(rate * 1e9 / ka) * np.expm1(-ka * infusion_age) * np.exp(-ka * washout_age)
    split_tolerance = dict(rtol=1e-10, atol=1e-8)  # Absolute floor in nmol.
    direct_amount = direct.result.A.to("nmol").magnitude
    np.testing.assert_allclose(direct_amount[:, 4], expected_depot, **split_tolerance)
    observed = grouped.result.A.to("nmol").magnitude
    assert observed[1, 4] == 0.0  # CV06 report at 0.333410512 h.
    np.testing.assert_array_equal(observed[times <= 120.0, 4], 0.0)
    np.testing.assert_allclose(observed[:, 4], expected_depot, **split_tolerance)
    np.testing.assert_allclose(observed, direct_amount, equal_nan=False, **split_tolerance)
    np.testing.assert_allclose(
        observed[times <= 120.0], control.result.A.to("nmol").magnitude[times <= 120.0],
        **split_tolerance,
    )


@pytest.mark.parametrize("engine_kind", ["lin", "split"])
def test_runner_grouping_keeps_background_endpoint_values(engine_kind) -> None:
    base_input = make_pwconst_u([0.5, 1.5, 2.0], [3.0, 5.0, 7.0])
    spec = FakeSimSpec(t=np.array([0.5, 1.5, 2.0]), A0=np.zeros(2), u=base_input)
    case = _case(dose_events=[DoseEvent(time=0.0, cmt=2, rate=4.0, tinf=1.0)])
    policy = grouping_by_regimen_for_runner(
        engine_kind=engine_kind, mgr=FakeMgr(FakeLinModel()), cases=[case], sim_spec=spec,
    )
    grouped = policy.group_spec_builder(policy.group_key(case), spec)

    sample_times = [-0.25, 0.0, 0.75, 1.0, 1.49, 1.5, 3.0]
    background = [3.0, 3.0, 3.0, 3.0, 3.0, 5.0, 7.0]
    np.testing.assert_array_equal([base_input(t) for t in sample_times], background)
    np.testing.assert_array_equal(
        [grouped.u(t) for t in sample_times],
        np.column_stack([background, [0.0, 4.0, 4.0, 0.0, 0.0, 0.0, 0.0]]),
    )


def test_runner_grouping_nl_preserves_additive_input() -> None:
    def builder(params):
        def rhs(a, t, u):
            return np.array([-a[0] + u[0] + 2.0 * u[1]])

        return rhs, {}

    model = NonLinModel(name="grouped_nl", params={}, builder=builder, u_dim=2)
    times = np.linspace(0.0, 10.0, 101)
    spec = SimSpecNL(t=times, A0=np.zeros(1), u=lambda t: np.array([0.0, 1.0]))
    case = _case(dose_events=[DoseEvent(time=5.0, cmt=2, rate=1.0, tinf=2.0)])
    grouped, control = run_cases(model, [case, _case()], spec, RunnerSpec(backend="serial"))
    baseline = 2.0 * (1.0 - np.exp(-times))
    event = 2.0 * (1.0 - np.exp(-np.clip(times - 5.0, 0.0, 2.0))) * np.exp(-np.maximum(times - 7.0, 0.0))
    np.testing.assert_allclose(np.asarray(control.result.A)[:, 0], baseline, rtol=1e-6, atol=1e-8)
    np.testing.assert_allclose(np.asarray(grouped.result.A)[:, 0], baseline + event, rtol=1e-6, atol=1e-8)

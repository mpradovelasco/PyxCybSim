import importlib
import numpy as np
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]


def test_nl_dose_events_compile_into_declared_u_dim():
    """NL: dose_events must compile into the declared u(t) vector dimension (no channel augmentation)."""

    if importlib.util.find_spec("pint") is None:
        pytest.skip("pint not installed in this environment")

    from core.models_py.nolinmodels import NonLinModel
    from core.scenarios.dose_events import infusion
    from core.scenarios.engines.simulation_manager_nl import SimSpecNL
    from core.scenarios.runners import RunnerSpec, run_cases
    from core.scenarios.sweeps import Case

    # 1-state toy NL model: dA/dt = -A + u0 + 2*u1
    def builder(_params):
        def rhs_user(A, t, u_t):
            u = np.asarray(u_t, dtype=float).reshape(-1)
            return np.array([-A[0] + u[0] + 2.0 * u[1]], dtype=float)

        return rhs_user, {"t_unit": None, "A_unit": None}

    model = NonLinModel(
        name="toy_nl",
        params={"k": 1.0},
        builder=builder,
        state_names=("A",),
        input_names=("u0", "u1"),
        u_dim=2,
    )

    t = np.linspace(0.0, 10.0, 101)
    A0 = np.array([0.0])

    # base input u(t) = [0, 1]
    u_base = lambda tt: np.array([0.0, 1.0])

    # add infusion into channel 2 (cmt=2) with rate=1 for 5 time units
    evs = [infusion(0.0, rate=1.0, tinf=5.0, cmt=2)]
    case = Case(overrides={}, meta={"case_id": "c1", "dose_events": evs})

    sim_spec = SimSpecNL(t=t, A0=A0, u=u_base)
    runner_spec = RunnerSpec(backend="serial", n_workers=1)

    out = run_cases(model, [case], sim_spec, runner_spec)
    assert hasattr(out[0], "result")
    A = np.asarray(out[0].result.A, dtype=float)
    # Should increase initially due to positive inputs.
    assert A[-1, 0] > 0.0

from __future__ import annotations

import sys
import types
from dataclasses import FrozenInstanceError, dataclass

import numpy as np
import pytest

from core.scenarios.experiment_specs import (
    DynamicInputKind,
    ExperimentSpecDatasetError,
    ExperimentSpecExecutionError,
    ExperimentSpecParseError,
    ExperimentSpecValidationError,
    LoweredDynamicRuntimeSpec,
    ModelKind,
    materialize_experiment_cases,
    parse_experiment_spec,
    prepare_experiment,
    run_experiment_spec,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)

pytestmark = pytest.mark.sandbox


def _straube_spec(*, factory: str = "make_model", kind: str | None = "nonlinear") -> str:
    kind_line = "" if kind is None else f"kind: {kind}\n"
    return f"""\
EXPERIMENT: StraubeV04
VERSION: 1.0

MODEL:
module: models.models_py.straubeNL
factory: {factory}
{kind_line}UNITS:
time: h
amount: mol
input: mol/h
volume: L
concentration: mol/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
MD = 0 mol
MR = 0 mol
MDR = 0 mol
MDP = 0 mol
Depot = 0 mol

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN depot:
  bolus dose:
    target_state = Depot
    time = 0 h
    amount = 1e-9 mol
    tag = dose

STUDY:
cohort nominal:
  overrides:
    F = 0.42
  arms:
    arm structural:
      regimen = depot

EXECUTION:
engine = lin
backend = serial
return_params = true
"""


def _straube_legacy_cmt_spec(*, factory: str = "make_model", kind: str | None = "nonlinear") -> str:
    return _straube_spec(factory=factory, kind=kind).replace(
        """REGIMENS:
REGIMEN depot:
  bolus dose:
    target_state = Depot
    time = 0 h
    amount = 1e-9 mol
    tag = dose
""",
        """REGIMENS:
REGIMEN depot:
  bolus(time=0 h, cmt=Depot, amt=1e-9 mol, tag=dose)
""",
    )


def _straube_population_spec() -> str:
    return (
        _straube_spec(kind="nonlinear").replace(
            """STUDY:
cohort nominal:
  overrides:
    F = 0.42
  arms:
    arm structural:
      regimen = depot
""",
            """STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = depot
""",
        )
        + """
POPULATION:
sampling:
  n = 2
  seed = 12345

theta:
  F_pop = 0.42

parameters:
  F = F_pop
"""
    )


def _simple_tmdd_population_spec(*, seed: int = 12345) -> str:
    return (
        _simple_tmdd_execution_spec().replace(
            """  overrides:
    CL = 0.25 L/day
""",
            "",
        )
        + f"""
COVARIATES:
WT:
  unit = kg
  required = true

POPULATION:
sampling:
  n = 3
  seed = {seed}

theta:
  CL_pop = 0.25 L/day

covariates:
  WT ~ Normal(mean = 70 kg, sd = 5 kg)

random_effects:
  eta_CL ~ Normal(mean = 0, sd = 0.1)

parameters:
  CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)
"""
    )


def _simple_tmdd_population_dataset_spec(*, seed: int = 12345) -> str:
    return (
        _simple_tmdd_population_spec(seed=seed)
        + """

DATASETS:
dataset observations:
  kind = long
  id_from_meta = subject_id
  meta_cols = [subject_id, population_seed, covariate.WT, eta.eta_CL]
  variables:
    Ac = state:Ac unit=mg label="Central amount"
"""
    )


def _hybrid_population_spec() -> str:
    return (
        _straube_hybrid_execution_spec().replace(
            """  overrides:
    F = 0.42
""",
            "",
        )
        + """
POPULATION:
sampling:
  n = 2
  seed = 12345

theta:
  F_pop = 0.42

parameters:
  F = F_pop
"""
    )


def _simple_tmdd_execution_spec() -> str:
    return """\
EXPERIMENT: SimpleTMDDNonlinearExecution
VERSION: 1.0

MODEL:
module: models.models_py.simple_tmdd_hybrid
factory: make_model
kind: nonlinear

UNITS:
time: day
amount: mg
input: mg/day
volume: L
concentration: mg/L

TIME:
start = 0 day
end = 1 day
dt = 0.5 day

INITIAL:
Ac = 1 mg
R = 1 mg
Cplx = 0 mg

REGIMENS:
REGIMEN structural:

STUDY:
cohort nominal:
  overrides:
    CL = 0.25 L/day
  arms:
    arm structural:
      regimen = structural

EXECUTION:
engine = lin
backend = serial
return_params = true
"""


def _simple_tmdd_dataset_spec() -> str:
    return (
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  variables:
    Ac = state:Ac unit=mg label="Central amount"
    Cplx = state:Cplx unit=mg label="Complex amount"
"""
    )


def _simple_tmdd_residual_dataset_spec(
    *,
    kind: str,
    sigma_fields: str,
    seed: int = 12345,
) -> str:
    return (
        _simple_tmdd_execution_spec()
        + f"""

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg label="Central amount"
    R = state:R unit=mg label="Receptor amount"

RESIDUAL_ERROR:
error ac_err:
  applies_to = dataset observations variable Ac
  kind = {kind}
{sigma_fields}
  seed = {seed}
"""
    )


def _straube_hybrid_execution_spec() -> str:
    return """\
EXPERIMENT: StraubeHybridExecution
VERSION: 1.0

MODEL:
module: models.models_py.straubeNL
factory: make_model_hybrid
kind: hybrid

UNITS:
time: h
amount: mol
input: mol/h
volume: L
concentration: mol/L

TIME:
start = 0 h
end = 1 h
dt = 0.5 h

INITIAL:
MD = 1e-9 mol
MR = 1e-9 mol
MDR = 0 mol
MDP = 0 mol
Depot = 0 mol

REGIMENS:
REGIMEN structural:

STUDY:
cohort nominal:
  overrides:
    F = 0.42
  arms:
    arm structural:
      regimen = structural

EXECUTION:
engine = lin
backend = serial
return_params = true
"""


def _straube_hybrid_dataset_spec() -> str:
    return (
        _straube_hybrid_execution_spec()
        + """

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  variables:
    MD = state:MD unit=mol label="Central drug amount"
    MDR = state:MDR unit=mol label="Complex amount"
"""
    )


def _with_dynamic_input(source: str, block: str) -> str:
    return source.replace("REGIMENS:", f"{block}\nREGIMENS:", 1)


def _with_dynamic_state_jumps(source: str, block: str) -> str:
    return source.replace("REGIMENS:", f"{block}\nREGIMENS:", 1)


def _with_compact_regimen(source: str, block: str) -> str:
    return source.replace("REGIMENS:\nREGIMEN structural:\n", block, 1)


def _install_dynamic_observable_module(
    monkeypatch: pytest.MonkeyPatch,
    *,
    name: str,
    kind: str,
    evaluator: str = "normal",
    expose_evaluator: bool = True,
) -> str:
    module = types.ModuleType(name)

    @dataclass(frozen=True)
    class Params:
        k: float = 0.0

    from core.ownSetting.units import ureg

    def _observable(A: object, _t: object, _params: object) -> object:
        values = A[:, 0]
        if evaluator == "short":
            return values[:-1]
        if evaluator == "nan":
            return np.asarray([np.nan for _ in range(len(values))], dtype=float)
        return values * 2.0

    meta = {
        "model": name,
        "state_names": ("Ac",),
        "input_names": ("u",),
        "output_names": ("DoubleAc",),
        "observable_names": ("DoubleAc",),
        "observable_units": {"DoubleAc": "mg"},
        "observable_labels": {"DoubleAc": "Double central amount"},
        "t_unit": ureg.day,
        "A_unit": ureg.mg,
        "u_unit": ureg("mg/day"),
    }
    if expose_evaluator:
        meta["observable_evaluators"] = {"DoubleAc": _observable}

    if kind == "nonlinear":
        from core.models_py.nolinmodels import NonLinModel

        def build_rhs(_params: Params) -> tuple[object, dict[str, object]]:
            def rhs_user(A: object, _t: float, _u: object) -> object:
                return np.zeros_like(A, dtype=float)

            return rhs_user, dict(meta)

        module.make_model = lambda: NonLinModel(  # type: ignore[attr-defined]
            name=name,
            params=Params(),
            builder=build_rhs,
            state_names=("Ac",),
            input_names=("u",),
        )
    else:
        from core.models_py.hybridmodels import HybridLinNLModel
        from core.models_py.linmodels import LinMatrices

        def build_hybrid(_params: Params) -> tuple[object, object]:
            mats = LinMatrices(
                K=np.zeros((1, 1), dtype=float),
                B=np.zeros((1, 1), dtype=float),
                meta=dict(meta),
            )

            def g(_A: object, _t: float, _u: object) -> object:
                return np.zeros(1, dtype=float)

            return mats, g

        module.make_model = lambda: HybridLinNLModel(  # type: ignore[attr-defined]
            name=name,
            params=Params(),
            builder=build_hybrid,
            state_names=("Ac",),
            input_names=("u",),
            output_names=("DoubleAc",),
        )

    monkeypatch.setitem(sys.modules, name, module)
    return name


def _observable_dataset_spec(module_name: str, *, kind: str, variable: str = "DoubleAc") -> str:
    return f"""\
EXPERIMENT: DynamicObservableDataset
VERSION: 1.0

MODEL:
module: {module_name}
factory: make_model
kind: {kind}

UNITS:
time: day
amount: mg
input: mg/day
volume: L
concentration: mg/L

TIME:
start = 0 day
end = 2 day
dt = 1 day

INITIAL:
Ac = 2 mg

REGIMENS:
REGIMEN structural:

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = structural

EXECUTION:
engine = lin
backend = serial
return_params = true

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  variables:
    Ac = state:Ac unit=mg label="Central amount"
    Double = output:{variable} unit=mg label="Double central amount"
"""


def _forbid_nonlinear_adapter(monkeypatch: pytest.MonkeyPatch) -> dict[str, bool]:
    import core.scenarios.experiment_specs.dynamic as dynamic_runtime

    marker = {"called": False}

    def fail_if_called(*_args: object, **_kwargs: object) -> tuple[object, ...]:
        marker["called"] = True
        raise AssertionError("nonlinear execution adapter should not be called")

    monkeypatch.setattr(dynamic_runtime, "_execute_nonlinear_cases", fail_if_called)
    return marker


def _forbid_hybrid_manager(monkeypatch: pytest.MonkeyPatch) -> dict[str, bool]:
    import core.scenarios.engines.simulation_manager_split as split_runtime

    marker = {"called": False}

    class FailingSimulationManagerSplit:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            marker["called"] = True
            raise AssertionError("hybrid split manager should not be called")

    monkeypatch.setattr(split_runtime, "SimulationManagerSplit", FailingSimulationManagerSplit)
    return marker


def test_v1_0_accepts_declared_nonlinear_and_hybrid_model_kinds() -> None:
    nonlinear = parse_experiment_spec(_straube_spec(kind="nonlinear"))
    hybrid = parse_experiment_spec(_straube_spec(factory="make_model_hybrid", kind="hybrid"))

    assert nonlinear.version == "1.0"
    assert nonlinear.model.kind is ModelKind.NONLINEAR
    assert hybrid.model.kind is ModelKind.HYBRID
    assert validate_experiment_spec(nonlinear).ok
    assert validate_experiment_spec(hybrid).ok


def test_unknown_model_kind_is_rejected_by_parser() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Unsupported MODEL kind"):
        parse_experiment_spec(_straube_spec(kind="stochastic"))


@pytest.mark.parametrize("version", ["0.1", "0.1.1", "0.2", "0.3", "0.4"])
def test_model_kind_with_historical_source_version_is_rejected(version: str) -> None:
    text = _straube_spec(kind="nonlinear").replace("VERSION: 1.0", f"VERSION: {version}")

    with pytest.raises(ExperimentSpecParseError, match=r"Experiment version .*expected 1\.0"):
        parse_experiment_spec(text)


def test_nonlinear_model_bound_contract_resolves_without_execution() -> None:
    spec = parse_experiment_spec(_straube_spec(kind="nonlinear"))

    report = validate_experiment_spec_model_bound(spec)

    assert report.ok
    assert report.contract is not None
    assert report.contract.model_kind == "nonlinear"
    assert report.contract.state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    assert report.contract.input_names == ("u_depot",)
    assert "F" in report.contract.parameter_names


def test_dynamic_input_unknown_model_input_rejects_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = constant
values:
  missing = 1.0 mg/day
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("unknown model input" in issue.message for issue in report.errors)


def test_dynamic_input_missing_model_input_rejects_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_input(
            _straube_hybrid_execution_spec(),
            """DYNAMIC_INPUT:
kind = constant
values:
  u_depot = 0.0 mol/h
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("must declare all model inputs" in issue.message for issue in report.errors)


def test_dynamic_input_complete_named_mapping_passes_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_input(
            _straube_hybrid_execution_spec(),
            """DYNAMIC_INPUT:
kind = constant
values:
  u_depot = 0.0 mol/h
  u_synR = 1e-12 mol/h
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert report.ok


def test_dynamic_input_unit_mismatch_rejects_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = constant
values:
  u_c = 1.0 mg
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("not compatible with input unit" in issue.message for issue in report.errors)


def test_piecewise_dynamic_input_off_grid_rejects_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.25, 1.0] day
values:
  u_c = [0.0, 1.0, 0.0] mg/day
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("present in the simulation TIME grid" in issue.message for issue in report.errors)


def test_hybrid_model_bound_contract_resolves_from_inline_source() -> None:
    spec = parse_experiment_spec(_straube_spec(factory="make_model_hybrid", kind="hybrid"))

    report = validate_experiment_spec_model_bound(spec)

    assert report.ok
    assert report.contract is not None
    assert report.contract.model_kind == "hybrid"
    assert report.contract.state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    assert report.contract.input_names == ("u_depot", "u_synR")
    assert "F" in report.contract.parameter_names


def test_unknown_state_parameter_and_observable_fail_model_bound_validation() -> None:
    source = (
        _straube_spec(kind="nonlinear")
        .replace("Depot = 0 mol", "MissingState = 0 mol")
        .replace("F = 0.42", "MissingParameter = 0.42")
        + """
OUTPUTS:
variables:
  Cp:
    source = observable
    source_name = Cp
    unit = mol/L
"""
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    messages = "\n".join(issue.message for issue in report.errors)
    assert "MissingState" in messages
    assert "MissingParameter" in messages
    assert "unknown observable 'Cp'" in messages


def test_missing_nonlinear_initial_state_fails_model_bound_validation() -> None:
    spec = parse_experiment_spec(_straube_spec(kind="nonlinear").replace("Depot = 0 mol\n", ""))

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "require explicit initial values for all model states" in issue.message
        and "'Depot'" in issue.message
        for issue in report.errors
    )


def test_declared_kind_mismatch_fails_model_bound_validation() -> None:
    spec = parse_experiment_spec(_straube_spec(factory="make_model_hybrid", kind="nonlinear"))

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("does not match factory result" in issue.message for issue in report.errors)


def test_metrics_only_rejects_declared_nonlinear_static() -> None:
    source = """\
EXPERIMENT: NonlinearMetricsOnly
VERSION: 1.0

MODEL:
module: models.models_py.straubeNL
factory: make_model
kind: nonlinear

UNITS:
time: h
amount: mol
input: mol/h

STUDY:
cohort nominal:
  arms:
    arm structural:
      regimen = none

EXECUTION:
mode = metrics_only
engine = lin
backend = serial

METRICS:
metric vss:
  kind = vss_matrix
  source = model
  input = u_depot
  unit = L
"""
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec(spec)

    assert not report.ok
    assert any("metrics_only execution requires" in issue.message for issue in report.errors)
    assert any(
        "Matrix/LTI metric 'vss' requires a linear/LTI model" in issue.message
        for issue in report.errors
    )


def test_matrix_metric_against_inferred_nonlinear_model_rejects_model_bound(monkeypatch) -> None:
    monkeypatch.delitem(sys.modules, "core.metrics.ltimetrics", raising=False)
    source = (
        _straube_spec(kind=None)
        + """
METRICS:
metric vss:
  kind = vss_matrix
  source = model
  input = u_depot
  unit = L
"""
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "Matrix/LTI metric 'vss' requires a linear/LTI model" in issue.message
        for issue in report.errors
    )
    assert "core.metrics.ltimetrics" not in sys.modules


def test_nonlinear_spec_lowers_to_inert_dynamic_runtime_descriptor() -> None:
    lowered = prepare_experiment(parse_experiment_spec(_straube_spec(kind="nonlinear")))

    runtime = lowered.dynamic_runtime
    assert isinstance(runtime, LoweredDynamicRuntimeSpec)
    assert lowered.sim_spec is None
    assert runtime.model_kind is ModelKind.NONLINEAR
    assert runtime.state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    assert runtime.input_names == ("u_depot",)
    assert runtime.dynamic_input.kind is DynamicInputKind.ZERO
    assert runtime.dynamic_input.values == (0.0,)
    assert runtime.observable_names == ()
    assert "F" in runtime.parameter_names
    assert runtime.time_unit == "h"
    assert runtime.time_grid == (0.0, 1.0)
    assert runtime.initial_state["Depot"] == "0 mol"
    assert runtime.input_policy["bolus_mode"] == "state_jump"
    assert runtime.execution_policy["mode"] == "simulation"
    assert runtime.metadata["regimen_names"] == ("depot",)
    assert runtime.metadata["dose_event_count"] == 1
    with pytest.raises(TypeError):
        runtime.initial_state["Depot"] = "1 mol"  # type: ignore[index]
    with pytest.raises(TypeError):
        runtime.metadata["dose_event_count"] = 2  # type: ignore[index]


def test_hybrid_spec_lowers_to_inert_dynamic_runtime_descriptor() -> None:
    spec = parse_experiment_spec(_straube_spec(factory="make_model_hybrid", kind="hybrid"))
    lowered = prepare_experiment(spec)

    runtime = lowered.dynamic_runtime
    assert isinstance(runtime, LoweredDynamicRuntimeSpec)
    assert lowered.sim_spec is None
    assert runtime.model_kind is ModelKind.HYBRID
    assert runtime.state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    assert runtime.input_names == ("u_depot", "u_synR")
    assert runtime.dynamic_input.kind is DynamicInputKind.ZERO
    assert runtime.dynamic_input.values == (0.0, 0.0)
    assert runtime.time_grid == (0.0, 1.0)
    with pytest.raises(FrozenInstanceError):
        runtime.model_kind = ModelKind.LINEAR  # type: ignore[misc]


def test_constant_dynamic_input_lowers_to_inert_numeric_descriptor() -> None:
    lowered = prepare_experiment(
        parse_experiment_spec(
            _with_dynamic_input(
                _simple_tmdd_execution_spec(),
                """DYNAMIC_INPUT:
kind = constant
values:
  u_c = 1.0 mg/day
""",
            )
        )
    )

    runtime = lowered.dynamic_runtime
    assert runtime is not None
    assert runtime.dynamic_input.kind is DynamicInputKind.CONSTANT
    assert runtime.dynamic_input.input_names == ("u_c",)
    assert runtime.dynamic_input.values == (1.0,)
    assert runtime.dynamic_input.times == ()
    assert runtime.dynamic_input.series == ()
    assert not callable(runtime.dynamic_input.values)


def test_piecewise_dynamic_input_lowers_to_inert_numeric_descriptor() -> None:
    lowered = prepare_experiment(
        parse_experiment_spec(
            _with_dynamic_input(
                _simple_tmdd_execution_spec(),
                """DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.5, 1.0] day
values:
  u_c = [0.0, 1.0, 0.0] mg/day
""",
            )
        )
    )

    runtime = lowered.dynamic_runtime
    assert runtime is not None
    assert runtime.dynamic_input.kind is DynamicInputKind.PIECEWISE_CONSTANT
    assert runtime.dynamic_input.input_names == ("u_c",)
    assert runtime.dynamic_input.times == (0.0, 0.5, 1.0)
    assert runtime.dynamic_input.series == ((0.0,), (1.0,), (0.0,))
    assert not callable(runtime.dynamic_input.series)


def test_nonlinear_cases_materialize_without_simulation_execution() -> None:
    lowered = prepare_experiment(parse_experiment_spec(_straube_spec(kind="nonlinear")))

    cases = materialize_experiment_cases(lowered)

    assert tuple(case.case_idx for case in cases) == (0,)
    case = cases[0]
    assert "F" in case.overrides
    assert case.meta["regimen"] == "depot"
    assert case.provenance["experiment_name"] == "StraubeV04"
    with pytest.raises(TypeError):
        case.overrides["F"] = 0.2  # type: ignore[index]
    with pytest.raises(TypeError):
        case.meta["regimen"] = "changed"  # type: ignore[index]


def test_nonlinear_population_cases_materialize_subject_metadata_and_overrides() -> None:
    lowered = prepare_experiment(parse_experiment_spec(_straube_population_spec()))

    cases = materialize_experiment_cases(lowered)

    assert tuple(case.case_idx for case in cases) == (0, 1)
    assert tuple(case.meta["subject_id"] for case in cases) == (1, 2)
    assert all("F" in case.overrides for case in cases)
    assert all(case.meta["regimen"] == "depot" for case in cases)
    assert lowered.population_materialization is not None
    assert len(lowered.population_materialization.subjects) == 2


def test_nonlinear_dynamic_population_cases_materialize_subject_metadata_and_overrides() -> None:
    lowered = prepare_experiment(parse_experiment_spec(_simple_tmdd_population_spec()))

    cases = materialize_experiment_cases(lowered)

    assert tuple(case.case_idx for case in cases) == (0, 1, 2)
    assert tuple(case.meta["subject_id"] for case in cases) == (1, 2, 3)
    assert all(case.meta["population_seed"] == 12345 for case in cases)
    assert all("covariate.WT" in case.meta for case in cases)
    assert all("eta.eta_CL" in case.meta for case in cases)
    assert all("CL" in case.overrides for case in cases)
    assert len({float(case.overrides["CL"].to("L/day").magnitude) for case in cases}) > 1
    assert lowered.population_materialization is not None
    assert len(lowered.population_materialization.subjects) == 3


def test_dynamic_population_unknown_parameter_target_rejects_model_bound() -> None:
    spec = parse_experiment_spec(
        _simple_tmdd_population_spec().replace(
            "  CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)",
            "  MissingParameter = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "Population parameter target 'MissingParameter'" in issue.message for issue in report.errors
    )


def test_nonlinear_dynamic_population_seed_reproducibility() -> None:
    first = run_experiment_spec(_simple_tmdd_population_dataset_spec(seed=12345))
    second = run_experiment_spec(_simple_tmdd_population_dataset_spec(seed=12345))
    different = run_experiment_spec(_simple_tmdd_population_dataset_spec(seed=54321))

    first_dataset = (
        first.datasets["observations"]
        .sort_values(["CASE_IDX", "VAR", "TIME"])
        .reset_index(drop=True)
    )
    second_dataset = (
        second.datasets["observations"]
        .sort_values(["CASE_IDX", "VAR", "TIME"])
        .reset_index(drop=True)
    )
    different_dataset = (
        different.datasets["observations"]
        .sort_values(["CASE_IDX", "VAR", "TIME"])
        .reset_index(drop=True)
    )

    assert first_dataset.equals(second_dataset)
    assert not first_dataset["covariate.WT"].equals(different_dataset["covariate.WT"])


def test_nonlinear_dynamic_population_executes_subject_cases_without_run_study(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import core.scenarios.study_api as study_api

    called = False

    def fake_run_study(*_args: object, **_kwargs: object) -> tuple[object, ...]:
        nonlocal called
        called = True
        return (object(),)

    monkeypatch.setattr(study_api, "run_study", fake_run_study)

    result = run_experiment_spec(_simple_tmdd_population_spec())

    assert called is False
    assert result.provenance["execution_backend"] == "dynamic_nonlinear"
    assert len(result.materialized_cases) == 3
    assert len(result.outcomes) == 3
    assert tuple(outcome.case_idx for outcome in result.outcomes) == (0, 1, 2)
    assert tuple(outcome.meta["subject_id"] for outcome in result.outcomes) == (1, 2, 3)
    assert all(outcome.meta["population_seed"] == 12345 for outcome in result.outcomes)
    assert (
        len({float(outcome.overrides["CL"].to("L/day").magnitude) for outcome in result.outcomes})
        > 1
    )
    trajectories = [
        np.asarray(getattr(outcome.A, "magnitude", outcome.A), dtype=float)
        for outcome in result.outcomes
    ]
    assert all(np.isfinite(values).all() for values in trajectories)
    assert not np.allclose(trajectories[0], trajectories[1])


def test_nonlinear_dynamic_population_inputs_infusions_and_state_jumps_apply_per_subject() -> None:
    source = _with_dynamic_state_jumps(
        _with_dynamic_input(
            _simple_tmdd_population_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion input1:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        ),
        """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 day
  amount = 2.0 mg
""",
    )

    result = run_experiment_spec(source)

    assert len(result.outcomes) == 3
    ac_index = result.outcomes[0].state_names.index("Ac")
    for outcome in result.outcomes:
        values = np.asarray(getattr(outcome.A, "magnitude", outcome.A), dtype=float)
        assert values[0, ac_index] == pytest.approx(3.0)
        assert np.isfinite(values).all()


def test_nonlinear_dynamic_population_compact_regimen_matches_explicit_primitive() -> None:
    compact = run_experiment_spec(
        _with_compact_regimen(
            _simple_tmdd_population_spec(),
            """REGIMENS:
REGIMEN structural:
  bolus loading:
    target_state = Ac
    time = 0.0 day
    amount = 1.0 mg
""",
        )
    )
    explicit = run_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_population_spec(),
            """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 day
  amount = 1.0 mg
""",
        )
    )

    assert len(compact.outcomes) == len(explicit.outcomes) == 3
    assert all(outcome.meta["population_seed"] == 12345 for outcome in compact.outcomes)
    for compact_outcome, explicit_outcome in zip(compact.outcomes, explicit.outcomes, strict=True):
        compact_values = np.asarray(getattr(compact_outcome.A, "magnitude", compact_outcome.A))
        explicit_values = np.asarray(getattr(explicit_outcome.A, "magnitude", explicit_outcome.A))
        assert np.allclose(compact_values, explicit_values)


def test_nonlinear_dynamic_population_dataset_preserves_subject_metadata() -> None:
    result = run_experiment_spec(_simple_tmdd_population_dataset_spec())

    table = result.datasets["observations"]
    assert len(result.outcomes) == 3
    assert set(table["CASE_IDX"]) == {0, 1, 2}
    assert set(table["ID"]) == {1, 2, 3}
    assert set(table["subject_id"]) == {1, 2, 3}
    assert set(table["population_seed"]) == {12345}
    assert {"covariate.WT", "eta.eta_CL"} <= set(table.columns)
    assert "__experiment_root__" not in table.columns
    assert table.groupby("CASE_IDX")["ID"].nunique().eq(1).all()


def test_nonlinear_dynamic_population_observable_dataset_uses_explicit_outputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = _install_dynamic_observable_module(
        monkeypatch,
        name="fake_dynamic_observable_population",
        kind="nonlinear",
    )
    source = (
        _observable_dataset_spec(module_name, kind="nonlinear")
        .replace("id_from_meta = arm", "id_from_meta = subject_id")
        .replace(
            "meta_cols = [cohort, arm, regimen]",
            "meta_cols = [subject_id, population_seed]",
        )
        .replace(
            "DATASETS:",
            """POPULATION:
sampling:
  n = 2
  seed = 12345

theta:
  k_pop = 0.0

parameters:
  k = k_pop

DATASETS:""",
        )
    )

    result = run_experiment_spec(source)

    table = result.datasets["observations"]
    assert set(table["ID"]) == {1, 2}
    assert set(table["VAR"]) == {"Ac", "Double"}
    assert set(table["subject_id"]) == {1, 2}
    assert set(table["population_seed"]) == {12345}


def test_nonlinear_dynamic_population_profile_metrics_group_per_subject() -> None:
    source = (
        _simple_tmdd_population_dataset_spec()
        + """

METRICS:
metric cmax_ac:
  kind = cmax
  source = dataset observations
  variable = Ac
  unit = mg

metric auc_ac:
  kind = auc
  source = dataset observations
  variable = Ac
  group_by = [CASE_IDX, ID]
  unit = day*mg
"""
    )

    result = run_experiment_spec(source)

    cmax = result.metrics["cmax_ac"]
    auc = result.metrics["auc_ac"]
    assert cmax["CASE_IDX"].tolist() == [0, 1, 2]
    assert cmax["ID"].tolist() == [1, 2, 3]
    assert auc["CASE_IDX"].tolist() == [0, 1, 2]
    assert auc["ID"].tolist() == [1, 2, 3]
    assert cmax["value"].notna().all()
    assert auc["value"].notna().all()


def test_hybrid_dynamic_population_executes_subject_cases() -> None:
    result = run_experiment_spec(_hybrid_population_spec())

    assert result.provenance["execution_backend"] == "dynamic_hybrid_split"
    assert len(result.materialized_cases) == 2
    assert len(result.outcomes) == 2
    assert tuple(outcome.case_idx for outcome in result.outcomes) == (0, 1)
    assert tuple(outcome.meta["subject_id"] for outcome in result.outcomes) == (1, 2)
    assert all(outcome.meta["population_seed"] == 12345 for outcome in result.outcomes)
    assert all("F" in outcome.overrides for outcome in result.outcomes)
    assert all(outcome.model_kind == "hybrid" for outcome in result.outcomes)


def test_nonlinear_dose_event_rejects_before_run_study_and_adapter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import core.scenarios.study_api as study_api

    called = False

    def fake_run_study(*_args: object, **_kwargs: object) -> tuple[object, ...]:
        nonlocal called
        called = True
        return (object(),)

    monkeypatch.setattr(study_api, "run_study", fake_run_study)
    adapter = _forbid_nonlinear_adapter(monkeypatch)
    spec = parse_experiment_spec(_straube_legacy_cmt_spec(kind="nonlinear"))

    with pytest.raises(ExperimentSpecValidationError) as exc_info:
        run_experiment_spec(spec)
    assert any("declares cmt" in issue.message for issue in exc_info.value.diagnostics)
    assert called is False
    assert adapter["called"] is False


def test_supported_hybrid_split_spec_executes_deterministically_without_run_study(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import core.scenarios.study_api as study_api

    called = False

    def fake_run_study(*_args: object, **_kwargs: object) -> tuple[object, ...]:
        nonlocal called
        called = True
        return (object(),)

    monkeypatch.setattr(study_api, "run_study", fake_run_study)
    adapter = _forbid_nonlinear_adapter(monkeypatch)

    result = run_experiment_spec(_straube_hybrid_execution_spec())

    assert called is False
    assert adapter["called"] is False
    assert result.provenance["execution_backend"] == "dynamic_hybrid_split"
    assert result.datasets == {}
    assert result.dataset_artifacts == {}
    assert result.metrics == {}
    assert result.metric_artifacts == {}
    assert len(result.materialized_cases) == 1
    assert len(result.outcomes) == 1
    outcome = result.outcomes[0]
    assert outcome.case_idx == 0
    assert outcome.model_kind == "hybrid"
    assert outcome.state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    assert outcome.meta["regimen"] == "structural"
    assert "F" in outcome.overrides
    t_values = np.asarray(getattr(outcome.t, "magnitude", outcome.t), dtype=float)
    a_values = np.asarray(getattr(outcome.A, "magnitude", outcome.A), dtype=float)
    assert tuple(t_values) == (0.0, 0.5, 1.0)
    assert a_values.shape == (3, 5)
    assert np.isfinite(a_values).all()
    assert outcome.params is not None


def test_hybrid_dose_event_rejects_before_split_manager(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    split_manager = _forbid_hybrid_manager(monkeypatch)

    with pytest.raises(
        ExperimentSpecExecutionError,
        match="input/event execution is not implemented",
    ):
        run_experiment_spec(_straube_spec(factory="make_model_hybrid", kind="hybrid"))
    assert split_manager["called"] is False


def test_hybrid_input_options_reject_zero_input_guard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    split_manager = _forbid_hybrid_manager(monkeypatch)
    source = _straube_hybrid_execution_spec().replace(
        "REGIMENS:",
        "INPUT_OPTIONS:\nbolus_mode = state_jump\n\nREGIMENS:",
    )

    with pytest.raises(
        ExperimentSpecExecutionError,
        match="zero-input execution is allowed only for specs without declared hybrid input events",
    ):
        run_experiment_spec(source)
    assert split_manager["called"] is False


def test_hybrid_split_state_dataset_executes_from_dynamic_outcomes() -> None:
    result = run_experiment_spec(_straube_hybrid_dataset_spec())

    assert len(result.outcomes) == 1
    assert result.metrics == {}
    assert tuple(result.datasets) == ("observations",)
    table = result.datasets["observations"]
    assert {"CASE_IDX", "ID", "TIME", "VAR", "VALUE", "UNIT", "LABEL"} <= set(table.columns)
    assert {"cohort", "arm", "regimen"} <= set(table.columns)
    assert set(table["VAR"]) == {"MD", "MDR"}
    assert set(table["UNIT"]) == {"mol"}
    assert tuple(sorted(table["TIME"].unique())) == (0.0, 0.5, 1.0)
    assert set(table["ID"]) == {"structural"}
    outcome = result.outcomes[0]
    md_values = table[table["VAR"] == "MD"].sort_values("TIME")["VALUE"].to_numpy()
    out_values = np.asarray(outcome.A[:, outcome.state_names.index("MD")].to("mol").magnitude)
    assert np.allclose(md_values, out_values)


def test_hybrid_dataset_profile_metric_executes_after_dynamic_dataset() -> None:
    source = (
        _straube_hybrid_execution_spec()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    MD = state:MD unit=mol label="Central drug amount"

METRICS:
metric cmax_md:
  kind = cmax
  source = dataset observations
  variable = MD
  unit = mol
"""
    )

    result = run_experiment_spec(source)

    assert tuple(result.metrics) == ("cmax_md",)
    metric = result.metrics["cmax_md"]
    profile = result.datasets["observations"]
    md_profile = profile[profile["VAR"] == "MD"]
    expected = md_profile["VALUE"].max()
    assert tuple(metric.columns) == ("CASE_IDX", "ID", "metric", "kind", "value", "unit")
    assert metric["CASE_IDX"].iloc[0] == 0
    assert metric["ID"].iloc[0] == md_profile["ID"].iloc[0]
    assert metric["kind"].iloc[0] == "cmax"
    assert metric["value"].iloc[0] == pytest.approx(expected)


def test_hybrid_population_with_compact_dose_events_remains_rejected() -> None:
    source = (
        _straube_legacy_cmt_spec(kind="nonlinear").replace(
            """  overrides:
    F = 0.42
""",
            "",
        )
        + """
POPULATION:
sampling:
  n = 2
  seed = 12345

theta:
  F_pop = 0.42

parameters:
  F = F_pop
"""
    )
    source = source.replace("factory: make_model", "factory: make_model_hybrid").replace(
        "kind: nonlinear", "kind: hybrid"
    )

    with pytest.raises(ExperimentSpecValidationError) as exc_info:
        run_experiment_spec(source)
    assert any("declares cmt" in issue.message for issue in exc_info.value.diagnostics)


def test_hybrid_metrics_only_rejects_static() -> None:
    source = (
        _straube_hybrid_execution_spec().replace(
            "EXECUTION:\nengine = lin",
            """EXECUTION:
mode = metrics_only
engine = lin""",
        )
        + """

METRICS:
metric vss:
  kind = vss_matrix
  source = model
  input = u_depot
  unit = L
"""
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec(spec)

    assert not report.ok
    assert any("metrics_only execution requires" in issue.message for issue in report.errors)
    assert any(
        "Matrix/LTI metric 'vss' requires a linear/LTI model" in issue.message
        for issue in report.errors
    )


def test_hybrid_matrix_metric_rejects_model_bound() -> None:
    source = (
        _straube_hybrid_execution_spec()
        + """

METRICS:
metric vss:
  kind = vss_matrix
  source = model
  input = u_depot
  unit = L
"""
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "Matrix/LTI metric 'vss' requires a linear/LTI model" in issue.message
        for issue in report.errors
    )


def test_supported_nonlinear_spec_executes_deterministically_without_run_study(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import core.scenarios.study_api as study_api

    called = False

    def fake_run_study(*_args: object, **_kwargs: object) -> tuple[object, ...]:
        nonlocal called
        called = True
        return (object(),)

    monkeypatch.setattr(study_api, "run_study", fake_run_study)

    result = run_experiment_spec(_simple_tmdd_execution_spec())

    assert called is False
    assert result.provenance["execution_backend"] == "dynamic_nonlinear"
    assert result.datasets == {}
    assert result.dataset_artifacts == {}
    assert result.metrics == {}
    assert result.metric_artifacts == {}
    assert len(result.materialized_cases) == 1
    assert len(result.outcomes) == 1
    outcome = result.outcomes[0]
    assert outcome.case_idx == 0
    assert outcome.model_kind == "nonlinear"
    assert outcome.state_names == ("Ac", "R", "Cplx")
    assert outcome.meta["regimen"] == "structural"
    assert "CL" in outcome.overrides
    t_values = np.asarray(getattr(outcome.t, "magnitude", outcome.t), dtype=float)
    a_values = np.asarray(getattr(outcome.A, "magnitude", outcome.A), dtype=float)
    assert tuple(t_values) == (0.0, 0.5, 1.0)
    assert a_values.shape == (3, 3)
    assert np.isfinite(a_values).all()
    assert outcome.params is not None


def test_nonlinear_constant_dynamic_input_changes_state_trajectory() -> None:
    zero_result = run_experiment_spec(_simple_tmdd_execution_spec())
    input_result = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = constant
values:
  u_c = 1.0 mg/day
""",
        )
    )

    zero_values = np.asarray(
        getattr(zero_result.outcomes[0].A, "magnitude", zero_result.outcomes[0].A)
    )
    input_values = np.asarray(
        getattr(input_result.outcomes[0].A, "magnitude", input_result.outcomes[0].A)
    )
    assert input_result.outcomes[0].state_names == ("Ac", "R", "Cplx")
    assert np.isfinite(input_values).all()
    assert not np.allclose(input_values, zero_values)


def test_nonlinear_piecewise_dynamic_input_on_time_grid_executes() -> None:
    result = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.5, 1.0] day
values:
  u_c = [0.0, 1.0, 0.0] mg/day
""",
        )
    )

    values = np.asarray(getattr(result.outcomes[0].A, "magnitude", result.outcomes[0].A))
    assert values.shape == (3, 3)
    assert np.isfinite(values).all()


def test_dynamic_state_jump_known_target_passes_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.5 day
  amount = 1.0 mg
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert report.ok


@pytest.mark.parametrize("target_state", ["u_c", "Cp"])
def test_dynamic_state_jump_does_not_fallback_to_input_or_observable_names(
    target_state: str,
) -> None:
    spec = parse_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_execution_spec(),
            f"""DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = {target_state}
  time = 0.5 day
  amount = 1.0 mg
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("unknown model state" in issue.message for issue in report.errors)


def test_dynamic_state_jump_off_grid_rejects_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.25 day
  amount = 1.0 mg
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "must be present in the simulation TIME grid" in issue.message for issue in report.errors
    )


def test_dynamic_state_jump_lowers_to_inert_ordered_specs() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.5 day
  amount = 1.0 mg

jump receptor:
  target_state = R
  time = 0.5 day
  amount = 2.0 mg
""",
        )
    )

    lowered = prepare_experiment(spec)

    jumps = lowered.dynamic_runtime.dynamic_state_jumps
    assert tuple(jump.name for jump in jumps) == ("loading", "receptor")
    assert tuple(jump.target_state for jump in jumps) == ("Ac", "R")
    assert tuple(jump.state_index for jump in jumps) == (0, 1)
    assert tuple(jump.time for jump in jumps) == (0.5, 0.5)
    assert tuple(jump.amount for jump in jumps) == (1.0, 2.0)
    with pytest.raises(FrozenInstanceError):
        jumps[0].amount = 3.0  # type: ignore[misc]


def test_nonlinear_state_jump_at_t0_is_reported_post_jump() -> None:
    zero_result = run_experiment_spec(_simple_tmdd_execution_spec())
    jump_result = run_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 day
  amount = 2.0 mg
""",
        )
    )

    zero_values = np.asarray(
        getattr(zero_result.outcomes[0].A, "magnitude", zero_result.outcomes[0].A)
    )
    jump_values = np.asarray(
        getattr(jump_result.outcomes[0].A, "magnitude", jump_result.outcomes[0].A)
    )
    assert jump_values[0, 0] - zero_values[0, 0] == pytest.approx(2.0)


def test_nonlinear_same_time_state_jumps_sum_deterministically() -> None:
    zero_result = run_experiment_spec(_simple_tmdd_execution_spec())
    jump_result = run_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_STATE_JUMPS:
jump loading_a:
  target_state = Ac
  time = 0.0 day
  amount = 1.0 mg

jump loading_b:
  target_state = Ac
  time = 0.0 day
  amount = 2.0 mg
""",
        )
    )

    zero_values = np.asarray(
        getattr(zero_result.outcomes[0].A, "magnitude", zero_result.outcomes[0].A)
    )
    jump_values = np.asarray(
        getattr(jump_result.outcomes[0].A, "magnitude", jump_result.outcomes[0].A)
    )
    assert jump_values[0, 0] - zero_values[0, 0] == pytest.approx(3.0)


def test_nonlinear_mid_grid_state_jump_preserves_pre_jump_trajectory() -> None:
    zero_result = run_experiment_spec(_simple_tmdd_execution_spec())
    jump_result = run_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_STATE_JUMPS:
jump rescue:
  target_state = Ac
  time = 0.5 day
  amount = 1.0 mg
""",
        )
    )

    zero_values = np.asarray(
        getattr(zero_result.outcomes[0].A, "magnitude", zero_result.outcomes[0].A)
    )
    jump_values = np.asarray(
        getattr(jump_result.outcomes[0].A, "magnitude", jump_result.outcomes[0].A)
    )
    assert np.allclose(jump_values[0], zero_values[0])
    assert jump_values[1, 0] - zero_values[1, 0] == pytest.approx(1.0)


def test_nonlinear_state_jump_combines_with_constant_input() -> None:
    constant_source = _with_dynamic_input(
        _simple_tmdd_execution_spec(),
        """DYNAMIC_INPUT:
kind = constant
values:
  u_c = 1.0 mg/day
""",
    )
    jump_result = run_experiment_spec(
        _with_dynamic_state_jumps(
            constant_source,
            """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 day
  amount = 2.0 mg
""",
        )
    )

    values = np.asarray(getattr(jump_result.outcomes[0].A, "magnitude", jump_result.outcomes[0].A))
    assert values[0, 0] == pytest.approx(3.0)
    assert np.isfinite(values).all()


def test_nonlinear_state_jump_and_infusion_boundary_share_grid_knot() -> None:
    infusion_source = _with_dynamic_input(
        _simple_tmdd_execution_spec(),
        """DYNAMIC_INPUT:
kind = infusion
events:
  infusion dose1:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
    )
    infusion_result = run_experiment_spec(infusion_source)
    jump_result = run_experiment_spec(
        _with_dynamic_state_jumps(
            infusion_source,
            """DYNAMIC_STATE_JUMPS:
jump rescue:
  target_state = Ac
  time = 0.5 day
  amount = 1.0 mg
""",
        )
    )

    infusion_values = np.asarray(
        getattr(infusion_result.outcomes[0].A, "magnitude", infusion_result.outcomes[0].A)
    )
    jump_values = np.asarray(
        getattr(jump_result.outcomes[0].A, "magnitude", jump_result.outcomes[0].A)
    )
    assert np.allclose(jump_values[0], infusion_values[0])
    assert jump_values[1, 0] - infusion_values[1, 0] == pytest.approx(1.0)


def test_dynamic_infusion_known_input_passes_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion dose1:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert report.ok


def test_dynamic_infusion_unknown_input_rejects_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion dose1:
    input = missing_input
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("unknown model input" in issue.message for issue in report.errors)


def test_dynamic_infusion_does_not_fallback_to_state_names() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion dose1:
    input = Ac
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("unknown model input" in issue.message for issue in report.errors)


def test_dynamic_infusion_lowers_to_inert_ordered_events() -> None:
    spec = parse_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion dose1:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
  infusion inf2:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    rate = 2.0 mg/day
""",
        )
    )

    lowered = prepare_experiment(spec)

    dynamic_input = lowered.dynamic_runtime.dynamic_input
    assert dynamic_input.kind is DynamicInputKind.INFUSION
    assert tuple(event.name for event in dynamic_input.infusions) == ("dose1", "inf2")
    assert tuple(event.rate for event in dynamic_input.infusions) == (2.0, 2.0)
    with pytest.raises(FrozenInstanceError):
        dynamic_input.infusions[0].rate = 3.0  # type: ignore[misc]


def test_compact_dynamic_regimen_known_targets_pass_model_bound() -> None:
    spec = parse_experiment_spec(
        _with_compact_regimen(
            _simple_tmdd_execution_spec(),
            """REGIMENS:
REGIMEN structural:
  bolus loading:
    target_state = Ac
    time = 0.0 day
    amount = 1.0 mg
  infusion maintain:
    input = u_c
    time = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
    )

    report = validate_experiment_spec_model_bound(spec)

    assert report.ok


@pytest.mark.parametrize(
    ("event_block", "message"),
    [
        (
            """  bolus loading:
    time = 0.0 day
    amount = 1.0 mg
""",
            "requires target_state",
        ),
        (
            """  infusion maintain:
    time = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
            "requires input",
        ),
        (
            """  bolus loading:
    target_state = Ac
    time = 0.0 day
    amount = 1.0 mg
    ss = true
""",
            "steady-state dosing is not supported",
        ),
    ],
)
def test_compact_dynamic_regimen_static_guards(event_block: str, message: str) -> None:
    spec = parse_experiment_spec(
        _with_compact_regimen(
            _simple_tmdd_execution_spec(),
            f"""REGIMENS:
REGIMEN structural:
{event_block}""",
        )
    )

    report = validate_experiment_spec(spec)

    assert not report.ok
    assert any(message in issue.message for issue in report.errors)


def test_compact_dynamic_regimen_rejects_public_cmt() -> None:
    spec = parse_experiment_spec(
        _with_compact_regimen(
            _simple_tmdd_execution_spec(),
            """REGIMENS:
REGIMEN structural:
  bolus loading:
    target_state = Ac
    cmt = 1
    time = 0.0 day
    amount = 1.0 mg
""",
        )
    )

    report = validate_experiment_spec(spec)

    assert not report.ok
    assert any("declares cmt" in issue.message for issue in report.errors)


def test_compact_dynamic_regimen_unknown_state_or_input_rejects_model_bound() -> None:
    source = _with_compact_regimen(
        _simple_tmdd_execution_spec(),
        """REGIMENS:
REGIMEN structural:
  bolus loading:
    target_state = missing_state
    time = 0.0 day
    amount = 1.0 mg
  infusion maintain:
    input = missing_input
    time = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("unknown target_state" in issue.message for issue in report.errors)
    assert any("unknown input" in issue.message for issue in report.errors)


def test_compact_dynamic_regimen_lowers_to_inert_dynamic_primitives() -> None:
    spec = parse_experiment_spec(
        _with_compact_regimen(
            _simple_tmdd_execution_spec(),
            """REGIMENS:
REGIMEN structural:
  infusion maintain:
    input = u_c
    time = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
    tag = inf
  bolus loading:
    target_state = Ac
    time = 0.0 day
    amount = 1.0 mg
    ii = 0.5 day
    addl = 2
    tag = load
""",
        )
    )

    lowered = prepare_experiment(spec)

    runtime = lowered.dynamic_runtime
    assert runtime.dynamic_input.kind is DynamicInputKind.INFUSION
    infusion = runtime.dynamic_input.infusions[0]
    assert infusion.name == "structural.maintain"
    assert infusion.input_name == "u_c"
    assert infusion.rate == pytest.approx(2.0)
    assert infusion.provenance["source"] == "regimen"
    assert infusion.provenance["tag"] == "inf"
    jumps = runtime.dynamic_state_jumps
    assert tuple(jump.name for jump in jumps) == (
        "structural.loading",
        "structural.loading.1",
        "structural.loading.2",
    )
    assert tuple(jump.time for jump in jumps) == (0.0, 0.5, 1.0)
    assert all(jump.provenance["tag"] == "load" for jump in jumps)
    with pytest.raises(FrozenInstanceError):
        jumps[0].amount = 3.0  # type: ignore[misc]


def test_compact_dynamic_bolus_matches_equivalent_explicit_state_jump() -> None:
    compact = run_experiment_spec(
        _with_compact_regimen(
            _simple_tmdd_execution_spec(),
            """REGIMENS:
REGIMEN structural:
  bolus loading:
    target_state = Ac
    time = 0.0 day
    amount = 2.0 mg
""",
        )
    )
    explicit = run_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 day
  amount = 2.0 mg
""",
        )
    )

    compact_values = np.asarray(getattr(compact.outcomes[0].A, "magnitude", compact.outcomes[0].A))
    explicit_values = np.asarray(
        getattr(explicit.outcomes[0].A, "magnitude", explicit.outcomes[0].A)
    )
    assert np.allclose(compact_values, explicit_values)


def test_compact_dynamic_infusion_matches_equivalent_explicit_infusion() -> None:
    compact = run_experiment_spec(
        _with_compact_regimen(
            _simple_tmdd_execution_spec(),
            """REGIMENS:
REGIMEN structural:
  infusion maintain:
    input = u_c
    time = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
    )
    explicit = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion maintain:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
    )

    compact_values = np.asarray(getattr(compact.outcomes[0].A, "magnitude", compact.outcomes[0].A))
    explicit_values = np.asarray(
        getattr(explicit.outcomes[0].A, "magnitude", explicit.outcomes[0].A)
    )
    assert np.allclose(compact_values, explicit_values)


def test_compact_dynamic_repeated_bolus_matches_explicit_repeated_jumps() -> None:
    compact = run_experiment_spec(
        _with_compact_regimen(
            _simple_tmdd_execution_spec(),
            """REGIMENS:
REGIMEN structural:
  bolus loading:
    target_state = Ac
    time = 0.0 day
    amount = 1.0 mg
    ii = 0.5 day
    addl = 2
""",
        )
    )
    explicit = run_experiment_spec(
        _with_dynamic_state_jumps(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_STATE_JUMPS:
jump loading0:
  target_state = Ac
  time = 0.0 day
  amount = 1.0 mg

jump loading1:
  target_state = Ac
  time = 0.5 day
  amount = 1.0 mg

jump loading2:
  target_state = Ac
  time = 1.0 day
  amount = 1.0 mg
""",
        )
    )

    compact_values = np.asarray(getattr(compact.outcomes[0].A, "magnitude", compact.outcomes[0].A))
    explicit_values = np.asarray(
        getattr(explicit.outcomes[0].A, "magnitude", explicit.outcomes[0].A)
    )
    assert np.allclose(compact_values, explicit_values)


def test_compact_dynamic_repeated_infusion_matches_explicit_repeated_infusions() -> None:
    compact = run_experiment_spec(
        _with_compact_regimen(
            _simple_tmdd_execution_spec(),
            """REGIMENS:
REGIMEN structural:
  infusion maintain:
    input = u_c
    time = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
    ii = 0.5 day
    addl = 1
""",
        )
    )
    explicit = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion maintain0:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
  infusion maintain1:
    input = u_c
    start = 0.5 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
    )

    compact_values = np.asarray(getattr(compact.outcomes[0].A, "magnitude", compact.outcomes[0].A))
    explicit_values = np.asarray(
        getattr(explicit.outcomes[0].A, "magnitude", explicit.outcomes[0].A)
    )
    assert np.allclose(compact_values, explicit_values)


def test_dynamic_events_artifact_records_explicit_dynamic_primitives() -> None:
    source = (
        _with_dynamic_input(
            _with_dynamic_state_jumps(
                _simple_tmdd_execution_spec(),
                """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.0 day
  amount = 2.0 mg
""",
            ),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion maintain:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
        + """

DATASETS:
dataset dynamic_events:
  kind = dynamic_events
  meta_cols = [cohort, arm, regimen]
"""
    )

    result = run_experiment_spec(source)

    assert result.datasets == {}
    artifact = result.dataset_artifacts["dynamic_events"]
    assert artifact.kind == "dynamic_events"
    assert tuple(artifact.tables) == ("dynamic_events",)
    table = artifact.tables["dynamic_events"]
    assert tuple(table["EVENT_KIND"]) == ("infusion", "state_jump")
    assert tuple(table["SOURCE"]) == ("dynamic_input_infusion", "dynamic_state_jump")
    assert tuple(table["TARGET_KIND"]) == ("input", "state")
    assert tuple(table["TARGET"]) == ("u_c", "Ac")
    assert tuple(table["TIME"]) == (0.0, 0.0)
    assert table.loc[0, "END_TIME"] == pytest.approx(0.5)
    assert table.loc[0, "RATE"] == pytest.approx(2.0)
    assert table.loc[0, "DURATION"] == pytest.approx(0.5)
    assert table.loc[1, "AMOUNT"] == pytest.approx(2.0)
    assert table.loc[0, "TIME_UNIT"] == "day"
    assert table.loc[0, "RATE_UNIT"] == "mg/day"
    assert table.loc[1, "AMOUNT_UNIT"] == "mg"
    assert set(table["cohort"]) == {"nominal"}
    assert set(table["arm"]) == {"structural"}
    assert set(table["regimen"]) == {"structural"}


def test_dynamic_events_artifact_records_compact_regimen_repeats_and_provenance() -> None:
    source = (
        _with_compact_regimen(
            _simple_tmdd_execution_spec(),
            """REGIMENS:
REGIMEN structural:
  infusion maintain:
    input = u_c
    time = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
    ii = 0.5 day
    addl = 1
    tag = inf
  bolus loading:
    target_state = Ac
    time = 0.0 day
    amount = 1.0 mg
    ii = 0.5 day
    addl = 2
    tag = load
""",
        )
        + """

DATASETS:
dataset dynamic_events:
  kind = dynamic_events
"""
    )

    result = run_experiment_spec(source)

    table = result.dataset_artifacts["dynamic_events"].tables["dynamic_events"]
    assert len(table) == 5
    assert set(table["SOURCE"]) == {"regimen"}
    assert set(table["SOURCE_REGIMEN"]) == {"structural"}
    assert table[table["EVENT_KIND"] == "infusion"]["SOURCE_EVENT"].tolist() == [
        "maintain",
        "maintain",
    ]
    assert table[table["EVENT_KIND"] == "infusion"]["REPEAT_INDEX"].tolist() == [0, 1]
    assert table[table["EVENT_KIND"] == "infusion"]["TAG"].tolist() == ["inf", "inf"]
    assert table[table["EVENT_KIND"] == "state_jump"]["SOURCE_EVENT"].tolist() == [
        "loading",
        "loading",
        "loading",
    ]
    assert table[table["EVENT_KIND"] == "state_jump"]["REPEAT_INDEX"].tolist() == [0, 1, 2]
    assert table[table["EVENT_KIND"] == "state_jump"]["TAG"].tolist() == [
        "load",
        "load",
        "load",
    ]
    assert table[table["EVENT_KIND"] == "state_jump"]["TIME"].tolist() == [0.0, 0.5, 1.0]
    assert table[table["EVENT_KIND"] == "infusion"]["END_TIME"].tolist() == [0.5, 1.0]


def test_dynamic_events_artifact_replicates_shared_regimen_per_population_subject() -> None:
    source = (
        _with_compact_regimen(
            _simple_tmdd_population_spec(),
            """REGIMENS:
REGIMEN structural:
  bolus loading:
    target_state = Ac
    time = 0.0 day
    amount = 1.0 mg
    tag = load
""",
        )
        + """

DATASETS:
dataset dynamic_events:
  kind = dynamic_events
  id_from_meta = subject_id
  meta_cols = [subject_id, population_seed, covariate.WT, eta.eta_CL]
"""
    )

    result = run_experiment_spec(source)

    table = result.dataset_artifacts["dynamic_events"].tables["dynamic_events"]
    assert table["CASE_IDX"].tolist() == [0, 1, 2]
    assert table["ID"].tolist() == [1, 2, 3]
    assert table["subject_id"].tolist() == [1, 2, 3]
    assert set(table["population_seed"]) == {12345}
    assert table["SOURCE"].tolist() == ["regimen", "regimen", "regimen"]
    assert table["SOURCE_EVENT"].tolist() == ["loading", "loading", "loading"]
    assert table["REPEAT_INDEX"].tolist() == [0, 0, 0]


def test_dynamic_events_dataset_rejects_profile_options_static() -> None:
    spec = parse_experiment_spec(
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset dynamic_events:
  kind = dynamic_events
  sample_times = [0.0]
  variables:
    Ac = state:Ac unit=mg
"""
    )

    report = validate_experiment_spec(spec)

    assert not report.ok
    messages = "\n".join(issue.message for issue in report.errors)
    assert "does not accept variables" in messages
    assert "does not accept sample_times" in messages


def test_dynamic_events_artifact_is_not_profile_metric_source() -> None:
    spec = parse_experiment_spec(
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset events:
  kind = dynamic_events

METRICS:
metric cmax_event:
  kind = cmax
  source = dataset events
  variable = AMOUNT
  unit = mg
"""
    )

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("must reference a long dataset" in issue.message for issue in report.errors)


def test_nonlinear_infusion_matches_equivalent_piecewise_input() -> None:
    infusion_result = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion dose1:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
    )
    piecewise_result = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = piecewise_constant
times = [0.0, 0.5, 1.0] day
values:
  u_c = [2.0, 0.0, 0.0] mg/day
""",
        )
    )

    infusion_values = np.asarray(
        getattr(infusion_result.outcomes[0].A, "magnitude", infusion_result.outcomes[0].A)
    )
    piecewise_values = np.asarray(
        getattr(piecewise_result.outcomes[0].A, "magnitude", piecewise_result.outcomes[0].A)
    )
    assert np.allclose(infusion_values, piecewise_values)


def test_nonlinear_overlapping_infusions_sum() -> None:
    infusion_result = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion dose1:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
  infusion dose2:
    input = u_c
    start = 0.0 day
    duration = 0.5 day
    amount = 1.0 mg
""",
        )
    )
    piecewise_result = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = piecewise_constant
times = [0.0, 0.5, 1.0] day
values:
  u_c = [4.0, 0.0, 0.0] mg/day
""",
        )
    )

    infusion_values = np.asarray(
        getattr(infusion_result.outcomes[0].A, "magnitude", infusion_result.outcomes[0].A)
    )
    piecewise_values = np.asarray(
        getattr(piecewise_result.outcomes[0].A, "magnitude", piecewise_result.outcomes[0].A)
    )
    assert np.allclose(infusion_values, piecewise_values)


def test_hybrid_constant_dynamic_input_executes_via_split_path() -> None:
    zero_result = run_experiment_spec(_straube_hybrid_execution_spec())
    input_result = run_experiment_spec(
        _with_dynamic_input(
            _straube_hybrid_execution_spec(),
            """DYNAMIC_INPUT:
kind = constant
values:
  u_depot = 0.0 mol/h
  u_synR = 1e-12 mol/h
""",
        )
    )

    zero_values = np.asarray(
        getattr(zero_result.outcomes[0].A, "magnitude", zero_result.outcomes[0].A)
    )
    input_values = np.asarray(
        getattr(input_result.outcomes[0].A, "magnitude", input_result.outcomes[0].A)
    )
    assert input_result.provenance["execution_backend"] == "dynamic_hybrid_split"
    assert input_result.outcomes[0].state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    assert np.isfinite(input_values).all()
    assert np.max(np.abs(input_values - zero_values)) > 1e-13


def test_hybrid_piecewise_dynamic_input_on_time_grid_executes() -> None:
    result = run_experiment_spec(
        _with_dynamic_input(
            _straube_hybrid_execution_spec(),
            """DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.5, 1.0] h
values:
  u_depot = [0.0, 1e-12, 0.0] mol/h
  u_synR = [1e-12, 1e-12, 0.0] mol/h
""",
        )
    )

    values = np.asarray(getattr(result.outcomes[0].A, "magnitude", result.outcomes[0].A))
    assert values.shape == (3, 5)
    assert np.isfinite(values).all()


def test_hybrid_infusion_matches_equivalent_piecewise_input() -> None:
    infusion_result = run_experiment_spec(
        _with_dynamic_input(
            _straube_hybrid_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion inf1:
    input = u_synR
    start = 0.0 h
    duration = 0.5 h
    rate = 1e-12 mol/h
""",
        )
    )
    piecewise_result = run_experiment_spec(
        _with_dynamic_input(
            _straube_hybrid_execution_spec(),
            """DYNAMIC_INPUT:
kind = piecewise_constant
times = [0.0, 0.5, 1.0] h
values:
  u_depot = [0.0, 0.0, 0.0] mol/h
  u_synR = [1e-12, 0.0, 0.0] mol/h
""",
        )
    )

    infusion_values = np.asarray(
        getattr(infusion_result.outcomes[0].A, "magnitude", infusion_result.outcomes[0].A)
    )
    piecewise_values = np.asarray(
        getattr(piecewise_result.outcomes[0].A, "magnitude", piecewise_result.outcomes[0].A)
    )
    assert infusion_result.provenance["execution_backend"] == "dynamic_hybrid_split"
    assert np.allclose(infusion_values, piecewise_values)


def test_hybrid_split_state_jump_executes_post_jump() -> None:
    zero_result = run_experiment_spec(_straube_hybrid_execution_spec())
    jump_result = run_experiment_spec(
        _with_dynamic_state_jumps(
            _straube_hybrid_execution_spec(),
            """DYNAMIC_STATE_JUMPS:
jump receptor:
  target_state = MR
  time = 0.0 h
  amount = 1e-10 mol
""",
        )
    )

    zero_values = np.asarray(
        getattr(zero_result.outcomes[0].A, "magnitude", zero_result.outcomes[0].A)
    )
    jump_values = np.asarray(
        getattr(jump_result.outcomes[0].A, "magnitude", jump_result.outcomes[0].A)
    )
    assert jump_result.provenance["execution_backend"] == "dynamic_hybrid_split"
    assert jump_result.outcomes[0].state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    assert jump_values[0, 1] - zero_values[0, 1] == pytest.approx(1e-10)
    assert np.isfinite(jump_values).all()


def test_nonlinear_input_options_reject_zero_input_guard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter = _forbid_nonlinear_adapter(monkeypatch)
    source = _simple_tmdd_execution_spec().replace(
        "REGIMENS:",
        "INPUT_OPTIONS:\nbolus_mode = state_jump\n\nREGIMENS:",
    )

    with pytest.raises(
        ExperimentSpecExecutionError,
        match="zero-input execution is allowed only for specs without declared nonlinear input events",
    ):
        run_experiment_spec(source)
    assert adapter["called"] is False


def test_nonlinear_infusion_event_rejects_before_adapter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter = _forbid_nonlinear_adapter(monkeypatch)
    source = _simple_tmdd_execution_spec().replace(
        "REGIMEN structural:",
        "REGIMEN structural:\n  infusion(time=0 day, cmt=Ac, rate=1 mg/day, tinf=0.5 day, tag=inf)",
    )

    with pytest.raises(ExperimentSpecValidationError) as exc_info:
        run_experiment_spec(source)
    assert any("declares cmt" in diagnostic.message for diagnostic in exc_info.value.diagnostics)
    assert adapter["called"] is False


def test_nonlinear_state_dataset_executes_from_dynamic_outcomes() -> None:
    result = run_experiment_spec(_simple_tmdd_dataset_spec())

    assert len(result.outcomes) == 1
    assert result.metrics == {}
    assert tuple(result.dataset_artifacts["observations"].tables) == ("data",)
    table = result.datasets["observations"]
    assert {"CASE_IDX", "ID", "TIME", "VAR", "VALUE", "UNIT", "LABEL"} <= set(table.columns)
    assert set(table["VAR"]) == {"Ac", "Cplx"}
    assert set(table["UNIT"]) == {"mg"}
    assert set(table["LABEL"]) == {"Central amount", "Complex amount"}
    assert set(table["ID"]) == {"structural"}
    assert tuple(sorted(table["TIME"].unique())) == (0.0, 0.5, 1.0)
    outcome = result.outcomes[0]
    ac_values = table[table["VAR"] == "Ac"].sort_values("TIME")["VALUE"].to_numpy()
    out_values = np.asarray(outcome.A[:, outcome.state_names.index("Ac")].to("mg").magnitude)
    assert np.allclose(ac_values, out_values)


def test_dynamic_dataset_sample_times_subset_uses_exact_grid() -> None:
    source = _simple_tmdd_dataset_spec().replace(
        "  variables:",
        "  sample_times = [0, 1]\n  variables:",
    )

    result = run_experiment_spec(source)

    table = result.datasets["observations"]
    assert tuple(sorted(table["TIME"].unique())) == (0.0, 1.0)
    assert len(table) == 4


def test_dynamic_dataset_sample_times_off_grid_rejects_without_interpolation() -> None:
    source = _simple_tmdd_dataset_spec().replace(
        "  variables:",
        "  sample_times = [0.25]\n  variables:",
    )

    with pytest.raises(
        ExperimentSpecDatasetError,
        match="sample_times must be a subset of the executed time grid",
    ):
        run_experiment_spec(source)


def test_dynamic_dataset_sample_times_off_grid_linear_interpolates_state() -> None:
    source = _simple_tmdd_dataset_spec().replace(
        "  variables:",
        "  sample_times = [0.25]\n  interp = linear\n  variables:",
    )

    baseline = run_experiment_spec(_simple_tmdd_dataset_spec())
    result = run_experiment_spec(source)

    outcome = baseline.outcomes[0]
    ac_index = outcome.state_names.index("Ac")
    ac_values = np.asarray(outcome.A[:, ac_index].to("mg").magnitude)
    expected = 0.5 * (ac_values[0] + ac_values[1])
    table = result.datasets["observations"]
    observed = table[(table["VAR"] == "Ac") & (table["TIME"] == 0.25)]["VALUE"].iloc[0]
    assert observed == pytest.approx(expected)


def test_dynamic_dataset_interp_zoh_rejects_for_dynamic_model() -> None:
    source = _simple_tmdd_dataset_spec().replace(
        "  variables:",
        "  sample_times = [0.25]\n  interp = zoh\n  variables:",
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec(spec)

    assert not report.ok
    assert any("interp must be 'linear' when declared" in issue.message for issue in report.errors)


def test_dynamic_dataset_sample_times_extrapolation_rejects() -> None:
    source = _simple_tmdd_dataset_spec().replace(
        "  variables:",
        "  sample_times = [2.0]\n  interp = linear\n  variables:",
    )

    with pytest.raises(ExperimentSpecDatasetError, match="extrapolation is not supported"):
        run_experiment_spec(source)


def test_dynamic_dataset_unknown_state_rejects_model_bound() -> None:
    source = _simple_tmdd_dataset_spec().replace(
        'Ac = state:Ac unit=mg label="Central amount"',
        'Missing = state:Missing unit=mg label="Missing amount"',
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("unknown state 'Missing'" in issue.message for issue in report.errors)


def test_dynamic_dataset_output_observable_without_explicit_support_rejects() -> None:
    source = _simple_tmdd_dataset_spec().replace(
        'Ac = state:Ac unit=mg label="Central amount"',
        'Cp = output:Cp unit=mg/L label="Central concentration"',
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "Dynamic observable 'Cp' is not available" in issue.message for issue in report.errors
    )


def test_dynamic_dataset_output_state_name_fallback_rejects() -> None:
    source = _simple_tmdd_dataset_spec().replace(
        'Ac = state:Ac unit=mg label="Central amount"',
        'AcOut = output:Ac unit=mg label="No fallback"',
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "Dynamic observable 'Ac' is not available" in issue.message for issue in report.errors
    )


def test_dynamic_dataset_output_observable_requires_evaluator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = _install_dynamic_observable_module(
        monkeypatch,
        name="fake_dynamic_observable_no_eval",
        kind="nonlinear",
        expose_evaluator=False,
    )
    spec = parse_experiment_spec(_observable_dataset_spec(module_name, kind="nonlinear"))

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "Dynamic observable 'DoubleAc' is not available" in issue.message for issue in report.errors
    )


def test_dynamic_dataset_output_observable_executes_for_nonlinear_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = _install_dynamic_observable_module(
        monkeypatch,
        name="fake_dynamic_observable_nl",
        kind="nonlinear",
    )

    result = run_experiment_spec(_observable_dataset_spec(module_name, kind="nonlinear"))

    outcome = result.outcomes[0]
    table = result.datasets["observations"]
    assert "DoubleAc" in outcome.outputs
    assert outcome.output_units["DoubleAc"] == "mg"
    assert outcome.output_labels["DoubleAc"] == "Double central amount"
    state_values = table[table["VAR"] == "Ac"].sort_values("TIME")["VALUE"].to_numpy()
    output_values = table[table["VAR"] == "Double"].sort_values("TIME")["VALUE"].to_numpy()
    assert np.allclose(output_values, 2.0 * state_values)
    assert set(table["UNIT"]) == {"mg"}
    assert set(table["LABEL"]) == {"Central amount", "Double central amount"}


def test_dynamic_dataset_output_observable_executes_for_hybrid_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = _install_dynamic_observable_module(
        monkeypatch,
        name="fake_dynamic_observable_hybrid",
        kind="hybrid",
    )

    result = run_experiment_spec(_observable_dataset_spec(module_name, kind="hybrid"))

    table = result.datasets["observations"]
    state_values = table[table["VAR"] == "Ac"].sort_values("TIME")["VALUE"].to_numpy()
    output_values = table[table["VAR"] == "Double"].sort_values("TIME")["VALUE"].to_numpy()
    assert result.provenance["execution_backend"] == "dynamic_hybrid_split"
    assert np.allclose(output_values, 2.0 * state_values)


def test_dynamic_dataset_observable_length_mismatch_rejects_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = _install_dynamic_observable_module(
        monkeypatch,
        name="fake_dynamic_observable_short",
        kind="nonlinear",
        evaluator="short",
    )

    with pytest.raises(ExperimentSpecExecutionError, match="trajectory length"):
        run_experiment_spec(_observable_dataset_spec(module_name, kind="nonlinear"))


def test_dynamic_dataset_observable_non_finite_rejects_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = _install_dynamic_observable_module(
        monkeypatch,
        name="fake_dynamic_observable_nan",
        kind="nonlinear",
        evaluator="nan",
    )

    with pytest.raises(ExperimentSpecExecutionError, match="non-finite"):
        run_experiment_spec(_observable_dataset_spec(module_name, kind="nonlinear"))


def test_dynamic_dataset_observable_sample_times_subset_uses_exact_grid(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = _install_dynamic_observable_module(
        monkeypatch,
        name="fake_dynamic_observable_subset",
        kind="nonlinear",
    )
    source = _observable_dataset_spec(module_name, kind="nonlinear").replace(
        "  variables:",
        "  sample_times = [0, 2]\n  variables:",
    )

    result = run_experiment_spec(source)

    table = result.datasets["observations"]
    assert tuple(sorted(table["TIME"].unique())) == (0.0, 2.0)
    assert set(table["VAR"]) == {"Ac", "Double"}


def test_dynamic_dataset_observable_off_grid_linear_interpolates_attached_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module_name = _install_dynamic_observable_module(
        monkeypatch,
        name="fake_dynamic_observable_interp",
        kind="nonlinear",
    )
    source = _observable_dataset_spec(module_name, kind="nonlinear").replace(
        "  variables:",
        "  sample_times = [0.5]\n  interp = linear\n  variables:",
    )

    result = run_experiment_spec(source)

    table = result.datasets["observations"]
    output_value = table[table["VAR"] == "Double"].sort_values("TIME")["VALUE"].iloc[0]
    assert output_value == pytest.approx(4.0)
    assert set(table["UNIT"]) == {"mg"}
    assert set(table["LABEL"]) == {"Central amount", "Double central amount"}


def test_dynamic_dataset_state_jump_discontinuity_times_are_recorded_once() -> None:
    result = run_experiment_spec(
        _with_dynamic_input(
            _with_dynamic_state_jumps(
                _simple_tmdd_execution_spec(),
                """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.5 day
  amount = 1.0 mg

jump loading_extra:
  target_state = R
  time = 0.5 day
  amount = 1.0 mg
""",
            ),
            """DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.5, 1.0] day
values:
  u_c = [0.0, 1.0, 0.0] mg/day
""",
        )
    )

    assert result.outcomes[0].discontinuity_times == (0.5,)


def test_dynamic_dataset_input_and_infusion_boundaries_are_not_discontinuities() -> None:
    piecewise = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = piecewise_constant
times = [0, 0.5, 1.0] day
values:
  u_c = [0.0, 1.0, 0.0] mg/day
""",
        )
    )
    infusion = run_experiment_spec(
        _with_dynamic_input(
            _simple_tmdd_execution_spec(),
            """DYNAMIC_INPUT:
kind = infusion
events:
  infusion inf:
    input = u_c
    start = 0.5 day
    duration = 0.5 day
    rate = 1.0 mg/day
""",
        )
    )

    assert piecewise.outcomes[0].discontinuity_times == ()
    assert infusion.outcomes[0].discontinuity_times == ()


def test_dynamic_dataset_interpolation_rejects_interval_before_state_jump() -> None:
    source = _with_dynamic_state_jumps(
        _simple_tmdd_dataset_spec().replace(
            "  variables:",
            "  sample_times = [0.25]\n  interp = linear\n  variables:",
        ),
        """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.5 day
  amount = 1.0 mg
""",
    )

    with pytest.raises(ExperimentSpecDatasetError, match="state discontinuity"):
        run_experiment_spec(source)


def test_dynamic_dataset_interpolation_after_state_jump_uses_post_jump_endpoint() -> None:
    source = _with_dynamic_state_jumps(
        _simple_tmdd_dataset_spec().replace(
            "  variables:",
            "  sample_times = [0.75]\n  interp = linear\n  variables:",
        ),
        """DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0.5 day
  amount = 1.0 mg
""",
    )

    result = run_experiment_spec(source)

    outcome = result.outcomes[0]
    ac_index = outcome.state_names.index("Ac")
    ac_values = np.asarray(outcome.A[:, ac_index].to("mg").magnitude)
    expected = 0.5 * (ac_values[1] + ac_values[2])
    observed = result.datasets["observations"][
        (result.datasets["observations"]["VAR"] == "Ac")
        & (result.datasets["observations"]["TIME"] == 0.75)
    ]["VALUE"].iloc[0]
    assert observed == pytest.approx(expected)


@pytest.mark.parametrize(
    ("kind", "sigma_fields"),
    [
        ("none", ""),
        ("additive", "  sigma_add = 0.05 mg\n"),
        ("proportional", "  sigma_prop = 0.10\n"),
        ("combined", "  sigma_add = 0.05 mg\n  sigma_prop = 0.10\n"),
        ("lognormal", "  sigma_log = 0.10\n"),
    ],
)
def test_residual_error_applies_to_targeted_dynamic_long_rows_only(
    kind: str,
    sigma_fields: str,
) -> None:
    result = run_experiment_spec(
        _simple_tmdd_residual_dataset_spec(kind=kind, sigma_fields=sigma_fields)
    )
    table = result.datasets["observations"]

    assert list(table.columns[-7:]) == [
        "OBS_VALUE",
        "OBS_UNIT",
        "RESIDUAL_MODEL",
        "RESIDUAL_SEED",
        "EPS_ADD",
        "EPS_PROP",
        "EPS_LOG",
    ]

    ac_rows = table[table["VAR"] == "Ac"]
    r_rows = table[table["VAR"] == "R"]
    assert np.allclose(r_rows["OBS_VALUE"], r_rows["VALUE"])
    assert r_rows["RESIDUAL_MODEL"].isna().all()
    assert r_rows[["EPS_ADD", "EPS_PROP", "EPS_LOG"]].isna().all().all()
    assert set(ac_rows["OBS_UNIT"]) == {"mg"}
    assert set(ac_rows["RESIDUAL_MODEL"]) == {"ac_err"}
    ac_value = np.asarray(ac_rows["VALUE"], dtype=float)
    ac_obs = np.asarray(ac_rows["OBS_VALUE"], dtype=float)

    if kind == "none":
        assert np.allclose(ac_obs, ac_value)
        assert ac_rows[["EPS_ADD", "EPS_PROP", "EPS_LOG"]].isna().all().all()
    elif kind == "additive":
        eps_add = np.asarray(ac_rows["EPS_ADD"], dtype=float)
        assert np.allclose(ac_obs, ac_value + eps_add)
        assert ac_rows[["EPS_PROP", "EPS_LOG"]].isna().all().all()
    elif kind == "proportional":
        eps_prop = np.asarray(ac_rows["EPS_PROP"], dtype=float)
        assert np.allclose(ac_obs, ac_value * (1.0 + eps_prop))
        assert ac_rows[["EPS_ADD", "EPS_LOG"]].isna().all().all()
    elif kind == "combined":
        eps_add = np.asarray(ac_rows["EPS_ADD"], dtype=float)
        eps_prop = np.asarray(ac_rows["EPS_PROP"], dtype=float)
        assert np.allclose(ac_obs, ac_value + eps_add + ac_value * eps_prop)
        assert ac_rows["EPS_LOG"].isna().all()
    else:
        eps_log = np.asarray(ac_rows["EPS_LOG"], dtype=float)
        assert np.allclose(ac_obs, ac_value * np.exp(eps_log))
        assert ac_rows[["EPS_ADD", "EPS_PROP"]].isna().all().all()


def test_residual_error_seed_is_reproducible_and_does_not_change_clean_values() -> None:
    first = run_experiment_spec(
        _simple_tmdd_residual_dataset_spec(
            kind="additive",
            sigma_fields="  sigma_add = 0.05 mg\n",
            seed=101,
        )
    ).datasets["observations"]
    repeated = run_experiment_spec(
        _simple_tmdd_residual_dataset_spec(
            kind="additive",
            sigma_fields="  sigma_add = 0.05 mg\n",
            seed=101,
        )
    ).datasets["observations"]
    changed = run_experiment_spec(
        _simple_tmdd_residual_dataset_spec(
            kind="additive",
            sigma_fields="  sigma_add = 0.05 mg\n",
            seed=202,
        )
    ).datasets["observations"]

    assert np.allclose(first["VALUE"], repeated["VALUE"])
    assert np.allclose(first["OBS_VALUE"], repeated["OBS_VALUE"])
    assert np.allclose(first["VALUE"], changed["VALUE"])
    ac_first = first[first["VAR"] == "Ac"]
    ac_changed = changed[changed["VAR"] == "Ac"]
    assert not np.allclose(ac_first["OBS_VALUE"], ac_changed["OBS_VALUE"])


def test_residual_error_does_not_change_dynamic_profile_metrics() -> None:
    clean_source = (
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg label="Central amount"

METRICS:
metric auc_ac:
  kind = auc
  source = dataset observations
  variable = Ac
  group_by = [CASE_IDX, ID]
  unit = day*mg
"""
    )
    residual_source = clean_source.replace(
        "\nMETRICS:",
        """
RESIDUAL_ERROR:
error ac_err:
  applies_to = dataset observations variable Ac
  kind = additive
  sigma_add = 0.05 mg
  seed = 12345

METRICS:""",
    )

    clean = run_experiment_spec(clean_source)
    residual = run_experiment_spec(residual_source)

    assert "OBS_VALUE" in residual.datasets["observations"].columns
    assert residual.metrics["auc_ac"]["value"].iloc[0] == pytest.approx(
        clean.metrics["auc_ac"]["value"].iloc[0]
    )


def test_residual_error_applies_per_dynamic_population_subject_reproducibly() -> None:
    def source(seed: int) -> str:
        return (
            _simple_tmdd_population_dataset_spec()
            + f"""

RESIDUAL_ERROR:
error ac_err:
  applies_to = dataset observations variable Ac
  kind = proportional
  sigma_prop = 0.10
  seed = {seed}
"""
        )

    first = run_experiment_spec(source(101)).datasets["observations"]
    repeated = run_experiment_spec(source(101)).datasets["observations"]
    changed = run_experiment_spec(source(202)).datasets["observations"]

    assert set(first["ID"]) == {1, 2, 3}
    assert set(first["subject_id"]) == {1, 2, 3}
    assert set(first["population_seed"]) == {12345}
    assert np.allclose(first["VALUE"], repeated["VALUE"])
    assert np.allclose(first["OBS_VALUE"], repeated["OBS_VALUE"])
    assert np.allclose(first["VALUE"], changed["VALUE"])
    assert not np.allclose(first["OBS_VALUE"], changed["OBS_VALUE"])


def test_dynamic_dataset_state_sum_rejects_phase_5() -> None:
    source = _simple_tmdd_dataset_spec().replace(
        'Ac = state:Ac unit=mg label="Central amount"',
        'Total = state_sum:Ac,R unit=mg label="Total amount"',
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "dynamic datasets support state:<name> and output:<name> only" in issue.message
        for issue in report.errors
    )


@pytest.mark.parametrize("kind", ["dose_events", "nonmem_events", "pknca_tables"])
def test_dynamic_dataset_artifact_kinds_reject_without_required_v09_options(kind: str) -> None:
    if kind == "dose_events":
        source = _simple_tmdd_dataset_spec().replace(
            "kind = long",
            "kind = dose_events",
        )
    else:
        field = "obs_var" if kind == "nonmem_events" else "conc_var"
        source = (
            _simple_tmdd_dataset_spec()
            + f"""

dataset derived:
  kind = {kind}
  observations = observations
  {field} = Ac
"""
        )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    if kind == "dose_events":
        assert any(
            "kind = long, kind = dynamic_events, kind = nonmem_events, or kind = pknca_tables"
            in issue.message
            for issue in report.errors
        )
    else:
        assert any("requires events" in issue.message for issue in report.errors)


def test_nonlinear_dataset_profile_metrics_execute_from_built_dataset() -> None:
    source = (
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg label="Central amount"

METRICS:
metric auc_ac:
  kind = auc
  source = dataset observations
  variable = Ac
  group_by = [CASE_IDX, ID]
  unit = day*mg

metric aumc_ac:
  kind = aumc
  source = dataset observations
  variable = Ac
  group_by = [CASE_IDX, ID]
  unit = day^2*mg

metric cmax_ac:
  kind = cmax
  source = dataset observations
  variable = Ac
  group_by = [CASE_IDX, ID]
  unit = mg

metric tmax_ac:
  kind = tmax
  source = dataset observations
  variable = Ac
  group_by = [CASE_IDX, ID]
  unit = day

metric clast_ac:
  kind = clast
  source = dataset observations
  variable = Ac
  group_by = [CASE_IDX, ID]
  unit = mg
"""
    )

    result = run_experiment_spec(source)

    assert tuple(result.metrics) == (
        "auc_ac",
        "aumc_ac",
        "cmax_ac",
        "tmax_ac",
        "clast_ac",
    )
    profile = (
        result.datasets["observations"][result.datasets["observations"]["VAR"] == "Ac"]
        .sort_values("TIME")
        .reset_index(drop=True)
    )
    times = profile["TIME"].to_numpy(dtype=float)
    values = profile["VALUE"].to_numpy(dtype=float)
    expected_auc = sum(
        0.5 * (left_value + right_value) * (right_time - left_time)
        for left_time, right_time, left_value, right_value in zip(
            times,
            times[1:],
            values,
            values[1:],
            strict=False,
        )
    )
    expected_aumc = sum(
        0.5 * (left_time * left_value + right_time * right_value) * (right_time - left_time)
        for left_time, right_time, left_value, right_value in zip(
            times,
            times[1:],
            values,
            values[1:],
            strict=False,
        )
    )
    assert result.metrics["auc_ac"]["value"].iloc[0] == pytest.approx(expected_auc)
    assert result.metrics["aumc_ac"]["value"].iloc[0] == pytest.approx(expected_aumc)
    assert result.metrics["cmax_ac"]["value"].iloc[0] == pytest.approx(values.max())
    assert result.metrics["tmax_ac"]["value"].iloc[0] == pytest.approx(times[np.argmax(values)])
    assert result.metrics["clast_ac"]["value"].iloc[0] == pytest.approx(values[-1])
    assert {"CASE_IDX", "ID", "metric", "kind", "value", "unit"} <= set(
        result.metrics["auc_ac"].columns
    )


def test_dynamic_profile_metric_default_grouping_does_not_pool_cases() -> None:
    source = (
        _simple_tmdd_dataset_spec().replace(
            """STUDY:
cohort nominal:
  overrides:
    CL = 0.25 L/day
  arms:
    arm structural:
      regimen = structural
""",
            """STUDY:
cohort nominal:
  grid CL_grid:
    CL = [0.2, 0.3] L/day
  arms:
    arm structural:
      regimen = structural
""",
        )
        + """

METRICS:
metric cmax_ac:
  kind = cmax
  source = dataset observations
  variable = Ac
  unit = mg
"""
    )

    result = run_experiment_spec(source)

    metric = result.metrics["cmax_ac"]
    assert tuple(metric.columns) == ("CASE_IDX", "ID", "metric", "kind", "value", "unit")
    assert metric["CASE_IDX"].tolist() == [0, 1]
    assert metric["ID"].tolist() == ["structural", "structural"]


def test_dynamic_profile_metric_uses_interpolated_dataset_rows() -> None:
    source = (
        _simple_tmdd_dataset_spec().replace(
            "  variables:",
            "  sample_times = [0.0, 0.25, 0.5]\n  interp = linear\n  variables:",
        )
        + """

METRICS:
metric auc_ac:
  kind = auc
  source = dataset observations
  variable = Ac
  group_by = [CASE_IDX, ID]
  unit = day*mg
"""
    )

    result = run_experiment_spec(source)

    profile = (
        result.datasets["observations"][result.datasets["observations"]["VAR"] == "Ac"]
        .sort_values("TIME")
        .reset_index(drop=True)
    )
    assert tuple(profile["TIME"]) == (0.0, 0.25, 0.5)
    expected = sum(
        0.5 * (left.VALUE + right.VALUE) * (right.TIME - left.TIME)
        for left, right in zip(profile.itertuples(), profile.iloc[1:].itertuples(), strict=False)
    )
    assert result.metrics["auc_ac"]["value"].iloc[0] == pytest.approx(expected)


def test_dynamic_explicit_dose_moment_metrics_execute_from_built_dataset(monkeypatch) -> None:
    from core.metrics import moments
    calls = []
    original = moments._legacy_dynamic_moments
    def spy(t, c, dose):
        calls.append((tuple(t), tuple(c), dose))
        return original(t, c, dose)
    monkeypatch.setattr(moments, "_legacy_dynamic_moments", spy)
    source = (
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg label="Central amount"

METRICS:
metric cl_ac:
  kind = cl_moments
  source = dataset observations
  variable = Ac
  dose = 10 mg
  group_by = [CASE_IDX, ID]
  unit = 1/day

metric mrt_ac:
  kind = mrt_moments
  source = dataset observations
  variable = Ac
  dose = 10 mg
  group_by = [CASE_IDX, ID]
  unit = day

metric vss_ac:
  kind = vss_moments
  source = dataset observations
  variable = Ac
  dose = 10 mg
  group_by = [CASE_IDX, ID]
  unit = 1
"""
    )

    result = run_experiment_spec(source)

    profile = (
        result.datasets["observations"][result.datasets["observations"]["VAR"] == "Ac"]
        .sort_values("TIME")
        .reset_index(drop=True)
    )
    times = profile["TIME"].to_numpy(dtype=float)
    values = profile["VALUE"].to_numpy(dtype=float)
    auc = sum(
        0.5 * (left_value + right_value) * (right_time - left_time)
        for left_time, right_time, left_value, right_value in zip(
            times,
            times[1:],
            values,
            values[1:],
            strict=False,
        )
    )
    aumc = sum(
        0.5 * (left_time * left_value + right_time * right_value) * (right_time - left_time)
        for left_time, right_time, left_value, right_value in zip(
            times,
            times[1:],
            values,
            values[1:],
            strict=False,
        )
    )
    expected_cl = 10.0 / auc
    expected_mrt = aumc / auc
    expected_vss = expected_cl * expected_mrt

    assert result.metrics["cl_ac"]["value"].iloc[0] == pytest.approx(expected_cl)
    assert result.metrics["mrt_ac"]["value"].iloc[0] == pytest.approx(expected_mrt)
    assert result.metrics["vss_ac"]["value"].iloc[0] == pytest.approx(expected_vss)
    assert result.metric_artifacts["cl_ac"].metadata["dose_source"] == "explicit"
    assert result.metric_artifacts["cl_ac"].metadata["dose"] == pytest.approx(10.0)
    assert result.metric_artifacts["cl_ac"].metadata["dose_unit"] == "mg"
    assert len(calls) == 3
    assert all(call == (tuple(times), tuple(values), 10.) for call in calls)
    info = result.metric_artifacts["mrt_ac"].metadata
    assert info["estimand"] == "MRT_y" and info["integration_method"] == "trapezoid"
    assert info["input_correction"] is None and info["tail"] is False
    assert info["compatibility_path"] == "_legacy_dynamic_moments"
    assert len(info["actual_horizon"]) == 1
    assert info["actual_horizon"][0]["start"] == times[0]
    assert info["actual_horizon"][0]["end"] == times[-1]
    assert info["observable"] == "Ac"


def test_dynamic_vclz_moments_executes_with_explicit_profiles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    moments = __import__("core.metrics.moments", fromlist=["VCLz_moments"])
    calls: list[dict[str, object]] = []

    def fake_vclz(t_iv, c_iv, t_ev, c_ev, **kwargs):
        calls.append(
            {
                "t_iv": tuple(float(value) for value in t_iv),
                "c_iv": tuple(float(value) for value in c_iv),
                "t_ev": tuple(float(value) for value in t_ev),
                "c_ev": tuple(float(value) for value in c_ev),
                "kwargs": kwargs,
            }
        )
        return (
            6.5,
            kwargs["CLz"],
            False,
            {
                "lambda_z_iv": 0.1,
                "lambda_z_ev": 0.1,
                "depot_shape_used": None,
                "tail_quality_class": "ok",
            },
        )

    monkeypatch.setattr(moments, "VCLz_moments", fake_vclz)
    source = (
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset ev_profiles:
  kind = long
  variables:
    Ac = state:Ac unit=mg label="Central amount"

dataset iv_profiles:
  kind = long
  variables:
    Ac = state:Ac unit=mg label="Central amount"

METRICS:
metric vz_ac:
  kind = vclz_moments
  source = dataset ev_profiles
  variable = Ac
  reference_source = dataset iv_profiles
  reference_variable = Ac
  dose = 10 mg
  reference_dose = 10 mg
  clz = 0.25 L/day
  vss_ref = 4 L
  depot_shape = bolus
  depot_effective_dose = 10 mg
  vss_anchor_mode = diagnostic
  group_by = [CASE_IDX, ID]
  reference_group_by = [CASE_IDX, ID]
  unit = L
"""
    )

    result = run_experiment_spec(source)

    assert len(calls) == 1
    assert calls[0]["kwargs"]["CLz"] == pytest.approx(0.25)
    assert calls[0]["kwargs"]["Vss_ref"] == pytest.approx(4.0)
    assert calls[0]["kwargs"]["depot_effective_dose"] == pytest.approx(10.0)
    assert calls[0]["kwargs"]["depot_shape"] == "bolus"
    metric = result.metrics["vz_ac"]
    assert metric["value"].iloc[0] == pytest.approx(6.5)
    assert metric["CLz"].iloc[0] == pytest.approx(0.25)
    assert metric["CLz_unit"].iloc[0] == "L/day"
    assert metric["dose"].iloc[0] == pytest.approx(10.0)
    assert metric["reference_dose"].iloc[0] == pytest.approx(10.0)
    assert metric["source_dataset"].iloc[0] == "ev_profiles"
    assert metric["reference_dataset"].iloc[0] == "iv_profiles"


def test_dynamic_explicit_dose_moment_metrics_use_interpolated_rows() -> None:
    source = (
        _simple_tmdd_dataset_spec().replace(
            "  variables:",
            "  sample_times = [0.0, 0.25, 0.5]\n  interp = linear\n  variables:",
        )
        + """

METRICS:
metric cl_ac:
  kind = cl_moments
  source = dataset observations
  variable = Ac
  dose = 10 mg
  group_by = [CASE_IDX, ID]
  unit = 1/day
"""
    )

    result = run_experiment_spec(source)

    profile = (
        result.datasets["observations"][result.datasets["observations"]["VAR"] == "Ac"]
        .sort_values("TIME")
        .reset_index(drop=True)
    )
    assert tuple(profile["TIME"]) == (0.0, 0.25, 0.5)
    expected_auc = sum(
        0.5 * (left.VALUE + right.VALUE) * (right.TIME - left.TIME)
        for left, right in zip(profile.itertuples(), profile.iloc[1:].itertuples(), strict=False)
    )
    assert result.metrics["cl_ac"]["value"].iloc[0] == pytest.approx(10.0 / expected_auc)


@pytest.mark.parametrize(
    ("dose_line", "expected"),
    [
        ("", "requires explicit positive scalar dose"),
        ("  dose = 10\n", "amount unit"),
        ("  dose = 0 mg\n", "finite and positive"),
        ("  dose = -1 mg\n", "finite and positive"),
        ("  dose = dose_from_events\n", "must start with"),
    ],
)
def test_dynamic_explicit_dose_moment_metric_requires_scalar_dose(
    dose_line: str, expected: str
) -> None:
    source = (
        _simple_tmdd_dataset_spec()
        + f"""

METRICS:
metric cl_ac:
  kind = cl_moments
  source = dataset observations
  variable = Ac
{dose_line}"""
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec(spec)

    assert not report.ok
    assert any(expected in issue.message for issue in report.errors)


def test_dynamic_explicit_dose_moment_metric_rejects_pk_inference_options() -> None:
    source = (
        _simple_tmdd_dataset_spec()
        + """

METRICS:
metric cl_ac:
  kind = cl_moments
  source = dataset observations
  variable = Ac
  dose = 10 mg
  route = iv
  bioavailability = 1
  systemic_dose = 10 mg
"""
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec(spec)

    assert not report.ok
    messages = [issue.message for issue in report.errors]
    assert any("option 'route'" in message for message in messages)
    assert any("option 'bioavailability'" in message for message in messages)
    assert any("option 'systemic_dose'" in message for message in messages)


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("  clz = 0.25 L/day\n", "", "requires explicit clz"),
        ("  reference_source = dataset observations\n", "", "requires reference_source"),
        ("  reference_dose = 10 mg\n", "", "requires explicit reference_dose"),
        ("  dose = 10 mg\n", "", "requires explicit dose"),
        ("  clz = 0.25 L/day\n", "  clz = 0 L/day\n", "clz must be finite and positive"),
        ("  dose = 10 mg\n", "  dose = -1 mg\n", "dose must be finite and positive"),
        (
            "  reference_dose = 10 mg\n",
            "  reference_dose = dose_from_events\n",
            "reference_dose must start",
        ),
    ],
)
def test_dynamic_vclz_moments_requires_explicit_scalar_options(
    old: str, new: str, expected: str
) -> None:
    options = """\
  reference_source = dataset observations
  reference_variable = Ac
  dose = 10 mg
  reference_dose = 10 mg
  clz = 0.25 L/day
"""
    source = (
        _simple_tmdd_dataset_spec()
        + """

METRICS:
metric vclz_ac:
  kind = vclz_moments
  source = dataset observations
  variable = Ac
"""
        + options.replace(old, new)
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec(spec)

    assert not report.ok
    assert any(expected in issue.message for issue in report.errors)


def test_dynamic_vclz_moments_rejects_pk_inference_options() -> None:
    source = (
        _simple_tmdd_dataset_spec()
        + """

METRICS:
metric vclz_ac:
  kind = vclz_moments
  source = dataset observations
  variable = Ac
  reference_source = dataset observations
  reference_variable = Ac
  dose = 10 mg
  reference_dose = 10 mg
  clz = 0.25 L/day
  route = iv
  bioavailability = 1
  systemic_dose = 10 mg
  terminal_slope = -0.1
"""
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec(spec)

    assert not report.ok
    messages = [issue.message for issue in report.errors]
    assert any("option 'route'" in message for message in messages)
    assert any("option 'bioavailability'" in message for message in messages)
    assert any("option 'systemic_dose'" in message for message in messages)
    assert any("option 'terminal_slope'" in message for message in messages)


def test_dynamic_vclz_moments_rejects_dynamic_events_reference_source() -> None:
    source = (
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset ev_profiles:
  kind = long
  variables:
    Ac = state:Ac unit=mg label="Central amount"

dataset events:
  kind = dynamic_events

METRICS:
metric vz_ac:
  kind = vclz_moments
  source = dataset ev_profiles
  variable = Ac
  reference_source = dataset events
  reference_variable = AMOUNT
  dose = 10 mg
  reference_dose = 10 mg
  clz = 0.25 L/day
"""
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "reference_source" in issue.message and "long dataset" in issue.message
        for issue in report.errors
    )


def test_dynamic_moment_metric_rejects_dynamic_events_source() -> None:
    source = (
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg label="Central amount"

dataset events:
  kind = dynamic_events

METRICS:
metric cl_events:
  kind = cl_moments
  source = dataset events
  variable = AMOUNT
  dose = 10 mg
"""
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("must reference a long dataset" in issue.message for issue in report.errors)


def test_dynamic_population_explicit_dose_moments_do_not_pool_subjects() -> None:
    source = (
        _simple_tmdd_population_dataset_spec()
        + """

METRICS:
metric cl_ac:
  kind = cl_moments
  source = dataset observations
  variable = Ac
  dose = 10 mg
  unit = 1/day
"""
    )

    result = run_experiment_spec(source)

    metric = result.metrics["cl_ac"]
    assert tuple(metric.columns) == (
        "CASE_IDX",
        "ID",
        "metric",
        "kind",
        "value",
        "unit",
        "dose",
        "dose_unit",
        "dose_source",
        "profile_variable",
    )
    assert metric["CASE_IDX"].tolist() == [0, 1, 2]
    assert metric["ID"].tolist() == [1, 2, 3]
    assert metric["value"].notna().all()


def test_nonlinear_population_with_compact_dose_events_remains_rejected() -> None:
    with pytest.raises(ExperimentSpecValidationError) as exc_info:
        run_experiment_spec(
            _straube_legacy_cmt_spec(kind="nonlinear").replace(
                """  overrides:
    F = 0.42
""",
                "",
            )
            + """
POPULATION:
sampling:
  n = 2
  seed = 12345

theta:
  F_pop = 0.42

parameters:
  F = F_pop
"""
        )
    assert any("declares cmt" in issue.message for issue in exc_info.value.diagnostics)


def test_linear_v1_0_still_uses_existing_run_study_path(monkeypatch: pytest.MonkeyPatch) -> None:
    import core.scenarios.study_api as study_api

    called = False

    def fake_run_study(*_args: object, **_kwargs: object) -> tuple[object, ...]:
        nonlocal called
        called = True
        return (object(),)

    monkeypatch.setattr(study_api, "run_study", fake_run_study)
    source = """\
EXPERIMENT: LinearV04
VERSION: 1.0

MODEL:
module: models.models_py.two_comp_depot
factory: make_model
variant: core
kind: linear

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=100 mg, tag=iv)

STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv

EXECUTION:
engine = lin
backend = serial
return_params = true
"""

    result = run_experiment_spec(source)

    assert called is True
    assert result.outcomes
    assert result.lowered.model_contract.model_kind == "linear"

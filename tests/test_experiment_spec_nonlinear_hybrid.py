from __future__ import annotations

import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import numpy as np
import pytest

from core.scenarios.experiment_specs import (
    ExperimentSpecDatasetError,
    ExperimentSpecExecutionError,
    ExperimentSpecParseError,
    LoweredDynamicRuntimeSpec,
    ModelKind,
    materialize_experiment_cases,
    parse_experiment_spec,
    parse_experiment_spec_file,
    prepare_experiment,
    run_experiment_spec,
    run_experiment_spec_file,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)

pytestmark = pytest.mark.sandbox


EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "experiments"
    / "experiment_specs"
    / "tests"
    / "straube_hybrid_v0_4_declaration.experimentspec"
)
EXECUTION_EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "experiments"
    / "experiment_specs"
    / "tests"
    / "simple_tmdd_nonlinear_v0_4_execution.experimentspec"
)
HYBRID_EXECUTION_EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "experiments"
    / "experiment_specs"
    / "tests"
    / "straube_hybrid_v0_4_execution.experimentspec"
)
NONLINEAR_DATASET_EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "experiments"
    / "experiment_specs"
    / "tests"
    / "simple_tmdd_nonlinear_v0_4_dataset.experimentspec"
)
HYBRID_DATASET_EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "experiments"
    / "experiment_specs"
    / "tests"
    / "straube_hybrid_v0_4_dataset.experimentspec"
)


def _straube_spec(*, factory: str = "make_model", kind: str | None = "nonlinear") -> str:
    kind_line = "" if kind is None else f"kind: {kind}\n"
    return f"""\
EXPERIMENT: StraubeV04
VERSION: 0.4

MODEL:
module: core.models_py.models.straubeNL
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
  bolus(time=0 h, cmt=Depot, amt=1e-9 mol, tag=dose)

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


def _simple_tmdd_execution_spec() -> str:
    return EXECUTION_EXAMPLE_PATH.read_text(encoding="utf-8")


def _straube_hybrid_execution_spec() -> str:
    return HYBRID_EXECUTION_EXAMPLE_PATH.read_text(encoding="utf-8")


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


def test_v0_4_accepts_declared_nonlinear_and_hybrid_model_kinds() -> None:
    nonlinear = parse_experiment_spec(_straube_spec(kind="nonlinear"))
    hybrid = parse_experiment_spec(_straube_spec(factory="make_model_hybrid", kind="hybrid"))

    assert nonlinear.version == "0.4"
    assert nonlinear.model.kind is ModelKind.NONLINEAR
    assert hybrid.model.kind is ModelKind.HYBRID
    assert validate_experiment_spec(nonlinear).ok
    assert validate_experiment_spec(hybrid).ok


def test_unknown_model_kind_is_rejected_by_parser() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Unsupported MODEL kind"):
        parse_experiment_spec(_straube_spec(kind="stochastic"))


def test_model_kind_before_v0_4_is_rejected_static() -> None:
    spec = parse_experiment_spec(
        _straube_spec(kind="nonlinear").replace("VERSION: 0.4", "VERSION: 0.3")
    )

    report = validate_experiment_spec(spec)

    assert not report.ok
    assert any("MODEL kind declarations" in issue.message for issue in report.errors)


def test_nonlinear_model_bound_contract_resolves_without_execution() -> None:
    spec = parse_experiment_spec(_straube_spec(kind="nonlinear"))

    report = validate_experiment_spec_model_bound(spec)

    assert report.ok
    assert report.contract is not None
    assert report.contract.model_kind == "nonlinear"
    assert report.contract.state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    assert report.contract.input_names == ("u_depot",)
    assert "F" in report.contract.parameter_names


def test_hybrid_model_bound_contract_resolves_from_existing_fixture() -> None:
    spec = parse_experiment_spec_file(EXAMPLE_PATH)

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
VERSION: 0.4

MODEL:
module: core.models_py.models.straubeNL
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


def test_matrix_metric_against_inferred_nonlinear_model_rejects_model_bound() -> None:
    sys.modules.pop("core.metrics.ltimetrics", None)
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
    lowered = prepare_experiment(parse_experiment_spec_file(EXAMPLE_PATH))

    runtime = lowered.dynamic_runtime
    assert isinstance(runtime, LoweredDynamicRuntimeSpec)
    assert lowered.sim_spec is None
    assert runtime.model_kind is ModelKind.HYBRID
    assert runtime.state_names == ("MD", "MR", "MDR", "MDP", "Depot")
    assert runtime.input_names == ("u_depot", "u_synR")
    assert runtime.time_grid == (0.0, 1.0)
    with pytest.raises(FrozenInstanceError):
        runtime.model_kind = ModelKind.LINEAR  # type: ignore[misc]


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
    spec = parse_experiment_spec(_straube_spec(kind="nonlinear"))
    lowered = prepare_experiment(spec)

    assert lowered.model_contract.model_kind == "nonlinear"
    with pytest.raises(
        ExperimentSpecExecutionError,
        match="dose-event execution is not implemented",
    ):
        run_experiment_spec(spec)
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

    result = run_experiment_spec_file(HYBRID_EXECUTION_EXAMPLE_PATH)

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
        match="dose-event execution is not implemented",
    ):
        run_experiment_spec_file(EXAMPLE_PATH)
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
    result = run_experiment_spec_file(HYBRID_DATASET_EXAMPLE_PATH)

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


def test_hybrid_execution_rejects_declared_metrics() -> None:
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

    with pytest.raises(
        ExperimentSpecExecutionError,
        match="metric execution is deferred",
    ):
        run_experiment_spec(source)


def test_hybrid_population_execution_remains_guarded() -> None:
    source = (
        _straube_population_spec()
        .replace("factory: make_model", "factory: make_model_hybrid")
        .replace("kind: nonlinear", "kind: hybrid")
    )

    with pytest.raises(
        ExperimentSpecExecutionError,
        match="population execution is deferred",
    ):
        run_experiment_spec(source)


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

    result = run_experiment_spec_file(EXECUTION_EXAMPLE_PATH)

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

    with pytest.raises(
        ExperimentSpecExecutionError,
        match="dose-event execution is not implemented",
    ):
        run_experiment_spec(source)
    assert adapter["called"] is False


def test_nonlinear_state_dataset_executes_from_dynamic_outcomes() -> None:
    result = run_experiment_spec_file(NONLINEAR_DATASET_EXAMPLE_PATH)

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
    source = NONLINEAR_DATASET_EXAMPLE_PATH.read_text(encoding="utf-8").replace(
        "  variables:",
        "  sample_times = [0, 1]\n  variables:",
    )

    result = run_experiment_spec(source)

    table = result.datasets["observations"]
    assert tuple(sorted(table["TIME"].unique())) == (0.0, 1.0)
    assert len(table) == 4


def test_dynamic_dataset_sample_times_off_grid_rejects_without_interpolation() -> None:
    source = NONLINEAR_DATASET_EXAMPLE_PATH.read_text(encoding="utf-8").replace(
        "  variables:",
        "  sample_times = [0.25]\n  variables:",
    )

    with pytest.raises(
        ExperimentSpecDatasetError,
        match="sample_times must be a subset of the executed time grid",
    ):
        run_experiment_spec(source)


def test_dynamic_dataset_unknown_state_rejects_model_bound() -> None:
    source = NONLINEAR_DATASET_EXAMPLE_PATH.read_text(encoding="utf-8").replace(
        'Ac = state:Ac unit=mg label="Central amount"',
        'Missing = state:Missing unit=mg label="Missing amount"',
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("unknown state 'Missing'" in issue.message for issue in report.errors)


def test_dynamic_dataset_output_observable_rejects_phase_5() -> None:
    source = NONLINEAR_DATASET_EXAMPLE_PATH.read_text(encoding="utf-8").replace(
        'Ac = state:Ac unit=mg label="Central amount"',
        'Cp = output:Cp unit=mg/L label="Central concentration"',
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any(
        "Dynamic observable 'Cp' is not available" in issue.message for issue in report.errors
    )


def test_dynamic_dataset_state_sum_rejects_phase_5() -> None:
    source = NONLINEAR_DATASET_EXAMPLE_PATH.read_text(encoding="utf-8").replace(
        'Ac = state:Ac unit=mg label="Central amount"',
        'Total = state_sum:Ac,R unit=mg label="Total amount"',
    )
    spec = parse_experiment_spec(source)

    report = validate_experiment_spec_model_bound(spec)

    assert not report.ok
    assert any("supports state:<name> only" in issue.message for issue in report.errors)


@pytest.mark.parametrize("kind", ["dose_events", "nonmem_events", "pknca_tables"])
def test_dynamic_dataset_artifact_kinds_reject_phase_5(kind: str) -> None:
    if kind == "dose_events":
        source = NONLINEAR_DATASET_EXAMPLE_PATH.read_text(encoding="utf-8").replace(
            "kind = long",
            "kind = dose_events",
        )
    else:
        field = "obs_var" if kind == "nonmem_events" else "conc_var"
        source = (
            NONLINEAR_DATASET_EXAMPLE_PATH.read_text(encoding="utf-8")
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
    assert any("kind = long only" in issue.message for issue in report.errors)


def test_nonlinear_execution_rejects_declared_metrics() -> None:
    source = (
        _simple_tmdd_execution_spec()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg label="Central amount"

METRICS:
metric cmax_ac:
  kind = cmax
  source = dataset observations
  variable = Ac
  unit = mg
"""
    )

    with pytest.raises(
        ExperimentSpecExecutionError,
        match="metric execution is deferred",
    ):
        run_experiment_spec(source)


def test_nonlinear_population_execution_remains_guarded() -> None:
    with pytest.raises(
        ExperimentSpecExecutionError,
        match="population execution is deferred",
    ):
        run_experiment_spec(_straube_population_spec())


def test_linear_v0_4_still_uses_existing_run_study_path(monkeypatch: pytest.MonkeyPatch) -> None:
    import core.scenarios.study_api as study_api

    called = False

    def fake_run_study(*_args: object, **_kwargs: object) -> tuple[object, ...]:
        nonlocal called
        called = True
        return (object(),)

    monkeypatch.setattr(study_api, "run_study", fake_run_study)
    source = """\
EXPERIMENT: LinearV04
VERSION: 0.4

MODEL:
module: core.models_py.models.two_comp_depot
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

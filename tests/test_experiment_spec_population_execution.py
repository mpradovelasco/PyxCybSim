from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from core.scenarios.experiment_specs import (
    ExperimentSpecExecutionError,
    ExperimentSpecValidationError,
    PopulationMaterializationError,
    lower_experiment_spec,
    materialize_population,
    parse_experiment_spec,
    run_experiment_spec,
)
from core.scenarios.runners import ResultCase
from core.scenarios.study_compile import compile_study_to_sweep_plan
from core.scenarios.sweeps import generate_cases

pytestmark = pytest.mark.sandbox


POPULATION_EXECUTION_SPEC = """\
EXPERIMENT: TwoCompDepotPopulationSmoke
VERSION: 1.0

MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

TIME:
start = 0 h
end = 24 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=100 mg, tag=iv)

COVARIATES:
WT:
  unit = kg
  required = true

POPULATION:
sampling:
  n = 5
  seed = 12345

theta:
  CL_pop = 1.2 L/h
  Vc_pop = 10 L

covariates:
  WT ~ Normal(mean = 70 kg, sd = 5 kg)

random_effects:
  eta_CL, eta_Vc ~ MVNormal(
    mean = [0, 0],
    covariance = [[0.04, 0.01], [0.01, 0.09]]
  )

parameters:
  CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)
  Vc = Vc_pop * (WT / 70 kg)^1.0 * exp(eta_Vc)

STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true

DATASETS:
dataset observations:
  kind = long
  id_from_meta = subject_id
  meta_cols = [subject_id, cohort, arm, regimen, covariate.WT]
  sample_times = [0, 1, 2, 4, 8, 12, 24]
  interp = linear
  tol = 1e-9
  variables:
    Cp = output:Cp unit=mg/L label="Central concentration"
    Ac = state:Ac unit=mg label="Central amount"
"""


def _example_text() -> str:
    return POPULATION_EXECUTION_SPEC


def _example_spec():
    return parse_experiment_spec(_example_text(), source_name="population_execution.experimentspec")


def _override_snapshot(spec) -> tuple[tuple[float, float], ...]:
    materialization = materialize_population(spec)
    return tuple(
        (
            float(subject.parameter_overrides["CL"].to("L/h").magnitude),
            float(subject.parameter_overrides["Vc"].to("L").magnitude),
        )
        for subject in materialization.subjects
    )


def _trajectory_snapshot(result) -> tuple[np.ndarray, ...]:
    return tuple(
        np.asarray(getattr(outcome.result.A, "magnitude", outcome.result.A), dtype=float).copy()
        for outcome in result.outcomes
    )


def test_population_lowering_builds_subject_level_study_without_mutating_ir() -> None:
    spec = _example_spec()
    before_parameters = spec.population.parameters
    expected_materialization = materialize_population(spec)

    lowered = lower_experiment_spec(spec)
    root = lowered.study_plan.levels[0]
    subject_level = root.children[0]
    cases = tuple(generate_cases(compile_study_to_sweep_plan(lowered.study_plan)))

    assert lowered.population_materialization is not None
    assert lowered.population_materialization.n == 5
    assert subject_level.kind == "mc"
    assert subject_level.name == "population_subjects"
    assert subject_level.payload.n == 5
    assert tuple(subject.subject_id for subject in lowered.population_materialization.subjects) == (
        1,
        2,
        3,
        4,
        5,
    )
    assert len(cases) == 5
    assert cases[0].meta["subject_id"] == 1
    assert cases[0].meta["population_seed"] == 12345
    assert "covariate.WT" in cases[0].meta
    assert "eta.eta_CL" in cases[0].meta
    assert len({float(case.overrides["CL"].to("L/h").magnitude) for case in cases}) > 1
    assert spec.population.parameters is before_parameters
    assert _override_snapshot(spec) == tuple(
        (
            float(subject.parameter_overrides["CL"].to("L/h").magnitude),
            float(subject.parameter_overrides["Vc"].to("L").magnitude),
        )
        for subject in expected_materialization.subjects
    )


def test_population_experiment_executes_through_existing_run_study(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import core.scenarios.study_api as study_api
    from core.scenarios.engines.simulation_manager import SimulationManager

    original_run_study = study_api.run_study
    calls: list[object] = []

    def spy_run_study(*args, **kwargs):
        calls.append(args[1])
        return original_run_study(*args, **kwargs)

    def forbidden_run_one(*args, **kwargs):
        raise AssertionError("manual SimulationManager.run_one path was used")

    monkeypatch.setattr(study_api, "run_study", spy_run_study)
    monkeypatch.setattr(SimulationManager, "run_one", forbidden_run_one)

    result = run_experiment_spec(_example_spec())

    assert len(calls) == 1
    assert calls[0] is result.lowered.study_plan
    assert result.provenance["execution_backend"] == "run_study"
    assert len(result.outcomes) == 5
    assert all(isinstance(outcome, ResultCase) for outcome in result.outcomes)
    assert tuple(outcome.case.meta["subject_id"] for outcome in result.outcomes) == (
        1,
        2,
        3,
        4,
        5,
    )
    assert all("covariate.WT" in outcome.case.meta for outcome in result.outcomes)
    assert (
        len(
            {
                float(outcome.result.job.overrides["CL"].to("L/h").magnitude)
                for outcome in result.outcomes
            }
        )
        > 1
    )
    assert all(
        np.isfinite(getattr(outcome.result.t, "magnitude", outcome.result.t)).all()
        for outcome in result.outcomes
    )
    assert all(
        np.isfinite(getattr(outcome.result.A, "magnitude", outcome.result.A)).all()
        for outcome in result.outcomes
    )


def test_population_execution_is_reproducible_and_seed_sensitive() -> None:
    spec = _example_spec()
    changed_seed = replace(
        spec,
        population=replace(
            spec.population,
            sampling=replace(spec.population.sampling, seed=54321),
        ),
    )

    first = run_experiment_spec(spec)
    second = run_experiment_spec(spec)
    changed = run_experiment_spec(changed_seed)

    assert _override_snapshot(spec) == _override_snapshot(spec)
    assert _override_snapshot(spec) != _override_snapshot(changed_seed)
    for left, right in zip(_trajectory_snapshot(first), _trajectory_snapshot(second), strict=True):
        assert np.allclose(left, right)
    assert any(
        not np.allclose(left, right)
        for left, right in zip(
            _trajectory_snapshot(first), _trajectory_snapshot(changed), strict=True
        )
    )


def test_population_long_dataset_contains_subject_metadata_and_variables() -> None:
    result = run_experiment_spec(_example_spec())
    dataframe = result.datasets["observations"]

    assert not dataframe.empty
    assert set(dataframe["ID"]) == {1, 2, 3, 4, 5}
    assert set(dataframe["subject_id"]) == {1, 2, 3, 4, 5}
    assert {"subject_id", "cohort", "arm", "regimen", "covariate.WT"} <= set(dataframe.columns)
    assert set(dataframe["VAR"]) == {"Cp", "Ac"}
    assert "__experiment_root__" not in dataframe.columns
    assert (
        not dataframe.astype(str)
        .apply(lambda column: column.str.contains("__experiment_root__", regex=False).any())
        .any()
    )
    assert (
        not dataframe.astype(str)
        .apply(lambda column: column.str.contains("CL_pop|eta_CL", regex=True).any())
        .any()
    )


def test_population_dose_events_artifact_is_compatible() -> None:
    text = _example_text().replace(
        '    Ac = state:Ac unit=mg label="Central amount"',
        """    Ac = state:Ac unit=mg label="Central amount"

dataset doses:
  kind = dose_events
  id_from_meta = subject_id
  meta_cols = [subject_id, covariate.WT]
  include_unit_cols = false""",
    )

    result = run_experiment_spec(parse_experiment_spec(text))
    doses = result.dataset_artifacts["doses"].tables["dose_events"]

    assert not doses.empty
    assert set(doses["ID"]) == {1, 2, 3, 4, 5}
    assert set(doses["subject_id"]) == {1, 2, 3, 4, 5}
    assert "covariate.WT" in doses.columns
    assert set(doses["AMT"]) == {100.0}


def test_population_invalid_specs_fail_before_backend_execution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("invalid population spec reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)
    unknown_parameter = _example_text().replace(
        "  CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)",
        "  CLX = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)",
    )
    missing_sampling = _example_text().replace(
        """sampling:
  n = 5
  seed = 12345

""",
        "",
    )

    with pytest.raises(ExperimentSpecValidationError):
        run_experiment_spec(parse_experiment_spec(unknown_parameter))
    with pytest.raises(PopulationMaterializationError, match="sampling"):
        run_experiment_spec(parse_experiment_spec(missing_sampling))


def test_population_symbolic_dose_scaling_remains_non_executable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("scaled population spec reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)
    text = (
        _example_text()
        .replace(
            "cohort nominal:\n  arms:",
            "cohort nominal:\n  grid dose_scale:\n    D = [1, 2]\n\n  arms:",
        )
        .replace("      regimen = iv", "      regimen = iv\n      scale tag iv by D")
    )

    with pytest.raises(ExperimentSpecExecutionError, match="Symbolic dose scaling"):
        run_experiment_spec(parse_experiment_spec(text))


def test_experiment_spec_code_does_not_contain_manual_simulation_loop() -> None:
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in Path("core/scenarios/experiment_specs").glob("*.py")
        if path.name != "dynamic.py"
    )

    assert "SimulationManager" not in source
    assert ".run_one(" not in source

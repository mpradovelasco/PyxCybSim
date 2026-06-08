from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from core.scenarios.experiment_specs import (
    DoseAssignmentDecl,
    ExperimentSpecExecutionError,
    ExperimentSpecParseError,
    lower_experiment_spec,
    parse_experiment_spec,
    parse_experiment_spec_file,
    run_experiment_spec,
    run_experiment_spec_file,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)
from core.scenarios.runners import ResultCase

pytestmark = pytest.mark.sandbox


ABSOLUTE_DOSE_GRID_SPEC = """\
EXPERIMENT: TwoCompDepotAbsoluteDoseGrid
VERSION: 0.1.1

MODEL:
module: core.models_py.models.two_comp_depot
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
concentration: mg/L

TIME:
start = 0 h
end = 4 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)

REGIMEN depot:
  bolus(time=0 h, cmt=Adep, amt=10 mg, tag=depot)

STUDY:
cohort nominal:
  grid dose:
    D = [30, 100] mg

  arms:
    arm IV:
      regimen = iv
      set dose tag iv to D

    arm DEPOT:
      regimen = depot
      set dose tag depot to D

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, original_arm, dose_symbol, dose_value, dose_unit]
  sample_times = [0, 1, 4]
  variables:
    Ac = state:Ac unit=mg

dataset doses:
  kind = dose_events
  id_from_meta = arm
  meta_cols = [cohort, original_arm, dose_symbol, dose_value, dose_unit]
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true
"""


EXAMPLE_PATH = (
    Path(__file__).parents[1]
    / "experiments"
    / "experiment_specs"
    / "tests"
    / "two_comp_depot_v0_1_1_absolute_dose_grid.experimentspec"
)


def _messages(text: str) -> tuple[str, ...]:
    spec = parse_experiment_spec(text)
    return tuple(issue.message for issue in validate_experiment_spec_model_bound(spec).errors)


def test_parser_distinguishes_absolute_assignment_from_multiplicative_scale() -> None:
    spec = parse_experiment_spec(ABSOLUTE_DOSE_GRID_SPEC)
    iv, depot = spec.study.cohorts[0].arms

    assert spec.version == "0.1.1"
    assert iv.dose_assignments == (DoseAssignmentDecl("iv", "D"),)
    assert depot.dose_assignments == (DoseAssignmentDecl("depot", "D"),)
    assert iv.scales == {}

    scaled = parse_experiment_spec(
        ABSOLUTE_DOSE_GRID_SPEC.replace("set dose tag iv to D", "scale tag iv by D")
    )
    assert scaled.study.cohorts[0].arms[0].scales == {"iv": "D"}
    assert scaled.study.cohorts[0].arms[0].dose_assignments == ()


@pytest.mark.parametrize(
    "declaration",
    ["set dose tag iv by D", "set dose tag iv to", "set tag iv to D"],
)
def test_parser_rejects_malformed_absolute_assignment(declaration: str) -> None:
    text = ABSOLUTE_DOSE_GRID_SPEC.replace("set dose tag iv to D", declaration)

    with pytest.raises(ExperimentSpecParseError, match="Unknown arm declaration"):
        parse_experiment_spec(text)


def test_parser_rejects_duplicate_absolute_assignment_tag() -> None:
    text = ABSOLUTE_DOSE_GRID_SPEC.replace(
        "      set dose tag iv to D",
        "      set dose tag iv to D\n      set dose tag iv to D",
    )

    with pytest.raises(ExperimentSpecParseError, match="Duplicate absolute dose assignment"):
        parse_experiment_spec(text)


def test_static_validation_rejects_unknown_symbol_and_scale_collision() -> None:
    spec = parse_experiment_spec(ABSOLUTE_DOSE_GRID_SPEC)
    cohort = spec.study.cohorts[0]
    arm = replace(
        cohort.arms[0],
        scales={"iv": "D"},
        dose_assignments=(DoseAssignmentDecl("iv", "UNKNOWN"),),
    )
    invalid = replace(spec, study=replace(spec.study, cohorts=(replace(cohort, arms=(arm,)),)))
    messages = tuple(issue.message for issue in validate_experiment_spec(invalid).errors)

    assert any("must resolve to a cohort-local grid variable" in message for message in messages)
    assert any(
        "cannot be both multiplicatively scaled and assigned" in message for message in messages
    )


def test_absolute_assignment_requires_v0_1_1_version() -> None:
    spec = parse_experiment_spec(ABSOLUTE_DOSE_GRID_SPEC.replace("VERSION: 0.1.1", "VERSION: 0.1"))

    assert any(
        "requires .experimentspec version 0.1.1" in issue.message
        for issue in validate_experiment_spec(spec).errors
    )


@pytest.mark.parametrize(
    ("replacement", "expected"),
    [
        ("D = [30, 100] mg", None),
        ("D = [0, 100] mg", "positive amount-compatible"),
        ("D = [-30, 100] mg", "positive amount-compatible"),
        ("D = [30, 100] h", "positive amount-compatible"),
        ("D = [30, 100] mg/h", "positive amount-compatible"),
        ("D = [30, 100]", "positive amount-compatible"),
    ],
)
def test_model_bound_validation_requires_positive_amount_grid(
    replacement: str, expected: str | None
) -> None:
    text = ABSOLUTE_DOSE_GRID_SPEC.replace("D = [30, 100] mg", replacement)
    report = validate_experiment_spec_model_bound(parse_experiment_spec(text))

    if expected is None:
        assert report.ok
    else:
        assert not report.ok
        assert any(expected in issue.message for issue in report.errors)


def test_model_bound_assignment_requires_exactly_one_tagged_bolus() -> None:
    missing = ABSOLUTE_DOSE_GRID_SPEC.replace("set dose tag iv to D", "set dose tag missing to D")
    duplicate = ABSOLUTE_DOSE_GRID_SPEC.replace(
        "  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)",
        "  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)\n"
        "  bolus(time=1 h, cmt=Ac, amt=10 mg, tag=iv)",
    )
    infusion = ABSOLUTE_DOSE_GRID_SPEC.replace(
        "bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)",
        "infusion(time=0 h, cmt=Ac, rate=10 mg/h, tinf=1 h, tag=iv)",
    )

    assert any("found 0" in message for message in _messages(missing))
    assert any("found 2" in message for message in _messages(duplicate))
    assert any("supports bolus events only" in message for message in _messages(infusion))


def test_lowering_materializes_concrete_native_arms_without_mutating_ir() -> None:
    from core.scenarios.study_compile import build_case_preprocessor, compile_study_to_sweep_plan
    from core.scenarios.sweeps import generate_cases

    spec = parse_experiment_spec(ABSOLUTE_DOSE_GRID_SPEC)
    lowered = lower_experiment_spec(spec)
    arms_level = lowered.study_plan.levels[0].children[0]
    plan = compile_study_to_sweep_plan(lowered.study_plan)
    preprocessor = build_case_preprocessor(lowered.study_plan)

    assert arms_level.kind == "arms"
    assert tuple(arm.name for arm in arms_level.payload) == (
        "IV[D=30 mg]",
        "DEPOT[D=30 mg]",
        "IV[D=100 mg]",
        "DEPOT[D=100 mg]",
    )
    assert preprocessor is not None
    cases = preprocessor(tuple(generate_cases(plan)))
    assert tuple(case.meta["dose_events"][0].amt for case in cases) == (30.0, 30.0, 100.0, 100.0)
    assert tuple(case.meta["dose_events"][0].tag for case in cases) == (
        "iv",
        "depot",
        "iv",
        "depot",
    )
    assert tuple(case.meta["original_arm"] for case in cases) == ("IV", "DEPOT", "IV", "DEPOT")
    assert tuple(case.meta["dose_value"] for case in cases) == (30.0, 30.0, 100.0, 100.0)
    assert spec.regimens[0].events[0].amount == "10 mg"
    assert lowered.provenance["absolute_dose_assignment_used"] is True


def test_real_backend_executes_absolute_dose_grid_and_builds_datasets() -> None:
    result = run_experiment_spec(ABSOLUTE_DOSE_GRID_SPEC)

    assert len(result.outcomes) == 4
    assert all(isinstance(outcome, ResultCase) for outcome in result.outcomes)
    assert {outcome.case.meta["dose_events"][0].amt for outcome in result.outcomes} == {
        30.0,
        100.0,
    }
    assert all(np.isfinite(outcome.result.A.magnitude).all() for outcome in result.outcomes)
    assert result.lowered.study_plan.execution.compile_inputs_from == "dose_events"
    assert result.lowered.study_plan.execution.group_by == "regimen"

    observations = result.datasets["observations"]
    doses = result.dataset_artifacts["doses"].tables["dose_events"]
    assert set(observations["dose_value"]) == {30.0, 100.0}
    assert set(observations["original_arm"]) == {"IV", "DEPOT"}
    assert set(doses["AMT"]) == {30.0, 100.0}
    assert set(doses["dose_value"]) == {30.0, 100.0}


def test_absolute_assignment_reaches_run_study_without_manual_input_compilation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called: list[str] = []

    def fake_run_study(*args, **kwargs):
        called.append("run_study")
        return [object()]

    def forbidden(*args, **kwargs):
        raise AssertionError("manual input compilation called")

    text = ABSOLUTE_DOSE_GRID_SPEC.split("\nDATASETS:", 1)[0]
    monkeypatch.setattr("core.scenarios.study_api.run_study", fake_run_study)
    monkeypatch.setattr("core.scenarios.input_compiler.compile_inputs", forbidden)
    monkeypatch.setattr("core.scenarios.input_compiler.compile_from_events", forbidden)

    assert run_experiment_spec(text).outcomes
    assert called == ["run_study"]


def test_multiplicative_scale_remains_non_executable() -> None:
    text = ABSOLUTE_DOSE_GRID_SPEC.replace("set dose tag iv to D", "scale tag iv by D")

    with pytest.raises(ExperimentSpecExecutionError, match="Symbolic dose scaling.*not executable"):
        run_experiment_spec(text)


def test_v0_1_1_example_executes_and_v0_1_smoke_remains_separate() -> None:
    assert EXAMPLE_PATH.is_file()
    text = EXAMPLE_PATH.read_text(encoding="utf-8")
    assert "set dose tag" in text.lower()
    assert "scale tag" not in text.lower()
    spec = parse_experiment_spec_file(EXAMPLE_PATH)
    result = run_experiment_spec_file(EXAMPLE_PATH)

    assert spec.version == "0.1.1"
    assert spec.study.cohorts[0].arms[0].dose_assignments
    assert {outcome.case.meta["dose_events"][0].amt for outcome in result.outcomes} == {
        30.0,
        100.0,
    }

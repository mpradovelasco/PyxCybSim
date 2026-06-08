from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from core.scenarios.experiment_specs import (
    ExperimentDatasetArtifact,
    ExperimentSpecDatasetError,
    parse_experiment_spec,
    run_experiment_spec,
    validate_experiment_spec,
)

pytestmark = pytest.mark.sandbox


BASE_SPEC = """\
EXPERIMENT: AdvancedDatasetArtifacts
VERSION: 0.1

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
"""

ADVANCED_DATASETS = """\

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  sample_times = [0, 1, 2, 4]
  variables:
    Cp = output:Cp unit=mg/L
    Ac = state:Ac unit=mg

dataset doses:
  kind = dose_events
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true

dataset nonmem:
  kind = nonmem_events
  observations = observations
  obs_var = Cp
  id_col = ID
  time_col = TIME
  meta_cols = [cohort, arm, regimen]
  include_tag = true
  expand_addl = false
  require_exportable_regimen = true
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true

dataset pknca:
  kind = pknca_tables
  observations = observations
  conc_var = Cp
  id_col = ID
  time_col = TIME
  meta_cols = [cohort, arm, regimen]
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true
"""

ADVANCED_SPEC = BASE_SPEC + ADVANCED_DATASETS

MULTI_ROOT_SPEC = ADVANCED_SPEC.replace(
    """\
STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv
""",
    """\
STUDY:
cohort healthy:
  overrides:
    CL = 1.2 L/h
  arms:
    arm IV:
      regimen = iv

cohort impaired:
  overrides:
    CL = 0.6 L/h
  arms:
    arm IV:
      regimen = iv
""",
)


def _messages(text: str) -> tuple[str, ...]:
    return tuple(
        issue.message for issue in validate_experiment_spec(parse_experiment_spec(text)).errors
    )


def test_advanced_dataset_kinds_parse_and_preserve_order() -> None:
    datasets = parse_experiment_spec(ADVANCED_SPEC).datasets

    assert tuple(item.name for item in datasets) == ("observations", "doses", "nonmem", "pknca")
    assert tuple(item.kind for item in datasets) == (
        "long",
        "dose_events",
        "nonmem_events",
        "pknca_tables",
    )
    assert datasets[2].observations == "observations"
    assert datasets[2].obs_var == "Cp"
    assert datasets[3].conc_var == "Cp"


def test_legacy_dataset_syntax_remains_long() -> None:
    text = (
        BASE_SPEC
        + """\

OUTPUTS:
variables:
  Cp:
    source = observable

DATASETS:
long:
  variables = [Cp]
  include_failed = false
"""
    )

    dataset = parse_experiment_spec(text).datasets[0]

    assert dataset.name == "long"
    assert dataset.kind == "long"
    assert dataset.variables == ("Cp",)


@pytest.mark.parametrize(
    ("replacement", "expected"),
    [
        ("kind = dose_events", "unsupported v0.1 kind"),
        ("observations = observations", "unknown or later observations dataset"),
        ("obs_var = Cp", "not a variable"),
        ("conc_var = Cp", "not a variable"),
    ],
)
def test_advanced_dataset_validation_rejects_invalid_references(
    replacement: str, expected: str
) -> None:
    if replacement == "kind = dose_events":
        text = ADVANCED_SPEC.replace("kind = dose_events", "kind = mystery", 1)
    elif replacement == "observations = observations":
        text = ADVANCED_SPEC.replace("observations = observations", "observations = missing", 1)
    elif replacement == "obs_var = Cp":
        text = ADVANCED_SPEC.replace("obs_var = Cp", "obs_var = missing", 1)
    else:
        text = ADVANCED_SPEC.replace("conc_var = Cp", "conc_var = missing", 1)

    assert any(expected in message for message in _messages(text))


def test_derived_dataset_must_reference_an_earlier_long_dataset() -> None:
    derived_first = ADVANCED_SPEC.replace(
        ADVANCED_DATASETS,
        """\

DATASETS:
dataset nonmem:
  kind = nonmem_events
  observations = observations
  obs_var = Cp

dataset observations:
  kind = long
  id_from_meta = arm
  variables:
    Cp = output:Cp unit=mg/L
""",
    )

    assert any("earlier declared long dataset" in message for message in _messages(derived_first))


def test_advanced_artifacts_execute_through_existing_helpers() -> None:
    result = run_experiment_spec(ADVANCED_SPEC)

    assert tuple(result.datasets) == ("observations",)
    assert isinstance(result.datasets["observations"], pd.DataFrame)
    assert tuple(result.dataset_artifacts) == ("observations", "doses", "nonmem", "pknca")
    assert all(
        isinstance(artifact, ExperimentDatasetArtifact)
        for artifact in result.dataset_artifacts.values()
    )
    assert result.dataset_artifacts["pknca"].provenance["table_keys"] == ("conc", "dose")

    doses = result.dataset_artifacts["doses"].tables["dose_events"]
    nonmem = result.dataset_artifacts["nonmem"].tables["events"]
    pknca = result.dataset_artifacts["pknca"].tables

    assert not doses.empty
    assert tuple(doses.columns) == (
        "ID",
        "TIME",
        "EVID",
        "CMT",
        "AMT",
        "RATE",
        "DUR",
        "II",
        "ADDL",
        "SS",
        "TAG",
        "cohort",
        "arm",
        "regimen",
        "TIME_UNIT",
        "AMT_UNIT",
        "RATE_UNIT",
        "DUR_UNIT",
    )
    assert doses.loc[0, "EVID"] == 1
    assert doses.loc[0, "TAG"] == "iv"
    assert doses.loc[0, "AMT_UNIT"] == "mg"
    assert {"ID", "TIME", "EVID", "AMT", "DV", "MDV", "CMT", "RATE"} <= set(nonmem.columns)
    assert not nonmem.empty
    assert set(nonmem["EVID"]) == {0, 1}
    assert {"cohort", "arm", "regimen", "TIME_UNIT", "AMT_UNIT", "RATE_UNIT"} <= set(nonmem.columns)
    assert tuple(pknca) == ("conc", "dose")
    assert tuple(pknca["conc"].columns) == ("ID", "TIME", "CONC", "cohort", "arm", "regimen")
    assert tuple(pknca["dose"].columns) == (
        "ID",
        "TIME",
        "DOSE",
        "RATE",
        "DUR",
        "TIME_UNIT",
        "DOSE_UNIT",
        "RATE_UNIT",
        "DUR_UNIT",
        "cohort",
        "arm",
        "regimen",
    )
    assert not pknca["conc"].empty
    assert not pknca["dose"].empty
    assert np.isfinite(pknca["conc"]["CONC"]).all()


def test_multi_root_artifacts_preserve_user_cohorts_and_hide_synthetic_root() -> None:
    result = run_experiment_spec(MULTI_ROOT_SPEC)

    for artifact in result.dataset_artifacts.values():
        for table in artifact.tables.values():
            assert "__experiment_root__" not in table.columns
            assert not table.astype(str).eq("__experiment_root__").any().any()

    observations = result.datasets["observations"]
    assert tuple(dict.fromkeys(observations["cohort"])) == ("healthy", "impaired")
    assert result.dataset_artifacts["nonmem"].provenance["synthetic_root_name"] == (
        "__experiment_root__"
    )
    assert result.dataset_artifacts["nonmem"].provenance["top_level_user_cohorts"] == (
        "healthy",
        "impaired",
    )


def test_dataset_construction_error_preserves_cause() -> None:
    spec = parse_experiment_spec(ADVANCED_SPEC)
    bad_dose = replace(spec.datasets[1], dose_amount_unit="second")
    bad_spec = replace(spec, datasets=(spec.datasets[0], bad_dose))

    with pytest.raises(
        ExperimentSpecDatasetError, match="dataset 'doses' of kind 'dose_events'"
    ) as exc_info:
        run_experiment_spec(bad_spec)

    assert exc_info.value.__cause__ is not None


def test_dose_event_artifact_converts_compatible_units() -> None:
    text = (
        ADVANCED_SPEC.replace(
            "bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)",
            "bolus(time=1 h, cmt=Ac, amt=1000 mg, tag=iv)",
        )
        .replace("dose_time_unit = h", "dose_time_unit = min")
        .replace("dose_amount_unit = mg", "dose_amount_unit = g")
        .replace("dose_rate_unit = mg/h", "dose_rate_unit = g/min")
    )

    doses = run_experiment_spec(text).dataset_artifacts["doses"].tables["dose_events"]

    assert doses.loc[0, "TIME"] == pytest.approx(60.0)
    assert doses.loc[0, "AMT"] == pytest.approx(1.0)
    assert doses.loc[0, "TIME_UNIT"] == "minute"
    assert doses.loc[0, "AMT_UNIT"] == "gram"


def test_dose_event_artifact_respects_include_unit_cols_false() -> None:
    text = ADVANCED_SPEC.replace("include_unit_cols = true", "include_unit_cols = false", 1)

    doses = run_experiment_spec(text).dataset_artifacts["doses"].tables["dose_events"]

    assert not any(column.endswith("_UNIT") for column in doses.columns)


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("id_col", "SUBJECT", "id_col must be 'ID'"),
        ("time_col", "T", "time_col must be 'TIME'"),
        ("id_col", "__experiment_root__", "reserved"),
    ],
)
def test_derived_artifacts_reject_noncanonical_or_reserved_columns(
    field: str, value: str, expected: str
) -> None:
    text = ADVANCED_SPEC.replace(
        f"{field} = {'ID' if field == 'id_col' else 'TIME'}", f"{field} = {value}", 1
    )

    assert any(expected in message for message in _messages(text))


def test_artifacts_are_built_only_after_run_study_returns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    sentinel = object()

    def fake_run_study(*args, **kwargs):
        calls.append("run_study")
        return [sentinel]

    def fake_build(lowered, outcomes):
        assert tuple(outcomes) == (sentinel,)
        calls.append("datasets")
        return {}

    monkeypatch.setattr("core.scenarios.study_api.run_study", fake_run_study)
    monkeypatch.setattr(
        "core.scenarios.experiment_specs.execution.build_experiment_dataset_artifacts",
        fake_build,
    )

    result = run_experiment_spec(BASE_SPEC)

    assert result.outcomes == (sentinel,)
    assert calls == ["run_study", "datasets"]


def test_artifact_construction_does_not_call_external_analysis_or_write_files(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("external analysis or file writing was called")

    monkeypatch.setattr("pandas.DataFrame.to_csv", forbidden)
    monkeypatch.setattr("pandas.DataFrame.to_excel", forbidden)
    monkeypatch.setattr("core.scenarios.datasets.export_dataset", forbidden)
    monkeypatch.setattr("core.metrics.moments.auc", forbidden)

    result = run_experiment_spec(ADVANCED_SPEC)

    assert result.dataset_artifacts["pknca"].kind == "pknca_tables"

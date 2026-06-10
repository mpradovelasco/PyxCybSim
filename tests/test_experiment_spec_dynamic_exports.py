from __future__ import annotations

import numpy as np
import pytest

from core.scenarios.experiment_specs import (
    ExperimentSpecDatasetError,
    ExperimentSpecParseError,
    parse_experiment_spec,
    run_experiment_spec,
    validate_experiment_spec_model_bound,
)
from tests.test_experiment_spec_nonlinear_hybrid import (
    _simple_tmdd_execution_spec,
    _with_dynamic_input,
)

pytestmark = pytest.mark.sandbox


def _dynamic_export_base(*, iov: bool = False) -> str:
    source = _with_dynamic_input(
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
    if iov:
        source += """

OCCASIONS:
occasion period:
  intervals:
    occ1 = [0, 1) day
    occ2 = [1, 2) day

IOV:
effect cl_iov:
  target = parameter CL
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222
"""
    return source


@pytest.mark.parametrize(
    "mapping",
    [
        "{}",
        "{u_c: 0}",
        "{u_c: 1.0}",
        "{u_c: 1 + 1}",
        "{u_c: 1, u_c: 2}",
        "{1u_c: 1}",
        "{u_c = 1}",
    ],
)
def test_dynamic_export_target_cmt_rejects_unsafe_map_syntax(mapping: str) -> None:
    with pytest.raises(ExperimentSpecParseError, match="target_cmt"):
        parse_experiment_spec(
            _dynamic_export_base()
            + f"""

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg

dataset dyn_events:
  kind = dynamic_events

dataset nonmem:
  kind = nonmem_events
  observations = observations
  events = dyn_events
  obs_var = Ac
  target_cmt = {mapping}
"""
        )


def test_dynamic_pknca_tables_from_clean_value_and_dynamic_events() -> None:
    result = run_experiment_spec(
        _dynamic_export_base()
        + """

DATASETS:
dataset observations:
  kind = long
  meta_cols = [cohort, arm, regimen]
  variables:
    Ac = state:Ac unit=mg label="Central amount"

dataset dyn_events:
  kind = dynamic_events
  meta_cols = [cohort, arm, regimen]

dataset pknca:
  kind = pknca_tables
  observations = observations
  events = dyn_events
  conc_var = Ac
  value_column = VALUE
  meta_cols = [cohort, arm, regimen]
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true
"""
    )

    tables = result.dataset_artifacts["pknca"].tables
    conc = tables["conc"]
    dose = tables["dose"]
    source = result.dataset_artifacts["observations"].tables["data"]
    events = result.dataset_artifacts["dyn_events"].tables["dynamic_events"]

    assert tuple(tables) == ("conc", "dose")
    assert tuple(conc.columns) == ("ID", "TIME", "CONC", "cohort", "arm", "regimen")
    assert tuple(dose.columns) == (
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
    assert np.allclose(conc["CONC"], source[source["VAR"] == "Ac"]["VALUE"])
    assert dose.loc[0, "TIME"] == pytest.approx(0.0)
    assert dose.loc[0, "DOSE"] == pytest.approx(1.0)
    assert dose.loc[0, "RATE"] == pytest.approx(1.0 / 12.0)
    assert dose.loc[0, "DUR"] == pytest.approx(12.0)
    assert dose.loc[0, "TIME_UNIT"] == "hour"
    assert dose.loc[0, "DOSE_UNIT"] == "mg"
    assert dose.loc[0, "RATE_UNIT"] in {"mg / h", "mg/hour", "milligram / hour"}
    assert dose.loc[0, "DUR_UNIT"] == "hour"
    assert "CONC" not in source.columns
    assert "DOSE" not in events.columns


def test_dynamic_nonmem_events_from_clean_value_require_explicit_target_cmt() -> None:
    result = run_experiment_spec(
        _dynamic_export_base()
        + """

DATASETS:
dataset observations:
  kind = long
  id_from_meta = subject_id
  variables:
    Ac = state:Ac unit=mg

dataset dyn_events:
  kind = dynamic_events

dataset nonmem:
  kind = nonmem_events
  observations = observations
  events = dyn_events
  obs_var = Ac
  value_column = VALUE
  target_cmt = {u_c: 1}
  include_tag = true
  dose_time_unit = day
  dose_amount_unit = mg
  dose_rate_unit = mg/day
  include_unit_cols = true
"""
    )

    table = result.dataset_artifacts["nonmem"].tables["events"]

    assert {"ID", "TIME", "EVID", "AMT", "DV", "MDV", "CMT", "RATE", "DUR", "TAG"} <= set(
        table.columns
    )
    assert set(table["EVID"]) == {0, 1}
    dose = table[table["EVID"] == 1].iloc[0]
    assert dose["AMT"] == pytest.approx(1.0)
    assert dose["RATE"] == pytest.approx(2.0)
    assert dose["DUR"] == pytest.approx(0.5)
    assert dose["CMT"] == 1
    assert dose["TAG"] == ""
    observations = table[table["EVID"] == 0]
    assert set(observations["CMT"]) == {0}
    assert observations["DV"].notna().all()


def test_dynamic_export_requires_explicit_events_source() -> None:
    spec = parse_experiment_spec(
        _dynamic_export_base()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg

dataset pknca:
  kind = pknca_tables
  observations = observations
  conc_var = Ac
"""
    )

    report = validate_experiment_spec_model_bound(spec)

    assert any("requires events" in issue.message for issue in report.errors)


def test_dynamic_nonmem_rejects_missing_or_inferred_target_cmt() -> None:
    spec = parse_experiment_spec(
        _dynamic_export_base()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg

dataset dyn_events:
  kind = dynamic_events

dataset nonmem:
  kind = nonmem_events
  observations = observations
  events = dyn_events
  obs_var = Ac
"""
    )

    report = validate_experiment_spec_model_bound(spec)

    assert any("requires explicit target_cmt" in issue.message for issue in report.errors)


def test_dynamic_nonmem_rejects_target_cmt_that_does_not_match_events() -> None:
    with pytest.raises(ExperimentSpecDatasetError, match="missing target_cmt mapping"):
        run_experiment_spec(
            _dynamic_export_base()
            + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg

dataset dyn_events:
  kind = dynamic_events

dataset nonmem:
  kind = nonmem_events
  observations = observations
  events = dyn_events
  obs_var = Ac
  target_cmt = {Ac: 1}
"""
        )


def test_dynamic_export_observed_value_requires_residual_error() -> None:
    spec = parse_experiment_spec(
        _dynamic_export_base()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg

dataset dyn_events:
  kind = dynamic_events

dataset pknca:
  kind = pknca_tables
  observations = observations
  events = dyn_events
  conc_var = Ac
  value_column = OBS_VALUE
"""
    )

    report = validate_experiment_spec_model_bound(spec)

    assert any("value_column 'OBS_VALUE' requires" in issue.message for issue in report.errors)


def test_dynamic_export_observed_value_uses_residual_column_explicitly() -> None:
    result = run_experiment_spec(
        _dynamic_export_base()
        + """

DATASETS:
dataset observations:
  kind = long
  variables:
    Ac = state:Ac unit=mg

dataset dyn_events:
  kind = dynamic_events

dataset pknca:
  kind = pknca_tables
  observations = observations
  events = dyn_events
  conc_var = Ac
  value_column = OBS_VALUE

RESIDUAL_ERROR:
error ac_err:
  applies_to = dataset observations variable Ac
  kind = additive
  sigma_add = 0.05 mg
  seed = 12345
"""
    )

    source = result.dataset_artifacts["observations"].tables["data"]
    conc = result.dataset_artifacts["pknca"].tables["conc"]

    assert "OBS_VALUE" in source.columns
    assert np.allclose(conc["CONC"], source[source["VAR"] == "Ac"]["OBS_VALUE"])
    assert not np.allclose(conc["CONC"], source[source["VAR"] == "Ac"]["VALUE"])


def test_dynamic_export_preserves_iov_occasion_metadata_when_requested() -> None:
    result = run_experiment_spec(
        _dynamic_export_base(iov=True)
        + """

DATASETS:
dataset observations:
  kind = long
  meta_cols = [occasion, occasion_index, iov_eta.cl_iov]
  variables:
    Ac = state:Ac unit=mg

dataset dyn_events:
  kind = dynamic_events
  meta_cols = [occasion, occasion_index, iov_eta.cl_iov]

dataset pknca:
  kind = pknca_tables
  observations = observations
  events = dyn_events
  conc_var = Ac
  meta_cols = [occasion, occasion_index, iov_eta.cl_iov]
"""
    )

    conc = result.dataset_artifacts["pknca"].tables["conc"]
    dose = result.dataset_artifacts["pknca"].tables["dose"]

    assert set(conc["occasion"]) == {"occ1", "occ2"}
    assert set(dose["occasion"]) == {"occ1", "occ2"}
    assert "iov_eta.cl_iov" in conc.columns
    assert "iov_eta.cl_iov" in dose.columns

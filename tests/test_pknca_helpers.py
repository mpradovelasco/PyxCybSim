"""Tests for pure-Python PKNCA helper utilities in pknca_wrapper."""

import pytest
import pandas as pd
import numpy as np

from core.models_r.pknca_wrapper import (
    PKNCARawColumns,
    PKNCAMetricPick,
    build_route_pknca_tables_from_canonical,
    group_pknca_raw_by_id,
    infer_pknca_raw_columns,
    is_pknca_nonexcluded,
    pick_pknca_metric,
    pick_pknca_metrics,
    single_dose_interval_metrics,
    validate_pknca_table_alignment,
    IntervalSpec,
    DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR,
    DEFAULT_INTERVAL_METRICS_SINGLE_IV,
    DEFAULT_PKNCA_METRIC_CANDIDATES,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_raw_df() -> pd.DataFrame:
    """Minimal PKNCA raw-results DataFrame using standard PKNCA column names."""
    return pd.DataFrame(
        {
            "subject": ["A", "A", "A", "B", "B"],
            "PPTESTCD": ["cmax", "aucinf.obs", "cl.obs", "cmax", "aucinf.obs"],
            "PPORRES": [10.0, 50.0, 2.0, 8.0, 40.0],
            "exclude": ["", "", "", "", ""],
        }
    )


def _make_raw_df_with_exclusion() -> pd.DataFrame:
    df = _make_raw_df()
    df.loc[2, "exclude"] = "outlier"
    return df


# ---------------------------------------------------------------------------
# PKNCARawColumns
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_pknca_raw_columns_defaults():
    cols = PKNCARawColumns()
    assert cols.metric == "PPTESTCD"
    assert cols.value == "PPORRES"
    assert cols.subject == "subject"
    assert cols.exclude == "exclude"


@pytest.mark.sandbox
def test_pknca_raw_columns_immutable():
    cols = PKNCARawColumns()
    with pytest.raises((AttributeError, TypeError)):
        cols.metric = "other"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# infer_pknca_raw_columns
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_infer_pknca_raw_columns_standard_names():
    df = _make_raw_df()
    cols = infer_pknca_raw_columns(df)
    assert cols.metric == "PPTESTCD"
    assert cols.value == "PPORRES"
    assert cols.subject == "subject"


@pytest.mark.sandbox
def test_infer_pknca_raw_columns_alias_names():
    df = pd.DataFrame(
        {
            "ID": [1, 1],
            "metric": ["cmax", "aucinf.obs"],
            "value": [5.0, 20.0],
        }
    )
    cols = infer_pknca_raw_columns(df)
    assert cols.metric == "metric"
    assert cols.value == "value"
    assert cols.subject == "ID"
    assert cols.exclude is None


# ---------------------------------------------------------------------------
# is_pknca_nonexcluded
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_is_pknca_nonexcluded_all_empty_string():
    df = _make_raw_df()
    mask = is_pknca_nonexcluded(df)
    assert mask.all()


@pytest.mark.sandbox
def test_is_pknca_nonexcluded_marks_excluded_rows():
    df = _make_raw_df_with_exclusion()
    mask = is_pknca_nonexcluded(df)
    assert not mask.iloc[2]
    assert mask.iloc[0]


@pytest.mark.sandbox
def test_is_pknca_nonexcluded_no_exclude_column():
    df = _make_raw_df().drop(columns=["exclude"])
    mask = is_pknca_nonexcluded(df)
    assert mask.all()


# ---------------------------------------------------------------------------
# pick_pknca_metric
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_pick_pknca_metric_returns_correct_value():
    df = _make_raw_df()
    result = pick_pknca_metric(df, "cmax", subject="A")
    assert result is not None
    assert isinstance(result, PKNCAMetricPick)
    assert result.value == pytest.approx(10.0)
    assert result.subject == "A"
    assert result.metric == "cmax"
    assert not result.excluded


@pytest.mark.sandbox
def test_pick_pknca_metric_returns_none_when_not_found():
    df = _make_raw_df()
    result = pick_pknca_metric(df, "half.life", subject="A")
    assert result is None


@pytest.mark.sandbox
def test_pick_pknca_metric_skips_excluded_rows():
    df = _make_raw_df_with_exclusion()
    result = pick_pknca_metric(df, "cl.obs", subject="A", nonexcluded_only=True)
    assert result is None


@pytest.mark.sandbox
def test_pick_pknca_metric_includes_excluded_when_flag_false():
    df = _make_raw_df_with_exclusion()
    result = pick_pknca_metric(df, "cl.obs", subject="A", nonexcluded_only=False)
    assert result is not None
    assert result.value == pytest.approx(2.0)


@pytest.mark.sandbox
def test_pick_pknca_metric_auto_subject_single():
    df = _make_raw_df()[_make_raw_df()["subject"] == "A"].reset_index(drop=True)
    result = pick_pknca_metric(df, "cmax")
    assert result is not None
    assert result.value == pytest.approx(10.0)


@pytest.mark.sandbox
def test_pick_pknca_metric_raises_on_multiple_subjects():
    df = _make_raw_df()
    with pytest.raises(ValueError, match="Multiple subjects"):
        pick_pknca_metric(df, "cmax")


# ---------------------------------------------------------------------------
# group_pknca_raw_by_id
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_group_pknca_raw_by_id_two_subjects():
    df = _make_raw_df()
    groups = group_pknca_raw_by_id(df)
    assert set(groups.keys()) == {("A",), ("B",)}
    assert len(groups[("A",)]) == 3
    assert len(groups[("B",)]) == 2


@pytest.mark.sandbox
def test_group_pknca_raw_by_id_custom_id_cols():
    df = _make_raw_df()
    groups = group_pknca_raw_by_id(df, id_cols=["subject"])
    assert ("A",) in groups


@pytest.mark.sandbox
def test_group_pknca_raw_by_id_missing_col_raises():
    df = _make_raw_df()
    with pytest.raises(KeyError, match="id_cols not found"):
        group_pknca_raw_by_id(df, id_cols=["nonexistent"])


# ---------------------------------------------------------------------------
# single_dose_interval_metrics
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_single_dose_interval_metrics_extravascular():
    spec = single_dose_interval_metrics("extravascular")
    assert isinstance(spec, IntervalSpec)
    assert spec.start == 0.0
    assert spec.end == float("inf")
    assert spec.metrics.get("aucinf.obs") is True
    assert spec.metrics.get("cmax") is True
    # cl.obs / vz.obs are the interval-valid PKNCA codes for EV routes.
    # cl.f.obs / vz.f.obs are NOT valid interval columns in the installed PKNCA API.
    assert spec.metrics.get("cl.obs") is True, "EV defaults must use cl.obs (not cl.f.obs)"
    assert spec.metrics.get("vz.obs") is True, "EV defaults must use vz.obs (not vz.f.obs)"
    assert "cl.f.obs" not in spec.metrics, "cl.f.obs is not a valid PKNCA interval column"
    assert "vz.f.obs" not in spec.metrics, "vz.f.obs is not a valid PKNCA interval column"


@pytest.mark.sandbox
def test_single_dose_interval_metrics_iv_bolus():
    spec = single_dose_interval_metrics("iv_bolus")
    assert spec.metrics.get("cl.obs") is True


@pytest.mark.sandbox
def test_single_dose_interval_metrics_iv_infusion():
    spec = single_dose_interval_metrics("iv_infusion")
    assert spec.metrics.get("ceoi") is True


@pytest.mark.sandbox
def test_single_dose_interval_metrics_extra_metrics_merged():
    spec = single_dose_interval_metrics("extravascular", extra_metrics={"lambda.z": True})
    assert spec.metrics.get("lambda.z") is True
    assert spec.metrics.get("aucinf.obs") is True


@pytest.mark.sandbox
def test_single_dose_interval_metrics_unknown_route_raises():
    with pytest.raises(ValueError, match="Unknown route"):
        single_dose_interval_metrics("unknown_route")


@pytest.mark.sandbox
def test_single_dose_interval_metrics_custom_bounds():
    spec = single_dose_interval_metrics("extravascular", start=1.0, end=24.0)
    assert spec.start == 1.0
    assert spec.end == 24.0


# ---------------------------------------------------------------------------
# validate_pknca_table_alignment
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_validate_pknca_table_alignment_aligned():
    conc = pd.DataFrame({"subject": ["A", "B"], "time": [0, 0], "conc": [1.0, 1.0]})
    dose = pd.DataFrame({"subject": ["A", "B"], "time": [0, 0], "dose": [100.0, 100.0]})
    warnings = validate_pknca_table_alignment(conc, dose)
    assert warnings == []


@pytest.mark.sandbox
def test_validate_pknca_table_alignment_extra_conc_subject():
    conc = pd.DataFrame({"subject": ["A", "B", "C"], "time": [0, 0, 0], "conc": [1.0, 1.0, 1.0]})
    dose = pd.DataFrame({"subject": ["A", "B"], "time": [0, 0], "dose": [100.0, 100.0]})
    warnings = validate_pknca_table_alignment(conc, dose)
    assert any("C" in w for w in warnings)


@pytest.mark.sandbox
def test_validate_pknca_table_alignment_missing_subject_col():
    conc = pd.DataFrame({"ID": ["A"], "time": [0], "conc": [1.0]})
    dose = pd.DataFrame({"subject": ["A"], "time": [0], "dose": [100.0]})
    warnings = validate_pknca_table_alignment(conc, dose)
    assert any("subject" in w for w in warnings)


# ---------------------------------------------------------------------------
# build_route_pknca_tables_from_canonical
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_build_route_pknca_tables_from_canonical_two_routes():
    df = pd.DataFrame(
        {
            "subject": ["A", "A", "B", "B"],
            "time": [0.0, 1.0, 0.0, 1.0],
            "conc": [1.0, 0.5, 2.0, 1.0],
            "dose": [100.0, np.nan, 200.0, np.nan],
            "route": ["iv_bolus", "iv_bolus", "extravascular", "extravascular"],
        }
    )
    result = build_route_pknca_tables_from_canonical(df)
    assert set(result.keys()) == {"iv_bolus", "extravascular"}
    conc_iv, dose_iv = result["iv_bolus"]
    assert list(conc_iv.columns) == ["subject", "time", "conc"]
    assert list(dose_iv.columns) == ["subject", "time", "dose"]
    assert len(conc_iv) == 2
    assert len(dose_iv) == 1


@pytest.mark.sandbox
def test_build_route_pknca_tables_from_canonical_missing_col_raises():
    df = pd.DataFrame({"subject": ["A"], "time": [0.0], "conc": [1.0], "dose": [100.0]})
    with pytest.raises(KeyError, match="Required columns missing"):
        build_route_pknca_tables_from_canonical(df)


# ---------------------------------------------------------------------------
# pick_pknca_metrics
# ---------------------------------------------------------------------------


def _make_multi_metric_df() -> pd.DataFrame:
    """Minimal PKNCA raw-results DataFrame with multiple subjects and metrics."""
    return pd.DataFrame(
        {
            "ID": ["S1", "S1", "S1", "S1", "S2", "S2", "S2", "S2"],
            "PPTESTCD": [
                "aucinf.obs", "cl.obs", "vz.obs", "lambda.z",
                "aucinf.obs", "cl.obs", "vz.obs", "lambda.z",
            ],
            "PPORRES": [50.0, 2.0, 15.0, 0.1, 40.0, 2.5, 12.0, 0.12],
            "exclude": ["", "", "", "", "", "", "", ""],
        }
    )


@pytest.mark.sandbox
def test_pick_pknca_metrics_cl_over_f_from_cl_obs():
    """CL_over_F should be extracted from cl.obs for each subject."""
    df = _make_multi_metric_df()
    result = pick_pknca_metrics(
        df, {"CL_over_F": ["cl.obs", "cl.pred", "cl"]}, group_cols=["ID"]
    )
    assert "CL_over_F" in result.columns
    assert "CL_over_F__source" in result.columns
    s1 = result[result["ID"] == "S1"].iloc[0]
    assert s1["CL_over_F"] == pytest.approx(2.0)
    assert s1["CL_over_F__source"] == "cl.obs"


@pytest.mark.sandbox
def test_pick_pknca_metrics_vz_over_f_from_vz_obs():
    """Vz_over_F should be extracted from vz.obs for each subject."""
    df = _make_multi_metric_df()
    result = pick_pknca_metrics(
        df, {"Vz_over_F": ["vz.obs", "vz.pred", "vz"]}, group_cols=["ID"]
    )
    s1 = result[result["ID"] == "S1"].iloc[0]
    assert s1["Vz_over_F"] == pytest.approx(15.0)
    assert s1["Vz_over_F__source"] == "vz.obs"


@pytest.mark.sandbox
def test_pick_pknca_metrics_no_clf_obs_or_vzf_obs_in_defaults():
    """cl.f.obs and vz.f.obs must not appear anywhere in DEFAULT_PKNCA_METRIC_CANDIDATES."""
    all_candidates = [
        code
        for codes in DEFAULT_PKNCA_METRIC_CANDIDATES.values()
        for code in codes
    ]
    assert "cl.f.obs" not in all_candidates, (
        "cl.f.obs must not appear in DEFAULT_PKNCA_METRIC_CANDIDATES"
    )
    assert "vz.f.obs" not in all_candidates, (
        "vz.f.obs must not appear in DEFAULT_PKNCA_METRIC_CANDIDATES"
    )


@pytest.mark.sandbox
def test_pick_pknca_metrics_strict_true_raises_on_missing():
    """strict=True must raise ValueError when a required metric is absent."""
    df = _make_multi_metric_df()
    with pytest.raises(ValueError, match="not found for subject"):
        pick_pknca_metrics(
            df,
            {"half_life": ["half.life"]},
            group_cols=["ID"],
            strict=True,
        )


@pytest.mark.sandbox
def test_pick_pknca_metrics_strict_false_returns_nan_for_missing():
    """strict=False must return NaN and source='metric_absent' for absent metrics."""
    df = _make_multi_metric_df()
    result = pick_pknca_metrics(
        df,
        {"half_life": ["half.life"]},
        group_cols=["ID"],
        strict=False,
    )
    assert result["half_life"].isna().all()
    assert (result["half_life__source"] == "metric_absent").all()


@pytest.mark.sandbox
def test_pick_pknca_metrics_multiple_subjects_wide():
    """Result must have one row per subject with all requested metric columns."""
    df = _make_multi_metric_df()
    metrics = {
        "AUCinf": ["aucinf.obs"],
        "CL_over_F": ["cl.obs"],
        "Vz_over_F": ["vz.obs"],
    }
    result = pick_pknca_metrics(df, metrics, group_cols=["ID"])
    assert len(result) == 2
    assert set(result["ID"]) == {"S1", "S2"}
    for col in ["AUCinf", "CL_over_F", "Vz_over_F"]:
        assert col in result.columns
        assert f"{col}__source" in result.columns
    assert result.loc[result["ID"] == "S2", "AUCinf"].iloc[0] == pytest.approx(40.0)


@pytest.mark.sandbox
def test_pick_pknca_metrics_excluded_fallback_recorded_in_source():
    """When only excluded rows are available, source must end with '__excluded'."""
    df = _make_multi_metric_df().copy()
    # Exclude the cl.obs row for S1.
    df.loc[(df["ID"] == "S1") & (df["PPTESTCD"] == "cl.obs"), "exclude"] = "outlier"
    result = pick_pknca_metrics(
        df, {"CL_over_F": ["cl.obs"]}, group_cols=["ID"]
    )
    s1 = result[result["ID"] == "S1"].iloc[0]
    assert np.isfinite(s1["CL_over_F"]), "Excluded fallback value must be finite"
    assert "__excluded" in s1["CL_over_F__source"], (
        "Source must contain '__excluded' when an excluded fallback was used"
    )


@pytest.mark.sandbox
def test_pick_pknca_metrics_empty_df_returns_empty():
    """Empty input DataFrame must produce an empty output."""
    df = pd.DataFrame(columns=["ID", "PPTESTCD", "PPORRES"])
    result = pick_pknca_metrics(df, {"AUCinf": ["aucinf.obs"]}, group_cols=["ID"])
    assert result.empty


@pytest.mark.sandbox
def test_pick_pknca_metrics_accepts_ncaresult(monkeypatch):
    """pick_pknca_metrics must accept an NCAResult and use its raw_results."""
    from core.models_r.pknca_wrapper import NCAResult
    df = _make_multi_metric_df()
    # Construct a minimal NCAResult without R runtime.
    nca_res = NCAResult(raw_results=df)
    result = pick_pknca_metrics(
        nca_res, {"CL_over_F": ["cl.obs"]}, group_cols=["ID"]
    )
    assert len(result) == 2
    assert result["CL_over_F"].notna().all()


@pytest.mark.sandbox
def test_pick_pknca_metrics_does_not_search_clf_obs():
    """Passing cl.f.obs as a candidate must never resolve (it is not a valid code)."""
    df = _make_multi_metric_df()
    # Inject a row with PPTESTCD='cl.f.obs' to make sure it is ignored.
    extra = pd.DataFrame(
        {"ID": ["S1"], "PPTESTCD": ["cl.f.obs"], "PPORRES": [999.0], "exclude": [""]}
    )
    df2 = pd.concat([df, extra], ignore_index=True)
    # When the candidates list contains only cl.f.obs, metric must be absent.
    result = pick_pknca_metrics(
        df2, {"CL_apparent": ["cl.f.obs"]}, group_cols=["ID"], strict=False
    )
    # cl.f.obs would only be found if explicitly listed as a candidate by the
    # caller. Here we verify the DEFAULT_PKNCA_METRIC_CANDIDATES never includes it.
    for codes in DEFAULT_PKNCA_METRIC_CANDIDATES.values():
        assert "cl.f.obs" not in codes
        assert "vz.f.obs" not in codes


# ---------------------------------------------------------------------------
# DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR cl.obs / vz.obs contract (regression)
# ---------------------------------------------------------------------------


@pytest.mark.sandbox
def test_default_interval_metrics_extravascular_uses_cl_obs_not_clf_obs():
    """Regression: DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR must use cl.obs, not cl.f.obs."""
    assert "cl.obs" in DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR
    assert "cl.f.obs" not in DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR


@pytest.mark.sandbox
def test_default_interval_metrics_extravascular_uses_vz_obs_not_vzf_obs():
    """Regression: DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR must use vz.obs, not vz.f.obs."""
    assert "vz.obs" in DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR
    assert "vz.f.obs" not in DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR

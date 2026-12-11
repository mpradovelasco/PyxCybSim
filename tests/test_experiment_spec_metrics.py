from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from types import MappingProxyType, SimpleNamespace

import pandas as pd
import pytest

from core.scenarios.experiment_specs import (
    ExecutionMode,
    ExperimentDatasetArtifact,
    ExperimentMetricArtifact,
    ExperimentSpecExecutionError,
    ExperimentSpecMetricError,
    ExperimentSpecParseError,
    ExperimentSpecValidationError,
    LoweredMetricSpec,
    MetricDecl,
    MetricKind,
    MetricSourceDecl,
    MetricSourceKind,
    build_experiment_metric_artifacts,
    build_experiment_metrics,
    is_executable_matrix_metric,
    is_executable_moment_metric,
    lower_experiment_spec,
    materialize_experiment_cases,
    parse_experiment_spec,
    run_experiment_spec,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)

pytestmark = pytest.mark.sandbox

BASE_V0_3_SPEC = """\
EXPERIMENT: MetricsPhaseOne
VERSION: 1.0

MODEL:
module: models.models_py.two_comp_depot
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

OUTPUTS:
variables:
  Cp:
    source = observable
    unit = mg/L

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [arm, regimen]
  variables:
    Cp = output:Cp unit=mg/L
"""


CORE_V0_3_SPEC = """\
EXPERIMENT: MatrixMetricsCore
VERSION: 1.0

MODEL:
module: models.models_py.two_comp_depot
factory: make_model
variant: core

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

TIME:
start = 0 h
end = 4 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg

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

OUTPUTS:
variables:
  Cp:
    source = observable
    unit = mg/L

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [arm, regimen]
  variables:
    Cp = output:Cp unit=mg/L
"""


METRICS_BLOCK = """\

METRICS:
metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  time_col = TIME
  value_col = VALUE
  id_col = ID
  group_by = [arm, regimen]
  unit = h*mg/L
  label = "AUC Cp"
  description = "Central concentration AUC"

metric cmax_cp:
  kind = cmax
  source = dataset observations
  variable = Cp
  unit = mg/L

metric tmax_cp:
  kind = tmax
  source = dataset observations
  variable = Cp
  unit = h

metric vss_lti:
  kind = vss_matrix
  source = model
  observable = Cp
  input = u_c
  variant = extended
  unit = L

metric clz_terminal:
  kind = clz_matrix
  source = model
  observable = Cp
  variant = extended
  unit = L/h

metric vclz_profile:
  kind = vclz_moments
  source = dataset observations
  iv_dataset = observations
  iv_variable = Cp
  ev_dataset = observations
  ev_variable = Cp
  CLz_source = metric clz_terminal
  Vss_ref_source = metric vss_lti
  vss_anchor_mode = diagnostic
  unit = L
"""


EXECUTABLE_METRICS_BLOCK = """\

METRICS:
metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  group_by = [arm, regimen]
  unit = h*mg/L

metric aumc_cp:
  kind = aumc
  source = dataset observations
  variable = Cp
  group_by = [arm, regimen]
  unit = h*h*mg/L

metric cmax_cp:
  kind = cmax
  source = dataset observations
  variable = Cp
  group_by = [arm, regimen]
  unit = mg/L

metric tmax_cp:
  kind = tmax
  source = dataset observations
  variable = Cp
  group_by = [arm, regimen]
  unit = h

metric clast_cp:
  kind = clast
  source = dataset observations
  variable = Cp
  group_by = [arm, regimen]
  unit = mg/L
"""


MOMENT_DATASET_BLOCK = """\

dataset doses:
  kind = dose_events
  id_from_meta = arm
  meta_cols = [arm, regimen]
  dose_time_unit = h
  dose_amount_unit = mg
  dose_rate_unit = mg/h
  include_unit_cols = true
"""


MOMENT_METRICS_BLOCK = """\

METRICS:
metric cl_mom:
  kind = cl_moments
  source = dataset observations
  variable = Cp
  dose_artifact = doses
  route = iv
  dose_interpretation = administered
  group_by = [arm, regimen]
  unit = L/h

metric vss_mom:
  kind = vss_moments
  source = dataset observations
  variable = Cp
  dose_artifact = doses
  route = iv
  dose_interpretation = administered
  group_by = [arm, regimen]
  unit = L
"""


MATRIX_METRICS_BLOCK = """\

METRICS:
metric vss_iv:
  kind = vss_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = L

metric cl_iv:
  kind = cl_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = L/h

metric clz_terminal:
  kind = clz_matrix
  source = model
  observable = Cp
  variant = core
  unit = L/h

metric vz_terminal:
  kind = vz_terminal_matrix
  source = model
  observable = Cp
  variant = core
  unit = L

metric mrt_iv:
  kind = mrt_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = h
"""


MATRIX_ONLY_SMOKE_METRICS_BLOCK = """\

METRICS:
metric vss:
  kind = vss_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = L

metric cl:
  kind = cl_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = L/h

metric clz:
  kind = clz_matrix
  source = model
  observable = Cp
  variant = core
  unit = L/h

metric vz:
  kind = vz_terminal_matrix
  source = model
  observable = Cp
  variant = core
  unit = L

metric mrt:
  kind = mrt_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = h
"""


VCLZ_SMOKE_SPEC = """\
EXPERIMENT: TwoCompDepotVCLzMomentsSmoke
VERSION: 1.0

MODEL:
module: models.models_py.two_comp_depot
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
end = 48 h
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

REGIMEN ev:
  bolus(time=0 h, cmt=Adep, amt=100 mg, tag=ev)

STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv
    arm EV:
      regimen = ev

EXECUTION:
mode = simulation
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true

DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [cohort, arm, regimen]
  sample_times = [0, 1, 2, 4, 8, 12, 24, 48]
  interp = linear
  tol = 1e-9
  variables:
    Cp = output:Cp unit=mg/L label="Central concentration"

METRICS:
metric clz_terminal:
  kind = clz_matrix
  source = model
  observable = Cp
  variant = extended
  unit = L/h

metric vss_iv:
  kind = vss_matrix
  source = model
  input = u_c
  observable = Cp
  variant = extended
  unit = L

metric vclz_ev:
  kind = vclz_moments
  source = dataset observations
  iv_dataset = observations
  iv_variable = Cp
  iv_filter_arm = IV
  ev_dataset = observations
  ev_variable = Cp
  ev_filter_arm = EV
  CLz_source = metric clz_terminal
  CLz_filter_arm = IV
  Vss_ref_source = metric vss_iv
  Vss_ref_filter_arm = IV
  vss_anchor_mode = diagnostic
  fallback_to_vss = false
  enforce_vz_ge_vss = false
  group_by = [cohort]
  unit = L
"""


MATRIX_ONLY_BASE_SPEC = """\
EXPERIMENT: MatrixOnlyMetrics
VERSION: 1.0

MODEL:
module: models.models_py.two_comp_depot
factory: make_model
variant: core

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h
    Vc = 10 L

EXECUTION:
mode = metrics_only
engine = lin
backend = serial
return_params = true
"""


def _spec_text(metrics: str = METRICS_BLOCK) -> str:
    return BASE_V0_3_SPEC + metrics


def _moment_spec_text(metrics: str = MOMENT_METRICS_BLOCK) -> str:
    return BASE_V0_3_SPEC + MOMENT_DATASET_BLOCK + metrics


def _core_spec_text(metrics: str = MATRIX_METRICS_BLOCK) -> str:
    return CORE_V0_3_SPEC + metrics


def _matrix_only_spec_text(metrics: str = MATRIX_METRICS_BLOCK) -> str:
    return MATRIX_ONLY_BASE_SPEC + metrics


def _messages(text: str) -> tuple[str, ...]:
    return tuple(
        issue.message for issue in validate_experiment_spec(parse_experiment_spec(text)).errors
    )


def _bound_messages(text: str) -> tuple[str, ...]:
    return tuple(
        issue.message
        for issue in validate_experiment_spec_model_bound(parse_experiment_spec(text)).errors
    )


def _metric_spec(kind: str, **options: object) -> LoweredMetricSpec:
    return LoweredMetricSpec(
        name=f"{kind}_cp",
        kind=kind,
        source_type="dataset",
        source_name="observations",
        options={"variable": "Cp", **options},
        group_by=("arm",),
        unit="unit",
    )


def _metric_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ID": [1, 1, 1, 1, 1, 1, 1],
            "TIME": [0.0, 1.0, 2.0, 0.0, 1.0, 2.0, 3.0],
            "VAR": ["Cp", "Cp", "Cp", "Cp", "Cp", "Cp", "Other"],
            "VALUE": [0.0, 2.0, 2.0, 1.0, float("nan"), 3.0, 100.0],
            "UNIT": ["mg/L"] * 7,
            "arm": ["IV", "IV", "IV", "EV", "EV", "EV", "EV"],
        }
    )


def _metric_artifacts(table: pd.DataFrame | None = None) -> dict[str, ExperimentDatasetArtifact]:
    return {
        "observations": ExperimentDatasetArtifact(
            name="observations",
            kind="long",
            tables={"data": _metric_table() if table is None else table},
            provenance={},
        )
    }


def _moment_metric_spec(kind: str, **options: object) -> LoweredMetricSpec:
    return LoweredMetricSpec(
        name=f"{kind}_cp",
        kind=kind,
        source_type="dataset",
        source_name="observations",
        options={
            "variable": "Cp",
            "dose_artifact": "doses",
            "route": "iv",
            "dose_interpretation": "administered",
            **options,
        },
        group_by=("arm", "regimen"),
        unit="moment_unit",
    )


def _moment_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "CASE_IDX": [0, 0, 0],
            "ID": ["IV", "IV", "IV"],
            "TIME": [0.0, 1.0, 2.0],
            "VAR": ["Cp", "Cp", "Cp"],
            "VALUE": [0.0, 2.0, 2.0],
            "UNIT": ["mg/L", "mg/L", "mg/L"],
            "arm": ["IV", "IV", "IV"],
            "regimen": ["iv", "iv", "iv"],
        }
    )


def _moment_dose_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ID": ["IV"],
            "TIME": [0.0],
            "EVID": [1],
            "CMT": ["Ac"],
            "AMT": [10.0],
            "RATE": [0.0],
            "DUR": [0.0],
            "II": [0.0],
            "ADDL": [0],
            "SS": [0],
            "TAG": ["iv"],
            "arm": ["IV"],
            "regimen": ["iv"],
            "AMT_UNIT": ["mg"],
        }
    )


def _moment_artifacts(
    table: pd.DataFrame | None = None,
    dose_table: pd.DataFrame | None = None,
) -> dict[str, ExperimentDatasetArtifact]:
    return {
        "observations": ExperimentDatasetArtifact(
            name="observations",
            kind="long",
            tables={"data": _moment_table() if table is None else table},
            provenance={},
        ),
        "doses": ExperimentDatasetArtifact(
            name="doses",
            kind="dose_events",
            tables={"dose_events": _moment_dose_table() if dose_table is None else dose_table},
            provenance={},
        ),
    }


def _vclz_metric_spec(**options: object) -> LoweredMetricSpec:
    return LoweredMetricSpec(
        name="vclz_ev",
        kind="vclz_moments",
        source_type="dataset",
        source_name="observations",
        options={
            "iv_dataset": "observations",
            "iv_variable": "Cp",
            "iv_filter_arm": "IV",
            "ev_dataset": "observations",
            "ev_variable": "Cp",
            "ev_filter_arm": "EV",
            "CLz_source": "metric clz_terminal",
            "CLz_filter_arm": "IV",
            "Vss_ref_source": "metric vss_iv",
            "Vss_ref_filter_arm": "IV",
            "vss_anchor_mode": "diagnostic",
            **options,
        },
        group_by=("cohort",),
        unit="L",
    )


def _vclz_table() -> pd.DataFrame:
    times = [0.0, 12.0, 24.0, 36.0, 48.0]
    iv = [10.0, 5.0, 2.5, 1.25, 0.625]
    ev = [4.0, 2.0, 1.0, 0.5, 0.25]
    rows = []
    for arm, regimen, values in (("IV", "iv", iv), ("EV", "ev", ev)):
        for time, value in zip(times, values, strict=True):
            rows.append(
                {
                    "CASE_IDX": 0 if arm == "IV" else 1,
                    "ID": arm,
                    "TIME": time,
                    "VAR": "Cp",
                    "VALUE": value,
                    "UNIT": "mg/L",
                    "cohort": "nominal",
                    "arm": arm,
                    "regimen": regimen,
                }
            )
    return pd.DataFrame.from_records(rows)


def _vclz_metric_artifacts(
    table: pd.DataFrame | None = None,
) -> dict[str, ExperimentDatasetArtifact]:
    return {
        "observations": ExperimentDatasetArtifact(
            name="observations",
            kind="long",
            tables={"data": _vclz_table() if table is None else table},
            provenance={},
        )
    }


def _dependency_artifact(name: str, kind: str, value: float, *, duplicate: bool = False):
    data = pd.DataFrame(
        {
            "CASE_IDX": [0, 2] if duplicate else [0],
            "cohort": ["nominal", "nominal"] if duplicate else ["nominal"],
            "arm": ["IV", "IV"] if duplicate else ["IV"],
            "regimen": ["iv", "iv"] if duplicate else ["iv"],
            "metric": [name, name] if duplicate else [name],
            "kind": [kind, kind] if duplicate else [kind],
            "value": [value, value] if duplicate else [value],
            "unit": ["unit", "unit"] if duplicate else ["unit"],
        }
    )
    return ExperimentMetricArtifact(name=name, kind=kind, data=data, metadata={})


def _vclz_dependencies(*, duplicate_clz: bool = False) -> dict[str, ExperimentMetricArtifact]:
    return {
        "clz_terminal": _dependency_artifact(
            "clz_terminal", "clz_matrix", 2.0, duplicate=duplicate_clz
        ),
        "vss_iv": _dependency_artifact("vss_iv", "vss_matrix", 8.0),
    }


def _lowered_core_matrix_spec():
    return lower_experiment_spec(parse_experiment_spec(_core_spec_text()))


def test_metric_ir_is_immutable_and_declarative() -> None:
    options = {"variable": "Cp", "columns": ["TIME", "VALUE"]}
    source = MetricSourceDecl(MetricSourceKind.DATASET, "observations")
    metric = MetricDecl(
        "auc_cp",
        MetricKind.AUC,
        source,
        options=options,
        group_by=["subject_id", "arm"],  # type: ignore[arg-type]
        unit="h*mg/L",
    )
    options["variable"] = "Other"
    options["columns"].append("ID")

    assert MetricKind.AUC.value == "auc"
    assert MetricKind.VCLZ_MOMENTS.value == "vclz_moments"
    assert MetricSourceKind.DATASET.value == "dataset"
    assert MetricSourceKind.MODEL.value == "model"
    assert isinstance(metric.options, MappingProxyType)
    assert metric.options["variable"] == "Cp"
    assert metric.options["columns"] == ("TIME", "VALUE")
    assert metric.group_by == ("subject_id", "arm")
    assert not any(callable(value) for value in metric.options.values())
    with pytest.raises(TypeError):
        metric.options["variable"] = "Other"  # type: ignore[index]
    with pytest.raises(FrozenInstanceError):
        metric.name = "other"  # type: ignore[misc]
    with pytest.raises(TypeError, match="callables"):
        MetricDecl("bad", MetricKind.AUC, source, options={"fn": lambda: 1})


def test_parse_metrics_block_preserves_declaration_order_and_fields() -> None:
    spec = parse_experiment_spec(_spec_text(), source_name="metrics.experimentspec")

    assert spec.version == "1.0"
    assert tuple(metric.name for metric in spec.metrics) == (
        "auc_cp",
        "cmax_cp",
        "tmax_cp",
        "vss_lti",
        "clz_terminal",
        "vclz_profile",
    )
    auc = spec.metrics[0]
    assert auc.kind is MetricKind.AUC
    assert auc.source == MetricSourceDecl(MetricSourceKind.DATASET, "observations")
    assert auc.options["variable"] == "Cp"
    assert auc.group_by == ("arm", "regimen")
    assert auc.unit == "h*mg/L"
    assert auc.label == "AUC Cp"
    assert auc.description == "Central concentration AUC"
    assert spec.metrics[3].source.source_type is MetricSourceKind.MODEL
    assert spec.metrics[5].options["iv_variable"] == "Cp"
    assert spec.metrics[5].options["CLz_source"] == "metric clz_terminal"


@pytest.mark.parametrize(
    ("metrics", "message"),
    [
        (
            "METRICS:\nmetric auc_cp:\n  kind = auc\n  source = dataset observations\n"
            "  variable = Cp\nmetric auc_cp:\n  kind = cmax\n  source = dataset observations\n"
            "  variable = Cp\n",
            "Duplicate metric name auc_cp",
        ),
        (
            "METRICS:\nmetric bad:\n  kind = auc\n  source = dataset observations extra\n"
            "  variable = Cp\n",
            "Metric source must",
        ),
        (
            "METRICS:\nmetric bad:\n  kind = auc\n  source = dataset observations\n"
            "  variable = lambda t: t\n",
            "callable-like",
        ),
    ],
)
def test_metric_parser_rejects_duplicate_malformed_or_callable_syntax(
    metrics: str, message: str
) -> None:
    with pytest.raises(ExperimentSpecParseError, match=message):
        parse_experiment_spec(BASE_V0_3_SPEC + "\n" + metrics)


def test_v1_0_accepts_population_constructs_plus_metrics() -> None:
    text = (
        _spec_text()
        + """\

COVARIATES:
WT:
  unit = kg
  required = true

POPULATION:
theta:
  CL_pop = 1.2 L/h

random_effects:
  eta_CL ~ Normal(mean = 0, sd = 0.2)

parameters:
  CL = CL_pop * (WT / 70 kg)^0.75 * exp(eta_CL)
"""
    )

    spec = parse_experiment_spec(text)
    report = validate_experiment_spec(spec)

    assert spec.version == "1.0"
    assert spec.covariates
    assert spec.metrics
    assert report.ok


def test_valid_metric_declarations_pass_static_validation() -> None:
    assert validate_experiment_spec(parse_experiment_spec(_spec_text())).ok


def test_valid_metric_declarations_pass_model_bound_validation() -> None:
    report = validate_experiment_spec_model_bound(parse_experiment_spec(_spec_text()))

    assert report.ok
    assert report.contract is not None
    assert report.contract.observable_names == ("Cp", "A_total")


def test_static_validation_rejects_unknown_kind_and_source_kind() -> None:
    spec = parse_experiment_spec(_spec_text(""))
    source = MetricSourceDecl(MetricSourceKind.DATASET, "observations")
    bad_kind = MetricDecl("bad_kind", "mystery", source, options={"variable": "Cp"})  # type: ignore[arg-type]
    bad_source = MetricDecl(
        "bad_source",
        MetricKind.AUC,
        MetricSourceDecl("table", "observations"),  # type: ignore[arg-type]
        options={"variable": "Cp"},
    )
    messages = tuple(
        issue.message
        for issue in validate_experiment_spec(replace(spec, metrics=(bad_kind, bad_source))).errors
    )

    assert any("Unsupported metric kind 'mystery'" in message for message in messages)
    assert any("unsupported source kind 'table'" in message for message in messages)


@pytest.mark.parametrize(
    ("replacement", "new_value", "expected"),
    [
        ("source = dataset observations", "source = dataset missing", "unknown dataset"),
        ("variable = Cp", "variable = MissingCp", "not a variable of dataset"),
        (
            "group_by = [arm, regimen]",
            "group_by = [arm, arm]",
            "Duplicate metric group_by column",
        ),
        ("metric auc_cp:", "metric __experiment_root__:", "reserved"),
        ("source = dataset observations", "source = dataset __experiment_root__", "reserved"),
        (
            "group_by = [arm, regimen]",
            "group_by = [arm, __experiment_root__]",
            "reserved",
        ),
    ],
)
def test_static_validation_rejects_invalid_dataset_metric_declarations(
    replacement: str, new_value: str, expected: str
) -> None:
    assert any(
        expected in message
        for message in _messages(_spec_text().replace(replacement, new_value, 1))
    )


def test_static_validation_rejects_bad_matrix_metric_variant() -> None:
    text = _spec_text().replace("variant = extended", "variant = central", 1)

    assert any("variant must be 'core' or 'extended'" in message for message in _messages(text))


@pytest.mark.parametrize(
    ("replacement", "new_value", "expected"),
    [
        (
            "source = dataset observations",
            "source = dataset missing",
            "references unknown dataset 'missing'",
        ),
        (
            "variable = Cp",
            "variable = MissingCp",
            "variable 'MissingCp' is not a variable of dataset",
        ),
        (
            "group_by = [arm, regimen]",
            "group_by = [arm, missing_col]",
            "group_by column 'missing_col'",
        ),
        ("time_col = TIME", "time_col = TAD", "time_col 'TAD'"),
        ("unit = h*mg/L", "unit = h*/mg", "unit 'h*/mg' is not parseable"),
    ],
)
def test_dataset_metric_model_bound_validation_rejects_bad_references(
    replacement: str, new_value: str, expected: str
) -> None:
    assert any(
        expected in message
        for message in _bound_messages(_spec_text().replace(replacement, new_value, 1))
    )


def test_dataset_metric_model_bound_validation_rejects_non_long_source() -> None:
    text = _spec_text().replace(
        """\
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [arm, regimen]
  variables:
    Cp = output:Cp unit=mg/L
""",
        """\
dataset observations:
  kind = dose_events
""",
    )

    assert any("long dataset" in message for message in _bound_messages(text))


@pytest.mark.parametrize(
    ("replacement", "new_value", "expected"),
    [
        ("observable = Cp", "observable = Cbad", "unknown observable 'Cbad'"),
        ("input = u_c", "input = u_bad", "unknown input 'u_bad'"),
        ("variant = extended", "variant = core", "requests model variant 'core'"),
        ("source = model", "source = dataset observations", "requires source = model"),
    ],
)
def test_model_matrix_metric_bound_validation_rejects_bad_references(
    replacement: str, new_value: str, expected: str
) -> None:
    assert any(
        expected in message
        for message in _bound_messages(_spec_text().replace(replacement, new_value, 1))
    )


def test_model_matrix_metric_bound_validation_accepts_extended_depot_input() -> None:
    text = _spec_text().replace("input = u_c", "input = u_dep", 1)

    assert validate_experiment_spec_model_bound(parse_experiment_spec(text)).ok


@pytest.mark.parametrize(
    ("kind", "values", "method"),
    [
        ("auc", [3.0, 4.0], "trapezoid_observed_values"),
        ("aumc", [4.0, 6.0], "trapezoid_observed_time_weighted_values"),
        ("cmax", [2.0, 3.0], "maximum_sampled_value"),
        ("tmax", [1.0, 2.0], "earliest_time_of_maximum_sampled_value"),
        ("clast", [2.0, 3.0], "last_finite_value_in_time_order"),
    ],
)
def test_dataset_profile_metric_computation_from_in_memory_dataframe(
    kind: str, values: list[float], method: str
) -> None:
    # These inputs have no recorded model or solver provenance.
    metric = _metric_spec(kind)
    datasets = _metric_artifacts()
    artifact = build_experiment_metric_artifacts((metric,), datasets)[metric.name]
    expected = pd.DataFrame(
        {
            "arm": ["IV", "EV"],
            "metric": [metric.name] * 2,
            "kind": [kind] * 2,
            "value": values,
            "unit": ["unit"] * 2,
        }
    )
    pd.testing.assert_frame_equal(artifact.data, expected, check_exact=True)
    pd.testing.assert_frame_equal(
        build_experiment_metrics((metric,), datasets)[metric.name], expected, check_exact=True
    )

    metadata = artifact.metadata
    assert metadata["metric_name"] == metric.name
    assert metadata["metric_kind"] == kind
    assert metadata["source_type"] == "dataset"
    assert metadata["source_name"] == "observations"
    assert metadata["group_by"] == ("arm",)
    assert metadata["declared_input_options"] == {"variable": "Cp"}
    assert metadata["effective_options"] == {
        "variable": "Cp",
        "time_col": "TIME",
        "value_col": "VALUE",
        "id_col": "ID",
    }
    assert metadata["variable_column"] == "VAR"
    assert metadata["id_role"] == "required_column"
    assert metadata["unit"] == "unit"
    assert metadata["unit_status"] == "declared"
    assert metadata["calculation_method"] == method
    assert metadata["observation_rules"] == (
        "select_variable",
        "retain_finite_numeric_time_value_pairs",
        "sort_by_time_ascending",
        "reject_duplicate_finite_times_within_group",
    )


def test_profile_metric_records_explicit_columns_and_uses_only_finite_selected_points() -> None:
    options = {"time_col": "clock", "value_col": "reading", "id_col": "subject"}
    metric = replace(_metric_spec("auc", **options), group_by=(), unit="h*ug/L")
    table = pd.DataFrame(
        {
            "clock": [2.0, 1.0, 0.0, 1.0, 5.0, "invalid", 7.0],
            "reading": [2.0, 4.0, 0.0, float("nan"), 100.0, 100.0, float("inf")],
            "subject": [1, 2, 3, 1, 1, 1, 1],
            "VAR": ["Cp", "Cp", "Cp", "Cp", "Other", "Cp", "Cp"],
            "UNIT": ["mg/L"] * 7,
        }
    )

    artifact = build_experiment_metric_artifacts((metric,), _metric_artifacts(table))[metric.name]

    # Across the selected points (0, 0), (1, 4), (2, 2), the areas are 2 + 3.
    # UNIT in the dataset does not cause conversion to the declared result unit.
    pd.testing.assert_frame_equal(
        artifact.data,
        pd.DataFrame(
            {"metric": ["auc_cp"], "kind": ["auc"], "value": [5.0], "unit": ["h*ug/L"]}
        ),
        check_exact=True,
    )
    assert artifact.metadata["declared_input_options"] == {"variable": "Cp", **options}
    assert artifact.metadata["effective_options"] == {"variable": "Cp", **options}
    assert artifact.metadata["group_by"] == ()
    assert artifact.metadata["id_role"] == "required_column"
    assert artifact.metadata["unit"] == "h*ug/L"
    assert artifact.metadata["unit_status"] == "declared"


def test_tmax_uses_earliest_time_when_cmax_ties() -> None:
    metric = replace(_metric_spec("tmax", time_col="TIME", value_col=" "), unit=None)
    artifact = build_experiment_metric_artifacts((metric,), _metric_artifacts())[metric.name]

    result = artifact.data
    assert result.loc[result["arm"] == "IV", "value"].iloc[0] == 1.0
    assert artifact.metadata["declared_input_options"] == {
        "variable": "Cp",
        "time_col": "TIME",
        "value_col": " ",
    }
    assert artifact.metadata["effective_options"] == {
        "variable": "Cp",
        "time_col": "TIME",
        "value_col": "VALUE",
        "id_col": "ID",
    }
    assert artifact.metadata["unit"] is None
    assert artifact.metadata["unit_status"] == "unknown"


@pytest.mark.parametrize("kind", ["auc", "aumc"])
def test_auc_and_aumc_require_two_finite_points(kind: str) -> None:
    table = pd.DataFrame(
        {
            "ID": [1],
            "TIME": [0.0],
            "VAR": ["Cp"],
            "VALUE": [1.0],
            "UNIT": ["mg/L"],
            "arm": ["IV"],
        }
    )

    with pytest.raises(ExperimentSpecMetricError) as error:
        build_experiment_metrics((_metric_spec(kind),), _metric_artifacts(table))
    assert str(error.value) == (
        f"Metric '{kind}_cp' kind '{kind}' requires at least two finite observations per group."
    )


def test_cmax_requires_a_finite_observation() -> None:
    table = _metric_table().assign(VALUE=float("inf"))
    with pytest.raises(ExperimentSpecMetricError) as error:
        build_experiment_metrics((_metric_spec("cmax"),), _metric_artifacts(table))
    assert str(error.value) == (
        "Metric 'cmax_cp' kind 'cmax' requires at least one finite observation per group."
    )


def test_grouped_profile_metric_with_no_matching_rows_records_no_calculation_method() -> None:
    metric = _metric_spec("cmax", variable="unobserved")
    artifact = build_experiment_metric_artifacts((metric,), _metric_artifacts())[metric.name]

    assert artifact.data.empty
    assert tuple(artifact.data.columns) == ("arm", "metric", "kind", "value", "unit")
    assert artifact.metadata["effective_options"]["variable"] == "unobserved"
    assert "calculation_method" not in artifact.metadata


def test_dataset_profile_metric_execution_rejects_duplicate_times() -> None:
    table = pd.DataFrame(
        {
            "ID": [1, 2],
            "TIME": [0.0, 0.0],
            "VAR": ["Cp", "Cp"],
            "VALUE": [1.0, 2.0],
            "UNIT": ["mg/L", "mg/L"],
            "arm": ["IV", "IV"],
        }
    )

    with pytest.raises(ExperimentSpecMetricError) as error:
        build_experiment_metrics((_metric_spec("clast"),), _metric_artifacts(table))
    assert str(error.value) == (
        "Metric 'clast_cp' kind 'clast' on dataset 'observations' variable 'Cp' "
        "has duplicate finite time 0.0 within one group."
    )


@pytest.mark.parametrize("column", ["VALUE", "ID", "arm"])
def test_dataset_profile_metric_execution_rejects_missing_columns(column: str) -> None:
    table = _metric_table().drop(columns=[column])

    with pytest.raises(ExperimentSpecMetricError) as error:
        build_experiment_metrics((_metric_spec("cmax"),), _metric_artifacts(table))
    assert str(error.value) == (
        "Metric 'cmax_cp' kind 'cmax' on dataset 'observations' "
        f"requires missing column(s): {column}."
    )


def test_matrix_metric_predicate_accepts_model_lti_metrics() -> None:
    lowered = _lowered_core_matrix_spec()

    assert all(is_executable_matrix_metric(metric) for metric in lowered.metric_specs)


def test_m1_matrix_mrt_delegates_with_independent_exponential_oracle(monkeypatch):
    import numpy as np
    from core.metrics import ltimetrics
    from core.scenarios.experiment_specs import metrics as adapter

    metric = _lowered_core_matrix_spec().metric_specs[-1]
    assert metric.kind == "mrt_matrix"
    calls = []
    original = ltimetrics.MRT_observable_matrix
    def spy(k, b, volume, **kwargs):
        calls.append((volume, kwargs))
        return original(k, b, volume, **kwargs)
    monkeypatch.setattr(ltimetrics, "MRT_observable_matrix", spy)
    # Noncentral channel gives Ac=(e^-t-e^-3t)/2: H1/H0=4/3.
    value = adapter._matrix_metric_value(
        metric, ltimetrics, K=np.array([[-2., 1.], [1., -2.]]), B=np.eye(2),
        central_idx=1, central_volume=10., input_index=2)
    assert value == pytest.approx(4/3, rel=1e-10, abs=1e-12)
    assert calls == [(10., {"central_idx": 1, "j": 2})]
    # Historical central exposure guard is retained before delegation.
    with pytest.raises(ExperimentSpecMetricError, match="impulse AUC"):
        adapter._matrix_metric_value(metric, ltimetrics, K=-np.eye(2),
            B=np.array([[1e-14], [0.]]), central_idx=1, central_volume=10., input_index=1)
    assert len(calls) == 1


def test_m1_nondynamic_mrt_remains_explicitly_unsupported():
    metric = _moment_metric_spec("mrt_moments")
    assert is_executable_moment_metric(metric)  # recognized, not silently enabled
    with pytest.raises(ExperimentSpecMetricError, match="not executable.*CL/Vss"):
        build_experiment_metric_artifacts((metric,), _moment_artifacts())


def test_m1_matrix_mrt_additive_provenance():
    result = run_experiment_spec(parse_experiment_spec(_matrix_only_spec_text()))
    info = result.metric_artifacts["mrt_iv"].metadata
    assert info["source_type"] == "model" and info["metric_kind"] == "mrt_matrix"
    assert info["estimand"] == "MRT_y,system"
    assert info["integration_method"] == "structural_impulse"
    assert info["actual_horizon"] == (0., float("inf"))
    assert info["input_correction"] is None
    assert info["observable"] == "Cp" and info["input_identity"] == "u_c"
    assert info["compatibility_path"] == "mrt_matrix:MRT_observable_matrix"


def test_matrix_lti_metric_adapter_computes_positive_values() -> None:
    from core.scenarios.runners import ResultCase
    from core.scenarios.sweeps import Case

    lowered = _lowered_core_matrix_spec()
    outcome = ResultCase(
        case=Case(overrides={}, meta={"cohort": "nominal", "arm": "IV", "regimen": "iv"}),
        result=SimpleNamespace(),
    )

    artifacts = build_experiment_metric_artifacts(
        lowered.metric_specs,
        {},
        lowered=lowered,
        outcomes=(outcome,),
    )

    assert tuple(artifacts) == ("vss_iv", "cl_iv", "clz_terminal", "vz_terminal", "mrt_iv")
    for artifact in artifacts.values():
        dataframe = artifact.data
        assert {"CASE_IDX", "arm", "regimen", "metric", "kind", "value", "unit"} <= set(
            dataframe.columns
        )
        assert dataframe["value"].iloc[0] > 0


def test_matrix_lti_metric_adapter_rejects_unknown_input() -> None:
    from core.scenarios.runners import ResultCase
    from core.scenarios.sweeps import Case

    lowered = _lowered_core_matrix_spec()
    metric = replace(
        lowered.metric_specs[0],
        options={**lowered.metric_specs[0].options, "input": "u_missing"},
    )
    outcome = ResultCase(case=Case(overrides={}, meta={}), result=SimpleNamespace())

    with pytest.raises(ExperimentSpecMetricError, match="unknown input 'u_missing'"):
        build_experiment_metric_artifacts((metric,), {}, lowered=lowered, outcomes=(outcome,))


def test_matrix_lti_metric_adapter_rejects_non_central_observable() -> None:
    from core.scenarios.runners import ResultCase
    from core.scenarios.sweeps import Case

    lowered = _lowered_core_matrix_spec()
    metric = replace(
        lowered.metric_specs[0],
        options={**lowered.metric_specs[0].options, "observable": "A_total"},
    )
    outcome = ResultCase(case=Case(overrides={}, meta={}), result=SimpleNamespace())

    with pytest.raises(ExperimentSpecMetricError, match="central concentration observable"):
        build_experiment_metric_artifacts((metric,), {}, lowered=lowered, outcomes=(outcome,))


def test_matrix_lti_metric_adapter_rejects_non_lti_context() -> None:
    from core.scenarios.runners import ResultCase
    from core.scenarios.sweeps import Case

    lowered = replace(_lowered_core_matrix_spec(), model=object())
    outcome = ResultCase(case=Case(overrides={}, meta={}), result=SimpleNamespace())

    with pytest.raises(ExperimentSpecMetricError, match="linear/LTI model with accessible K/B"):
        build_experiment_metric_artifacts(
            (lowered.metric_specs[0],),
            {},
            lowered=lowered,
            outcomes=(outcome,),
        )


def test_matrix_lti_metric_adapter_rejects_missing_matrices() -> None:
    from core.models_py.linmodels import LinModel
    from models.models_py.two_comp_depot import nominal_params
    from core.scenarios.runners import ResultCase
    from core.scenarios.sweeps import Case

    lowered = _lowered_core_matrix_spec()
    bad_model = LinModel(
        name="BadMatrices",
        params=nominal_params(),
        builder=lambda params: SimpleNamespace(K=None, B=None, meta={}),
        state_names=("Ac", "Ap"),
        input_names=("u_c",),
        output_names=("Cp",),
    )
    lowered = replace(lowered, model=bad_model)
    outcome = ResultCase(case=Case(overrides={}, meta={}), result=SimpleNamespace())

    with pytest.raises(ExperimentSpecMetricError, match="linear/LTI model with accessible K/B"):
        build_experiment_metric_artifacts(
            (lowered.metric_specs[0],),
            {},
            lowered=lowered,
            outcomes=(outcome,),
        )


def test_materialize_experiment_cases_matches_simulation_case_order_and_is_immutable() -> None:
    lowered = _lowered_core_matrix_spec()
    base_meta = {"experimentspec_provenance": dict(lowered.provenance)}
    cases = materialize_experiment_cases(lowered, base_meta=base_meta)
    result = run_experiment_spec(parse_experiment_spec(_core_spec_text()))

    assert tuple(case.case_idx for case in cases) == (0,)
    assert tuple(case.case_idx for case in result.materialized_cases) == (0,)
    assert cases[0].meta["arm"] == result.outcomes[0].case.meta["arm"]
    assert (
        cases[0].meta["therapy_regimen_label"]
        == result.outcomes[0].case.meta["therapy_regimen_label"]
    )
    assert cases[0].meta["regimen"] == "iv"
    assert cases[0].meta["experimentspec_provenance"]["experiment_name"] == "MatrixMetricsCore"
    with pytest.raises(TypeError):
        cases[0].meta["arm"] = "OTHER"  # type: ignore[index]
    with pytest.raises(TypeError):
        cases[0].overrides["CL"] = 1.0  # type: ignore[index]


def test_parse_metrics_only_spec_allows_no_time_initial_or_regimens() -> None:
    spec = parse_experiment_spec(_matrix_only_spec_text())

    assert spec.execution.mode is ExecutionMode.METRICS_ONLY
    assert spec.time is None
    assert spec.initial is None
    assert spec.regimens == ()
    assert validate_experiment_spec(spec).ok
    assert validate_experiment_spec_model_bound(spec).ok


def test_metrics_only_without_metrics_is_rejected_at_parse_time() -> None:
    with pytest.raises(ExperimentSpecParseError, match="Missing required section\\(s\\): METRICS"):
        parse_experiment_spec(MATRIX_ONLY_BASE_SPEC)


def test_moment_metric_bound_validation_rejects_unknown_profile_dataset() -> None:
    text = _spec_text().replace(
        "metric vclz_profile:\n  kind = vclz_moments\n  source = dataset observations",
        "metric vclz_profile:\n  kind = vclz_moments\n  source = dataset missing_profiles",
    )

    assert any(
        "references unknown dataset 'missing_profiles'" in message
        for message in _bound_messages(text)
    )


@pytest.mark.parametrize(
    ("replacement", "new_value", "expected"),
    [
        (
            "iv_variable = Cp",
            "iv_variable = Cbad",
            "concentration variable 'Cbad'",
        ),
    ],
)
def test_moment_metric_bound_validation_rejects_bad_references(
    replacement: str, new_value: str, expected: str
) -> None:
    assert any(
        expected in message
        for message in _bound_messages(_spec_text().replace(replacement, new_value, 1))
    )


def test_moment_metric_bound_validation_accepts_declared_dose_artifact() -> None:
    assert validate_experiment_spec_model_bound(parse_experiment_spec(_moment_spec_text())).ok


def test_static_validation_rejects_executable_moment_metric_without_dose_artifact() -> None:
    text = _moment_spec_text().replace("  dose_artifact = doses\n", "", 1)

    assert any("requires dose_artifact" in message for message in _messages(text))


def test_static_validation_rejects_vss_moments_without_systemic_route_declaration() -> None:
    text = (
        _moment_spec_text()
        .replace("  route = iv\n", "", 2)
        .replace("  dose_interpretation = administered\n", "", 2)
    )

    assert any("requires route or dose_interpretation" in message for message in _messages(text))


def test_moment_metric_bound_validation_rejects_non_dose_artifact_for_executable_moments() -> None:
    text = _moment_spec_text().replace("dose_artifact = doses", "dose_artifact = observations", 1)

    assert any("expected dose_events" in message for message in _bound_messages(text))


def test_static_validation_rejects_vclz_without_clz_source() -> None:
    text = _spec_text().replace("  CLz_source = metric clz_terminal\n", "", 1)

    assert any("requires CLz_source" in message for message in _messages(text))


def test_static_validation_rejects_vclz_diagnostic_without_vss_ref_source() -> None:
    text = _spec_text().replace("  Vss_ref_source = metric vss_lti\n", "", 1)

    assert any("requires Vss_ref_source" in message for message in _messages(text))


def test_model_bound_validation_rejects_vclz_dependency_declared_late() -> None:
    text = (
        _spec_text().replace(
            """\
metric clz_terminal:
  kind = clz_matrix
  source = model
  observable = Cp
  variant = extended
  unit = L/h

metric vclz_profile:
""",
            """\
metric vclz_profile:
""",
        )
        + """\

metric clz_terminal:
  kind = clz_matrix
  source = model
  observable = Cp
  variant = extended
  unit = L/h
"""
    )

    assert any("declared earlier" in message for message in _bound_messages(text))


def test_model_bound_validation_rejects_vclz_incompatible_clz_source_kind() -> None:
    text = _spec_text().replace(
        "CLz_source = metric clz_terminal", "CLz_source = metric vss_lti", 1
    )

    assert any("expected one of clz_matrix" in message for message in _bound_messages(text))


@pytest.mark.parametrize("version", ["0.1", "0.1.1", "0.2", "0.3", "0.4"])
def test_metrics_section_rejects_historical_source_versions(version: str) -> None:
    text = _spec_text().replace("VERSION: 1.0", f"VERSION: {version}")

    with pytest.raises(ExperimentSpecParseError, match=r"Experiment version .*expected 1\.0"):
        parse_experiment_spec(text)


def test_lowering_preserves_metrics_as_inert_metadata() -> None:
    spec = parse_experiment_spec(_spec_text())
    original_options = spec.metrics[0].options
    lowered = lower_experiment_spec(spec)

    assert tuple(metric.name for metric in lowered.metric_specs) == (
        "auc_cp",
        "cmax_cp",
        "tmax_cp",
        "vss_lti",
        "clz_terminal",
        "vclz_profile",
    )
    assert lowered.metric_specs[0].kind == "auc"
    assert lowered.metric_specs[0].source_type == "dataset"
    assert lowered.metric_specs[0].source_name == "observations"
    assert lowered.metric_specs[0].options["variable"] == "Cp"
    assert spec.metrics[0].options is original_options
    assert lowered.provenance["metric_names"] == (
        "auc_cp",
        "cmax_cp",
        "tmax_cp",
        "vss_lti",
        "clz_terminal",
        "vclz_profile",
    )
    assert not any(hasattr(metric, "function") for metric in lowered.metric_specs)


def test_run_experiment_spec_executes_supported_dataset_profile_metrics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from core.scenarios import study_api

    original_run_study = study_api.run_study
    calls: list[str] = []

    def spy_run_study(*args, **kwargs):
        calls.append("run_study")
        return original_run_study(*args, **kwargs)

    monkeypatch.setattr(study_api, "run_study", spy_run_study)

    result = run_experiment_spec(parse_experiment_spec(_spec_text(EXECUTABLE_METRICS_BLOCK)))

    assert calls == ["run_study"]
    assert result.outcomes
    assert tuple(result.datasets) == ("observations",)
    assert tuple(result.metrics) == ("auc_cp", "aumc_cp", "cmax_cp", "tmax_cp", "clast_cp")
    auc = result.metrics["auc_cp"]
    assert tuple(auc.columns) == ("arm", "regimen", "metric", "kind", "value", "unit")
    assert auc["metric"].tolist() == ["auc_cp"]
    assert auc["kind"].tolist() == ["auc"]
    assert auc["unit"].tolist() == ["h*mg/L"]
    observations = result.datasets["observations"]
    cp = observations[observations["VAR"] == "Cp"].sort_values("TIME")
    expected_auc = sum(
        0.5 * (left.VALUE + right.VALUE) * (right.TIME - left.TIME)
        for left, right in zip(cp.itertuples(), cp.iloc[1:].itertuples(), strict=False)
    )
    assert auc["value"].iloc[0] == pytest.approx(expected_auc)
    assert result.metric_artifacts["auc_cp"].metadata["source_name"] == "observations"


def test_profile_source_reference_resolves_within_its_own_native_result() -> None:
    text = _spec_text(EXECUTABLE_METRICS_BLOCK)
    first_result = run_experiment_spec(text)
    second_result = run_experiment_spec(text.replace("amt=10 mg", "amt=20 mg"))
    tables = []
    values = []

    for result in (first_result, second_result):
        artifact = result.metric_artifacts["cmax_cp"]
        ref = artifact.metadata["source_reference"]
        assert ref == {
            "scope": "owning_result",
            "reference_kind": "nominal",
            "dataset_name": "observations",
            "table_key": "data",
        }
        profile = result.dataset_artifacts[ref["dataset_name"]].tables[ref["table_key"]]
        assert profile is result.datasets["observations"]
        value = artifact.data["value"].iloc[0]
        assert value == pytest.approx(profile.loc[profile["VAR"] == "Cp", "VALUE"].max())
        tables.append(profile)
        values.append(value)

    assert tables[0] is not tables[1]
    assert values[0] != pytest.approx(values[1])


def test_pure_cl_moments_uses_declared_single_dose_artifact() -> None:
    artifacts = build_experiment_metric_artifacts(
        (_moment_metric_spec("cl_moments"),),
        _moment_artifacts(),
    )
    table = artifacts["cl_moments_cp"].data

    assert is_executable_moment_metric(_moment_metric_spec("cl_moments"))
    assert tuple(table.columns) == (
        "CASE_IDX",
        "arm",
        "regimen",
        "metric",
        "kind",
        "value",
        "unit",
        "dose",
        "dose_unit",
        "dose_interpretation",
        "route",
        "profile_variable",
    )
    assert table["value"].iloc[0] == pytest.approx(10.0 / 3.0)
    assert table["dose"].iloc[0] == pytest.approx(10.0)
    assert table["dose_unit"].iloc[0] == "mg"
    assert table["dose_interpretation"].iloc[0] == "administered"


def test_pure_vss_moments_requires_and_uses_systemic_profile_declaration() -> None:
    artifacts = build_experiment_metric_artifacts(
        (_moment_metric_spec("vss_moments"),),
        _moment_artifacts(),
    )
    table = artifacts["vss_moments_cp"].data

    assert table["value"].iloc[0] == pytest.approx(110.0 / 27.0)
    assert table["route"].iloc[0] == "iv"


@pytest.mark.parametrize("kind", ["cl_moments", "vss_moments"])
def test_pure_moment_metrics_keep_terminal_zero_in_finite_window(kind: str) -> None:
    profile = _moment_table().assign(VALUE=[0.0, 2.0, 0.0])
    artifacts = _moment_artifacts(table=profile)
    metric = _moment_metric_spec(kind, tail=False)
    actual = build_experiment_metric_artifacts((metric,), artifacts)[metric.name].data
    # The observed triangle has area 2 and a centroid of 1.
    assert actual["value"].iloc[0] == pytest.approx(5.0)
    requested_tail = _moment_metric_spec(kind, tail=True)
    with pytest.raises(ExperimentSpecMetricError, match="terminal tail extrapolation is not supported"):
        build_experiment_metric_artifacts((requested_tail,), artifacts)


@pytest.mark.parametrize(
    ("metric", "artifacts", "expected"),
    [
        (
            _moment_metric_spec("cl_moments", dose_artifact="missing"),
            _moment_artifacts(),
            "dose_artifact 'missing'",
        ),
        (
            _moment_metric_spec("cl_moments"),
            _moment_artifacts(dose_table=_moment_dose_table().iloc[0:0]),
            "found no dose row",
        ),
        (
            _moment_metric_spec("cl_moments"),
            _moment_artifacts(dose_table=pd.concat([_moment_dose_table(), _moment_dose_table()])),
            "multiple-dose profiles are not supported",
        ),
        (
            _moment_metric_spec("vss_moments", route="ev"),
            _moment_artifacts(),
            "requires an unambiguous systemic/IV profile",
        ),
        (
            _moment_metric_spec("cl_moments"),
            _moment_artifacts(
                table=pd.concat([_moment_table(), _moment_table().iloc[[0]]], ignore_index=True)
            ),
            "duplicate finite time",
        ),
        (
            _moment_metric_spec("cl_moments"),
            _moment_artifacts(table=_moment_table().iloc[[0]]),
            "requires at least two finite observations",
        ),
    ],
)
def test_pure_moment_metrics_reject_unsupported_or_ambiguous_profiles(
    metric: LoweredMetricSpec,
    artifacts: dict[str, ExperimentDatasetArtifact],
    expected: str,
) -> None:
    with pytest.raises(ExperimentSpecMetricError, match=expected):
        build_experiment_metric_artifacts((metric,), artifacts)


def test_pure_vclz_moments_calls_core_moments_with_explicit_dependencies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from core.scenarios.experiment_specs.metrics import _build_moment_metric_artifact

    calls: list[dict[str, object]] = []

    def fake_vclz(t_iv, c_iv, t_ev, c_ev, **kwargs):
        calls.append(
            {
                "t_iv": tuple(t_iv),
                "c_iv": tuple(c_iv),
                "t_ev": tuple(t_ev),
                "c_ev": tuple(c_ev),
                "kwargs": kwargs,
            }
        )
        return 8.0, kwargs["CLz"], False, {"lambda_z_iv": 0.1, "lambda_z_ev": 0.1}

    moments = __import__("core.metrics.moments", fromlist=["VCLz_moments"])
    monkeypatch.setattr(moments, "VCLz_moments", fake_vclz)

    artifact = _build_moment_metric_artifact(
        _vclz_metric_spec(),
        _vclz_metric_artifacts(),
        _vclz_dependencies(),
    )
    table = artifact.data
    kwargs = calls[0]["kwargs"]

    assert table["value"].iloc[0] == pytest.approx(8.0)
    assert kwargs["CLz"] == pytest.approx(2.0)
    assert kwargs["Vss_ref"] == pytest.approx(8.0)
    assert kwargs["vss_anchor_mode"] == "diagnostic"
    assert kwargs["return_info"] is True


def test_pure_vclz_moments_computes_with_dependency_artifacts() -> None:
    from core.scenarios.experiment_specs.metrics import _build_moment_metric_artifact

    artifact = _build_moment_metric_artifact(
        _vclz_metric_spec(),
        _vclz_metric_artifacts(),
        _vclz_dependencies(),
    )
    table = artifact.data

    assert table["value"].iloc[0] == pytest.approx(2.0 / table["lambda_z_ev"].iloc[0])
    assert table["CLz"].iloc[0] == pytest.approx(2.0)
    assert table["CLz_source"].iloc[0] == "clz_terminal"
    assert table["Vss_ref"].iloc[0] == pytest.approx(8.0)
    assert table["Vss_ref_source"].iloc[0] == "vss_iv"
    assert table["vss_anchor_mode"].iloc[0] == "diagnostic"


@pytest.mark.parametrize(
    ("metric", "dependencies", "expected"),
    [
        (_vclz_metric_spec(CLz_source=""), _vclz_dependencies(), "requires CLz_source"),
        (
            _vclz_metric_spec(CLz_source="metric missing"),
            _vclz_dependencies(),
            "has not been computed",
        ),
        (
            _vclz_metric_spec(CLz_source="metric vss_iv"),
            _vclz_dependencies(),
            "expected one of",
        ),
        (
            _vclz_metric_spec(vss_anchor_mode="classify", Vss_ref_source="metric missing"),
            _vclz_dependencies(),
            "has not been computed",
        ),
        (
            _vclz_metric_spec(),
            _vclz_dependencies(duplicate_clz=True),
            "dependency results must be unique",
        ),
    ],
)
def test_pure_vclz_moments_rejects_bad_dependencies(
    metric: LoweredMetricSpec,
    dependencies: dict[str, ExperimentMetricArtifact],
    expected: str,
) -> None:
    from core.scenarios.experiment_specs.metrics import _build_moment_metric_artifact

    with pytest.raises(ExperimentSpecMetricError, match=expected):
        _build_moment_metric_artifact(metric, _vclz_metric_artifacts(), dependencies)


@pytest.mark.parametrize(
    ("table", "expected"),
    [
        (
            pd.concat([_vclz_table(), _vclz_table().iloc[[0]]], ignore_index=True),
            "duplicate finite time",
        ),
        (
            _vclz_table()[_vclz_table()["arm"] != "EV"],
            "EV profile filter matched no rows",
        ),
    ],
)
def test_pure_vclz_moments_rejects_bad_profile_pairing(
    table: pd.DataFrame,
    expected: str,
) -> None:
    from core.scenarios.experiment_specs.metrics import _build_moment_metric_artifact

    with pytest.raises(ExperimentSpecMetricError, match=expected):
        _build_moment_metric_artifact(
            _vclz_metric_spec(),
            _vclz_metric_artifacts(table=table),
            _vclz_dependencies(),
        )


def test_dataset_profile_metrics_example_executes() -> None:
    result = run_experiment_spec(
        _spec_text(EXECUTABLE_METRICS_BLOCK),
        source_name="dataset_profile_metrics_smoke.experimentspec",
    )

    assert tuple(result.datasets) == ("observations",)
    assert tuple(result.metrics) == ("auc_cp", "aumc_cp", "cmax_cp", "tmax_cp", "clast_cp")
    assert result.metrics["auc_cp"]["value"].iloc[0] > 0


def test_run_experiment_spec_executes_supported_moment_metrics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from core.scenarios import study_api

    original_run_study = study_api.run_study
    calls: list[str] = []

    def spy_run_study(*args, **kwargs):
        calls.append("run_study")
        return original_run_study(*args, **kwargs)

    monkeypatch.setattr(study_api, "run_study", spy_run_study)

    result = run_experiment_spec(parse_experiment_spec(_moment_spec_text()))

    assert calls == ["run_study"]
    assert result.outcomes
    assert tuple(result.dataset_artifacts) == ("observations", "doses")
    assert tuple(result.metrics) == ("cl_mom", "vss_mom")
    for name, dataframe in result.metrics.items():
        assert {
            "CASE_IDX",
            "arm",
            "regimen",
            "metric",
            "kind",
            "value",
            "unit",
            "dose",
            "dose_unit",
            "dose_interpretation",
            "route",
            "profile_variable",
        } <= set(dataframe.columns)
        assert dataframe["metric"].tolist() == [name]
        assert dataframe["value"].iloc[0] > 0
        assert dataframe["dose"].iloc[0] == pytest.approx(10.0)
        assert dataframe["profile_variable"].iloc[0] == "Cp"
    assert result.metric_artifacts["cl_mom"].metadata["dose_artifact"] == "doses"


def test_moment_metrics_example_executes() -> None:
    result = run_experiment_spec(
        _moment_spec_text(),
        source_name="moment_metrics_smoke.experimentspec",
    )

    assert tuple(result.metrics) == ("cl_mom", "vss_mom")
    assert all(dataframe["value"].iloc[0] > 0 for dataframe in result.metrics.values())


def test_vclz_moments_example_executes() -> None:
    result = run_experiment_spec(
        VCLZ_SMOKE_SPEC,
        source_name="vclz_moments_smoke.experimentspec",
    )

    assert result.outcomes
    assert tuple(result.metrics) == ("clz_terminal", "vss_iv", "vclz_ev")
    vclz = result.metrics["vclz_ev"]
    assert {
        "cohort",
        "metric",
        "kind",
        "value",
        "unit",
        "iv_dataset",
        "ev_dataset",
        "CLz",
        "CLz_source",
        "Vss_ref",
        "Vss_ref_source",
        "vss_anchor_mode",
        "flipflop",
    } <= set(vclz.columns)
    assert vclz["value"].iloc[0] > 0
    assert vclz["CLz_source"].iloc[0] == "clz_terminal"
    assert vclz["Vss_ref_source"].iloc[0] == "vss_iv"


def test_run_experiment_spec_executes_matrix_lti_metrics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from core.scenarios import study_api

    original_run_study = study_api.run_study
    calls: list[str] = []

    def spy_run_study(*args, **kwargs):
        calls.append("run_study")
        return original_run_study(*args, **kwargs)

    monkeypatch.setattr(study_api, "run_study", spy_run_study)

    result = run_experiment_spec(parse_experiment_spec(_core_spec_text()))

    assert calls == ["run_study"]
    assert result.outcomes
    assert tuple(result.metrics) == ("vss_iv", "cl_iv", "clz_terminal", "vz_terminal", "mrt_iv")
    for name, dataframe in result.metrics.items():
        assert {"CASE_IDX", "arm", "regimen", "metric", "kind", "value", "unit"} <= set(
            dataframe.columns
        )
        assert dataframe["metric"].tolist() == [name]
        assert dataframe["value"].iloc[0] > 0
    assert result.metric_artifacts["vss_iv"].metadata["source_type"] == "model"


def test_matrix_metrics_example_executes() -> None:
    result = run_experiment_spec(
        _core_spec_text(),
        source_name="matrix_metrics_smoke.experimentspec",
    )

    assert tuple(result.metrics) == ("vss_iv", "cl_iv", "clz_terminal", "vz_terminal", "mrt_iv")
    assert all(dataframe["value"].iloc[0] > 0 for dataframe in result.metrics.values())


def test_metrics_only_matrix_metrics_execute_without_run_study(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("metrics_only execution reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    result = run_experiment_spec(parse_experiment_spec(_matrix_only_spec_text()))

    assert result.outcomes == ()
    assert result.datasets == {}
    assert result.dataset_artifacts == {}
    assert result.materialized_cases
    assert result.provenance["execution_backend"] == "metrics_only"
    assert tuple(result.metrics) == ("vss_iv", "cl_iv", "clz_terminal", "vz_terminal", "mrt_iv")
    for dataframe in result.metrics.values():
        assert {"CASE_IDX", "cohort", "metric", "kind", "value", "unit"} <= set(dataframe.columns)
        assert dataframe["value"].iloc[0] > 0


def test_matrix_only_metrics_example_executes_without_profiles() -> None:
    result = run_experiment_spec(
        _matrix_only_spec_text(MATRIX_ONLY_SMOKE_METRICS_BLOCK),
        source_name="matrix_only_metrics_smoke.experimentspec",
    )

    assert result.outcomes == ()
    assert result.datasets == {}
    assert tuple(result.metrics) == ("vss", "cl", "clz", "vz", "mrt")
    assert all(dataframe["value"].iloc[0] > 0 for dataframe in result.metrics.values())


@pytest.mark.parametrize(
    "metrics",
    [
        """\

METRICS:
metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  unit = h*mg/L
""",
        """\

METRICS:
metric cl_mom:
  kind = cl_moments
  source = dataset observations
  variable = Cp
  dose_artifact = doses
  route = iv
  dose_interpretation = administered
  unit = L/h
""",
        """\

METRICS:
metric vclz_profile:
  kind = vclz_moments
  source = dataset observations
  concentration_variable = Cp
""",
        MATRIX_METRICS_BLOCK
        + """\

metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  unit = h*mg/L
""",
    ],
)
def test_metrics_only_rejects_dataset_moment_or_mixed_metrics(metrics: str) -> None:
    report = validate_experiment_spec(parse_experiment_spec(_matrix_only_spec_text(metrics)))

    assert any(
        "metrics_only execution requires source=model matrix/LTI metrics" in message
        for message in (issue.message for issue in report.errors)
    )


def test_run_experiment_spec_executes_mixed_dataset_and_matrix_metrics() -> None:
    mixed = (
        EXECUTABLE_METRICS_BLOCK.rstrip()
        + """\

metric vss_iv:
  kind = vss_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  unit = L
"""
    )

    result = run_experiment_spec(parse_experiment_spec(_core_spec_text(mixed)))

    assert "auc_cp" in result.metrics
    assert "vss_iv" in result.metrics
    assert result.metrics["auc_cp"]["value"].iloc[0] > 0
    assert result.metrics["vss_iv"]["value"].iloc[0] > 0


def test_run_experiment_spec_executes_mixed_dataset_matrix_and_moment_metrics() -> None:
    mixed = (
        MOMENT_METRICS_BLOCK.rstrip()
        + """\

metric auc_cp:
  kind = auc
  source = dataset observations
  variable = Cp
  group_by = [arm, regimen]
  unit = h*mg/L

metric vss_iv:
  kind = vss_matrix
  source = model
  input = u_c
  observable = Cp
  variant = extended
  unit = L
"""
    )

    result = run_experiment_spec(parse_experiment_spec(_moment_spec_text(mixed)))

    assert {"cl_mom", "vss_mom", "auc_cp", "vss_iv"} <= set(result.metrics)
    assert all(dataframe["value"].iloc[0] > 0 for dataframe in result.metrics.values())
    assert "source_reference" in result.metric_artifacts["auc_cp"].metadata
    for name in ("cl_mom", "vss_mom", "vss_iv"):
        assert "source_reference" not in result.metric_artifacts[name].metadata
        assert "effective_options" not in result.metric_artifacts[name].metadata


def test_matrix_metrics_are_case_specific_for_population_overrides() -> None:
    population_spec = """\
EXPERIMENT: MatrixMetricsPopulation
VERSION: 1.0

MODEL:
module: models.models_py.two_comp_depot
factory: make_model
variant: core

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

TIME:
start = 0 h
end = 8 h
dt = 2 h

INITIAL:
Ac = 0 mg
Ap = 0 mg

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

METRICS:
metric cl_iv:
  kind = cl_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  group_by = [subject_id]
  unit = L/h

metric vss_iv:
  kind = vss_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  group_by = [subject_id]
  unit = L
"""

    first = run_experiment_spec(parse_experiment_spec(population_spec))
    second = run_experiment_spec(parse_experiment_spec(population_spec))
    cl = first.metrics["cl_iv"]
    vss = first.metrics["vss_iv"]

    assert set(cl["subject_id"]) == {1, 2, 3, 4, 5}
    assert cl["value"].nunique() > 1
    assert vss["value"].nunique() > 1
    pd.testing.assert_frame_equal(cl, second.metrics["cl_iv"])


def test_metrics_only_population_materializes_subject_specific_matrix_metrics() -> None:
    population_spec = """\
EXPERIMENT: MatrixOnlyPopulation
VERSION: 1.0

MODEL:
module: models.models_py.two_comp_depot
factory: make_model
variant: core

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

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
  overrides:
    Q = 2.5 L/h

EXECUTION:
mode = metrics_only
engine = lin
backend = serial
return_params = true

METRICS:
metric cl_iv:
  kind = cl_matrix
  source = model
  input = u_c
  observable = Cp
  variant = core
  group_by = [subject_id]
  unit = L/h
"""
    changed_seed = population_spec.replace("seed = 12345", "seed = 23456")

    first = run_experiment_spec(parse_experiment_spec(population_spec))
    second = run_experiment_spec(parse_experiment_spec(population_spec))
    third = run_experiment_spec(parse_experiment_spec(changed_seed))
    cl = first.metrics["cl_iv"]

    assert first.outcomes == ()
    assert set(cl["subject_id"]) == {1, 2, 3, 4, 5}
    assert cl["value"].nunique() > 1
    pd.testing.assert_frame_equal(cl, second.metrics["cl_iv"])
    assert not cl["value"].equals(third.metrics["cl_iv"]["value"])


@pytest.mark.parametrize(
    "metrics",
    [
        """\

METRICS:
metric vclz_profile:
  kind = vclz_moments
  source = dataset observations
  concentration_variable = Cp
""",
        """\

METRICS:
metric cl_mom:
  kind = cl_moments
  source = dataset observations
  variable = Cp
  dose_artifact = doses
  route = iv
  dose_interpretation = administered
  unit = L/h

metric vclz_profile:
  kind = vclz_moments
  source = dataset observations
  iv_dataset = observations
  iv_variable = Cp
  ev_dataset = observations
  ev_variable = Cp
  CLz_source = metric cl_mom
  vss_anchor_mode = off
  unit = L
""",
    ],
)
def test_run_experiment_spec_rejects_unsupported_metrics_before_backend_execution(
    metrics: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("metric-bearing spec reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    with pytest.raises((ExperimentSpecExecutionError, ExperimentSpecValidationError)):
        run_experiment_spec(parse_experiment_spec(_spec_text(metrics)))


def test_run_experiment_spec_rejects_unsupported_matrix_options_before_backend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("unsupported matrix metric reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)
    text = _core_spec_text(
        """\

METRICS:
metric vz_flipflop:
  kind = vz_terminal_matrix
  source = model
  observable = Cp
  variant = core
  ka = 0.8
  unit = L
"""
    )

    with pytest.raises(ExperimentSpecExecutionError, match="flip-flop"):
        run_experiment_spec(parse_experiment_spec(text))


def test_v1_0_without_metrics_still_executes_existing_backend() -> None:
    result = run_experiment_spec(parse_experiment_spec(BASE_V0_3_SPEC))

    assert result.outcomes
    assert result.lowered.metric_specs == ()
    assert result.metrics == {}

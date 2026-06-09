from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from types import MappingProxyType, SimpleNamespace

import pandas as pd
import pytest

from core.scenarios.experiment_specs import (
    ExperimentDatasetArtifact,
    ExperimentSpecExecutionError,
    ExperimentSpecMetricError,
    ExperimentSpecParseError,
    LoweredMetricSpec,
    MetricDecl,
    MetricKind,
    MetricSourceDecl,
    MetricSourceKind,
    build_experiment_metric_artifacts,
    build_experiment_metrics,
    is_executable_matrix_metric,
    lower_experiment_spec,
    parse_experiment_spec,
    run_experiment_spec,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)

pytestmark = pytest.mark.sandbox

EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "experiments"
    / "experiment_specs"
    / "tests"
    / "two_comp_depot_v0_3_dataset_metrics.experimentspec"
)
MATRIX_EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "experiments"
    / "experiment_specs"
    / "tests"
    / "two_comp_depot_v0_3_matrix_metrics.experimentspec"
)


BASE_V0_3_SPEC = """\
EXPERIMENT: MetricsPhaseOne
VERSION: 0.3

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
VERSION: 0.3

MODEL:
module: core.models_py.models.two_comp_depot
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

metric vclz_profile:
  kind = vclz_moments
  source = dataset observations
  concentration_variable = Cp
  iv_profile = IV
  ev_profile = DEPOT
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


def _spec_text(metrics: str = METRICS_BLOCK) -> str:
    return BASE_V0_3_SPEC + metrics


def _core_spec_text(metrics: str = MATRIX_METRICS_BLOCK) -> str:
    return CORE_V0_3_SPEC + metrics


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

    assert spec.version == "0.3"
    assert tuple(metric.name for metric in spec.metrics) == (
        "auc_cp",
        "cmax_cp",
        "tmax_cp",
        "vss_lti",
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
    assert spec.metrics[4].options["concentration_variable"] == "Cp"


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


def test_v0_3_accepts_population_constructs_plus_metrics() -> None:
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

    assert spec.version == "0.3"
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
    ("kind", "expected"),
    [
        ("auc", {"IV": 3.0, "EV": 4.0}),
        ("aumc", {"IV": 4.0, "EV": 6.0}),
        ("cmax", {"IV": 2.0, "EV": 3.0}),
        ("tmax", {"IV": 1.0, "EV": 2.0}),
        ("clast", {"IV": 2.0, "EV": 3.0}),
    ],
)
def test_dataset_profile_metric_computation_from_in_memory_dataframe(
    kind: str, expected: dict[str, float]
) -> None:
    result = build_experiment_metrics((_metric_spec(kind),), _metric_artifacts())[f"{kind}_cp"]

    assert tuple(result.columns) == ("arm", "metric", "kind", "value", "unit")
    assert result.set_index("arm")["value"].to_dict() == expected
    assert result["unit"].unique().tolist() == ["unit"]


def test_tmax_uses_earliest_time_when_cmax_ties() -> None:
    metric = _metric_spec("tmax", time_col="TIME", value_col="VALUE", id_col="ID")
    result = build_experiment_metrics((metric,), _metric_artifacts())["tmax_cp"]

    assert result.loc[result["arm"] == "IV", "value"].iloc[0] == 1.0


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

    with pytest.raises(ExperimentSpecMetricError, match="at least two finite observations"):
        build_experiment_metrics((_metric_spec(kind),), _metric_artifacts(table))


def test_dataset_profile_metric_execution_rejects_duplicate_times() -> None:
    table = pd.DataFrame(
        {
            "ID": [1, 1],
            "TIME": [0.0, 0.0],
            "VAR": ["Cp", "Cp"],
            "VALUE": [1.0, 2.0],
            "UNIT": ["mg/L", "mg/L"],
            "arm": ["IV", "IV"],
        }
    )

    with pytest.raises(ExperimentSpecMetricError, match="duplicate finite time"):
        build_experiment_metrics((_metric_spec("clast"),), _metric_artifacts(table))


def test_dataset_profile_metric_execution_rejects_missing_columns() -> None:
    table = _metric_table().drop(columns=["VALUE"])

    with pytest.raises(ExperimentSpecMetricError, match="missing column"):
        build_experiment_metrics((_metric_spec("cmax"),), _metric_artifacts(table))


def test_matrix_metric_predicate_accepts_model_lti_metrics() -> None:
    lowered = _lowered_core_matrix_spec()

    assert all(is_executable_matrix_metric(metric) for metric in lowered.metric_specs)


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
    from core.models_py.models.two_comp_depot import nominal_params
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
            "concentration_variable = Cp",
            "concentration_variable = Cbad",
            "concentration variable 'Cbad'",
        ),
        (
            "ev_profile = DEPOT\n  unit = L",
            "ev_profile = DEPOT\n  dose_artifact = missing_doses\n  unit = L",
            "dose_artifact references unknown artifact 'missing_doses'",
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
    text = (
        _spec_text()
        .replace(
            """\
DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [arm, regimen]
  variables:
    Cp = output:Cp unit=mg/L
""",
            """\
DATASETS:
dataset observations:
  kind = long
  id_from_meta = arm
  meta_cols = [arm, regimen]
  variables:
    Cp = output:Cp unit=mg/L

dataset doses:
  kind = dose_events
""",
        )
        .replace(
            "ev_profile = DEPOT\n  unit = L",
            "ev_profile = DEPOT\n  dose_artifact = doses\n  unit = L",
        )
    )

    assert validate_experiment_spec_model_bound(parse_experiment_spec(text)).ok


@pytest.mark.parametrize("version", ["0.1", "0.1.1", "0.2"])
def test_metrics_section_is_version_gated_before_v0_3(version: str) -> None:
    text = _spec_text().replace("VERSION: 0.3", f"VERSION: {version}")

    with pytest.raises(ExperimentSpecParseError, match=rf"METRICS.*VERSION: 0\.3.*{version}"):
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


def test_dataset_profile_metrics_example_executes() -> None:
    assert EXAMPLE_PATH.is_file()

    result = run_experiment_spec(
        EXAMPLE_PATH.read_text(encoding="utf-8"), source_name=str(EXAMPLE_PATH)
    )

    assert tuple(result.datasets) == ("observations",)
    assert tuple(result.metrics) == ("auc_cp", "cmax_cp", "tmax_cp", "clast_cp")
    assert result.metrics["auc_cp"]["value"].iloc[0] > 0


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
    assert MATRIX_EXAMPLE_PATH.is_file()

    result = run_experiment_spec(
        MATRIX_EXAMPLE_PATH.read_text(encoding="utf-8"), source_name=str(MATRIX_EXAMPLE_PATH)
    )

    assert tuple(result.metrics) == ("vss_iv", "cl_iv", "clz_terminal", "vz_terminal", "mrt_iv")
    assert all(dataframe["value"].iloc[0] > 0 for dataframe in result.metrics.values())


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


def test_matrix_metrics_are_case_specific_for_population_overrides() -> None:
    population_spec = """\
EXPERIMENT: MatrixMetricsPopulation
VERSION: 0.3

MODEL:
module: core.models_py.models.two_comp_depot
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
        METRICS_BLOCK,
    ],
)
def test_run_experiment_spec_rejects_unsupported_metrics_before_backend_execution(
    metrics: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("metric-bearing spec reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    with pytest.raises(ExperimentSpecExecutionError, match="v0.3 phase 3B"):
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


def test_v0_3_without_metrics_still_executes_existing_backend() -> None:
    result = run_experiment_spec(parse_experiment_spec(BASE_V0_3_SPEC))

    assert result.outcomes
    assert result.lowered.metric_specs == ()
    assert result.metrics == {}

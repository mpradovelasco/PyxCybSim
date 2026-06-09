from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from types import MappingProxyType

import pytest

from core.scenarios.experiment_specs import (
    ExperimentSpecExecutionError,
    ExperimentSpecParseError,
    MetricDecl,
    MetricKind,
    MetricSourceDecl,
    MetricSourceKind,
    lower_experiment_spec,
    parse_experiment_spec,
    run_experiment_spec,
    validate_experiment_spec,
    validate_experiment_spec_model_bound,
)

pytestmark = pytest.mark.sandbox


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


def _spec_text(metrics: str = METRICS_BLOCK) -> str:
    return BASE_V0_3_SPEC + metrics


def _messages(text: str) -> tuple[str, ...]:
    return tuple(
        issue.message for issue in validate_experiment_spec(parse_experiment_spec(text)).errors
    )


def _bound_messages(text: str) -> tuple[str, ...]:
    return tuple(
        issue.message
        for issue in validate_experiment_spec_model_bound(parse_experiment_spec(text)).errors
    )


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


def test_run_experiment_spec_rejects_metrics_before_backend_execution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("metric-bearing spec reached run_study")

    monkeypatch.setattr("core.scenarios.study_api.run_study", forbidden)

    with pytest.raises(ExperimentSpecExecutionError, match="metric execution is not implemented"):
        run_experiment_spec(parse_experiment_spec(_spec_text()))


def test_v0_3_without_metrics_still_executes_existing_backend() -> None:
    result = run_experiment_spec(parse_experiment_spec(BASE_V0_3_SPEC))

    assert result.outcomes
    assert result.lowered.metric_specs == ()

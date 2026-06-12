from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import pytest

from core.scenarios.experiment_specs import (
    DatasetDecl,
    DatasetSourceKind,
    DatasetVariableDecl,
    DiagnosticSeverity,
    DoseEventDecl,
    DynamicInfusionDecl,
    DynamicInputDecl,
    DynamicInputKind,
    DynamicStateJumpDecl,
    ExperimentSpecDiagnostic,
    ExperimentSpecValidationError,
    InitialStateDecl,
    InputOptionsDecl,
    ModelRefDecl,
    OutputDecl,
    StudyDecl,
    TimeGridDecl,
    TimeGridKind,
    UnitContextDecl,
    ValidationReport,
    parse_experiment_spec,
    raise_for_invalid_experiment_spec,
    validate_experiment_spec,
)

pytestmark = pytest.mark.sandbox


VALID_SPEC_TEXT = """\
EXPERIMENT: StaticValidationExample
VERSION: 1.0

MODEL:
module: example.models.one_comp
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
concentration: mg/L

TIME:
start = 0 h
end = 24 h
dt = 0.25 h

INITIAL:
Ac = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=100 mg, tag=iv)

REGIMEN infusion:
  infusion(time=0 h, cmt=Ac, rate=10 mg/h, tinf=6 h, tag=inf)

STUDY:
cohort nominal:
  overrides:
    CL = 1.2 L/h

  grid dose:
    D = [30, 100, 300] mg

  arms:
    arm IV:
      regimen = iv
      scale tag iv by D

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true

OUTPUTS:
sample = simulation_grid

variables:
  Cp:
    source = observable
    unit = mg/L

DATASETS:
long:
  variables = [Cp]
  include_failed = false
  include_dose_events = true

META:
purpose = static_validation_smoke
"""


def _valid_spec():
    return parse_experiment_spec(VALID_SPEC_TEXT, source_name="valid.experimentspec")


def _messages(spec) -> tuple[str, ...]:
    return tuple(issue.message for issue in validate_experiment_spec(spec).errors)


def test_canonical_parsed_spec_validates_and_raise_helper_does_not_raise() -> None:
    spec = _valid_spec()

    report = validate_experiment_spec(spec)

    assert report.ok
    assert report.issues == ()
    raise_for_invalid_experiment_spec(spec)


def test_multiple_top_level_cohorts_are_valid_with_synthetic_root_lowering() -> None:
    spec = _valid_spec()
    nominal = spec.study.cohorts[0]
    alternate = replace(nominal, name="alternate")

    report = validate_experiment_spec(replace(spec, study=StudyDecl(cohorts=(nominal, alternate))))

    assert report.ok


def test_zero_top_level_cohorts_remains_invalid() -> None:
    report = validate_experiment_spec(replace(_valid_spec(), study=StudyDecl(cohorts=())))

    assert not report.ok
    assert any("At least one cohort is required" in issue.message for issue in report.errors)


def test_synthetic_root_name_is_reserved() -> None:
    spec = _valid_spec()
    reserved = replace(spec.study.cohorts[0], name="__experiment_root__")

    report = validate_experiment_spec(replace(spec, study=StudyDecl(cohorts=(reserved,))))

    assert not report.ok
    assert any(
        "__experiment_root__" in issue.message and "reserved" in issue.message
        for issue in report.errors
    )


def test_declarative_dataset_validation_rejects_invalid_fields() -> None:
    spec = _valid_spec()
    variable = DatasetVariableDecl("value", DatasetSourceKind.STATE, ("Ac",))
    datasets = (
        DatasetDecl(
            "observations",
            variables=(variable, variable),
            meta_cols=("arm", "arm"),
            tol=-1.0,
            interp="nearest",
        ),
        DatasetDecl("observations", variables=(variable,)),
    )

    messages = _messages(replace(spec, datasets=datasets))

    assert any("Duplicate dataset name" in message for message in messages)
    assert any("Duplicate dataset variable" in message for message in messages)
    assert any("metadata column" in message and "Duplicate" in message for message in messages)
    assert any("tol must be finite and non-negative" in message for message in messages)
    assert any("interp must be 'linear' or 'zoh'" in message for message in messages)


def test_dataset_validation_rejects_nonfinite_tolerance_and_sample_times() -> None:
    spec = _valid_spec()
    variable = DatasetVariableDecl("value", DatasetSourceKind.STATE, ("Ac",))
    invalid = DatasetDecl(
        "observations",
        variables=(variable,),
        tol=float("inf"),
        sample_times=(0.0, float("nan")),
    )

    messages = _messages(replace(spec, datasets=(invalid,)))

    assert any("tol must be finite and non-negative" in message for message in messages)
    assert any("sample_times must be finite" in message for message in messages)


def test_dataset_validation_rejects_reserved_names_and_bad_state_sum() -> None:
    spec = _valid_spec()
    invalid = DatasetDecl(
        "__experiment_root__",
        variables=(
            DatasetVariableDecl(
                "__experiment_root__",
                DatasetSourceKind.STATE_SUM,
                ("Ac",),
            ),
        ),
        meta_cols=("__experiment_root__",),
    )

    messages = _messages(replace(spec, datasets=(invalid,)))

    assert any("__experiment_root__" in message and "reserved" in message for message in messages)
    assert any("state_sum requires at least two" in message for message in messages)


def test_unsupported_version_is_rejected() -> None:
    assert any(
        "version '9.9' is not supported; expected 1.0" in message
        for message in _messages(replace(_valid_spec(), version="9.9"))
    )


def test_version_1_0_remains_valid_for_baseline_contract() -> None:
    report = validate_experiment_spec(_valid_spec())

    assert report.ok


@pytest.mark.parametrize("version", ("0.1", "0.1.1", "0.2", "0.3", "0.4", "9.9"))
def test_historical_source_versions_are_rejected_by_static_validator(version: str) -> None:
    assert any(
        f"version {version!r} is not supported; expected 1.0" in message
        for message in _messages(replace(_valid_spec(), version=version))
    )


def test_version_1_0_validates_full_implemented_contract() -> None:
    spec = parse_experiment_spec(
        """\
EXPERIMENT: V10FullContractValidation
VERSION: 1.0

MODEL:
module: core.models_py.models.simple_tmdd_hybrid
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

DYNAMIC_INPUT:
kind = infusion
events:
  infusion maintain:
    input = u_c
    start = 0 day
    duration = 0.5 day
    amount = 1 mg

DYNAMIC_STATE_JUMPS:
jump loading:
  target_state = Ac
  time = 0 day
  amount = 0 mg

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
  variables:
    Ac = state:Ac unit=mg

dataset dyn_events:
  kind = dynamic_events

dataset pknca:
  kind = pknca_tables
  observations = observations
  events = dyn_events
  conc_var = Ac

dataset nonmem:
  kind = nonmem_events
  observations = observations
  events = dyn_events
  obs_var = Ac
  target_cmt = {u_c: 1}

METRICS:
metric auc_ac:
  kind = auc
  source = dataset observations
  variable = Ac
  group_by = [arm]
  unit = day*mg

RESIDUAL_ERROR:
error ac_err:
  applies_to = dataset observations variable Ac
  kind = proportional
  sigma_prop = 0.10
  seed = 12345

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

SUMMARIES:
summary ac_summary:
  source = dataset observations
  variable = Ac
  group_by = [arm]
  statistics = [n, mean]

COVARIATES:
WT:
  unit = kg
  required = true

POPULATION:
sampling:
  n = 1
  seed = 12345

theta:
  CL_pop = 0.25 L/day

covariates:
  WT = 70 kg

parameters:
  CL = CL_pop * (WT / 70 kg)^0.75
"""
    )

    report = validate_experiment_spec(spec)

    assert report.ok


def test_version_1_0_keeps_noisy_metric_value_column_guard() -> None:
    spec = parse_experiment_spec(
        VALID_SPEC_TEXT.replace("VERSION: 1.0", "VERSION: 1.0")
        + """
METRICS:
metric auc_cp:
  kind = auc
  source = dataset long
  variable = Cp
  value_column = OBS_VALUE
"""
    )

    assert any("value_column" in item and "future noisy metric" in item for item in _messages(spec))


@pytest.mark.parametrize(
    ("field", "replacement_value", "message"),
    [
        ("model", ModelRefDecl("", "make_model"), "Model module must be non-empty"),
        ("units", UnitContextDecl("", "mg", "mg/h"), "Time unit must be non-empty"),
        (
            "initial",
            InitialStateDecl(),
            "At least one initial state assignment is required",
        ),
        (
            "input_options",
            InputOptionsDecl("magic"),
            "Unsupported bolus mode",
        ),
    ],
)
def test_empty_or_unsupported_top_level_declarations_are_rejected(
    field: str, replacement_value: object, message: str
) -> None:
    assert any(
        message in item for item in _messages(replace(_valid_spec(), **{field: replacement_value}))
    )


@pytest.mark.parametrize("dt", ["0 h", "-1 h"])
def test_nonpositive_dt_is_rejected(dt: str) -> None:
    spec = _valid_spec()
    invalid_time = replace(spec.time, dt=dt)

    assert any(
        "TIME dt must have a positive" in message
        for message in _messages(replace(spec, time=invalid_time))
    )


def test_bolus_requires_positive_amount() -> None:
    spec = _valid_spec()
    bolus = spec.regimens[0].events[0]

    missing = replace(bolus, amount=None)
    negative = replace(bolus, amount="-1 mg")

    assert any(
        "bolus event" in message and "required" in message
        for message in _messages(_with_event(spec, missing))
    )
    assert any(
        "bolus event" in message and "positive" in message
        for message in _messages(_with_event(spec, negative))
    )


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"rate": None}, "requires a rate"),
        ({"duration": None}, "requires a duration"),
        ({"rate": "0 mg/h"}, "rate in regimen 'infusion' must be positive"),
        ({"duration": "-1 h"}, "duration in regimen 'infusion' must be positive"),
    ],
)
def test_infusion_requires_positive_rate_and_duration(
    changes: dict[str, object], message: str
) -> None:
    spec = _valid_spec()
    infusion = replace(spec.regimens[1].events[0], **changes)
    invalid_regimen = replace(spec.regimens[1], events=(infusion,))
    invalid = replace(spec, regimens=(spec.regimens[0], invalid_regimen))

    assert any(message in item for item in _messages(invalid))


def test_unknown_arm_regimen_and_scale_variable_are_rejected() -> None:
    spec = _valid_spec()
    cohort = spec.study.cohorts[0]
    arm = replace(cohort.arms[0], regimen="missing", scales={"iv": "UNKNOWN"})
    invalid = replace(spec, study=StudyDecl((replace(cohort, arms=(arm,)),)))
    messages = _messages(invalid)

    assert any("references unknown regimen 'missing'" in message for message in messages)
    assert any("Scale variable 'UNKNOWN'" in message for message in messages)


@pytest.mark.parametrize(
    ("engine", "message"),
    [
        ("modelica", "reserved for future .experimentspec extensions"),
        ("nl", "not supported in .experimentspec V1.0"),
        ("split", "not supported in .experimentspec V1.0"),
    ],
)
def test_unsupported_engines_are_rejected(engine: str, message: str) -> None:
    spec = _valid_spec()
    execution = replace(spec.execution, engine=engine)  # type: ignore[arg-type]

    assert any(message in item for item in _messages(replace(spec, execution=execution)))


def test_dataset_reference_must_resolve_to_declared_output() -> None:
    spec = _valid_spec()
    dataset = replace(spec.datasets[0], variables=("Cp_wrong",))

    assert any(
        "references unknown output variable 'Cp_wrong'" in message
        for message in _messages(replace(spec, datasets=(dataset,)))
    )


def test_duplicate_and_empty_output_names_are_rejected() -> None:
    spec = _valid_spec()
    first = spec.outputs.variables[0]
    duplicate = replace(first, source_name="Cp_second")
    empty = replace(first, name="")
    outputs = OutputDecl(variables=(first, duplicate, empty))
    messages = _messages(replace(spec, outputs=outputs))

    assert any("Duplicate output variable name 'Cp'" in message for message in messages)
    assert any("Output variable name must be non-empty" in message for message in messages)


def test_validation_report_separates_severities() -> None:
    report = ValidationReport(
        (
            ExperimentSpecDiagnostic(DiagnosticSeverity.ERROR, "error"),
            ExperimentSpecDiagnostic(DiagnosticSeverity.WARNING, "warning"),
            ExperimentSpecDiagnostic(DiagnosticSeverity.INFO, "info"),
        )
    )

    assert tuple(issue.message for issue in report.errors) == ("error",)
    assert tuple(issue.message for issue in report.warnings) == ("warning",)
    assert tuple(issue.message for issue in report.infos) == ("info",)
    assert not report.ok


def test_dynamic_input_in_historical_version_reports_source_version() -> None:
    invalid = replace(
        _valid_spec(),
        version="0.4",
        dynamic_input=DynamicInputDecl(
            DynamicInputKind.CONSTANT,
            values={"u": "1.0 mg/h"},
        ),
    )

    assert any(
        "version '0.4' is not supported; expected 1.0" in message for message in _messages(invalid)
    )


def test_dynamic_input_static_rejects_nonfinite_values() -> None:
    invalid = replace(
        _valid_spec(),
        version="1.0",
        dynamic_input=DynamicInputDecl(
            DynamicInputKind.CONSTANT,
            values={"u": float("inf")},
        ),
    )

    assert any("finite number" in message for message in _messages(invalid))


def test_dynamic_input_static_rejects_nonincreasing_times() -> None:
    invalid = replace(
        _valid_spec(),
        version="1.0",
        dynamic_input=DynamicInputDecl(
            DynamicInputKind.PIECEWISE_CONSTANT,
            values={"u": ("0.0", "1.0", "0.0")},
            value_units={"u": "mg/h"},
            times=("0", "1", "1"),
            time_unit="h",
        ),
    )

    assert any("times must be strictly increasing" in message for message in _messages(invalid))


def test_dynamic_input_static_rejects_malformed_series_length() -> None:
    invalid = replace(
        _valid_spec(),
        version="1.0",
        dynamic_input=DynamicInputDecl(
            DynamicInputKind.PIECEWISE_CONSTANT,
            values={"u": ("0.0", "1.0")},
            value_units={"u": "mg/h"},
            times=("0", "1", "2"),
            time_unit="h",
        ),
    )

    assert any("same length as times" in message for message in _messages(invalid))


def test_dynamic_input_infusion_static_rejects_invalid_values() -> None:
    invalid = replace(
        _valid_spec(),
        version="1.0",
        dynamic_input=DynamicInputDecl(
            DynamicInputKind.INFUSION,
            infusions=(
                DynamicInfusionDecl(
                    name="dose1",
                    input="u_c",
                    start="0 h",
                    duration="0 h",
                    amount="-1 mg",
                ),
            ),
        ),
    )

    messages = _messages(invalid)

    assert any("duration must be positive" in message for message in messages)
    assert any("amount must be non-negative" in message for message in messages)


def test_dynamic_input_infusion_static_rejects_inconsistent_amount_and_rate() -> None:
    invalid = replace(
        _valid_spec(),
        version="1.0",
        dynamic_input=DynamicInputDecl(
            DynamicInputKind.INFUSION,
            infusions=(
                DynamicInfusionDecl(
                    name="dose1",
                    input="u_c",
                    start="0 h",
                    duration="0.25 h",
                    amount="10 mg",
                    rate="10 mg/h",
                ),
            ),
        ),
    )

    assert any("amount must equal rate * duration" in message for message in _messages(invalid))


def test_dynamic_input_infusion_static_rejects_callable_like_source() -> None:
    invalid = replace(
        _valid_spec(),
        version="1.0",
        dynamic_input=DynamicInputDecl(
            DynamicInputKind.INFUSION,
            infusions=(
                DynamicInfusionDecl(
                    name="dose1",
                    input="u_c",
                    start="lambda t: t",
                    duration="0.25 h",
                    amount="10 mg",
                ),
            ),
        ),
    )

    assert any(
        "unsupported free or callable input syntax" in message for message in _messages(invalid)
    )


def test_dynamic_state_jumps_in_historical_version_reports_source_version() -> None:
    invalid = replace(
        _valid_spec(),
        version="0.4",
        dynamic_state_jumps=(
            DynamicStateJumpDecl(
                name="loading",
                target_state="Ac",
                time="0 h",
                amount="1 mg",
            ),
        ),
    )

    assert any(
        "version '0.4' is not supported; expected 1.0" in message for message in _messages(invalid)
    )


def test_dynamic_state_jumps_static_rejects_nonfinite_time_and_amount() -> None:
    invalid = replace(
        _valid_spec(),
        version="1.0",
        dynamic_state_jumps=(
            DynamicStateJumpDecl(
                name="bad_time",
                target_state="Ac",
                time=float("inf"),
                amount="1 mg",
            ),
            DynamicStateJumpDecl(
                name="bad_amount",
                target_state="Ac",
                time="0 h",
                amount=float("nan"),
            ),
        ),
    )
    messages = _messages(invalid)

    assert any("time must be finite" in message for message in messages)
    assert any("amount must be finite" in message for message in messages)


def test_dynamic_state_jumps_static_rejects_negative_amount() -> None:
    invalid = replace(
        _valid_spec(),
        version="1.0",
        dynamic_state_jumps=(
            DynamicStateJumpDecl(
                name="negative",
                target_state="Ac",
                time="0 h",
                amount="-1 mg",
            ),
        ),
    )

    assert any("amount must be non-negative" in message for message in _messages(invalid))


def test_dynamic_state_jumps_static_rejects_callable_like_source() -> None:
    invalid = replace(
        _valid_spec(),
        version="1.0",
        dynamic_state_jumps=(
            DynamicStateJumpDecl(
                name="callable",
                target_state="Ac",
                time="lambda t: t",
                amount="1 mg",
            ),
        ),
    )

    assert any(
        "unsupported free or callable input syntax" in message for message in _messages(invalid)
    )


def test_validation_error_carries_all_diagnostics() -> None:
    spec = replace(_valid_spec(), version="9.9", initial=InitialStateDecl())

    with pytest.raises(ExperimentSpecValidationError) as exc_info:
        raise_for_invalid_experiment_spec(spec)

    assert len(exc_info.value.diagnostics) >= 2
    assert exc_info.value.diagnostic is exc_info.value.diagnostics[0]
    assert exc_info.value.diagnostic.span is not None
    assert exc_info.value.diagnostic.span.start.source_name == "valid.experimentspec"


def test_clear_invalid_repetition_and_explicit_time_values_are_rejected() -> None:
    spec = _valid_spec()
    event = replace(spec.regimens[0].events[0], addl=-1, ii="0 h", ss=2)
    invalid_time = TimeGridDecl(TimeGridKind.VALUES, values=("0", "2", "1"), unit="h")
    invalid = replace(_with_event(spec, event), time=invalid_time)
    messages = _messages(invalid)

    assert any("addl must be an integer" in message for message in messages)
    assert any("ii must be positive" in message for message in messages)
    assert any("ss must be boolean-compatible" in message for message in messages)
    assert any("monotonically non-decreasing" in message for message in messages)


def test_invalid_source_formats_and_metadata_are_rejected() -> None:
    spec = _valid_spec()
    invalid = replace(
        spec,
        model=ModelRefDecl("bad module", "bad-factory"),
        meta={"": "lambda t: 0", "nested": {"not": "scalar"}},
    )
    messages = _messages(invalid)

    assert any("not a valid dotted Python module path" in message for message in messages)
    assert any("not a valid identifier" in message for message in messages)
    assert any("metadata key must be non-empty" in message for message in messages)
    assert any("must be a simple scalar value" in message for message in messages)
    assert any("unsupported free or callable input syntax" in message for message in messages)


def test_validator_rejects_non_experiment_spec_input() -> None:
    report = validate_experiment_spec(object())  # type: ignore[arg-type]

    assert not report.ok
    assert report.errors[0].message == "Expected an ExperimentSpec instance."


def test_validator_imports_remain_lightweight() -> None:
    package_dir = Path(__file__).parents[1] / "core" / "scenarios" / "experiment_specs"
    imported_modules: set[str] = set()
    forbidden_prefixes = (
        "core.models_py",
        "core.metrics",
        "core.scenarios.datasets",
        "core.scenarios.engines",
        "core.scenarios.input_compiler",
        "core.scenarios.runners",
        "core.scenarios.study_api",
        "core.scenarios.study_compile",
    )

    for path in package_dir.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                imported_modules.add(node.module)

    assert not any(
        module.startswith(prefix) for module in imported_modules for prefix in forbidden_prefixes
    )


def _valid_spec_with_residual(block: str):
    text = VALID_SPEC_TEXT.replace("VERSION: 1.0", "VERSION: 1.0") + f"\nRESIDUAL_ERROR:\n{block}"
    return parse_experiment_spec(text)


@pytest.mark.parametrize(
    ("kind", "fields", "message"),
    (
        ("additive", "", "requires sigma_add"),
        ("proportional", "", "requires sigma_prop"),
        ("combined", "  sigma_add = 0.05 mg/L\n", "requires sigma_prop"),
        ("lognormal", "", "requires sigma_log"),
    ),
)
def test_residual_error_static_validation_requires_kind_sigma(
    kind: str, fields: str, message: str
) -> None:
    spec = _valid_spec_with_residual(
        f"""error cp_err:
  applies_to = dataset long variable Cp
  kind = {kind}
{fields}"""
    )

    assert any(message in item for item in _messages(spec))


@pytest.mark.parametrize("field", ("sigma_add", "sigma_prop", "sigma_log"))
def test_residual_error_static_validation_rejects_negative_sigma(field: str) -> None:
    kind = {"sigma_add": "additive", "sigma_prop": "proportional", "sigma_log": "lognormal"}[field]
    spec = _valid_spec_with_residual(
        f"""error cp_err:
  applies_to = dataset long variable Cp
  kind = {kind}
  {field} = -0.1
"""
    )

    assert any("must be non-negative" in item for item in _messages(spec))


def test_residual_error_static_validation_rejects_non_finite_sigma() -> None:
    spec = _valid_spec_with_residual(
        """error cp_err:
  applies_to = dataset long variable Cp
  kind = proportional
  sigma_prop = nan
"""
    )

    assert any("sigma_prop must be finite" in item for item in _messages(spec))


def test_residual_error_static_validation_rejects_non_integer_seed() -> None:
    spec = _valid_spec_with_residual(
        """error cp_err:
  applies_to = dataset long variable Cp
  kind = proportional
  sigma_prop = 0.10
  seed = 12.5
"""
    )

    assert any("seed must be a finite integer" in item for item in _messages(spec))


def test_residual_error_static_validation_rejects_unsupported_kind() -> None:
    spec = _valid_spec_with_residual(
        """error cp_err:
  applies_to = dataset long variable Cp
  kind = proportional
  sigma_prop = 0.10
"""
    )
    invalid = replace(spec, residual_errors=(replace(spec.residual_errors[0], kind="weird"),))

    assert any("unsupported kind" in item for item in _messages(invalid))


def test_residual_error_none_rejects_sigma_fields() -> None:
    spec = _valid_spec_with_residual(
        """error cp_err:
  applies_to = dataset long variable Cp
  kind = none
  sigma_prop = 0.10
"""
    )

    assert any("kind 'none' does not accept sigma" in item for item in _messages(spec))


def test_metric_value_column_is_reserved_for_future_noisy_metrics() -> None:
    spec = parse_experiment_spec(
        VALID_SPEC_TEXT.replace("VERSION: 1.0", "VERSION: 1.0")
        + """
METRICS:
metric auc_cp:
  kind = auc
  source = dataset long
  variable = Cp
  value_column = OBS_VALUE
"""
    )

    assert any("value_column" in item and "future noisy metric" in item for item in _messages(spec))


def _valid_spec_with_iov(occasion_block: str, iov_block: str):
    text = (
        VALID_SPEC_TEXT.replace("VERSION: 1.0", "VERSION: 1.0")
        + f"\nOCCASIONS:\n{occasion_block}\nIOV:\n{iov_block}"
    )
    return parse_experiment_spec(text)


def test_iov_static_validation_accepts_declared_occasion_and_effect() -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [0, 7) h
    occ2 = [7, 14) h
""",
        """effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 222
""",
    )

    assert not any("IOV" in item or "Occasion" in item for item in _messages(spec))


def test_iov_static_validation_rejects_interval_end_before_start() -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [7, 7) h
""",
        "",
    )

    assert any("end must be greater than start" in item for item in _messages(spec))


def test_iov_static_validation_rejects_overlapping_intervals() -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [0, 7) h
    occ2 = [6, 14) h
""",
        "",
    )

    assert any("overlap" in item for item in _messages(spec))


def test_iov_static_validation_rejects_non_finite_interval_times() -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [nan, 7) h
""",
        "",
    )

    assert any("must be finite" in item for item in _messages(spec))


def test_iov_static_validation_rejects_unknown_occasion_reference() -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [0, 7) h
""",
        """effect ka_iov:
  target = parameter ka
  occasion = missing
  distribution = Normal(0, 0.2)
  transform = lognormal
""",
    )

    assert any("references unknown occasion" in item for item in _messages(spec))


def test_iov_static_validation_rejects_negative_sigma() -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [0, 7) h
""",
        """effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, -0.2)
  transform = lognormal
""",
    )

    assert any("sigma must be non-negative" in item for item in _messages(spec))


@pytest.mark.parametrize("distribution", ("Normal(nan, 0.2)", "Normal(0, inf)"))
def test_iov_static_validation_rejects_non_finite_distribution_values(
    distribution: str,
) -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [0, 7) h
""",
        f"""effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = {distribution}
  transform = lognormal
""",
    )

    assert any("must be finite" in item for item in _messages(spec))


def test_iov_static_validation_rejects_non_integer_seed() -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [0, 7) h
""",
        """effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
  seed = 12.5
""",
    )

    assert any("seed must be a finite integer" in item for item in _messages(spec))


def test_iov_static_validation_rejects_unsupported_distribution() -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [0, 7) h
""",
        """effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
""",
    )
    effect = spec.iov_effects[0]
    invalid_effect = replace(effect, distribution=replace(effect.distribution, kind="LogNormal"))
    invalid = replace(spec, iov_effects=(invalid_effect,))

    assert any("distribution must be Normal" in item for item in _messages(invalid))


def test_iov_static_validation_rejects_unsupported_transform() -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [0, 7) h
""",
        """effect ka_iov:
  target = parameter ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
""",
    )
    invalid = replace(spec, iov_effects=(replace(spec.iov_effects[0], transform="additive"),))

    assert any("transform must be 'lognormal'" in item for item in _messages(invalid))


@pytest.mark.parametrize(
    "target_kind", ("state", "input", "event", "residual", "metric", "initial", "dose")
)
def test_iov_static_validation_rejects_unsupported_target_kinds(target_kind: str) -> None:
    spec = _valid_spec_with_iov(
        """occasion period:
  intervals:
    occ1 = [0, 7) h
""",
        f"""effect ka_iov:
  target = {target_kind} ka
  occasion = period
  distribution = Normal(0, 0.2)
  transform = lognormal
""",
    )

    assert any("target kind" in item and "parameter" in item for item in _messages(spec))


def _valid_spec_with_summary(block: str):
    text = VALID_SPEC_TEXT.replace("VERSION: 1.0", "VERSION: 1.0") + f"\nSUMMARIES:\n{block}"
    return parse_experiment_spec(text)


def test_summary_static_validation_accepts_dataset_and_metric_summaries() -> None:
    spec = _valid_spec_with_summary(
        """summary cp_summary:
  source = dataset long
  variable = Cp
  group_by = [TIME]
  statistics = [n, mean, sd, median, p05, p95]

summary auc_summary:
  source = metric auc_cp
  group_by = [arm]
  statistics = [n, mean]
"""
    )

    assert not any("Summary" in item for item in _messages(spec))


def test_summary_static_validation_rejects_dataset_summary_missing_variable() -> None:
    spec = _valid_spec_with_summary(
        """summary cp_summary:
  source = dataset long
  group_by = [TIME]
  statistics = [n]
"""
    )

    assert any("requires variable" in item for item in _messages(spec))


def test_summary_static_validation_rejects_metric_summary_with_variable() -> None:
    spec = _valid_spec_with_summary(
        """summary auc_summary:
  source = metric auc_cp
  variable = Cp
  group_by = [arm]
  statistics = [n]
"""
    )

    assert any("must not declare variable" in item for item in _messages(spec))


def test_summary_static_validation_rejects_metric_summary_with_value_column() -> None:
    spec = _valid_spec_with_summary(
        """summary auc_summary:
  source = metric auc_cp
  value_column = VALUE
  group_by = [arm]
  statistics = [n]
"""
    )

    assert any("must not declare value_column" in item for item in _messages(spec))


def test_summary_static_validation_rejects_invalid_dataset_value_column() -> None:
    spec = _valid_spec_with_summary(
        """summary cp_summary:
  source = dataset long
  variable = Cp
  value_column = EPS_ADD
  group_by = [TIME]
  statistics = [n]
"""
    )

    assert any("value_column" in item and "VALUE or OBS_VALUE" in item for item in _messages(spec))


def test_summary_static_validation_rejects_unsupported_source_kind() -> None:
    spec = _valid_spec_with_summary(
        """summary cp_summary:
  source = dataset long
  variable = Cp
  group_by = [TIME]
  statistics = [n]
"""
    )
    invalid = replace(spec, summaries=(replace(spec.summaries[0], source_kind="artifact"),))

    assert any("unsupported source kind" in item for item in _messages(invalid))


def test_summary_static_validation_rejects_callable_like_fields() -> None:
    spec = _valid_spec_with_summary(
        """summary cp_summary:
  source = dataset long
  variable = Cp
  group_by = [TIME]
  statistics = [n]
"""
    )
    invalid = replace(spec, summaries=(replace(spec.summaries[0], group_by=("lambda t",)),))

    assert any("unsupported free or callable input syntax" in item for item in _messages(invalid))


def _with_event(spec, event: DoseEventDecl):
    regimen = replace(spec.regimens[0], events=(event,))
    return replace(spec, regimens=(regimen, *spec.regimens[1:]))

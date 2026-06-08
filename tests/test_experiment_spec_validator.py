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
VERSION: 0.1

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
        "version '0.3' is not supported" in message
        for message in _messages(replace(_valid_spec(), version="0.3"))
    )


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
        ("modelica", "reserved for .experimentspec v0.5"),
        ("nl", "not supported in .experimentspec v0.1"),
        ("split", "not supported in .experimentspec v0.1"),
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


def test_validation_error_carries_all_diagnostics() -> None:
    spec = replace(_valid_spec(), version="0.3", initial=InitialStateDecl())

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


def _with_event(spec, event: DoseEventDecl):
    regimen = replace(spec.regimens[0], events=(event,))
    return replace(spec, regimens=(regimen, *spec.regimens[1:]))

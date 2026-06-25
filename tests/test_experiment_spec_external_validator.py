from dataclasses import replace

import pytest

from core.scenarios.experiment_specs import (
    ExperimentSpec,
    ExperimentSpecLoweringError,
    ExternalBackendKind,
    ExternalInputTrajectoryDecl,
    ExternalModelRefDecl,
    lower_experiment_spec,
    parse_experiment_spec,
    validate_experiment_spec,
)

pytestmark = pytest.mark.sandbox


VALID_EXTERNAL_FMU_SPEC = """\
EXPERIMENT: ExternalFMU
VERSION: 1.1

EXTERNAL_MODEL:
  backend = fmu
  model_id = ryu2022
  fmu_path = models/ryu2022.fmu

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 24
  number_of_intervals = 24
  time_unit = h

EXTERNAL_VARIABLES:
variable central:
  source = central.c
  alias = central_concentration
  role = observable
  required = true
  unit = mg/L
  unit_source = request

EXTERNAL_DOSE_SOURCES:
dose_source dosing:
  source = table
  table = dose_records
  id_column = ID
  time_column = TIME
  amount_column = AMT

EXTERNAL_EXPORTS:
export pk_tables:
  kind = pknca
  observation_variable = central_concentration
  concentration_column = CONC
  dose_source = dosing
"""


VALID_EXTERNAL_OM_V12_INPUT_SPEC = """\
EXPERIMENT: ExternalExpressionInput
VERSION: 1.2

EXTERNAL_MODEL:
  backend = openmodelica
  model_class = CombiTimeTableSmoke.TableSignal
  package_path = core/models_mo/wrappers/CombiTimeTableSmoke/package.mo

EXTERNAL_RUNTIME:
  start_time = 0 h
  stop_time = 24 h
  number_of_intervals = 24
  time_unit = h

EXTERNAL_VARIABLES:
variable y:
  source = y
  alias = y
  role = observable
  required = true

EXTERNAL_INPUT_TRAJECTORIES:
kind = expression
sample = simulation_grid
interpolation = piecewise_constant
extrapolation = hold
wrapper_spec_id = combitimetable_smoke.table_signal
unit = mg/h
values:
  u_in = 10 mg/h * (1 + 0.5 * sin(time / 1 h))
"""


def _messages(spec: ExperimentSpec) -> tuple[str, ...]:
    return tuple(issue.message for issue in validate_experiment_spec(spec).errors)


def _spec(text: str = VALID_EXTERNAL_FMU_SPEC) -> ExperimentSpec:
    return parse_experiment_spec(text)


def test_external_validation_accepts_minimal_fmu_without_real_backend() -> None:
    report = validate_experiment_spec(_spec())

    assert report.ok


def test_external_validation_accepts_version_1_2_without_input_trajectory() -> None:
    report = validate_experiment_spec(
        _spec(VALID_EXTERNAL_FMU_SPEC.replace("VERSION: 1.1", "VERSION: 1.2", 1))
    )

    assert report.ok


def test_external_validation_accepts_v1_2_expression_input_contract() -> None:
    report = validate_experiment_spec(_spec(VALID_EXTERNAL_OM_V12_INPUT_SPEC))

    assert report.ok


def test_external_validation_rejects_unknown_backend_without_importing_backend() -> None:
    spec = _spec()
    assert spec.external is not None
    bad_model = replace(spec.external.model, backend="bad-backend")  # type: ignore[arg-type]
    bad = replace(spec, external=replace(spec.external, model=bad_model))

    assert any("Unsupported external backend" in message for message in _messages(bad))


def test_external_validation_rejects_missing_fmu_path() -> None:
    spec = _spec()
    assert spec.external is not None
    bad_model = replace(spec.external.model, fmu_path=None)
    bad = replace(spec, external=replace(spec.external, model=bad_model))

    assert any("requires fmu_path" in message for message in _messages(bad))


def test_external_validation_rejects_empty_model_knowledge_id_after_ir_mutation() -> None:
    spec = _spec()
    assert spec.external is not None
    bad_model = replace(spec.external.model, model_knowledge_id="")
    bad = replace(spec, external=replace(spec.external, model=bad_model))

    assert any("model_knowledge_id must be non-empty" in message for message in _messages(bad))


def test_external_validation_rejects_missing_modelica_class() -> None:
    spec = _spec()
    assert spec.external is not None
    bad_model = ExternalModelRefDecl(
        backend=ExternalBackendKind.OPENMODELICA,
        package_path="CybSim/package.mo",
    )
    bad = replace(spec, external=replace(spec.external, model=bad_model))

    assert any("requires model_class" in message for message in _messages(bad))


def test_external_validation_rejects_missing_requested_variables() -> None:
    spec = _spec()
    assert spec.external is not None
    bad = replace(spec, external=replace(spec.external, variables=()))

    assert any("At least one EXTERNAL_VARIABLES" in message for message in _messages(bad))


def test_external_validation_rejects_duplicate_variable_aliases() -> None:
    text = VALID_EXTERNAL_FMU_SPEC.replace(
        "EXTERNAL_DOSE_SOURCES:",
        """variable peripheral:
  source = peripheral.c
  alias = central_concentration
  role = observable
  required = false
  unit_source = unknown

EXTERNAL_DOSE_SOURCES:""",
        1,
    )
    messages = _messages(_spec(text))

    assert any("Duplicate external variable alias" in message for message in messages)


def test_external_validation_rejects_invalid_unit_source() -> None:
    text = VALID_EXTERNAL_FMU_SPEC.replace("unit_source = request", "unit_source = guessed", 1)

    assert any("Unsupported unit_source" in message for message in _messages(_spec(text)))


def test_external_validation_rejects_bad_runtime_grid() -> None:
    text = VALID_EXTERNAL_FMU_SPEC.replace("stop_time = 24", "stop_time = -1", 1)

    assert any("stop_time must be greater" in message for message in _messages(_spec(text)))


def test_external_validation_rejects_unsupported_backend_input_trajectory_option() -> None:
    text = VALID_EXTERNAL_FMU_SPEC.replace(
        "  time_unit = h\n",
        "  time_unit = h\n  backend_options:\n    input_trajectory = profile.csv\n",
        1,
    )

    assert any("input_trajectory" in message for message in _messages(_spec(text)))


def test_external_validation_rejects_export_without_observation_mapping() -> None:
    text = VALID_EXTERNAL_FMU_SPEC.replace(
        "  observation_variable = central_concentration\n", "", 1
    )

    assert any("requires observation_variable" in message for message in _messages(_spec(text)))


def test_external_validation_rejects_nonmem_without_required_cmt() -> None:
    text = VALID_EXTERNAL_FMU_SPEC.replace("kind = pknca", "kind = nonmem", 1)
    text = text.replace("  concentration_column = CONC\n", "  require_cmt = true\n", 1)

    assert any("requires explicit cmt" in message for message in _messages(_spec(text)))


def test_external_validation_rejects_version_1_1_without_external_branch() -> None:
    spec = ExperimentSpec(name="NoExternal", version="1.1")

    assert any("reserved for explicit external" in message for message in _messages(spec))


def test_external_validation_rejects_version_1_2_without_external_branch() -> None:
    spec = ExperimentSpec(name="NoExternal", version="1.2")

    assert any("reserved for explicit external" in message for message in _messages(spec))


def test_external_validation_rejects_dimensional_trigonometric_argument() -> None:
    text = VALID_EXTERNAL_OM_V12_INPUT_SPEC.replace(
        "10 mg/h * (1 + 0.5 * sin(time / 1 h))",
        "10 mg/h * (1 + 0.5 * sin(time))",
        1,
    )

    assert any("dimensionless argument" in message for message in _messages(_spec(text)))


def test_external_validation_rejects_unknown_expression_symbol() -> None:
    text = VALID_EXTERNAL_OM_V12_INPUT_SPEC.replace(
        "10 mg/h * (1 + 0.5 * sin(time / 1 h))",
        "baseline + time",
        1,
    )

    assert any("unsupported symbol 'baseline'" in message for message in _messages(_spec(text)))


def test_external_validation_rejects_incompatible_source_unit() -> None:
    text = VALID_EXTERNAL_OM_V12_INPUT_SPEC.replace(
        "10 mg/h * (1 + 0.5 * sin(time / 1 h))",
        "10 kg",
        1,
    )

    assert any("not compatible with declared source unit" in message for message in _messages(_spec(text)))


def test_external_validation_rejects_unsupported_expression_function() -> None:
    text = VALID_EXTERNAL_OM_V12_INPUT_SPEC.replace(
        "10 mg/h * (1 + 0.5 * sin(time / 1 h))",
        "heaviside(time / 1 h)",
        1,
    )

    assert any("unsupported function(s): heaviside" in message for message in _messages(_spec(text)))


def test_external_validation_rejects_invalid_expression_function_arity() -> None:
    text = VALID_EXTERNAL_OM_V12_INPUT_SPEC.replace(
        "10 mg/h * (1 + 0.5 * sin(time / 1 h))",
        "clip(time / 1 h)",
        1,
    )

    assert any(
        "function 'clip' expects 3 argument(s); got 1" in message
        for message in _messages(_spec(text))
    )


def test_external_validation_rejects_invalid_inert_policy_after_ir_mutation() -> None:
    spec = _spec(VALID_EXTERNAL_OM_V12_INPUT_SPEC)
    assert spec.external is not None
    trajectory = spec.external.input_trajectories[0]
    assert isinstance(trajectory, ExternalInputTrajectoryDecl)
    bad = replace(
        spec,
        external=replace(
            spec.external,
            input_trajectories=(replace(trajectory, interpolation="linear"),),
        ),
    )

    assert any(
        "Unsupported external input trajectory interpolation" in message
        for message in _messages(bad)
    )


def test_external_spec_cannot_enter_internal_lowering_path() -> None:
    with pytest.raises(ExperimentSpecLoweringError, match="External .experimentspec"):
        lower_experiment_spec(_spec())

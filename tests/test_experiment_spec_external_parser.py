import pytest

from core.scenarios.experiment_specs import (
    ExperimentSpecParseError,
    ExternalBackendKind,
    parse_experiment_spec,
)

pytestmark = pytest.mark.sandbox


MINIMAL_FMU_SPEC = """\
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
  parameters:
    CL = 1.2
  start_values:
    depot = 0
  backend_options:
    solver = cvode

EXTERNAL_VARIABLES:
variable central:
  source = central.c
  alias = central_concentration
  role = observable
  required = true
  unit = mg/L
  unit_source = request
variable peripheral:
  source = peripheral.c
  alias = peripheral_concentration
  role = observable
  required = false
  unit = mg/L
  unit_source = request

EXTERNAL_DOSE_SOURCES:
dose_source dosing:
  source = table
  table = dose_records
  id_column = ID
  time_column = TIME
  amount_column = AMT
  cmt_column = CMT
  unit = mg

EXTERNAL_EXPORTS:
export pk_tables:
  kind = pknca
  observation_variable = central_concentration
  concentration_column = CONC
  dose_source = dosing
"""

MINIMAL_DIRECT_OM_V12_SPEC = """\
EXPERIMENT: ExternalExpressionInput
VERSION: 1.2

EXTERNAL_MODEL:
  backend = openmodelica
  model_class = CombiTimeTableSmoke.TableSignal
  model_knowledge_id = repo.combitimetable_smoke.table_signal
  package_path = core/models_mo/wrappers/CombiTimeTableSmoke/package.mo

EXTERNAL_RUNTIME:
  start_time = 0 s
  stop_time = 86400 s
  number_of_intervals = 200
  time_unit = s

EXTERNAL_VARIABLES:
variable y:
  source = y
  alias = table_signal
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
  u_in = 10 * (1 + 0.5 * sin(2*pi*time/86400))
"""


def test_parse_minimal_external_fmu_spec_preserves_declarations() -> None:
    spec = parse_experiment_spec(MINIMAL_FMU_SPEC, source_name="external_fmu.experimentspec")

    assert spec.version == "1.1"
    assert spec.model is None
    assert spec.external is not None
    assert spec.external.model.backend is ExternalBackendKind.FMU
    assert spec.external.model.fmu_path == "models/ryu2022.fmu"
    assert spec.external.runtime.start_time == "0"
    assert spec.external.runtime.stop_time == "24"
    assert spec.external.runtime.parameter_overrides["CL"] == "1.2"
    assert spec.external.runtime.start_value_overrides["depot"] == "0"
    assert spec.external.runtime.backend_options["solver"] == "cvode"
    assert [variable.name for variable in spec.external.variables] == ["central", "peripheral"]
    assert [variable.alias for variable in spec.external.variables] == [
        "central_concentration",
        "peripheral_concentration",
    ]
    assert spec.external.variables[0].unit == "mg/L"
    assert spec.external.variables[0].unit_source == "request"
    assert spec.external.variables[1].required is False
    assert spec.external.dose_sources[0].name == "dosing"
    assert spec.external.exports[0].kind == "pknca"
    assert spec.external.exports[0].observation_variable == "central_concentration"


def test_parse_minimal_external_direct_om_spec_accepts_backend_alias() -> None:
    text = """\
EXPERIMENT: ExternalOM
VERSION: 1.1

EXTERNAL_MODEL:
  backend = direct_om
  model_class = CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
  package_path = CybSim/package.mo
  library_paths = [CybSim, Modelica]

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 12
  number_of_intervals = 12
  query_variable_metadata = false

EXTERNAL_VARIABLES:
variable central:
  source = central.c[lvchems.MD]
  alias = central_concentration
  role = observable
  required = true
  unit = none
  unit_source = unknown
"""
    spec = parse_experiment_spec(text)

    assert spec.external is not None
    assert spec.external.model.backend is ExternalBackendKind.OPENMODELICA
    assert spec.external.model.model_class.endswith("biCmpPK")
    assert spec.external.model.package_path == "CybSim/package.mo"
    assert spec.external.model.library_paths == ("CybSim", "Modelica")
    assert spec.external.runtime.query_variable_metadata is False
    assert spec.external.variables[0].unit is None
    assert spec.external.variables[0].unit_source == "unknown"


def test_external_parser_rejects_malformed_variable_block() -> None:
    text = """\
EXPERIMENT: BadExternal
VERSION: 1.1

EXTERNAL_MODEL:
  backend = fmu
  fmu_path = model.fmu

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 1

EXTERNAL_VARIABLES:
central:
  source central.c
"""
    with pytest.raises(ExperimentSpecParseError, match="Expected key = value"):
        parse_experiment_spec(text)


def test_external_parser_rejects_unknown_external_model_key() -> None:
    text = MINIMAL_FMU_SPEC.replace("  model_id = ryu2022\n", "  unexpected = nope\n", 1)

    with pytest.raises(ExperimentSpecParseError, match="Unknown declaration"):
        parse_experiment_spec(text)


def test_external_parser_rejects_external_block_in_version_1_0() -> None:
    text = MINIMAL_FMU_SPEC.replace("VERSION: 1.1", "VERSION: 1.0")

    with pytest.raises(ExperimentSpecParseError, match="require VERSION: 1.1"):
        parse_experiment_spec(text)


def test_parse_external_v1_2_input_trajectory_preserves_inert_declaration() -> None:
    spec = parse_experiment_spec(MINIMAL_DIRECT_OM_V12_SPEC)

    assert spec.version == "1.2"
    assert spec.external is not None
    assert spec.external.model.backend is ExternalBackendKind.OPENMODELICA
    assert spec.external.model.model_knowledge_id == "repo.combitimetable_smoke.table_signal"
    assert len(spec.external.input_trajectories) == 1
    trajectory = spec.external.input_trajectories[0]
    assert trajectory.target == "u_in"
    assert trajectory.kind == "expression"
    assert trajectory.sample == "simulation_grid"
    assert trajectory.interpolation == "piecewise_constant"
    assert trajectory.extrapolation == "hold"
    assert trajectory.wrapper_spec_id == "combitimetable_smoke.table_signal"
    assert trajectory.source_unit == "mg/h"
    assert trajectory.expression.source == "10 * (1 + 0.5 * sin(2*pi*time/86400))"
    assert "time" in trajectory.expression.referenced_names
    assert "pi" in trajectory.expression.referenced_names
    assert "sin" not in trajectory.expression.referenced_names


def test_external_input_trajectories_require_version_1_2() -> None:
    text = MINIMAL_DIRECT_OM_V12_SPEC.replace("VERSION: 1.2", "VERSION: 1.1")

    with pytest.raises(ExperimentSpecParseError, match="requires VERSION: 1.2"):
        parse_experiment_spec(text)


@pytest.mark.parametrize("version", ["1.0", "1.2"])
def test_external_inputs_section_is_reserved(version: str) -> None:
    text = MINIMAL_DIRECT_OM_V12_SPEC.replace(
        "EXTERNAL_INPUT_TRAJECTORIES:", "EXTERNAL_INPUTS:", 1
    ).replace("VERSION: 1.2", f"VERSION: {version}", 1)

    with pytest.raises(ExperimentSpecParseError, match="EXTERNAL_INPUTS is reserved"):
        parse_experiment_spec(text)


def test_external_v1_2_rejects_internal_dynamic_input() -> None:
    text = (
        MINIMAL_DIRECT_OM_V12_SPEC
        + """
DYNAMIC_INPUT:
kind = constant
values:
  u = 1
"""
    )

    with pytest.raises(ExperimentSpecParseError, match="cannot mix internal section"):
        parse_experiment_spec(text)


@pytest.mark.parametrize(
    "source",
    [
        "lambda t: t",
        "ufun(time)",
        "callable(time)",
        "import os",
        "eval(time)",
        "exec(time)",
        "Modelica.Blocks.Sources.Step(height=1)",
        "raw_modelica(step(height=1))",
    ],
)
def test_external_input_trajectory_rejects_forbidden_expression_markers(
    source: str,
) -> None:
    text = MINIMAL_DIRECT_OM_V12_SPEC.replace(
        "10 * (1 + 0.5 * sin(2*pi*time/86400))", source
    )

    with pytest.raises(
        ExperimentSpecParseError,
        match="not supported|cannot contain",
    ):
        parse_experiment_spec(text)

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

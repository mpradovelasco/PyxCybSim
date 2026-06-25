from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

import pandas as pd
import pytest

from core.models_mo.external_adapter import (
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.models_mo.om_runtime import OMSimulationRequest
from core.scenarios.experiment_specs import (
    ExperimentSpecExternalExecutionError,
    ExperimentSpecLoweringError,
    LoweredExternalInputTrajectorySpec,
    lower_experiment_spec,
    parse_experiment_spec,
    prepare_external_experiment,
    run_experiment_spec,
    run_external_experiment_spec,
)

pytestmark = pytest.mark.sandbox


FMU_SPEC = """\
EXPERIMENT: ExternalFMU
VERSION: 1.1

EXTERNAL_MODEL:
  backend = fmu
  model_id = ryu2022
  fmu_path = models/ryu2022.fmu

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 2
  number_of_intervals = 2
  time_unit = h
  parameters:
    CL = 1.2
  start_values:
    depot = 0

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
  cmt_column = CMT
  unit = mg

EXTERNAL_EXPORTS:
export pk_tables:
  kind = pknca
  observation_variable = central_concentration
  concentration_column = CONC
  dose_source = dosing
"""


OM_SPEC = """\
EXPERIMENT: ExternalOM
VERSION: 1.1

EXTERNAL_MODEL:
  backend = direct_om
  model_id = bicmpk
  model_class = CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
  package_path = CybSim/package.mo

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 1
  number_of_intervals = 1
  query_variable_metadata = true

EXTERNAL_VARIABLES:
variable central:
  source = central.c[lvchems.MD]
  alias = central_concentration
  role = observable
  required = true
  unit = none
  unit_source = unknown
"""


OM_V12_INPUT_SPEC = """\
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


def _outcome(
    requested_outputs: Sequence[ExternalVariableRef],
    *,
    backend_name: str = "fake",
) -> ExternalSimulationOutcome:
    variables = tuple(requested_outputs)
    return ExternalSimulationOutcome(
        t=(0.0, 1.0, 2.0),
        values={variables[0].external_name: (1.0, 0.7, 0.3)},
        variables=variables,
        model=ExternalModelRef(name="fake-model", backend_family="external"),
        backend_name=backend_name,
        provenance={
            "case_metadata": {
                "ID": "S1",
                "case_id": "S1__case",
                "experimentspec": "ExternalFMU",
                "backend": backend_name,
                "model": "fake-model",
            }
        },
    )


def _dose_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ID": ["S1"],
            "TIME": [0.0],
            "AMT": [100.0],
            "CMT": [1],
            "case_id": ["S1__case"],
        }
    )


def test_prepare_external_experiment_lowers_single_run_descriptors() -> None:
    lowered = prepare_external_experiment(FMU_SPEC)

    assert lowered.model.backend.value == "fmu"
    assert lowered.model.fmu_path == "models/ryu2022.fmu"
    assert lowered.runtime.start_time == 0.0
    assert lowered.runtime.stop_time == 2.0
    assert lowered.runtime.output_interval == 1.0
    assert lowered.variables[0].source == "central.c"
    assert lowered.variables[0].output_name == "central_concentration"
    assert lowered.variables[0].unit_source == "request"
    assert lowered.exports[0].kind == "pknca"
    assert lowered.input_trajectories == ()
    assert lowered.model.model_knowledge == {}


def test_prepare_external_experiment_lowers_v1_2_input_trajectory_inertly() -> None:
    lowered = prepare_external_experiment(OM_V12_INPUT_SPEC)

    assert lowered.model.backend.value == "openmodelica"
    assert lowered.model.model_class == "CombiTimeTableSmoke.TableSignal"
    assert lowered.model.model_knowledge["resolution"] == "model_class_lookup"
    assert (
        lowered.model.model_knowledge["descriptor_id"]
        == "repo.combitimetable_smoke.table_signal"
    )
    assert lowered.model.model_knowledge["runtime_execution"] == (
        "not performed by model knowledge"
    )
    assert lowered.runtime.start_time == 0.0
    assert lowered.runtime.stop_time == 24.0
    assert lowered.runtime.output_interval == 1.0
    assert len(lowered.input_trajectories) == 1

    trajectory = lowered.input_trajectories[0]
    assert isinstance(trajectory, LoweredExternalInputTrajectorySpec)
    assert trajectory.target == "u_in"
    assert trajectory.expression_source == "10 mg/h * (1 + 0.5 * sin(time / 1 h))"
    assert "time" in trajectory.referenced_names
    assert trajectory.source_unit == "mg/h"
    assert trajectory.kind == "expression"
    assert trajectory.sample == "simulation_grid"
    assert trajectory.interpolation == "piecewise_constant"
    assert trajectory.extrapolation == "hold"
    assert trajectory.wrapper_spec_id == "combitimetable_smoke.table_signal"
    assert trajectory.binding["binding_policy"] == "table_first_wrapper_required"
    assert trajectory.binding["wrapper_spec_lookup"] == "resolved"
    assert trajectory.binding["declared_modelica_class"] == "CombiTimeTableSmoke.TableSignal"
    assert trajectory.binding["simulated_modelica_class"] == "CombiTimeTableSmoke.TableSignal"
    assert trajectory.binding["wrapper_class"] == "CombiTimeTableSmoke.TableSignal"
    assert trajectory.binding["file_parameter_name"] == "inputFileName"
    assert trajectory.binding["table_name_parameter_name"] == "inputTableName"
    assert trajectory.binding["table_name"] == "u_in"
    assert trajectory.binding["columns"] == (2,)
    assert trajectory.binding["table_materialized"] is False
    assert trajectory.binding["runtime_binding_prepared"] is False
    assert trajectory.binding["parameter_overrides_prepared"] is False
    assert trajectory.provenance["lowering_phase"] == "External Layer vNext Phase X4"
    assert trajectory.provenance["expression_evaluated"] is False
    assert trajectory.provenance["table_materialized"] is False
    assert lowered.provenance["external_input_trajectory_count"] == 1
    assert lowered.provenance["external_input_trajectories_lowered_only"] is True


def test_run_external_fmu_spec_uses_explicit_runner_and_preserves_variable_metadata() -> None:
    calls: dict[str, object] = {}

    def fake_runner(fmu_path: str, **kwargs):
        requested = tuple(kwargs["requested_outputs"])
        calls["fmu_path"] = fmu_path
        calls["kwargs"] = kwargs
        return _outcome(requested, backend_name="fake-fmu")

    result = run_external_experiment_spec(
        FMU_SPEC,
        fmu_runner=fake_runner,
        dose_tables={"dose_records": _dose_table()},
    )

    kwargs = calls["kwargs"]
    requested = tuple(kwargs["requested_outputs"])  # type: ignore[index]
    assert calls["fmu_path"] == "models/ryu2022.fmu"
    assert kwargs["start_time"] == 0.0  # type: ignore[index]
    assert kwargs["stop_time"] == 2.0  # type: ignore[index]
    assert kwargs["output_interval"] == 1.0  # type: ignore[index]
    assert requested[0].external_name == "central.c"
    assert requested[0].name == "central_concentration"
    assert requested[0].unit == "mg/L"
    assert requested[0].provenance["unit_source"] == "request"
    assert result.outcome is not None
    assert result.dataset_artifact is not None
    assert result.dataset_artifact.long_dataframe["VAR"].tolist() == [
        "central_concentration",
        "central_concentration",
        "central_concentration",
    ]
    assert "pk_tables" in result.export_artifacts
    assert result.export_artifacts["pk_tables"].metadata["table_only"] is True
    assert result.success


def test_run_external_exports_reject_duplicate_artifact_names_when_validation_is_disabled() -> None:
    spec = parse_experiment_spec(FMU_SPEC)
    assert spec.external is not None
    duplicate_external = replace(
        spec.external,
        exports=(spec.external.exports[0], spec.external.exports[0]),
    )
    duplicate_spec = replace(spec, external=duplicate_external)

    def fake_runner(fmu_path: str, **kwargs):
        return _outcome(tuple(kwargs["requested_outputs"]), backend_name="fake-fmu")

    with pytest.raises(ExperimentSpecExternalExecutionError, match="Duplicate external export artifact"):
        run_external_experiment_spec(
            duplicate_spec,
            validate=False,
            fmu_runner=fake_runner,
            dose_tables={"dose_records": _dose_table()},
        )


def test_run_external_exports_reject_ambiguous_dose_table_aliases() -> None:
    alternate_dose = _dose_table()
    alternate_dose.loc[0, "AMT"] = 200.0

    def fake_runner(fmu_path: str, **kwargs):
        return _outcome(tuple(kwargs["requested_outputs"]), backend_name="fake-fmu")

    with pytest.raises(ExperimentSpecExternalExecutionError, match="ambiguous dose table keys"):
        run_external_experiment_spec(
            FMU_SPEC,
            fmu_runner=fake_runner,
            dose_tables={
                "dosing": _dose_table(),
                "dose_records": alternate_dose,
            },
        )


def test_run_external_direct_om_spec_builds_single_om_request_without_real_backend() -> None:
    captured: dict[str, OMSimulationRequest] = {}

    def fake_om_runner(request: OMSimulationRequest):
        captured["request"] = request
        variable = request.variables[0]
        return _outcome(
            (
                ExternalVariableRef(
                    external_name=variable.name,
                    name=variable.output_name,
                    unit=variable.unit,
                    provenance={"unit_source": variable.unit_source},
                ),
            ),
            backend_name="fake-om",
        )

    result = run_external_experiment_spec(OM_SPEC, om_runner=fake_om_runner)

    request = captured["request"]
    assert request.model_class.endswith("biCmpPK")
    assert str(request.cybsim_package) == "CybSim\\package.mo"
    assert request.query_variable_metadata is True
    assert request.variables[0].name == "central.c[lvchems.MD]"
    assert request.variables[0].alias == "central_concentration"
    assert request.variables[0].unit is None
    assert request.variables[0].unit_source == "unknown"
    assert result.outcome is not None
    assert result.outcome.backend_name == "fake-om"


def test_run_external_expression_input_spec_requires_explicit_artifact_root() -> None:
    called = False

    def fake_om_runner(_request: OMSimulationRequest):
        nonlocal called
        called = True
        raise AssertionError("expression-input specs must not reach runtime without artifacts")

    with pytest.raises(ExperimentSpecExternalExecutionError, match="external_input_output_dir"):
        run_external_experiment_spec(OM_V12_INPUT_SPEC, om_runner=fake_om_runner)

    assert called is False


def test_run_external_expression_input_spec_materializes_binds_and_runs_fake_om(
    tmp_path,
) -> None:
    captured: dict[str, OMSimulationRequest] = {}

    def fake_om_runner(request: OMSimulationRequest):
        captured["request"] = request
        variable = request.variables[0]
        return _outcome(
            (
                ExternalVariableRef(
                    external_name=variable.name,
                    name=variable.output_name,
                    role=variable.role,
                    unit=variable.unit,
                    provenance={"unit_source": variable.unit_source},
                ),
            ),
            backend_name="fake-om",
        )

    result = run_external_experiment_spec(
        OM_V12_INPUT_SPEC,
        om_runner=fake_om_runner,
        external_input_output_dir=tmp_path,
    )

    request = captured["request"]
    assert request.model_class == "CombiTimeTableSmoke.TableSignal"
    assert request.parameter_overrides["inputTableName"] == "u_in"
    table_file = request.parameter_overrides["inputFileName"]
    assert table_file.endswith("ExternalExpressionInput_input_u_in.txt")
    assert (tmp_path / "tables" / "ExternalExpressionInput_input_u_in.txt").is_file()
    assert request.metadata["external_input_trajectories_bound"] is True
    assert request.metadata["modelica_wrapper"]["binding_kind"] == (
        "explicit_table_file_wrapper"
    )
    assert result.outcome is not None
    assert result.outcome.backend_name == "fake-om"
    assert result.provenance["external_input_trajectory_integration_phase"] == (
        "External Layer vNext Phase W6"
    )
    assert result.provenance["external_input_trajectory_parameter_overrides"][
        "inputTableName"
    ] == "u_in"
    assert result.provenance["generated_wrapper_auto_binding"] is False


def test_external_export_requires_explicit_dose_table_at_execution_time() -> None:
    def fake_runner(_fmu_path: str, **kwargs):
        return _outcome(tuple(kwargs["requested_outputs"]))

    with pytest.raises(ExperimentSpecExternalExecutionError, match="requires dose table"):
        run_external_experiment_spec(FMU_SPEC, fmu_runner=fake_runner)


def test_internal_lowering_and_execution_do_not_handle_external_specs() -> None:
    spec = parse_experiment_spec(FMU_SPEC)

    with pytest.raises(ExperimentSpecLoweringError, match="External .experimentspec"):
        lower_experiment_spec(spec)
    with pytest.raises(ExperimentSpecLoweringError, match="External .experimentspec"):
        run_experiment_spec(spec)

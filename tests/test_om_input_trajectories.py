from __future__ import annotations

from pathlib import Path

import pytest

from core.models_mo.external_adapter import (
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.models_mo.om_external_runner import (
    OMExternalBatchSpec,
    OMExternalCaseSpec,
    OMExternalExecutionPolicy,
    OMExternalRunnerError,
    om_external_case_to_request,
    run_om_external_batch,
    validate_om_external_parallel_safety,
)
from core.models_mo.om_input_trajectories import (
    OMInputTrajectory,
    OMInputTrajectoryError,
    build_om_input_trajectory_parameter_overrides,
    prepare_om_input_trajectory_files,
)
from core.models_mo.om_runtime import OMSimulationRequest, OMVariableRequest
from core.models_mo.om_wrapper_registry import (
    COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
    COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
    scalar_parameter_override_spec,
    unsupported_dynamic_target_spec,
)


pytestmark = pytest.mark.sandbox


def _trajectory(**kwargs) -> OMInputTrajectory:
    return OMInputTrajectory(
        trajectory_id=kwargs.pop("trajectory_id", "u_in"),
        modelica_binding=kwargs.pop("modelica_binding", "u_table_file"),
        time_values=kwargs.pop("time_values", (0.0, 1.0, 2.0)),
        values=kwargs.pop("values", (10.0, 20.0, 20.0)),
        time_unit=kwargs.pop("time_unit", "h"),
        value_unit=kwargs.pop("value_unit", "mg/h"),
        unit_source=kwargs.pop("unit_source", "request"),
        **kwargs,
    )


def _case(case_id: str = "case A", **kwargs) -> OMExternalCaseSpec:
    modelica_class = kwargs.pop("modelica_class", "Demo.InputWrapper")
    variables = kwargs.pop(
        "variables",
        (
            OMVariableRequest(
                name="central.c",
                alias="CENTRAL",
                unit="mg/L",
                role="output",
            ),
        ),
    )
    return OMExternalCaseSpec(
        case_id=case_id,
        modelica_class=modelica_class,
        variables=variables,
        start_time=0.0,
        stop_time=2.0,
        number_of_intervals=2,
        **kwargs,
    )


def _wrapper_case(case_id: str = "case A", **kwargs) -> OMExternalCaseSpec:
    return _case(
        case_id,
        modelica_class=COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
        variables=(OMVariableRequest(name="y", alias="y", role="output"),),
        wrapper_spec_id=COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
        **kwargs,
    )


def _outcome(request: OMSimulationRequest) -> ExternalSimulationOutcome:
    variable = request.variables[0]
    return ExternalSimulationOutcome(
        t=(0.0, 1.0, 2.0),
        values={variable.output_name: (1.0, 2.0, 3.0)},
        variables=(
            ExternalVariableRef(
                external_name=variable.name,
                name=variable.output_name,
                role=variable.role,
                unit=variable.unit,
            ),
        ),
        model=ExternalModelRef(
            name=request.label or request.model_class,
            backend_family="openmodelica",
            source_model_name=request.model_class,
        ),
        backend_name="fake-om",
        provenance={"case_id": request.metadata["case_id"]},
    )


def test_combitimetable_smoke_wrapper_source_is_explicit():
    source = Path("core/models_mo/wrappers/CombiTimeTableSmoke/package.mo")
    text = source.read_text(encoding="utf-8")

    assert "Modelica.Blocks.Sources.CombiTimeTable" in text
    assert "tableOnFile=true" in text
    assert "parameter String inputFileName" in text
    assert "parameter String inputTableName" in text
    assert "fileName=inputFileName" in text
    assert "tableName=inputTableName" in text
    assert "columns={2}" in text
    assert "y = table.y[1]" in text


def test_valid_scalar_piecewise_constant_trajectory_contract():
    trajectory = _trajectory(metadata={"source": "unit-test"})

    assert trajectory.time_values == (0.0, 1.0, 2.0)
    assert trajectory.values == (10.0, 20.0, 20.0)
    assert trajectory.interpolation == "piecewise_constant"
    assert trajectory.extrapolation == "hold"
    assert trajectory.binding.mode == "table_file_parameter"
    assert trajectory.binding.modelica_binding == "u_table_file"
    assert [point.value for point in trajectory.points] == [10.0, 20.0, 20.0]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"time_values": (), "values": ()}, "must not be empty"),
        ({"time_values": (0.0, 1.0), "values": (1.0,)}, "time values and 1 values"),
        ({"time_values": (0.0, float("nan")), "values": (1.0, 2.0)}, "time_values must be finite"),
        ({"time_values": (0.0, 0.0), "values": (1.0, 2.0)}, "strictly increasing"),
        ({"time_values": (1.0, 0.0), "values": (1.0, 2.0)}, "strictly increasing"),
        ({"values": (1.0, float("inf"))}, "values must be finite"),
        ({"values": (1.0, (2.0,))}, "values must be a finite scalar number"),
        ({"interpolation": "linear"}, "unsupported interpolation"),
        ({"extrapolation": "nearest"}, "unsupported extrapolation"),
        ({"modelica_binding": ""}, "modelica_binding"),
        ({"time_unit": ""}, "time_unit"),
        ({"value_unit": ""}, "value_unit"),
        ({"unit_source": "guessed"}, "unsupported unit_source"),
        ({"trajectory_id": "../bad"}, "path separators"),
    ],
)
def test_invalid_trajectory_contracts_are_rejected(kwargs, message):
    with pytest.raises(OMInputTrajectoryError, match=message):
        _trajectory(**kwargs)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"modelica_binding": "bad binding"}, "Modelica parameter reference"),
        ({"table_name": "../bad"}, "Modelica identifier"),
        ({"table_name": "1bad"}, "Modelica identifier"),
        ({"file_parameter_name": "input,file"}, "Modelica parameter reference"),
        ({"table_name_parameter_name": "bad-name"}, "Modelica parameter reference"),
    ],
)
def test_invalid_wrapper_binding_contracts_are_rejected(kwargs, message):
    with pytest.raises(OMInputTrajectoryError, match=message):
        _trajectory(**kwargs)


def test_time_domain_validation_for_error_extrapolation(tmp_path):
    trajectory = _trajectory(time_values=(1.0, 2.0), values=(1.0, 2.0), extrapolation="error")

    with pytest.raises(OMInputTrajectoryError, match="after requested start_time"):
        prepare_om_input_trajectory_files(
            (trajectory,),
            directory=tmp_path,
            start_time=0.0,
            stop_time=2.0,
        )


def test_deterministic_table_file_writing(tmp_path):
    trajectory = _trajectory()

    files = prepare_om_input_trajectory_files(
        (trajectory,),
        directory=tmp_path,
        case_id="case A",
        case_index=0,
    )

    assert len(files) == 1
    generated = files[0]
    assert generated.path == tmp_path / "0001_case_A_input_u_in.csv"
    assert generated.path.read_text(encoding="utf-8").splitlines() == [
        "time,value",
        "0,10",
        "1,20",
        "2,20",
    ]
    assert generated.to_metadata()["prepared_only"] is True
    assert generated.to_metadata()["consumed_by_model"] is False
    assert generated.to_metadata()["columns"] == ["time", "value"]
    assert generated.to_metadata()["table_format"] == "csv"


def test_modelica_text_table_file_writing_and_override_mapping(tmp_path):
    trajectory = _trajectory(
        file_parameter_name="inputFileName",
        table_name_parameter_name="inputTableName",
        table_name="u_in",
    )

    files = prepare_om_input_trajectory_files(
        (trajectory,),
        directory=tmp_path,
        case_id="case A",
        case_index=0,
        table_format="modelica_text",
    )

    generated = files[0]
    assert generated.path == tmp_path / "0001_case_A_input_u_in.txt"
    assert generated.path.read_text(encoding="utf-8").splitlines() == [
        "#1",
        "double u_in(3,2)",
        "0 10",
        "1 20",
        "2 20",
    ]
    metadata = generated.to_metadata()
    assert metadata["table_format"] == "modelica_text"
    assert metadata["table_name"] == "u_in"
    assert metadata["file_parameter_name"] == "inputFileName"
    assert metadata["table_name_parameter_name"] == "inputTableName"
    assert metadata["provenance"]["runtime_parameter_overrides_ready"] is True

    overrides = build_om_input_trajectory_parameter_overrides(files)
    assert overrides["inputFileName"].endswith("/0001_case_A_input_u_in.txt")
    assert "\\" not in overrides["inputFileName"]
    assert overrides["inputTableName"] == "u_in"


def test_runtime_override_mapping_rejects_csv_audit_files(tmp_path):
    files = prepare_om_input_trajectory_files(
        (_trajectory(),),
        directory=tmp_path,
    )

    with pytest.raises(OMInputTrajectoryError, match="modelica_text"):
        build_om_input_trajectory_parameter_overrides(files)


def test_duplicate_trajectory_ids_are_rejected(tmp_path):
    with pytest.raises(OMInputTrajectoryError, match="duplicate trajectory_id"):
        prepare_om_input_trajectory_files(
            (_trajectory(), _trajectory(values=(1.0, 2.0, 3.0))),
            directory=tmp_path,
        )


def test_trajectory_filename_collisions_are_rejected(tmp_path):
    with pytest.raises(OMInputTrajectoryError, match="filename collision"):
        prepare_om_input_trajectory_files(
            (
                _trajectory(trajectory_id="u in"),
                _trajectory(trajectory_id="u_in"),
            ),
            directory=tmp_path,
        )


def test_case_to_request_attaches_input_trajectory_file_metadata(tmp_path):
    case = _case(
        input_trajectories=(_trajectory(),),
        working_directory=tmp_path / "case-dir",
    )

    request = om_external_case_to_request(case, case_index=0)

    metadata = request.metadata["input_trajectories"][0]
    assert metadata["trajectory_id"] == "u_in"
    assert metadata["binding_mode"] == "table_file_parameter"
    assert metadata["prepared_only"] is True
    assert metadata["consumed_by_model"] is False
    assert Path(metadata["path"]).exists()
    assert request.provenance["input_trajectory_policy"] == {
        "phase": "External Layer vNext Phase 2",
        "prepared_only": True,
        "consumed_by_model": False,
        "modelica_source_modified": False,
        "dose_tables_used_as_solver_inputs": False,
    }
    assert request.simulation_options == {}


def test_case_to_request_maps_modelica_table_file_parameter_overrides(tmp_path):
    trajectory = _trajectory(
        file_parameter_name="inputFileName",
        table_name_parameter_name="inputTableName",
        table_name="u_in",
    )
    case = _wrapper_case(
        input_trajectories=(trajectory,),
        input_trajectory_table_format="modelica_text",
        working_directory=tmp_path / "case-dir",
        parameter_overrides={"k": 0.25},
    )

    request = om_external_case_to_request(case, case_index=0)

    assert request.model_class == COMBITIMETABLE_SMOKE_WRAPPER_CLASS
    metadata = request.metadata["input_trajectories"][0]
    assert metadata["table_format"] == "modelica_text"
    assert metadata["table_name"] == "u_in"
    assert metadata["prepared_only"] is False
    assert metadata["consumed_by_model"] is False
    assert request.parameter_overrides["k"] == 0.25
    assert request.parameter_overrides["inputFileName"].endswith(
        "/0001_case_A_input_u_in.txt"
    )
    assert request.parameter_overrides["inputTableName"] == "u_in"
    wrapper = request.metadata["modelica_wrapper"]
    assert wrapper == request.provenance["modelica_wrapper"]
    assert wrapper["wrapper_spec_id"] == COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID
    assert wrapper["wrapper_class"] == COMBITIMETABLE_SMOKE_WRAPPER_CLASS
    assert wrapper["simulated_modelica_class"] == COMBITIMETABLE_SMOKE_WRAPPER_CLASS
    assert wrapper["wrapper_source_path"] == (
        "core/models_mo/wrappers/CombiTimeTableSmoke/package.mo"
    )
    assert wrapper["file_parameter_name"] == "inputFileName"
    assert wrapper["table_name_parameter_name"] == "inputTableName"
    assert wrapper["columns"] == [2]
    assert request.provenance["input_trajectory_policy"] == {
        "phase": "External Layer vNext Phase W2",
        "prepared_only": False,
        "runtime_parameter_overrides": True,
        "consumed_by_model": False,
        "modelica_source_modified": False,
        "binding_mode": "table_file_parameter",
        "table_format": "modelica_text",
        "dose_tables_used_as_solver_inputs": False,
        "explicit_wrapper_binding": True,
        "wrapper_spec_id": COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
        "wrapper_class": COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
        "simulated_modelica_class": COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
        "original_modelica_class": None,
        "table_source_type": "combitimetable",
        "wrapper_declares_consumption": True,
    }
    assert request.provenance["case_parameter_overrides"] == {"k": 0.25}
    assert request.provenance["input_trajectory_parameter_overrides"] == {
        "inputFileName": request.parameter_overrides["inputFileName"],
        "inputTableName": "u_in",
    }


def test_modelica_text_input_trajectory_requires_explicit_wrapper_spec(tmp_path):
    case = _case(
        input_trajectories=(
            _trajectory(
                file_parameter_name="inputFileName",
                table_name_parameter_name="inputTableName",
            ),
        ),
        input_trajectory_table_format="modelica_text",
        working_directory=tmp_path / "case-dir",
    )

    with pytest.raises(OMExternalRunnerError, match="explicit table-file wrapper"):
        om_external_case_to_request(case, case_index=0)


def test_input_trajectory_parameter_override_collision_is_rejected(tmp_path):
    case = _wrapper_case(
        input_trajectories=(
            _trajectory(
                file_parameter_name="inputFileName",
                table_name_parameter_name="inputTableName",
            ),
        ),
        input_trajectory_table_format="modelica_text",
        working_directory=tmp_path / "case-dir",
        parameter_overrides={"inputFileName": "already-set"},
    )

    with pytest.raises(OMExternalRunnerError, match="collide"):
        om_external_case_to_request(case, case_index=0)


def test_modelica_text_rejects_missing_wrapper_spec_id(tmp_path):
    case = _case(
        modelica_class=COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
        input_trajectories=(
            _trajectory(
                file_parameter_name="inputFileName",
                table_name_parameter_name="inputTableName",
            ),
        ),
        input_trajectory_table_format="modelica_text",
        working_directory=tmp_path / "case-dir",
        wrapper_spec_id="missing.wrapper",
    )

    with pytest.raises(OMExternalRunnerError, match="unknown wrapper spec_id"):
        om_external_case_to_request(case, case_index=0)


def test_modelica_text_rejects_scalar_wrapper_spec(tmp_path):
    case = _case(
        input_trajectories=(
            _trajectory(
                file_parameter_name="inputFileName",
                table_name_parameter_name="inputTableName",
            ),
        ),
        input_trajectory_table_format="modelica_text",
        working_directory=tmp_path / "case-dir",
        wrapper_spec=scalar_parameter_override_spec(
            spec_id="demo.scalar",
            modelica_class="Demo.InputWrapper",
            parameter_name="k",
        ),
    )

    with pytest.raises(OMExternalRunnerError, match="explicit_table_file_wrapper"):
        om_external_case_to_request(case, case_index=0)


def test_modelica_text_rejects_unsupported_wrapper_spec(tmp_path):
    case = _case(
        input_trajectories=(
            _trajectory(
                file_parameter_name="inputFileName",
                table_name_parameter_name="inputTableName",
            ),
        ),
        input_trajectory_table_format="modelica_text",
        working_directory=tmp_path / "case-dir",
        wrapper_spec=unsupported_dynamic_target_spec(
            spec_id="demo.unsupported",
            modelica_class="Demo.InputWrapper",
            target_input="u",
            diagnostic="no wrapper contract exists",
        ),
    )

    with pytest.raises(OMExternalRunnerError, match="explicit_table_file_wrapper"):
        om_external_case_to_request(case, case_index=0)


def test_modelica_text_rejects_wrapper_case_class_mismatch(tmp_path):
    case = _case(
        modelica_class="Demo.Original",
        input_trajectories=(
            _trajectory(
                file_parameter_name="inputFileName",
                table_name_parameter_name="inputTableName",
            ),
        ),
        input_trajectory_table_format="modelica_text",
        working_directory=tmp_path / "case-dir",
        wrapper_spec_id=COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
    )

    with pytest.raises(OMExternalRunnerError, match="modelica_class must match"):
        om_external_case_to_request(case, case_index=0)


def test_modelica_text_rejects_wrapper_parameter_mismatch(tmp_path):
    case = _wrapper_case(
        input_trajectories=(
            _trajectory(
                file_parameter_name="otherFileName",
                table_name_parameter_name="inputTableName",
            ),
        ),
        input_trajectory_table_format="modelica_text",
        working_directory=tmp_path / "case-dir",
    )

    with pytest.raises(OMExternalRunnerError, match="file parameter"):
        om_external_case_to_request(case, case_index=0)


def test_invalid_input_trajectory_table_format_is_rejected():
    with pytest.raises(OMExternalRunnerError, match="input_trajectory_table_format"):
        _case(input_trajectory_table_format="json")


def test_case_with_input_trajectory_requires_deterministic_working_directory():
    case = _case(input_trajectories=(_trajectory(),))

    with pytest.raises(OMExternalRunnerError, match="working_directory"):
        om_external_case_to_request(case)


def test_sequential_batch_fake_runner_preserves_trajectory_metadata(tmp_path):
    cases = (
        _case("c1", input_trajectories=(_trajectory(trajectory_id="u1"),)),
        _case("c2", input_trajectories=(_trajectory(trajectory_id="u2"),)),
    )
    seen_paths: list[str] = []

    def fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        seen_paths.append(request.metadata["input_trajectories"][0]["path"])
        return _outcome(request)

    result = run_om_external_batch(
        cases,
        runner=fake_runner,
        working_directory_root=tmp_path,
    )

    assert result.ok is True
    assert len(seen_paths) == 2
    assert seen_paths[0].endswith("0001_c1_input_u1.csv")
    assert seen_paths[1].endswith("0002_c2_input_u2.csv")


def test_sequential_batch_fake_runner_receives_table_file_overrides(tmp_path):
    cases = (
        _wrapper_case(
            "c1",
            input_trajectories=(
                _trajectory(
                    trajectory_id="u1",
                    file_parameter_name="inputFileName",
                    table_name_parameter_name="inputTableName",
                    table_name="u_one",
                ),
            ),
            input_trajectory_table_format="modelica_text",
        ),
        _wrapper_case(
            "c2",
            input_trajectories=(
                _trajectory(
                    trajectory_id="u2",
                    file_parameter_name="inputFileName",
                    table_name_parameter_name="inputTableName",
                    table_name="u_two",
                ),
            ),
            input_trajectory_table_format="modelica_text",
        ),
    )
    seen_requests: list[tuple[str, dict[str, object]]] = []

    def fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        seen_requests.append((request.model_class, dict(request.parameter_overrides)))
        return _outcome(request)

    result = run_om_external_batch(
        cases,
        runner=fake_runner,
        working_directory_root=tmp_path,
    )

    assert result.ok is True
    assert all(
        model_class == COMBITIMETABLE_SMOKE_WRAPPER_CLASS
        for model_class, _ in seen_requests
    )
    first_overrides = seen_requests[0][1]
    second_overrides = seen_requests[1][1]
    assert first_overrides["inputFileName"].endswith("0001_c1_input_u1.txt")
    assert first_overrides["inputTableName"] == "u_one"
    assert second_overrides["inputFileName"].endswith("0002_c2_input_u2.txt")
    assert second_overrides["inputTableName"] == "u_two"


def test_trajectory_write_failure_becomes_batch_case_failure(tmp_path):
    blocking_path = tmp_path / "not-a-directory"
    blocking_path.write_text("occupied", encoding="utf-8")
    calls: list[str] = []

    def fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        calls.append(request.metadata["case_id"])
        return _outcome(request)

    result = run_om_external_batch(
        (_case("blocked", input_trajectories=(_trajectory(),), working_directory=blocking_path),),
        runner=fake_runner,
    )

    assert result.ok is False
    assert result.n_failed == 1
    assert calls == []
    assert "input trajectory directory" in result.failed_cases[0].error_message


def test_process_isolated_preflight_requires_deterministic_input_table_directory():
    batch = OMExternalBatchSpec(
        cases=(_case("table-case", input_trajectories=(_trajectory(),)),),
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated_prototype",
        ),
    )

    diagnostics = validate_om_external_parallel_safety(batch)

    assert len(diagnostics) == 1
    assert "deterministic working_directory" in diagnostics[0].message
    assert diagnostics[0].case_id == "table-case"
    assert diagnostics[0].provenance["input_trajectory_count"] == 1

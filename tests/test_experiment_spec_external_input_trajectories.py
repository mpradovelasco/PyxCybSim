from __future__ import annotations

from dataclasses import replace
import importlib.util
import math
from pathlib import Path
import runpy
import sys

import pytest

from core.models_mo.external_adapter import (
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.models_mo.om_external_runner import (
    om_external_case_to_request,
    run_om_external_case_spec,
)
from core.scenarios.experiment_specs import (
    BoundExternalInputTrajectoryOMCase,
    ExperimentSpecExternalExecutionError,
    MaterializedExternalInputTrajectory,
    bind_materialized_external_input_trajectory_tables_to_om_case,
    materialize_external_input_trajectory_tables,
    prepare_external_experiment,
    run_external_experiment_spec,
)
from core.scenarios.experiment_specs.diagnostics import ExperimentSpecValidationError
from core.models_mo.om_runtime import OMSimulationRequest
from core.scenarios.experiment_specs.scaffolds import runner


pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
DEMO_PATH = (
    ROOT
    / "experiments"
    / "tutorial"
    / "fake_first"
    / "external_expression_input_trajectory_wrapper_demo.py"
)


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


OM_V11_NO_INPUT_SPEC = """\
EXPERIMENT: ExternalOM
VERSION: 1.1

EXTERNAL_MODEL:
  backend = direct_om
  model_class = Demo.Model

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 1
  number_of_intervals = 1

EXTERNAL_VARIABLES:
variable y:
  source = y
  alias = y
  role = observable
  required = true
"""


def _load_demo_module():
    module_spec = importlib.util.spec_from_file_location(
        "external_expression_input_trajectory_wrapper_demo",
        DEMO_PATH,
    )
    assert module_spec is not None
    assert module_spec.loader is not None
    module = importlib.util.module_from_spec(module_spec)
    sys.modules[module_spec.name] = module
    module_spec.loader.exec_module(module)
    return module


def test_materialize_external_expression_input_writes_modelica_text_table(tmp_path: Path) -> None:
    lowered = prepare_external_experiment(OM_V12_INPUT_SPEC)

    materialized = materialize_external_input_trajectory_tables(
        lowered,
        directory=tmp_path,
    )

    assert len(materialized) == 1
    trajectory = materialized[0]
    assert isinstance(trajectory, MaterializedExternalInputTrajectory)
    assert trajectory.target == "u_in"
    assert trajectory.source_time_unit == "h"
    assert trajectory.table_time_unit == "s"
    assert trajectory.source_time_values[:3] == (0.0, 1.0, 2.0)
    assert trajectory.table_time_values[:3] == (0.0, 3600.0, 7200.0)
    assert trajectory.table_time_values[-1] == 86400.0
    assert trajectory.values[0] == pytest.approx(10.0)
    assert trajectory.values[1] == pytest.approx(10.0 * (1.0 + 0.5 * math.sin(1.0)))
    assert trajectory.value_unit == "mg/h"
    assert trajectory.table_file.table_format == "modelica_text"
    assert trajectory.table_file.table_name == "u_in"
    assert trajectory.table_file.file_parameter_name == "inputFileName"
    assert trajectory.table_file.table_name_parameter_name == "inputTableName"
    assert trajectory.binding["table_materialized"] is True
    assert trajectory.binding["runtime_binding_prepared"] is False
    assert trajectory.binding["parameter_overrides_prepared"] is False
    assert trajectory.provenance["expression_evaluated"] is True
    assert trajectory.provenance["table_materialized"] is True
    assert trajectory.provenance["direct_om_parameter_overrides_prepared"] is False
    assert trajectory.provenance["backend_runtime_invoked"] is False

    text = trajectory.table_file.path.read_text(encoding="utf-8").splitlines()
    assert text[0] == "#1"
    assert text[1] == "double u_in(25,2)"
    assert text[2] == "0 10"
    assert text[3].startswith("3600 ")
    assert trajectory.table_file.provenance["trajectory_provenance"]["phase"] == (
        "External Layer vNext Phase X5"
    )


def test_bind_materialized_external_expression_input_tables_builds_wrapper_case(
    tmp_path: Path,
) -> None:
    lowered = prepare_external_experiment(OM_V12_INPUT_SPEC)
    materialized = materialize_external_input_trajectory_tables(
        lowered,
        directory=tmp_path,
    )

    bound = bind_materialized_external_input_trajectory_tables_to_om_case(
        lowered,
        materialized,
        case_id="bound-case",
    )

    assert isinstance(bound, BoundExternalInputTrajectoryOMCase)
    assert bound.case.case_id == "bound-case"
    assert bound.case.modelica_class == "CombiTimeTableSmoke.TableSignal"
    assert bound.case.wrapper_spec_id == "combitimetable_smoke.table_signal"
    assert bound.case.input_trajectories == ()
    assert bound.case.input_trajectory_files == (materialized[0].table_file,)
    assert bound.case.input_trajectory_table_format == "modelica_text"
    assert bound.case.cybsim_package == Path(
        "core/models_mo/wrappers/CombiTimeTableSmoke/package.mo"
    )
    assert bound.metadata["external_input_trajectories_bound"] is True
    assert bound.metadata["declared_modelica_class"] == "CombiTimeTableSmoke.TableSignal"
    assert bound.metadata["simulated_modelica_class"] == "CombiTimeTableSmoke.TableSignal"
    assert bound.provenance["binding_phase"] == "External Layer vNext Phase X6"
    assert bound.provenance["backend_runtime_invoked"] is False
    assert bound.parameter_overrides["inputTableName"] == "u_in"

    request = om_external_case_to_request(bound.case)

    assert request.model_class == "CombiTimeTableSmoke.TableSignal"
    assert request.parameter_overrides["inputTableName"] == "u_in"
    assert request.parameter_overrides["inputFileName"].endswith(
        "ExternalExpressionInput_input_u_in.txt"
    )
    assert "/" in request.parameter_overrides["inputFileName"]
    assert request.metadata["modelica_wrapper"]["binding_kind"] == (
        "explicit_table_file_wrapper"
    )
    assert request.metadata["input_trajectories"][0]["path"] == str(
        materialized[0].table_file.path
    )
    assert request.provenance["input_trajectory_parameter_overrides"] == dict(
        request.parameter_overrides
    )
    assert request.provenance["declared_modelica_class"] == "CombiTimeTableSmoke.TableSignal"
    assert request.provenance["simulated_modelica_class"] == "CombiTimeTableSmoke.TableSignal"


def test_bound_external_expression_input_tables_reach_fake_runner(
    tmp_path: Path,
) -> None:
    lowered = prepare_external_experiment(OM_V12_INPUT_SPEC)
    materialized = materialize_external_input_trajectory_tables(
        lowered,
        directory=tmp_path,
    )
    bound = bind_materialized_external_input_trajectory_tables_to_om_case(
        lowered,
        materialized,
    )
    captured: dict[str, OMSimulationRequest] = {}

    def fake_om_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        captured["request"] = request
        variable = request.variables[0]
        return ExternalSimulationOutcome(
            t=request.output_times,
            values={variable.output_name: tuple(float(i) for i, _ in enumerate(request.output_times))},
            variables=(
                ExternalVariableRef(
                    external_name=variable.name,
                    name=variable.output_name,
                    role=variable.role,
                    unit=variable.unit,
                    required=variable.required,
                ),
            ),
            model=ExternalModelRef(
                name=request.model_class,
                backend_family="openmodelica",
                source_model_name=request.model_class,
            ),
            backend_name="fake-om",
            provenance={"fake_runner": True},
        )

    outcome = run_om_external_case_spec(bound.case, runner=fake_om_runner)

    request = captured["request"]
    assert request.parameter_overrides["inputTableName"] == "u_in"
    assert request.parameter_overrides["inputFileName"].endswith("_input_u_in.txt")
    assert request.metadata["external_input_trajectories_bound"] is True
    assert outcome.provenance["request_provenance"]["binding_phase"] == (
        "External Layer vNext Phase X6"
    )
    assert outcome.provenance["request_provenance"]["backend_runtime_invoked"] is False


def test_bind_materialized_external_expression_input_tables_rejects_missing_wrapper(
    tmp_path: Path,
) -> None:
    lowered = prepare_external_experiment(OM_V12_INPUT_SPEC)
    materialized = materialize_external_input_trajectory_tables(
        lowered,
        directory=tmp_path,
    )
    unbound = replace(
        materialized[0],
        wrapper_spec_id=None,
        binding={
            key: value
            for key, value in materialized[0].binding.items()
            if key != "wrapper_spec_id"
        },
    )

    with pytest.raises(ExperimentSpecExternalExecutionError, match="wrapper_spec_id"):
        bind_materialized_external_input_trajectory_tables_to_om_case(
            lowered,
            (unbound,),
        )


def test_materialize_external_expression_input_with_output_interval(tmp_path: Path) -> None:
    text = OM_V12_INPUT_SPEC.replace("number_of_intervals = 24", "output_interval = 12", 1)
    lowered = prepare_external_experiment(text)

    materialized = materialize_external_input_trajectory_tables(lowered, directory=tmp_path)

    assert materialized[0].source_time_values == (0.0, 12.0, 24.0)
    assert materialized[0].table_time_values == (0.0, 43200.0, 86400.0)
    assert materialized[0].table_file.path.read_text(encoding="utf-8").splitlines()[1] == (
        "double u_in(3,2)"
    )


def test_materialize_external_expression_input_rejects_nonfinite_sample(tmp_path: Path) -> None:
    text = OM_V12_INPUT_SPEC.replace(
        "unit = mg/h",
        "unit = 1/h",
        1,
    ).replace(
        "10 mg/h * (1 + 0.5 * sin(time / 1 h))",
        "1 / (time - 0 h)",
        1,
    )
    lowered = prepare_external_experiment(text)

    with pytest.raises(ExperimentSpecExternalExecutionError, match="division by zero"):
        materialize_external_input_trajectory_tables(lowered, directory=tmp_path)


def test_materialize_external_expression_input_requires_simulation_grid(tmp_path: Path) -> None:
    text = OM_V12_INPUT_SPEC.replace("  number_of_intervals = 24\n", "", 1)
    lowered = prepare_external_experiment(text)

    with pytest.raises(ExperimentSpecExternalExecutionError, match="number_of_intervals"):
        materialize_external_input_trajectory_tables(lowered, directory=tmp_path)


@pytest.mark.parametrize("generated", [False, True])
def test_run_external_expression_input_spec_uses_x5_x6_w6_runner_gate(
    tmp_path: Path,
    generated: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, OMSimulationRequest] = {}

    def fake_om_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        captured["request"] = request
        variable = request.variables[0]
        return ExternalSimulationOutcome(
            t=request.output_times,
            values={variable.output_name: tuple(float(i) for i, _ in enumerate(request.output_times))},
            variables=(
                ExternalVariableRef(
                    external_name=variable.name,
                    name=variable.output_name,
                    role=variable.role,
                    unit=variable.unit,
                    required=variable.required,
                ),
            ),
            model=ExternalModelRef(
                name=request.model_class,
                backend_family="openmodelica",
                source_model_name=request.model_class,
            ),
            backend_name="fake-om",
            provenance={"fake_runner": True},
        )

    if generated:
        source_dir = tmp_path / "source"
        source_dir.mkdir()
        (source_dir / ".pyxcybsim").mkdir()
        (source_dir / ".pyxcybsim" / "config.json").write_text("{}", encoding="utf-8")
        spec_path = source_dir / "trajectory.experimentspec"
        spec_path.write_text(
            OM_V12_INPUT_SPEC.replace("  time_unit = h", "  time_unit = h\n  working_directory = work"),
            encoding="utf-8",
        )
        output = tmp_path / "generated"
        scaffold = runner.write_experiment_runner(spec_path, output_dir=output)
        source = scaffold.read_text(encoding="utf-8")
        assert runner.classify_experiment_spec(spec_path) == "external"
        assert "VERSION 1.2 external" in source
        assert 'Path("../source/trajectory.experimentspec")' in source
        assert source == runner.generate_experiment_runner_source(spec_path, output_path=scaffold)
        assert not captured
        monkeypatch.chdir(output)
        namespace = runpy.run_path(str(scaffold))
        assert not captured
        assert namespace["prepare"]()[1].input_trajectories[0].target == "u_in"
        result = namespace["run"](om_runner=fake_om_runner)
        assert Path(captured["request"].parameter_overrides["inputFileName"]).is_relative_to(source_dir / "work")
    else:
        result = run_external_experiment_spec(
            OM_V12_INPUT_SPEC,
            om_runner=fake_om_runner,
            external_input_output_dir=tmp_path,
        )

    request = captured["request"]
    assert request.model_class == "CombiTimeTableSmoke.TableSignal"
    assert request.parameter_overrides["inputTableName"] == "u_in"
    assert request.parameter_overrides["inputFileName"].endswith(
        "ExternalExpressionInput_input_u_in.txt"
    )
    assert request.metadata["external_input_trajectories_bound"] is True
    assert request.provenance["binding_phase"] == "External Layer vNext Phase X6"
    assert result.provenance["external_input_trajectory_integration_phase"] == (
        "External Layer vNext Phase W6"
    )
    assert result.provenance["external_input_trajectory_materialization_phase"] == (
        "External Layer vNext Phase X5"
    )
    assert result.provenance["external_input_trajectory_binding_phase"] == (
        "External Layer vNext Phase X6"
    )
    assert result.success


@pytest.mark.parametrize("version", ["1.0", "1.1", "1.3"])
def test_generator_diagnoses_incompatible_trajectory_version(tmp_path: Path, version: str) -> None:
    spec = tmp_path / "trajectory.experimentspec"
    spec.write_text(OM_V12_INPUT_SPEC.replace("VERSION: 1.2", f"VERSION: {version}"), encoding="utf-8")

    with pytest.raises(runner.ExperimentSpecGeneratorError, match="VERSION|version"):
        runner.write_experiment_runner(spec)

    assert not spec.with_suffix(".py").exists()


def test_trajectory_binding_rejects_an_unrelated_declared_openmodelica_class() -> None:
    source = OM_V12_INPUT_SPEC.replace("model_class = CombiTimeTableSmoke.TableSignal", "model_class = Demo.Other")
    with pytest.raises(ExperimentSpecValidationError) as failure:
        prepare_external_experiment(source)
    assert any("CombiTimeTableSmoke.TableSignal" in issue.message for issue in failure.value.diagnostics)


def test_materialize_external_expression_input_omits_specs_without_trajectories(tmp_path: Path) -> None:
    lowered = prepare_external_experiment(OM_V11_NO_INPUT_SPEC)

    assert materialize_external_input_trajectory_tables(lowered, directory=tmp_path) == ()


def test_external_expression_input_wrapper_demo_materializes_and_binds(
    tmp_path: Path,
) -> None:
    demo = _load_demo_module()

    summary = demo.prepare_demo(output_dir=tmp_path)

    assert summary.validated is True
    assert summary.lowered_input_count == 1
    assert summary.automatic_runtime_blocked is False
    assert summary.automatic_runtime_error == ""
    assert summary.binding.wrapper_spec_id == "combitimetable_smoke.table_signal"
    assert summary.binding.request_model_class == "CombiTimeTableSmoke.TableSignal"
    assert summary.binding.parameter_overrides["inputTableName"] == "u_in"
    assert summary.binding.parameter_overrides["inputFileName"].endswith(
        "external_expression_input_wrapper_demo_input_u_in.txt"
    )
    assert summary.fake_runner_seen_overrides["inputTableName"] == (
        summary.binding.parameter_overrides["inputTableName"]
    )
    assert summary.fake_runner_seen_overrides["inputFileName"].endswith(
        "ExternalExpressionInputWrapperDemo_input_u_in.txt"
    )
    assert summary.materialized[0].table_file.is_file()
    assert summary.materialized[0].table_name == "u_in"
    assert summary.materialized[0].sample_count == 25
    assert summary.table_preview[0] == "#1"
    assert summary.table_preview[1] == "double u_in(25,2)"


def test_external_expression_input_wrapper_demo_main_reports_fake_first(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    demo = _load_demo_module()

    exit_code = demo.main(["--output-dir", str(tmp_path)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "External expression-input trajectory wrapper tutorial" in output
    assert "RESULT=PASSED" in output
    assert (
        "CLASSIFICATION=fake-first external expression input .experimentspec "
        "integration gate"
    ) in output
    assert (
        "TUTORIAL_PATH=.experimentspec expression input -> table materialization "
        "-> explicit wrapper/table binding"
        in output
    )
    assert "OUTPUT_VARIABLE=y" in output
    assert "REPORT_PATH=not_applicable_no_runtime_report" in output
    assert "RUNTIME_EVIDENCE_STATUS=not_applicable_fake_first" in output
    assert "FAKE_RUNNER_BACKEND=fake-om" in output
    assert "AUTOMATIC_RUNTIME_BLOCKED=false" in output
    assert "RUN_EXTERNAL_EXPERIMENT_SPEC_W6_EXECUTED=true" in output
    assert "ORIGINAL_MODELICA_CLASS=None" in output
    assert "SIMULATED_MODELICA_CLASS=CombiTimeTableSmoke.TableSignal" in output
    assert "WRAPPER_CLASS=CombiTimeTableSmoke.TableSignal" in output
    assert "PARAMETER_OVERRIDE inputTableName=u_in" in output

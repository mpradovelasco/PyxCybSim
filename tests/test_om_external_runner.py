from __future__ import annotations

import builtins
import importlib
import os
from pathlib import Path
import sys

import pytest

from core.models_mo.external_adapter import (
    ExternalDiagnostic,
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.models_mo.om_external_runner import (
    OMExternalBackendOptionError,
    OMExternalBatchResult,
    OMExternalBatchSpec,
    OMExternalCaseSpec,
    OMExternalExecutionPolicy,
    OMExternalFailedCase,
    OMExternalParallelSafetyError,
    OMExternalRunnerError,
    om_external_case_to_request,
    run_om_external_batch,
    validate_om_external_parallel_safety,
)
from core.models_mo.om_input_trajectories import (
    OMInputTrajectory,
    prepare_om_input_trajectory_files,
)
from core.models_mo.om_runtime import OMRuntimeError, OMSimulationDiagnostic, OMSimulationRequest, OMVariableRequest


pytestmark = pytest.mark.sandbox


class FakeOMFailure(RuntimeError):
    def __init__(self, message: str):
        super().__init__(message)
        self.diagnostics = (
            ExternalDiagnostic(
                message=f"fake diagnostic: {message}",
                severity="error",
                backend="fake-om",
                source="fake-runner",
                exception_type=type(self).__name__,
                exception_message=message,
            ),
        )


def _case(case_id: str, **kwargs) -> OMExternalCaseSpec:
    parameter_overrides = kwargs.pop("parameter_overrides", {"CL": 1.2})
    start_value_overrides = kwargs.pop("start_value_overrides", {"central": 0.0})
    return OMExternalCaseSpec(
        case_id=case_id,
        modelica_class="Demo.Model",
        variables=(
            OMVariableRequest(
                name="central.c",
                alias="CENTRAL",
                unit="mg/L",
                role="output",
                required=True,
                description="central concentration",
            ),
        ),
        start_time=0.0,
        stop_time=2.0,
        number_of_intervals=2,
        parameter_overrides=parameter_overrides,
        start_value_overrides=start_value_overrides,
        metadata={"arm": "A"},
        provenance={"source": "unit-test"},
        **kwargs,
    )


def _outcome(request: OMSimulationRequest, *, value: float = 1.0, diagnostics=()) -> ExternalSimulationOutcome:
    variable = request.variables[0]
    return ExternalSimulationOutcome(
        t=request.output_times or (0.0, 1.0, 2.0),
        values={variable.output_name: (value, value + 1.0, value + 2.0)},
        variables=(
            ExternalVariableRef(
                external_name=variable.name,
                name=variable.output_name,
                role=variable.role,
                unit=variable.unit,
                description=variable.description,
                required=variable.required,
            ),
        ),
        model=ExternalModelRef(
            name=request.label or request.model_class,
            backend_family="openmodelica",
            source_model_name=request.model_class,
        ),
        backend_name="fake-om",
        diagnostics=tuple(diagnostics),
        provenance={
            "request_case_id": request.metadata["case_id"],
            "request_working_directory": None
            if request.working_directory is None
            else str(request.working_directory),
            "request_result_prefix": request.result_prefix,
        },
    )


def _process_fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
    case_id = str(request.metadata["case_id"])
    value = float(len(case_id))
    outcome = _outcome(request, value=value)
    return ExternalSimulationOutcome(
        t=outcome.t,
        values=outcome.values,
        variables=outcome.variables,
        model=outcome.model,
        backend_name=outcome.backend_name,
        diagnostics=outcome.diagnostics,
        provenance={**dict(outcome.provenance), "worker_pid": os.getpid()},
    )


def _process_partial_failure_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
    case_id = str(request.metadata["case_id"])
    if case_id == "boom":
        raise FakeOMFailure("process boom failed")
    return _process_fake_runner(request)


def test_om_external_runner_imports_without_optional_runtime_backends(monkeypatch):
    original_modules = {
        module_name: sys.modules.get(module_name)
        for module_name in (
            "core.models_mo",
            "core.models_mo.om_external_runner",
        )
    }
    for module_name in (
        "core.models_mo",
        "core.models_mo.om_external_runner",
        "OMPython",
        "fmpy",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name in {"OMPython", "fmpy"} or name.startswith(("OMPython.", "fmpy.")):
            raise AssertionError(f"unexpected optional runtime import: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    try:
        importlib.import_module("core.models_mo")
        importlib.import_module("core.models_mo.om_external_runner")
    finally:
        for module_name, module in original_modules.items():
            if module is None:
                sys.modules.pop(module_name, None)
            else:
                sys.modules[module_name] = module


def test_bicmpk_scalar_override_demo_imports_without_ompython(monkeypatch):
    module_name = "experiments.tutorial.direct_om_bicmpk_dose_override_demo"
    sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("biCmpPK demo import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    demo = importlib.import_module(module_name)

    assert demo.DEMO_CLASSIFICATION == "real direct OM scalar override smoke"
    assert demo.DOSE_INPUT_VARIABLE == "desk.Dose.miV"
    assert demo.DOSE_OVERRIDE_PARAMETER == "desk.Dose.m"
    assert demo.REQUESTED_OUTPUT_VARIABLE == "central.c[chemicals.MD]"
    assert demo.LEGACY_OUTPUT_VARIABLE == "central.c[lvchems.MD]"


def test_bicmpk_scalar_override_demo_cases_target_changeable_dose_parameter(tmp_path):
    demo = importlib.import_module("experiments.tutorial.direct_om_bicmpk_dose_override_demo")

    cases = demo.build_cases(cybsim_package=tmp_path / "CybSim" / "package.mo")

    assert [case.case_id for case in cases] == ["dose_5x75", "dose_10x75"]
    assert [dict(case.parameter_overrides) for case in cases] == [
        {"desk.Dose.m": 1.0},
        {"desk.Dose.m": 0.5},
    ]
    assert all("desk.Dose.miV" not in case.parameter_overrides for case in cases)


def test_bicmpk_scalar_override_demo_main_skips_without_ompython(monkeypatch, capsys, tmp_path):
    demo = importlib.import_module("experiments.tutorial.direct_om_bicmpk_dose_override_demo")
    monkeypatch.setattr(demo, "_module_available", lambda name: False if name == "OMPython" else True)

    exit_code = demo.main(["--output-dir", str(tmp_path)])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "RESULT=SKIPPED" in out
    assert "CLASSIFICATION=real direct OM scalar override smoke" in out
    assert "TUTORIAL_PATH=scalar parameter override" in out
    assert (
        "ORIGINAL_MODELICA_CLASS="
        "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
    ) in out
    assert (
        "SIMULATED_MODELICA_CLASS="
        "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
    ) in out
    assert "WRAPPER_CLASS=none" in out
    assert "WRAPPER_SOURCE_PATH=none" in out
    assert "REPORT_PATH=not_applicable_scalar_override_demo" in out
    assert "RUNTIME_EVIDENCE_STATUS=skipped" in out
    assert "INPUT_TRAJECTORY_CONSUMPTION=false" in out


def test_om_case_spec_and_case_to_request_mapping_preserve_semantics(tmp_path):
    case = _case(
        "case A",
        backend_options={
            "load_cybsim": False,
            "query_variable_metadata": True,
            "require_class_exists": False,
            "use_modelica_default_units": True,
        },
    )

    request = om_external_case_to_request(
        case,
        case_index=0,
        batch_id="batch-1",
        working_directory_root=tmp_path,
        batch_metadata={"cohort": "demo"},
        batch_provenance={"batch_source": "test"},
    )

    assert isinstance(request, OMSimulationRequest)
    assert request.model_class == "Demo.Model"
    assert request.variables[0].name == "central.c"
    assert request.variables[0].output_name == "CENTRAL"
    assert request.variables[0].unit == "mg/L"
    assert request.variables[0].role == "output"
    assert request.variables[0].required is True
    assert request.parameter_overrides == {"CL": 1.2}
    assert request.start_value_overrides == {"central": 0.0}
    assert request.working_directory == tmp_path / "0001_case_A"
    assert request.result_prefix == "0001_case_A"
    assert request.load_cybsim is False
    assert request.require_class_exists is False
    assert request.query_variable_metadata is True
    assert request.use_modelica_default_units is True
    assert request.metadata["ID"] == "case A"
    assert request.metadata["cohort"] == "demo"
    assert request.provenance["batch_id"] == "batch-1"
    assert request.provenance["result_file_stem"] == "0001_case_A"
    assert request.provenance["safe_backend_options"]["query_variable_metadata"] is True


def test_explicit_working_directory_and_result_stem_are_preserved(tmp_path):
    case = _case("case-1", working_directory=tmp_path / "owned", result_file_stem="custom_result")

    request = om_external_case_to_request(case, case_index=4, working_directory_root=tmp_path / "root")

    assert request.working_directory == tmp_path / "owned"
    assert request.result_prefix == "custom_result"
    assert request.provenance["working_directory_policy"] == "caller_supplied_case_directory"


def test_om_case_to_request_accepts_prepared_modelica_text_input_files(tmp_path):
    trajectory = OMInputTrajectory(
        trajectory_id="u_in",
        modelica_binding="inputFileName",
        time_values=(0.0, 1.0),
        values=(0.0, 2.0),
        interpolation="piecewise_constant",
        extrapolation="hold",
        time_unit="s",
        value_unit="mg/h",
        table_name="u_in",
        file_parameter_name="inputFileName",
        table_name_parameter_name="inputTableName",
    )
    (trajectory_file,) = prepare_om_input_trajectory_files(
        (trajectory,),
        directory=tmp_path,
        case_id="prepared",
        ownership="caller_owned",
        table_format="modelica_text",
    )
    case = OMExternalCaseSpec(
        case_id="prepared",
        modelica_class="CombiTimeTableSmoke.TableSignal",
        variables=(OMVariableRequest(name="y", alias="y", role="output"),),
        start_time=0.0,
        stop_time=1.0,
        number_of_intervals=1,
        cybsim_package="core/models_mo/wrappers/CombiTimeTableSmoke/package.mo",
        parameter_overrides={},
        start_value_overrides={},
        input_trajectory_files=(trajectory_file,),
        input_trajectory_table_format="modelica_text",
        wrapper_spec_id="combitimetable_smoke.table_signal",
    )

    request = om_external_case_to_request(case)

    assert request.model_class == "CombiTimeTableSmoke.TableSignal"
    assert request.parameter_overrides["inputTableName"] == "u_in"
    assert request.parameter_overrides["inputFileName"].endswith(
        "prepared_input_u_in.txt"
    )
    assert request.metadata["input_trajectories"][0]["ownership"] == "caller_owned"
    assert request.provenance["input_trajectory_files"][0]["path"] == str(
        trajectory_file.path
    )


def test_backend_options_reject_unsupported_inputs_and_parallelism():
    with pytest.raises(OMExternalBackendOptionError, match="solver"):
        _case("bad-solver", backend_options={"solver": "dassl"})

    with pytest.raises(OMExternalBackendOptionError, match="input_trajectory"):
        _case("bad-input", backend_options={"input_trajectory": "not-supported"})

    with pytest.raises(OMExternalBackendOptionError, match="parallel"):
        _case("bad-parallel", backend_options={"parallel": True})

    with pytest.raises(OMExternalRunnerError, match="max_workers=1"):
        OMExternalExecutionPolicy(max_workers=2)


def test_parameter_and_start_override_overlap_is_rejected_at_request_mapping():
    case = _case(
        "bad-overlap",
        parameter_overrides={"x": 1.0},
        start_value_overrides={"x": 2.0},
    )

    with pytest.raises(ValueError, match="must not share keys"):
        om_external_case_to_request(case)


def test_sequential_batch_preserves_order_and_returns_partial_metadata(tmp_path):
    cases = (_case("c1"), _case("c2"))
    calls: list[str] = []

    def fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        calls.append(request.metadata["case_id"])
        return _outcome(request, value=float(len(calls)))

    result = run_om_external_batch(
        cases,
        runner=fake_runner,
        batch_id="batch-om",
        working_directory_root=tmp_path,
        metadata={"cohort": "demo"},
        provenance={"batch_source": "unit-test"},
    )

    assert isinstance(result, OMExternalBatchResult)
    assert result.ok is True
    assert result.n_cases == 2
    assert result.n_success == 2
    assert result.n_failed == 0
    assert result.case_order == ("c1", "c2")
    assert calls == ["c1", "c2"]
    assert [outcome.provenance["case_id"] for outcome in result.outcomes] == ["c1", "c2"]
    assert result.outcomes[0].provenance["request_result_prefix"] == "0001_c1"
    assert result.outcomes[1].provenance["request_result_prefix"] == "0002_c2"
    assert result.provenance["max_workers"] == 1
    assert result.provenance["parallel_mode"] == "sequential"
    assert result.provenance["process_isolated_parallel_execution"] is False
    assert result.provenance["thread_parallel_execution"] is False
    assert result.provenance["shared_om_session_parallel_execution"] is False


def test_batch_continue_on_failure_collects_structured_failed_cases(tmp_path):
    cases = (_case("ok-1"), _case("boom"), _case("ok-2"))
    calls: list[str] = []

    def fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        calls.append(request.metadata["case_id"])
        if request.metadata["case_id"] == "boom":
            raise FakeOMFailure("boom failed")
        return _outcome(request, value=float(len(calls)))

    result = run_om_external_batch(
        OMExternalBatchSpec(
            cases=cases,
            batch_id="batch-errors",
            working_directory_root=tmp_path,
            execution_policy=OMExternalExecutionPolicy(fail_fast=False),
            metadata={"cohort": "demo"},
            provenance={"batch_source": "unit-test"},
        ),
        runner=fake_runner,
    )

    assert result.ok is False
    assert result.n_success == 2
    assert result.n_failed == 1
    assert calls == ["ok-1", "boom", "ok-2"]
    failure = result.failed_cases[0]
    assert isinstance(failure, OMExternalFailedCase)
    assert failure.case_index == 1
    assert failure.case_id == "boom"
    assert failure.exception_type == "FakeOMFailure"
    assert failure.error_message == "boom failed"
    assert failure.diagnostics[0].message == "fake diagnostic: boom failed"
    assert result.diagnostics[0].case_id == "boom"


def test_batch_fail_fast_stops_after_first_failure(tmp_path):
    cases = (_case("ok-1"), _case("boom"), _case("ok-2"))
    calls: list[str] = []

    def fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        calls.append(request.metadata["case_id"])
        if request.metadata["case_id"] == "boom":
            raise OMRuntimeError(
                "runtime failed",
                (
                    OMSimulationDiagnostic(
                        message="simulate failed",
                        severity="error",
                        source="simulate",
                    ),
                ),
            )
        return _outcome(request)

    result = run_om_external_batch(
        cases,
        runner=fake_runner,
        working_directory_root=tmp_path,
        execution_policy=OMExternalExecutionPolicy(fail_fast=True),
    )

    assert result.ok is False
    assert result.n_success == 1
    assert result.n_failed == 1
    assert calls == ["ok-1", "boom"]
    assert result.failed_cases[0].diagnostics[0].source == "simulate"


def test_cleanup_warning_remains_success_diagnostic(tmp_path):
    warning = ExternalDiagnostic(
        message="OpenModelica result-file cleanup failed; preserving runtime working directory.",
        severity="warning",
        backend="fake-om",
        source="result_file_cleanup",
        exception_type="PermissionError",
        exception_message="[WinError 32] file is locked",
    )

    def fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        return _outcome(request, diagnostics=(warning,))

    result = run_om_external_batch(
        (_case("cleanup"),),
        runner=fake_runner,
        working_directory_root=tmp_path,
    )

    assert result.ok is True
    assert result.n_failed == 0
    assert result.diagnostics[0].severity == "warning"
    assert result.diagnostics[0].source == "result_file_cleanup"
    assert result.diagnostics[0].exception_type == "PermissionError"


def test_batch_rejects_duplicate_case_ids_and_mixed_options(tmp_path):
    with pytest.raises(OMExternalRunnerError, match="Duplicate"):
        OMExternalBatchSpec(cases=(_case("dup"), _case("dup")))

    batch = OMExternalBatchSpec(cases=(_case("c1"),))
    with pytest.raises(OMExternalRunnerError, match="Pass either"):
        run_om_external_batch(batch, batch_id="other")


def test_process_isolated_prototype_policy_is_explicit_but_not_runtime_parallel():
    policy = OMExternalExecutionPolicy(
        max_workers=2,
        parallel_mode="process_isolated_prototype",
    )

    assert policy.max_workers == 2
    assert policy.parallel_mode == "process_isolated_prototype"


def test_process_isolated_prototype_rejects_real_dispatch(tmp_path):
    calls: list[str] = []
    batch = OMExternalBatchSpec(
        cases=(_case("c1"), _case("c2")),
        working_directory_root=tmp_path,
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated_prototype",
        ),
    )

    def fake_runner(request: OMSimulationRequest) -> ExternalSimulationOutcome:
        calls.append(request.metadata["case_id"])
        return _outcome(request)

    with pytest.raises(OMExternalParallelSafetyError) as excinfo:
        run_om_external_batch(batch, runner=fake_runner)

    assert calls == []
    assert "not implemented in Phase 4" in str(excinfo.value)
    assert excinfo.value.diagnostics[-1].source == "direct_om_parallel_safety"
    assert excinfo.value.diagnostics[-1].provenance["fake_runner_injected"] is True


def test_process_isolated_prototype_rejects_shared_backend(tmp_path):
    batch = OMExternalBatchSpec(
        cases=(_case("c1"), _case("c2")),
        working_directory_root=tmp_path,
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated_prototype",
        ),
    )

    with pytest.raises(OMExternalParallelSafetyError) as excinfo:
        run_om_external_batch(batch, backend=object())  # type: ignore[arg-type]

    assert any(
        "shared OMDirectRuntimeBackend" in diagnostic.message
        for diagnostic in excinfo.value.diagnostics
    )


def test_process_isolated_real_mode_preserves_declared_order_across_workers(tmp_path):
    batch = OMExternalBatchSpec(
        cases=(_case("ccc"), _case("a"), _case("bb")),
        working_directory_root=tmp_path,
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated",
        ),
    )

    result = run_om_external_batch(batch, process_runner=_process_fake_runner)

    assert result.ok is True
    assert result.case_order == ("ccc", "a", "bb")
    assert [outcome.provenance["case_id"] for outcome in result.outcomes] == [
        "ccc",
        "a",
        "bb",
    ]
    assert [outcome.provenance["request_result_prefix"] for outcome in result.outcomes] == [
        "0001_ccc",
        "0002_a",
        "0003_bb",
    ]
    assert result.provenance["parallel_mode"] == "process_isolated"
    assert result.provenance["process_isolated_parallel_execution"] is True
    assert result.provenance["process_worker_mode"] == "custom_runner"
    assert result.provenance["real_parallel_openmodelica_execution"] is False
    assert result.provenance["thread_parallel_execution"] is False
    assert result.provenance["shared_om_session_parallel_execution"] is False


def test_process_isolated_real_mode_collects_structured_partial_failures(tmp_path):
    batch = OMExternalBatchSpec(
        cases=(_case("ok-1"), _case("boom"), _case("ok-2")),
        working_directory_root=tmp_path,
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated",
            fail_fast=False,
        ),
    )

    result = run_om_external_batch(batch, process_runner=_process_partial_failure_runner)

    assert result.ok is False
    assert [outcome.provenance["case_id"] for outcome in result.outcomes] == ["ok-1", "ok-2"]
    assert result.n_failed == 1
    failure = result.failed_cases[0]
    assert failure.case_index == 1
    assert failure.case_id == "boom"
    assert failure.exception_type == "FakeOMFailure"
    assert failure.error_message == "process boom failed"
    assert failure.diagnostics[0].message == "fake diagnostic: process boom failed"
    assert failure.provenance["process_isolated_parallel_execution"] is True


def test_process_isolated_real_mode_rejects_in_process_runner_and_shared_backend(tmp_path):
    batch = OMExternalBatchSpec(
        cases=(_case("c1"), _case("c2")),
        working_directory_root=tmp_path,
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated",
        ),
    )

    with pytest.raises(OMExternalParallelSafetyError) as excinfo:
        run_om_external_batch(batch, runner=_process_fake_runner, backend=object())  # type: ignore[arg-type]

    messages = [diagnostic.message for diagnostic in excinfo.value.diagnostics]
    assert any("cannot use runner=" in message for message in messages)
    assert any("cannot accept a shared OMDirectRuntimeBackend" in message for message in messages)


def test_process_isolated_real_safety_marks_real_worker_mode(tmp_path):
    batch = OMExternalBatchSpec(
        cases=(
            _case("c1", working_directory=tmp_path / "shared"),
            _case("c2", working_directory=tmp_path / "shared"),
        ),
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated",
        ),
    )

    diagnostics = validate_om_external_parallel_safety(batch)

    duplicate = next(
        item for item in diagnostics if "Duplicate resolved Direct OM working directory" in item.message
    )
    assert duplicate.provenance["worker_mode"] == "process_isolated"


def test_process_isolated_parallel_safety_detects_duplicate_working_directories(tmp_path):
    shared_directory = tmp_path / "shared"
    batch = OMExternalBatchSpec(
        cases=(
            _case("c1", working_directory=shared_directory),
            _case("c2", working_directory=shared_directory),
        ),
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated_prototype",
        ),
    )

    diagnostics = validate_om_external_parallel_safety(batch)

    assert any("Duplicate resolved Direct OM working directory" in item.message for item in diagnostics)
    duplicate = next(
        item for item in diagnostics if "Duplicate resolved Direct OM working directory" in item.message
    )
    assert duplicate.case_id == "c2"
    assert duplicate.provenance["previous_case_id"] == "c1"
    assert duplicate.provenance["worker_mode"] == "process_isolated_prototype"


def test_process_isolated_parallel_safety_detects_result_prefix_collision(tmp_path):
    batch = OMExternalBatchSpec(
        cases=(
            _case("c1", working_directory=tmp_path / "case-a", result_file_stem="same"),
            _case("c2", working_directory=tmp_path / "case-a", result_file_stem="same"),
        ),
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated_prototype",
        ),
    )

    diagnostics = validate_om_external_parallel_safety(batch)

    assert any("Duplicate Direct OM result prefix" in item.message for item in diagnostics)

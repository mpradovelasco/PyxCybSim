from __future__ import annotations

import builtins
import importlib
from pathlib import Path
import sys

import pytest

from core.models_mo.external_adapter import (
    ExternalDiagnostic,
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.models_mo.external_runner import (
    ExternalBatchResult,
    ExternalBatchSpec,
    ExternalCaseSpec,
    ExternalExecutionPolicy,
    ExternalFailedCase,
    run_external_batch,
)

pytestmark = pytest.mark.sandbox


class FakeExternalError(RuntimeError):
    def __init__(self, message: str):
        super().__init__(message)
        self.diagnostics = (
            ExternalDiagnostic(
                message=f"diagnostic: {message}",
                severity="error",
                backend="fake",
                source="fake-runner",
                exception_type=type(self).__name__,
                exception_message=message,
            ),
        )


def _case(tmp_path: Path, case_id: str, **kwargs) -> ExternalCaseSpec:
    fmu_path = tmp_path / f"{case_id}.fmu"
    fmu_path.write_bytes(b"placeholder")
    return ExternalCaseSpec(
        fmu_path=fmu_path,
        case_id=case_id,
        label=f"Case {case_id}",
        start_time=0,
        stop_time=1,
        output_interval=0.5,
        require_exists=True,
        **kwargs,
    )


def _outcome(case: ExternalCaseSpec, value: float) -> ExternalSimulationOutcome:
    return ExternalSimulationOutcome(
        t=(0.0, 1.0),
        values={"x": (value, value + 1.0)},
        variables=(
            ExternalVariableRef(
                external_name="x",
                name="x",
                role="output",
                unit="mol",
                description="synthetic output",
            ),
        ),
        model=ExternalModelRef(
            name=case.label or case.case_id or case.fmu_path.stem,
            backend_family="fmu",
            artifact_path=case.fmu_path,
        ),
        backend_name="fake",
        provenance={
            "case_id": case.case_id,
            "case_metadata": dict(case.case_metadata),
            "case_provenance": dict(case.provenance),
        },
    )


def test_external_batch_runner_module_imports_without_optional_backends(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_runner",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("batch runner import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("batch runner import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_runner")


def test_run_external_batch_executes_fake_cases_in_order(tmp_path):
    cases = (
        _case(tmp_path, "c1", case_metadata={"arm": "A"}, provenance={"source": "case-1"}),
        _case(tmp_path, "c2", case_metadata={"arm": "B"}, provenance={"source": "case-2"}),
    )
    calls: list[str | None] = []

    def fake_runner(case: ExternalCaseSpec) -> ExternalSimulationOutcome:
        calls.append(case.case_id)
        return _outcome(case, value=float(len(calls)))

    result = run_external_batch(
        cases,
        runner=fake_runner,
        batch_id="batch-001",
        metadata={"batch_meta": "demo"},
        provenance={"batch_source": "unit-test"},
    )

    assert isinstance(result, ExternalBatchResult)
    assert result.ok is True
    assert result.n_cases == 2
    assert result.n_success == 2
    assert result.n_failed == 0
    assert result.case_order == ("c1", "c2")
    assert calls == ["c1", "c2"]
    assert [outcome.provenance["case_id"] for outcome in result.outcomes] == ["c1", "c2"]
    assert result.batch.metadata["batch_meta"] == "demo"
    assert result.provenance["batch_source"] == "unit-test"
    assert result.provenance["batch_id"] == "batch-001"


def test_external_batch_shared_defaults_do_not_mutate_input_cases(tmp_path):
    original = _case(
        tmp_path,
        "c1",
        backend_options={"case_solver_option": "case"},
        case_metadata={"case_meta": "case"},
        provenance={"case_source": "case"},
    )
    seen_cases: list[ExternalCaseSpec] = []

    def fake_runner(case: ExternalCaseSpec) -> ExternalSimulationOutcome:
        seen_cases.append(case)
        return _outcome(case, value=1.0)

    batch = ExternalBatchSpec(
        cases=(original,),
        batch_id="batch-shared",
        label="shared defaults",
        metadata={"batch_meta": "batch"},
        provenance={"batch_source": "batch"},
        shared_backend_options={"batch_solver_option": "batch"},
        shared_requested_outputs=("x",),
    )

    result = run_external_batch(batch, runner=fake_runner)

    assert result.ok is True
    assert original.requested_outputs == ()
    assert dict(original.backend_options) == {"case_solver_option": "case"}
    executed = seen_cases[0]
    assert executed is not original
    assert executed.requested_outputs == ("x",)
    assert dict(executed.backend_options) == {
        "batch_solver_option": "batch",
        "case_solver_option": "case",
    }
    assert dict(executed.case_metadata) == {"batch_meta": "batch", "case_meta": "case"}
    assert dict(executed.provenance) == {
        "batch_source": "batch",
        "case_source": "case",
        "batch_id": "batch-shared",
        "batch_label": "shared defaults",
    }
    assert result.outcomes[0].provenance["case_metadata"] == {"batch_meta": "batch", "case_meta": "case"}


def test_run_external_batch_continue_on_error_collects_failures(tmp_path):
    cases = (_case(tmp_path, "ok-1"), _case(tmp_path, "boom"), _case(tmp_path, "ok-2"))
    calls: list[str | None] = []

    def fake_runner(case: ExternalCaseSpec) -> ExternalSimulationOutcome:
        calls.append(case.case_id)
        if case.case_id == "boom":
            raise FakeExternalError("boom failed")
        return _outcome(case, value=float(len(calls)))

    result = run_external_batch(
        ExternalBatchSpec(
            cases=cases,
            batch_id="batch-errors",
            metadata={"batch_meta": "errors"},
            provenance={"batch_source": "unit-test"},
            execution_policy=ExternalExecutionPolicy(fail_fast=False),
        ),
        runner=fake_runner,
    )

    assert result.ok is False
    assert result.n_cases == 3
    assert result.n_success == 2
    assert result.n_failed == 1
    assert calls == ["ok-1", "boom", "ok-2"]
    assert [outcome.provenance["case_id"] for outcome in result.outcomes] == ["ok-1", "ok-2"]
    failure = result.failures[0]
    assert isinstance(failure, ExternalFailedCase)
    assert failure.case_index == 1
    assert failure.case_id == "boom"
    assert failure.case is cases[1]
    assert failure.exception_type == "FakeExternalError"
    assert failure.error_message == "boom failed"
    assert failure.diagnostics[0].message == "diagnostic: boom failed"
    assert failure.metadata == {"batch_meta": "errors"}
    assert failure.provenance["batch_id"] == "batch-errors"
    assert result.diagnostics == failure.diagnostics


def test_run_external_batch_fail_fast_stops_at_first_failure(tmp_path):
    cases = (_case(tmp_path, "ok-1"), _case(tmp_path, "boom"), _case(tmp_path, "ok-2"))
    calls: list[str | None] = []

    def fake_runner(case: ExternalCaseSpec) -> ExternalSimulationOutcome:
        calls.append(case.case_id)
        if case.case_id == "boom":
            raise FakeExternalError("fail fast")
        return _outcome(case, value=float(len(calls)))

    result = run_external_batch(
        cases,
        runner=fake_runner,
        execution_policy=ExternalExecutionPolicy(fail_fast=True),
    )

    assert result.ok is False
    assert result.n_cases == 3
    assert result.n_success == 1
    assert result.n_failed == 1
    assert calls == ["ok-1", "boom"]
    assert result.case_order == ("ok-1", "boom", "ok-2")
    assert result.failures[0].case_index == 1
    assert result.failures[0].error_message == "fail fast"


def test_external_batch_rejects_invalid_cases_and_mixed_options(tmp_path):
    with pytest.raises(TypeError, match="ExternalCaseSpec"):
        ExternalBatchSpec(cases=(object(),))

    case = _case(tmp_path, "c1")
    batch = ExternalBatchSpec(cases=(case,))
    with pytest.raises(RuntimeError, match="Pass either an ExternalBatchSpec"):
        run_external_batch(batch, batch_id="different")

    with pytest.raises(ValueError, match="max_cases"):
        ExternalBatchSpec(cases=(case, case), execution_policy=ExternalExecutionPolicy(max_cases=1))

from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

import pytest

from core.models_mo.config import fmu_search_root
from core.models_mo.external_adapter import ExternalAdapterError, ExternalSimulationOutcome
from core.models_mo.external_runner import (
    ExternalCaseSpec,
    external_case_to_fmu_request,
    run_fmu_external,
    run_fmu_external_case,
)
from core.models_mo.fmu_runtime import (
    FMUDiagnostic,
    FMUModelMetadata,
    FMUSimulationRequest,
    FMUSimulationResult,
    FMUVariableMetadata,
)
from core.models_mo.fmu_tools import find_fmus

pytestmark = pytest.mark.sandbox


class FakeBackend:
    def __init__(self) -> None:
        self.requests: list[FMUSimulationRequest] = []

    def simulate(self, request: FMUSimulationRequest) -> FMUSimulationResult:
        self.requests.append(request)
        return _result(request)


def _metadata(fmu_path: Path) -> FMUModelMetadata:
    return FMUModelMetadata(
        fmu_path=fmu_path,
        model_name="Demo.Model",
        fmi_version="2.0",
        variables=(
            FMUVariableMetadata(
                name="x",
                index=0,
                causality="output",
                variable_type="Real",
                unit="mol",
                description="amount",
            ),
            FMUVariableMetadata(
                name="k",
                index=1,
                causality="parameter",
                variable_type="Real",
                unit="1/s",
                description="rate constant",
            ),
        ),
        provenance={"xml": "synthetic"},
        inspection_source="xml",
    )


def _result(request: FMUSimulationRequest) -> FMUSimulationResult:
    return FMUSimulationResult(
        time=(0.0, 0.5, 1.0),
        variables={
            "x": (1.0, 0.8, 0.6),
            "k": (0.1, 0.1, 0.1),
        },
        backend_name="fake-fmpy",
        fmu_path=request.fmu_path,
        request=request,
        metadata=_metadata(request.fmu_path),
        diagnostics=(FMUDiagnostic(message="case diagnostic", severity="warning", backend="fake"),),
        provenance={"backend_source": "fake"},
    )


def test_case_runner_module_imports_without_optional_backends(monkeypatch):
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
            raise AssertionError("case runner import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("case runner import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_runner")


def test_external_case_to_fmu_request_preserves_case_inputs(tmp_path):
    fmu_path = tmp_path / "case.fmu"
    fmu_path.write_bytes(b"placeholder")
    case = ExternalCaseSpec(
        fmu_path=fmu_path,
        case_id="case-001",
        label="case label",
        start_time=0,
        stop_time=1,
        output_interval=0.25,
        requested_outputs=("x",),
        parameter_overrides={"k": 0.1},
        start_value_overrides={"x": 1.0},
        backend_options={"solver": "CVode"},
        case_metadata={"arm": "A"},
        provenance={"source": "unit-test"},
    )

    request = external_case_to_fmu_request(case)

    assert request.fmu_path == fmu_path.resolve()
    assert request.start_time == 0.0
    assert request.stop_time == 1.0
    assert request.output_interval == 0.25
    assert request.output_variables == ("x",)
    assert request.start_values == {"k": 0.1, "x": 1.0}
    assert request.backend_options["solver"] == "CVode"
    assert request.label == "case label"


def test_run_fmu_external_case_uses_injected_runner_and_preserves_case_provenance(tmp_path):
    fmu_path = tmp_path / "case.fmu"
    fmu_path.write_bytes(b"placeholder")
    backend = FakeBackend()
    calls = []

    def fake_runner(path, **kwargs):
        calls.append((path, kwargs))
        kwargs.pop("backend", None)
        return run_fmu_external(path, backend=backend, **kwargs)

    case = ExternalCaseSpec(
        fmu_path=fmu_path,
        case_id="case-001",
        label="case label",
        start_time=0,
        stop_time=1,
        output_interval=0.5,
        requested_outputs=("x",),
        parameter_overrides={"k": 0.1},
        start_value_overrides={"x": 1.0},
        case_metadata={"arm": "A", "dose": "low"},
        provenance={"source": "unit-test"},
    )

    outcome = run_fmu_external_case(case, runner=fake_runner)

    assert isinstance(outcome, ExternalSimulationOutcome)
    assert outcome.model.name == "case label"
    assert outcome.values["x"] == (1.0, 0.8, 0.6)
    assert outcome.variables[0].unit == "mol"
    assert outcome.variables[0].description == "amount"
    assert outcome.diagnostics[0].message == "case diagnostic"
    assert outcome.spec is not None
    assert dict(outcome.spec.parameter_overrides) == {"k": 0.1}
    assert dict(outcome.spec.start_value_overrides) == {"x": 1.0}
    assert outcome.spec.requested_outputs == ("x",)
    assert outcome.provenance["spec"]["case_id"] == "case-001"
    assert outcome.provenance["spec"]["case_label"] == "case label"
    assert outcome.provenance["spec"]["case_metadata"] == {"arm": "A", "dose": "low"}
    assert outcome.provenance["spec"]["source"] == "unit-test"

    assert calls[0][0] == fmu_path.resolve()
    assert calls[0][1]["requested_outputs"] == ("x",)
    assert backend.requests[0].start_values == {"k": 0.1, "x": 1.0}


def test_run_fmu_external_case_accepts_explicit_arguments(tmp_path):
    fmu_path = tmp_path / "case.fmu"
    fmu_path.write_bytes(b"placeholder")

    def fake_runner(path, **kwargs):
        kwargs.pop("backend", None)
        return run_fmu_external(path, backend=FakeBackend(), **kwargs)

    outcome = run_fmu_external_case(
        fmu_path=fmu_path,
        case_id="explicit-case",
        start_time=0,
        stop_time=1,
        requested_outputs=("x",),
        case_metadata={"arm": "B"},
        runner=fake_runner,
    )

    assert outcome.provenance["spec"]["case_id"] == "explicit-case"
    assert outcome.provenance["spec"]["case_metadata"] == {"arm": "B"}
    assert list(outcome.values) == ["x"]


def test_external_case_rejects_invalid_time_interval(tmp_path):
    fmu_path = tmp_path / "case.fmu"
    fmu_path.write_bytes(b"placeholder")

    with pytest.raises(ValueError, match="stop_time"):
        ExternalCaseSpec(fmu_path=fmu_path, start_time=1, stop_time=0)

    with pytest.raises(ValueError, match="FMU path is required"):
        run_fmu_external_case(start_time=0, stop_time=1)


def test_run_fmu_external_case_reports_missing_requested_variable(tmp_path):
    fmu_path = tmp_path / "case.fmu"
    fmu_path.write_bytes(b"placeholder")

    def fake_runner(path, **kwargs):
        kwargs.pop("backend", None)
        return run_fmu_external(path, backend=FakeBackend(), **kwargs)

    with pytest.raises(ExternalAdapterError, match="Missing requested external variable"):
        run_fmu_external_case(
            fmu_path=fmu_path,
            start_time=0,
            stop_time=1,
            requested_outputs=("missing",),
            runner=fake_runner,
        )


@pytest.mark.integration
@pytest.mark.modelica
def test_run_fmu_external_case_with_local_fmu_artifact_smoke():
    pytest.importorskip("fmpy")
    fmus = find_fmus(fmu_search_root())
    if not fmus:
        pytest.skip("No local FMU artifacts available.")

    outcome = run_fmu_external_case(
        fmu_path=fmus[0],
        case_id="smoke-case",
        start_time=0.0,
        stop_time=0.1,
        output_interval=0.05,
        case_metadata={"kind": "smoke"},
    )

    assert isinstance(outcome, ExternalSimulationOutcome)
    assert outcome.provenance["spec"]["case_id"] == "smoke-case"
    assert outcome.provenance["spec"]["case_metadata"] == {"kind": "smoke"}
    assert len(outcome.t) >= 2
    assert outcome.values
    first_series = next(iter(outcome.values.values()))
    assert len(first_series) == len(outcome.t)

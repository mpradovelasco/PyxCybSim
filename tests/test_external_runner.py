from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

import pytest

from core.models_mo.config import fmu_search_root
from core.models_mo.external_adapter import (
    ExternalAdapterError,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.models_mo.external_runner import build_fmu_external_request, run_fmu_external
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
    def __init__(self, result: FMUSimulationResult | None = None):
        self.result = result
        self.requests: list[FMUSimulationRequest] = []

    def simulate(self, request: FMUSimulationRequest) -> FMUSimulationResult:
        self.requests.append(request)
        if self.result is not None:
            return self.result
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
        diagnostics=(FMUDiagnostic(message="fake warning", severity="warning", backend="fake"),),
        provenance={"backend_source": "fake"},
    )


def test_runner_module_imports_without_optional_backends(monkeypatch):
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
            raise AssertionError("runner import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("runner import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_runner")


def test_build_fmu_external_request_normalizes_inputs(tmp_path):
    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"placeholder")

    request = build_fmu_external_request(
        fmu_path,
        start_time=0,
        stop_time=1,
        output_interval=0.25,
        requested_outputs=("x", ExternalVariableRef(external_name="k", name="K")),
        parameter_overrides={"k": 0.1},
        start_value_overrides={"x": 1.0},
        backend_options={"solver": "CVode"},
        label="demo",
    )

    assert request.fmu_path == fmu_path.resolve()
    assert request.start_time == 0.0
    assert request.stop_time == 1.0
    assert request.output_interval == 0.25
    assert request.output_variables == ("x", "k")
    assert request.start_values == {"k": 0.1, "x": 1.0}
    assert request.backend_options["solver"] == "CVode"
    assert request.label == "demo"


def test_build_fmu_external_request_rejects_missing_and_ambiguous_inputs(tmp_path):
    with pytest.raises(FileNotFoundError, match="FMU file not found"):
        build_fmu_external_request(tmp_path / "missing.fmu", start_time=0, stop_time=1)

    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"placeholder")
    with pytest.raises(ValueError, match="output_interval or output_times"):
        build_fmu_external_request(
            fmu_path,
            start_time=0,
            stop_time=1,
            output_interval=0.1,
            output_times=(0, 1),
        )

    with pytest.raises(ValueError, match="must not share keys"):
        build_fmu_external_request(
            fmu_path,
            start_time=0,
            stop_time=1,
            parameter_overrides={"x": 1},
            start_value_overrides={"x": 2},
        )


def test_run_fmu_external_composes_fake_backend_and_adapter(tmp_path):
    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"placeholder")
    backend = FakeBackend()

    outcome = run_fmu_external(
        fmu_path,
        start_time=0,
        stop_time=1,
        output_interval=0.5,
        requested_outputs=("x",),
        parameter_overrides={"k": 0.1},
        label="demo-label",
        provenance={"case": "A"},
        backend=backend,
    )

    assert isinstance(outcome, ExternalSimulationOutcome)
    assert outcome.t == (0.0, 0.5, 1.0)
    assert list(outcome.values) == ["x"]
    assert outcome.values["x"] == (1.0, 0.8, 0.6)
    assert outcome.backend_name == "fake-fmpy"
    assert outcome.model.name == "demo-label"
    assert outcome.provenance["backend_source"] == "fake"
    assert outcome.provenance["spec"] == {"fmu_path": str(fmu_path.resolve()), "case": "A"}
    assert outcome.diagnostics[0].message == "fake warning"

    assert backend.requests[0].output_variables == ("x",)
    assert backend.requests[0].start_values == {"k": 0.1}


def test_run_fmu_external_preserves_requested_alias_with_fake_backend(tmp_path):
    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"placeholder")

    outcome = run_fmu_external(
        fmu_path,
        start_time=0,
        stop_time=1,
        requested_outputs=(ExternalVariableRef(external_name="x", name="CENTRAL", role="state"),),
        backend=FakeBackend(),
    )

    assert list(outcome.values) == ["CENTRAL"]
    assert outcome.values["CENTRAL"] == (1.0, 0.8, 0.6)
    assert outcome.variables[0].external_name == "x"
    assert outcome.variables[0].role == "state"


def test_run_fmu_external_missing_requested_output_is_clear(tmp_path):
    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"placeholder")

    with pytest.raises(ExternalAdapterError, match="Missing requested external variable"):
        run_fmu_external(
            fmu_path,
            start_time=0,
            stop_time=1,
            requested_outputs=("missing",),
            backend=FakeBackend(),
        )


def test_run_fmu_external_reports_missing_fmpy_only_when_invoked(tmp_path, monkeypatch):
    fmu_path = tmp_path / "demo.fmu"
    fmu_path.write_bytes(b"placeholder")
    sys.modules.pop("fmpy", None)
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise ImportError("simulated missing FMPy")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    with pytest.raises(ModuleNotFoundError, match="FMPy is required"):
        run_fmu_external(fmu_path, start_time=0, stop_time=1)


@pytest.mark.integration
@pytest.mark.modelica
def test_run_fmu_external_with_local_fmu_artifact_smoke():
    pytest.importorskip("fmpy")
    fmus = find_fmus(fmu_search_root())
    if not fmus:
        pytest.skip("No local FMU artifacts available.")

    outcome = run_fmu_external(
        fmus[0],
        start_time=0.0,
        stop_time=0.1,
        output_interval=0.05,
    )

    assert isinstance(outcome, ExternalSimulationOutcome)
    assert len(outcome.t) >= 2
    assert outcome.t[0] == pytest.approx(0.0)
    assert outcome.t[-1] == pytest.approx(0.1)
    assert outcome.values
    first_series = next(iter(outcome.values.values()))
    assert len(first_series) == len(outcome.t)

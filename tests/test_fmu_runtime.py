from __future__ import annotations

import builtins
import importlib
import sys
import types
import zipfile
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.sandbox


def _write_minimal_fmu(path: Path) -> None:
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<fmiModelDescription
    fmiVersion="2.0"
    modelName="MinimalModel"
    description="synthetic fixture"
    generationTool="pytest">
  <ModelExchange modelIdentifier="MinimalME"/>
  <DefaultExperiment startTime="0" stopTime="2" tolerance="1e-6" stepSize="0.1"/>
  <ModelVariables>
    <ScalarVariable name="k" valueReference="1" causality="parameter" variability="fixed" initial="exact" description="rate">
      <Real unit="1/s" start="0.5"/>
    </ScalarVariable>
    <ScalarVariable name="x" valueReference="2" causality="output" variability="continuous">
      <Real unit="mol" start="1.0"/>
    </ScalarVariable>
  </ModelVariables>
</fmiModelDescription>
"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("modelDescription.xml", xml)


def test_xml_metadata_inspection_is_backend_independent(tmp_path, monkeypatch):
    fmu_path = tmp_path / "minimal.fmu"
    _write_minimal_fmu(fmu_path)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("XML metadata inspection attempted to import FMPy")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    from core.models_mo.fmu_runtime import inspect_fmu_xml

    metadata = inspect_fmu_xml(fmu_path)

    assert metadata.fmu_path == fmu_path
    assert metadata.model_name == "MinimalModel"
    assert metadata.description == "synthetic fixture"
    assert metadata.fmi_version == "2.0"
    assert metadata.generation_tool == "pytest"
    assert metadata.model_identifier == "MinimalME"
    assert metadata.default_start_time == 0.0
    assert metadata.default_stop_time == 2.0
    assert metadata.default_tolerance == pytest.approx(1e-6)
    assert metadata.default_step_size == pytest.approx(0.1)
    assert metadata.has_model_exchange is True
    assert metadata.has_co_simulation is False
    assert metadata.inspection_source == "xml"
    assert [v.name for v in metadata.variables] == ["k", "x"]
    assert metadata.variables[0].value_reference == 1
    assert metadata.variables[0].causality == "parameter"
    assert metadata.variables[0].variable_type == "Real"
    assert metadata.variables[0].unit == "1/s"
    assert metadata.variables[0].start == "0.5"


def test_backend_neutral_dataclasses_normalize_order_and_mappings(tmp_path):
    from core.models_mo.fmu_runtime import (
        FMUModelMetadata,
        FMUSimulationRequest,
        FMUSimulationResult,
        FMUVariableMetadata,
    )

    fmu_path = tmp_path / "m.fmu"
    variables = (
        FMUVariableMetadata(name="b", index=1),
        FMUVariableMetadata(name="a", index=0),
    )
    metadata = FMUModelMetadata(
        fmu_path=fmu_path,
        model_name="M",
        fmi_version="2.0",
        variables=variables,
        provenance={"source": "test"},
    )
    request = FMUSimulationRequest(
        fmu_path=fmu_path,
        start_values={"k": 1.0},
        output_variables=("a", "b"),
        backend_options={"solver": "CVode"},
    )
    result = FMUSimulationResult(
        time=[0, 1],
        variables={"a": [1.0, 2.0]},
        backend_name="fake",
        fmu_path=fmu_path,
        request=request,
        metadata=metadata,
    )

    assert [v.name for v in metadata.variables] == ["b", "a"]
    assert metadata.provenance["source"] == "test"
    assert request.start_values["k"] == 1.0
    assert request.output_variables == ("a", "b")
    assert result.time == (0.0, 1.0)
    assert result.variables["a"] == (1.0, 2.0)


def test_models_mo_and_fmu_runtime_import_without_fmpy(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.fmu_runtime",
        "core.models_mo.fmu_tools",
        "fmpy",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("import attempted to import FMPy")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.fmu_runtime")
    importlib.import_module("core.models_mo.fmu_tools")


def test_missing_fmpy_is_reported_only_when_backend_is_invoked(tmp_path, monkeypatch):
    from core.models_mo.fmu_runtime import FMPyRuntimeBackend, FMUSimulationRequest

    sys.modules.pop("fmpy", None)
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise ImportError("simulated missing FMPy")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    backend = FMPyRuntimeBackend()
    capabilities = backend.capabilities
    assert capabilities.dependency_available is False
    assert capabilities.can_simulate is False
    assert capabilities.diagnostics

    with pytest.raises(ModuleNotFoundError, match="FMPy is required"):
        backend.simulate(FMUSimulationRequest(fmu_path=tmp_path / "missing.fmu"))


def test_fmpy_backend_normalizes_fake_simulation_result(tmp_path, monkeypatch):
    from core.models_mo.fmu_runtime import FMPyRuntimeBackend, FMUSimulationRequest

    fmu_path = tmp_path / "minimal.fmu"
    _write_minimal_fmu(fmu_path)

    def simulate_fmu(**kwargs):
        assert kwargs["filename"] == str(fmu_path)
        assert kwargs["start_time"] == 0.0
        assert kwargs["stop_time"] == 0.2
        assert kwargs["output"] == ["x"]
        assert kwargs["start_values"] == {"k": 0.5}
        assert kwargs["step_size"] == 0.1
        return np.array([(0.0, 1.0), (0.1, 0.9), (0.2, 0.8)], dtype=[("time", float), ("x", float)])

    fake_fmpy = types.SimpleNamespace(simulate_fmu=simulate_fmu)
    monkeypatch.setitem(sys.modules, "fmpy", fake_fmpy)

    result = FMPyRuntimeBackend().simulate(
        FMUSimulationRequest(
            fmu_path=fmu_path,
            start_time=0.0,
            stop_time=0.2,
            output_interval=0.1,
            start_values={"k": 0.5},
            output_variables=("x",),
        )
    )

    assert result.success is True
    assert result.backend_name == "fmpy"
    assert result.time == (0.0, 0.1, 0.2)
    assert result.variables["x"] == (1.0, 0.9, 0.8)
    assert result.metadata is not None
    assert result.metadata.inspection_source == "xml"

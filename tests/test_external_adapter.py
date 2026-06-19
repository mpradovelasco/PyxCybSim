from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

import pytest

from core.models_mo.external_adapter import (
    ExternalAdapterError,
    ExternalModelRef,
    ExternalSimulationSpec,
    ExternalVariableRef,
    external_model_ref_from_fmu_metadata,
    external_outcome_from_fmu_result,
)
from core.models_mo.fmu_runtime import (
    FMUDiagnostic,
    FMUModelMetadata,
    FMUSimulationRequest,
    FMUSimulationResult,
    FMUVariableMetadata,
)

pytestmark = pytest.mark.sandbox


def _metadata(fmu_path: Path) -> FMUModelMetadata:
    return FMUModelMetadata(
        fmu_path=fmu_path,
        model_name="Demo.Model",
        fmi_version="2.0",
        generation_tool="pytest",
        model_identifier="Demo_Model",
        variables=(
            FMUVariableMetadata(
                name="x",
                index=0,
                value_reference=10,
                causality="output",
                variability="continuous",
                variable_type="Real",
                unit="mol",
                description="amount state exposed as output",
            ),
            FMUVariableMetadata(
                name="k",
                index=1,
                value_reference=20,
                causality="parameter",
                variability="fixed",
                variable_type="Real",
                unit="1/s",
                description="rate constant",
            ),
            FMUVariableMetadata(
                name="u",
                index=2,
                value_reference=30,
                causality="input",
                variability="continuous",
                variable_type="Real",
                unit="mol/s",
            ),
        ),
        has_model_exchange=True,
        has_co_simulation=False,
        provenance={"xml": "synthetic"},
        inspection_source="xml",
    )


def _result(fmu_path: Path, *, success: bool = True) -> FMUSimulationResult:
    request = FMUSimulationRequest(
        fmu_path=fmu_path,
        start_time=0.0,
        stop_time=1.0,
        output_variables=("x", "k"),
    )
    return FMUSimulationResult(
        time=(0.0, 0.5, 1.0),
        variables={
            "x": (1.0, 0.8, 0.6),
            "k": (0.1, 0.1, 0.1),
        },
        backend_name="fmpy",
        fmu_path=fmu_path,
        request=request,
        metadata=_metadata(fmu_path),
        diagnostics=(
            FMUDiagnostic(
                message="minor backend warning",
                severity="warning",
                backend="fmpy",
            ),
        ),
        success=success,
        provenance={"source": "unit-test"},
    )


def test_fmu_result_converts_to_external_outcome_without_backend_invocation(tmp_path):
    fmu_path = tmp_path / "demo.fmu"
    result = _result(fmu_path)

    outcome = external_outcome_from_fmu_result(result)

    assert outcome.t == (0.0, 0.5, 1.0)
    assert list(outcome.values) == ["x", "k"]
    assert outcome.values["x"] == (1.0, 0.8, 0.6)
    assert outcome.backend_name == "fmpy"
    assert outcome.model.artifact_path == fmu_path
    assert outcome.model.name == "Demo.Model"
    assert outcome.provenance["fmu_path"] == str(fmu_path)
    assert outcome.provenance["source"] == "unit-test"
    assert outcome.provenance["metadata_source"] == "xml"
    assert outcome.success is True


def test_variable_metadata_units_roles_and_descriptions_are_preserved(tmp_path):
    outcome = external_outcome_from_fmu_result(_result(tmp_path / "demo.fmu"))

    by_name = {variable.name: variable for variable in outcome.variables}

    assert by_name["x"].external_name == "x"
    assert by_name["x"].role == "output"
    assert by_name["x"].unit == "mol"
    assert by_name["x"].description == "amount state exposed as output"
    assert by_name["x"].value_reference == 10
    assert by_name["k"].role == "parameter"
    assert by_name["k"].unit == "1/s"
    assert outcome.units["x"] == "mol"
    assert outcome.units["k"] == "1/s"


def test_requested_output_filtering_is_deterministic(tmp_path):
    outcome = external_outcome_from_fmu_result(
        _result(tmp_path / "demo.fmu"),
        requested_outputs=("k", "x"),
    )

    assert list(outcome.values) == ["k", "x"]
    assert [variable.name for variable in outcome.variables] == ["k", "x"]


def test_requested_output_can_use_external_variable_alias(tmp_path):
    requested = (
        ExternalVariableRef(
            external_name="x",
            name="CENTRAL_AMOUNT",
            role="state",
            unit="mol",
        ),
    )

    outcome = external_outcome_from_fmu_result(
        _result(tmp_path / "demo.fmu"),
        requested_outputs=requested,
    )

    assert list(outcome.values) == ["CENTRAL_AMOUNT"]
    assert outcome.values["CENTRAL_AMOUNT"] == (1.0, 0.8, 0.6)
    assert outcome.variables[0].external_name == "x"
    assert outcome.variables[0].role == "state"


def test_missing_requested_output_raises_clear_error(tmp_path):
    with pytest.raises(ExternalAdapterError, match="Missing requested external variable"):
        external_outcome_from_fmu_result(
            _result(tmp_path / "demo.fmu"),
            requested_outputs=("missing",),
        )


def test_diagnostics_are_preserved_and_failed_results_are_rejected(tmp_path):
    result = _result(tmp_path / "demo.fmu")
    outcome = external_outcome_from_fmu_result(result)

    assert len(outcome.diagnostics) == 1
    assert outcome.diagnostics[0].message == "minor backend warning"
    assert outcome.diagnostics[0].severity == "warning"
    assert outcome.diagnostics[0].source == "fmu_runtime"

    failed = _result(tmp_path / "demo.fmu", success=False)
    with pytest.raises(ExternalAdapterError, match="unsuccessful FMU simulation") as exc_info:
        external_outcome_from_fmu_result(failed)
    assert exc_info.value.diagnostics[0].message == "minor backend warning"


def test_outcome_rejects_variable_lengths_that_do_not_match_time(tmp_path):
    result = FMUSimulationResult(
        time=(0.0, 1.0),
        variables={"x": (1.0,)},
        backend_name="fake",
        fmu_path=tmp_path / "demo.fmu",
        request=FMUSimulationRequest(fmu_path=tmp_path / "demo.fmu"),
        metadata=_metadata(tmp_path / "demo.fmu"),
    )

    with pytest.raises(ValueError, match="expected 2"):
        external_outcome_from_fmu_result(result)


def test_spec_and_model_ref_provenance_are_preserved(tmp_path):
    fmu_path = tmp_path / "demo.fmu"
    model = ExternalModelRef(
        name="Alias",
        backend_family="fmu",
        artifact_path=fmu_path,
        source_model_name="Demo.Model",
        provenance={"declared": "yes"},
    )
    spec = ExternalSimulationSpec(
        model=model,
        start_time=0,
        stop_time=1,
        requested_outputs=("x",),
        parameter_overrides={"k": 0.2},
        backend_name="fmpy",
        provenance={"case": "A"},
    )

    outcome = external_outcome_from_fmu_result(_result(fmu_path), spec=spec)

    assert outcome.model is model
    assert outcome.spec is spec
    assert outcome.provenance["spec"] == {"case": "A"}
    assert list(outcome.values) == ["x"]
    assert spec.parameter_overrides["k"] == 0.2


def test_external_model_ref_from_fmu_metadata(tmp_path):
    metadata = _metadata(tmp_path / "demo.fmu")

    model = external_model_ref_from_fmu_metadata(metadata)

    assert model.name == "Demo.Model"
    assert model.backend_family == "fmu"
    assert model.artifact_path == metadata.fmu_path
    assert model.source_model_name == "Demo.Model"
    assert model.provenance["inspection_source"] == "xml"


def test_external_adapter_import_is_safe_without_optional_backends(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.external_adapter",
        "fmpy",
        "OMPython",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("adapter import attempted to import FMPy")
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("adapter import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.external_adapter")

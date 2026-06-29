import json

import pytest

from gui.pyxcybsim_workbench.services.simulation_builder_schema import (
    SIMULATION_BUILDER_SCHEMA_VERSION,
    BuilderKind,
    builder_spec_from_json_text,
    builder_spec_from_mapping,
    builder_spec_to_json,
    is_external_builder_kind,
    is_internal_builder_kind,
    is_simulation_builder_path,
)
from gui.pyxcybsim_workbench.services.simulation_builder_service import (
    analyze_simulation_builder_text,
)
from gui.pyxcybsim_workbench.viewmodels.diagnostics import DiagnosticStage

pytestmark = pytest.mark.sandbox


EXPECTED_KINDS = {
    "basic_simulation",
    "simulation_engine",
    "sweep_runner",
    "dosing_dataset",
    "standard_study",
    "external_om",
    "external_fmu",
}


def test_builder_kinds_cover_roadmap_contract() -> None:
    assert {item.value for item in BuilderKind} == EXPECTED_KINDS
    assert is_simulation_builder_path("demo.simulationbuilder.json")
    assert not is_simulation_builder_path("demo.json")
    assert is_internal_builder_kind("basic_simulation")
    assert is_internal_builder_kind(BuilderKind.STANDARD_STUDY)
    assert is_external_builder_kind("external_om")
    assert is_external_builder_kind(BuilderKind.EXTERNAL_FMU)


def test_simulation_builder_round_trips_valid_basic_mapping() -> None:
    data = _builder_mapping()

    result = analyze_simulation_builder_text(json.dumps(data), source_name="demo.simulationbuilder.json")

    assert result.ok
    assert result.spec is not None
    assert result.summary is not None
    assert result.summary.name == "demo_builder"
    assert result.summary.builder_kind == "basic_simulation"
    assert result.summary.model_label == "core.models_py.models.two_comp_depot:make_model"
    assert result.summary.output_names == ("Cp",)
    assert result.diagnostics == ()

    serialized = builder_spec_to_json(result.spec)
    parsed, diagnostics = builder_spec_from_json_text(serialized, source_name="demo.simulationbuilder.json")
    assert diagnostics == ()
    assert parsed is not None
    assert builder_spec_to_json(parsed) == serialized


def test_all_builder_kinds_accept_minimal_structural_sources() -> None:
    for kind in BuilderKind:
        spec, diagnostics = builder_spec_from_mapping(
            _builder_mapping(kind=kind.value),
            source_name=f"{kind.value}.simulationbuilder.json",
        )
        assert diagnostics == ()
        assert spec is not None
        assert spec.kind is kind
        assert spec.schema_version == SIMULATION_BUILDER_SCHEMA_VERSION


def test_invalid_builder_source_reports_structural_diagnostics() -> None:
    data = _builder_mapping()
    data.pop("time")
    data["kind"] = "not_a_kind"
    data["generation"] = {"notebook_path": "demo.txt"}

    result = analyze_simulation_builder_text(json.dumps(data), source_name="bad.simulationbuilder.json")

    assert not result.ok
    assert result.spec is None
    assert result.summary is None
    assert result.diagnostics
    assert all(item.stage is DiagnosticStage.VALIDATION for item in result.diagnostics)
    assert any(item.code == "builder.kind" for item in result.diagnostics)
    assert any(item.code == "builder.missing.time" for item in result.diagnostics)
    assert any(item.code == "builder.generation.python_path" for item in result.diagnostics)
    assert all(not item.has_line and not item.has_column for item in result.diagnostics)


def test_json_parse_error_preserves_json_position() -> None:
    result = analyze_simulation_builder_text('{"schema_version":', source_name="broken.simulationbuilder.json")

    assert not result.ok
    assert result.spec is None
    assert len(result.diagnostics) == 1
    diagnostic = result.diagnostics[0]
    assert diagnostic.stage is DiagnosticStage.PARSE
    assert diagnostic.raw_type == "JSONDecodeError"
    assert diagnostic.has_line
    assert diagnostic.has_column


def _builder_mapping(kind: str = "basic_simulation") -> dict[str, object]:
    data: dict[str, object] = {
        "schema_version": SIMULATION_BUILDER_SCHEMA_VERSION,
        "kind": kind,
        "name": "demo_builder",
        "source": {
            "artifact_role": "simulation_builder",
            "description": "Sandbox source for structural builder validation.",
        },
        "model": {
            "module": "core.models_py.models.two_comp_depot",
            "factory": "make_model",
        },
        "time": {"start": "0 h", "end": "24 h", "dt": "1 h"},
        "parameters": {"CL": "1.2 L/h"},
        "initial": {"Ac": "0 mg"},
        "inputs": {"events": []},
        "outputs": ["Cp"],
        "execution": {"engine": "lin", "backend": "serial"},
        "datasets": [],
        "generation": {
            "python_path": "experiments/builders/demo_builder.py",
            "notebook_path": "experiments/builders/demo_builder.ipynb",
            "metadata": {"generator": "workbench"},
        },
        "metadata": {"purpose": "test"},
    }
    if kind == "sweep_runner":
        data["sweep"] = {"kind": "grid", "values": {"dose": ["10 mg", "30 mg"]}}
    elif kind == "dosing_dataset":
        data["datasets"] = [{"name": "observations", "kind": "long"}]
    elif kind == "standard_study":
        data["study"] = {"levels": []}
    elif kind == "external_om":
        data["model"] = {"model_class": "Cybsim.Examples.TwoComp"}
        data["time"] = {"start_time": 0.0, "stop_time": 24.0, "output_interval": 1.0}
        data["execution"] = {"backend": "openmodelica"}
    elif kind == "external_fmu":
        data["model"] = {"fmu_path": "models/two_comp.fmu"}
        data["time"] = {"start_time": 0.0, "stop_time": 24.0, "output_interval": 1.0}
        data["execution"] = {"backend": "fmpy"}
    return data

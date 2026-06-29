import copy
import json
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.simulation_builder_generation_service import (
    generate_internal_simulation_builder_script,
    plan_internal_simulation_builder_generation,
    summarize_simulation_builder_generation_result,
)
from gui.pyxcybsim_workbench.services.simulation_builder_schema import (
    SIMULATION_BUILDER_SCHEMA_VERSION,
)
from gui.pyxcybsim_workbench.viewmodels.simulation_builder_generation import (
    GeneratedSimulationBuilderArtifactStatus,
    SimulationBuilderGenerationActionStatus,
    SimulationBuilderGenerationFailureKind,
    SimulationBuilderGenerationRequest,
)

pytestmark = pytest.mark.sandbox


def test_internal_builder_generation_plan_does_not_write(tmp_path: Path) -> None:
    source = _write_builder(tmp_path, _builder_mapping())

    result = plan_internal_simulation_builder_generation(
        SimulationBuilderGenerationRequest(path=source, project_root=tmp_path)
    )

    assert result.ok
    assert result.status is SimulationBuilderGenerationActionStatus.PLANNED
    assert result.plan is not None
    assert result.plan.builder_kind == "basic_simulation"
    assert result.plan.generated_path == tmp_path / "experiments" / "builders" / "demo_builder.py"
    assert result.plan.output_status is GeneratedSimulationBuilderArtifactStatus.MISSING
    assert not result.plan.generated_path.exists()
    assert "SimulationManager" in result.plan.script_preview
    assert "BUILDER_SPEC" in result.plan.script_preview
    assert summarize_simulation_builder_generation_result(result)


def test_internal_builder_generation_writes_only_on_explicit_request(tmp_path: Path) -> None:
    source = _write_builder(tmp_path, _builder_mapping(kind="simulation_engine"))

    result = generate_internal_simulation_builder_script(
        SimulationBuilderGenerationRequest(path=source, project_root=tmp_path)
    )

    assert result.ok
    assert result.status is SimulationBuilderGenerationActionStatus.WRITTEN
    assert result.plan is not None
    assert result.plan.generated_path is not None
    assert result.plan.generated_path.exists()
    text = result.plan.generated_path.read_text(encoding="utf-8")
    assert "run_with_declared_engine" in text
    assert "SimulationManagerNL" in text
    assert str(source) in text


def test_internal_builder_generation_protects_existing_script(tmp_path: Path) -> None:
    source = _write_builder(tmp_path, _builder_mapping())
    generated = tmp_path / "experiments" / "builders" / "demo_builder.py"
    generated.parent.mkdir(parents=True, exist_ok=True)
    generated.write_text("# existing\n", encoding="utf-8")

    result = generate_internal_simulation_builder_script(
        SimulationBuilderGenerationRequest(path=source, project_root=tmp_path)
    )

    assert not result.ok
    assert result.status is SimulationBuilderGenerationActionStatus.BLOCKED
    assert result.failure_kind is SimulationBuilderGenerationFailureKind.PROTECTED_OUTPUT
    assert result.plan is not None
    assert result.plan.output_status is GeneratedSimulationBuilderArtifactStatus.OVERWRITE_REQUIRED
    assert generated.read_text(encoding="utf-8") == "# existing\n"


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        ("basic_simulation", "run_basic_simulation"),
        ("simulation_engine", "run_with_declared_engine"),
        ("sweep_runner", "run_sweep"),
        ("dosing_dataset", "build_dataset"),
        ("standard_study", "run_standard_study"),
    ],
)
def test_internal_builder_generation_supports_internal_categories(
    tmp_path: Path,
    kind: str,
    expected: str,
) -> None:
    source = _write_builder(tmp_path, _builder_mapping(kind=kind))

    result = plan_internal_simulation_builder_generation(
        SimulationBuilderGenerationRequest(path=source, project_root=tmp_path)
    )

    assert result.ok
    assert result.plan is not None
    assert result.plan.builder_kind == kind
    assert expected in result.plan.script_preview


def test_internal_builder_generation_blocks_external_builders(tmp_path: Path) -> None:
    source = _write_builder(tmp_path, _builder_mapping(kind="external_om"))

    result = plan_internal_simulation_builder_generation(
        SimulationBuilderGenerationRequest(path=source, project_root=tmp_path)
    )

    assert not result.ok
    assert result.status is SimulationBuilderGenerationActionStatus.BLOCKED
    assert result.failure_kind is SimulationBuilderGenerationFailureKind.INCOMPATIBLE_SOURCE
    assert not (tmp_path / "experiments" / "builders" / "demo_builder.py").exists()


def _write_builder(tmp_path: Path, data: dict[str, object]) -> Path:
    source = tmp_path / "experiments" / "builders" / "demo.simulationbuilder.json"
    source.parent.mkdir(parents=True)
    source.write_text(json.dumps(data), encoding="utf-8")
    return source


def _builder_mapping(kind: str = "basic_simulation") -> dict[str, object]:
    data: dict[str, object] = {
        "schema_version": SIMULATION_BUILDER_SCHEMA_VERSION,
        "kind": kind,
        "name": "demo_builder",
        "source": {"artifact_role": "simulation_builder"},
        "model": {
            "module": "core.models_py.models.two_comp_depot",
            "factory": "make_model",
        },
        "time": {"start": 0.0, "end": 24.0, "dt": 1.0},
        "parameters": {"CL": 1.2},
        "initial": {"Ac": 0.0},
        "inputs": {"events": []},
        "outputs": ["Cp"],
        "execution": {"engine": "lin", "backend": "serial"},
        "datasets": [],
        "generation": {"python_path": "experiments/builders/demo_builder.py"},
        "metadata": {},
    }
    if kind == "simulation_engine":
        execution = copy.deepcopy(data["execution"])
        assert isinstance(execution, dict)
        execution["engine"] = "nl"
        data["execution"] = execution
    elif kind == "sweep_runner":
        data["sweep"] = {"kind": "grid", "name": "dose_grid", "values": {"dose": [10.0, 30.0]}}
    elif kind == "dosing_dataset":
        data["datasets"] = [{"name": "long", "kind": "long"}]
    elif kind == "standard_study":
        data["study"] = {"name": "study_demo", "meta": {"cohort": "base"}}
    elif kind == "external_om":
        data["model"] = {"model_class": "Demo.Model"}
        data["time"] = {"start_time": 0.0, "stop_time": 24.0, "output_interval": 1.0}
    return data

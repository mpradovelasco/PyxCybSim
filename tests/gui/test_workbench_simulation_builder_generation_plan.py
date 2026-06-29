import copy

import pytest

from gui.pyxcybsim_workbench.services.script_generation_service import (
    SCRIPT_GENERATION_SERVICE_NAME,
    plan_script_generation,
)
from gui.pyxcybsim_workbench.services.simulation_builder_schema import (
    SIMULATION_BUILDER_SCHEMA_VERSION,
    builder_spec_from_mapping,
)
from gui.pyxcybsim_workbench.viewmodels.simulation_builder import GenerationArtifactRole

pytestmark = pytest.mark.sandbox


def test_generation_plan_resolves_declared_paths_under_project_root(tmp_path) -> None:
    project_root = tmp_path / "repo"
    source_path = project_root / "experiments" / "builders" / "demo.simulationbuilder.json"
    spec, diagnostics = builder_spec_from_mapping(_builder_mapping(), source_name=str(source_path))

    assert diagnostics == ()
    assert spec is not None

    plan = plan_script_generation(spec, source_path=source_path, project_root=project_root)

    assert plan.builder_name == "demo_builder"
    assert plan.builder_kind == "basic_simulation"
    assert plan.schema_version == SIMULATION_BUILDER_SCHEMA_VERSION
    assert plan.python_artifact.role is GenerationArtifactRole.PYTHON_SCRIPT
    assert plan.python_artifact.path == project_root / "experiments" / "builders" / "demo_builder.py"
    assert plan.python_artifact.required
    assert plan.notebook_artifact is not None
    assert plan.notebook_artifact.path == project_root / "experiments" / "builders" / "demo_builder.ipynb"
    assert not plan.python_artifact.path.exists()
    assert not plan.notebook_artifact.path.exists()
    assert dict(plan.provenance) == {
        "builder_name": "demo_builder",
        "builder_kind": "basic_simulation",
        "schema_version": SIMULATION_BUILDER_SCHEMA_VERSION,
        "source_artifact": str(source_path),
        "generator": SCRIPT_GENERATION_SERVICE_NAME,
        "plan_version": "0.1",
        "generated": True,
        "script_body_generated": False,
        "notebook_body_generated": False,
        "timestamp_policy": "defer_until_artifact_write",
    }


def test_generation_plan_is_deterministic(tmp_path) -> None:
    project_root = tmp_path / "repo"
    source_path = project_root / "builders" / "demo.simulationbuilder.json"
    spec, diagnostics = builder_spec_from_mapping(_builder_mapping(), source_name=str(source_path))

    assert diagnostics == ()
    assert spec is not None

    first = plan_script_generation(spec, source_path=source_path, project_root=project_root)
    second = plan_script_generation(spec, source_path=source_path, project_root=project_root)

    assert first.artifacts == second.artifacts
    assert dict(first.provenance) == dict(second.provenance)


def test_generation_plan_allows_python_only_builder(tmp_path) -> None:
    data = _builder_mapping()
    generation = copy.deepcopy(data["generation"])
    assert isinstance(generation, dict)
    generation.pop("notebook_path")
    data["generation"] = generation
    spec, diagnostics = builder_spec_from_mapping(data, source_name="demo.simulationbuilder.json")

    assert diagnostics == ()
    assert spec is not None

    plan = plan_script_generation(spec, project_root=tmp_path)

    assert len(plan.artifacts) == 1
    assert plan.python_artifact.path == tmp_path / "experiments" / "builders" / "demo_builder.py"
    assert plan.notebook_artifact is None


def _builder_mapping() -> dict[str, object]:
    return {
        "schema_version": SIMULATION_BUILDER_SCHEMA_VERSION,
        "kind": "basic_simulation",
        "name": "demo_builder",
        "source": {"artifact_role": "simulation_builder"},
        "model": {
            "module": "core.models_py.models.two_comp_depot",
            "factory": "make_model",
        },
        "time": {"start": "0 h", "end": "24 h", "dt": "1 h"},
        "parameters": {},
        "initial": {},
        "inputs": {"events": []},
        "outputs": ["Cp"],
        "execution": {"engine": "lin", "backend": "serial"},
        "datasets": [],
        "generation": {
            "python_path": "experiments/builders/demo_builder.py",
            "notebook_path": "experiments/builders/demo_builder.ipynb",
        },
        "metadata": {},
    }

"""Generation-planning services for simulation-builder artifacts."""

from __future__ import annotations

from pathlib import Path

from .simulation_builder_schema import SimulationBuilderSpec
from ..viewmodels.simulation_builder import (
    GenerationArtifactPlan,
    GenerationArtifactRole,
    ScriptGenerationPlan,
)


SCRIPT_GENERATION_SERVICE_NAME = "gui.pyxcybsim_workbench.services.script_generation_service"
SCRIPT_GENERATION_PLAN_VERSION = "0.1"


def plan_script_generation(
    spec: SimulationBuilderSpec,
    *,
    source_path: str | Path | None = None,
    project_root: str | Path | None = None,
) -> ScriptGenerationPlan:
    """Plan derived script/notebook paths without writing generated artifacts."""

    source = None if source_path is None else Path(source_path)
    root = None if project_root is None else Path(project_root)
    artifacts = [
        GenerationArtifactPlan(
            role=GenerationArtifactRole.PYTHON_SCRIPT,
            path=_resolve_artifact_path(spec.generation.python_path, source_path=source, project_root=root),
            source_path=source,
            generated=True,
            required=True,
        )
    ]
    if spec.generation.notebook_path is not None:
        artifacts.append(
            GenerationArtifactPlan(
                role=GenerationArtifactRole.NOTEBOOK,
                path=_resolve_artifact_path(spec.generation.notebook_path, source_path=source, project_root=root),
                source_path=source,
                generated=True,
                required=False,
            )
        )
    provenance = {
        "builder_name": spec.name,
        "builder_kind": spec.kind.value,
        "schema_version": spec.schema_version,
        "source_artifact": None if source is None else str(source),
        "generator": SCRIPT_GENERATION_SERVICE_NAME,
        "plan_version": SCRIPT_GENERATION_PLAN_VERSION,
        "generated": True,
        "script_body_generated": False,
        "notebook_body_generated": False,
        "timestamp_policy": "defer_until_artifact_write",
    }
    return ScriptGenerationPlan(
        builder_name=spec.name,
        builder_kind=spec.kind.value,
        schema_version=spec.schema_version,
        source_path=source,
        artifacts=tuple(artifacts),
        provenance=provenance,
    )


def _resolve_artifact_path(
    path_text: str,
    *,
    source_path: Path | None,
    project_root: Path | None,
) -> Path:
    path = Path(path_text)
    if path.is_absolute():
        return path
    if project_root is not None:
        return project_root / path
    if source_path is not None:
        return source_path.parent / path
    return path

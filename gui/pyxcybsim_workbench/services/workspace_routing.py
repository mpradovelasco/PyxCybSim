"""Workspace routing policy for Workbench artifact opening."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from ..widgets.source_editor import SourceOpeningPlan, plan_source_opening
from .artifact_registry import ArtifactKind
from .source_status import SourceStatus, classify_source_status


class WorkspaceTarget(StrEnum):
    """Primary Workbench surface for an opened artifact."""

    EXPERIMENT = "experiment"
    MODEL = "model"
    BUILDER = "builder"
    MONITOR = "monitor"
    SOURCE_INSPECTOR = "source_inspector"


@dataclass(frozen=True)
class WorkspaceOpeningPlan:
    """Qt-independent route for opening one artifact in the Workbench."""

    path: Path
    target: WorkspaceTarget
    source_opening: SourceOpeningPlan
    message: str

    @property
    def is_workspace_source(self) -> bool:
        """Whether the artifact should be shown in a semantic workspace."""

        return self.target in {WorkspaceTarget.EXPERIMENT, WorkspaceTarget.MODEL}


def plan_workspace_opening(
    path: str | Path,
    *,
    project_root: str | Path | None = None,
    allow_unknown_python_edit: bool = False,
) -> WorkspaceOpeningPlan:
    """Plan the primary visible Workbench target for an artifact."""

    artifact_path = Path(path)
    root = None if project_root is None else Path(project_root)
    opening = plan_source_opening(
        artifact_path,
        project_root=root,
        allow_unknown_python_edit=allow_unknown_python_edit,
    )
    target = _target_for_opening(opening, project_root=root)
    return WorkspaceOpeningPlan(
        path=artifact_path,
        target=target,
        source_opening=opening,
        message=_workspace_message(target=target, opening=opening),
    )


def _target_for_opening(
    opening: SourceOpeningPlan,
    *,
    project_root: Path | None,
) -> WorkspaceTarget:
    kind = opening.artifact_kind
    path = opening.path
    source = opening.authoritative_source_path
    if kind is ArtifactKind.EXPERIMENT_SPEC:
        return WorkspaceTarget.EXPERIMENT
    if kind is ArtifactKind.MODEL_SPEC:
        return WorkspaceTarget.MODEL
    if kind is ArtifactKind.SIMULATION_BUILDER:
        return WorkspaceTarget.BUILDER
    if kind is ArtifactKind.GENERATED_EXPERIMENT_RUNNER:
        return WorkspaceTarget.EXPERIMENT
    if kind is ArtifactKind.GENERATED_MODEL_MODULE:
        return WorkspaceTarget.MODEL
    if kind is ArtifactKind.GENERATED_SIMULATION_BUILDER_SCRIPT:
        return WorkspaceTarget.BUILDER
    if kind is ArtifactKind.GENERATED_NOTEBOOK:
        return _target_from_source(source, project_root=project_root)
    if kind in {ArtifactKind.NOTEBOOK, ArtifactKind.DETACHED_NOTEBOOK}:
        return WorkspaceTarget.EXPERIMENT
    if path.suffix.lower() == ".py" and _is_model_python_path(path, project_root=project_root):
        return WorkspaceTarget.MODEL
    if kind in {
        ArtifactKind.DATASET_OUTPUT,
        ArtifactKind.METRIC_OUTPUT,
        ArtifactKind.SUMMARY_OUTPUT,
        ArtifactKind.EXPORT_OUTPUT,
    }:
        return WorkspaceTarget.MONITOR
    if path.suffix.lower() == ".ipynb" and source is not None:
        return _target_from_source(source, project_root=project_root)
    if (
        opening.editor_plan.source_status.status
        in {SourceStatus.GENERATED, SourceStatus.STALE_GENERATED}
        and source is not None
    ):
        return _target_from_source(source, project_root=project_root)
    return WorkspaceTarget.SOURCE_INSPECTOR


def _is_model_python_path(path: Path, *, project_root: Path | None) -> bool:
    if path.suffix.lower() != ".py":
        return False
    try:
        relative = path.resolve().relative_to(Path(project_root).resolve()) if project_root is not None else path
    except ValueError:
        relative = path
    parts = tuple(part.lower() for part in relative.parts)
    return len(parts) >= 4 and parts[:3] == ("pyxcybsim", "models", "models_py")


def _target_from_source(
    source: Path | None,
    *,
    project_root: Path | None,
) -> WorkspaceTarget:
    if source is None:
        return WorkspaceTarget.SOURCE_INSPECTOR
    source = Path(source)
    suffix = source.suffix.lower()
    if suffix == ".experimentspec":
        return WorkspaceTarget.EXPERIMENT
    if suffix == ".modelspec":
        return WorkspaceTarget.MODEL
    if source.name.lower().endswith(".simulationbuilder.json"):
        return WorkspaceTarget.BUILDER
    nested_source = classify_source_status(source, project_root=project_root).source_path
    if nested_source is not None and nested_source != source:
        return _target_from_source(nested_source, project_root=project_root)
    return WorkspaceTarget.SOURCE_INSPECTOR


def _workspace_message(
    *,
    target: WorkspaceTarget,
    opening: SourceOpeningPlan,
) -> str:
    if target is WorkspaceTarget.EXPERIMENT:
        return "Opened in Experiment workspace."
    if target is WorkspaceTarget.MODEL:
        return "Opened in Model workspace."
    if target is WorkspaceTarget.BUILDER:
        return "Opened in Builder/Source inspector."
    if target is WorkspaceTarget.MONITOR:
        return "Opened as Monitor inspection artifact."
    return opening.message

"""External editor command planning.

This service only builds command arguments. Launching a process belongs to a
future GUI/platform adapter.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from ..settings import WorkbenchSettings
from .source_status import SourceStatusInfo, classify_source_status


@dataclass(frozen=True)
class ExternalEditorRequest:
    """A planned external editor invocation."""

    command: tuple[str, ...]
    paths: tuple[Path, ...]

    @property
    def argv(self) -> tuple[str, ...]:
        """Full argument vector suitable for subprocess APIs."""

        return (*self.command, *(str(path) for path in self.paths))


@dataclass(frozen=True)
class ExternalEditorArtifactRequest:
    """External editor plan plus source-protection metadata for one artifact."""

    editor_request: ExternalEditorRequest
    source_status: SourceStatusInfo

    @property
    def argv(self) -> tuple[str, ...]:
        """Full argument vector for the planned request."""

        return self.editor_request.argv

    @property
    def paths(self) -> tuple[Path, ...]:
        """Artifact paths included in the planned request."""

        return self.editor_request.paths

    @property
    def read_only_recommended(self) -> bool:
        """Whether the GUI should present this artifact as protected."""

        return not self.source_status.is_editable_source


def build_external_editor_request(
    paths: Iterable[str | Path],
    *,
    settings: WorkbenchSettings | None = None,
) -> ExternalEditorRequest:
    """Build, but do not execute, an external editor request."""

    active_settings = settings or WorkbenchSettings()
    normalized_paths = tuple(Path(path) for path in paths)
    if not normalized_paths:
        raise ValueError("At least one path is required to open an external editor.")
    return ExternalEditorRequest(
        command=active_settings.external_editor_command,
        paths=normalized_paths,
    )


def build_external_editor_artifact_request(
    path: str | Path,
    *,
    settings: WorkbenchSettings | None = None,
    project_root: str | Path | None = None,
) -> ExternalEditorArtifactRequest:
    """Plan opening one artifact externally without launching the editor."""

    artifact_path = Path(path)
    status = classify_source_status(
        artifact_path,
        project_root=None if project_root is None else Path(project_root),
    )
    return ExternalEditorArtifactRequest(
        editor_request=build_external_editor_request((artifact_path,), settings=settings),
        source_status=status,
    )

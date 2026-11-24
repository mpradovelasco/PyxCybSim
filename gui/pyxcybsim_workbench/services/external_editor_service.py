"""External editor command planning and controlled launch adapters."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from core.config.paths import is_inside_installation

from ..settings import WorkbenchSettings
from .artifact_registry import ArtifactKind, classify_artifact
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
    artifact_kind: ArtifactKind = ArtifactKind.UNKNOWN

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

        if self.artifact_kind in {ArtifactKind.NOTEBOOK, ArtifactKind.DETACHED_NOTEBOOK}:
            return False
        return not self.source_status.is_editable_source


@dataclass(frozen=True)
class ExternalEditorLaunchResult:
    """Result of attempting to launch an external editor."""

    ok: bool
    argv: tuple[str, ...]
    message: str
    error: str = ""


@dataclass(frozen=True)
class DetachedCopyResult:
    """Result of creating a user-owned detached artifact copy."""

    ok: bool
    source_path: Path
    detached_path: Path | None
    message: str
    error: str = ""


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
        artifact_kind=classify_artifact(
            artifact_path,
            project_root=None if project_root is None else Path(project_root),
        ),
    )


def resolve_external_editor_command(command: Iterable[str]) -> tuple[str, ...] | None:
    """Resolve an external-editor command to an executable argv prefix."""

    command_tuple = tuple(str(part) for part in command)
    if not command_tuple:
        return None
    executable = command_tuple[0]
    if Path(executable).is_absolute() and Path(executable).exists():
        return command_tuple
    resolved = shutil.which(executable)
    if resolved is not None:
        return (resolved, *command_tuple[1:])
    if executable.lower() == "code":
        for candidate in ("code.cmd", "code.exe"):
            resolved = shutil.which(candidate)
            if resolved is not None:
                return (resolved, *command_tuple[1:])
    return None


def launch_external_editor_request(
    request: ExternalEditorRequest,
    *,
    launcher=None,
) -> ExternalEditorLaunchResult:
    """Launch an external editor request through a controlled adapter."""

    if any(is_inside_installation(path) for path in request.paths):
        message = "Open installed sources in Workbench or create an editable working copy."
        return ExternalEditorLaunchResult(ok=False, argv=request.argv, message=message, error=message)
    missing = tuple(path for path in request.paths if not path.exists())
    if missing:
        return ExternalEditorLaunchResult(
            ok=False,
            argv=request.argv,
            message="External editor launch skipped; file is missing: " + str(missing[0]),
            error=f"missing file: {missing[0]}",
        )
    command = resolve_external_editor_command(request.command)
    if command is None:
        argv = request.argv
        return ExternalEditorLaunchResult(
            ok=False,
            argv=argv,
            message=(
                "External editor command was not found. "
                "Install VS Code command-line support or configure WorkbenchSettings."
            ),
            error=f"command not found: {request.command[0]}",
        )
    argv = (*command, *(str(path) for path in request.paths))
    active_launcher = launcher or subprocess.Popen
    try:
        active_launcher(list(argv))
    except OSError as exc:
        return ExternalEditorLaunchResult(
            ok=False,
            argv=argv,
            message=f"External editor launch failed: {exc}",
            error=str(exc),
        )
    return ExternalEditorLaunchResult(
        ok=True,
        argv=argv,
        message="External editor launched.",
    )


def launch_external_editor_artifact(
    path: str | Path,
    *,
    settings: WorkbenchSettings | None = None,
    project_root: str | Path | None = None,
    launcher=None,
) -> tuple[ExternalEditorArtifactRequest, ExternalEditorLaunchResult]:
    """Build and launch an external-editor request for one artifact."""

    request = build_external_editor_artifact_request(
        path,
        settings=settings,
        project_root=project_root,
    )
    return request, launch_external_editor_request(
        request.editor_request,
        launcher=launcher,
    )


def detached_copy_path(path: str | Path) -> Path:
    """Return the first available detached-copy path for an artifact."""

    source = Path(path)
    base = source.with_name(f"{source.stem}__detached{source.suffix}")
    if not base.exists():
        return base
    counter = 2
    while True:
        candidate = source.with_name(f"{source.stem}__detached_{counter}{source.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def create_detached_copy(
    path: str | Path,
    *,
    authoritative_source: str | Path | None = None,
) -> DetachedCopyResult:
    """Create a detached user-owned copy without mutating the source artifact."""

    source = Path(path)
    if is_inside_installation(source):
        message = "Create an editable working copy outside the installation."
        return DetachedCopyResult(
            ok=False, source_path=source, detached_path=None, message=message, error=message
        )
    if source.suffix.lower() == ".ipynb":
        from .notebook_document_service import detach_notebook_copy

        result = detach_notebook_copy(source, authoritative_source=authoritative_source)
        return DetachedCopyResult(
            ok=result.ok,
            source_path=result.source_path,
            detached_path=result.detached_path,
            message=result.message,
            error=result.error,
        )
    target = detached_copy_path(source)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    except OSError as exc:
        return DetachedCopyResult(
            ok=False,
            source_path=source,
            detached_path=None,
            message=f"Detached copy could not be created: {exc}",
            error=str(exc),
        )
    return DetachedCopyResult(
        ok=True,
        source_path=source,
        detached_path=target,
        message=f"Detached copy created: {target}",
    )

"""Project context of a declarative source file.

A source file belongs to the *owning project*: the nearest ancestor of its folder
that is marked as a project root, or the file's own folder when no ancestor is
marked. A distributed installation is never a project. The context depends only
on the source path and the filesystem, so the Workbench, generated runners,
notebooks and the shipped Python all derive the same one.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from core.config import paths as _paths

#: Markers that identify a directory as a project root, in reporting order.
PROJECT_CONFIG_MARKER = Path(".pyxcybsim") / "config.json"
PROJECT_MARKERS = (PROJECT_CONFIG_MARKER, Path("pyproject.toml"))

#: Why a specification can have no project context, for diagnostics.
NO_PROJECT_REASON = (
    "it was not read from a file, its source name is not an existing file, or its "
    "project would be inside the PyxCybSim installation"
)


class ProjectContextError(ValueError):
    """Raised when a declared relative path has no project to resolve against."""


@dataclass(frozen=True)
class ProjectContext:
    """The project that owns one declarative source file."""

    root: Path
    source_path: Path
    marker: str | None

    @property
    def derivation(self) -> str:
        """Human-readable account of how ``root`` was chosen."""

        if self.marker is None:
            return (
                f"the folder of {self.source_path.name} "
                "(no .pyxcybsim/config.json or pyproject.toml above it)"
            )
        return f"nearest folder containing {self.marker}"

    def as_provenance(self) -> dict[str, str | None]:
        return {
            "project_root": str(self.root),
            "project_marker": self.marker,
            "source_path": str(self.source_path),
        }


def project_marker(directory: str | Path) -> str | None:
    """Return the marker that makes ``directory`` a project root, if any."""

    directory = Path(directory)
    denied = None
    for marker in PROJECT_MARKERS:
        try:
            if (directory / marker).exists():
                return marker.as_posix()
        except PermissionError as exc:
            denied = exc
    if denied is not None:
        # A readable marker in this directory proves ownership independently
        # of protected settings. Without one, keep the denial rather than
        # looking for a different owning project higher up the tree.
        raise denied
    return None


def is_project_root(directory: str | Path) -> bool:
    """Return whether ``directory`` itself satisfies the project-root criterion."""

    return project_marker(directory) is not None


def owning_project_root(path: str | Path) -> tuple[Path, str | None]:
    """Return the nearest marked ancestor of ``path`` and its marker.

    ``path`` may be a file or a folder. Without a marked ancestor the answer is
    the folder itself, with marker ``None``.
    """

    start = Path(path).resolve()
    current = start if start.is_dir() else start.parent
    for candidate in (current, *current.parents):
        marker = project_marker(candidate)
        if marker is not None:
            return candidate, marker
    return current, None


def project_context_for_source(source: str | Path | None) -> ProjectContext | None:
    """Derive the owning project of a declarative source file.

    Returns ``None`` when there is no source path, when its folder does not
    exist, or when the owning project would be inside a distributed
    installation. A relative source counts only when it names an existing file
    (as when a file was just read through that path): a bare label such as
    ``"inline"`` never derives a project from the process working directory.
    """

    if source is None or str(source).strip() == "":
        return None
    try:
        declared = Path(source).expanduser()
        if not declared.is_absolute() and not declared.is_file():
            return None
        source_path = declared.resolve()
    except (OSError, RuntimeError, ValueError):
        return None
    if not source_path.parent.is_dir():
        return None
    root, marker = owning_project_root(source_path.parent)
    if _paths.is_inside_installation(root):
        return None
    return ProjectContext(root=root, source_path=source_path, marker=marker)


def project_context_for_spec(spec: object) -> ProjectContext | None:
    """Derive the owning project of a parsed specification.

    The absolute ``source_path`` recorded when the file was read wins, so a
    specification read through a relative path keeps its project when the
    working directory changes later; ``source_name`` is the fallback.
    """

    source = getattr(spec, "source_path", None) or getattr(spec, "source_name", None)
    return project_context_for_source(source)


def fallback_project_root() -> Path | None:
    """Base for declared relative paths of a source-less specification.

    In a source checkout that is the repository root, as it always was. A
    distributed installation has no such base: it is never a project.
    """

    if _paths.installation_root() is not None:
        return None
    return _paths.PROJECT_ROOT


def resolve_declared_path(
    value: str | Path,
    *,
    context: ProjectContext | None,
    what: str,
) -> Path:
    """Resolve a path declared by an `.experimentspec` against its project.

    Absolute paths are kept. Relative paths are joined to the owning project
    root, or to :func:`fallback_project_root` when the specification has no
    source file.
    """

    path = Path(value).expanduser()
    if path.is_absolute():
        return path.resolve()
    base = context.root if context is not None else fallback_project_root()
    if base is None:
        raise ProjectContextError(
            f"Relative {what} {str(value)!r} cannot be resolved: the experiment "
            f"specification has no project ({NO_PROJECT_REASON}), and the PyxCybSim "
            "installation is never used as one. Declare an absolute path or run the "
            "specification from its file in a project outside the installation."
        )
    return (base / path).resolve()


def project_base(context: ProjectContext | None, *, what: str) -> Path:
    """Return the project root used for a derived default location."""

    if context is not None:
        return context.root
    base = fallback_project_root()
    if base is None:
        raise ProjectContextError(
            f"The default {what} cannot be chosen: the experiment specification has "
            f"no project ({NO_PROJECT_REASON}), and the PyxCybSim installation is "
            "never used as one."
        )
    return base


__all__ = [
    "NO_PROJECT_REASON",
    "PROJECT_CONFIG_MARKER",
    "PROJECT_MARKERS",
    "ProjectContext",
    "ProjectContextError",
    "fallback_project_root",
    "is_project_root",
    "owning_project_root",
    "project_base",
    "project_context_for_source",
    "project_context_for_spec",
    "project_marker",
    "resolve_declared_path",
]

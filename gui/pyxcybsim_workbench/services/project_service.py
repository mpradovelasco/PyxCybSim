"""Project-root discovery for the Workbench."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


PROJECT_MARKERS = ("pyproject.toml", ".git")


class ProjectRootNotFoundError(FileNotFoundError):
    """Raised when a PyxCybSim project root cannot be found."""


@dataclass(frozen=True)
class ProjectContext:
    """Resolved project context for Workbench services."""

    root: Path

    @property
    def pyproject_path(self) -> Path:
        """Path to the project metadata file."""

        return self.root / "pyproject.toml"


def find_project_root(start: str | Path) -> Path | None:
    """Walk upward from a file or directory looking for project markers."""

    current = Path(start).resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        if all((candidate / marker).exists() for marker in PROJECT_MARKERS):
            return candidate
        if (candidate / "pyproject.toml").exists() and (candidate / "core").is_dir():
            return candidate
    return None


def open_project(start: str | Path) -> ProjectContext:
    """Resolve a project root or raise a user-facing error."""

    root = find_project_root(start)
    if root is None:
        raise ProjectRootNotFoundError(f"No PyxCybSim project root found from {start!s}")
    return ProjectContext(root=root)


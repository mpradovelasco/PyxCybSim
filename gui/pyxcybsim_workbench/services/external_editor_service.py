"""External editor command planning.

This service only builds command arguments. Launching a process belongs to a
future GUI/platform adapter.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from ..settings import WorkbenchSettings


@dataclass(frozen=True)
class ExternalEditorRequest:
    """A planned external editor invocation."""

    command: tuple[str, ...]
    paths: tuple[Path, ...]

    @property
    def argv(self) -> tuple[str, ...]:
        """Full argument vector suitable for subprocess APIs."""

        return (*self.command, *(str(path) for path in self.paths))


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


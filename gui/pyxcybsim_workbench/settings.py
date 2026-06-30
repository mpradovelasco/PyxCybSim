"""Non-Qt Workbench settings DTOs."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .modes import WorkbenchMode


def _normalize_command(command: str | Iterable[str]) -> tuple[str, ...]:
    if isinstance(command, str):
        stripped = command.strip()
        if not stripped:
            raise ValueError("External editor command cannot be empty.")
        return (stripped,)
    normalized = tuple(str(part) for part in command)
    if not normalized or not normalized[0].strip():
        raise ValueError("External editor command cannot be empty.")
    return normalized


@dataclass(frozen=True)
class WorkbenchSettings:
    """Settings shared by non-Qt services and future GUI adapters."""

    mode: WorkbenchMode = WorkbenchMode.STANDARD
    external_editor_command: tuple[str, ...] = ("code",)
    splash_image_path: Path | None = None
    splash_max_width: int = 640
    splash_max_height: int = 360
    recent_projects: tuple[Path, ...] = field(default_factory=tuple)

    @classmethod
    def create(
        cls,
        *,
        mode: str | WorkbenchMode = WorkbenchMode.STANDARD,
        external_editor_command: str | Iterable[str] = ("code",),
        splash_image_path: str | Path | None = None,
        splash_max_width: int = 640,
        splash_max_height: int = 360,
        recent_projects: Iterable[str | Path] = (),
    ) -> "WorkbenchSettings":
        """Build normalized settings from primitive values."""

        return cls(
            mode=WorkbenchMode.parse(mode),
            external_editor_command=_normalize_command(external_editor_command),
            splash_image_path=None if splash_image_path is None else Path(splash_image_path),
            splash_max_width=splash_max_width,
            splash_max_height=splash_max_height,
            recent_projects=tuple(Path(path) for path in recent_projects),
        )

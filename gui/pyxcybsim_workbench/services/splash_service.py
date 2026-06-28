"""Splash image path resolution."""

from __future__ import annotations

from pathlib import Path

from ..settings import WorkbenchSettings


def resolve_splash_image(
    *,
    settings: WorkbenchSettings | None = None,
    default_path: str | Path | None = None,
) -> Path | None:
    """Return the first configured splash image path that exists."""

    active_settings = settings or WorkbenchSettings()
    candidates: list[Path] = []
    if active_settings.splash_image_path is not None:
        candidates.append(active_settings.splash_image_path)
    if default_path is not None:
        candidates.append(Path(default_path))

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate
    return None


"""Splash-screen helpers for the optional GUI shell."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.splash_service import resolve_splash_image
from ..settings import WorkbenchSettings


def default_splash_path() -> Path:
    """Return the conventional default splash image path."""

    splash_dir = Path(__file__).resolve().parents[1] / "resources" / "splash"
    conventional = splash_dir / "splash.png"
    if conventional.exists():
        return conventional
    for suffix in ("*.png", "*.jpg", "*.jpeg"):
        candidates = sorted(splash_dir.glob(suffix), key=lambda path: path.name.lower())
        if candidates:
            return candidates[0]
    return conventional


def create_splash_screen(
    *,
    settings: WorkbenchSettings | None = None,
    default_path: str | Path | None = None,
) -> Any | None:
    """Create a QSplashScreen when a valid image exists, otherwise return ``None``."""

    image_path = resolve_splash_image(
        settings=settings,
        default_path=default_splash_path() if default_path is None else default_path,
    )
    if image_path is None:
        return None

    require_qt_runtime()
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QSplashScreen

    pixmap = QPixmap(str(image_path))
    if pixmap.isNull():
        return None
    splash = QSplashScreen(pixmap)
    splash.setObjectName("workbench_splash")
    return splash

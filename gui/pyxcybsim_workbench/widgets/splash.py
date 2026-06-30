"""Splash-screen helpers for the optional GUI shell."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..app import require_qt_runtime
from ..services.splash_service import resolve_splash_image
from ..settings import WorkbenchSettings


DEFAULT_SPLASH_MAX_WIDTH = 640
DEFAULT_SPLASH_MAX_HEIGHT = 360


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
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QSplashScreen

    pixmap = QPixmap(str(image_path))
    if pixmap.isNull():
        return None
    active_settings = settings or WorkbenchSettings()
    max_width = max(1, int(active_settings.splash_max_width or DEFAULT_SPLASH_MAX_WIDTH))
    max_height = max(1, int(active_settings.splash_max_height or DEFAULT_SPLASH_MAX_HEIGHT))
    if pixmap.width() > max_width or pixmap.height() > max_height:
        pixmap = pixmap.scaled(
            max_width,
            max_height,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    splash = QSplashScreen(pixmap)
    splash.setObjectName("workbench_splash")
    splash.setProperty("splash_max_width", max_width)
    splash.setProperty("splash_max_height", max_height)
    return splash

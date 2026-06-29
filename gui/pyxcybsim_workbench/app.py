"""Application boundary for the optional PySide6 Workbench shell."""

from __future__ import annotations

import importlib
import importlib.util
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .settings import WorkbenchSettings


class MissingGuiRuntimeError(RuntimeError):
    """Raised when the optional GUI runtime is not installed or cannot load."""


def is_qt_available() -> bool:
    """Return whether the optional PySide6 package can be found."""

    return importlib.util.find_spec("PySide6") is not None


def require_qt_runtime() -> Any:
    """Return ``PySide6.QtWidgets`` or raise a clear user-facing error."""

    if not is_qt_available():
        raise MissingGuiRuntimeError(
            "PySide6 is required to launch the PyxCybSim Workbench GUI. "
            "Install the optional gui extra or provide PySide6 in the active environment."
        )
    try:
        return importlib.import_module("PySide6.QtWidgets")
    except Exception as exc:  # pragma: no cover - depends on local Qt/DLL state
        raise MissingGuiRuntimeError(
            "PySide6 was found but could not be loaded by the active Python environment."
        ) from exc


def create_application(argv: Sequence[str] | None = None) -> Any:
    """Create or reuse the QApplication instance."""

    QtWidgets = require_qt_runtime()
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication(list(argv or []))
    app.setApplicationName("PyxCybSim Workbench")
    app.setOrganizationName("PyxCybSim")
    return app


def create_workbench_window(
    *,
    settings: WorkbenchSettings | None = None,
    project_root: str | Path | None = None,
) -> Any:
    """Build the main Workbench window without showing it."""

    from .main_window import create_main_window

    return create_main_window(settings=settings, project_root=project_root)


def run(
    argv: Sequence[str] | None = None,
    *,
    settings: WorkbenchSettings | None = None,
    project_root: str | Path | None = None,
) -> int:
    """Launch the Workbench shell and enter the Qt event loop."""

    app = create_application(argv)
    from .widgets.splash import create_splash_screen

    splash = create_splash_screen(settings=settings)
    if splash is not None:
        splash.show()
        app.processEvents()

    window = create_workbench_window(settings=settings, project_root=project_root)
    window.show()
    if splash is not None:
        splash.finish(window)
    return int(app.exec())


def main(argv: Sequence[str] | None = None) -> int:
    """Console-script compatible entrypoint."""

    try:
        return run(sys.argv if argv is None else argv)
    except MissingGuiRuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2


__all__ = [
    "MissingGuiRuntimeError",
    "create_application",
    "create_workbench_window",
    "is_qt_available",
    "main",
    "require_qt_runtime",
    "run",
]

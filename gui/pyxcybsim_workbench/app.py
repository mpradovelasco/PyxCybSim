"""Application boundary for the optional PySide6 Workbench shell."""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from core import __version__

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
    explicit_project_root: bool = False,
    workspace_agent_binding=None,
) -> Any:
    """Build the main Workbench window without showing it."""

    from .main_window import create_main_window

    window = create_main_window(
        settings=settings,
        project_root=project_root,
        explicit_project_root=explicit_project_root,
        workspace_agent_binding=workspace_agent_binding,
    )
    if sys.platform == "win32":
        menu = window.menuBar().addMenu("Codex")
        action = menu.addAction("Optional Codex runtime…")
        action.setObjectName("codex_optional_runtime")
        action.triggered.connect(lambda: _manage_codex_runtime(window))
        if workspace_agent_binding is None:
            action = menu.addAction("Use Codex-managed authentication…", lambda: _open_managed_project(window, settings))
            action.setObjectName("codex_managed_workspace")
    return window


def _managed_binding(project, executable=None, **options):
    from .services.codex_connection import load_managed_retries, load_runtime_preference
    from .services.codex_local_runtime import (
        LocalCodexRuntime,
        codex_runtime_summary,
        inspect_codex_runtime,
    )

    availability = inspect_codex_runtime(executable=executable or load_runtime_preference(), project=project)
    if availability.executable is None:
        raise ValueError(codex_runtime_summary(availability) + " Use Optional Codex runtime in the Codex menu.")
    if options.get("retries") is None:
        options["retries"] = "native" if options.get("rehearsal") else load_managed_retries()
    return LocalCodexRuntime(availability.executable, None).managed_binding(project, **options)


def _open_managed_project(window, settings):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

    from core.llm.state import StateError

    chosen = QFileDialog.getExistingDirectory(window, "Choose a Codex workspace", str(window.property("project_root")))
    if not chosen:
        return
    root = Path(chosen).resolve()
    try:
        binding = _managed_binding(root)
        project = create_workbench_window(settings=settings, project_root=root, explicit_project_root=True,
                                          workspace_agent_binding=binding)
    except (OSError, ValueError, StateError) as error:
        QMessageBox.warning(window, "Codex", str(error))
        return
    project.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    app = QApplication.instance()
    projects = getattr(app, "_pyxcybsim_project_windows", None)
    if projects is None:
        projects = app._pyxcybsim_project_windows = {}
    key = id(project)
    projects[key] = project
    project.destroyed.connect(lambda: projects.pop(key, None))
    project.show()


def _manage_codex_runtime(window):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    from core.llm.state import StateError

    from .services.codex_connection import load_runtime_preference, save_runtime_preference
    from .services.codex_local_runtime import codex_runtime_summary, inspect_codex_runtime

    configured = load_runtime_preference()
    dialog = QMessageBox(window)
    dialog.setWindowTitle("Optional Codex runtime")
    dialog.setTextFormat(Qt.TextFormat.PlainText)
    dialog.setInformativeText(
        "Install Codex separately. Workbench can run without it. Open this dialog again to check for changes.")
    choose = dialog.addButton("Choose local runtime…", QMessageBox.ButtonRole.ActionRole)
    forget = dialog.addButton("Clear selection", QMessageBox.ButtonRole.ActionRole)
    forget.setEnabled(configured is not None)
    close = dialog.addButton(QMessageBox.StandardButton.Close)
    dialog.setDefaultButton(close)
    project = window.property("project_root")
    project = Path(project).resolve() if project else None
    try:
        availability = inspect_codex_runtime(executable=configured, project=project)
        dialog.setText(codex_runtime_summary(availability))
        dialog.exec()
        if dialog.clickedButton() is forget:
            save_runtime_preference(None)
            window.statusBar().showMessage("Codex runtime selection cleared.")
        elif dialog.clickedButton() is choose:
            chosen, _ = QFileDialog.getOpenFileName(window, "Select the Codex executable", "", "Executables (*.exe)")
            if chosen:
                availability = inspect_codex_runtime(executable=chosen, project=project)
                if availability.executable is None:
                    QMessageBox.warning(window, "Codex runtime", codex_runtime_summary(availability))
                else:
                    save_runtime_preference(availability.executable)
                    window.statusBar().showMessage("Verified external Codex runtime selected.")
    except (OSError, ValueError, StateError) as error:
        QMessageBox.warning(window, "Codex runtime", str(error))


def _require_installed_workbench():
    from core.config.paths import distribution_root, installation_tree_root

    installed = installation_tree_root()
    if (sys.platform != "win32" or not sys.flags.isolated or installed is None
            or distribution_root() != installed / "app"
            or Path(__file__).resolve().parents[2] != installed / "app"
            or Path(sys.executable).resolve() != installed / "python" / "python.exe"):
        raise ValueError("The installed pilot requires the embedded Windows Workbench runtime.")
    return installed


def installed_fixture_binding(project_root, *, auth, registration, runtime, actor, project_policy):
    """Bind an explicitly provisioned synthetic session to the installed Workbench entry point."""
    from .services.codex_siwc import SiwcFixtureWorkspace

    _require_installed_workbench()
    if getattr(runtime, "ordinary_pilot", None) is not None:
        raise ValueError("The synthetic fixture requires a synthetic runtime.")
    bind = SiwcFixtureWorkspace.provisioned_projects(
        auth, registration, runtime, actor, project_policy, prompt_families=("experimentspec",))
    binding = bind(Path(project_root).resolve(strict=True))
    if binding is None:
        raise ValueError("The synthetic ordinary fixture requires an explicitly provisioned project.")
    return binding


def installed_d1_binding(*, auth, registration, runtime, actor):
    """Bind one measured external copy from the installed, provisioned D1 entry point."""
    from dataclasses import replace

    from .services.codex_d1_pilot import D1Admission, README
    from .services.codex_siwc import SiwcFixtureWorkspace

    _require_installed_workbench()
    pilot = getattr(runtime, "ordinary_pilot", None)
    if type(pilot) is not D1Admission:
        raise ValueError("siwc_d1_managed_admission_required")
    with pilot.pinned_inputs():
        review = tuple(path for path, _ in pilot.inventory) + (README,)
        binding = SiwcFixtureWorkspace.binding(auth, registration, runtime, pilot.root, review, offline_actor=actor)
        return replace(binding, prompt_families=("experimentspec",))


def run(
    argv: Sequence[str] | None = None,
    *,
    settings: WorkbenchSettings | None = None,
    project_root: str | Path | None = None,
    explicit_project_root: bool = False,
    no_splash: bool = False,
    workspace_agent_binding=None,
) -> int:
    """Launch the Workbench shell and enter the Qt event loop."""

    app = create_application(argv)
    splash = None
    if not no_splash:
        from .widgets.splash import create_splash_screen

        splash = create_splash_screen(settings=settings)
    if splash is not None:
        splash.show()
        app.processEvents()

    window = create_workbench_window(
        settings=settings,
        project_root=project_root,
        explicit_project_root=explicit_project_root,
        workspace_agent_binding=workspace_agent_binding,
    )
    window.show()
    if splash is not None:
        splash.finish(window)
    return int(app.exec())


def main(argv: Sequence[str] | None = None) -> int:
    """Console-script compatible entrypoint."""

    args = list(sys.argv[1:] if argv is None else argv)
    parser = _build_arg_parser()
    try:
        parsed = parser.parse_args(args)
    except SystemExit as exc:
        return int(exc.code or 0)

    # Explicitness comes from the parser (the option has no default), never
    # from comparing the resolved path with the cwd. The window always gets a
    # concrete folder, as it did when the option defaulted to the cwd.
    explicit_project_root = parsed.project_root is not None
    project_root = parsed.project_root.resolve() if explicit_project_root else Path.cwd()
    managed = parsed.codex_managed or parsed.codex_managed_rehearsal
    if not (managed or parsed.codex_offline) and (parsed.codex_sandbox is not None
                                                  or parsed.codex_approval is not None or parsed.codex_science
                                                  or parsed.codex_retries is not None):
        print("Native Codex policy and science options require a native Codex route.", file=sys.stderr)
        return 2
    if parsed.codex_siwc_d1:
        if explicit_project_root or parsed.codex_runtime or parsed.codex_local_port is not None or parsed.codex_review_path:
            print("Provisioned D1 takes its project and runtime from the Windows authority file.", file=sys.stderr)
            return 2
        from .services.siwc_installed_pilot import run_d1_from_authority
        return run_d1_from_authority()
    form = parsed.codex_siwc_pilot or parsed.codex_siwc_preflight
    if form is not None:
        if (not parsed.codex_runtime or explicit_project_root or parsed.codex_local_port is not None
                or parsed.codex_review_path):
            print("The installed pilot requires its pinned runtime and creates its own synthetic project.", file=sys.stderr)
            return 2
        from .services.siwc_installed_pilot import run_installed_pilot
        return run_installed_pilot(form, parsed.codex_runtime, preflight_only=bool(parsed.codex_siwc_preflight))
    binding = None
    if managed:
        if not explicit_project_root or parsed.codex_local_port is not None:
            print("Codex-managed requires an explicit project and no synthetic provider port.", file=sys.stderr)
            return 2
        from core.llm.state import StateError

        try:
            binding = _managed_binding(project_root, parsed.codex_runtime, paths=parsed.codex_review_path or (),
                                       sandbox=parsed.codex_sandbox or "workspace-write",
                                       approval=parsed.codex_approval or "on-request",
                                       science=parsed.codex_science,
                                       retries=parsed.codex_retries,
                                       rehearsal=parsed.codex_managed_rehearsal)
        except (OSError, ValueError, StateError) as error:
            print(str(error), file=sys.stderr)
            return 2
    elif parsed.codex_offline:
        if not (explicit_project_root and parsed.codex_local_port):
            print("Offline Codex requires an explicit project and synthetic provider port.",
                  file=sys.stderr)
            return 2
        from core.llm.state import StateError

        from .services.codex_connection import load_runtime_preference
        from .services.codex_local_runtime import (
            LocalCodexRuntime,
            codex_runtime_summary,
            inspect_codex_runtime,
        )

        try:
            availability = inspect_codex_runtime(
                executable=parsed.codex_runtime or load_runtime_preference(), project=project_root)
            if availability.executable is None:
                print(codex_runtime_summary(availability), file=sys.stderr)
                return 2
            binding = LocalCodexRuntime(availability.executable, parsed.codex_local_port).native_offline_binding(
                project_root, parsed.codex_review_path or (), sandbox=parsed.codex_sandbox or "workspace-write",
                approval=parsed.codex_approval or "on-request", science=parsed.codex_science,
                retries=parsed.codex_retries or "native")
        except (OSError, ValueError, StateError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
    elif parsed.codex_runtime or parsed.codex_local_port is not None or parsed.codex_review_path:
        if not (explicit_project_root and parsed.codex_runtime and parsed.codex_local_port
                and parsed.codex_review_path):
            print("Local Codex requires --project-root, --codex-runtime, --codex-local-port "
                  "and at least one --codex-review-path.", file=sys.stderr)
            return 2
        from .services.codex_local_runtime import LocalCodexRuntime

        try:
            binding = LocalCodexRuntime(parsed.codex_runtime, parsed.codex_local_port).binding(
                project_root, parsed.codex_review_path)
        except (OSError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
    try:
        return run(
            ["pyxcybsim-workbench", *args],
            project_root=project_root,
            explicit_project_root=explicit_project_root,
            no_splash=parsed.no_splash,
            workspace_agent_binding=binding,
        )
    except MissingGuiRuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyxcybsim-workbench",
        description="Launch the PyxCybSim Workbench GUI.",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=None,
        help=(
            "Project folder to open. Defaults to the current working directory. A "
            "folder named here is marked as a PyxCybSim project: "
            ".pyxcybsim/config.json is created if absent (never overwritten, never "
            "inside the installation)."
        ),
    )
    parser.add_argument(
        "--no-splash",
        action="store_true",
        help="Launch the Workbench without showing a splash screen.",
    )
    parser.add_argument("--codex-runtime", type=Path, help="Pinned Codex executable for the workspace agent.")
    pilot = parser.add_mutually_exclusive_group()
    pilot.add_argument("--codex-managed", action="store_true", help="Use Codex-managed ChatGPT authentication.")
    pilot.add_argument("--codex-managed-rehearsal", action="store_true", help="Inspect Codex-managed without dispatch.")
    pilot.add_argument("--codex-offline", action="store_true", help="Use native Codex with a synthetic provider.")
    pilot.add_argument("--codex-siwc-pilot", choices=("D1", "D2"), help="Run the installed synthetic SIWC pilot.")
    pilot.add_argument("--codex-siwc-preflight", choices=("D1", "D2"), help="Check pilot readiness before login.")
    pilot.add_argument("--codex-siwc-d1", action="store_true", help="Open the explicitly provisioned D1 SIWC pilot.")
    parser.add_argument("--codex-local-port", type=int, help="Port of an explicitly authorized loopback provider.")
    parser.add_argument("--codex-review-path", type=Path, action="append",
                        help="Project-relative file or expected new file to review. Repeat for other paths.")
    parser.add_argument("--codex-sandbox", choices=("read-only", "workspace-write"),
                        help="Native Codex sandbox for --codex-offline.")
    parser.add_argument("--codex-approval", choices=("on-request", "untrusted", "never"),
                        help="Native Codex approval policy for --codex-offline.")
    parser.add_argument("--codex-science", action="store_true",
                        help="Register optional scientific tools for --codex-offline.")
    parser.add_argument("--codex-retries", choices=("native", "finite", "off"),
                        help="Select Codex retries for a new connection. 'off' requires a synthetic provider.")
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


__all__ = [
    "MissingGuiRuntimeError",
    "create_application",
    "create_workbench_window",
    "is_qt_available",
    "main",
    "require_qt_runtime",
    "run",
]

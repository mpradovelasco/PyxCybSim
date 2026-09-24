"""Follow-up #4, G4: an explicitly supplied `--project-root` marks that folder as a project.

Refines, and does not replace, the Phase 2 guarded-creation policy:
- `--project-root` omitted: the implicit cwd is never marked (Phase 2 unchanged);
- `--project-root` supplied: `.pyxcybsim/config.json` is created in that existing
  folder if absent, never overwritten, never inside the installation;
- startup stays the single creation trigger.
Explicitness is carried from the argument parser, never inferred by comparing
the resolved path with the cwd.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.config import paths as config_paths
from gui.pyxcybsim_workbench import WorkbenchSettings, app
from gui.pyxcybsim_workbench.services.workbench_config_service import (
    CONFIG_RELATIVE_PATH,
    ensure_workbench_config,
)

pytestmark = pytest.mark.sandbox


@pytest.fixture
def launched(monkeypatch: pytest.MonkeyPatch):
    """Run `app.main` without Qt; return the keyword arguments `run` received."""

    calls: list[dict] = []

    def fake_run(argv, **kwargs):
        calls.append(kwargs)
        return 0

    monkeypatch.setattr(app, "run", fake_run)

    def launch(*argv: str) -> dict:
        assert app.main(list(argv)) == 0
        return calls[-1]

    return launch


def _startup(kwargs: dict):
    """What startup does with the launch arguments (the main window's own call)."""

    root = Path(kwargs["project_root"] or Path.cwd()).resolve()
    return root, ensure_workbench_config(root, explicit_project_root=kwargs["explicit_project_root"])


def test_explicit_project_root_marks_that_folder(launched, tmp_path: Path) -> None:
    project = tmp_path / "my_project"
    project.mkdir()

    kwargs = launched("--project-root", str(project))
    assert kwargs["explicit_project_root"] is True
    root, config = _startup(kwargs)

    assert root == project.resolve()
    data = json.loads((project / CONFIG_RELATIVE_PATH).read_text(encoding="utf-8"))
    assert data["notebook"]["cell_width_chars"] == 88
    assert config.loaded and not config.diagnostics


def test_explicit_dot_is_explicit_too(launched, tmp_path: Path, monkeypatch) -> None:
    project = tmp_path / "here"
    project.mkdir()
    monkeypatch.chdir(project)

    kwargs = launched("--project-root", ".")
    # Explicit because it was typed, although it resolves to the cwd.
    assert kwargs["explicit_project_root"] is True
    # The window receives the resolved folder, so the tree is labelled with its name.
    assert kwargs["project_root"] == project.resolve()
    _startup(kwargs)
    assert (project / CONFIG_RELATIVE_PATH).is_file()


def test_omitted_project_root_never_marks_the_cwd(launched, tmp_path: Path, monkeypatch) -> None:
    cwd = tmp_path / "some_cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)

    kwargs = launched()
    # Review F1: the window still receives the concrete cwd, as before G4, so the
    # project tree, workbench_ui.json and workspace routing see a real root.
    assert kwargs["project_root"] == Path.cwd()
    assert kwargs["explicit_project_root"] is False
    root, config = _startup(kwargs)

    assert root == cwd.resolve()
    assert not (cwd / ".pyxcybsim").exists()
    assert "not identifiable as a project root" in config.diagnostics[0]


def test_start_menu_like_cwd_is_never_marked(launched, tmp_path: Path, monkeypatch) -> None:
    """A shortcut starts in the installation folder with no arguments."""

    install = (tmp_path / "Programs" / "PyxCybSim").resolve()
    install.mkdir(parents=True)
    monkeypatch.setattr(config_paths, "installation_root", lambda: install)
    monkeypatch.chdir(install)

    kwargs = launched()
    assert kwargs["explicit_project_root"] is False
    _startup(kwargs)
    assert not (install / ".pyxcybsim").exists()


def test_existing_config_is_never_overwritten(launched, tmp_path: Path) -> None:
    project = tmp_path / "configured"
    config_file = project / CONFIG_RELATIVE_PATH
    config_file.parent.mkdir(parents=True)
    original = '{"workbench": {"theme": {"name": "dark"}}}\n'
    config_file.write_text(original, encoding="utf-8")

    _root, config = _startup(launched("--project-root", str(project)))

    assert config_file.read_text(encoding="utf-8") == original
    assert config.theme.name == "dark"


@pytest.fixture
def distributed_tree(tmp_path: Path, monkeypatch):
    """The real D1/D2 layout: packages in <root>/app beside <root>/python/python.exe.

    `installation_root()` is patched to exactly what it returns there (`<root>/app`,
    the directory holding `core/`), not to the tree root.
    """

    root = (tmp_path / "PyxCybSim Workbench").resolve()
    for folder in ("app/core", "app/models", "python", "native"):
        (root / folder).mkdir(parents=True)
    (root / "python" / "python.exe").write_bytes(b"")
    (root / "PyxCybSim-Workbench.cmd").write_text("@echo off\n", encoding="utf-8")
    monkeypatch.setattr(config_paths, "installation_root", lambda: root / "app")
    return root


@pytest.mark.parametrize("inside", [".", "python", "native", "app", "app/models"])
def test_explicit_folder_anywhere_in_the_installed_tree_is_not_marked(
    launched, distributed_tree: Path, inside: str
) -> None:
    """Review F3: the boundary is the whole installed tree, not only `app/`."""

    target = distributed_tree / inside

    _root, config = _startup(launched("--project-root", str(target)))

    assert not list(distributed_tree.rglob(".pyxcybsim"))
    assert "inside the PyxCybSim installation" in config.diagnostics[0]


def test_a_project_beside_the_installation_is_still_marked(
    launched, distributed_tree: Path
) -> None:
    beside = distributed_tree.parent / "my_project"
    beside.mkdir()

    _startup(launched("--project-root", str(beside)))

    assert (beside / CONFIG_RELATIVE_PATH).is_file()


def test_start_menu_cwd_in_the_real_install_layout_is_never_marked(
    launched, distributed_tree: Path, monkeypatch
) -> None:
    monkeypatch.chdir(distributed_tree)  # Inno's shortcut: WorkingDir {app}, no arguments

    kwargs = launched()
    assert kwargs["explicit_project_root"] is False
    _startup(kwargs)
    assert not list(distributed_tree.rglob(".pyxcybsim"))


@pytest.mark.parametrize("inside", [".", "app", "app/models"])
def test_explicit_folder_inside_the_installation_is_not_marked(
    launched, tmp_path: Path, monkeypatch, inside: str
) -> None:
    install = (tmp_path / "PyxCybSim-portable").resolve()
    target = install / inside
    target.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(config_paths, "installation_root", lambda: install)

    _root, config = _startup(launched("--project-root", str(target)))

    assert not list(install.rglob(".pyxcybsim"))
    assert "inside the PyxCybSim installation" in config.diagnostics[0]


def test_explicit_missing_folder_is_not_created(launched, tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist"

    _root, config = _startup(launched("--project-root", str(missing)))

    assert not missing.exists()
    assert "does not exist" in config.diagnostics[0]


def test_explicit_path_that_is_a_file_is_reported_as_not_a_directory(launched, tmp_path) -> None:
    """Review round 1: an existing non-directory is not reported as missing."""

    not_a_folder = tmp_path / "notes.txt"
    not_a_folder.write_text("x", encoding="utf-8")

    _root, config = _startup(launched("--project-root", str(not_a_folder)))

    assert not_a_folder.read_text(encoding="utf-8") == "x"
    assert "is not a directory" in config.diagnostics[0]
    assert "does not exist" not in config.diagnostics[0]


def test_creation_never_overwrites_a_config_written_concurrently(
    launched, tmp_path: Path, monkeypatch
) -> None:
    """Review round 1: creation is exclusive; a racing starter's config is kept."""

    project = tmp_path / "raced"
    project.mkdir()
    config_file = project / CONFIG_RELATIVE_PATH
    racer = '{"workbench": {"theme": {"name": "dark"}}}\n'
    real_exists = Path.exists

    def exists_then_race(self: Path, *args, **kwargs) -> bool:
        # The first look sees no config; another starter writes it right after.
        result = real_exists(self, *args, **kwargs)
        if self == config_file and not result and not real_exists(config_file.parent):
            config_file.parent.mkdir(parents=True)
            config_file.write_text(racer, encoding="utf-8")
        return result

    monkeypatch.setattr(Path, "exists", exists_then_race)
    _root, config = _startup(launched("--project-root", str(project)))
    monkeypatch.undo()

    assert config_file.read_text(encoding="utf-8") == racer
    assert config.theme.name == "dark"


def _link_dir(link: Path, target: Path) -> None:
    import subprocess
    import sys

    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        if sys.platform != "win32":
            raise
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True,
                       capture_output=True)


def test_a_linked_pyxcybsim_folder_is_never_written_through(launched, tmp_path: Path) -> None:
    """Review round 1: a symlink or junction at .pyxcybsim cannot redirect the write."""

    project = tmp_path / "linked_project"
    project.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    _link_dir(project / ".pyxcybsim", elsewhere)

    _root, config = _startup(launched("--project-root", str(project)))

    assert list(elsewhere.iterdir()) == []
    assert "link" in config.diagnostics[0]


def test_a_junction_at_pyxcybsim_is_refused(launched, tmp_path: Path) -> None:
    """Review F5: a Windows junction specifically (not a symlink)."""

    import subprocess
    import sys

    if sys.platform != "win32":
        pytest.skip("junctions are a Windows construct")
    project = tmp_path / "junction_project"
    project.mkdir()
    elsewhere = tmp_path / "junction_target"
    elsewhere.mkdir()
    subprocess.run(["cmd", "/c", "mklink", "/J", str(project / ".pyxcybsim"), str(elsewhere)],
                   check=True, capture_output=True)
    assert not (project / ".pyxcybsim").is_symlink()  # the case a symlink test cannot cover

    _root, config = _startup(launched("--project-root", str(project)))

    assert list(elsewhere.iterdir()) == []
    assert "link" in config.diagnostics[0]


def _symlink_or_skip(link: Path, target: Path, *, directory: bool) -> None:
    try:
        link.symlink_to(target, target_is_directory=directory)
    except OSError as exc:
        pytest.skip(f"symlinks need privilege on this host: {exc}")


def test_a_directory_symlink_at_pyxcybsim_is_refused(launched, tmp_path: Path) -> None:
    project = tmp_path / "symlink_project"
    project.mkdir()
    elsewhere = tmp_path / "symlink_target"
    elsewhere.mkdir()
    _symlink_or_skip(project / ".pyxcybsim", elsewhere, directory=True)

    _root, config = _startup(launched("--project-root", str(project)))

    assert list(elsewhere.iterdir()) == []
    assert "link" in config.diagnostics[0]


def test_a_dangling_config_symlink_is_refused(launched, tmp_path: Path) -> None:
    project = tmp_path / "dangling_project"
    (project / ".pyxcybsim").mkdir(parents=True)
    target = tmp_path / "outside" / "config.json"  # does not exist
    _symlink_or_skip(project / CONFIG_RELATIVE_PATH, target, directory=False)

    _root, config = _startup(launched("--project-root", str(project)))

    assert not target.exists()
    assert "link" in config.diagnostics[0]


def test_pyxcybsim_existing_as_a_file_is_reported(launched, tmp_path: Path) -> None:
    """Review F2: a failing mkdir is diagnosed, not mistaken for a racing starter."""

    project = tmp_path / "file_marker"
    project.mkdir()
    (project / ".pyxcybsim").write_text("not a folder", encoding="utf-8")

    _root, config = _startup(launched("--project-root", str(project)))

    assert (project / ".pyxcybsim").read_text(encoding="utf-8") == "not a folder"
    assert config.diagnostics and "Unable to create Workbench config" in config.diagnostics[0]


def test_a_failed_write_whose_cleanup_also_fails_never_crashes_startup(
    launched, tmp_path: Path, monkeypatch
) -> None:
    """Review F4: the cleanup of a half-created file is best effort."""

    project = tmp_path / "failing_write"
    project.mkdir()
    real_open = Path.open

    class _FailingHandle:
        def __init__(self, handle):
            self._handle = handle

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self._handle.close()
            return False

        def write(self, _text):
            raise OSError("disk full")

    def open_then_fail(self: Path, mode: str = "r", *args, **kwargs):
        handle = real_open(self, mode, *args, **kwargs)
        return _FailingHandle(handle) if "x" in mode else handle

    def unlink_refused(self: Path, missing_ok: bool = False):
        raise PermissionError("[WinError 32] held open by another process")

    monkeypatch.setattr(Path, "open", open_then_fail)
    monkeypatch.setattr(Path, "unlink", unlink_refused)
    root, config = _startup(launched("--project-root", str(project)))
    monkeypatch.undo()

    assert "Unable to create Workbench config" in config.diagnostics[0]
    assert "disk full" in config.diagnostics[0]


def test_programmatic_callers_keep_the_guarded_policy(tmp_path: Path) -> None:
    """Only the CLI supplies explicitness; a caller passing a root is not explicit."""

    config = ensure_workbench_config(tmp_path)

    assert not (tmp_path / ".pyxcybsim").exists()
    assert "not identifiable as a project root" in config.diagnostics[0]


def test_main_window_passes_explicitness_to_startup_creation(monkeypatch, tmp_path: Path) -> None:
    from gui.pyxcybsim_workbench import main_window

    seen: list[bool] = []
    real = main_window.ensure_workbench_config

    def spy(root, *, explicit_project_root=False):
        seen.append(explicit_project_root)
        return real(root, explicit_project_root=explicit_project_root)

    monkeypatch.setattr(main_window, "ensure_workbench_config", spy)
    if not app.is_qt_available():
        pytest.skip("PySide6 is not available in this environment")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings

    # Per-user window settings go to a scratch folder, as in the import-smoke tests.
    settings_root = tmp_path / "qt-settings"
    settings_root.mkdir()
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(settings_root))
    app.create_application(["test"])
    project = tmp_path / "window_project"
    project.mkdir()
    window = app.create_workbench_window(
        settings=WorkbenchSettings.create(), project_root=project, explicit_project_root=True
    )
    try:
        assert seen == [True]
        assert (project / CONFIG_RELATIVE_PATH).is_file()
    finally:
        window.close()

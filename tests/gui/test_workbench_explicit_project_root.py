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
    _startup(kwargs)
    assert (project / CONFIG_RELATIVE_PATH).is_file()


def test_omitted_project_root_never_marks_the_cwd(launched, tmp_path: Path, monkeypatch) -> None:
    cwd = tmp_path / "some_cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)

    kwargs = launched()
    assert kwargs["project_root"] is None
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

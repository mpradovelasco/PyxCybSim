from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.modes import WorkbenchMode
from gui.pyxcybsim_workbench.services.external_editor_service import build_external_editor_request
from gui.pyxcybsim_workbench.services.splash_service import resolve_splash_image
from gui.pyxcybsim_workbench.settings import WorkbenchSettings

pytestmark = pytest.mark.sandbox


def test_settings_normalize_mode_editor_and_splash_path(tmp_path: Path) -> None:
    splash = tmp_path / "splash.png"
    settings = WorkbenchSettings.create(
        mode="advanced",
        external_editor_command=("code", "--reuse-window"),
        splash_image_path=splash,
        recent_projects=[tmp_path],
    )

    assert settings.mode is WorkbenchMode.ADVANCED
    assert settings.mode.can_detach_generated_artifacts
    assert not settings.mode.can_edit_generated_artifacts
    assert settings.external_editor_command == ("code", "--reuse-window")
    assert settings.splash_image_path == splash
    assert settings.recent_projects == (tmp_path,)


def test_settings_reject_empty_external_editor_command() -> None:
    with pytest.raises(ValueError, match="External editor command"):
        WorkbenchSettings.create(external_editor_command="")


def test_external_editor_service_builds_command_without_launching(tmp_path: Path) -> None:
    file_path = tmp_path / "case.py"
    settings = WorkbenchSettings.create(external_editor_command=("code", "--reuse-window"))

    request = build_external_editor_request([file_path], settings=settings)

    assert request.command == ("code", "--reuse-window")
    assert request.paths == (file_path,)
    assert request.argv == ("code", "--reuse-window", str(file_path))


def test_splash_service_prefers_existing_user_path(tmp_path: Path) -> None:
    splash = tmp_path / "splash.png"
    default = tmp_path / "default.png"
    splash.write_bytes(b"fake image")
    default.write_bytes(b"default")
    settings = WorkbenchSettings.create(splash_image_path=splash)

    assert resolve_splash_image(settings=settings, default_path=default) == splash


def test_splash_service_returns_none_for_missing_paths(tmp_path: Path) -> None:
    settings = WorkbenchSettings.create(splash_image_path=tmp_path / "missing.png")

    assert resolve_splash_image(settings=settings, default_path=tmp_path / "default.png") is None

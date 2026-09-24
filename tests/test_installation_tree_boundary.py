"""The installation boundary is the whole installed tree (G4 review F3).

In D1/D2 the packages live in ``<root>/app`` beside the embedded runtime
``<root>/python/python.exe``. ``installation_root()`` is ``<root>/app`` there, but
upgrades replace and uninstall removes all of ``<root>``, so every guard that asks
"is this inside the installation?" (generation defaults, the owning-project rule,
G4 project marking) must see ``<root>``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from core.config import paths as config_paths
from core.config.project_context import project_context_for_source

pytestmark = pytest.mark.sandbox


@pytest.fixture
def d1_layout(tmp_path: Path, monkeypatch) -> Path:
    root = (tmp_path / "PyxCybSim-1.2.0-portable").resolve()
    for folder in ("app/core", "python", "native"):
        (root / folder).mkdir(parents=True)
    (root / "python" / "python.exe").write_bytes(b"")
    monkeypatch.setattr(config_paths, "installation_root", lambda: root / "app")
    return root


def test_the_distributed_tree_root_is_the_installation(d1_layout: Path) -> None:
    assert config_paths.installation_tree_root() == d1_layout
    for inside in (d1_layout, d1_layout / "python", d1_layout / "native", d1_layout / "app" / "core"):
        assert config_paths.is_inside_installation(inside), inside
    assert not config_paths.is_inside_installation(d1_layout.parent / "user_project")


def test_a_spec_anywhere_in_the_installed_tree_has_no_project(d1_layout: Path) -> None:
    (d1_layout / "experiments").mkdir()
    (d1_layout / ".pyxcybsim").mkdir()
    (d1_layout / ".pyxcybsim" / "config.json").write_text("{}", encoding="utf-8")
    assert project_context_for_source(d1_layout / "experiments" / "case.experimentspec") is None


def test_a_plain_non_checkout_install_keeps_its_package_directory(tmp_path: Path, monkeypatch) -> None:
    """A wheel in site-packages or a `pip --target` folder has no D1/D2 runtime beside it."""

    target = (tmp_path / "target").resolve()
    (target / "core").mkdir(parents=True)
    monkeypatch.setattr(config_paths, "installation_root", lambda: target)
    assert config_paths.installation_tree_root() == target
    assert config_paths.is_inside_installation(target / "core")
    assert not config_paths.is_inside_installation(tmp_path / "elsewhere")


def test_a_source_checkout_has_no_installation() -> None:
    assert config_paths.installation_root() is None
    assert config_paths.installation_tree_root() is None
    assert not config_paths.is_inside_installation(Path.cwd())

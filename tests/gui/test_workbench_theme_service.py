import json
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.theme_service import build_theme_application_plan
from gui.pyxcybsim_workbench.services.workbench_config_service import (
    CONFIG_RELATIVE_PATH,
    ensure_workbench_config,
    load_workbench_config,
    save_workbench_appearance,
    save_workbench_theme_name,
)

pytestmark = pytest.mark.sandbox


def test_workbench_config_uses_phase7_defaults_when_missing(tmp_path: Path) -> None:
    config = load_workbench_config(tmp_path)
    plan = build_theme_application_plan(config)

    assert config.config_path == tmp_path / CONFIG_RELATIVE_PATH
    assert not config.loaded
    assert config.theme.name == "light"
    assert config.feedback.auto_open_lower_panel is True
    assert config.feedback.auto_select_diagnostics_on_error is True
    assert plan.name == "light"
    assert plan.accent_color == "#2f6db3"
    assert plan.tree_row_height == 22
    assert "QMenuBar" in plan.stylesheet
    assert "#2f6db3" in plan.stylesheet


def test_workbench_config_creates_backward_compatible_default_file(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    config = ensure_workbench_config(tmp_path)
    data = json.loads((tmp_path / CONFIG_RELATIVE_PATH).read_text(encoding="utf-8"))

    assert config.loaded
    assert data["notebook"]["cell_width_chars"] == 88
    assert data["workbench"]["theme"]["name"] == "light"
    assert data["workbench"]["fonts"]["editor_point_size"] == 10
    assert data["workbench"]["feedback"]["auto_open_lower_panel"] is True


def test_workbench_config_creation_is_guarded_for_unidentifiable_root(tmp_path: Path) -> None:
    """ensure_workbench_config must not scatter .pyxcybsim/ into an arbitrary directory."""

    config = ensure_workbench_config(tmp_path)

    assert not (tmp_path / CONFIG_RELATIVE_PATH).exists()
    assert not config.loaded
    assert config.diagnostics
    assert "not identifiable as a project root" in config.diagnostics[0]
    assert config.theme.name == "light"


def test_workbench_config_creation_reports_diagnostic_when_write_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A refused write must yield defaults plus a diagnostic, never a startup failure."""

    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    real_open = Path.open

    def _refuse_exclusive_create(self: Path, mode: str = "r", *args: object, **kwargs: object):
        # Creation is exclusive (mode "x", follow-up #4 G4 review); refuse exactly that write.
        if "x" in mode:
            raise OSError("permission denied")
        return real_open(self, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", _refuse_exclusive_create)

    config = ensure_workbench_config(tmp_path)

    assert not (tmp_path / CONFIG_RELATIVE_PATH).exists()
    assert not config.loaded
    assert config.diagnostics
    assert "Unable to create Workbench config" in config.diagnostics[0]
    assert config.theme.name == "light"


def test_workbench_config_loads_project_local_theme_fonts_and_feedback(
    tmp_path: Path,
) -> None:
    config_path = tmp_path / CONFIG_RELATIVE_PATH
    config_path.parent.mkdir(parents=True)
    config_path.write_text(
        json.dumps(
            {
                "notebook": {"cell_width_chars": 92},
                "workbench": {
                    "theme": {
                        "name": "dark",
                        "accent_color": "#3b82f6",
                        "dark": {
                            "panel_background": "#252526",
                            "workspace_background": "#1e1e1e",
                            "border": "#3c3c3c",
                            "soft_border": "#2d2d30",
                        },
                    },
                    "fonts": {
                        "menu_point_size": 11,
                        "tree_point_size": 12,
                        "editor_point_size": 13,
                        "notebook_point_size": 14,
                    },
                    "layout": {"tree_row_height": 26, "panel_border_radius": 5},
                    "feedback": {
                        "auto_open_lower_panel": False,
                        "auto_select_diagnostics_on_error": False,
                    },
                },
            }
        ),
        encoding="utf-8",
    )

    config = load_workbench_config(tmp_path)
    plan = build_theme_application_plan(config)

    assert config.diagnostics == ()
    assert config.notebook.cell_width_chars == 92
    assert config.theme.name == "dark"
    assert config.theme.accent_color == "#3b82f6"
    assert config.fonts.menu_point_size == 11
    assert config.fonts.notebook_point_size == 14
    assert config.layout.tree_row_height == 26
    assert config.feedback.auto_open_lower_panel is False
    assert config.feedback.auto_select_diagnostics_on_error is False
    assert plan.name == "dark"
    assert "#1e1e1e" in plan.stylesheet
    assert "font-size: 11pt" in plan.stylesheet


def test_dark_theme_covers_notebook_cells_and_mdi_titlebar(tmp_path: Path) -> None:
    config = save_workbench_theme_name(tmp_path, "dark")
    plan = build_theme_application_plan(config)

    assert plan.name == "dark"
    assert "QListWidget#notebook_cell_list" in plan.stylesheet
    assert "QFrame#notebook_cell_block[selected_cell=\"true\"]" in plan.stylesheet
    assert "QWidget#notebook_cell_output_area" in plan.stylesheet
    assert "QWidget#document_mdi_title_bar" in plan.stylesheet
    assert "QToolButton#document_mdi_minimize_button" in plan.stylesheet
    assert "QMdiSubWindow::titlebar" in plan.stylesheet


def test_workbench_config_falls_back_on_malformed_json(tmp_path: Path) -> None:
    config_path = tmp_path / CONFIG_RELATIVE_PATH
    config_path.parent.mkdir(parents=True)
    config_path.write_text("{invalid json", encoding="utf-8")

    config = load_workbench_config(tmp_path)
    plan = build_theme_application_plan(config)

    assert config.diagnostics
    assert "Invalid Workbench config" in config.diagnostics[0]
    assert config.theme.name == "light"
    assert plan.name == "light"


def test_theme_switch_persistence_preserves_unrelated_config(tmp_path: Path) -> None:
    config_path = tmp_path / CONFIG_RELATIVE_PATH
    config_path.parent.mkdir(parents=True)
    config_path.write_text(
        json.dumps(
            {
                "custom": {"keep": True},
                "notebook": {"cell_width_chars": 94},
                "workbench": {"fonts": {"menu_point_size": 10}},
            }
        ),
        encoding="utf-8",
    )

    config = save_workbench_theme_name(tmp_path, "dark")
    data = json.loads(config_path.read_text(encoding="utf-8"))
    plan = build_theme_application_plan(config)

    assert config.diagnostics == ()
    assert config.theme.name == "dark"
    assert config.notebook.cell_width_chars == 94
    assert data["custom"]["keep"] is True
    assert data["workbench"]["theme"]["name"] == "dark"
    assert plan.name == "dark"
    assert "#1e1e1e" in plan.stylesheet


def test_appearance_settings_persist_theme_fonts_and_layout(tmp_path: Path) -> None:
    config = save_workbench_appearance(
        tmp_path,
        theme_name="dark",
        accent_color="#3b82f6",
        menu_point_size=10,
        tree_point_size=11,
        editor_point_size=12,
        notebook_point_size=13,
        ui_point_size=9,
        tree_row_height=24,
        panel_border_radius=5,
        panel_spacing=6,
        editor_line_height=18,
    )
    data = json.loads((tmp_path / CONFIG_RELATIVE_PATH).read_text(encoding="utf-8"))
    plan = build_theme_application_plan(config)

    assert config.diagnostics == ()
    assert config.theme.name == "dark"
    assert config.theme.accent_color == "#3b82f6"
    assert config.fonts.tree_point_size == 11
    assert config.fonts.notebook_point_size == 13
    assert config.layout.editor_line_height == 18
    assert data["workbench"]["fonts"]["editor_point_size"] == 12
    assert data["workbench"]["layout"]["panel_spacing"] == 6
    assert "font-size: 10pt" in plan.stylesheet

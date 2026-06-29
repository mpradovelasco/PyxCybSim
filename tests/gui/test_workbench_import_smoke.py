import importlib
import importlib.util
import tomllib
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench import WorkbenchSettings
from gui.pyxcybsim_workbench import app

pytestmark = pytest.mark.sandbox


ROOT = Path(__file__).resolve().parents[2]


def test_non_qt_services_import_without_gui_launch() -> None:
    modules = [
        "gui.pyxcybsim_workbench",
        "gui.pyxcybsim_workbench.settings",
        "gui.pyxcybsim_workbench.services",
        "gui.pyxcybsim_workbench.services.project_service",
        "gui.pyxcybsim_workbench.services.artifact_registry",
        "gui.pyxcybsim_workbench.services.declarative_creation_service",
        "gui.pyxcybsim_workbench.services.declarative_language_service",
        "gui.pyxcybsim_workbench.services.experiment_generation_service",
        "gui.pyxcybsim_workbench.services.experiment_execution_service",
        "gui.pyxcybsim_workbench.services.external_runtime_service",
        "gui.pyxcybsim_workbench.services.external_simulation_builder_service",
        "gui.pyxcybsim_workbench.services.llm_assist_service",
        "gui.pyxcybsim_workbench.services.model_generation_service",
        "gui.pyxcybsim_workbench.services.notebook_generation_service",
        "gui.pyxcybsim_workbench.services.omedit_service",
        "gui.pyxcybsim_workbench.services.plot_service",
        "gui.pyxcybsim_workbench.services.plugin_registry",
        "gui.pyxcybsim_workbench.services.source_status",
        "gui.pyxcybsim_workbench.services.modelspec_service",
        "gui.pyxcybsim_workbench.services.experimentspec_service",
        "gui.pyxcybsim_workbench.services.result_artifact_service",
        "gui.pyxcybsim_workbench.services.simulation_builder_generation_service",
        "gui.pyxcybsim_workbench.services.simulation_builder_schema",
        "gui.pyxcybsim_workbench.viewmodels",
        "gui.pyxcybsim_workbench.viewmodels.declarative_creation",
        "gui.pyxcybsim_workbench.viewmodels.declarative_language",
        "gui.pyxcybsim_workbench.viewmodels.execution",
        "gui.pyxcybsim_workbench.viewmodels.external_simulation_builder",
        "gui.pyxcybsim_workbench.viewmodels.experiment_generation",
        "gui.pyxcybsim_workbench.viewmodels.llm_assist",
        "gui.pyxcybsim_workbench.viewmodels.model_generation",
        "gui.pyxcybsim_workbench.viewmodels.plots",
        "gui.pyxcybsim_workbench.viewmodels.plugin_registry",
        "gui.pyxcybsim_workbench.viewmodels.results",
        "gui.pyxcybsim_workbench.viewmodels.simulation_builder_generation",
        "gui.pyxcybsim_workbench.viewmodels.simulation_builder_widgets",
    ]

    for module in modules:
        importlib.import_module(module)


def test_gui_shell_modules_import_without_constructing_qapplication() -> None:
    modules = [
        "gui.pyxcybsim_workbench.app",
        "gui.pyxcybsim_workbench.actions",
        "gui.pyxcybsim_workbench.docking",
        "gui.pyxcybsim_workbench.main_window",
        "gui.pyxcybsim_workbench.widgets",
        "gui.pyxcybsim_workbench.widgets.declarative_creation_dialogs",
        "gui.pyxcybsim_workbench.widgets.project_tree",
        "gui.pyxcybsim_workbench.widgets.experiment_workspace",
        "gui.pyxcybsim_workbench.widgets.model_workspace",
        "gui.pyxcybsim_workbench.widgets.monitor_workspace",
        "gui.pyxcybsim_workbench.widgets.mode_banner",
        "gui.pyxcybsim_workbench.widgets.plot_viewer",
        "gui.pyxcybsim_workbench.widgets.external_simulation_builder_widgets",
        "gui.pyxcybsim_workbench.widgets.llm_assist",
        "gui.pyxcybsim_workbench.widgets.simulation_builder_widgets",
        "gui.pyxcybsim_workbench.widgets.source_editor",
        "gui.pyxcybsim_workbench.widgets.splash",
        "gui.pyxcybsim_workbench.widgets.tool_registry",
    ]

    for module in modules:
        importlib.import_module(module)


def test_missing_gui_runtime_error_is_user_facing(monkeypatch: pytest.MonkeyPatch) -> None:
    original_find_spec = importlib.util.find_spec

    def fake_find_spec(name: str):
        if name == "PySide6":
            return None
        return original_find_spec(name)

    monkeypatch.setattr(app.importlib.util, "find_spec", fake_find_spec)

    assert not app.is_qt_available()
    with pytest.raises(app.MissingGuiRuntimeError, match="PySide6 is required"):
        app.require_qt_runtime()


def test_optional_gui_extra_is_not_base_dependency() -> None:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    dependencies = data["project"]["dependencies"]
    optional = data["project"]["optional-dependencies"]

    assert not any("PySide6" in dependency for dependency in dependencies)
    assert any("PySide6" in dependency for dependency in optional["gui"])


def test_settings_remain_non_qt() -> None:
    settings = WorkbenchSettings.create(mode="standard")

    assert settings.mode.value == "standard"

import importlib
import importlib.util
import json
import subprocess
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench import WorkbenchSettings, app

pytestmark = pytest.mark.sandbox


ROOT = Path(__file__).resolve().parents[2]


def _prepare_qt_offscreen(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    if not app.is_qt_available():
        pytest.skip("PySide6 is not available in this environment")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings

    settings_root = tmp_path / "qt-settings"
    settings_root.mkdir()
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(settings_root))
    app.create_application(["test"])


def _run_import_boundary_probe(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        capture_output=True,
        check=False,
        text=True,
    )


def _tree_contains_relative_path(tree: object, relative_path: str) -> bool:
    from gui.pyxcybsim_workbench.widgets.project_tree import (
        NODE_RELATIVE_PATH_ROLE,
        project_tree_item_data,
    )

    model = tree.model()
    if model is None:
        return False

    from PySide6.QtCore import QModelIndex

    root = model.index(0, 0, QModelIndex())
    if not root.isValid():
        return False

    def walk(item: object) -> bool:
        value = project_tree_item_data(item, NODE_RELATIVE_PATH_ROLE)
        if value == relative_path:
            return True
        while model.canFetchMore(item):
            model.fetchMore(item)
        return any(walk(model.index(index, 0, item)) for index in range(model.rowCount(item)))

    return walk(root)


def _process_qt_until(predicate: Callable[[], bool], *, timeout_ms: int = 3000) -> bool:
    from PySide6.QtCore import QCoreApplication, QElapsedTimer, QThread

    timer = QElapsedTimer()
    timer.start()
    while timer.elapsed() < timeout_ms:
        QCoreApplication.processEvents()
        if predicate():
            return True
        QThread.msleep(10)
    QCoreApplication.processEvents()
    return bool(predicate())


def test_non_qt_services_import_without_gui_launch() -> None:
    modules = [
        "gui.pyxcybsim_workbench",
        "gui.pyxcybsim_workbench.settings",
        "gui.pyxcybsim_workbench.services",
        "gui.pyxcybsim_workbench.services.action_policy",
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
        "gui.pyxcybsim_workbench.services.notebook_document_service",
        "gui.pyxcybsim_workbench.services.notebook_kernel_service",
        "gui.pyxcybsim_workbench.services.notebook_session_service",
        "gui.pyxcybsim_workbench.services.omedit_service",
        "gui.pyxcybsim_workbench.services.plot_service",
        "gui.pyxcybsim_workbench.services.plugin_registry",
        "gui.pyxcybsim_workbench.services.project_tree_cache_service",
        "gui.pyxcybsim_workbench.services.python_execution_service",
        "gui.pyxcybsim_workbench.services.source_status",
        "gui.pyxcybsim_workbench.services.theme_service",
        "gui.pyxcybsim_workbench.services.workbench_config_service",
        "gui.pyxcybsim_workbench.services.workbench_info_service",
        "gui.pyxcybsim_workbench.services.workbench_ui_config_service",
        "gui.pyxcybsim_workbench.services.workspace_routing",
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
        "gui.pyxcybsim_workbench.widgets.info_panel",
        "gui.pyxcybsim_workbench.widgets.llm_assist",
        "gui.pyxcybsim_workbench.widgets.llm_execution_worker",
        "gui.pyxcybsim_workbench.widgets.assistant_dock",
        "gui.pyxcybsim_workbench.widgets.assistant_rendering",
        "gui.pyxcybsim_workbench.widgets.assistant_transcript",
        "gui.pyxcybsim_workbench.widgets.safe_wheel",
        "gui.pyxcybsim_workbench.widgets.simulation_builder_widgets",
        "gui.pyxcybsim_workbench.widgets.source_editor",
        "gui.pyxcybsim_workbench.widgets.splash",
        "gui.pyxcybsim_workbench.widgets.syntax_highlighters",
        "gui.pyxcybsim_workbench.widgets.tool_registry",
        "gui.pyxcybsim_workbench.widgets.workspace_documents",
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


def test_workbench_console_script_entrypoint_is_declared() -> None:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    assert data["project"]["scripts"]["pyxcybsim-workbench"] == (
        "gui.pyxcybsim_workbench.app:main"
    )


def test_workbench_help_does_not_require_qt(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(app, "is_qt_available", lambda: False)

    assert app.main(["--help"]) == 0

    captured = capsys.readouterr()
    assert "pyxcybsim-workbench" in captured.out
    assert "--project-root" in captured.out
    assert "--no-splash" in captured.out


def test_workbench_help_does_not_import_gui_or_generation_packages() -> None:
    result = _run_import_boundary_probe(
        "\n".join(
            [
                "import sys",
                "from gui.pyxcybsim_workbench import app",
                "exit_code = app.main(['--help'])",
                "blocked = [",
                "    name for name in (",
                "        'gui.pyxcybsim_workbench.widgets',",
                "        'gui.pyxcybsim_workbench.widgets.splash',",
                "        'gui.pyxcybsim_workbench.services.experiment_generation_service',",
                "        'scripts',",
                "        'scripts.experimentspec_generate',",
                "    )",
                "    if name in sys.modules",
                "]",
                "print('exit_code=', exit_code)",
                "print('blocked=', blocked)",
                "raise SystemExit(0 if exit_code == 0 and not blocked else 1)",
            ]
        )
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_workbench_version_does_not_require_qt(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    from core import __version__

    monkeypatch.setattr(app, "is_qt_available", lambda: False)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "PyxCybSim"\nversion = "9.9.9"\n', encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    assert app.main(["--project-root", str(tmp_path), "--version"]) == 0

    captured = capsys.readouterr()
    assert __version__ == "1.3.0"
    assert captured.out.strip() == f"pyxcybsim-workbench {__version__}"


def test_splash_import_does_not_import_all_widgets_or_generation_services() -> None:
    result = _run_import_boundary_probe(
        "\n".join(
            [
                "import importlib",
                "import sys",
                "importlib.import_module('gui.pyxcybsim_workbench.widgets.splash')",
                "blocked = [",
                "    name for name in (",
                "        'gui.pyxcybsim_workbench.widgets.declarative_creation_dialogs',",
                "        'gui.pyxcybsim_workbench.services.experiment_generation_service',",
                "        'scripts',",
                "        'scripts.experimentspec_generate',",
                "    )",
                "    if name in sys.modules",
                "]",
                "print('blocked=', blocked)",
                "raise SystemExit(0 if not blocked else 1)",
            ]
        )
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_services_package_import_is_lightweight() -> None:
    result = _run_import_boundary_probe(
        "\n".join(
            [
                "import importlib",
                "import sys",
                "services = importlib.import_module('gui.pyxcybsim_workbench.services')",
                "blocked = [",
                "    name for name in (",
                "        'gui.pyxcybsim_workbench.services.experiment_generation_service',",
                "        'gui.pyxcybsim_workbench.services.experiment_execution_service',",
                "        'gui.pyxcybsim_workbench.services.external_runtime_service',",
                "        'scripts',",
                "        'scripts.experimentspec_generate',",
                "    )",
                "    if name in sys.modules",
                "]",
                "legacy = getattr(services, 'ArtifactRegistry')",
                "print('blocked=', blocked)",
                "print('legacy=', legacy.__name__)",
                "raise SystemExit(0 if not blocked and legacy.__name__ == 'ArtifactRegistry' else 1)",
            ]
        )
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_experiment_generation_service_import_does_not_import_scripts_package() -> None:
    result = _run_import_boundary_probe(
        "\n".join(
            [
                "import importlib",
                "import sys",
                "importlib.import_module(",
                "    'gui.pyxcybsim_workbench.services.experiment_generation_service'",
                ")",
                "blocked = [",
                "    name for name in (",
                "        'scripts',",
                "        'scripts.experimentspec_generate',",
                "        'scripts.experimentspec_generate_real_driver',",
                "    )",
                "    if name in sys.modules",
                "]",
                "print('blocked=', blocked)",
                "raise SystemExit(0 if not blocked else 1)",
            ]
        )
    )

    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("blocked_tree", ["scripts", "tools"])
def test_generation_services_import_without_developer_tree(blocked_tree: str) -> None:
    # The portable and installed Workbench ship neither tree (follow-up #3); the
    # generation services must import and resolve their generators from `core`.
    result = _run_import_boundary_probe(
        "\n".join(
            [
                "import importlib",
                "import sys",
                "class Block:",
                "    def find_spec(self, name, path=None, target=None):",
                f"        if name.split('.')[0] == {blocked_tree!r}:",
                "            raise ImportError(name)",
                "        return None",
                "sys.meta_path.insert(0, Block())",
                "for name in (",
                "    'gui.pyxcybsim_workbench.services.model_generation_service',",
                "    'gui.pyxcybsim_workbench.services.experiment_generation_service',",
                "    'gui.pyxcybsim_workbench.services.notebook_generation_service',",
                "):",
                "    importlib.import_module(name)",
                f"loaded = [m for m in sys.modules if m.split('.')[0] == {blocked_tree!r}]",
                "print('loaded=', loaded)",
                "raise SystemExit(0 if not loaded else 1)",
            ]
        )
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_settings_remain_non_qt() -> None:
    settings = WorkbenchSettings.create(mode="standard")

    assert settings.mode.value == "standard"
    assert settings.splash_max_width == 640
    assert settings.splash_max_height == 360


def test_main_window_uses_stable_splitter_layout_and_floating_tools(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import (
        QComboBox,
        QDockWidget,
        QLabel,
        QPlainTextEdit,
        QPushButton,
        QSplitter,
        QTabWidget,
        QToolButton,
        QTreeView,
        QWidget,
    )

    (tmp_path / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    source_dir = tmp_path / "experiments" / "tutorial"
    source_dir.mkdir(parents=True)
    (source_dir / "case.experimentspec").write_text("EXPERIMENT case\n", encoding="utf-8")
    settings = WorkbenchSettings.create()
    window = app.create_workbench_window(settings=settings, project_root=tmp_path)

    try:
        root_splitter = window.findChild(QSplitter, "workbench_root_splitter")
        center_splitter = window.findChild(QSplitter, "center_workspace_splitter")
        project_splitter = window.findChild(QSplitter, "project_info_splitter")
        lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
        tree = window.findChild(QTreeView, "project_tree")
        tools_dock = window.findChild(QDockWidget, "tools_placeholder_dock")

        assert root_splitter is not None
        assert root_splitter.count() == 3
        assert center_splitter is not None
        assert center_splitter.count() == 2
        assert project_splitter is not None
        assert project_splitter.count() == 2
        assert lower_tabs is not None
        assert lower_tabs.tabText(0) == "Inspector"
        assert isinstance(lower_tabs.widget(0), QPlainTextEdit)
        assert isinstance(lower_tabs.widget(1), QPlainTextEdit)
        global_restore = window.findChild(QPushButton, "global_restore_workspace_layout")
        lower_toggle = window.findChild(QPushButton, "lower_panel_minimize_restore")
        assert global_restore is not None
        assert lower_toggle is not None
        assert lower_toggle.isCheckable()
        assert lower_toggle.isChecked()
        corner_controls = getattr(window, "_panel_visibility_controls", None)
        assert corner_controls is not None
        assert corner_controls.objectName() == "workbench_panel_visibility_controls"
        assert window.property("panel_visibility_controls_location") == "menu_bar_top_right"
        quick_project = corner_controls.findChild(QToolButton, "quick_toggle_project_tree")
        quick_lower = corner_controls.findChild(QToolButton, "quick_toggle_lower_panel")
        quick_monitor = corner_controls.findChild(QToolButton, "quick_toggle_monitor")
        assert quick_project is not None
        assert quick_project.isChecked()
        assert quick_lower is not None
        assert quick_lower.isChecked()
        assert quick_monitor is not None
        assert quick_monitor.isChecked()
        source_status = window.findChild(QLabel, "workbench_source_status_indicator")
        assert source_status is not None
        assert source_status.text() == "No source"
        assert tree is not None
        assert tree.property("tree_column_policy") == "interactive_elided"
        assert tree.property("project_tree_model_type") == "qabstract_item_model"
        assert tree.property("project_tree_model_lazy_loading") is True
        assert tree.property("project_tree_update_strategy") == "snapshot_cache_incremental_sync"
        assert tree.property("delete_shortcut_enabled") is True
        assert tools_dock is not None
        assert tools_dock.property("tools_dock_policy") == "floating_only"
        assert tools_dock.isFloating()
        watcher = getattr(window, "_project_tree_file_watcher", None)
        assert watcher is not None
        assert window.property("project_tree_refresh_strategy") == "low_cpu_snapshot_cache_incremental_refresh"
        assert tree.property("project_tree_cache_enabled") is True
        assert window.property("project_tree_auto_refresh_enabled") is False
        assert window.property("project_tree_watched_directory_count") == 0
        menu_object_names = [action.objectName() for action in window.menuBar().actions()]
        assert "menu_tools" in menu_object_names
        assert "menu_help" in menu_object_names
        assert menu_object_names.index("menu_tools") == (
            menu_object_names.index("menu_help") - 1
        )
        theme_light = window.findChild(QAction, "action_theme_light")
        theme_dark = window.findChild(QAction, "action_theme_dark")
        appearance_settings = window.findChild(QAction, "action_appearance_settings")
        help_contents = window.findChild(QAction, "action_help_contents")
        environment_info = window.findChild(QAction, "action_environment_info")
        about_workbench = window.findChild(QAction, "action_about_workbench")
        assert theme_light is not None
        assert theme_light.isCheckable()
        assert theme_light.isChecked()
        assert theme_dark is not None
        assert theme_dark.isCheckable()
        assert not theme_dark.isChecked()
        assert appearance_settings is not None
        assert appearance_settings.isEnabled()
        assert help_contents is not None
        assert help_contents.isEnabled()
        assert environment_info is not None
        assert environment_info.isEnabled()
        assert about_workbench is not None
        assert about_workbench.isEnabled()
        assert window.property("workbench_theme_name") == "light"
        assert window.property("workbench_feedback_auto_open_lower_panel") is True
        assert "QMenuBar" in window.styleSheet()
        mode_banner = window.findChild(QLabel, "mode_banner")
        assert mode_banner is not None
        assert mode_banner.styleSheet() == ""
        theme_dark.trigger()
        assert window.property("workbench_theme_name") == "dark"
        assert theme_dark.isChecked()
        config_data = json.loads(
            (tmp_path / ".pyxcybsim" / "config.json").read_text(encoding="utf-8")
        )
        assert config_data["workbench"]["theme"]["name"] == "dark"
        theme_light.trigger()
        assert window.property("workbench_theme_name") == "light"
        assert theme_light.isChecked()
        auto_refresh = window.findChild(QAction, "action_auto_refresh_project")
        assert auto_refresh is not None
        assert auto_refresh.isCheckable()
        assert not auto_refresh.isChecked()
        auto_refresh.trigger()
        assert window.property("project_tree_auto_refresh_enabled") is True
        assert window.property("project_tree_watched_directory_count") >= 1
        auto_refresh.trigger()
        assert window.property("project_tree_auto_refresh_enabled") is False
        assert window.property("project_tree_watched_directory_count") == 0
        tabbed_mode = window.findChild(QAction, "action_document_mode_tabbed")
        subwindow_mode = window.findChild(QAction, "action_document_mode_subwindows")
        view_project_tree = window.findChild(QAction, "action_view_project_tree")
        view_monitor = window.findChild(QAction, "action_view_monitor")
        view_source_inspector = window.findChild(QAction, "action_view_source_inspector")
        edit_undo = window.findChild(QAction, "action_undo")
        edit_find = window.findChild(QAction, "action_find")
        notebook_run_all = window.findChild(QAction, "action_notebook_menu_run_all")
        notebook_split = window.findChild(QAction, "action_notebook_menu_split_cell")
        assert tabbed_mode is not None
        assert tabbed_mode.isEnabled()
        assert subwindow_mode is not None
        assert subwindow_mode.isEnabled() == subwindow_mode.isVisible()
        assert view_project_tree is not None
        assert view_monitor is not None
        assert view_source_inspector is not None
        assert edit_undo is not None
        assert edit_undo.isEnabled()
        assert edit_find is not None
        assert not edit_find.isEnabled()
        assert notebook_run_all is not None
        assert notebook_run_all.isEnabled()
        assert notebook_split is not None
        assert notebook_split.isEnabled()
        experiment_workspace = window.findChild(QWidget, "experiment_workspace")
        model_workspace = window.findChild(QWidget, "model_workspace")
        monitor_workspace = window.findChild(QWidget, "monitor_workspace")
        assert experiment_workspace is not None
        assert model_workspace is not None
        assert monitor_workspace is not None
        for object_name in (
            "experiment_document_mode_tabs",
            "experiment_document_mode_subwindows",
            "model_document_mode_tabs",
            "model_document_mode_subwindows",
            "monitor_document_mode_tabs",
            "monitor_document_mode_subwindows",
        ):
            assert window.findChild(QPushButton, object_name) is not None
        baseline_monitor_tabs = window.findChild(QPushButton, "monitor_document_mode_tabs")
        assert baseline_monitor_tabs is not None
        tabbed_mode.trigger()
        baseline_monitor_tabs.click()
        assert window.property("document_presentation_mode") == "tabs"
        assert window.property("document_subwindow_mode_available") is True
        assert tabbed_mode.isChecked()
        assert not subwindow_mode.isChecked()
        assert experiment_workspace.property("document_presentation_mode") == "tabs"
        assert model_workspace.property("document_presentation_mode") == "tabs"
        assert monitor_workspace.property("document_presentation_mode") == "tabs"
        assert window.findChild(QDockWidget, "project_tree_dock") is None
        assert window.findChild(QDockWidget, "monitor_workspace_dock") is None
        assert window.findChild(QDockWidget, "source_editor_dock") is None
        mode_selector = window.findChild(QComboBox, "workbench_mode_selector")
        assert mode_selector is not None
        mode_selector.setCurrentText("standard")
        assert window.property("active_workbench_mode") == "standard"
        assert not subwindow_mode.isVisible()
        assert window.findChild(QAction, "action_generate_python_model").isVisible()
        assert window.findChild(QAction, "action_execute_experiment").isVisible()
        mode_selector.setCurrentText("advanced")
        assert window.property("active_workbench_mode") == "advanced"
        assert subwindow_mode.isVisible()
        assert subwindow_mode.isEnabled()
        subwindow_mode.trigger()
        assert window.property("document_presentation_mode") == "subwindows"
        assert experiment_workspace.property("document_presentation_mode") == "subwindows"
        assert model_workspace.property("document_presentation_mode") == "subwindows"
        assert monitor_workspace.property("document_presentation_mode") == "subwindows"
        assert subwindow_mode.isChecked()
        assert not tabbed_mode.isChecked()
        tabbed_mode.trigger()
        assert window.property("document_presentation_mode") == "tabs"
        assert experiment_workspace.property("document_presentation_mode") == "tabs"
        assert model_workspace.property("document_presentation_mode") == "tabs"
        assert monitor_workspace.property("document_presentation_mode") == "tabs"

        monitor_mdi = window.findChild(QPushButton, "monitor_document_mode_subwindows")
        monitor_tabs = window.findChild(QPushButton, "monitor_document_mode_tabs")
        assert monitor_mdi is not None
        assert monitor_tabs is not None
        experiment_mdi = window.findChild(QPushButton, "experiment_document_mode_subwindows")
        assert experiment_mdi is not None
        experiment_mdi.click()
        assert experiment_workspace.property("document_presentation_mode") == "subwindows"
        assert model_workspace.property("document_presentation_mode") == "tabs"
        assert monitor_workspace.property("document_presentation_mode") == "tabs"
        assert window.property("document_presentation_mode") == "mixed"
        assert not tabbed_mode.isChecked()
        assert not subwindow_mode.isChecked()
        tabbed_mode.trigger()
        assert experiment_workspace.property("document_presentation_mode") == "tabs"
        assert model_workspace.property("document_presentation_mode") == "tabs"
        assert monitor_workspace.property("document_presentation_mode") == "tabs"
        monitor_mdi.click()
        assert monitor_workspace.property("document_presentation_mode") == "subwindows"
        assert window.property("document_presentation_mode") == "mixed"
        assert not tabbed_mode.isChecked()
        assert not subwindow_mode.isChecked()
        tabbed_mode.trigger()
        assert monitor_workspace.property("document_presentation_mode") == "tabs"

        maximize_experiment = window.findChild(QPushButton, "experiment_workspace_maximize")
        restore_experiment = window.findChild(QPushButton, "experiment_workspace_restore")
        assert maximize_experiment is not None
        assert restore_experiment is not None
        maximize_experiment.click()
        assert window.findChild(QSplitter, "experiment_model_splitter").widget(1).isHidden()
        restore_experiment.click()
        assert not window.findChild(QSplitter, "experiment_model_splitter").widget(1).isHidden()
        assert window.property("last_workspace_layout_action") == "restore_experiment_model"

        lower_toggle.click()
        assert lower_tabs.property("lower_panel_minimized") is True
        assert lower_tabs.isHidden()
        assert not view_source_inspector.isChecked()
        assert not quick_lower.isChecked()
        from gui.pyxcybsim_workbench.main_window import _set_lower_tab_text
        from gui.pyxcybsim_workbench.widgets.source_editor import _report_to_main_window_tab

        _set_lower_tab_text(lower_tabs, "Messages", "new message")
        assert lower_tabs.property("lower_panel_minimized") is False
        assert not lower_tabs.isHidden()
        assert view_source_inspector.isChecked()
        assert quick_lower.isChecked()
        assert lower_tabs.tabText(lower_tabs.currentIndex()) == "Messages"
        quick_lower.click()
        assert lower_tabs.isHidden()
        assert not view_source_inspector.isChecked()
        _report_to_main_window_tab(experiment_workspace, "Execution", "execution message")
        assert lower_tabs.property("lower_panel_minimized") is False
        assert not lower_tabs.isHidden()
        assert view_source_inspector.isChecked()
        assert quick_lower.isChecked()
        assert lower_tabs.tabText(lower_tabs.currentIndex()) == "Execution"
        quick_lower.click()
        assert lower_tabs.isHidden()
        assert not view_source_inspector.isChecked()
        quick_lower.click()
        assert not lower_tabs.isHidden()
        assert view_source_inspector.isChecked()
        quick_monitor.click()
        assert monitor_workspace.isHidden()
        assert not view_monitor.isChecked()
        quick_monitor.click()
        assert not monitor_workspace.isHidden()
        assert view_monitor.isChecked()
        quick_project.click()
        assert project_splitter.isHidden()
        assert not view_project_tree.isChecked()
        quick_project.click()
        assert not project_splitter.isHidden()
        assert view_project_tree.isChecked()

        tree.setColumnWidth(0, 321)
        reset_layout = window.findChild(QAction, "action_reset_layout")
        assert reset_layout is not None
        reset_layout.trigger()
        assert tree.columnWidth(0) == 230
        assert project_splitter.sizes()[1] <= 130
    finally:
        window.close()


def test_project_declares_bsd_3_clause_licence_metadata() -> None:
    """Phase 4 / author decision A1: the project carries an express licence."""

    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]

    assert project["license"] == "BSD-3-Clause"
    assert "LICENSE" in project["license-files"]
    assert (ROOT / "LICENSE").is_file()
    assert "BSD 3-Clause" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert project["authors"]


def test_gui_resources_are_declared_as_package_data() -> None:
    """include-package-data alone is not a durable guarantee without MANIFEST.in."""

    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    package_data = data["tool"]["setuptools"]["package-data"]

    gui_patterns = package_data["gui.pyxcybsim_workbench"]
    assert any("resources/styles" in p for p in gui_patterns)
    assert any("resources/splash" in p for p in gui_patterns)
    assert any(p.endswith(".ico") for p in gui_patterns)


def test_third_party_notices_cover_the_shipped_non_permissive_components() -> None:
    """Qt, PyFMI and the OMPython election must each be represented."""

    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")

    assert "PySide6" in notices
    assert "LGPL-3.0-only" in notices
    assert "PyFMI" in notices
    assert "OMPython" in notices
    assert "BSD-3-Clause" in notices
    # rpy2 is NOT shipped (D4a); the notice must say so rather than omit it.
    assert "rpy2" in notices


def test_main_window_startup_runs_no_external_runtime_probe(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The startup contract forbids subprocess probes inside create_main_window.

    Detection probes shell out (`omc --version`, `Rscript`), so they must be
    lazy. This fails loudly if any of them is ever wired into startup.
    """

    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from core import runtime_detection

    def _fail(*_args: object, **_kwargs: object):  # pragma: no cover
        raise AssertionError("an external-runtime probe ran during startup")

    monkeypatch.setattr(runtime_detection, "check_omc", _fail)
    monkeypatch.setattr(runtime_detection, "check_r", _fail)
    monkeypatch.setattr(runtime_detection, "_run_capture", _fail)

    (tmp_path / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    settings = WorkbenchSettings.create()
    window = app.create_workbench_window(settings=settings, project_root=tmp_path)

    try:
        assert window is not None
    finally:
        window.close()


def test_main_window_creates_workbench_config_when_project_root_is_identifiable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)

    (tmp_path / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    settings = WorkbenchSettings.create()
    window = app.create_workbench_window(settings=settings, project_root=tmp_path)

    try:
        config_path = tmp_path / ".pyxcybsim" / "config.json"
        assert config_path.exists()
        data = json.loads(config_path.read_text(encoding="utf-8"))
        assert data["notebook"]["cell_width_chars"] == 88
        assert window.property("workbench_config_loaded") is True
    finally:
        window.close()


def test_main_window_does_not_create_workbench_config_for_unidentifiable_root(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)

    settings = WorkbenchSettings.create()
    window = app.create_workbench_window(settings=settings, project_root=tmp_path)

    try:
        assert not (tmp_path / ".pyxcybsim" / "config.json").exists()
        assert window.property("workbench_config_loaded") is False
    finally:
        window.close()


def test_main_window_refresh_and_inspector_read_only_policy(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QComboBox, QPushButton, QTabWidget, QTreeView

    (tmp_path / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    experiment_dir = tmp_path / "experiments" / "tutorial"
    experiment_dir.mkdir(parents=True)
    scratch = tmp_path / "scratch.py"
    scratch.write_text("print('hello')\n", encoding="utf-8")
    settings = WorkbenchSettings.create()
    window = app.create_workbench_window(settings=settings, project_root=tmp_path)

    try:
        mode_selector = window.findChild(QComboBox, "workbench_mode_selector")
        assert mode_selector is not None
        mode_selector.setCurrentText("advanced")
        opener = window._open_workbench_artifact_path
        opener(scratch, explicit=True)
        lower_tabs = window.findChild(QTabWidget, "lower_right_tabs")
        assert lower_tabs is not None
        inspector = lower_tabs.widget(0)
        assert inspector.property("inspector_read_only_enforced") is True
        assert not inspector.property("editable_source")
        assert not inspector.property("save_allowed")
        assert "Inspector is read-only" in str(inspector.property("read_only_reason"))
        save = inspector.findChild(QPushButton, "source_editor_save")
        assert save is not None
        assert not save.isEnabled()

        external_spec = experiment_dir / "new_external.experimentspec"
        external_spec.write_text("EXPERIMENT external\n", encoding="utf-8")
        refresher = window._refresh_project_tree
        window.setProperty("last_project_refresh_reason", "test_external_create")
        refresher()
        assert _process_qt_until(
            lambda: window.property("project_tree_refresh_running") is False,
            timeout_ms=5000,
        )
        tree = window.findChild(QTreeView, "project_tree")
        assert tree is not None
        assert _tree_contains_relative_path(tree, "experiments/tutorial/new_external.experimentspec")
        assert window.property("last_project_refresh_selected_restored") in {True, False}
        assert window.property("last_project_refresh_scope") == "advanced"
        timing_text = str(window.property("last_project_refresh_timings"))
        assert "registry_scan=" in timing_text
        assert "cache_filesystem_scan=" in timing_text
        assert int(window.property("last_project_refresh_reused_count") or 0) >= 0
        assert int(window.property("last_project_refresh_removed_count") or 0) >= 0
        assert int(window.property("last_project_tree_item_count") or 0) >= 1
    finally:
        window.close()


def test_workspace_document_tabs_are_closable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QLabel, QTabWidget

    from gui.pyxcybsim_workbench.widgets.experiment_workspace import (
        add_experiment_document,
        create_experiment_workspace,
    )
    from gui.pyxcybsim_workbench.widgets.model_workspace import (
        add_model_document,
        create_model_workspace,
    )
    from gui.pyxcybsim_workbench.widgets.source_editor import plan_source_opening

    experiment_spec = tmp_path / "case.experimentspec"
    model_spec = tmp_path / "case.modelspec"
    experiment_spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    model_spec.write_text("MODEL case\n", encoding="utf-8")

    experiment_workspace = create_experiment_workspace()
    experiment_tabs = experiment_workspace.findChild(QTabWidget, "experiment_document_tabs")
    experiment_status = experiment_workspace.findChild(QLabel, "experiment_workspace_status")
    experiment_empty = experiment_workspace.findChild(QLabel, "experiment_workspace_empty_state")
    assert experiment_tabs is not None
    assert experiment_tabs.tabsClosable()
    assert experiment_tabs.count() == 0
    assert experiment_empty is not None
    assert not experiment_empty.isHidden()

    add_experiment_document(
        experiment_workspace,
        plan_source_opening(experiment_spec),
    )

    assert experiment_tabs.count() == 1
    assert experiment_tabs.widget(0).property("source_path") == str(experiment_spec)
    assert experiment_empty.isHidden()
    assert experiment_status is not None
    assert "case.experimentspec" in experiment_status.text()
    experiment_tabs.tabCloseRequested.emit(0)
    assert experiment_tabs.count() == 0
    assert not experiment_empty.isHidden()

    model_workspace = create_model_workspace()
    model_tabs = model_workspace.findChild(QTabWidget, "model_document_tabs")
    model_status = model_workspace.findChild(QLabel, "model_workspace_status")
    model_empty = model_workspace.findChild(QLabel, "model_workspace_empty_state")
    assert model_tabs is not None
    assert model_tabs.tabsClosable()
    assert model_tabs.count() == 0
    assert model_empty is not None
    assert not model_empty.isHidden()

    add_model_document(model_workspace, plan_source_opening(model_spec))

    assert model_tabs.count() == 1
    assert model_tabs.widget(0).property("source_path") == str(model_spec)
    assert model_empty.isHidden()
    assert model_status is not None
    assert "case.modelspec" in model_status.text()
    model_tabs.tabCloseRequested.emit(0)
    assert model_tabs.count() == 0
    assert not model_empty.isHidden()


def test_workspace_document_host_switches_real_subwindows_without_recreating_widgets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QMdiArea, QMdiSubWindow, QTabWidget, QToolButton, QWidget

    from gui.pyxcybsim_workbench.widgets.experiment_workspace import (
        add_experiment_document,
        create_experiment_workspace,
    )
    from gui.pyxcybsim_workbench.widgets.source_editor import plan_source_opening

    experiment_spec = tmp_path / "case.experimentspec"
    experiment_spec.write_text("EXPERIMENT case\n", encoding="utf-8")
    workspace = create_experiment_workspace()
    workspace.resize(800, 600)
    workspace.show()
    tabs = workspace.findChild(QTabWidget, "experiment_document_tabs")
    mdi = workspace.findChild(QMdiArea, "experiment_document_mdi")

    editor = add_experiment_document(workspace, plan_source_opening(experiment_spec))
    host = workspace._document_host

    assert tabs is not None
    assert mdi is not None
    assert tabs.count() == 1
    assert tabs.widget(0) is editor
    assert workspace.property("document_presentation_mode") == "tabs"

    host.set_presentation_mode("subwindows")

    assert workspace.property("document_presentation_mode") == "subwindows"
    assert host.container.currentWidget() is mdi
    assert tabs.count() == 0
    assert len(mdi.subWindowList()) == 1
    subwindow = mdi.subWindowList()[0]
    assert subwindow._document_content_widget is editor
    assert not subwindow.isHidden()
    assert subwindow.geometry().width() >= 120
    assert subwindow.geometry().height() >= 90
    assert editor.property("document_presentation_mode") == "subwindows"
    title_bar = subwindow.findChild(QWidget, "document_mdi_title_bar")
    assert title_bar is not None
    assert subwindow.property("document_mdi_resize_margin") == 8
    assert subwindow.property("document_mdi_resize_cursor_managed") is True
    assert subwindow.property("document_mdi_controls_available") is True
    assert subwindow.property("document_mdi_custom_titlebar") is True
    assert subwindow.testOption(QMdiSubWindow.SubWindowOption.RubberBandResize)
    expected_button_text = {
        "document_mdi_minimize_button": "-",
        "document_mdi_maximize_button": "□",
        "document_mdi_restore_button": "▣",
        "document_mdi_close_button": "×",
    }
    for object_name, expected_text in expected_button_text.items():
        button = title_bar.findChild(QToolButton, object_name)
        assert button is not None
        assert button.text() == expected_text
        assert button.isVisibleTo(title_bar)

    host.set_presentation_mode("tabs")

    assert workspace.property("document_presentation_mode") == "tabs"
    assert host.container.currentWidget() is tabs
    assert tabs.count() == 1
    assert tabs.widget(0) is editor

    host.set_presentation_mode("subwindows")
    assert host.container.currentWidget() is mdi
    assert len(mdi.subWindowList()) == 1
    assert mdi.subWindowList()[0]._document_content_widget is editor


def test_notebook_session_survives_document_presentation_mode_switch(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QMdiArea, QPlainTextEdit, QScrollArea, QTabWidget

    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        get_notebook_session_registry,
    )
    from gui.pyxcybsim_workbench.widgets.experiment_workspace import (
        add_experiment_document,
        create_experiment_workspace,
    )
    from gui.pyxcybsim_workbench.widgets.source_editor import plan_source_opening

    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(
        '{"nbformat": 4, "metadata": {}, "cells": [{"cell_type": "code", "source": ["print(1)\\n"], "outputs": [], "execution_count": null}]}',
        encoding="utf-8",
    )
    workspace = create_experiment_workspace()
    workspace.resize(900, 700)
    workspace.show()
    tabs = workspace.findChild(QTabWidget, "experiment_document_tabs")
    mdi = workspace.findChild(QMdiArea, "experiment_document_mdi")
    editor = add_experiment_document(workspace, plan_source_opening(notebook))
    cell_editor = editor.findChild(QPlainTextEdit, "notebook_cell_source_editor")
    cell_scroll = editor.findChild(QScrollArea, "notebook_cell_scroll_area")
    assert cell_editor is not None
    assert cell_scroll is not None
    cell_editor.setPlainText("print(2)\n")

    registry = get_notebook_session_registry()
    session_key = str(editor.property("notebook_session_key"))
    session = registry.get_session_by_key(session_key)
    assert session is not None
    assert session.dirty
    assert session.kernel_session is None

    workspace._document_host.set_presentation_mode("subwindows")
    assert mdi is not None
    assert mdi.subWindowList()[0]._document_content_widget is editor
    assert editor.isVisible()
    assert cell_scroll.isVisible()
    assert registry.get_session_by_key(session_key) is session
    assert session.document.cells[0].source == "print(2)\n"
    assert session.kernel_session is None

    workspace._document_host.set_presentation_mode("tabs")
    assert tabs is not None
    assert tabs.widget(0) is editor
    assert registry.get_session_by_key(session_key) is session
    registry.close_session_by_key(session_key)


def test_source_editor_tracks_dirty_state_and_saves_text(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QPlainTextEdit, QPushButton, QTabWidget

    from gui.pyxcybsim_workbench.widgets.source_editor import (
        can_close_source_widget,
        create_source_editor_widget,
        plan_source_editor,
    )

    source = tmp_path / "case.experimentspec"
    source.write_text("EXPERIMENT case\n", encoding="utf-8")
    tabs = QTabWidget()
    widget = create_source_editor_widget(plan_source_editor(source))
    tabs.addTab(widget, source.name)
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    save = widget.findChild(QPushButton, "source_editor_save")

    assert editor is not None
    assert save is not None
    assert widget.property("save_allowed")
    editor.setPlainText("EXPERIMENT changed\n")

    assert widget.property("document_dirty")
    assert save.isEnabled()
    assert tabs.tabText(0).startswith("*")
    assert not can_close_source_widget(widget)
    save.click()
    assert source.read_text(encoding="utf-8") == "EXPERIMENT changed\n"
    assert not widget.property("document_dirty")
    assert not save.isEnabled()
    assert tabs.tabText(0) == source.name


def test_source_editor_edits_user_notebook_cells_without_execution(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import (
        QFrame,
        QListWidget,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QSplitter,
        QTabWidget,
    )

    from gui.pyxcybsim_workbench.services import workbench_config_service
    from gui.pyxcybsim_workbench.widgets.source_editor import (
        create_source_editor_widget,
        plan_source_editor,
    )

    # find_project_root_for_config walks ancestors by design (source_editor.py
    # deliberately keeps that behavior -- it is a read, not a creation path).
    # The test suite's own pytest --basetemp lives inside this repository
    # checkout, so an un-pinned tmp_path would walk up to this repository's
    # real pyproject.toml and read this repository's real .pyxcybsim/config.json.
    # Pin the resolved root to tmp_path so this test exercises an isolated,
    # unidentifiable root as intended, independent of where pytest's tmp
    # directory happens to sit on this machine.
    monkeypatch.setattr(
        workbench_config_service,
        "find_project_root_for_config",
        lambda _path: tmp_path,
    )

    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(
        '{"nbformat": 4, "metadata": {}, "cells": [{"cell_type": "code", "source": ["print(1)\\n"]}]}',
        encoding="utf-8",
    )
    tabs = QTabWidget()
    widget = create_source_editor_widget(plan_source_editor(notebook))
    tabs.addTab(widget, notebook.name)
    cell_list = widget.findChild(QListWidget, "notebook_cell_list")
    cell_scroll = widget.findChild(QScrollArea, "notebook_cell_scroll_area")
    cell_editor = widget.findChild(QPlainTextEdit, "notebook_cell_source_editor")
    splitter = widget.findChild(QSplitter, "notebook_editor_splitter")
    resize_handle = widget.findChild(QFrame, "notebook_cell_resize_handle")
    source_resize_handle = widget.findChild(QFrame, "notebook_cell_source_resize_handle")
    output_resize_handle = widget.findChild(QFrame, "notebook_cell_output_resize_handle")
    cell_block = widget.findChild(QFrame, "notebook_cell_block")
    save = widget.findChild(QPushButton, "source_editor_save")

    assert widget.property("notebook_editable")
    # Opening a notebook is a read: it must resolve where the config would live,
    # but must not create it when the notebook sits under an unidentifiable root
    # (bare tmp_path, no pyproject.toml or existing .pyxcybsim/config.json).
    assert widget.property("workbench_config_path")
    assert not Path(str(widget.property("workbench_config_path"))).exists()
    assert widget.property("notebook_cell_width_chars") == 88
    assert int(widget.property("notebook_shortcut_count")) >= 6
    assert widget.property("notebook_command_mode") is True
    assert cell_list is not None
    assert cell_list.count() == 1
    assert cell_list.minimumWidth() <= 48
    assert cell_scroll is not None
    assert splitter is not None
    assert not splitter.childrenCollapsible()
    assert cell_editor is not None
    assert cell_block is not None
    header_layout = cell_block.layout().itemAt(0).layout()
    assert header_layout.itemAt(0).widget().objectName() == "notebook_cell_run"
    assert header_layout.itemAt(1).widget().objectName() == "notebook_cell_clear_output"
    assert header_layout.itemAt(2).widget().objectName() == "notebook_cell_capture_output"
    assert header_layout.itemAt(3).widget().objectName() == "notebook_cell_header"
    assert resize_handle is not None
    assert source_resize_handle is not None
    assert source_resize_handle.property("cell_index") == 0
    assert not source_resize_handle.isHidden()
    assert output_resize_handle is not None
    assert output_resize_handle.property("cell_index") == 0
    assert not output_resize_handle.isHidden()
    assert save is not None
    assert widget.property("last_python_execution_output") is None
    assert widget.property("notebook_kernel_status") == "not started"
    cell_editor.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    cell_editor.setReadOnly(False)
    QTest.keyClick(cell_editor, Qt.Key.Key_Escape)
    assert widget.property("notebook_command_mode") is True
    assert widget.property("notebook_editing_cell_index") == -1
    assert cell_editor.focusPolicy() == Qt.FocusPolicy.NoFocus
    cell_scroll.horizontalScrollBar().setValue(cell_scroll.horizontalScrollBar().maximum())
    cell_editor.horizontalScrollBar().setValue(cell_editor.horizontalScrollBar().maximum())
    cell_scroll.setFocus()
    QTest.keyClick(cell_scroll, Qt.Key.Key_Return)
    assert widget.property("notebook_command_mode") is False
    assert widget.property("notebook_editing_cell_index") == 0
    assert _process_qt_until(
        lambda: widget.property("notebook_last_reveal_horizontal_scroll_reset") is True,
        timeout_ms=1000,
    )
    assert cell_scroll.horizontalScrollBar().value() == cell_scroll.horizontalScrollBar().minimum()
    assert cell_editor.horizontalScrollBar().value() == cell_editor.horizontalScrollBar().minimum()
    assert cell_editor.focusPolicy() == Qt.FocusPolicy.StrongFocus
    cell_editor.setPlainText("print(2)\n")
    assert widget.property("document_dirty")
    save.click()
    assert "print(2)" in notebook.read_text(encoding="utf-8")
    assert not widget.property("document_dirty")


def test_source_editor_rebinds_notebook_session_state_without_execution(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QPlainTextEdit

    from gui.pyxcybsim_workbench.services.notebook_session_service import (
        get_notebook_session_registry,
    )
    from gui.pyxcybsim_workbench.widgets.source_editor import (
        create_source_editor_widget,
        plan_source_editor,
    )

    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(
        '{"nbformat": 4, "metadata": {}, "cells": [{"cell_type": "code", "source": ["print(1)\\n"], "outputs": [], "execution_count": null}]}',
        encoding="utf-8",
    )
    registry = get_notebook_session_registry()
    widget = create_source_editor_widget(plan_source_editor(notebook))
    editor = widget.findChild(QPlainTextEdit, "notebook_cell_source_editor")
    assert editor is not None

    editor.setPlainText("print(2)\n")
    session_key = str(widget.property("notebook_session_key"))
    session = registry.get_session_by_key(session_key)
    assert session is not None
    assert session.dirty
    assert session.kernel_session is None

    rebound = create_source_editor_widget(plan_source_editor(notebook))
    rebound_editor = rebound.findChild(QPlainTextEdit, "notebook_cell_source_editor")

    assert rebound.property("notebook_session_key") == session_key
    assert rebound.property("document_dirty")
    assert rebound.property("notebook_kernel_status") == "not started"
    assert rebound_editor is not None
    assert rebound_editor.toPlainText() == "print(2)\n"
    assert registry.get_session_by_key(session_key) is session
    registry.close_session_by_key(session_key)


def test_source_editor_renders_saved_notebook_outputs_and_markdown(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QLabel, QListWidget, QPlainTextEdit, QScrollArea, QTextBrowser

    from gui.pyxcybsim_workbench.widgets.source_editor import (
        create_source_editor_widget,
        plan_source_editor,
    )

    config_dir = tmp_path / ".pyxcybsim"
    config_dir.mkdir()
    (config_dir / "config.json").write_text(
        json.dumps({"notebook": {"cell_width_chars": 92}}),
        encoding="utf-8",
    )
    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(
        json.dumps(
            {
                "nbformat": 4,
                "metadata": {},
                "cells": [
                    {
                        "cell_type": "markdown",
                        "metadata": {},
                        "source": [
                            "# Analysis\n\n"
                            "Some **markdown** with $E=mc^2$.\n\n"
                            "$$\\int_0^1 x^2 dx$$\n"
                        ],
                    },
                    {
                        "cell_type": "code",
                        "metadata": {},
                        "source": ["2 + 2\n"],
                        "execution_count": 2,
                        "outputs": [
                            {
                                "output_type": "execute_result",
                                "execution_count": 2,
                                "data": {"text/plain": "4"},
                                "metadata": {},
                            }
                        ],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    widget = create_source_editor_widget(plan_source_editor(notebook))
    widget.resize(900, 700)
    widget.show()

    blocks = widget.findChildren(QLabel, "notebook_cell_header")
    cell_list = widget.findChild(QListWidget, "notebook_cell_list")
    cell_scroll = widget.findChild(QScrollArea, "notebook_cell_scroll_area")
    markdown = widget.findChild(QTextBrowser, "notebook_markdown_preview")
    output = widget.findChild(QPlainTextEdit, "notebook_cell_text_output")
    markdown_source = widget.findChild(QPlainTextEdit, "notebook_cell_source_editor")

    assert len(blocks) == 2
    assert widget.property("notebook_cell_width_chars") == 92
    assert widget.property("notebook_command_mode") is True
    assert markdown is not None
    assert not markdown.isHidden()
    assert "Analysis" in markdown.toPlainText()
    assert "data:image/png;base64" in markdown.toHtml()
    assert markdown_source is not None
    assert markdown_source.isHidden()
    assert output is not None
    assert output.toPlainText() == "4"
    assert widget.property("last_python_execution_output") is None
    assert cell_scroll is not None
    start_scroll = cell_scroll.verticalScrollBar().value()
    QTest.mouseClick(markdown.viewport(), Qt.MouseButton.LeftButton)
    assert widget.property("notebook_command_mode") is True
    assert not markdown.isHidden()
    assert markdown_source.isHidden()
    assert cell_scroll.verticalScrollBar().value() == start_scroll

    QTest.mouseDClick(markdown.viewport(), Qt.MouseButton.LeftButton)
    assert widget.property("notebook_command_mode") is False
    assert widget.property("notebook_editing_cell_index") == 0
    assert markdown.isHidden()
    assert not markdown_source.isHidden()
    QTest.keyClick(markdown_source, Qt.Key.Key_E, Qt.KeyboardModifier.ControlModifier)
    assert widget.property("notebook_command_mode") is True
    assert not markdown.isHidden()
    assert markdown_source.isHidden()

    QTest.mouseDClick(markdown.viewport(), Qt.MouseButton.LeftButton)
    assert widget.property("notebook_command_mode") is False
    QTest.mouseDClick(markdown_source.viewport(), Qt.MouseButton.LeftButton)
    assert widget.property("notebook_command_mode") is True
    assert not markdown.isHidden()

    assert cell_list is not None
    cell_scroll.setFocus()
    QTest.keyClick(cell_scroll, Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier)
    assert cell_list.currentRow() == 1
    assert _process_qt_until(
        lambda: widget.property("notebook_last_revealed_cell_index") == 1,
        timeout_ms=1000,
    )
    assert widget.property("notebook_last_revealed_cell_index") == 1
    QTest.keyClick(cell_scroll, Qt.Key.Key_Home, Qt.KeyboardModifier.ControlModifier)
    assert cell_list.currentRow() == 0


def test_source_editor_python_execution_controls_are_advanced_only(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QPlainTextEdit, QPushButton

    from gui.pyxcybsim_workbench.widgets.source_editor import (
        create_source_editor_widget,
        plan_source_editor,
        set_source_execution_controls_enabled,
    )

    source = tmp_path / "scratch.py"
    source.write_text("print('whole buffer')\n", encoding="utf-8")
    widget = create_source_editor_widget(
        plan_source_editor(source, allow_unknown_python_edit=True)
    )
    editor = widget.findChild(QPlainTextEdit, "source_editor_text")
    run = widget.findChild(QPushButton, "source_editor_run_selection")

    assert editor is not None
    assert run is not None
    assert widget.property("python_execution_available")
    assert not run.isEnabled()

    set_source_execution_controls_enabled(widget, True)
    assert run.isEnabled()
    editor.setPlainText("print('advanced run')\n")
    run.click()
    assert widget.property("last_python_execution_ok")
    assert "advanced run" in str(widget.property("last_python_execution_output"))


def test_notebook_run_cell_control_requires_advanced_mode(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QLabel, QListWidget, QPushButton, QScrollArea

    from gui.pyxcybsim_workbench.widgets.source_editor import (
        create_source_editor_widget,
        plan_source_editor,
        set_source_execution_controls_enabled,
    )

    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(
        json.dumps(
            {
                "nbformat": 4,
                "metadata": {},
                "cells": [
                    {
                        "cell_type": "code",
                        "metadata": {},
                        "source": ["value = 3\n"],
                        "outputs": [],
                        "execution_count": None,
                    },
                    {
                        "cell_type": "markdown",
                        "metadata": {},
                        "source": ["raise RuntimeError('markdown must not run')\n"],
                    },
                    {
                        "cell_type": "code",
                        "metadata": {},
                        "source": ["print(value)\n"],
                        "outputs": [],
                        "execution_count": None,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    widget = create_source_editor_widget(plan_source_editor(notebook))
    cell_list = widget.findChild(QListWidget, "notebook_cell_list")
    cell_scroll = widget.findChild(QScrollArea, "notebook_cell_scroll_area")
    run = widget.findChild(QPushButton, "notebook_run_cell")
    capture = widget.findChild(QPushButton, "notebook_capture_outputs")
    save_status = widget.findChild(QLabel, "source_editor_save_status")

    assert cell_list is not None
    assert cell_scroll is not None
    assert run is not None
    assert capture is not None
    assert save_status is not None
    assert save_status.isHidden()
    assert not run.isEnabled()
    set_source_execution_controls_enabled(widget, True)
    assert run.isEnabled()
    assert capture.isEnabled()
    cell_list.setCurrentRow(0)
    assert _process_qt_until(lambda: cell_list.currentRow() == 0)
    run.click()
    assert _process_qt_until(lambda: not bool(widget.property("notebook_execution_active")), timeout_ms=45000)
    assert widget.property("last_python_execution_ok")
    cell_list.setCurrentRow(1)
    assert _process_qt_until(lambda: cell_list.currentRow() == 1)
    assert _process_qt_until(lambda: widget.property("notebook_last_revealed_cell_index") == 1)
    run.click()
    assert widget.property("last_python_execution_ok")
    assert "markdown must not run" not in str(widget.property("last_python_execution_output"))
    cell_list.setCurrentRow(2)
    assert _process_qt_until(lambda: cell_list.currentRow() == 2)
    run.click()
    assert _process_qt_until(
        lambda: widget.property("notebook_last_completed_cell_index") == 2
        and not bool(widget.property("notebook_execution_active")),
        timeout_ms=45000,
    )
    assert widget.property("last_python_execution_ok")
    assert save_status.isHidden()
    assert "print(3)" not in str(widget.property("last_python_execution_output"))
    assert "3" in str(widget.property("notebook_last_completed_stdout"))
    assert int(widget.property("notebook_last_completed_output_count")) >= 1
    capture.click()
    assert widget.property("last_monitor_capture_count") >= 1
    assert widget.property("notebook_kernel_status") == "idle"
    assert widget.property("notebook_kernel_name")
    save = widget.findChild(QPushButton, "source_editor_save")
    assert save is not None
    assert save.isEnabled()
    save.click()
    data = json.loads(notebook.read_text(encoding="utf-8"))
    assert data["cells"][0]["execution_count"] is not None
    assert "outputs" not in data["cells"][1]
    assert data["cells"][2]["execution_count"] is not None
    assert data["cells"][2]["outputs"][0]["text"] == "3\n"


def test_notebook_top_capture_outputs_captures_all_cells(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QListWidget, QPushButton

    from gui.pyxcybsim_workbench.widgets.source_editor import (
        create_source_editor_widget,
        plan_source_editor,
        set_source_execution_controls_enabled,
    )

    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(
        json.dumps(
            {
                "nbformat": 4,
                "metadata": {},
                "cells": [
                    {
                        "cell_type": "code",
                        "metadata": {},
                        "source": ["print(1)\n"],
                        "execution_count": 1,
                        "outputs": [{"output_type": "stream", "name": "stdout", "text": "1\n"}],
                    },
                    {
                        "cell_type": "code",
                        "metadata": {},
                        "source": ["print(2)\n"],
                        "execution_count": 2,
                        "outputs": [{"output_type": "stream", "name": "stdout", "text": "2\n"}],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    widget = create_source_editor_widget(plan_source_editor(notebook))
    set_source_execution_controls_enabled(widget, True)
    cell_list = widget.findChild(QListWidget, "notebook_cell_list")
    capture = widget.findChild(QPushButton, "notebook_capture_outputs")

    assert cell_list is not None
    assert capture is not None
    cell_list.setCurrentRow(1)
    capture.click()

    assert widget.property("last_monitor_capture_count") == 2

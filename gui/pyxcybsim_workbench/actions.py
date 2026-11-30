"""Small action helpers for the Workbench shell."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .app import require_qt_runtime
from .services.external_editor_service import ExternalEditorRequest, build_external_editor_request
from .settings import WorkbenchSettings


def build_open_external_editor_request(
    paths: Iterable[str | Path],
    *,
    settings: WorkbenchSettings | None = None,
) -> ExternalEditorRequest:
    """Build an external-editor request for action handlers without launching."""

    return build_external_editor_request(paths, settings=settings)


def install_default_actions(window: Any) -> dict[str, Any]:
    """Install shell-level menu actions and return them by stable key."""

    require_qt_runtime()
    from PySide6.QtGui import QAction, QActionGroup, QKeySequence
    from PySide6.QtWidgets import QStyle

    actions: dict[str, Any] = {}

    file_menu = window.menuBar().addMenu("&File")
    _add_action(
        actions,
        file_menu,
        window,
        key="open_project",
        text="Open Project",
        tooltip="Open a project folder in a new Workbench window.",
    )
    _add_action(
        actions,
        file_menu,
        window,
        key="installed_example",
        text="Installed LTI Example…",
        enabled=False,
        tooltip="Inspect the shipped model and experiment or create an editable project.",
    )
    _add_action(
        actions,
        file_menu,
        window,
        key="refresh_project",
        text="Refresh Visible Project",
        tooltip="Fast refresh of Workbench-visible project sources.",
    )
    _add_action(
        actions,
        file_menu,
        window,
        key="full_rescan_project",
        text="Full Project Rescan",
        tooltip="Explicit heavier rescan for troubleshooting missing files.",
    )
    auto_refresh_action = _add_action(
        actions,
        file_menu,
        window,
        key="auto_refresh_project",
        text="Auto-refresh Project Tree",
        tooltip="Disabled by default. Enable conservative debounced filesystem refresh.",
    )
    auto_refresh_action.setCheckable(True)
    auto_refresh_action.setChecked(False)
    file_menu.addSeparator()
    _add_action(
        actions,
        file_menu,
        window,
        key="open_external",
        text="Open Externally",
        enabled=False,
        tooltip="Select an artifact first.",
    )
    reset_layout_action = _add_action(
        actions,
        file_menu,
        window,
        key="reset_layout",
        text="Reset Layout",
        tooltip="Restore the default panel arrangement and clear saved layout preferences. Open documents stay open.",
    )
    file_menu.addSeparator()
    quit_action = _add_action(actions, file_menu, window, key="exit", text="Exit")
    quit_action.triggered.connect(window.close)

    edit_menu = window.menuBar().addMenu("&Edit")
    edit_specs = (
        ("undo", "Undo", QKeySequence.StandardKey.Undo, "undo"),
        ("redo", "Redo", QKeySequence.StandardKey.Redo, "redo"),
        ("cut", "Cut", QKeySequence.StandardKey.Cut, "cut"),
        ("copy", "Copy", QKeySequence.StandardKey.Copy, "copy"),
        ("paste", "Paste", QKeySequence.StandardKey.Paste, "paste"),
        ("select_all", "Select All", QKeySequence.StandardKey.SelectAll, "selectAll"),
    )
    for key, text, standard_key, method_name in edit_specs:
        action = _add_action(actions, edit_menu, window, key=key, text=text)
        action.setShortcut(QKeySequence(standard_key))
        action.triggered.connect(
            lambda _checked=False, name=method_name: _trigger_focus_widget_method(name)
        )
    edit_menu.addSeparator()
    for key, text, shortcut, tooltip in (
        (
            "find",
            "Find",
            QKeySequence.StandardKey.Find,
            "Find is planned for the common editor command surface.",
        ),
        (
            "replace",
            "Replace",
            QKeySequence.StandardKey.Replace,
            "Replace is planned for the common editor command surface.",
        ),
        (
            "find_next",
            "Find Next",
            QKeySequence.StandardKey.FindNext,
            "Find Next is disabled until common Find is implemented.",
        ),
        (
            "find_previous",
            "Find Previous",
            QKeySequence.StandardKey.FindPrevious,
            "Find Previous is disabled until common Find is implemented.",
        ),
    ):
        action = _add_action(
            actions,
            edit_menu,
            window,
            key=key,
            text=text,
            enabled=False,
            tooltip=tooltip,
        )
        action.setShortcut(QKeySequence(shortcut))

    model_menu = window.menuBar().addMenu("&Model")
    new_model_spec_action = QAction("New Model Spec", window)
    new_model_spec_action.setObjectName("action_new_modelspec")
    model_menu.addAction(new_model_spec_action)
    actions["new_model_spec"] = new_model_spec_action
    _add_action(actions, model_menu, window, key="open_active_model_source", text="Open Active Model Source", enabled=False)
    _add_planned_action(actions, model_menu, window, key="validate_model_spec", text="Validate Model Spec")
    _add_planned_action(actions, model_menu, window, key="lower_model_spec", text="Lower Model Spec")
    _add_planned_action(
        actions,
        model_menu,
        window,
        key="generate_python_model",
        text="Generate Python Model",
        tooltip="Deferred here: model generation must stay service-backed and explicit.",
    )
    _add_planned_action(
        actions,
        model_menu,
        window,
        key="open_generated_model_module",
        text="Open Generated Model Module",
        tooltip="Deferred: generated module discovery/opening is not wired yet.",
    )

    experiment_menu = window.menuBar().addMenu("&Experiment")
    new_experiment_spec_action = QAction("New Experiment Spec", window)
    new_experiment_spec_action.setObjectName("action_new_experimentspec")
    experiment_menu.addAction(new_experiment_spec_action)
    actions["new_experiment_spec"] = new_experiment_spec_action
    _add_action(actions, experiment_menu, window, key="open_active_experiment_source", text="Open Active Experiment Source", enabled=False)
    _add_planned_action(actions, experiment_menu, window, key="validate_experiment_spec", text="Validate Experiment Spec")
    _add_planned_action(
        actions,
        experiment_menu,
        window,
        key="bind_lower_experiment",
        text="Bind/Lower Experiment",
        tooltip="Deferred here: experiment binding/lowering must remain an explicit service-backed action.",
    )
    _add_planned_action(
        actions,
        experiment_menu,
        window,
        key="execute_experiment",
        text="Execute Experiment",
        tooltip="Deferred here: execution is not enabled in the stabilization shell.",
    )
    _add_planned_action(
        actions,
        experiment_menu,
        window,
        key="generate_runner",
        text="Generate Runner",
        tooltip="Deferred here: runner generation must be explicit and service-backed.",
    )
    _add_planned_action(
        actions,
        experiment_menu,
        window,
        key="generate_notebook",
        text="Generate Notebook",
        tooltip="Deferred here: notebook generation is not triggered from this menu yet.",
    )
    notebook_menu = experiment_menu.addMenu("Notebook")
    notebook_menu.menuAction().setObjectName("menu_experiment_notebook")
    for key, text, button_name, tooltip in (
        ("notebook_menu_run_cell", "Run Cell", "notebook_run_cell", "Run the active notebook cell."),
        ("notebook_menu_run_all", "Run All", "notebook_run_all", "Run all code cells."),
        ("notebook_menu_run_below", "Run Below", "notebook_run_below", "Run only cells below the active cell."),
        ("notebook_menu_run_above", "Run Above Cell", "notebook_run_above", "Run cells above the active cell."),
        ("notebook_menu_restart", "Restart Kernel", "notebook_restart_kernel", "Restart the active notebook kernel."),
        ("notebook_menu_interrupt", "Interrupt Kernel", "notebook_interrupt_kernel", "Interrupt the active notebook kernel."),
        ("notebook_menu_split_cell", "Split Cell", "notebook_split_cell", "Split the active notebook cell."),
        ("notebook_menu_capture_outputs", "Capture All Outputs", "notebook_capture_outputs",
         "Capture outputs from all notebook cells to Monitor."),
    ):
        action = _add_action(
            actions,
            notebook_menu,
            window,
            key=key,
            text=text,
            tooltip=tooltip,
        )
        action.triggered.connect(
            lambda _checked=False, target=button_name: _click_focused_notebook_button(window, target)
        )
    run_advance = _add_action(
        actions,
        notebook_menu,
        window,
        key="notebook_menu_run_cell_advance",
        text="Run Cell and Advance",
        enabled=False,
        tooltip="Use Shift+Enter in the notebook editor; menu routing is deferred.",
    )
    run_advance.setShortcut(QKeySequence("Shift+Return"))

    builder_menu = window.menuBar().addMenu("&Builder")
    builder_menu.menuAction().setObjectName("menu_builder")
    _add_action(actions, builder_menu, window, key="open_builder_json", text="Open Builder JSON", enabled=False)
    _add_planned_action(
        actions,
        builder_menu,
        window,
        key="validate_builder",
        text="Validate Builder",
        tooltip="Deferred here: builder validation is planned for an advanced workflow phase.",
    )
    _add_planned_action(
        actions,
        builder_menu,
        window,
        key="generate_builder_script",
        text="Generate Script",
        tooltip="Deferred here: builder script generation is not wired from this menu.",
    )
    _add_planned_action(
        actions,
        builder_menu,
        window,
        key="generate_builder_notebook",
        text="Generate Notebook if Supported",
        tooltip="Deferred here: builder notebook generation is not wired from this menu.",
    )

    monitor_menu = window.menuBar().addMenu("M&onitor")
    _add_action(actions, monitor_menu, window, key="show_diagnostics", text="Show Diagnostics", enabled=False)
    _add_action(actions, monitor_menu, window, key="show_datasets", text="Show Datasets", enabled=False)
    _add_action(actions, monitor_menu, window, key="show_metrics", text="Show Metrics", enabled=False)
    _add_action(actions, monitor_menu, window, key="show_summaries", text="Show Summaries", enabled=False)
    _add_action(actions, monitor_menu, window, key="clear_monitor", text="Clear Monitor", enabled=False)

    external_menu = window.menuBar().addMenu("E&xternal")
    external_menu.menuAction().setObjectName("menu_external")
    _add_action(actions, external_menu, window, key="open_modelica_fmu_artifact", text="Open Modelica/FMU Artifact", enabled=False)
    _add_action(actions, external_menu, window, key="open_in_omedit", text="Open in OMEdit if Supported", enabled=False)
    _add_action(
        actions,
        external_menu,
        window,
        key="preflight_modelica_fmu",
        text="Preflight Modelica/FMU",
        tooltip=(
            "Check which external runtimes this machine provides: OpenModelica, the FMI "
            "runtime, R and the PKNCA R package. Runs only when you ask."
        ),
    )

    view_menu = window.menuBar().addMenu("&View")
    _add_checkable_action(actions, view_menu, window, key="view_project_tree", text="Project Tree")
    _add_checkable_action(actions, view_menu, window, key="view_experiment_workspace", text="Experiment Workspace")
    _add_checkable_action(actions, view_menu, window, key="view_model_workspace", text="Model Workspace")
    _add_checkable_action(actions, view_menu, window, key="view_monitor", text="Monitor")
    _add_checkable_action(actions, view_menu, window, key="view_source_inspector", text="Source/Inspector")
    _add_checkable_action(actions, view_menu, window, key="view_tools", text="Tools")
    view_menu.addSeparator()
    _add_action(
        actions,
        view_menu,
        window,
        key="maximize_experiment_workspace",
        text="Maximize Experiment Workspace",
        tooltip="Give the Experiment workspace most of the central editor area.",
    )
    _add_action(
        actions,
        view_menu,
        window,
        key="maximize_model_workspace",
        text="Maximize Model Workspace",
        tooltip="Give the Model workspace most of the central editor area.",
    )
    _add_action(
        actions,
        view_menu,
        window,
        key="maximize_monitor",
        text="Maximize Monitor",
        tooltip="Give the Monitor panel more horizontal space.",
    )
    _add_action(
        actions,
        view_menu,
        window,
        key="restore_workspace_layout",
        text="Restore Workspace Layout",
        tooltip="Restore the standard Experiment/Model/Monitor proportions.",
    )
    view_menu.addSeparator()
    tabbed_mode_action = _add_action(
        actions,
        view_menu,
        window,
        key="document_mode_tabbed",
        text="Document Mode: Tabs",
        tooltip="Tabbed document mode is active and persisted.",
    )
    tabbed_mode_action.setCheckable(True)
    tabbed_mode_action.setChecked(True)
    subwindow_mode_action = _add_action(
        actions,
        view_menu,
        window,
        key="document_mode_subwindows",
        text="Document Mode: Subwindows",
        tooltip="Use real internal subwindows inside each workspace document area.",
    )
    subwindow_mode_action.setCheckable(True)
    view_menu.addSeparator()
    view_menu.addAction(reset_layout_action)

    tools_menu = window.menuBar().addMenu("&Tools")
    tools_menu.menuAction().setObjectName("menu_tools")
    tools_menu.setToolTipsVisible(True)
    tools_menu.addSection("Project appearance")
    theme_menu = tools_menu.addMenu("Theme")
    theme_menu.menuAction().setObjectName("menu_tools_theme")
    theme_group = QActionGroup(window)
    theme_group.setObjectName("action_group_theme")
    theme_group.setExclusive(True)
    actions["theme_action_group"] = theme_group
    for key, text in (("theme_light", "Light"), ("theme_dark", "Dark")):
        action = _add_action(
            actions,
            theme_menu,
            window,
            key=key,
            text=text,
            tooltip=f"Apply and save the {text.lower()} theme for the current project.",
        )
        action.setCheckable(True)
        theme_group.addAction(action)
    actions["theme_light"].setChecked(True)
    appearance = _add_action(
        actions,
        tools_menu,
        window,
        key="appearance_settings",
        text="Appearance Settings...",
        tooltip="Edit this project's appearance preferences. Apply to save changes.",
    )
    appearance.setIcon(window.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView))

    help_menu = window.menuBar().addMenu("&Help")
    help_menu.menuAction().setObjectName("menu_help")
    help_menu.setToolTipsVisible(True)
    help_action = _add_action(actions, help_menu, window, key="help_contents", text="Workbench Help",
                              tooltip="Browse the bundled Workbench help alongside your project.")
    help_action.setIcon(window.style().standardIcon(QStyle.StandardPixmap.SP_DialogHelpButton))
    environment = _add_action(actions, help_menu, window, key="environment_info", text="Environment Info",
                              tooltip="Inspect this Workbench process and its runtime information.")
    environment.setIcon(window.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxInformation))
    help_menu.addSeparator()
    _add_action(actions, help_menu, window, key="about_workbench", text="About PyxCybSim Workbench",
                tooltip="Check the running product version, license and third-party notices.")

    return actions


def _add_action(
    actions: dict[str, Any],
    menu: Any,
    window: Any,
    *,
    key: str,
    text: str,
    enabled: bool = True,
    tooltip: str = "",
) -> Any:
    from PySide6.QtGui import QAction

    action = QAction(text, window)
    action.setObjectName(f"action_{key}")
    action.setEnabled(enabled)
    if tooltip:
        action.setToolTip(tooltip)
        action.setStatusTip(tooltip)
    menu.addAction(action)
    actions[key] = action
    return action


def _add_planned_action(
    actions: dict[str, Any],
    menu: Any,
    window: Any,
    *,
    key: str,
    text: str,
    tooltip: str = "Deferred: this workflow action is not wired in this stabilization phase.",
) -> Any:
    return _add_action(
        actions,
        menu,
        window,
        key=key,
        text=text,
        enabled=False,
        tooltip=tooltip,
    )


def _add_checkable_action(
    actions: dict[str, Any],
    menu: Any,
    window: Any,
    *,
    key: str,
    text: str,
) -> Any:
    action = _add_action(actions, menu, window, key=key, text=text)
    action.setCheckable(True)
    action.setChecked(True)
    return action


def _trigger_focus_widget_method(method_name: str) -> None:
    from PySide6.QtWidgets import QApplication

    widget = QApplication.focusWidget()
    method = None if widget is None else getattr(widget, method_name, None)
    if callable(method):
        method()


def _click_focused_notebook_button(window: Any, object_name: str) -> None:
    from PySide6.QtWidgets import QApplication, QPushButton, QWidget

    current = QApplication.focusWidget()
    document = None
    while current is not None and current is not window:
        if current.property("notebook_editable") and window.isAncestorOf(current):
            document = current
            break
        current = current.parent()
    if document is None:
        experiment = window.findChild(QWidget, "experiment_workspace")
        host = getattr(experiment, "_document_host", None)
        document = host.active_document() if host is not None else None
    if document is None or not document.isVisible() or not document.property("notebook_editable"):
        return
    button = document.findChild(QPushButton, object_name)
    if button is not None and button.isEnabled():
        button.click()

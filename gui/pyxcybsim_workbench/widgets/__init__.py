"""Placeholder widgets for the optional PySide6 Workbench shell."""

from .declarative_creation_dialogs import (
    create_experiment_creation_dialog,
    create_model_creation_dialog,
)
from .experiment_workspace import create_experiment_workspace
from .mode_banner import create_mode_banner
from .model_workspace import create_model_workspace
from .monitor_workspace import (
    MonitorWorkspacePlan,
    create_monitor_workspace,
    plan_monitor_workspace,
)
from .plot_viewer import create_plot_viewer_placeholder, create_plot_viewer_widget
from .project_tree import build_project_tree_rows, create_project_tree
from .external_simulation_builder_widgets import (
    create_external_simulation_builder_placeholder,
    create_external_simulation_builder_widget,
)
from .llm_assist import create_llm_assist_placeholder, create_llm_assist_widget
from .simulation_builder_widgets import (
    create_internal_simulation_builder_placeholder,
    create_internal_simulation_builder_widget,
)
from .source_editor import SourceEditorPlan, create_source_editor_for_path, plan_source_editor
from .splash import create_splash_screen, default_splash_path
from .tool_registry import create_tool_registry_placeholder, create_tool_registry_widget

__all__ = [
    "SourceEditorPlan",
    "MonitorWorkspacePlan",
    "build_project_tree_rows",
    "create_experiment_creation_dialog",
    "create_experiment_workspace",
    "create_mode_banner",
    "create_model_creation_dialog",
    "create_model_workspace",
    "create_monitor_workspace",
    "create_plot_viewer_placeholder",
    "create_plot_viewer_widget",
    "create_external_simulation_builder_placeholder",
    "create_external_simulation_builder_widget",
    "create_internal_simulation_builder_placeholder",
    "create_internal_simulation_builder_widget",
    "create_llm_assist_placeholder",
    "create_llm_assist_widget",
    "create_project_tree",
    "create_source_editor_for_path",
    "create_splash_screen",
    "create_tool_registry_placeholder",
    "create_tool_registry_widget",
    "default_splash_path",
    "plan_monitor_workspace",
    "plan_source_editor",
]

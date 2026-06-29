"""Optional PySide6 Workbench widgets.

The package initializer is intentionally lightweight. Import widget modules
directly, or access legacy re-exported names lazily through ``__getattr__``.
"""

from __future__ import annotations

import importlib
from typing import Any

_EXPORTS: dict[str, str] = {
    "SourceEditorPlan": "source_editor",
    "MonitorWorkspacePlan": "monitor_workspace",
    "build_project_tree_rows": "project_tree",
    "create_experiment_creation_dialog": "declarative_creation_dialogs",
    "create_experiment_workspace": "experiment_workspace",
    "create_mode_banner": "mode_banner",
    "create_model_creation_dialog": "declarative_creation_dialogs",
    "create_model_workspace": "model_workspace",
    "create_monitor_workspace": "monitor_workspace",
    "create_plot_viewer_placeholder": "plot_viewer",
    "create_plot_viewer_widget": "plot_viewer",
    "create_external_simulation_builder_placeholder": "external_simulation_builder_widgets",
    "create_external_simulation_builder_widget": "external_simulation_builder_widgets",
    "create_internal_simulation_builder_placeholder": "simulation_builder_widgets",
    "create_internal_simulation_builder_widget": "simulation_builder_widgets",
    "create_llm_assist_placeholder": "llm_assist",
    "create_llm_assist_widget": "llm_assist",
    "create_project_tree": "project_tree",
    "create_source_editor_for_path": "source_editor",
    "create_splash_screen": "splash",
    "create_tool_registry_placeholder": "tool_registry",
    "create_tool_registry_widget": "tool_registry",
    "default_splash_path": "splash",
    "plan_monitor_workspace": "monitor_workspace",
    "plan_source_editor": "source_editor",
}

__all__ = sorted(_EXPORTS)


def __getattr__(name: str) -> Any:
    """Resolve legacy package-level widget exports without eager imports."""

    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = importlib.import_module(f"{__name__}.{module_name}")
    value = getattr(module, name)
    globals()[name] = value
    return value

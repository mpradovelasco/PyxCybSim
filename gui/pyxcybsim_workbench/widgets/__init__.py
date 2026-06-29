"""Placeholder widgets for the optional PySide6 Workbench shell."""

from .experiment_workspace import create_experiment_workspace
from .mode_banner import create_mode_banner
from .model_workspace import create_model_workspace
from .monitor_workspace import create_monitor_workspace
from .project_tree import create_project_tree
from .splash import create_splash_screen, default_splash_path

__all__ = [
    "create_experiment_workspace",
    "create_mode_banner",
    "create_model_workspace",
    "create_monitor_workspace",
    "create_project_tree",
    "create_splash_screen",
    "default_splash_path",
]

"""Non-Qt services for the PyxCybSim Workbench.

Import service modules directly for new code. Package-level names are resolved
lazily for compatibility so startup does not import generation or runtime tools.
"""

from __future__ import annotations

import importlib
from typing import Any

_EXPORTS: dict[str, str] = {
    "ArtifactKind": "artifact_registry",
    "ArtifactRecord": "artifact_registry",
    "ArtifactRegistry": "artifact_registry",
    "ExperimentSpecAnalysis": "experimentspec_service",
    "ExperimentSpecSummary": "experimentspec_service",
    "ExternalRuntimePreflightRequest": "external_runtime_service",
    "ModelSpecAnalysis": "modelspec_service",
    "ModelSpecSummary": "modelspec_service",
    "NotebookCellExecutionRequest": "notebook_kernel_service",
    "NotebookCellExecutionResult": "notebook_kernel_service",
    "NotebookOutputCapture": "monitor_capture_service",
    "NotebookOutputCaptureExport": "monitor_capture_service",
    "OMEditOpenRequest": "omedit_service",
    "ProjectContext": "project_service",
    "ProjectRootNotFoundError": "project_service",
    "ArtifactRefreshSummary": "project_tree_cache_service",
    "ArtifactSnapshotCache": "project_tree_cache_service",
    "ArtifactSnapshotEntry": "project_tree_cache_service",
    "SourceStatus": "source_status",
    "SourceStatusInfo": "source_status",
    "analyze_declarative_source_text": "declarative_language_service",
    "analyze_experiment_spec_file": "experimentspec_service",
    "analyze_experiment_spec_text": "experimentspec_service",
    "analyze_model_spec_file": "modelspec_service",
    "analyze_model_spec_text": "modelspec_service",
    "build_builtin_tool_registry": "plugin_registry",
    "build_external_request_preview": "external_simulation_builder_service",
    "build_external_runtime_preflight_request": "external_runtime_service",
    "build_external_simulation_builder_widget_plan": "external_simulation_builder_service",
    "build_llm_preflight_request": "llm_assist_service",
    "build_llm_prompt_bundle": "llm_assist_service",
    "build_monitor_plot_plan": "plot_service",
    "build_omedit_open_request": "omedit_service",
    "classify_artifact": "artifact_registry",
    "classify_generated_experiment_artifact_status": "experiment_generation_service",
    "classify_generated_model_status": "model_generation_service",
    "classify_generated_simulation_builder_status": "simulation_builder_generation_service",
    "classify_plot_figure_status": "plot_service",
    "classify_source_status": "source_status",
    "capture_notebook_outputs": "monitor_capture_service",
    "capture_summary_text": "monitor_capture_service",
    "complete_declarative_source": "declarative_language_service",
    "describe_table_artifact_table": "result_artifact_service",
    "detect_declarative_source_kind": "declarative_language_service",
    "draft_experiment_spec": "declarative_creation_service",
    "draft_external_simulation_builder_source": "external_simulation_builder_service",
    "draft_model_spec": "declarative_creation_service",
    "find_project_root": "project_service",
    "generate_experiment_notebook": "notebook_generation_service",
    "generate_experiment_runner": "experiment_generation_service",
    "generate_external_simulation_builder_script": "external_simulation_builder_service",
    "generate_internal_simulation_builder_script": "simulation_builder_generation_service",
    "generate_model_from_spec": "model_generation_service",
    "index_experiment_result_artifacts": "result_artifact_service",
    "list_declarative_snippets": "declarative_language_service",
    "NotebookKernelSession": "notebook_kernel_service",
    "NotebookKernelStatus": "notebook_kernel_service",
    "NotebookKernelUnavailableError": "notebook_kernel_service",
    "NotebookSession": "notebook_session_service",
    "NotebookSessionRegistry": "notebook_session_service",
    "plan_experiment_notebook_generation": "notebook_generation_service",
    "plan_experiment_runner_generation": "experiment_generation_service",
    "plan_external_simulation_builder_generation": "external_simulation_builder_service",
    "plan_internal_simulation_builder_generation": "simulation_builder_generation_service",
    "plan_llm_draft": "llm_assist_service",
    "plan_model_generation": "model_generation_service",
    "plan_plot_recipe_for_artifact": "plot_service",
    "plan_tools_for_artifact": "plugin_registry",
    "register_workbench_tool": "plugin_registry",
    "run_internal_experiment_spec": "experiment_execution_service",
    "select_llm_prompt_paths_for_artifact": "llm_assist_service",
    "check_notebook_kernel_dependencies": "notebook_kernel_service",
    "format_notebook_diagnostics": "notebook_kernel_service",
    "format_notebook_execution_result": "notebook_kernel_service",
    "get_notebook_session_registry": "notebook_session_service",
    "summarize_experiment_generation_result": "experiment_generation_service",
    "summarize_experiment_run_result": "result_artifact_service",
    "summarize_external_runtime_preflight_request": "external_runtime_service",
    "summarize_external_simulation_builder_generation_result": "external_simulation_builder_service",
    "summarize_llm_prompt_bundle": "llm_assist_service",
    "summarize_model_generation_result": "model_generation_service",
    "summarize_plot_recipe": "plot_service",
    "summarize_simulation_builder_generation_result": "simulation_builder_generation_service",
    "summarize_tool_plan": "plugin_registry",
    "summarize_tool_registry": "plugin_registry",
    "write_declarative_source": "declarative_creation_service",
    "write_notebook_output_captures": "monitor_capture_service",
    "write_plot_figure": "plot_service",
    "notebook_session_key": "notebook_session_service",
    "normalize_notebook_path": "notebook_session_service",
}

__all__ = sorted(_EXPORTS)


def __getattr__(name: str) -> Any:
    """Resolve legacy package-level service exports without eager imports."""

    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = importlib.import_module(f"{__name__}.{module_name}")
    value = getattr(module, name)
    globals()[name] = value
    return value

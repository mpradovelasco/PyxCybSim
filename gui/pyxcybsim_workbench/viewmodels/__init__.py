"""Viewmodel DTOs shared by Workbench services and future widgets.

Package-level names are resolved lazily so importing a small DTO module does
not import unrelated services or builder/runtime helpers.
"""

from __future__ import annotations

import importlib
from typing import Any

_EXPORTS: dict[str, str] = {
    "DeclarativeCompletionItem": "declarative_language",
    "DeclarativeCompletionItemKind": "declarative_language",
    "DeclarativeCompletionRequest": "declarative_language",
    "DeclarativeCompletionResponse": "declarative_language",
    "DeclarativeLanguageDiagnostics": "declarative_language",
    "DeclarativeLanguageKind": "declarative_language",
    "DeclarativeSourceDraft": "declarative_creation",
    "DeclarativeSourceKind": "declarative_creation",
    "DeclarativeSourceWriteResult": "declarative_creation",
    "DeclarativeSnippet": "declarative_language",
    "DiagnosticStage": "diagnostics",
    "ExperimentExecutionFailureKind": "execution",
    "ExperimentExecutionRequest": "execution",
    "ExperimentExecutionResult": "execution",
    "ExperimentExecutionStatus": "execution",
    "ExperimentGenerationActionStatus": "experiment_generation",
    "ExperimentGenerationFailureKind": "experiment_generation",
    "ExperimentGenerationPlan": "experiment_generation",
    "ExperimentGenerationRequest": "experiment_generation",
    "ExperimentGenerationResult": "experiment_generation",
    "ExperimentInitialStateDraft": "declarative_creation",
    "ExperimentNotebookGenerationRequest": "experiment_generation",
    "ExperimentNotebookMode": "experiment_generation",
    "ExperimentOutputDraft": "declarative_creation",
    "ExperimentResultArtifactIndex": "results",
    "ExperimentResultSummary": "results",
    "ExperimentRunnerKind": "experiment_generation",
    "ExperimentSpecDraftFields": "declarative_creation",
    "ExternalRequestPreview": "external_simulation_builder",
    "ExternalRuntimeEvidenceStatus": "external_simulation_builder",
    "ExternalSimulationBuilderGenerationPlan": "external_simulation_builder",
    "ExternalSimulationBuilderGenerationRequest": "external_simulation_builder",
    "ExternalSimulationBuilderGenerationResult": "external_simulation_builder",
    "ExternalSimulationBuilderWidgetPlan": "external_simulation_builder",
    "ExternalVariablePreview": "external_simulation_builder",
    "GeneratedExperimentArtifactStatus": "experiment_generation",
    "GeneratedModelOutputStatus": "model_generation",
    "GeneratedSimulationBuilderArtifactStatus": "simulation_builder_generation",
    "InternalSimulationBuilderWidgetPlan": "simulation_builder_widgets",
    "LlmAssistMode": "llm_assist",
    "LlmAssistRequest": "llm_assist",
    "LlmContextSnippet": "llm_assist",
    "LlmDraftFailureKind": "llm_assist",
    "LlmDraftPlan": "llm_assist",
    "LlmDraftResult": "llm_assist",
    "LlmDraftStatus": "llm_assist",
    "LlmPreflightRequest": "llm_assist",
    "LlmPromptBundle": "llm_assist",
    "LlmPromptLayer": "llm_assist",
    "LlmProviderPlanStatus": "llm_assist",
    "ModelGenerationActionStatus": "model_generation",
    "ModelGenerationFailureKind": "model_generation",
    "ModelGenerationPlan": "model_generation",
    "ModelGenerationRequest": "model_generation",
    "ModelGenerationResult": "model_generation",
    "ModelSpecDraftFields": "declarative_creation",
    "MonitorPlotPlan": "plots",
    "PlotColumnSummary": "plots",
    "PlotFigureStatus": "plots",
    "PlotKind": "plots",
    "PlotRecipe": "plots",
    "PlotRecipePlan": "plots",
    "PlotRenderFailureKind": "plots",
    "PlotRenderResult": "plots",
    "PlotRenderStatus": "plots",
    "ResultArtifactSummary": "results",
    "ResultTableSummary": "results",
    "SimulationBuilderGenerationActionStatus": "simulation_builder_generation",
    "SimulationBuilderGenerationFailureKind": "simulation_builder_generation",
    "SimulationBuilderGenerationPlan": "simulation_builder_generation",
    "SimulationBuilderGenerationRequest": "simulation_builder_generation",
    "SimulationBuilderGenerationResult": "simulation_builder_generation",
    "WorkbenchDiagnostic": "diagnostics",
    "WorkbenchToolAvailability": "plugin_registry",
    "WorkbenchToolCapability": "plugin_registry",
    "WorkbenchToolCategory": "plugin_registry",
    "WorkbenchToolDescriptor": "plugin_registry",
    "WorkbenchToolPlan": "plugin_registry",
    "WorkbenchToolPlanItem": "plugin_registry",
    "WorkbenchToolPlanStatus": "plugin_registry",
    "WorkbenchToolRegistry": "plugin_registry",
    "build_internal_simulation_builder_widget_plan": "simulation_builder_widgets",
    "draft_internal_simulation_builder_source": "simulation_builder_widgets",
}

__all__ = sorted(_EXPORTS)


def __getattr__(name: str) -> Any:
    """Resolve legacy package-level viewmodel exports without eager imports."""

    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = importlib.import_module(f"{__name__}.{module_name}")
    value = getattr(module, name)
    globals()[name] = value
    return value

"""Deterministic built-in Workbench tool registry and compatibility planning."""

from __future__ import annotations

from pathlib import Path

from ..viewmodels.diagnostics import DiagnosticStage, WorkbenchDiagnostic
from ..viewmodels.plugin_registry import (
    ANY_ARTIFACT_KIND,
    ANY_SOURCE_STATUS,
    WorkbenchToolAvailability,
    WorkbenchToolCapability,
    WorkbenchToolCategory,
    WorkbenchToolDescriptor,
    WorkbenchToolPlan,
    WorkbenchToolPlanItem,
    WorkbenchToolPlanStatus,
    WorkbenchToolRegistry,
)
from .artifact_registry import ArtifactKind, classify_artifact
from .external_runtime_service import build_external_runtime_preflight_request
from .omedit_service import build_omedit_open_request
from .source_status import SourceStatus, classify_source_status


def build_builtin_tool_registry() -> WorkbenchToolRegistry:
    """Build the deterministic registry of built-in Workbench tools."""

    registry = WorkbenchToolRegistry(
        provenance=(
            ("registry", "built_in"),
            ("execution", "descriptive_only"),
        )
    )
    for tool in _builtin_tool_descriptors():
        registry = register_workbench_tool(registry, tool)
    return registry


def register_workbench_tool(
    registry: WorkbenchToolRegistry,
    tool: WorkbenchToolDescriptor,
) -> WorkbenchToolRegistry:
    """Return a new registry with ``tool`` unless its id already exists."""

    if tool.tool_id in registry.tool_ids:
        diagnostic = WorkbenchDiagnostic(
            severity="error",
            message=f"Duplicate Workbench tool id: {tool.tool_id}",
            stage=DiagnosticStage.INTERNAL,
            code="duplicate_tool_id",
            hint="Tool ids must be stable and unique.",
        )
        return WorkbenchToolRegistry(
            tools=registry.tools,
            diagnostics=registry.diagnostics + (diagnostic,),
            provenance=registry.provenance,
        )
    return WorkbenchToolRegistry(
        tools=registry.tools + (tool,),
        diagnostics=registry.diagnostics,
        provenance=registry.provenance,
    )


def plan_tools_for_artifact(
    path: str | Path,
    *,
    project_root: str | Path | None = None,
    registry: WorkbenchToolRegistry | None = None,
    include_incompatible: bool = False,
) -> WorkbenchToolPlan:
    """Plan compatible built-in tools for a selected artifact without executing them."""

    artifact_path = Path(path)
    root = None if project_root is None else Path(project_root)
    artifact_kind = classify_artifact(artifact_path, project_root=root).value
    source_status = classify_source_status(artifact_path, project_root=root).status.value
    active_registry = registry or build_builtin_tool_registry()

    compatible: list[WorkbenchToolPlanItem] = []
    incompatible: list[WorkbenchToolPlanItem] = []
    for tool in active_registry.tools:
        if tool.supports(artifact_kind=artifact_kind, source_status=source_status):
            compatible.append(
                WorkbenchToolPlanItem(
                    tool=tool,
                    status=WorkbenchToolPlanStatus.COMPATIBLE,
                    planned_action_label=tool.planned_action_label,
                    command=_planned_command_for_tool(tool, artifact_path, artifact_kind),
                    provenance=(
                        ("tool_id", tool.tool_id),
                        ("artifact_kind", artifact_kind),
                        ("source_status", source_status),
                        ("execution", "not_executed"),
                    ),
                )
            )
        elif include_incompatible:
            incompatible.append(
                WorkbenchToolPlanItem(
                    tool=tool,
                    status=WorkbenchToolPlanStatus.INCOMPATIBLE,
                    planned_action_label=tool.planned_action_label,
                )
            )

    return WorkbenchToolPlan(
        artifact_path=artifact_path,
        artifact_kind=artifact_kind,
        source_status=source_status,
        compatible_tools=tuple(compatible),
        incompatible_tools=tuple(incompatible),
        diagnostics=active_registry.diagnostics,
        provenance=(
            ("artifact_path", str(artifact_path)),
            ("artifact_kind", artifact_kind),
            ("source_status", source_status),
            ("registry_execution", "descriptive_only"),
        ),
    )


def summarize_tool_registry(
    registry: WorkbenchToolRegistry,
) -> tuple[tuple[str, str], ...]:
    """Return stable metadata pairs for registry previews."""

    return (
        ("tool_count", str(registry.tool_count)),
        ("tool_ids", ",".join(registry.tool_ids)),
        ("diagnostic_count", str(len(registry.diagnostics))),
    )


def summarize_tool_plan(plan: WorkbenchToolPlan) -> tuple[tuple[str, str], ...]:
    """Return stable metadata pairs for artifact-tool plan previews."""

    command_tool_ids = tuple(item.tool_id for item in plan.compatible_tools if item.command)
    return (
        ("artifact_path", "" if plan.artifact_path is None else str(plan.artifact_path)),
        ("artifact_kind", plan.artifact_kind),
        ("source_status", plan.source_status),
        ("compatible_tool_count", str(plan.compatible_tool_count)),
        ("compatible_tool_ids", ",".join(plan.compatible_tool_ids)),
        ("command_tool_ids", ",".join(command_tool_ids)),
        ("diagnostic_count", str(len(plan.diagnostics))),
    )


def _builtin_tool_descriptors() -> tuple[WorkbenchToolDescriptor, ...]:
    source_statuses = _source_status_values(
        SourceStatus.SOURCE,
        SourceStatus.GENERATED,
        SourceStatus.STALE_GENERATED,
        SourceStatus.DETACHED,
        SourceStatus.OUTPUT,
        SourceStatus.EXTERNAL_ARTIFACT,
        SourceStatus.UNKNOWN,
    )
    reviewable_statuses = _source_status_values(
        SourceStatus.SOURCE,
        SourceStatus.GENERATED,
        SourceStatus.STALE_GENERATED,
        SourceStatus.DETACHED,
        SourceStatus.OUTPUT,
        SourceStatus.UNKNOWN,
    )
    editable_statuses = _source_status_values(SourceStatus.SOURCE, SourceStatus.DETACHED)
    result_kinds = _artifact_kind_values(
        ArtifactKind.DATASET_OUTPUT,
        ArtifactKind.METRIC_OUTPUT,
        ArtifactKind.SUMMARY_OUTPUT,
        ArtifactKind.EXPORT_OUTPUT,
    )
    return (
        WorkbenchToolDescriptor(
            tool_id="source.preview",
            label="Source Preview",
            category=WorkbenchToolCategory.SOURCE,
            capability_kind=WorkbenchToolCapability.PREVIEW_SOURCE,
            compatible_artifact_kinds=(ANY_ARTIFACT_KIND,),
            compatible_source_statuses=source_statuses,
            planned_action_label="Preview selected artifact",
            ownership_note="Read-only preview; no source mutation.",
        ),
        WorkbenchToolDescriptor(
            tool_id="source.edit",
            label="Source Editing",
            category=WorkbenchToolCategory.SOURCE,
            capability_kind=WorkbenchToolCapability.EDIT_SOURCE,
            compatible_artifact_kinds=(ANY_ARTIFACT_KIND,),
            compatible_source_statuses=editable_statuses,
            planned_action_label="Edit authoritative or detached source",
            ownership_note="Generated and output artifacts remain protected.",
        ),
        WorkbenchToolDescriptor(
            tool_id="source.open_external",
            label="Open Externally",
            category=WorkbenchToolCategory.SOURCE,
            capability_kind=WorkbenchToolCapability.OPEN_EXTERNAL,
            compatible_artifact_kinds=(ANY_ARTIFACT_KIND,),
            compatible_source_statuses=source_statuses,
            planned_action_label="Plan external editor request",
            ownership_note="External editor launch remains a user-owned action.",
        ),
        WorkbenchToolDescriptor(
            tool_id="declarative.create_model",
            label="Create Model Spec",
            category=WorkbenchToolCategory.CREATION,
            capability_kind=WorkbenchToolCapability.CREATE_DECLARATIVE_SOURCE,
            compatible_artifact_kinds=(),
            compatible_source_statuses=(),
            planned_action_label="Open model-spec creation dialog",
            ownership_note="Creates a user-owned `.modelspec` source when explicitly saved.",
        ),
        WorkbenchToolDescriptor(
            tool_id="declarative.create_experiment",
            label="Create Experiment Spec",
            category=WorkbenchToolCategory.CREATION,
            capability_kind=WorkbenchToolCapability.CREATE_DECLARATIVE_SOURCE,
            compatible_artifact_kinds=(),
            compatible_source_statuses=(),
            planned_action_label="Open experiment-spec creation dialog",
            ownership_note="Creates a user-owned `.experimentspec` source when explicitly saved.",
        ),
        WorkbenchToolDescriptor(
            tool_id="declarative.dsl_assist",
            label="Declarative DSL Assistance",
            category=WorkbenchToolCategory.LANGUAGE,
            capability_kind=WorkbenchToolCapability.LANGUAGE_ASSIST,
            compatible_artifact_kinds=_artifact_kind_values(
                ArtifactKind.MODEL_SPEC,
                ArtifactKind.EXPERIMENT_SPEC,
            ),
            compatible_source_statuses=_source_status_values(SourceStatus.SOURCE),
            planned_action_label="Plan declarative language assistance",
            ownership_note="Diagnostics and completions are advisory; source remains authoritative.",
        ),
        WorkbenchToolDescriptor(
            tool_id="model.generate_from_spec",
            label="Generate Python Model",
            category=WorkbenchToolCategory.GENERATION,
            capability_kind=WorkbenchToolCapability.GENERATE_DERIVED_ARTIFACT,
            compatible_artifact_kinds=_artifact_kind_values(ArtifactKind.MODEL_SPEC),
            compatible_source_statuses=_source_status_values(SourceStatus.SOURCE),
            planned_action_label="Plan `.modelspec` to Python model generation",
            ownership_note="The `.modelspec` remains authoritative; Python output is derived.",
        ),
        WorkbenchToolDescriptor(
            tool_id="experiment.generate_runner",
            label="Generate Experiment Runner",
            category=WorkbenchToolCategory.GENERATION,
            capability_kind=WorkbenchToolCapability.GENERATE_DERIVED_ARTIFACT,
            compatible_artifact_kinds=_artifact_kind_values(ArtifactKind.EXPERIMENT_SPEC),
            compatible_source_statuses=_source_status_values(SourceStatus.SOURCE),
            planned_action_label="Plan `.experimentspec` runner generation",
            ownership_note="The `.experimentspec` remains authoritative; runner is derived.",
        ),
        WorkbenchToolDescriptor(
            tool_id="experiment.plan_notebook",
            label="Plan Experiment Notebook",
            category=WorkbenchToolCategory.GENERATION,
            capability_kind=WorkbenchToolCapability.GENERATE_DERIVED_ARTIFACT,
            compatible_artifact_kinds=_artifact_kind_values(ArtifactKind.GENERATED_EXPERIMENT_RUNNER),
            compatible_source_statuses=_source_status_values(
                SourceStatus.GENERATED,
                SourceStatus.STALE_GENERATED,
            ),
            planned_action_label="Plan notebook scaffold from generated runner",
            ownership_note="Notebook generation remains explicit and derived from the runner/spec.",
        ),
        WorkbenchToolDescriptor(
            tool_id="simulation_builder.generate_script",
            label="Generate Simulation-Builder Script",
            category=WorkbenchToolCategory.GENERATION,
            capability_kind=WorkbenchToolCapability.GENERATE_DERIVED_ARTIFACT,
            compatible_artifact_kinds=_artifact_kind_values(ArtifactKind.SIMULATION_BUILDER),
            compatible_source_statuses=_source_status_values(SourceStatus.SOURCE),
            planned_action_label="Plan builder JSON to Python script generation",
            ownership_note="The `*.simulationbuilder.json` file remains authoritative.",
        ),
        WorkbenchToolDescriptor(
            tool_id="experiment.execution_plan",
            label="Internal Experiment Execution",
            category=WorkbenchToolCategory.EXECUTION,
            capability_kind=WorkbenchToolCapability.PLAN_EXECUTION,
            availability=WorkbenchToolAvailability.PROVISIONAL,
            compatible_artifact_kinds=_artifact_kind_values(ArtifactKind.EXPERIMENT_SPEC),
            compatible_source_statuses=_source_status_values(SourceStatus.SOURCE),
            planned_action_label="Plan internal `.experimentspec` execution",
            ownership_note="Registry describes execution availability but never runs simulations.",
        ),
        WorkbenchToolDescriptor(
            tool_id="results.summarize",
            label="Result Summary",
            category=WorkbenchToolCategory.RESULTS,
            capability_kind=WorkbenchToolCapability.SUMMARIZE_RESULTS,
            compatible_artifact_kinds=result_kinds,
            compatible_source_statuses=_source_status_values(SourceStatus.OUTPUT),
            planned_action_label="Plan stored result summary",
            ownership_note="Stored result artifacts are inspected read-only.",
        ),
        WorkbenchToolDescriptor(
            tool_id="plots.recipe",
            label="Plot Recipe",
            category=WorkbenchToolCategory.VISUALIZATION,
            capability_kind=WorkbenchToolCapability.BUILD_PLOT_RECIPE,
            compatible_artifact_kinds=result_kinds,
            compatible_source_statuses=_source_status_values(SourceStatus.OUTPUT),
            planned_action_label="Plan reproducible plot recipe",
            ownership_note="Plot recipes are derived from stored result artifacts.",
        ),
        WorkbenchToolDescriptor(
            tool_id="llm.prompt_assist",
            label="LLM Prompt Assistance",
            category=WorkbenchToolCategory.LLM,
            capability_kind=WorkbenchToolCapability.PLAN_LLM_DRAFT,
            compatible_artifact_kinds=(ANY_ARTIFACT_KIND,),
            compatible_source_statuses=reviewable_statuses,
            planned_action_label="Plan review-first LLM prompt bundle",
            ownership_note="Provider execution and source insertion remain disabled by default.",
        ),
        WorkbenchToolDescriptor(
            tool_id="external.runtime_preflight",
            label="External Runtime Preflight",
            category=WorkbenchToolCategory.EXTERNAL,
            capability_kind=WorkbenchToolCapability.PLAN_PREFLIGHT,
            compatible_artifact_kinds=_artifact_kind_values(
                ArtifactKind.EXTERNAL_FMU,
                ArtifactKind.EXTERNAL_MODELICA,
            ),
            compatible_source_statuses=_source_status_values(SourceStatus.EXTERNAL_ARTIFACT),
            planned_action_label="Plan external-runtime preflight command",
            ownership_note="The registry only exposes the preflight command; it does not run it.",
            command=build_external_runtime_preflight_request().command,
        ),
        WorkbenchToolDescriptor(
            tool_id="external.omedit_open",
            label="Open Modelica In OMEdit",
            category=WorkbenchToolCategory.EXTERNAL,
            capability_kind=WorkbenchToolCapability.PLAN_EXTERNAL_TOOL,
            availability=WorkbenchToolAvailability.PROVISIONAL,
            compatible_artifact_kinds=_artifact_kind_values(ArtifactKind.EXTERNAL_MODELICA),
            compatible_source_statuses=_source_status_values(SourceStatus.EXTERNAL_ARTIFACT),
            planned_action_label="Plan OMEdit open command",
            ownership_note="OMEdit process launch remains outside registry execution.",
            command=("OMEdit", "<package.mo>"),
        ),
    )


def _planned_command_for_tool(
    tool: WorkbenchToolDescriptor,
    artifact_path: Path,
    artifact_kind: str,
) -> tuple[str, ...]:
    if tool.tool_id == "external.runtime_preflight":
        include_modelica = artifact_kind == ArtifactKind.EXTERNAL_MODELICA.value
        include_fmu = artifact_kind == ArtifactKind.EXTERNAL_FMU.value
        return build_external_runtime_preflight_request(
            include_modelica=include_modelica,
            include_fmu=include_fmu,
        ).command
    if tool.tool_id == "external.omedit_open":
        return build_omedit_open_request(package_path=artifact_path).command
    return tool.command


def _artifact_kind_values(*kinds: ArtifactKind) -> tuple[str, ...]:
    return tuple(kind.value for kind in kinds)


def _source_status_values(*statuses: SourceStatus) -> tuple[str, ...]:
    return tuple(status.value for status in statuses)

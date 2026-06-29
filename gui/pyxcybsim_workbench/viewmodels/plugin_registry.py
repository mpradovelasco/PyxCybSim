"""Qt-independent DTOs for the Workbench built-in tool registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .diagnostics import WorkbenchDiagnostic


ANY_ARTIFACT_KIND = "*"
ANY_SOURCE_STATUS = "*"


class WorkbenchToolCategory(StrEnum):
    """High-level Workbench tool grouping."""

    SOURCE = "source"
    CREATION = "creation"
    LANGUAGE = "language"
    GENERATION = "generation"
    EXECUTION = "execution"
    RESULTS = "results"
    VISUALIZATION = "visualization"
    LLM = "llm"
    EXTERNAL = "external"


class WorkbenchToolCapability(StrEnum):
    """Stable capability kind for registry descriptors."""

    PREVIEW_SOURCE = "preview_source"
    EDIT_SOURCE = "edit_source"
    OPEN_EXTERNAL = "open_external"
    CREATE_DECLARATIVE_SOURCE = "create_declarative_source"
    LANGUAGE_ASSIST = "language_assist"
    GENERATE_DERIVED_ARTIFACT = "generate_derived_artifact"
    PLAN_EXECUTION = "plan_execution"
    SUMMARIZE_RESULTS = "summarize_results"
    BUILD_PLOT_RECIPE = "build_plot_recipe"
    PLAN_LLM_DRAFT = "plan_llm_draft"
    PLAN_PREFLIGHT = "plan_preflight"
    PLAN_EXTERNAL_TOOL = "plan_external_tool"


class WorkbenchToolAvailability(StrEnum):
    """Registry availability for current and future tools."""

    BUILT_IN = "built_in"
    PROVISIONAL = "provisional"
    DEFERRED = "deferred"


class WorkbenchToolPlanStatus(StrEnum):
    """Compatibility status for one selected artifact."""

    COMPATIBLE = "compatible"
    INCOMPATIBLE = "incompatible"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class WorkbenchToolDescriptor:
    """Small, serializable-friendly descriptor for a built-in Workbench tool."""

    tool_id: str
    label: str
    category: WorkbenchToolCategory
    capability_kind: WorkbenchToolCapability
    availability: WorkbenchToolAvailability = WorkbenchToolAvailability.BUILT_IN
    compatible_artifact_kinds: tuple[str, ...] = (ANY_ARTIFACT_KIND,)
    compatible_source_statuses: tuple[str, ...] = (ANY_SOURCE_STATUS,)
    planned_action_label: str = ""
    ownership_note: str = ""
    command: tuple[str, ...] = ()
    provenance: tuple[tuple[str, str], ...] = ()
    metadata: MappingProxyType[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        object.__setattr__(self, "tool_id", str(self.tool_id))
        object.__setattr__(self, "label", str(self.label))
        object.__setattr__(self, "category", WorkbenchToolCategory(str(self.category)))
        object.__setattr__(self, "capability_kind", WorkbenchToolCapability(str(self.capability_kind)))
        object.__setattr__(self, "availability", WorkbenchToolAvailability(str(self.availability)))
        object.__setattr__(self, "compatible_artifact_kinds", tuple(self.compatible_artifact_kinds))
        object.__setattr__(self, "compatible_source_statuses", tuple(self.compatible_source_statuses))
        object.__setattr__(self, "command", tuple(self.command))
        object.__setattr__(self, "provenance", tuple(self.provenance))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    def supports(self, *, artifact_kind: str, source_status: str) -> bool:
        """Return whether this descriptor is compatible with an artifact/status pair."""

        return _matches(self.compatible_artifact_kinds, artifact_kind) and _matches(
            self.compatible_source_statuses,
            source_status,
        )


@dataclass(frozen=True)
class WorkbenchToolRegistry:
    """Deterministic registry of built-in Workbench tool descriptors."""

    tools: tuple[WorkbenchToolDescriptor, ...] = ()
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    provenance: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "tools", tuple(self.tools))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", tuple(self.provenance))

    @property
    def tool_count(self) -> int:
        """Return the number of registered tool descriptors."""

        return len(self.tools)

    @property
    def tool_ids(self) -> tuple[str, ...]:
        """Return tool ids in registry order."""

        return tuple(tool.tool_id for tool in self.tools)


@dataclass(frozen=True)
class WorkbenchToolPlanItem:
    """One tool descriptor planned for a selected artifact."""

    tool: WorkbenchToolDescriptor
    status: WorkbenchToolPlanStatus = WorkbenchToolPlanStatus.COMPATIBLE
    planned_action_label: str = ""
    command: tuple[str, ...] = ()
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    provenance: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", WorkbenchToolPlanStatus(str(self.status)))
        object.__setattr__(self, "command", tuple(self.command))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", tuple(self.provenance))

    @property
    def tool_id(self) -> str:
        """Return the descriptor id for compact test/UI access."""

        return self.tool.tool_id


@dataclass(frozen=True)
class WorkbenchToolPlan:
    """Artifact compatibility plan for the built-in registry."""

    artifact_path: Path | None
    artifact_kind: str = "unknown"
    source_status: str = "unknown"
    compatible_tools: tuple[WorkbenchToolPlanItem, ...] = ()
    incompatible_tools: tuple[WorkbenchToolPlanItem, ...] = ()
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    provenance: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if self.artifact_path is not None:
            object.__setattr__(self, "artifact_path", Path(self.artifact_path))
        object.__setattr__(self, "compatible_tools", tuple(self.compatible_tools))
        object.__setattr__(self, "incompatible_tools", tuple(self.incompatible_tools))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", tuple(self.provenance))

    @property
    def compatible_tool_ids(self) -> tuple[str, ...]:
        """Return compatible tool ids in registry order."""

        return tuple(item.tool_id for item in self.compatible_tools)

    @property
    def compatible_tool_count(self) -> int:
        """Return the number of compatible tool plans."""

        return len(self.compatible_tools)


def _matches(values: tuple[str, ...], selected: str) -> bool:
    return ANY_ARTIFACT_KIND in values or selected in values

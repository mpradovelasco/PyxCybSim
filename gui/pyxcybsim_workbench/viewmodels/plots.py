"""Qt-independent plot recipe DTOs for Workbench Monitor views."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .diagnostics import WorkbenchDiagnostic


class PlotKind(StrEnum):
    """Supported plot recipe kinds."""

    LINE = "line"
    SCATTER = "scatter"
    PROFILE = "profile"


class PlotFigureStatus(StrEnum):
    """Filesystem status for a derived plot figure."""

    MISSING = "missing"
    CURRENT = "current"
    STALE = "stale"
    OVERWRITE_REQUIRED = "overwrite_required"
    UNKNOWN = "unknown"


class PlotRenderStatus(StrEnum):
    """High-level status for plot planning or rendering."""

    PLANNED = "planned"
    WRITTEN = "written"
    SKIPPED = "skipped"
    BLOCKED = "blocked"
    FAILED = "failed"


class PlotRenderFailureKind(StrEnum):
    """Stable failure classification for UI and logs."""

    NONE = "none"
    MISSING_SOURCE = "missing_source"
    UNSUPPORTED_SOURCE = "unsupported_source"
    EMPTY_TABLE = "empty_table"
    NO_NUMERIC_VALUES = "no_numeric_values"
    PROTECTED_OUTPUT = "protected_output"
    BACKEND_UNAVAILABLE = "backend_unavailable"
    READ = "read"
    WRITE = "write"
    INTERNAL = "internal"


@dataclass(frozen=True)
class PlotColumnSummary:
    """One table column and its inferred plotting role."""

    name: str
    numeric: bool = False
    role: str = "metadata"


@dataclass(frozen=True)
class PlotRecipe:
    """A reproducible plot recipe derived from a stored artifact."""

    source_path: Path | None
    table_key: str
    plot_kind: PlotKind
    x_column: str
    y_columns: tuple[str, ...]
    group_by: tuple[str, ...] = ()
    color_by: str | None = None
    facet_by: str | None = None
    title: str = ""
    output_path: Path | None = None
    columns: tuple[PlotColumnSummary, ...] = ()
    row_count: int | None = None
    provenance: tuple[tuple[str, str], ...] = ()
    metadata: MappingProxyType[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if self.source_path is not None:
            object.__setattr__(self, "source_path", Path(self.source_path))
        if self.output_path is not None:
            object.__setattr__(self, "output_path", Path(self.output_path))
        object.__setattr__(self, "plot_kind", PlotKind(str(self.plot_kind)))
        object.__setattr__(self, "y_columns", tuple(str(item) for item in self.y_columns))
        object.__setattr__(self, "group_by", tuple(str(item) for item in self.group_by))
        object.__setattr__(self, "columns", tuple(self.columns))
        object.__setattr__(self, "provenance", tuple(self.provenance))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def column_names(self) -> tuple[str, ...]:
        """Return the table column names in source order."""

        return tuple(column.name for column in self.columns)


@dataclass(frozen=True)
class PlotRecipePlan:
    """Plan for a derived plot recipe and optional figure artifact."""

    recipe: PlotRecipe | None
    output_status: PlotFigureStatus = PlotFigureStatus.UNKNOWN
    overwrite_required: bool = False
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    message: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "output_status", PlotFigureStatus(str(self.output_status)))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))


@dataclass(frozen=True)
class PlotRenderResult:
    """Result returned by plot recipe planning or figure writing."""

    status: PlotRenderStatus
    failure_kind: PlotRenderFailureKind = PlotRenderFailureKind.NONE
    plan: PlotRecipePlan | None = None
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    message: str = ""
    metadata: MappingProxyType[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", PlotRenderStatus(str(self.status)))
        object.__setattr__(self, "failure_kind", PlotRenderFailureKind(str(self.failure_kind)))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def ok(self) -> bool:
        """Whether the request completed without an error status."""

        return self.status in {PlotRenderStatus.PLANNED, PlotRenderStatus.WRITTEN}


@dataclass(frozen=True)
class MonitorPlotPlan:
    """Monitor-facing plot recipe previews derived from result artifacts."""

    recipes: tuple[PlotRecipe, ...] = ()
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "recipes", tuple(self.recipes))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))

    @property
    def recipe_count(self) -> int:
        """Return the number of planned recipe previews."""

        return len(self.recipes)

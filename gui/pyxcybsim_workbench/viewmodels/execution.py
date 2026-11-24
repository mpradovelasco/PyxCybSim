"""Qt-independent execution DTOs for internal `.experimentspec` runs."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

from .diagnostics import WorkbenchDiagnostic
from .results import ExperimentResultSummary


class ExperimentExecutionStatus(StrEnum):
    """High-level execution outcome for Workbench services."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"
    BLOCKED = "blocked"


class ExperimentExecutionFailureKind(StrEnum):
    """Failure classification without hiding the source diagnostic."""

    NONE = "none"
    MISSING_SOURCE = "missing_source"
    WRONG_SUFFIX = "wrong_suffix"
    PARSE = "parse"
    VALIDATION = "validation"
    MODEL_BINDING = "model_binding"
    ISOLATION_REQUIRED = "isolation_required"
    EXTERNAL_OUT_OF_SCOPE = "external_out_of_scope"
    EXECUTION = "execution"
    INTERNAL = "internal"


@dataclass(frozen=True)
class ExperimentExecutionRequest:
    """Request to execute one authoritative internal `.experimentspec` source."""

    path: Path | str
    validate: bool = True


@dataclass(frozen=True)
class ExperimentExecutionResult:
    """Result of an explicit Workbench execution request."""

    requested_path: Path
    status: ExperimentExecutionStatus
    failure_kind: ExperimentExecutionFailureKind = ExperimentExecutionFailureKind.NONE
    message: str = ""
    experiment_name: str | None = None
    source_path: Path | None = None
    diagnostics: tuple[WorkbenchDiagnostic, ...] = ()
    summary: ExperimentResultSummary | None = None
    raw_result: Any | None = None

    @property
    def ok(self) -> bool:
        """Whether execution completed and produced a core result."""

        return self.status is ExperimentExecutionStatus.SUCCEEDED

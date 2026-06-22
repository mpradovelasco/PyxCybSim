"""Private helpers for direct OpenModelica result-file provenance."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable, Literal, Mapping


ResultFileSource = Literal["openmodelica_response", "derived", "unknown"]
WorkingDirectoryOwner = Literal["runtime_temporary", "caller_supplied", "unknown"]
CleanupStatus = Literal[
    "not_attempted",
    "success",
    "preserved_caller_owned",
    "failed_best_effort",
]
DiagnosticSeverity = Literal["info", "warning", "error"]


@dataclass(frozen=True)
class OMResultFileDiagnostic:
    """Diagnostic emitted by result-file lifecycle helpers."""

    message: str
    severity: DiagnosticSeverity = "warning"
    source: str = "result_file_cleanup"
    exception_type: str | None = None
    exception_message: str | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class OMResultFileProvenance:
    """Normalized direct OM result-file provenance."""

    path: Path | None
    format: str | None = None
    source: ResultFileSource = "unknown"
    working_directory: Path | None = None
    working_directory_owner: WorkingDirectoryOwner = "unknown"

    def __post_init__(self) -> None:
        if self.path is not None:
            object.__setattr__(self, "path", Path(self.path))
        if self.working_directory is not None:
            object.__setattr__(self, "working_directory", Path(self.working_directory))

    def to_provenance(self) -> dict[str, Any]:
        """Return JSON-friendly provenance fields."""
        return {
            "result_file": None if self.path is None else str(self.path),
            "result_file_format": self.format,
            "result_file_source": self.source,
            "working_directory": None if self.working_directory is None else str(self.working_directory),
            "working_directory_owner": self.working_directory_owner,
        }


@dataclass(frozen=True)
class OMCleanupReport:
    """Outcome of best-effort result-file working-directory cleanup."""

    status: CleanupStatus
    attempted: bool = False
    diagnostics: tuple[OMResultFileDiagnostic, ...] = ()
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


def normalize_result_file(
    value: Any,
    *,
    working_directory: str | Path,
    source: ResultFileSource = "openmodelica_response",
    working_directory_owner: WorkingDirectoryOwner = "unknown",
) -> OMResultFileProvenance:
    """Normalize an OpenModelica result-file response into provenance."""
    working_dir = Path(working_directory)
    if value is None or value == "":
        return OMResultFileProvenance(
            path=None,
            source="unknown",
            working_directory=working_dir,
            working_directory_owner=working_directory_owner,
        )
    text = str(value).strip().strip('"')
    path = Path(text)
    if not path.is_absolute():
        path = working_dir / path
    return OMResultFileProvenance(
        path=path,
        format=result_file_format(path),
        source=source,
        working_directory=working_dir,
        working_directory_owner=working_directory_owner,
    )


def result_file_format(path: str | Path | None) -> str | None:
    """Return a lower-case result-file extension without the leading dot."""
    if path is None:
        return None
    suffix = Path(path).suffix.lower().lstrip(".")
    return suffix or None


def cleanup_working_directory(
    cleanup: Callable[[], None] | None,
    *,
    working_directory: str | Path | None,
    owner: WorkingDirectoryOwner,
    result_file: str | Path | None = None,
) -> OMCleanupReport:
    """Perform best-effort runtime cleanup without deleting caller-owned dirs."""
    provenance = {
        "cleanup_policy": "best_effort",
        "working_directory": None if working_directory is None else str(working_directory),
        "working_directory_owner": owner,
        "result_file": None if result_file is None else str(result_file),
    }
    if owner == "caller_supplied":
        return OMCleanupReport(
            status="preserved_caller_owned",
            attempted=False,
            provenance={**provenance, "cleanup_status": "preserved_caller_owned"},
        )
    if cleanup is None:
        return OMCleanupReport(
            status="not_attempted",
            attempted=False,
            provenance={**provenance, "cleanup_status": "not_attempted"},
        )
    try:
        cleanup()
    except Exception as exc:
        is_windows_lock = isinstance(exc, PermissionError) and "WinError 32" in str(exc)
        diagnostic = OMResultFileDiagnostic(
            message="OpenModelica result-file cleanup failed; preserving runtime working directory.",
            severity="warning",
            source="result_file_cleanup",
            exception_type=type(exc).__name__,
            exception_message=str(exc),
            provenance={
                **provenance,
                "windows_file_lock": is_windows_lock,
            },
        )
        return OMCleanupReport(
            status="failed_best_effort",
            attempted=True,
            diagnostics=(diagnostic,),
            provenance={
                **provenance,
                "cleanup_status": "failed_best_effort",
                "cleanup_error": str(exc),
                "windows_file_lock": is_windows_lock,
            },
        )
    return OMCleanupReport(
        status="success",
        attempted=True,
        provenance={**provenance, "cleanup_status": "success"},
    )


__all__ = [
    "CleanupStatus",
    "OMCleanupReport",
    "OMResultFileDiagnostic",
    "OMResultFileProvenance",
    "ResultFileSource",
    "WorkingDirectoryOwner",
    "cleanup_working_directory",
    "normalize_result_file",
    "result_file_format",
]

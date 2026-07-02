"""Stable notebook document/session ownership for Workbench notebook views.

This service is deliberately non-Qt. Visual notebook editors bind to sessions
from this registry; they do not own notebook JSON, dirty state, or kernels.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .notebook_document_service import (
    NotebookDocument,
    clear_notebook_outputs,
    load_notebook_document,
    save_notebook_document,
    split_notebook_cell,
    update_notebook_cell_execution,
    update_notebook_cell_source,
)
from .notebook_kernel_service import (
    NotebookCellExecutionRequest,
    NotebookCellExecutionResult,
    NotebookKernelInfo,
    NotebookKernelSession,
    NotebookKernelStatus,
)
from .source_status import SourceStatus, SourceStatusInfo


KernelSessionFactory = Callable[..., Any]


def normalize_notebook_path(path: str | Path) -> Path:
    """Return a stable absolute path used for notebook session identity."""

    candidate = Path(path).expanduser()
    try:
        return candidate.resolve(strict=False)
    except OSError:
        return candidate.absolute()


def notebook_session_key(path: str | Path) -> str:
    """Return the dictionary key for a notebook path."""

    text = str(normalize_notebook_path(path))
    return text.casefold() if os.name == "nt" else text


def _default_kernel_factory(**kwargs: Any) -> NotebookKernelSession:
    return NotebookKernelSession(**kwargs)


@dataclass
class NotebookSession:
    """Authoritative notebook state shared by one Workbench notebook view."""

    path: Path
    normalized_path: Path
    key: str
    notebook_document: NotebookDocument
    source_status: SourceStatusInfo | None = None
    editable_policy: str = "editable"
    kernel_name: str | None = None
    kernel_factory: KernelSessionFactory = _default_kernel_factory
    kernel_session: Any | None = None
    kernel_status: NotebookKernelStatus = NotebookKernelStatus.NOT_STARTED
    execution_in_progress: bool = False
    selected_cell_index: int = -1
    dirty: bool = False
    last_execution_summary: str = ""
    provenance: dict[str, str] = field(default_factory=dict)

    @property
    def document(self) -> NotebookDocument:
        """Return the current session-owned notebook document."""

        return self.notebook_document

    @property
    def is_editable(self) -> bool:
        """Return whether this session is editable under Workbench policy."""

        if self.editable_policy in {"protected", "read_only", "generated"}:
            return False
        if self.source_status is None:
            return True
        return self.source_status.status in {
            SourceStatus.SOURCE,
            SourceStatus.DETACHED,
            SourceStatus.UNKNOWN,
        }

    @property
    def is_generated_or_protected(self) -> bool:
        """Return whether edits/execution should be blocked by policy."""

        if self.editable_policy in {"protected", "read_only", "generated"}:
            return True
        if self.source_status is None:
            return False
        return self.source_status.status in {
            SourceStatus.GENERATED,
            SourceStatus.STALE_GENERATED,
            SourceStatus.OUTPUT,
            SourceStatus.EXTERNAL_ARTIFACT,
        }

    def set_dirty(self, dirty: bool) -> None:
        self.dirty = bool(dirty)

    def select_cell(self, index: int) -> None:
        self.selected_cell_index = int(index)

    def update_cell_source(self, *, index: int, source: str) -> NotebookDocument:
        updated = update_notebook_cell_source(self.notebook_document, index=index, source=source)
        if updated != self.notebook_document:
            self.notebook_document = updated
            self.dirty = True
        return self.notebook_document

    def update_cell_execution(
        self,
        *,
        index: int,
        outputs: tuple[dict[str, Any], ...] | list[dict[str, Any]],
        execution_count: int | None,
    ) -> NotebookDocument:
        self.notebook_document = update_notebook_cell_execution(
            self.notebook_document,
            index=index,
            outputs=outputs,
            execution_count=execution_count,
        )
        self.dirty = True
        return self.notebook_document

    def clear_outputs(
        self,
        *,
        indexes: tuple[int, ...] | list[int] | None = None,
    ) -> NotebookDocument:
        self.notebook_document = clear_notebook_outputs(
            self.notebook_document,
            indexes=indexes,
        )
        self.dirty = True
        return self.notebook_document

    def split_cell(self, *, index: int, offset: int) -> NotebookDocument:
        self.notebook_document = split_notebook_cell(
            self.notebook_document,
            index=index,
            offset=offset,
        )
        self.dirty = True
        return self.notebook_document

    def save(self, *, path: str | Path | None = None) -> Path:
        saved_path = save_notebook_document(self.notebook_document, path=path)
        self.dirty = False
        return saved_path

    def ensure_kernel_session(self, *, kernel_name: str | None = None) -> Any:
        """Create the kernel handle if needed without starting it."""

        if self.kernel_session is None:
            name = kernel_name or self.kernel_name
            self.kernel_session = self.kernel_factory(
                notebook_path=self.path,
                cwd=self.path.parent,
                kernel_name=name,
            )
        return self.kernel_session

    def info(self) -> NotebookKernelInfo:
        """Return kernel information without starting a kernel."""

        if self.kernel_session is not None:
            info = self.kernel_session.info()
            self.kernel_status = info.status
            return info
        return NotebookKernelInfo(
            status=self.kernel_status,
            kernel_name=self.kernel_name or "",
            python_executable=sys.executable,
            working_directory=self.path.parent,
            connection_file="",
        )

    def start(self) -> NotebookKernelInfo:
        """Start the session-owned kernel on explicit execution request."""

        kernel = self.ensure_kernel_session()
        info = kernel.start()
        self.kernel_status = info.status
        return info

    def execute(
        self,
        request: NotebookCellExecutionRequest,
    ) -> NotebookCellExecutionResult:
        kernel = self.ensure_kernel_session()
        result = kernel.execute(request)
        self.kernel_status = result.status
        return result

    def restart(self) -> NotebookKernelInfo:
        kernel = self.ensure_kernel_session()
        info = kernel.restart()
        self.kernel_status = info.status
        return info

    def interrupt(self) -> NotebookKernelInfo:
        if self.kernel_session is None:
            return self.info()
        info = self.kernel_session.interrupt()
        self.kernel_status = info.status
        return info

    def shutdown_kernel(self) -> None:
        kernel = self.kernel_session
        self.kernel_session = None
        if kernel is not None:
            kernel.shutdown()
        self.kernel_status = NotebookKernelStatus.NOT_STARTED

    def begin_execution(self, action_label: str = "") -> bool:
        """Mark execution active, returning false if the session is already busy."""

        if self.execution_in_progress:
            return False
        self.execution_in_progress = True
        self.last_execution_summary = action_label
        return True

    def finish_execution(self, summary: str = "") -> None:
        self.execution_in_progress = False
        if summary:
            self.last_execution_summary = summary

    def close(self) -> None:
        """Final-close the session and stop any session-owned kernel."""

        self.execution_in_progress = False
        self.shutdown_kernel()


class NotebookSessionRegistry:
    """Path-keyed registry for Workbench notebook sessions."""

    def __init__(self, *, kernel_factory: KernelSessionFactory = _default_kernel_factory) -> None:
        self._sessions: dict[str, NotebookSession] = {}
        self._kernel_factory = kernel_factory

    def get_or_create_session(
        self,
        path: str | Path,
        *,
        source_status: SourceStatusInfo | None = None,
        editable_policy: str = "editable",
        kernel_name: str | None = None,
    ) -> NotebookSession:
        key = notebook_session_key(path)
        existing = self._sessions.get(key)
        if existing is not None:
            if source_status is not None:
                existing.source_status = source_status
            if editable_policy:
                existing.editable_policy = editable_policy
            if kernel_name:
                existing.kernel_name = kernel_name
            return existing
        normalized = normalize_notebook_path(path)
        session = NotebookSession(
            path=Path(path),
            normalized_path=normalized,
            key=key,
            notebook_document=load_notebook_document(path),
            source_status=source_status,
            editable_policy=editable_policy,
            kernel_name=kernel_name,
            kernel_factory=self._kernel_factory,
            provenance={"created_by": "workbench_notebook_session_registry"},
        )
        self._sessions[key] = session
        return session

    def get_session(self, path: str | Path) -> NotebookSession | None:
        return self._sessions.get(notebook_session_key(path))

    def get_session_by_key(self, key: str) -> NotebookSession | None:
        return self._sessions.get(str(key))

    def close_session(self, path: str | Path) -> NotebookSession | None:
        return self.close_session_by_key(notebook_session_key(path))

    def close_session_by_key(self, key: str) -> NotebookSession | None:
        session = self._sessions.pop(str(key), None)
        if session is not None:
            session.close()
        return session

    def close_all_sessions(self) -> None:
        for key in tuple(self._sessions):
            self.close_session_by_key(key)

    def active_sessions(self) -> tuple[NotebookSession, ...]:
        return tuple(self._sessions.values())


_GLOBAL_NOTEBOOK_SESSION_REGISTRY = NotebookSessionRegistry()


def get_notebook_session_registry() -> NotebookSessionRegistry:
    """Return the process-local Workbench notebook session registry."""

    return _GLOBAL_NOTEBOOK_SESSION_REGISTRY


__all__ = [
    "NotebookSession",
    "NotebookSessionRegistry",
    "get_notebook_session_registry",
    "normalize_notebook_path",
    "notebook_session_key",
]

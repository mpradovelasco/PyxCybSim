"""Qt worker objects for asynchronous notebook execution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..app import require_qt_runtime


@dataclass(frozen=True)
class NotebookExecutionCell:
    """One notebook code cell scheduled for explicit execution."""

    index: int
    code: str
    label: str


class NotebookExecutionWorkerBase:
    """Fallback base for import-time environments without Qt."""


def _qt_worker_base() -> type[Any]:
    require_qt_runtime()
    from PySide6.QtCore import QObject

    return QObject


class NotebookExecutionWorker(_qt_worker_base()):  # type: ignore[misc]
    """Execute notebook cells off the GUI thread and emit normalized events."""

    require_qt_runtime()
    from PySide6.QtCore import Signal, Slot

    rangeStarted = Signal(str, int)
    kernelInfo = Signal(object)
    cellStarted = Signal(int, str)
    outputEvent = Signal(int, object)
    cellCompleted = Signal(int, object)
    rangeCompleted = Signal(bool, str, str, str)
    failed = Signal(str, str)

    def __init__(
        self,
        *,
        session: Any,
        cells: tuple[NotebookExecutionCell, ...],
        action_label: str,
    ) -> None:
        super().__init__()
        self._session = session
        self._cells = cells
        self._action_label = action_label
        self._abort_requested = False

    @Slot()
    def run(self) -> None:
        from ..services.notebook_kernel_service import (
            NotebookCellExecutionRequest,
            format_notebook_diagnostics,
            format_notebook_execution_result,
        )

        execution_messages: list[str] = []
        diagnostics_messages: list[str] = []
        ok = True
        self.rangeStarted.emit(self._action_label, len(self._cells))
        try:
            info = self._session.start()
            self.kernelInfo.emit(info)
            for cell in self._cells:
                if self._abort_requested:
                    ok = False
                    execution_messages.append(
                        f"{self._action_label} stopped before notebook cell {cell.index + 1}."
                    )
                    break
                self.cellStarted.emit(cell.index, cell.label)
                result = self._session.execute(
                    NotebookCellExecutionRequest(
                        code=cell.code,
                        label=cell.label,
                        event_callback=lambda event, index=cell.index: self.outputEvent.emit(
                            index,
                            event,
                        ),
                    )
                )
                self.kernelInfo.emit(self._session.info())
                self.cellCompleted.emit(cell.index, result)
                execution_messages.append(format_notebook_execution_result(result))
                diagnostics = format_notebook_diagnostics(result)
                if diagnostics:
                    diagnostics_messages.append(diagnostics)
                ok = ok and result.ok
                if not result.ok:
                    break
        except Exception as exc:
            ok = False
            message = f"{self._action_label} failed: {exc}"
            diagnostics_messages.append(message)
            self.failed.emit(message, message)
        message = (
            f"{self._action_label} completed for {len(self._cells)} code cell(s)."
            if ok
            else f"{self._action_label} stopped before completing all requested cells."
        )
        self.rangeCompleted.emit(
            ok,
            "\n\n".join(execution_messages),
            "\n\n".join(diagnostics_messages),
            message,
        )

    @Slot()
    def request_abort(self) -> None:
        self._abort_requested = True
        try:
            self._session.interrupt()
        except Exception:
            pass

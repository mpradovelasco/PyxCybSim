"""Persistent Jupyter-kernel execution helpers for Workbench notebooks."""

from __future__ import annotations

import importlib.util
import sys
import time
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from queue import Empty
from typing import Any, Callable


DEFAULT_KERNEL_TIMEOUT_SECONDS = 30.0
PREFERRED_KERNEL_NAMES = ("om_env", "python3")


class NotebookKernelStatus(StrEnum):
    """Stable notebook kernel lifecycle labels for the Workbench UI."""

    NOT_STARTED = "not started"
    STARTING = "starting"
    IDLE = "idle"
    BUSY = "busy"
    INTERRUPTED = "interrupted"
    DEAD = "dead"


@dataclass(frozen=True)
class NotebookKernelDependencyStatus:
    """Import and kernelspec availability for notebook execution."""

    available: bool
    missing: tuple[str, ...]
    kernels: tuple[str, ...]
    preferred_kernel: str | None
    message: str


@dataclass(frozen=True)
class NotebookKernelInfo:
    """User-facing kernel/environment details."""

    status: NotebookKernelStatus
    kernel_name: str
    python_executable: str
    working_directory: Path
    connection_file: str = ""


@dataclass(frozen=True)
class NotebookCellExecutionRequest:
    """One explicit code-cell execution request."""

    code: str
    label: str = "Notebook cell"
    timeout_seconds: float = DEFAULT_KERNEL_TIMEOUT_SECONDS
    event_callback: Callable[["NotebookKernelExecutionEvent"], None] | None = None


@dataclass(frozen=True)
class NotebookKernelExecutionEvent:
    """Normalized kernel event emitted while a cell is executing."""

    event_type: str
    label: str
    status: NotebookKernelStatus | None = None
    output: dict[str, Any] | None = None
    text: str = ""


@dataclass(frozen=True)
class NotebookCellExecutionResult:
    """Captured notebook-cell execution result in ipynb output format."""

    ok: bool
    message: str
    outputs: tuple[dict[str, Any], ...]
    execution_count: int | None
    stdout: str = ""
    stderr: str = ""
    error: str = ""
    traceback: tuple[str, ...] = ()
    elapsed_seconds: float = 0.0
    status: NotebookKernelStatus = NotebookKernelStatus.IDLE


class NotebookKernelUnavailableError(RuntimeError):
    """Raised when notebook execution dependencies or kernels are unavailable."""


class NotebookKernelSession:
    """A persistent Jupyter kernel session for one user-owned notebook."""

    def __init__(
        self,
        *,
        notebook_path: str | Path,
        cwd: str | Path | None = None,
        kernel_name: str | None = None,
        startup_timeout_seconds: float = DEFAULT_KERNEL_TIMEOUT_SECONDS,
    ) -> None:
        self.notebook_path = Path(notebook_path)
        self.cwd = Path(cwd) if cwd is not None else self.notebook_path.parent
        self.kernel_name = kernel_name or select_preferred_kernel_name()
        self.startup_timeout_seconds = startup_timeout_seconds
        self.status = NotebookKernelStatus.NOT_STARTED
        self._manager: Any | None = None
        self._client: Any | None = None

    @property
    def is_started(self) -> bool:
        """Return whether a kernel client is active."""

        return self._client is not None and self.status is not NotebookKernelStatus.DEAD

    def info(self) -> NotebookKernelInfo:
        """Return the current kernel/environment description."""

        connection_file = ""
        if self._manager is not None:
            connection_file = str(getattr(self._manager, "connection_file", "") or "")
        return NotebookKernelInfo(
            status=self.status,
            kernel_name=self.kernel_name,
            python_executable=sys.executable,
            working_directory=self.cwd,
            connection_file=connection_file,
        )

    def start(self) -> NotebookKernelInfo:
        """Start the persistent kernel if it is not already running."""

        from .project_code_boundary import ISOLATION_REQUIRED, admit_local_project_code

        if not admit_local_project_code():
            raise NotebookKernelUnavailableError(ISOLATION_REQUIRED)
        if self.is_started:
            return self.info()
        dependency_status = check_notebook_kernel_dependencies()
        if not dependency_status.available:
            raise NotebookKernelUnavailableError(dependency_status.message)
        from jupyter_client import KernelManager

        self.status = NotebookKernelStatus.STARTING
        try:
            manager = KernelManager(kernel_name=self.kernel_name)
            manager.start_kernel(cwd=str(self.cwd))
            client = manager.client()
            client.start_channels()
            client.wait_for_ready(timeout=self.startup_timeout_seconds)
        except Exception as exc:
            self.status = NotebookKernelStatus.DEAD
            raise NotebookKernelUnavailableError(
                f"Notebook kernel could not start ({self.kernel_name}): {exc}"
            ) from exc
        self._manager = manager
        self._client = client
        self.status = NotebookKernelStatus.IDLE
        return self.info()

    def execute(
        self,
        request: NotebookCellExecutionRequest,
    ) -> NotebookCellExecutionResult:
        """Execute one code cell through the persistent kernel."""

        code = request.code.strip()
        if not code:
            return NotebookCellExecutionResult(
                ok=True,
                message=f"{request.label} skipped: empty code cell.",
                outputs=(),
                execution_count=None,
                status=self.status,
            )
        self.start()
        if self._client is None:
            raise NotebookKernelUnavailableError("Notebook kernel client is not available.")
        started = time.monotonic()
        self.status = NotebookKernelStatus.BUSY
        _emit_execution_event(
            request.event_callback,
            NotebookKernelExecutionEvent(
                event_type="kernel_status",
                label=request.label,
                status=self.status,
                text=self.status.value,
            ),
        )
        outputs: list[dict[str, Any]] = []
        stdout_parts: list[str] = []
        stderr_parts: list[str] = []
        traceback: tuple[str, ...] = ()
        error = ""
        execution_count: int | None = None
        reply_status = "ok"
        try:
            msg_id = self._client.execute(code, allow_stdin=False, store_history=True)
            outputs, stdout_parts, stderr_parts, traceback, error = self._collect_iopub(
                msg_id,
                timeout_seconds=request.timeout_seconds,
                label=request.label,
                event_callback=request.event_callback,
            )
            reply = self._read_execute_reply(
                msg_id,
                timeout_seconds=max(1.0, request.timeout_seconds),
            )
            content = reply.get("content", {}) if isinstance(reply, dict) else {}
            reply_status = str(content.get("status") or ("error" if error else "ok"))
            execution_count = _int_or_none(content.get("execution_count"))
            if reply_status == "error" and not error:
                error = f"{content.get('ename', '')}: {content.get('evalue', '')}".strip(": ")
                raw_traceback = content.get("traceback")
                if isinstance(raw_traceback, list):
                    traceback = tuple(str(line) for line in raw_traceback)
        except Exception as exc:
            self.status = NotebookKernelStatus.DEAD
            elapsed = time.monotonic() - started
            return NotebookCellExecutionResult(
                ok=False,
                message=f"{request.label} failed: {exc}",
                outputs=tuple(outputs),
                execution_count=execution_count,
                stdout="".join(stdout_parts),
                stderr="".join(stderr_parts),
                error=str(exc),
                traceback=traceback,
                elapsed_seconds=elapsed,
                status=self.status,
            )
        self.status = NotebookKernelStatus.IDLE
        _emit_execution_event(
            request.event_callback,
            NotebookKernelExecutionEvent(
                event_type="kernel_status",
                label=request.label,
                status=self.status,
                text=self.status.value,
            ),
        )
        elapsed = time.monotonic() - started
        ok = reply_status == "ok" and not error
        message = (
            f"{request.label} completed successfully in {elapsed:.2f}s."
            if ok
            else f"{request.label} failed in {elapsed:.2f}s."
        )
        return NotebookCellExecutionResult(
            ok=ok,
            message=message,
            outputs=tuple(outputs),
            execution_count=execution_count,
            stdout="".join(stdout_parts),
            stderr="".join(stderr_parts),
            error=error,
            traceback=traceback,
            elapsed_seconds=elapsed,
            status=self.status,
        )

    def restart(self) -> NotebookKernelInfo:
        """Restart the persistent kernel and discard in-kernel state."""

        self.shutdown()
        return self.start()

    def interrupt(self) -> NotebookKernelInfo:
        """Interrupt the current kernel execution."""

        if self._manager is not None:
            self._manager.interrupt_kernel()
            self.status = NotebookKernelStatus.INTERRUPTED
        return self.info()

    def shutdown(self) -> None:
        """Stop the kernel and channels if they were started."""

        client = self._client
        manager = self._manager
        self._client = None
        self._manager = None
        try:
            if client is not None:
                client.stop_channels()
        finally:
            if manager is not None:
                try:
                    manager.shutdown_kernel(now=True)
                except Exception:
                    pass
        self.status = NotebookKernelStatus.NOT_STARTED

    def _collect_iopub(
        self,
        msg_id: str,
        *,
        timeout_seconds: float,
        label: str,
        event_callback: Callable[[NotebookKernelExecutionEvent], None] | None,
    ) -> tuple[list[dict[str, Any]], list[str], list[str], tuple[str, ...], str]:
        if self._client is None:
            raise NotebookKernelUnavailableError("Notebook kernel client is not available.")
        deadline = time.monotonic() + timeout_seconds
        outputs: list[dict[str, Any]] = []
        stdout_parts: list[str] = []
        stderr_parts: list[str] = []
        traceback: tuple[str, ...] = ()
        error = ""
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"Notebook execution timed out after {timeout_seconds:.1f}s")
            try:
                msg = self._client.get_iopub_msg(timeout=min(1.0, remaining))
            except Empty:
                continue
            if msg.get("parent_header", {}).get("msg_id") != msg_id:
                continue
            msg_type = str(msg.get("msg_type") or msg.get("header", {}).get("msg_type") or "")
            content = msg.get("content", {})
            if msg_type == "status":
                state = str(content.get("execution_state") or "")
                if state == "idle":
                    _emit_execution_event(
                        event_callback,
                        NotebookKernelExecutionEvent(
                            event_type="kernel_status",
                            label=label,
                            status=NotebookKernelStatus.IDLE,
                            text=state,
                        ),
                    )
                    break
                if state == "busy":
                    self.status = NotebookKernelStatus.BUSY
                    _emit_execution_event(
                        event_callback,
                        NotebookKernelExecutionEvent(
                            event_type="kernel_status",
                            label=label,
                            status=self.status,
                            text=state,
                        ),
                    )
                continue
            output = _output_from_iopub_message(msg_type, content)
            if output is None:
                continue
            outputs.append(output)
            _emit_execution_event(
                event_callback,
                NotebookKernelExecutionEvent(
                    event_type=_event_type_for_output(output),
                    label=label,
                    status=self.status,
                    output=output,
                    text=_event_text_for_output(output),
                ),
            )
            if output.get("output_type") == "stream":
                text = str(output.get("text") or "")
                if output.get("name") == "stderr":
                    stderr_parts.append(text)
                else:
                    stdout_parts.append(text)
            elif output.get("output_type") == "error":
                error = f"{output.get('ename', '')}: {output.get('evalue', '')}".strip(": ")
                raw_traceback = output.get("traceback")
                if isinstance(raw_traceback, list):
                    traceback = tuple(str(line) for line in raw_traceback)
        return outputs, stdout_parts, stderr_parts, traceback, error

    def _read_execute_reply(self, msg_id: str, *, timeout_seconds: float) -> dict[str, Any]:
        if self._client is None:
            raise NotebookKernelUnavailableError("Notebook kernel client is not available.")
        deadline = time.monotonic() + timeout_seconds
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Timed out waiting for notebook execute_reply.")
            try:
                msg = self._client.get_shell_msg(timeout=min(1.0, remaining))
            except Empty:
                continue
            if msg.get("parent_header", {}).get("msg_id") == msg_id:
                return msg


def check_notebook_kernel_dependencies() -> NotebookKernelDependencyStatus:
    """Return import and kernelspec readiness without importing heavy modules eagerly."""

    required = ("jupyter_client", "ipykernel", "nbformat")
    missing = tuple(name for name in required if importlib.util.find_spec(name) is None)
    kernels = available_kernel_names() if not missing else ()
    preferred = _select_preferred_kernel_name(kernels) if kernels else None
    if missing:
        return NotebookKernelDependencyStatus(
            available=False,
            missing=missing,
            kernels=kernels,
            preferred_kernel=preferred,
            message="Notebook kernel execution unavailable; missing: " + ", ".join(missing),
        )
    if not kernels:
        return NotebookKernelDependencyStatus(
            available=False,
            missing=(),
            kernels=(),
            preferred_kernel=None,
            message="Notebook kernel execution unavailable; no Jupyter kernelspecs found.",
        )
    if preferred is None:
        return NotebookKernelDependencyStatus(
            available=False,
            missing=(),
            kernels=kernels,
            preferred_kernel=None,
            message=(
                "Notebook kernel execution unavailable; no supported Python kernelspec "
                f"found among: {', '.join(kernels)}"
            ),
        )
    return NotebookKernelDependencyStatus(
        available=True,
        missing=(),
        kernels=kernels,
        preferred_kernel=preferred,
        message=f"Notebook kernel execution available via {preferred}.",
    )


def available_kernel_names() -> tuple[str, ...]:
    """Return installed Jupyter kernelspec names, or an empty tuple on failure."""

    if importlib.util.find_spec("jupyter_client") is None:
        return ()
    try:
        from jupyter_client.kernelspec import KernelSpecManager

        specs = KernelSpecManager().find_kernel_specs()
    except Exception:
        return ()
    return tuple(sorted(str(name) for name in specs))


def select_preferred_kernel_name() -> str:
    """Return the Workbench-preferred kernelspec name."""

    return _select_preferred_kernel_name(available_kernel_names()) or "python3"


def format_notebook_execution_result(result: NotebookCellExecutionResult) -> str:
    """Format a compact Execution-tab message."""

    lines = [result.message, f"kernel_status: {result.status.value}"]
    if result.execution_count is not None:
        lines.append(f"execution_count: {result.execution_count}")
    if result.stdout:
        lines.extend(["stdout:", result.stdout.rstrip()])
    if result.stderr:
        lines.extend(["stderr:", result.stderr.rstrip()])
    if result.error:
        lines.append(f"error: {result.error}")
    return "\n".join(line for line in lines if line != "")


def format_notebook_diagnostics(result: NotebookCellExecutionResult) -> str:
    """Format error details for the Diagnostics tab without duplicating stdout."""

    if result.ok:
        return ""
    lines = [result.message]
    if result.error:
        lines.append(result.error)
    if result.traceback:
        lines.extend(result.traceback)
    return "\n".join(lines)


def _emit_execution_event(
    callback: Callable[[NotebookKernelExecutionEvent], None] | None,
    event: NotebookKernelExecutionEvent,
) -> None:
    if callback is None:
        return
    callback(event)


def _event_type_for_output(output: dict[str, Any]) -> str:
    output_type = str(output.get("output_type") or "")
    if output_type == "stream":
        name = str(output.get("name") or "stdout")
        return "stderr" if name == "stderr" else "stdout"
    if output_type == "error":
        return "error"
    return "display_data"


def _event_text_for_output(output: dict[str, Any]) -> str:
    output_type = str(output.get("output_type") or "")
    if output_type == "stream":
        return str(output.get("text") or "")
    if output_type == "error":
        return f"{output.get('ename', '')}: {output.get('evalue', '')}".strip(": ")
    data = output.get("data") if isinstance(output.get("data"), dict) else {}
    if "text/plain" in data:
        value = data["text/plain"]
        return "".join(str(part) for part in value) if isinstance(value, list) else str(value)
    return ", ".join(sorted(str(key) for key in data))


def _select_preferred_kernel_name(kernels: tuple[str, ...]) -> str | None:
    for name in PREFERRED_KERNEL_NAMES:
        if name in kernels:
            return name
    return None


def _output_from_iopub_message(msg_type: str, content: dict[str, Any]) -> dict[str, Any] | None:
    if msg_type == "stream":
        return {
            "output_type": "stream",
            "name": str(content.get("name") or "stdout"),
            "text": str(content.get("text") or ""),
        }
    if msg_type in {"execute_result", "display_data"}:
        output: dict[str, Any] = {
            "output_type": msg_type,
            "data": _plain_dict(content.get("data")),
            "metadata": _plain_dict(content.get("metadata")),
        }
        if msg_type == "execute_result":
            output["execution_count"] = _int_or_none(content.get("execution_count"))
        return output
    if msg_type == "error":
        raw_traceback = content.get("traceback")
        traceback = raw_traceback if isinstance(raw_traceback, list) else []
        return {
            "output_type": "error",
            "ename": str(content.get("ename") or ""),
            "evalue": str(content.get("evalue") or ""),
            "traceback": [str(line) for line in traceback],
        }
    return None


def _plain_dict(value: object) -> dict[str, Any]:
    if isinstance(value, dict):
        return {str(key): item for key, item in value.items()}
    return {}


def _int_or_none(value: object) -> int | None:
    if isinstance(value, int):
        return value
    return None

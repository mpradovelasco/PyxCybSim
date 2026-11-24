"""Controlled Python snippet execution for Advanced Workbench tooling."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .project_code_boundary import ISOLATION_REQUIRED, admit_local_project_code


DEFAULT_TIMEOUT_SECONDS = 5.0


@dataclass(frozen=True)
class PythonExecutionRequest:
    """Request to run an explicit user-selected Python snippet."""

    code: str
    cwd: Path | None = None
    label: str = "Python snippet"
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS


@dataclass(frozen=True)
class PythonExecutionResult:
    """Captured result for an explicit Python snippet execution."""

    ok: bool
    return_code: int | None
    stdout: str
    stderr: str
    message: str
    timed_out: bool = False


def run_python_snippet(request: PythonExecutionRequest) -> PythonExecutionResult:
    """Run a user-triggered Python snippet with bounded process execution."""

    code = request.code.strip()
    if not code:
        return PythonExecutionResult(
            ok=False,
            return_code=None,
            stdout="",
            stderr="",
            message="Execution skipped: no Python code was selected.",
        )
    if not admit_local_project_code():
        return PythonExecutionResult(False, None, "", "", ISOLATION_REQUIRED)
    cwd = None if request.cwd is None else str(Path(request.cwd))
    try:
        completed = subprocess.run(
            [sys.executable, "-c", request.code],
            cwd=cwd,
            capture_output=True,
            check=False,
            text=True,
            timeout=max(0.1, float(request.timeout_seconds)),
        )
    except subprocess.TimeoutExpired as exc:
        stdout = _decode_optional_output(exc.stdout)
        stderr = _decode_optional_output(exc.stderr)
        return PythonExecutionResult(
            ok=False,
            return_code=None,
            stdout=stdout,
            stderr=stderr,
            message=(
                f"{request.label} timed out after {request.timeout_seconds:g}s. "
                "Long-running execution is deferred to dedicated workflow tools."
            ),
            timed_out=True,
        )
    except OSError as exc:
        return PythonExecutionResult(
            ok=False,
            return_code=None,
            stdout="",
            stderr=str(exc),
            message=f"{request.label} could not be started: {exc}",
        )
    return PythonExecutionResult(
        ok=completed.returncode == 0,
        return_code=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
        message=(
            f"{request.label} completed successfully."
            if completed.returncode == 0
            else f"{request.label} failed with exit code {completed.returncode}."
        ),
    )


def format_python_execution_result(result: PythonExecutionResult) -> str:
    """Format captured snippet output for the Workbench feedback tabs."""

    lines = [result.message]
    if result.return_code is not None:
        lines.append(f"exit_code: {result.return_code}")
    if result.stdout:
        lines.extend(["", "stdout:", result.stdout.rstrip()])
    if result.stderr:
        lines.extend(["", "stderr:", result.stderr.rstrip()])
    return "\n".join(lines).rstrip()


def _decode_optional_output(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value

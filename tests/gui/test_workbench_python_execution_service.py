from __future__ import annotations

from gui.pyxcybsim_workbench.services.python_execution_service import (
    PythonExecutionRequest,
    format_python_execution_result,
    run_python_snippet,
)


def test_python_execution_service_captures_stdout() -> None:
    result = run_python_snippet(PythonExecutionRequest(code="print('hello')"))

    assert result.ok
    assert result.return_code == 0
    assert result.stdout.strip() == "hello"
    assert not result.stderr
    assert "completed successfully" in format_python_execution_result(result)


def test_python_execution_service_captures_stderr_and_failure() -> None:
    result = run_python_snippet(
        PythonExecutionRequest(code="raise RuntimeError('boom')", label="bad cell")
    )

    assert not result.ok
    assert result.return_code != 0
    assert "RuntimeError: boom" in result.stderr
    formatted = format_python_execution_result(result)
    assert "bad cell failed" in formatted
    assert "stderr:" in formatted

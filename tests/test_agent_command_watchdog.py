from __future__ import annotations

import ctypes
import os
import re
import sys
import time
from pathlib import Path

import pytest

from tools.agent._common import (
    HARD_TIMEOUT_EXIT_CODE,
    INACTIVITY_TIMEOUT_EXIT_CODE,
    run_monitored,
)

pytestmark = pytest.mark.sandbox


def _run_python(tmp_path: Path, source: str, **kwargs: object):
    return run_monitored(
        [sys.executable, "-c", source],
        cwd=tmp_path,
        log_path=tmp_path / "command.log",
        review_after=0.05,
        poll_interval=0.01,
        termination_grace=0.5,
        **kwargs,
    )


def _pid_exists(pid: int) -> bool:
    if os.name == "nt":
        process_query_limited_information = 0x1000
        handle = ctypes.windll.kernel32.OpenProcess(
            process_query_limited_information, False, pid
        )
        if handle:
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_monitored_command_completes_normally(tmp_path: Path) -> None:
    result = _run_python(tmp_path, "print('completed', flush=True)", hard_timeout=2)

    assert result.returncode == 0
    assert result.timed_out is False
    assert result.inactive_timeout is False
    assert result.termination_reason is None
    assert "completed" in result.log_path.read_text(encoding="utf-8")


def test_monitored_command_preserves_ordinary_failure(tmp_path: Path) -> None:
    result = _run_python(tmp_path, "raise SystemExit(7)", hard_timeout=2)

    assert result.returncode == 7
    assert result.timed_out is False
    assert "EXIT_CODE=7" in result.log_path.read_text(encoding="utf-8")


def test_review_threshold_reports_continuing_progress(tmp_path: Path) -> None:
    result = _run_python(
        tmp_path,
        (
            "import time; "
            "print('progress-1', flush=True); time.sleep(0.12); "
            "print('progress-2', flush=True); time.sleep(0.12); "
            "print('done', flush=True)"
        ),
        hard_timeout=2,
        inactivity_timeout=1,
        expected_max_duration=1,
    )

    assert result.returncode == 0
    assert result.review_count >= 2
    assert "PROGRESSING" in result.assessments
    log = result.log_path.read_text(encoding="utf-8")
    assert "WATCHDOG_REVIEW" in log
    assert "progress-2" in log


def test_inactive_command_is_terminated_distinctly(tmp_path: Path) -> None:
    result = _run_python(
        tmp_path,
        "import time; time.sleep(30)",
        hard_timeout=2,
        inactivity_timeout=0.2,
    )

    assert result.returncode == INACTIVITY_TIMEOUT_EXIT_CODE
    assert result.inactive_timeout is True
    assert result.timed_out is False
    assert result.termination_reason == "STALLED_INACTIVITY"
    assert "WATCHDOG_ACTION=TERMINATE_INACTIVE" in result.log_path.read_text(encoding="utf-8")


def test_hard_timeout_is_distinct_from_command_failure(tmp_path: Path) -> None:
    result = _run_python(
        tmp_path,
        (
            "import time; "
            "[(print(i, flush=True), time.sleep(0.04)) for i in range(100)]"
        ),
        hard_timeout=0.25,
        inactivity_timeout=1,
    )

    assert result.returncode == HARD_TIMEOUT_EXIT_CODE
    assert result.timed_out is True
    assert result.inactive_timeout is False
    assert result.termination_reason == "HARD_TIMEOUT"


def test_timeout_cleans_up_child_process_tree(tmp_path: Path) -> None:
    pid_path = tmp_path / "child.pid"
    parent_source = (
        "import pathlib, subprocess, sys, time; "
        "child=subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']); "
        "pathlib.Path(sys.argv[1]).write_text(str(child.pid), encoding='utf-8'); "
        "time.sleep(30)"
    )
    result = run_monitored(
        [sys.executable, "-c", parent_source, str(pid_path)],
        cwd=tmp_path,
        log_path=tmp_path / "tree.log",
        review_after=0.05,
        hard_timeout=0.4,
        poll_interval=0.01,
        termination_grace=0.5,
    )

    assert result.returncode == HARD_TIMEOUT_EXIT_CODE
    child_pid = int(pid_path.read_text(encoding="utf-8"))
    deadline = time.monotonic() + 2
    while _pid_exists(child_pid) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not _pid_exists(child_pid)


def test_stdout_stderr_and_exit_code_are_preserved(tmp_path: Path) -> None:
    result = _run_python(
        tmp_path,
        "import sys; print('stdout-line'); print('stderr-line', file=sys.stderr); raise SystemExit(9)",
        hard_timeout=2,
    )

    log = result.log_path.read_text(encoding="utf-8")
    assert result.returncode == 9
    assert "stdout-line" in log
    assert "stderr-line" in log
    assert "EXIT_CODE=9" in log


def test_paths_with_spaces_are_supported(tmp_path: Path) -> None:
    cwd = tmp_path / "working directory with spaces"
    cwd.mkdir()
    log_path = tmp_path / "logs with spaces" / "command output.log"

    result = run_monitored(
        [sys.executable, "-c", "from pathlib import Path; print(Path.cwd().name)"],
        cwd=cwd,
        log_path=log_path,
        review_after=0.05,
        hard_timeout=2,
        poll_interval=0.01,
    )

    assert result.returncode == 0
    assert "working directory with spaces" in log_path.read_text(encoding="utf-8")


def test_stdin_is_closed_so_interactive_prompt_cannot_deadlock(tmp_path: Path) -> None:
    result = _run_python(tmp_path, "input('waiting for input: ')", hard_timeout=2)

    assert result.returncode != HARD_TIMEOUT_EXIT_CODE
    assert result.duration_seconds < 2
    assert "EOFError" in result.log_path.read_text(encoding="utf-8")


@pytest.mark.skipif(os.name != "nt", reason="Windows process-tree behavior")
def test_windows_timeout_uses_windows_compatible_termination(tmp_path: Path) -> None:
    result = _run_python(tmp_path, "import time; time.sleep(30)", hard_timeout=0.2)

    log = result.log_path.read_text(encoding="utf-8")
    assert result.returncode == HARD_TIMEOUT_EXIT_CODE
    assert "method=windows_" in log


def test_canonical_instruction_defines_complete_five_minute_policy() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    canonical = (repo_root / ".github" / "copilot-instructions.md").read_text(encoding="utf-8")

    assert "pyxcybsim-command-watchdog-v1" in canonical
    assert "No command may remain silently pending for more than five minutes" in canonical
    assert "300 seconds" in canonical
    for assessment in (
        "EXPECTED_LONG_RUNNING",
        "PROGRESSING",
        "STALLED",
        "BLOCKED_ON_INPUT",
        "BLOCKED_ON_LOCK",
        "FAILED_WITHOUT_RETURN",
        "UNKNOWN",
    ):
        assert assessment in canonical
    for action in (
        "CONTINUE_WITH_JUSTIFICATION",
        "TERMINATE_GRACEFULLY",
        "TERMINATE_AND_RETRY_WITH_TIMEOUT",
        "RETRY_WITH_CORRECTED_COMMAND",
        "SWITCH_TO_BOUNDED_ALTERNATIVE",
        "MARK_LOCAL_BLOCKER_AND_CONTINUE_INDEPENDENT_WORK",
        "STOP_PHASE_AS_BLOCKED",
    ):
        assert action in canonical
    assert "continue_independent_analysis_after_local_blocker = true" in canonical
    assert "tools/agent/run_monitored.py" in canonical


def test_operational_references_point_to_canonical_policy_without_infinite_wait_conflicts() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    guide = (repo_root / "doc" / "guia_operativa_agentes_pyxcybsim.md").read_text(
        encoding="utf-8"
    )
    tool_readme = (repo_root / "tools" / "agent" / "README.md").read_text(encoding="utf-8")
    action_prompt = (
        repo_root / ".github" / "prompts" / "action-execute-roadmap-phases.prompt.md"
    ).read_text(encoding="utf-8")

    assert ".github/copilot-instructions.md" in guide
    assert "Long-running command watchdog policy" in guide
    assert ".github/copilot-instructions.md" in tool_readme
    assert "`.github/copilot-instructions.md` is the execution authority" in action_prompt

    active_operational_text = "\n".join(
        [
            (repo_root / "AGENTS.md").read_text(encoding="utf-8"),
            guide,
            tool_readme,
            *(
                path.read_text(encoding="utf-8")
                for path in (repo_root / ".github" / "prompts").glob("*.prompt.md")
            ),
        ]
    )
    assert not re.search(
        r"continue polling indefinitely|wait indefinitely|do not interrupt long commands",
        active_operational_text,
        flags=re.IGNORECASE,
    )

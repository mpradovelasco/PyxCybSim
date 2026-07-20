from __future__ import annotations

import datetime as _dt
import os
import re
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

_AGENT_LOG_SUBDIR = Path("notes") / "agent-runs"
DEFAULT_REVIEW_AFTER_SECONDS = 300.0
HARD_TIMEOUT_EXIT_CODE = 124
INACTIVITY_TIMEOUT_EXIT_CODE = 125


class AgentToolError(RuntimeError):
    """Raised for deterministic agent-tool usage errors."""


def find_repo_root(start: Path | None = None) -> Path:
    """Return the nearest parent containing ``pyproject.toml``.

    The tool scripts are intended to be executed from, or inside, a PyxCybSim
    checkout. This resolver deliberately uses ``pyproject.toml`` as the root
    sentinel because it is already the project-level build/test authority.
    """

    p = (start or Path.cwd()).resolve()
    candidates = [p] if p.is_dir() else [p.parent]
    candidates.extend(candidates[0].parents)
    for parent in candidates:
        if (parent / "pyproject.toml").is_file():
            return parent
    raise AgentToolError(
        f"Could not determine repository root from {p}. "
        "Run this command inside a checkout containing pyproject.toml."
    )


def ensure_repo_on_syspath(repo_root: Path) -> None:
    root = str(repo_root)
    if root not in sys.path:
        sys.path.insert(0, root)


def resolve_repo_path(
    path_value: str | os.PathLike[str],
    *,
    repo_root: Path,
    must_exist: bool = True,
    allow_outside: bool = False,
) -> Path:
    """Resolve a user path against the repository root and optionally fence it."""

    raw = Path(path_value)
    resolved = raw if raw.is_absolute() else (repo_root / raw)
    resolved = resolved.resolve()

    if not allow_outside:
        try:
            resolved.relative_to(repo_root)
        except ValueError as exc:
            raise AgentToolError(
                f"Refusing path outside repository root: {resolved}\n"
                f"REPO_ROOT={repo_root}"
            ) from exc

    if must_exist and not resolved.exists():
        raise AgentToolError(f"Path does not exist: {resolved}")

    return resolved


def repo_relative(path: Path, repo_root: Path) -> str:
    try:
        return str(path.resolve().relative_to(repo_root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def sanitize_label(label: str, *, max_len: int = 110) -> str:
    label = label.replace("\\", "/")
    label = re.sub(r"[^A-Za-z0-9_.-]+", "_", label)
    label = re.sub(r"_+", "_", label).strip("._-")
    if not label:
        label = "agent_run"
    return label[:max_len]


def make_log_path(
    repo_root: Path,
    *,
    label: str,
    suffix: str = ".log",
    log_root: Path | None = None,
) -> Path:
    """Return a dated, collision-resistant log path under notes/agent-runs."""

    now = _dt.datetime.now()
    base = (log_root or (repo_root / _AGENT_LOG_SUBDIR)) / now.strftime("%Y-%m-%d")
    base.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%H%M%S")
    return base / f"{sanitize_label(label)}_{stamp}{suffix}"


def command_to_string(cmd: Sequence[str | os.PathLike[str]]) -> str:
    """Format a command for logs without requiring shell-specific quoting."""

    return " ".join(str(x) for x in cmd)


@dataclass(frozen=True)
class LoggedRun:
    cmd: tuple[str, ...]
    cwd: Path
    log_path: Path
    returncode: int
    timed_out: bool = False
    inactive_timeout: bool = False
    termination_reason: str | None = None
    duration_seconds: float = 0.0
    review_count: int = 0
    assessments: tuple[str, ...] = ()


@dataclass(frozen=True)
class WatchdogReview:
    """One periodic assessment emitted while a command remains active."""

    elapsed_seconds: float
    assessment: str
    output_bytes: int
    seconds_since_output: float


_HEADER_LINE = "=" * 88


def _terminate_process_tree(
    proc: subprocess.Popen[str],
    *,
    grace_seconds: float,
) -> str:
    """Terminate a subprocess and descendants using platform-native controls."""
    if proc.poll() is not None:
        return "already_exited"

    if os.name == "nt":  # pragma: no branch - exercised on the supported host
        try:
            proc.send_signal(signal.CTRL_BREAK_EVENT)
            proc.wait(timeout=grace_seconds)
            return "windows_ctrl_break"
        except (OSError, subprocess.TimeoutExpired):
            pass
        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            check=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=max(5.0, grace_seconds),
        )
        try:
            proc.wait(timeout=grace_seconds)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=grace_seconds)
        return "windows_taskkill_tree"

    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=grace_seconds)
        return "posix_sigterm_group"
    except (ProcessLookupError, subprocess.TimeoutExpired):
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=grace_seconds)
        return "posix_sigkill_group"


def run_monitored(
    cmd: Sequence[str | os.PathLike[str]],
    *,
    cwd: Path,
    log_path: Path,
    review_after: float = DEFAULT_REVIEW_AFTER_SECONDS,
    hard_timeout: float | None = None,
    inactivity_timeout: float | None = None,
    expected_max_duration: float | None = None,
    env: Mapping[str, str] | None = None,
    poll_interval: float = 0.25,
    termination_grace: float = 3.0,
    review_callback: Callable[[WatchdogReview], None] | None = None,
) -> LoggedRun:
    """Run a noninteractive subprocess with periodic review and tree cleanup.

    Stdout and stderr are combined in the durable log. At every review
    interval the helper emits an assessment to both the log and its own stdout,
    returning observable control to streaming callers. A hard timeout and an
    inactivity timeout are independent controls; neither defaults to five
    minutes because that threshold is for mandatory assessment, not universal
    termination.
    """
    if review_after <= 0:
        raise ValueError("review_after must be positive")
    if hard_timeout is not None and hard_timeout <= 0:
        raise ValueError("hard_timeout must be positive")
    if inactivity_timeout is not None and inactivity_timeout <= 0:
        raise ValueError("inactivity_timeout must be positive")
    if poll_interval <= 0:
        raise ValueError("poll_interval must be positive")

    cmd_str = [str(x) for x in cmd]
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started_at = time.monotonic()
    state_lock = threading.Lock()
    output_bytes = 0
    last_output_at = started_at
    assessments: list[str] = []
    review_count = 0
    termination_reason: str | None = None
    timed_out = False
    inactive_timeout_reached = False

    with log_path.open("w", encoding="utf-8", errors="replace") as f:
        f.write(f"{_HEADER_LINE}\n")
        f.write("PyxCybSim agent command log\n")
        f.write(f"{_HEADER_LINE}\n")
        f.write(f"TIMESTAMP={_dt.datetime.now().isoformat(timespec='seconds')}\n")
        f.write(f"CWD={cwd}\n")
        f.write(f"PYTHON={sys.executable}\n")
        f.write(f"COMMAND={command_to_string(cmd_str)}\n")
        f.write(f"REVIEW_AFTER_SECONDS={review_after}\n")
        if expected_max_duration is not None:
            f.write(f"EXPECTED_MAX_DURATION_SECONDS={expected_max_duration}\n")
        if hard_timeout is not None:
            f.write(f"HARD_TIMEOUT_SECONDS={hard_timeout}\n")
        if inactivity_timeout is not None:
            f.write(f"INACTIVITY_TIMEOUT_SECONDS={inactivity_timeout}\n")
        f.write(f"{_HEADER_LINE}\n\n")
        f.flush()

        popen_kwargs: dict[str, object] = {}
        if os.name == "nt":
            popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            popen_kwargs["start_new_session"] = True
        proc = subprocess.Popen(
            cmd_str,
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=dict(env) if env is not None else None,
            **popen_kwargs,
        )

        def copy_output() -> None:
            nonlocal output_bytes, last_output_at
            assert proc.stdout is not None
            for line in proc.stdout:
                with state_lock:
                    f.write(line)
                    f.flush()
                    output_bytes += len(line.encode("utf-8", errors="replace"))
                    last_output_at = time.monotonic()

        reader = threading.Thread(target=copy_output, name=f"agent-log-reader-{proc.pid}", daemon=True)
        reader.start()
        next_review_at = started_at + review_after
        last_review_output_bytes = 0

        while proc.poll() is None:
            now = time.monotonic()
            elapsed = now - started_at
            with state_lock:
                current_output_bytes = output_bytes
                seconds_since_output = now - last_output_at

            if hard_timeout is not None and elapsed >= hard_timeout:
                timed_out = True
                termination_reason = "HARD_TIMEOUT"
                method = _terminate_process_tree(proc, grace_seconds=termination_grace)
                with state_lock:
                    f.write(
                        f"\nWATCHDOG_ACTION=TERMINATE_HARD_TIMEOUT "
                        f"elapsed_seconds={elapsed:.3f} method={method}\n"
                    )
                    f.flush()
                break

            if inactivity_timeout is not None and seconds_since_output >= inactivity_timeout:
                inactive_timeout_reached = True
                termination_reason = "STALLED_INACTIVITY"
                assessments.append("STALLED")
                method = _terminate_process_tree(proc, grace_seconds=termination_grace)
                with state_lock:
                    f.write(
                        f"\nWATCHDOG_ACTION=TERMINATE_INACTIVE "
                        f"elapsed_seconds={elapsed:.3f} method={method}\n"
                    )
                    f.flush()
                break

            if now >= next_review_at:
                if current_output_bytes > last_review_output_bytes:
                    assessment = "PROGRESSING"
                elif expected_max_duration is not None and elapsed < expected_max_duration:
                    assessment = "EXPECTED_LONG_RUNNING"
                else:
                    assessment = "UNKNOWN"
                review = WatchdogReview(
                    elapsed_seconds=elapsed,
                    assessment=assessment,
                    output_bytes=current_output_bytes,
                    seconds_since_output=seconds_since_output,
                )
                review_count += 1
                assessments.append(assessment)
                message = (
                    f"WATCHDOG_REVIEW elapsed_seconds={elapsed:.3f} "
                    f"assessment={assessment} output_bytes={current_output_bytes} "
                    f"seconds_since_output={seconds_since_output:.3f}"
                )
                with state_lock:
                    f.write(f"\n{message}\n")
                    f.flush()
                print(message, flush=True)
                if review_callback is not None:
                    review_callback(review)
                last_review_output_bytes = current_output_bytes
                while next_review_at <= now:
                    next_review_at += review_after

            time.sleep(poll_interval)

        reader.join(timeout=max(1.0, termination_grace))
        if timed_out:
            returncode = HARD_TIMEOUT_EXIT_CODE
        elif inactive_timeout_reached:
            returncode = INACTIVITY_TIMEOUT_EXIT_CODE
        else:
            returncode = int(proc.wait())
        duration_seconds = time.monotonic() - started_at
        f.write("\n")
        f.write(f"{_HEADER_LINE}\n")
        f.write(f"EXIT_CODE={returncode}\n")
        f.write(f"TIMED_OUT={timed_out}\n")
        f.write(f"INACTIVE_TIMEOUT={inactive_timeout_reached}\n")
        f.write(f"TERMINATION_REASON={termination_reason or 'ORDINARY_EXIT'}\n")
        f.write(f"DURATION_SECONDS={duration_seconds:.3f}\n")
        f.write(f"WATCHDOG_REVIEW_COUNT={review_count}\n")

    return LoggedRun(
        cmd=tuple(cmd_str),
        cwd=cwd,
        log_path=log_path,
        returncode=returncode,
        timed_out=timed_out,
        inactive_timeout=inactive_timeout_reached,
        termination_reason=termination_reason,
        duration_seconds=duration_seconds,
        review_count=review_count,
        assessments=tuple(assessments),
    )


def run_logged(
    cmd: Sequence[str | os.PathLike[str]],
    *,
    cwd: Path,
    log_path: Path,
    timeout: int | None = None,
    env: Mapping[str, str] | None = None,
) -> LoggedRun:
    """Compatibility wrapper for the canonical monitored command runner."""
    return run_monitored(
        cmd,
        cwd=cwd,
        log_path=log_path,
        hard_timeout=timeout,
        env=env,
    )


def tail_text(path: Path, *, max_lines: int = 80) -> str:
    """Return the last ``max_lines`` lines of a text file."""

    if not path.exists():
        return ""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return "\n".join(lines[-max_lines:])


def print_kv(key: str, value: object) -> None:
    print(f"{key}={value}")


def parse_extra_args(values: Sequence[str] | None) -> list[str]:
    """Normalize argparse REMAINDER values.

    Allows both ``-- --flag`` and direct tail values produced by some shells.
    """

    if not values:
        return []
    out = list(values)
    if out and out[0] == "--":
        out = out[1:]
    return out


def import_module_version(module_name: str) -> tuple[bool, str]:
    """Import a module and return ``(ok, version_or_error)``."""

    try:
        module = __import__(module_name)
    except Exception as exc:  # pragma: no cover - depends on local env
        return False, f"{type(exc).__name__}: {exc}"

    version = getattr(module, "__version__", None)
    if version is None:
        version = getattr(getattr(module, "version", None), "__version__", None)
    return True, str(version) if version is not None else "importable"


def iter_lines(items: Iterable[str]) -> str:
    return "\n".join(str(x) for x in items)

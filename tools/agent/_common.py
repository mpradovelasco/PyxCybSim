from __future__ import annotations

import datetime as _dt
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence


_AGENT_LOG_SUBDIR = Path("notes") / "agent-runs"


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


_HEADER_LINE = "=" * 88


def run_logged(
    cmd: Sequence[str | os.PathLike[str]],
    *,
    cwd: Path,
    log_path: Path,
    timeout: int | None = None,
    env: Mapping[str, str] | None = None,
) -> LoggedRun:
    """Run a subprocess with stdout/stderr redirected to a log file."""

    cmd_str = [str(x) for x in cmd]
    log_path.parent.mkdir(parents=True, exist_ok=True)

    with log_path.open("w", encoding="utf-8", errors="replace") as f:
        f.write(f"{_HEADER_LINE}\n")
        f.write("PyxCybSim agent command log\n")
        f.write(f"{_HEADER_LINE}\n")
        f.write(f"TIMESTAMP={_dt.datetime.now().isoformat(timespec='seconds')}\n")
        f.write(f"CWD={cwd}\n")
        f.write(f"PYTHON={sys.executable}\n")
        f.write(f"COMMAND={command_to_string(cmd_str)}\n")
        if timeout is not None:
            f.write(f"TIMEOUT_SECONDS={timeout}\n")
        f.write(f"{_HEADER_LINE}\n\n")
        f.flush()
        try:
            proc = subprocess.run(
                cmd_str,
                cwd=str(cwd),
                stdout=f,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=timeout,
                env=dict(env) if env is not None else None,
            )
            returncode = int(proc.returncode)
            timed_out = False
        except subprocess.TimeoutExpired as exc:
            f.write("\n")
            f.write(f"{_HEADER_LINE}\n")
            f.write(f"COMMAND_TIMED_OUT_AFTER_SECONDS={timeout}\n")
            f.write(f"TIMEOUT_EXCEPTION={exc!r}\n")
            returncode = 124
            timed_out = True
        f.write("\n")
        f.write(f"{_HEADER_LINE}\n")
        f.write(f"EXIT_CODE={returncode}\n")
        f.write(f"TIMED_OUT={timed_out}\n")

    return LoggedRun(
        cmd=tuple(cmd_str),
        cwd=cwd,
        log_path=log_path,
        returncode=returncode,
        timed_out=timed_out,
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

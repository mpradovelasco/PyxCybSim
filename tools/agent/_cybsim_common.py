from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

if __package__ in (None, ""):
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import AgentToolError, sanitize_label
else:  # pragma: no cover
    from ._common import AgentToolError, sanitize_label


CYBSIM_LIB_ENV = "CYBSIM_LIB"
REPORT_SCHEMA_VERSION = "cybsim-operational-report-v1"

STATUS_PASS = "PASS"
STATUS_SKIP_UNAVAILABLE = "SKIP_UNAVAILABLE"
STATUS_ENVIRONMENT_ERROR = "ENVIRONMENT_ERROR"
STATUS_SOURCE_ERROR = "SOURCE_ERROR"
STATUS_TOOL_ERROR = "TOOL_ERROR"
STATUS_INTERNAL_ERROR = "INTERNAL_ERROR"

EXIT_CODES = {
    STATUS_PASS: 0,
    STATUS_SKIP_UNAVAILABLE: 0,
    STATUS_ENVIRONMENT_ERROR: 1,
    STATUS_SOURCE_ERROR: 2,
    STATUS_TOOL_ERROR: 3,
    STATUS_INTERNAL_ERROR: 4,
}


@dataclass(frozen=True)
class CybSimDiagnostic:
    code: str
    message: str
    severity: str = "error"
    source: str = "cybsim_operational"
    command: str | None = None
    exception_type: str | None = None
    exception_message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "severity": self.severity,
            "source": self.source,
            "message": self.message,
            "command": self.command,
            "exception_type": self.exception_type,
            "exception_message": self.exception_message,
        }


@dataclass(frozen=True)
class GitIdentity:
    root: Path
    branch: str
    head: str
    status_short: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "root": str(self.root),
            "branch": self.branch,
            "head": self.head,
            "status_short": list(self.status_short),
        }


@dataclass(frozen=True)
class CybSimRunPaths:
    repo_root: Path
    cybsim_root: Path
    run_dir: Path
    work_dir: Path
    log_path: Path
    json_path: Path


GitRunner = Callable[[Path, Sequence[str]], tuple[int, str, str]]


def _resolve_user_path(value: str | os.PathLike[str], *, base: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return path.resolve(strict=False)


def is_path_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
    except ValueError:
        return False
    return True


def reject_inside_cybsim(path: Path, *, cybsim_root: Path, label: str) -> None:
    if is_path_inside(path, cybsim_root):
        raise AgentToolError(
            f"Refusing {label} inside the independent CybSim repository: {path}"
        )


def resolve_cybsim_root(
    repo_root: Path,
    *,
    explicit: str | os.PathLike[str] | None = None,
    env: Mapping[str, str] | None = None,
) -> Path:
    env = env if env is not None else os.environ
    value = explicit or env.get(CYBSIM_LIB_ENV)
    if value:
        path = _resolve_user_path(value, base=repo_root)
    else:
        path = (repo_root / "CybSim").resolve(strict=False)
    if path.name == "package.mo":
        path = path.parent
    return path.resolve(strict=False)


def verify_package_mo(cybsim_root: Path) -> Path:
    package_mo = cybsim_root / "package.mo"
    if not package_mo.is_file():
        raise AgentToolError(f"CybSim package.mo not found: {package_mo}")
    return package_mo.resolve(strict=False)


def default_git_runner(root: Path, args: Sequence[str]) -> tuple[int, str, str]:
    cmd = ["git", "-c", f"safe.directory={root}", "-C", str(root), *args]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
    except Exception as exc:  # pragma: no cover - environment dependent
        return 999, "", f"{type(exc).__name__}: {exc}"
    return int(proc.returncode), proc.stdout.strip(), proc.stderr.strip()


def _git_value(
    root: Path,
    args: Sequence[str],
    *,
    runner: GitRunner,
    required: bool = True,
) -> str:
    code, out, err = runner(root, args)
    if code != 0 and required:
        command = "git " + " ".join(args)
        detail = err or out or f"exit code {code}"
        raise AgentToolError(f"{command} failed for {root}: {detail}")
    return out


def collect_git_identity(
    root: Path,
    *,
    runner: GitRunner = default_git_runner,
) -> GitIdentity:
    root = root.resolve(strict=False)
    toplevel = _git_value(root, ("rev-parse", "--show-toplevel"), runner=runner)
    branch = _git_value(root, ("branch", "--show-current"), runner=runner, required=False)
    head = _git_value(root, ("rev-parse", "HEAD"), runner=runner)
    status = _git_value(
        root,
        ("status", "--short", "--untracked-files=all"),
        runner=runner,
        required=False,
    )
    return GitIdentity(
        root=Path(toplevel).resolve(strict=False),
        branch=branch or "HEAD",
        head=head,
        status_short=tuple(line for line in status.splitlines() if line.strip()),
    )


def verify_independent_git_roots(pyx: GitIdentity, cybsim: GitIdentity) -> None:
    if pyx.root == cybsim.root:
        raise AgentToolError(
            "PyxCybSim and CybSim resolved to the same Git root; "
            "CybSim must be an independent repository for this workflow."
        )


def allocate_run_paths(
    *,
    repo_root: Path,
    cybsim_root: Path,
    tool_name: str,
    run_id: str | None = None,
    log_root: str | os.PathLike[str] | None = None,
    json_out: str | os.PathLike[str] | None = None,
    now: dt.datetime | None = None,
) -> CybSimRunPaths:
    now = now or dt.datetime.now()
    root = (
        _resolve_user_path(log_root, base=repo_root)
        if log_root is not None
        else repo_root / "notes" / "agent-runs"
    )
    reject_inside_cybsim(root, cybsim_root=cybsim_root, label="log root")

    safe_run_id = sanitize_label(run_id or f"{tool_name}_{now.strftime('%H%M%S')}")
    run_dir = (root / now.strftime("%Y-%m-%d") / safe_run_id).resolve(strict=False)
    reject_inside_cybsim(run_dir, cybsim_root=cybsim_root, label="run directory")
    work_dir = run_dir / "work"
    log_path = run_dir / f"{tool_name}.log"
    if json_out is None:
        json_path = run_dir / f"{tool_name}_report.json"
    else:
        json_path = _resolve_user_path(json_out, base=repo_root)
    reject_inside_cybsim(json_path, cybsim_root=cybsim_root, label="JSON report")

    work_dir.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    return CybSimRunPaths(
        repo_root=repo_root.resolve(strict=False),
        cybsim_root=cybsim_root.resolve(strict=False),
        run_dir=run_dir,
        work_dir=work_dir.resolve(strict=False),
        log_path=log_path.resolve(strict=False),
        json_path=json_path.resolve(strict=False),
    )


def diagnostic_from_exception(
    code: str,
    message: str,
    exc: BaseException,
    *,
    source: str,
    command: str | None = None,
) -> CybSimDiagnostic:
    return CybSimDiagnostic(
        code=code,
        message=message,
        source=source,
        command=command,
        exception_type=type(exc).__name__,
        exception_message=str(exc),
    )


def om_result_to_dict(result: Any) -> dict[str, Any]:
    diagnostics = []
    for diagnostic in getattr(result, "diagnostics", ()) or ():
        diagnostics.append(
            {
                "severity": str(getattr(diagnostic, "severity", "error")),
                "message": str(getattr(diagnostic, "message", "")),
                "expression": getattr(diagnostic, "expression", None),
                "exception_type": getattr(diagnostic, "exception_type", None),
                "exception_message": getattr(diagnostic, "exception_message", None),
            }
        )
    return {
        "expression": getattr(result, "expression", None),
        "raw_response": to_jsonable(getattr(result, "raw_response", None)),
        "success": getattr(result, "success", None),
        "parsed_value": to_jsonable(getattr(result, "parsed_value", None)),
        "diagnostics": diagnostics,
    }


def om_result_has_error(result: Any) -> bool:
    if getattr(result, "success", None) is False:
        return True
    return any(
        str(getattr(diagnostic, "severity", "error")) == "error"
        for diagnostic in (getattr(result, "diagnostics", ()) or ())
    )


def to_jsonable(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Mapping):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_jsonable(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    try:
        json.dumps(value)
    except TypeError:
        return repr(value)
    return value


def write_json_report(report: Mapping[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(to_jsonable(report), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_human_log(report: Mapping[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "CybSim operational preflight",
        f"tool: {report.get('tool')}",
        f"status: {report.get('status')}",
        f"exit_code: {report.get('exit_code')}",
        f"started_at: {report.get('started_at')}",
        f"finished_at: {report.get('finished_at')}",
        "",
        "roots:",
    ]
    roots = report.get("roots", {})
    if isinstance(roots, Mapping):
        for key, value in roots.items():
            lines.append(f"  {key}: {value}")
    lines.append("")
    lines.append("commands:")
    for command in report.get("commands", []) or []:
        if isinstance(command, Mapping):
            lines.append(
                "  - "
                + str(command.get("expression"))
                + f" success={command.get('success')}"
            )
    lines.append("")
    lines.append("diagnostics:")
    for diagnostic in report.get("diagnostics", []) or []:
        if isinstance(diagnostic, Mapping):
            lines.append(
                "  - "
                + str(diagnostic.get("severity", ""))
                + " "
                + str(diagnostic.get("code", ""))
                + ": "
                + str(diagnostic.get("message", ""))
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_base_report(
    *,
    tool: str,
    paths: CybSimRunPaths,
    pyx_git: GitIdentity,
    cybsim_git: GitIdentity,
    started_at: str,
) -> dict[str, Any]:
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "tool": tool,
        "status": STATUS_PASS,
        "exit_code": 0,
        "started_at": started_at,
        "finished_at": None,
        "roots": {
            "pyxcybsim": str(paths.repo_root),
            "cybsim": str(paths.cybsim_root),
            "output_dir": str(paths.run_dir),
            "work_dir": str(paths.work_dir),
        },
        "git": {
            "pyxcybsim": pyx_git.to_dict(),
            "cybsim": cybsim_git.to_dict(),
        },
        "environment": {},
        "commands": [],
        "artifacts": {
            "log": str(paths.log_path),
            "json_report": str(paths.json_path),
        },
        "diagnostics": [],
    }


__all__ = [
    "CYBSIM_LIB_ENV",
    "EXIT_CODES",
    "REPORT_SCHEMA_VERSION",
    "STATUS_ENVIRONMENT_ERROR",
    "STATUS_INTERNAL_ERROR",
    "STATUS_PASS",
    "STATUS_SKIP_UNAVAILABLE",
    "STATUS_SOURCE_ERROR",
    "STATUS_TOOL_ERROR",
    "CybSimDiagnostic",
    "CybSimRunPaths",
    "GitIdentity",
    "allocate_run_paths",
    "collect_git_identity",
    "default_git_runner",
    "diagnostic_from_exception",
    "is_path_inside",
    "make_base_report",
    "om_result_has_error",
    "om_result_to_dict",
    "reject_inside_cybsim",
    "resolve_cybsim_root",
    "verify_independent_git_roots",
    "verify_package_mo",
    "write_human_log",
    "write_json_report",
]

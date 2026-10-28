from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
import tomllib
from datetime import datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import (
        AgentToolError,
        find_repo_root,
        make_log_path,
        parse_extra_args,
        print_kv,
        repo_relative,
        resolve_repo_path,
        run_logged,
        tail_text,
    )
    from tools.agent._qt_settings import native_settings_snapshot, write_snapshot
else:  # pragma: no cover
    from ._common import (
        AgentToolError,
        find_repo_root,
        make_log_path,
        parse_extra_args,
        print_kv,
        repo_relative,
        resolve_repo_path,
        run_logged,
        tail_text,
    )
    from ._qt_settings import native_settings_snapshot, write_snapshot


SCOPE_MARKERS = {
    "sandbox": "sandbox and not slow",
    "sandbox-integration": "sandbox and integration and not slow",
    "notebook": "notebook and not slow",
    "r": "r and not slow",
    "modelica": "modelica and not slow",
    "llm": "llm and not slow",
    "external": "(r or modelica or llm) and not slow",
    "safe": "not r and not modelica and not llm and not slow",
    "all": "not slow",
}

PREFLIGHT_BY_SCOPE = {
    "r": ["r", "rpy2", "pknca"],
    "modelica": ["modelica", "fmu"],
    "llm": ["llm"],
}


def _available_markers(repo_root: Path) -> set[str]:
    pyproject = repo_root / "pyproject.toml"
    if not pyproject.is_file():
        return set()
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except Exception:
        return set()
    markers = data.get("tool", {}).get("pytest", {}).get("ini_options", {}).get("markers", [])
    out = set()
    for item in markers:
        if isinstance(item, str) and ":" in item:
            out.add(item.split(":", 1)[0].strip())
    return out


def _validate_paths(paths: list[str], repo_root: Path) -> list[str]:
    resolved: list[str] = []
    for path in paths:
        p = resolve_repo_path(path, repo_root=repo_root, must_exist=True)
        resolved.append(repo_relative(p, repo_root))
    return resolved


def _run_preflight(repo_root: Path, targets: list[str]) -> int:
    if not targets:
        return 0
    script = repo_root / "tools" / "agent" / "preflight_runtime.py"
    if not script.is_file():
        print("PRECHECK=SKIPPED_MISSING_PREFLIGHT_SCRIPT")
        print(f"MISSING={script}")
        return 1
    cmd = [sys.executable, str(script), *targets]
    print("PRECHECK_COMMAND=" + " ".join(cmd))
    try:
        proc = subprocess.run(cmd, cwd=str(repo_root), text=True, timeout=300)
    except subprocess.TimeoutExpired:
        print("PRECHECK_TIMEOUT_SECONDS=300")
        return 124
    print(f"PRECHECK_EXIT_CODE={proc.returncode}")
    return int(proc.returncode)


def _allocate_basetemp(repo_root: Path) -> str:
    """Atomically reserve a per-run directory using the canonical local-date convention."""
    base = repo_root / "notes" / "agent-runs" / datetime.now().strftime("%Y-%m-%d") / "pytest-temp"
    try:
        base.mkdir(parents=True, exist_ok=True)
        return str(Path(tempfile.mkdtemp(prefix="pytest-", dir=base)).resolve())
    except OSError as exc:
        raise AgentToolError(f"Could not allocate pytest basetemp under {base}: {exc}") from exc


def build_pytest_command(args: argparse.Namespace, repo_root: Path) -> tuple[list[str], str]:
    marker = args.marker or SCOPE_MARKERS[args.scope]
    paths = _validate_paths(args.paths, repo_root) if args.paths else []
    extra = parse_extra_args(args.pytest_args)
    basetemp = args.basetemp
    if basetemp is None and not any(
        arg == "--basetemp" or arg.startswith("--basetemp=") for arg in extra
    ):
        basetemp = _allocate_basetemp(repo_root)

    cmd = [sys.executable, "-m", "pytest"]
    cmd.extend(paths)
    cmd.extend(["-m", marker])
    cmd.extend(["-vv", "--tb", args.tb, f"--maxfail={args.maxfail}"])
    if basetemp is not None:
        cmd.extend(["--basetemp", basetemp])
    if not args.capture:
        cmd.append("-s")
    cmd.extend(extra)
    return cmd, marker


def _record_native_settings(path: Path) -> dict:
    try:
        state = native_settings_snapshot()
        write_snapshot(path, state)
    except OSError as exc:
        raise AgentToolError(f"Could not verify native Qt settings at {path}: {exc}") from exc
    return state


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run PyxCybSim pytest validations through a canonical agent wrapper."
    )
    parser.add_argument("--scope", choices=sorted(SCOPE_MARKERS), default="sandbox")
    parser.add_argument(
        "--paths",
        nargs="*",
        default=[],
        help="Optional test paths. If omitted, pytest uses pyproject testpaths.",
    )
    parser.add_argument("--marker", help="Explicit pytest marker expression overriding --scope.")
    parser.add_argument("--maxfail", type=int, default=1)
    parser.add_argument("--tb", choices=["auto", "long", "short", "line", "native", "no"], default="short")
    parser.add_argument(
        "--basetemp",
        help="Explicit pytest temporary path; omitted values allocate a unique dated agent-run directory.",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Optional subprocess timeout in seconds.")
    parser.add_argument("--capture", action="store_true", help="Do not pass -s to pytest.")
    parser.add_argument(
        "--preflight",
        choices=["auto", "always", "never"],
        default="auto",
        help="Run external-runtime preflights for external scopes.",
    )
    parser.add_argument(
        "--preflight-target",
        action="append",
        default=[],
        help="Additional preflight target to run before pytest. Can be repeated.",
    )
    parser.add_argument(
        "pytest_args",
        nargs=argparse.REMAINDER,
        help="Additional pytest args after '--', e.g. -- -k pattern.",
    )
    args = parser.parse_args(argv)

    try:
        repo_root = find_repo_root()
        available = _available_markers(repo_root)
        missing_expected = {"sandbox", "r", "modelica", "llm", "slow", "notebook", "integration"} - available
        if missing_expected:
            print("MARKER_WARNING=pyproject markers incomplete or unreadable: " + ",".join(sorted(missing_expected)))

        preflight_targets: list[str] = []
        if args.preflight in {"auto", "always"}:
            preflight_targets.extend(PREFLIGHT_BY_SCOPE.get(args.scope, []))
        if args.preflight == "always" and args.scope not in PREFLIGHT_BY_SCOPE:
            preflight_targets.append("jupyter") if args.scope == "notebook" else None
        preflight_targets.extend(args.preflight_target)
        preflight_targets = list(dict.fromkeys(preflight_targets))
        if args.preflight != "never" and preflight_targets:
            pre_rc = _run_preflight(repo_root, preflight_targets)
            if pre_rc != 0:
                return pre_rc

        cmd, marker = build_pytest_command(args, repo_root)
        path_label = "all_testpaths" if not args.paths else "_".join(args.paths)
        log_path = make_log_path(repo_root, label=f"pytest_{args.scope}_{path_label}")

        print_kv("REPO_ROOT", repo_root)
        print_kv("PYTHON", sys.executable)
        print_kv("SCOPE", args.scope)
        print_kv("MARKER", marker)
        print_kv("LOG", log_path)
        print("COMMAND=" + " ".join(cmd))

        before_path = log_path.with_suffix(".qsettings-before.json")
        after_path = log_path.with_suffix(".qsettings-after.json")
        before = _record_native_settings(before_path)
        print_kv("QT_SETTINGS_BEFORE", before_path)
        try:
            result = run_logged(cmd, cwd=repo_root, log_path=log_path, timeout=args.timeout)
            print_kv("CHILD_EXIT_CODE", result.returncode)
        finally:
            # The child has exited: include Qt destruction and Python atexit writes.
            after = _record_native_settings(after_path)
            print_kv("QT_SETTINGS_AFTER", after_path)
        exit_code = result.returncode
        if before != after:
            print("QT_SETTINGS_GUARD=FAIL: shared HKCU changed; no restoration attempted")
            exit_code = exit_code or 1
        else:
            print("QT_SETTINGS_GUARD=UNCHANGED")
        print_kv("EXIT_CODE", exit_code)
        print_kv("LOG", result.log_path)
        if result.returncode != 0:
            print("--- LOG TAIL ---")
            print(tail_text(result.log_path, max_lines=100))
        return exit_code
    except AgentToolError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

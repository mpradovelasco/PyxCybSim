from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import AgentToolError, find_repo_root
    from tools.agent._cybsim_common import (
        EXIT_CODES,
        STATUS_INTERNAL_ERROR,
        STATUS_PASS,
        STATUS_SKIP_UNAVAILABLE,
        STATUS_SOURCE_ERROR,
        STATUS_TOOL_ERROR,
        CybSimDiagnostic,
        allocate_run_paths,
        collect_git_identity,
        diagnostic_from_exception,
        is_path_inside,
        make_base_report,
        reject_inside_cybsim,
        resolve_cybsim_root,
        verify_independent_git_roots,
        verify_package_mo,
        write_json_report,
    )
else:  # pragma: no cover
    from ._common import AgentToolError, find_repo_root
    from ._cybsim_common import (
        EXIT_CODES,
        STATUS_INTERNAL_ERROR,
        STATUS_PASS,
        STATUS_SKIP_UNAVAILABLE,
        STATUS_SOURCE_ERROR,
        STATUS_TOOL_ERROR,
        CybSimDiagnostic,
        allocate_run_paths,
        collect_git_identity,
        diagnostic_from_exception,
        is_path_inside,
        make_base_report,
        reject_inside_cybsim,
        resolve_cybsim_root,
        verify_independent_git_roots,
        verify_package_mo,
        write_json_report,
    )


TOOL_NAME = "cybsim_sources_context_check"
SOURCE_CONTEXT_SCHEMA_VERSION = "cybsim-source-context-check-v1"
FRESHNESS_CURRENT = "CURRENT"
FRESHNESS_STALE = "STALE"
FRESHNESS_MISSING = "MISSING"
FRESHNESS_UNVERIFIABLE = "UNVERIFIABLE"
FRESHNESS_VALUES = frozenset(
    (FRESHNESS_CURRENT, FRESHNESS_STALE, FRESHNESS_MISSING, FRESHNESS_UNVERIFIABLE)
)


BuilderRunner = Callable[..., tuple[int, str, str]]


def _append_diagnostic(report: dict[str, Any], diagnostic: CybSimDiagnostic) -> None:
    report["diagnostics"].append(diagnostic.to_dict())


def _set_failure(report: dict[str, Any], status: str, diagnostic: CybSimDiagnostic) -> None:
    if report.get("status") == STATUS_PASS:
        report["status"] = status
        report["exit_code"] = EXIT_CODES[status]
    _append_diagnostic(report, diagnostic)


def _resolve_user_path(value: str | Path, *, base: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return path.resolve(strict=False)


def _resolve_bundle_paths(
    *,
    repo_root: Path,
    cybsim_root: Path,
    bundle_dir: str | Path | None,
    manifest: str | Path | None,
) -> tuple[Path, Path]:
    if bundle_dir is None and manifest is None:
        resolved_bundle_dir = (repo_root / "artifacts" / "cybsim_sources_bundles").resolve(strict=False)
        resolved_manifest = resolved_bundle_dir / "manifest.json"
    elif bundle_dir is None:
        resolved_manifest = _resolve_user_path(manifest or "", base=repo_root)
        resolved_bundle_dir = resolved_manifest.parent
    else:
        resolved_bundle_dir = _resolve_user_path(bundle_dir, base=repo_root)
        resolved_manifest = (
            _resolve_user_path(manifest, base=repo_root)
            if manifest is not None
            else resolved_bundle_dir / "manifest.json"
        )

    reject_inside_cybsim(resolved_bundle_dir, cybsim_root=cybsim_root, label="bundle directory")
    reject_inside_cybsim(resolved_manifest, cybsim_root=cybsim_root, label="bundle manifest")
    return resolved_bundle_dir.resolve(strict=False), resolved_manifest.resolve(strict=False)


def _finish_report(report: dict[str, Any], paths: Any, *, finished_at: str) -> None:
    report["finished_at"] = finished_at
    report["exit_code"] = EXIT_CODES.get(str(report.get("status")), EXIT_CODES[STATUS_INTERNAL_ERROR])
    write_json_report(report, paths.json_path)
    _write_context_log(report, paths.log_path)


def _write_context_log(report: Mapping[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    context = report.get("source_context_check", {}) or {}
    lines = [
        "CybSim source context freshness check",
        f"tool: {report.get('tool')}",
        f"status: {report.get('status')}",
        f"exit_code: {report.get('exit_code')}",
        f"freshness: {context.get('freshness')}",
        f"context_source: {context.get('context_source')}",
        f"manifest: {context.get('manifest_path')}",
        f"bundle_dir: {context.get('bundle_dir')}",
        f"started_at: {report.get('started_at')}",
        f"finished_at: {report.get('finished_at')}",
        "",
        "provenance:",
    ]
    provenance = context.get("provenance", {}) or {}
    if isinstance(provenance, Mapping):
        for key, value in provenance.items():
            lines.append(f"  {key}: {value}")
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
    lines.append("")
    lines.append("commands:")
    for command in report.get("commands", []) or []:
        if isinstance(command, Mapping):
            lines.append(
                "  - "
                + str(command.get("command"))
                + f" exit_code={command.get('exit_code')}"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _prepare_report(
    *,
    repo_root: Path,
    cybsim_root: Path,
    bundle_dir: Path,
    manifest_path: Path,
    build_if_missing: bool,
    require_current: bool,
    run_id: str | None,
    json_out: str | None,
    now: dt.datetime | None,
) -> tuple[dict[str, Any], Any]:
    started = (now or dt.datetime.now()).isoformat(timespec="seconds")
    pyx_git = collect_git_identity(repo_root)
    cybsim_git = collect_git_identity(cybsim_root)
    verify_independent_git_roots(pyx_git, cybsim_git)
    paths = allocate_run_paths(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        tool_name=TOOL_NAME,
        run_id=run_id,
        log_root=None,
        json_out=json_out,
        now=now,
    )
    report = make_base_report(
        tool=TOOL_NAME,
        paths=paths,
        pyx_git=pyx_git,
        cybsim_git=cybsim_git,
        started_at=started,
    )
    report["source_context_check"] = {
        "schema_version": SOURCE_CONTEXT_SCHEMA_VERSION,
        "bundle_dir": str(bundle_dir),
        "manifest_path": str(manifest_path),
        "build_if_missing": build_if_missing,
        "require_current": require_current,
        "manifest_exists": False,
        "freshness": FRESHNESS_MISSING,
        "context_source": "missing_bundle",
        "manifest_summary": {},
        "provenance": {
            "current_cybsim_root": str(cybsim_git.root),
            "current_cybsim_head": cybsim_git.head,
            "current_cybsim_branch": cybsim_git.branch,
        },
        "checks": [],
    }
    return report, paths


def _load_manifest(path: Path) -> Mapping[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise
    except json.JSONDecodeError as exc:
        raise AgentToolError(f"Bundle manifest is not valid JSON: {path}: {exc}") from exc
    if not isinstance(payload, Mapping):
        raise AgentToolError(f"Bundle manifest must be a JSON object: {path}")
    return payload


def _mapping_from_path(data: Mapping[str, Any], path: Sequence[str]) -> Mapping[str, Any] | None:
    current: Any = data
    for key in path:
        if not isinstance(current, Mapping):
            return None
        current = current.get(key)
    return current if isinstance(current, Mapping) else None


def _first_string(data: Mapping[str, Any], keys: Sequence[str]) -> str | None:
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _first_bool(data: Mapping[str, Any], keys: Sequence[str]) -> bool | None:
    for key in keys:
        value = data.get(key)
        if isinstance(value, bool):
            return value
    return None


def _extract_manifest_provenance(manifest: Mapping[str, Any]) -> dict[str, Any]:
    candidates: list[Mapping[str, Any]] = []
    for path in (
        ("git", "cybsim"),
        ("cybsim_git",),
        ("source_provenance", "cybsim"),
        ("provenance", "cybsim"),
        ("source", "cybsim"),
    ):
        candidate = _mapping_from_path(manifest, path)
        if candidate is not None:
            candidates.append(candidate)

    head = None
    root = None
    branch = None
    clean = None
    status_short: list[str] | None = None
    for candidate in candidates:
        head = head or _first_string(
            candidate,
            ("head", "commit", "commit_sha", "sha", "source_head", "cybsim_head"),
        )
        root = root or _first_string(candidate, ("root", "path", "source_root", "cybsim_root"))
        branch = branch or _first_string(candidate, ("branch", "source_branch"))
        if clean is None:
            clean = _first_bool(candidate, ("clean", "worktree_clean"))
        if status_short is None and isinstance(candidate.get("status_short"), list):
            status_short = [str(item) for item in candidate["status_short"]]

    top_root = _first_string(manifest, ("cybsim_root", "source_root"))
    top_head = _first_string(manifest, ("cybsim_head", "source_head", "commit", "commit_sha"))
    return {
        "manifest_cybsim_root": root or top_root,
        "manifest_cybsim_head": head or top_head,
        "manifest_cybsim_branch": branch,
        "manifest_cybsim_clean": clean,
        "manifest_cybsim_status_short": status_short,
        "provenance_level": "git-head" if (head or top_head) else ("path-only" if (root or top_root) else "missing"),
    }


def _manifest_summary(manifest: Mapping[str, Any], *, bundle_dir: Path) -> dict[str, Any]:
    bundles = manifest.get("bundles")
    bundle_items = bundles if isinstance(bundles, list) else []
    missing_bundle_files: list[str] = []
    total_files = 0
    for item in bundle_items:
        if not isinstance(item, Mapping):
            continue
        name = item.get("bundle")
        if isinstance(item.get("n_files"), int):
            total_files += int(item["n_files"])
        elif isinstance(item.get("files"), list):
            total_files += len(item["files"])
        if isinstance(name, str) and not (bundle_dir / f"{name}.txt").is_file():
            missing_bundle_files.append(f"{name}.txt")
    return {
        "bundle_count": len(bundle_items),
        "total_listed_files": total_files,
        "index_exists": (bundle_dir / "INDEX.md").is_file(),
        "missing_bundle_files": missing_bundle_files,
        "has_bundles_list": isinstance(bundles, list),
    }


def _resolve_manifest_root(value: str | None) -> Path | None:
    if not value:
        return None
    return Path(value).expanduser().resolve(strict=False)


def _evaluate_manifest(
    *,
    manifest: Mapping[str, Any],
    bundle_dir: Path,
    cybsim_git_head: str,
    cybsim_git_root: Path,
    cybsim_status_short: Sequence[str],
) -> tuple[str, str, dict[str, Any], list[CybSimDiagnostic]]:
    diagnostics: list[CybSimDiagnostic] = []
    provenance = _extract_manifest_provenance(manifest)
    summary = _manifest_summary(manifest, bundle_dir=bundle_dir)
    provenance["bundle_manifest_has_bundles"] = summary["has_bundles_list"]
    provenance["bundle_files_missing"] = list(summary["missing_bundle_files"])

    manifest_root = _resolve_manifest_root(provenance.get("manifest_cybsim_root"))
    if manifest_root is not None:
        provenance["manifest_cybsim_root_resolved"] = str(manifest_root)
        provenance["cybsim_root_matches"] = manifest_root == cybsim_git_root.resolve(strict=False)
    else:
        provenance["cybsim_root_matches"] = None

    manifest_head = provenance.get("manifest_cybsim_head")
    provenance["cybsim_head_matches"] = (
        manifest_head == cybsim_git_head if isinstance(manifest_head, str) else None
    )
    provenance["current_cybsim_clean"] = not cybsim_status_short
    provenance["current_cybsim_status_short"] = list(cybsim_status_short)

    if summary["missing_bundle_files"]:
        diagnostics.append(
            CybSimDiagnostic(
                code="BUNDLE_FILE_MISSING",
                severity="warning",
                source=TOOL_NAME,
                message="Bundle manifest references missing bundle file(s): "
                + ", ".join(summary["missing_bundle_files"]),
            )
        )
        return FRESHNESS_UNVERIFIABLE, "unverifiable_bundle", provenance, diagnostics

    if not summary["has_bundles_list"]:
        diagnostics.append(
            CybSimDiagnostic(
                code="BUNDLE_MANIFEST_SCHEMA_UNVERIFIABLE",
                severity="warning",
                source=TOOL_NAME,
                message="Bundle manifest does not contain a bundles list.",
            )
        )
        return FRESHNESS_UNVERIFIABLE, "unverifiable_bundle", provenance, diagnostics

    if provenance["cybsim_root_matches"] is False:
        diagnostics.append(
            CybSimDiagnostic(
                code="BUNDLE_SOURCE_ROOT_STALE",
                source=TOOL_NAME,
                message="Bundle manifest CybSim root does not match the current independent CybSim root.",
            )
        )
        return FRESHNESS_STALE, "stale_bundle", provenance, diagnostics

    if manifest_head is None:
        diagnostics.append(
            CybSimDiagnostic(
                code="SOURCE_PROVENANCE_UNVERIFIABLE",
                severity="warning",
                source=TOOL_NAME,
                message="Bundle manifest does not record the CybSim Git HEAD; freshness cannot be proven.",
            )
        )
        return FRESHNESS_UNVERIFIABLE, "unverifiable_bundle", provenance, diagnostics

    if provenance["cybsim_head_matches"] is False:
        diagnostics.append(
            CybSimDiagnostic(
                code="BUNDLE_SOURCE_HEAD_STALE",
                source=TOOL_NAME,
                message="Bundle manifest CybSim Git HEAD differs from the current independent CybSim HEAD.",
            )
        )
        return FRESHNESS_STALE, "stale_bundle", provenance, diagnostics

    if provenance["manifest_cybsim_clean"] is False or cybsim_status_short:
        diagnostics.append(
            CybSimDiagnostic(
                code="SOURCE_WORKTREE_DIRTY_UNVERIFIABLE",
                source=TOOL_NAME,
                message=(
                    "Git HEAD cannot verify bundle freshness while the bundled or current "
                    "CybSim worktree contains uncommitted changes."
                ),
            )
        )
        return FRESHNESS_UNVERIFIABLE, "unverifiable_dirty_worktree", provenance, diagnostics

    return FRESHNESS_CURRENT, "current_bundle", provenance, diagnostics


def _top_status_for_freshness(freshness: str, *, require_current: bool) -> str:
    if freshness == FRESHNESS_CURRENT:
        return STATUS_PASS
    if freshness == FRESHNESS_STALE or require_current:
        return STATUS_SOURCE_ERROR
    return STATUS_SKIP_UNAVAILABLE


def default_builder_runner(
    *,
    repo_root: Path,
    cybsim_root: Path,
    bundle_dir: Path,
    timeout: int = 120,
) -> tuple[int, str, str]:
    script = repo_root / "scripts" / "build_cybsim_sources_bundles.py"
    cmd = [
        sys.executable,
        str(script),
        "--repo-root",
        str(repo_root),
        "--cybsim-root",
        str(cybsim_root),
        "--output-dir",
        str(bundle_dir),
    ]
    proc = subprocess.run(
        cmd,
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return int(proc.returncode), proc.stdout.strip(), proc.stderr.strip()


def _record_builder_command(
    report: dict[str, Any],
    *,
    repo_root: Path,
    cybsim_root: Path,
    bundle_dir: Path,
    exit_code: int,
    stdout: str,
    stderr: str,
) -> None:
    report["commands"].append(
        {
            "command": (
                f"{sys.executable} scripts/build_cybsim_sources_bundles.py "
                f"--repo-root {repo_root} --cybsim-root {cybsim_root} --output-dir {bundle_dir}"
            ),
            "exit_code": exit_code,
            "stdout": stdout,
            "stderr": stderr,
        }
    )


def run_context_check(
    *,
    repo_root: Path,
    cybsim_root: Path,
    bundle_dir: str | Path | None,
    manifest: str | Path | None,
    build_if_missing: bool,
    require_current: bool,
    run_id: str | None,
    json_out: str | None,
    builder_runner: BuilderRunner = default_builder_runner,
    now: dt.datetime | None = None,
) -> tuple[int, dict[str, Any]]:
    cybsim_root = cybsim_root.resolve(strict=False)
    bundle_path, manifest_path = _resolve_bundle_paths(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_dir,
        manifest=manifest,
    )
    report, paths = _prepare_report(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        bundle_dir=bundle_path,
        manifest_path=manifest_path,
        build_if_missing=build_if_missing,
        require_current=require_current,
        run_id=run_id,
        json_out=json_out,
        now=now,
    )
    finished = lambda: dt.datetime.now().isoformat(timespec="seconds")
    context = report["source_context_check"]
    report["environment"]["python"] = sys.executable
    report["artifacts"]["bundle_dir"] = str(bundle_path)
    report["artifacts"]["manifest"] = str(manifest_path)

    try:
        package_mo = verify_package_mo(cybsim_root)
        report["artifacts"]["package_mo"] = str(package_mo)
    except AgentToolError as exc:
        _set_failure(
            report,
            STATUS_SOURCE_ERROR,
            CybSimDiagnostic(code="CYBSIM_PACKAGE_MO_MISSING", source=TOOL_NAME, message=str(exc)),
        )
        _finish_report(report, paths, finished_at=finished())
        return int(report["exit_code"]), report

    if not manifest_path.is_file() and build_if_missing:
        try:
            code, stdout, stderr = builder_runner(
                repo_root=repo_root,
                cybsim_root=cybsim_root,
                bundle_dir=bundle_path,
            )
        except Exception as exc:
            _set_failure(
                report,
                STATUS_TOOL_ERROR,
                diagnostic_from_exception(
                    "BUNDLE_BUILD_FAILED",
                    "Could not run the CybSim source bundle builder.",
                    exc,
                    source=TOOL_NAME,
                ),
            )
            _finish_report(report, paths, finished_at=finished())
            return int(report["exit_code"]), report
        _record_builder_command(
            report,
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            bundle_dir=bundle_path,
            exit_code=code,
            stdout=stdout,
            stderr=stderr,
        )
        if code != 0:
            _set_failure(
                report,
                STATUS_TOOL_ERROR,
                CybSimDiagnostic(
                    code="BUNDLE_BUILD_FAILED",
                    source=TOOL_NAME,
                    message=stderr or stdout or f"Bundle builder exited with {code}.",
                ),
            )
            _finish_report(report, paths, finished_at=finished())
            return int(report["exit_code"]), report

    if not manifest_path.is_file():
        context["freshness"] = FRESHNESS_MISSING
        context["context_source"] = "missing_bundle"
        _set_failure(
            report,
            _top_status_for_freshness(FRESHNESS_MISSING, require_current=require_current),
            CybSimDiagnostic(
                code="BUNDLE_MANIFEST_MISSING",
                severity="warning" if not require_current else "error",
                source=TOOL_NAME,
                message=f"Bundle manifest not found: {manifest_path}",
            ),
        )
        _finish_report(report, paths, finished_at=finished())
        return int(report["exit_code"]), report

    try:
        manifest_payload = _load_manifest(manifest_path)
    except AgentToolError as exc:
        context["freshness"] = FRESHNESS_UNVERIFIABLE
        context["context_source"] = "invalid_manifest"
        _set_failure(
            report,
            STATUS_TOOL_ERROR,
            CybSimDiagnostic(code="BUNDLE_MANIFEST_INVALID", source=TOOL_NAME, message=str(exc)),
        )
        _finish_report(report, paths, finished_at=finished())
        return int(report["exit_code"]), report

    context["manifest_exists"] = True
    context["manifest_summary"] = _manifest_summary(manifest_payload, bundle_dir=bundle_path)
    freshness, context_source, provenance, diagnostics = _evaluate_manifest(
        manifest=manifest_payload,
        bundle_dir=bundle_path,
        cybsim_git_head=str(report["git"]["cybsim"]["head"]),
        cybsim_git_root=Path(str(report["git"]["cybsim"]["root"])),
        cybsim_status_short=tuple(report["git"]["cybsim"].get("status_short", [])),
    )
    context["freshness"] = freshness
    context["context_source"] = context_source
    context["provenance"].update(provenance)
    for diagnostic in diagnostics:
        _append_diagnostic(report, diagnostic)

    top_status = _top_status_for_freshness(freshness, require_current=require_current)
    if top_status != STATUS_PASS:
        report["status"] = top_status
        report["exit_code"] = EXIT_CODES[top_status]
    _finish_report(report, paths, finished_at=finished())
    return int(report["exit_code"]), report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check CybSim source-bundle freshness against independent repository provenance."
    )
    parser.add_argument("--cybsim-root", help="Path to the independent CybSim repository root.")
    parser.add_argument(
        "--bundle-dir",
        help="CybSim source-bundle directory. Defaults to artifacts/cybsim_sources_bundles.",
    )
    parser.add_argument("--manifest", help="Explicit manifest JSON path. Defaults to <bundle-dir>/manifest.json.")
    parser.add_argument("--build-if-missing", action="store_true", help="Run the existing bundle builder if missing.")
    parser.add_argument(
        "--require-current",
        action="store_true",
        help="Return SOURCE_ERROR unless the bundle manifest is proven CURRENT.",
    )
    parser.add_argument("--run-id", help="Stable run id used below notes/agent-runs/YYYY-MM-DD/.")
    parser.add_argument("--json-out", help="Optional safe JSON report path.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        repo_root = find_repo_root()
        cybsim_root = resolve_cybsim_root(repo_root, explicit=args.cybsim_root)
        exit_code, report = run_context_check(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            bundle_dir=args.bundle_dir,
            manifest=args.manifest,
            build_if_missing=args.build_if_missing,
            require_current=args.require_current,
            run_id=args.run_id,
            json_out=args.json_out,
            builder_runner=default_builder_runner,
        )
    except AgentToolError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_TOOL_ERROR]
    except Exception as exc:  # pragma: no cover - defensive CLI boundary
        print(f"ERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_INTERNAL_ERROR]

    context = report["source_context_check"]
    print(f"STATUS={report['status']}")
    print(f"EXIT_CODE={exit_code}")
    print(f"FRESHNESS={context['freshness']}")
    print(f"CONTEXT_SOURCE={context['context_source']}")
    print(f"JSON_REPORT={report['artifacts']['json_report']}")
    print(f"LOG={report['artifacts']['log']}")
    print(f"MANIFEST={context['manifest_path']}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

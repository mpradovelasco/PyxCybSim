from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.agent import _cybsim_book_figure_ops as production
from tools.agent._common import find_repo_root
from tools.agent._cybsim_book_figures import (
    CAMPAIGN_ID,
    BookFigureError,
    audit_campaign,
    build_campaign,
    create_context,
    verify_campaign,
    write_report,
)
from tools.agent._cybsim_common import resolve_cybsim_root

TOOL_NAME = "cybsim_book_figures"


def _load_json_object(path: str | os.PathLike[str] | None) -> dict[str, Any]:
    if path is None:
        return {}
    resolved = Path(path).expanduser().resolve(strict=False)
    try:
        payload = json.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BookFigureError(f"Could not load runtime provenance JSON {resolved}: {exc}") from exc
    if not isinstance(payload, Mapping):
        raise BookFigureError(f"Runtime provenance JSON must be an object: {resolved}")
    return dict(payload)


def _resolve_campaign(value: str, *, simulation_root: Path) -> Path:
    supplied = Path(value).expanduser()
    if supplied.is_file():
        return supplied.resolve(strict=False)
    if supplied.suffix.lower() == ".json":
        candidate = supplied if supplied.is_absolute() else simulation_root / supplied
        if candidate.is_file():
            return candidate.resolve(strict=False)
        raise BookFigureError(f"Campaign JSON does not exist: {candidate.resolve(strict=False)}")
    candidates = (
        simulation_root / "cybsim" / "figures" / "campaigns" / f"{value}.json",
        simulation_root / "cybsim" / "source_audit" / f"{value}.json",
        simulation_root / "cybsim" / "latex" / "figures" / "campaigns" / f"{value}.json",
    )
    existing = [path for path in candidates if path.is_file()]
    if len(existing) == 1:
        return existing[0].resolve(strict=False)
    if len(existing) > 1:
        raise BookFigureError(
            "Campaign identifier is ambiguous; pass its JSON path explicitly: "
            + ", ".join(str(path) for path in existing)
        )
    raise BookFigureError(
        "Campaign identifier was not found at a supported book-owned location; "
        "pass --campaign with the JSON path. Checked: "
        + ", ".join(str(path) for path in candidates)
    )


def _default_report_paths(pyx_root: Path, campaign_id: str) -> tuple[Path, Path]:
    run_dir = (
        pyx_root
        / "notes"
        / "agent-runs"
        / dt.date.today().isoformat()
        / campaign_id
    )
    return run_dir / f"{TOOL_NAME}_summary.json", run_dir / f"{TOOL_NAME}_report.md"


def _emit(summary: Mapping[str, Any], *, manifest_path: Path) -> None:
    states = summary.get("states", {})
    print(f"CAMPAIGN_ID={summary.get('campaign_id', CAMPAIGN_ID)}")
    print(f"MANIFEST={manifest_path}")
    print(f"FRESHNESS={states.get('freshness')}")
    print(f"VALIDATION={states.get('validation')}")
    print(f"REVIEW={states.get('review')}")
    if summary.get("campaign_verdict") is not None:
        print(f"CAMPAIGN_VERDICT={summary['campaign_verdict']}")
        campaign = summary.get("campaign_summary", {})
        print(f"REQUEST_COUNT={campaign.get('total_requests')}")
        print(f"DISPOSITIONS={json.dumps(campaign.get('dispositions', {}), sort_keys=True)}")
    phase_outcome = summary.get("phase_outcome")
    if isinstance(phase_outcome, Mapping):
        print(f"ACTIVE_PHASE={phase_outcome.get('phase')}")
        print(f"PHASE_VERDICT={phase_outcome.get('verdict')}")
        print(f"PHASE_STATE={phase_outcome.get('state')}")
        print(f"PHASE_REVIEW_GATE={phase_outcome.get('review_gate')}")
    advisories = summary.get("advisories", [])
    print(f"ADVISORY_COUNT={len(advisories) if isinstance(advisories, list) else 0}")


def _status_code(summary: Mapping[str, Any], *, require_campaign_verdict: bool = True) -> int:
    phase_outcome = summary.get("phase_outcome")
    if isinstance(phase_outcome, Mapping):
        return 0 if phase_outcome.get("verdict") == "pass" else 2
    if require_campaign_verdict and summary.get("campaign_verdict") is not None:
        return 0 if summary.get("campaign_verdict") == "pass" else 2
    states = summary.get("states", {})
    return 0 if states.get("freshness") == "current" and states.get("validation") == "pass" else 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "CybSim book figure request, capture preparation, build, and evidence tool. "
            "The successful pilot schema remains available through its compatibility path."
        )
    )
    parser.add_argument("command", choices=("prepare", "audit", "build", "verify", "report"))
    parser.add_argument("--campaign", required=True, help="Book-owned request/campaign JSON path or identifier.")
    parser.add_argument("--simulation-root", required=True, help="Physical root of the Simulation books Git checkout.")
    parser.add_argument("--cybsim-root", help="Physical root of the independent CybSim library checkout.")
    parser.add_argument("--runtime-provenance", help="Transient JSON object with exact local runtime/GUI provenance.")
    parser.add_argument(
        "--execution-phase",
        help=(
            "Explicit production-v1 execution/audit phase. Required by phase-aware "
            "manual, scientific, and book-native artifacts and by deferred scientific "
            "execution evidence."
        ),
    )
    parser.add_argument("--mat", help="Existing OpenModelica MAT result; build simulates when omitted.")
    parser.add_argument(
        "--plot-data",
        action="append",
        default=[],
        metavar="ARTIFACT_ID=CSV",
        help="Production build input: normalized display-unit CSV for one scientific artifact.",
    )
    parser.add_argument(
        "--artifact",
        action="append",
        default=[],
        metavar="ARTIFACT_ID",
        help=(
            "Production prepare/build only: update or rebuild the named artifact while "
            "preserving unselected capture-sheet or manifest records; may be repeated."
        ),
    )
    parser.add_argument("--work-dir", help="Transient live-simulation work directory.")
    parser.add_argument("--json-out", help="Transient machine-readable report path for the report command.")
    parser.add_argument("--markdown-out", help="Transient Markdown report path for the report command.")
    parser.add_argument(
        "--no-update-manifest",
        action="store_true",
        help="Verify without recording calculated states in the generated manifest.",
    )
    return parser


def _schema_of(path: Path) -> str | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BookFigureError(f"Could not inspect campaign schema {path}: {exc}") from exc
    if not isinstance(payload, Mapping):
        raise BookFigureError(f"Campaign JSON must be an object: {path}")
    value = payload.get("schema_version", payload.get("schema"))
    return str(value) if value is not None else None


def _production_plot_data(
    values: list[str], context: production.ProductionContext
) -> dict[str, production.NormalizedPlotData]:
    supplied: dict[str, Path] = {}
    for value in values:
        artifact_id, separator, csv_value = value.partition("=")
        if not separator or not artifact_id or not csv_value:
            raise BookFigureError("--plot-data must use ARTIFACT_ID=CSV")
        if artifact_id in supplied:
            raise BookFigureError(f"Duplicate --plot-data artifact: {artifact_id}")
        supplied[artifact_id] = Path(csv_value).expanduser().resolve(strict=False)
    result: dict[str, production.NormalizedPlotData] = {}
    by_id = {item["id"]: item for item in context.request["artifacts"]}
    for artifact_id, csv_path in supplied.items():
        artifact = by_id.get(artifact_id)
        if artifact is None or artifact["kind"] != "scientific_plot":
            raise BookFigureError(f"--plot-data does not name a scientific artifact: {artifact_id}")
        try:
            result[artifact_id] = production.read_normalized_csv(csv_path, artifact)
        except production.FigureRequestError as exc:
            raise BookFigureError(str(exc)) from exc
    return result


def _committed_capture_sheet(
    context: production.ProductionContext,
) -> dict[str, Any]:
    try:
        relative = context.capture_sheet_json_path.relative_to(
            context.simulation_root
        ).as_posix()
    except ValueError as exc:
        raise BookFigureError(
            "Capture sheet is not owned by the Simulation repository"
        ) from exc
    completed = subprocess.run(
        ["git", "-C", str(context.simulation_root), "show", f"HEAD:{relative}"],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or "git show failed"
        raise BookFigureError(
            f"Could not read committed capture-sheet baseline {relative}: {detail}"
        )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise BookFigureError(
            f"Committed capture-sheet baseline is not valid JSON: {relative}"
        ) from exc
    if not isinstance(payload, Mapping):
        raise BookFigureError(
            f"Committed capture-sheet baseline must be an object: {relative}"
        )
    return dict(payload)


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        pyx_root = find_repo_root()
        simulation_root = Path(args.simulation_root).expanduser().resolve(strict=False)
        campaign_path = _resolve_campaign(args.campaign, simulation_root=simulation_root)
        cybsim_root = resolve_cybsim_root(pyx_root, explicit=args.cybsim_root)
        runtime = _load_json_object(args.runtime_provenance)
        schema = _schema_of(campaign_path)
        if schema == production.REQUEST_SCHEMA_VERSION:
            try:
                production_context = production.create_production_context(
                    campaign_path,
                    pyx_root=pyx_root,
                    cybsim_root=cybsim_root,
                    simulation_root=simulation_root,
                )
                if args.artifact and args.command not in {"prepare", "build"}:
                    raise BookFigureError(
                        "--artifact is supported only for production-v1 prepare/build"
                    )
                if args.execution_phase and args.command == "prepare":
                    raise BookFigureError(
                        "--execution-phase is not applicable to production-v1 prepare"
                    )
                if args.command == "prepare":
                    sheet = production.prepare_capture_sheet(
                        production_context,
                        artifact_ids=args.artifact or None,
                        baseline_payload=(
                            _committed_capture_sheet(production_context)
                            if args.artifact
                            else None
                        ),
                    )
                    print(f"CAMPAIGN_ID={production_context.campaign_id}")
                    print(f"CAPTURE_SHEET_JSON={production_context.capture_sheet_json_path}")
                    print(f"CAPTURE_SHEET_MARKDOWN={production_context.capture_sheet_markdown_path}")
                    print(f"MANUAL_CAPTURE_COUNT={len(sheet['captures'])}")
                    return 0
                if args.command == "build":
                    summary = production.build_production_campaign(
                        production_context,
                        plot_data=_production_plot_data(args.plot_data, production_context),
                        runtime_provenance=runtime,
                        artifact_ids=args.artifact or None,
                        execution_phase=args.execution_phase,
                    )
                elif args.command == "audit":
                    summary = production.audit_production_campaign(
                        production_context,
                        current_runtime=runtime,
                        execution_phase=args.execution_phase,
                    )
                elif args.command == "verify":
                    summary = production.verify_production_campaign(
                        production_context,
                        current_runtime=runtime,
                        update_manifest=not args.no_update_manifest,
                        execution_phase=args.execution_phase,
                    )
                else:
                    default_json, default_markdown = _default_report_paths(
                        pyx_root, production_context.campaign_id
                    )
                    json_path = Path(args.json_out).expanduser().resolve(strict=False) if args.json_out else default_json
                    markdown_path = Path(args.markdown_out).expanduser().resolve(strict=False) if args.markdown_out else default_markdown
                    summary = production.write_production_report(
                        production_context,
                        json_path=json_path,
                        markdown_path=markdown_path,
                        current_runtime=runtime,
                        update_manifest=not args.no_update_manifest,
                        execution_phase=args.execution_phase,
                    )
                    print(f"JSON_REPORT={json_path}")
                    print(f"MARKDOWN_REPORT={markdown_path}")
                _emit(summary, manifest_path=production_context.manifest_path)
                return _status_code(
                    summary,
                    require_campaign_verdict=args.command in {"audit", "verify", "report"},
                )
            except production.FigureRequestError as exc:
                raise BookFigureError(str(exc)) from exc
        if args.command == "prepare":
            raise BookFigureError(
                "prepare requires a production request with schema_version "
                f"{production.REQUEST_SCHEMA_VERSION!r}; the pilot remains audit/build/verify/report compatible"
            )
        if args.artifact:
            raise BookFigureError(
                "--artifact is supported only for production-v1 prepare/build"
            )
        if args.execution_phase:
            raise BookFigureError(
                "--execution-phase is supported only for production-v1 campaigns"
            )
        context = create_context(
            campaign_path,
            pyx_root=pyx_root,
            cybsim_root=cybsim_root,
            simulation_root=simulation_root,
        )
        if args.command == "build":
            manifest = build_campaign(
                context,
                mat_path=args.mat,
                work_dir=args.work_dir,
                runtime_provenance=runtime,
            )
            summary = {
                "campaign_id": CAMPAIGN_ID,
                "states": manifest["states"],
                "advisories": manifest.get("advisories", []),
            }
        elif args.command == "audit":
            summary = audit_campaign(context, current_runtime=runtime)
        elif args.command == "verify":
            summary = verify_campaign(
                context,
                current_runtime=runtime,
                update_manifest=not args.no_update_manifest,
            )
        else:
            default_json, default_markdown = _default_report_paths(pyx_root, CAMPAIGN_ID)
            json_path = Path(args.json_out).expanduser().resolve(strict=False) if args.json_out else default_json
            markdown_path = Path(args.markdown_out).expanduser().resolve(strict=False) if args.markdown_out else default_markdown
            summary = write_report(
                context,
                json_path=json_path,
                markdown_path=markdown_path,
                current_runtime=runtime,
            )
            print(f"JSON_REPORT={json_path}")
            print(f"MARKDOWN_REPORT={markdown_path}")
        _emit(summary, manifest_path=context.manifest_path)
        return _status_code(summary)
    except BookFigureError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

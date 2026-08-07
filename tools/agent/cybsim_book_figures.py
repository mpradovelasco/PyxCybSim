from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any, Mapping

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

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
    if value != CAMPAIGN_ID:
        raise BookFigureError(
            f"Campaign must be a JSON path or the pilot identifier {CAMPAIGN_ID!r}: {value!r}"
        )
    candidates = (
        simulation_root / "cybsim" / "figures" / "campaigns" / f"{CAMPAIGN_ID}.json",
        simulation_root / "cybsim" / "source_audit" / f"{CAMPAIGN_ID}.json",
        simulation_root / "cybsim" / "latex" / "figures" / "campaigns" / f"{CAMPAIGN_ID}.json",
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
        "Campaign identifier was not found at a provisional pilot location; "
        "pass --campaign with the JSON path. Checked: "
        + ", ".join(str(path) for path in candidates)
    )


def _default_report_paths(pyx_root: Path) -> tuple[Path, Path]:
    run_dir = (
        pyx_root
        / "notes"
        / "agent-runs"
        / dt.date.today().isoformat()
        / CAMPAIGN_ID
    )
    return run_dir / f"{TOOL_NAME}_summary.json", run_dir / f"{TOOL_NAME}_report.md"


def _emit(summary: Mapping[str, Any], *, manifest_path: Path) -> None:
    states = summary.get("states", {})
    print(f"CAMPAIGN_ID={summary.get('campaign_id', CAMPAIGN_ID)}")
    print(f"MANIFEST={manifest_path}")
    print(f"FRESHNESS={states.get('freshness')}")
    print(f"VALIDATION={states.get('validation')}")
    print(f"REVIEW={states.get('review')}")
    advisories = summary.get("advisories", [])
    print(f"ADVISORY_COUNT={len(advisories) if isinstance(advisories, list) else 0}")


def _status_code(summary: Mapping[str, Any]) -> int:
    states = summary.get("states", {})
    return 0 if states.get("freshness") == "current" and states.get("validation") == "pass" else 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Provisional CybSim book reproducible-figure vertical-pilot tool. "
            "This interface is intentionally not frozen."
        )
    )
    parser.add_argument("command", choices=("audit", "build", "verify", "report"))
    parser.add_argument("--campaign", required=True, help="Campaign JSON path or exact pilot identifier.")
    parser.add_argument("--simulation-root", required=True, help="Physical root of the Simulation books Git checkout.")
    parser.add_argument("--cybsim-root", help="Physical root of the independent CybSim library checkout.")
    parser.add_argument("--runtime-provenance", help="Transient JSON object with exact local runtime/GUI provenance.")
    parser.add_argument("--mat", help="Existing OpenModelica MAT result; build simulates when omitted.")
    parser.add_argument("--work-dir", help="Transient live-simulation work directory.")
    parser.add_argument("--json-out", help="Transient machine-readable report path for the report command.")
    parser.add_argument("--markdown-out", help="Transient Markdown report path for the report command.")
    parser.add_argument(
        "--no-update-manifest",
        action="store_true",
        help="Verify without recording calculated states in the generated manifest.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        pyx_root = find_repo_root()
        simulation_root = Path(args.simulation_root).expanduser().resolve(strict=False)
        campaign_path = _resolve_campaign(args.campaign, simulation_root=simulation_root)
        cybsim_root = resolve_cybsim_root(pyx_root, explicit=args.cybsim_root)
        runtime = _load_json_object(args.runtime_provenance)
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
            default_json, default_markdown = _default_report_paths(pyx_root)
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

from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

ALLOWED_NOTE_DIRECTORIES = frozenset(
    {
        "agent-runs",
        "session-compress",
        "investigations",
        "local",
        "copilot-sessions",
        "dev-sessions",
    }
)
ALLOWED_STATUSES = frozenset({"operational", "investigation", "historical"})
REQUIRED_METADATA = ("status", "created", "review_by", "canonical_destination")
RAW_EXTENSIONS = frozenset(
    {
        ".log",
        ".json",
        ".csv",
        ".tsv",
        ".xlsx",
        ".xls",
        ".mat",
        ".exe",
        ".dll",
        ".o",
        ".obj",
        ".bin",
        ".ipynb",
        ".pdf",
        ".png",
        ".jpg",
        ".jpeg",
        ".svg",
        ".zip",
        ".7z",
    }
)
TRANSIENT_LINK_PREFIXES = (
    "notes/session-compress/",
    "notes/copilot-sessions/",
    "notes/dev-sessions/",
    "notes/investigations/",
    "notes/local/",
)
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]*\]\(<([^>]+)>|\[[^\]]*\]\(([^)\s]+)")


@dataclass(frozen=True, order=True)
class Finding:
    code: str
    path: str
    message: str


def _repo_relative(path: Path, repo_root: Path) -> str:
    return path.resolve(strict=False).relative_to(repo_root.resolve(strict=False)).as_posix()


def discover_versionable_notes(repo_root: Path) -> list[Path]:
    command = [
        "git",
        "ls-files",
        "--cached",
        "--others",
        "--exclude-standard",
        "--",
        "notes",
    ]
    result = subprocess.run(
        command,
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git ls-files failed")
    return [repo_root / line for line in result.stdout.splitlines() if line.strip()]


def _parse_front_matter(path: Path) -> dict[str, str] | None:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    try:
        closing = next(
            index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"
        )
    except StopIteration:
        return None
    metadata: dict[str, str] = {}
    for line in lines[1:closing]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip()
    return metadata


def _parse_date(value: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


def _check_note(
    path: Path,
    *,
    repo_root: Path,
    today: dt.date,
    max_review_days: int,
) -> list[Finding]:
    relative = _repo_relative(path, repo_root)
    pure = PurePosixPath(relative)
    findings: list[Finding] = []

    if path.suffix.lower() in RAW_EXTENSIONS:
        findings.append(
            Finding(
                "TRACKED_RAW_ARTIFACT", relative, "raw or generated evidence must remain ignored"
            )
        )

    if pure == PurePosixPath("notes/README.md"):
        return findings
    if len(pure.parts) < 3:
        findings.append(
            Finding(
                "DIRECT_NOTE_FILE", relative, "only notes/README.md may live directly under notes/"
            )
        )
    elif pure.parts[1] not in ALLOWED_NOTE_DIRECTORIES:
        findings.append(
            Finding(
                "UNKNOWN_NOTE_DIRECTORY", relative, f"unsupported notes directory: {pure.parts[1]}"
            )
        )

    if path.suffix.lower() != ".md":
        return findings
    metadata = _parse_front_matter(path)
    if metadata is None:
        findings.append(
            Finding(
                "MISSING_FRONT_MATTER", relative, "versioned Markdown note lacks lifecycle metadata"
            )
        )
        return findings
    for key in REQUIRED_METADATA:
        if key not in metadata:
            findings.append(Finding("MISSING_METADATA", relative, f"missing lifecycle key: {key}"))
    status = metadata.get("status")
    if status is not None and status not in ALLOWED_STATUSES:
        findings.append(
            Finding("INVALID_STATUS", relative, f"unsupported lifecycle status: {status}")
        )

    created = _parse_date(metadata.get("created", ""))
    review_by = _parse_date(metadata.get("review_by", ""))
    if created is None:
        findings.append(Finding("INVALID_CREATED_DATE", relative, "created must use YYYY-MM-DD"))
    if review_by is None:
        findings.append(Finding("INVALID_REVIEW_DATE", relative, "review_by must use YYYY-MM-DD"))
    if created is not None and review_by is not None:
        if review_by < created:
            findings.append(
                Finding("REVIEW_BEFORE_CREATED", relative, "review_by precedes created")
            )
        elif (review_by - created).days > max_review_days:
            findings.append(
                Finding(
                    "REVIEW_INTERVAL_TOO_LONG",
                    relative,
                    f"review interval exceeds {max_review_days} days",
                )
            )
        if review_by < today:
            findings.append(
                Finding("REVIEW_OVERDUE", relative, f"review was due {review_by.isoformat()}")
            )
    return findings


def _active_canonical_markdown(repo_root: Path) -> Iterable[Path]:
    doc_root = repo_root / "doc"
    if doc_root.is_dir():
        for path in doc_root.rglob("*.md"):
            relative = path.relative_to(doc_root)
            if not relative.parts or relative.parts[0] != "archive":
                yield path
    for path in (repo_root / ".github" / "copilot-instructions.md", repo_root / "README.md"):
        if path.is_file():
            yield path


def _check_transient_links(repo_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in _active_canonical_markdown(repo_root):
        text = path.read_text(encoding="utf-8")
        for match in MARKDOWN_LINK_RE.finditer(text):
            target = (match.group(1) or match.group(2) or "").replace("\\", "/")
            target = target.split("#", 1)[0]
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            if target.startswith("/"):
                normalized = target.lstrip("/")
            else:
                try:
                    normalized = (
                        (path.parent / target)
                        .resolve(strict=False)
                        .relative_to(repo_root.resolve(strict=False))
                        .as_posix()
                    )
                except ValueError:
                    continue
            if normalized.startswith(TRANSIENT_LINK_PREFIXES):
                findings.append(
                    Finding(
                        "CANONICAL_LINK_TO_TRANSIENT_NOTE",
                        _repo_relative(path, repo_root),
                        f"Markdown link targets {normalized}",
                    )
                )
    return findings


def check_repository(
    repo_root: Path,
    *,
    today: dt.date | None = None,
    max_review_days: int = 90,
    versionable_notes: Sequence[Path] | None = None,
) -> list[Finding]:
    repo_root = repo_root.resolve(strict=False)
    effective_today = today or dt.date.today()
    note_paths = (
        list(versionable_notes)
        if versionable_notes is not None
        else discover_versionable_notes(repo_root)
    )
    findings: list[Finding] = []
    for path in note_paths:
        findings.extend(
            _check_note(
                path, repo_root=repo_root, today=effective_today, max_review_days=max_review_days
            )
        )

    active_doc_basenames = {
        path.name.casefold(): _repo_relative(path, repo_root)
        for path in _active_canonical_markdown(repo_root)
    }
    for path in note_paths:
        if path.suffix.lower() != ".md" or path.name.casefold() == "readme.md":
            continue
        duplicate = active_doc_basenames.get(path.name.casefold())
        if duplicate:
            findings.append(
                Finding(
                    "DUPLICATE_CANONICAL_FILENAME",
                    _repo_relative(path, repo_root),
                    f"same Markdown filename as {duplicate}",
                )
            )
    findings.extend(_check_transient_links(repo_root))
    return sorted(set(findings))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check the notes/documentation lifecycle boundary."
    )
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--max-review-days", type=int, default=90)
    parser.add_argument("--today", type=dt.date.fromisoformat, default=None, metavar="YYYY-MM-DD")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.max_review_days < 1:
        print("ERROR: --max-review-days must be positive", file=sys.stderr)
        return 2
    try:
        findings = check_repository(
            args.repo_root,
            today=args.today,
            max_review_days=args.max_review_days,
        )
    except (OSError, RuntimeError, UnicodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if findings:
        for finding in findings:
            print(f"{finding.code}: {finding.path}: {finding.message}")
        print(f"FAIL: {len(findings)} notes lifecycle finding(s)")
        return 1
    print("PASS: notes lifecycle policy satisfied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

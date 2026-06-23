#!/usr/bin/env python
"""Scan Jupyter notebooks for constructs that are fragile on Windows/VS Code.

This helper is intentionally conservative. It reports notebook code cells that
use POSIX-only shell features or subprocess patterns that commonly fail in
Windows/VS Code/Conda agent runs, such as ``%%bash``, ``!sh``, heredocs, or
``subprocess.run(..., shell=True)``. It also reports common ``Path.cwd()`` root
assumptions that pass when executed from the repository root but fail when
VS Code runs a notebook with ``cwd`` set to the notebook directory.

Exit codes
----------
0
    No portability findings were detected.
1
    One or more portability findings were detected.
2
    A requested path could not be read or parsed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


@dataclass(frozen=True)
class Finding:
    path: Path
    cell_index: int  # 1-based over notebook cells
    source_line: int  # 1-based inside the cell source
    code: str
    message: str
    text: str


@dataclass(frozen=True)
class PatternRule:
    code: str
    regex: re.Pattern[str]
    message: str


RULES: tuple[PatternRule, ...] = (
    PatternRule(
        "NBP001",
        re.compile(r"^\s*%%\s*(bash|sh)\b", re.IGNORECASE),
        "POSIX shell cell magic is not portable on Windows; use Python or pwsh explicitly.",
    ),
    PatternRule(
        "NBP002",
        re.compile(r"^\s*%%\s*script\s+(bash|sh)\b", re.IGNORECASE),
        "POSIX %%script shell is not portable on Windows; use Python or pwsh explicitly.",
    ),
    PatternRule(
        "NBP003",
        re.compile(r"^\s*!\s*(?:/usr/bin/env\s+)?(?:/bin/)?(?:bash|sh)\b", re.IGNORECASE),
        "Notebook shell escape calls sh/bash; use Python subprocess or pwsh explicitly.",
    ),
    PatternRule(
        "NBP004",
        re.compile(r"\b(?:bash|sh)\s+-c\b", re.IGNORECASE),
        "Command invokes sh/bash -c; this fails on Windows unless a POSIX shell is installed.",
    ),
    PatternRule(
        "NBP005",
        re.compile(r"<<-?\s*['\"]?[A-Za-z_][A-Za-z0-9_]*['\"]?"),
        "Heredoc syntax is POSIX-shell-specific; use a temporary script file instead.",
    ),
    PatternRule(
        "NBP006",
        re.compile(r"\bsubprocess\.(?:run|call|check_call|check_output|Popen)\s*\([^\n#]*shell\s*=\s*True\b"),
        "subprocess with shell=True is shell-dependent; prefer subprocess.run([...], shell=False).",
    ),
    PatternRule(
        "NBP007",
        re.compile(r"\bos\.system\s*\([^\n#]*(?:bash|sh)\b", re.IGNORECASE),
        "os.system invokes sh/bash; prefer subprocess.run([...], shell=False) or pwsh explicitly.",
    ),
    PatternRule(
        "NBP008",
        re.compile(r"\bsubprocess\.(?:run|call|check_call|check_output|Popen)\s*\(\s*\[\s*['\"](?:bash|sh)['\"]", re.IGNORECASE),
        "subprocess invokes sh/bash directly; this fails on Windows unless a POSIX shell is installed.",
    ),
    PatternRule(
        "NBP009",
        re.compile(
            r"\bPath\.cwd\(\)\s*(?:\.resolve\(\)\s*)?/\s*['\"]"
            r"(?:core|data|datasets|doc|examples|experiments|notebooks|resources|scripts|tests|tools)"
            r"['\"]"
        ),
        "Path.cwd() is used as a repository root for a repo-relative path; resolve the repo root by walking upward to pyproject.toml.",
    ),
    PatternRule(
        "NBP010",
        re.compile(
            r"^\s*(?:base|base_dir|project_root|repo_root|root|workspace)\s*=\s*"
            r"Path\.cwd\(\)(?:\.resolve\(\))?\s*(?:#.*)?$"
        ),
        "Path.cwd() is assigned as a root; VS Code may run notebooks from the notebook directory. Resolve the repo root by walking upward to pyproject.toml.",
    ),
)


def _source_to_text(source: object) -> str:
    if isinstance(source, str):
        return source
    if isinstance(source, list):
        return "".join(str(part) for part in source)
    return str(source or "")


def _iter_notebooks(paths: Sequence[Path], *, include_checkpoints: bool) -> tuple[list[Path], list[str]]:
    notebooks: list[Path] = []
    errors: list[str] = []

    for raw_path in paths:
        path = raw_path.expanduser()
        if not path.exists():
            errors.append(f"{path}: path does not exist")
            continue

        if path.is_dir():
            for nb in sorted(path.rglob("*.ipynb")):
                if not include_checkpoints and ".ipynb_checkpoints" in nb.parts:
                    continue
                notebooks.append(nb)
            continue

        if path.suffix.lower() != ".ipynb":
            errors.append(f"{path}: expected a .ipynb file or a directory")
            continue
        if not include_checkpoints and ".ipynb_checkpoints" in path.parts:
            continue
        notebooks.append(path)

    # Preserve order while removing duplicates.
    seen: set[Path] = set()
    unique: list[Path] = []
    for nb in notebooks:
        resolved = nb.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique.append(nb)
    return unique, errors


def scan_notebook(path: Path) -> list[Finding]:
    try:
        with path.open("r", encoding="utf-8") as fh:
            nb = json.load(fh)
    except Exception as exc:
        raise RuntimeError(f"{path}: cannot read/parse notebook JSON: {exc}") from exc

    cells = nb.get("cells", [])
    if not isinstance(cells, list):
        raise RuntimeError(f"{path}: invalid notebook structure: 'cells' is not a list")

    findings: list[Finding] = []
    for cell_index, cell in enumerate(cells, start=1):
        if not isinstance(cell, dict) or cell.get("cell_type") != "code":
            continue
        source = _source_to_text(cell.get("source", ""))
        for source_line, line in enumerate(source.splitlines(), start=1):
            for rule in RULES:
                if rule.regex.search(line):
                    findings.append(
                        Finding(
                            path=path,
                            cell_index=cell_index,
                            source_line=source_line,
                            code=rule.code,
                            message=rule.message,
                            text=line.strip(),
                        )
                    )
    return findings


def _format_finding(finding: Finding) -> str:
    rel = finding.path.as_posix()
    return (
        f"{rel}:cell:{finding.cell_index}:line:{finding.source_line}: "
        f"{finding.code} {finding.message} [source: {finding.text!r}]"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Scan .ipynb files for Windows/VS Code portability hazards.",
    )
    parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="Notebook file(s) or directories to scan recursively.",
    )
    parser.add_argument(
        "--include-checkpoints",
        action="store_true",
        help="Include .ipynb_checkpoints directories when scanning directories.",
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Print only the final summary, not individual findings.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    notebooks, path_errors = _iter_notebooks(args.paths, include_checkpoints=args.include_checkpoints)

    if path_errors:
        for err in path_errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 2

    if not notebooks:
        print("No notebooks found.")
        return 0

    all_findings: list[Finding] = []
    parse_errors: list[str] = []
    for nb_path in notebooks:
        try:
            all_findings.extend(scan_notebook(nb_path))
        except RuntimeError as exc:
            parse_errors.append(str(exc))

    if parse_errors:
        for err in parse_errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 2

    if all_findings and not args.summary_only:
        for finding in all_findings:
            print(_format_finding(finding))

    print(
        f"Scanned {len(notebooks)} notebook(s); "
        f"found {len(all_findings)} portability finding(s)."
    )
    return 1 if all_findings else 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import AgentToolError, find_repo_root, print_kv, repo_relative, resolve_repo_path
else:  # pragma: no cover
    from ._common import AgentToolError, find_repo_root, print_kv, repo_relative, resolve_repo_path


@dataclass(frozen=True)
class CellSummary:
    index: int
    cell_type: str
    execution_count: int | None
    n_outputs: int
    has_error: bool
    output_bytes: int
    source_preview: str


def _output_size(output: Any) -> int:
    try:
        return len(json.dumps(output, ensure_ascii=False, default=str).encode("utf-8", errors="replace"))
    except Exception:
        return 0


def _preview(text: str, limit: int = 120) -> str:
    one_line = " ".join(text.split())
    return one_line if len(one_line) <= limit else one_line[: limit - 3] + "..."


def load_notebook(path: Path):
    import nbformat

    return nbformat.read(path, as_version=4)


def summarize_cells(nb) -> list[CellSummary]:
    rows: list[CellSummary] = []
    for idx, cell in enumerate(nb.cells, start=1):
        outputs = cell.get("outputs", []) if cell.get("cell_type") == "code" else []
        has_error = any(out.get("output_type") == "error" for out in outputs)
        out_bytes = sum(_output_size(out) for out in outputs)
        rows.append(
            CellSummary(
                index=idx,
                cell_type=cell.get("cell_type", "unknown"),
                execution_count=cell.get("execution_count"),
                n_outputs=len(outputs),
                has_error=has_error,
                output_bytes=out_bytes,
                source_preview=_preview(cell.get("source", "")),
            )
        )
    return rows


def collect_errors(nb) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    for idx, cell in enumerate(nb.cells, start=1):
        if cell.get("cell_type") != "code":
            continue
        for out in cell.get("outputs", []):
            if out.get("output_type") == "error":
                traceback = out.get("traceback") or []
                errors.append(
                    {
                        "cell": idx,
                        "execution_count": cell.get("execution_count"),
                        "ename": out.get("ename"),
                        "evalue": out.get("evalue"),
                        "traceback_tail": traceback[-10:] if isinstance(traceback, list) else traceback,
                        "source_preview": _preview(cell.get("source", ""), limit=200),
                    }
                )
    return errors


def collect_large_outputs(nb, threshold_bytes: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, cell in enumerate(nb.cells, start=1):
        if cell.get("cell_type") != "code":
            continue
        outputs = cell.get("outputs", [])
        total = sum(_output_size(out) for out in outputs)
        if total >= threshold_bytes:
            rows.append(
                {
                    "cell": idx,
                    "execution_count": cell.get("execution_count"),
                    "n_outputs": len(outputs),
                    "output_bytes": total,
                    "source_preview": _preview(cell.get("source", ""), limit=200),
                }
            )
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect a saved notebook without modifying it.")
    parser.add_argument("notebook")
    parser.add_argument("--errors", action="store_true", help="Print code-cell error outputs.")
    parser.add_argument("--large-outputs", action="store_true", help="Print cells with large output payloads.")
    parser.add_argument("--large-threshold-bytes", type=int, default=250_000)
    parser.add_argument("--cells", action="store_true", help="Print one summary row per cell.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    args = parser.parse_args(argv)

    try:
        repo_root = find_repo_root()
        nb_path = resolve_repo_path(args.notebook, repo_root=repo_root, must_exist=True)
        if nb_path.suffix.lower() != ".ipynb":
            raise AgentToolError(f"Expected .ipynb notebook, got: {nb_path}")
        nb = load_notebook(nb_path)
        cells = summarize_cells(nb)
        errors = collect_errors(nb)
        large = collect_large_outputs(nb, args.large_threshold_bytes)

        payload = {
            "repo_root": str(repo_root),
            "notebook": repo_relative(nb_path, repo_root),
            "n_cells": len(cells),
            "n_code_cells": sum(1 for c in cells if c.cell_type == "code"),
            "n_markdown_cells": sum(1 for c in cells if c.cell_type == "markdown"),
            "n_error_cells": len({e["cell"] for e in errors}),
            "n_error_outputs": len(errors),
            "n_large_output_cells": len(large),
            "total_output_bytes": sum(c.output_bytes for c in cells),
            "errors": errors if args.errors or args.json else [],
            "large_outputs": large if args.large_outputs or args.json else [],
            "cells": [asdict(c) for c in cells] if args.cells or args.json else [],
        }

        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print_kv("REPO_ROOT", repo_root)
            print_kv("NOTEBOOK", repo_relative(nb_path, repo_root))
            print_kv("N_CELLS", payload["n_cells"])
            print_kv("N_CODE_CELLS", payload["n_code_cells"])
            print_kv("N_MARKDOWN_CELLS", payload["n_markdown_cells"])
            print_kv("N_ERROR_CELLS", payload["n_error_cells"])
            print_kv("N_ERROR_OUTPUTS", payload["n_error_outputs"])
            print_kv("N_LARGE_OUTPUT_CELLS", payload["n_large_output_cells"])
            print_kv("TOTAL_OUTPUT_BYTES", payload["total_output_bytes"])
            if args.errors and errors:
                print("--- ERRORS ---")
                print(json.dumps(errors, indent=2, ensure_ascii=False))
            if args.large_outputs and large:
                print("--- LARGE OUTPUTS ---")
                print(json.dumps(large, indent=2, ensure_ascii=False))
            if args.cells:
                print("--- CELLS ---")
                for c in cells:
                    err = " ERROR" if c.has_error else ""
                    print(
                        f"{c.index:04d} {c.cell_type:8s} exec={c.execution_count!s:>4s} "
                        f"outputs={c.n_outputs:3d} bytes={c.output_bytes:8d}{err} :: {c.source_preview}"
                    )
        return 1 if errors else 0
    except AgentToolError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

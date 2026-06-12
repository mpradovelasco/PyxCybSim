"""Generate an editable tutorial notebook scaffold from an experiment runner.

The input is a Python runner generated from a `.experimentspec` file. This
script writes a starter `.ipynb` that loads the runner and provides cells for
executing and inspecting the result. Generation does not import or execute the
runner, run simulations, validate specifications, or execute the notebook.

Normal workflow
---------------
    python scripts/experimentspec_py_to_notebook.py experiments/tutorial/example.py

Useful options
--------------
    --output PATH
    --overwrite
    --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any


class ExperimentSpecNotebookError(RuntimeError):
    """Raised for classified user-facing notebook generation failures."""


def generate_notebook_document(runner_path: Path, *, output_path: Path) -> dict[str, Any]:
    """Return a deterministic notebook document for ``runner_path``.

    The runner is not imported or executed. Paths embedded in the notebook are
    relative to the notebook location when possible.
    """

    runner_path = runner_path.resolve()
    output_path = output_path.resolve()
    runner_ref = _relative_runner_reference(runner_path, output_path)
    runner_literal = _path_literal(runner_ref)
    runner_display = runner_ref.as_posix()
    spec_display = runner_ref.with_suffix(".experimentspec").as_posix()
    title = _readable_title(runner_path.stem)
    has_didactic_lowering = _runner_has_didactic_lowering_helpers(runner_path)

    cells = [
        _markdown_cell(f"# {title}\n\nTutorial notebook generated from `{runner_display}`.\n"),
        _markdown_cell(
            "This notebook runs a declarative PyxCybSim `.experimentspec` "
            "experiment and inspects the resulting outcomes, datasets, "
            "artifacts, metrics, and summaries when available.\n\n"
            f"The inferred colocated specification is `{spec_display}`.\n"
        ),
        _code_cell(
            """\
from pathlib import Path
import importlib.util


def load_runner(path: Path):
    path = path.resolve()
    spec = importlib.util.spec_from_file_location(f"{path.stem}_runner", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load runner module from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def section_summary(value):
    if value is None:
        return "absent"
    if isinstance(value, dict):
        if not value:
            return "empty"
        return f"{len(value)} item(s): {', '.join(str(key) for key in value.keys())}"
    try:
        count = len(value)
    except TypeError:
        return "available"
    if count == 0:
        return "empty"
    return f"{count} item(s)"


def iter_named_items(value):
    if not value:
        return ()
    if isinstance(value, dict):
        return value.items()
    return (
        (getattr(item, "name", f"item_{index}"), item)
        for index, item in enumerate(value, start=1)
    )


def artifact_tables(artifact):
    tables = getattr(artifact, "tables", None)
    if tables:
        return tables
    table = getattr(artifact, "table", None)
    if table is not None:
        return {"table": table}
    return {}


def show_table(table, rows: int = 5):
    if hasattr(table, "head"):
        display(table.head(rows))
    else:
        display(table)
"""
        ),
        _code_cell(
            f"""\
RUNNER_PATH = Path({runner_literal})
SPEC_PATH = RUNNER_PATH.with_suffix(".experimentspec")

runner = load_runner(RUNNER_PATH)

print(f"Runner: {{RUNNER_PATH}}")
print(f"Spec: {{SPEC_PATH}}")
"""
        ),
    ]

    if has_didactic_lowering:
        cells.extend(_didactic_lowering_cells())

    cells.extend(
        [
            _code_cell(
                """\
result = runner.run()
"""
            ),
            _code_cell(
                """\
for section in (
    "outcomes",
    "datasets",
    "dataset_artifacts",
    "metric_artifacts",
    "summary_artifacts",
):
    print(f"{section}: {section_summary(getattr(result, section, None))}")
"""
            ),
            _code_cell(
                """\
datasets = getattr(result, "datasets", None)

if datasets:
    for name, table in datasets.items():
        print(f"Dataset: {name}")
        show_table(table)
else:
    print("No datasets available.")
"""
            ),
            _code_cell(
                """\
dataset_artifacts = getattr(result, "dataset_artifacts", None)

if dataset_artifacts:
    for name, artifact in iter_named_items(dataset_artifacts):
        print(f"Dataset artifact: {name}")
        print(f"  kind: {getattr(artifact, 'kind', '<unknown>')}")
        tables = artifact_tables(artifact)
        if tables:
            print(f"  tables: {', '.join(str(key) for key in tables.keys())}")
            for table_name, table in tables.items():
                print(f"  table: {table_name}")
                show_table(table)
else:
    print("No dataset artifacts available.")
"""
            ),
            _code_cell(
                """\
metric_artifacts = getattr(result, "metric_artifacts", None)

if metric_artifacts:
    for name, artifact in iter_named_items(metric_artifacts):
        print(f"Metric artifact: {name}")
        tables = artifact_tables(artifact)
        records = getattr(artifact, "records", None)
        if tables:
            print(f"  tables: {', '.join(str(key) for key in tables.keys())}")
            for table_name, table in tables.items():
                print(f"  table: {table_name}")
                show_table(table)
        elif records:
            display(records)
        else:
            display(artifact)
else:
    print("No metric artifacts available.")
"""
            ),
            _code_cell(
                """\
summary_artifacts = getattr(result, "summary_artifacts", None)

if summary_artifacts:
    for name, artifact in iter_named_items(summary_artifacts):
        print(f"Summary artifact: {name}")
        table = getattr(artifact, "table", None)
        if table is not None:
            show_table(table)
        else:
            display(artifact)
else:
    print("No summary artifacts available.")
"""
            ),
            _markdown_cell(
                "This notebook was generated as a starting point. The "
                "`.experimentspec` remains the declarative source of truth, and "
                "the generated `.py` runner is the reproducible execution "
                "wrapper. Execution is triggered only in the main runner cell. "
                "Extend this notebook with additional analyses, plots, scenarios, "
                "or experiments derived from the first one.\n"
            ),
        ]
    )

    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "pygments_lexer": "ipython3",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def write_notebook_from_runner(
    runner_path: Path,
    *,
    output_path: Path | None = None,
    overwrite: bool = False,
    dry_run: bool = False,
) -> Path:
    """Generate a tutorial notebook next to ``runner_path`` or at ``output_path``."""

    runner_path = _validate_runner_path(runner_path)
    notebook_path = _notebook_path_for(runner_path, output_path=output_path)
    document = generate_notebook_document(runner_path, output_path=notebook_path)

    if dry_run:
        return notebook_path

    if notebook_path.exists() and not overwrite:
        raise ExperimentSpecNotebookError(
            f"Output notebook already exists: {notebook_path}. Use --overwrite to replace it."
        )
    notebook_path.parent.mkdir(parents=True, exist_ok=True)
    notebook_path.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return notebook_path


def main(argv: Sequence[str] | None = None) -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(
        description=(
            "Generate an editable tutorial .ipynb scaffold from a generated "
            ".experimentspec Python runner. Generation does not import or run "
            "the runner."
        )
    )
    parser.add_argument("runner_path", type=Path, help="Path to the generated .py runner.")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional explicit .ipynb output path.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing notebook.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the output path and notebook outline without writing files.",
    )
    args = parser.parse_args(argv)

    try:
        runner_path = _validate_runner_path(args.runner_path)
        notebook_path = _notebook_path_for(runner_path, output_path=args.output)
        document = generate_notebook_document(runner_path, output_path=notebook_path)
        if args.dry_run:
            print(f"Would generate tutorial notebook: {notebook_path}")
            print("Notebook outline:")
            for index, cell in enumerate(document["cells"], start=1):
                first_line = str(cell["source"]).splitlines()[0]
                print(f"{index}. {cell['cell_type']}: {first_line}")
            return 0
        written_path = write_notebook_from_runner(
            runner_path,
            output_path=args.output,
            overwrite=args.overwrite,
        )
    except ExperimentSpecNotebookError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"Generated tutorial notebook: {written_path}")
    return 0


def _validate_runner_path(runner_path: Path) -> Path:
    if runner_path.suffix.lower() != ".py":
        raise ExperimentSpecNotebookError(f"Input must be a .py runner file: {runner_path}")
    if not runner_path.exists():
        raise ExperimentSpecNotebookError(f"Experiment runner file not found: {runner_path}")
    if not runner_path.is_file():
        raise ExperimentSpecNotebookError(f"Experiment runner path is not a file: {runner_path}")
    return runner_path


def _notebook_path_for(runner_path: Path, *, output_path: Path | None) -> Path:
    notebook_path = runner_path.with_suffix(".ipynb") if output_path is None else output_path
    if notebook_path.suffix.lower() != ".ipynb":
        raise ExperimentSpecNotebookError(f"Output must be a .ipynb file: {notebook_path}")
    return notebook_path


def _markdown_cell(source: str) -> dict[str, Any]:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": source,
    }


def _code_cell(source: str) -> dict[str, Any]:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source,
    }


def _didactic_lowering_cells() -> list[dict[str, Any]]:
    return [
        _markdown_cell(
            "## Pre-execution lowering\n\n"
            "The `.experimentspec` file is the declarative source of truth. "
            "Before simulation, PyxCybSim parses the source, validates it, "
            "resolves the model binding, and lowers the declaration into "
            "executable descriptors. This stage does not run the solver.\n"
        ),
        _code_cell(
            """\
spec, lowered = runner.prepare()
runner.print_lowering_summary(lowered)
"""
        ),
        _markdown_cell(
            "## Materialized cases\n\n"
            "Case materialization expands the declared study structure into "
            "concrete execution cases without running the simulation. This is "
            "useful for inspecting arms, grids, metadata, and dose-event "
            "mappings before execution.\n"
        ),
        _code_cell(
            """\
cases = runner.materialize_cases_preview(lowered, limit=5)
"""
        ),
    ]


def _runner_has_didactic_lowering_helpers(runner_path: Path) -> bool:
    source = runner_path.read_text(encoding="utf-8")
    return all(
        re.search(rf"(?m)^\s*def\s+{name}\s*\(", source) is not None
        for name in (
            "prepare",
            "print_lowering_summary",
            "materialize_cases_preview",
        )
    )


def _readable_title(stem: str) -> str:
    words = stem.replace("-", "_").split("_")
    return " ".join(word.capitalize() for word in words if word) or "Experiment"


def _relative_runner_reference(runner_path: Path, output_path: Path) -> Path:
    output_dir = output_path.resolve().parent
    try:
        return Path(*Path(_relpath(runner_path.resolve(), output_dir)).parts)
    except ValueError:
        return runner_path.resolve()


def _relpath(path: Path, start: Path) -> str:
    try:
        return str(path.relative_to(start))
    except ValueError:
        if path.drive and start.drive and path.drive.lower() != start.drive.lower():
            raise
        return os.path.relpath(path, start)


def _path_literal(path: Path) -> str:
    if path.is_absolute():
        return json.dumps(str(path))
    return json.dumps(path.as_posix())


if __name__ == "__main__":
    raise SystemExit(main())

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
    --mode internal|external-real
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal


NotebookMode = Literal["internal", "external-real"]


class ExperimentSpecNotebookError(RuntimeError):
    """Raised for classified user-facing notebook generation failures."""


def generate_notebook_document(
    runner_path: Path,
    *,
    output_path: Path,
    mode: NotebookMode = "internal",
) -> dict[str, Any]:
    """Return a deterministic notebook document for ``runner_path``.

    The runner is not imported or executed. Paths embedded in the notebook are
    relative to the notebook location when possible.
    """

    mode = _coerce_mode(mode)
    runner_path = runner_path.resolve()
    output_path = output_path.resolve()
    runner_ref = _relative_runner_reference(runner_path, output_path)
    runner_literal = _path_literal(runner_ref)
    runner_display = runner_ref.as_posix()
    spec_display = runner_ref.with_suffix(".experimentspec").as_posix()
    title = _readable_title(runner_path.stem)

    if mode == "external-real":
        return _notebook_document(
            _external_real_notebook_cells(
                runner_path=runner_path,
                runner_ref=runner_ref,
                runner_display=runner_display,
                title=title,
            )
        )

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

    return _notebook_document(cells)


def _notebook_document(cells: list[dict[str, Any]]) -> dict[str, Any]:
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


def _external_real_notebook_cells(
    *,
    runner_path: Path,
    runner_ref: Path,
    runner_display: str,
    title: str,
) -> list[dict[str, Any]]:
    runner_candidates = _runner_candidate_literals(runner_path, runner_ref)
    return [
        _markdown_cell(f"# {title}\n\nExternal real-runtime tutorial notebook generated from `{runner_display}`.\n"),
        _markdown_cell(
            "This notebook loads a user-owned external real-runtime driver and "
            "runs `runner.run_report()` when executed. The report keeps "
            "pass/skip/fail status inspectable, so an unavailable optional "
            "OpenModelica or FMU runtime is shown as tutorial state rather than "
            "a notebook-generation failure.\n\n"
            "The `.experimentspec` remains the declarative source of truth, the "
            "generated scaffold remains regenerable, and this real driver is "
            "the user-owned runtime-policy layer.\n"
        ),
        _code_cell(
            """\
from collections.abc import Mapping
from pathlib import Path
import importlib.util


def find_repo_root(start: Path | None = None):
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    return None


def resolve_existing_path(*candidates: Path) -> Path:
    repo_root = find_repo_root()
    bases = [Path.cwd().resolve()]
    if repo_root is not None:
        bases.append(repo_root)
    checked = []
    for candidate in candidates:
        candidate = Path(candidate)
        if candidate.is_absolute():
            checked.append(candidate)
            if candidate.is_file():
                return candidate.resolve()
            continue
        for base in bases:
            resolved = (base / candidate).resolve()
            checked.append(resolved)
            if resolved.is_file():
                return resolved
    checked_text = ", ".join(str(path) for path in checked)
    raise FileNotFoundError(f"Could not locate runner. Checked: {checked_text}")


def load_runner(path: Path):
    path = path.resolve()
    spec = importlib.util.spec_from_file_location(f"{path.stem}_external_real_driver", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load runner module from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def section_summary(value):
    if value is None:
        return "absent"
    if isinstance(value, Mapping):
        if not value:
            return "empty"
        return f"{len(value)} item(s): {', '.join(str(key) for key in value)}"
    try:
        count = len(value)
    except TypeError:
        return "available"
    if count == 0:
        return "empty"
    return f"{count} item(s)"


def as_mapping(value):
    return value if isinstance(value, Mapping) else {}


def preview_sequence(value, *, limit: int = 5):
    if value is None:
        return "absent"
    if isinstance(value, str):
        return value
    try:
        items = list(value)
    except TypeError:
        return str(value)
    shown = ", ".join(str(item) for item in items[:limit])
    if len(items) > limit:
        shown = f"{shown}, ... (+{len(items) - limit})"
    return shown or "empty"


def show_table(table, rows: int = 5):
    if hasattr(table, "head"):
        display(table.head(rows))
    else:
        display(table)


def artifact_tables(artifact):
    tables = getattr(artifact, "tables", None)
    if tables:
        return tables
    table = getattr(artifact, "table", None)
    if table is not None:
        return {"table": table}
    return {}


def print_mapping(title: str, value) -> None:
    mapping = as_mapping(value)
    print(title)
    if not mapping:
        print("- empty")
        return
    for key, item in mapping.items():
        print(f"- {key}: {item}")
"""
        ),
        _code_cell(
            f"""\
RUNNER_PATH_CANDIDATES = {runner_candidates}
RUNNER_PATH = resolve_existing_path(*RUNNER_PATH_CANDIDATES)

runner = load_runner(RUNNER_PATH)

print(f"Runner: {{RUNNER_PATH}}")
print(f"Driver exposes run_report: {{hasattr(runner, 'run_report')}}")
"""
        ),
        _code_cell(
            """\
if not hasattr(runner, "run_report"):
    raise AttributeError("external-real notebook mode requires a driver with run_report().")

report = runner.run_report()
"""
        ),
        _code_cell(
            """\
status = getattr(report, "status", "unknown")
reason = getattr(report, "reason", None)
evidence = dict(getattr(report, "evidence", {}) or {})

print(f"REPORT_STATUS={status}")
if reason:
    print(f"REASON={reason}")
print_mapping("Report evidence", evidence)
"""
        ),
        _code_cell(
            """\
result = getattr(report, "result", None)

if result is None:
    print("No external run result object is available for this report.")
else:
    for section in ("outcome", "dataset_artifact", "export_artifacts", "diagnostics", "provenance"):
        print(f"{section}: {section_summary(getattr(result, section, None))}")
"""
        ),
        _code_cell(
            """\
outcome = getattr(result, "outcome", None) if result is not None else None

if outcome is None:
    print("No external outcome available.")
else:
    times = getattr(outcome, "t", None)
    values = as_mapping(getattr(outcome, "values", {}) or {})
    print(f"backend_name: {getattr(outcome, 'backend_name', None)}")
    print(f"success: {getattr(outcome, 'success', None)}")
    print(f"times: {section_summary(times)}")
    if times is not None:
        print(f"time preview: {preview_sequence(times)}")
    print(f"values: {section_summary(values)}")
    for name, series in values.items():
        print(f"- {name}: {preview_sequence(series)}")
"""
        ),
        _code_cell(
            """\
dataset_artifact = getattr(result, "dataset_artifact", None) if result is not None else None

if dataset_artifact is None:
    print("No dataset artifact available.")
else:
    print(f"dataset kind: {getattr(dataset_artifact, 'kind', '<unknown>')}")
    long_dataframe = getattr(dataset_artifact, "long_dataframe", None)
    if long_dataframe is not None:
        print("long_dataframe")
        show_table(long_dataframe)
    tables = artifact_tables(dataset_artifact)
    for table_name, table in tables.items():
        print(f"table: {table_name}")
        show_table(table)
"""
        ),
        _code_cell(
            """\
export_artifacts = as_mapping(getattr(result, "export_artifacts", {}) if result is not None else {})

if not export_artifacts:
    print("No export artifacts available.")
else:
    for export_name, artifact in export_artifacts.items():
        print(f"Export artifact: {export_name}")
        tables = artifact_tables(artifact)
        if tables:
            for table_name, table in tables.items():
                print(f"table: {table_name}")
                show_table(table)
        else:
            display(artifact)
"""
        ),
        _code_cell(
            """\
diagnostics = tuple(getattr(result, "diagnostics", ()) or ()) if result is not None else ()

if not diagnostics:
    print("No diagnostics reported.")
else:
    for index, diagnostic in enumerate(diagnostics, start=1):
        print(f"Diagnostic {index}")
        for name in ("severity", "stage", "source", "message"):
            print(f"- {name}: {getattr(diagnostic, name, None)}")
"""
        ),
        _code_cell(
            """\
result_provenance = as_mapping(getattr(result, "provenance", {}) if result is not None else {})
outcome_provenance = as_mapping(getattr(outcome, "provenance", {}) if outcome is not None else {})

print_mapping("Result provenance", result_provenance)
print_mapping("Outcome provenance", outcome_provenance)

for label, keys in (
    ("Result file", ("RESULT_FILE", "result_file")),
    ("Working directory", ("WORKING_DIRECTORY", "working_directory")),
):
    for source in (evidence, outcome_provenance, result_provenance):
        for key in keys:
            if key in source and source[key] is not None:
                print(f"{label}: {source[key]}")
                break
"""
        ),
        _markdown_cell(
            "This notebook is generated as an editable inspection surface for a "
            "user-owned real-runtime driver. Regenerate the `.experimentspec` "
            "scaffold from the source declaration, regenerate this notebook from "
            "the driver when the driver shape changes, and keep any local plots "
            "or runtime-specific interpretation in the notebook or driver layer.\n"
        ),
    ]


def write_notebook_from_runner(
    runner_path: Path,
    *,
    output_path: Path | None = None,
    overwrite: bool = False,
    dry_run: bool = False,
    mode: NotebookMode = "internal",
) -> Path:
    """Generate a tutorial notebook next to ``runner_path`` or at ``output_path``."""

    runner_path = _validate_runner_path(runner_path)
    mode = _coerce_mode(mode)
    notebook_path = _notebook_path_for(runner_path, output_path=output_path)
    document = generate_notebook_document(runner_path, output_path=notebook_path, mode=mode)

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
    parser.add_argument(
        "--mode",
        choices=("internal", "external-real"),
        default="internal",
        help="Notebook generation mode. Defaults to existing internal runner behavior.",
    )
    args = parser.parse_args(argv)

    try:
        runner_path = _validate_runner_path(args.runner_path)
        notebook_path = _notebook_path_for(runner_path, output_path=args.output)
        document = generate_notebook_document(
            runner_path,
            output_path=notebook_path,
            mode=args.mode,
        )
        if args.dry_run:
            print(f"Would generate tutorial notebook: {notebook_path}")
            print(f"Notebook mode: {args.mode}")
            print("Notebook outline:")
            for index, cell in enumerate(document["cells"], start=1):
                first_line = str(cell["source"]).splitlines()[0]
                print(f"{index}. {cell['cell_type']}: {first_line}")
            return 0
        written_path = write_notebook_from_runner(
            runner_path,
            output_path=args.output,
            overwrite=args.overwrite,
            mode=args.mode,
        )
    except ExperimentSpecNotebookError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"Generated tutorial notebook: {written_path}")
    return 0


def _coerce_mode(mode: str) -> NotebookMode:
    if mode not in {"internal", "external-real"}:
        raise ExperimentSpecNotebookError(
            f"Unsupported notebook mode {mode!r}; expected internal or external-real."
        )
    return mode  # type: ignore[return-value]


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


def _runner_candidate_literals(runner_path: Path, runner_ref: Path) -> str:
    candidates = [runner_ref]
    repo_ref = _repo_relative_reference(runner_path)
    if repo_ref is not None:
        candidates.append(repo_ref)

    unique: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = candidate.as_posix() if not candidate.is_absolute() else str(candidate)
        if key in seen:
            continue
        seen.add(key)
        unique.append(candidate)

    inner = ",\n    ".join(f"Path({_path_literal(candidate)})" for candidate in unique)
    return "(\n    " + inner + ",\n)"


def _repo_relative_reference(path: Path) -> Path | None:
    repo_root = _find_repo_root(path)
    if repo_root is None:
        return None
    try:
        return Path(*path.resolve().relative_to(repo_root).parts)
    except ValueError:
        return None


def _find_repo_root(path: Path) -> Path | None:
    current = path.resolve().parent
    for candidate in (current, *current.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    return None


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

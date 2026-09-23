"""Generate an editable tutorial notebook scaffold from an experiment runner.

The input is a Python runner generated from a `.experimentspec` file. This
script writes a starter `.ipynb` that loads the runner and provides cells for
executing and inspecting the result. Generation does not import or execute the
runner, run simulations, validate specifications, or execute the notebook.

This script is a thin CLI over
``core.scenarios.experiment_specs.scaffolds.notebook``, the single
implementation shared with the Workbench.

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
import sys
from collections.abc import Sequence
from pathlib import Path


def _ensure_project_on_syspath() -> None:
    root = str(Path(__file__).resolve().parents[1])
    if root not in sys.path:
        sys.path.insert(0, root)


# Before follow-up #3 this CLI imported nothing from `core`, so
# `python scripts/experimentspec_py_to_notebook.py` ran from a checkout without an
# editable install. It now uses the shipped implementation; the checkout root
# must be importable first to keep that route working, as in modelspec_generate.
_ensure_project_on_syspath()

from core.scenarios.experiment_specs.scaffolds.notebook import (  # noqa: E402 - after sys.path setup
    ExperimentSpecNotebookError,
    NotebookMode,
    generate_notebook_document,
    notebook_output_path,
    validate_runner_path,
    write_notebook_from_runner,
)

__all__ = [
    "ExperimentSpecNotebookError",
    "NotebookMode",
    "generate_notebook_document",
    "main",
    "write_notebook_from_runner",
]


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
        runner_path = validate_runner_path(args.runner_path)
        notebook_path = notebook_output_path(runner_path, output_path=args.output)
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


if __name__ == "__main__":
    raise SystemExit(main())

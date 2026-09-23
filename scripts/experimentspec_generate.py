"""Generate a Python runner for a declarative `.experimentspec` file.

For internal VERSION 1.0 specs, the generated file is a thin reproducible
wrapper around ``run_experiment_spec_file(...)``. For external VERSION 1.1 specs
with ``EXTERNAL_*`` blocks, the generated file uses the explicit external
execution path and refuses to run until backend runners and required dose tables
are supplied by the caller.

This script is a thin CLI over
``core.scenarios.experiment_specs.scaffolds.runner``, the single implementation
shared with the Workbench.

Normal workflow
---------------
    python scripts/experimentspec_generate.py experiments/tutorial/example.experimentspec

Useful options
--------------
    --output-dir PATH
    --overwrite
    --dry-run
    --include-lowering
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from core.scenarios.experiment_specs.scaffolds.runner import (
    ExperimentSpecGeneratorError,
    ExperimentSpecToolingKind,
    classify_experiment_spec,
    generate_experiment_runner_source,
    runner_output_path,
    validate_experiment_spec_path,
    write_experiment_runner,
)

__all__ = [
    "ExperimentSpecGeneratorError",
    "ExperimentSpecToolingKind",
    "classify_experiment_spec",
    "generate_experiment_runner_source",
    "main",
    "write_experiment_runner",
]


def main(argv: Sequence[str] | None = None) -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(
        description=(
            "Generate a thin Python runner for a PyxCybSim .experimentspec file. "
            "Generation does not validate, run, or export the experiment."
        )
    )
    parser.add_argument(
        "spec_path",
        type=Path,
        help="Path to the source .experimentspec file.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional directory for the generated .py runner.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing generated .py runner.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the output path and generated source without writing files.",
    )
    parser.add_argument(
        "--include-lowering",
        action="store_true",
        help=(
            "Generate a didactic runner exposing parse/validate/bind/lower and "
            "case materialization preview helpers before execution."
        ),
    )
    args = parser.parse_args(argv)

    try:
        spec_path = validate_experiment_spec_path(args.spec_path)
        output_path = runner_output_path(spec_path, output_dir=args.output_dir)
        source = generate_experiment_runner_source(
            spec_path,
            output_path=output_path,
            include_lowering=args.include_lowering,
        )
        if args.dry_run:
            print(f"Would generate experiment runner: {output_path}")
            print(source, end="")
            return 0
        written_path = write_experiment_runner(
            spec_path,
            output_dir=args.output_dir,
            overwrite=args.overwrite,
            include_lowering=args.include_lowering,
        )
    except ExperimentSpecGeneratorError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"Generated experiment runner: {written_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

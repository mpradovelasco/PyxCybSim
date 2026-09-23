"""Generate a user-owned real-runtime driver for an external `.experimentspec`.

The generated driver is intentionally small. It imports the colocated generated
external scaffold and delegates real-runtime execution to
``core.models_mo.external_real_driver``. Generation parses only enough of the
source declaration to confirm it is external and to classify the declared
backend; it does not import scaffolds, lower, validate, execute, or export.

This script is a thin CLI over
``core.scenarios.experiment_specs.scaffolds.real_driver``, the single
implementation shared with the Workbench.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from core.scenarios.experiment_specs.scaffolds.real_driver import (
    SUPPORTED_BACKENDS,
    RealDriverBackend,
    RealDriverBackendRequest,
    RealDriverGeneratorError,
    classify_external_backend,
    generate_real_driver_source,
    infer_scaffold_module_name,
    real_driver_output_path,
    validate_real_driver_spec_path,
    write_real_driver,
)

__all__ = [
    "SUPPORTED_BACKENDS",
    "RealDriverBackend",
    "RealDriverBackendRequest",
    "RealDriverGeneratorError",
    "classify_external_backend",
    "generate_real_driver_source",
    "infer_scaffold_module_name",
    "main",
    "write_real_driver",
]


def main(argv: Sequence[str] | None = None) -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(
        description=(
            "Generate a user-owned real-runtime driver for an external "
            ".experimentspec. Generation does not import scaffolds or run "
            "OpenModelica/FMU backends."
        )
    )
    parser.add_argument("spec_path", type=Path, help="Path to the external .experimentspec file.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the output path and generated source without writing files.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing real-runtime driver.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Explicit output .py path for the generated driver.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional directory for the generated driver.",
    )
    parser.add_argument(
        "--driver-name",
        default=None,
        help="Optional driver filename. Defaults to <spec-stem>_real_demo.py.",
    )
    parser.add_argument(
        "--backend",
        choices=("auto", "openmodelica", "fmu"),
        default="auto",
        help="Expected external backend. Use auto to trust the declaration.",
    )
    parser.add_argument(
        "--build-dataset",
        choices=("true", "false"),
        default="true",
        help="Whether the generated driver should build the default external dataset.",
    )
    parser.add_argument(
        "--build-exports",
        choices=("true", "false"),
        default="false",
        help="Whether the generated driver should build external export artifacts.",
    )
    args = parser.parse_args(argv)

    try:
        spec_path = validate_real_driver_spec_path(args.spec_path)
        output_path = real_driver_output_path(
            spec_path,
            output_path=args.output,
            output_dir=args.output_dir,
            driver_name=args.driver_name,
        )
        source = generate_real_driver_source(
            spec_path,
            output_path=output_path,
            backend=args.backend,
            build_dataset=_parse_bool(args.build_dataset),
            build_exports=_parse_bool(args.build_exports),
        )
        if args.dry_run:
            print(f"Would generate real-runtime driver: {output_path}")
            print(source, end="")
            return 0
        written_path = write_real_driver(
            spec_path,
            output_path=args.output,
            output_dir=args.output_dir,
            driver_name=args.driver_name,
            backend=args.backend,
            build_dataset=_parse_bool(args.build_dataset),
            build_exports=_parse_bool(args.build_exports),
            overwrite=args.overwrite,
        )
    except RealDriverGeneratorError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"Generated real-runtime driver: {written_path}")
    return 0


def _parse_bool(value: str) -> bool:
    if value == "true":
        return True
    if value == "false":
        return False
    raise RealDriverGeneratorError(f"Boolean options must be true or false, got {value!r}.")


if __name__ == "__main__":
    raise SystemExit(main())

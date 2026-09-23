"""User-facing CLI for generating Python model modules from .modelspec files.

This script is the stable command-line entry point for the declarative model
specification layer. It is a thin adapter over
``core.models_py.specs.generation``, the single implementation shared with the
Workbench: this file only parses options and prints concise diagnostics.

Normal workflow
---------------
    python scripts/modelspec_generate.py models/models_py/two_comp_depot.modelspec

The generated module is written beside the .modelspec unless --output-dir is
given; its name is derived from the MODEL field.

Useful options
--------------
    --overwrite true|false
    --output-dir PATH
    --dry-run true|false
    --show-traceback true|false

The dry run performs parse, validation, lowering, and code generation in memory,
but does not write the generated Python module.
"""

from __future__ import annotations

import argparse
import sys
import traceback
from pathlib import Path

_TRUE_VALUES = {"1", "true", "yes", "y", "on"}
_FALSE_VALUES = {"0", "false", "no", "n", "off", ""}


def _project_root() -> Path:
    """Return the repository root inferred from this script location."""

    return Path(__file__).resolve().parents[1]


def _ensure_project_on_syspath() -> None:
    root = _project_root()
    root_s = str(root)
    if root_s not in sys.path:
        sys.path.insert(0, root_s)


# Keeps `python scripts/modelspec_generate.py` working from a checkout without an
# editable install; `core` must be importable before the imports below.
_ensure_project_on_syspath()

from core.models_py.specs.generation import (  # noqa: E402 - import after sys.path setup
    ModelSpecGenerationError,
    ParsedModelInfo,
    generate_model_module,
)

# Historical name of the classified CLI error; kept for existing importers.
CLIModelSpecError = ModelSpecGenerationError

__all__ = ["CLIModelSpecError", "ParsedModelInfo", "main"]


def _parse_bool_text(value: str | bool, *, name: str) -> bool:
    """Parse a small set of human-friendly boolean spellings."""

    if isinstance(value, bool):
        return value
    normalized = str(value).strip().lower()
    if normalized in _TRUE_VALUES:
        return True
    if normalized in _FALSE_VALUES:
        return False
    allowed = ", ".join(sorted(_TRUE_VALUES | _FALSE_VALUES))
    raise CLIModelSpecError(
        headline="invalid command-line option",
        stage="cli",
        messages=(f"{name} must be a boolean-like value ({allowed}); got {value!r}.",),
    )


def _none_if_empty_path(path: Path | None) -> Path | None:
    if path is None:
        return None
    if str(path).strip() == "":
        return None
    return path


def _print_success(
    *,
    dry_run: bool,
    spec_path: Path,
    kind: str,
    model_name: str,
    output_path: Path | None,
    quiet: bool,
) -> None:
    if quiet:
        return
    if dry_run:
        print("OK: dry run completed; model module was not written")
    else:
        print("OK: generated model module")
    print(f"  spec: {spec_path}")
    print(f"  type: {kind}")
    print(f"  model: {model_name}")
    if dry_run:
        print("  output: <dry-run: not written>")
    else:
        print(f"  output: {output_path}")


def _print_error(err: CLIModelSpecError) -> None:
    print(f"ERROR: {err.headline}", file=sys.stderr)
    print(f"  stage: {err.stage}", file=sys.stderr)
    if err.spec_path is not None:
        print(f"  spec: {err.spec_path}", file=sys.stderr)
    if err.kind is not None:
        print(f"  type: {err.kind}", file=sys.stderr)
    if err.model_name is not None:
        print(f"  model: {err.model_name}", file=sys.stderr)
    for message in err.messages:
        print("", file=sys.stderr)
        print(str(message), file=sys.stderr)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a PyxCybSim Python model module from a declarative "
            ".modelspec file. Supported TYPE values are linear and nonlinear. "
            "The module name is derived from MODEL."
        )
    )
    parser.add_argument(
        "spec_path",
        type=Path,
        help="Path to the declarative .modelspec file, relative to the workspace or absolute.",
    )
    parser.add_argument(
        "--overwrite",
        nargs="?",
        const="true",
        default="false",
        help="Whether to overwrite an existing generated module: true/false.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help=(
            "Optional output directory. Omit it, or use an empty string, to write "
            "beside the .modelspec."
        ),
    )
    parser.add_argument(
        "--dry-run",
        nargs="?",
        const="true",
        default="false",
        help=(
            "Run parse, validation, lowering, and code generation without writing the "
            "generated Python module: true/false."
        ),
    )
    parser.add_argument(
        "--show-traceback",
        nargs="?",
        const="true",
        default="false",
        help="Show the Python traceback after the concise diagnostic: true/false.",
    )
    parser.add_argument(
        "--quiet",
        nargs="?",
        const="true",
        default="false",
        help="Suppress success output: true/false.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    try:
        spec_path = args.spec_path
        output_dir = _none_if_empty_path(args.output_dir)
        overwrite = _parse_bool_text(args.overwrite, name="--overwrite")
        dry_run = _parse_bool_text(args.dry_run, name="--dry-run")
        show_traceback = _parse_bool_text(args.show_traceback, name="--show-traceback")
        quiet = _parse_bool_text(args.quiet, name="--quiet")

        generated = generate_model_module(
            spec_path,
            output_dir=output_dir,
            overwrite=overwrite,
            dry_run=dry_run,
        )

        _print_success(
            dry_run=dry_run,
            spec_path=spec_path,
            kind=generated.info.kind,
            model_name=generated.info.model_name,
            output_path=None if dry_run else generated.output_path,
            quiet=quiet,
        )
        return 0

    except CLIModelSpecError as err:
        _print_error(err)
        if "show_traceback" in locals() and show_traceback:
            traceback.print_exc(file=sys.stderr)
        return 1
    except Exception as exc:  # final safety net for errors before classification is available
        err = CLIModelSpecError(
            headline="unexpected model generation failure",
            stage="internal",
            spec_path=getattr(args, "spec_path", None),
            messages=(f"{type(exc).__name__}: {exc}",),
        )
        _print_error(err)
        if "show_traceback" in locals() and show_traceback:
            traceback.print_exc(file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

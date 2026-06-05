"""Generate a Python LTI model module from a declarative model specification.

This helper is intentionally small and exists mainly to keep VS Code tasks
PowerShell-safe. It avoids embedding Python code inside tasks.json.

The generated module name is always derived by the codegen layer from the
``MODEL:`` field in the .modelspec text. This keeps the VS Code task simple and
avoids optional empty arguments such as ``--module-name``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from core.models_py.specs.codegen import generate_linear_model_module_from_text


_TRUE_VALUES = {"1", "true", "yes", "y", "on"}
_FALSE_VALUES = {"0", "false", "no", "n", "off", ""}


def _parse_bool_text(value: str, *, name: str) -> bool:
    """Parse a small set of human-friendly boolean spellings."""
    normalized = value.strip().lower()
    if normalized in _TRUE_VALUES:
        return True
    if normalized in _FALSE_VALUES:
        return False
    allowed = ", ".join(sorted(_TRUE_VALUES | _FALSE_VALUES))
    raise ValueError(f"{name} must be a boolean-like value ({allowed}); got {value!r}.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a PyxCybSim Python linear model module from a declarative "
            "LINEAR v0.1 .modelspec file. The module name is derived from MODEL."
        )
    )
    parser.add_argument(
        "spec_path",
        type=Path,
        help="Path to the declarative .modelspec file, relative to the workspace or absolute.",
    )
    parser.add_argument(
        "--overwrite",
        default="false",
        help="Whether to overwrite an existing generated module: true/false.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help=(
            "Optional output directory. If omitted, the codegen default is used "
            "(currently core/models_py/models)."
        ),
    )
    args = parser.parse_args()

    spec_path = args.spec_path
    if not spec_path.exists():
        raise FileNotFoundError(f"Model spec file not found: {spec_path}")
    if not spec_path.is_file():
        raise FileNotFoundError(f"Model spec path is not a file: {spec_path}")

    text = spec_path.read_text(encoding="utf-8")
    overwrite = _parse_bool_text(args.overwrite, name="--overwrite")

    out_path = generate_linear_model_module_from_text(
        text,
        output_dir=args.output_dir,
        module_name=None,  # Derive from MODEL in the .modelspec.
        overwrite=overwrite,
    )
    print(f"Generated Python model module: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Generate a Python model module from a declarative .modelspec file.

This helper is intentionally small and exists mainly to keep VS Code tasks
PowerShell-safe. It avoids embedding Python code inside tasks.json.

The generated module name is always derived by the codegen layer from the
``MODEL:`` field in the .modelspec text. This keeps the VS Code task simple and
avoids optional empty arguments such as ``--module-name``.

Supported model kinds
---------------------
- ``TYPE: linear``: uses the LINEAR v0.1 codegen.
- ``TYPE: nonlinear``: uses the NONLINEAR v0.1 codegen, including optional
  HYBRID codegen when the specification declares a HYBRID block.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from core.models_py.specs import parse_model_spec
from core.models_py.specs.codegen import (
    write_linear_model_module,
    write_nonlinear_model_module,
)
from core.models_py.specs.ir import LinearModelSpec, NonlinearModelSpec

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
            "Generate a PyxCybSim Python model module from a declarative "
            ".modelspec file. Supported TYPE values are linear and nonlinear. "
            "The module name is derived from MODEL."
        )
    )
    parser.add_argument(
        "spec_path",
        type=Path,
        help=(
            "Path to the declarative .modelspec file, relative to the "
            "workspace or absolute."
        ),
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
            "Optional output directory. If omitted, the selected codegen default "
            "is used, currently models/models_py."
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
    spec = parse_model_spec(text)
    if isinstance(spec, LinearModelSpec):
        kind = "linear"
        out_path = write_linear_model_module(
            spec,
            output_dir=args.output_dir,
            module_name=None,  # Derive from MODEL in the .modelspec.
            overwrite=overwrite,
            source_path=spec_path,
        )
    elif isinstance(spec, NonlinearModelSpec):
        kind = "nonlinear"
        out_path = write_nonlinear_model_module(
            spec,
            output_dir=args.output_dir,
            module_name=None,  # Derive from MODEL in the .modelspec.
            overwrite=overwrite,
            source_path=spec_path,
        )
    else:
        raise TypeError(f"Unsupported parsed model specification type: {type(spec)!r}")

    print(f"Generated {kind} Python model module: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

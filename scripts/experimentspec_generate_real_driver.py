"""Generate a user-owned real-runtime driver for an external `.experimentspec`.

The generated driver is intentionally small. It imports the colocated generated
external scaffold and delegates real-runtime execution to
``core.models_mo.external_real_driver``. Generation parses only enough of the
source declaration to confirm it is external and to classify the declared
backend; it does not import scaffolds, lower, validate, execute, or export.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from core.scenarios.experiment_specs import parse_experiment_spec_file


RealDriverBackend = Literal["openmodelica", "fmu"]
RealDriverBackendRequest = Literal["auto", "openmodelica", "fmu"]

SUPPORTED_BACKENDS: tuple[RealDriverBackend, ...] = ("openmodelica", "fmu")


class RealDriverGeneratorError(RuntimeError):
    """Raised for classified user-facing real-driver generator failures."""


def classify_external_backend(
    spec_path: Path,
    *,
    requested_backend: RealDriverBackendRequest = "auto",
) -> RealDriverBackend:
    """Return the declared backend for an external real-runtime driver request."""

    spec_path = _validate_spec_path(spec_path)
    requested_backend = _coerce_backend_request(requested_backend)
    try:
        spec = parse_experiment_spec_file(spec_path)
    except Exception as exc:
        text = spec_path.read_text(encoding="utf-8")
        if not _looks_external_experimentspec(text):
            raise RealDriverGeneratorError(
                "Real-runtime driver generation requires an external .experimentspec "
                "with EXTERNAL_* declarations."
            ) from exc
        raise RealDriverGeneratorError(f"Could not parse experiment spec {spec_path}: {exc}") from exc

    if spec.external is None:
        raise RealDriverGeneratorError(
            "Real-runtime driver generation requires an external .experimentspec "
            "with EXTERNAL_* declarations."
        )

    backend = getattr(spec.external.model.backend, "value", spec.external.model.backend)
    if backend not in SUPPORTED_BACKENDS:
        raise RealDriverGeneratorError(
            f"Unsupported external backend {backend!r}; expected openmodelica or fmu."
        )
    if requested_backend != "auto" and backend != requested_backend:
        raise RealDriverGeneratorError(
            f"Requested backend {requested_backend!r} does not match declared "
            f"external backend {backend!r}."
        )
    return backend


def infer_scaffold_module_name(spec_path: Path) -> str:
    """Infer the generated scaffold module name colocated with ``spec_path``."""

    spec_path = _validate_spec_path(spec_path)
    module_name = spec_path.stem
    if not module_name.isidentifier():
        raise RealDriverGeneratorError(
            f"Cannot infer an importable Python scaffold module from {spec_path.name!r}."
        )
    return module_name


def generate_real_driver_source(
    spec_path: Path,
    *,
    output_path: Path,
    backend: RealDriverBackendRequest = "auto",
    build_dataset: bool = True,
    build_exports: bool = False,
) -> str:
    """Return deterministic Python source for a user-owned real-runtime driver."""

    spec_path = _validate_spec_path(spec_path).resolve()
    output_path = _validate_output_path(output_path).resolve()
    declared_backend = classify_external_backend(spec_path, requested_backend=backend)
    scaffold_module = infer_scaffold_module_name(spec_path)
    source_comment = _relative_path_for_comment(spec_path, output_path)
    output_dir_name = output_path.stem
    result_prefix = scaffold_module

    return _generate_driver_source(
        source_comment=source_comment,
        scaffold_module=scaffold_module,
        declared_backend=declared_backend,
        output_dir_name=output_dir_name,
        result_prefix=result_prefix,
        build_dataset=build_dataset,
        build_exports=build_exports,
    )


def write_real_driver(
    spec_path: Path,
    *,
    output_path: Path | None = None,
    output_dir: Path | None = None,
    driver_name: str | None = None,
    backend: RealDriverBackendRequest = "auto",
    build_dataset: bool = True,
    build_exports: bool = False,
    overwrite: bool = False,
    dry_run: bool = False,
) -> Path:
    """Generate a user-owned real-runtime driver path and optionally write it."""

    spec_path = _validate_spec_path(spec_path)
    resolved_output_path = _output_path_for(
        spec_path,
        output_path=output_path,
        output_dir=output_dir,
        driver_name=driver_name,
    )
    source = generate_real_driver_source(
        spec_path,
        output_path=resolved_output_path,
        backend=backend,
        build_dataset=build_dataset,
        build_exports=build_exports,
    )

    if dry_run:
        return resolved_output_path

    if resolved_output_path.exists() and not overwrite:
        raise RealDriverGeneratorError(
            f"Output file already exists: {resolved_output_path}. Use --overwrite to replace it."
        )
    resolved_output_path.parent.mkdir(parents=True, exist_ok=True)
    resolved_output_path.write_text(source, encoding="utf-8", newline="\n")
    return resolved_output_path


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
        spec_path = _validate_spec_path(args.spec_path)
        output_path = _output_path_for(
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


def _generate_driver_source(
    *,
    source_comment: str,
    scaffold_module: str,
    declared_backend: RealDriverBackend,
    output_dir_name: str,
    result_prefix: str,
    build_dataset: bool,
    build_exports: bool,
) -> str:
    build_dataset_text = _bool_literal(build_dataset)
    build_exports_text = _bool_literal(build_exports)
    return f'''"""User-owned real-runtime driver for an external `.experimentspec`.

Generated by `scripts/experimentspec_generate_real_driver.py`.
Source spec: {source_comment}
Generated scaffold module: {scaffold_module}.py

This file is user-owned and safe to edit. Regenerate the scaffold from the
`.experimentspec` source when the declaration changes; keep local runtime
policy, plotting, and path customizations in this driver.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from core.models_mo.external_real_driver import (
    RealExternalDriverOptions,
    RealExternalRunReport,
    main_from_scaffold,
    run_real_from_scaffold,
    run_report_from_scaffold,
)

try:
    from . import {scaffold_module} as scaffold
except ImportError:
    import {scaffold_module} as scaffold  # type: ignore[no-redef]


DECLARED_BACKEND = {json.dumps(declared_backend)}
OPTIONS = RealExternalDriverOptions(
    output_dir_name={json.dumps(output_dir_name)},
    result_prefix={json.dumps(result_prefix)},
    build_dataset={build_dataset_text},
    build_exports={build_exports_text},
)


def run_real() -> Any:
    """Run the generated scaffold through its declared real external backend."""

    return run_real_from_scaffold(scaffold, options=OPTIONS)


def run_report() -> RealExternalRunReport:
    """Run the generated scaffold and return a structured pass/skip/fail report."""

    return run_report_from_scaffold(scaffold, options=OPTIONS)


def run() -> Any:
    """Notebook-friendly alias for `run_real()`."""

    return run_real()


def main(argv: Sequence[str] | None = None) -> int:
    """Command-line entry point preserving real-driver RESULT markers."""

    return main_from_scaffold(scaffold, options=OPTIONS, argv=argv)


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _validate_spec_path(spec_path: Path) -> Path:
    if spec_path.suffix.lower() != ".experimentspec":
        raise RealDriverGeneratorError(f"Input must be a .experimentspec file: {spec_path}")
    if not spec_path.exists():
        raise RealDriverGeneratorError(f"Experiment spec file not found: {spec_path}")
    if not spec_path.is_file():
        raise RealDriverGeneratorError(f"Experiment spec path is not a file: {spec_path}")
    return spec_path


def _output_path_for(
    spec_path: Path,
    *,
    output_path: Path | None,
    output_dir: Path | None,
    driver_name: str | None,
) -> Path:
    if output_path is not None and (output_dir is not None or driver_name is not None):
        raise RealDriverGeneratorError("Use either --output or --output-dir/--driver-name, not both.")
    if output_path is not None:
        return _validate_output_path(output_path)

    directory = spec_path.parent if output_dir is None else output_dir
    filename = driver_name or f"{spec_path.stem}_real_demo.py"
    filename_path = Path(filename)
    if filename_path.name != str(filename_path):
        raise RealDriverGeneratorError("Use --output for paths; --driver-name must be a filename only.")
    if filename_path.suffix == "":
        filename_path = filename_path.with_suffix(".py")
    return _validate_output_path(directory / filename_path)


def _validate_output_path(output_path: Path) -> Path:
    if output_path.suffix.lower() != ".py":
        raise RealDriverGeneratorError(f"Output path must be a .py file: {output_path}")
    return output_path


def _coerce_backend_request(value: str) -> RealDriverBackendRequest:
    if value not in {"auto", "openmodelica", "fmu"}:
        raise RealDriverGeneratorError(
            f"Unsupported backend request {value!r}; expected auto, openmodelica, or fmu."
        )
    return value  # type: ignore[return-value]


def _looks_external_experimentspec(text: str) -> bool:
    return "EXTERNAL_" in text.upper()


def _parse_bool(value: str) -> bool:
    if value == "true":
        return True
    if value == "false":
        return False
    raise RealDriverGeneratorError(f"Boolean options must be true or false, got {value!r}.")


def _bool_literal(value: bool) -> str:
    return "True" if value else "False"


def _relative_path_for_comment(spec_path: Path, output_path: Path) -> str:
    relative = _relative_spec_reference(spec_path.resolve(), output_path.resolve())
    return relative.as_posix() if not relative.is_absolute() else str(relative)


def _relative_spec_reference(spec_path: Path, output_path: Path) -> Path:
    output_dir = output_path.resolve().parent
    try:
        relative = Path(*Path(_relpath(spec_path.resolve(), output_dir)).parts)
    except ValueError:
        return spec_path.resolve()
    return relative


def _relpath(path: Path, start: Path) -> str:
    try:
        return str(path.relative_to(start))
    except ValueError:
        if path.drive and start.drive and path.drive.lower() != start.drive.lower():
            raise
        return os.path.relpath(path, start)


if __name__ == "__main__":
    raise SystemExit(main())

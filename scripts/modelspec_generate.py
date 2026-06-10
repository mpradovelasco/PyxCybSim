"""User-facing CLI for generating Python model modules from .modelspec files.

This script is the stable command-line entry point for the declarative model
specification layer. It provides concise diagnostics around the lower-level
model-specification pipeline and delegates the actual write operation to the
existing agent helper, so the project keeps a single write path for generated
model modules.

Normal workflow
---------------
    python scripts/modelspec_generate.py core/models_py/model_specs/two_comp_depot.modelspec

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
import contextlib
import io
import runpy
import sys
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

_TRUE_VALUES = {"1", "true", "yes", "y", "on"}
_FALSE_VALUES = {"0", "false", "no", "n", "off", ""}


@dataclass(frozen=True)
class ParsedModelInfo:
    """Small CLI-facing summary of a parsed model specification."""

    spec: Any
    kind: str
    model_name: str


class CLIModelSpecError(RuntimeError):
    """Generation failure already classified for user-facing CLI output."""

    def __init__(
        self,
        *,
        headline: str,
        stage: str,
        spec_path: Path | None = None,
        kind: str | None = None,
        model_name: str | None = None,
        messages: Iterable[str] = (),
    ) -> None:
        self.headline = headline
        self.stage = stage
        self.spec_path = spec_path
        self.kind = kind
        self.model_name = model_name
        self.messages = tuple(messages)
        super().__init__(headline)


def _project_root() -> Path:
    """Return the repository root inferred from this script location."""

    return Path(__file__).resolve().parents[1]


def _ensure_project_on_syspath() -> None:
    root = _project_root()
    root_s = str(root)
    if root_s not in sys.path:
        sys.path.insert(0, root_s)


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


def _read_spec_text(spec_path: Path) -> str:
    if not spec_path.exists():
        raise CLIModelSpecError(
            headline="model specification file could not be read",
            stage="file",
            spec_path=spec_path,
            messages=(f"Model spec file not found: {spec_path}",),
        )
    if not spec_path.is_file():
        raise CLIModelSpecError(
            headline="model specification path is not a file",
            stage="file",
            spec_path=spec_path,
            messages=(f"Model spec path is not a file: {spec_path}",),
        )
    return spec_path.read_text(encoding="utf-8")


def _parse_spec(spec_path: Path) -> ParsedModelInfo:
    _ensure_project_on_syspath()
    from core.models_py.specs import parse_model_spec
    from core.models_py.specs.ir import LinearModelSpec, NonlinearModelSpec

    text = _read_spec_text(spec_path)
    try:
        spec = parse_model_spec(text)
    except Exception as exc:  # classified below to preserve original exception type
        raise _classify_exception(exc, spec_path=spec_path, stage_hint="parse") from exc

    if isinstance(spec, LinearModelSpec):
        return ParsedModelInfo(spec=spec, kind="linear", model_name=spec.model_name)
    if isinstance(spec, NonlinearModelSpec):
        return ParsedModelInfo(spec=spec, kind="nonlinear", model_name=spec.model_name)
    raise CLIModelSpecError(
        headline="unsupported parsed model specification",
        stage="parse",
        spec_path=spec_path,
        messages=(f"Unsupported parsed model specification type: {type(spec)!r}",),
    )


def _preflight_codegen(info: ParsedModelInfo, *, spec_path: Path) -> None:
    """Run validation, lowering, and code generation in memory.

    This is used both for ``--dry-run`` and before delegating the actual write
    to the lower-level helper. It catches user-facing parse/validation/lowering/
    codegen failures before any file is written.
    """

    _ensure_project_on_syspath()
    from core.models_py.specs.codegen import (
        generate_linear_model_source,
        generate_nonlinear_model_source,
    )

    try:
        if info.kind == "linear":
            generate_linear_model_source(info.spec, module_name=None, validate=True)
        elif info.kind == "nonlinear":
            generate_nonlinear_model_source(info.spec, module_name=None, validate=True)
        else:  # defensive; should be unreachable after _parse_spec
            raise TypeError(f"unsupported model kind: {info.kind!r}")
    except Exception as exc:
        raise _classify_exception(
            exc,
            spec_path=spec_path,
            kind=info.kind,
            model_name=info.model_name,
        ) from exc


def _run_agent_writer(
    *,
    spec_path: Path,
    output_dir: Path | None,
    overwrite: bool,
    kind: str,
    model_name: str,
) -> Path | None:
    """Delegate the actual write operation to tools/agent/generate_model_from_spec.py."""

    agent_script = _project_root() / "tools" / "agent" / "generate_model_from_spec.py"
    if not agent_script.is_file():
        raise CLIModelSpecError(
            headline="internal generator helper is missing",
            stage="write",
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=(f"Expected helper not found: {agent_script}",),
        )

    old_argv = sys.argv[:]
    argv = [
        str(agent_script),
        str(spec_path),
        "--overwrite",
        "true" if overwrite else "false",
    ]
    if output_dir is not None:
        argv.extend(["--output-dir", str(output_dir)])

    stdout_buffer = io.StringIO()
    try:
        sys.argv = argv
        with contextlib.redirect_stdout(stdout_buffer):
            runpy.run_path(str(agent_script), run_name="__main__")
    except SystemExit as exc:
        code = exc.code
        if code not in (None, 0):
            raise CLIModelSpecError(
                headline="model module generation failed",
                stage="write",
                spec_path=spec_path,
                kind=kind,
                model_name=model_name,
                messages=(f"generator helper exited with status {code!r}",),
            ) from exc
    except Exception as exc:
        raise _classify_exception(
            exc,
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            stage_hint="write",
        ) from exc
    finally:
        sys.argv = old_argv

    return _extract_output_path(stdout_buffer.getvalue())


def _extract_output_path(agent_stdout: str) -> Path | None:
    """Extract the path printed by the lower-level helper, if present."""

    for line in reversed(agent_stdout.splitlines()):
        marker = "Python model module:"
        if marker in line:
            return Path(line.split(marker, 1)[1].strip())
    return None


def _classify_exception(
    exc: Exception,
    *,
    spec_path: Path | None = None,
    kind: str | None = None,
    model_name: str | None = None,
    stage_hint: str | None = None,
) -> CLIModelSpecError:
    """Map implementation exceptions to stable CLI diagnostics."""

    _ensure_project_on_syspath()
    from core.models_py.specs.codegen import (
        ModelSpecCodegenError,
        NonlinearModelSpecCodegenError,
    )
    from core.models_py.specs.diagnostics import ModelSpecParseError
    from core.models_py.specs.lowering import (
        ModelSpecLoweringError,
        NonlinearModelSpecLoweringError,
    )
    from core.models_py.specs.validator import (
        ModelSpecValidationError,
        NonlinearModelSpecValidationError,
    )

    if isinstance(exc, CLIModelSpecError):
        return exc

    if isinstance(exc, ModelSpecParseError):
        return CLIModelSpecError(
            headline="model specification parse failed",
            stage="parse",
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=(_format_parse_error(exc),),
        )

    if isinstance(exc, (ModelSpecValidationError, NonlinearModelSpecValidationError)):
        return CLIModelSpecError(
            headline="model specification validation failed",
            stage="validation",
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=tuple(_format_report_issues(exc.report)),
        )

    if isinstance(exc, (ModelSpecLoweringError, NonlinearModelSpecLoweringError)):
        return CLIModelSpecError(
            headline="model specification lowering failed",
            stage="lowering",
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=(str(exc),),
        )

    if isinstance(exc, (ModelSpecCodegenError, NonlinearModelSpecCodegenError)):
        message = str(exc)
        stage = "write" if "refusing to overwrite existing module" in message else "codegen"
        if stage_hint == "write":
            stage = "write"
        return CLIModelSpecError(
            headline="model module generation failed",
            stage=stage,
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=(message,),
        )

    if isinstance(exc, (FileNotFoundError, IsADirectoryError, PermissionError, OSError)):
        return CLIModelSpecError(
            headline="model module generation failed",
            stage=stage_hint or "file",
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=(str(exc),),
        )

    return CLIModelSpecError(
        headline="unexpected model generation failure",
        stage=stage_hint or "internal",
        spec_path=spec_path,
        kind=kind,
        model_name=model_name,
        messages=(f"{type(exc).__name__}: {exc}",),
    )


def _format_parse_error(exc: Any) -> str:
    prefix_parts: list[str] = []
    line = getattr(exc, "line", None)
    section = getattr(exc, "section", None)
    if line is not None:
        prefix_parts.append(f"line {line}")
    if section is not None:
        prefix_parts.append(f"section {section}")
    prefix = ", ".join(prefix_parts)
    message = getattr(exc, "message", str(exc))
    if prefix:
        return f"[{prefix}] {message}"
    return message


def _format_report_issues(report: Any) -> Iterable[str]:
    issues = getattr(report, "errors", None) or getattr(report, "issues", ())
    if not issues:
        yield str(report)
        return
    for issue in issues:
        code = getattr(issue, "code", "E_MODEL_SPEC")
        section = getattr(issue, "section", None)
        source = getattr(issue, "source", None)
        message = getattr(issue, "message", str(issue))
        header = f"[{code}]"
        if section:
            header += f" section {section}"
        if source:
            header += f" source {source}"
        yield f"{header}\n  {message}"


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
    elif output_path is not None:
        print(f"  output: {output_path}")
    else:
        print("  output: <generated; path not reported by helper>")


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
            "Optional output directory. Use an empty string to keep the codegen default, "
            "currently core/models_py/models."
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

        info = _parse_spec(spec_path)
        _preflight_codegen(info, spec_path=spec_path)

        output_path: Path | None = None
        if not dry_run:
            output_path = _run_agent_writer(
                spec_path=spec_path,
                output_dir=output_dir,
                overwrite=overwrite,
                kind=info.kind,
                model_name=info.model_name,
            )

        _print_success(
            dry_run=dry_run,
            spec_path=spec_path,
            kind=info.kind,
            model_name=info.model_name,
            output_path=output_path,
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

"""Generate Python model modules from declarative `.modelspec` files.

This module is the single implementation of model-module generation. The
developer CLI ``scripts/modelspec_generate.py`` and the Workbench both call it,
and it ships with the package, so generation works without a repository
checkout. It composes the public pipeline -- parse, validate, lower, generate
source -- and classifies failures into stable, user-facing diagnostics before
any file is written.

The default output is the directory holding the `.modelspec`, named from its
``MODEL:`` field. A default that falls inside a distributed PyxCybSim
installation is refused; an explicit ``output_dir`` is honoured. Generation
does not import the generated module, register it in a package, or touch
scenarios, datasets, metrics, or notebooks.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.config.paths import is_inside_installation

from .codegen import (
    ModelSpecCodegenError,
    NonlinearModelSpecCodegenError,
    generate_linear_model_source,
    generate_nonlinear_model_source,
    generated_module_name,
    write_linear_model_module,
    write_nonlinear_model_module,
)
from .diagnostics import ModelSpecParseError
from .ir import LinearModelSpec, NonlinearModelSpec
from .lowering import ModelSpecLoweringError, NonlinearModelSpecLoweringError
from .parser import parse_model_spec
from .validator import ModelSpecValidationError, NonlinearModelSpecValidationError


@dataclass(frozen=True)
class ParsedModelInfo:
    """Small summary of a parsed model specification."""

    spec: Any
    kind: str
    model_name: str


@dataclass(frozen=True)
class GeneratedModelModule:
    """Outcome of a successful plan or write."""

    info: ParsedModelInfo
    output_path: Path
    written: bool


class ModelSpecGenerationError(RuntimeError):
    """Generation failure already classified for user-facing output."""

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


def generate_model_module(
    spec_path: Path,
    *,
    output_dir: Path | None = None,
    overwrite: bool = False,
    dry_run: bool = False,
    display_root: Path | None = None,
) -> GeneratedModelModule:
    """Parse, check, and (unless ``dry_run``) write the module for ``spec_path``.

    Parse, validation, lowering, and code generation all run in memory before
    anything is written, so a failing specification never leaves a partial
    module. ``display_root`` is the base for the paths recorded in the
    generated header; ``None`` keeps the current working directory.
    """

    info = parse_model_spec_source(spec_path)
    preflight_model_codegen(info, spec_path=spec_path)
    output_path = model_output_path(info, spec_path=spec_path, output_dir=output_dir)
    if dry_run:
        return GeneratedModelModule(info=info, output_path=output_path, written=False)
    written = write_model_module(
        info,
        spec_path=spec_path,
        output_dir=output_path.parent,
        overwrite=overwrite,
        display_root=display_root,
    )
    return GeneratedModelModule(info=info, output_path=written, written=True)


def read_model_spec_text(spec_path: Path) -> str:
    """Return the text of ``spec_path`` or raise a classified file error."""

    if not spec_path.exists():
        raise ModelSpecGenerationError(
            headline="model specification file could not be read",
            stage="file",
            spec_path=spec_path,
            messages=(f"Model spec file not found: {spec_path}",),
        )
    if not spec_path.is_file():
        raise ModelSpecGenerationError(
            headline="model specification path is not a file",
            stage="file",
            spec_path=spec_path,
            messages=(f"Model spec path is not a file: {spec_path}",),
        )
    return spec_path.read_text(encoding="utf-8")


def parse_model_spec_source(spec_path: Path) -> ParsedModelInfo:
    """Parse ``spec_path`` and report its kind and model name."""

    text = read_model_spec_text(spec_path)
    try:
        spec = parse_model_spec(text)
    except Exception as exc:  # classified below to preserve original exception type
        raise classify_model_generation_exception(
            exc, spec_path=spec_path, stage_hint="parse"
        ) from exc

    if isinstance(spec, LinearModelSpec):
        return ParsedModelInfo(spec=spec, kind="linear", model_name=spec.model_name)
    if isinstance(spec, NonlinearModelSpec):
        return ParsedModelInfo(spec=spec, kind="nonlinear", model_name=spec.model_name)
    raise ModelSpecGenerationError(
        headline="unsupported parsed model specification",
        stage="parse",
        spec_path=spec_path,
        messages=(f"Unsupported parsed model specification type: {type(spec)!r}",),
    )


def preflight_model_codegen(info: ParsedModelInfo, *, spec_path: Path) -> None:
    """Run validation, lowering, and code generation in memory.

    This catches user-facing validation/lowering/codegen failures before any
    file is written.
    """

    try:
        if info.kind == "linear":
            generate_linear_model_source(info.spec, module_name=None, validate=True)
        elif info.kind == "nonlinear":
            generate_nonlinear_model_source(info.spec, module_name=None, validate=True)
        else:  # defensive; should be unreachable after parse_model_spec_source
            raise TypeError(f"unsupported model kind: {info.kind!r}")
    except Exception as exc:
        raise classify_model_generation_exception(
            exc,
            spec_path=spec_path,
            kind=info.kind,
            model_name=info.model_name,
        ) from exc


def model_output_path(
    info: ParsedModelInfo,
    *,
    spec_path: Path,
    output_dir: Path | None = None,
) -> Path:
    """Return where the module for ``info`` is written.

    The default directory is the one holding ``spec_path``; the file name comes
    from ``MODEL:``. A default inside a distributed installation is refused.
    """

    directory = spec_path.parent if output_dir is None else output_dir
    output_path = directory / f"{generated_module_name(info.spec)}.py"
    if output_dir is None and is_inside_installation(output_path):
        raise ModelSpecGenerationError(
            headline="model module generation refused",
            stage="write",
            spec_path=spec_path,
            kind=info.kind,
            model_name=info.model_name,
            messages=(
                f"Default output {output_path} is inside the PyxCybSim installation, which "
                "upgrades overwrite and uninstalling deletes. Copy the .modelspec into a "
                "project folder or pass an explicit output directory.",
            ),
        )
    return output_path


def write_model_module(
    info: ParsedModelInfo,
    *,
    spec_path: Path,
    output_dir: Path,
    overwrite: bool = False,
    display_root: Path | None = None,
) -> Path:
    """Write the generated module for ``info`` under ``output_dir``.

    Existing files are protected unless ``overwrite`` is True.
    """

    writer = write_linear_model_module if info.kind == "linear" else write_nonlinear_model_module
    try:
        return writer(
            info.spec,
            output_dir=output_dir,
            module_name=None,  # Derive from MODEL in the .modelspec.
            overwrite=overwrite,
            source_path=spec_path,
            display_root=display_root,
        )
    except Exception as exc:
        raise classify_model_generation_exception(
            exc,
            spec_path=spec_path,
            kind=info.kind,
            model_name=info.model_name,
            stage_hint="write",
        ) from exc


def classify_model_generation_exception(
    exc: Exception,
    *,
    spec_path: Path | None = None,
    kind: str | None = None,
    model_name: str | None = None,
    stage_hint: str | None = None,
) -> ModelSpecGenerationError:
    """Map implementation exceptions to stable user-facing diagnostics."""

    if isinstance(exc, ModelSpecGenerationError):
        return exc

    if isinstance(exc, ModelSpecParseError):
        return ModelSpecGenerationError(
            headline="model specification parse failed",
            stage="parse",
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=(_format_parse_error(exc),),
        )

    if isinstance(exc, (ModelSpecValidationError, NonlinearModelSpecValidationError)):
        return ModelSpecGenerationError(
            headline="model specification validation failed",
            stage="validation",
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=tuple(_format_report_issues(exc.report)),
        )

    if isinstance(exc, (ModelSpecLoweringError, NonlinearModelSpecLoweringError)):
        return ModelSpecGenerationError(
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
        return ModelSpecGenerationError(
            headline="model module generation failed",
            stage=stage,
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=(message,),
        )

    if isinstance(exc, (FileNotFoundError, IsADirectoryError, PermissionError, OSError)):
        return ModelSpecGenerationError(
            headline="model module generation failed",
            stage=stage_hint or "file",
            spec_path=spec_path,
            kind=kind,
            model_name=model_name,
            messages=(str(exc),),
        )

    return ModelSpecGenerationError(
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

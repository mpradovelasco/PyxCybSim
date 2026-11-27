"""Canonical resolution of the model module declared by an `.experimentspec`.

The declaration stays a dotted name (``module = models.models_py.two_comp_depot``).
It is resolved against the owning project of the specification's source file
(:mod:`core.config.project_context`) and against the running PyxCybSim
distribution, with one rule for every route:

- a project file ``<project root>/<a>/<b>/<c>.py`` is the *project* candidate;
- the same relative path under the running distribution is the *shipped*
  candidate, found from the package location rather than from ``sys.path``;
- ordinary import gives the *importable* origin.

Two different files able to satisfy one declaration are an error, never a silent
choice. A project module is loaded from its file under a unique module name; the
declared dotted name is never registered, and ``sys.path`` and package
``__path__`` lists are never changed.
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.util
import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from types import ModuleType
from typing import Any

from core.config import paths as _paths
from core.config.project_context import (
    NO_PROJECT_REASON,
    ProjectContext,
    project_context_for_spec,
)
from core.project_code_boundary import ISOLATION_REQUIRED, admit_local_project_code

from .diagnostics import ExperimentSpecError
from .ir import ExperimentSpec

PROJECT_MODULE_PREFIX = "_pyxcybsim_project_model_"


class ModelResolutionKind(StrEnum):
    """Where a resolved model module came from."""

    IMPORTABLE = "importable"
    PROJECT = "project"


class ModelResolutionFailure(StrEnum):
    """Why a declared model module could not be resolved."""

    MISSING = "missing"
    AMBIGUOUS = "ambiguous"
    SHADOWED = "shadowed"
    IMPORT_FAILED = "import_failed"
    ISOLATION_REQUIRED = "isolated_project_execution_required"


class ModelResolutionError(ExperimentSpecError):
    """Raised when a declared model module cannot be resolved to one file."""

    def __init__(self, message: str, *, failure: ModelResolutionFailure, declared_module: str):
        super().__init__(message)
        self.failure = failure
        self.declared_module = declared_module


@dataclass(frozen=True)
class ModelResolution:
    """Inspectable provenance of one resolved model module."""

    declared_module: str
    kind: ModelResolutionKind
    path: str | None
    project_root: str | None = None
    project_marker: str | None = None

    def as_provenance(self) -> dict[str, str | None]:
        return {
            "declared_module": self.declared_module,
            "kind": self.kind.value,
            "path": self.path,
            "project_root": self.project_root,
            "project_marker": self.project_marker,
        }


@dataclass(frozen=True)
class ResolvedModelModule:
    """A resolved model module and how it was found."""

    module: ModuleType
    resolution: ModelResolution


def resolve_experiment_model_module(spec: ExperimentSpec) -> ResolvedModelModule:
    """Resolve ``spec.model.module`` in the owning project of ``spec``'s source file."""

    if spec.model is None:
        raise ExperimentSpecError("The experiment specification declares no MODEL.")
    return resolve_model_module(
        spec.model.module,
        context=project_context_for_spec(spec),
    )


def resolve_experiment_model_factory(spec: ExperimentSpec) -> tuple[Any, ModelResolution]:
    """Resolve the declared module and return its factory attribute and provenance."""

    resolved = resolve_experiment_model_module(spec)
    return getattr(resolved.module, spec.model.factory), resolved.resolution


def resolve_model_module(
    declared_module: str,
    *,
    context: ProjectContext | None,
) -> ResolvedModelModule:
    """Resolve a dotted model module name, applying the collision policy."""

    parts = tuple(declared_module.split("."))
    if not all(part.isidentifier() for part in parts):
        # Never turn a malformed name into a filesystem path (validation may be bypassed).
        raise ModelResolutionError(
            f"Could not import model module {declared_module!r}: it is not a valid dotted "
            "Python module path.",
            failure=ModelResolutionFailure.IMPORT_FAILED,
            declared_module=declared_module,
        )
    # find_spec on a dotted name can import parent packages, even when the
    # eventual model will be loaded from a pinned project file.
    if not admit_local_project_code():
        raise ModelResolutionError(ISOLATION_REQUIRED, failure=ModelResolutionFailure.ISOLATION_REQUIRED,
                                   declared_module=declared_module)
    project_file = _project_candidate(parts, context)
    shipped_file = _shipped_candidate(parts)
    importable = _importable_origin(declared_module)

    if project_file is not None:
        other = _other_file(project_file, shipped_file, importable.origin)
        if other is not None:
            raise ModelResolutionError(
                f"Model module {declared_module!r} is ambiguous: the project file "
                f"{project_file} and {other} both provide it, and a project file never "
                "replaces another module silently. Rename the MODEL in the project "
                ".modelspec (its generated module is renamed with it), or remove the "
                "project copy.",
                failure=ModelResolutionFailure.AMBIGUOUS,
                declared_module=declared_module,
            )
        if shipped_file == project_file:
            return _import_declared(declared_module, context)
        if importable.error is not None:
            raise _import_failed(declared_module, importable.error)
        if importable.found and importable.origin is None:
            # A built-in, frozen or namespace module is importable too; a
            # project file must not replace it silently either.
            raise ModelResolutionError(
                f"Model module {declared_module!r} is ambiguous: the project file "
                f"{project_file} would replace an importable module that has no file "
                "(built-in, frozen or namespace package). Rename the MODEL in the "
                "project .modelspec, or remove the project copy.",
                failure=ModelResolutionFailure.AMBIGUOUS,
                declared_module=declared_module,
            )
        return ResolvedModelModule(
            module=_load_project_module(project_file),
            resolution=ModelResolution(
                declared_module=declared_module,
                kind=ModelResolutionKind.PROJECT,
                path=str(project_file),
                **_context_fields(context),
            ),
        )

    if shipped_file is not None and importable.origin != shipped_file:
        found = "no module" if importable.origin is None else str(importable.origin)
        raise ModelResolutionError(
            f"Model module {declared_module!r} is shipped at {shipped_file}, but ordinary "
            f"import finds {found} instead: something on the Python path hides the shipped "
            "module. Remove the conflicting package from the Python path.",
            failure=ModelResolutionFailure.SHADOWED,
            declared_module=declared_module,
        )
    if importable.error is not None:
        raise _import_failed(declared_module, importable.error)
    if not importable.found:
        raise ModelResolutionError(
            _missing_message(declared_module, parts, context, importable.reason),
            failure=ModelResolutionFailure.MISSING,
            declared_module=declared_module,
        )
    return _import_declared(declared_module, context)


@dataclass(frozen=True)
class _Importable:
    found: bool
    origin: Path | None
    error: BaseException | None = None
    reason: str | None = None


def _project_candidate(parts: tuple[str, ...], context: ProjectContext | None) -> Path | None:
    if context is None:
        return None
    candidate = context.root.joinpath(*parts[:-1], f"{parts[-1]}.py")
    return candidate.resolve() if candidate.is_file() else None


def _shipped_candidate(parts: tuple[str, ...]) -> Path | None:
    root = _paths.distribution_root()
    for candidate in (
        root.joinpath(*parts[:-1], f"{parts[-1]}.py"),
        root.joinpath(*parts, "__init__.py"),
    ):
        if candidate.is_file():
            return candidate.resolve()
    return None


def _importable_origin(declared_module: str) -> _Importable:
    loaded = sys.modules.get(declared_module)
    if loaded is not None:
        origin = getattr(loaded, "__file__", None)
        return _Importable(found=True, origin=None if origin is None else Path(origin).resolve())
    try:
        spec = importlib.util.find_spec(declared_module)
    except ModuleNotFoundError as exc:
        missing = exc.name or ""
        if declared_module == missing or declared_module.startswith(f"{missing}."):
            return _Importable(found=False, origin=None, reason=str(exc))
        return _Importable(found=False, origin=None, error=exc)
    except Exception as exc:  # a parent package failed while importing
        return _Importable(found=False, origin=None, error=exc)
    if spec is None:
        return _Importable(found=False, origin=None, reason="no module of that name was found")
    if spec.origin and spec.has_location:
        return _Importable(found=True, origin=Path(spec.origin).resolve())
    return _Importable(found=True, origin=None)


def _other_file(project_file: Path, shipped_file: Path | None, origin: Path | None) -> Path | None:
    if shipped_file is not None and shipped_file != project_file:
        return shipped_file
    if origin is not None and origin != project_file:
        return origin
    return None


def _import_declared(declared_module: str, context: ProjectContext | None) -> ResolvedModelModule:
    try:
        module = importlib.import_module(declared_module)
    except Exception as exc:
        raise _import_failed(declared_module, exc) from exc
    origin = getattr(module, "__file__", None)
    return ResolvedModelModule(
        module=module,
        resolution=ModelResolution(
            declared_module=declared_module,
            kind=ModelResolutionKind.IMPORTABLE,
            path=None if origin is None else str(Path(origin).resolve()),
            **_context_fields(context),
        ),
    )


def _load_project_module(path: Path) -> ModuleType:
    source = path.read_bytes()
    digest = hashlib.sha256(str(path).encode("utf-8") + b"\0" + source).hexdigest()[:16]
    name = f"{PROJECT_MODULE_PREFIX}{digest}"
    existing = sys.modules.get(name)
    if existing is not None:
        return existing
    code = compile(source, str(path), "exec", dont_inherit=True)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    # Registration under the unique name is required: dataclasses look their
    # module up in sys.modules while the class body is processed.
    sys.modules[name] = module
    try:
        exec(code, module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _import_failed(declared_module: str, exc: BaseException) -> ModelResolutionError:
    error = ModelResolutionError(
        f"Could not import model module {declared_module!r}: {exc}",
        failure=ModelResolutionFailure.IMPORT_FAILED,
        declared_module=declared_module,
    )
    error.__cause__ = exc
    return error


def _missing_message(
    declared_module: str,
    parts: tuple[str, ...],
    context: ProjectContext | None,
    reason: str | None,
) -> str:
    relative = "/".join((*parts[:-1], f"{parts[-1]}.py"))
    not_importable = "it is not an importable module" + (f" ({reason})" if reason else "")
    if context is None:
        where = (
            f"the specification has no project context ({NO_PROJECT_REASON}), so no "
            "project file was searched"
        )
    else:
        where = (
            f"no project file {context.root / relative} exists (project root "
            f"{context.root}: {context.derivation})"
        )
    return f"Could not import model module {declared_module!r}: {not_importable}, and {where}."


def _context_fields(context: ProjectContext | None) -> dict[str, str | None]:
    if context is None:
        return {"project_root": None, "project_marker": None}
    return {"project_root": str(context.root), "project_marker": context.marker}


__all__ = [
    "PROJECT_MODULE_PREFIX",
    "ModelResolution",
    "ModelResolutionError",
    "ModelResolutionFailure",
    "ModelResolutionKind",
    "ResolvedModelModule",
    "resolve_experiment_model_factory",
    "resolve_experiment_model_module",
    "resolve_model_module",
]

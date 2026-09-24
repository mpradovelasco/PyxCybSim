"""Path configuration for CybSim / Modelica / FMU infrastructure."""

from __future__ import annotations

import os
from pathlib import Path

from core.config.paths import CYBSIM_DIR, PROJECT_ROOT
from core.config.project_context import ProjectContext, project_base, resolve_declared_path


CYBSIM_LIB_ENV = "CYBSIM_LIB"
FMU_ROOT_ENV = "FMU_ROOT"
FMU_OUT_DIR_ENV = "FMU_OUT_DIR"


def _resolve_path(path: str | Path) -> Path:
    """Resolve a user-supplied path without requiring it to exist."""
    return Path(path).expanduser().resolve()


def project_root() -> Path:
    """Return the PyxCybSim repository root."""
    return PROJECT_ROOT


def default_cybsim_root() -> Path:
    """Return the default external CybSim library location."""
    return CYBSIM_DIR


def cybsim_root(override: str | Path | None = None) -> Path:
    """Return the external CybSim library root.

    Resolution order:
    1. explicit ``override`` argument,
    2. ``CYBSIM_LIB`` environment variable,
    3. ``core.config.paths.CYBSIM_DIR`` (``PROJECT_ROOT / "CybSim"``).

    The path is resolved but not inspected; callers that need OpenModelica
    access must validate ``package.mo`` at use time.
    """
    if override is not None:
        return _resolve_path(override)
    env_value = os.environ.get(CYBSIM_LIB_ENV)
    if env_value:
        return _resolve_path(env_value)
    return default_cybsim_root()


def cybsim_package_mo(override: str | Path | None = None) -> Path:
    """Return the expected CybSim ``package.mo`` path."""
    return cybsim_root(override) / "package.mo"


def cybsim_package_for_project(
    package_path: str | Path | None,
    *,
    context: ProjectContext | None,
) -> Path:
    """Return the CybSim ``package.mo`` an `.experimentspec` means, in its own project.

    A declared ``package_path`` is kept when absolute and joined to the owning
    project root when relative. With none declared, ``CYBSIM_LIB`` wins when set,
    otherwise ``CybSim/package.mo`` in the project. In a source checkout the
    project root is the repository root, so this is the historical default.
    """
    if package_path is not None:
        return resolve_declared_path(package_path, context=context, what="Modelica package_path")
    if os.environ.get(CYBSIM_LIB_ENV):
        return cybsim_package_mo().resolve()
    return (project_base(context, what="CybSim package") / "CybSim" / "package.mo").resolve()


def default_fmu_models_root() -> Path:
    """Return the repository-local FMU models/artifacts root."""
    return PROJECT_ROOT / "models" / "models_mo"


def fmu_models_root(override: str | Path | None = None) -> Path:
    """Return the root searched recursively for FMU fixtures/artifacts."""
    if override is not None:
        return _resolve_path(override)
    env_value = os.environ.get(FMU_ROOT_ENV)
    if env_value:
        return _resolve_path(env_value)
    return default_fmu_models_root()


def fmu_search_root(
    *,
    root: str | Path | None = None,
    relative_subdir: str | Path | None = None,
) -> Path:
    """Return an FMU search root, optionally scoped to a relative subdirectory."""
    base = fmu_models_root(root)
    if relative_subdir is None or str(relative_subdir).strip() == "":
        return base
    subdir = Path(relative_subdir)
    if subdir.is_absolute():
        raise ValueError("FMU relative_subdir must not be an absolute path.")
    return (base / subdir).resolve()


def default_fmu_output_root() -> Path:
    """Return the default destination for newly exported FMUs."""
    return default_fmu_models_root() / "fmu"


def fmu_output_root(override: str | Path | None = None) -> Path:
    """Return the FMU export destination root."""
    if override is not None:
        return _resolve_path(override)
    env_value = os.environ.get(FMU_OUT_DIR_ENV)
    if env_value:
        return _resolve_path(env_value)
    return default_fmu_output_root()


__all__ = [
    "CYBSIM_LIB_ENV",
    "FMU_OUT_DIR_ENV",
    "FMU_ROOT_ENV",
    "cybsim_package_mo",
    "cybsim_root",
    "default_cybsim_root",
    "default_fmu_models_root",
    "default_fmu_output_root",
    "fmu_models_root",
    "fmu_search_root",
    "fmu_output_root",
    "project_root",
]

# PyxCybSim/PyxCybSim/models_r/utils_r_system.py
"""
Utilities for robust detection and isolation of a system R environment.

This module provides a reliable mechanism to locate, inspect, and execute
a system-level R installation from Python, with particular emphasis on
avoiding contamination from embedded R sessions (e.g., via rpy2).

Motivation
----------
When using rpy2, Python embeds an R session within the current process,
which mutates environment variables such as PATH, R_HOME, and R_LIBS_*.
Subsequent subprocess calls to Rscript may then:

- resolve to a different R installation (e.g., Conda shim),
- use inconsistent library paths,
- fail to locate required packages (e.g., PKNCA),
- or exhibit non-reproducible behavior across runs.

This module enforces a clean separation between:

    - embedded R (rpy2)
    - external R subprocess execution

by explicitly reconstructing a consistent execution environment.

Main responsibilities
---------------------
1. Detect a valid Rscript executable:
   - Prefer a system installation on Windows (Program Files).
   - Fall back to RSCRIPT environment variable or PATH.

2. Infer R installation properties:
   - R_HOME via R.home()
   - R version (major.minor)
   - active library paths (.libPaths())
   - user library (R_LIBS_USER), corrected for version mismatches

3. Provide a reproducible environment for subprocess execution:
   - Explicitly set R_HOME
   - Control PATH to include only the desired R binaries
   - Optionally expose a coherent R_LIBS_USER
   - Remove inherited variables that may cause contamination

4. Offer a deterministic policy for selecting the effective R library.

Design principles
-----------------
- Reproducibility:
  All information is obtained from the selected Rscript, not inferred heuristically.

- Isolation:
  The environment passed to subprocesses is rebuilt from scratch to avoid side effects
  from prior R initializations.

- Version consistency:
  The user library path is aligned with the detected R major.minor version,
  ignoring stale R_LIBS_USER values when necessary.

- Explicitness:
  No implicit reliance on the parent process environment.

Key concepts
------------
- R_HOME:
  Root directory of the active R installation.

- R_LIBS_USER:
  User-level library path (may be misconfigured or stale).

- .libPaths():
  Actual library search paths used by R in a given session.

- Preferred library:
  The library selected for subprocess execution, typically:
      1. user library (if exists and matches version)
      2. otherwise first active library path

Typical usage
-------------
    >>> from core.models_r.utils_r_system import detect_r_paths, build_clean_r_env
    >>>
    >>> rpaths = detect_r_paths(prefer_system=True)
    >>>
    >>> env = build_clean_r_env(
    ...     r_home=rpaths.r_home,
    ...     r_user_lib=rpaths.r_user_lib,
    ... )
    >>>
    >>> subprocess.run(
    ...     [str(rpaths.rscript), "script.R"],
    ...     env=env,
    ... )

This ensures that the R script runs in a clean, version-consistent environment,
independent of any previously loaded rpy2 session.

Limitations
-----------
- System R detection is currently tailored to Windows installations.
- Does not manage package installation; assumes required packages are already installed.
- Does not validate the existence of the user library directory (can be added if needed).

Intended use within PyxCybSim
-----------------------------
This module underpins the execution of R-based pharmacokinetic workflows
(e.g., PKNCA) from Python, ensuring consistency across:

- Jupyter notebooks
- batch simulations
- hybrid Python–R pipelines

and avoiding subtle inconsistencies introduced by mixed R contexts.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence


__all__ = [
    "RPathDetectionError",
    "RPaths",
    "RscriptTimeoutError",
    "build_clean_r_env",
    "build_expected_windows_r_user_lib",
    "detect_r_lib_paths",
    "detect_r_paths",
    "detect_rscript",
    "detect_r_user_lib",
    "detect_r_version",
    "detect_system_rscript",
    "infer_r_home_from_rscript",
    "resolve_preferred_r_lib",
]


class RPathDetectionError(RuntimeError):
    """Raised when R system paths cannot be detected or validated."""


class RscriptTimeoutError(RPathDetectionError):
    """Raised when an `Rscript -e` detection call does not finish in time.

    A subclass, so callers catching `RPathDetectionError` keep working, while a
    caller that must tell "R did not answer" apart from "R is absent" can.
    """


#: Upper bound for one `Rscript -e` detection call, in seconds.
RSCRIPT_EXPR_TIMEOUT_SECONDS = 30


@dataclass(frozen=True, slots=True)
class RPaths:
    """
    Resolved R execution context.

    Attributes
    ----------
    rscript
        Path to the selected Rscript executable.
    r_home
        R home directory reported by that Rscript.
    r_version_major_minor
        Active R major.minor version for that Rscript.
    r_user_lib
        Coherent user library path associated with that Rscript version.
    r_lib_paths
        Active library paths reported by `.libPaths()` for that Rscript.
    """

    rscript: Path
    r_home: Path
    r_version_major_minor: tuple[int, int]
    r_user_lib: Path | None
    r_lib_paths: tuple[Path, ...]


_VERSION_RE = re.compile(r"^R-(\d+)\.(\d+)\.(\d+)$")


def _parse_r_version_from_dirname(name: str) -> tuple[int, int, int] | None:
    """
    Parse folder names like 'R-4.5.3' into a sortable version tuple.
    """
    match = _VERSION_RE.match(name)
    if match is None:
        return None
    return tuple(int(x) for x in match.groups())


def _run_rscript_expr(
    rscript: Path,
    expr: str,
    *,
    env: Mapping[str, str] | None = None,
) -> str:
    """
    Execute `Rscript -e <expr>` and return stdout stripped.

    Bounded by `RSCRIPT_EXPR_TIMEOUT_SECONDS`; a timeout raises
    `RscriptTimeoutError`, which is an `RPathDetectionError`.
    """
    resolved_env = dict(env) if env is not None else None
    try:
        result = subprocess.run(
            [str(rscript), "-e", expr],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=resolved_env,
            timeout=RSCRIPT_EXPR_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise RscriptTimeoutError(
            f"Timed out after {RSCRIPT_EXPR_TIMEOUT_SECONDS} s running {rscript}\n"
            f"Expression:\n{expr}"
        ) from exc
    if result.returncode != 0:
        raise RPathDetectionError(
            f"Failed running {rscript}\n"
            f"Expression:\n{expr}\n"
            f"STDERR:\n{result.stderr}"
        )
    return result.stdout.strip()


def _normalize_r_path_string(path_str: str) -> str:
    """
    Prepare a path string to be safely embedded into an R string literal.
    """
    return path_str.replace("\\", "/")


def infer_r_home_from_rscript(rscript: Path) -> Path:
    """
    Ask the selected Rscript for its R_HOME.
    """
    out = _run_rscript_expr(
        rscript,
        r'cat(normalizePath(R.home(), winslash="/", mustWork=FALSE))',
    )
    if not out:
        raise RPathDetectionError(f"Empty R_HOME reported by {rscript}")
    return Path(out)


def detect_r_version(rscript: Path) -> tuple[int, int]:
    """
    Return the active R major.minor version for the selected Rscript.
    """
    out = _run_rscript_expr(
        rscript,
        r'cat(paste0(R.version$major, ".", strsplit(R.version$minor, "\\.")[[1]][1]))',
    ).strip()
    if not out:
        raise RPathDetectionError(f"Empty R version reported by {rscript}")

    parts = out.split(".")
    if len(parts) != 2:
        raise RPathDetectionError(f"Unexpected R version format {out!r} from {rscript}")

    return int(parts[0]), int(parts[1])


def build_expected_windows_r_user_lib(
    r_version: tuple[int, int],
    *,
    user_home: Path | None = None,
) -> Path:
    """
    Build the default Windows user library path matching an R major.minor version.

    Example
    -------
    C:/Users/<user>/AppData/Local/R/win-library/4.5
    """
    major, minor = r_version
    home = user_home if user_home is not None else Path.home()
    return home / "AppData" / "Local" / "R" / "win-library" / f"{major}.{minor}"


def detect_r_user_lib(
    rscript: Path,
    r_version: tuple[int, int],
) -> Path | None:
    """
    Detect a coherent R user library for the selected Rscript.

    Policy
    ------
    1. Query R_LIBS_USER from R.
    2. If any configured path matches the active R major.minor expected user library,
       return its normalized value.
    3. Otherwise return the default expected Windows user library for that version.

    Notes
    -----
    - R_LIBS_USER may be stale or point to another R version.
    - R_LIBS_USER may contain multiple paths separated by ';' on Windows.
    """
    configured = _run_rscript_expr(rscript, r'cat(Sys.getenv("R_LIBS_USER"))').strip()
    expected = build_expected_windows_r_user_lib(r_version)

    if configured:
        raw_parts = [part.strip() for part in configured.split(";") if part.strip()]
        for raw_part in raw_parts:
            normalized_part = _normalize_r_path_string(raw_part)
            out = _run_rscript_expr(
                rscript,
                rf'cat(normalizePath("{normalized_part}", winslash="/", mustWork=FALSE))',
            ).strip()
            if not out:
                continue

            candidate = Path(out)
            try:
                if candidate.resolve(strict=False) == expected.resolve(strict=False):
                    return candidate
            except OSError:
                # Extremely defensive fallback; keep checking other candidates.
                pass

    return expected


def detect_r_lib_paths(rscript: Path) -> tuple[Path, ...]:
    """
    Detect all active R library paths for the selected Rscript.
    """
    out = _run_rscript_expr(
        rscript,
        r'cat(normalizePath(.libPaths(), winslash="/", mustWork=FALSE), sep="\n")',
    )
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    return tuple(Path(line) for line in lines)


def resolve_preferred_r_lib(rpaths: RPaths) -> Path | None:
    """
    Resolve the preferred R library to expose in a subprocess environment.

    Priority
    --------
    1. r_user_lib if defined and exists
    2. first active library path from .libPaths()
    3. None
    """
    if rpaths.r_user_lib is not None and rpaths.r_user_lib.exists():
        return rpaths.r_user_lib

    if rpaths.r_lib_paths:
        return rpaths.r_lib_paths[0]

    return None


def _validate_rscript(rscript: Path) -> tuple[Path, Path]:
    """
    Validate that a candidate Rscript exists and can report R_HOME.

    Returns
    -------
    tuple[Path, Path]
        (resolved_rscript, reported_r_home)
    """
    resolved = rscript.expanduser().resolve()
    if not resolved.is_file():
        raise RPathDetectionError(f"Rscript does not exist: {resolved}")

    r_home = infer_r_home_from_rscript(resolved)
    if not r_home.exists():
        raise RPathDetectionError(
            f"Rscript is executable but reported non-existing R_HOME: {r_home}"
        )

    return resolved, r_home


def _collect_system_r_candidates() -> list[tuple[tuple[int, int, int], Path]]:
    """
    Collect candidate Rscript executables from standard Windows system installs.

    Candidates are searched under:
    - C:\\Program Files\\R
    - C:\\Program Files (x86)\\R

    Highest version is returned first.
    """
    candidates: list[tuple[tuple[int, int, int], Path]] = []
    bases = [
        Path(r"C:\Program Files\R"),
        Path(r"C:\Program Files (x86)\R"),
    ]

    for base in bases:
        if not base.is_dir():
            continue

        for subdir in base.iterdir():
            if not subdir.is_dir():
                continue

            version = _parse_r_version_from_dirname(subdir.name)
            if version is None:
                continue

            direct = subdir / "bin" / "Rscript.exe"
            x64 = subdir / "bin" / "x64" / "Rscript.exe"

            if x64.is_file():
                candidates.append((version, x64))
            elif direct.is_file():
                candidates.append((version, direct))

    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates


def detect_system_rscript() -> Path:
    """
    Detect a valid system Rscript on Windows, preferring the newest installed version.
    """
    errors: list[str] = []
    timed_out = False

    for _version, candidate in _collect_system_r_candidates():
        try:
            resolved, r_home = _validate_rscript(candidate)

            r_home_lower = str(r_home).lower()
            is_system_install = (
                r"\program files\r" in r_home_lower
                or r"\program files (x86)\r" in r_home_lower
            )
            if not is_system_install:
                raise RPathDetectionError(
                    f"Candidate does not look like a system R installation: "
                    f"R_HOME={r_home}"
                )

            return resolved
        except Exception as exc:
            timed_out = timed_out or isinstance(exc, RscriptTimeoutError)
            errors.append(f"{candidate}: {exc}")

    detail = "\n".join(errors) if errors else "No standard Windows R installation found."
    # An installed R that did not answer is not the same as no R: keep the subtype
    # so callers that care can tell the two apart.
    error_type = RscriptTimeoutError if timed_out else RPathDetectionError
    raise error_type(
        "Could not locate a valid system Rscript.\n"
        f"{detail}"
    )


def detect_rscript(prefer_system: bool = True) -> Path:
    """
    Detect Rscript, optionally preferring a Windows system installation.

    Detection order
    ---------------
    If prefer_system=True:
        1. Standard system R installation
        2. RSCRIPT environment variable
        3. PATH

    If prefer_system=False:
        1. RSCRIPT environment variable
        2. PATH
        3. Standard system R installation
    """
    system_timeout: RscriptTimeoutError | None = None
    if prefer_system:
        try:
            return detect_system_rscript()
        except RscriptTimeoutError as exc:
            system_timeout = exc
        except RPathDetectionError:
            pass

    env_rscript = os.environ.get("RSCRIPT")
    if env_rscript:
        candidate = Path(env_rscript)
        resolved, _ = _validate_rscript(candidate)
        return resolved

    which = shutil.which("Rscript")
    if which:
        candidate = Path(which)
        resolved, _ = _validate_rscript(candidate)
        return resolved

    if not prefer_system:
        return detect_system_rscript()

    if system_timeout is not None:
        raise RscriptTimeoutError(
            "Could not locate a valid Rscript executable: the installed system R did not "
            "answer in time."
        ) from system_timeout
    raise RPathDetectionError("Could not locate a valid Rscript executable.")


def detect_r_paths(prefer_system: bool = True) -> RPaths:
    """
    Resolve the complete R execution context.

    Parameters
    ----------
    prefer_system
        If True, prefer a standard Windows system R installation over Rscript
        found in the current PATH (e.g. Conda environment shims).

    Returns
    -------
    RPaths
        Full resolved R context.
    """
    rscript = detect_rscript(prefer_system=prefer_system)
    r_home = infer_r_home_from_rscript(rscript)
    r_version = detect_r_version(rscript)
    r_user_lib = detect_r_user_lib(rscript, r_version)
    r_lib_paths = detect_r_lib_paths(rscript)

    return RPaths(
        rscript=rscript,
        r_home=r_home,
        r_version_major_minor=r_version,
        r_user_lib=r_user_lib,
        r_lib_paths=r_lib_paths,
    )


def build_clean_r_env(
    *,
    r_home: Path,
    r_user_lib: Path | None = None,
    extra_env: Mapping[str, str] | None = None,
    keep_from_parent: Sequence[str] = (
        "SYSTEMROOT",
        "COMSPEC",
        "WINDIR",
        "TEMP",
        "TMP",
        "PATHEXT",
        "NUMBER_OF_PROCESSORS",
        "PROCESSOR_IDENTIFIER",
        "PROCESSOR_ARCHITECTURE",
        "COMMONPROGRAMFILES",
        "COMMONPROGRAMFILES(X86)",
        "PROGRAMFILES",
        "PROGRAMFILES(X86)",
    ),
    append_parent_path: bool = False,
) -> dict[str, str]:
    """
    Build a clean environment for launching system Rscript from Python.

    This is intended to avoid contamination from an embedded R session
    previously initialized through rpy2.

    Parameters
    ----------
    r_home
        R home directory to force into the subprocess environment.
    r_user_lib
        Optional user library to expose as R_LIBS_USER.
    extra_env
        Additional environment variables to inject.
    keep_from_parent
        Parent environment keys preserved in the new environment.
    append_parent_path
        Whether to append the parent PATH after explicit R bin entries.
        Defaults to False to avoid reintroducing other R/Conda paths.

    Returns
    -------
    dict[str, str]
        Environment mapping suitable for subprocess.run(..., env=...).
    """
    parent = os.environ
    env: dict[str, str] = {}

    for key in keep_from_parent:
        value = parent.get(key)
        if value:
            env[key] = value

    env["R_HOME"] = str(r_home)

    r_bin = r_home / "bin"
    r_bin_x64 = r_bin / "x64"

    path_entries: list[str] = []
    if r_bin_x64.exists():
        path_entries.append(str(r_bin_x64))
    if r_bin.exists():
        path_entries.append(str(r_bin))

    if append_parent_path and parent.get("PATH"):
        path_entries.append(parent["PATH"])

    if path_entries:
        env["PATH"] = os.pathsep.join(path_entries)

    # Do not propagate possible contamination from rpy2 / embedded R.
    # We rebuild only what we want explicitly.
    for key in ("R_LIBS", "R_LIBS_SITE", "R_LIBS_USER", "R_PROFILE", "R_ENVIRON"):
        env.pop(key, None)

    if r_user_lib is not None:
        env["R_LIBS_USER"] = str(r_user_lib)

    if extra_env:
        env.update(extra_env)

    return env
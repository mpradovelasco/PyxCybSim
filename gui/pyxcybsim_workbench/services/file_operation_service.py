"""Controlled file-operation helpers for Workbench UI actions."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from core.config.paths import is_inside_installation


@dataclass(frozen=True)
class FileOperationResult:
    """Result of a user-triggered file operation."""

    ok: bool
    message: str
    path: Path
    target_path: Path | None = None


@dataclass(frozen=True)
class FileManagerRequest:
    """Request to reveal an artifact in the platform file manager."""

    path: Path
    argv: tuple[str, ...]


@dataclass(frozen=True)
class FileManagerLaunchResult:
    """Result of launching a file-manager reveal request."""

    ok: bool
    message: str
    argv: tuple[str, ...]


def build_reveal_in_file_manager_request(path: str | Path) -> FileManagerRequest:
    """Build a platform file-manager reveal command without launching it."""

    target = Path(path)
    if sys.platform.startswith("win"):
        argv = ("explorer.exe", str(target)) if target.is_dir() else ("explorer.exe", f"/select,{target}")
    elif sys.platform == "darwin":
        argv = ("open", "-R", str(target))
    else:
        argv = ("xdg-open", str(target.parent if target.parent else Path.cwd()))
    return FileManagerRequest(path=target, argv=argv)


def launch_file_manager_request(
    request: FileManagerRequest,
    *,
    launcher: Callable[[Iterable[str]], object] | None = None,
) -> FileManagerLaunchResult:
    """Launch a file-manager reveal request through an injectable boundary."""

    if launcher is None:
        import subprocess

        def launcher(argv: Iterable[str]) -> object:  # type: ignore[no-redef]
            return subprocess.Popen(tuple(argv))  # noqa: S603 - explicit user action

    if not request.path.exists():
        return FileManagerLaunchResult(
            ok=False,
            message=f"Cannot reveal missing file: {request.path}",
            argv=request.argv,
        )
    try:
        launcher(request.argv)
    except OSError as exc:
        return FileManagerLaunchResult(
            ok=False,
            message=f"Reveal in file manager failed: {exc}",
            argv=request.argv,
        )
    return FileManagerLaunchResult(
        ok=True,
        message=f"Reveal requested: {request.path}",
        argv=request.argv,
    )


def rename_file(path: str | Path, new_name: str) -> FileOperationResult:
    """Rename one file within its current directory."""

    source = Path(path)
    if is_inside_installation(source):
        return FileOperationResult(False, "Installed files cannot be renamed from Workbench.", source)
    candidate_name = new_name.strip()
    if not candidate_name:
        return FileOperationResult(False, "Rename cancelled: empty file name.", source)
    if Path(candidate_name).name != candidate_name:
        return FileOperationResult(
            False,
            "Rename cancelled: use a file name, not a path.",
            source,
        )
    if not source.exists():
        return FileOperationResult(False, f"Rename failed; file is missing: {source}", source)
    target = source.with_name(candidate_name)
    if target == source:
        return FileOperationResult(True, f"Name unchanged: {source.name}", source, target)
    if target.exists():
        return FileOperationResult(False, f"Rename failed; target exists: {target}", source, target)
    try:
        source.rename(target)
    except OSError as exc:
        return FileOperationResult(False, f"Rename failed: {exc}", source, target)
    return FileOperationResult(True, f"Renamed {source.name} to {target.name}.", source, target)


def delete_file(path: str | Path) -> FileOperationResult:
    """Delete one file after the caller has obtained user confirmation."""

    source = Path(path)
    if is_inside_installation(source):
        return FileOperationResult(False, "Installed files cannot be deleted from Workbench.", source)
    if not source.exists():
        return FileOperationResult(False, f"Delete skipped; file is already missing: {source}", source)
    if not source.is_file():
        return FileOperationResult(False, f"Delete skipped; not a file: {source}", source)
    try:
        source.unlink()
    except OSError as exc:
        return FileOperationResult(False, f"Delete failed: {exc}", source)
    return FileOperationResult(True, f"Deleted file: {source}", source)


def copy_path_text(path: str | Path) -> str:
    """Return a stable text representation for clipboard copy actions."""

    return str(Path(path))

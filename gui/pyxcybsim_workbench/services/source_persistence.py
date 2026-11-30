"""Revision-checked publication for Workbench's editable text sources."""

from __future__ import annotations

import os
import re
from codecs import BOM_UTF8
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from core.config.paths import is_inside_installation

from . import a1_windows_files as files
from .source_status import SourceStatus, classify_source_status

MAX_SOURCE_PREVIEW_BYTES = 1_000_000


class SourceFormatError(ValueError):
    """The text editor cannot preserve the file's byte representation."""


@dataclass(frozen=True)
class SourceRevision:
    directories: tuple[tuple[int, int], ...]
    identity: tuple[int, int]
    data: bytes

    @property
    def digest(self) -> str:
        return sha256(self.data).hexdigest()


class SourceConflict(OSError):
    def __init__(self, current: SourceRevision):
        super().__init__("File changed on disk.")
        self.current = current


class SourcePublicationError(OSError):
    def __init__(self, message: str, *recovery_paths: Path | None):
        retained = "\n".join(str(path) for path in recovery_paths if path is not None)
        if retained:
            message += "\nRecovery files:\n" + retained
        super().__init__(message)


def _format(data: bytes) -> tuple[str, str, bytes]:
    bom = BOM_UTF8 if data.startswith(BOM_UTF8) else b""
    try:
        text = data[len(bom):].decode("utf-8")
    except UnicodeDecodeError as error:
        raise SourceFormatError("Invalid UTF-8. Use a byte-preserving external editor.") from error
    endings = set(re.findall(r"\r\n|\r|\n", text))
    if len(endings) > 1 or "\u2029" in text:
        raise SourceFormatError(
            "This editor cannot preserve the file's line breaks. Use a byte-preserving external editor."
        )
    return text.replace("\r\n", "\n").replace("\r", "\n"), next(iter(endings), os.linesep), bom


def editor_text(data: bytes) -> str:
    return _format(data)[0]


def _local_path(path: Path) -> Path:
    path = path.absolute()
    if any(":" in part for part in path.parts[1:]):
        raise OSError("Alternate file streams cannot be saved here.")
    return path


def _recovery_prefix(path: Path) -> str:
    return f".source-{path.name[:64]}-{sha256(os.fsencode(path.name)).hexdigest()[:12]}-"


def recovery_files(path: Path) -> tuple[Path, ...]:
    """Report related artifacts, without treating any of them as safe to restore."""
    prefix = _recovery_prefix(path)
    try:
        return tuple(sorted(
            candidate for candidate in path.parent.iterdir()
            if candidate.name.startswith(prefix) and candidate.suffix in {".backup", ".pending"}
        ))
    except OSError:
        return ()


def read_source_revision(path: Path, maximum: int = MAX_SOURCE_PREVIEW_BYTES) -> SourceRevision:
    path = _local_path(path)
    with files.pinned_directories(path.parent) as directories, files.open_revision(path) as original:
        files.require_ntfs(original)
        (identity, _), data = files.read_revision(path, original, maximum)
        files.require_plain_file(original)
    return SourceRevision(directories, identity, data)


def save_source_text(
    path: Path, expected: SourceRevision, draft: str, *, project_root: Path | None = None,
) -> tuple[SourceRevision, Path | None]:
    """Publish a complete UTF-8 draft only against the accepted disk revision."""
    path = _local_path(path)
    with files.pinned_directories(path.parent) as directories:
        status = classify_source_status(path, project_root=project_root).status
        if is_inside_installation(path) or status not in {
            SourceStatus.SOURCE, SourceStatus.DETACHED, SourceStatus.UNKNOWN,
        }:
            raise OSError("Save is disabled for this protected artifact.")
        with files.open_revision(path, movable=True) as original:
            files.require_ntfs(original)
            maximum = max(MAX_SOURCE_PREVIEW_BYTES, len(expected.data))
            (identity, _), current = files.read_revision(path, original, maximum)
            files.require_plain_file(original)
            if SourceRevision(directories, identity, current) != expected:
                raise SourceConflict(SourceRevision(directories, identity, current))
            _, newline, bom = _format(current)
            try:
                data = bom + draft.replace("\n", newline).encode("utf-8")
            except UnicodeEncodeError as error:
                raise SourceFormatError("The draft contains text that cannot be saved as UTF-8.") from error
            return _publish(path, directories, original, data)


def _publish(
    path: Path, directories: tuple[tuple[int, int], ...], original: int, data: bytes,
) -> tuple[SourceRevision, Path | None]:
    # Keep both names attributable even for long source file names.
    prefix = _recovery_prefix(path) + uuid4().hex
    pending = path.with_name(prefix + ".pending")
    backup = path.with_name(prefix + ".backup")
    with files.open_staging(pending) as staged:
        try:
            files.copy_dacl(original, staged, require_same_owner=True)
            files.write_verified_staging(staged, data)
            stat = os.fstat(staged)
            if not stat.st_ino:
                raise OSError("No stable identity for the staged source.")
            revision = SourceRevision(directories, (stat.st_dev, stat.st_ino), data)
            files.publish_staging(staged, path, original=original, backup=backup, verify_original=True)
        except files.PublishError as error:
            if error.backup is not None:
                raise SourcePublicationError(
                    "Publication could not complete. Inspect the destination before recovering either file.",
                    backup, pending,
                ) from error
            raise SourcePublicationError(
                "Publication failed. The original was restored.", _discard(staged, pending),
            ) from error
        except OSError as error:
            raise SourcePublicationError(str(error), _discard(staged, pending)) from error
        return revision, _discard(original, backup)


def _discard(handle: int, path: Path) -> Path | None:
    try:
        files.discard_staging(handle)
    except OSError:
        return path
    return None

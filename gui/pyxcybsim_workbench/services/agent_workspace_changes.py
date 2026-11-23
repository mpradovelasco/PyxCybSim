"""Review and restore explicitly scoped Workbench agent edits on Windows."""

from __future__ import annotations

import os
from contextlib import ExitStack
from uuid import uuid4

from core.llm._codex_workspace import MAX_FILE_BYTES, review_path

from . import a1_windows_files as files


def read_pinned_revision(path, *, grant=None, inspect_undo_metadata=False):
    """Hold Windows directory and file handles before reading review content."""
    try:
        with files.pinned_directories(path.parent):
            if grant is not None:
                review_path(grant.directory(), path.relative_to(grant.root))
            with files.open_revision(path) as handle:
                ((device, inode), modified), data = files.read_revision(path, handle, MAX_FILE_BYTES)
                if inspect_undo_metadata:
                    try:
                        files.require_plain_file(handle)
                    except OSError:
                        return data, None
    except FileNotFoundError:
        if grant is not None:
            grant.directory()
        return None, None
    return data, (device, inode, modified)


def restore_change(grant, change, *, require_plain=False):
    """Restore one saved byte revision. Preserve competing revisions and backups."""
    if not grant.writable:
        raise ValueError("agent_workspace_read_only")
    path = review_path(grant.directory(), change.path)
    with files.pinned_directories(path.parent), ExitStack() as opened:
        review_path(grant.directory(), change.path)
        original = None
        if change.after is None:
            try:
                path.lstat()
            except FileNotFoundError:
                pass
            else:
                raise RevisionConflict("agent_revision_conflict")
        else:
            try:
                original = opened.enter_context(files.open_revision(path, movable=True))
            except FileNotFoundError:
                raise RevisionConflict("agent_revision_conflict") from None
            ((device, inode), modified), current = files.read_revision(path, original, MAX_FILE_BYTES)
            if current != change.after or (device, inode, modified) != change.after_revision:
                raise RevisionConflict("agent_revision_conflict")
            if require_plain:
                files.require_plain_file(original)

        if change.before is None:
            files.discard_staging(original)
            return None

        nonce = uuid4().hex
        staged_path = path.with_name(f".a1-{nonce}.pending")
        backup = path.with_name(f".a1-{nonce}.backup")
        staged = opened.enter_context(files.open_staging(staged_path))
        moved = False
        try:
            if original is not None:
                files.copy_dacl(original, staged)
            with os.fdopen(staged, "r+b", closefd=False) as stream:
                stream.write(change.before)
                stream.flush()
                os.fsync(stream.fileno())
            if original is not None:
                files.move_exclusive(original, backup)
                moved = True
            files.move_exclusive(staged, path)
        except OSError:
            retained_backup = retained_staging = None
            if moved:
                try:
                    files.move_exclusive(original, path)
                except OSError:
                    retained_backup = backup
            try:
                files.discard_staging(staged)
            except OSError:
                retained_staging = staged_path
            if retained_backup is not None or retained_staging is not None:
                raise RecoveryConflict(retained_backup, retained_staging) from None
            raise
        if moved:
            try:
                files.discard_staging(original)
            except OSError:
                return backup
    return None


class RevisionConflict(ValueError):
    """The saved revision can no longer be restored automatically."""


class RecoveryConflict(OSError):
    def __init__(self, backup, staging):
        self.backup = backup
        self.staging = staging
        super().__init__("agent_restore_backup_retained")

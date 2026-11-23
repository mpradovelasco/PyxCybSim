"""Bounded, local review of files selected for an agent edit session."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path, PureWindowsPath
from re import fullmatch

MAX_FILES = 128
MAX_FILE_BYTES = 1024 * 1024
MAX_SNAPSHOT_BYTES = 8 * MAX_FILE_BYTES
_EXCLUDED = {".git", ".env", ".venv", ".codex", ".pyxcybsim", "__pycache__", "node_modules",
             ".pytest_cache", ".ssh", ".aws", ".azure", "credentials.json", "auth.json"}


@dataclass(frozen=True)
class FileChange:
    path: Path
    before: bytes | None
    after: bytes | None
    after_revision: tuple | None

    @property
    def diff(self) -> str:
        try:
            before = [] if self.before is None else self.before.decode("utf-8").splitlines(keepends=True)
            after = [] if self.after is None else self.after.decode("utf-8").splitlines(keepends=True)
        except UnicodeError:
            return ""
        return "".join(
            line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
            for line in unified_diff(before, after, str(self.path) if self.before is not None else "/dev/null",
                                     str(self.path) if self.after is not None else "/dev/null")
        )


def review_path(root, relative):
    """Accept only explicit local review paths, including expected absences."""
    relative = Path(relative)
    if (not relative.parts or relative.anchor or any(
            part in {os.curdir, os.pardir} or ":" in part or part.endswith((" ", "."))
            or PureWindowsPath(part).is_reserved()
            or part.lower() in _EXCLUDED or part.lower().startswith(".env.")
            or Path(part).suffix.lower() in {".pem", ".key", ".pfx"}
            for part in relative.parts)):
        raise ValueError("unsafe_codex_review_path")
    path = root / relative
    for component in (*reversed(path.parents), path):
        try:
            info = component.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("unsafe_codex_review_link")
    if path.resolve() != path:
        raise ValueError("unsafe_codex_review_path")
    return path


def read_review_file(path):
    """Return the saved bytes and handle-based revision, or two absent values."""
    try:
        prior = path.lstat()
    except FileNotFoundError:
        return None, None
    if not stat.S_ISREG(prior.st_mode) or prior.st_nlink != 1:
        raise ValueError("unsafe_codex_review_file")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if _identity(opened) != _identity(prior):
            raise OSError("codex_review_file_changed")
        data = stream.read(MAX_FILE_BYTES + 1)
        if _revision(os.fstat(stream.fileno())) != _revision(opened) or _revision(path.lstat()) != _revision(prior):
            raise OSError("codex_review_file_changed")
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("codex_review_file_limit")
    return data, (opened.st_dev, opened.st_ino, opened.st_mtime_ns)


def _identity(info):
    return info.st_dev, info.st_ino, info.st_nlink


def _revision(info):
    # On Windows stat() and fstat() can source timestamps differently.
    return _identity(info), info.st_size, info.st_mtime_ns, info.st_ctime_ns


class WorkspaceReview:
    """Observe host-approved paths before and after a tool or turn."""

    def __init__(self, grant, paths, *, reader=read_review_file):
        self._grant = grant
        self.paths = tuple(dict.fromkeys(Path(path) for path in paths))
        self._reader = reader
        if not self.paths or len(self.paths) > MAX_FILES:
            raise ValueError("codex_review_scope_limit")
        self._before = self._snapshot()
        self._patch_revisions = {}

    def record_patch(self, item):
        """Corroborate a completed patch against the baseline and a pinned read."""
        edits = item.get("changes")
        if not isinstance(edits, list) or len(edits) > MAX_FILES:
            return
        root = self._grant.directory()
        for edit in edits:
            if not isinstance(edit, dict) or not isinstance(edit.get("path"), str):
                continue
            path = Path(edit["path"])
            if path.is_absolute():
                if not path.is_relative_to(root):
                    continue
                path = path.relative_to(root)
            kind, diff = edit.get("kind"), edit.get("diff")
            if isinstance(kind, dict) and isinstance(kind.get("move_path"), str):
                destination = Path(kind["move_path"])
                if destination.is_absolute() and destination.is_relative_to(root):
                    destination = destination.relative_to(root)
                if destination in self._before:
                    self._patch_revisions[destination] = None
            if path not in self._before:
                continue
            first = path not in self._patch_revisions
            self._patch_revisions[path] = None
            if not first or item.get("status") != "completed":
                continue
            if not isinstance(kind, dict) or not isinstance(diff, str) or len(diff) > MAX_FILE_BYTES:
                continue
            before, before_revision = self._before[path]
            try:
                after, revision = self._reader(review_path(root, path))
                if after is None or revision is None:
                    continue
                if kind.get("type") == "add" and before is None and diff.encode("utf-8") == after:
                    self._patch_revisions[path] = revision, sha256(after).digest()
                elif (kind.get("type") == "update" and kind.get("move_path") is None and before is not None
                      and before_revision is not None
                      and _replay_diff(before, diff) == after):
                    self._patch_revisions[path] = revision, sha256(after).digest()
            except (OSError, UnicodeError, ValueError):
                continue

    def verified_changes(self, changes):
        return frozenset(change.path for change in changes if change.after_revision is not None
                         and change.after is not None and self._patch_revisions.get(change.path)
                         == (change.after_revision, sha256(change.after).digest()))

    def _snapshot(self):
        root = self._grant.directory()
        total = 0
        result = {}
        for relative in self.paths:
            data, revision = self._reader(review_path(root, relative))
            if data is not None:
                total += len(data)
                if total > MAX_SNAPSHOT_BYTES:
                    raise ValueError("codex_review_snapshot_limit")
            result[relative] = data, revision
        return result

    def changes(self) -> tuple[FileChange, ...]:
        after = self._snapshot()
        return tuple(FileChange(path, self._before[path][0], *after[path]) for path in self.paths
                     if self._before[path][0] != after[path][0])

    def inspect_changes(self) -> tuple[tuple[FileChange, ...], tuple[Path, ...]]:
        """Keep verified changes when some paths cannot be reviewed within bounds."""
        root = self._grant.directory()
        changes, incomplete = [], []
        total = 0
        for relative in self.paths:
            try:
                data, revision = self._reader(review_path(root, relative))
            except (OSError, ValueError):
                incomplete.append(relative)
                continue
            size = len(data) if data is not None else 0
            if total + size > MAX_SNAPSHOT_BYTES:
                incomplete.append(relative)
                continue
            total += size
            before = self._before[relative][0]
            if before != data:
                changes.append(FileChange(relative, before, data, revision))
        return tuple(changes), tuple(incomplete)


def _replay_diff(before, diff):
    """Replay the supported unified hunk subset exactly. No offset or fuzzy match."""
    if b"\r" in before or "\r" in diff or not diff.endswith("\n"):
        raise ValueError("unsupported_patch_line_endings")
    original = before.splitlines(keepends=True)
    lines = diff.splitlines(keepends=True)
    if len(lines) >= 2 and lines[0].startswith("--- ") and lines[1].startswith("+++ "):
        lines = lines[2:]
    output = []
    cursor = index = 0
    while index < len(lines):
        match = fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\r\n]*\n", lines[index])
        if match is None:
            raise ValueError("unsupported_patch_hunk")
        old, old_count, new, new_count = match.groups()
        old_count, new_count = int(old_count or 1), int(new_count or 1)
        start = int(old) - bool(old_count)
        if not cursor <= start <= len(original):
            raise ValueError("patch_input_offset")
        output.extend(original[cursor:start])
        cursor = start
        if len(output) != int(new) - bool(new_count):
            raise ValueError("patch_output_offset")
        index += 1
        consumed = emitted = 0
        while index < len(lines) and not lines[index].startswith("@@ "):
            marker, payload = lines[index][0], lines[index][1:].encode("utf-8")
            if marker not in {" ", "+", "-"}:
                raise ValueError("unsupported_patch_line")
            if marker != "+":
                if cursor >= len(original) or original[cursor] != payload:
                    raise ValueError("patch_context_mismatch")
                cursor += 1
                consumed += 1
            if marker != "-":
                output.append(payload)
                emitted += 1
            index += 1
        if (consumed, emitted) != (old_count, new_count):
            raise ValueError("patch_count_mismatch")
    if not lines:
        raise ValueError("empty_patch")
    return b"".join((*output, *original[cursor:]))

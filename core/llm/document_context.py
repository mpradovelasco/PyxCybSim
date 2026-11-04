"""Bounded inert UTF-8 acquisition and explicit document coverage plans.

No discovery, provider calls, persistence, normalization or permission grants.
Offsets are Unicode characters; byte/hash identity is independently captured.
"""
from __future__ import annotations

import codecs
import hashlib
import os
from dataclasses import dataclass


class DocumentError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class CapturedText:
    raw_hash: str
    text_hash: str
    byte_count: int
    total_characters: int
    selections: tuple[str, ...]
    # Sparse UTF-8 decoder checkpoints, not arbitrary seekable codepoint starts.
    checkpoints: tuple[tuple[int, int], ...]


def capture(path, ranges, *, byte_limit, selection_limit, cancellation=None):
    """Hash once and retain only selected ranges. Working buffer is 64 KiB.

    Validate the complete source, including unselected UTF-8/control content.
    Exact full hashes, not stat metadata, establish freshness on later checks.
    """
    if not ranges or any(type(a) is not int or a < 0 or
            (b is not None and (type(b) is not int or b <= a)) for a, b in ranges):
        raise DocumentError("invalid_explicit_attachment_range")
    if any(b is not None and b - a > selection_limit for a, b in ranges):
        raise DocumentError("attachment_selection_limit")
    buffers = [[] for _ in ranges]
    sizes = [0] * len(ranges)
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    digest = hashlib.sha256()
    count = position = 0
    checkpoints = [(0, 0)]
    with path.open("rb", buffering=0) as stream:
        before = os.fstat(stream.fileno())
        if before.st_size > byte_limit:
            raise DocumentError("attachment_file_size_limit")
        while True:
            if cancellation is not None and cancellation.cancelled:
                raise DocumentError("cancelled")
            block = stream.read(min(65536, byte_limit + 1 - count))
            if count + len(block) > byte_limit:
                raise DocumentError("attachment_file_size_limit")
            digest.update(block)
            count += len(block)
            try:
                text = decoder.decode(block, final=not block)
            except UnicodeError:
                raise DocumentError("attachment_invalid_utf8") from None
            if any(ord(ch) < 32 and ch not in "\r\n\t" for ch in text):
                raise DocumentError("binary_attachment_rejected")
            for index, (start, end) in enumerate(ranges):
                part = text[max(0, start - position):max(0, (position + len(text) if end is None else end) - position)]
                sizes[index] += len(part)
                if sizes[index] > selection_limit:
                    raise DocumentError("attachment_selection_limit")
                if part:
                    buffers[index].append(part)
            position += len(text)
            # Byte position includes pending decoder bytes: recorded explicitly
            # for diagnosis, never used as an unchecked seek offset.
            checkpoints.append((count - len(decoder.getstate()[0]), position))
            if not block:
                break
        after = os.fstat(stream.fileno())
    if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
            != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
            or count != before.st_size):
        raise DocumentError("attachment_changed_select_again")
    if any(not a < (position if b is None else b) <= position for a, b in ranges):
        raise DocumentError("invalid_explicit_attachment_range")
    # Exact UTF-8 decoding and no normalization means both byte hashes coincide.
    return CapturedText(digest.hexdigest(), digest.hexdigest(), count, position,
        tuple("".join(parts) for parts in buffers), tuple(checkpoints))


@dataclass(frozen=True, slots=True)
class DocumentSelectionPlan:
    """Coverage of explicit character ranges, not scientific verification."""
    source_hash: str
    total_characters: int
    ranges: tuple[tuple[int, int], ...]
    strategy: str

    def __post_init__(self):
        if (self.strategy not in {"full", "excerpt", "retrieved", "staged"}
                or not self.source_hash or self.total_characters <= 0
                or not self.ranges or len(self.ranges) > 64):
            raise DocumentError("invalid_document_plan")
        cursor = 0
        for start, end in self.ranges:
            if not cursor <= start < end <= self.total_characters:
                raise DocumentError("invalid_document_plan_range")
            cursor = end
        if self.strategy in {"full", "staged"} and not self.complete:
            raise DocumentError("incomplete_document_plan")

    @property
    def complete(self):
        cursor = 0
        for start, end in self.ranges:
            if start != cursor:
                return False
            cursor = end
        return cursor == self.total_characters

    def coverage(self, completed=()):
        """Only accepted, exact stages count; partial retrieval stays partial."""
        if any(type(index) is not int or not 0 <= index < len(self.ranges) for index in completed):
            raise DocumentError("invalid_completed_stage")
        count = sum(self.ranges[i][1] - self.ranges[i][0] for i in set(completed))
        return count, self.total_characters


def staged_plan(captured, *, characters=64_000):
    if type(characters) is not int or not 64 <= characters <= 512_000:
        raise DocumentError("invalid_stage_size")
    ranges = tuple((start, min(start + characters, captured.total_characters))
        for start in range(0, captured.total_characters, characters))
    return DocumentSelectionPlan(captured.raw_hash, captured.total_characters, ranges, "staged")

"""Run optional public PDF extraction in a disposable, bounded parser process."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from contextlib import suppress
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from queue import Empty, Queue
from threading import BoundedSemaphore, Thread
from time import monotonic

from .research import ResearchError, ResearchSection, ResearchSource
from .research_pdf_worker import (
    PAGE_CHARACTERS,
    PAGE_LIMIT,
    PARSER_VERSION,
    PDF_BYTES,
    PDF_MAX_BYTES,
    PDF_MAX_PAGES,
    PDF_MAX_REPLY_BYTES,
    REPLY_BYTES,
)
from .research_settings import PDFLimits

PDF_MEDIA = "application/pdf"
_HEADER = re.compile(rb"^%PDF-(?:1\.[0-7]|2\.0)[\r\n]")
_WORKERS = BoundedSemaphore(2)
_WORKER_SECONDS = 4.0
_ERRORS = frozenset({
    "research_pdf_encrypted",
    "research_pdf_external_content_blocked",
    "research_pdf_malformed",
    "research_pdf_parser_unavailable",
    "research_pdf_range_invalid",
    "research_pdf_resource_limit",
    "research_response_too_large",
})


@dataclass(frozen=True, slots=True)
class PDFPage:
    page_number: int
    text: str
    truncated: bool


@dataclass(frozen=True, slots=True)
class PDFExtraction:
    source: ResearchSource
    first_page: int
    last_page: int
    pages: tuple[PDFPage, ...]
    omissions: tuple[str, ...]
    blank_pages: tuple[int, ...]
    omitted_pages: tuple[int, ...]

    @property
    def character_count(self):
        return sum(len(page.text) for page in self.pages)

    @property
    def complete(self):
        return not (self.blank_pages or self.omitted_pages or any(page.truncated for page in self.pages))


def pdf_parser_available():
    try:
        return version("pypdf") == PARSER_VERSION
    except PackageNotFoundError:
        return False


def _start_worker(*args):
    environment = {key: val for key, val in os.environ.items()
                   if key.upper() in {"SYSTEMROOT", "SYSTEMDRIVE", "WINDIR"}}
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    return subprocess.Popen(
        [sys.executable, "-I", "-B", "-m", "core.llm.research_pdf_worker", *map(str, args)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        env=environment, cwd=os.path.dirname(sys.executable), creationflags=flags,
    )


def _exchange(process, body, *, deadline, cancelled, reply_bytes=REPLY_BYTES):
    replies = Queue(maxsize=1)

    def send():
        with suppress(OSError), process.stdin as stream:
            stream.write(body)

    def receive():
        try:
            with process.stdout as stream:
                output = stream.read(reply_bytes + 1)
            if len(output) <= reply_bytes and process.wait() == 0:
                replies.put_nowait(output)
                return
        except OSError:
            pass
        replies.put_nowait(None)

    writer = Thread(target=send, name="research-pdf-input", daemon=True)
    reader = Thread(target=receive, name="research-pdf-output", daemon=True)
    try:
        writer.start()
        reader.start()
        while True:
            if cancelled():
                raise ResearchError("research_cancelled")
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise ResearchError("research_pdf_timeout")
            try:
                output = replies.get(timeout=min(remaining, .025))
            except Empty:
                continue
            if cancelled():
                raise ResearchError("research_cancelled")
            if monotonic() >= deadline:
                raise ResearchError("research_pdf_timeout")
            if output is None:
                raise ResearchError("research_pdf_parser_failed")
            return output
    finally:
        if process.poll() is None:
            with suppress(ProcessLookupError):
                process.kill()
        process.wait(timeout=1)
        for thread, stream in ((writer, process.stdin), (reader, process.stdout)):
            if thread.ident is None:
                stream.close()
            else:
                thread.join(timeout=.05)


def _pages(raw, excerpt_limit):
    try:
        reply = json.loads(raw)
        if type(reply) is not dict:
            raise ValueError
        if set(reply) == {"error"} and reply["error"] in _ERRORS:
            raise ResearchError(reply["error"])
        if set(reply) != {"total", "pages"}:
            raise ValueError
        total, rows = reply["total"], reply["pages"]
        if type(total) is not int or not 0 < total <= 256 or type(rows) is not list:
            raise ValueError
        page_limit = min(total, PAGE_LIMIT)
        sections, previous = [], 0
        for page, text, truncated in rows:
            if (type(page) is not int or not previous < page <= page_limit
                    or type(text) is not str or not 0 < len(text) <= PAGE_CHARACTERS
                    or type(truncated) is not bool):
                raise ValueError
            sections.append(ResearchSection(
                f"PDF page {page}", text[:excerpt_limit], truncated or len(text) > excerpt_limit))
            previous = page
    except ResearchError:
        raise
    except (ValueError, TypeError, RecursionError):
        raise ResearchError("research_pdf_parser_failed") from None
    omissions = ["partial_document_capture", "pdf_text_layer_only"]
    if total > page_limit:
        omissions.append("pdf_additional_pages_omitted")
    if not sections:
        omissions.append("pdf_no_readable_text")
    elif len(sections) != page_limit:
        omissions.append("pdf_pages_without_text")
    return tuple(sections), tuple(omissions)


def _validate_pdf(body, max_bytes):
    if len(body) > max_bytes:
        raise ResearchError("research_response_too_large")
    if not _HEADER.match(body):
        raise ResearchError("research_pdf_signature_invalid")
    if not body.rstrip(b"\x00\t\n\f\r ").endswith(b"%%EOF"):
        raise ResearchError("research_pdf_malformed")


def _run_worker(body, *, cancelled, deadline, args=(), reply_bytes=REPLY_BYTES):
    if cancelled():
        raise ResearchError("research_cancelled")
    if not pdf_parser_available():
        raise ResearchError("research_pdf_parser_unavailable")
    if deadline <= monotonic():
        raise ResearchError("research_pdf_timeout")
    if not _WORKERS.acquire(blocking=False):
        raise ResearchError("research_pdf_resource_limit")
    try:
        return _exchange(_start_worker(*args), body, deadline=deadline, cancelled=cancelled, reply_bytes=reply_bytes)
    except (OSError, subprocess.SubprocessError):
        raise ResearchError("research_pdf_parser_failed") from None
    finally:
        _WORKERS.release()


def extract_pdf(body, *, excerpt_limit, cancelled, deadline):
    _validate_pdf(body, PDF_BYTES)
    reply = _run_worker(body, cancelled=cancelled, deadline=min(deadline, monotonic() + _WORKER_SECONDS))
    return _pages(reply, excerpt_limit)


def _read_reply(raw, keys):
    try:
        reply = json.loads(raw)
        if type(reply) is not dict:
            raise ValueError
        if set(reply) == {"error"} and reply["error"] in _ERRORS:
            raise ResearchError(reply["error"])
        if set(reply) != keys or type(reply["total"]) is not int or not 1 <= reply["total"] <= PDF_MAX_PAGES:
            raise ValueError
        return reply
    except ResearchError:
        raise
    except (ValueError, TypeError, RecursionError):
        raise ResearchError("research_pdf_parser_failed") from None


def inspect_pdf(body, *, limits: PDFLimits, cancelled, deadline):
    """Validate a complete downloaded PDF and count physical pages without extracting text."""
    _validate_pdf(body, limits.download_bytes)
    reply = _run_worker(body, cancelled=cancelled, deadline=min(deadline, monotonic() + limits.extraction_seconds),
                        args=("inspect",), reply_bytes=256)
    return _read_reply(reply, {"total"})["total"]


def extract_pdf_range(body, source, first_page, last_page, *, limits: PDFLimits, cancelled):
    """Extract only a selected inclusive range from a previously validated document."""
    total = source.pdf_page_count
    if (type(first_page) is not int or type(last_page) is not int or type(total) is not int
            or not 1 <= first_page <= last_page <= total):
        raise ResearchError("research_pdf_range_invalid")
    _validate_pdf(body, PDF_MAX_BYTES)
    raw = _run_worker(body, cancelled=cancelled, deadline=monotonic() + limits.extraction_seconds,
                      args=("extract", first_page, last_page, limits.max_pages, limits.max_characters),
                      reply_bytes=PDF_MAX_REPLY_BYTES)
    reply = _read_reply(raw, {"total", "pages"})
    pages = _read_pdf_range(reply, total, first_page, last_page, limits)
    blank = tuple(page.page_number for page in pages if not page.text)
    omitted = tuple(range(first_page + len(pages), last_page + 1))
    omissions = ["pdf_text_layer_only"]
    if last_page - first_page + 1 > limits.max_pages:
        omissions.append("pdf_page_limit_reached")
    if (first_page + len(pages) - 1 < min(last_page, first_page + limits.max_pages - 1)
            or any(page.truncated and len(page.text) < PAGE_CHARACTERS for page in pages)):
        omissions.append("pdf_character_limit_reached")
    if any(page.truncated and len(page.text) == PAGE_CHARACTERS for page in pages):
        omissions.append("pdf_page_text_truncated")
    if blank:
        omissions.append("pdf_pages_without_text")
    if not any(page.text for page in pages):
        omissions.append("pdf_no_readable_text")
    return PDFExtraction(source, first_page, last_page, pages, tuple(omissions), blank, omitted)


def _read_pdf_range(reply, total, first, last, limits):
    try:
        rows = reply["pages"]
        maximum = min(last - first + 1, limits.max_pages)
        if reply["total"] != total or type(rows) is not list or not 1 <= len(rows) <= maximum:
            raise ValueError
        pages = []
        characters = 0
        for expected, (page, text, truncated) in enumerate(rows, first):
            if (type(page) is not int or page != expected or type(text) is not str
                    or len(text) > PAGE_CHARACTERS or type(truncated) is not bool):
                raise ValueError
            pages.append(PDFPage(page, text, truncated))
            characters += len(text)
        if characters > limits.max_characters or (len(rows) < maximum and characters != limits.max_characters):
            raise ValueError
        return tuple(pages)
    except (TypeError, ValueError):
        raise ResearchError("research_pdf_parser_failed") from None

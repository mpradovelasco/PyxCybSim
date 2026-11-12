"""Run optional public PDF extraction in a disposable, bounded parser process."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from contextlib import suppress
from importlib.metadata import PackageNotFoundError, version
from queue import Empty, Queue
from threading import BoundedSemaphore, Thread
from time import monotonic

from .research import ResearchError, ResearchSection
from .research_pdf_worker import PAGE_CHARACTERS, PAGE_LIMIT, PARSER_VERSION, PDF_BYTES, REPLY_BYTES

PDF_MEDIA = "application/pdf"
_HEADER = re.compile(rb"^%PDF-(?:1\.[0-7]|2\.0)[\r\n]")
_WORKERS = BoundedSemaphore(2)
_WORKER_SECONDS = 4.0
_ERRORS = frozenset({
    "research_pdf_encrypted",
    "research_pdf_external_content_blocked",
    "research_pdf_malformed",
    "research_pdf_parser_unavailable",
    "research_pdf_resource_limit",
    "research_response_too_large",
})


def pdf_parser_available():
    try:
        return version("pypdf") == PARSER_VERSION
    except PackageNotFoundError:
        return False


def _start_worker():
    environment = {key: val for key, val in os.environ.items()
                   if key.upper() in {"SYSTEMROOT", "SYSTEMDRIVE", "WINDIR"}}
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    return subprocess.Popen(
        [sys.executable, "-I", "-B", "-m", "core.llm.research_pdf_worker"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        env=environment, cwd=os.path.dirname(sys.executable), creationflags=flags,
    )


def _exchange(process, body, *, deadline, cancelled):
    replies = Queue(maxsize=1)

    def send():
        with suppress(OSError), process.stdin as stream:
            stream.write(body)

    def receive():
        try:
            with process.stdout as stream:
                output = stream.read(REPLY_BYTES + 1)
            if len(output) <= REPLY_BYTES and process.wait() == 0:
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


def extract_pdf(body, *, excerpt_limit, cancelled, deadline):
    if len(body) > PDF_BYTES:
        raise ResearchError("research_response_too_large")
    if not _HEADER.match(body):
        raise ResearchError("research_pdf_signature_invalid")
    if not body.rstrip(b"\x00\t\n\f\r ").endswith(b"%%EOF"):
        raise ResearchError("research_pdf_malformed")
    if cancelled():
        raise ResearchError("research_cancelled")
    if not pdf_parser_available():
        raise ResearchError("research_pdf_parser_unavailable")
    deadline = min(deadline, monotonic() + _WORKER_SECONDS)
    if deadline <= monotonic():
        raise ResearchError("research_pdf_timeout")
    if not _WORKERS.acquire(blocking=False):
        raise ResearchError("research_pdf_resource_limit")
    try:
        reply = _exchange(_start_worker(), body, deadline=deadline, cancelled=cancelled)
        return _pages(reply, excerpt_limit)
    except (OSError, subprocess.SubprocessError):
        raise ResearchError("research_pdf_parser_failed") from None
    finally:
        _WORKERS.release()

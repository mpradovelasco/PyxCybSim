"""Private stdin/stdout worker for bounded, text-only public PDF extraction."""
from __future__ import annotations

import codecs
import json
import os
import sys
from io import BytesIO
from unicodedata import category

from .research_settings import PDF_LIMIT_BOUNDS

PARSER_VERSION = "7.1.0"
PDF_BYTES = 512 * 1024
PAGE_LIMIT = 12
PAGE_CHARACTERS = 4_000
REPLY_BYTES = PAGE_LIMIT * (PAGE_CHARACTERS * 4 + 64) + 256
PDF_MAX_BYTES = PDF_LIMIT_BOUNDS["download_bytes"][1]
PDF_MAX_PAGES = 256
PDF_MAX_EXTRACTION_PAGES = PDF_LIMIT_BOUNDS["max_pages"][1]
PDF_MAX_CHARACTERS = PDF_LIMIT_BOUNDS["max_characters"][1]
# JSON also escapes quotes, backslashes and control characters.
PDF_MAX_REPLY_BYTES = PDF_MAX_CHARACTERS * 6 + PDF_MAX_PAGES * 64 + 256
PROCESS_BYTES = 128 * 1024 * 1024
CPU_SECONDS = 3


class _ProtectedPDF(Exception):
    pass


def _limit_process():
    """Apply hard limits before reading the input or importing the parser."""
    if os.name != "nt":
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (PROCESS_BYTES, PROCESS_BYTES))
        resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
        return

    import ctypes
    from ctypes import wintypes

    class BasicLimits(ctypes.Structure):
        _fields_ = [
            ("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64),
            ("flags", wintypes.DWORD), ("min_ws", ctypes.c_size_t), ("max_ws", ctypes.c_size_t),
            ("active", wintypes.DWORD), ("affinity", ctypes.c_size_t),
            ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD),
        ]

    class IoCounters(ctypes.Structure):
        _fields_ = [
            (name, ctypes.c_uint64)
            for name in ("reads", "writes", "other", "read_bytes", "write_bytes", "other_bytes")
        ]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [
            ("basic", BasicLimits), ("io", IoCounters), ("process_memory", ctypes.c_size_t),
            ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t),
            ("peak_job", ctypes.c_size_t),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    job = kernel.CreateJobObjectW(None, None)
    limits = ExtendedLimits()
    # PROCESS_MEMORY | ACTIVE_PROCESS | PROCESS_TIME. The handle lives for the
    # lifetime of this disposable worker.
    limits.basic.flags = 0x100 | 0x8 | 0x2
    limits.basic.active = 1
    limits.basic.process_time = CPU_SECONDS * 10_000_000  # 100-ns Windows ticks.
    limits.process_memory = PROCESS_BYTES
    if (not job
            or not kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits))
            or not kernel.AssignProcessToJobObject(job, kernel.GetCurrentProcess())):
        raise OSError("PDF process limits unavailable")


def _deny_external_io(event, _args):
    # The worker has already imported its parser. It accepts bytes and emits
    # text over existing pipes and has no document-driven I/O.
    if (event == "open" or event.startswith(("socket.", "subprocess.", "ctypes.", "winreg.",
                                             "os.", "urllib."))):
        raise PermissionError


def _page_text(text):
    safe = "".join(
        char for char in text
        if category(char) not in {"Cf", "Cs"} and (category(char) != "Cc" or char.isspace())
    )
    return "\n".join(line for raw in safe.splitlines() if (line := " ".join(raw.split())))


def _extract(body, *, selection=None, inspect_only=False):
    try:
        from pypdf import Configuration, PdfReader, __version__, apply_configuration
        # pypdf first imports its stream decoders when a compressed page is read.
        import pypdf.filters
        from pypdf.errors import LimitReachedError, PyPdfError
    except ImportError:
        return {"error": "research_pdf_parser_unavailable"}
    if __version__ != PARSER_VERSION:
        return {"error": "research_pdf_parser_unavailable"}

    class UnencryptedReader(PdfReader):
        def _handle_encryption(self, password):
            # pypdf normally tries an empty password. Refuse at the encryption
            # boundary before any attempt to unlock the document.
            raise _ProtectedPDF

    limits = Configuration(
        maximum_declared_stream_length=PDF_BYTES if selection is None and not inspect_only else PDF_MAX_BYTES,
        array_based_stream_maximum_output_length=2 * 1024 * 1024,
        array_maximum_element_count=10_000,
        dictionary_maximum_element_count=10_000,
        lzw_maximum_output_length=2 * 1024 * 1024,
        run_length_maximum_output_length=2 * 1024 * 1024,
        zlib_maximum_output_length=2 * 1024 * 1024,
        brotli_maximum_output_length=2 * 1024 * 1024,
        stream_decoding_work_maximum_length=4 * 1024 * 1024,
        stream_parsing_work_maximum_count=100_000,
        stream_filters_maximum_length=4,
        page_tree_maximum_entries=256,
        page_tree_maximum_depth=24,
        page_tree_maximum_page_entries=4096,
        xform_maximum_invocations_per_extraction=200,
        jbig2dec_binary=None,
        disable_legacy_handling=True,
    )
    # The pinned parser lazily loads these standard codecs for embedded
    # ToUnicode maps. Load them before blocking all document-driven I/O.
    codecs.lookup("utf-16-be")
    codecs.lookup("charmap")
    sys.addaudithook(_deny_external_io)
    try:
        with apply_configuration(limits):
            reader = UnencryptedReader(BytesIO(body), strict=True, xref_stream_maximum_entries=20_000)
            total = len(reader.pages)
            if not 1 <= total <= PDF_MAX_PAGES:
                return {"error": "research_pdf_resource_limit"}
            if inspect_only:
                return {"total": total}
            if selection is not None:
                first, last, max_pages, max_characters = selection
                if not 1 <= first <= last <= total:
                    return {"error": "research_pdf_range_invalid"}
                return _extract_range(reader, total, first, last, max_pages, max_characters)
            pages = []
            for index in range(min(total, PAGE_LIMIT)):
                text = _page_text(reader.pages[index].extract_text())
                if text:
                    pages.append((index + 1, text[:PAGE_CHARACTERS], len(text) > PAGE_CHARACTERS))
    except _ProtectedPDF:
        return {"error": "research_pdf_encrypted"}
    except (LimitReachedError, MemoryError, RecursionError):
        return {"error": "research_pdf_resource_limit"}
    except (PyPdfError, ValueError, KeyError, TypeError, IndexError, OverflowError):
        return {"error": "research_pdf_malformed"}
    except PermissionError:
        return {"error": "research_pdf_external_content_blocked"}
    return {"total": total, "pages": pages}


def _extract_range(reader, total, first, last, max_pages, max_characters):
    pages = []
    remaining = max_characters
    for page in range(first, min(last + 1, first + max_pages)):
        if not remaining:
            break
        text = _page_text(reader.pages[page - 1].extract_text())
        count = min(len(text), PAGE_CHARACTERS, remaining)
        pages.append((page, text[:count], count < len(text)))
        remaining -= count
    return {"total": total, "pages": pages}


def _request(args):
    if not args:
        return PDF_BYTES, None, False
    if args == ["inspect"]:
        return PDF_MAX_BYTES, None, True
    if len(args) == 5 and args[0] == "extract":
        first, last, max_pages, max_characters = map(int, args[1:])
        if (1 <= first <= last <= PDF_MAX_PAGES and 1 <= max_pages <= PDF_MAX_EXTRACTION_PAGES
                and 1 <= max_characters <= PDF_MAX_CHARACTERS):
            return PDF_MAX_BYTES, (first, last, max_pages, max_characters), False
    raise ValueError("Invalid private PDF worker request")


def main():
    try:
        _limit_process()
    except (ImportError, OSError, ValueError):
        result = {"error": "research_pdf_resource_limit"}
    else:
        try:
            limit, selection, inspect_only = _request(sys.argv[1:])
        except ValueError:
            result = {"error": "research_pdf_range_invalid"}
        else:
            body = sys.stdin.buffer.read(limit + 1)
            result = ({"error": "research_response_too_large"} if len(body) > limit else
                      _extract(body, selection=selection, inspect_only=inspect_only))
    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    main()

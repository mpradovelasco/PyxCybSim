"""Render a single inert PDF page outside the Workbench process."""
from __future__ import annotations

import os
import struct
import subprocess
import sys
from contextlib import closing
from importlib.metadata import PackageNotFoundError, version
from math import isfinite
from threading import BoundedSemaphore
from time import monotonic

from core.llm.research import ResearchError
from core.llm.research_pdf import _exchange

RENDERER_VERSION = "5.15.2"
MAX_EDGE = 1440
MAX_INPUT = 8 * 1024 * 1024
MAX_PAGES = 256
_SIZE = struct.Struct(">II")
_REPLY_BYTES = _SIZE.size + MAX_EDGE * MAX_EDGE * 3
_SLOTS = BoundedSemaphore(2)
_MODULE = "gui.pyxcybsim_workbench.widgets.assistant_pdf_render"


def render_pdf_page(body, page_number, page_count, *, cancelled=lambda: False):
    """Accept captured bytes and return only bounded RGB pixels, never PDF objects."""
    if (type(body) is not bytes or len(body) > MAX_INPUT or type(page_number) is not int
            or type(page_count) is not int or not 1 <= page_number <= page_count <= MAX_PAGES):
        raise ResearchError("research_pdf_range_invalid")
    if cancelled():
        raise ResearchError("research_cancelled")
    if not _SLOTS.acquire(blocking=False):
        raise ResearchError("research_pdf_viewer_busy")
    try:
        environment = {key: value for key, value in os.environ.items()
                       if key.upper() in {"SYSTEMROOT", "SYSTEMDRIVE", "WINDIR"}}
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        deadline = monotonic() + 5
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-m", _MODULE, str(page_number), str(page_count)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env=environment, cwd=os.path.dirname(sys.executable), creationflags=flags,
        )
        payload = _exchange(child, body, deadline=deadline, cancelled=cancelled, reply_bytes=_REPLY_BYTES)
    except (OSError, subprocess.SubprocessError):
        raise ResearchError("research_pdf_viewer_failed") from None
    finally:
        _SLOTS.release()
    if payload == b"unavailable":
        raise ResearchError("research_pdf_viewer_unavailable")
    if len(payload) < _SIZE.size:
        raise ResearchError("research_pdf_viewer_failed")
    width, height = _SIZE.unpack_from(payload)
    if not (1 <= width <= MAX_EDGE and 1 <= height <= MAX_EDGE
            and len(payload) == _SIZE.size + width * height * 3):
        raise ResearchError("research_pdf_viewer_failed")
    return width, height, payload[_SIZE.size:]


def _render(body, index, expected_pages):
    from pypdfium2 import PDFIUM_INFO, PdfDocument, raw

    from core.llm.research_pdf_worker import _deny_external_io

    if PDFIUM_INFO.flags:
        return b"unavailable"
    raw.FPDF_SetSandBoxPolicy(raw.FPDF_POLICY_MACHINETIME_ACCESS, False)
    sys.addaudithook(_deny_external_io)
    # Memory document only. Never initialize forms, draw annotations or
    # install handlers for actions, links, URLs or embedded files.
    with PdfDocument(body) as document:
        if len(document) != expected_pages:
            return b"page count mismatch"
        with closing(document[index]) as page:
            width, height = page.get_size()
            if not (isfinite(width) and isfinite(height) and width > 0 and height > 0):
                return b"invalid geometry"
            # A one-pixel margin prevents rounding past the enforced edge.
            scale = min(2.5, (MAX_EDGE - 1) / max(width, height))
            with closing(page.render(scale=scale, draw_annots=False, may_draw_forms=False,
                                     rev_byteorder=True, force_bitmap_format=raw.FPDFBitmap_BGR)) as bitmap:
                width, height = bitmap.width, bitmap.height
                if bitmap.mode != "RGB" or not (1 <= width <= MAX_EDGE and 1 <= height <= MAX_EDGE):
                    return b"invalid raster"
                row_bytes = width * 3
                rgb = bytes(bitmap.buffer)
                if bitmap.stride != row_bytes:
                    rgb = b"".join(rgb[offset:offset + row_bytes]
                                   for offset in range(0, bitmap.stride * height, bitmap.stride))
                return _SIZE.pack(width, height) + rgb


def _main():
    from core.llm.research_pdf_worker import _limit_process

    try:
        _limit_process()
        if version("pypdfium2") != RENDERER_VERSION:
            result = b"unavailable"
        else:
            page, count = map(int, sys.argv[1:])
            body = sys.stdin.buffer.read(MAX_INPUT + 1)
            result = (_render(body, page - 1, count)
                      if 1 <= page <= count <= MAX_PAGES and len(body) <= MAX_INPUT else b"invalid input")
    except (ImportError, PackageNotFoundError):
        result = b"unavailable"
    except Exception:
        result = b"render failed"
    sys.stdout.buffer.write(result)


if __name__ == "__main__":
    _main()

"""Inert Assistant presentation; mathtext lives in a resource-bounded child process.

No Qt or Matplotlib imports at module import. Provider markup is never HTML.
The child has its own parser/font caches, including relative to notebook jobs.
"""
from __future__ import annotations

import base64
import html
import json
import math
import os
import re
import struct
import subprocess
import sys
import time
import zlib
from dataclasses import dataclass
from queue import Empty, Queue
from threading import Thread
from urllib.parse import urlsplit

from .assistant_math import (
    MAX_DIMENSION,
    MAX_EXPRESSION,
    MAX_IMAGE_BYTES,
    MAX_PIXELS,
    MAX_VERTICES,
    MathLimitError,
    MathSyntaxError,
    equation_outline,
    parse_equation,
)

MAX_TEXT = 200000
MAX_EXPRESSIONS = 64
MAX_BATCH_IMAGE_BYTES = 256 * 1024
MAX_WINDOW_IMAGE_BYTES = 768 * 1024
PROCESS_BYTES = 512 * 1024 * 1024
WORKER_TIMEOUT = 15
_MAX_WINDOW_BATCHES = 4
_MAX_WINDOW_IMAGES = _MAX_WINDOW_BATCHES * MAX_EXPRESSIONS
_WORKER_REPLY_BYTES = MAX_BATCH_IMAGE_BYTES * 2
_BATCH_DEFERRED = "math_batch_deferred"
DISPLAY_DEFERRED = "math_display_deferred"
_LOCAL_IMAGE = re.compile(r'<img src="(assistant-math:[0-9]{1,3})" width="[0-9.]+" height="[0-9.]+" alt="([^"]*)">')
_CHILD_DIAGNOSTICS = {
    "math_html_entity", "math_invalid_delimiter", "math_invalid_environment", "math_invalid_grid",
    "math_parse_failure", "math_resource_limit", "math_unsupported_glyph", "math_unsupported_syntax",
    "math_unsupported_command", "math_unsupported_escape",
}
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_DELIMITER = re.compile(r"\\[\\$\[\]()]|\$+|\r\n?|\n")
_CLOSING = {"$$": "$$", "$": "$", r"\[": r"\]", r"\(": r"\)"}
_CLOSERS = frozenset(_CLOSING.values())
_DISPLAY = {"$$", r"\["}
_FENCE = re.compile(r"(?:^|(?<=\r)) {0,3}(`{3,}|~{3,})([^\r\n]*)(?:\r\n?|\n|$)", re.MULTILINE)


def _math_spans(text):
    """Index exact delimiter pairs in linear time, then emit nonoverlapping spans."""
    tokens = tuple(_DELIMITER.finditer(text))
    next_closer, pairs = {}, {}
    for token in reversed(tokens):
        value = token[0]
        if value.startswith(("\r", "\n")):
            next_closer.pop(r"\)", None)
            next_closer.pop("$", None)
        if value.startswith("$$"):
            next_closer.pop("$", None)  # A dollar run cannot close an inline dollar.
        closing = next_closer.get(_CLOSING.get(value))
        if closing is not None:
            pairs[token.start()] = closing
        if value in _CLOSERS:
            next_closer[value] = token

    cursor = 0
    for opening in tokens:
        closing = pairs.get(opening.start())
        if closing is not None and opening.start() >= cursor:
            expression = text[opening.end():closing.start()]
            if expression.strip():
                yield opening.start(), closing.end(), expression, opening[0] in _DISPLAY
            cursor = closing.end()


def _markdown_blocks(text):
    """Yield prose, fenced code bodies, and unfinished fences as source ranges."""
    start, opening = 0, None
    for marker in _FENCE.finditer(text):
        fence, suffix = marker.groups()
        if opening is None:
            if fence[0] == "`" and "`" in suffix:
                continue
            yield "prose", start, marker.start()
            opening = marker
        elif fence[0] == opening[1][0] and len(fence) >= len(opening[1]) and not suffix.strip():
            yield "pre", opening.end(), marker.start()
            start, opening = marker.end(), None
    yield ("literal_pre", opening.start(), len(text)) if opening else ("prose", start, len(text))


def _inline_code_spans(text):
    """Pair unescaped openers with equal raw closing runs in linear time."""
    runs = list(re.finditer(r"`+", text))
    following, last = {}, {}
    for run in reversed(runs):
        start, stop = run.span()
        escape = start
        # These adjacent backslash runs are disjoint. Escape parity affects
        # the opener only. In code, a backslash before the closer is literal.
        while escape and text[escape - 1] == "\\":
            escape -= 1
        opening = start + (start - escape) % 2
        following[start] = opening, last.get(stop - opening)
        last[stop - start] = run
    cursor = 0
    for run in runs:
        opening, end = following[run.start()]
        if opening >= cursor and end is not None:
            yield opening, end.end(), text[run.end():end.start()]
            cursor = end.end()


def _inline_parts(text):
    def math_and_prose(start, end):
        cursor = start
        for lo, hi, expression, display in _math_spans(text[start:end]):
            yield "prose", cursor, start + lo, None
            yield "display" if display else "math", start + lo, start + hi, expression
            cursor = start + hi
        yield "prose", cursor, end, None

    cursor = 0
    for start, end, code in _inline_code_spans(text):
        yield from math_and_prose(cursor, start)
        yield "code", start, end, code
        cursor = end
    yield from math_and_prose(cursor, len(text))


def _window_parts(source, start, end, *, direction):
    """Project a bounded reader window with its original lexical context."""
    for kind, lo, hi in _markdown_blocks(source):
        if lo >= end:
            break
        if hi <= start:
            continue
        if kind != "prose":
            yield "pre", max(lo, start), min(hi, end), None
            continue
        for part, a, b, value in _inline_parts(source[lo:hi]):
            a, b = lo + a, lo + b
            if a >= end:
                break
            if b <= start or b == a:
                continue
            clipped = a < start or b > end
            if clipped and part != "prose":
                # At the advancing edge, leave a whole eligible span for the
                # next page. A direct seek into a span can still show it literally.
                advancing_edge = (direction > 0 and start < a < end < b
                                  or direction < 0 and a < start < b < end)
                if advancing_edge and part in ("math", "display") and len(value) <= MAX_EXPRESSION:
                    part = "boundary"
                else:
                    part = "pre" if part == "display" else "literal"
            yield part, max(a, start), min(b, end), value


@dataclass(frozen=True)
class RenderedAnswer:
    markup: str
    images: tuple[tuple[str, str, int, int], ...] = ()
    diagnostics: tuple[str, ...] = ()
    descents: tuple[tuple[str, float], ...] = ()
    math_fallback: tuple[str, str] | None = None  # Reason and excerpt of the first failed formula.
    reading_range: tuple[int, int] | None = None
    image_spans: tuple[tuple[int, int], ...] = ()


def safe_url(value):
    try:
        parsed = urlsplit(value)
        if (len(value) > 2048 or any(ord(ch) < 33 for ch in value) or "\\" in value
                or parsed.scheme.lower() not in {"https", "http"} or not parsed.hostname
                or parsed.username or parsed.password):
            return None
        return value
    except ValueError:
        return None


def _math_allowed(expression):
    try:
        parse_equation(expression)
    except (MathSyntaxError, MathLimitError):
        return False
    return True


def _limit_process():
    """OS-enforced parser/cache budget, before importing NumPy/Matplotlib."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        class Basic(ctypes.Structure):
            _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64),
                ("flags", wintypes.DWORD), ("min_ws", ctypes.c_size_t), ("max_ws", ctypes.c_size_t),
                ("active", wintypes.DWORD), ("affinity", ctypes.c_size_t),
                ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD)]
        class IO(ctypes.Structure):
            _fields_ = [(name, ctypes.c_uint64) for name in ("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes")]
        class Limits(ctypes.Structure):
            _fields_ = [("basic", Basic), ("io", IO), ("process_memory", ctypes.c_size_t),
                ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t), ("peak_job", ctypes.c_size_t)]
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateJobObjectW.restype = wintypes.HANDLE
        kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        job = kernel.CreateJobObjectW(None, None)
        limits = Limits()
        limits.basic.flags = 0x100 | 0x8  # PROCESS_MEMORY and ACTIVE_PROCESS
        limits.basic.active = 1
        limits.process_memory = PROCESS_BYTES
        if not job or not kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)) or not kernel.AssignProcessToJobObject(job, kernel.GetCurrentProcess()):
            raise RuntimeError("math_process_memory_limit_unavailable")
        # Keep the handle until process exit; no shared parent/notebook state.
        return job
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (PROCESS_BYTES, PROCESS_BYTES))
    return None


def _raster_png(outline, width, height, dpi, color, x0, descent):
    from io import BytesIO

    import numpy as np
    from matplotlib.backends.backend_agg import RendererAgg
    from matplotlib.transforms import Affine2D
    from PIL import Image

    canvas = RendererAgg(width, height, dpi)
    graphics = canvas.new_gc()
    graphics.set_linewidth(0)
    transform = Affine2D().scale(dpi / 72).translate(2 - x0 * dpi / 72, descent)
    canvas.draw_path(graphics, outline, transform, rgbFace=color)
    graphics.restore()
    rgba = np.asarray(canvas.buffer_rgba())
    stream = BytesIO()
    Image.fromarray(rgba).save(stream, format="PNG")
    return stream.getvalue()


def _child_render(expressions, foreground="#303030", dpi=96, font_size=12, diagnostics=None):
    lease = _limit_process()
    from matplotlib.font_manager import FontProperties
    from matplotlib.mathtext import MathTextParser
    from matplotlib.textpath import text_to_path
    vector = MathTextParser("path")
    prop = FontProperties(size=font_size, math_fontfamily="dejavusans")
    color = tuple(int(foreground[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1,)
    results, used = [], 0
    expressions = expressions[:MAX_EXPRESSIONS]
    for expression in expressions:
        failure = "math_parse_failure"
        try:
            equation = parse_equation(expression)
            outline = equation_outline(equation, vector, prop, dpi, MAX_IMAGE_BYTES)
            bounds = outline.get_extents()
            scale = dpi / 72
            bottom, top = min(0, bounds.y0), max(0, bounds.y1)
            descent = 2 - bottom * scale
            width = math.ceil(bounds.width * scale) + 4
            height = math.ceil((top - bottom) * scale) + 4
            raster_bytes = width * height * 4
            if (len(outline.vertices) > MAX_VERTICES or not 0 < width <= MAX_DIMENSION
                    or not 0 < height <= MAX_DIMENSION or width * height > MAX_PIXELS
                    or raster_bytes > MAX_IMAGE_BYTES):
                raise MathLimitError
            if used + raster_bytes > MAX_BATCH_IMAGE_BYTES:
                failure = _BATCH_DEFERRED
                results.append(None)
                break
            png = _raster_png(outline, width, height, dpi, color, bounds.x0, descent)
            results.append((base64.b64encode(png).decode("ascii"), width, height, descent))
            used += raster_bytes
            failure = None
        except MathSyntaxError as exc:
            failure = str(exc) or "math_unsupported_syntax"
            results.append(None)
        except (MathLimitError, OverflowError, RecursionError, MemoryError):
            failure = "math_resource_limit"
            results.append(None)
        except (ValueError, RuntimeError):
            results.append(None)
        finally:
            if diagnostics is not None:
                diagnostics.append(failure)
            # Includes raster arrays and parser products; process exit reclaims fonts.
            vector._parse_cached.cache_clear()
            text_to_path.mathtext_parser._parse_cached.cache_clear()
    remaining = len(expressions) - len(results)
    results.extend([None] * remaining)
    if diagnostics is not None:
        diagnostics.extend([_BATCH_DEFERRED] * remaining)
    del lease
    return results


def _checked_worker_png(encoded, width, height, available_bytes):
    """Accept only a bounded, complete RGBA8 PNG in the worker's output format."""
    if type(width) is not int or type(height) is not int:
        raise ValueError("invalid image dimensions")
    if (not 0 < width <= MAX_DIMENSION or not 0 < height <= MAX_DIMENSION
            or width * height > MAX_PIXELS
            or width * height * 4 > min(available_bytes, MAX_IMAGE_BYTES)):
        raise MathLimitError
    if not isinstance(encoded, str) or len(encoded) > _WORKER_REPLY_BYTES:
        raise ValueError("invalid image encoding")
    png = base64.b64decode(encoded, validate=True)
    header = struct.pack(">I4sIIBBBBB", 13, b"IHDR", width, height, 8, 6, 0, 0, 0)
    if not png.startswith(_PNG_SIGNATURE + header):
        raise ValueError("unexpected PNG geometry or format")

    data = memoryview(png)
    offset = len(_PNG_SIGNATURE)
    stride = 4 * width + 1  # RGBA bytes and the filter byte of each scanline.
    expected = stride * height
    decoded = 0
    inflate = zlib.decompressobj()
    while offset + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + length
        if end + 4 > len(data):
            break
        crc, = struct.unpack_from(">I", data, end)
        if crc != zlib.crc32(data[offset + 4:end]):
            break
        if kind == b"IDAT":
            rows = inflate.decompress(data[offset + 8:end], expected - decoded + 1)
            if (decoded + len(rows) > expected or inflate.unused_data
                    or any(value > 4 for value in rows[(-decoded) % stride::stride])):
                break
            decoded += len(rows)
        elif kind == b"IEND" and length == 0 and end + 4 == len(data):
            if inflate.eof and decoded == expected:
                return png
            break
        elif kind != b"IHDR" or offset != len(_PNG_SIGNATURE):
            break  # The worker emits no metadata, alternate images or palettes.
        offset = end + 4
    raise ValueError("invalid PNG data")


def _validate_worker_reply(output, count):
    response = json.loads(output)
    if not isinstance(response, dict) or response.keys() != {"products", "diagnostics"}:
        raise ValueError("invalid worker reply")
    products, reasons = response["products"], response["diagnostics"]
    if (not isinstance(products, list) or not isinstance(reasons, list)
            or len(products) != count or len(reasons) != count):
        raise ValueError("invalid worker reply shape")
    used = 0
    deferred = False
    for index, (product, reason) in enumerate(zip(products, reasons, strict=True)):
        if reason == _BATCH_DEFERRED:
            if product is not None or not used:
                raise ValueError("deferral without a usable batch prefix")
            deferred = True
            continue
        if deferred:
            raise ValueError("deferral must be a batch suffix")
        try:
            if product is None and isinstance(reason, str) and reason in _CHILD_DIAGNOSTICS:
                continue
            if reason is not None or not isinstance(product, list) or len(product) != 4:
                raise ValueError("invalid worker result")
            png, width, height, descent = product
            if (type(height) is not int or type(descent) not in (int, float)
                    or not 0 <= descent <= height):
                raise ValueError("invalid image baseline")
            _checked_worker_png(png, width, height, MAX_BATCH_IMAGE_BYTES - used)
            used += width * height * 4
        except MathLimitError:
            products[index], reasons[index] = None, "math_transport_limit"
        except (ValueError, zlib.error):
            products[index], reasons[index] = None, "math_process_failed"
    return products, reasons


def _read_worker_reply(process, request, deadline, cancellation):
    """Exchange bounded pipe data while the caller owns cancellation and reaping."""
    replies = Queue(maxsize=1)
    write_failed = False

    def write_request():
        nonlocal write_failed
        try:
            with process.stdin as stream:
                stream.write(request)
        except OSError:
            write_failed = True

    def read_reply():
        try:
            with process.stdout as stream:
                output = stream.read(_WORKER_REPLY_BYTES + 1)
            if len(output) > _WORKER_REPLY_BYTES:
                replies.put_nowait((None, "math_transport_limit"))
                return
            status = process.wait()
            writer.join()
            if status == 0 and not write_failed:
                replies.put_nowait((output, None))
                return
        except OSError:
            pass
        replies.put_nowait((None, "math_process_failed"))

    writer = Thread(target=write_request, name="assistant-math-request", daemon=True)
    reader = Thread(target=read_reply, name="assistant-math-reply", daemon=True)
    try:
        writer.start()
        reader.start()
        while cancellation is None or not cancellation.cancelled:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None, "math_timeout"
            try:
                return replies.get(timeout=min(remaining, .05))
            except Empty:
                continue
        return None, "math_cancelled"
    finally:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=5)
        for thread, stream in ((writer, process.stdin), (reader, process.stdout)):
            if thread.ident is None:
                stream.close()
            else:
                thread.join(timeout=.05)


def typeset(
    expressions, cancellation=None, *, foreground="#303030", dpi=96, font_size=12, diagnostics=None, deadline=None,
):
    def fallback(reason):
        if diagnostics is not None:
            diagnostics.extend([reason] * len(expressions))
        return [None] * len(expressions)
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", foreground) or not 48 <= dpi <= 384 or not 6 <= font_size <= 36:
        raise ValueError("invalid render style")
    if not expressions:
        return []
    if len(expressions) > MAX_EXPRESSIONS or any(len(x) > MAX_EXPRESSION for x in expressions):
        return fallback("math_resource_limit")
    if cancellation is not None and cancellation.cancelled:
        return fallback("math_cancelled")
    worker_deadline = time.monotonic() + WORKER_TIMEOUT
    if deadline is not None:
        worker_deadline = min(worker_deadline, deadline)
    if time.monotonic() >= worker_deadline:
        return fallback("math_timeout")
    payload = dict(expressions=expressions, foreground=foreground, dpi=dpi, font_size=font_size)
    # UTF-8 preserves supplementary characters within the child's six-byte
    # per-character request bound. Lone surrogates stay escaped for rejection.
    request = json.dumps(payload, ensure_ascii=False).encode("utf-8", errors="backslashreplace")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    env = dict(os.environ, MPLBACKEND="agg", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    try:
        process = subprocess.Popen([sys.executable, "-I", "-m", __name__, "--math-child"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=flags, env=env, cwd=os.path.dirname(__file__))
    except OSError:
        return fallback("math_renderer_unavailable")
    try:
        output, failure = _read_worker_reply(process, request, worker_deadline, cancellation)
        if cancellation is not None and cancellation.cancelled:
            return fallback("math_cancelled")
        if failure is not None:
            return fallback(failure)
        products, reasons = _validate_worker_reply(output, len(expressions))
    except (OSError, ValueError, RecursionError, subprocess.TimeoutExpired):
        return fallback("math_process_failed")
    if cancellation is not None and cancellation.cancelled:
        return fallback("math_cancelled")
    if diagnostics is not None:
        diagnostics.extend(reasons)
    return products


def _window_products(expressions, cancellation, **style):
    """Return the admitted prefix in request order, with any terminal outcomes."""
    deadline = time.monotonic() + WORKER_TIMEOUT
    outcomes, used = [], 0
    for _ in range(_MAX_WINDOW_BATCHES):
        batch = expressions[len(outcomes):len(outcomes) + MAX_EXPRESSIONS]
        if not batch:
            break
        reasons = []
        products = typeset(batch, cancellation, diagnostics=reasons, deadline=deadline, **style)
        for product, reason in zip(products, reasons, strict=True):
            if reason == _BATCH_DEFERRED:
                break
            if product is not None:
                _, width, height, _ = product
                used += width * height * 4
                if used > MAX_WINDOW_IMAGE_BYTES:
                    return outcomes
            outcomes.append(product if product is not None else reason)
    return outcomes


def render_answer(
    text, cancellation=None, *, foreground="#303030", dpi=96, font_size=12, device_scale=1,
    source=None, offset=0, direction=0,
):
    """Project a bounded window. A nonzero direction preserves its advancing math edge."""
    if not 0.5 <= device_scale <= 4:
        raise ValueError("invalid display scale")
    if len(text) > MAX_TEXT:
        return RenderedAnswer("<p>Rendering limit: inspect the raw answer.</p>", diagnostics=("render_text_limit",))
    end = offset + len(text)
    if end > MAX_TEXT:
        # The reader still exposes this slice. Without bounded prefix context
        # it is unsafe to infer whether its delimiters are inside code.
        return RenderedAnswer("<pre>" + html.escape(text) + "</pre>", diagnostics=("render_text_limit",))
    source = text if source is None else source[:MAX_TEXT]
    parts = list(_window_parts(source, offset, end, direction=direction))
    start = offset
    if direction > 0 and parts and parts[-1][0] == "boundary":
        end = parts.pop()[1]
    elif direction < 0 and parts and parts[0][0] == "boundary":
        start = parts.pop(0)[2]
    eligible = [index for index, (kind, _, _, expression) in enumerate(parts)
                if kind in ("math", "display") and len(expression) <= MAX_EXPRESSION]
    if direction < 0:
        eligible.reverse()
    outcomes = _window_products([parts[index][3] for index in eligible], cancellation,
                                foreground=foreground, dpi=dpi, font_size=font_size)
    diagnostics = []
    if len(outcomes) < len(eligible):
        diagnostics.append(DISPLAY_DEFERRED)
        _, lo, hi, _ = parts[eligible[len(outcomes)]]
        if direction < 0:
            start = hi
        else:
            end = lo
    products = dict(zip(eligible[:len(outcomes)], outcomes, strict=True))
    slots = {index: slot for slot, index in enumerate(sorted(products))}
    images, descents, image_spans = [], [], []
    math_fallback = None

    def inline_literal(value):
        # An inline fragment cannot add cells to the surrounding Markdown table.
        return html.escape(value, quote=True).replace("|", "&#124;")

    def math_markup(index, lo, hi, expression, display):
        nonlocal math_fallback
        notation = source[lo:hi]
        product = products.get(index, "math_resource_limit")
        if isinstance(product, str):
            reason = product
            diagnostics.append(reason)
            if math_fallback is None:
                excerpt = expression.lstrip()
                preview = " ".join(excerpt[:96].split())
                preview = "".join(char if char.isprintable() else "\ufffd" for char in preview)
                math_fallback = (reason, preview + ("…" if len(excerpt) > 96 else ""))
            if display:
                return "<pre>" + html.escape(notation) + "</pre>"
            return '<code style="white-space: pre-wrap;">' + inline_literal(notation) + "</code>"
        key = f"assistant-math:{slots[index]}"
        png, width, height, descent = product
        images.append((key, png, width, height))
        image_spans.append((lo, hi))
        if not display:
            descents.append((key, descent / device_scale))
        alternative = inline_literal(notation).replace("\r", " ").replace("\n", " ")
        image = (f'<img src="{key}" width="{width / device_scale:.3f}" '
                 f'height="{height / device_scale:.3f}" alt="{alternative}">')
        if display:
            return '<p align="center" style="margin-top: 6px; margin-bottom: 6px;">' + image + "</p>"
        return image

    def prose(value):
        # Escape everything first. Link destinations never bypass the URL policy.
        if len(value) > 8192:
            diagnostics.append("long_prose_plain_text_fallback")
            return html.escape(value)
        tokens = re.split(r"(!?\[[^\]\n]*\]\([^\s)]+\))", value)
        output = []
        for token in tokens:
            link = re.fullmatch(r"\[([^\]\n]*)\]\(([^\s)]+)\)", token)
            if link and safe_url(link[2]):
                output.append(f'<a href="{inline_literal(link[2])}">{inline_literal(link[1])}</a>')
            else:
                escaped = html.escape(token)
                escaped = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", escaped)
                escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", escaped)
                output.append(escaped)
        return "".join(output)

    output, paragraph = [], []

    def flush_paragraph():
        table = False
        for line in "".join(paragraph).splitlines():
            is_table = line.strip().startswith("|") and line.strip().endswith("|")
            if table and not is_table:
                output.append("</table>")
                table = False
            heading = re.match(r"^(#{1,6})\s+(.+)$", line)
            if heading:
                level = len(heading[1])
                output.append(f"<h{level}>" + heading[2] + f"</h{level}>")
            elif re.match(r"^\s*(?:[-*+] |\d+\. )", line):
                output.append("<p>• " + re.sub(r"^\s*(?:[-*+] |\d+\. )", "", line) + "</p>")
            elif is_table:
                cells = line.strip().strip("|").split("|")
                if not all(re.fullmatch(r"\s*:?-+:?\s*", cell) for cell in cells):
                    if not table:
                        output.append("<table border='1'>")
                        table = True
                    output.append("<tr>" + "".join("<td>" + cell + "</td>" for cell in cells) + "</tr>")
            else:
                output.append("<p>" + line + "</p>")
        if table:
            output.append("</table>")
        paragraph.clear()

    for index, (kind, lo, hi, value) in enumerate(parts):
        if lo < start or hi > end:
            continue
        original = source[lo:hi]
        if kind in ("display", "pre"):
            flush_paragraph()
            output.append(math_markup(index, lo, hi, value, display=True) if kind == "display"
                          else "<pre>" + html.escape(original) + "</pre>")
        elif kind == "math":
            paragraph.append(math_markup(index, lo, hi, value, display=False))
        elif kind in ("code", "literal"):
            literal = value if kind == "code" else original
            paragraph.append("<code>" + inline_literal(" ".join(literal.splitlines())) + "</code>")
        else:
            paragraph.append(prose(original))
    flush_paragraph()
    return RenderedAnswer("".join(output), tuple(images), tuple(dict.fromkeys(diagnostics)),
                          tuple(descents), math_fallback, (start, end), tuple(image_spans))


def clear_answer_browser(browser):
    """Release decoded rasters when a transcript row is rebound or retired."""
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QImage, QTextDocument

    document = browser.document()
    document.clear()
    for key in getattr(browser, "_answer_resources", ()):
        document.addResource(QTextDocument.ResourceType.ImageResource, QUrl(key), QImage())
    browser._answer_resources = ()
    browser._answer_image_bytes = 0


def _align_inline_images(browser, descents):
    """Fit the native image object's descent to the raster's math baseline."""
    from PySide6.QtGui import QFont, QFontMetricsF, QTextCursor, QTextImageFormat

    if not descents:
        return
    document = browser.document()
    positions = []
    block = document.begin()
    while block.isValid():
        fragment = block.begin()
        while not fragment.atEnd():
            item = fragment.fragment()
            if item.charFormat().isImageFormat():
                image_format = item.charFormat().toImageFormat()
                if image_format.name() in descents:
                    positions.append((item.position(), item.length(), image_format))
            fragment += 1
        block = block.next()
    cursor = QTextCursor(document)
    font = browser.font()
    descent = max(1, QFontMetricsF(font).descent())
    for position, length, image_format in positions:
        # Qt's AlignBaseline derives an inline image's descent from its own
        # character format. Only that object's font metrics change here.
        image_font = QFont(font)
        ratio = descents[image_format.name()] / descent
        if font.pixelSize() > 0:
            image_font.setPixelSize(max(1, round(font.pixelSize() * ratio)))
        else:
            image_font.setPointSizeF(max(1, font.pointSizeF() * ratio))
        image_format.setFont(image_font)
        image_format.setVerticalAlignment(QTextImageFormat.VerticalAlignment.AlignBaseline)
        cursor.setPosition(position)
        cursor.setPosition(position + length, QTextCursor.MoveMode.KeepAnchor)
        cursor.setCharFormat(image_format)


def populate_answer_browser(browser, rendered):
    """Reuse the closed document and populate it with local rasters only."""
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QImage, QTextDocument

    clear_answer_browser(browser)
    document = browser.document()
    document.setDefaultFont(browser.font())
    color = browser.palette().color(browser.foregroundRole()).name()
    document.setDefaultStyleSheet(f"a {{ color: {color}; text-decoration: underline; }} pre {{ white-space: pre-wrap; }}")
    used = 0
    for key, encoded, width, height in rendered.images[:_MAX_WINDOW_IMAGES]:
        if (not isinstance(key, str) or not re.fullmatch(r"assistant-math:[0-9]{1,3}", key)
                or int(key.split(":")[1]) >= _MAX_WINDOW_IMAGES
                or key in browser._answer_resources):
            continue
        try:
            png = _checked_worker_png(encoded, width, height, MAX_WINDOW_IMAGE_BYTES - used)
        except (ValueError, zlib.error):
            continue
        picture = QImage.fromData(png, "PNG")
        if (picture.isNull() or (picture.width(), picture.height()) != (width, height)
                or picture.sizeInBytes() != width * height * 4):
            continue
        used += width * height * 4
        document.addResource(QTextDocument.ResourceType.ImageResource, QUrl(key), picture)
        browser._answer_resources += (key,)
    browser._answer_image_bytes = used
    markup = rendered.markup
    missing = len(browser._answer_resources) != len(rendered.images)
    if missing:
        # Keep the escaped source alternative visible if Qt refuses a
        # validated raster. Never leave an unresolved native image URL.
        registered = set(browser._answer_resources)
        markup = _LOCAL_IMAGE.sub(
            lambda item: item[0] if item[1] in registered else f"<code>{item[2]}</code>", markup,
        )
    browser.setHtml(markup)
    _align_inline_images(browser, dict(rendered.descents))
    return missing


def create_answer_browser(rendered, parent=None):
    """Only locally registered images may resolve; navigation always stays disabled."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QTextDocument
    from PySide6.QtWidgets import QApplication, QMessageBox, QTextBrowser
    class ClosedBrowser(QTextBrowser):
        def loadResource(self, resource_type, url):  # noqa: N802
            return None
    class ClosedDocument(QTextDocument):
        def loadResource(self, resource_type, url):  # noqa: N802
            return None
    browser = ClosedBrowser(parent)
    browser.setDocument(ClosedDocument(browser))
    browser.setOpenLinks(False)
    browser.setOpenExternalLinks(False)
    populate_answer_browser(browser, rendered)
    browser.setMinimumHeight(90)
    browser.setMaximumHeight(260)
    # Click inspects the destination only; copying is a normal Qt selection action.
    def inspect(url):
        destination = safe_url(url.toString())
        dialog = QMessageBox(browser)
        dialog.setWindowTitle("Inspect link — no automatic fetching")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(destination or "Blocked link")
        copy = dialog.addButton("Copy destination", QMessageBox.ButtonRole.ActionRole)
        dialog.addButton(QMessageBox.StandardButton.Close)
        dialog.exec()
        if dialog.clickedButton() is copy and destination:
            QApplication.clipboard().setText(destination)
    browser.anchorClicked.connect(inspect)
    return browser


if __name__ == "__main__":
    if sys.argv[1:] != ["--math-child"]:
        raise SystemExit(2)
    incoming = json.loads(sys.stdin.buffer.read(MAX_EXPRESSIONS * MAX_EXPRESSION * 6 + 1024))
    options = {}
    if isinstance(incoming, dict):
        options = {key: incoming[key] for key in ("foreground", "dpi", "font_size")}
        if (not re.fullmatch(r"#[0-9a-fA-F]{6}", options["foreground"])
                or not 48 <= options["dpi"] <= 384 or not 6 <= options["font_size"] <= 36):
            raise SystemExit(2)
        incoming = incoming["expressions"]
    if (not isinstance(incoming, list) or len(incoming) > MAX_EXPRESSIONS
            or any(not isinstance(item, str) or len(item) > MAX_EXPRESSION for item in incoming)):
        raise SystemExit(2)
    diagnostics = []
    products = _child_render(incoming, diagnostics=diagnostics, **options)
    reply = json.dumps(dict(products=products, diagnostics=diagnostics), separators=(",", ":"))
    if len(reply) > _WORKER_REPLY_BYTES:
        raise SystemExit(2)
    sys.stdout.buffer.write(reply.encode("ascii"))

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
import subprocess
import sys
import time
from dataclasses import dataclass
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
PROCESS_BYTES = 512 * 1024 * 1024
WORKER_TIMEOUT = 15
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
    """Pair equal backtick runs with no repeated suffix searches."""
    runs = [run for run in re.finditer(r"\\[^\r\n]|`+", text) if run[0].startswith("`")]
    following, last = {}, {}
    for run in reversed(runs):
        following[run.start()] = last.get(run[0])
        last[run[0]] = run
    cursor = 0
    for run in runs:
        end = following[run.start()]
        if run.start() >= cursor and end is not None:
            yield run.start(), end.end(), text[run.end():end.start()]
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


def _window_parts(source, start, end):
    """Project a bounded reader window with its original lexical context."""
    for kind, lo, hi in _markdown_blocks(source):
        if lo >= end:
            break
        if hi <= start:
            continue
        if kind != "prose":
            yield "pre", source[max(lo, start):min(hi, end)], None
            continue
        for part, a, b, value in _inline_parts(source[lo:hi]):
            a, b = lo + a, lo + b
            if a >= end:
                break
            if b <= start or b == a:
                continue
            clipped = a < start or b > end
            if clipped and part != "prose":
                part = "pre" if part == "display" else "literal"
            yield part, source[max(a, start):min(b, end)], value


@dataclass(frozen=True)
class RenderedAnswer:
    markup: str
    images: tuple[tuple[str, str, int, int], ...] = ()
    diagnostics: tuple[str, ...] = ()
    descents: tuple[tuple[str, float], ...] = ()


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


def _child_render(expressions, foreground="#303030", dpi=96, font_size=12, diagnostics=None):
    lease = _limit_process()
    from io import BytesIO

    import numpy as np
    from matplotlib.backends.backend_agg import RendererAgg
    from matplotlib.font_manager import FontProperties
    from matplotlib.mathtext import MathTextParser
    from matplotlib.textpath import text_to_path
    from matplotlib.transforms import Affine2D
    from PIL import Image
    vector = MathTextParser("path")
    prop = FontProperties(size=font_size, math_fontfamily="dejavusans")
    color = tuple(int(foreground[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1,)
    results, used = [], 0
    for expression in expressions[:MAX_EXPRESSIONS]:
        failure = "math_parse_failure"
        try:
            equation = parse_equation(expression)
            outline = equation_outline(equation, vector, prop, dpi, MAX_IMAGE_BYTES - used)
            bounds = outline.get_extents()
            scale = dpi / 72
            bottom, top = min(0, bounds.y0), max(0, bounds.y1)
            descent = 2 - bottom * scale
            width = math.ceil(bounds.width * scale) + 4
            height = math.ceil((top - bottom) * scale) + 4
            if (len(outline.vertices) > MAX_VERTICES or not 0 < width <= MAX_DIMENSION
                    or not 0 < height <= MAX_DIMENSION or width * height > MAX_PIXELS
                    or used + width * height * 4 > MAX_IMAGE_BYTES):
                raise MathLimitError
            canvas = RendererAgg(width, height, dpi)
            graphics = canvas.new_gc()
            graphics.set_linewidth(0)
            transform = Affine2D().scale(scale).translate(2 - bounds.x0 * scale, descent)
            canvas.draw_path(graphics, outline, transform, rgbFace=color)
            graphics.restore()
            rgba = np.asarray(canvas.buffer_rgba())
            stream = BytesIO()
            Image.fromarray(rgba).save(stream, format="PNG")
            used += width * height * 4
            results.append((base64.b64encode(stream.getvalue()).decode("ascii"), width, height, descent))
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
    del lease
    return results


def typeset(expressions, cancellation=None, *, foreground="#303030", dpi=96, font_size=12, diagnostics=None):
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
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    env = dict(os.environ, MPLBACKEND="agg", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    try:
        process = subprocess.Popen([sys.executable, "-I", "-m", __name__, "--math-child"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=flags, env=env, cwd=os.path.dirname(__file__))
    except OSError:
        return fallback("math_renderer_unavailable")
    deadline = time.monotonic() + WORKER_TIMEOUT
    payload = dict(expressions=expressions, foreground=foreground, dpi=dpi, font_size=font_size)
    request = json.dumps(payload).encode()
    failure = "math_timeout"
    try:
        while time.monotonic() < deadline and not (cancellation is not None and cancellation.cancelled):
            try:
                output, _ = process.communicate(request, timeout=.05)
                if cancellation is not None and cancellation.cancelled:
                    return fallback("math_cancelled")
                if process.returncode != 0 or len(output) > MAX_IMAGE_BYTES * 2:
                    failure = "math_process_failed" if process.returncode else "math_resource_limit"
                    break
                response = json.loads(output)
                products, reasons = response["products"], response["diagnostics"]
                if (len(products) != len(expressions) or len(reasons) != len(expressions)
                        or any(product is not None and len(product) != 4 for product in products)):
                    failure = "math_process_failed"
                    break
                if diagnostics is not None:
                    diagnostics.extend(reasons)
                return products
            except subprocess.TimeoutExpired:
                request = None
            except (OSError, ValueError, KeyError, TypeError):
                failure = "math_process_failed"
                break
        return fallback("math_cancelled" if cancellation is not None and cancellation.cancelled else failure)
    finally:
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=5)


def render_answer(
    text, cancellation=None, *, foreground="#303030", dpi=96, font_size=12, device_scale=1,
    source=None, offset=0,
):
    if not 0.5 <= device_scale <= 4:
        raise ValueError("invalid display scale")
    if len(text) > MAX_TEXT:
        return RenderedAnswer("<p>Rendering limit: inspect the raw answer.</p>", diagnostics=("render_text_limit",))
    end = offset + len(text)
    if end > MAX_TEXT:
        # The reader still exposes this slice. Without bounded prefix context
        # it is unsafe to infer whether its delimiters are inside code.
        return RenderedAnswer("<pre>" + html.escape(text) + "</pre>", diagnostics=("render_text_limit",))
    parts = tuple(_window_parts(text if source is None else source[:MAX_TEXT], offset, end))
    expressions = []
    slots = {}
    for index, (kind, _original, expression) in enumerate(parts):
        if kind in ("math", "display") and len(expressions) < MAX_EXPRESSIONS and len(expression) <= MAX_EXPRESSION:
            slots[index] = len(expressions)
            expressions.append(expression)
    math_diagnostics = []
    products = typeset(expressions, cancellation, foreground=foreground, dpi=dpi,
                       font_size=font_size, diagnostics=math_diagnostics)
    images, descents, diagnostics = [], [], []

    def inline_literal(value):
        # An inline fragment cannot add cells to the surrounding Markdown table.
        return html.escape(value, quote=True).replace("|", "&#124;")

    def math_markup(index, notation, display):
        slot = slots.get(index)
        product = products[slot] if slot is not None else None
        if product is None:
            diagnostics.append(math_diagnostics[slot] if slot is not None else "math_resource_limit")
            if display:
                return "<pre>" + html.escape(notation) + "</pre>"
            return '<code style="white-space: pre-wrap;">' + inline_literal(notation) + "</code>"
        key = f"assistant-math:{slot}"
        png, width, height, descent = product
        images.append((key, png, width, height))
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

    for index, (kind, original, value) in enumerate(parts):
        if kind in ("display", "pre"):
            flush_paragraph()
            output.append(math_markup(index, original, display=True) if kind == "display"
                          else "<pre>" + html.escape(original) + "</pre>")
        elif kind == "math":
            paragraph.append(math_markup(index, original, display=False))
        elif kind in ("code", "literal"):
            literal = value if kind == "code" else original
            paragraph.append("<code>" + inline_literal(" ".join(literal.splitlines())) + "</code>")
        else:
            paragraph.append(prose(original))
    flush_paragraph()
    return RenderedAnswer("".join(output), tuple(images), tuple(dict.fromkeys(diagnostics)), tuple(descents))


def clear_answer_browser(browser):
    """Release decoded rasters when a transcript row is rebound or retired."""
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QImage, QTextDocument

    document = browser.document()
    document.clear()
    for key in getattr(browser, "_answer_resources", ()):
        document.addResource(QTextDocument.ResourceType.ImageResource, QUrl(key), QImage())
    browser._answer_resources = ()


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
    for key, encoded, width, height in rendered.images:
        used += width * height * 4
        if (not key.startswith("assistant-math:") or not 0 < width <= MAX_DIMENSION
                or not 0 < height <= MAX_DIMENSION or width * height > MAX_PIXELS
                or used > MAX_IMAGE_BYTES):
            continue
        picture = QImage.fromData(base64.b64decode(encoded), "PNG")
        document.addResource(QTextDocument.ResourceType.ImageResource, QUrl(key), picture)
        browser._answer_resources += (key,)
    browser.setHtml(rendered.markup)
    _align_inline_images(browser, dict(rendered.descents))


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
    print(json.dumps(dict(products=products, diagnostics=diagnostics)))

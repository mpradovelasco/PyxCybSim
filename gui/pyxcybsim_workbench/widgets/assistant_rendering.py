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

MAX_TEXT = 200000
MAX_EXPRESSIONS = 64
MAX_EXPRESSION = 2000
# At most 60 retained cards: 256 KiB/card keeps decoded images below 16 MiB
# across the panel, including a bounded margin for the current result.
MAX_IMAGE_BYTES = 256 * 1024
MAX_DIMENSION = 2048
MAX_PIXELS = 1024 * 1024
PROCESS_BYTES = 512 * 1024 * 1024
_DELIMITER = re.compile(r"\$\$|(?<!\\)\$|\\\[|\\\(")
def _math_spans(text):
    """Linear delimiter scan; unmatched delimiters cannot trigger regex backtracking."""
    cursor = 0
    while cursor < len(text):
        found = _DELIMITER.search(text, cursor)
        if found is None:
            return
        start = found.start()
        opening = found.group()
        closing = {"$$": "$$", "$": "$", "\\[": "\\]", "\\(": "\\)"}[opening]
        end = text.find(closing, start + len(opening))
        if end < 0:
            return
        expression = text[start + len(opening):end]
        end += len(closing)
        if expression and (opening in {"$$", "\\["} or "\n" not in expression):
            yield start, end, expression, opening in {"$$", "\\["}
        cursor = end


def _code_blocks(text):
    cursor = 0
    while cursor < len(text):
        start = text.find("`", cursor)
        if start < 0:
            yield False, text[cursor:]
            return
        fence = text.startswith("```", start)
        body = text.find("\n", start + 3) + 1 if fence else start + 1
        if fence and body == 0:
            yield False, text[cursor:]
            return
        closing = "```" if fence else "`"
        end = text.find(closing, body)
        if end < 0 and not fence:
            yield False, text[cursor:]
            return
        yield False, text[cursor:start]
        yield True, text[start:] if end < 0 else text[start:end + len(closing)]
        cursor = len(text) if end < 0 else end + len(closing)


@dataclass(frozen=True)
class RenderedAnswer:
    markup: str
    images: tuple[tuple[str, str, int, int], ...] = ()
    diagnostics: tuple[str, ...] = ()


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


def _matrix_cells(expression):
    """One standalone bmatrix, at most 6 x 6; no nesting or array directives."""
    found = re.fullmatch(r"\s*\\begin\{bmatrix\}(.*?)\\end\{bmatrix\}\s*", expression, re.DOTALL)
    if found is None:
        return None
    rows = tuple(tuple(cell.strip() for cell in row.split("&")) for row in found[1].split(r"\\"))
    if (not 1 <= len(rows) <= 6 or not 1 <= len(rows[0]) <= 6
            or any(len(row) != len(rows[0]) or any(not cell for cell in row) for row in rows)):
        return None
    return rows


def _math_allowed(expression):
    if len(expression) > MAX_EXPRESSION:
        return False
    cells = _matrix_cells(expression)
    if cells is not None:
        # Cells use the unchanged scalar grammar; nested environments and row
        # directives cannot enter Matplotlib as TeX commands.
        return all("\\begin" not in cell and "\\end" not in cell and _math_allowed(cell)
                   for row in cells for cell in row)
    depth = 0
    for character in expression:
        depth += (character == "{") - (character == "}")
        if depth < 0 or depth > 8:
            return False
    # Fixed safe spacing only; arbitrary size/space commands remain forbidden.
    allowed = set(["frac", "sqrt", "alpha", "beta", "gamma", "delta", "epsilon", "theta", "lambda", "mu", "nu", "pi", "rho", "sigma", "tau", "phi", "psi", "omega", "Gamma", "Delta", "Theta", "Lambda", "Pi", "Sigma", "Phi", "Psi", "Omega", "times", "cdot", "pm", "leq", "geq", "neq", "infty", "sum", "int", "lim", "sin", "cos", "tan", "log", "exp", "left", "right", "mathrm", "mathbf", "mathit", "text"])
    allowed.update(("quad", "qquad"))
    return depth == 0 and all(command in allowed for command in re.findall(r"\\([A-Za-z]+)", expression))


def _matrix_outline(rows, vector, prop, dpi, font_size):
    """Compose scalar MathText paths inside the existing isolated renderer."""
    from matplotlib.path import Path
    from matplotlib.textpath import TextPath
    from matplotlib.transforms import Affine2D

    # Measure every cell before creating outlines. Coordinates remain typographic
    # points; the caller applies its existing DPI/pixel/byte/path bounds.
    measurements = [[vector.parse("$" + cell + "$", dpi=72, prop=prop) for cell in row] for row in rows]
    widths = [max(row[column].width for row in measurements) for column in range(len(rows[0]))]
    heights = [max(cell.height for cell in row) for row in measurements]
    gap, edge = font_size * .8, font_size * .4
    total_width = sum(widths) + gap * (len(widths) - 1) + edge * 4
    total_height = sum(heights) + gap * (len(heights) - 1) + edge * 2
    scale = dpi / 72
    if (total_width * scale > MAX_DIMENSION or total_height * scale > MAX_DIMENSION
            or total_width * total_height * scale * scale * 4 > MAX_IMAGE_BYTES
            or sum(len(cell.glyphs) + len(cell.rects) for row in measurements for cell in row) > 2000):
        raise ValueError("matrix_resource_limit")
    paths, top = [], total_height - edge
    for index, row in enumerate(rows):
        left = edge * 2
        for column, cell in enumerate(row):
            outline = TextPath((0, 0), "$" + cell + "$", size=font_size, prop=prop, usetex=False)
            bounds = outline.get_extents()
            transform = Affine2D().translate(left + (widths[column] - bounds.width) / 2 - bounds.x0,
                top - (heights[index] - bounds.height) / 2 - bounds.y1)
            paths.append(outline.transformed(transform))
            left += widths[column] + gap
        top -= heights[index] + gap
    # Stroke-like filled rectangles keep bracket geometry bounded and avoid TeX.
    thickness = max(.5, font_size / 18)
    for x, inward in ((0, 1), (total_width, -1)):
        x0, x1 = sorted((x, x + inward * edge))
        for a, b, c, d in ((x0, 0, x1, thickness), (x0, total_height - thickness, x1, total_height),
                           (min(x, x + inward * thickness), 0, max(x, x + inward * thickness), total_height)):
            paths.append(Path([(a, b), (c, b), (c, d), (a, d), (a, b)], closed=True))
    return Path.make_compound_path(*paths)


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
    from matplotlib.textpath import TextPath, text_to_path
    from matplotlib.transforms import Affine2D
    from PIL import Image
    vector = MathTextParser("path")
    prop = FontProperties(size=font_size, math_fontfamily="dejavusans")
    color = tuple(int(foreground[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1,)
    results, used = [], 0
    for expression in expressions[:MAX_EXPRESSIONS]:
        failure = "math_parse_failure"
        try:
            if not _math_allowed(expression):
                failure = "math_unsupported_syntax"
                raise ValueError
            cells = _matrix_cells(expression)
            if cells is not None:
                outline = _matrix_outline(cells, vector, prop, dpi, font_size)
            else:
                source = "$" + expression + "$"
                measured = vector.parse(source, dpi=dpi, prop=prop)
                width, height = math.ceil(measured.width) + 16, math.ceil(measured.height) + 16
                # Reject complexity before outlines; never use unbounded agg math.
                if (not 0 < width <= MAX_DIMENSION or not 0 < height <= MAX_DIMENSION
                        or width * height > MAX_PIXELS or used + width * height * 4 > MAX_IMAGE_BYTES
                        or len(measured.glyphs) > 2000 or len(measured.rects) > 2000):
                    failure = "math_resource_limit"
                    raise ValueError
                outline = TextPath((0, 0), source, size=font_size, prop=prop, usetex=False)
            bounds = outline.get_extents()
            scale = dpi / 72
            width, height = math.ceil(bounds.width * scale) + 4, math.ceil(bounds.height * scale) + 4
            if (len(outline.vertices) > 200000 or not 0 < width <= MAX_DIMENSION
                    or not 0 < height <= MAX_DIMENSION or width * height > MAX_PIXELS
                    or used + width * height * 4 > MAX_IMAGE_BYTES):
                failure = "math_resource_limit"
                raise ValueError
            canvas = RendererAgg(width, height, dpi)
            graphics = canvas.new_gc()
            graphics.set_linewidth(0)
            transform = Affine2D().scale(scale).translate(2 - bounds.x0 * scale, 2 - bounds.y0 * scale)
            canvas.draw_path(graphics, outline, transform, rgbFace=color)
            graphics.restore()
            rgba = np.asarray(canvas.buffer_rgba())
            stream = BytesIO()
            Image.fromarray(rgba).save(stream, format="PNG")
            used += width * height * 4
            results.append((base64.b64encode(stream.getvalue()).decode("ascii"), width, height))
            failure = None
        except (ValueError, RuntimeError, OverflowError, RecursionError, MemoryError) as exc:
            if isinstance(exc, (MemoryError, OverflowError, RecursionError)) or str(exc) == "matrix_resource_limit":
                failure = "math_resource_limit"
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
        process = subprocess.Popen([sys.executable, "-m", __name__, "--math-child"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=flags, env=env)
    except OSError:
        return fallback("math_renderer_unavailable")
    deadline, first = time.monotonic() + 15, True
    failure = "math_timeout"
    try:
        while time.monotonic() < deadline and not (cancellation is not None and cancellation.cancelled):
            try:
                payload = dict(expressions=expressions, foreground=foreground, dpi=dpi, font_size=font_size)
                output, _ = process.communicate(json.dumps(payload).encode() if first else None, timeout=.05)
                if process.returncode != 0 or len(output) > MAX_IMAGE_BYTES * 2:
                    failure = "math_process_failed" if process.returncode else "math_resource_limit"
                    break
                response = json.loads(output)
                if diagnostics is not None:
                    diagnostics.extend(response["diagnostics"])
                return response["products"]
            except subprocess.TimeoutExpired:
                first = False
        return fallback("math_cancelled" if cancellation is not None and cancellation.cancelled else failure)
    finally:
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=5)


def render_answer(text, cancellation=None, *, foreground="#303030", dpi=96, font_size=12, device_scale=1):
    if not 0.5 <= device_scale <= 4:
        raise ValueError("invalid display scale")
    if len(text) > MAX_TEXT:
        return RenderedAnswer("<p>Rendering limit: inspect the raw answer.</p>", diagnostics=("render_text_limit",))
    # Fence bodies never enter math/link parsing.
    blocks = tuple(_code_blocks(text))
    expressions = []
    for is_code, block in blocks:
        if not is_code:
            expressions.extend(expression for _, _, expression, _ in _math_spans(block))
    math_diagnostics = []
    products = typeset(expressions, cancellation, foreground=foreground, dpi=dpi,
                       font_size=font_size, diagnostics=math_diagnostics)
    images, diagnostics, counter = [], [], 0
    def inline(source):
        nonlocal counter
        result, cursor = [], 0
        for start, end, _expression, display in _math_spans(source):
            notation = source[start:end]
            result.append(prose(source[cursor:start]))
            product = products[counter] if counter < len(products) else None
            key = "assistant-math:" + str(counter)
            counter += 1
            if product:
                png, width, height = product
                images.append((key, png, width, height))
                alternative = html.escape(notation, quote=True).replace("\n", " ").replace("|", "&#124;")
                image = f'<img src="{key}" width="{width / device_scale:.0f}" height="{height / device_scale:.0f}" alt="{alternative}" style="vertical-align:middle;">'
                result.append('<div align="center">' + image + '</div>' if display else image)
            else:
                reason = math_diagnostics[counter - 1]
                label = {"math_unsupported_syntax": "unsupported notation", "math_parse_failure": "could not parse notation",
                    "math_resource_limit": "rendering limit", "math_timeout": "rendering timed out",
                    "math_cancelled": "rendering cancelled", "math_renderer_unavailable": "renderer unavailable",
                    "math_process_failed": "isolated renderer failed"}.get(reason, "rendering unavailable")
                result.append("<code>[math fallback] " + html.escape(notation) + "</code> (" + label + ")")
                diagnostics.append(reason)
            cursor = end
        result.append(prose(source[cursor:]))
        return "".join(result)
    def prose(source):
        # Escape everything first. Link destinations never bypass the URL policy.
        if len(source) > 8192:
            diagnostics.append("long_prose_plain_text_fallback")
            return html.escape(source)
        tokens = re.split(r"(!?\[[^\]\n]*\]\([^\s)]+\)|`[^`\n]+`)", source)
        output = []
        for token in tokens:
            link = re.fullmatch(r"\[([^\]\n]*)\]\(([^\s)]+)\)", token)
            if link and safe_url(link[2]):
                output.append(f'<a href="{html.escape(link[2], quote=True)}">{html.escape(link[1])}</a>')
            elif token.startswith("`") and token.endswith("`"):
                output.append("<code>" + html.escape(token[1:-1]) + "</code>")
            else:
                escaped = html.escape(token)
                escaped = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", escaped)
                escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", escaped)
                output.append(escaped)
        return "".join(output)
    output = []
    for is_code, block in blocks:
        if is_code:
            if block.startswith("```"):
                output.append("<pre>" + html.escape(block.split("\n", 1)[-1].removesuffix("```")) + "</pre>")
            else:
                output.append("<code>" + html.escape(block[1:-1]) + "</code>")
            continue
        # Keep multiline display math intact; block formatting only outside it.
        table = False
        for line in inline(block).splitlines():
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
    return RenderedAnswer("".join(output), tuple(images), tuple(dict.fromkeys(diagnostics)))


def populate_answer_browser(browser, rendered):
    """Reuse the closed document; explicitly release previous image resources."""
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QImage, QTextDocument
    document = browser.document()
    document.clear()
    for key in getattr(browser, "_answer_resources", ()):
        document.addResource(QTextDocument.ResourceType.ImageResource, QUrl(key), QImage())
    browser._answer_resources = ()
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

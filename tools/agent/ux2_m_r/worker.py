"""Isolated UX2-M-R experiment. Neither this worker nor its assets ship."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import runpy
import sys
import time
from pathlib import Path

from gui.pyxcybsim_workbench.widgets import assistant_rendering as f6

MAX_REQUEST = f6.MAX_EXPRESSIONS * 13_000 + 1024
HEAP_BYTES = 144 * 1024 * 1024
JS_LAYOUT_SECONDS = 0.75
MAX_BUNDLE_BYTES = 16 * 1024 * 1024
MAX_OUTPUT_BYTES = 256 * 1024
# This is a capability policy. Layout, nesting and macro arguments belong to
# the selected TeX engine. Exclude user macro definitions and indirection.
FORBIDDEN = frozenset({
    "input", "include", "includegraphics", "href", "url", "require", "autoload",
    "htmlClass", "htmlId", "htmlStyle", "htmlData", "style", "class", "cssId",
    "def", "gdef", "edef", "xdef", "newcommand", "renewcommand", "providecommand",
    "newenvironment", "renewenvironment", "let", "futurelet", "csname", "endcsname",
    "catcode", "expandafter", "noexpand", "global", "globaldefs", "DeclareMathOperator",
    "openin", "openout", "read", "write", "special", "label", "ref", "eqref", "unicode",
    "setOptions", "setoptions", "html", "color", "textcolor", "colorbox",
})
COMMAND = re.compile(r"\\([A-Za-z]+|.)", re.DOTALL)
ENTITY = re.compile(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);")


def reason_for_source(tex):
    if len(tex) > f6.MAX_EXPRESSION:
        return "math_resource_limit"
    if any(not char.isprintable() and char not in "\r\n\t" for char in tex):
        return "math_unsupported_syntax"
    if ENTITY.search(tex):
        return "math_html_entity"
    if any(match[1] in FORBIDDEN for match in COMMAND.finditer(tex)):
        return "math_unsupported_command"
    return None


def request():
    wire = sys.stdin.buffer.read(MAX_REQUEST + 1)
    if len(wire) > MAX_REQUEST:
        raise ValueError("request too large")
    data = json.loads(wire)
    if (not isinstance(data, dict) or data.keys() != {"items", "dpi", "points", "foreground", "repeat"}
            or not isinstance(data["items"], list) or len(data["items"]) > f6.MAX_EXPRESSIONS
            or type(data["dpi"]) not in (int, float) or not 48 <= data["dpi"] <= 384
            or type(data["points"]) not in (int, float) or not 6 <= data["points"] <= 36
            or not re.fullmatch(r"#[0-9a-fA-F]{6}", data["foreground"])
            or type(data["repeat"]) is not int or data["repeat"] not in {1, 2}):
        raise ValueError("invalid request")
    for item in data["items"]:
        if (not isinstance(item, list) or len(item) != 2
                or not isinstance(item[0], str) or type(item[1]) is not bool):
            raise ValueError("invalid source item")
    return data


def send(result):
    payload = json.dumps(result, separators=(",", ":")).encode("ascii")
    if len(payload) > f6._WORKER_REPLY_BYTES:
        raise ValueError("reply too large")
    sys.stdout.buffer.write(payload)


def serve(bundle, expected_digest, mode):
    from py_mini_racer import JSEvalException, JSOOMException, JSTimeoutException, MiniRacer

    svg = runpy.run_path(str(Path(__file__).with_name("svg_boundary.py")))
    data = request()
    if not bundle.is_file() or bundle.stat().st_size > MAX_BUNDLE_BYTES:
        raise ValueError("unavailable or oversized static bundle")
    code = bundle.read_bytes()
    if hashlib.sha256(code).hexdigest() != expected_digest:
        raise ValueError("static bundle digest mismatch")

    if mode == "raster":
        from PySide6.QtCore import QCoreApplication
        app = QCoreApplication([])
        assert app is not None

    boot = time.perf_counter()
    with MiniRacer() as js:
        js.set_hard_memory_limit(HEAP_BYTES)
        js.eval(code.decode("utf-8"), timeout_sec=2)
        del code
        assert js.eval("[typeof fetch,typeof require,typeof process,typeof XMLHttpRequest].join(',')") == (
            "undefined,undefined,undefined,undefined"
        )
        boot_ms = (time.perf_counter() - boot) * 1000
        measure = {"version": js.eval("ux2mrVersion"), "v8": js.v8_version, "boot_ms": boot_ms, "passes": []}
        for _ in range(data["repeat"]):
            begin = time.perf_counter()
            products, reasons, sizes = [], [], []
            used = 0
            raster_ms = 0.0
            first_layout_ms = None
            for tex, display in data["items"]:
                reason = reason_for_source(tex)
                product = None
                size = 0
                if reason is None:
                    try:
                        markup = js.call("ux2mrLayout", tex, display, timeout_sec=JS_LAYOUT_SECONDS)
                        if markup is None:
                            raise svg["RasterLimit"]("markup character bound")
                        if not isinstance(markup, str):
                            raise svg["SvgError"]("expected a markup string")
                        if first_layout_ms is None:
                            first_layout_ms = (time.perf_counter() - begin) * 1000
                        size = len(markup.encode("utf-8"))
                        if size > MAX_OUTPUT_BYTES:
                            raise svg["RasterLimit"]("markup byte bound")
                        if mode == "raster":
                            tick = time.perf_counter()
                            picture = svg["prepare_svg"](markup, data["dpi"], data["points"], data["foreground"])
                            if used + picture.cost > f6.MAX_BATCH_IMAGE_BYTES:
                                reason = f6._BATCH_DEFERRED
                            else:
                                png = svg["raster_png"](picture)
                                product = (base64.b64encode(png).decode("ascii"),
                                           picture.width, picture.height, picture.descent)
                                used += picture.cost
                            raster_ms += (time.perf_counter() - tick) * 1000
                        else:
                            product = True
                    except (svg["RasterLimit"], JSOOMException):
                        reason = "math_resource_limit"
                    except svg["MissingGlyph"]:
                        reason = "math_unsupported_glyph"
                    except (svg["SvgError"], JSEvalException, JSTimeoutException) as error:
                        if isinstance(error, JSTimeoutException):
                            reason = "math_timeout"
                        else:
                            reason = "math_parse_failure"
                products.append(product)
                reasons.append(reason)
                sizes.append(size)
                if reason == f6._BATCH_DEFERRED:
                    remaining = len(data["items"]) - len(products)
                    products.extend([None] * remaining)
                    reasons.extend([reason] * remaining)
                    break
            measure["passes"].append(dict(elapsed_ms=(time.perf_counter() - begin) * 1000,
                                          first_layout_ms=first_layout_ms, raster_ms=raster_ms, bytes=sizes))
    if mode == "raster":
        send(dict(products=products, diagnostics=reasons))
    else:
        send(dict(products=products, diagnostics=reasons, measure=measure))


if __name__ == "__main__":
    job = f6._limit_process()
    if len(sys.argv) != 4 or sys.argv[3] not in {"layout", "raster"}:
        raise SystemExit(2)
    serve(Path(sys.argv[1]), sys.argv[2], sys.argv[3])

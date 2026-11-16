"""Offline, optional MathJax worker backend. Importing this module loads no GUI runtime."""
from __future__ import annotations

import gzip
import hashlib
import re
import sys
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from html.entities import html5
from importlib import metadata, resources
from io import BytesIO

MAX_EXPRESSION = 2000
MAX_GROUP_DEPTH = 64
MAX_DIMENSION = 2048
MAX_PIXELS = 1024 * 1024
MAX_IMAGE_BYTES = 256 * 1024
MAX_SVG_BYTES = 256 * 1024

MATHJAX_VERSION = "4.1.3"
MINI_RACER_VERSION = "0.14.1"
V8_VERSION = "15.7.112.43"
BUNDLE_NAME = "mathjax-svg.js.gz"
BUNDLE_SHA256 = "0bfa3b3f08a931c6af0eb4a5d4239352846aa15d87a590d976b058e7fd28d98f"
BUNDLE_GZIP_SHA256 = "59be6dce3f379a0d0c7878a83fd812f7c0dc565ebfb45d1db20718feb34b0150"
_MAX_BUNDLE = 8 * 1024 * 1024
_MAX_ARCHIVE = 4 * 1024 * 1024
_HEAP_BYTES = 144 * 1024 * 1024
_LAYOUT_SECONDS = 0.75

# Restrict capabilities here. MathJax owns mathematical grammar and layout.
_FORBIDDEN = frozenset({
    "input", "include", "includegraphics", "href", "url", "require", "autoload",
    "htmlClass", "htmlId", "htmlStyle", "htmlData", "style", "class", "cssId",
    "def", "gdef", "edef", "xdef", "newcommand", "renewcommand", "providecommand", "newcolumntype",
    "newenvironment", "renewenvironment", "let", "futurelet", "csname", "endcsname",
    "catcode", "expandafter", "noexpand", "global", "globaldefs", "DeclareMathOperator",
    "openin", "openout", "read", "write", "special", "label", "ref", "eqref", "unicode",
    "setOptions", "setoptions", "html", "color", "textcolor", "colorbox",
})
_TOKEN = re.compile(r"\\([A-Za-z]+|.)|[{}]", re.DOTALL)
_ENTITY = re.compile(r"&(#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);")


class MathLimitError(ValueError):
    """An individual expression exceeds a resource limit."""


class MathUnavailable(RuntimeError):
    """The selected local backend could not start."""


class MathSyntaxError(ValueError):
    """A bounded diagnostic for a failed expression."""


@dataclass(frozen=True, slots=True)
class MathExpression:
    tex: str
    display: bool = False


def source_problem(tex):
    """Screen text for resource and capability policy without rewriting it."""
    if len(tex) > MAX_EXPRESSION:
        return "math_resource_limit"
    if any(not char.isprintable() and char not in "\r\n\t" for char in tex):
        return "math_unsupported_syntax"
    if any(match[1].startswith("#") or match[0][1:] in html5 for match in _ENTITY.finditer(tex)):
        return "math_html_entity"
    depth = 0
    for token in _TOKEN.finditer(tex):
        if token[1] in _FORBIDDEN:
            return "math_unsupported_command"
        if token[0] == "{":
            depth += 1
            if depth > MAX_GROUP_DEPTH:
                return "math_resource_limit"
        elif token[0] == "}":
            depth = max(0, depth - 1)
    return None


def read_mathjax_bundle():
    """Read and verify the static bundle from the installed package."""
    bundle = resources.files("gui.pyxcybsim_workbench").joinpath("resources", "mathjax", BUNDLE_NAME)
    with bundle.open("rb") as stream:
        compressed = stream.read(_MAX_ARCHIVE + 1)
    if len(compressed) > _MAX_ARCHIVE or hashlib.sha256(compressed).hexdigest() != BUNDLE_GZIP_SHA256:
        raise MathUnavailable("MathJax archive integrity check failed")
    with gzip.GzipFile(fileobj=BytesIO(compressed)) as stream:
        code = stream.read(_MAX_BUNDLE + 1)
    if len(code) > _MAX_BUNDLE or hashlib.sha256(code).hexdigest() != BUNDLE_SHA256:
        raise MathUnavailable("MathJax bundle integrity check failed")
    return code.decode("utf-8")


@contextmanager
def mathjax_layout():
    """Open one private interpreter for a bounded batch in the worker."""
    if sys.platform != "win32":
        raise MathUnavailable("The selected renderer is packaged for Windows x64")
    try:
        from py_mini_racer import (
            JSEvalException,
            JSOOMException,
            JSTimeoutException,
            LibNotFoundError,
            MiniRacer,
            init_mini_racer,
        )
        from PySide6.QtCore import QCoreApplication
        from PySide6.QtSvg import QtSvg
    except (ImportError, OSError) as error:
        raise MathUnavailable("Local math runtime imports failed") from error

    with ExitStack() as stack:
        try:
            if (metadata.version("mini-racer") != MINI_RACER_VERSION
                    or not hasattr(QtSvg.Option, "Tiny12FeaturesOnly")):
                raise MathUnavailable("Unsupported local math runtime")
            code = read_mathjax_bundle()
            app = QCoreApplication.instance() or QCoreApplication([])
            init_mini_racer(flags=("--single-threaded", "--jitless",
                                   "--disallow-code-generation-from-strings"))
            js = stack.enter_context(MiniRacer())
            js.set_hard_memory_limit(_HEAP_BYTES)
            js.eval(code, timeout_sec=3)
            del code
            if (js.v8_version != V8_VERSION or js.eval("ux2mrVersion", timeout_sec=.2) != MATHJAX_VERSION
                    or js.eval("[typeof fetch,typeof require,typeof process,typeof XMLHttpRequest,"
                               "typeof WebAssembly].join(',')", timeout_sec=.2)
                    != "undefined,undefined,undefined,undefined,undefined"
                    or not js.eval("(() => { try { new Function('return 1'); return false; }"
                                   " catch (error) { return error.name === 'EvalError'; } })()", timeout_sec=.2)):
                raise MathUnavailable("Unexpected local math runtime")
        except (ImportError, OSError, EOFError, UnicodeError, LibNotFoundError,
                JSEvalException, JSTimeoutException, JSOOMException) as error:
            raise MathUnavailable("Local math runtime initialization failed") from error

        def layout(expression: MathExpression):
            try:
                svg = js.call("ux2mrLayout", expression.tex, expression.display, timeout_sec=_LAYOUT_SECONDS)
            except JSTimeoutException as error:
                raise MathSyntaxError("math_timeout") from error
            except JSOOMException as error:
                raise MathLimitError from error
            except JSEvalException as error:
                raise MathSyntaxError("math_parse_failure") from error
            if svg is None:
                raise MathLimitError
            if not isinstance(svg, str):
                raise MathSyntaxError("math_unsafe_svg")
            return svg

        yield layout
        # Retain the Qt owner through the entire isolate and raster lifetime.
        del app

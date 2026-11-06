"""Restricted Assistant math grammar and path composition, with no TeX engine."""
from __future__ import annotations

import re
from dataclasses import dataclass
from html.entities import html5
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from matplotlib.path import Path

MAX_EXPRESSION = 2000
MAX_NESTING = 8
MAX_ROWS = 6
MAX_COLUMNS = 6
MAX_MATRICES = 3
MAX_ELEMENTS = 48
MAX_GLYPHS = 2000
MAX_VERTICES = 200_000
MAX_DIMENSION = 2048
MAX_PIXELS = 1024 * 1024
MAX_IMAGE_BYTES = 256 * 1024

_COMMANDS = frozenset({
    "frac", "dfrac", "sqrt",
    "alpha", "beta", "gamma", "delta", "epsilon", "varepsilon", "zeta", "eta", "theta",
    "vartheta", "iota", "kappa", "lambda", "mu", "nu", "xi", "pi", "varpi", "rho",
    "varrho", "sigma", "varsigma", "tau", "upsilon", "phi", "varphi", "chi", "psi", "omega",
    "Gamma", "Delta", "Theta", "Lambda", "Xi", "Pi", "Sigma", "Upsilon", "Phi", "Psi", "Omega",
    "times", "cdot", "pm", "mp", "div", "leq", "geq", "ne", "neq", "approx", "sim",
    "simeq", "equiv", "propto", "in", "notin", "infty", "to",
    "sum", "prod", "int", "oint", "lim", "min", "max", "sin", "cos", "tan", "log",
    "ln", "exp", "partial", "nabla", "dot", "ddot", "hat", "bar", "vec", "overline", "vdots",
    "left", "right", "langle", "rangle", "vert", "Vert",
    "mathrm", "mathbf", "mathit", "mathsf", "mathtt", "mathcal", "mathbb", "boldsymbol",
    "text", "operatorname", "thinspace", "enspace", "quad", "qquad", "degree",
})
_SYMBOLS = frozenset(r",:;!/> |{}%_")
_TOKEN = re.compile(r"\\(?:[A-Za-z]+|[^\r\n])?|[{}&]")
_ENVIRONMENT = re.compile(r"\\begin\{(aligned|bmatrix|pmatrix)\}(.*?)\\end\{\1\}", re.DOTALL)
_HTML_ENTITY = re.compile(r"&(#[0-9]+;|#[xX][0-9a-fA-F]+;|[A-Za-z][A-Za-z0-9]*;)")


class MathSyntaxError(ValueError):
    """Notation outside the supported grammar."""


class MathLimitError(ValueError):
    """A bounded layout or raster budget would be exceeded."""


@dataclass(frozen=True)
class Grid:
    environment: str
    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Equation:
    parts: tuple[str | Grid, ...]
    boxed: bool


def _check_depth(expression):
    depth = 0
    for token in _TOKEN.finditer(expression):
        depth += (token[0] == "{") - (token[0] == "}")
        if depth > MAX_NESTING:
            raise MathLimitError
        if depth < 0:
            raise MathSyntaxError
    if depth:
        raise MathSyntaxError


def _scalar(expression):
    """Check commands and grouping before handing any input to MathText."""
    _check_depth(expression)
    delimiters = 0
    for match in _TOKEN.finditer(expression):
        token = match[0]
        if token == "&":
            raise MathSyntaxError
        if token in (r"\begin", r"\end"):
            raise MathSyntaxError("math_invalid_environment")
        if token.startswith("\\"):
            command = token[1:]
            if command not in _COMMANDS and command not in _SYMBOLS:
                reason = "math_unsupported_command" if command.isalpha() else "math_unsupported_escape"
                raise MathSyntaxError(reason)
        delimiters += (token == r"\left") - (token == r"\right")
        if delimiters > MAX_NESTING:
            raise MathLimitError
        if delimiters < 0:
            raise MathSyntaxError("math_invalid_delimiter")
    if delimiters:
        raise MathSyntaxError("math_invalid_delimiter")
    # MathText rejects literal newlines. Only the parser input uses TeX's
    # ordinary inter-token whitespace treatment. Original Markdown is separate.
    return re.sub(r"\r\n?|\n|\t", " ", expression)


def _grid(environment, body):
    rows: list[list[str]] = [[]]
    start = depth = 0
    for match in _TOKEN.finditer(body):
        token = match[0]
        depth += (token == "{") - (token == "}")
        if depth or token not in ("&", r"\\"):
            continue
        rows[-1].append(body[start:match.start()].strip())
        start = match.end()
        if token == r"\\":
            if body[start:].lstrip().startswith(("[", "*")):
                raise MathSyntaxError("math_invalid_grid")  # TeX row modifiers are outside the grammar.
            rows.append([])
    rows[-1].append(body[start:].strip())
    columns = len(rows[0])
    if len(rows) > MAX_ROWS or any(len(row) > MAX_COLUMNS for row in rows):
        raise MathLimitError
    if ((environment == "aligned" and columns != 2)
            or any(len(row) != columns or not all(row) for row in rows)):
        raise MathSyntaxError("math_invalid_grid")
    return Grid(environment, tuple(tuple(_scalar(cell) for cell in row) for row in rows))


def parse_equation(expression):
    if len(expression) > MAX_EXPRESSION:
        raise MathLimitError
    if ("$" in expression or any(not ch.isprintable() and ch not in "\t\r\n" for ch in expression)):
        raise MathSyntaxError
    # Keep HTML references literal. An unknown name can be ordinary cell text.
    if any(entity.startswith("#") or entity in html5 for entity in _HTML_ENTITY.findall(expression)):
        raise MathSyntaxError("math_html_entity")
    expression = expression.strip()
    _check_depth(expression)
    boxed = expression.startswith(r"\boxed{")
    if boxed:
        if not expression.endswith("}"):
            raise MathSyntaxError
        expression = expression[len(r"\boxed{"):-1].strip()
        _check_depth(expression)

    parts: list[str | Grid] = []
    start = grids = elements = 0
    for match in _ENVIRONMENT.finditer(expression):
        if scalar := expression[start:match.start()].strip():
            if parts and scalar.startswith(("_", "^", "'")):
                raise MathSyntaxError  # A script on a composite needs its own layout.
            parts.append(_scalar(scalar))
            elements += 1
        grid = _grid(*match.groups())
        parts.append(grid)
        grids += 1
        elements += sum(map(len, grid.rows))
        start = match.end()
    if tail := expression[start:].strip():
        if parts and tail.startswith(("_", "^", "'")):
            raise MathSyntaxError
        parts.append(_scalar(tail))
        elements += 1
    if not parts:
        raise MathSyntaxError
    if len(parts) != 1 and any(isinstance(p, Grid) and p.environment == "aligned" for p in parts):
        raise MathSyntaxError("math_invalid_environment")
    if grids > MAX_MATRICES or elements > MAX_ELEMENTS:
        raise MathLimitError
    return Equation(tuple(parts), boxed)


@dataclass(frozen=True)
class _Ink:
    path: Path
    width: float
    ascent: float
    descent: float


def _grid_outline(grid, scalar_outline, size):
    from matplotlib.path import Path
    from matplotlib.transforms import Affine2D

    rows = [[scalar_outline(cell) for cell in row] for row in grid.rows]
    if any(not len(cell.path.vertices) for row in rows for cell in row):
        raise MathSyntaxError("math_invalid_grid")
    widths = [max(cell.width for cell in column) for column in zip(*rows, strict=True)]
    aligned = grid.environment == "aligned"
    edge = 0 if aligned else size * .42
    column_gap = size * (.4 if aligned else .76)
    row_gap = size * .4
    metrics = [(max(cell.ascent for cell in row), max(cell.descent for cell in row)) for row in rows]
    height = sum(a + d for a, d in metrics) + row_gap * (len(rows) - 1) + 2 * edge
    width = sum(widths) + column_gap * (len(widths) - 1) + 4 * edge
    # The mathematical axis sits above the typographic baseline. Adjacent
    # matrices, vectors and scalar operators therefore share a visual axis.
    axis = size * .23
    top = axis + height / 2 - edge
    paths = []
    for row, (ascent, descent) in zip(rows, metrics, strict=True):
        left = 2 * edge
        for col, cell in enumerate(row):
            slack = widths[col] - cell.width
            shift = (slack if col == 0 else 0) if aligned else slack / 2
            paths.append(cell.path.transformed(Affine2D().translate(left + shift, top - ascent)))
            left += widths[col] + column_gap
        top -= ascent + descent + row_gap
    if not aligned:
        bottom, top = axis - height / 2, axis + height / 2
        thickness = max(.5, size / 18)
        if grid.environment == "bmatrix":
            delimiter = Path.make_compound_path(
                _rectangle(0, bottom, thickness, top),
                _rectangle(thickness, bottom, edge, bottom + thickness),
                _rectangle(thickness, top - thickness, edge, top),
            )
        else:
            # Two cubic curves form one thin parenthesis. The right delimiter
            # mirrors the left one, keeping identical geometry at any height.
            inset = height * .22
            delimiter = Path(
                [(edge, top), (0, top - inset), (0, bottom + inset), (edge, bottom),
                 (edge + thickness, bottom), (thickness, bottom + inset),
                 (thickness, top - inset), (edge + thickness, top), (edge, top)],
                [Path.MOVETO, *([Path.CURVE4] * 3), Path.LINETO, *([Path.CURVE4] * 3), Path.CLOSEPOLY],
            )
        paths.extend((delimiter, delimiter.transformed(Affine2D().scale(-1, 1).translate(width, 0))))
    return _Ink(Path.make_compound_path(*paths), width, axis + height / 2, height / 2 - axis)


def _rectangle(x0, y0, x1, y1):
    from matplotlib.path import Path

    return Path([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], closed=True)


def equation_outline(equation, parser, font, dpi, available_bytes):
    """Measure scalar parts and share glyph and path budgets across the layout."""
    from matplotlib.path import Path
    from matplotlib.textpath import TextPath
    from matplotlib.transforms import Affine2D

    # Reserve the drawn frame and delimiter rules before allocating paths.
    rules = {"aligned": 0, "bmatrix": 6, "pmatrix": 2}
    glyphs = (4 if equation.boxed else 0) + sum(
        rules[part.environment] for part in equation.parts if isinstance(part, Grid)
    )
    vertices = 0
    size, scale = font.get_size_in_points(), dpi / 72

    def scalar_outline(expression):
        nonlocal glyphs, vertices
        source = "$" + expression + "$"
        measured = parser.parse(source, dpi=72, prop=font)
        glyphs += len(measured.glyphs) + len(measured.rects)
        if (glyphs > MAX_GLYPHS or max(measured.width, measured.height) * scale > MAX_DIMENSION
                or measured.width * measured.height * scale**2 * 4 > available_bytes):
            raise MathLimitError
        # MathText uses the currency glyph as its missing-glyph marker. A
        # substitution would silently change the expression a reader sees.
        if any(glyph[2] == 0xA4 for glyph in measured.glyphs):
            raise MathSyntaxError("math_unsupported_glyph")
        # MathText can report a space as a glyph with advance and no ink.
        # Skip TextPath construction when the measured run has no ink height.
        if not (measured.glyphs or measured.rects) or measured.height <= 0:
            return _Ink(Path.make_compound_path(), measured.width, 0, 0)
        path = TextPath((0, 0), source, size=size, prop=font, usetex=False)
        vertices += len(path.vertices)
        if vertices > MAX_VERTICES:
            raise MathLimitError
        if not len(path.vertices):
            return _Ink(path, measured.width, 0, 0)
        bounds = path.get_extents()
        if bounds.width <= 0 or bounds.height <= 0:
            return _Ink(Path.make_compound_path(), measured.width, 0, 0)
        left = min(0, bounds.x0)
        return _Ink(path.transformed(Affine2D().translate(-left, 0)),
                    max(measured.width, bounds.x1) - left, max(0, bounds.y1), max(0, -bounds.y0))

    paths, left = [], 0
    for part in equation.parts:
        ink = _grid_outline(part, scalar_outline, size) if isinstance(part, Grid) else scalar_outline(part)
        paths.append(ink.path.transformed(Affine2D().translate(left, 0)))
        left += ink.width + size * .24
    outline = Path.make_compound_path(*paths)
    if not len(outline.vertices):
        raise ValueError("empty math")
    if equation.boxed:
        bounds = outline.get_extents()
        margin, stroke = size * .34, max(.5, size / 18)
        x0, x1 = bounds.x0 - margin, bounds.x1 + margin
        y0, y1 = bounds.y0 - margin, bounds.y1 + margin
        outline = Path.make_compound_path(
            outline, _rectangle(x0, y0, x1, y0 + stroke), _rectangle(x0, y1 - stroke, x1, y1),
            _rectangle(x0, y0 + stroke, x0 + stroke, y1 - stroke),
            _rectangle(x1 - stroke, y0 + stroke, x1, y1 - stroke),
        )
    return outline

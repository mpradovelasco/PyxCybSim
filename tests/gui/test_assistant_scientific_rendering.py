"""Scientific presentation corpus. These are display fixtures, without model execution."""
from __future__ import annotations

import base64
import html
import inspect
import json
import os
import struct
import subprocess
import sys
import time
import zlib
from contextlib import contextmanager
from io import BytesIO
from threading import Timer

import pytest

from gui.pyxcybsim_workbench.widgets import assistant_math_svg as svg
from gui.pyxcybsim_workbench.widgets import assistant_rendering as renderer
from gui.pyxcybsim_workbench.widgets.assistant_math import MathExpression
from gui.pyxcybsim_workbench.widgets.assistant_rendering import (
    MAX_IMAGE_BYTES,
    _math_spans,
    render_answer,
    typeset,
)
from gui.pyxcybsim_workbench.widgets.assistant_transcript import response_text

pytestmark = pytest.mark.sandbox

# The amount-state order and rates follow TwoCompDepot's KCORE and observables.
CONCENTRATION = r"C_p(t)=\frac{A_c(t)}{V_c}"
CENTRAL = r"\frac{dA_c}{dt}=-\frac{CL+Q}{V_c}A_c+\frac{Q}{V_p}A_p"
PERIPHERAL = r"\frac{dA_p}{dt}=\frac{Q}{V_c}A_c-\frac{Q}{V_p}A_p"
PK_SYSTEM = (
    r"\begin{aligned}" + CENTRAL.replace("=", "&=", 1) + r"+u_c(t) \\ "
    + PERIPHERAL.replace("=", "&=", 1) + r"\end{aligned}"
)
BOXED_SYSTEM = r"\boxed{" + PK_SYSTEM + "}"
AUTHOR_SYSTEM = r"""\begin{aligned}
    \frac{dA_c}{dt} &= -(k_{10}+k_{12})A_c+k_{21}A_p+u(t) \\
    \frac{dA_p}{dt} &= k_{12}A_c-k_{21}A_p
\end{aligned}"""
RATE_MATRIX = (
    r"\begin{bmatrix}-\frac{CL+Q}{V_c}&\frac{Q}{V_p}\\"
    r"\frac{Q}{V_c}&-\frac{Q}{V_p}\end{bmatrix}"
)
STATE_VECTOR = r"\begin{pmatrix}A_c\\A_p\end{pmatrix}"
MATRIX_EQUATION = r"\dot{\mathbf{A}}=" + RATE_MATRIX + STATE_VECTOR
LONG_EQUATION = (
    r"\mathrm{AUC}_{0-t_n}=\sum_{i=1}^{n}"
    r"\frac{\left(C_p(t_i)+C_p(t_{i-1})\right)(t_i-t_{i-1})}{2}"
    r",\qquad C_p(t_i)=\frac{A_c(t_i)}{V_c}"
)
CHARACTERISTIC = r"\text{det}(A-\lambda I)=0"
EIGENVALUES = r"""\lambda_{1,2} =
\frac{-\text{trace}(A)\pm
\sqrt{\text{trace}(A)^2-4\cdot\text{det}(A)}}{2}"""
TRACE = r"\text{trace}(A)=-(k_{10}+2k_{12})"
DETERMINANT = "\\text{det}(A)\r\n\t" r"=(k_{10}+k_{12})k_{21}-k_{12}k_{21}"
VECTOR_SUM = r"""\begin{bmatrix}
C_{1}(t)\\
C_{2}(t)\\
\vdots\\
C_{10}(t)
\end{bmatrix}
=
\sum_{n=1}^{10}\vec{v}_n e^{\lambda_n t}"""

# The author's follow-up supplied excerpts extracted from Copy, with the
# complete original response unavailable. Keep their whitespace as supplied.
COPIED_SMOKE_BLOCKS = (
    "\\[ \n" r"\text{det}(A - \lambda I) = 0" "\n\\]",
    "\\[ \n" r"\lambda_{1,2} = \frac{- \text{trace}(A) \pm \sqrt{\text{trace}(A)^2 - 4 \cdot \text{det}(A)}}{2}"
    "\n\\]",
    "\\[\n\n" r"\text{trace}(A) = -(k_{10} + 2 k_{12}) " "\n\n\\]",
    "\\[\n\n" r"\text{det}(A) = (k_{10} + k_{12})k_{21} - k_{12}k_{21} " "\n\n\\]",
    r"""\[

   \begin{bmatrix} C_{1}(t) \\ C_{2}(t) \\ \vdots \\ C_{10}(t) \end{bmatrix}

   = \sum_{n=1}^{10} \vec{v}_n e^{\lambda_n t}

   \]""",
)

ORDINARY = [
    ("concentration", CONCENTRATION),
    ("central derivative", CENTRAL),
    ("AUC integral", r"\mathrm{AUC}_{0-\infty}=\int_{0}^{\infty}C_p(t)\,dt"),
    ("nested fractions", r"\frac{1}{1+\frac{C_p}{EC_{50}}}"),
    ("root and functions", r"\sqrt{\sigma^2}\geq 0,\quad \log(\exp(\lambda t))=\lambda t"),
    ("sum and limit", r"\lim_{n\to\infty}\sum_{i=1}^{n}C_i"),
    ("partial derivative", r"\frac{\partial E}{\partial C_p}\neq 0"),
    ("Hill response", r"E=E_0+\frac{E_{\max}C_p^n}{EC_{50}^n+C_p^n}"),
    ("units and spacing", r"CL=1.2\;\text{L h}^{-1},\qquad C_p=0.4\,\mathrm{mg}/\mathrm{L}"),
    ("fonts and delimiters", r"\left[\mathbf{A}_{\mathrm{dep}}-\mathit{A}_c\right]\in\mathbb{R}"),
    ("unicode signs", "C_p ≥ 0, λ = −1"),
    ("explicit display fraction", r"\dfrac{\partial E}{\partial C_p}"),
    ("fixed spacing", r"a\,b\:c\;d\!e\ f\quad g\qquad h"),
    ("operator and bold symbol", r"\operatorname{erf}(x)\propto\boldsymbol{\alpha}"),
    ("multiline scalar", r"\frac{A_c}{V_c}" + "\n" + r"+\frac{A_p}{V_p}"),
    ("long display", LONG_EQUATION),
]

COMPOSITE = [
    ("boxed scalar", r"\boxed{" + CONCENTRATION + "}"),
    ("bmatrix", RATE_MATRIX),
    ("pmatrix column", STATE_VECTOR),
    ("row vector", r"\begin{bmatrix}A_c&A_p&A_{\mathrm{dep}}\end{bmatrix}"),
    ("matrix equation", MATRIX_EQUATION),
    ("aligned", AUTHOR_SYSTEM),
    ("boxed aligned", BOXED_SYSTEM),
]

MIXED = (
    "# Two-compartment model\n"
    r"At time \(t\), $C_p$ and $A_c$ are measured quantities. \$5 is literal." "\n\n"
    r"\[" + BOXED_SYSTEM + r"\]" "\n\n"
    "- See the units table and the literal `` `$no_math$` ``.\n\n"
    "| Quantity | Unit |\n| --- | --- |\n"
    r"| $C_p$ | $\mathrm{mg}/\mathrm{L}$ |" "\n"
    r"| $\left|A_c\right|$ | amount |" "\n\n"
    "~~~python\nprint('$literal$')\n~~~\n"
    "````modelica\n// $not_math$ and a ``` fence-looking token\n````\n"
    "~~~latex\n\\[\\input{private.tex}\\]\n~~~\n"
    "<script>alert(1)</script> ![pixel](https://invalid.test/pixel) [file](file:///secret)\n"
    r"Unsupported $\input{private.tex}$ and incomplete \(x."
)


@pytest.mark.parametrize("expression", [CONCENTRATION, CENTRAL, r"\mathrm{AUC}_{0-\infty}"], ids=[
    "concentration", "central derivative", "AUC label",
])
def test_baseline_scientific_scalars_render(expression):
    answer = render_answer(r"\[" + expression + r"\]")
    assert len(answer.images) == 1 and not answer.diagnostics


@pytest.mark.parametrize("expression", [
    CHARACTERISTIC, EIGENVALUES, TRACE, DETERMINANT, VECTOR_SUM,
], ids=["characteristic", "eigenvalues", "trace", "determinant", "vector-sum"])
def test_author_smoke_canonical_notation(expression):
    original = "\\[\r\n" + expression + "\r\n\\]"
    assert list(_math_spans(original)) == [(0, len(original), "\r\n" + expression + "\r\n", True)]
    answer = render_answer(original)
    assert len(answer.images) == 1 and not answer.diagnostics


@pytest.mark.parametrize("original", COPIED_SMOKE_BLOCKS,
                         ids=["characteristic", "eigenvalues", "trace", "determinant", "vector-sum"])
def test_author_smoke_copied_excerpt_renders(original):
    assert list(_math_spans(original)) == [(0, len(original), original[2:-2], True)]
    answer = render_answer(original)
    assert len(answer.images) == 1 and not answer.diagnostics


def test_author_smoke_sends_exact_source_and_display_mode(monkeypatch):
    expressions = []
    real_typeset = renderer.typeset

    def inspect(items, *args, **kwargs):
        expressions.extend(items)
        return real_typeset(items, *args, **kwargs)

    monkeypatch.setattr(renderer, "typeset", inspect)
    inline = EIGENVALUES.replace("\n", " ")
    source = r"\[" + VECTOR_SUM + r"\]" + " and " + r"\(" + inline + r"\)"
    answer = render_answer(source)
    assert expressions == [MathExpression(VECTOR_SUM, True), MathExpression(inline, False)]
    assert len(answer.images) == 2 and not answer.diagnostics
    assert [source[lo:hi] for lo, hi in answer.image_spans] == [
        r"\[" + VECTOR_SUM + r"\]", r"\(" + inline + r"\)",
    ]


@pytest.mark.parametrize(("literal", "canonical"), [
    (r"\lambda\_{1,2}", r"\lambda_{1,2}"),
    (r"\text{trace}(A)=-(k\_{10}+2k\_{12})", TRACE),
    (r"\text{det}(A)=(k\_{10}+k\_{12})k\_{21}-k\_{12}k\_{21}", DETERMINANT),
])
def test_author_smoke_escaped_underscore_stays_literal(literal, canonical):
    escaped, indexed = typeset([literal, canonical])
    assert escaped and indexed and escaped[0] != indexed[0]


@pytest.mark.parametrize(("expression", "reason"), [
    (r"\text{trace}(A)&#x20;=-(k_{10}+2k_{12})", "math_html_entity"),
    (r"\text{det}(A)&#x20;=(k\_{10}+k\_{12})k\_{21}-k\_{12}k\_{21}", "math_html_entity"),
    (r"\begin{bmatrix}a&#32;\end{bmatrix}", "math_html_entity"),
    (r"\text{trace}(A)&nbsp;=-(k_{10}+2k_{12})", "math_html_entity"),
    (r"\begin{bmatrix}C_1&amp;\vdots\end{bmatrix}", "math_html_entity"),
    (r"\begin{aligned}a&nbsp;=b\end{aligned}", "math_html_entity"),
    (r"\left(\lambda_{1,2}", "math_parse_failure"),
    (r"\notAnAssistantCommand{A}", "math_parse_failure"),
    (r"\frac{\lambda_{1,2}}", "math_parse_failure"),
])
def test_author_smoke_escaped_or_entity_math_falls_back_exactly(expression, reason):
    original = "\\[\r\n" + expression + "\r\n\\]"
    answer = render_answer(original)
    assert not answer.images and answer.diagnostics == (reason,)
    assert answer.math_fallback[0] == reason and len(answer.math_fallback[1]) <= 97
    assert answer.markup == "<pre>" + html.escape(original) + "</pre>"
    assert response_text(original) == original


@pytest.mark.parametrize(("environment", "body"), [
    ("bmatrix", r"C_1&\vdots"),
    ("bmatrix", "a&stage;"),
    ("aligned", "a&=b"),
])
def test_html_entity_detection_preserves_grid_separators(environment, body):
    expression = rf"\begin{{{environment}}}{body}\end{{{environment}}}"
    answer = render_answer(r"\[" + expression + r"\]")
    assert len(answer.images) == 1 and not answer.diagnostics


@pytest.mark.parametrize("_label,expression", ORDINARY + COMPOSITE,
                         ids=[label for label, _ in ORDINARY + COMPOSITE])
def test_real_child_renders_scientific_corpus(_label, expression):
    from PIL import Image

    result = render_answer(r"\[" + expression + r"\]")
    assert not result.diagnostics
    assert len(result.images) == 1
    _, encoded, width, height = result.images[0]
    assert width * height * 4 <= MAX_IMAGE_BYTES
    with Image.open(BytesIO(base64.b64decode(encoded))) as image:
        assert image.size == (width, height)
        x0, y0, x1, y1 = image.getchannel("A").getbbox()
        assert 0 < x0 < x1 < width and 0 < y0 < y1 < height


def test_pk_composition_preserves_order_sign_and_alignment_boundary():
    changed_sign = MATRIX_EQUATION.replace(r"-\frac{CL+Q}", r"+\frac{CL+Q}", 1)
    changed_order = MATRIX_EQUATION.replace(r"A_c\\A_p", r"A_p\\A_c", 1)
    originals = (MATRIX_EQUATION, changed_sign, changed_order, BOXED_SYSTEM)
    assert len(set(originals)) == 4
    products = typeset([MathExpression(tex, True) for tex in originals])
    assert all(products) and len({product[0] for product in products}) == 4


def test_real_alignment_and_outer_border_geometry():
    from PIL import Image

    aligned = r"\begin{aligned}\mathrm{AAAA}&=7\\B&=7\end{aligned}"
    aligned_png, boxed_png = typeset([aligned, r"\boxed{" + aligned + "}"])
    with Image.open(BytesIO(base64.b64decode(aligned_png[0]))) as image:
        alpha = image.getchannel("A")
        ink_rows = [y for y in range(image.height) if alpha.crop((0, y, image.width, y + 1)).getbbox()]
        gap = next(a for a, b in zip(ink_rows, ink_rows[1:], strict=False) if b - a > 1)

        def last_two_glyph_starts(top, bottom):
            band = alpha.crop((0, top, image.width, bottom))
            columns = [bool(band.crop((x, 0, x + 1, band.height)).getbbox()) for x in range(band.width)]
            return [x for x, active in enumerate(columns) if active and (not x or not columns[x - 1])][-2:]

        assert last_two_glyph_starts(0, gap + 1) == last_two_glyph_starts(gap + 1, image.height)
    with Image.open(BytesIO(base64.b64decode(boxed_png[0]))) as image:
        alpha = image.getchannel("A")
        left, top, right, bottom = alpha.getbbox()
        assert all(alpha.getpixel((x, top)) for x in range(left + 1, right - 1))
        assert all(alpha.getpixel((x, bottom - 1)) for x in range(left + 1, right - 1))
        assert all(alpha.getpixel((left, y)) and alpha.getpixel((right - 1, y)) for y in range(top + 1, bottom - 1))


def test_real_child_rejects_unsupported_notation_and_missing_glyphs():
    unsupported = [
        (r"\begin{notAnEnvironment}x\end{notAnEnvironment}", "math_parse_failure"),
        (r"\begin{aligned}a&=b\end{pmatrix}", "math_parse_failure"),
        (r"\input{secrets.tex}", "math_unsupported_command"),
        (r"\href{https://invalid.test}{x}", "math_unsupported_command"),
        (r"\includegraphics{file:///secret.png}", "math_unsupported_command"),
        (r"\write18{whoami}", "math_unsupported_command"),
        (r"\require{html}", "math_unsupported_command"),
        (r"\def\a{\a}\a", "math_unsupported_command"),
        (r"\left(x", "math_parse_failure"),
        (r"\frac{a}", "math_parse_failure"),
        ("🧪", "math_unsupported_glyph"),
    ]
    diagnostics = []
    expressions, reasons = zip(*unsupported, strict=True)
    assert typeset(expressions, diagnostics=diagnostics) == [None] * len(expressions)
    assert diagnostics == list(reasons)


def test_composite_resource_bounds_are_shared():
    wide = r"\boxed{\begin{aligned}A&=" + "x" * 1900 + r"\end{aligned}}"
    four_grids = r"\begin{bmatrix}1\end{bmatrix}" * 4
    many_cells = r"\begin{bmatrix}" + r"\\".join(["1&2&3&4&5&6"] * 6) + r"\end{bmatrix}"
    too_deep = "{" * 65 + "x" + "}" * 65
    diagnostics = []
    products = typeset([CONCENTRATION, wide, four_grids, many_cells, too_deep], diagnostics=diagnostics)
    assert products[0] and products[2] and products[3]
    assert products[1] is None and products[4] is None
    assert diagnostics == [None, "math_resource_limit", None, None, "math_resource_limit"]


def test_valid_spacing_and_empty_cells_keep_grid_geometry():
    blanks = (
        r"\[\begin{bmatrix}{}&x\end{bmatrix}\]",
        r"\[\begin{aligned}\quad&=x\end{aligned}\]",
        r"\[\boxed{\begin{pmatrix}x\\\text{ }\end{pmatrix}}\]",
    )
    # A fixed space next to ink, or between bounded matrices, remains valid.
    spaced = r"\[\begin{bmatrix}x&\quad y\end{bmatrix}\quad\begin{pmatrix}a\\b\end{pmatrix}\]"
    result = render_answer("\n\n".join([*blanks, spaced]))
    assert len(result.images) == 4 and not result.diagnostics


@pytest.mark.parametrize(("tag", "count"), [
    ('<rect x="1" y="1" width="3" height="3"/>', 2),
    ('<g><path d="M0 0L4 4"/></g>', 3),
])
def test_drawn_rules_and_paths_share_svg_node_limit(monkeypatch, tag, count):
    source = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">{tag}</svg>'
    monkeypatch.setattr(svg, "MAX_NODES", count)
    assert svg.prepare_svg(source, 96, 12, "#202020").svg
    monkeypatch.setattr(svg, "MAX_NODES", count - 1)
    with pytest.raises(svg.RasterLimit):
        svg.prepare_svg(source, 96, 12, "#202020")


def test_reconstructed_root_viewport_is_scale_bounded():
    source = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {} 10"><path d="M0 0L.01 1"/></svg>'
    assert svg.prepare_svg(source.format("0.016"), 96, 12, "#202020").width == 5
    with pytest.raises(svg.RasterLimit, match="composed viewport bound"):
        svg.prepare_svg(source.format("0.015"), 96, 12, "#202020")


def test_inherited_stroke_width_uses_shape_scale(monkeypatch):
    monkeypatch.setattr(svg, "MAX_COORDINATE", 32)
    source = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
        '<g stroke="currentColor" stroke-width="{}"><g transform="scale(4)">{}</g></g></svg>'
    )
    path = '<path d="M0 0L1 1"/>'
    rect = '<rect x="0" y="0" width="1" height="1" stroke-width="1"/>'
    assert svg.prepare_svg(source.format(8, path), 96, 12, "#202020").svg
    assert svg.prepare_svg(source.format(9, rect), 96, 12, "#202020").svg
    with pytest.raises(svg.RasterLimit, match="transformed stroke-width bound"):
        svg.prepare_svg(source.format(9, path), 96, 12, "#202020")


@pytest.mark.parametrize(("source", "expected"), [
    (r"$x$ $y$ \(z\)\(w\)", [("$x$", False), ("$y$", False), (r"\(z\)", False), (r"\(w\)", False)]),
    (r"$$x$$ then \[y\]", [("$$x$$", True), (r"\[y\]", True)]),
    (r"\$12 and \$x\$ and \\(y\\) and \\\(z\)", [(r"\(z\)", False)]),
    (r"$$$x$$$ then $$y$$", [("$$y$$", True)]),
    (r"$x\$y$ and \(a\\)b\)", [(r"$x\$y$", False), (r"\(a\\)b\)", False)]),
    ("$not closed\n$y$", [("$y$", False)]),
    (r"\(not closed. \[valid\]", [(r"\[valid\]", True)]),
    ("\\(x\ny\\) then $z$", [("$z$", False)]),
    ("$$x\ny$$ and $ $", [("$$x\ny$$", True)]),
    (r"\[\text{literal $x$}\] and $y$", [(r"\[\text{literal $x$}\]", True), ("$y$", False)]),
])
def test_exact_math_delimiter_spans(source, expected):
    assert [(source[start:end], display) for start, end, _, display in _math_spans(source)] == expected


@pytest.mark.parametrize(("prefix", "delimiter", "body"), [
    ("Path ", "`", "price=$CL$ C:\\work\\"),
    ("Path ", "``", "literal ` and $CL$ C:\\work\\"),
    ("Path \\\\", "`", "price=$CL$ C:\\work\\"),
    ("Path \\`", "`", "price=$CL$ C:\\work\\"),
    ("Path ", "``", "price=$CL$\r\nC:\\work\\"),
])
def test_code_uses_raw_closer_and_preserves_exact_body(prefix, delimiter, body):
    from gui.pyxcybsim_workbench.widgets.assistant_transcript import response_text

    neighbor = " and $V_c$"
    source = prefix + delimiter + body + delimiter + neighbor
    answer = render_answer(source)
    assert len(answer.images) == 1 and not answer.diagnostics
    assert 'alt="$V_c$"' in answer.markup
    assert "<code>" + " ".join(body.splitlines()) + "</code>" in html.unescape(answer.markup)
    assert response_text(source) == prefix + body + neighbor

    # A reader page cut through the code span still sees its original owner.
    start = source.index("$CL$")
    clipped = render_answer("$CL$", source=source, offset=start)
    assert not clipped.images and "$CL$" in clipped.markup


def test_escaped_code_opening_does_not_mask_following_math():
    from gui.pyxcybsim_workbench.widgets.assistant_transcript import response_text

    source = r"\` note $C_p$"
    answer = render_answer(source)
    assert len(answer.images) == 1 and 'alt="$C_p$"' in answer.markup
    assert response_text(source) == source


def test_mixed_conversation_preserves_code_tables_and_inert_markup():
    answer = render_answer(MIXED)
    assert len(answer.images) == 7
    assert answer.diagnostics == ("math_unsupported_command",)
    assert answer.math_fallback == ("math_unsupported_command", r"\input{private.tex}")
    assert "<h1>Two-compartment model</h1>" in answer.markup
    assert answer.markup.count("<td>") == 6
    assert answer.markup.count("<pre>") == 3
    assert r"\$5 is literal" in answer.markup
    assert "`$no_math$`" in answer.markup
    assert "print('$literal$')" in html.unescape(answer.markup)
    assert "$not_math$" in answer.markup
    assert r"\[\input{private.tex}\]" in answer.markup
    assert r"$\input{private.tex}$" in html.unescape(answer.markup)
    assert "[math fallback]" not in answer.markup
    assert "<script>" not in answer.markup
    assert 'src="https:' not in answer.markup and 'href="file:' not in answer.markup


def test_math_in_partial_code_or_display_window_stays_literal():
    body = "result = '$not_math$'\n" * 250
    prefix = "Explanation\n~~~python\n"
    source = prefix + body + "~~~\n" + r"$C_p$"
    offset = len(prefix) + 45
    answer = render_answer(source[offset:offset + 4000], source=source, offset=offset)
    assert "<pre>" in answer.markup and "$not_math$" in answer.markup
    assert not answer.images and not answer.diagnostics
    later = len(prefix) + len(body) + len("~~~\n")
    assert len(render_answer(source[later:], source=source, offset=later).images) == 1
    display = r"\[\boxed{" + "x" * 100 + r"}\]"
    answer = render_answer(display[:40], source=display)
    assert not answer.images and display[:40] in answer.markup


def test_oversized_formula_leaves_adjacent_valid_math_readable():
    oversized = "$" + "x" * 2001 + "$"
    answer = render_answer(oversized + r" and \(C_p\)")
    assert len(answer.images) == 1 and oversized in answer.markup
    assert answer.diagnostics == ("math_resource_limit",)


def test_invalid_outer_math_is_shown_whole_without_reinterpreting_inner_dollars():
    original = r"\[\unknownmath{literal $x$}\]"
    answer = render_answer(original + " and $y$")
    assert len(answer.images) == 1
    assert original in html.unescape(answer.markup)
    assert answer.diagnostics == ("math_parse_failure",)


def test_fenced_code_and_copy_keep_bare_carriage_returns():
    from gui.pyxcybsim_workbench.widgets.assistant_transcript import code_blocks, response_text

    code = "assert '$literal$'\r"
    source = "Intro\r~~~python\r" + code + "~~~\r"
    assert not render_answer(source).images
    assert code_blocks(source) == (code,)
    assert response_text(source) == "Intro\r" + code


def test_copy_response_keeps_math_verbatim_across_indentation():
    from gui.pyxcybsim_workbench.widgets.assistant_transcript import response_text

    source = "\\[\n\\text{**label**}\n    = A_c + A_p\n\\]"
    assert response_text("**Example**\n" + source) == "Example\n" + source


def test_aggregate_images_are_bounded():
    diagnostics = []
    images = typeset([LONG_EQUATION] * 12, dpi=144, diagnostics=diagnostics)
    assert images[0] and images[-1] is None
    assert sum(width * height * 4 for _, width, height, _ in filter(None, images)) <= renderer.MAX_BATCH_IMAGE_BYTES
    accepted = sum(product is not None for product in images)
    assert diagnostics == [None] * accepted + ["math_batch_deferred"] * (len(images) - accepted)
    standalone = typeset([LONG_EQUATION], dpi=144)
    assert standalone[0] == images[0]


def test_individual_raster_and_parse_errors_leave_following_math_eligible():
    # All cells have individually admissible dimensions. The combined raster
    # of this six-row matrix exceeds the separate per-formula byte bound.
    cell = r"\frac{A_{long,index}}{V_{long,index}}"
    matrix = r"\begin{bmatrix}" + r"\\".join(["&".join([cell] * 6)] * 6) + r"\end{bmatrix}"
    expressions = [r"\frac{a}", matrix, r"C_p(t)"]
    result = render_answer(" ".join(f"${expression}$" for expression in expressions), dpi=144, font_size=18)
    assert result.diagnostics == ("math_parse_failure", "math_resource_limit")
    assert all(expression in html.unescape(result.markup) for expression in expressions)
    assert len(result.images) == 1 and result.images[0][0] == "assistant-math:2"


def test_repeated_small_formulas_advance_past_one_worker_count():
    source = " ".join(["$x$"] * (renderer.MAX_EXPRESSIONS + 6))
    result = render_answer(source)
    assert not result.diagnostics and result.reading_range == (0, len(source))
    assert result.image_spans == tuple((a, b) for a, b, _, _ in _math_spans(source))
    assert len({key for key, *_ in result.images}) == len(result.image_spans)
    assert len({png for _, png, *_ in result.images}) == 1


def test_window_count_limit_leaves_a_renderable_source_boundary():
    count = renderer._MAX_WINDOW_IMAGES
    source = " ".join(["$x$"] * (count + 1))
    result = render_answer(source, font_size=10)
    spans = tuple((a, b) for a, b, _, _ in _math_spans(source))
    assert result.diagnostics == (renderer.DISPLAY_DEFERRED,) and result.math_fallback is None
    assert result.image_spans == spans[:count]
    start = result.reading_range[1]
    assert start == spans[-1][0]
    tail = render_answer(source[start:], source=source, offset=start, font_size=10)
    assert not tail.diagnostics and tail.image_spans == (spans[-1],)


def _start_scripted_worker(tmp_path, monkeypatch, source, *, on_start=None):
    script = tmp_path / "scripted_math_worker.py"
    script.write_text(source, encoding="utf-8")
    real_popen = subprocess.Popen
    children = []

    @contextmanager
    def start(_deadline, _cancellation):
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        with real_popen([sys.executable, "-I", str(script)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL, creationflags=flags) as child:
            children.append(child)
            if on_start is not None:
                on_start()
            yield child

    monkeypatch.setattr(renderer, "_start_math_worker", start)
    return children


def _rgba_png(width, height):
    from PIL import Image

    stream = BytesIO()
    Image.new("RGBA", (width, height), "#ddeeff").save(stream, format="PNG")
    return stream.getvalue()


def _png_with_idat(png, compressed):
    chunk = b"IDAT" + compressed
    return png[:33] + struct.pack(">I", len(compressed)) + chunk + struct.pack(">I", zlib.crc32(chunk)) + png[-12:]


def test_malformed_worker_products_preserve_literal_notation(tmp_path, monkeypatch):
    png = _rgba_png(2, 2)
    encoded = base64.b64encode(png).decode("ascii")
    declared_small = base64.b64encode(_rgba_png(512, 512)).decode("ascii")
    invalid_idat = base64.b64encode(_png_with_idat(png, b"garbled deflate")).decode("ascii")
    # 2 scanlines with 8 RGBA bytes and one filter byte require 18 bytes.
    too_much_ink = base64.b64encode(_png_with_idat(png, zlib.compress(bytes(19)))).decode("ascii")
    truncated = base64.b64encode(png[:-1]).decode("ascii")
    invalid = [
        [declared_small, 1, 1, 1],
        [encoded, "2", 2, 1],
        [encoded, 2, 2, -1],
        ["@@@", 2, 2, 1],
        [invalid_idat, 2, 2, 1],
        [too_much_ink, 2, 2, 1],
        [truncated, 2, 2, 1],
        None,
    ]
    reply = json.dumps({"products": [*invalid, [encoded, 2, 2, 1]],
                        "diagnostics": [None] * (len(invalid) - 1) + [{"bad": "shape"}, None]})
    children = _start_scripted_worker(tmp_path, monkeypatch,
        f"import sys\nsys.stdin.buffer.read()\nprint({reply!r})\n")
    literal = [f"$x_{{{i}}}$" for i in range(len(invalid))]
    result = render_answer(" ".join([*literal, "$y$"]))
    assert len(children) == 1 and children[0].poll() == 0
    assert [key for key, *_ in result.images] == [f"assistant-math:{len(invalid)}"]
    assert result.diagnostics == ("math_process_failed",)
    assert all(source in result.markup for source in literal)


def test_worker_reply_aggregate_checked_before_projection(tmp_path, monkeypatch):
    product = [base64.b64encode(_rgba_png(224, 224)).decode("ascii"), 224, 224, 112]
    reply = json.dumps({"products": [product, product], "diagnostics": [None, None]})
    _start_scripted_worker(tmp_path, monkeypatch, f"import sys\nsys.stdin.buffer.read()\nprint({reply!r})\n")
    result = render_answer("$x$ and $y$")
    assert len(result.images) == 1 and "$y$" in result.markup
    assert result.diagnostics == ("math_transport_limit",)


def test_worker_cannot_defer_without_progress(tmp_path, monkeypatch):
    reply = json.dumps({"products": [None, None], "diagnostics": ["math_batch_deferred"] * 2})
    children = _start_scripted_worker(tmp_path, monkeypatch, f"import sys\nsys.stdin.buffer.read()\nprint({reply!r})\n")
    result = render_answer("$x$ and $y$")
    assert len(children) == 1 and children[0].poll() == 0
    assert result.diagnostics == ("math_process_failed",)
    assert not result.images and all(value in result.markup for value in ("$x$", "$y$"))


@pytest.mark.parametrize("timeout", [False, True], ids=["bad-reply", "deadline"])
def test_failed_later_batch_preserves_admitted_images(tmp_path, monkeypatch, timeout):
    product = [base64.b64encode(_rgba_png(16, 16)).decode("ascii"), 16, 16, 4]
    reply = json.dumps({"products": [product, None], "diagnostics": [None, "math_batch_deferred"]})
    failure = "time.sleep(8)" if timeout else "print('{')"
    children = _start_scripted_worker(tmp_path, monkeypatch,
        f"import sys, json, time\nreq = json.load(sys.stdin)\n"
        f"if len(req['expressions']) == 2: print({reply!r})\nelse: {failure}\n")
    monkeypatch.setattr(renderer, "WORKER_TIMEOUT", 2)
    result = render_answer("$x$ and $y$")
    assert len(children) == 2 and children[0].poll() == 0
    assert children[1].poll() is not None and (children[1].poll() != 0) == timeout
    assert len(result.images) == 1 and result.image_spans == ((0, 3),)
    assert result.diagnostics == (("math_timeout" if timeout else "math_process_failed"),)
    assert "$y$" in result.markup


@pytest.mark.parametrize(("program", "diagnostic"), [
    ("print('{')", "math_process_failed"),
    ("raise SystemExit(7)", "math_process_failed"),
    (f"sys.stdout.buffer.write(b'x' * ({MAX_IMAGE_BYTES * 2} + 1))\n"
     "sys.stdout.buffer.flush()\ntime.sleep(10)", "math_transport_limit"),
], ids=["malformed", "crash", "oversized-live"])
def test_worker_reply_failure_reaps_child(tmp_path, monkeypatch, program, diagnostic):
    children = _start_scripted_worker(tmp_path, monkeypatch,
        "import sys, time\nsys.stdin.buffer.read()\n" + program + "\n")
    monkeypatch.setattr(renderer, "WORKER_TIMEOUT", 3)
    result = render_answer("$x$")
    assert not result.images and "$x$" in result.markup
    assert result.diagnostics == (diagnostic,)
    assert len(children) == 1 and children[0].poll() is not None


def test_worker_cancellation_reaps_child_with_blocked_pipes(tmp_path, monkeypatch):
    from core.llm.client import CancellationToken

    token = CancellationToken()
    cancellation = Timer(.1, token.cancel)
    children = _start_scripted_worker(tmp_path, monkeypatch, "import time\ntime.sleep(10)\n",
                                      on_start=cancellation.start)
    reasons = []
    try:
        assert typeset(["x" * 2000] * 64, token, diagnostics=reasons) == [None] * 64
    finally:
        cancellation.cancel()
        cancellation.join()
    assert reasons == ["math_cancelled"] * 64
    assert len(children) == 1 and children[0].poll() is not None and children[0].returncode != 0


def test_unicode_request_fits_child_wire_budget():
    # A supplementary nonprinting character needs 12 bytes with ASCII JSON
    # escapes. It must fail only its own scalar validation, including at scale.
    expressions = ["\U000e0001" * 2000] * 40 + ["\ud800", "x"]
    reasons = []
    products = typeset(expressions, diagnostics=reasons)
    assert products[:-1] == [None] * 41 and products[-1]
    assert reasons == ["math_unsupported_syntax"] * 41 + [None]


def test_installed_worker_ignores_project_module_shadowing(tmp_path, monkeypatch):
    shadow = tmp_path / "gui"
    shadow.mkdir()
    (shadow / "__init__.py").write_text('raise RuntimeError("project package must stay inert")\n', encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    rendered = render_answer(r"$$\boxed{x^2}$$")
    assert len(rendered.images) == 1 and not rendered.diagnostics


@pytest.mark.skipif(os.name != "nt", reason="Exercises the contained Windows worker.")
@pytest.mark.parametrize("cancel", [False, True], ids=["deadline", "cancel"])
def test_started_math_child_is_terminated_and_reaped(monkeypatch, cancel):
    from core.llm.client import CancellationToken

    from gui.pyxcybsim_workbench.widgets.assistant_math_windows import _start_worker

    token = CancellationToken()
    children = []
    read_reply = renderer._read_worker_reply

    @contextmanager
    def start(deadline, cancellation):
        with _start_worker(("-c", "import time; time.sleep(30)"), deadline, cancellation) as child:
            children.append(child)
            if cancel:
                token.cancel()
            yield child

    monkeypatch.setattr(renderer, "_start_math_worker", start)
    monkeypatch.setattr(renderer, "_read_worker_reply",
                        lambda child, request, _deadline, cancellation:
                        read_reply(child, request, time.monotonic() + .025, cancellation))
    answer = render_answer(r"$$\boxed{" + CONCENTRATION + "}$$", token)
    assert answer.diagnostics == ("math_cancelled" if cancel else "math_timeout",)
    assert not answer.images and len(children) == 1
    assert children[0].poll() is not None and children[0].returncode != 0


@pytest.mark.skipif(os.name != "nt", reason="Exercises the native Windows Job Object.")
def test_native_worker_memory_limit_and_input_egress(tmp_path):
    from gui.pyxcybsim_workbench.widgets.assistant_math_windows import _start_worker

    target = tmp_path / "private.txt"
    target.write_text("sentinel", encoding="utf-8")
    code = (
        "import os, sys\n"
        "from gui.pyxcybsim_workbench.widgets import assistant_rendering as renderer\n"
        "from gui.pyxcybsim_workbench.widgets.assistant_math import MathExpression\n"
        f"BOXED_SYSTEM = {BOXED_SYSTEM!r}\n"
        f"{inspect.getsource(_worker_guard_probe)}\n"
        "try:\n    _worker_guard_probe(sys.argv[1])\n"
        "except Exception:\n    import traceback\n    traceback.print_exc(file=sys.stdout)\n"
    )
    deadline = time.monotonic() + 30
    with _start_worker(("-c", code, str(target)), deadline) as child:
        reply, failure = renderer._read_worker_reply(child, b"", deadline, None)
    assert failure is None
    assert b"UX2M_JOB_MEMORY_GUARD=PASS" in reply, reply.decode(errors="replace")
    print(reply.decode().strip())


@pytest.mark.skipif(os.name != "nt", reason="Uses Windows profile lookup.")
def test_secure_worker_does_not_depend_on_userprofile_environment(monkeypatch):
    monkeypatch.delenv("USERPROFILE", raising=False)
    diagnostics = []
    assert typeset(["x^2+1"], diagnostics=diagnostics)[0]
    assert diagnostics == [None]


@pytest.mark.skipif(os.name != "nt", reason="Exercises the native Windows staging and launcher.")
@pytest.mark.parametrize(("failure", "diagnostic"), [
    ("dacl", "math_renderer_unavailable"),
    ("resource", "math_renderer_unavailable"),
    ("cancel", "math_cancelled"),
])
def test_secure_setup_fails_closed_before_process_creation(monkeypatch, failure, diagnostic):
    from core.llm.client import CancellationToken
    from gui.pyxcybsim_workbench.widgets import assistant_math_windows as security

    def unexpected(*_args, **_kwargs):
        pytest.fail("worker process must never start after failed setup")

    token = CancellationToken()

    def fail_staging(root, check):
        assert root.is_dir()
        if failure == "cancel":
            token.cancel()
            check()
        raise FileNotFoundError("missing staged fixture")

    def fail_acl(*_args):
        raise PermissionError("staging ACL refused")

    monkeypatch.setattr(security, "_spawn", unexpected)
    monkeypatch.setattr(renderer.subprocess, "Popen", unexpected)
    monkeypatch.setattr(security, "stage_runtime", fail_staging)
    if failure == "dacl":
        monkeypatch.setattr(security, "_protect_runtime", fail_acl)
    answer = render_answer("Answer: $x^2$", token)
    assert not answer.images and answer.diagnostics == (diagnostic,)
    assert "$x^2$" in answer.markup


def _worker_guard_probe(target):
    """Install an audit hook before exercising the real child renderer."""
    import ctypes

    assert not {"matplotlib", "PySide6"} & sys.modules.keys()
    normalized = os.path.normcase(target)

    def guard(event, args):
        if event in {"os.system", "subprocess.Popen", "os.startfile", "socket.getaddrinfo"}:
            raise AssertionError(event)
        # MiniRacer's Windows asyncio loop creates an internal wakeup socketpair.
        if event in {"socket.connect", "socket.bind"} and args[1][0] != "127.0.0.1":
            raise AssertionError("non-loopback socket")
        if event == "open" and isinstance(args[0], (str, bytes)) and os.path.normcase(os.fsdecode(args[0])) == normalized:
            raise AssertionError("renderer opened input-selected file")

    sys.addaudithook(guard)
    failures = []
    expressions = [r"\input{" + target + "}", r"\includegraphics{https://invalid.test/asset}",
                   r"\write18{whoami}", BOXED_SYSTEM]
    products = renderer._child_render([MathExpression(tex, True) for tex in expressions], diagnostics=failures)
    assert products[:3] == [None] * 3 and products[3]
    assert failures == ["math_unsupported_command"] * 3 + [None]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong, ctypes.c_ulong]
    kernel.VirtualAlloc.restype = ctypes.c_void_p
    kernel.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong]

    def can_commit(size):
        pointer = kernel.VirtualAlloc(None, size, 0x3000, 0x4)  # MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE
        if pointer:
            assert kernel.VirtualFree(pointer, 0, 0x8000)  # MEM_RELEASE
        return bool(pointer)

    assert can_commit(4096) and not can_commit(renderer.PROCESS_BYTES + 4096)
    print("UX2M_JOB_MEMORY_GUARD=PASS; 4 KiB admitted, 512 MiB + 4 KiB denied; egress guard passed")

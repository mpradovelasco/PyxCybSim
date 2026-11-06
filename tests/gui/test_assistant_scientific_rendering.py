"""Scientific presentation corpus. These are display fixtures, without model execution."""
from __future__ import annotations

import base64
import html
from io import BytesIO

import pytest

from gui.pyxcybsim_workbench.widgets.assistant_math import Grid, parse_equation
from gui.pyxcybsim_workbench.widgets.assistant_rendering import (
    MAX_IMAGE_BYTES,
    _math_spans,
    render_answer,
    typeset,
)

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

UNSUPPORTED = [
    r"\begin{array}{cc}1&2\\3&4\end{array}",
    r"\begin{cases}x&x>0\\-x&x<0\end{cases}",
    r"\begin{align}a&=b\end{align}",
    r"\begin{aligned}a&=b\\[2pt]c&=d\end{aligned}",
    r"\begin{aligned}a&=b&+c\end{aligned}",
    r"\begin{pmatrix}1&2\\3\end{pmatrix}",
    r"\boxed{\boxed{x}}",
    r"\input{secrets.tex}",
    r"\href{https://invalid.test}{x}",
    r"\includegraphics{file:///secret.png}",
    r"\write18{whoami}",
    r"\hspace{1000}",
    r"\frac{a}",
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
    parts = parse_equation(MATRIX_EQUATION).parts
    assert parts == (
        r"\dot{\mathbf{A}}=",
        Grid("bmatrix", ((r"-\frac{CL+Q}{V_c}", r"\frac{Q}{V_p}"),
                         (r"\frac{Q}{V_c}", r"-\frac{Q}{V_p}"))),
        Grid("pmatrix", (("A_c",), ("A_p",))),
    )
    boxed = parse_equation(BOXED_SYSTEM)
    assert boxed.boxed
    assert boxed.parts == (Grid("aligned", (
        (r"\frac{dA_c}{dt}", r"=-\frac{CL+Q}{V_c}A_c+\frac{Q}{V_p}A_p+u_c(t)"),
        (r"\frac{dA_p}{dt}", r"=\frac{Q}{V_c}A_c-\frac{Q}{V_p}A_p"),
    )),)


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
    diagnostics = []
    expressions = [*UNSUPPORTED, "🧪"]
    assert typeset(expressions, diagnostics=diagnostics) == [None] * len(expressions)
    assert diagnostics == (["math_unsupported_syntax"] * (len(UNSUPPORTED) - 1)
                           + ["math_parse_failure", "math_unsupported_glyph"])


def test_composite_resource_bounds_are_shared():
    wide = r"\boxed{\begin{aligned}A&=" + "x" * 1900 + r"\end{aligned}}"
    too_many = r"\begin{bmatrix}1\end{bmatrix}" * 4
    too_many_cells = r"\begin{bmatrix}" + r"\\".join(["1&2&3&4&5&6"] * 6) + r"\end{bmatrix}"
    too_deep = r"\boxed{" + "{" * 8 + "x" + "}" * 9
    diagnostics = []
    products = typeset([CONCENTRATION, wide, too_many, too_many_cells * 2, too_deep], diagnostics=diagnostics)
    assert products[0] and products[1:] == [None] * 4
    assert diagnostics == [None, "math_resource_limit", "math_resource_limit",
                           "math_resource_limit", "math_unsupported_syntax"]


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
])
def test_exact_math_delimiter_spans(source, expected):
    assert [(source[start:end], display) for start, end, _, display in _math_spans(source)] == expected


def test_mixed_conversation_preserves_code_tables_and_inert_markup():
    answer = render_answer(MIXED)
    assert len(answer.images) == 7
    assert answer.diagnostics == ("math_unsupported_syntax",)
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

"""Scientific presentation corpus. These are display fixtures, without model execution."""
from __future__ import annotations

import pytest

from gui.pyxcybsim_workbench.widgets.assistant_rendering import render_answer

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
AUTHOR_SYSTEM = (
    r"\begin{aligned}\frac{dA_c}{dt} &= -(k_{10}+k_{12})A_c+k_{21}A_p+u(t) \\ "
    r"\frac{dA_p}{dt} &= k_{12}A_c-k_{21}A_p\end{aligned}"
)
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

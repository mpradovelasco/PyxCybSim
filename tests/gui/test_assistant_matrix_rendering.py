"""Real resource-bounded MathText child, no TeX engine or scientific execution."""
import base64

import pytest

from gui.pyxcybsim_workbench.widgets.assistant_rendering import (
    MAX_IMAGE_BYTES,
    _math_allowed,
    render_answer,
)

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("expression", [
    r"\begin{bmatrix} -k_{10}-k_{12} & k_{21} \\ k_{12} & -k_{21} \end{bmatrix}",
    r"\begin{bmatrix} A_c \\ A_p \\ A_{dep} \end{bmatrix}",
    r"\begin{bmatrix} \frac{1}{V_c} & 0 \end{bmatrix}",
])
@pytest.mark.parametrize("foreground", ["#202020", "#eeeeee"])
def test_real_matrix_and_vector_child_preserves_order_and_bounds(tmp_path, expression, foreground):
    from PIL import Image
    assert _math_allowed(expression)
    rendered = render_answer("$$" + expression + "$$", foreground=foreground)
    assert len(rendered.images) == 1 and not rendered.diagnostics, rendered.diagnostics
    _, encoded, width, height = rendered.images[0]
    assert width * height * 4 <= MAX_IMAGE_BYTES
    path = tmp_path / "matrix.png"
    path.write_bytes(base64.b64decode(encoded))
    with Image.open(path) as picture:
        assert picture.size == (width, height)
        assert picture.getchannel("A").getbbox() is not None
    print("UX2A_MATRIX_CAPTURE=" + str(path))


@pytest.mark.parametrize(("expression", "reason"), [
    (r"\begin{bmatrix} 1 & 2 \\ 3 \end{bmatrix}", "math_invalid_grid"),
    (r"\begin{bmatrix} \input{private} \end{bmatrix}", "math_unsupported_command"),
    (r"\begin{bmatrix} \begin{bmatrix}1\end{bmatrix} \end{bmatrix}", "math_invalid_environment"),
    (r"\begin{bmatrix} 1 & & 2 \end{bmatrix}", "math_invalid_grid"),
    (r"\begin{array}{cc} 1 & 2 \end{array}", "math_invalid_environment"),
    (r"\begin{bmatrix}" + r" \\ ".join(["1"] * 7) + r"\end{bmatrix}", "math_resource_limit"),
    (r"\begin{bmatrix}" + " & ".join(["1"] * 7) + r"\end{bmatrix}", "math_resource_limit"),
])
def test_unsupported_matrix_grammar_keeps_original_fallback(expression, reason):
    assert not _math_allowed(expression)
    rendered = render_answer("$$" + expression + "$$")
    assert not rendered.images and rendered.diagnostics == (reason,)
    # Escaping affects HTML only; original notation remains recoverable in text.
    import html
    assert expression in html.unescape(rendered.markup)

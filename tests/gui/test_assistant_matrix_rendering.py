"""Real resource-bounded MathJax matrix rendering."""
import base64

import pytest

from gui.pyxcybsim_workbench.widgets.assistant_rendering import (
    MAX_IMAGE_BYTES,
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
    (r"\begin{bmatrix} 1 & 2 \\ 3 \end{pmatrix}", "math_parse_failure"),
    (r"\begin{bmatrix} \input{private} \end{bmatrix}", "math_unsupported_command"),
    (r"\begin{bmatrix} \require{html} \end{bmatrix}", "math_unsupported_command"),
    (r"\begin{bmatrix}\rule{140em}{1em}\end{bmatrix}", "math_resource_limit"),
])
def test_failed_matrix_keeps_original_fallback(expression, reason):
    rendered = render_answer("$$" + expression + "$$")
    assert not rendered.images and rendered.diagnostics == (reason,)
    # Escaping affects HTML only; original notation remains recoverable in text.
    import html
    assert expression in html.unescape(rendered.markup)

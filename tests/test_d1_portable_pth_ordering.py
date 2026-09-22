"""`packaging/build_portable.py` rewrite_pth_lines() must put `import site` last.

A `._pth` file executes line by line: if `import site` precedes the app/ path
entry, `site`'s own `import sitecustomize` runs before app/ is on sys.path,
silently fails to find the generated sitecustomize.py, and native/ never gets
registered as a DLL directory in the built D1 artifact.

Loaded by file path rather than imported as ``packaging.build_portable`` --
``packaging`` (no ``__init__.py``) must not be allowed to shadow the PyPI
``packaging`` distribution on sys.path.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]


def _load_build_portable():
    spec = importlib.util.spec_from_file_location(
        "build_portable_under_test", ROOT / "packaging" / "build_portable.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _index(lines: list[str], text: str) -> int:
    return next(i for i, line in enumerate(lines) if line.strip() == text)


def test_import_site_is_last_when_stock_commented_line_trails() -> None:
    """The stock embeddable ._pth: real entries, then a trailing #import site."""
    bp = _load_build_portable()
    result = bp.rewrite_pth_lines(["python312.zip", ".", "", "#import site"])
    assert _index(result, "..\\app") < _index(result, "import site")
    assert result[-1] == "import site"
    assert result.count("import site") == 1


def test_import_site_is_moved_last_even_if_already_uncommented_first() -> None:
    """A previous run (or a hand-edited file) with site enabled out of order."""
    bp = _load_build_portable()
    result = bp.rewrite_pth_lines(["import site", "python312.zip", "."])
    assert _index(result, "..\\app") < _index(result, "import site")
    assert result[-1] == "import site"
    assert result.count("import site") == 1


def test_idempotent_on_an_already_correctly_configured_file() -> None:
    bp = _load_build_portable()
    once = bp.rewrite_pth_lines(["python312.zip", ".", "#import site"])
    twice = bp.rewrite_pth_lines(list(once))
    assert once == twice

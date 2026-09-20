"""The D1 distribution dependency contract.

Two declarations decide what the portable artifact ships: the `fmi` extra in
`pyproject.toml` and `BRIDGES` in `packaging/build_portable.py`. They are edited
in different places for different reasons, so nothing but a test keeps them
agreeing.

The FMPy pin is the part that matters. FMPy 0.3.20 is the currently supported
shipped version because it passed the PyFMI/FMPy same-process coexistence
matrix; PyFMI and FMPy each carry a SUNDIALS build, and with FMPy 0.3.32
whichever backend is used second in a process picks up the other's -- measured
as an access violation in one order and "The solver: CVode is unknown" in the
other. Raising this pin requires repeating that matrix, not merely an import
test, which is what these assertions are here to make unavoidable.
"""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]

#: The version the coexistence matrix was run against.
SUPPORTED_FMPY = "fmpy==0.3.20"


def _pyproject() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def _fmpy_requirements(entries: list[str]) -> list[str]:
    return [e for e in entries if e.lower().replace(" ", "").startswith("fmpy")]


def test_fmi_extra_pins_the_validated_fmpy() -> None:
    extras = _pyproject()["project"]["optional-dependencies"]

    assert _fmpy_requirements(extras["fmi"]) == [SUPPORTED_FMPY]


def test_all_extra_pins_the_same_fmpy_as_the_fmi_extra() -> None:
    extras = _pyproject()["project"]["optional-dependencies"]

    assert _fmpy_requirements(extras["all"]) == _fmpy_requirements(extras["fmi"])


def test_no_dependency_set_floats_fmpy() -> None:
    """A floating requirement would silently reintroduce the SUNDIALS clash."""
    data = _pyproject()
    sets = {"base": data["project"]["dependencies"]}
    sets.update(data["project"]["optional-dependencies"])

    floated = {
        name: requirement
        for name, entries in sets.items()
        for requirement in _fmpy_requirements(entries)
        if "==" not in requirement
    }

    assert floated == {}


def _builder_bridges() -> tuple[str, ...]:
    """Read BRIDGES without importing the builder, which pulls in build tooling."""
    source = (ROOT / "packaging" / "build_portable.py").read_text(encoding="utf-8")
    module = ast.parse(source)
    for node in module.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "BRIDGES" for t in node.targets
        ):
            return tuple(ast.literal_eval(node.value))
    raise AssertionError("BRIDGES not found in packaging/build_portable.py")


def test_portable_builder_ships_the_validated_fmpy() -> None:
    assert _fmpy_requirements(list(_builder_bridges())) == [SUPPORTED_FMPY]


def test_portable_builder_does_not_ship_pyfmi_from_pypi() -> None:
    """PyFMI comes from the approved conda-forge vendoring route, not pip.

    PyPI has no Python 3.12 wheel for it and its sdist does not build, so a pip
    requirement here would fail the build rather than produce a working bridge.
    """
    assert not [b for b in _builder_bridges() if b.lower().startswith("pyfmi")]


def test_portable_builder_does_not_ship_rpy2() -> None:
    """Decision D4a: rpy2 is GPL-2.0-or-later and is not part of the product."""
    assert not [b for b in _builder_bridges() if b.lower().startswith("rpy2")]

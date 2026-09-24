#
# This file defines paths to important directories and files in the project.
# 
from __future__ import annotations
from pathlib import Path

def find_project_root(start: Path | None = None) -> Path:
    p = (start or Path(__file__)).resolve()
    for parent in [p, *p.parents]:
        if (parent / "pyproject.toml").is_file():
            return parent
    raise RuntimeError("pyproject.toml not found; cannot determine project root.")


def _installed_root() -> Path:
    """Where the package sits when there is no source checkout above it.

    `core/config/paths.py` -> the directory holding `core/`. In a checkout that
    is the repository root, the same answer `find_project_root` gives; in a
    deployed artifact it is the directory the packages were installed into.
    """
    return Path(__file__).resolve().parents[2]


def distribution_root() -> Path:
    """Return the directory holding the running `core`, `gui` and `models` packages.

    It is derived from this file's location, never from `sys.path`, so it names
    the PyxCybSim tree that is actually running: the repository root in a
    checkout, the installation directory otherwise.
    """
    return _installed_root()


def installation_root() -> Path | None:
    """Return the directory PyxCybSim is installed into, or None in a source checkout.

    A checkout keeps `pyproject.toml` beside `core/`; a wheel installed into
    site-packages or into a distributed artifact's `app/` does not. Generators
    use this to refuse a *default* output location inside the installation,
    which upgrades overwrite and uninstall deletes.
    """
    root = _installed_root()
    if (root / "pyproject.toml").is_file():
        return None
    return root


def installation_tree_root() -> Path | None:
    """Return the whole installed tree that upgrades replace and uninstall removes.

    For the distributed artifacts (D1 portable, D2 installer) the packages live
    in ``<root>/app`` beside the embedded runtime ``<root>/python/python.exe``,
    the ``native/`` libraries and the launcher, so the installation is
    ``<root>``, not only ``app/``. Any other non-checkout install (a wheel in
    site-packages or a ``pip --target`` folder) is just ``installation_root()``.
    None in a source checkout.
    """
    root = installation_root()
    if root is None:
        return None
    parent = root.parent
    if root.name.lower() == "app" and (parent / "python" / "python.exe").is_file():
        return parent
    return root


def is_inside_installation(path: str | Path) -> bool:
    """Return True when ``path`` lies inside a non-checkout PyxCybSim installation.

    The boundary is the whole installed tree (:func:`installation_tree_root`),
    including the embedded runtime and the install folder itself.
    """
    root = installation_tree_root()
    if root is None:
        return False
    return Path(path).resolve().is_relative_to(root.resolve())


try:
    PROJECT_ROOT = find_project_root()
except RuntimeError:
    # A distributed artifact ships no pyproject.toml, so the ancestor walk finds
    # nothing. Raising here would be an import-time failure of every module that
    # touches this one, which is how the portable Workbench failed to start once
    # it was copied outside the checkout. Degrade to the installed layout
    # instead: callers that need a real project use the explicit --project-root.
    PROJECT_ROOT = _installed_root()
DATA_DIR = PROJECT_ROOT / "data"
CYBSIM_DIR = PROJECT_ROOT / "CybSim"

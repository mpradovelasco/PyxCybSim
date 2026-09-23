"""Path helpers shared by the generated-scaffold writers.

Generated runners, drivers and notebooks embed a reference to their source
relative to their own location, so a project folder can move as a whole. The
reference falls back to an absolute path when no relative form exists, for
example across Windows drives.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


def relative_reference(target: Path, output_path: Path) -> Path:
    """Return ``target`` relative to the directory holding ``output_path``."""

    output_dir = output_path.resolve().parent
    try:
        return Path(*Path(_relpath(target.resolve(), output_dir)).parts)
    except ValueError:
        return target.resolve()


def path_literal(path: Path) -> str:
    """Return a Python/JSON string literal for ``path``, POSIX-style when relative."""

    if path.is_absolute():
        return json.dumps(str(path))
    return json.dumps(path.as_posix())


def _relpath(path: Path, start: Path) -> str:
    try:
        return str(path.relative_to(start))
    except ValueError:
        if path.drive and start.drive and path.drive.lower() != start.drive.lower():
            raise
        return os.path.relpath(path, start)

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

PROJECT_ROOT = find_project_root()
DATA_DIR = PROJECT_ROOT / "data"
CYBSIM_DIR = PROJECT_ROOT / "CybSim"

"""Pytest configuration.

Ensure the repository root is importable so tests can import `PyxCybSim` without
requiring an installed editable package.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


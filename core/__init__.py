"""Core package for PyxCybSim.

This package contains the implementation and the public API facade in `core.api`.

Recommended external usage
--------------------------
    from core.api import ...

Keep this module intentionally minimal so the root package can remain stable
while the public facade evolves in a controlled way.
"""

from __future__ import annotations

from ._product import PRODUCT_METADATA as _product_metadata

__version__ = _product_metadata.get("version", "unknown")

"""Modelica/FMU infrastructure helpers.

Importing this package must remain safe in environments without OMPython.
OpenModelica-specific session creation imports OMPython lazily only when a real
session is requested.
"""

from __future__ import annotations

from . import config, external_adapter, external_runner, fmu_runtime, fmu_tools, om_session

__all__ = [
    "config",
    "external_adapter",
    "external_runner",
    "fmu_runtime",
    "fmu_tools",
    "om_session",
]

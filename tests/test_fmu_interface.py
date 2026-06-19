"""
Lightweight test to verify FMI interface type (ME / CS) of exported FMU.

This test inspects the FMU's modelDescription.xml (pure ZIP + XML inspection).

Assumptions:
- FMU fixtures/artifacts are discovered recursively under
  core.models_mo.fmu_tools.default_fmu_root().
- Set MODELFMU to a relative subdirectory below that root to narrow discovery.
- No external FMI runtime required.

Configuration:
- Environment variable PKMETRICS_FMU_INTERFACE controls the expected interface:
    - "either" (default): accept ME or CS (or both)
    - "me": require ME-only
    - "cs": require CS-only
    - "both": require both ME and CS interfaces

Use:
  set MODELFMU = ryu20222 o lo que sea
  - Ambos:
  pytest tests/test_fmu_interface.py
  - Exigirr CS en CLI
  set PKMETRICS_FMU_INTERFACE=cs
  pytest tests/test_fmu_interface.py
  - Exigir ME
  set PKMETRICS_FMU_INTERFACE=me
  pytest tests/test_fmu_interface.py
"""

from __future__ import annotations

import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

import os

from core.models_mo import fmu_tools
from core.models_mo.config import fmu_search_root

# Optional strict filename pinning:
# FMU_NAME = "CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu"

EXPECTED = os.environ.get("PKMETRICS_FMU_INTERFACE", "either").strip().lower()


def _get_fmu_paths():
    search_root = fmu_search_root(relative_subdir=os.environ.get("MODELFMU", "").strip())
    fmus = fmu_tools.find_fmus(search_root)
    if not fmus:
        pytest.skip(f"No .fmu fixtures/artifacts found in {search_root}")
    return fmus


def test_fmu_interface_matches_expectation():
    for fmu_path in _get_fmu_paths():
        info = fmu_tools.inspect_fmu(fmu_path)
        has_me, has_cs = info.has_me, info.has_cs

        assert info.fmi_version == "2.0", f"Unexpected FMI version: {info.fmi_version}"
        assert has_me or has_cs, "FMU exposes neither ModelExchange nor CoSimulation."

        if EXPECTED == "either":
            continue

        if EXPECTED == "me":
            assert has_me, "Expected ME, but ModelExchange is missing."
            assert not has_cs, "Expected ME-only, but CoSimulation is present."
            continue

        if EXPECTED == "cs":
            assert has_cs, "Expected CS, but CoSimulation is missing."
            assert not has_me, "Expected CS-only, but ModelExchange is present."
            continue

        if EXPECTED == "both":
            assert has_me and has_cs, "Expected both ME and CS interfaces."
            continue

        raise ValueError(f"Invalid PKMETRICS_FMU_INTERFACE={EXPECTED!r}")

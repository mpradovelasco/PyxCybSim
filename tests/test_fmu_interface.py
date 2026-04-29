"""
Lightweight test to verify FMI interface type (ME / CS) of exported FMU.

This test inspects the FMU's modelDescription.xml (pure ZIP + XML inspection).

Assumptions:
- FMU located in <project_root>/fmu/
- Exactly one FMU present in that folder (or pin a filename explicitly).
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
    pytest.mark.modelica,
    pytest.mark.integration,
]

from pathlib import Path
import os
import zipfile
import xml.etree.ElementTree as ET

PROJECT_ROOT = Path(__file__).resolve().parents[1]
base_dir = PROJECT_ROOT / "models_mo" / "models" / "fmu"
model_subdir = os.environ.get("MODELFMU", "").strip()
if model_subdir:
    sub_path = Path(model_subdir)
    if sub_path.is_absolute():
        raise ValueError("MODELFMU must be a relative subdirectory name.")
    FMU_DIR = (base_dir / sub_path).resolve()
else:
    FMU_DIR = base_dir

# Optional strict filename pinning:
# FMU_NAME = "CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu"

EXPECTED = os.environ.get("PKMETRICS_FMU_INTERFACE", "either").strip().lower()


def _get_fmu_path() -> Path:
    # If you prefer strict reproducibility, uncomment FMU_NAME above and use it here.
    # return FMU_DIR / FMU_NAME
    fmus = list(FMU_DIR.glob("*.fmu"))
    if not fmus:
        raise FileNotFoundError(f"No .fmu found in {FMU_DIR}")
    if len(fmus) > 1:
        raise RuntimeError(
            f"Multiple FMUs found in {FMU_DIR}. "
            "Specify FMU_NAME explicitly in test."
        )
    return fmus[0]


def _inspect_fmu_interface(fmu_path: Path) -> tuple[bool, bool]:
    with zipfile.ZipFile(fmu_path, "r") as z:
        with z.open("modelDescription.xml") as xml_file:
            tree = ET.parse(xml_file)
            root = tree.getroot()

    # FMI 2.0 namespace handling (robust to namespace prefixes)
    fmi_version = root.attrib.get("fmiVersion")
    assert fmi_version == "2.0", f"Unexpected FMI version: {fmi_version}"

    ns = ""
    if root.tag.startswith("{"):
        ns = root.tag.split("}")[0] + "}"

    has_me = root.find(f"{ns}ModelExchange") is not None
    has_cs = root.find(f"{ns}CoSimulation") is not None
    return has_me, has_cs


def test_fmu_interface_matches_expectation():
    fmu_path = _get_fmu_path()
    has_me, has_cs = _inspect_fmu_interface(fmu_path)

    assert has_me or has_cs, "FMU exposes neither ModelExchange nor CoSimulation."

    if EXPECTED == "either":
        return

    if EXPECTED == "me":
        assert has_me, "Expected ME, but ModelExchange is missing."
        assert not has_cs, "Expected ME-only, but CoSimulation is present."
        return

    if EXPECTED == "cs":
        assert has_cs, "Expected CS, but CoSimulation is missing."
        assert not has_me, "Expected CS-only, but ModelExchange is present."
        return

    if EXPECTED == "both":
        assert has_me and has_cs, "Expected both ME and CS interfaces."
        return

    raise ValueError(f"Invalid PKMETRICS_FMU_INTERFACE={EXPECTED!r}")


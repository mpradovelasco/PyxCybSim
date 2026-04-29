# tests/test_fmu_run_smoke.py
"""
Smoke test: execute a minimal simulation using FMPy.

Goal:
- Ensure the exported FMU can be instantiated and simulated (ME and/or CS).
- Keep runtime low (very short stop time, coarse step).

Notes:
- For ModelExchange (ME), FMPy provides the integrator (default: CVode).
- For CoSimulation (CS), the integrator is inside the FMU; FMPy advances
  using communication steps (step_size).
- It is common to observe repeated time stamps around events; the test therefore
  enforces non-decreasing time and at least one positive time increment.

Requirements:
- pip/conda install fmpy
- The FMU must include binaries for your platform.

Optional configuration:
- PKMETRICS_FMU_INTERFACE:
    - "either" (default): accept ME or CS (or both)
    - "me": require ME to be present (CS may also be present)
    - "cs": require CS to be present (ME may also be present)

Use:
  set MODELFMU = ryu20222 o lo que sea
  - Ambos:
  pytest tests/test_fmu_run_smoke.py
  - Exigir CS en CLI
  set PKMETRICS_FMU_INTERFACE=cs
  pytest tests/test_fmu_interface.py tests/test_fmu_run_smoke.py
  - Exigir ME
  set PKMETRICS_FMU_INTERFACE=me
  pytest tests/test_fmu_interface.py tests/test_fmu_run_smoke.py

"""

from __future__ import annotations

from pathlib import Path
import math
import os
import pytest

pytestmark = [
    pytest.mark.modelica,
    pytest.mark.integration,
]
import numpy as np

fmpy = pytest.importorskip("fmpy")
from fmpy import simulate_fmu, read_model_description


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
            "Specify FMU_NAME explicitly in this test."
        )
    return fmus[0]


def _pick_probe_variable(md) -> str | None:
    """
    Pick a variable to probe from results.

    Preference order:
    1) output Real
    2) any Real (excluding 'time')
    Returns variable name or None (if no suitable variable found).
    """
    reals = [v for v in md.modelVariables if getattr(v, "type", None) and v.type == "Real"]
    if not reals:
        return None
    out_reals = [v for v in reals if getattr(v, "causality", None) == "output"]
    candidates = out_reals if out_reals else reals
    for v in candidates:
        if v.name != "time":
            return v.name
    return None


def test_fmu_simulates_with_fmpy_smoke():
    fmu_path = _get_fmu_path()
    md = read_model_description(str(fmu_path))

    has_me = md.modelExchange is not None
    has_cs = md.coSimulation is not None
    assert has_me or has_cs, "FMU exposes neither ModelExchange nor CoSimulation."

    if EXPECTED == "me":
        assert has_me, "Expected ME to be present, but ModelExchange is missing."
    elif EXPECTED == "cs":
        assert has_cs, "Expected CS to be present, but CoSimulation is missing."
    elif EXPECTED != "either":
        raise ValueError(f"Invalid PKMETRICS_FMU_INTERFACE={EXPECTED!r}")

    # Very short run for smoke test
    start_time = 0.0
    stop_time = 0.1
    step_size = 0.05

    probe = _pick_probe_variable(md)

    # simulate_fmu returns a numpy structured array with fields, including 'time'
    result = simulate_fmu(
        filename=str(fmu_path),
        start_time=start_time,
        stop_time=stop_time,
        step_size=step_size,
        output=[probe] if probe else None,  # if None, FMPy chooses defaults
    )

    assert result is not None
    assert len(result) >= 2, "Expected at least 2 time points."

    # time monotone (non-decreasing) and finite
    times = result["time"].astype(float)
    assert np.all(np.isfinite(times)), "Non-finite time values."
    assert times[0] == pytest.approx(start_time)
    assert times[-1] == pytest.approx(stop_time)

    # Allow repeated time stamps due to event handling (common in ME)
    dt = np.diff(times)
    assert np.all(dt >= -1e-12), f"Non-monotone time grid (min dt={dt.min()})."
    assert np.any(dt > 1e-12), "No effective time advance detected."

    # If we probed a variable, ensure it is present and finite (no NaN/Inf)
    if probe:
        assert probe in result.dtype.names, f"Probe variable '{probe}' missing from result."
        vals = result[probe].astype(float)
        assert np.all(np.isfinite(vals)), f"Non-finite values in '{probe}'."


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
- A local FMU fixture/artifact with binaries for your platform.
- Set MODELFMU to a relative subdirectory below
  core.models_mo.fmu_tools.default_fmu_root() to narrow discovery.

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

import os
import math
from pathlib import Path

import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
    pytest.mark.modelica,
]
from core.models_mo import fmu_tools
from core.models_mo.config import fmu_search_root
from core.models_mo.fmu_runtime import FMPyRuntimeBackend, FMUSimulationRequest


# Optional strict filename pinning:
# FMU_NAME = "CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu"

EXPECTED = os.environ.get("PKMETRICS_FMU_INTERFACE", "either").strip().lower()


def _get_fmu_path() -> Path:
    search_root = fmu_search_root(relative_subdir=os.environ.get("MODELFMU", "").strip())
    fmus = fmu_tools.find_fmus(search_root)
    if not fmus:
        pytest.skip(f"No .fmu fixtures/artifacts found in {search_root}")
    return fmus[0]


def _pick_probe_variable(metadata) -> str | None:
    """
    Pick a variable to probe from results.

    Preference order:
    1) output Real
    2) any Real (excluding 'time')
    Returns variable name or None (if no suitable variable found).
    """
    reals = [v for v in metadata.variables if v.variable_type == "Real"]
    if not reals:
        return None
    out_reals = [v for v in reals if v.causality == "output"]
    candidates = out_reals if out_reals else reals
    for v in candidates:
        if v.name != "time":
            return v.name
    return None


def test_fmu_simulates_with_fmpy_smoke():
    pytest.importorskip("fmpy")
    fmu_path = _get_fmu_path()
    backend = FMPyRuntimeBackend()
    metadata = backend.inspect_metadata(fmu_path)

    has_me = metadata.has_model_exchange is True
    has_cs = metadata.has_co_simulation is True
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

    probe = _pick_probe_variable(metadata)

    result = backend.simulate(
        FMUSimulationRequest(
            fmu_path=fmu_path,
            start_time=start_time,
            stop_time=stop_time,
            output_interval=step_size,
            output_variables=(probe,) if probe else (),
        )
    )

    assert result is not None
    assert len(result.time) >= 2, "Expected at least 2 time points."

    # time monotone (non-decreasing) and finite
    times = result.time
    assert all(math.isfinite(t) for t in times), "Non-finite time values."
    assert times[0] == pytest.approx(start_time)
    assert times[-1] == pytest.approx(stop_time)

    # Allow repeated time stamps due to event handling (common in ME)
    dt = [b - a for a, b in zip(times, times[1:])]
    assert all(value >= -1e-12 for value in dt), f"Non-monotone time grid (min dt={min(dt)})."
    assert any(value > 1e-12 for value in dt), "No effective time advance detected."

    # If we probed a variable, ensure it is present and finite (no NaN/Inf)
    if probe:
        assert probe in result.variables, f"Probe variable '{probe}' missing from result."
        vals = [float(value) for value in result.variables[probe]]
        assert all(math.isfinite(value) for value in vals), f"Non-finite values in '{probe}'."

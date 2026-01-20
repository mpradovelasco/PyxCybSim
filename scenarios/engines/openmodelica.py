"""scenarios.engines.openmodelica

OpenModelica engine scaffold.

This engine is prepared for the model used in experiments/JupyterOMTest1.ipynb:

  CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK

The CybSim library is assumed to exist outside this repository. The engine
expects an environment variable:

  CYBSIM_ROOT = <folder containing CybSim/package.mo>

Workflow (single case)
----------------------
1) omc.sendExpression('loadFile("<CYBSIM_ROOT>/package.mo"')
2) omc.sendExpression('simulate(..., simflags="-override=ka=...,..."')
3) Read the generated .mat file via scipy.io.loadmat.

Notes
-----
- OpenModelica execution is process-based; use run_many(parallel=True) so each
  worker has its own OMC session and workdir.
- This is intentionally a scaffold: the sweep example for OM is not generated
  per project instructions.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import os
import numpy as np

from scipy.io import loadmat

from scenarios.designs import CaseSpec
from scenarios.protocols import DoseRegimen, SamplingSpec
from scenarios.run import ResultCase


def _ensure_ompython():
    try:
        from OMPython import OMCSessionZMQ  # type: ignore
    except Exception as e:
        raise ImportError("OMPython is required for openmodelica engine") from e
    return OMCSessionZMQ


def simulate_case(
    case: CaseSpec,
    *,
    model: str,
    regimen: DoseRegimen,
    sampling: SamplingSpec,
    t_end_h: float,
    dt_h: float,
    options: Dict[str, Any] | None = None,
) -> ResultCase:
    """Simulate a single OpenModelica model.

    Parameters
    ----------
    model:
        Fully qualified Modelica class name.
    options:
        - cybsim_root: path to CybSim package folder containing package.mo
        - workdir: output directory for the run (recommended unique per case)
        - override: dict of parameter overrides (numbers)
        - output_vars: list of variables to extract from MAT

    Returns
    -------
    ResultCase with sampled outputs (nearest time match).
    """
    options = dict(options or {})

    cybsim_root = options.get("cybsim_root", os.environ.get("CYBSIM_ROOT"))
    if not cybsim_root:
        raise ValueError("CYBSIM_ROOT is not set and options['cybsim_root'] not provided")
    cybsim_root = str(cybsim_root)
    package_mo = str(Path(cybsim_root) / "package.mo")
    if not Path(package_mo).exists():
        raise FileNotFoundError(f"package.mo not found at {package_mo}")

    workdir = options.get("workdir", None)
    if workdir is not None:
        Path(workdir).mkdir(parents=True, exist_ok=True)

    override = dict(options.get("override", {}))
    override_str = ",".join([f"{k}={v}" for k, v in override.items()])

    output_vars = list(options.get("output_vars", []))
    if len(output_vars) == 0:
        # conservative defaults; user should set from the experiment script
        output_vars = ["time", "C_D_c", "C_D_p", "C_DR_c"]

    OMCSessionZMQ = _ensure_ompython()
    omc = OMCSessionZMQ()

    # Load CybSim
    ok = omc.sendExpression(f'loadFile("{package_mo}")')
    if not ok:
        raise RuntimeError("loadFile(package.mo) failed")

    # Build simulate command
    simflags = []
    if override_str:
        simflags.append(f"-override={override_str}")
    if workdir is not None:
        simflags.append(f"-outputPath={workdir}")
    simflags_s = " ".join(simflags)

    # Output format MAT for efficient reading
    cmd = (
        f'simulate({model}, startTime=0.0, stopTime={float(t_end_h)}, '
        f'numberOfIntervals={int(round(float(t_end_h)/float(dt_h)))}, '
        f'method="dassl", outputFormat="mat", simflags="{simflags_s}")'
    )
    res = omc.sendExpression(cmd)
    if not isinstance(res, dict) or "resultFile" not in res:
        raise RuntimeError(f"simulate() did not return a resultFile. Response: {res}")

    result_file = res["resultFile"]
    mat_path = Path(result_file)
    if workdir is not None and not mat_path.is_absolute():
        mat_path = Path(workdir) / mat_path
    if not mat_path.exists():
        # try output directory returned by OM
        if workdir is not None:
            candidates = list(Path(workdir).glob("*.mat"))
            if candidates:
                mat_path = candidates[0]
        if not mat_path.exists():
            raise FileNotFoundError(f"Result MAT not found: {mat_path}")

    data = loadmat(mat_path, simplify_cells=True)

    # Extract time and requested variables.
    # Many OM MAT files store signals in `data_2` etc; this is model-dependent.
    # Here we keep this as a scaffold. The experiment script should provide a
    # dedicated reader for the chosen model.
    if "time" in data:
        t = np.asarray(data["time"], dtype=float).reshape(-1)
    else:
        # fallback: try common key
        t = np.asarray(data.get("Time", []), dtype=float).reshape(-1)
        if t.size == 0:
            raise KeyError("Could not find 'time' in MAT. Provide a custom reader in the experiment.")

    t_s = np.asarray(sampling.times_h, dtype=float)
    idx = np.clip(np.searchsorted(t, t_s, side="left"), 0, t.size - 1)

    y: Dict[str, np.ndarray] = {}
    for obs in sampling.observables:
        # By default, assume the observable name equals a MAT variable.
        if obs not in data:
            continue
        sig = np.asarray(data[obs], dtype=float).reshape(-1)
        y[obs] = sig[idx]

    meta = {"engine": "openmodelica", "model": model, "mat_path": str(mat_path)}
    return ResultCase(case_id=case.case_id, params=case.params, t_sample_h=t_s, y=y, metrics={}, meta=meta)

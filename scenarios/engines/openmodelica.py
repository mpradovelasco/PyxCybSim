"""scenarios.engines.openmodelica

OpenModelica engine (MAT output).

Clean API
---------
The runner passes a *model adapter* instead of a model string.

This engine only requires a **minimal adapter** (duck-typed) providing:

    - modelica_class: str
    - default_observables() -> tuple[str, ...]            (optional)
    - validate_observables(keys: tuple[str, ...]) -> None (optional)
    - output_var_map: dict[str, str]                      (optional)

`output_var_map` maps observable keys (e.g. "D_c") to MAT variable names
produced by OpenModelica (e.g. "C_D_c"). If absent, the engine assumes the
MAT variable name equals the observable key.

Options
-------
The engine accepts the following `options` keys:

    - cybsim_root: path to CybSim root folder containing package.mo
      (or set env var CYBSIM_ROOT)
    - workdir: output directory for the run (recommended unique per case)
    - override: dict of Modelica parameter overrides (numbers, strings)
    - extra_output_vars: list of additional MAT vars to extract (optional)

Notes
-----
This is intentionally lightweight: it runs one simulation per case using
OMPython's OMCSessionZMQ and then reads the generated MAT file.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable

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


def _unique_keep_order(xs: Iterable[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for x in xs:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def _resolve_time_vector(data: dict) -> np.ndarray:
    # common keys: time (preferred), Time, sometimes 'time' as column vector
    for k in ("time", "Time"):
        if k in data:
            return np.asarray(data[k], dtype=float).reshape(-1)
    raise KeyError("Could not find 'time' in MAT file.")


def simulate_case(
    case: CaseSpec,
    *,
    adapter: Any,
    regimen: DoseRegimen,
    sampling: SamplingSpec,
    t_end_h: float,
    dt_h: float,
    options: Dict[str, Any] | None = None,
) -> ResultCase:
    """Simulate a single OpenModelica model and sample requested observables."""

    if adapter is None:
        raise ValueError("openmodelica engine requires 'adapter' (minimal Modelica adapter)")

    options = dict(options or {})

    modelica_class = getattr(adapter, "modelica_class", None)
    if not modelica_class:
        raise ValueError("adapter must define 'modelica_class' (Modelica class name)")
    modelica_class = str(modelica_class)

    # Resolve observable keys
    obs_keys = tuple(sampling.observables)
    if len(obs_keys) == 0 and hasattr(adapter, "default_observables"):
        obs_keys = tuple(adapter.default_observables())

    if len(obs_keys) == 0:
        raise ValueError(
            "No observables requested. Set SamplingSpec.observables or provide adapter.default_observables()."
        )

    if hasattr(adapter, "validate_observables"):
        adapter.validate_observables(obs_keys)

    # CybSim package location
    cybsim_root = options.get("cybsim_root", os.environ.get("CYBSIM_ROOT"))
    if not cybsim_root:
        raise ValueError("CYBSIM_ROOT is not set and options['cybsim_root'] not provided")
    cybsim_root = str(cybsim_root)
    package_mo = Path(cybsim_root) / "package.mo"
    if not package_mo.exists():
        raise FileNotFoundError(f"package.mo not found at {package_mo}")

    # Workdir
    workdir = options.get("workdir", None)
    if workdir is not None:
        workdir = str(workdir)
        Path(workdir).mkdir(parents=True, exist_ok=True)

    # Overrides
    override = dict(options.get("override", {}))
    override_str = ",".join([f"{k}={v}" for k, v in override.items()])

    # Which MAT variable names to request (for extraction)
    output_var_map = dict(getattr(adapter, "output_var_map", {}) or {})
    mat_vars_for_obs = [output_var_map.get(k, k) for k in obs_keys]
    extra_output_vars = list(options.get("extra_output_vars", []) or [])
    mat_vars = _unique_keep_order(["time", *mat_vars_for_obs, *extra_output_vars])

    # OMC session
    OMCSessionZMQ = _ensure_ompython()
    omc = OMCSessionZMQ()

    ok = omc.sendExpression(f'loadFile("{str(package_mo)}")')
    if not ok:
        raise RuntimeError("loadFile(package.mo) failed")

    simflags: list[str] = []
    if override_str:
        simflags.append(f"-override={override_str}")
    if workdir is not None:
        simflags.append(f"-outputPath={workdir}")
    simflags_s = " ".join(simflags)

    n_intervals = int(round(float(t_end_h) / float(dt_h)))
    if n_intervals <= 0:
        raise ValueError("t_end_h too small for dt_h")

    cmd = (
        f"simulate({modelica_class}, startTime=0.0, stopTime={float(t_end_h)}, "
        f"numberOfIntervals={n_intervals}, method=\"dassl\", "
        f"outputFormat=\"mat\", simflags=\"{simflags_s}\")"
    )

    res = omc.sendExpression(cmd)
    if not isinstance(res, dict) or "resultFile" not in res:
        raise RuntimeError(f"simulate() did not return a resultFile. Response: {res}")

    result_file = res["resultFile"]
    mat_path = Path(result_file)
    if workdir is not None and not mat_path.is_absolute():
        mat_path = Path(workdir) / mat_path
    if not mat_path.exists():
        # try any mat in workdir
        if workdir is not None:
            candidates = sorted(Path(workdir).glob("*.mat"))
            if candidates:
                mat_path = candidates[0]
        if not mat_path.exists():
            raise FileNotFoundError(f"Result MAT not found: {mat_path}")

    data = loadmat(mat_path, simplify_cells=True)
    t = _resolve_time_vector(data)

    t_s = np.asarray(sampling.times_h, dtype=float)
    idx = np.clip(np.searchsorted(t, t_s, side="left"), 0, t.size - 1)

    # Extract observables
    y: Dict[str, np.ndarray] = {}
    for obs_key, mat_var in zip(obs_keys, mat_vars_for_obs):
        if mat_var not in data:
            raise KeyError(f"MAT variable '{mat_var}' not found (requested by observable '{obs_key}')")
        sig = np.asarray(data[mat_var], dtype=float).reshape(-1)
        y[obs_key] = sig[idx]

    meta = {
        "engine": "openmodelica",
        "adapter": getattr(adapter, "name", None),
        "modelica_class": modelica_class,
        "mat_path": str(mat_path),
        "mat_vars": mat_vars,
    }

    return ResultCase(case_id=case.case_id, params=case.params, t_sample_h=t_s, y=y, metrics={}, meta=meta)

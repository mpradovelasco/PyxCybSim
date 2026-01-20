"""scenarios.run

Unified runner for deterministic sweeps and Monte Carlo experiments.

The runner consumes a list of :class:`scenarios.designs.CaseSpec` and produces
standardized :class:`ResultCase` objects, independent of the simulation engine.

Key constraints (per project requirements)
------------------------------------------
- Each worker evaluates *one* case and returns its result.
- Parallelization uses process-based execution (safe for SciPy/OM).
- Engines are selected by string identifiers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, Sequence

import numpy as np

from concurrent.futures import ProcessPoolExecutor, as_completed
from .engines import ENGINE_REGISTRY
from .designs import CaseSpec
from .protocols import DoseRegimen, SamplingSpec


@dataclass
class ResultCase:
    """Standard output of a case execution.

    Attributes
    ----------
    case_id:
        Identifier of the case.
    params:
        Parameters used.
    t_sample_h:
        Sampling times (hours), 1D.
    y:
        Dict mapping observable name -> sampled values (1D arrays).
    metrics:
        Dict mapping metric name -> scalar values.
    meta:
        Engine/model specific metadata.
    """
    case_id: str
    params: Dict[str, Any]
    t_sample_h: np.ndarray
    y: Dict[str, np.ndarray]
    metrics: Dict[str, Any]
    meta: Dict[str, Any]

@dataclass(frozen=True)
class FailedCase:
    case_id: str
    params: Dict[str, Any]
    meta: Dict[str, Any]
    error_type: str
    error_msg: str
    traceback_str: str


def run_case(
    case: CaseSpec,
    *,
    engine: str,
    model: str,
    regimen: DoseRegimen,
    sampling: SamplingSpec,
    t_end_h: float,
    dt_h: float,
    engine_options: Dict[str, Any] | None = None,
) -> ResultCase:
    """Run a single case using the selected engine."""
    engine_options = dict(engine_options or {})

    try:
        simulate_case = ENGINE_REGISTRY[engine]
    except KeyError as e:
        raise ValueError(f"Unknown engine '{engine}'") from e

    return simulate_case(
        case,
        model=model,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        options=engine_options,
    )

RunManyOut = ResultCase | FailedCase

def run_many(
    cases: List["CaseSpec"],
    *,
    engine: str,
    model: str,
    regimen: "DoseRegimen",
    sampling: "SamplingSpec",
    t_end_h: float,
    dt_h: float,
    engine_options: Dict[str, Any] | None = None,
    parallel: bool = True,
    n_workers: int | None = None,
    fail_fast: bool = False,
) -> List[RunManyOut]:
    """
    Run multiple cases, optionally in parallel, preserving the input order.

    - Each worker runs exactly one case.
    - Output list has same length and order as `cases`.
    - On error, returns a FailedCase entry (unless fail_fast=True).

    Notes
    -----
    case.meta is expected to possibly contain:
      - "route": "EV" | "IV" | ...
      - "design": "oat" | "grid2d" | "grid3d" | "mc" | ...
    """
    engine_options = dict(engine_options or {})

    # Preallocate result slots to preserve order
    out: List[Optional[RunManyOut]] = [None] * len(cases)

    # Fast path: sequential (keeps order naturally)
    if not parallel or (n_workers == 1) or len(cases) <= 1:
        for i, case in enumerate(cases):
            try:
                out[i] = run_case(
                    case,
                    engine=engine,
                    model=model,
                    regimen=regimen,
                    sampling=sampling,
                    t_end_h=t_end_h,
                    dt_h=dt_h,
                    engine_options=engine_options,
                )
            except Exception as e:
                tb = traceback.format_exc()
                meta = dict(case.meta or {})
                route = meta.get("route", None)
                design = meta.get("design", None)
                print(
                    f"[run_many] ERROR case_id={case.case_id!r} "
                    f"engine={engine!r} model={model!r} "
                    f"route={route!r} design={design!r} "
                    f"params={case.params}"
                )
                if fail_fast:
                    raise
                out[i] = FailedCase(
                    case_id=case.case_id,
                    params=dict(case.params or {}),
                    meta=meta,
                    error_type=type(e).__name__,
                    error_msg=str(e),
                    traceback_str=tb,
                )
        # out is fully populated
        return [x for x in out if x is not None]

    # Parallel path: preserve order by tracking index
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        fut_to_idx: Dict[Any, int] = {}
        for i, case in enumerate(cases):
            fut = ex.submit(
                run_case,
                case,
                engine=engine,
                model=model,
                regimen=regimen,
                sampling=sampling,
                t_end_h=t_end_h,
                dt_h=dt_h,
                engine_options=engine_options,
            )
            fut_to_idx[fut] = i

        for fut in as_completed(fut_to_idx):
            i = fut_to_idx[fut]
            case = cases[i]
            try:
                out[i] = fut.result()
            except Exception as e:
                tb = traceback.format_exc()
                meta = dict(case.meta or {})
                route = meta.get("route", None)
                design = meta.get("design", None)
                print(
                    f"[run_many] ERROR case_id={case.case_id!r} "
                    f"engine={engine!r} model={model!r} "
                    f"route={route!r} design={design!r} "
                    f"params={case.params}"
                )
                if fail_fast:
                    # Re-raise with context; traceback printed from main process is usually enough.
                    raise
                out[i] = FailedCase(
                    case_id=case.case_id,
                    params=dict(case.params or {}),
                    meta=meta,
                    error_type=type(e).__name__,
                    error_msg=str(e),
                    traceback_str=tb,
                )
    # Ensure all slots filled (should be)
    return [x for x in out if x is not None]

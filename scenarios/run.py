"""scenarios.run

Unified runner for deterministic sweeps and Monte Carlo experiments.

The runner consumes a list of :class:`scenarios.designs.CaseSpec` and produces
standardized :class:`ResultCase` objects, independent of the simulation engine.

Key constraints (per project requirements)
------------------------------------------
- Each worker evaluates *one* case and returns its result.
- Parallelization uses process-based execution (safe for SciPy/OM).
- Engines are selected by string identifiers.

Clean API
---------
The runner is model-agnostic. Model-specific behavior is injected via a
``ModelAdapter`` object (see ``models_py.interfaces``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from .designs import CaseSpec
from .protocols import DoseRegimen, SamplingSpec
from .engines import ENGINE_REGISTRY


@dataclass
class ResultCase:
    """Standard output of a case execution."""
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
    adapter: Any,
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
        adapter=adapter,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        options=engine_options,
    )

RunManyOut = ResultCase | FailedCase

def run_many(
    cases: List[CaseSpec],
    *,
    engine: str,
    adapter: Any,
    regimen: DoseRegimen,
    sampling: SamplingSpec,
    t_end_h: float,
    dt_h: float,
    engine_options: Dict[str, Any] | None = None,
    parallel: bool = True,
    n_workers: int | None = None,
    fail_fast: bool = False,
) -> List[RunManyOut]:
    """Run multiple cases, optionally in parallel, preserving the input order."""
    engine_options = dict(engine_options or {})
    out: List[Optional[RunManyOut]] = [None] * len(cases)

    # Fast path: sequential
    if not parallel or (n_workers == 1) or len(cases) <= 1:
        for i, case in enumerate(cases):
            try:
                out[i] = run_case(
                    case,
                    engine=engine,
                    adapter=adapter,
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
                    f"engine={engine!r} adapter={getattr(adapter, 'name', None)!r} "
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
        return [x for x in out if x is not None]

    # Parallel path
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        fut_to_idx: Dict[Any, int] = {}
        for i, case in enumerate(cases):
            fut = ex.submit(
                run_case,
                case,
                engine=engine,
                adapter=adapter,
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
                    f"engine={engine!r} adapter={getattr(adapter, 'name', None)!r} "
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

    return [x for x in out if x is not None]

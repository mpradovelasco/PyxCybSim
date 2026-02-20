
"""scenarios.engines.simulation_manager_nl

Batch simulation orchestration for **non-linear** models.

This module mirrors ``scenarios.engines.simulation_manager`` (linear) as closely
as practical, while keeping the non-linear core simple:

- Parameter overrides are applied immutably (no mutation of ``model.params``).
- Optional small LRU cache for built ``NonLinSystem`` objects.
- Serial and joblib-parallel execution.
- Optional chunking in parallel mode to reduce joblib overhead.

The low-level numerical integration is provided by ``models_py.nolinmodels``.

Notes
-----
- With joblib parallelism, caches are per-process.
- Call ``close()`` to release the underlying joblib pool when using
  ``backend='joblib'``.
"""

from __future__ import annotations

from dataclasses import dataclass
from collections import OrderedDict
from math import ceil
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union, Literal, TypeAlias

import hashlib
import copy

from pkmetrics.models_py.nolinmodels import NonLinModel, NonLinSystem


MethodNL = Literal["odeint"]

TimeLike1D: TypeAlias = Any
StateLike1D: TypeAlias = Any
UInput: TypeAlias = Any


@dataclass(frozen=True)
class SimSpecNL:
    """Simulation specification for non-linear systems."""

    t: TimeLike1D
    A0: StateLike1D
    u: UInput
    method: MethodNL = "odeint"
    odeint_kwargs: Optional[Dict[str, Any]] = None
    attach_units: bool = True

    def __post_init__(self) -> None:
        if self.method != "odeint":
            raise ValueError("Non-linear manager currently supports only method='odeint'")


@dataclass(frozen=True)
class SimJobNL:
    """A single simulation job (parameter overrides + optional tag)."""

    overrides: Dict[str, Any]
    tag: Optional[str] = None


@dataclass(frozen=True)
class SimResultNL:
    """Simulation output."""

    job: SimJobNL
    t: Any
    A: Any
    params: Any


class LRUCache:
    """Tiny LRU cache (minimal implementation)."""

    def __init__(self, maxsize: int = 256) -> None:
        if maxsize <= 0:
            raise ValueError("maxsize must be positive")
        self.maxsize = int(maxsize)
        self._data: "OrderedDict[Any, Any]" = OrderedDict()

    def get(self, key: Any, default: Any = None) -> Any:
        if key not in self._data:
            return default
        self._data.move_to_end(key, last=True)
        return self._data[key]

    def set(self, key: Any, value: Any) -> None:
        if key in self._data:
            self._data.move_to_end(key)
        self._data[key] = value
        if len(self._data) > self.maxsize:
            self._data.popitem(last=False)

    def clear(self) -> None:
        self._data.clear()


def _hash_overrides(overrides: Dict[str, Any]) -> str:
    """Stable-ish hash for an overrides dict (sufficient within a session)."""
    items = sorted((str(k), str(v)) for k, v in (overrides or {}).items())
    return hashlib.sha256(repr(items).encode("utf-8")).hexdigest()


def _chunk_jobs(jobs: Sequence[SimJobNL], chunk_size: int) -> List[List[SimJobNL]]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    out: List[List[SimJobNL]] = []
    for i in range(0, len(jobs), chunk_size):
        out.append(list(jobs[i : i + chunk_size]))
    return out


def _worker_run_chunk_nl(
    model: NonLinModel,
    cache_systems: bool,
    max_cache: int,
    chunk: Sequence[SimJobNL],
    spec: SimSpecNL,
    return_params: bool,
    t_unit: Any,
    A_unit: Any,
) -> List[SimResultNL]:
    """Worker helper: creates a local serial manager and runs the chunk."""
    mgr = SimulationManagerNL(
        model,
        cache_systems=cache_systems,
        max_cache=max_cache,
        n_workers=1,
        backend="serial",
        verbose=0,
    )

    return [mgr._run_job(job, spec, return_params=return_params, t_unit=t_unit, A_unit=A_unit) for job in chunk]


class SimulationManagerNL:
    """Orchestrate batch simulations for a ``NonLinModel``."""

    def __init__(
        self,
        model: NonLinModel,
        *,
        cache_systems: bool = True,
        max_cache: int = 128,
        n_workers: int = 1,
        backend: Literal["serial", "joblib"] = "serial",
        verbose: int = 0,
    ) -> None:
        self.model = model
        self.cache_systems = bool(cache_systems)
        self.max_cache = int(max_cache)

        self.n_workers = int(n_workers)
        self.backend = backend
        self.verbose = int(verbose)

        if self.backend not in ("serial", "joblib"):
            raise ValueError("backend must be 'serial' or 'joblib'")

        self._sys_cache = LRUCache(self.max_cache) if self.cache_systems else None
        self._parallel = None

    def close(self) -> None:
        par = getattr(self, "_parallel", None)
        if par is None:
            return
        try:
            par.__exit__(None, None, None)
        finally:
            self._parallel = None

    # -----------------
    # Protocol contexts
    # -----------------
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        # return False -> no suprimir excepciones
        return False

    
    def _get_parallel(self):
        if self._parallel is None:
            from joblib import Parallel
            par = Parallel(n_jobs=self.n_workers, verbose=self.verbose)
            par.__enter__()
            self._parallel = par
        return self._parallel

    def clear_cache(self) -> None:
        if self._sys_cache is not None:
            self._sys_cache.clear()

    def _build_system_immutable(self, overrides: Dict[str, Any]) -> NonLinSystem:
        """Build a NonLinSystem without mutating the manager's model.

        Rationale
        ---------
        Some model implementations apply overrides by mutating ``model.params``.
        To guarantee immutability (and support frozen dataclasses), we build
        systems from a deep-copied model instance.
        """
        m = copy.deepcopy(self.model)
        return m.build(overrides=overrides)


    def _get_system(self, overrides: Dict[str, Any]) -> NonLinSystem:
        if not self.cache_systems:
            return self._build_system_immutable(overrides)
        key = _hash_overrides(overrides)
        sys = self._sys_cache.get(key) if self._sys_cache is not None else None
        if sys is not None:
            return sys
        sys = self._build_system_immutable(overrides)
        if self._sys_cache is not None:
            self._sys_cache.set(key, sys)
        return sys

    def _run_job(
        self,
        job: SimJobNL,
        spec: SimSpecNL,
        *,
        return_params: bool,
        t_unit: Any,
        A_unit: Any,
    ) -> SimResultNL:
        sys = self._get_system(job.overrides)
        t_out, A_out = sys.simulate(
            t=spec.t,
            A0=spec.A0,
            u=spec.u,
            t_unit=t_unit,
            A_unit=A_unit,
            odeint_kwargs=spec.odeint_kwargs,
        )
        return SimResultNL(job=job, t=t_out, A=A_out, params=sys.params if return_params else None)

    def run_one(
        self,
        spec: SimSpecNL,
        job: SimJobNL,
        *,
        return_params: bool = True,
        t_unit: Any = None,
        A_unit: Any = None,
    ) -> SimResultNL:
        return self._run_job(job, spec, return_params=return_params, t_unit=t_unit, A_unit=A_unit)

    def run(
        self,
        jobs: Sequence[SimJobNL],
        spec: SimSpecNL,
        *,
        chunk_size: Optional[int] = None,
        n_chunks: Optional[int] = None,
        return_params: bool = True,
        t_unit: Any = None,
        A_unit: Any = None,
    ) -> List[SimResultNL]:
        """Run a batch of simulations.

        Parameters
        ----------
        jobs
            Sequence of simulation jobs.
        spec
            Common simulation specification.
        chunk_size
            If provided and ``backend='joblib'``, jobs are grouped into chunks of
            this size and parallelized at the chunk level.
        n_chunks
            Alternative to ``chunk_size``. If provided, ``chunk_size`` is computed
            as ``ceil(len(jobs)/n_chunks)``.
        return_params
            If True, include effective parameters in each result.
        """
        if self.backend == "serial" or self.n_workers == 1:
            return [self._run_job(j, spec, return_params=return_params, t_unit=t_unit, A_unit=A_unit) for j in jobs]

        if chunk_size is not None and n_chunks is not None:
            raise ValueError("Provide at most one of chunk_size or n_chunks.")
        if n_chunks is not None:
            if n_chunks <= 0:
                raise ValueError("n_chunks must be positive")
            chunk_size = int(ceil(len(jobs) / int(n_chunks))) if len(jobs) > 0 else 1
        if chunk_size is None:
            chunk_size = 1
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")

        chunks = _chunk_jobs(jobs, int(chunk_size))

        from joblib import delayed
        par = self._get_parallel()

        # capture only picklable values
        model = self.model
        cache_systems = self.cache_systems
        max_cache = self.max_cache

        out_chunks = par(
            delayed(_worker_run_chunk_nl)(
                model,
                cache_systems,
                max_cache,
                chunk,
                spec,
                return_params,
                t_unit,
                A_unit,
            )
            for chunk in chunks
        )
        return [r for chunk in out_chunks for r in chunk]

    # Backwards-compatible alias
    def run_many(
        self,
        spec: SimSpecNL,
        jobs: Sequence[SimJobNL],
        *,
        return_params: bool = True,
        t_unit: Any = None,
        A_unit: Any = None,
        chunk_size: Optional[int] = None,
        n_chunks: Optional[int] = None,
    ) -> List[SimResultNL]:
        return self.run(
            jobs,
            spec,
            chunk_size=chunk_size,
            n_chunks=n_chunks,
            return_params=return_params,
            t_unit=t_unit,
            A_unit=A_unit,
        )

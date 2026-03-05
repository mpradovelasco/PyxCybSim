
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

import numpy as np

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
    # Optional discontinuous state updates (exact bolus handling)
    # Iterable[(time, delta_state)] where time is float or Quantity and delta_state is (n,)
    state_jumps: Any = None
    method: MethodNL = "odeint"
    odeint_kwargs: Optional[Dict[str, Any]] = None
    attach_units: bool = True

    def __post_init__(self) -> None:
        if self.method != "odeint":
            raise ValueError("Non-linear manager currently supports only method='odeint'")


def _merge_state_jumps_nl(state_jumps: Any, *, t_unit: Any, n: int) -> List[Tuple[float, np.ndarray]]:
    """Normalize and merge state jumps for non-linear systems."""
    if not state_jumps:
        return []
    from pkmetrics.models_py.linmodels import _is_qty, _to_float_time

    items: List[Tuple[float, np.ndarray]] = []
    for it in state_jumps:
        if it is None:
            continue
        tj, dj = it
        t_f = _to_float_time(tj, t_unit) if _is_qty(tj) else float(tj)
        d = np.asarray(dj, dtype=float).reshape(-1)
        if d.size != int(n):
            raise ValueError(f"state jump delta must have length n={n}, got {d.size}")
        items.append((t_f, d))
    if not items:
        return []
    items.sort(key=lambda x: x[0])
    merged: List[Tuple[float, np.ndarray]] = []
    cur_t, cur_d = items[0][0], items[0][1].copy()
    for t_f, d in items[1:]:
        if t_f == cur_t:
            cur_d += d
        else:
            merged.append((cur_t, cur_d))
            cur_t, cur_d = t_f, d.copy()
    merged.append((cur_t, cur_d))
    return merged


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
        if spec.state_jumps:
            t_out, A_out = self._simulate_with_state_jumps(sys, spec, t_unit=t_unit, A_unit=A_unit)
        else:
            t_out, A_out = sys.simulate(
                t=spec.t,
                A0=spec.A0,
                u=spec.u,
                t_unit=t_unit,
                A_unit=A_unit,
                odeint_kwargs=spec.odeint_kwargs,
            )
        return SimResultNL(job=job, t=t_out, A=A_out, params=sys.params if return_params else None)

    def _simulate_with_state_jumps(self, sys: NonLinSystem, spec: SimSpecNL, *, t_unit: Any, A_unit: Any) -> Tuple[Any, Any]:
        """Simulate a non-linear system with exact state jumps.

        Convention: state at a jump time is reported post-jump.
        """
        from pkmetrics.models_py.linmodels import _is_qty, _to_float_array_time, _to_float_time, _maybe_attach_unit
        from pkmetrics.models_py.nolinmodels import simulate_odeint_nl

        # Effective units
        eff_t_unit = t_unit if t_unit is not None else sys.meta.get("t_unit", None)
        unit_enabled = _is_qty(spec.t) or _is_qty(spec.A0)
        if unit_enabled and eff_t_unit is None:
            raise ValueError("t_unit must be provided (or present in sys.meta) when using quantities")

        t_f = _to_float_array_time(spec.t, eff_t_unit) if unit_enabled else np.asarray(spec.t, dtype=float)
        t0 = float(t_f[0])
        tf = float(t_f[-1])

        A0_f = np.asarray(spec.A0.magnitude if _is_qty(spec.A0) else spec.A0, dtype=float).reshape(-1)
        n = int(A0_f.size)

        jumps = _merge_state_jumps_nl(spec.state_jumps, t_unit=eff_t_unit, n=n)
        jumps = [(tj, dj) for (tj, dj) in jumps if (t0 <= tj <= tf)]
        bnds = [t0] + sorted({tj for tj, _ in jumps if (t0 < tj < tf)}) + [tf]
        jump_map: Dict[float, np.ndarray] = {tj: dj for tj, dj in jumps}

        A_out_f = np.empty((t_f.size, n), dtype=float)
        cur_A = A0_f
        idx0 = 0

        for a, b in zip(bnds[:-1], bnds[1:]):
            if b == tf:
                mask = (t_f >= a) & (t_f <= b)
            else:
                mask = (t_f >= a) & (t_f < b)
            t_seg = t_f[mask]
            if t_seg.size == 0:
                t_seg = np.asarray([a, b], dtype=float)
                write_back = False
            else:
                write_back = True
                if t_seg[0] != a:
                    t_seg = np.concatenate(([a], t_seg))

            _t, A_seg = simulate_odeint_nl(
                sys,
                t=t_seg,
                A0=cur_A,
                u=spec.u,
                t_unit=None,
                A_unit=None,
                odeint_kwargs=spec.odeint_kwargs,
            )
            A_seg = np.asarray(A_seg, dtype=float)
            cur_A = A_seg[-1].reshape(-1)

            if write_back:
                if mask.any() and (t_f[mask][0] != a):
                    A_write = A_seg[1:]
                else:
                    A_write = A_seg
                nwrite = A_write.shape[0]
                A_out_f[idx0 : idx0 + nwrite, :] = A_write
                idx0 += nwrite

            if b in jump_map and b != tf:
                cur_A = cur_A + jump_map[b]

        t_out = spec.t if _is_qty(spec.t) else t_f
        # Prefer explicit A_unit, else inherit from A0 if attach_units
        eff_A_unit = A_unit
        if eff_A_unit is None and _is_qty(spec.A0) and spec.attach_units:
            eff_A_unit = spec.A0.units
        A_out = _maybe_attach_unit(A_out_f, eff_A_unit, enabled=unit_enabled and (eff_A_unit is not None))
        return t_out, A_out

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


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
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union, Literal, TypeAlias, cast

import hashlib
import copy

from core.models_py.nolinmodels import NonLinModel, NonLinSystem
from core.models_py.linmodels import (
    _is_qty,
    _to_float_array_time,
    _resolve_A_units,
    _state_output_from_canonical,
    _state_to_float_array_in_unit,
    _resolve_time_unit,
)
from core.scenarios.engines.simulation_manager import _normalize_overrides, _prepare_segmented_state_jumps


MethodNL = Literal["odeint"]

TimeLike1D: TypeAlias = Any
StateLike1D: TypeAlias = Any
UInput: TypeAlias = Any


def _resolve_A_out_unit_alias(*, A_out_unit: Any = None, A_unit: Any = None) -> Any:
    if A_out_unit is not None and A_unit is not None:
        raise ValueError("Use only one of A_out_unit or deprecated A_unit")
    return A_out_unit if A_out_unit is not None else A_unit


@dataclass(frozen=True)
class SimSpecNL:
    """Simulation specification for non-linear systems."""

    t: TimeLike1D
    A0: StateLike1D
    A_out_unit: Any = None
    u: UInput = 0.0
    # Optional exact state jumps: sequence of (t_float, jump_vec) where jump_vec has shape (n,)
    state_jumps: Any = None
    method: MethodNL = "odeint"
    odeint_kwargs: Optional[Dict[str, Any]] = None
    attach_units: bool = True

    def __post_init__(self) -> None:
        if self.method != "odeint":
            raise ValueError("Non-linear manager currently supports only method='odeint'")


@dataclass(frozen=True)
class SimJobNL:
    """A single simulation job (parameter overrides + optional tag)."""

    overrides: Mapping[str, Any] | None
    tag: Optional[str] = None


@dataclass(frozen=True)
class SimResultNL:
    """Simulation output for a non-linear run.

    Attributes
    ----------
    job
        Job specification that produced this result.
    t
        Output time samples.
    A
        State trajectory sampled at ``t``.
    params
        Effective parameters used to build the ``NonLinSystem`` when
        ``return_params=True``; otherwise ``None``.
    mats
        Always ``None``. Present for uniform manager API compatibility with
        linear and split managers.

    Notes
    -----
    The effective simulation object is a ``NonLinSystem`` rather than a linear
    realization, so ``return_mats=True`` is accepted but still yields
    ``mats=None``.
    """

    job: SimJobNL
    t: Any
    A: Any
    params: Any = None
    mats: Any = None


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


def _hash_overrides(overrides: Mapping[str, Any] | None) -> str:
    """Stable-ish hash for an overrides dict (sufficient within a session)."""
    items = sorted((str(k), str(v)) for k, v in _normalize_overrides(overrides).items())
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
    return_mats: bool,
    t_unit: Any,
    A_out_unit: Any,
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

    return [
        mgr._run_job(
            job,
            spec,
            return_params=return_params,
            return_mats=return_mats,
            t_unit=t_unit,
            A_out_unit=A_out_unit,
        )
        for job in chunk
    ]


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

    def _build_system_immutable(self, overrides: Mapping[str, Any] | None) -> NonLinSystem:
        """Build a NonLinSystem without mutating the manager's model.

        Rationale
        ---------
        Some model implementations apply overrides by mutating ``model.params``.
        To guarantee immutability (and support frozen dataclasses), we build
        systems from a deep-copied model instance.
        """
        m = copy.deepcopy(self.model)
        return m.build(overrides=_normalize_overrides(overrides))


    def _get_system(self, overrides: Mapping[str, Any] | None) -> NonLinSystem:
        overrides_dict = _normalize_overrides(overrides)
        if not self.cache_systems:
            return self._build_system_immutable(overrides_dict)
        key = _hash_overrides(overrides_dict)
        sys = self._sys_cache.get(key) if self._sys_cache is not None else None
        if sys is not None:
            return sys
        sys = self._build_system_immutable(overrides_dict)
        if self._sys_cache is not None:
            self._sys_cache.set(key, sys)
        return sys

    def _run_job(
        self,
        job: SimJobNL,
        spec: SimSpecNL,
        *,
        return_params: bool,
        return_mats: bool,
        t_unit: Any,
        A_out_unit: Any,
    ) -> SimResultNL:
        sys = self._get_system(job.overrides)
        jumps = list(spec.state_jumps or [])
        odeint_kwargs = dict(spec.odeint_kwargs or {})
        effective_t_unit = _resolve_time_unit(
            spec.t,
            canonical_t_unit=sys.meta.get("t_unit", None),
            t_unit=t_unit,
            quantity_name="time",
        )
        if effective_t_unit is None:
            effective_t_unit = 1.0
        effective_A_out_unit = A_out_unit if A_out_unit is not None else spec.A_out_unit
        if jumps:
            t_out, A_out = self._simulate_with_state_jumps(
                sys, spec, jumps=jumps, t_unit=effective_t_unit, A_out_unit=effective_A_out_unit, odeint_kwargs=odeint_kwargs
            )
        else:
            t_out, A_out = sys.simulate(
                t=spec.t, A0=spec.A0, u=spec.u, t_unit=effective_t_unit,
                A_out_unit=effective_A_out_unit, odeint_kwargs=odeint_kwargs,
            )
        return SimResultNL(
            job=job,
            t=t_out,
            A=A_out,
            params=sys.params if return_params else None,
            mats=None,
        )

    def _simulate_with_state_jumps(
        self,
        sys: NonLinSystem,
        spec: SimSpecNL,
        *,
        jumps: list[tuple[float, Any]],
        t_unit: Any,
        A_out_unit: Any,
        odeint_kwargs: Dict[str, Any],
    ):
        """Piecewise simulation with exact state jumps (post-jump convention)."""
        from core.models_py.nolinmodels import _to_float_array_time, _is_qty
        from core.models_py.linmodels import (
            _resolve_A_units,
            _state_to_float_array_in_unit,
            _state_output_from_canonical,
        )
        import numpy as np

        n_state = int(_state_to_float_array_in_unit(spec.A0, (sys.meta or {}).get("A_unit", None), name="A0").size)
        ts_f, t0_f, tf_f, A_out_unit_eff, sj = _prepare_segmented_state_jumps(
            t=spec.t,
            A0=spec.A0,
            jumps=jumps,
            t_unit=t_unit,
            canonical_A_unit=(sys.meta or {}).get("A_unit", None),
            A_out_unit=A_out_unit,
            n_state=n_state,
        )
        canonical_A_unit, _ = _resolve_A_units(
            spec.A0,
            canonical_A_unit=(sys.meta or {}).get("A_unit", None),
            A_out_unit=A_out_unit_eff,
        )

        if not sj:
            return sys.simulate(
                t=spec.t,
                A0=spec.A0,
                u=spec.u,
                t_unit=t_unit,
                A_out_unit=A_out_unit_eff,
                odeint_kwargs=odeint_kwargs,
            )

        idx_by_time = {float(t): i for i, t in enumerate(ts_f)}
        n_state = int(_state_to_float_array_in_unit(spec.A0, canonical_A_unit, name="A0").size)
        A_store_f = np.empty((len(ts_f), n_state), dtype=float)
        A_store_f[:] = np.nan

        A0_local_f = _state_to_float_array_in_unit(spec.A0, canonical_A_unit, name="A0")
        cur_t_f = t0_f

        def _run_segment(t_start_f: float, t_end_f: float, A0_seg_f: Any):
            if abs(float(t_end_f) - float(t_start_f)) <= 1e-12:
                return np.asarray(A0_seg_f, dtype=float).reshape(-1)

            mask = (ts_f >= t_start_f - 1e-12) & (ts_f <= t_end_f + 1e-12)
            t_seg = spec.t[mask]
            ts_seg_f = ts_f[mask]

            if abs(float(ts_seg_f[-1]) - float(t_end_f)) > 1e-12:
                if _is_qty(spec.t):
                    mag = np.append(
                        np.asarray(t_seg.to(t_unit).magnitude, dtype=float),
                        float(t_end_f),
                    )
                    t_seg = mag * t_unit
                else:
                    t_seg = np.append(np.asarray(t_seg, dtype=float), float(t_end_f))
                ts_seg_f = np.append(ts_seg_f, float(t_end_f))

            t_out_s, A_out_s = sys.simulate(
                t=t_seg,
                A0=A0_seg_f,
                u=spec.u,
                t_unit=t_unit,
                A_out_unit=canonical_A_unit,
                odeint_kwargs=odeint_kwargs,
            )
            t_out_f = _to_float_array_time(t_out_s, t_unit) if _is_qty(t_out_s) else np.asarray(t_out_s, dtype=float)

            for i, tf_ in enumerate(t_out_f):
                j = idx_by_time.get(float(tf_))
                if j is not None:
                    A_store_f[j, :] = _state_to_float_array_in_unit(
                        A_out_s[i], canonical_A_unit, name="segment output"
                    )
            return _state_to_float_array_in_unit(A_out_s[-1], canonical_A_unit, name="segment output")

        for tj_f, dv in sj:
            if tj_f > cur_t_f + 1e-12:
                A_pre_f = _run_segment(cur_t_f, tj_f, A0_local_f)
            else:
                A_pre_f = A0_local_f

            A0_local_f = np.asarray(A_pre_f, dtype=float).reshape(-1) + dv

            j_out = idx_by_time.get(float(tj_f))
            if j_out is not None:
                A_store_f[j_out, :] = A0_local_f

            cur_t_f = tj_f

        if tf_f > cur_t_f + 1e-12:
            _run_segment(cur_t_f, tf_f, A0_local_f)

        if np.isnan(A_store_f).any():
            raise RuntimeError("failed to fill all output samples during segmented simulation")

        A_out = _state_output_from_canonical(
            A_store_f,
            canonical_A_unit=canonical_A_unit,
            A_out_unit=A_out_unit_eff,
        )

        return spec.t, A_out


    def run_one(
        self,
        spec: SimSpecNL,
        job: Optional[SimJobNL] = None,
        *,
        overrides: Mapping[str, Any] | None = None,
        tag: Optional[str] = None,
        return_params: bool = True,
        return_mats: bool = False,
        t_unit: Any = None,
        A_out_unit: Any = None,
        A_unit: Any = None,
    ) -> SimResultNL:
        """Convenience wrapper for a single non-linear run.

        Supports both calling conventions::

            run_one(spec, ...)
            run_one(spec, job, ...)

        or directly supplying ``overrides``/``tag`` without constructing a job.

        Parameters
        ----------
        t_unit
            Optional time unit override for this call only.
        A_out_unit
            Optional state output unit override for this call only. When omitted,
            the default stored in ``spec.A_out_unit`` is used.
        A_unit
            Deprecated alias for ``A_out_unit`` kept for compatibility with the
            lower-level non-linear simulation API.
        return_mats
            Accepted for uniform manager API compatibility. Non-linear systems
            do not expose matrix realizations, so the result always carries
            ``mats=None``.
        """
        A_out_unit = _resolve_A_out_unit_alias(A_out_unit=A_out_unit, A_unit=A_unit)
        if job is not None and (overrides is not None or tag is not None):
            raise ValueError("Provide either job or overrides/tag, not both")
        if job is None:
            job = SimJobNL(overrides=_normalize_overrides(overrides), tag=tag)
        return self._run_job(
            job,
            spec,
            return_params=return_params,
            return_mats=return_mats,
            t_unit=t_unit,
            A_out_unit=A_out_unit,
        )


    def run(
        self,
        jobs: Sequence[SimJobNL],
        spec: SimSpecNL,
        *,
        chunk_size: Optional[int] = None,
        n_chunks: Optional[int] = None,
        return_params: bool = True,
        return_mats: bool = False,
        t_unit: Any = None,
        A_out_unit: Any = None,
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
        return_mats
            Accepted for uniform manager API compatibility. Non-linear results
            always carry ``mats=None``.
        t_unit
            Optional time unit override applied only to this batch.
        A_out_unit
            Optional state output unit override applied only to this batch.
        A_unit
            Deprecated alias for ``A_out_unit``.
        Notes
        -----
        Non-linear batch execution accepts ``return_mats`` for parity with the
        linear managers, but the effective runtime object is a ``NonLinSystem``
        rather than a linear matrix realization.
        """
        A_out_unit = _resolve_A_out_unit_alias(A_out_unit=A_out_unit, A_unit=A_unit)
        if self.backend == "serial" or self.n_workers == 1:
            return [
                self._run_job(
                    j,
                    spec,
                    return_params=return_params,
                    return_mats=return_mats,
                    t_unit=t_unit,
                    A_out_unit=A_out_unit,
                )
                for j in jobs
            ]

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
                return_mats,
                t_unit,
                A_out_unit,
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
        return_mats: bool = False,
        t_unit: Any = None,
        A_out_unit: Any = None,
        A_unit: Any = None,
        chunk_size: Optional[int] = None,
        n_chunks: Optional[int] = None,
    ) -> List[SimResultNL]:
        A_out_unit = _resolve_A_out_unit_alias(A_out_unit=A_out_unit, A_unit=A_unit)
        return self.run(
            jobs,
            spec,
            chunk_size=chunk_size,
            n_chunks=n_chunks,
            return_params=return_params,
            return_mats=return_mats,
            t_unit=t_unit,
            A_out_unit=A_out_unit,
        )

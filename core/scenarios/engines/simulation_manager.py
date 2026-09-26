"""scenarios.engines.simulation_manager

Batch simulation orchestration for linear models.

Design goals
------------
- Do not mutate model parameters: per-run overrides produce a *new* effective
  parameter object.
- Minimize object overhead: avoid instantiating `LinSystem` on every run.
- Enable parallel execution: jobs are picklable (dict overrides + small metadata).
- Optional LRU caches:
  - ZOH discretization cache for high-impact speed-ups in discrete simulations.
  - Matrices cache for cases where many jobs reuse identical parameters.

Notes
-----
This module targets the current LTI refactorization (LinModel/LinMatrices) in
PyxCybSim. A similar manager can be implemented later for non-linear models
following the same high-level API (SimSpec/SimJob/SimResult).

SimulationManager instances must be closed (.close()) after use in parallel 
works, to liberate processes pool.

Before start jupyter lab and using this module is relevat to do (powershell):
$env:MKL_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:NUMEXPR_NUM_THREADS="1"
"""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass, replace
from math import ceil
from collections import OrderedDict
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union, Literal, TypeAlias, cast

import copy
import hashlib

import numpy as np

from core.models_py.linmodels import (
    LinModel,
    LinMatrices,
    simulate_odeint,
    simulate_zoh,
    simulate_zoh_hybrid,
    _is_qty,
    _to_float_time,
    _to_float_array_time,
    _to_float_array_time_any,
    _resolve_A_units,
    _state_output_from_canonical,
    _state_to_float_array_in_unit,
    _resolve_time_unit,
)


Variant = Literal["core", "extended"]
Method = Literal["odeint", "zoh"]
ZOHPolicy = Literal["uniform", "hybrid", "exact_pwconst"]

# Lightweight type hints (do not require pint at import time)
Array1D: TypeAlias = Union[np.ndarray, Sequence[float]]
TimeLike1D: TypeAlias = Any          # float-array-like or pint.Quantity(1D)
StateLike1D: TypeAlias = Any         # float-array-like or pint.Quantity(1D)
UCallable: TypeAlias = Callable[[float], Any]
UConst: TypeAlias = Union[float, Array1D, Any]  # scalar / (m,) / Quantity
UInput: TypeAlias = Union[UCallable, UConst]


@dataclass(frozen=True)
class SimSpec:
    """Common simulation specification (immutable).

    Parameters
    ----------
    t
        Output sample times (1D, strictly increasing). Can be float array-like
        or pint.Quantity (1D).
    A0
        Initial condition, shape (n,). Float array-like or pint.Quantity.
    u
        Input specification:
        - callable ``u(t_float) -> scalar or (m,)`` (optionally returning quantities),
        - or a constant scalar / vector / quantity.
        The solver calls the input with ``t_float`` expressed in the internal time
        base (i.e. after converting ``t`` to floats in a solver-selected unit).
    method
        Simulation method:
        - ``"odeint"``: continuous integration via LSODA.
        - ``"zoh"``: exact ZOH discrete propagation on an internal grid.
    dt
        Internal fixed step used for ``method="zoh"`` with ``zoh_policy="uniform"``.
        If None, defaults to min(diff(t)).
    zoh_policy
        Strategy used to construct the internal ZOH integration grid when
        ``method="zoh"``:
        - ``"uniform"``:
          Uniform internal grid with fixed step ``dt``.
        - ``"hybrid"``:
          Grid formed from ``t`` and ``u_change_times``; long intervals are
          subdivided using a quantized base step ``dt_base`` (cache-friendly).
        - ``"exact_pwconst"``:
          One ZOH step per interval defined by ``t ∪ u_change_times`` assuming
          piecewise-constant input; subdivision only if ``max_step`` is provided
          and exceeded.
    dt_base
        Base step used by ``zoh_policy in {"hybrid","exact_pwconst"}`` to subdivide
        long intervals using multiples of ``dt_base`` (plus a final remainder).
        Default behavior:
        - if ``dt_base`` is None and ``zoh_policy="hybrid"`` -> error (explicit required),
        - if ``dt_base`` is None and ``zoh_policy="exact_pwconst"`` -> allowed only when
          ``max_step`` is None (no subdivision).
    max_step
        Maximum allowed internal step for hybrid policies. If None:
        - ``zoh_policy="exact_pwconst"``: no subdivision,
        - ``zoh_policy="hybrid"``: subdivision is governed by ``dt_base``.
        If provided, must be positive.
    u_change_times
        Optional 1D sequence of times where the input may change discontinuously.
        These are sanitized by the solver (sorted, clipped to (t0, tf), duplicates
        removed within tolerance) and included in the internal grid.
    odeint_kwargs
        Extra kwargs passed to scipy.integrate.odeint.
    warn_dt_adjust
        If True, prints a warning when a ZOH solver adjusts/uses internal steps
        that differ from naive expectations (e.g. dt clipped to min(diff(t))).
    attach_units
        Reserved for future use (kept for symmetry with higher-level APIs).
        Current solvers already preserve/attach units where appropriate.
    Notes
    -----
    This dataclass intentionally avoids converting/normalizing `t` or `u_change_times`
    to floats because that requires `t_unit` (chosen at runtime by solvers/managers).
    Structural validation is performed to catch obvious configuration errors early.
    """
    t: TimeLike1D
    A0: StateLike1D
    A_out_unit: Any = None
    u: UInput = 0.0
    method: Method = "odeint"
    # ZOH common
    zoh_policy: ZOHPolicy = "uniform"
    dt: Any = None
    # ZOH hybrid policies
    dt_base: Any = None
    max_step: Any = None
    u_change_times: Any = None
    # Optional override for the input matrix used by the linear part.
    # When provided, it must have shape (n, m_eff) and is used instead of mats.B.
    # This is primarily used to support dynamically-augmented inputs such as
    # dose-event channels concatenated to a base u(t).
    B_override: Any = None
    # Exact discontinuities (bolus as instantaneous state jumps)
    # Sequence of (t_float, jump_vec) where jump_vec has shape (n,).
    state_jumps: Any = None
    # ODEINT
    odeint_kwargs: Optional[Dict[str, Any]] = None
    # Misc
    warn_dt_adjust: bool = False
    attach_units: bool = True

    def __post_init__(self) -> None:
        # method validation
        if self.method not in ("odeint", "zoh"):
            raise ValueError("method must be 'odeint' or 'zoh'")
        # zoh_policy validation
        if self.zoh_policy not in ("uniform", "hybrid", "exact_pwconst"):
            raise ValueError("zoh_policy must be 'uniform', 'hybrid', or 'exact_pwconst'")
        # Cross-field validation (structural; does not inspect units)
        if self.method != "zoh":
            # These fields are ignored for odeint; keep them allowed (no error).
            return
        if self.zoh_policy == "uniform":
            # dt is relevant; others are irrelevant but allowed.
            # If dt is provided, it should be "positive". We cannot validate quantities
            # without units conversion; leave it to solver. Still catch obvious floats.
            if isinstance(self.dt, (int, float)) and self.dt <= 0:
                raise ValueError("dt must be positive")
            return
        # hybrid / exact_pwconst
        if self.zoh_policy == "hybrid":
            # dt_base must be explicitly provided for hybrid to avoid ambiguous defaults.
            if self.dt_base is None:
                raise ValueError("dt_base must be provided for zoh_policy='hybrid'")
            if isinstance(self.dt_base, (int, float)) and self.dt_base <= 0:
                raise ValueError("dt_base must be positive")
            if isinstance(self.max_step, (int, float)) and self.max_step <= 0:
                raise ValueError("max_step must be positive")
        if self.zoh_policy == "exact_pwconst":
            # dt_base required only if max_step is provided (subdivision).
            if self.max_step is not None and self.dt_base is None:
                raise ValueError(
                    "dt_base must be provided when max_step is set for "
                    "zoh_policy='exact_pwconst'"
                )
            if isinstance(self.max_step, (int, float)) and self.max_step <= 0:
                raise ValueError("max_step must be positive")
            if isinstance(self.dt_base, (int, float)) and self.dt_base <= 0:
                raise ValueError("dt_base must be positive")


@dataclass(frozen=True)
class SimJob:
    """A single simulation job.

    Parameters
    ----------
    overrides
        Parameter overrides for this run.
    variant
        Which realization to simulate:
        - ``"extended"``: use the full matrices built by the model builder.
        - ``"core"``: use the core (non-extended) matrices stored in
          ``mats.meta['core']``.
    tag
        Optional label/identifier for traceability.
    """

    overrides: Mapping[str, Any] | None
    variant: Variant = "extended"
    tag: Optional[str] = None


@dataclass(frozen=True)
class SimResult:
    """Simulation output.

    Attributes
    ----------
    job
        The job specification that produced this result.
    t
        Output times (same object passed in SimSpec.t when possible).
    A
        State trajectory sampled at t.
    params
        Effective parameters used to build the matrices (for traceability).
        Present if return_params=True; otherwise None.
    mats
        Effective matrices used for the run when available and requested
        (return_mats=True); otherwise None.
    """

    job: SimJob
    t: Any
    A: Any
    params: Any = None
    mats: Any = None


class LRUCache:
    """Tiny LRU cache.

    The implementation is intentionally minimal to avoid external dependencies.
    Keys must be hashable.
    """

    def __init__(self, maxsize: int = 256) -> None:
        if maxsize <= 0:
            raise ValueError("maxsize must be positive")
        self.maxsize = int(maxsize)
        self._data: "OrderedDict[Any, Any]" = OrderedDict()

    def get(self, key: Any, default: Any =None) -> Any:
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

    def __len__(self) -> int:
        return len(self._data)


def _strip_units(x: Any) -> Any:
    """Best-effort unit stripping (pint-like Quantity)."""

    return getattr(x, "magnitude", x)


def _as_float_dt(dt: Any) -> float:
    """Convert dt (possibly a Quantity) to float magnitude."""

    return float(_strip_units(dt))


def _to_contig_float_ndarray(x: Any) -> np.ndarray:
    """Convert to contiguous float64 ndarray (units stripped)."""

    a = np.asarray(_strip_units(x), dtype=np.float64)
    return np.ascontiguousarray(a)


def _hash_array_stable(a: np.ndarray) -> str:
    """Stable content hash for ndarray (dtype+shape+bytes)."""

    a = np.ascontiguousarray(a)
    h = hashlib.blake2b(digest_size=16)
    h.update(str(a.dtype).encode("utf-8"))
    h.update(b"|")
    h.update(str(a.shape).encode("utf-8"))
    h.update(b"|")
    h.update(a.tobytes(order="C"))
    return h.hexdigest()


def _normalize_overrides(overrides: Mapping[str, Any] | None) -> Dict[str, Any]:
    """Return a concrete overrides dict, normalizing ``None`` to empty."""

    return {} if overrides is None else dict(overrides)


def _hash_overrides(overrides: Mapping[str, Any] | None) -> str:
    """Stable-ish hash for overrides (keys sorted, values via repr())."""

    overrides_dict = _normalize_overrides(overrides)
    h = hashlib.blake2b(digest_size=16)
    for k in sorted(overrides_dict.keys()):
        h.update(k.encode("utf-8"))
        h.update(b"=")
        # repr() allows an accurate value of each value independently of the format
        h.update(repr(overrides_dict[k]).encode("utf-8"))
        h.update(b";")
    return h.hexdigest()


    
def _prepare_segmented_state_jumps(
    *,
    t: Any,
    A0: Any,
    jumps: Sequence[tuple[Any, Any]] | None,
    t_unit: Any,
    canonical_A_unit: Any,
    A_out_unit: Any,
    n_state: int,
) -> tuple[np.ndarray, float, float, Any, list[tuple[float, np.ndarray]]]:
    """Normalize output grid and exact state jumps for segmented simulation.

    Returns
    -------
    ts_f
        Output grid in float magnitudes expressed in ``t_unit``.
    t0_f, tf_f
        Initial and final times of the output grid.
    A_out_unit_eff
        Effective state output unit resolved from ``A0`` / model canonical unit.
    sj
        Sorted list of exact jumps as ``(t_float, delta_state_float_array)`` in
        canonical state units. Jumps outside the output interval are discarded and
        coincident jumps are merged additively.
    """
    ts_f = _to_float_array_time(t, t_unit)
    ts_f = np.asarray(ts_f, dtype=float).reshape(-1)
    if ts_f.size == 0:
        raise ValueError("Simulation time grid is empty")

    t0_f = float(ts_f[0])
    tf_f = float(ts_f[-1])

    canonical_A_unit_eff, A_out_unit_eff = _resolve_A_units(
        A0,
        canonical_A_unit=canonical_A_unit,
        A_out_unit=A_out_unit,
    )

    if not jumps:
        return ts_f, t0_f, tf_f, A_out_unit_eff, []

    merged: "OrderedDict[float, np.ndarray]" = OrderedDict()
    for tj, dv in jumps:
        tj_f = float(_to_float_array_time_any(tj, t_unit)[0])
        if tj_f < t0_f - 1e-12 or tj_f > tf_f + 1e-12:
            continue
        dv_f = _state_to_float_array_in_unit(dv, canonical_A_unit_eff, name="state jump")
        dv_f = np.asarray(dv_f, dtype=float).reshape(-1)
        if dv_f.size != int(n_state):
            raise ValueError(
                f"state jump has length {dv_f.size}, expected n_state={int(n_state)}"
            )
        key = round(tj_f, 12)
        if key in merged:
            merged[key] = np.asarray(merged[key], dtype=float).reshape(-1) + dv_f
        else:
            merged[key] = dv_f

    sj = [(float(tj_f), np.asarray(dv, dtype=float).reshape(-1)) for tj_f, dv in merged.items()]
    sj.sort(key=lambda x: x[0])
    return ts_f, t0_f, tf_f, A_out_unit_eff, sj


def safe_update_params(params: Any, overrides: Mapping[str, Any] | None) -> Any:
    """Return a *new* effective parameter object from base params + overrides.

    This is stricter than `models_py.linmodels.update_params`, which may mutate
    mutable dataclasses or generic objects.

    Strategy
    --------
    - If params is a frozen dataclass: use `dataclasses.replace`.
    - If params is a non-frozen dataclass: deep-copy then set attributes.
    - Otherwise: deep-copy then set attributes.

    Raises
    ------
    AttributeError
        If any override key does not exist in the parameter object.
    """

    if params is None:
        raise ValueError("params cannot be None")

    overrides_dict = _normalize_overrides(overrides)
    if not overrides_dict:
        return copy.deepcopy(params)

    if is_dataclass(params):
        frozen = getattr(type(params), "__dataclass_params__", None)
        is_frozen = bool(getattr(frozen, "frozen", False))
        valid = {f.name for f in fields(params)}
        bad = set(overrides_dict) - valid
        if bad:
            raise AttributeError(f"Unknown parameter(s): {sorted(bad)}")
        if is_frozen:
            return replace(params, **overrides_dict)
        p = copy.deepcopy(params)
        for k, v in overrides_dict.items():
            setattr(p, k, v)
        return p

    # Non-dataclass: deep-copy and set
    p = copy.deepcopy(params)
    for k, v in overrides_dict.items():
        if not hasattr(p, k):
            raise AttributeError(f"Unknown parameter {k!r}")
        setattr(p, k, v)
    return p


class _ZOHCacheAdapter:
    """Adapter exposing a small stable cache interface for simulate_zoh.

    Expected interface:
      - get(K, B, dt_float) -> (Ad,Bd) or None
      - set(K, B, dt_float, (Ad,Bd))
    """

    def __init__(self, cache: LRUCache) -> None:
        self._cache = cache

    @staticmethod
    def _key(K: Any, B: Any, dt: float) -> Tuple[str, str, float]:
        K0 = _to_contig_float_ndarray(K)
        B0 = _to_contig_float_ndarray(B)
        return (_hash_array_stable(K0), _hash_array_stable(B0), float(dt))

    def get(self, K: Any, B: Any, dt: float) -> Optional[Tuple[np.ndarray, np.ndarray]]:
        return self._cache.get(self._key(K, B, dt))

    def set(self, K: Any, B: Any, dt: float, value: Tuple[np.ndarray, np.ndarray]) -> None:
        self._cache.set(self._key(K, B, dt), value)


def _worker_run_chunk(
    model: "LinModel",
    variant_default: "Variant",
    cache_zoh: bool,
    cache_mats: bool,
    max_cache: int,
    chunk: Sequence["SimJob"],
    spec: "SimSpec",
    return_params: bool,
    return_mats: bool,
    t_unit: Any,
) -> List["SimResult"]:
    # Manager local, serial: evita joblib dentro del worker y evita picklear locks.
    mgr = SimulationManager(
        model,
        variant_default=variant_default,
        cache_zoh=cache_zoh,
        cache_mats=cache_mats,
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
        )
        for job in chunk
    ]


class SimulationManager:
    """Orchestrate batch simulations for a LinModel.

    Parameters
    ----------
    model
        A LinModel instance (picklable). Its builder must be top-level if using
        multiprocessing/joblib.
    variant_default
        Default variant used when a job does not specify one.
    cache_zoh
        Enable an LRU cache for ZOH discretization (Ad,Bd) keyed by (K,B,dt).
        High impact for dense internal grids.
    cache_mats
        Enable an LRU cache for built matrices keyed by (variant, overrides hash).
        Only useful when many jobs repeat identical overrides.
    max_cache
        Maximum entries for each internal cache.
    n_workers, backend
        Parallel execution settings. With joblib, caches are per-process.
    verbose
        Passed to joblib.Parallel.
    """
    def __init__(
        self,
        model: "LinModel",
        *,
        variant_default: "Variant" = "extended",
        cache_zoh: bool = True,
        cache_mats: bool = False,
        max_cache: int = 256,
        n_workers: int = 1,
        backend: Literal["serial", "joblib"] = "serial",
        verbose: int = 0,
    ) -> None:
        self.model = model
        self.variant_default = variant_default
        self.cache_zoh = bool(cache_zoh)
        self.cache_mats = bool(cache_mats)
        self.max_cache = int(max_cache)

        self.n_workers = int(n_workers)
        self.backend = backend
        self.verbose = int(verbose)

        self._zoh_cache = LRUCache(self.max_cache) if self.cache_zoh else None
        self._mats_cache = LRUCache(self.max_cache) if self.cache_mats else None

        if self.backend not in ("serial", "joblib"):
            raise ValueError("backend must be 'serial' or 'joblib'")
            
        self._parallel = None


    def close(self) -> None:
        par = getattr(self, "_parallel", None)
        if par is None:
            return
        try:
            # joblib.Parallel soporta context manager
            par.__exit__(None, None, None)
        finally:
            self._parallel = None

    def _get_parallel(self):
        if self._parallel is None:
            from joblib import Parallel
            par = Parallel(n_jobs=self.n_workers, verbose=self.verbose)
            par.__enter__()          # <- imprescindible si luego llamas __exit__()
            self._parallel = par
        return self._parallel

    def _apply_spec_overrides(
        self,
        spec: "SimSpec",
        *,
        t_unit: Any = None,
        A_out_unit: Any = None,
    ) -> "SimSpec":
        """Return an execution-local SimSpec with optional unit overrides.

        The original ``spec`` instance is never mutated. If no overrides are
        requested, the original object is returned unchanged.
        """
        if (t_unit is None) and (A_out_unit is None):
            return spec

        return replace(
            spec,
            A_out_unit=(spec.A_out_unit if A_out_unit is None else A_out_unit),
        )

    
    def run(
        self,
        jobs: Sequence["SimJob"],
        spec: "SimSpec",
        *,
        chunk_size: Optional[int] = None,
        n_chunks: Optional[int] = None,
        return_params: bool = True,
        return_mats: bool = False,
        t_unit: Any = None,
        A_out_unit: Any = None,
    ) -> List["SimResult"]:
        """
        Run a batch of simulations.

        Parameters
        ----------
        jobs
            Sequence of simulation jobs.
        spec
            Common simulation specification.
        chunk_size
            If provided and backend="joblib", jobs are grouped into chunks of this
            size and parallelized at the chunk level. Each worker executes its chunk
            serially. This greatly reduces joblib overhead for many small jobs and
            improves cache locality within each process.
        n_chunks
            Alternative to ``chunk_size``. If provided, ``chunk_size`` is computed as
            ``ceil(len(jobs) / n_chunks)``. Useful when you want a fixed number of
            tasks submitted to joblib (e.g., 8 chunks on an 8-core machine).
        return_params
            If True, include effective parameters in each SimResult.
        return_mats
            If True, include the effective matrices used in each SimResult.
        t_unit
            Optional time unit override applied only to this batch. When provided,
            times are converted using this unit before numerical execution; otherwise
            the unit is inferred from ``spec.t`` and model metadata.
        A_out_unit
            Optional state output unit override applied only to this batch. When
            omitted, the default stored in ``spec.A_out_unit`` is used.

        Notes
        -----
        The ``spec`` object defines the default execution configuration. Keyword
        overrides passed to ``run`` apply only to the current batch and do not
        mutate the original ``spec`` instance.

        If both ``chunk_size`` and ``n_chunks`` are provided, a ValueError is raised.
        With joblib, caches are per-process.
        """
        spec_eff = self._apply_spec_overrides(
            spec,
            t_unit=t_unit,
            A_out_unit=A_out_unit,
        )

        if self.backend == "serial" or self.n_workers == 1:
            return [
                self._run_job(
                    job,
                    spec_eff,
                    return_params=return_params,
                    return_mats=return_mats,
                    t_unit=t_unit,
                )
                for job in jobs
            ]

        from joblib import delayed
        par = self._get_parallel()

        if chunk_size is not None and n_chunks is not None:
            raise ValueError("Provide at most one of chunk_size or n_chunks.")
        if n_chunks is not None:
            if n_chunks <= 0:
                raise ValueError("n_chunks must be positive.")
            chunk_size = int(ceil(len(jobs) / int(n_chunks))) if len(jobs) > 0 else 1

        if chunk_size is None:
            chunk_size = 1
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive.")

        chunks = self._chunk_jobs(jobs, int(chunk_size))

        model = self.model
        variant_default = self.variant_default
        cache_zoh = self.cache_zoh
        cache_mats = self.cache_mats
        max_cache = self.max_cache

        out_chunks = par(
            delayed(_worker_run_chunk)(
                model,
                variant_default,
                cache_zoh,
                cache_mats,
                max_cache,
                chunk,
                spec_eff,
                return_params,
                return_mats,
                t_unit,
            )
            for chunk in chunks
        )
        return [r for chunk in out_chunks for r in chunk]

    def run_one(

        self,
        overrides_or_spec: Mapping[str, Any] | SimSpec | None = None,
        spec: Optional["SimSpec"] = None,
        *,
        variant: Optional["Variant"] = None,
        tag: Optional[str] = None,
        return_params: bool = True,
        return_mats: bool = False,
        t_unit: Any = None,
        A_out_unit: Any = None,
    ) -> "SimResult":
        """Convenience wrapper for a single linear run.

        Supports all of the following calling conventions::

            run_one(spec, ...)
            run_one(overrides, spec, ...)
            run_one(spec=spec, ...)

        Parameters
        ----------
        t_unit
            Optional time unit override for this call only. When provided, it
            overrides the default unit inference from ``spec.t`` and model metadata.
        A_out_unit
            Optional state output unit override for this call only. When omitted,
            the value stored in ``spec.A_out_unit`` is used.

        Notes
        -----
        The ``spec`` object defines the default execution configuration. Keyword
        overrides passed to ``run_one`` apply only to the current call and do not
        mutate the original ``spec`` instance.
        """
        if spec is None and overrides_or_spec is None:
            raise TypeError(
                "run_one requires at least a SimSpec. "
                "Use run_one(spec, ...) or run_one(overrides, spec, ...)."
            )

        if spec is None:
            overrides: Mapping[str, Any] | None = None
            spec_eff = overrides_or_spec
        else:
            overrides = cast(Optional[Mapping[str, Any]], overrides_or_spec)
            spec_eff = spec

        if not isinstance(spec_eff, SimSpec):
            raise TypeError(
                "run_one expects either (spec, ...) or (overrides, spec, ...), "
                "or spec=... for the nominal case."
            )

        spec_eff = self._apply_spec_overrides(
            spec_eff,
            t_unit=t_unit,
            A_out_unit=A_out_unit,
        )

        job = SimJob(
            overrides=_normalize_overrides(overrides),
            variant=variant or self.variant_default,
            tag=tag,
        )
        return self._run_job(
            job,
            spec_eff,
            return_params=return_params,
            return_mats=return_mats,
            t_unit=t_unit,
        )

    def build_mats(
        self,
        overrides: Mapping[str, Any] | None = None,
        *,
        variant: Optional["Variant"] = None,
    ) -> Tuple[Any, "LinMatrices"]:
        """
        Build and return system matrices for a given set of parameter overrides.

        This method applies ``overrides`` to the model parameters (without mutation),
        builds the corresponding extended matrices via the model builder, and returns
        either the extended or core realization depending on ``variant``. When enabled,
        results are cached per (variant, overrides) to avoid repeated matrix builds.
        Parameters
        ----------
        overrides
            Parameter values overriding the model defaults for this run.
        variant
            Requested realization ("extended" or "core"). If None, uses the manager
            default.
        Returns
        -------
        (params_eff, mats)
            Effective parameters used for the build and the corresponding LinMatrices.
        Contract
        --------
        - ``mats.K, mats.B, mats.C, mats.D`` always correspond to the requested variant
          ("core" or "extended") and are the *only* matrices used for simulation.
        - ``mats.meta`` contains metadata for the current variant (e.g. ``Cs``,
          units, names).
        - ``mats.meta["core"]`` (in extended) and ``mats.meta["_extended"]`` (in core)
          are provided for reference and diagnostics only; they must not be used for
          simulation or numerical computations.
        """
        v = variant or self.variant_default
        overrides_dict = _normalize_overrides(overrides)

        # Compute hash once (used by mats cache)
        h = _hash_overrides(overrides_dict)
        key = (v, h)

        if self._mats_cache is not None:
            cached = self._mats_cache.get(key)
            if cached is not None:
                return cached

        params_eff = safe_update_params(self.model.params, overrides_dict)
        mats_ext = self.model.builder(params_eff)

        if v == "extended":
            mats = mats_ext
        elif v == "core":
            # Mirror LinSystem.core()/extended() behavior without instantiating
            # a LinSystem (keep the manager lightweight).
            meta_ext: Dict[str, Any] = dict(mats_ext.meta or {})
            core = meta_ext.get("core")
            if core is None:
                raise KeyError(
                    "Requested variant='core' but mats.meta['core'] is missing. "
                    "Ensure the model builder stores core matrices in meta['core']."
                )
            if "K" not in core or "B" not in core:
                raise KeyError("mats.meta['core'] must contain at least 'K' and 'B'.")

            Kc = core["K"]
            Bc = core["B"]
            nc = int(np.asarray(Kc).shape[0])

            # Start from extended metadata (so common entries like units are preserved)
            meta_core: Dict[str, Any] = dict(meta_ext)
            meta_core["variant"] = "core"

            # Prefer explicit core entries when provided.
            if core.get("Cs") is not None:
                meta_core["Cs"] = core["Cs"]
            else:
                # If extended Cs happens to match core dimensions, keep it.
                Cs_ext = meta_ext.get("Cs")
                if isinstance(Cs_ext, dict):
                    ok = True
                    for Cname, Cmat in Cs_ext.items():
                        try:
                            if np.asarray(Cmat).shape[1] != nc:
                                ok = False
                                break
                        except Exception:
                            ok = False
                            break
                    if ok:
                        meta_core["Cs"] = Cs_ext
                    else:
                        meta_core.pop("Cs", None)

            if core.get("state_names") is not None:
                meta_core["state_names"] = core["state_names"]
            if core.get("input_names") is not None:
                meta_core["input_names"] = core["input_names"]

            # Store a back-reference to the extended realization (as LinSystem.core()).
            meta_core.setdefault("_extended", {})
            if not meta_core.get("_extended"):
                meta_core["_extended"] = {
                    "K": mats_ext.K,
                    "B": mats_ext.B,
                    "Cs": meta_ext.get("Cs"),
                    "state_names": meta_ext.get("state_names"),
                    "input_names": meta_ext.get("input_names"),
                }

            mats = LinMatrices(
                K=Kc,
                B=Bc,
                C=core.get("C", None),
                D=core.get("D", None),
                meta=meta_core,
            )
        else:
            raise ValueError(f"Unknown variant: {v}")

        out = (params_eff, mats)
        if self._mats_cache is not None:
            self._mats_cache.set(key, out)
        return out

    # -----------------
    # Internal helpers
    # -----------------

    # For protocol contexts
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc, tb):
        self.close()
   
    def clear_cache(self) -> None:
        """Clear internal caches (ZOH discretization and/or matrices)."""
        if self._zoh_cache is not None:
            self._zoh_cache.clear()
        if self._mats_cache is not None:
            self._mats_cache.clear()
    
    @staticmethod
    def _chunk_jobs(jobs: Sequence["SimJob"], chunk_size: int) -> List[Sequence["SimJob"]]:
        """
        Split jobs into contiguous chunks of size <= chunk_size.

        Note that if len(jobs) is not divisible by chunk_size the last slice is truncated
        to the last value in list. Pyhon never gives errors by out of order.
        """
        return [jobs[i : i + chunk_size] for i in range(0, len(jobs), chunk_size)]

    def _run_chunk(
        self,
        chunk: Sequence["SimJob"],
        spec: "SimSpec",
        *,
        return_params: bool,
        return_mats: bool,
    ) -> List["SimResult"]:
        """Run a chunk of jobs serially."""
        return [
            self._run_job(
                job,
                spec,
                return_params=return_params,
                return_mats=return_mats,
            )
            for job in chunk
        ]

    
    def _run_job(
        self,
        job: "SimJob",
        spec: "SimSpec",
        *,
        return_params: bool,
        return_mats: bool,
        t_unit: Any = None,
    ) -> "SimResult":
        params_eff, mats = self.build_mats(job.overrides, variant=job.variant)

        spec_eff = spec

        effective_t_unit = _resolve_time_unit(
            spec_eff.t,
            canonical_t_unit=(mats.meta or {}).get("t_unit", None),
            t_unit=t_unit,
            quantity_name="time",
        )

        # Optional B override (e.g., augmented input channels).
        if getattr(spec_eff, "B_override", None) is not None:
            from dataclasses import replace as dc_replace

            B_eff = np.asarray(spec_eff.B_override, dtype=float)
            if B_eff.ndim == 1:
                B_eff = B_eff.reshape(-1, 1)
            if B_eff.shape[0] != mats.K.shape[0]:
                raise ValueError(
                    f"B_override has shape {B_eff.shape}, but expected (n, m) with n={mats.K.shape[0]}"
                )
            meta2 = dict(mats.meta or {})
            meta2["_B_override"] = True
            mats = dc_replace(mats, B=B_eff, meta=meta2)

        jumps = list(spec_eff.state_jumps or [])
        if jumps:
            t_out, A_out = self._simulate_with_state_jumps(
                mats,
                spec_eff,
                jumps=jumps,
                t_unit=effective_t_unit,
                A_out_unit=spec_eff.A_out_unit,
            )
            return SimResult(
                job=job,
                t=t_out,
                A=A_out,
                params=(params_eff if return_params else None),
                mats=(mats if return_mats else None),
            )

        if spec.method == "odeint":
            t_out, A_out = simulate_odeint(
                mats,
                t=spec_eff.t,
                A0=spec_eff.A0,
                u=spec_eff.u,
                t_unit=effective_t_unit,
                A_out_unit=spec_eff.A_out_unit,
                odeint_kwargs=spec_eff.odeint_kwargs,
            )

        elif spec_eff.method == "zoh":
            zoh_cache = _ZOHCacheAdapter(self._zoh_cache) if self._zoh_cache is not None else None
            if spec_eff.zoh_policy == "uniform":
                t_out, A_out = simulate_zoh(
                    mats,
                    t=spec_eff.t,
                    A0=spec_eff.A0,
                    u=spec_eff.u,
                    t_unit=effective_t_unit,
                    A_out_unit=spec_eff.A_out_unit,
                    dt=spec_eff.dt,
                    warn_dt_adjust=spec_eff.warn_dt_adjust,
                    zoh_cache=zoh_cache,
                )
            else:
                t_out, A_out = simulate_zoh_hybrid(
                    mats,
                    t=spec_eff.t,
                    A0=spec_eff.A0,
                    u=spec_eff.u,
                    t_unit=effective_t_unit,
                    A_out_unit=spec_eff.A_out_unit,
                    dt_base=spec_eff.dt_base,
                    max_step=spec_eff.max_step,
                    u_change_times=spec_eff.u_change_times,
                    policy=("exact_pwconst" if spec_eff.zoh_policy == "exact_pwconst" else "hybrid"),
                    warn_dt_adjust=spec_eff.warn_dt_adjust,
                    zoh_cache=zoh_cache,
                )
        else:
            raise ValueError(f"Unknown method: {spec_eff.method}")

        return SimResult(
            job=job,
            t=t_out,
            A=A_out,
            params=(params_eff if return_params else None),
            mats=(mats if return_mats else None),
        )

    def _simulate_with_state_jumps(
        self,
        mats: LinMatrices,
        spec: "SimSpec",
        *,
        jumps: list[tuple[float, Any]],
        t_unit: Any = None,
        A_out_unit: Any = None,
    ) -> tuple[Any, Any]:
        """Piecewise simulation with exact state jumps.

        Internal continuity is maintained in float canonical state units.
        Output at a jump time follows the post-jump convention.
        """
        from core.models_py.linmodels import (
            _to_float_array_time,
            _to_float_array_time_any,
            _is_qty,
            _resolve_A_units,
            _state_to_float_array_in_unit,
            _state_output_from_canonical,
            normalize_u,
            discretize_zoh,
        )

        import numpy as np

        t_unit = _resolve_time_unit(
            spec.t,
            canonical_t_unit=(mats.meta or {}).get("t_unit", None),
            t_unit=t_unit,
            quantity_name="time",
        )
        if t_unit is None:
            t_unit = 1.0

        n_state = int(mats.K.shape[0])
        ts_f, t0_f, tf_f, A_out_unit_eff, sj = _prepare_segmented_state_jumps(
            t=spec.t,
            A0=spec.A0,
            jumps=jumps,
            t_unit=t_unit,
            canonical_A_unit=(mats.meta or {}).get("A_unit", None),
            A_out_unit=(spec.A_out_unit if A_out_unit is None else A_out_unit),
            n_state=n_state,
        )
        canonical_A_unit = (mats.meta or {}).get("A_unit", None)
        canonical_A_unit, _ = _resolve_A_units(
            spec.A0,
            canonical_A_unit=canonical_A_unit,
            A_out_unit=A_out_unit_eff,
        )

        # Freeze the effective uniform-ZOH step across all segmented runs so that
        # adding state jumps does not alter the pre-jump trajectory merely because
        # a local segment ends at a non-reporting time.
        uniform_dt_eff = spec.dt
        if spec.method == "zoh" and spec.zoh_policy == "uniform" and uniform_dt_eff is None:
            if ts_f.size < 2:
                raise ValueError("t must contain at least two time points for uniform ZOH simulation.")
            uniform_dt_eff = float(np.min(np.diff(ts_f)))

        if not sj:
            if spec.method == "odeint":
                return simulate_odeint(
                    mats,
                    t=spec.t,
                    A0=spec.A0,
                    u=spec.u,
                    A_out_unit=A_out_unit_eff,
                    odeint_kwargs=spec.odeint_kwargs,
                )
            zoh_cache = _ZOHCacheAdapter(self._zoh_cache) if self._zoh_cache is not None else None
            if spec.zoh_policy == "uniform":
                return simulate_zoh(
                    mats,
                    t=spec.t,
                    A0=spec.A0,
                    u=spec.u,
                    A_out_unit=A_out_unit_eff,
                    dt=uniform_dt_eff,
                    warn_dt_adjust=spec.warn_dt_adjust,
                    zoh_cache=zoh_cache,
                )
            return simulate_zoh_hybrid(
                mats,
                t=spec.t,
                A0=spec.A0,
                u=spec.u,
                A_out_unit=A_out_unit_eff,
                dt_base=spec.dt_base,
                max_step=spec.max_step,
                u_change_times=spec.u_change_times,
                policy=("exact_pwconst" if spec.zoh_policy == "exact_pwconst" else "hybrid"),
                warn_dt_adjust=spec.warn_dt_adjust,
                zoh_cache=zoh_cache,
            )

        idx_by_time = {float(t): i for i, t in enumerate(ts_f)}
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

            if spec.method == "odeint":
                if abs(float(ts_seg_f[-1]) - float(t_end_f)) > 1e-12:
                    if _is_qty(spec.t):
                        mag = np.append(
                            np.asarray(t_seg.to(t_unit).magnitude, dtype=float),
                            float(t_end_f),
                        )
                        t_seg = mag * t_unit
                    else:
                        t_seg = np.append(np.asarray(t_seg, dtype=float), float(t_end_f))
                t_out_s, A_out_s = simulate_odeint(
                    mats,
                    t=t_seg,
                    A0=A0_seg_f,
                    u=spec.u,
                    A_out_unit=canonical_A_unit,
                    odeint_kwargs=spec.odeint_kwargs,
                )
                t_out_f = _to_float_array_time(t_out_s, t_unit)
                for i, tf_ in enumerate(t_out_f):
                    j = idx_by_time.get(float(tf_))
                    if j is not None:
                        A_store_f[j, :] = _state_to_float_array_in_unit(
                            A_out_s[i], canonical_A_unit, name="segment output"
                        )
                return _state_to_float_array_in_unit(A_out_s[-1], canonical_A_unit, name="segment output")

            zoh_cache = _ZOHCacheAdapter(self._zoh_cache) if self._zoh_cache is not None else None
            if spec.zoh_policy != "uniform":
                if abs(float(ts_seg_f[-1]) - float(t_end_f)) > 1e-12:
                    if _is_qty(spec.t):
                        mag = np.append(
                            np.asarray(t_seg.to(t_unit).magnitude, dtype=float),
                            float(t_end_f),
                        )
                        t_seg = mag * t_unit
                    else:
                        t_seg = np.append(np.asarray(t_seg, dtype=float), float(t_end_f))
                t_out_s, A_out_s = simulate_zoh_hybrid(
                    mats,
                    t=t_seg,
                    A0=A0_seg_f,
                    u=spec.u,
                    A_out_unit=canonical_A_unit,
                    dt_base=spec.dt_base,
                    max_step=spec.max_step,
                    u_change_times=spec.u_change_times,
                    policy=("exact_pwconst" if spec.zoh_policy == "exact_pwconst" else "hybrid"),
                    warn_dt_adjust=spec.warn_dt_adjust,
                    zoh_cache=zoh_cache,
                )
                t_out_f = _to_float_array_time(t_out_s, t_unit)
                for i, tf_ in enumerate(t_out_f):
                    j = idx_by_time.get(float(tf_))
                    if j is not None:
                        A_store_f[j, :] = _state_to_float_array_in_unit(
                            A_out_s[i], canonical_A_unit, name="segment output"
                        )
                return _state_to_float_array_in_unit(A_out_s[-1], canonical_A_unit, name="segment output")

            # Uniform-ZOH segmented execution must keep the same effective dt across
            # all segments. We therefore propagate directly on a fixed internal grid
            # instead of calling simulate_zoh() on t_seg, because simulate_zoh()
            # clips dt to min(diff(t_seg)).
            K, B = mats.K, mats.B
            n = int(K.shape[0])
            m = int(B.shape[1])
            A = np.asarray(A0_seg_f, dtype=float).reshape(-1).copy()
            if A.size != n:
                raise ValueError(f"A0 must have length n={n}")

            if ts_seg_f.size:
                j0 = idx_by_time.get(float(ts_seg_f[0]))
                if j0 is not None and abs(float(ts_seg_f[0]) - float(t_start_f)) <= 1e-12:
                    A_store_f[j0, :] = A

            local_idx = np.where(mask)[0]
            i_filled = 0 if (ts_seg_f.size and abs(float(ts_seg_f[0]) - float(t_start_f)) <= 1e-12) else -1

            u_fun = normalize_u(
                spec.u,
                m,
                u_unit=mats.meta.get("u_unit") if mats.meta else None,
                A_unit=canonical_A_unit,
                t_unit=t_unit,
            )

            def _cache_get(dt_local: float):
                if zoh_cache is None:
                    return None
                return zoh_cache.get(K, B, float(dt_local))

            def _cache_set(dt_local: float, Ad: np.ndarray, Bd: np.ndarray) -> None:
                if zoh_cache is not None:
                    zoh_cache.set(K, B, float(dt_local), (Ad, Bd))

            dt0 = _to_float_time(uniform_dt_eff, t_unit) if _is_qty(uniform_dt_eff) else float(uniform_dt_eff)
            cached = _cache_get(dt0)
            if cached is None:
                Ad0, Bd0 = discretize_zoh(K, B, dt0, t_unit=t_unit)
                _cache_set(dt0, Ad0, Bd0)
            else:
                Ad0, Bd0 = cached

            grid = np.arange(float(t_start_f), float(t_end_f), dt0, dtype=float)
            if grid.size == 0:
                grid = np.array([float(t_start_f)], dtype=float)
            if grid[-1] < float(t_end_f) - 1e-12:
                grid = np.append(grid, float(t_end_f))
            else:
                grid[-1] = float(t_end_f)

            t_curr = float(grid[0])
            for k in range(grid.size - 1):
                t_next = float(grid[k + 1])
                dt_k = float(t_next - t_curr)
                if abs(dt_k - dt0) <= 10 * np.finfo(float).eps * max(1.0, dt0):
                    Ad, Bd = Ad0, Bd0
                else:
                    cached_k = _cache_get(dt_k)
                    if cached_k is None:
                        Ad, Bd = discretize_zoh(K, B, dt_k, t_unit=None)
                        _cache_set(dt_k, Ad, Bd)
                    else:
                        Ad, Bd = cached_k
                u_k = np.asarray(u_fun(float(np.nextafter(t_curr, np.inf))), dtype=float).reshape(-1)
                A = Ad @ A + Bd @ u_k
                t_curr = t_next
                if ts_seg_f.size:
                    t_reach = float(np.nextafter(t_curr, np.inf))
                    j_reach = np.searchsorted(ts_seg_f, t_reach, side="right") - 1
                    if j_reach > i_filled:
                        for jloc in range(i_filled + 1, j_reach + 1):
                            A_store_f[local_idx[jloc], :] = A
                        i_filled = j_reach

            while ts_seg_f.size and (i_filled + 1) < ts_seg_f.size:
                i_filled += 1
                A_store_f[local_idx[i_filled], :] = A

            return A

        for tj_f, dv_arr_f in sj:
            if tj_f > cur_t_f + 1e-12:
                A_pre_f = _run_segment(cur_t_f, tj_f, A0_local_f)
            else:
                A_pre_f = A0_local_f

            A0_local_f = np.asarray(A_pre_f, dtype=float).reshape(-1) + dv_arr_f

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

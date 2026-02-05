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
PKMetrics. A similar manager can be implemented later for non-linear models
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
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union, Literal, TypeAlias

import copy
import hashlib

import numpy as np

from models_py.linmodels import (
    LinModel,
    LinMatrices,
    simulate_odeint,
    simulate_zoh,
    simulate_zoh_hybrid,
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
    u: UInput
    method: Method = "odeint"
    # ZOH common
    zoh_policy: ZOHPolicy = "uniform"
    dt: Any = None
    # ZOH hybrid policies
    dt_base: Any = None
    max_step: Any = None
    u_change_times: Any = None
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

    overrides: Dict[str, Any]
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
    """

    job: SimJob
    t: Any
    A: Any
    params: Any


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


def _hash_overrides(overrides: Dict[str, Any]) -> str:
    """Stable-ish hash for overrides (keys sorted, values via repr())."""

    h = hashlib.blake2b(digest_size=16)
    for k in sorted(overrides.keys()):
        h.update(k.encode("utf-8"))
        h.update(b"=")
		# repr() allows an accurate value of each "value" independently of the format
        h.update(repr(overrides[k]).encode("utf-8"))
        h.update(b";")
    return h.hexdigest()


def _get_parallel(self):
    if self._parallel is None:
        from joblib import Parallel
        self._parallel = Parallel(n_jobs=self.n_jobs, verbose=self.verbose)
    return self._parallel

    
def safe_update_params(params: Any, overrides: Dict[str, Any]) -> Any:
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

    if is_dataclass(params):
        frozen = getattr(type(params), "__dataclass_params__", None)
        is_frozen = bool(getattr(frozen, "frozen", False))
        valid = {f.name for f in fields(params)}
        bad = set(overrides) - valid
        if bad:
            raise AttributeError(f"Unknown parameter(s): {sorted(bad)}")
        if is_frozen:
            return replace(params, **overrides)
        p = copy.deepcopy(params)
        for k, v in overrides.items():
            setattr(p, k, v)
        return p

    # Non-dataclass: deep-copy and set
    p = copy.deepcopy(params)
    for k, v in overrides.items():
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
    n_jobs, backend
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
        n_jobs: int = 1,
        backend: Literal["serial", "joblib"] = "serial",
        verbose: int = 0,
    ) -> None:
        self.model = model
        self.variant_default = variant_default
        self.cache_zoh = bool(cache_zoh)
        self.cache_mats = bool(cache_mats)
        self.max_cache = int(max_cache)

        self.n_jobs = int(n_jobs)
        self.backend = backend
        self.verbose = int(verbose)

        self._zoh_cache = LRUCache(self.max_cache) if self.cache_zoh else None
        self._mats_cache = LRUCache(self.max_cache) if self.cache_mats else None

        if self.backend not in ("serial", "joblib"):
            raise ValueError("backend must be 'serial' or 'joblib'")
            
        self._parallel = None

    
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
    ) -> List["SimResult"]:
        """Run a chunk of jobs serially (used to amortize joblib overhead)."""
        return [self._run_job(job, spec, return_params=return_params) for job in chunk]

    
    def close(self) -> None:
        par = getattr(self, "_parallel", None)
        if par is None:
            return
        try:
            # joblib.Parallel soporta context manager
            par.__exit__(None, None, None)
        finally:
            self._parallel = None
            
    
    def run(
        self,
        jobs: Sequence["SimJob"],
        spec: "SimSpec",
        *,
        chunk_size: Optional[int] = None,
        n_chunks: Optional[int] = None,
        return_params: bool = True,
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
        Notes
        -----
        - If both ``chunk_size`` and ``n_chunks`` are provided, a ValueError is raised.
        - With joblib, caches are per-process.
        """
        if self.backend == "serial" or self.n_jobs == 1:
            return [self._run_job(job, spec, return_params=return_params) for job in jobs]
        else:
            par = self._get_parallel()
        from joblib import delayed

        if chunk_size is not None and n_chunks is not None:
                raise ValueError("Provide at most one of chunk_size or n_chunks.")
        if n_chunks is not None:
            if n_chunks <= 0:
                raise ValueError("n_chunks must be positive.")
            chunk_size = int(ceil(len(jobs) / int(n_chunks))) if len(jobs) > 0 else 1
        if chunk_size is None:
            # Legacy behavior: one joblib task per job.
            return par(n_jobs=self.n_jobs, verbose=self.verbose)(
                delayed(self._run_job)(job, spec, return_params=return_params) for job in jobs
            )
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive.")
            
        # Parallelize by chunks
        chunks = self._chunk_jobs(jobs, int(chunk_size))
        out_chunks = par(n_jobs=self.n_jobs, verbose=self.verbose)(
            delayed(self._run_chunk)(chunk, spec, return_params=return_params) for chunk in chunks
        )
        # Flatten preserving original order (chunk order preserves job order)
        return [r for chunk in out_chunks for r in chunk]
    
    def run_one(
        self,
        overrides: Dict[str, Any],
        spec: "SimSpec",
        *,
        variant: Optional["Variant"] = None,   # <-- FIX typing
        tag: Optional[str] = None,
        return_params: bool = True,
    ) -> "SimResult":
        """Convenience wrapper for a single run."""
        job = SimJob(overrides=overrides, variant=variant or self.variant_default, tag=tag)
        return self._run_job(job, spec, return_params=return_params)

    def build_mats(
        self,
        overrides: Dict[str, Any],
        *,
        variant: Optional["Variant"] = None,
    ) -> Tuple[Any, "LinMatrices"]:
        """Build matrices for given overrides.

        Returns
        -------
        (params_eff, mats_variant)
        """
        v = variant or self.variant_default

        # Compute hash once (used by mats cache)
        h = _hash_overrides(overrides)
        key = (v, h)

        if self._mats_cache is not None:
            cached = self._mats_cache.get(key)
            if cached is not None:
                return cached

        params_eff = safe_update_params(self.model.params, overrides)
        mats_ext = self.model.builder(params_eff)

        if v == "extended":
            mats = mats_ext
        elif v == "core":
            core = (mats_ext.meta or {}).get("core")
            if core is None:
                raise KeyError(
                    "Requested variant='core' but mats.meta['core'] is missing. "
                    "Ensure the model builder stores core matrices in meta['core']."
                )
            mats = LinMatrices(
                K=core["K"],
                B=core["B"],
                C=core.get("C", None),
                D=core.get("D", None),
                meta=dict(core.get("meta", {})),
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

    def _run_job(self, job: "SimJob", spec: "SimSpec", *, return_params: bool) -> "SimResult":
        params_eff, mats = self.build_mats(job.overrides, variant=job.variant)

        if spec.method == "odeint":
            t_out, A_out = simulate_odeint(
                mats,
                t=spec.t,
                A0=spec.A0,
                u=spec.u,
                odeint_kwargs=spec.odeint_kwargs,
            )

        elif spec.method == "zoh":
            zoh_cache = _ZOHCacheAdapter(self._zoh_cache) if self._zoh_cache is not None else None
            if spec.zoh_policy == "uniform":
                t_out, A_out = simulate_zoh(
                    mats,
                    t=spec.t,
                    A0=spec.A0,
                    u=spec.u,
                    dt=spec.dt,
                    warn_dt_adjust=spec.warn_dt_adjust,
                    zoh_cache=zoh_cache,
                )
            else:
                t_out, A_out = simulate_zoh_hybrid(
                    mats,
                    t=spec.t,
                    A0=spec.A0,
                    u=spec.u,
                    dt_base=spec.dt_base,
                    max_step=spec.max_step,
                    u_change_times=spec.u_change_times,
                    policy=("exact_pwconst" if spec.zoh_policy == "exact_pwconst" else "hybrid"),
                    warn_dt_adjust=spec.warn_dt_adjust,
                    zoh_cache=zoh_cache,
                )
        else:
            raise ValueError(f"Unknown method: {spec.method}")

        return SimResult(
            job=job,
            t=t_out,
            A=A_out,
            params=(params_eff if return_params else None),
        )

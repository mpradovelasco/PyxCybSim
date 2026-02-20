"""
pkmetrics.scenarios.runners
===========================

Dispatch + execution runner for nested sweep plans.

This module is the bridge between:

- :mod:`pkmetrics.scenarios.sweeps`  (case generation, i.e. :class:`~pkmetrics.scenarios.sweeps.Case`)
- :mod:`pkmetrics.scenarios.engines` (execution backends, i.e. SimulationManager variants)

It provides a small, explicit dispatch layer that:

1) Generates a list of :class:`~pkmetrics.scenarios.sweeps.Case` objects from a :class:`~pkmetrics.scenarios.sweeps.SweepPlan`
2) Selects the appropriate engine (LTI / Nonlinear / Split) depending on the model type
3) Adapts cases into engine jobs (SimJob/SimJobNL/...) and runs them
4) Returns results as a list of :class:`ResultCase` / :class:`FailedCase` preserving case metadata

The intent is to keep :mod:`pkmetrics.scenarios.sweeps` independent from model/engine specifics.

High-level usage
----------------
The two main entry points are:

- :func:`run_plan`: generate cases from a sweep plan and execute them
- :func:`run_cases`: execute an already generated list of cases

Example 1: run a sweep plan (LTI model)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
.. code-block:: python

    from pkmetrics.scenarios.sweeps import SweepPlan, SequenceNode
    from pkmetrics.scenarios.runners import RunnerSpec, run_plan

    # Example plan: sweep two scalar params
    plan = SweepPlan(
        node=SequenceNode(name="CL", values=[5.0, 10.0], key="CL"),
        children=(SweepPlan(node=SequenceNode(name="Vc", values=[20.0, 40.0], key="Vc")),),
    )

    runner = RunnerSpec(backend="joblib", n_workers=8, n_chunks=16, cache={"cache_zoh": True})
    outcomes = run_plan(model, plan, sim_spec, runner, seed=123)

    ok = [o for o in outcomes if o.__class__.__name__ == "ResultCase"]
    ko = [o for o in outcomes if o.__class__.__name__ == "FailedCase"]

Example 2: generate cases once, run them multiple times
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Useful when you want to:
- reuse the same sweep design across different simulation specs,
- evaluate several post-processing configurations,
- or compare backends without regenerating cases.

.. code-block:: python

    from pkmetrics.scenarios.sweeps import generate_cases
    from pkmetrics.scenarios.runners import run_cases, RunnerSpec

    cases = list(generate_cases(plan, seed=1))
    outcomes_serial = run_cases(model, cases, sim_spec, RunnerSpec(backend="serial"))
    outcomes_joblib = run_cases(model, cases, sim_spec, RunnerSpec(backend="joblib", n_workers=8))

Example 3: nonlinear runs with explicit units
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Nonlinear manager can accept unit hints; they are ignored by the linear manager.

.. code-block:: python

    outcomes = run_plan(
        nl_model,
        plan,
        sim_spec_nl,
        RunnerSpec(backend="joblib", n_workers=4),
        t_unit="hour",
        A_unit="mg",
    )

Failure behavior and debug strategy
-----------------------------------
- If :attr:`RunnerSpec.fail_fast` is True:
  - any exception inside the batch run is raised immediately.

- If :attr:`RunnerSpec.fail_fast` is False (default):
  - if a batch run fails, the runner falls back to a per-case serial loop
    to isolate failures and return :class:`FailedCase` objects for the bad cases.

This is often what you want for large sweeps: you still get partial results and a list
of failing cases.

RunnerSpec knobs and potential incompatibilities
------------------------------------------------
This module passes scheduling knobs to the manager method ``mgr.run(...)``. Exact
behavior depends on the selected manager, but the intended semantics are:

- ``backend="serial"``:
    - runs in-process (no joblib); typically ``n_workers``, ``n_chunks`` and ``chunk_size`` have no effect.
- ``backend="joblib"``:
    - uses joblib and can leverage ``n_workers``.
    - ``n_chunks`` / ``chunk_size`` request chunking (how jobs are grouped per worker).

Note: the runner *always* forwards ``n_workers`` to the manager constructor.
If a manager ignores it for the chosen backend, the value is harmless but effectively unused.

Split runner
------------
Split (Lin+NL operator splitting) is planned and this module is prepared to dispatch
to a ``SimulationManagerSplit`` if present. In Step 2, split execution is left as
"ready-but-not-covered".
"""

from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass, fields
from typing import Any, Dict, List, Literal, Mapping, Optional, Sequence, Tuple, Union, Set, TYPE_CHECKING

if TYPE_CHECKING:
    from .engines.simulation_manager import SimulationManager, SimJob
    from .engines.simulation_manager_nl import SimulationManagerNL, SimJobNL


from .sweeps import Case, SweepPlan, generate_cases

Backend = Literal["serial", "joblib"]


@dataclass(frozen=True)
class RunnerSpec:
    """
    Execution configuration for running sweep cases.

    Parameters
    ----------
    backend:
        Execution backend requested from the engine. Typical values:
        - "serial": run in-process.
        - "joblib": run using joblib parallel backend (if the manager supports it).

    n_workers:
        Requested number of worker processes/threads (depending on manager implementation).
        Typically meaningful only if ``backend="joblib"``.

    n_chunks, chunk_size:
        Chunking controls for batch runs. Provide at most one.
        - ``n_chunks`` requests splitting jobs into that many chunks.
        - ``chunk_size`` requests chunks of a given size.
        Actual semantics depend on the manager.

    cache:
        Optional engine tuning knobs passed to the SimulationManager constructor.
        Common knobs (depending on manager implementation) include:
        ``cache_zoh``, ``cache_mats``, ``max_cache``, ``verbose``.

    fail_fast:
        If True, batch-level exceptions are raised immediately.
        If False (default), batch-level failures trigger a fallback serial per-case execution
        that returns :class:`FailedCase` for failing cases while preserving successful ones.

    Notes on incompatibilities / no-ops
    -----------------------------------
    - For many managers, ``backend="serial"`` implies that ``n_workers``, ``n_chunks``, ``chunk_size``
      are effectively ignored (no parallelism, no chunk scheduling).
    - If both ``n_chunks`` and ``chunk_size`` are provided, this class raises ValueError.
    """

    backend: Backend = "serial"
    n_workers: int = 1
    n_chunks: Optional[int] = None
    chunk_size: Optional[int] = None

    # Optional engine tuning knobs (passed as kwargs where applicable).
    # Example: {"cache_zoh": True, "cache_mats": False, "max_cache": 64}
    cache: Dict[str, Any] = field(default_factory=dict)

    # If True, any batch-level exception re-raises.
    # If False, the runner falls back to serial per-job execution to isolate failures.
    fail_fast: bool = False

    def __post_init__(self) -> None:
        if self.n_workers <= 0:
            raise ValueError("n_workers must be positive")
        if self.n_chunks is not None and self.n_chunks <= 0:
            raise ValueError("n_chunks must be positive")
        if self.chunk_size is not None and self.chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if self.n_chunks is not None and self.chunk_size is not None:
            raise ValueError("Provide at most one of n_chunks or chunk_size")


@dataclass(frozen=True)
class ResultCase:
    """
    Successful execution outcome for a single :class:`~pkmetrics.scenarios.sweeps.Case`.

    Attributes
    ----------
    case:
        Original case (overrides + meta).
    result:
        Engine-specific result object (whatever the manager returns).
    """

    case: Case
    result: Any


@dataclass(frozen=True)
class FailedCase:
    """
    Failed execution outcome for a single :class:`~pkmetrics.scenarios.sweeps.Case`.

    The runner stores a minimal error summary; detailed tracebacks are not included by design
    to keep results picklable/serializable and lightweight.

    Attributes
    ----------
    case:
        Original case.
    error_type:
        Exception class name.
    error_msg:
        Stringified exception message.
    """

    case: Case
    error_type: str
    error_msg: str


RunOutcome = Union[ResultCase, FailedCase]


def run_plan(
    model: Any,
    plan: SweepPlan,
    sim_spec: Any,
    runner_spec: RunnerSpec,
    *,
    base_overrides: Optional[Mapping[str, Any]] = None,
    base_meta: Optional[Mapping[str, Any]] = None,
    seed: int = 0,
    return_params: bool = True,
    # Only used by NL manager; ignored by linear manager.
    t_unit: Any = None,
    A_unit: Any = None,
) -> List[RunOutcome]:
    """
    Generate cases from a sweep plan and execute them.

    Parameters
    ----------
    model:
        A model instance. Dispatch is based on the runtime type:
        - LinModel -> SimulationManager
        - NonLinModel -> SimulationManagerNL
        - Split model -> SimulationManagerSplit (if available; planned)

    plan:
        Sweep plan (tree) that defines how to generate cases.

    sim_spec:
        Engine-specific simulation specification forwarded to the manager.

    runner_spec:
        Runner configuration (backend/workers/chunking/cache/failure handling).

    base_overrides, base_meta:
        Optional base dictionaries merged into every generated Case.

    seed:
        Seed used by :func:`pkmetrics.scenarios.sweeps.generate_cases`. This controls
        stochastic samplers inside the plan.

    return_params:
        Forwarded to managers; used to request returning parameters in the result payload.

    t_unit, A_unit:
        Forwarded only to nonlinear manager (ignored by linear manager). Useful when the NL manager
        expects/accepts explicit unit hints.

    Returns
    -------
    list[RunOutcome]
        One outcome per generated case, preserving order.
    """

    cases = list(
        generate_cases(
            plan,
            base_overrides=base_overrides,
            base_meta=base_meta,
            seed=seed,
        )
    )
    return run_cases(
        model,
        cases,
        sim_spec,
        runner_spec,
        return_params=return_params,
        t_unit=t_unit,
        A_unit=A_unit,
    )


def run_cases(
    model: Any,
    cases: Sequence[Case],
    sim_spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool = True,
    t_unit: Any = None,
    A_unit: Any = None,
) -> List[RunOutcome]:
    """
    Execute a pre-generated list of cases.

    This is the lowest-level public API: you control the cases explicitly and the runner
    only performs:
      (i) manager selection (dispatch),
      (ii) job adaptation,
      (iii) batch execution with fallback behavior.

    Notes
    -----
    - The manager is closed at the end if it exposes a callable ``close()`` method.
    - The returned list order matches the input case order.
    """

    engine_kind, mgr = _make_manager(model, runner_spec)
    try:
        if engine_kind == "lin":
            return _run_linear(mgr, cases, sim_spec, runner_spec, return_params=return_params)
        if engine_kind == "nl":
            return _run_nl(
                mgr,
                cases,
                sim_spec,
                runner_spec,
                return_params=return_params,
                t_unit=t_unit,
                A_unit=A_unit,
            )
        if engine_kind == "split":
            return _run_split(mgr, cases, sim_spec, runner_spec, return_params=return_params)
        raise RuntimeError(f"Unsupported engine kind: {engine_kind}")
    finally:
        close = getattr(mgr, "close", None)
        if callable(close):
            close()


def _make_manager(model: Any, runner_spec: RunnerSpec) -> Tuple[str, Any]:
    """
    Select and instantiate the appropriate SimulationManager for the model.

    Returns
    -------
    (engine_kind, manager)
        engine_kind ∈ {"lin","nl","split"}.

    Notes
    -----
    This function uses local imports to keep import-time cost low and to avoid importing
    optional dependencies unless needed.
    """

    # Local imports to keep module import cost low.
    try:
        from pkmetrics.models_py.linmodels import LinModel
    except Exception:  # pragma: no cover
        LinModel = None  # type: ignore

    try:
        from pkmetrics.models_py.nolinmodels import NonLinModel
    except Exception:  # pragma: no cover
        NonLinModel = None  # type: ignore

    SplitModelType = None
    try:  # pragma: no cover
        from pkmetrics.models_py.splitmodels import HybridLinNLModel  # type: ignore

        SplitModelType = HybridLinNLModel
    except Exception:
        SplitModelType = None

    if LinModel is not None and isinstance(model, LinModel):
        from .engines.simulation_manager import SimulationManager

        mgr = SimulationManager(
            model,
            backend=runner_spec.backend,
            n_workers=runner_spec.n_workers,
            **dict(runner_spec.cache),
        )
        return "lin", mgr

    if NonLinModel is not None and isinstance(model, NonLinModel):
        from .engines.simulation_manager_nl import SimulationManagerNL

        mgr = SimulationManagerNL(
            model,
            backend=runner_spec.backend,
            n_workers=runner_spec.n_workers,
            **dict(runner_spec.cache),
        )
        return "nl", mgr

    if SplitModelType is not None and isinstance(model, SplitModelType):  # pragma: no cover
        try:
            from .engines.simulation_manager_split import SimulationManagerSplit  # type: ignore
        except Exception as e:
            raise ImportError(
                "Split model detected but SimulationManagerSplit is not available. "
                "Implement step 3 (split engine) or fix imports."
            ) from e

        mgr = SimulationManagerSplit(
            model,
            backend=runner_spec.backend,
            n_workers=runner_spec.n_workers,
            **dict(runner_spec.cache),
        )
        return "split", mgr

    raise TypeError(
        "Unsupported model type for runner. Expected LinModel, NonLinModel, "
        "or a split model (future)."
    )

def _param_field_names(model: Any) -> Set[str]:
    """
    Return the set of valid parameter names for model.params.
    Supports dataclasses and simple objects with __dict__.
    """
    params = getattr(model, "params", None)
    if params is None:
        return set()
    if is_dataclass(params):
        return {f.name for f in fields(params)}
    d = getattr(params, "__dict__", None)
    if isinstance(d, dict):
        return set(d.keys())
    return set()

def _split_overrides(model: Any, overrides: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Split overrides into (param_overrides, extra_overrides).
    Extra overrides are preserved in Case but are NOT applied to the model.
    """
    allowed = _param_field_names(model)
    if not allowed:
        # Conservative: if we cannot infer params, pass everything through.
        return dict(overrides), {}
    param_overrides = {k: v for k, v in overrides.items() if k in allowed}
    extra = {k: v for k, v in overrides.items() if k not in allowed}
    return param_overrides, extra

def _case_tag(case: Case) -> Optional[str]:
    """Extract a stable string tag from Case metadata (if available)."""
    cid = case.meta.get("case_id", None)
    return str(cid) if cid is not None else None


def _run_linear(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool,
) -> List[RunOutcome]:
    """
    Run a batch of linear cases using SimulationManager (LTI).

    Behavior
    --------
    - Builds a list of SimJob (one per case).
    - Calls ``mgr.run`` with chunking parameters.
    - If the batch fails and ``fail_fast=False``, falls back to ``mgr.run_one`` per case.
    """
    from .engines.simulation_manager import SimJob

    jobs = []
    for c in cases:
        param_overrides, _extra = _split_overrides(mgr.model, dict(c.overrides))  # see note below
        jobs.append(SimJob(overrides=param_overrides, variant=mgr.variant_default, tag=_case_tag(c)))

    try:
        results = mgr.run(
            jobs,
            spec,
            n_chunks=runner_spec.n_chunks,
            chunk_size=runner_spec.chunk_size,
            return_params=return_params,
        )
        return [ResultCase(case=cases[i], result=results[i]) for i in range(len(cases))]
    except Exception as e:
        if runner_spec.fail_fast:
            raise
        return _fallback_serial_linear(mgr, cases, spec, return_params=return_params)


def _fallback_serial_linear(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    *,
    return_params: bool,
) -> List[RunOutcome]:
    """
    Serial per-case fallback for linear runs.

    Intended to isolate failures when a batch run fails (e.g. one case has invalid parameters).
    """
    out: List[RunOutcome] = []
    for c in cases:
        try:
            r = mgr.run_one(_split_overrides(mgr.model, dict(c.overrides))[0], spec, 
                tag=_case_tag(c), return_params=return_params
                )
            out.append(ResultCase(case=c, result=r))
        except Exception as ee:
            out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee)))
    return out


def _run_nl(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool,
    t_unit: Any,
    A_unit: Any,
) -> List[RunOutcome]:
    """
    Run a batch of nonlinear cases using SimulationManagerNL.

    Notes
    -----
    - ``t_unit`` and ``A_unit`` are forwarded to the NL manager (they may be ignored depending on implementation).
    - Same failure strategy as linear: fallback to serial per-case unless ``fail_fast=True``.
    """
    from .engines.simulation_manager_nl import SimJobNL

    jobs = [SimJobNL(overrides=_split_overrides(mgr.model, dict(c.overrides))[0], tag=_case_tag(c)) for c in cases]
    try:
        results = mgr.run(
            jobs,
            spec,
            n_chunks=runner_spec.n_chunks,
            chunk_size=runner_spec.chunk_size,
            return_params=return_params,
            t_unit=t_unit,
            A_unit=A_unit,
        )
        return [ResultCase(case=cases[i], result=results[i]) for i in range(len(cases))]
    except Exception as e:
        if runner_spec.fail_fast:
            raise
        return _fallback_serial_nl(mgr, cases, spec, return_params=return_params, t_unit=t_unit, A_unit=A_unit)


def _fallback_serial_nl(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    *,
    return_params: bool,
    t_unit: Any,
    A_unit: Any,
) -> List[RunOutcome]:
    """Serial per-case fallback for nonlinear runs."""
    out: List[RunOutcome] = []
    for c in cases:
        try:
            r = mgr.run_one(
                _split_overrides(mgr.model, dict(c.overrides))[0],
                spec,
                tag=_case_tag(c),
                return_params=return_params,
                t_unit=t_unit,
                A_unit=A_unit,
            )
            out.append(ResultCase(case=c, result=r))
        except Exception as ee:
            out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee)))
    return out


def _run_split(
    mgr: Any,
    cases: Sequence[Case],
    spec: Any,
    runner_spec: RunnerSpec,
    *,
    return_params: bool,
) -> List[RunOutcome]:  # pragma: no cover
    """
    Run a batch of split cases.

    This runner branch is provided to keep the dispatch layer stable while step 3
    (split engine) is implemented.

    Expected manager API (planned)
    ------------------------------
    - mgr.run(jobs, spec, n_chunks=..., chunk_size=..., return_params=...)
    - mgr.run_one(overrides, spec, return_params=...)
    """
    # Implemented in step 3 (SimulationManagerSplit). We keep the runner ready.
    jobs = [dict(c.overrides) for c in cases]
    try:
        results = mgr.run(
            jobs,
            spec,
            n_chunks=runner_spec.n_chunks,
            chunk_size=runner_spec.chunk_size,
            return_params=return_params,
        )
        return [ResultCase(case=cases[i], result=results[i]) for i in range(len(cases))]
    except Exception:
        if runner_spec.fail_fast:
            raise
        out: List[RunOutcome] = []
        for c in cases:
            try:
                r = mgr.run_one(dict(c.overrides), spec, return_params=return_params)
                out.append(ResultCase(case=c, result=r))
            except Exception as ee:
                out.append(FailedCase(case=c, error_type=type(ee).__name__, error_msg=str(ee)))
        return out

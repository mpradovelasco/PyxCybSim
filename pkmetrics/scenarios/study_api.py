"""
pkmetrics.scenarios.study_api
=============================

High-level declarative API for hierarchical studies.

Design goals
------------
- Provide a user-facing, declarative layer over the existing sweep engine.
- Preserve full compatibility with the expert API:
    - SweepPlan / generate_cases
    - SequenceNode / GridNode / MonteCarloNode
    - case preprocessors
    - run_plan / run_cases with grouped execution
- Keep the implementation small and explicit: this module *compiles* a study
  description into the existing low-level primitives; it does not replace them.

Typical usage
-------------
    study = StudyPlan(
        levels=(
            cohort(
                "base",
                meta={"species": "human"},
                children=(
                    subjects(
                        n=100,
                        sampler=sample_subject,
                        seed=123,
                        children=(
                            arms(
                                ArmSpec(
                                    name="q24_bolus",
                                    regimen=RegimenSpec(events=(... ,)),
                                ),
                                ArmSpec(
                                    name="q12_inf",
                                    regimen=RegimenSpec(events=(... ,)),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
        execution=ExecutionPolicy(group_by="regimen", compile_inputs_from="dose_events"),
    )

    outcomes = run_study(model, study, sim_spec, runner_spec)

Notes
-----
- The declarative API is intentionally conservative.
- Expert users can still embed custom low-level nodes via `expert(...)`.
- Regimens are compiled to the current metadata convention used by
  `preprocess_cases_inherit_dose_events`.
- Compilation helpers live in study_compile.py to keep this module focused on the public declarative interface.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import (
    Any,
    Callable,
    Dict,
    Hashable,
    Iterable,
    List,
    Literal,
    Mapping,
    Optional,
    Sequence,
    Tuple,
)

import numpy as np

from .preprocess import preprocess_cases_inherit_dose_events
from .runners import (
    RunOutcome,
    RunnerSpec,
    run_plan,
)
from .sweeps import (
    GridNode,
    MonteCarloNode,
    SequenceNode,
    SweepNode,
    SweepPlan,
    nest,
)
from .grouping import (
    GroupKeyFn,
    GroupSpecBuilder,
    GroupingPolicy,
    grouping_by_regimen,
    no_grouping,
)
from .study_compile import (
    GridPayload,
    MonteCarloPayload,
    SequencePayload,
    StaticPayload,
    build_case_preprocessor,
    compile_study_to_sweep_plan,
)
# ---------------------------------------------------------------------
# Public declarative dataclasses
# ---------------------------------------------------------------------

GroupByMode = Literal["none", "auto", "dose_events", "therapy", "regimen"]
CompileInputsMode = Literal["none", "auto", "dose_events"]
LevelKind = Literal["cohort", "grid", "sequence", "mc", "arms", "expert"]


@dataclass(frozen=True)
class RegimenSpec:
    """
    High-level regimen descriptor compiled to current dose-event metadata keys.

    Parameters
    ----------
    events:
        Tuple/list of dose-like events.
    input_options:
        Optional InputOptions-compatible payload.
    policy:
        Therapy-level inheritance policy ("extend" or "replace").
        Only meaningful when compiled at therapy level.
    scale:
        Optional multiplicative scale applied through the current metadata
        convention. Only meaningful for subject/therapy levels.
    scale_by_tag:
        Optional per-tag scaling.
    label:
        Optional human-readable label stored in metadata.
    """

    events: Tuple[Any, ...] = ()
    input_options: Any = None
    policy: Literal["extend", "replace"] = "extend"
    scale: float = 1.0
    scale_by_tag: Mapping[str, float] = field(default_factory=dict)
    label: Optional[str] = None


@dataclass(frozen=True)
class ArmSpec:
    """
    Therapy/arm specification.

    Parameters
    ----------
    name:
        Arm name.
    overrides:
        Per-arm parameter overrides.
    meta:
        Additional metadata.
    regimen:
        Optional regimen attached at therapy level.
    children:
        Nested declarative levels below this arm.
    """

    name: str
    overrides: Mapping[str, Any] = field(default_factory=dict)
    meta: Mapping[str, Any] = field(default_factory=dict)
    regimen: Optional[RegimenSpec] = None
    children: Tuple["LevelSpec", ...] = ()


@dataclass(frozen=True)
class ExecutionPolicy:
    """
    Declarative execution policy.

    Parameters
    ----------
    group_by:
        Grouping mode used to preserve execution efficiency when simulation
        specification varies with therapy/regimen.
    compile_inputs_from:
        Source used to derive simulation inputs. For now, only "dose_events"
        is supported in the declarative path.
    preserve_parallelism:
        Informative flag for future extension. The current grouped runner already
        preserves batch execution semantics.
    group_key, group_spec_builder:
        Optional expert overrides. If both are provided, they take precedence.
    """

    group_by: GroupByMode = "auto"
    compile_inputs_from: CompileInputsMode = "auto"
    preserve_parallelism: bool = True
    group_key: Optional[GroupKeyFn] = None
    group_spec_builder: Optional[GroupSpecBuilder] = None


@dataclass(frozen=True)
class LevelSpec:
    """
    Declarative study level.

    Parameters
    ----------
    name:
        Level name.
    kind:
        One of: "cohort", "grid", "sequence", "mc", "arms", "expert".
    payload:
        Kind-specific payload.
    children:
        Nested levels.
    """

    name: str
    kind: LevelKind
    payload: Any
    children: Tuple["LevelSpec", ...] = ()


@dataclass(frozen=True)
class StudyPlan:
    """
    Top-level declarative study definition.

    Notes
    -----
    `levels` is interpreted hierarchically with a unique single root  and nested 
    children.
    """

    levels: Tuple[LevelSpec, ...]
    execution: Optional[ExecutionPolicy] = None


# ---------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------


def cohort(
    name: str,
    *,
    overrides: Optional[Mapping[str, Any]] = None,
    meta: Optional[Mapping[str, Any]] = None,
    regimen: Optional[RegimenSpec] = None,
    children: Sequence[LevelSpec] = (),
) -> LevelSpec:
    return LevelSpec(
        name=name,
        kind="cohort",
        payload=StaticPayload(
            overrides=dict(overrides or {}),
            meta=dict(meta or {}),
            regimen=regimen,
        ),
        children=tuple(children),
    )


def grid(
    name: str,
    values: Mapping[str, Sequence[Any]],
    *,
    children: Sequence[LevelSpec] = (),
) -> LevelSpec:
    return LevelSpec(
        name=name,
        kind="grid",
        payload=GridPayload(values=dict(values)),
        children=tuple(children),
    )


def sequence(
    name: str,
    values: Sequence[Any],
    *,
    key: Optional[str] = None,
    map_value: Optional[Callable[[Any, Mapping[str, Any]], Tuple[Dict[str, Any], Dict[str, Any]]]] = None,
    children: Sequence[LevelSpec] = (),
) -> LevelSpec:
    return LevelSpec(
        name=name,
        kind="sequence",
        payload=SequencePayload(values=tuple(values), key=key, map_value=map_value),
        children=tuple(children),
    )


def subjects(
    n: int,
    *,
    sampler: Callable[[np.random.Generator, Mapping[str, Any], int], Any],
    seed: Optional[int] = None,
    subject_id_key: str = "subject_id",
    subject_id_in_overrides: bool = False,
    meta_seed_key: str = "mc_seed",
    allow_empty_draw: bool = False,
    name: str = "subjects",
    children: Sequence[LevelSpec] = (),
) -> LevelSpec:
    return LevelSpec(
        name=name,
        kind="mc",
        payload=MonteCarloPayload(
            n=int(n),
            sampler=sampler,
            seed=seed,
            subject_id_key=subject_id_key,
            subject_id_in_overrides=subject_id_in_overrides,
            meta_seed_key=meta_seed_key,
            allow_empty_draw=allow_empty_draw,
        ),
        children=tuple(children),
    )


def arms(*items: ArmSpec, name: str = "arms") -> LevelSpec:
    return LevelSpec(
        name=name,
        kind="arms",
        payload=tuple(items),
        children=(),
    )


def expert(
    node: SweepNode,
    *,
    children: Sequence[LevelSpec] = (),
    name: Optional[str] = None,
) -> LevelSpec:
    node_name = str(name or getattr(node, "name", "expert"))
    return LevelSpec(
        name=node_name,
        kind="expert",
        payload=node,
        children=tuple(children),
    )


# ---------------------------------------------------------------------
# Preprocessing / grouping policy compilation
# ---------------------------------------------------------------------


def resolve_grouping_policy(
    execution: Optional[ExecutionPolicy],
) -> Optional[GroupingPolicy]:
    """
    Resolve a declarative execution policy into a public GroupingPolicy.

    Rules
    -----
    - If execution is None: no explicit grouping.
    - If expert hooks are provided, wrap them as a GroupingPolicy.
    - group_by="none" -> no explicit grouping.
    - group_by in {"auto", "dose_events", "therapy", "regimen"} with
      compile_inputs_from in {"auto", "dose_events"} -> defer to runner
      auto-grouping.
    """
    if execution is None:
        return no_grouping()

    if (execution.group_key is None) ^ (execution.group_spec_builder is None):
        raise ValueError(
            "Provide both execution.group_key and execution.group_spec_builder, or neither."
        )

    if execution.group_key is not None and execution.group_spec_builder is not None:
        return GroupingPolicy(
            name="expert",
            group_key=execution.group_key,
            group_spec_builder=execution.group_spec_builder,
            requires_preprocessed_regimen=False,
        )

    if execution.group_by == "none":
        return no_grouping()

    if execution.compile_inputs_from not in ("auto", "dose_events"):
        return no_grouping()

    if execution.group_by in ("auto", "dose_events", "therapy", "regimen"):
        return no_grouping()

    raise ValueError(f"Unsupported execution.group_by={execution.group_by!r}")


def resolve_runner_auto_grouping(
    execution: Optional[ExecutionPolicy],
) -> Optional[bool]:
    """
    Resolve whether the Study API should enable the runner's automatic
    dose-event grouping path.

    Returns
    -------
    None
        Preserve the runner's legacy autodetection behavior.
    True
        Enable runner auto-grouping by compiled regimen contributions.
    False
        Disable runner auto-grouping.
    """
    if execution is None:
        return None

    if execution.group_key is not None or execution.group_spec_builder is not None:
        return False

    if execution.compile_inputs_from not in ('auto', 'dose_events'):
        return False

    if execution.group_by == 'none':
        return False

    if execution.group_by in ('auto', 'dose_events', 'therapy', 'regimen'):
        return True

    raise ValueError(f'Unsupported execution.group_by={execution.group_by!r}')


# ---------------------------------------------------------------------
# Public runner facade
# ---------------------------------------------------------------------


def run_study(
    model: Any,
    study: StudyPlan,
    sim_spec: Any,
    runner_spec: RunnerSpec,
    *,
    base_overrides: Optional[Mapping[str, Any]] = None,
    base_meta: Optional[Mapping[str, Any]] = None,
    seed: int = 0,
    return_params: bool = True,
    t_unit: Any = None,
    A_out_unit: Any = None,
    A_unit: Any = None,
) -> List[RunOutcome]:
    """
    Compile a declarative StudyPlan and execute it through the existing runner.

    Notes
    -----
    This function is a thin facade over:
        compile_study_to_sweep_plan
        build_case_preprocessor
        resolve_grouping_policy
        run_plan
    """
    if A_out_unit is not None and A_unit is not None:
        raise ValueError("Use only one of A_out_unit or deprecated A_unit")
    if A_out_unit is None:
        A_out_unit = A_unit

    plan = compile_study_to_sweep_plan(study)
    case_preprocessor = build_case_preprocessor(study)
    grouping = resolve_grouping_policy(study.execution)
    auto_group_by_events = resolve_runner_auto_grouping(study.execution)
    group_key = None if grouping is None else grouping.group_key
    group_spec_builder = None if grouping is None else grouping.group_spec_builder

    return run_plan(
        model,
        plan,
        sim_spec,
        runner_spec,
        base_overrides=base_overrides,
        base_meta=base_meta,
        seed=seed,
        case_preprocessor=case_preprocessor,
        return_params=return_params,
        t_unit=t_unit,
        A_out_unit=A_out_unit,
        group_key=group_key,
        group_spec_builder=group_spec_builder,
        auto_group_by_events=auto_group_by_events,
    )


__all__ = [
    "ArmSpec",
    "CompileInputsMode",
    "ExecutionPolicy",
    "GroupByMode",
    "LevelKind",
    "LevelSpec",
    "RegimenSpec",
    "StudyPlan",
    "arms",
    "cohort",
    "compile_study_to_sweep_plan",
    "build_case_preprocessor",
    "resolve_grouping_policy",
    "resolve_runner_auto_grouping",
    "expert",
    "grid",
    "run_study",
    "sequence",
    "subjects",
]
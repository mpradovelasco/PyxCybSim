"""
core.scenarios.study_compile
================================

Compilation helpers for the high-level declarative Study API.

This module contains the internal machinery that translates `StudyPlan` /
`LevelSpec` structures into the existing low-level sweep engine:
- SweepPlan
- SequenceNode / GridNode / MonteCarloNode
- case preprocessing hooks

Design goals
------------
- Keep `study_api.py` focused on the public declarative interface.
- Preserve exact compatibility with the existing sweep and runner backend.
- Make the declarative layer compile-time explicit, small, and testable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, Literal, Mapping, Optional, Sequence, Tuple

import numpy as np

from .preprocess import preprocess_cases_inherit_dose_events
from .sweeps import GridNode, MonteCarloNode, SequenceNode, SweepNode, SweepPlan


# ---------------------------------------------------------------------
# Internal payloads
# ---------------------------------------------------------------------

@dataclass(frozen=True)
class StaticPayload:
    overrides: Mapping[str, Any] = field(default_factory=dict)
    meta: Mapping[str, Any] = field(default_factory=dict)
    regimen: Optional[Any] = None


@dataclass(frozen=True)
class GridPayload:
    values: Mapping[str, Sequence[Any]]


@dataclass(frozen=True)
class SequencePayload:
    values: Sequence[Any]
    key: Optional[str] = None
    map_value: Optional[
        Callable[[Any, Mapping[str, Any]], Tuple[Dict[str, Any], Dict[str, Any]]]
    ] = None


@dataclass(frozen=True)
class MonteCarloPayload:
    n: int
    sampler: Callable[[np.random.Generator, Mapping[str, Any], int], Any]
    seed: Optional[int] = None
    subject_id_key: str = "subject_id"
    subject_id_in_overrides: bool = False
    meta_seed_key: str = "mc_seed"
    allow_empty_draw: bool = False


# ---------------------------------------------------------------------
# Small internal node
# ---------------------------------------------------------------------

@dataclass(frozen=True)
class StaticNode:
    """
    Deterministic single-item node used by the declarative facade.
    """

    name: str
    overrides: Mapping[str, Any]
    meta: Mapping[str, Any]

    def iter_items(
        self,
        ctx: Mapping[str, Any],
        *,
        rng: np.random.Generator,
    ) -> Iterable[Tuple[Dict[str, Any], Dict[str, Any]]]:
        yield dict(self.overrides), dict(self.meta)


# ---------------------------------------------------------------------
# Regimen metadata compilation
# ---------------------------------------------------------------------

def meta_with_regimen(
    meta: Mapping[str, Any],
    regimen: Optional[Any],
    *,
    level: Literal["cohort", "subject", "therapy"],
) -> Dict[str, Any]:
    """
    Compile a high-level RegimenSpec-like object to the current metadata
    convention expected by preprocess_cases_inherit_dose_events().

    Notes
    -----
    This helper is intentionally duck-typed: it only assumes the regimen object
    exposes the attributes used below (`events`, `input_options`, `policy`,
    `scale`, `scale_by_tag`, `label`).
    """
    out = dict(meta or {})
    if regimen is None:
        return out

    events = getattr(regimen, "events", ())
    input_options = getattr(regimen, "input_options", None)
    label = getattr(regimen, "label", None)
    policy = getattr(regimen, "policy", "extend")
    scale = getattr(regimen, "scale", 1.0)
    scale_by_tag = getattr(regimen, "scale_by_tag", None) or {}

    if events:
        out[f"dose_events_{level}"] = list(events)

    if input_options is not None:
        out[f"dose_input_options_{level}"] = input_options

    if label is not None:
        out[f"{level}_regimen_label"] = label

    if level in ("subject", "therapy"):
        if policy:
            out[f"dose_events_policy_{level}"] = str(policy)

        if float(scale) != 1.0:
            out[f"dose_scale_{level}"] = float(scale)

        if scale_by_tag:
            out[f"dose_scale_by_tag_{level}"] = {
                str(k): float(v) for k, v in dict(scale_by_tag).items()
            }

    return out


def arm_to_item(arm: Any, ctx: Mapping[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Convert an ArmSpec-like object to the `(overrides, meta)` pair expected by
    SequenceNode(map_value=...).
    """
    md: Dict[str, Any] = {
        "arm": getattr(arm, "name", None),
        "therapy": getattr(arm, "name", None),
        "label": getattr(arm, "name", None),
    }
    md.update(dict(getattr(arm, "meta", {}) or {}))
    md = meta_with_regimen(md, getattr(arm, "regimen", None), level="therapy")
    return dict(getattr(arm, "overrides", {}) or {}), md


# ---------------------------------------------------------------------
# Tree compilation
# ---------------------------------------------------------------------

def compile_level(level: Any) -> SweepPlan:
    """
    Compile one declarative level to a low-level SweepPlan subtree.

    Parameters
    ----------
    level:
        A LevelSpec-like object with fields:
        - name
        - kind
        - payload
        - children
    """
    kind = level.kind
    payload = level.payload
    node: SweepNode

    if kind == "cohort":
        assert isinstance(payload, StaticPayload)
        node = StaticNode(
            name=level.name,
            overrides=dict(payload.overrides),
            meta=meta_with_regimen(payload.meta, payload.regimen, level="cohort"),
        )

    elif kind == "grid":
        assert isinstance(payload, GridPayload)
        node = GridNode(name=level.name, grid=payload.values)

    elif kind == "sequence":
        assert isinstance(payload, SequencePayload)
        node = SequenceNode(
            name=level.name,
            values=payload.values,
            key=payload.key,
            map_value=payload.map_value,
        )

    elif kind == "mc":
        assert isinstance(payload, MonteCarloPayload)
        node = MonteCarloNode(
            name=level.name,
            n=payload.n,
            sampler=payload.sampler,
            seed=payload.seed,
            meta_seed_key=payload.meta_seed_key,
            subject_id_key=payload.subject_id_key,
            subject_id_in_overrides=payload.subject_id_in_overrides,
            allow_empty_draw=payload.allow_empty_draw,
        )

    elif kind == "arms":
        arm_items = tuple(payload or ())
        node = SequenceNode(
            name=level.name,
            values=arm_items,
            map_value=arm_to_item,
        )

    elif kind == "expert":
        if (
            not isinstance(getattr(payload, "name", None), str)
            or not callable(getattr(payload, "iter_items", None))
        ):
            raise TypeError(
                "Expert level payload must provide a string name and a callable iter_items."
            )
        node = payload

    else:
        raise ValueError(f"Unsupported LevelSpec.kind={kind!r}")

    child_plans = tuple(compile_level(ch) for ch in level.children)
    return SweepPlan(node=node, children=child_plans)


def compile_study_to_sweep_plan(study: Any) -> SweepPlan:
    """
    Compile a StudyPlan-like object to a SweepPlan.

    Contract
    --------
    `study.levels` must contain exactly one root level. All hierarchy below the
    root must be expressed through `LevelSpec.children`.
    """
    levels = tuple(getattr(study, "levels", ()) or ())
    if len(levels) != 1:
        raise ValueError(
            "StudyPlan.levels must contain exactly one root level. "
            "Build the hierarchy explicitly through LevelSpec.children."
        )
    return compile_level(levels[0])


# ---------------------------------------------------------------------
# Preprocessing detection
# ---------------------------------------------------------------------

def level_requires_dose_preprocess(level: Any) -> bool:
    payload = level.payload

    if isinstance(payload, StaticPayload) and payload.regimen is not None:
        return True

    if level.kind == "arms":
        for arm in tuple(payload or ()):
            if getattr(arm, "regimen", None) is not None:
                return True

    return any(level_requires_dose_preprocess(ch) for ch in level.children)


def study_requires_dose_preprocess(study: Any) -> bool:
    return any(level_requires_dose_preprocess(lev) for lev in getattr(study, "levels", ()))


def build_case_preprocessor(study: Any) -> Optional[Callable[[Sequence[Any]], Sequence[Any]]]:
    """
    Return the case preprocessor required by the declarative study, or None.
    """
    if not study_requires_dose_preprocess(study):
        return None

    def _pp(cases: Sequence[Any]) -> Sequence[Any]:
        return preprocess_cases_inherit_dose_events(cases)

    return _pp


__all__ = [
    "GridPayload",
    "MonteCarloPayload",
    "SequencePayload",
    "StaticNode",
    "StaticPayload",
    "arm_to_item",
    "build_case_preprocessor",
    "compile_level",
    "compile_study_to_sweep_plan",
    "level_requires_dose_preprocess",
    "meta_with_regimen",
    "study_requires_dose_preprocess",
]
"""scenarios.sweeps

Utilities to define *parameter sweeps* and *Monte Carlo* experimental designs
independently from any specific model.

The design is represented as a nested (tree) plan. Each level yields items
(overrides + metadata) and can contain children levels that are evaluated *within*
each item of the parent. This naturally supports crossover-style designs like:

    groups -> subjects -> therapies

where each subject sweeps all therapies before moving to the next subject.

This module intentionally does **not** implement a distribution library.
For correlated sampling (e.g., correlated log-normal CL and pathology grade),
provide a custom sampler callable and use a scientific package such as:

- NumPy: ``rng.multivariate_normal`` (then ``exp`` to obtain log-normal)
- SciPy: ``scipy.stats`` (rich set of distributions/coplanes)

The runner/engines will consume the generated ``Case`` objects.
"""

from __future__ import annotations

from collections.abc import Mapping as AbcMapping
from dataclasses import dataclass
from itertools import product
from typing import Any, Callable, Dict, Iterable, Iterator, List, Mapping, Optional, Protocol, Sequence, Tuple, Union

import numpy as np


class SweepValidationError(ValueError):
    """Base validation error for sweep definitions."""


class MonteCarloSamplerError(SweepValidationError):
    """Invalid or suspicious output from a Monte Carlo sampler."""


# -------------------------
# Public data structures
# -------------------------


@dataclass(frozen=True)
class Case:
    """Atomic experimental case.

    Parameters
    ----------
    overrides:
        Parameter overrides for this case (generic mapping).
    meta:
        Metadata/tags for this case (hierarchical path, indices, seeds, etc.).
    """

    overrides: Dict[str, Any]
    meta: Dict[str, Any]


IterItem = Tuple[Dict[str, Any], Dict[str, Any]]


class SweepNode(Protocol):
    """A sweep level that yields (overrides_delta, meta_delta).

    The ``ctx`` argument contains accumulated metadata from parent levels.
    Nodes may use it to implement conditional or correlated sampling.
    """

    @property
    def name(self) -> str: ...

    def iter_items(self, ctx: Mapping[str, Any], *, rng: np.random.Generator) -> Iterable[IterItem]:
        ...


@dataclass(frozen=True)
class SweepPlan:
    """Nested sweep plan (tree)."""

    node: SweepNode
    children: Tuple["SweepPlan", ...] = ()


def nest(node: SweepNode, *children: "SweepPlan") -> SweepPlan:
    """Convenience builder for nested plans."""

    return SweepPlan(node=node, children=tuple(children))


def generate_cases(
    plan: SweepPlan,
    *,
    base_overrides: Optional[Mapping[str, Any]] = None,
    base_meta: Optional[Mapping[str, Any]] = None,
    seed: int = 0,
) -> Iterator[Case]:
    """Generate cases from a nested sweep plan.

    Notes
    -----
    - Case generation is deterministic given ``seed`` and deterministic nodes.
    - All merges are *left-to-right*: child overrides/meta override parent keys.
    - A default hierarchical ``path`` list is accumulated in meta.
    """

    rng = np.random.default_rng(seed)
    o0: Dict[str, Any] = dict(base_overrides or {})
    m0: Dict[str, Any] = dict(base_meta or {})
    if "path" not in m0:
        m0["path"] = []
    yield from _walk(plan, o0, m0, rng=rng)


def _walk(
    plan: SweepPlan,
    overrides_acc: Dict[str, Any],
    meta_acc: Dict[str, Any],
    *,
    rng: np.random.Generator,
) -> Iterator[Case]:
    node = plan.node

    # Each node draws from the same RNG stream; nodes may create sub-generators
    # (e.g., rng = np.random.default_rng(rng.integers(...))) if they need isolation.
    for i, (od, md) in enumerate(node.iter_items(meta_acc, rng=rng)):
        o_next = dict(overrides_acc)
        o_next.update(od)

        m_next = dict(meta_acc)
        # extend hierarchical path
        path = list(m_next.get("path", []))
        label = md.get("label", None)
        path.append((node.name, i, label))
        m_next["path"] = path
        m_next.update(md)

        if plan.children:
            for child in plan.children:
                yield from _walk(child, o_next, m_next, rng=rng)
        else:
            # Derive a stable-ish case_id if not provided
            if "case_id" not in m_next:
                m_next["case_id"] = _case_id(o_next, m_next)
            yield Case(overrides=o_next, meta=m_next)


def _case_id(overrides: Mapping[str, Any], meta: Mapping[str, Any]) -> str:
    # Simple deterministic id: hash of sorted overrides + path.
    # (Not cryptographic; only for reproducible bookkeeping.)
    items = tuple(sorted((str(k), str(v)) for k, v in overrides.items()))
    path = tuple(meta.get("path", ()))
    return str(abs(hash((items, path))))


# -------------------------
# Nodes
# -------------------------


@dataclass(frozen=True)
class GridNode:
    """Cartesian product sweep of parameters within this level.

    Example
    -------
    >>> node = GridNode("group", {"Keh": [1,2], "Ker": [3,4]})
    yields 4 items.
    """

    name: str
    grid: Mapping[str, Sequence[Any]]

    def iter_items(self, ctx: Mapping[str, Any], *, rng: np.random.Generator) -> Iterable[IterItem]:
        keys = list(self.grid.keys())
        vals = [list(self.grid[k]) for k in keys]
        for combo in product(*vals):
            od = {k: v for k, v in zip(keys, combo)}
            md = {"level": self.name, "values": dict(od), "label": ",".join(f"{k}={v}" for k, v in od.items())}
            yield od, md


@dataclass(frozen=True)
class SequenceNode:
    """A sweep level defined by an explicit sequence.

    Parameters
    ----------
    key:
        If provided, the current value is emitted as an override under ``key``.
        If omitted, the sequence node only contributes metadata.
    map_value:
        Optional function mapping (value, ctx) -> (overrides_delta, meta_delta).
        Useful for cases where the value needs transformation or depends on ctx.
    Modes of function application:
     Mode 1: No map_value, with key. Example:
        node = SequenceNode(
            name="subject", 
            values=[0, 1, 2], 
            key="subject_id"  # ← Guarda cada valor bajo esta clave
            )
        Esto generará:
        1ª iteración: od = {"subject_id": 0},  md = {"level": "subject", "value": 0, "label": "0"}
        2ª iteración: od = {"subject_id": 1},  md = {"level": "subject", "value": 1, "label": "1"}
     Mode 2: With map_value, ignoring key. Example:
        node = SequenceNode(
            name="descripcion", 
            values=["Fase 1", "Fase 2", "Fase 3"],
            key=None  # ← No genera overrides, solo metadatos
            )
        Esto generará:
        1ª iteración: od = {} (vacío), md = {"level": "descripcion", "value": "Fase 1", "label": "Fase 1"}
        2ª iteración: od = {}, md = {"level": "descripcion", "value": "Fase 2", "label": "Fase 2"}
     Mode 3: With map_value, using value and ctx. Example:
        def transformar(valor, ctx):
            # ctx puede contener información de niveles superiores
            sujeto_actual = ctx.get('subject_id', 0)
            valor_transformado = valor * 100 + sujeto_actual
            od = {"dato_calculado": valor_transformado}
            md = {
                "level": "calculado",
                "valor_original": valor,
                "ctx_usado": sujeto_actual,
                "label": f"calc_{valor_transformado}"
            }
            return od, md
        node = SequenceNode(
            name="calculado", 
            values=[1, 2, 3],
            map_value=transformar  # ← Usa transformación personalizada
        )
        Asumiendo que SequenceNode está anidado dentro de un GridNode que define "subject_id", y que 
        ctx se acumula, esto generará:
          Contexto recibido (por ejemplo, de niveles superiores) ctx = {"subject_id": 0, "group": "G1"}
        1ª iteración: od = {"dato_calculado": 100}, md = {"level": "calculado", "valor_original": 1, "ctx_usado": 0, "label": "calc_100"}
        2ª iteración: od = {"dato_calculado": 200}, md = {"level": "calculado", "valor_original": 2, "ctx_usado": 0, "label": "calc_200"}
    """
    name: str
    values: Sequence[Any]
    key: Optional[str] = None
    map_value: Optional[Callable[[Any, Mapping[str, Any]], IterItem]] = None

    def iter_items(self, ctx: Mapping[str, Any], *, rng: np.random.Generator) -> Iterable[IterItem]:
        for v in self.values:
            if self.map_value is not None:
                od, md = self.map_value(v, ctx)
            else:
                od = {self.key: v} if self.key is not None else {}
                md = {"level": self.name, "value": v, "label": str(v)}
            yield dict(od), dict(md)


SamplerOut = Union[Dict[str, Any], IterItem]
Sampler = Callable[[np.random.Generator, Mapping[str, Any], int], SamplerOut]


def _normalize_mc_sampler_output(
    out: SamplerOut,
    *,
    node_name: str,
    draw_index: int,
) -> IterItem:
    if isinstance(out, tuple):
        if len(out) != 2:
            raise MonteCarloSamplerError(
                f"MonteCarloNode {node_name!r}, draw {draw_index}: "
                "the sampler must return either a mapping of overrides or "
                "a pair (overrides, meta)."
            )
        od, md = out
    else:
        od, md = out, {}

    if not isinstance(od, AbcMapping):
        raise MonteCarloSamplerError(
            f"MonteCarloNode {node_name!r}, draw {draw_index}: "
            f"overrides must be a mapping, got {type(od).__name__}."
        )

    if not isinstance(md, AbcMapping):
        raise MonteCarloSamplerError(
            f"MonteCarloNode {node_name!r}, draw {draw_index}: "
            f"meta must be a mapping, got {type(md).__name__}."
        )

    return dict(od), dict(md)


@dataclass(frozen=True)
class MonteCarloNode:
    """Monte Carlo sampling level.

    This node delegates sampling to a user-provided callable.

    The sampler is called as ``sampler(rng, ctx, i)`` and may return either:
    - overrides_delta (mapping)
    - (overrides_delta, meta_delta)

    This supports correlated sampling by using the RNG and ctx, e.g.:
    - draw z ~ N(mu, Sigma) via ``rng.multivariate_normal`` and set
      ``CL = exp(z[0])``, ``grade = z[1]``
    - or use SciPy copulas/stats.

    By default, a draw returning both empty overrides and empty metadata is
    rejected because it would create a silent Monte Carlo no-op. Set
    ``allow_empty_draw=True`` only when this behaviour is intentional.
    """

    name: str
    n: int
    sampler: Sampler
    seed: Optional[int] = None
    meta_seed_key: str = "mc_seed"
    subject_id_key: Optional[str] = None
    subject_id_in_overrides: bool = False
    allow_empty_draw: bool = False

    def iter_items(self, ctx: Mapping[str, Any], *, rng: np.random.Generator) -> Iterable[IterItem]:
        # Optional per-node seed to isolate streams (useful when reusing a plan).
        if self.seed is not None:
            rng_local = np.random.default_rng(self.seed)
        else:
            rng_local = rng

        for i in range(self.n):
            raw = self.sampler(rng_local, ctx, i)
            od, md = _normalize_mc_sampler_output(
                raw,
                node_name=self.name,
                draw_index=i,
            )

            if not self.allow_empty_draw and not od and not md:
                raise MonteCarloSamplerError(
                    f"MonteCarloNode {self.name!r}, draw {i}: "
                    "the sampler returned empty overrides and empty metadata. "
                    "This would create an effective no-op draw and can make "
                    "all Monte Carlo simulations identical."
                )

            md.setdefault("level", self.name)
            md.setdefault(self.meta_seed_key, self.seed)

            # Optional subject id injection (common pattern: cohort -> subjects(MC) -> therapies)
            if self.subject_id_key is not None:
                md.setdefault(self.subject_id_key, int(i))
                if self.subject_id_in_overrides:
                    od.setdefault(self.subject_id_key, int(i))

            yield od, md



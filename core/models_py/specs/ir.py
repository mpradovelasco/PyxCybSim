"""Typed immutable IR for declarative model specifications v0.1.

The dataclasses in this module capture the parser output for model-definition
infrastructure: raw units, scalar parameters, sparse symbolic K/B entries,
observables, core/extended variants, and the complete linear model spec.

The IR preserves declaration order and source expressions while remaining
agnostic about dimensions and numerical realization. It is not a LinModel,
LinMatrices, nonlinear model, scenario object, dataset contract, or metric
input; those downstream stages are intentionally outside this layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Literal, Mapping

from .expressions import ExprNode


class ModelKind(str, Enum):
    """Supported model specification kinds for v0.1."""

    LINEAR = "linear"


@dataclass(frozen=True)
class UnitSpec:
    """Raw unit declarations from the UNITS section."""

    time: str
    amount: str
    input: str
    volume: str | None = None
    concentration: str | None = None
    extra: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ParameterSpec:
    """Scalar parameter declaration with optional raw unit text."""

    name: str
    value: float
    unit: str | None = None


@dataclass(frozen=True)
class MatrixEntrySpec:
    """Sparse symbolic matrix entry for K or B."""

    matrix: Literal["K", "B"]
    row: str
    col: str
    expr: ExprNode
    source: str


@dataclass(frozen=True)
class ObservableSpec:
    """Named symbolic observable expression."""

    name: str
    expr: ExprNode
    source: str


@dataclass(frozen=True)
class LinearVariantSpec:
    """Core or extended linear variant declaration."""

    state_names: tuple[str, ...]
    input_names: tuple[str, ...]
    K_entries: tuple[MatrixEntrySpec, ...]
    B_entries: tuple[MatrixEntrySpec, ...]
    observables: tuple[ObservableSpec, ...] = ()


@dataclass(frozen=True)
class LinearModelSpec:
    """Typed IR for a complete LINEAR model specification v0.1."""

    model_name: str
    version: Literal["0.1"]
    units: UnitSpec
    parameters: tuple[ParameterSpec, ...]
    core: LinearVariantSpec
    extended: LinearVariantSpec
    meta: Mapping[str, str] = field(default_factory=dict)


# NONLINEAR/HYBRID v0.1 immutable IR

@dataclass(frozen=True)
class AuxSpec:
    """Immutable declaration of a named auxiliary expression.

    Auxiliaries remain declarative AST data and preserve source/declaration
    order. This IR does not evaluate them or validate their dimensions.
    """

    name: str
    expr: ExprNode
    source: str


@dataclass(frozen=True)
class RhsSpec:
    """Immutable declarative RHS expression for one state derivative.

    The parser guarantees structural state coverage and symbol existence only.
    No dimensional validation, numeric lowering, or RHS callable is produced.
    """

    state: str
    expr: ExprNode
    source: str


@dataclass(frozen=True)
class GEntrySpec:
    """Immutable residual entry from an explicit user-declared hybrid split.

    The residual is stored as expression AST data. It is not inferred from the
    nonlinear RHS, evaluated numerically, or checked for algebraic equivalence.
    """

    state: str
    expr: ExprNode
    source: str


@dataclass(frozen=True)
class StateConstraintSpec:
    """Immutable state-domain metadata without numerical enforcement.

    ``nonnegative`` records intended semantics only. It never implies clipping,
    projection, RHS alteration, or any other runtime numerical behavior.
    """

    state: str
    constraint: Literal["nonnegative"]
    source: str


@dataclass(frozen=True)
class HybridSpec:
    """Immutable explicit hybrid decomposition accompanying a nonlinear model.

    This split is supplied by the user and is never inferred from ``RHS``.
    Entries remain declarative AST/IR data; no K/B arrays, residual callable,
    dimensional checks, or runtime hybrid model are created in this layer.
    """

    input_names: tuple[str, ...]
    K_entries: tuple[MatrixEntrySpec, ...]
    B_entries: tuple[MatrixEntrySpec, ...]
    g_entries: tuple[GEntrySpec, ...]


@dataclass(frozen=True)
class NonlinearModelSpec:
    """Immutable parser IR for a complete NONLINEAR v0.1 declaration.

    The object preserves parameters, state/input order, auxiliary expressions,
    ordered RHS entries, observables, semantic constraints, optional explicit
    hybrid declarations, and metadata. It is intentionally not a validated,
    lowered, generated, or runtime model. It lives in the consolidated common
    IR alongside the LINEAR declaration types.
    """

    model_name: str
    version: Literal["0.1"]
    units: UnitSpec
    parameters: tuple[ParameterSpec, ...]
    state_names: tuple[str, ...]
    input_names: tuple[str, ...]
    aux: tuple[AuxSpec, ...] = ()
    rhs: tuple[RhsSpec, ...] = ()
    observables: tuple[ObservableSpec, ...] = ()
    state_constraints: tuple[StateConstraintSpec, ...] = ()
    hybrid: HybridSpec | None = None
    meta: Mapping[str, str] = field(default_factory=dict)

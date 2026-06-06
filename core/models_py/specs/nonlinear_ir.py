"""Parser-only immutable IR for declarative NONLINEAR model specs v0.1.

The separate ``nonlinear_ir.py`` location is an intentional transitional
boundary while the nonlinear contract is hardened. These names and field
shapes are designed for a later refactor-only consolidation into ``ir.py``.

The frozen dataclasses preserve declarations and expression AST nodes exactly
enough for later stages. They do not validate dimensions, infer units, lower
expressions numerically, generate callables, or create runtime model objects.
Common ``UnitSpec``, ``ParameterSpec``, ``MatrixEntrySpec``, ``ObservableSpec``,
and expression nodes are reused rather than copied.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Mapping

from .expressions import ExprNode
from .ir import MatrixEntrySpec, ObservableSpec, ParameterSpec, UnitSpec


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
    lowered, generated, or runtime model. Its temporary module location permits
    later consolidation into the common IR without changing this public shape.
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

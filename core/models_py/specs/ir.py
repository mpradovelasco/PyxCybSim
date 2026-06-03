"""Typed immutable IR for declarative LINEAR model specifications v0.1.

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

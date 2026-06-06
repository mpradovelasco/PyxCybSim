"""Public API for declarative LINEAR and NONLINEAR model specifications.

This package is the lightweight parser/IR entry point for the v0.1
model-specification layer. It exposes dispatching parsers, the shared expression
AST, diagnostics, and typed immutable declaration objects.

The package intentionally stops before dimensional validation, unit inference,
numeric lowering, code generation, and runtime model integration. Importing it
must remain cheap and must not pull numerical, unit, scenario, dataset, or
metric dependencies into the model-definition infrastructure boundary.
"""

from __future__ import annotations

from .diagnostics import ModelSpecParseError, SourceLocation, SourceSpan
from .expressions import (
    BinaryExpr,
    ExprNode,
    NumberExpr,
    SymbolExpr,
    UnaryExpr,
    expr_to_source,
    iter_symbols,
    parse_expr,
)
from .ir import (
    LinearModelSpec,
    LinearVariantSpec,
    MatrixEntrySpec,
    ModelKind,
    ObservableSpec,
    ParameterSpec,
    UnitSpec,
)
from .nonlinear_ir import (
    AuxSpec,
    GEntrySpec,
    HybridSpec,
    NonlinearModelSpec,
    RhsSpec,
    StateConstraintSpec,
)
from .parser import parse_model_spec, parse_model_spec_file, parse_nonlinear_model_spec

__all__ = [
    "AuxSpec",
    "BinaryExpr",
    "ExprNode",
    "GEntrySpec",
    "HybridSpec",
    "LinearModelSpec",
    "LinearVariantSpec",
    "MatrixEntrySpec",
    "ModelKind",
    "ModelSpecParseError",
    "NonlinearModelSpec",
    "NumberExpr",
    "ObservableSpec",
    "ParameterSpec",
    "RhsSpec",
    "SourceLocation",
    "SourceSpan",
    "SymbolExpr",
    "StateConstraintSpec",
    "UnaryExpr",
    "UnitSpec",
    "expr_to_source",
    "iter_symbols",
    "parse_expr",
    "parse_model_spec",
    "parse_model_spec_file",
    "parse_nonlinear_model_spec",
]

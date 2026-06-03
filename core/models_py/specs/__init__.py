"""Public API for declarative LINEAR model specifications.

This package is the lightweight entry point for the v0.1 model-specification
layer. It exposes the parser, expression AST, diagnostics, and typed immutable
IR used to represent human-readable LINEAR model declarations.

The package intentionally stops before dimensional validation, numeric matrix
construction, code generation, and integration with LinModel or simulation
layers. Importing this package must remain cheap and must not pull numerical,
unit, scenario, dataset, or metric dependencies into the model-definition
infrastructure boundary.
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
from .parser import parse_model_spec, parse_model_spec_file

__all__ = [
    "BinaryExpr",
    "ExprNode",
    "LinearModelSpec",
    "LinearVariantSpec",
    "MatrixEntrySpec",
    "ModelKind",
    "ModelSpecParseError",
    "NumberExpr",
    "ObservableSpec",
    "ParameterSpec",
    "SourceLocation",
    "SourceSpan",
    "SymbolExpr",
    "UnaryExpr",
    "UnitSpec",
    "expr_to_source",
    "iter_symbols",
    "parse_expr",
    "parse_model_spec",
    "parse_model_spec_file",
]

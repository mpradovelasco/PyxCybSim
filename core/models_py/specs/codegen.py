"""Python source generation for declarative model specifications v0.1.

Code generation is the step after parsing, validation, and lowering. It emits a
parameterized Python model module that follows the existing PyxCybSim LTI
pattern: frozen parameter dataclass, ``nominal_params()``,
``build_matrices(params) -> LinMatrices``, and ``make_model(...) -> LinModel``.

This module generates source text and can write it to
``models/models_py``, but it does not import the generated module,
register it in package
``__init__`` files, create notebooks, create scenarios, or integrate with
datasets or metrics.
"""

from __future__ import annotations

import keyword
import re
from dataclasses import dataclass
from pathlib import Path
from textwrap import indent, wrap
from typing import Any, Mapping

from .expressions import (
    BinaryExpr,
    ExprNode,
    NumberExpr,
    SymbolExpr,
    UnaryExpr,
    iter_symbols,
)
from .ir import (
    LinearModelSpec,
    LinearVariantSpec,
    MatrixEntrySpec,
    NonlinearModelSpec,
    ObservableSpec,
)
from .lowering import lower_linear_model_spec, lower_nonlinear_model_spec
from .parser import parse_model_spec

_GENERATED_LINE_LENGTH = 88
_CONTINUATION = "    "


class ModelSpecCodegenError(ValueError):
    """Raised when LINEAR model code generation cannot proceed.

    Codegen errors cover invalid or unsafe module/class names, unsupported unit
    strings for safe ``ureg`` rendering, overwrite protection, and unexpected IR
    shapes. They do not represent parser, validation, simulation, notebook, or
    metric failures. Generated modules target the LinModel/LinMatrices interface
    but this codegen layer itself stays separate from runtime model
    instantiation.
    """


@dataclass(frozen=True)
class _LinearObservableForm:
    coefficients: Mapping[str, ExprNode]
    offset: ExprNode


def generate_linear_model_source(
    spec: LinearModelSpec,
    *,
    module_name: str | None = None,
    validate: bool = True,
    source_path: str | Path | None = None,
    destination_path: str | Path | None = None,
    display_root: str | Path | None = None,
) -> str:
    """Generate deterministic Python source for a LINEAR model spec.

    The emitted module is parameterized: K/B entries and linear-observable Cs
    rows are recomputed from the supplied params object each time
    ``build_matrices`` runs, rather than being hard-coded from nominal lowered
    constants. The generated source imports NumPy, LinMatrices, LinModel, and
    ``ureg`` because the generated module is a runtime model-definition module.

    This function is separate from parsing, validation, and numeric lowering:
    it calls the lowering layer to verify/collect metadata, then emits source.
    It does not write files, update package registries, generate notebooks,
    support nonlinear specs, or connect to scenarios/datasets/metrics.
    """

    if not isinstance(spec, LinearModelSpec):
        raise ModelSpecCodegenError(f"expected LinearModelSpec, got {type(spec)!r}")

    _validate_observable_linearity(spec.core)
    _validate_observable_linearity(spec.extended)
    lowered = lower_linear_model_spec(spec, validate=validate)
    module_name_eff = _resolve_module_name(spec, module_name)
    class_name = _params_class_name(spec.model_name)
    output_names = tuple(lowered.extended.observable_units)
    core_observers = _render_observer_matrices(
        "Cs_core",
        spec.core,
        lowered.core.observable_units,
    )
    extended_observers = _render_observer_matrices(
        "Cs_ext",
        spec.extended,
        lowered.extended.observable_units,
    )
    core_observable_units = _render_keyword_argument(
        "observable_units",
        _render_dict_literal(dict(lowered.core.observable_units)),
    )
    extended_observable_units = _render_keyword_argument(
        "observable_units",
        _render_dict_literal(dict(lowered.extended.observable_units)),
    )
    output_names_argument = _render_keyword_argument(
        "output_names",
        _render_tuple_literal(output_names),
    )
    provenance = "\n".join(
        _provenance_lines(
            generator_name=(
                "core.models_py.specs.codegen.generate_linear_model_source"
            ),
            source_path=source_path,
            destination_path=destination_path,
            display_root=display_root,
        )
    )

    source = f'''"""Generated LINEAR model module from PyxCybSim model spec v0.1.

This file was generated from a declarative LinearModelSpec.
Edit the source .modelspec if possible, then regenerate.
{provenance}
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Tuple

import numpy as np

from core.models_py.linmodels import LinMatrices, LinModel, as_float_matrix
from core.ownSetting.units import ureg


@dataclass(frozen=True)
class {class_name}:
{indent(_render_params_fields(spec), "    ")}


def nominal_params() -> {class_name}:
    """Return a fresh nominal parameter object."""
    return {class_name}()


def _is_quantity(value: Any) -> bool:
    return hasattr(value, "to") and hasattr(value, "magnitude")


def _is_dimensionless_unit(unit: Any) -> bool:
    return bool((1 * unit).dimensionless)


def _to_magnitude(value: Any, unit: Any, name: str) -> float:
    if _is_quantity(value):
        return float(value.to(unit).magnitude)
    if _is_dimensionless_unit(unit):
        return float(value)
    raise ValueError(f"{{name}} must carry units convertible to {{unit}}")


def build_matrices(p: {class_name}) -> LinMatrices:
    """Build continuous-time LTI matrices from parameter values."""
    Kcore = np.zeros(({len(spec.core.state_names)}, {len(spec.core.state_names)}), dtype=float)
    Bcore = np.zeros(({len(spec.core.state_names)}, {len(spec.core.input_names)}), dtype=float)
    Kext = np.zeros(({len(spec.extended.state_names)}, {len(spec.extended.state_names)}), dtype=float)
    Bext = np.zeros(({len(spec.extended.state_names)}, {len(spec.extended.input_names)}), dtype=float)
    K_unit = 1 / p.t_unit
    B_unit = p.A_unit / (p.u_unit * p.t_unit)
{indent(core_observers, "    ")}
{indent(extended_observers, "    ")}
{indent(_render_matrix_assignments("Kcore", spec.core.K_entries, spec.core, "K_unit"), "    ")}
{indent(_render_matrix_assignments("Bcore", spec.core.B_entries, spec.core, "B_unit"), "    ")}
{indent(_render_matrix_assignments("Kext", spec.extended.K_entries, spec.extended, "K_unit"), "    ")}
{indent(_render_matrix_assignments("Bext", spec.extended.B_entries, spec.extended, "B_unit"), "    ")}
    Kcore = as_float_matrix(Kcore, name="Kcore")
    Bcore = as_float_matrix(Bcore, name="Bcore")
    Kext = as_float_matrix(Kext, name="Kext")
    Bext = as_float_matrix(Bext, name="Bext")
    meta = dict(
        model={spec.model_name!r},
        variant="extended",
        core=dict(
            K=Kcore,
            B=Bcore,
            Cs=Cs_core,
            state_names=p.state_names_core,
            input_names=p.input_names_core,
{indent(core_observable_units, "            ")}
        ),
        Cs=Cs_ext,
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
{indent(extended_observable_units, "        ")}
    )
{indent(_render_optional_volume_meta(spec), "    ")}
    return LinMatrices(K=Kext, B=Bext, meta=meta)


def make_model(params: Optional[{class_name}] = None) -> LinModel:
    """Factory returning the PyxCybSim LinModel wrapper."""
    p = nominal_params() if params is None else params
    return LinModel(
        name={spec.model_name!r},
        params=p,
        builder=build_matrices,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
{indent(output_names_argument, "        ")}
    )
'''
    # Keep deterministic module name computation exercised even when callers
    # only request source generation.
    _ = module_name_eff
    return source


def write_linear_model_module(
    spec: LinearModelSpec,
    *,
    output_dir: str | Path | None = None,
    module_name: str | None = None,
    overwrite: bool = False,
    validate: bool = True,
    source_path: str | Path | None = None,
    display_root: str | Path | None = None,
) -> Path:
    """Generate and write a Python module for a LINEAR model spec.

    By default the file is written under ``models/models_py`` for
    normal development use. Tests and tooling can pass a temporary ``output_dir`` to
    avoid repository changes. Existing files are protected unless
    ``overwrite=True`` is explicitly supplied.

    The generated module is parameterized and targets the existing
    LinModel/LinMatrices interface. This function does not update
    package ``__init__`` files, perform package registration, generate
    notebooks, or support nonlinear specifications.
    """

    module_name_eff = _resolve_module_name(spec, module_name)
    output_dir_eff = _default_output_dir() if output_dir is None else Path(output_dir)
    target = output_dir_eff / f"{module_name_eff}.py"
    if target.exists() and not overwrite:
        raise ModelSpecCodegenError(f"refusing to overwrite existing module: {target}")
    source = generate_linear_model_source(
        spec,
        module_name=module_name_eff,
        validate=validate,
        source_path=source_path,
        destination_path=target,
        display_root=display_root,
    )
    output_dir_eff.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")
    return target


def generate_linear_model_module_from_text(
    text: str,
    *,
    output_dir: str | Path | None = None,
    module_name: str | None = None,
    overwrite: bool = False,
) -> Path:
    """Parse LINEAR spec text and write a generated Python model module.

    This convenience function composes the public pipeline: parser, validator
    through lowering, and source generation. The output is a parameterized model
    module for the LinModel/LinMatrices layer. It does not generate notebooks,
    scenarios, datasets, metrics, or nonlinear code.
    """

    spec = parse_model_spec(text)
    return write_linear_model_module(
        spec,
        output_dir=output_dir,
        module_name=module_name,
        overwrite=overwrite,
        validate=True,
    )


def _render_params_fields(spec: LinearModelSpec) -> str:
    lines: list[str] = []
    for parameter in spec.parameters:
        if parameter.unit is None:
            lines.extend(
                _render_annotated_assignment(
                    parameter.name,
                    "float",
                    repr(parameter.value),
                ).splitlines()
            )
        else:
            lines.extend(
                _render_annotated_assignment(
                    parameter.name,
                    "Any",
                    _render_binary_source(
                        repr(parameter.value),
                        "*",
                        _render_unit_expr(parameter.unit),
                    ),
                ).splitlines()
            )
    lines.extend(
        [
            "",
            _render_annotated_assignment("t_unit", "Any", _render_unit_expr(spec.units.time)),
            _render_annotated_assignment("A_unit", "Any", _render_unit_expr(spec.units.amount)),
            _render_annotated_assignment("u_unit", "Any", _render_unit_expr(spec.units.input)),
        ]
    )
    if spec.units.volume is not None:
        lines.append(
            _render_annotated_assignment("V_unit", "Any", _render_unit_expr(spec.units.volume))
        )
    lines.extend(
        [
            "",
            _render_annotated_assignment(
                "state_names_core",
                "Tuple[str, ...]",
                _render_tuple_literal(spec.core.state_names),
            ),
            _render_annotated_assignment(
                "state_names_ext",
                "Tuple[str, ...]",
                _render_tuple_literal(spec.extended.state_names),
            ),
            _render_annotated_assignment(
                "input_names_core",
                "Tuple[str, ...]",
                _render_tuple_literal(spec.core.input_names),
            ),
            _render_annotated_assignment(
                "input_names_ext",
                "Tuple[str, ...]",
                _render_tuple_literal(spec.extended.input_names),
            ),
        ]
    )
    return "\n".join(lines)


def _render_matrix_assignments(
    matrix_name: str,
    entries: tuple[MatrixEntrySpec, ...],
    variant: LinearVariantSpec,
    unit_name: str,
) -> str:
    if not entries:
        return "pass"
    state_index = {name: idx for idx, name in enumerate(variant.state_names)}
    input_index = {name: idx for idx, name in enumerate(variant.input_names)}
    lines: list[str] = []
    for entry in entries:
        row = state_index[entry.row]
        col = state_index[entry.col] if entry.matrix == "K" else input_index[entry.col]
        expr_source = _render_expr(entry.expr)
        label = f"{entry.matrix}[{entry.row},{entry.col}]"
        lines.append(
            _render_assignment(
                f"{matrix_name}[{row}, {col}]",
                _render_call(
                    "_to_magnitude",
                    (expr_source, unit_name, repr(label)),
                ),
            )
        )
    return "\n".join(lines)


def _render_observer_matrices(
    variable_name: str,
    variant: LinearVariantSpec,
    observable_units: Mapping[str, str | None],
) -> str:
    lines = [f"{variable_name} = {{"]
    for observable in variant.observables:
        form = _linearize_observable(observable, variant.state_names)
        try:
            observable_unit = observable_units[observable.name]
        except KeyError as exc:
            raise ModelSpecCodegenError(
                f"missing inferred unit for observable {observable.name!r}"
            ) from exc
        if observable_unit is None:
            raise ModelSpecCodegenError(
                f"missing inferred unit for observable {observable.name!r}"
            )
        coefficient_unit = _render_binary_source(
            _render_unit_expr(observable_unit),
            "/",
            "p.A_unit",
        )
        values: list[str] = []
        for state_name in variant.state_names:
            coefficient = form.coefficients.get(state_name)
            if coefficient is None:
                values.append("0.0")
                continue
            label = f"observable {observable.name!r} coefficient for state {state_name!r}"
            values.append(
                _render_call(
                    "_to_magnitude",
                    (_render_expr(coefficient), coefficient_unit, repr(label)),
                )
            )
        observer_array = _render_call(
            "np.array",
            (_render_nested_row(values),),
            keyword_args=(("dtype", "float"),),
        )
        lines.extend(
            _indent_text(
                _render_dict_item(repr(observable.name), observer_array),
                _CONTINUATION,
            ).splitlines()
        )
    lines.append("}")
    return "\n".join(lines)


def _validate_observable_linearity(variant: LinearVariantSpec) -> None:
    for observable in variant.observables:
        _linearize_observable(observable, variant.state_names)


def _linearize_observable(
    observable: ObservableSpec,
    state_names: tuple[str, ...],
) -> _LinearObservableForm:
    form = _linearize_expr(observable.expr, set(state_names), observable=observable)
    if not _is_zero_expr(form.offset):
        raise ModelSpecCodegenError(
            f"observable {observable.name!r} = {observable.source!r} is affine; "
            "constant offsets are not supported for Cs"
        )
    return form


def _linearize_expr(
    expr: ExprNode,
    state_names: set[str],
    *,
    observable: ObservableSpec,
) -> _LinearObservableForm:
    if isinstance(expr, NumberExpr):
        return _LinearObservableForm(coefficients={}, offset=expr)
    if isinstance(expr, SymbolExpr):
        if expr.name in state_names:
            return _LinearObservableForm(
                coefficients={expr.name: NumberExpr(1.0)},
                offset=NumberExpr(0.0),
            )
        return _LinearObservableForm(coefficients={}, offset=expr)
    if isinstance(expr, UnaryExpr):
        operand = _linearize_expr(expr.operand, state_names, observable=observable)
        if expr.op == "+":
            return operand
        return _LinearObservableForm(
            coefficients={
                name: UnaryExpr(op="-", operand=coefficient)
                for name, coefficient in operand.coefficients.items()
            },
            offset=UnaryExpr(op="-", operand=operand.offset),
        )
    if isinstance(expr, BinaryExpr):
        left = _linearize_expr(expr.left, state_names, observable=observable)
        right = _linearize_expr(expr.right, state_names, observable=observable)
        if expr.op in {"+", "-"}:
            return _combine_linear_forms(left, right, expr.op)
        if expr.op == "*":
            if left.coefficients and right.coefficients:
                _raise_nonlinear_observable(observable)
            if left.coefficients:
                return _scale_linear_form(left, right.offset, "*", scalar_on_left=False)
            if right.coefficients:
                return _scale_linear_form(right, left.offset, "*", scalar_on_left=True)
            return _LinearObservableForm(
                coefficients={},
                offset=BinaryExpr(op="*", left=left.offset, right=right.offset),
            )
        if expr.op == "/":
            if right.coefficients:
                _raise_nonlinear_observable(observable)
            return _scale_linear_form(left, right.offset, "/", scalar_on_left=False)
    raise ModelSpecCodegenError(
        f"observable {observable.name!r} uses unsupported expression node {type(expr)!r}"
    )


def _combine_linear_forms(
    left: _LinearObservableForm,
    right: _LinearObservableForm,
    op: str,
) -> _LinearObservableForm:
    coefficients = dict(left.coefficients)
    for name, right_coefficient in right.coefficients.items():
        left_coefficient = coefficients.get(name)
        if left_coefficient is None:
            coefficients[name] = (
                right_coefficient
                if op == "+"
                else UnaryExpr(op="-", operand=right_coefficient)
            )
        else:
            coefficients[name] = BinaryExpr(
                op=op,
                left=left_coefficient,
                right=right_coefficient,
            )
    return _LinearObservableForm(
        coefficients=coefficients,
        offset=BinaryExpr(op=op, left=left.offset, right=right.offset),
    )


def _scale_linear_form(
    form: _LinearObservableForm,
    scalar: ExprNode,
    op: str,
    *,
    scalar_on_left: bool,
) -> _LinearObservableForm:
    def combine(value: ExprNode) -> ExprNode:
        if scalar_on_left:
            return BinaryExpr(op=op, left=scalar, right=value)
        return BinaryExpr(op=op, left=value, right=scalar)

    return _LinearObservableForm(
        coefficients={name: combine(value) for name, value in form.coefficients.items()},
        offset=combine(form.offset),
    )


def _is_zero_expr(expr: ExprNode) -> bool:
    if isinstance(expr, NumberExpr):
        return expr.value == 0.0
    if isinstance(expr, UnaryExpr):
        return _is_zero_expr(expr.operand)
    if isinstance(expr, BinaryExpr):
        if expr.op in {"+", "-"}:
            return _is_zero_expr(expr.left) and _is_zero_expr(expr.right)
        if expr.op == "*":
            return _is_zero_expr(expr.left) or _is_zero_expr(expr.right)
        if expr.op == "/":
            return _is_zero_expr(expr.left)
    return False


def _raise_nonlinear_observable(observable: ObservableSpec) -> None:
    raise ModelSpecCodegenError(
        f"observable {observable.name!r} = {observable.source!r} is nonlinear in states; "
        "only linear state terms with parameter-only coefficients are supported for Cs"
    )


def _render_assignment(name: str, value: str) -> str:
    compact = f"{name} = {value}"
    if "\n" not in value and len(compact) <= _GENERATED_LINE_LENGTH - len(_CONTINUATION):
        return compact
    return "\n".join(
        [
            f"{name} = (",
            _indent_text(value, _CONTINUATION),
            ")",
        ]
    )


def _render_annotated_assignment(name: str, annotation: str, value: str) -> str:
    compact = f"{name}: {annotation} = {value}"
    if "\n" not in value and len(compact) <= _GENERATED_LINE_LENGTH - len(_CONTINUATION):
        return compact
    return "\n".join(
        [
            f"{name}: {annotation} = (",
            _indent_text(value, _CONTINUATION),
            ")",
        ]
    )


def _render_call(
    function_name: str,
    args: tuple[str, ...],
    *,
    keyword_args: tuple[tuple[str, str], ...] = (),
) -> str:
    lines = [f"{function_name}("]
    for argument in args:
        lines.extend(_indent_text(_with_trailing_comma(argument), _CONTINUATION).splitlines())
    for name, value in keyword_args:
        lines.extend(
            _indent_text(
                _render_keyword_argument(name, value),
                _CONTINUATION,
            ).splitlines()
        )
    lines.append(")")
    return "\n".join(lines)


def _render_keyword_argument(name: str, value: str) -> str:
    compact = f"{name}={value},"
    if "\n" not in value and len(compact) <= _GENERATED_LINE_LENGTH - 12:
        return compact
    return "\n".join(
        [
            f"{name}=(",
            _indent_text(value, _CONTINUATION),
            "),",
        ]
    )


def _render_dict_item(key: str, value: str) -> str:
    compact = f"{key}: {value},"
    if "\n" not in value and len(compact) <= _GENERATED_LINE_LENGTH - 8:
        return compact
    return "\n".join(
        [
            f"{key}: (",
            _indent_text(value, _CONTINUATION),
            "),",
        ]
    )


def _render_dict_literal(values: Mapping[str, Any]) -> str:
    compact = repr(dict(values))
    if len(compact) <= _GENERATED_LINE_LENGTH - 16:
        return compact
    lines = ["{"]
    for key, value in values.items():
        lines.extend(
            _indent_text(
                _render_dict_item(repr(key), repr(value)),
                _CONTINUATION,
            ).splitlines()
        )
    lines.append("}")
    return "\n".join(lines)


def _render_tuple_literal(values: tuple[str, ...]) -> str:
    compact = repr(tuple(values))
    if len(compact) <= _GENERATED_LINE_LENGTH - 24:
        return compact
    lines = ["("]
    lines.extend(f"{_CONTINUATION}{value!r}," for value in values)
    lines.append(")")
    return "\n".join(lines)


def _render_nested_row(values: list[str]) -> str:
    lines = ["[", f"{_CONTINUATION}["]
    for value in values:
        lines.extend(
            _indent_text(
                _with_trailing_comma(value),
                _CONTINUATION * 2,
            ).splitlines()
        )
    lines.extend([f"{_CONTINUATION}],", "]"])
    return "\n".join(lines)


def _render_binary_source(left: str, op: str, right: str) -> str:
    compact = f"({left} {op} {right})"
    if "\n" not in left and "\n" not in right and len(compact) <= 60:
        return compact
    return "\n".join(
        [
            "(",
            _indent_text(left, _CONTINUATION),
            _indent_text(f"{op} {right}", _CONTINUATION),
            ")",
        ]
    )


def _with_trailing_comma(value: str) -> str:
    lines = value.splitlines()
    lines[-1] = f"{lines[-1]},"
    return "\n".join(lines)


def _indent_text(value: str, prefix: str) -> str:
    return "\n".join(f"{prefix}{line}" for line in value.splitlines())


def _render_expr(expr: ExprNode) -> str:
    if isinstance(expr, NumberExpr):
        return repr(float(expr.value))
    if isinstance(expr, SymbolExpr):
        if not _is_identifier(expr.name):
            raise ModelSpecCodegenError(f"invalid symbol name for code generation: {expr.name!r}")
        return f"p.{expr.name}"
    if isinstance(expr, UnaryExpr):
        operand = _render_expr(expr.operand)
        compact = f"({expr.op}{operand})"
        if "\n" not in operand and len(compact) <= 60:
            return compact
        return "\n".join(
            [
                "(",
                _indent_text(expr.op, _CONTINUATION),
                _indent_text(operand, _CONTINUATION),
                ")",
            ]
        )
    if isinstance(expr, BinaryExpr):
        return _render_binary_source(
            _render_expr(expr.left),
            expr.op,
            _render_expr(expr.right),
        )
    raise ModelSpecCodegenError(f"unsupported expression node {type(expr)!r}")


def _render_optional_volume_meta(spec: LinearModelSpec) -> str:
    return 'meta["V_unit"] = p.V_unit' if spec.units.volume is not None else ""


def _render_unit_expr(unit: str) -> str:
    parser = _UnitExprParser(_tokenize_unit(unit), unit)
    return parser.parse()


def _tokenize_unit(unit: str) -> tuple[str, ...]:
    tokens = re.findall(
        r"[A-Za-z_][A-Za-z0-9_]*|\*\*|[+-]?\d+|[*/()]",
        unit.replace(" ", ""),
    )
    if "".join(tokens) != unit.replace(" ", ""):
        raise ModelSpecCodegenError(f"unit string cannot be safely rendered: {unit!r}")
    return tuple(tokens)


class _UnitExprParser:
    def __init__(self, tokens: tuple[str, ...], source: str) -> None:
        self._tokens = tokens
        self._source = source
        self._pos = 0

    def parse(self) -> str:
        if not self._tokens:
            raise ModelSpecCodegenError("empty unit string")
        expr = self._parse_product()
        if self._peek() is not None:
            raise ModelSpecCodegenError(f"could not render full unit string {self._source!r}")
        return expr

    def _parse_product(self) -> str:
        expr = self._parse_power()
        while self._peek() in {"*", "/"}:
            op = self._advance()
            right = self._parse_power()
            expr = _render_binary_source(expr, op, right)
        return expr

    def _parse_power(self) -> str:
        expr = self._parse_atom()
        if self._peek() == "**":
            self._advance()
            exponent = self._peek()
            if exponent is None or re.match(r"^[+-]?\d+$", exponent) is None:
                raise ModelSpecCodegenError(
                    f"unit power must be an integer in {self._source!r}"
                )
            self._advance()
            expr = _render_binary_source(expr, "**", exponent)
        return expr

    def _parse_atom(self) -> str:
        token = self._peek()
        if token is None:
            raise ModelSpecCodegenError(f"unexpected end of unit string {self._source!r}")
        if token == "1":
            self._advance()
            return "1"
        if token == "(":
            self._advance()
            expr = self._parse_product()
            if self._peek() != ")":
                raise ModelSpecCodegenError(f"missing ')' in unit string {self._source!r}")
            self._advance()
            return expr
        if _is_identifier(token):
            self._advance()
            return f"ureg.{token}"
        raise ModelSpecCodegenError(f"unsafe unit token {token!r} in {self._source!r}")

    def _peek(self) -> str | None:
        if self._pos >= len(self._tokens):
            return None
        return self._tokens[self._pos]

    def _advance(self) -> str:
        token = self._tokens[self._pos]
        self._pos += 1
        return token


def generated_module_name(spec: LinearModelSpec | NonlinearModelSpec) -> str:
    """Return the module name codegen derives from ``MODEL`` for ``spec``.

    This is the stem of the file ``write_linear_model_module`` or
    ``write_nonlinear_model_module`` writes when no ``module_name`` is given.
    """

    if isinstance(spec, LinearModelSpec):
        return _resolve_module_name(spec, None)
    if isinstance(spec, NonlinearModelSpec):
        return _nl_resolve_module_name(spec, None)
    raise ModelSpecCodegenError(f"unsupported model specification type: {type(spec)!r}")


def _resolve_module_name(spec: LinearModelSpec, module_name: str | None) -> str:
    candidate = _to_snake_case(spec.model_name) if module_name is None else module_name
    if not _is_identifier(candidate) or keyword.iskeyword(candidate):
        raise ModelSpecCodegenError(f"invalid module name {candidate!r}")
    return candidate


def _params_class_name(model_name: str) -> str:
    parts = [part for part in re.split(r"_+", model_name) if part]
    if not parts:
        raise ModelSpecCodegenError(f"cannot derive Params class name from {model_name!r}")
    class_base = "".join(part[:1].upper() + part[1:] for part in parts)
    class_name = f"{class_base}Params"
    if not _is_identifier(class_name) or keyword.iskeyword(class_name):
        raise ModelSpecCodegenError(f"invalid generated Params class name {class_name!r}")
    return class_name


def _to_snake_case(name: str) -> str:
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    s2 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1)
    candidate = re.sub(r"_+", "_", s2).strip("_").lower()
    if not candidate:
        raise ModelSpecCodegenError(f"cannot derive module name from {name!r}")
    return candidate


def _is_identifier(value: str) -> bool:
    return re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", value) is not None


def _default_output_dir() -> Path:
    return Path(__file__).resolve().parents[3] / "models" / "models_py"


def _display_path(path: str | Path | None, root: str | Path | None = None) -> str:
    if path is None:
        return "<not provided>"
    value = Path(path)
    base = Path.cwd() if root is None else Path(root)
    try:
        return value.resolve().relative_to(base.resolve()).as_posix()
    except (OSError, ValueError):
        return value.as_posix()


def _provenance_lines(
    *,
    generator_name: str,
    source_path: str | Path | None,
    destination_path: str | Path | None,
    display_root: str | Path | None = None,
) -> list[str]:
    lines: list[str] = []
    for label, value in (
        ("Generated by", generator_name),
        ("Source spec", _display_path(source_path, display_root)),
        ("Destination module", _display_path(destination_path, display_root)),
    ):
        header = f"{label}: {value}"
        if len(header) <= _GENERATED_LINE_LENGTH:
            lines.append(header)
            continue
        lines.append(f"{label}:")
        lines.extend(
            wrap(
                value,
                width=_GENERATED_LINE_LENGTH - len(_CONTINUATION),
                initial_indent=_CONTINUATION,
                subsequent_indent=_CONTINUATION,
                break_long_words=True,
                break_on_hyphens=False,
            )
        )
    return lines


# NONLINEAR/HYBRID v0.1 parameterized source generation

_nl_GENERATED_LINE_LENGTH = 88
_nl_INDENT = "    "


class NonlinearModelSpecCodegenError(ValueError):
    """Raised when nonlinear or optional hybrid source generation cannot proceed."""


def generate_nonlinear_model_source(
    spec: NonlinearModelSpec,
    *,
    module_name: str | None = None,
    validate: bool = True,
    source_path: str | Path | None = None,
    destination_path: str | Path | None = None,
    display_root: str | Path | None = None,
) -> str:
    """Generate deterministic parameterized source for a nonlinear spec.

    The emitted module constructs a quantity-aware RHS and a ``NonLinModel``
    factory. Explicit HYBRID declarations additionally produce parameterized
    K/B construction, a quantity-aware g term, and a hybrid model factory.
    Nominal lowered K/B arrays are never embedded.
    """

    if not isinstance(spec, NonlinearModelSpec):
        raise NonlinearModelSpecCodegenError(
            f"expected NonlinearModelSpec, got {type(spec)!r}"
        )
    _nl_resolve_module_name(spec, module_name)
    class_name = _nl_params_class_name(spec.model_name)
    _nl_validate_generated_names(spec)
    _nl_validate_hybrid_aux_context(spec)
    lowered = lower_nonlinear_model_spec(spec, validate=validate)

    lines = [
        '"""Generated NONLINEAR model module from PyxCybSim model spec v0.1.',
        "",
        "This file was generated from a declarative NonlinearModelSpec.",
        "Edit the source .modelspec if possible, then regenerate.",
        *_provenance_lines(
            generator_name=(
                "core.models_py.specs.codegen.generate_nonlinear_model_source"
            ),
            source_path=source_path,
            destination_path=destination_path,
            display_root=display_root,
        ),
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "from dataclasses import dataclass",
        "from typing import Any, Optional, Tuple",
        "",
        "import numpy as np",
        "",
        "from core.models_py.nolinmodels import NonLinModel",
    ]
    if spec.hybrid is not None:
        lines.extend(
            [
                "from core.models_py.hybridmodels import HybridLinNLModel",
                "from core.models_py.linmodels import LinMatrices, as_float_matrix",
            ]
        )
    lines.extend(
        [
            "from core.ownSetting.units import ureg",
            "",
            "",
            "@dataclass(frozen=True)",
            f"class {class_name}:",
        ]
    )
    lines.extend(_nl_indent_lines(_nl_render_params_fields(spec)))
    lines.extend(
        [
            "",
            "",
            f"def nominal_params() -> {class_name}:",
            '    """Return a fresh nominal parameter object."""',
            f"    return {class_name}()",
            "",
            "",
            "def _is_quantity(value: Any) -> bool:",
            '    return hasattr(value, "to") and hasattr(value, "magnitude")',
            "",
            "",
            "def _to_magnitude(value: Any, unit: Any, name: str) -> float:",
            "    if _is_quantity(value):",
            "        return float(value.to(unit).magnitude)",
            "    if float(value) == 0.0:",
            "        return 0.0",
            "    if bool((1 * unit).dimensionless):",
            "        return float(value)",
            '    raise ValueError(f"{name} must carry units convertible to {unit}")',
            "",
            "",
            f"def build_rhs(p: {class_name}):",
            '    """Bind parameters and return rhs_user plus metadata."""',
            "    derivative_unit = p.A_unit / p.t_unit",
            "",
            "    def rhs_user(A: np.ndarray, t: float, u_t: Any) -> np.ndarray:",
            "        A_vec = np.asarray(A, dtype=float).reshape(-1)",
            f"        if A_vec.size != {len(spec.state_names)}:",
            "            raise ValueError(",
            f'                f"A has length {{A_vec.size}}, expected {len(spec.state_names)}"',
            "            )",
            "        _ = float(t)",
            "        if u_t is None:",
            f"            u_vec = np.zeros({len(spec.input_names)}, dtype=float)",
            "        else:",
            "            u_vec = np.asarray(u_t, dtype=float).reshape(-1)",
            f"        if u_vec.size != {len(spec.input_names)}:",
            "            raise ValueError(",
            f'                f"u_t has length {{u_vec.size}}, expected {len(spec.input_names)}"',
            "            )",
        ]
    )
    lines.extend(_nl_indent_lines(_nl_render_state_input_bindings(spec), levels=2))
    lines.extend(
        _nl_indent_lines(
            _nl_render_aux_assignments(spec, _nl_symbol_context(spec)),
            levels=2,
        )
    )
    lines.extend(_nl_indent_lines(_nl_render_rhs_array(spec), levels=2))
    lines.extend(
        [
            "",
            "    meta = {",
        ]
    )
    lines.extend(
        _nl_indent_lines(
            _nl_render_meta_items(spec, lowered.observable_units),
            levels=2,
        )
    )
    lines.extend(
        [
            "    }",
            "    return rhs_user, meta",
            "",
            "",
            f"def make_model(params: Optional[{class_name}] = None) -> NonLinModel:",
            '    """Factory returning the PyxCybSim NonLinModel wrapper."""',
            "    p = nominal_params() if params is None else params",
            "    return NonLinModel(",
            f"        name={spec.model_name!r},",
            "        params=p,",
            "        builder=build_rhs,",
            "        state_names=p.state_names,",
            "        input_names=p.input_names,",
            "        u_dim=len(p.input_names),",
            "    )",
            "",
        ]
    )
    if spec.hybrid is not None:
        lines.extend(_nl_render_hybrid_api(spec, class_name, lowered.observable_units))
    source = "\n".join(lines)
    _nl_ensure_line_lengths(source)
    return source


def write_nonlinear_model_module(
    spec: NonlinearModelSpec,
    *,
    output_dir: str | Path | None = None,
    module_name: str | None = None,
    overwrite: bool = False,
    validate: bool = True,
    source_path: str | Path | None = None,
    display_root: str | Path | None = None,
) -> Path:
    """Generate and write a nonlinear-only model module."""

    module_name_eff = _nl_resolve_module_name(spec, module_name)
    output_dir_eff = _nl_default_output_dir() if output_dir is None else Path(output_dir)
    target = output_dir_eff / f"{module_name_eff}.py"
    if target.exists() and not overwrite:
        raise NonlinearModelSpecCodegenError(
            f"refusing to overwrite existing module: {target}"
        )
    source = generate_nonlinear_model_source(
        spec,
        module_name=module_name_eff,
        validate=validate,
        source_path=source_path,
        destination_path=target,
        display_root=display_root,
    )
    output_dir_eff.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")
    return target


def generate_nonlinear_model_module_from_text(
    text: str,
    *,
    output_dir: str | Path | None = None,
    module_name: str | None = None,
    overwrite: bool = False,
) -> Path:
    """Parse nonlinear spec text and write its generated runtime module."""

    spec = parse_model_spec(text)
    if not isinstance(spec, NonlinearModelSpec):
        raise NonlinearModelSpecCodegenError(
            f"expected TYPE: nonlinear, got {type(spec)!r}"
        )
    return write_nonlinear_model_module(
        spec,
        output_dir=output_dir,
        module_name=module_name,
        overwrite=overwrite,
        validate=True,
    )


def _nl_render_params_fields(spec: NonlinearModelSpec) -> list[str]:
    lines: list[str] = []
    for parameter in spec.parameters:
        value = repr(float(parameter.value))
        if parameter.unit is not None:
            value = _nl_render_binary(value, "*", _nl_render_unit_expr(parameter.unit))
        lines.extend(_nl_render_annotated_assignment(parameter.name, "Any", value))
    lines.append("")
    lines.extend(_nl_render_annotated_assignment("t_unit", "Any", _nl_render_unit_expr(spec.units.time)))
    lines.extend(_nl_render_annotated_assignment("A_unit", "Any", _nl_render_unit_expr(spec.units.amount)))
    lines.extend(_nl_render_annotated_assignment("u_unit", "Any", _nl_render_unit_expr(spec.units.input)))
    if spec.units.volume is not None:
        lines.extend(
            _nl_render_annotated_assignment("V_unit", "Any", _nl_render_unit_expr(spec.units.volume))
        )
    if spec.units.concentration is not None:
        lines.extend(
            _nl_render_annotated_assignment(
                "C_unit",
                "Any",
                _nl_render_unit_expr(spec.units.concentration),
            )
        )
    lines.append("")
    lines.extend(
        _nl_render_annotated_assignment(
            "state_names",
            "Tuple[str, ...]",
            _nl_render_tuple(spec.state_names),
        )
    )
    lines.extend(
        _nl_render_annotated_assignment(
            "input_names",
            "Tuple[str, ...]",
            _nl_render_tuple(spec.input_names),
        )
    )
    if spec.hybrid is not None:
        lines.extend(
            _nl_render_annotated_assignment(
                "hybrid_input_names",
                "Tuple[str, ...]",
                _nl_render_tuple(spec.hybrid.input_names),
            )
        )
    lines.extend(
        _nl_render_annotated_assignment(
            "output_names",
            "Tuple[str, ...]",
            _nl_render_tuple(tuple(item.name for item in spec.observables)),
        )
    )
    return lines


def _nl_render_state_input_bindings(spec: NonlinearModelSpec) -> list[str]:
    lines = [
        f"{_nl_state_local(name)} = float(A_vec[{index}]) * p.A_unit"
        for index, name in enumerate(spec.state_names)
    ]
    lines.extend(
        f"{_nl_input_local(name)} = float(u_vec[{index}]) * p.u_unit"
        for index, name in enumerate(spec.input_names)
    )
    return lines


def _nl_render_aux_assignments(
    spec: NonlinearModelSpec,
    context: Mapping[str, str],
    *,
    names: set[str] | None = None,
) -> list[str]:
    lines: list[str] = []
    for aux in spec.aux:
        if names is not None and aux.name not in names:
            continue
        lines.extend(_nl_render_assignment(_nl_aux_local(aux.name), _nl_render_expr(aux.expr, context)))
    return lines


def _nl_render_rhs_array(spec: NonlinearModelSpec) -> list[str]:
    context = _nl_symbol_context(spec)
    lines = ["return np.array(", "    ["]
    for rhs in spec.rhs:
        call = _nl_render_call(
            "_to_magnitude",
            (_nl_render_expr(rhs.expr, context), "derivative_unit", repr(f"RHS {rhs.state}")),
        )
        lines.extend(_nl_indent_lines(_nl_with_trailing_comma(call).splitlines(), levels=2))
    lines.extend(["    ],", "    dtype=float,", ")"])
    return lines


def _nl_render_hybrid_api(
    spec: NonlinearModelSpec,
    class_name: str,
    observable_units: Mapping[str, str | None],
) -> list[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return []
    lines = [
        "",
        "",
        f"def build_hybrid(p: {class_name}):",
        '    """Build parameterized hybrid matrices and additive g term."""',
        f"    K = np.zeros(({len(spec.state_names)}, {len(spec.state_names)}), dtype=float)",
        (
            f"    B = np.zeros(({len(spec.state_names)}, "
            f"{len(hybrid.input_names)}), dtype=float)"
        ),
        "    K_unit = 1 / p.t_unit",
        "    B_unit = p.A_unit / (p.u_unit * p.t_unit)",
    ]
    lines.extend(_nl_indent_lines(_nl_render_hybrid_matrix_assignments(spec)))
    lines.extend(
        [
            '    K = as_float_matrix(K, name="K")',
            '    B = as_float_matrix(B, name="B")',
            "    derivative_unit = p.A_unit / p.t_unit",
            "",
            "    def g(A: np.ndarray, t: float, u_t: Any) -> np.ndarray:",
            "        A_vec = np.asarray(A, dtype=float).reshape(-1)",
            f"        if A_vec.size != {len(spec.state_names)}:",
            "            raise ValueError(",
            f'                f"A has length {{A_vec.size}}, expected {len(spec.state_names)}"',
            "            )",
            "        _ = float(t)",
            "        if u_t is None:",
            f"            u_vec = np.zeros({len(hybrid.input_names)}, dtype=float)",
            "        else:",
            "            u_vec = np.asarray(u_t, dtype=float).reshape(-1)",
            f"        if u_vec.size != {len(hybrid.input_names)}:",
            "            raise ValueError(",
            (
                f'                f"u_t has length {{u_vec.size}}, '
                f'expected {len(hybrid.input_names)}"'
            ),
            "            )",
        ]
    )
    context = _nl_hybrid_symbol_context(spec)
    lines.extend(_nl_indent_lines(_nl_render_hybrid_bindings(spec), levels=2))
    lines.extend(
        _nl_indent_lines(
            _nl_render_aux_assignments(
                spec,
                context,
                names=_nl_hybrid_required_aux_names(spec),
            ),
            levels=2,
        )
    )
    lines.extend(_nl_indent_lines(_nl_render_g_array(spec, context), levels=2))
    lines.extend(["", "    meta = {"])
    lines.extend(
        _nl_indent_lines(
            _nl_render_meta_items(spec, observable_units, model_kind="hybrid"),
            levels=2,
        )
    )
    lines.extend(
        [
            "        'nonlinear_input_names': p.input_names,",
            "    }",
            "    return LinMatrices(K=K, B=B, meta=meta), g",
            "",
            "",
            "def make_model_hybrid(",
            f"    params: Optional[{class_name}] = None,",
            ") -> HybridLinNLModel:",
            '    """Factory returning the PyxCybSim HybridLinNLModel wrapper."""',
            "    p = nominal_params() if params is None else params",
            "    return HybridLinNLModel(",
            f"        name={spec.model_name!r},",
            "        params=p,",
            "        builder=build_hybrid,",
            "        state_names=p.state_names,",
            "        input_names=p.hybrid_input_names,",
            "        output_names=p.output_names,",
            "    )",
            "",
        ]
    )
    return lines


def _nl_render_hybrid_matrix_assignments(spec: NonlinearModelSpec) -> list[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return []
    state_index = {name: index for index, name in enumerate(spec.state_names)}
    input_index = {name: index for index, name in enumerate(hybrid.input_names)}
    context = {parameter.name: f"p.{parameter.name}" for parameter in spec.parameters}
    lines: list[str] = []
    for entry in (*hybrid.K_entries, *hybrid.B_entries):
        row = state_index[entry.row]
        col = state_index[entry.col] if entry.matrix == "K" else input_index[entry.col]
        call = _nl_render_call(
            "_to_magnitude",
            (
                _nl_render_parameter_expr(entry, context),
                "K_unit" if entry.matrix == "K" else "B_unit",
                repr(f"{entry.matrix}[{entry.row},{entry.col}]"),
            ),
        )
        lines.extend(_nl_render_assignment(f"{entry.matrix}[{row}, {col}]", call))
    return lines


def _nl_render_parameter_expr(
    entry: MatrixEntrySpec,
    context: Mapping[str, str],
) -> str:
    try:
        return _nl_render_expr(entry.expr, context)
    except NonlinearModelSpecCodegenError as exc:
        raise NonlinearModelSpecCodegenError(
            f"{entry.matrix}[{entry.row},{entry.col}] must use parameters only: {exc}"
        ) from exc


def _nl_render_hybrid_bindings(spec: NonlinearModelSpec) -> list[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return []
    lines = [
        f"{_nl_state_local(name)} = float(A_vec[{index}]) * p.A_unit"
        for index, name in enumerate(spec.state_names)
    ]
    lines.extend(
        f"{_nl_input_local(name)} = float(u_vec[{index}]) * p.u_unit"
        for index, name in enumerate(hybrid.input_names)
    )
    return lines


def _nl_render_g_array(
    spec: NonlinearModelSpec,
    context: Mapping[str, str],
) -> list[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return []
    lines = ["return np.array(", "    ["]
    for entry in hybrid.g_entries:
        call = _nl_render_call(
            "_to_magnitude",
            (
                _nl_render_expr(entry.expr, context),
                "derivative_unit",
                repr(f"HYBRID G {entry.state}"),
            ),
        )
        lines.extend(_nl_indent_lines(_nl_with_trailing_comma(call).splitlines(), levels=2))
    lines.extend(["    ],", "    dtype=float,", ")"])
    return lines


def _nl_render_meta_items(
    spec: NonlinearModelSpec,
    observable_units: Mapping[str, str | None],
    *,
    model_kind: str = "nonlinear",
) -> list[str]:
    items: list[tuple[str, str]] = [
        ("model", repr(spec.model_name)),
        ("model_kind", repr(model_kind)),
        ("state_names", "p.state_names"),
        (
            "input_names",
            "p.hybrid_input_names" if model_kind == "hybrid" else "p.input_names",
        ),
        ("output_names", "p.output_names"),
        ("t_unit", "p.t_unit"),
        ("A_unit", "p.A_unit"),
        ("u_unit", "p.u_unit"),
        ("observable_units", _nl_render_literal_dict(dict(observable_units))),
        (
            "observable_sources",
            _nl_render_literal_dict({item.name: item.source for item in spec.observables}),
        ),
        (
            "state_constraints",
            _nl_render_literal_dict(
                {item.state: item.constraint for item in spec.state_constraints}
            ),
        ),
        ("declared_meta", _nl_render_literal_dict(dict(spec.meta))),
    ]
    if spec.hybrid is not None:
        items.append(("hybrid_input_names", "p.hybrid_input_names"))
    if spec.units.volume is not None:
        items.append(("V_unit", "p.V_unit"))
    if spec.units.concentration is not None:
        items.append(("C_unit", "p.C_unit"))
    lines: list[str] = []
    for name, value in items:
        lines.extend(_nl_render_dict_item(repr(name), value))
    return lines


def _nl_symbol_context(spec: NonlinearModelSpec) -> dict[str, str]:
    context = {parameter.name: f"p.{parameter.name}" for parameter in spec.parameters}
    context.update({name: _nl_state_local(name) for name in spec.state_names})
    context.update({name: _nl_input_local(name) for name in spec.input_names})
    context.update({aux.name: _nl_aux_local(aux.name) for aux in spec.aux})
    return context


def _nl_hybrid_symbol_context(spec: NonlinearModelSpec) -> dict[str, str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return {}
    context = {parameter.name: f"p.{parameter.name}" for parameter in spec.parameters}
    context.update({name: _nl_state_local(name) for name in spec.state_names})
    context.update({name: _nl_input_local(name) for name in hybrid.input_names})
    context.update({aux.name: _nl_aux_local(aux.name) for aux in spec.aux})
    return context


def _nl_validate_hybrid_aux_context(spec: NonlinearModelSpec) -> None:
    hybrid = spec.hybrid
    if hybrid is None:
        return
    aux_by_name = {aux.name: aux for aux in spec.aux}
    required_aux = _nl_hybrid_required_aux_names(spec)
    unavailable_inputs = set(spec.input_names) - set(hybrid.input_names)
    for name in sorted(required_aux):
        bad = sorted(iter_symbols(aux_by_name[name].expr) & unavailable_inputs)
        if bad:
            raise NonlinearModelSpecCodegenError(
                f"HYBRID G auxiliary {name!r} references unavailable nonlinear "
                f"input(s): {', '.join(bad)}"
            )


def _nl_hybrid_required_aux_names(spec: NonlinearModelSpec) -> set[str]:
    hybrid = spec.hybrid
    if hybrid is None:
        return set()
    aux_by_name = {aux.name: aux for aux in spec.aux}
    required: set[str] = set()
    pending = [
        symbol
        for entry in hybrid.g_entries
        for symbol in iter_symbols(entry.expr)
        if symbol in aux_by_name
    ]
    while pending:
        name = pending.pop()
        if name in required:
            continue
        required.add(name)
        pending.extend(
            symbol
            for symbol in iter_symbols(aux_by_name[name].expr)
            if symbol in aux_by_name
        )
    return required


def _nl_render_expr(expr: ExprNode, context: Mapping[str, str]) -> str:
    if isinstance(expr, NumberExpr):
        return repr(float(expr.value))
    if isinstance(expr, SymbolExpr):
        try:
            return context[expr.name]
        except KeyError as exc:
            raise NonlinearModelSpecCodegenError(
                f"unresolved expression symbol {expr.name!r}"
            ) from exc
    if isinstance(expr, UnaryExpr):
        return _nl_render_unary(expr.op, _nl_render_expr(expr.operand, context))
    if isinstance(expr, BinaryExpr):
        return _nl_render_binary(
            _nl_render_expr(expr.left, context),
            expr.op,
            _nl_render_expr(expr.right, context),
        )
    raise NonlinearModelSpecCodegenError(f"unsupported expression node {type(expr)!r}")


def _nl_render_assignment(name: str, value: str) -> list[str]:
    compact = f"{name} = {value}"
    if "\n" not in value and len(compact) <= 72:
        return [compact]
    return [f"{name} = (", *_nl_indent_lines(value.splitlines()), ")"]


def _nl_render_annotated_assignment(name: str, annotation: str, value: str) -> list[str]:
    compact = f"{name}: {annotation} = {value}"
    if "\n" not in value and len(compact) <= 72:
        return [compact]
    return [f"{name}: {annotation} = (", *_nl_indent_lines(value.splitlines()), ")"]


def _nl_render_call(function: str, args: tuple[str, ...]) -> str:
    lines = [f"{function}("]
    for arg in args:
        lines.extend(_nl_indent_lines(_nl_with_trailing_comma(arg).splitlines()))
    lines.append(")")
    return "\n".join(lines)


def _nl_render_binary(left: str, op: str, right: str) -> str:
    compact = f"({left} {op} {right})"
    if "\n" not in left and "\n" not in right and len(compact) <= 60:
        return compact
    return "\n".join(
        ["(", *_nl_indent_lines(left.splitlines()), *_nl_indent_lines([f"{op} {right}"]), ")"]
    )


def _nl_render_unary(op: str, operand: str) -> str:
    compact = f"({op}{operand})"
    if "\n" not in operand and len(compact) <= 60:
        return compact
    return "\n".join(["(", *_nl_indent_lines([op, *operand.splitlines()]), ")"])


def _nl_render_dict_item(key: str, value: str) -> list[str]:
    compact = f"{key}: {value},"
    if "\n" not in value and len(compact) <= 68:
        return [compact]
    return [f"{key}: (", *_nl_indent_lines(value.splitlines()), "),"]


def _nl_render_literal_dict(values: Mapping[str, object]) -> str:
    if not values:
        return "{}"
    compact = repr(dict(values))
    if len(compact) <= 52:
        return compact
    lines = ["{"]
    for key, value in values.items():
        lines.extend(_nl_indent_lines(_nl_render_dict_item(repr(key), _nl_render_literal(value))))
    lines.append("}")
    return "\n".join(lines)


def _nl_render_literal(value: object) -> str:
    rendered = repr(value)
    if not isinstance(value, str) or len(rendered) <= 52:
        return rendered
    chunks: list[str] = []
    remaining = value
    while remaining:
        chunk_length = 1
        for candidate_length in range(1, len(remaining) + 1):
            if len(repr(remaining[:candidate_length])) > 52:
                break
            chunk_length = candidate_length
        chunks.append(repr(remaining[:chunk_length]))
        remaining = remaining[chunk_length:]
    return "\n".join(["(", *_nl_indent_lines(chunks), ")"])


def _nl_render_tuple(values: tuple[str, ...]) -> str:
    compact = repr(values)
    if len(compact) <= 52:
        return compact
    return "\n".join(["(", *(f"    {value!r}," for value in values), ")"])


def _nl_with_trailing_comma(value: str) -> str:
    lines = value.splitlines()
    lines[-1] = f"{lines[-1]},"
    return "\n".join(lines)


def _nl_indent_lines(lines: list[str], *, levels: int = 1) -> list[str]:
    prefix = _nl_INDENT * levels
    return [f"{prefix}{line}" if line else "" for line in lines]


def _nl_render_unit_expr(unit: str) -> str:
    return _nl_UnitExprParser(_nl_tokenize_unit(unit), unit).parse()


def _nl_tokenize_unit(unit: str) -> tuple[str, ...]:
    compact = unit.replace(" ", "")
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\*\*|[+-]?\d+|[*/()]", compact)
    if "".join(tokens) != compact:
        raise NonlinearModelSpecCodegenError(
            f"unit string cannot be safely rendered: {unit!r}"
        )
    return tuple(tokens)


class _nl_UnitExprParser:
    def __init__(self, tokens: tuple[str, ...], source: str) -> None:
        self._tokens = tokens
        self._source = source
        self._pos = 0

    def parse(self) -> str:
        if not self._tokens:
            raise NonlinearModelSpecCodegenError("empty unit string")
        expr = self._parse_product()
        if self._peek() is not None:
            raise NonlinearModelSpecCodegenError(
                f"could not render full unit string {self._source!r}"
            )
        return expr

    def _parse_product(self) -> str:
        expr = self._parse_atom()
        while self._peek() in {"*", "/"}:
            op = self._advance()
            expr = _nl_render_binary(expr, op, self._parse_atom())
        return expr

    def _parse_atom(self) -> str:
        token = self._peek()
        if token is None:
            raise NonlinearModelSpecCodegenError(
                f"unexpected end of unit string {self._source!r}"
            )
        if token == "1":
            self._advance()
            return "1"
        if token == "(":
            self._advance()
            expr = self._parse_product()
            if self._peek() != ")":
                raise NonlinearModelSpecCodegenError(
                    f"missing ')' in unit string {self._source!r}"
                )
            self._advance()
            return expr
        if _nl_is_identifier(token):
            self._advance()
            return f"ureg.{token}"
        raise NonlinearModelSpecCodegenError(
            f"unsafe unit token {token!r} in {self._source!r}"
        )

    def _peek(self) -> str | None:
        return None if self._pos >= len(self._tokens) else self._tokens[self._pos]

    def _advance(self) -> str:
        token = self._tokens[self._pos]
        self._pos += 1
        return token


def _nl_resolve_module_name(spec: NonlinearModelSpec, module_name: str | None) -> str:
    candidate = _nl_to_snake_case(spec.model_name) if module_name is None else module_name
    if not _nl_is_identifier(candidate) or keyword.iskeyword(candidate):
        raise NonlinearModelSpecCodegenError(f"invalid module name {candidate!r}")
    return candidate


def _nl_params_class_name(model_name: str) -> str:
    if not _nl_is_identifier(model_name) or keyword.iskeyword(model_name):
        raise NonlinearModelSpecCodegenError(f"invalid model name {model_name!r}")
    return f"{model_name}Params"


def _nl_validate_generated_names(spec: NonlinearModelSpec) -> None:
    reserved = {
        "t_unit",
        "A_unit",
        "u_unit",
        "V_unit",
        "C_unit",
        "state_names",
        "input_names",
        "hybrid_input_names",
        "output_names",
    }
    collisions = sorted(reserved & {parameter.name for parameter in spec.parameters})
    if collisions:
        raise NonlinearModelSpecCodegenError(
            f"parameter name(s) collide with generated fields: {', '.join(collisions)}"
        )


def _nl_state_local(name: str) -> str:
    return f"_state_{name}"


def _nl_input_local(name: str) -> str:
    return f"_input_{name}"


def _nl_aux_local(name: str) -> str:
    return f"_aux_{name}"


def _nl_to_snake_case(name: str) -> str:
    first = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    second = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first)
    candidate = re.sub(r"_+", "_", second).strip("_").lower()
    if not candidate:
        raise NonlinearModelSpecCodegenError(f"cannot derive module name from {name!r}")
    return candidate


def _nl_is_identifier(value: str) -> bool:
    return re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", value) is not None


def _nl_ensure_line_lengths(source: str) -> None:
    long_lines = [(number, len(line)) for number, line in enumerate(source.splitlines(), 1)
                  if len(line) > _nl_GENERATED_LINE_LENGTH]
    if long_lines:
        raise NonlinearModelSpecCodegenError(
            f"generated source contains lines longer than {_nl_GENERATED_LINE_LENGTH}: "
            f"{long_lines}"
        )


def _nl_default_output_dir() -> Path:
    return Path(__file__).resolve().parents[3] / "models" / "models_py"

"""Python source generation for declarative LINEAR model specifications v0.1.

Code generation is the step after parsing, validation, and lowering. It emits a
parameterized Python model module that follows the existing PyxCybSim LTI
pattern: frozen parameter dataclass, ``nominal_params()``,
``build_matrices(params) -> LinMatrices``, and ``make_model(...) -> LinModel``.

This module generates source text and can write it to ``core/models_py/models``,
but it does not import the generated module, register it in package
``__init__`` files, create notebooks, create scenarios, or integrate with
datasets or metrics. Nonlinear code generation is intentionally out of scope.
"""

from __future__ import annotations

import keyword
import re
from pathlib import Path
from textwrap import indent
from typing import Any

from .expressions import BinaryExpr, ExprNode, NumberExpr, SymbolExpr, UnaryExpr
from .ir import LinearModelSpec, LinearVariantSpec, MatrixEntrySpec
from .lowering import lower_linear_model_spec
from .parser import parse_model_spec


class ModelSpecCodegenError(ValueError):
    """Raised when LINEAR model code generation cannot proceed.

    Codegen errors cover invalid or unsafe module/class names, unsupported unit
    strings for safe ``ureg`` rendering, overwrite protection, and unexpected IR
    shapes. They do not represent parser, validation, simulation, notebook, or
    metric failures. Generated modules target the LinModel/LinMatrices interface
    but this codegen layer itself stays separate from runtime model
    instantiation.
    """


def generate_linear_model_source(
    spec: LinearModelSpec,
    *,
    module_name: str | None = None,
    validate: bool = True,
) -> str:
    """Generate deterministic Python source for a LINEAR model spec.

    The emitted module is parameterized: K/B entries are recomputed from the
    supplied params object each time ``build_matrices`` runs, rather than being
    hard-coded from nominal lowered constants. The generated source imports
    NumPy, LinMatrices, LinModel, and ``ureg`` because the generated module is a
    runtime model-definition module.

    This function is separate from parsing, validation, and numeric lowering:
    it calls the lowering layer to verify/collect metadata, then emits source.
    It does not write files, update package registries, generate notebooks,
    support nonlinear specs, or connect to scenarios/datasets/metrics.
    """

    if not isinstance(spec, LinearModelSpec):
        raise ModelSpecCodegenError(f"expected LinearModelSpec, got {type(spec)!r}")

    lowered = lower_linear_model_spec(spec, validate=validate)
    module_name_eff = _resolve_module_name(spec, module_name)
    class_name = _params_class_name(spec.model_name)
    output_names = tuple(lowered.extended.observable_units)

    source = f'''"""Generated LINEAR model module from PyxCybSim model spec v0.1.

This file was generated from a declarative LinearModelSpec.
Edit the source .modelspec if possible, then regenerate.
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
            state_names=p.state_names_core,
            input_names=p.input_names_core,
            observable_units={dict(lowered.core.observable_units)!r},
        ),
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
        observable_units={dict(lowered.extended.observable_units)!r},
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
        output_names={output_names!r},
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
) -> Path:
    """Generate and write a Python module for a LINEAR model spec.

    By default the file is written under ``core/models_py/models`` for normal
    development use. Tests and tooling can pass a temporary ``output_dir`` to
    avoid repository changes. Existing files are protected unless
    ``overwrite=True`` is explicitly supplied.

    The generated module is parameterized and targets the existing
    LinModel/LinMatrices interface. This function does not update
    ``core.models_py.models.__init__``, perform package registration, generate
    notebooks, or support nonlinear specifications.
    """

    module_name_eff = _resolve_module_name(spec, module_name)
    output_dir_eff = _default_output_dir() if output_dir is None else Path(output_dir)
    target = output_dir_eff / f"{module_name_eff}.py"
    if target.exists() and not overwrite:
        raise ModelSpecCodegenError(f"refusing to overwrite existing module: {target}")
    source = generate_linear_model_source(spec, module_name=module_name_eff, validate=validate)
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
            lines.append(f"{parameter.name}: float = {parameter.value!r}")
        else:
            lines.append(
                f"{parameter.name}: Any = {parameter.value!r} * {_render_unit_expr(parameter.unit)}"
            )
    lines.extend(
        [
            "",
            f"t_unit: Any = {_render_unit_expr(spec.units.time)}",
            f"A_unit: Any = {_render_unit_expr(spec.units.amount)}",
            f"u_unit: Any = {_render_unit_expr(spec.units.input)}",
        ]
    )
    if spec.units.volume is not None:
        lines.append(f"V_unit: Any = {_render_unit_expr(spec.units.volume)}")
    lines.extend(
        [
            "",
            f"state_names_core: Tuple[str, ...] = {_tuple_literal(spec.core.state_names)}",
            f"state_names_ext: Tuple[str, ...] = {_tuple_literal(spec.extended.state_names)}",
            f"input_names_core: Tuple[str, ...] = {_tuple_literal(spec.core.input_names)}",
            f"input_names_ext: Tuple[str, ...] = {_tuple_literal(spec.extended.input_names)}",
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
            f"{matrix_name}[{row}, {col}] = _to_magnitude({expr_source}, {unit_name}, {label!r})"
        )
    return "\n".join(lines)


def _render_expr(expr: ExprNode) -> str:
    if isinstance(expr, NumberExpr):
        return repr(float(expr.value))
    if isinstance(expr, SymbolExpr):
        if not _is_identifier(expr.name):
            raise ModelSpecCodegenError(f"invalid symbol name for code generation: {expr.name!r}")
        return f"p.{expr.name}"
    if isinstance(expr, UnaryExpr):
        return f"({expr.op}{_render_expr(expr.operand)})"
    if isinstance(expr, BinaryExpr):
        return f"({_render_expr(expr.left)} {expr.op} {_render_expr(expr.right)})"
    raise ModelSpecCodegenError(f"unsupported expression node {type(expr)!r}")


def _render_optional_volume_meta(spec: LinearModelSpec) -> str:
    return 'meta["V_unit"] = p.V_unit' if spec.units.volume is not None else ""


def _render_unit_expr(unit: str) -> str:
    parser = _UnitExprParser(_tokenize_unit(unit), unit)
    return parser.parse()


def _tokenize_unit(unit: str) -> tuple[str, ...]:
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|1|[*/()]", unit.replace(" ", ""))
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
        expr = self._parse_atom()
        while self._peek() in {"*", "/"}:
            op = self._advance()
            right = self._parse_atom()
            expr = f"({expr} {op} {right})"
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
            return f"({expr})"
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


def _tuple_literal(values: tuple[str, ...]) -> str:
    return repr(tuple(values))


def _default_output_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "models"

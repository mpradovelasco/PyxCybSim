"""Materialize external expression-input declarations as inert table files.

This module samples already lowered external expression-input declarations and
writes Modelica-compatible table artifacts. It does not bind wrapper
parameters, construct runtime requests, or execute OpenModelica.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

from core.models_mo.om_external_runner import OMExternalCaseSpec
from core.models_mo.om_input_trajectories import (
    OMInputTrajectory,
    OMInputTrajectoryError,
    OMInputTrajectoryFile,
    OMInputTrajectoryFileOwnership,
    OMInputTrajectoryTableFormat,
    build_om_input_trajectory_parameter_overrides,
    prepare_om_input_trajectory_files,
)
from core.models_mo.om_wrapper_registry import (
    OMWrapperRegistry,
    OMWrapperRegistryError,
    OMWrapperSpec,
    default_om_wrapper_registry,
)
from core.ownSetting.units import Q_, is_quantity, ureg

from .external_execution import (
    ExperimentSpecExternalExecutionError,
    LoweredExternalExperiment,
    LoweredExternalInputTrajectorySpec,
)
from .expressions import (
    ExperimentSpecExpressionError,
    ExprNode,
    QuantityExpr,
    SymbolExpr,
    evaluate_scalar_expr,
    parse_expr,
)
from .ir import ExternalBackendKind


@dataclass(frozen=True)
class MaterializedExternalInputTrajectory:
    """One sampled external expression input and its prepared table artifact."""

    target: str
    expression_source: str
    referenced_names: tuple[str, ...]
    source_time_values: tuple[float, ...]
    table_time_values: tuple[float, ...]
    values: tuple[float, ...]
    source_time_unit: str
    table_time_unit: str
    value_unit: str
    wrapper_spec_id: str | None
    trajectory: OMInputTrajectory
    table_file: OMInputTrajectoryFile
    binding: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "referenced_names", tuple(self.referenced_names))
        object.__setattr__(self, "source_time_values", tuple(self.source_time_values))
        object.__setattr__(self, "table_time_values", tuple(self.table_time_values))
        object.__setattr__(self, "values", tuple(self.values))
        object.__setattr__(self, "binding", MappingProxyType(dict(self.binding)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class BoundExternalInputTrajectoryOMCase:
    """Direct OM wrapper-bound case built from materialized table artifacts."""

    case: OMExternalCaseSpec
    materialized: tuple[MaterializedExternalInputTrajectory, ...]
    parameter_overrides: Mapping[str, str] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "materialized", tuple(self.materialized))
        object.__setattr__(
            self,
            "parameter_overrides",
            MappingProxyType(dict(self.parameter_overrides)),
        )
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


def materialize_external_input_trajectory_tables(
    lowered: LoweredExternalExperiment,
    *,
    directory: str | Path,
    case_id: str | None = None,
    case_index: int | None = None,
    file_stem: str | None = None,
    ownership: OMInputTrajectoryFileOwnership = "caller_owned",
    table_format: OMInputTrajectoryTableFormat = "modelica_text",
) -> tuple[MaterializedExternalInputTrajectory, ...]:
    """Sample lowered external expression inputs and write table artifacts.

    The materialized tables remain inert. This helper deliberately stops before
    preparing Direct OM wrapper parameter overrides or runtime requests.
    """

    if not isinstance(lowered, LoweredExternalExperiment):
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory materialization requires a LoweredExternalExperiment."
        )
    if table_format != "modelica_text":
        raise ExperimentSpecExternalExecutionError(
            "External expression input materialization currently writes only modelica_text tables."
        )
    if not lowered.input_trajectories:
        return ()

    source_times = _source_simulation_grid(lowered)
    source_time_unit = lowered.runtime.time_unit or "s"
    table_time_unit = "s"
    table_times = tuple(
        _convert_time_value(value, source_unit=source_time_unit, target_unit=table_time_unit)
        for value in source_times
    )

    materialized: list[MaterializedExternalInputTrajectory] = []
    for trajectory in lowered.input_trajectories:
        values, value_unit = _sample_trajectory_values(
            trajectory,
            source_times=source_times,
            source_time_unit=source_time_unit,
        )
        om_trajectory = _to_om_input_trajectory(
            trajectory,
            source_times=source_times,
            table_times=table_times,
            values=values,
            source_time_unit=source_time_unit,
            table_time_unit=table_time_unit,
            value_unit=value_unit,
            lowered=lowered,
        )
        files = prepare_om_input_trajectory_files(
            (om_trajectory,),
            directory=directory,
            case_id=case_id or lowered.spec.name,
            case_index=case_index,
            file_stem=file_stem,
            start_time=table_times[0],
            stop_time=table_times[-1],
            ownership=ownership,
            table_format=table_format,
        )
        table_file = files[0]
        binding = {
            **dict(trajectory.binding),
            "table_materialized": True,
            "table_file_path": str(table_file.path),
            "table_format": table_file.table_format,
            "runtime_binding_prepared": False,
            "parameter_overrides_prepared": False,
        }
        materialized.append(
            MaterializedExternalInputTrajectory(
                target=trajectory.target,
                expression_source=trajectory.expression_source,
                referenced_names=trajectory.referenced_names,
                source_time_values=source_times,
                table_time_values=table_times,
                values=values,
                source_time_unit=source_time_unit,
                table_time_unit=table_time_unit,
                value_unit=value_unit,
                wrapper_spec_id=trajectory.wrapper_spec_id,
                trajectory=om_trajectory,
                table_file=table_file,
                binding=binding,
                provenance={
                    **dict(trajectory.provenance),
                    "lowering_phase": "External Layer vNext Phase X5",
                    "materialization_phase": "External Layer vNext Phase X5",
                    "expression_evaluated": True,
                    "table_materialized": True,
                    "table_format": table_file.table_format,
                    "table_file_path": str(table_file.path),
                    "table_name": table_file.table_name,
                    "source_time_unit": source_time_unit,
                    "table_time_unit": table_time_unit,
                    "value_unit": value_unit,
                    "source_time_values": list(source_times),
                    "table_time_values": list(table_times),
                    "sample_count": len(values),
                    "direct_om_parameter_overrides_prepared": False,
                    "runtime_binding_prepared": False,
                    "backend_runtime_invoked": False,
                },
            )
        )
    return tuple(materialized)


def bind_materialized_external_input_trajectory_tables_to_om_case(
    lowered: LoweredExternalExperiment,
    materialized: Sequence[MaterializedExternalInputTrajectory],
    *,
    case_id: str | None = None,
    working_directory: str | Path | None = None,
    result_file_stem: str | None = None,
    registry: OMWrapperRegistry | None = None,
) -> BoundExternalInputTrajectoryOMCase:
    """Bind materialized expression-input tables to an explicit OM wrapper case.

    This Phase X6 helper consumes caller-owned table artifacts prepared by
    :func:`materialize_external_input_trajectory_tables` and maps their
    file/table names into Direct OM wrapper parameter overrides. It constructs
    a request-ready ``OMExternalCaseSpec`` but does not execute OpenModelica.
    """

    if not isinstance(lowered, LoweredExternalExperiment):
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory binding requires a LoweredExternalExperiment."
        )
    if lowered.model.backend is not ExternalBackendKind.OPENMODELICA:
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory table binding is currently supported only "
            "for Direct OM/OpenModelica external specs."
        )
    materialized_tuple = _coerce_materialized_trajectories(materialized)
    if not materialized_tuple:
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory table binding requires materialized tables."
        )
    lowered_targets = tuple(item.target for item in lowered.input_trajectories)
    materialized_targets = tuple(item.target for item in materialized_tuple)
    if materialized_targets != lowered_targets:
        raise ExperimentSpecExternalExecutionError(
            "Materialized external input trajectories do not match the lowered "
            "declaration order: "
            f"{materialized_targets!r} != {lowered_targets!r}."
        )

    registry = registry or default_om_wrapper_registry()
    wrapper_spec = _require_single_explicit_table_wrapper(
        materialized_tuple,
        registry=registry,
    )
    table_files = tuple(item.table_file for item in materialized_tuple)
    parameter_overrides = build_om_input_trajectory_parameter_overrides(table_files)
    collisions = sorted(
        set(lowered.runtime.parameter_overrides).intersection(parameter_overrides)
    )
    if collisions:
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory wrapper parameter override(s) collide with "
            "EXTERNAL_RUNTIME parameters: " + ", ".join(collisions)
        )

    wrapper_metadata = wrapper_spec.to_metadata()
    materialized_metadata = [
        _materialized_input_metadata(item) for item in materialized_tuple
    ]
    simulated_modelica_class = wrapper_spec.simulated_modelica_class
    if simulated_modelica_class is None:
        raise ExperimentSpecExternalExecutionError(
            f"Wrapper spec {wrapper_spec.spec_id!r} does not declare a simulated class."
        )
    runtime = lowered.runtime
    resolved_case_id = case_id or lowered.spec.name
    case_metadata = {
        **dict(runtime.metadata),
        "ID": resolved_case_id,
        "case_id": resolved_case_id,
        "external_input_trajectory_binding_phase": "External Layer vNext Phase X6",
        "external_input_trajectories_bound": True,
        "original_modelica_class": wrapper_spec.original_modelica_class,
        "declared_modelica_class": lowered.model.model_class,
        "simulated_modelica_class": simulated_modelica_class,
        "wrapper_spec_id": wrapper_spec.spec_id,
        "wrapper_class": wrapper_spec.wrapper_class,
        "wrapper_source_path": wrapper_metadata["wrapper_source_path"],
        "materialized_input_trajectories": materialized_metadata,
        "input_trajectory_parameter_overrides": dict(parameter_overrides),
    }
    case_provenance = {
        **dict(lowered.provenance),
        "binding_phase": "External Layer vNext Phase X6",
        "external_input_trajectory_runtime_binding_prepared": True,
        "backend_runtime_invoked": False,
        "original_modelica_class": wrapper_spec.original_modelica_class,
        "declared_modelica_class": lowered.model.model_class,
        "simulated_modelica_class": simulated_modelica_class,
        "wrapper_spec_id": wrapper_spec.spec_id,
        "wrapper_class": wrapper_spec.wrapper_class,
        "wrapper_source_path": wrapper_metadata["wrapper_source_path"],
        "table_files": [item["table_file"] for item in materialized_metadata],
        "input_trajectory_parameter_overrides": dict(parameter_overrides),
        "modelica_source_modified": False,
        "generated_modelica_source": False,
    }
    case = OMExternalCaseSpec(
        case_id=resolved_case_id,
        modelica_class=simulated_modelica_class,
        variables=tuple(variable.as_om_variable_request() for variable in lowered.variables),
        start_time=runtime.start_time,
        stop_time=runtime.stop_time,
        number_of_intervals=runtime.number_of_intervals,
        output_interval=None
        if runtime.number_of_intervals is not None
        else runtime.output_interval,
        time_unit=runtime.time_unit,
        parameter_overrides=dict(runtime.parameter_overrides),
        start_value_overrides=dict(runtime.start_value_overrides),
        backend_options=dict(runtime.backend_options),
        working_directory=working_directory or runtime.working_directory,
        result_file_stem=result_file_stem or runtime.result_file,
        cleanup_policy=_external_cleanup_policy(runtime.cleanup_policy),
        cybsim_package=lowered.model.package_path or wrapper_spec.wrapper_source_path,
        query_variable_metadata=runtime.query_variable_metadata,
        label=lowered.model.model_id or simulated_modelica_class,
        metadata=case_metadata,
        provenance=case_provenance,
        input_trajectory_files=table_files,
        input_trajectory_table_format="modelica_text",
        wrapper_spec_id=wrapper_spec.spec_id,
    )
    return BoundExternalInputTrajectoryOMCase(
        case=case,
        materialized=materialized_tuple,
        parameter_overrides=parameter_overrides,
        metadata=case_metadata,
        provenance=case_provenance,
    )


def _source_simulation_grid(lowered: LoweredExternalExperiment) -> tuple[float, ...]:
    runtime = lowered.runtime
    start = _finite_float(runtime.start_time, "EXTERNAL_RUNTIME start_time")
    stop = _finite_float(runtime.stop_time, "EXTERNAL_RUNTIME stop_time")
    if stop < start:
        raise ExperimentSpecExternalExecutionError(
            "EXTERNAL_RUNTIME stop_time must be greater than or equal to start_time."
        )
    if runtime.number_of_intervals is not None:
        intervals = int(runtime.number_of_intervals)
        if intervals < 0:
            raise ExperimentSpecExternalExecutionError(
                "EXTERNAL_RUNTIME number_of_intervals must be non-negative."
            )
        if intervals == 0:
            if stop != start:
                raise ExperimentSpecExternalExecutionError(
                    "EXTERNAL_RUNTIME number_of_intervals=0 requires start_time == stop_time."
                )
            return (start,)
        step = (stop - start) / float(intervals)
        return tuple(start + index * step for index in range(intervals)) + (stop,)
    if runtime.output_interval is not None:
        interval = _finite_float(runtime.output_interval, "EXTERNAL_RUNTIME output_interval")
        if interval <= 0.0:
            raise ExperimentSpecExternalExecutionError(
                "EXTERNAL_RUNTIME output_interval must be positive."
            )
        duration = stop - start
        intervals = int(round(duration / interval))
        if intervals < 1:
            raise ExperimentSpecExternalExecutionError(
                "EXTERNAL_RUNTIME output_interval is larger than the requested duration."
            )
        if abs(intervals * interval - duration) > max(1e-12, abs(duration) * 1e-9):
            raise ExperimentSpecExternalExecutionError(
                "EXTERNAL_RUNTIME output_interval must divide stop_time - start_time."
            )
        return tuple(start + index * interval for index in range(intervals)) + (stop,)
    raise ExperimentSpecExternalExecutionError(
        "External input trajectory materialization requires number_of_intervals or output_interval."
    )


def _sample_trajectory_values(
    trajectory: LoweredExternalInputTrajectorySpec,
    *,
    source_times: Sequence[float],
    source_time_unit: str,
) -> tuple[tuple[float, ...], str]:
    expr = _parse_materialization_expression(trajectory.expression_source)
    quantity_units = _quantity_unit_namespace(expr)
    symbol_units = _symbol_unit_namespace(expr)
    values: list[float] = []
    value_unit: str | None = trajectory.source_unit
    target_unit = ureg.parse_units(trajectory.source_unit) if trajectory.source_unit else None

    for time_value in source_times:
        namespace: dict[str, Any] = {
            **symbol_units,
            "pi": math.pi,
            "time": Q_(time_value, source_time_unit),
        }
        try:
            evaluated = evaluate_scalar_expr(
                expr,
                namespace,
                unit_namespace=quantity_units,
            )
        except ExperimentSpecExpressionError as exc:
            raise ExperimentSpecExternalExecutionError(
                f"Could not evaluate external input trajectory {trajectory.target!r}: {exc}"
            ) from exc
        magnitude, resolved_unit = _value_magnitude(
            evaluated,
            target_unit=target_unit,
            target_unit_text=trajectory.source_unit,
            target=trajectory.target,
        )
        values.append(magnitude)
        if value_unit is None:
            value_unit = resolved_unit

    return tuple(_finite_float(value, f"sampled value for {trajectory.target!r}") for value in values), (
        value_unit or "dimensionless"
    )


def _to_om_input_trajectory(
    trajectory: LoweredExternalInputTrajectorySpec,
    *,
    source_times: Sequence[float],
    table_times: Sequence[float],
    values: Sequence[float],
    source_time_unit: str,
    table_time_unit: str,
    value_unit: str,
    lowered: LoweredExternalExperiment,
) -> OMInputTrajectory:
    binding = dict(trajectory.binding)
    file_parameter_name = binding.get("file_parameter_name")
    table_name_parameter_name = binding.get("table_name_parameter_name")
    table_name = binding.get("table_name") or trajectory.target
    modelica_binding = file_parameter_name or trajectory.target
    try:
        return OMInputTrajectory(
            trajectory_id=trajectory.target,
            modelica_binding=str(modelica_binding),
            time_values=tuple(table_times),
            values=tuple(values),
            interpolation=trajectory.interpolation,  # type: ignore[arg-type]
            extrapolation=trajectory.extrapolation,  # type: ignore[arg-type]
            time_unit=table_time_unit,
            value_unit=value_unit,
            unit_source="request" if trajectory.source_unit else "metadata",
            table_name=str(table_name),
            file_parameter_name=str(file_parameter_name) if file_parameter_name else None,
            table_name_parameter_name=(
                str(table_name_parameter_name) if table_name_parameter_name else None
            ),
            metadata={
                **dict(trajectory.metadata),
                "source": "external_experimentspec_input_trajectory",
                "target": trajectory.target,
                "expression_source": trajectory.expression_source,
                "source_time_unit": source_time_unit,
                "table_time_unit": table_time_unit,
                "source_time_values": list(source_times),
                "simulated_modelica_class": binding.get("simulated_modelica_class"),
                "wrapper_class": binding.get("wrapper_class"),
                "wrapper_spec_id": trajectory.wrapper_spec_id,
            },
            provenance={
                **dict(trajectory.provenance),
                "experimentspec_name": lowered.spec.name,
                "experimentspec_version": lowered.spec.version,
                "phase": "External Layer vNext Phase X5",
                "expression_evaluated": True,
                "table_materialized": True,
                "table_time_unit": table_time_unit,
                "source_time_unit": source_time_unit,
                "source_time_values": list(source_times),
                "runtime_binding_prepared": False,
                "direct_om_parameter_overrides_prepared": False,
                "backend_runtime_invoked": False,
                "original_modelica_class": binding.get("wrapper_original_modelica_class"),
                "simulated_modelica_class": binding.get("simulated_modelica_class"),
                "wrapper_class": binding.get("wrapper_class"),
                "wrapper_source_path": binding.get("wrapper_source_path"),
            },
        )
    except OMInputTrajectoryError as exc:
        raise ExperimentSpecExternalExecutionError(
            f"Could not build external input trajectory table contract for {trajectory.target!r}: {exc}"
        ) from exc


def _parse_materialization_expression(source: str) -> ExprNode:
    try:
        return parse_expr(source.replace("^", "**"))
    except ExperimentSpecExpressionError as exc:
        raise ExperimentSpecExternalExecutionError(
            f"External input trajectory expression is invalid during materialization: {exc}"
        ) from exc


def _quantity_unit_namespace(expr: ExprNode) -> dict[str, Any]:
    units: dict[str, Any] = {}

    def visit(node: ExprNode) -> None:
        if isinstance(node, QuantityExpr):
            units.setdefault(node.unit, ureg.parse_units(node.unit))
            return
        for child in _children(node):
            visit(child)

    visit(expr)
    return units


def _symbol_unit_namespace(expr: ExprNode) -> dict[str, Any]:
    units: dict[str, Any] = {}

    def visit(node: ExprNode) -> None:
        if isinstance(node, SymbolExpr):
            if node.name not in {"time", "pi"}:
                try:
                    units[node.name] = ureg.parse_units(node.name)
                except Exception:
                    pass
            return
        for child in _children(node):
            visit(child)

    visit(expr)
    return units


def _children(node: ExprNode) -> tuple[ExprNode, ...]:
    return tuple(
        child
        for child in (
            getattr(node, "operand", None),
            getattr(node, "left", None),
            getattr(node, "right", None),
        )
        if isinstance(child, ExprNode)
    ) + tuple(getattr(node, "args", ()))


def _value_magnitude(
    value: Any,
    *,
    target_unit: Any | None,
    target_unit_text: str | None,
    target: str,
) -> tuple[float, str]:
    if target_unit is not None:
        if is_quantity(value):
            return _finite_float(value.to(target_unit).magnitude, f"value for {target!r}"), target_unit_text or str(target_unit)
        if bool((1.0 * target_unit).dimensionless):
            return _finite_float(value, f"value for {target!r}"), target_unit_text or "dimensionless"
        raise ExperimentSpecExternalExecutionError(
            f"External input trajectory {target!r} evaluated to a unitless value but "
            f"declares source unit {target_unit_text!r}."
        )
    if is_quantity(value):
        return _finite_float(value.magnitude, f"value for {target!r}"), str(value.units)
    return _finite_float(value, f"value for {target!r}"), "dimensionless"


def _convert_time_value(value: float, *, source_unit: str, target_unit: str) -> float:
    try:
        return _finite_float(Q_(value, source_unit).to(target_unit).magnitude, "table time")
    except Exception as exc:
        raise ExperimentSpecExternalExecutionError(
            f"Could not convert external input trajectory time from {source_unit!r} "
            f"to {target_unit!r}: {exc}"
        ) from exc


def _finite_float(value: Any, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ExperimentSpecExternalExecutionError(f"{label} must be a finite number.") from exc
    if not math.isfinite(result):
        raise ExperimentSpecExternalExecutionError(f"{label} must be finite.")
    return result


def _coerce_materialized_trajectories(
    materialized: Sequence[MaterializedExternalInputTrajectory],
) -> tuple[MaterializedExternalInputTrajectory, ...]:
    if isinstance(materialized, MaterializedExternalInputTrajectory):
        raise ExperimentSpecExternalExecutionError(
            "materialized must be a sequence of MaterializedExternalInputTrajectory objects."
        )
    try:
        materialized_tuple = tuple(materialized)
    except TypeError as exc:
        raise ExperimentSpecExternalExecutionError(
            "materialized must be a sequence of MaterializedExternalInputTrajectory objects."
        ) from exc
    for item in materialized_tuple:
        if not isinstance(item, MaterializedExternalInputTrajectory):
            raise ExperimentSpecExternalExecutionError(
                "materialized must contain only MaterializedExternalInputTrajectory objects."
            )
    return materialized_tuple


def _require_single_explicit_table_wrapper(
    materialized: Sequence[MaterializedExternalInputTrajectory],
    *,
    registry: OMWrapperRegistry,
) -> OMWrapperSpec:
    wrapper_ids = {
        item.wrapper_spec_id or item.binding.get("wrapper_spec_id")
        for item in materialized
    }
    if None in wrapper_ids or "" in wrapper_ids:
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory table binding requires an explicit wrapper_spec_id."
        )
    if len(wrapper_ids) != 1:
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory table binding currently supports one "
            "explicit wrapper spec per Direct OM case."
        )
    wrapper_id = str(next(iter(wrapper_ids)))
    try:
        wrapper_spec = registry.require(wrapper_id)
    except OMWrapperRegistryError as exc:
        raise ExperimentSpecExternalExecutionError(str(exc)) from exc
    if wrapper_spec.binding_kind != "explicit_table_file_wrapper":
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory tables require an explicit_table_file_wrapper "
            f"spec; got {wrapper_spec.binding_kind!r}."
        )
    if wrapper_spec.table_source_type != "combitimetable":
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory tables currently require a CombiTimeTable wrapper."
        )
    for item in materialized:
        _validate_materialized_table_against_wrapper(item, wrapper_spec)
    return wrapper_spec


def _validate_materialized_table_against_wrapper(
    materialized: MaterializedExternalInputTrajectory,
    wrapper_spec: OMWrapperSpec,
) -> None:
    table_file = materialized.table_file
    if table_file.table_format != "modelica_text":
        raise ExperimentSpecExternalExecutionError(
            "External input trajectory runtime binding requires modelica_text table files."
        )
    if not table_file.path.is_file():
        raise ExperimentSpecExternalExecutionError(
            f"Materialized external input trajectory table does not exist: {table_file.path}."
        )
    if table_file.file_parameter_name != wrapper_spec.file_parameter_name:
        raise ExperimentSpecExternalExecutionError(
            "Materialized table file parameter does not match wrapper spec: "
            f"{table_file.file_parameter_name!r} != {wrapper_spec.file_parameter_name!r}."
        )
    if table_file.table_name_parameter_name != wrapper_spec.table_name_parameter_name:
        raise ExperimentSpecExternalExecutionError(
            "Materialized table-name parameter does not match wrapper spec: "
            f"{table_file.table_name_parameter_name!r} != "
            f"{wrapper_spec.table_name_parameter_name!r}."
        )
    if wrapper_spec.table_name is not None and table_file.table_name != wrapper_spec.table_name:
        raise ExperimentSpecExternalExecutionError(
            "Materialized table name does not match wrapper spec: "
            f"{table_file.table_name!r} != {wrapper_spec.table_name!r}."
        )
    if table_file.interpolation != wrapper_spec.interpolation:
        raise ExperimentSpecExternalExecutionError(
            "Materialized table interpolation does not match wrapper spec: "
            f"{table_file.interpolation!r} != {wrapper_spec.interpolation!r}."
        )
    if table_file.extrapolation != wrapper_spec.extrapolation:
        raise ExperimentSpecExternalExecutionError(
            "Materialized table extrapolation does not match wrapper spec: "
            f"{table_file.extrapolation!r} != {wrapper_spec.extrapolation!r}."
        )


def _materialized_input_metadata(
    materialized: MaterializedExternalInputTrajectory,
) -> dict[str, Any]:
    return {
        "target": materialized.target,
        "expression_source": materialized.expression_source,
        "referenced_names": list(materialized.referenced_names),
        "source_time_unit": materialized.source_time_unit,
        "table_time_unit": materialized.table_time_unit,
        "value_unit": materialized.value_unit,
        "wrapper_spec_id": materialized.wrapper_spec_id,
        "table_file": materialized.table_file.to_metadata(),
        "sample_count": len(materialized.values),
        "source_time_values": list(materialized.source_time_values),
        "table_time_values": list(materialized.table_time_values),
    }


def _external_cleanup_policy(value: str | None) -> str:
    if value in {"preserve", "runtime_temporary"}:
        return value
    return "preserve"


__all__ = [
    "BoundExternalInputTrajectoryOMCase",
    "MaterializedExternalInputTrajectory",
    "bind_materialized_external_input_trajectory_tables_to_om_case",
    "materialize_external_input_trajectory_tables",
]

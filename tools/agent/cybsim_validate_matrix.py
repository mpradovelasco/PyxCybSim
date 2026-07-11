from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import AgentToolError, find_repo_root, sanitize_label
    from tools.agent._cybsim_common import (
        EXIT_CODES,
        STATUS_ENVIRONMENT_ERROR,
        STATUS_INTERNAL_ERROR,
        STATUS_PASS,
        STATUS_SOURCE_ERROR,
        STATUS_TOOL_ERROR,
        CybSimDiagnostic,
        allocate_run_paths,
        collect_git_identity,
        diagnostic_from_exception,
        make_base_report,
        om_result_has_error,
        om_result_to_dict,
        reject_inside_cybsim,
        resolve_cybsim_root,
        verify_independent_git_roots,
        verify_package_mo,
        write_json_report,
    )
    from tools.agent import cybsim_validate_class as class_tool
else:  # pragma: no cover
    from ._common import AgentToolError, find_repo_root, sanitize_label
    from ._cybsim_common import (
        EXIT_CODES,
        STATUS_ENVIRONMENT_ERROR,
        STATUS_INTERNAL_ERROR,
        STATUS_PASS,
        STATUS_SOURCE_ERROR,
        STATUS_TOOL_ERROR,
        CybSimDiagnostic,
        allocate_run_paths,
        collect_git_identity,
        diagnostic_from_exception,
        make_base_report,
        om_result_has_error,
        om_result_to_dict,
        reject_inside_cybsim,
        resolve_cybsim_root,
        verify_independent_git_roots,
        verify_package_mo,
        write_json_report,
    )
    from . import cybsim_validate_class as class_tool


TOOL_NAME = "cybsim_validate_matrix"
MATRIX_SCHEMA_VERSION = "cybsim-validation-matrix-v1"
FINGERPRINT_SCHEMA_VERSION = "cybsim-validation-fingerprint-v1"
ALLOWED_ENTRY_STAGES = frozenset((*class_tool.DEFAULT_STAGES, "simulate"))
SIMULATION_REQUIRED_STAGES = frozenset(("load", "exists", "restriction"))


@dataclass(frozen=True)
class VariableSpec:
    source: str
    result: str
    required: bool
    abs_tol: float
    rel_tol: float
    unit: str | None = None
    description: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "source": self.source,
            "result": self.result,
            "required": self.required,
            "abs_tol": self.abs_tol,
            "rel_tol": self.rel_tol,
        }
        if self.unit is not None:
            payload["unit"] = self.unit
        if self.description is not None:
            payload["description"] = self.description
        return payload


@dataclass(frozen=True)
class SimulationSpec:
    start_time: float
    stop_time: float
    number_of_intervals: int
    variables: tuple[VariableSpec, ...]
    time_samples: tuple[float, ...]
    method: str | None = None
    use_recorded_defaults: bool = False
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "start_time": self.start_time,
            "stop_time": self.stop_time,
            "number_of_intervals": self.number_of_intervals,
            "time_samples": list(self.time_samples),
            "method": self.method,
            "use_recorded_defaults": self.use_recorded_defaults,
            "parameter_overrides": dict(self.parameter_overrides),
            "start_value_overrides": dict(self.start_value_overrides),
            "variables": [variable.to_dict() for variable in self.variables],
        }


@dataclass(frozen=True)
class MatrixEntry:
    id: str
    class_name: str
    stages: tuple[str, ...]
    required: bool
    rationale: str
    expected_restriction: str | None = None
    expected_failure: str | None = None
    simulation: SimulationSpec | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    @property
    def structural_stages(self) -> tuple[str, ...]:
        return tuple(stage for stage in self.stages if stage != "simulate")

    @property
    def should_simulate(self) -> bool:
        return "simulate" in self.stages

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "id": self.id,
            "class": self.class_name,
            "stages": list(self.stages),
            "required": self.required,
            "rationale": self.rationale,
            "metadata": dict(self.metadata),
        }
        if self.expected_restriction is not None:
            payload["expected_restriction"] = self.expected_restriction
        if self.expected_failure is not None:
            payload["expected_failure"] = self.expected_failure
        if self.simulation is not None:
            payload["simulation"] = self.simulation.to_dict()
        return payload


@dataclass(frozen=True)
class MatrixSpec:
    schema_version: str
    matrix_id: str
    entries: tuple[MatrixEntry, ...]
    description: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "schema_version": self.schema_version,
            "matrix_id": self.matrix_id,
            "entries": [entry.to_dict() for entry in self.entries],
            "metadata": dict(self.metadata),
        }
        if self.description is not None:
            payload["description"] = self.description
        return payload


ClassRunner = Callable[..., tuple[int, dict[str, Any]]]
SimulationRunner = Callable[..., dict[str, Any]]


def _require_mapping(value: Any, *, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be a JSON object.")
    return value


def _require_string(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string.")
    return value.strip()


def _require_bool(value: Any, *, label: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{label} must be a boolean.")
    return value


def _require_number(value: Any, *, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite number.")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label} must be finite.")
    return number


def _require_nonnegative_number(value: Any, *, label: str) -> float:
    number = _require_number(value, label=label)
    if number < 0:
        raise ValueError(f"{label} must be non-negative.")
    return number


def _require_int(value: Any, *, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer.")
    return value


def _parse_stages(value: Any, *, entry_id: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise ValueError(f"entries[{entry_id}].stages must be a non-empty list.")
    stages = tuple(dict.fromkeys(_require_string(stage, label=f"entries[{entry_id}].stages[]") for stage in value))
    unknown = sorted(set(stages) - ALLOWED_ENTRY_STAGES)
    if unknown:
        raise ValueError(f"entries[{entry_id}] has unsupported stage(s): {', '.join(unknown)}.")
    return stages


def _uniform_time_samples(start_time: float, stop_time: float, number_of_intervals: int) -> tuple[float, ...]:
    if number_of_intervals <= 0:
        raise ValueError("number_of_intervals must be positive.")
    step = (stop_time - start_time) / number_of_intervals
    return tuple(start_time + step * i for i in range(number_of_intervals + 1))


def _parse_time_samples(value: Any, *, start_time: float, stop_time: float, intervals: int, label: str) -> tuple[float, ...]:
    if value is None:
        return _uniform_time_samples(start_time, stop_time, intervals)
    if not isinstance(value, list) or not value:
        raise ValueError(f"{label}.time_samples must be a non-empty list when provided.")
    samples = tuple(_require_number(item, label=f"{label}.time_samples[]") for item in value)
    if any(current < previous for previous, current in zip(samples, samples[1:])):
        raise ValueError(f"{label}.time_samples must be non-decreasing.")
    if samples[0] < start_time or samples[-1] > stop_time:
        raise ValueError(f"{label}.time_samples must stay within the simulation interval.")
    return samples


def _parse_variable(value: Any, *, label: str) -> VariableSpec:
    data = _require_mapping(value, label=label)
    return VariableSpec(
        source=_require_string(data.get("source"), label=f"{label}.source"),
        result=_require_string(data.get("result"), label=f"{label}.result"),
        required=_require_bool(data.get("required"), label=f"{label}.required"),
        abs_tol=_require_nonnegative_number(data.get("abs_tol"), label=f"{label}.abs_tol"),
        rel_tol=_require_nonnegative_number(data.get("rel_tol"), label=f"{label}.rel_tol"),
        unit=None if data.get("unit") is None else _require_string(data.get("unit"), label=f"{label}.unit"),
        description=(
            None
            if data.get("description") is None
            else _require_string(data.get("description"), label=f"{label}.description")
        ),
    )


def _parse_simulation(value: Any, *, entry_id: str) -> SimulationSpec:
    label = f"entries[{entry_id}].simulation"
    data = _require_mapping(value, label=label)
    start_time = _require_number(data.get("start_time"), label=f"{label}.start_time")
    stop_time = _require_number(data.get("stop_time"), label=f"{label}.stop_time")
    if stop_time <= start_time:
        raise ValueError(f"{label}.stop_time must be greater than start_time.")
    number_of_intervals = _require_int(data.get("number_of_intervals"), label=f"{label}.number_of_intervals")
    if number_of_intervals <= 0:
        raise ValueError(f"{label}.number_of_intervals must be positive.")

    method = data.get("method")
    method_value = None if method is None else _require_string(method, label=f"{label}.method")
    use_recorded_defaults = (
        _require_bool(data.get("use_recorded_defaults"), label=f"{label}.use_recorded_defaults")
        if "use_recorded_defaults" in data
        else False
    )
    if method_value is None and not use_recorded_defaults:
        raise ValueError(f"{label} must declare method or use_recorded_defaults=true.")

    raw_variables = data.get("variables")
    if not isinstance(raw_variables, list) or not raw_variables:
        raise ValueError(f"{label}.variables must be a non-empty list.")
    variables = tuple(
        _parse_variable(item, label=f"{label}.variables[{index}]")
        for index, item in enumerate(raw_variables)
    )
    results = [variable.result for variable in variables]
    if len(set(results)) != len(results):
        raise ValueError(f"{label}.variables must use unique exact result names.")

    parameter_overrides = data.get("parameter_overrides", {})
    start_value_overrides = data.get("start_value_overrides", {})
    if not isinstance(parameter_overrides, Mapping):
        raise ValueError(f"{label}.parameter_overrides must be an object.")
    if not isinstance(start_value_overrides, Mapping):
        raise ValueError(f"{label}.start_value_overrides must be an object.")

    return SimulationSpec(
        start_time=start_time,
        stop_time=stop_time,
        number_of_intervals=number_of_intervals,
        time_samples=_parse_time_samples(
            data.get("time_samples"),
            start_time=start_time,
            stop_time=stop_time,
            intervals=number_of_intervals,
            label=label,
        ),
        method=method_value,
        use_recorded_defaults=use_recorded_defaults,
        parameter_overrides=dict(parameter_overrides),
        start_value_overrides=dict(start_value_overrides),
        variables=variables,
    )


def _parse_entry(value: Any) -> MatrixEntry:
    data = _require_mapping(value, label="entries[]")
    entry_id = _require_string(data.get("id"), label="entries[].id")
    stages = _parse_stages(data.get("stages"), entry_id=entry_id)
    required = _require_bool(data.get("required"), label=f"entries[{entry_id}].required")
    simulation = None
    if "simulate" in stages:
        missing = sorted(SIMULATION_REQUIRED_STAGES - set(stages))
        if missing:
            raise ValueError(
                f"entries[{entry_id}] simulation requires stage(s): {', '.join(missing)}."
            )
        simulation = _parse_simulation(data.get("simulation"), entry_id=entry_id)
    elif data.get("simulation") is not None:
        raise ValueError(f"entries[{entry_id}].simulation requires the simulate stage.")

    metadata = data.get("metadata", {})
    if not isinstance(metadata, Mapping):
        raise ValueError(f"entries[{entry_id}].metadata must be an object.")

    return MatrixEntry(
        id=entry_id,
        class_name=_require_string(data.get("class"), label=f"entries[{entry_id}].class"),
        stages=stages,
        required=required,
        rationale=_require_string(data.get("rationale"), label=f"entries[{entry_id}].rationale"),
        expected_restriction=(
            None
            if data.get("expected_restriction") is None
            else _require_string(data.get("expected_restriction"), label=f"entries[{entry_id}].expected_restriction")
        ),
        expected_failure=(
            None
            if data.get("expected_failure") is None
            else _require_string(data.get("expected_failure"), label=f"entries[{entry_id}].expected_failure")
        ),
        simulation=simulation,
        metadata=dict(metadata),
    )


def load_matrix(path: Path) -> MatrixSpec:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Matrix file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Matrix file is not valid JSON: {path}: {exc}") from exc

    data = _require_mapping(payload, label="matrix")
    schema_version = _require_string(data.get("schema_version"), label="schema_version")
    if schema_version != MATRIX_SCHEMA_VERSION:
        raise ValueError(f"Unsupported matrix schema_version: {schema_version}")
    matrix_id = _require_string(data.get("matrix_id"), label="matrix_id")
    raw_entries = data.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise ValueError("entries must be a non-empty list.")
    entries = tuple(_parse_entry(item) for item in raw_entries)
    ids = [entry.id for entry in entries]
    if len(set(ids)) != len(ids):
        raise ValueError("entries[].id values must be unique.")
    metadata = data.get("metadata", {})
    if not isinstance(metadata, Mapping):
        raise ValueError("metadata must be an object.")
    return MatrixSpec(
        schema_version=schema_version,
        matrix_id=matrix_id,
        entries=entries,
        description=(
            None
            if data.get("description") is None
            else _require_string(data.get("description"), label="description")
        ),
        metadata=dict(metadata),
    )


def _resolve_user_path(value: str | Path, *, base: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return path.resolve(strict=False)


def _append_diagnostic(report: dict[str, Any], diagnostic: CybSimDiagnostic) -> None:
    report["diagnostics"].append(diagnostic.to_dict())


def _set_failure(report: dict[str, Any], status: str, diagnostic: CybSimDiagnostic) -> None:
    if report.get("status") == STATUS_PASS:
        report["status"] = status
        report["exit_code"] = EXIT_CODES[status]
    _append_diagnostic(report, diagnostic)


def _finish_report(report: dict[str, Any], paths: Any, *, finished_at: str) -> None:
    report["finished_at"] = finished_at
    report["exit_code"] = EXIT_CODES.get(str(report.get("status")), EXIT_CODES[STATUS_INTERNAL_ERROR])
    write_json_report(report, paths.json_path)
    _write_matrix_log(report, paths.log_path)


def _write_matrix_log(report: Mapping[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "CybSim validation matrix",
        f"tool: {report.get('tool')}",
        f"status: {report.get('status')}",
        f"exit_code: {report.get('exit_code')}",
        f"matrix_id: {report.get('matrix_validation', {}).get('matrix_id')}",
        f"mode: {report.get('matrix_validation', {}).get('mode')}",
        f"started_at: {report.get('started_at')}",
        f"finished_at: {report.get('finished_at')}",
        "",
        "entries:",
    ]
    for entry in report.get("matrix_validation", {}).get("entries", []) or []:
        if isinstance(entry, Mapping):
            lines.append(
                "  - "
                + str(entry.get("id"))
                + " "
                + str(entry.get("status"))
                + ": "
                + str(entry.get("class"))
            )
    lines.append("")
    lines.append("artifacts:")
    for key, value in (report.get("artifacts", {}) or {}).items():
        lines.append(f"  {key}: {value}")
    lines.append("")
    lines.append("diagnostics:")
    for diagnostic in report.get("diagnostics", []) or []:
        if isinstance(diagnostic, Mapping):
            lines.append(
                "  - "
                + str(diagnostic.get("severity", ""))
                + " "
                + str(diagnostic.get("code", ""))
                + ": "
                + str(diagnostic.get("message", ""))
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _prepare_report(
    *,
    repo_root: Path,
    cybsim_root: Path,
    matrix: MatrixSpec,
    matrix_path: Path,
    mode: str,
    run_id: str | None,
    json_out: str | None,
    now: dt.datetime | None,
) -> tuple[dict[str, Any], Any, Path]:
    started = (now or dt.datetime.now()).isoformat(timespec="seconds")
    pyx_git = collect_git_identity(repo_root)
    cybsim_git = collect_git_identity(cybsim_root)
    verify_independent_git_roots(pyx_git, cybsim_git)
    paths = allocate_run_paths(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        tool_name=TOOL_NAME,
        run_id=run_id,
        log_root=None,
        json_out=json_out,
        now=now,
    )
    report = make_base_report(
        tool=TOOL_NAME,
        paths=paths,
        pyx_git=pyx_git,
        cybsim_git=cybsim_git,
        started_at=started,
    )
    report["artifacts"]["matrix"] = str(matrix_path)
    report["matrix_validation"] = {
        "schema_version": MATRIX_SCHEMA_VERSION,
        "matrix_id": matrix.matrix_id,
        "mode": mode,
        "matrix": matrix.to_dict(),
        "entries": [],
        "fingerprints": [],
        "comparisons": [],
    }
    package_mo = cybsim_root / "package.mo"
    report["artifacts"]["package_mo"] = str(package_mo)
    return report, paths, package_mo


def _entry_summary(
    entry: MatrixEntry,
    *,
    status: str,
    class_report: Mapping[str, Any] | None = None,
    fingerprint: Mapping[str, Any] | None = None,
    diagnostics: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    payload = {
        "id": entry.id,
        "class": entry.class_name,
        "required": entry.required,
        "stages": list(entry.stages),
        "status": status,
        "diagnostics": list(diagnostics),
    }
    if class_report is not None:
        payload["class_report"] = {
            "status": class_report.get("status"),
            "exit_code": class_report.get("exit_code"),
            "json_report": (class_report.get("artifacts") or {}).get("json_report"),
            "log": (class_report.get("artifacts") or {}).get("log"),
            "stage_results": (class_report.get("class_validation") or {}).get("stage_results", []),
        }
    if fingerprint is not None:
        payload["fingerprint_status"] = fingerprint.get("status")
    return payload


def default_class_runner(
    *,
    repo_root: Path,
    cybsim_root: Path,
    entry: MatrixEntry,
    run_id: str,
    now: dt.datetime | None,
) -> tuple[int, dict[str, Any]]:
    return class_tool.run_class_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        class_name=entry.class_name,
        stages=entry.structural_stages,
        simulate=False,
        start_time=None,
        stop_time=None,
        number_of_intervals=None,
        method=None,
        variables=(),
        run_id=run_id,
        json_out=None,
        import_checker=class_tool.check_importable,
        controller_factory=class_tool.create_controller,
        now=now,
    )


def _om_number(value: float) -> str:
    return format(float(value), ".15g")


def _simulation_command(
    *,
    entry: MatrixEntry,
    simulation: SimulationSpec,
    result_file: Path,
) -> str:
    from core.models_mo.om_session import quote_om_string

    variable_filter = "|".join(re.escape(variable.result) for variable in simulation.variables)
    parts = [
        entry.class_name,
        f"startTime={_om_number(simulation.start_time)}",
        f"stopTime={_om_number(simulation.stop_time)}",
        f"numberOfIntervals={simulation.number_of_intervals}",
        f"resultFile={quote_om_string(result_file)}",
    ]
    if simulation.method:
        parts.append(f"method={quote_om_string(simulation.method)}")
    if variable_filter:
        parts.append(f"variableFilter={quote_om_string(variable_filter)}")
    return "simulate(" + ", ".join(parts) + ")"


def _diagnostic_to_dict(diagnostic: CybSimDiagnostic) -> dict[str, Any]:
    return diagnostic.to_dict()


def default_simulation_runner(
    *,
    repo_root: Path,
    cybsim_root: Path,
    package_mo: Path,
    paths: Any,
    matrix: MatrixSpec,
    entry: MatrixEntry,
    now: dt.datetime | None,
) -> dict[str, Any]:
    if entry.simulation is None:
        raise AgentToolError(f"Entry {entry.id} has no simulation request.")

    from core.models_mo.om_session import quote_om_string

    simulation = entry.simulation
    result_file = paths.work_dir / f"{sanitize_label(entry.id)}_res.mat"
    commands: list[dict[str, Any]] = []
    diagnostics: list[dict[str, Any]] = []
    controller = None

    def record(result: Any) -> Any:
        commands.append(om_result_to_dict(result))
        return result

    try:
        controller = class_tool.create_controller(package_mo=package_mo, load_msl=True)
        record(controller.send(f"OpenModelica.Scripting.cd({quote_om_string(paths.work_dir)})"))
        record(controller.send("getVersion()", false_is_error=False))
        record(controller.send("getVersion(Modelica)", false_is_error=False))
        record(controller.load_modelica_standard_library())
        load_result = record(controller.load_file(package_mo))
        if om_result_has_error(load_result):
            diagnostics.append(
                _diagnostic_to_dict(
                    CybSimDiagnostic(
                        code="CYBSIM_LOADFILE_FAILED",
                        source=TOOL_NAME,
                        message="OpenModelica failed to load CybSim/package.mo before simulation.",
                        command=getattr(load_result, "expression", None),
                    )
                )
            )
            return _simulation_fingerprint(
                matrix=matrix,
                entry=entry,
                simulation=simulation,
                status="FAIL",
                result_file=result_file,
                commands=commands,
                variables=[],
                diagnostics=diagnostics,
            )

        exists_result = record(controller.class_exists(entry.class_name))
        if getattr(exists_result, "parsed_value", None) is not True:
            diagnostics.append(
                _diagnostic_to_dict(
                    CybSimDiagnostic(
                        code="CLASS_NOT_FOUND",
                        source=TOOL_NAME,
                        message=f"Class not found before simulation: {entry.class_name}",
                        command=getattr(exists_result, "expression", None),
                    )
                )
            )
            return _simulation_fingerprint(
                matrix=matrix,
                entry=entry,
                simulation=simulation,
                status="FAIL",
                result_file=result_file,
                commands=commands,
                variables=[],
                diagnostics=diagnostics,
            )

        command = _simulation_command(entry=entry, simulation=simulation, result_file=result_file)
        simulate_result = record(controller.send(command, false_is_error=False))
        if om_result_has_error(simulate_result) or getattr(simulate_result, "parsed_value", None) in (None, False, ""):
            diagnostics.append(
                _diagnostic_to_dict(
                    CybSimDiagnostic(
                        code="SIMULATE_FAILED",
                        source=TOOL_NAME,
                        message=f"simulate failed for {entry.class_name}.",
                        command=command,
                    )
                )
            )
            return _simulation_fingerprint(
                matrix=matrix,
                entry=entry,
                simulation=simulation,
                status="FAIL",
                result_file=result_file,
                commands=commands,
                variables=[],
                diagnostics=diagnostics,
            )

        vars_result = record(
            controller.send(
                f"readSimulationResultVars({quote_om_string(result_file)})",
                false_is_error=False,
            )
        )
        available_vars = getattr(vars_result, "parsed_value", None)
        if isinstance(available_vars, (list, tuple, set)):
            available = {str(item) for item in available_vars}
            missing = [variable.result for variable in simulation.variables if variable.required and variable.result not in available]
            if missing:
                diagnostics.append(
                    _diagnostic_to_dict(
                        CybSimDiagnostic(
                            code="MISSING_VARIABLE",
                            source=TOOL_NAME,
                            message="Required simulation variable(s) missing: " + ", ".join(missing),
                            command=getattr(vars_result, "expression", None),
                        )
                    )
                )

        variables = []
        for variable in simulation.variables:
            values = []
            variable_diagnostics: list[dict[str, Any]] = []
            for time_value in simulation.time_samples:
                val_expression = f"val({variable.result}, {_om_number(time_value)})"
                val_result = record(controller.send(val_expression, false_is_error=False))
                if om_result_has_error(val_result) or getattr(val_result, "parsed_value", None) is None:
                    variable_diagnostics.append(
                        _diagnostic_to_dict(
                            CybSimDiagnostic(
                                code="MISSING_VARIABLE",
                                source=TOOL_NAME,
                                message=f"Could not extract {variable.result} at t={time_value}.",
                                command=val_expression,
                            )
                        )
                    )
                    break
                try:
                    number = float(getattr(val_result, "parsed_value"))
                except (TypeError, ValueError):
                    variable_diagnostics.append(
                        _diagnostic_to_dict(
                            CybSimDiagnostic(
                                code="NON_NUMERIC_VALUE",
                                source=TOOL_NAME,
                                message=f"Value for {variable.result} at t={time_value} was not numeric.",
                                command=val_expression,
                            )
                        )
                    )
                    break
                values.append(number)

            finite_count = sum(1 for value in values if math.isfinite(value))
            if finite_count != len(values):
                variable_diagnostics.append(
                    _diagnostic_to_dict(
                        CybSimDiagnostic(
                            code="NON_FINITE_VALUE",
                            source=TOOL_NAME,
                            message=f"Variable {variable.result} produced non-finite values.",
                        )
                    )
                )
            if variable.required and len(values) != len(simulation.time_samples):
                variable_diagnostics.append(
                    _diagnostic_to_dict(
                        CybSimDiagnostic(
                            code="MISSING_VARIABLE",
                            source=TOOL_NAME,
                            message=f"Required variable {variable.result} did not return all requested samples.",
                        )
                    )
                )
            diagnostics.extend(variable_diagnostics)
            variables.append(
                {
                    **variable.to_dict(),
                    "values": values,
                    "finite_count": finite_count,
                    "diagnostics": variable_diagnostics,
                }
            )

    except ModuleNotFoundError as exc:
        diagnostics.append(
            diagnostic_from_exception(
                "OMPYTHON_SESSION_UNAVAILABLE",
                "Could not create an OMPython-backed OpenModelica session.",
                exc,
                source=TOOL_NAME,
            ).to_dict()
        )
    except Exception as exc:  # pragma: no cover - real runtime dependent
        diagnostics.append(
            diagnostic_from_exception(
                "OPENMODELICA_MATRIX_SIMULATION_FAILED",
                "OpenModelica matrix simulation failed.",
                exc,
                source=TOOL_NAME,
            ).to_dict()
        )
    finally:
        if controller is not None:
            close = getattr(controller, "close", None)
            if callable(close):
                close()

    status = "FAIL" if any(item.get("severity") == "error" for item in diagnostics) else "PASS"
    return _simulation_fingerprint(
        matrix=matrix,
        entry=entry,
        simulation=simulation,
        status=status,
        result_file=result_file,
        commands=commands,
        variables=variables,
        diagnostics=diagnostics,
    )


def _simulation_fingerprint(
    *,
    matrix: MatrixSpec,
    entry: MatrixEntry,
    simulation: SimulationSpec,
    status: str,
    result_file: Path,
    commands: Sequence[Mapping[str, Any]],
    variables: Sequence[Mapping[str, Any]],
    diagnostics: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    return {
        "schema_version": FINGERPRINT_SCHEMA_VERSION,
        "matrix_id": matrix.matrix_id,
        "entry_id": entry.id,
        "class": entry.class_name,
        "status": status,
        "simulation_request": simulation.to_dict(),
        "time_samples": list(simulation.time_samples),
        "result_file": str(result_file),
        "variables": list(variables),
        "commands": list(commands),
        "diagnostics": list(diagnostics),
    }


def _structural_fingerprint(
    *,
    matrix: MatrixSpec,
    entry: MatrixEntry,
    class_report: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "schema_version": FINGERPRINT_SCHEMA_VERSION,
        "matrix_id": matrix.matrix_id,
        "entry_id": entry.id,
        "class": entry.class_name,
        "status": "PASS" if class_report.get("status") == STATUS_PASS else "FAIL",
        "simulation_request": None,
        "time_samples": [],
        "variables": [],
        "class_report": {
            "status": class_report.get("status"),
            "stage_results": (class_report.get("class_validation") or {}).get("stage_results", []),
            "json_report": (class_report.get("artifacts") or {}).get("json_report"),
            "log": (class_report.get("artifacts") or {}).get("log"),
        },
        "diagnostics": list(class_report.get("diagnostics") or []),
    }


def _restriction_detail(class_report: Mapping[str, Any]) -> str | None:
    stages = (class_report.get("class_validation") or {}).get("stage_results", []) or []
    for stage in stages:
        if isinstance(stage, Mapping) and stage.get("stage") == "restriction":
            detail = stage.get("detail")
            return None if detail in (None, "") else str(detail)
    return None


def _entry_failed_status(class_report: Mapping[str, Any]) -> str:
    status = str(class_report.get("status") or STATUS_INTERNAL_ERROR)
    if status in EXIT_CODES:
        return status
    return STATUS_INTERNAL_ERROR


def _baseline_payload(
    *,
    matrix: MatrixSpec,
    report: Mapping[str, Any],
    fingerprints: Sequence[Mapping[str, Any]],
    captured_at: str,
) -> dict[str, Any]:
    return {
        "schema_version": FINGERPRINT_SCHEMA_VERSION,
        "matrix_id": matrix.matrix_id,
        "captured_at": captured_at,
        "git": report.get("git"),
        "roots": report.get("roots"),
        "fingerprints": list(fingerprints),
    }


def _load_baseline(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise AgentToolError(f"Baseline file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise AgentToolError(f"Baseline is not valid JSON: {path}: {exc}") from exc
    if not isinstance(payload, Mapping):
        raise AgentToolError(f"Baseline must be a JSON object: {path}")
    return dict(payload)


def _fingerprints_by_entry(payload: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    raw = payload.get("fingerprints")
    if raw is None and isinstance(payload.get("matrix_validation"), Mapping):
        raw = payload["matrix_validation"].get("fingerprints")
    if not isinstance(raw, list):
        raise AgentToolError("Baseline does not contain a fingerprints list.")
    result = {}
    for item in raw:
        if isinstance(item, Mapping) and item.get("entry_id"):
            result[str(item["entry_id"])] = item
    return result


def _variables_by_result(fingerprint: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    variables = fingerprint.get("variables", []) or []
    return {
        str(variable.get("result")): variable
        for variable in variables
        if isinstance(variable, Mapping) and variable.get("result") is not None
    }


def compare_fingerprints(
    *,
    entry: MatrixEntry,
    current: Mapping[str, Any],
    baseline: Mapping[str, Any] | None,
) -> dict[str, Any]:
    diagnostics: list[dict[str, Any]] = []
    if baseline is None:
        diagnostics.append(
            CybSimDiagnostic(
                code="BASELINE_ENTRY_MISSING",
                source=TOOL_NAME,
                message=f"Baseline missing entry: {entry.id}",
            ).to_dict()
        )
        return {"entry_id": entry.id, "status": "FAIL", "diagnostics": diagnostics}

    current_times = list(current.get("time_samples") or [])
    baseline_times = list(baseline.get("time_samples") or [])
    if current_times != baseline_times:
        diagnostics.append(
            CybSimDiagnostic(
                code="INCOMPATIBLE_GRID",
                source=TOOL_NAME,
                message=f"Time grid differs for entry {entry.id}.",
            ).to_dict()
        )

    current_variables = _variables_by_result(current)
    baseline_variables = _variables_by_result(baseline)
    if entry.simulation is not None:
        for spec in entry.simulation.variables:
            current_variable = current_variables.get(spec.result)
            baseline_variable = baseline_variables.get(spec.result)
            if current_variable is None or baseline_variable is None:
                diagnostics.append(
                    CybSimDiagnostic(
                        code="MISSING_VARIABLE",
                        source=TOOL_NAME,
                        message=f"Variable {spec.result} missing for entry {entry.id}.",
                    ).to_dict()
                )
                continue
            current_values = list(current_variable.get("values") or [])
            baseline_values = list(baseline_variable.get("values") or [])
            if len(current_values) != len(baseline_values):
                diagnostics.append(
                    CybSimDiagnostic(
                        code="INCOMPATIBLE_GRID",
                        source=TOOL_NAME,
                        message=f"Variable {spec.result} sample count differs for entry {entry.id}.",
                    ).to_dict()
                )
                continue
            for index, (current_value, baseline_value) in enumerate(zip(current_values, baseline_values)):
                try:
                    current_number = float(current_value)
                    baseline_number = float(baseline_value)
                except (TypeError, ValueError):
                    diagnostics.append(
                        CybSimDiagnostic(
                            code="NON_NUMERIC_VALUE",
                            source=TOOL_NAME,
                            message=f"Variable {spec.result} has non-numeric value at sample {index}.",
                        ).to_dict()
                    )
                    continue
                if not math.isfinite(current_number) or not math.isfinite(baseline_number):
                    diagnostics.append(
                        CybSimDiagnostic(
                            code="NON_FINITE_VALUE",
                            source=TOOL_NAME,
                            message=f"Variable {spec.result} has non-finite value at sample {index}.",
                        ).to_dict()
                    )
                    continue
                tolerance = spec.abs_tol + spec.rel_tol * abs(baseline_number)
                delta = abs(current_number - baseline_number)
                if delta > tolerance:
                    diagnostics.append(
                        CybSimDiagnostic(
                            code="TOLERANCE_EXCEEDED",
                            source=TOOL_NAME,
                            message=(
                                f"Variable {spec.result} exceeded tolerance at sample {index}: "
                                f"delta={delta}, tolerance={tolerance}."
                            ),
                        ).to_dict()
                    )
    status = "PASS" if not diagnostics else "FAIL"
    return {"entry_id": entry.id, "status": status, "diagnostics": diagnostics}


def _resolve_baseline_out(
    *,
    repo_root: Path,
    cybsim_root: Path,
    paths: Any,
    value: str | None,
) -> Path:
    path = paths.run_dir / f"{TOOL_NAME}_baseline.json" if value is None else _resolve_user_path(value, base=repo_root)
    reject_inside_cybsim(path, cybsim_root=cybsim_root, label="baseline output")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def run_matrix_validation(
    *,
    repo_root: Path,
    cybsim_root: Path,
    matrix_path: Path,
    mode: str,
    baseline: str | None,
    baseline_out: str | None,
    overwrite_baseline: bool,
    run_id: str | None,
    json_out: str | None,
    class_runner: ClassRunner = default_class_runner,
    simulation_runner: SimulationRunner = default_simulation_runner,
    now: dt.datetime | None = None,
) -> tuple[int, dict[str, Any]]:
    if mode not in {"capture", "compare"}:
        raise AgentToolError("--mode must be capture or compare.")
    matrix = load_matrix(matrix_path)
    report, paths, package_mo = _prepare_report(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        matrix=matrix,
        matrix_path=matrix_path,
        mode=mode,
        run_id=run_id,
        json_out=json_out,
        now=now,
    )
    finished = lambda: dt.datetime.now().isoformat(timespec="seconds")
    report["environment"]["python"] = sys.executable

    try:
        package_mo = verify_package_mo(cybsim_root)
        report["artifacts"]["package_mo"] = str(package_mo)
    except AgentToolError as exc:
        _set_failure(
            report,
            STATUS_SOURCE_ERROR,
            CybSimDiagnostic(
                code="CYBSIM_PACKAGE_MO_MISSING",
                source=TOOL_NAME,
                message=str(exc),
            ),
        )
        _finish_report(report, paths, finished_at=finished())
        return int(report["exit_code"]), report

    baseline_payload: dict[str, Any] | None = None
    baseline_by_entry: dict[str, Mapping[str, Any]] = {}
    baseline_out_path: Path | None = None

    if mode == "compare":
        if baseline is None:
            _set_failure(
                report,
                STATUS_TOOL_ERROR,
                CybSimDiagnostic(
                    code="BASELINE_REQUIRED",
                    source=TOOL_NAME,
                    message="compare mode requires --baseline.",
                ),
            )
            _finish_report(report, paths, finished_at=finished())
            return int(report["exit_code"]), report
        baseline_path = _resolve_user_path(baseline, base=repo_root)
        report["artifacts"]["baseline"] = str(baseline_path)
        try:
            baseline_payload = _load_baseline(baseline_path)
            baseline_by_entry = _fingerprints_by_entry(baseline_payload)
        except AgentToolError as exc:
            _set_failure(
                report,
                STATUS_TOOL_ERROR,
                CybSimDiagnostic(code="BASELINE_INVALID", source=TOOL_NAME, message=str(exc)),
            )
            _finish_report(report, paths, finished_at=finished())
            return int(report["exit_code"]), report
    else:
        baseline_out_path = _resolve_baseline_out(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            paths=paths,
            value=baseline_out,
        )
        report["artifacts"]["baseline_out"] = str(baseline_out_path)
        if baseline_out_path.exists() and not overwrite_baseline:
            _set_failure(
                report,
                STATUS_TOOL_ERROR,
                CybSimDiagnostic(
                    code="BASELINE_OVERWRITE_PROTECTED",
                    source=TOOL_NAME,
                    message=f"Refusing to overwrite existing baseline: {baseline_out_path}",
                ),
            )
            _finish_report(report, paths, finished_at=finished())
            return int(report["exit_code"]), report

    fingerprints: list[dict[str, Any]] = []
    current_by_entry: dict[str, Mapping[str, Any]] = {}

    for entry in matrix.entries:
        class_run_id = f"{sanitize_label(paths.run_dir.name)}_{sanitize_label(entry.id)}_class"
        try:
            _, class_report = class_runner(
                repo_root=repo_root,
                cybsim_root=cybsim_root,
                entry=entry,
                run_id=class_run_id,
                now=now,
            )
        except Exception as exc:
            _set_failure(
                report,
                STATUS_INTERNAL_ERROR,
                diagnostic_from_exception(
                    "CLASS_RUNNER_FAILED",
                    f"Class validation runner failed for {entry.id}.",
                    exc,
                    source=TOOL_NAME,
                ),
            )
            report["matrix_validation"]["entries"].append(_entry_summary(entry, status="FAIL"))
            continue

        class_status = str(class_report.get("status") or STATUS_INTERNAL_ERROR)
        entry_diagnostics: list[dict[str, Any]] = []
        if entry.expected_restriction is not None:
            actual_restriction = _restriction_detail(class_report)
            if actual_restriction is not None and actual_restriction != entry.expected_restriction:
                entry_diagnostics.append(
                    CybSimDiagnostic(
                        code="RESTRICTION_MISMATCH",
                        source=TOOL_NAME,
                        message=(
                            f"Entry {entry.id} expected restriction {entry.expected_restriction}, "
                            f"got {actual_restriction}."
                        ),
                    ).to_dict()
                )

        if class_status != STATUS_PASS:
            fingerprint = _structural_fingerprint(matrix=matrix, entry=entry, class_report=class_report)
            fingerprints.append(fingerprint)
            current_by_entry[entry.id] = fingerprint
            report["matrix_validation"]["fingerprints"].append(fingerprint)
            report["matrix_validation"]["entries"].append(
                _entry_summary(
                    entry,
                    status="FAIL",
                    class_report=class_report,
                    fingerprint=fingerprint,
                    diagnostics=entry_diagnostics,
                )
            )
            if entry.required:
                _set_failure(
                    report,
                    _entry_failed_status(class_report),
                    CybSimDiagnostic(
                        code="REQUIRED_CLASS_VALIDATION_FAILED",
                        source=TOOL_NAME,
                        message=f"Required entry {entry.id} failed class validation.",
                    ),
                )
            continue

        if entry_diagnostics and entry.required:
            _set_failure(
                report,
                STATUS_SOURCE_ERROR,
                CybSimDiagnostic(
                    code="REQUIRED_ENTRY_CONTRACT_FAILED",
                    source=TOOL_NAME,
                    message=f"Required entry {entry.id} failed matrix contract checks.",
                ),
            )

        if entry.should_simulate:
            try:
                fingerprint = simulation_runner(
                    repo_root=repo_root,
                    cybsim_root=cybsim_root,
                    package_mo=package_mo,
                    paths=paths,
                    matrix=matrix,
                    entry=entry,
                    now=now,
                )
            except Exception as exc:
                diagnostic = diagnostic_from_exception(
                    "SIMULATION_RUNNER_FAILED",
                    f"Simulation runner failed for {entry.id}.",
                    exc,
                    source=TOOL_NAME,
                ).to_dict()
                fingerprint = {
                    "schema_version": FINGERPRINT_SCHEMA_VERSION,
                    "matrix_id": matrix.matrix_id,
                    "entry_id": entry.id,
                    "class": entry.class_name,
                    "status": "FAIL",
                    "simulation_request": None if entry.simulation is None else entry.simulation.to_dict(),
                    "time_samples": [] if entry.simulation is None else list(entry.simulation.time_samples),
                    "variables": [],
                    "diagnostics": [diagnostic],
                }
        else:
            fingerprint = _structural_fingerprint(matrix=matrix, entry=entry, class_report=class_report)

        fingerprints.append(dict(fingerprint))
        current_by_entry[entry.id] = fingerprint
        report["matrix_validation"]["fingerprints"].append(fingerprint)
        report["matrix_validation"]["entries"].append(
            _entry_summary(
                entry,
                status=str(fingerprint.get("status") or "FAIL"),
                class_report=class_report,
                fingerprint=fingerprint,
                diagnostics=entry_diagnostics,
            )
        )
        if entry.required and fingerprint.get("status") != "PASS":
            _set_failure(
                report,
                STATUS_SOURCE_ERROR,
                CybSimDiagnostic(
                    code="REQUIRED_FINGERPRINT_FAILED",
                    source=TOOL_NAME,
                    message=f"Required entry {entry.id} failed fingerprint capture.",
                ),
            )

    if mode == "compare":
        for entry in matrix.entries:
            comparison = compare_fingerprints(
                entry=entry,
                current=current_by_entry.get(entry.id, {}),
                baseline=baseline_by_entry.get(entry.id),
            )
            report["matrix_validation"]["comparisons"].append(comparison)
            if entry.required and comparison["status"] != "PASS":
                for diagnostic in comparison["diagnostics"]:
                    report["diagnostics"].append(diagnostic)
                if report.get("status") == STATUS_PASS:
                    report["status"] = STATUS_SOURCE_ERROR
                    report["exit_code"] = EXIT_CODES[STATUS_SOURCE_ERROR]

    if mode == "capture" and baseline_out_path is not None and report.get("status") == STATUS_PASS:
        baseline_doc = _baseline_payload(
            matrix=matrix,
            report=report,
            fingerprints=fingerprints,
            captured_at=finished(),
        )
        write_json_report(baseline_doc, baseline_out_path)

    _finish_report(report, paths, finished_at=finished())
    return int(report["exit_code"]), report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Capture or compare a declared CybSim validation matrix."
    )
    parser.add_argument("--matrix", required=True, help="Path to a CybSim validation matrix JSON file.")
    parser.add_argument("--mode", required=True, choices=("capture", "compare"))
    parser.add_argument("--baseline", help="Approved baseline JSON path, required in compare mode.")
    parser.add_argument("--baseline-out", help="Baseline JSON output path for capture mode.")
    parser.add_argument("--overwrite-baseline", action="store_true", help="Allow replacing --baseline-out.")
    parser.add_argument("--cybsim-root", help="Independent CybSim repository root containing package.mo.")
    parser.add_argument("--run-id", help="Stable run id used below notes/agent-runs/YYYY-MM-DD/.")
    parser.add_argument("--json-out", help="Optional safe JSON report path.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        repo_root = find_repo_root()
        cybsim_root = resolve_cybsim_root(repo_root, explicit=args.cybsim_root)
        matrix_path = _resolve_user_path(args.matrix, base=repo_root)
        exit_code, report = run_matrix_validation(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            matrix_path=matrix_path,
            mode=args.mode,
            baseline=args.baseline,
            baseline_out=args.baseline_out,
            overwrite_baseline=args.overwrite_baseline,
            run_id=args.run_id,
            json_out=args.json_out,
            class_runner=default_class_runner,
            simulation_runner=default_simulation_runner,
        )
    except ValueError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_TOOL_ERROR]
    except AgentToolError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_TOOL_ERROR]
    except Exception as exc:  # pragma: no cover - defensive CLI boundary
        print(f"ERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_INTERNAL_ERROR]

    print(f"STATUS={report['status']}")
    print(f"EXIT_CODE={exit_code}")
    print(f"JSON_REPORT={report['artifacts']['json_report']}")
    print(f"LOG={report['artifacts']['log']}")
    if report.get("artifacts", {}).get("baseline_out"):
        print(f"BASELINE_OUT={report['artifacts']['baseline_out']}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

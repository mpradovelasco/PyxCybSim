from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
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
    tolerance: float | None = None
    use_recorded_defaults: bool = False
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = {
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
        if self.tolerance is not None:
            payload["tolerance"] = self.tolerance
        return payload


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


def _require_positive_number(value: Any, *, label: str) -> float:
    number = _require_number(value, label=label)
    if number <= 0:
        raise ValueError(f"{label} must be strictly positive.")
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
    tolerance = (
        _require_positive_number(data.get("tolerance"), label=f"{label}.tolerance")
        if "tolerance" in data
        else None
    )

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
        tolerance=tolerance,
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


def _quote_om_literal(value: str) -> str:
    """Quote a non-path OpenModelica string literal without path normalization."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _simulation_result_file_from_prefix(work_dir: Path, result_prefix: str) -> Path:
    return work_dir / f"{result_prefix}_res.mat"


def _simulation_response_failed(response: Any) -> bool:
    if not isinstance(response, Mapping):
        return False
    messages = str(response.get("messages") or "").lower()
    has_empty_result_file = "resultFile" in response and not response.get("resultFile")
    return has_empty_result_file and "failed" in messages


def _simulation_result_file_from_response(
    response: Any,
    *,
    work_dir: Path,
    expected_result_file: Path,
) -> Path:
    value: str | None = None
    if isinstance(response, Mapping):
        for key in ("resultFile", "result_file"):
            if response.get(key):
                value = str(response[key])
                break
    elif isinstance(response, str) and response.strip():
        text = response.strip().strip('"')
        match = re.search(r'resultFile\s*=\s*"([^"]+)"', text)
        value = match.group(1) if match else text
    if not value:
        return expected_result_file
    path = Path(value)
    return path if path.is_absolute() else work_dir / path


def _simulation_command(
    *,
    entry: MatrixEntry,
    simulation: SimulationSpec,
    result_prefix: str,
) -> str:
    variable_filter = "|".join(re.escape(variable.result) for variable in simulation.variables)
    parts = [
        entry.class_name,
        f"startTime={_om_number(simulation.start_time)}",
        f"stopTime={_om_number(simulation.stop_time)}",
        f"numberOfIntervals={simulation.number_of_intervals}",
        f"fileNamePrefix={_quote_om_literal(result_prefix)}",
    ]
    if simulation.method:
        from core.models_mo.om_session import quote_om_string

        parts.append(f"method={quote_om_string(simulation.method)}")
    if simulation.tolerance is not None:
        parts.append(f"tolerance={_om_number(simulation.tolerance)}")
    if variable_filter:
        parts.append(f"variableFilter={_quote_om_literal(variable_filter)}")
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
    result_prefix = sanitize_label(entry.id)
    result_file = _simulation_result_file_from_prefix(paths.work_dir, result_prefix)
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

        command = _simulation_command(entry=entry, simulation=simulation, result_prefix=result_prefix)
        simulate_result = record(controller.send(command, false_is_error=False))
        simulate_response = getattr(simulate_result, "parsed_value", None)
        if (
            om_result_has_error(simulate_result)
            or simulate_response in (None, False, "")
            or _simulation_response_failed(simulate_response)
        ):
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

        result_file = _simulation_result_file_from_response(
            getattr(simulate_result, "parsed_value", None),
            work_dir=paths.work_dir,
            expected_result_file=result_file,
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


def validate_matrix_baseline_compatibility(
    *,
    matrix: MatrixSpec,
    baseline: Mapping[str, Any],
) -> dict[str, Any]:
    diagnostics: list[dict[str, Any]] = []
    schema_version = baseline.get("schema_version")
    if schema_version != FINGERPRINT_SCHEMA_VERSION:
        diagnostics.append(
            CybSimDiagnostic(
                code="BASELINE_SCHEMA_UNSUPPORTED",
                source=TOOL_NAME,
                message=f"Unsupported baseline schema_version: {schema_version}",
            ).to_dict()
        )
        return {"status": "FAIL", "entry_count": len(matrix.entries), "diagnostics": diagnostics}

    try:
        baseline_by_entry = _fingerprints_by_entry(baseline)
    except AgentToolError as exc:
        diagnostics.append(
            CybSimDiagnostic(code="BASELINE_INVALID", source=TOOL_NAME, message=str(exc)).to_dict()
        )
        return {"status": "FAIL", "entry_count": len(matrix.entries), "diagnostics": diagnostics}

    checked_entries = 0
    checked_variables = 0
    for entry in matrix.entries:
        fingerprint = baseline_by_entry.get(entry.id)
        if fingerprint is None:
            if entry.required:
                diagnostics.append(
                    CybSimDiagnostic(
                        code="BASELINE_ENTRY_MISSING",
                        source=TOOL_NAME,
                        message=f"Baseline missing required matrix entry: {entry.id}",
                    ).to_dict()
                )
            continue
        checked_entries += 1
        baseline_class = fingerprint.get("class")
        if baseline_class and str(baseline_class) != entry.class_name:
            diagnostics.append(
                CybSimDiagnostic(
                    code="BASELINE_CLASS_MISMATCH",
                    source=TOOL_NAME,
                    message=(
                        f"Baseline entry {entry.id} class mismatch: "
                        f"{baseline_class} != {entry.class_name}"
                    ),
                ).to_dict()
            )
        if entry.simulation is None:
            continue

        request = fingerprint.get("simulation_request")
        if not isinstance(request, Mapping):
            diagnostics.append(
                CybSimDiagnostic(
                    code="BASELINE_SIMULATION_REQUEST_MISSING",
                    source=TOOL_NAME,
                    message=f"Baseline missing simulation_request for simulated entry {entry.id}.",
                ).to_dict()
            )
            continue
        for key, expected in (
            ("start_time", entry.simulation.start_time),
            ("stop_time", entry.simulation.stop_time),
            ("number_of_intervals", entry.simulation.number_of_intervals),
            ("tolerance", entry.simulation.tolerance),
        ):
            if expected is None:
                continue
            actual = request.get(key)
            if isinstance(expected, int):
                matches = actual == expected
            else:
                try:
                    matches = math.isclose(float(actual), float(expected), rel_tol=0.0, abs_tol=0.0)
                except (TypeError, ValueError):
                    matches = False
            if not matches:
                diagnostics.append(
                    CybSimDiagnostic(
                        code="BASELINE_SIMULATION_REQUEST_MISMATCH",
                        source=TOOL_NAME,
                        message=f"Baseline {entry.id} {key} mismatch: {actual} != {expected}.",
                    ).to_dict()
                )
        expected_method = entry.simulation.method
        actual_method = request.get("method")
        if expected_method != actual_method:
            diagnostics.append(
                CybSimDiagnostic(
                    code="BASELINE_SIMULATION_REQUEST_MISMATCH",
                    source=TOOL_NAME,
                    message=f"Baseline {entry.id} method mismatch: {actual_method} != {expected_method}.",
                ).to_dict()
            )
        expected_defaults = entry.simulation.use_recorded_defaults
        actual_defaults = bool(request.get("use_recorded_defaults"))
        if expected_defaults != actual_defaults:
            diagnostics.append(
                CybSimDiagnostic(
                    code="BASELINE_SIMULATION_REQUEST_MISMATCH",
                    source=TOOL_NAME,
                    message=(
                        f"Baseline {entry.id} use_recorded_defaults mismatch: "
                        f"{actual_defaults} != {expected_defaults}."
                    ),
                ).to_dict()
            )
        if list(entry.simulation.time_samples) != list(fingerprint.get("time_samples") or []):
            diagnostics.append(
                CybSimDiagnostic(
                    code="BASELINE_TIME_SAMPLES_MISMATCH",
                    source=TOOL_NAME,
                    message=f"Baseline time samples differ for entry {entry.id}.",
                ).to_dict()
            )
        baseline_variables = _variables_by_result(fingerprint)
        for variable in entry.simulation.variables:
            baseline_variable = baseline_variables.get(variable.result)
            if baseline_variable is None:
                diagnostics.append(
                    CybSimDiagnostic(
                        code="BASELINE_VARIABLE_MISSING",
                        source=TOOL_NAME,
                        message=f"Baseline missing variable {variable.result} for entry {entry.id}.",
                    ).to_dict()
                )
                continue
            checked_variables += 1
            values = baseline_variable.get("values")
            if not isinstance(values, list) or len(values) != len(entry.simulation.time_samples):
                diagnostics.append(
                    CybSimDiagnostic(
                        code="BASELINE_VARIABLE_GRID_MISMATCH",
                        source=TOOL_NAME,
                        message=f"Baseline variable {variable.result} sample count differs for entry {entry.id}.",
                    ).to_dict()
                )
                continue
            for index, value in enumerate(values):
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    diagnostics.append(
                        CybSimDiagnostic(
                            code="BASELINE_NON_NUMERIC_VALUE",
                            source=TOOL_NAME,
                            message=f"Baseline variable {variable.result} non-numeric at sample {index}.",
                        ).to_dict()
                    )
                    continue
                if not math.isfinite(number):
                    diagnostics.append(
                        CybSimDiagnostic(
                            code="BASELINE_NON_FINITE_VALUE",
                            source=TOOL_NAME,
                            message=f"Baseline variable {variable.result} non-finite at sample {index}.",
                        ).to_dict()
                    )
    status = "PASS" if not diagnostics else "FAIL"
    return {
        "status": status,
        "entry_count": len(matrix.entries),
        "checked_entries": checked_entries,
        "checked_variables": checked_variables,
        "diagnostics": diagnostics,
    }


def _read_json_file(path: Path, *, label: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise AgentToolError(f"{label} not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise AgentToolError(f"{label} is not valid JSON: {path}: {exc}") from exc


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _source_artifact(path: Path, *, role: str) -> dict[str, Any]:
    if not path.is_file():
        raise AgentToolError(f"Legacy source artifact not found: {path}")
    return {
        "role": role,
        "path": str(path),
        "sha256": _sha256(path),
        "size_bytes": path.stat().st_size,
    }


def _legacy_stdout(value: Any, *, label: str, required: bool = True) -> str:
    if isinstance(value, Mapping):
        text = str(value.get("stdout") or "").strip()
    elif value is None:
        text = ""
    else:
        text = str(value).strip()
    if required and not text:
        raise AgentToolError(f"Legacy evidence is missing {label}.")
    return text


def _legacy_git_identity(legacy: Mapping[str, Any], name: str) -> dict[str, Any]:
    git = legacy.get("git")
    if not isinstance(git, Mapping) or not isinstance(git.get(name), Mapping):
        raise AgentToolError(f"Legacy evidence is missing git.{name}.")
    raw = git[name]
    return {
        "root": _legacy_stdout(raw.get("root"), label=f"git.{name}.root"),
        "branch": _legacy_stdout(raw.get("branch"), label=f"git.{name}.branch", required=False),
        "head": _legacy_stdout(raw.get("head"), label=f"git.{name}.head"),
        "status_short": tuple(
            line
            for line in _legacy_stdout(
                raw.get("status_short"),
                label=f"git.{name}.status_short",
                required=False,
            ).splitlines()
            if line.strip()
        ),
    }


def _legacy_environment(legacy: Mapping[str, Any]) -> dict[str, Any]:
    environment = legacy.get("environment")
    if not isinstance(environment, Mapping):
        return {}

    def raw(command: str) -> str | None:
        value = environment.get(command)
        if isinstance(value, Mapping):
            result = value.get("raw")
            return None if result is None else str(result)
        return None

    return {
        "openmodelica_version": raw("getVersion()"),
        "modelica_version": raw("getVersion(Modelica)"),
        "installation_directory": raw("getInstallationDirectoryPath()"),
    }


def _legacy_number(value: Any, *, label: str) -> float:
    if isinstance(value, bool) or value is None:
        raise AgentToolError(f"{label} must be a finite number.")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise AgentToolError(f"{label} must be a finite number.") from exc
    if not math.isfinite(number):
        raise AgentToolError(f"{label} must be finite.")
    return number


def _legacy_positive_number(value: Any, *, label: str) -> float:
    number = _legacy_number(value, label=label)
    if number <= 0:
        raise AgentToolError(f"{label} must be strictly positive.")
    return number


def _legacy_nonnegative_number(value: Any, *, label: str) -> float:
    number = _legacy_number(value, label=label)
    if number < 0:
        raise AgentToolError(f"{label} must be non-negative.")
    return number


def _legacy_int(value: Any, *, label: str) -> int:
    if isinstance(value, bool):
        raise AgentToolError(f"{label} must be an integer.")
    if isinstance(value, int):
        result = value
    elif isinstance(value, float) and value.is_integer():
        result = int(value)
    else:
        try:
            result = int(str(value))
        except (TypeError, ValueError) as exc:
            raise AgentToolError(f"{label} must be an integer.") from exc
    return result


def _load_result_vars(path: Path) -> frozenset[str]:
    payload = _read_json_file(path, label="legacy result-vars file")
    raw: Any
    if isinstance(payload, list):
        raw = payload
    elif isinstance(payload, Mapping):
        raw = payload.get("variables") or payload.get("result_vars") or payload.get("vars")
    else:
        raw = None
    if not isinstance(raw, list):
        raise AgentToolError(f"Legacy result-vars file must contain a variable list: {path}")
    return frozenset(str(item) for item in raw)


def _expand_legacy_paths(values: Sequence[str], *, base: Path) -> tuple[Path, ...]:
    paths: list[Path] = []
    for value in values:
        text = str(value)
        candidate = Path(text).expanduser()
        pattern = str(candidate if candidate.is_absolute() else base / candidate)
        matches = glob.glob(pattern) if any(char in text for char in "*?[") else [pattern]
        if not matches:
            paths.append(Path(pattern).resolve(strict=False))
        else:
            paths.extend(Path(match).resolve(strict=False) for match in matches)
    return tuple(dict.fromkeys(paths))


def _result_vars_for_simulation(
    simulation: Mapping[str, Any],
    *,
    explicit_paths: Sequence[Path],
    report_path: Path,
) -> tuple[Path | None, frozenset[str]]:
    reported = simulation.get("result_vars_path")
    candidates: list[Path] = []
    if isinstance(reported, str) and reported.strip():
        reported_path = Path(reported)
        candidates.append(reported_path if reported_path.is_absolute() else report_path.parent / reported_path)
    slug = str(simulation.get("slug") or "")
    if slug:
        candidates.extend(path for path in explicit_paths if slug.lower() in path.stem.lower())
    candidates.extend(explicit_paths)
    for candidate in dict.fromkeys(path.resolve(strict=False) for path in candidates):
        if candidate.is_file():
            return candidate, _load_result_vars(candidate)
    return None, frozenset()


def _legacy_simulation_request(
    simulation: Mapping[str, Any],
    *,
    variables: Sequence[Mapping[str, Any]],
    time_samples: Sequence[float],
) -> dict[str, Any]:
    slug = str(simulation.get("slug") or simulation.get("model") or "<unknown>")
    grid = simulation.get("grid")
    if not isinstance(grid, Mapping):
        raise AgentToolError(f"Legacy simulation {slug} is missing grid.")
    start_time = _legacy_number(grid.get("start"), label=f"{slug}.grid.start")
    stop_time = _legacy_number(grid.get("stop"), label=f"{slug}.grid.stop")
    if stop_time <= start_time:
        raise AgentToolError(f"{slug}.grid.stop must be greater than start.")
    intervals = _legacy_int(grid.get("number_of_intervals"), label=f"{slug}.grid.number_of_intervals")
    if intervals <= 0:
        raise AgentToolError(f"{slug}.grid.number_of_intervals must be positive.")
    tolerance = _legacy_positive_number(grid.get("tolerance"), label=f"{slug}.grid.tolerance")
    raw_method = str(grid.get("method") or "").strip()
    if not raw_method:
        raise AgentToolError(f"Legacy simulation {slug} is missing solver policy.")
    use_recorded_defaults = raw_method.lower().startswith("openmodelica default")
    method = None if use_recorded_defaults else raw_method
    return {
        "start_time": start_time,
        "stop_time": stop_time,
        "number_of_intervals": intervals,
        "time_samples": list(time_samples),
        "method": method,
        "tolerance": tolerance,
        "use_recorded_defaults": use_recorded_defaults,
        "parameter_overrides": {},
        "start_value_overrides": {},
        "variables": [dict(variable) for variable in variables],
    }


def _legacy_comparison_tolerances(simulation: Mapping[str, Any]) -> tuple[float, float]:
    comparison = simulation.get("comparison")
    if comparison is None:
        return 0.0, 0.0
    if not isinstance(comparison, Mapping):
        raise AgentToolError(f"Legacy simulation {simulation.get('slug')} comparison must be an object.")
    return (
        _legacy_nonnegative_number(comparison.get("atol"), label=f"{simulation.get('slug')}.comparison.atol"),
        _legacy_nonnegative_number(comparison.get("rtol"), label=f"{simulation.get('slug')}.comparison.rtol"),
    )


def _legacy_fingerprint_variable(
    fingerprint: Mapping[str, Any],
    *,
    slug: str,
    abs_tol: float,
    rel_tol: float,
    result_vars: frozenset[str],
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    source = str(fingerprint.get("source_variable") or "").strip()
    if not source:
        raise AgentToolError(f"Legacy simulation {slug} has a fingerprint without source_variable.")
    required = bool(fingerprint.get("required"))
    optional_missing = bool(fingerprint.get("optional_missing"))
    resolved = fingerprint.get("resolved_variable")
    resolved_name = str(resolved).strip() if resolved is not None else ""
    resolution = fingerprint.get("resolution") if isinstance(fingerprint.get("resolution"), Mapping) else {}

    if optional_missing or not resolved_name:
        if required:
            raise AgentToolError(
                f"Required legacy fingerprint {slug}:{source} has no exact resolved result variable."
            )
        return None, {
            "source": source,
            "required": False,
            "reason": "optional_unresolved",
            "legacy_resolution": dict(resolution),
        }

    if result_vars and resolved_name not in result_vars:
        raise AgentToolError(
            f"Legacy fingerprint {slug}:{source} resolves to {resolved_name}, "
            "but that exact result variable is absent from readSimulationResultVars evidence."
        )

    values = fingerprint.get("values")
    if not isinstance(values, list):
        raise AgentToolError(f"Legacy fingerprint {slug}:{source} values must be a list.")
    finite_values: list[Any] = []
    for index, value in enumerate(values):
        number = _legacy_number(value, label=f"{slug}.{source}.values[{index}]")
        finite_values.append(value if not isinstance(value, bool) else number)
    if required and fingerprint.get("finite") is not True:
        raise AgentToolError(f"Required legacy fingerprint {slug}:{source} is not finite.")

    effective_required = required
    diagnostics: list[dict[str, Any]] = []
    metadata: dict[str, Any] = {
        "legacy_required": required,
        "legacy_resolution": dict(resolution),
        "legacy_source_variable": source,
        "unit_source": fingerprint.get("unit_source"),
    }
    if fingerprint.get("note") is not None:
        metadata["legacy_note"] = fingerprint.get("note")

    if source == "stochX.so" or resolved_name == "stochX.so":
        effective_required = False
        metadata["stochastic_policy"] = "non_gating_no_reproducible_seed_evidence"
        diagnostics.append(
            CybSimDiagnostic(
                severity="warning",
                code="STOCHASTIC_NON_GATING",
                source=TOOL_NAME,
                message=(
                    "stochX.so was preserved as informational legacy provenance "
                    "because no reproducible seed/event policy is recorded."
                ),
            ).to_dict()
        )

    variable = {
        "source": source,
        "result": resolved_name,
        "required": effective_required,
        "abs_tol": abs_tol,
        "rel_tol": rel_tol,
        "values": finite_values,
        "finite_count": len(finite_values),
        "diagnostics": diagnostics,
        "metadata": metadata,
    }
    if fingerprint.get("units") is not None:
        variable["unit"] = str(fingerprint.get("units"))
    return variable, None


def _legacy_fingerprint_for_simulation(
    simulation: Mapping[str, Any],
    *,
    matrix_id: str,
    result_vars_path: Path | None,
    result_vars: frozenset[str],
) -> dict[str, Any]:
    slug = str(simulation.get("slug") or sanitize_label(str(simulation.get("model") or "legacy_entry")))
    model = str(simulation.get("model") or "")
    status = str(simulation.get("status") or "FAIL")
    abs_tol, rel_tol = _legacy_comparison_tolerances(simulation)
    variables: list[dict[str, Any]] = []
    variable_specs: list[dict[str, Any]] = []
    omitted_variables: list[dict[str, Any]] = []
    time_samples: tuple[float, ...] = ()

    if status == "SKIPPED_HEAVY":
        simulation_request = _legacy_simulation_request(simulation, variables=(), time_samples=())
        return {
            "schema_version": FINGERPRINT_SCHEMA_VERSION,
            "matrix_id": matrix_id,
            "entry_id": slug,
            "class": model,
            "status": "SKIPPED_HEAVY",
            "simulation_request": simulation_request,
            "time_samples": [],
            "result_file": simulation.get("result_file"),
            "variables": [],
            "diagnostics": [
                CybSimDiagnostic(
                    severity="warning",
                    code="HEAVY_SIMULATION_SKIPPED",
                    source=TOOL_NAME,
                    message="Legacy OM-1 evidence preserved the approved heavy-model simulation skip.",
                ).to_dict()
            ],
            "metadata": {
                "heavy_model_policy": "check_instantiate_required_simulation_optional_heavy",
                "legacy_status": status,
                "legacy_reason": simulation.get("reason"),
            },
        }

    fingerprints = simulation.get("fingerprints")
    if status == "PASS" and (not isinstance(fingerprints, list) or not fingerprints):
        raise AgentToolError(f"Legacy simulation {slug} passed but has no fingerprints.")
    if status == "PASS" and result_vars_path is None:
        raise AgentToolError(f"Legacy simulation {slug} has no result-vars evidence.")

    for raw_fingerprint in fingerprints or []:
        if not isinstance(raw_fingerprint, Mapping):
            raise AgentToolError(f"Legacy simulation {slug} has a non-object fingerprint.")
        raw_times = raw_fingerprint.get("sample_times")
        if not isinstance(raw_times, list) or not raw_times:
            raise AgentToolError(f"Legacy fingerprint {slug} has no sample_times.")
        sample_times = tuple(
            _legacy_number(value, label=f"{slug}.sample_times[]")
            for value in raw_times
        )
        if time_samples and sample_times != time_samples:
            raise AgentToolError(f"Legacy simulation {slug} has inconsistent fingerprint time grids.")
        time_samples = sample_times
        variable, omitted = _legacy_fingerprint_variable(
            raw_fingerprint,
            slug=slug,
            abs_tol=abs_tol,
            rel_tol=rel_tol,
            result_vars=result_vars,
        )
        if variable is not None:
            variables.append(variable)
            variable_specs.append(
                {
                    "source": variable["source"],
                    "result": variable["result"],
                    "required": variable["required"],
                    "abs_tol": variable["abs_tol"],
                    "rel_tol": variable["rel_tol"],
                }
            )
        if omitted is not None:
            omitted_variables.append(omitted)

    simulation_request = _legacy_simulation_request(
        simulation,
        variables=variable_specs,
        time_samples=time_samples,
    )
    return {
        "schema_version": FINGERPRINT_SCHEMA_VERSION,
        "matrix_id": matrix_id,
        "entry_id": slug,
        "class": model,
        "status": status,
        "simulation_request": simulation_request,
        "time_samples": list(time_samples),
        "result_file": simulation.get("result_file"),
        "result_vars_path": None if result_vars_path is None else str(result_vars_path),
        "variables": variables,
        "omitted_variables": omitted_variables,
        "commands": simulation.get("commands") or {},
        "diagnostics": [],
        "metadata": {
            "legacy_status": status,
            "legacy_result_vars_count": simulation.get("result_vars_count"),
        },
    }


def _legacy_entry_id_from_class(class_name: str, *, simulations_by_class: Mapping[str, str]) -> str:
    if class_name in simulations_by_class:
        return simulations_by_class[class_name]
    if class_name == "CybSim.UseCases.Papers.PBPK.frmRyu2022.lumpedMod":
        return "Ryu2022_lumpedMod"
    return sanitize_label(class_name.rsplit(".", 1)[-1])


def _legacy_stage_result(commands: Mapping[str, Any], expression: str, stage: str) -> dict[str, Any]:
    result = commands.get(expression)
    if not isinstance(result, Mapping):
        return {"stage": stage, "status": "MISSING", "detail": ""}
    ok = result.get("ok") is True
    parsed = result.get("parsed")
    raw = result.get("raw")
    diagnostics = result.get("diagnostics") or []
    if stage == "instantiate" and diagnostics:
        status = "PARTIAL_BASELINE"
    elif ok or parsed is not False:
        status = "PASS"
    else:
        status = "FAIL"
    detail = raw
    if detail in (None, "") and diagnostics:
        first = diagnostics[0]
        if isinstance(first, Mapping):
            detail = first.get("message") or first.get("exception_message") or ""
    return {
        "stage": stage,
        "status": status,
        "detail": "" if detail is None else str(detail),
        "command": expression,
    }


def _legacy_structural_fingerprint(
    entry: Mapping[str, Any],
    *,
    matrix_id: str,
    simulations_by_class: Mapping[str, str],
) -> dict[str, Any]:
    class_name = str(entry.get("class") or "")
    if not class_name:
        raise AgentToolError("Legacy matrix entry is missing class.")
    entry_id = _legacy_entry_id_from_class(class_name, simulations_by_class=simulations_by_class)
    commands = entry.get("commands") if isinstance(entry.get("commands"), Mapping) else {}
    stage_results = [
        _legacy_stage_result(commands, f"existClass({class_name})", "exists"),
        _legacy_stage_result(commands, f"getClassRestriction({class_name})", "restriction"),
        _legacy_stage_result(commands, f"checkModel({class_name})", "check"),
        _legacy_stage_result(commands, f"instantiateModel({class_name})", "instantiate"),
    ]
    diagnostics = []
    if str(entry.get("status") or "") == "PARTIAL_BASELINE":
        diagnostics.append(
            CybSimDiagnostic(
                severity="warning",
                code="PARTIAL_BASELINE",
                source=TOOL_NAME,
                message="Legacy OM-1 recorded a non-blocking standalone partial/outer/package diagnostic.",
            ).to_dict()
        )
    return {
        "schema_version": FINGERPRINT_SCHEMA_VERSION,
        "matrix_id": matrix_id,
        "entry_id": entry_id,
        "class": class_name,
        "status": str(entry.get("status") or "UNKNOWN"),
        "simulation_request": None,
        "time_samples": [],
        "variables": [],
        "class_report": {
            "status": str(entry.get("status") or "UNKNOWN"),
            "stage_results": stage_results,
            "json_report": None,
            "log": None,
        },
        "diagnostics": diagnostics,
        "metadata": {
            "legacy_coverage": entry.get("coverage"),
            "legacy_matrix": entry.get("matrix"),
        },
    }


def build_legacy_om1_baseline_payload(
    *,
    legacy_report_path: Path,
    legacy_baseline_md_path: Path | None,
    legacy_result_vars_paths: Sequence[Path],
    matrix_id: str,
) -> dict[str, Any]:
    legacy = _read_json_file(legacy_report_path, label="legacy OM-1 report")
    if not isinstance(legacy, Mapping):
        raise AgentToolError("Legacy OM-1 report must be a JSON object.")
    simulations = legacy.get("simulations")
    if not isinstance(simulations, list) or not simulations:
        raise AgentToolError("Legacy OM-1 report has no simulations list.")
    legacy_matrix = legacy.get("matrix")
    if not isinstance(legacy_matrix, list) or not legacy_matrix:
        raise AgentToolError("Legacy OM-1 report has no structural matrix list.")

    source_artifacts = [_source_artifact(legacy_report_path, role="legacy_report")]
    if legacy_baseline_md_path is not None:
        source_artifacts.append(_source_artifact(legacy_baseline_md_path, role="legacy_baseline_markdown"))
    for path in legacy_result_vars_paths:
        source_artifacts.append(_source_artifact(path, role="legacy_result_vars"))

    simulations_by_class = {
        str(simulation.get("model")): str(simulation.get("slug"))
        for simulation in simulations
        if isinstance(simulation, Mapping) and simulation.get("model") and simulation.get("slug")
    }
    simulation_classes = set(simulations_by_class)
    fingerprints = []
    for raw_entry in legacy_matrix:
        if not isinstance(raw_entry, Mapping):
            raise AgentToolError("Legacy structural matrix entries must be JSON objects.")
        class_name = str(raw_entry.get("class") or "")
        if class_name in simulation_classes:
            continue
        fingerprints.append(
            _legacy_structural_fingerprint(
                raw_entry,
                matrix_id=matrix_id,
                simulations_by_class=simulations_by_class,
            )
        )
    for raw_simulation in simulations:
        if not isinstance(raw_simulation, Mapping):
            raise AgentToolError("Legacy simulations must be JSON objects.")
        result_vars_path, result_vars = _result_vars_for_simulation(
            raw_simulation,
            explicit_paths=legacy_result_vars_paths,
            report_path=legacy_report_path,
        )
        fingerprints.append(
            _legacy_fingerprint_for_simulation(
                raw_simulation,
                matrix_id=matrix_id,
                result_vars_path=result_vars_path,
                result_vars=result_vars,
            )
        )

    return {
        "schema_version": FINGERPRINT_SCHEMA_VERSION,
        "matrix_id": matrix_id,
        "captured_at": str(legacy.get("finished_utc") or legacy.get("started_utc") or ""),
        "capture_kind": "legacy-om1-import",
        "source_schema": legacy.get("schema"),
        "git": {
            "pyxcybsim": _legacy_git_identity(legacy, "pyxcybsim"),
            "cybsim": _legacy_git_identity(legacy, "cybsim"),
        },
        "roots": {
            "pyxcybsim": legacy.get("repo_root"),
            "cybsim": legacy.get("cybsim_lib"),
            "package_mo": legacy.get("package_mo"),
            "logs_dir": legacy.get("logs_dir"),
        },
        "environment": _legacy_environment(legacy),
        "affected_path_coverage": legacy.get("affected_path_coverage") or {},
        "summary": legacy.get("summary") or {},
        "import": {
            "mode": "legacy-om1",
            "normalization_version": "legacy-om1-to-cybsim-validation-fingerprint-v1",
            "source_artifacts": source_artifacts,
            "policies": {
                "original_evidence_preserved": True,
                "new_openmodelica_execution": False,
                "ambiguous_mapping": "requires_exact_resolved_result_name_from_evidence",
                "stochastic": "stochX.so_non_gating_without_seed_evidence",
            },
        },
        "fingerprints": fingerprints,
    }


def run_legacy_om1_baseline_import(
    *,
    repo_root: Path,
    cybsim_root: Path,
    legacy_report: str,
    legacy_baseline_md: str | None,
    legacy_result_vars: Sequence[str],
    baseline_out: str | None,
    overwrite_baseline: bool,
    matrix_id: str,
    run_id: str | None,
    json_out: str | None,
    now: dt.datetime | None = None,
) -> tuple[int, dict[str, Any]]:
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
    report["environment"]["python"] = sys.executable
    report["legacy_baseline_import"] = {
        "schema_version": FINGERPRINT_SCHEMA_VERSION,
        "mode": "import-legacy-om1",
        "matrix_id": matrix_id,
        "fingerprints": [],
    }
    package_mo = cybsim_root / "package.mo"
    report["artifacts"]["package_mo"] = str(package_mo)
    try:
        report["artifacts"]["package_mo"] = str(verify_package_mo(cybsim_root))
    except AgentToolError as exc:
        _set_failure(
            report,
            STATUS_SOURCE_ERROR,
            CybSimDiagnostic(code="CYBSIM_PACKAGE_MO_MISSING", source=TOOL_NAME, message=str(exc)),
        )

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
        _finish_report(report, paths, finished_at=dt.datetime.now().isoformat(timespec="seconds"))
        return int(report["exit_code"]), report

    legacy_report_path = _resolve_user_path(legacy_report, base=repo_root)
    legacy_baseline_md_path = (
        None
        if legacy_baseline_md is None
        else _resolve_user_path(legacy_baseline_md, base=repo_root)
    )
    result_vars_paths = _expand_legacy_paths(legacy_result_vars, base=repo_root)
    report["artifacts"]["legacy_report"] = str(legacy_report_path)
    if legacy_baseline_md_path is not None:
        report["artifacts"]["legacy_baseline_markdown"] = str(legacy_baseline_md_path)
    report["artifacts"]["legacy_result_vars"] = [str(path) for path in result_vars_paths]

    if report.get("status") != STATUS_PASS:
        _finish_report(report, paths, finished_at=dt.datetime.now().isoformat(timespec="seconds"))
        return int(report["exit_code"]), report

    try:
        payload = build_legacy_om1_baseline_payload(
            legacy_report_path=legacy_report_path,
            legacy_baseline_md_path=legacy_baseline_md_path,
            legacy_result_vars_paths=result_vars_paths,
            matrix_id=matrix_id,
        )
        write_json_report(payload, baseline_out_path)
        report["legacy_baseline_import"]["fingerprints"] = [
            {
                "entry_id": fingerprint.get("entry_id"),
                "class": fingerprint.get("class"),
                "status": fingerprint.get("status"),
                "variable_count": len(fingerprint.get("variables") or []),
            }
            for fingerprint in payload["fingerprints"]
        ]
    except Exception as exc:
        _set_failure(
            report,
            STATUS_TOOL_ERROR,
            diagnostic_from_exception(
                "LEGACY_BASELINE_IMPORT_FAILED",
                "Legacy OM-1 baseline import failed.",
                exc,
                source=TOOL_NAME,
            ),
        )

    _finish_report(report, paths, finished_at=dt.datetime.now().isoformat(timespec="seconds"))
    return int(report["exit_code"]), report


def run_matrix_static_validation(
    *,
    repo_root: Path,
    cybsim_root: Path,
    matrix_path: Path,
    baseline: str | None,
    run_id: str | None,
    json_out: str | None,
    now: dt.datetime | None = None,
) -> tuple[int, dict[str, Any]]:
    matrix = load_matrix(matrix_path)
    report, paths, package_mo = _prepare_report(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        matrix=matrix,
        matrix_path=matrix_path,
        mode="validate",
        run_id=run_id,
        json_out=json_out,
        now=now,
    )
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

    for entry in matrix.entries:
        report["matrix_validation"]["entries"].append(
            {
                "id": entry.id,
                "class": entry.class_name,
                "required": entry.required,
                "stages": list(entry.stages),
                "status": "SCHEMA_OK",
            }
        )

    if baseline is not None and report.get("status") == STATUS_PASS:
        baseline_path = _resolve_user_path(baseline, base=repo_root)
        report["artifacts"]["baseline"] = str(baseline_path)
        try:
            baseline_payload = _load_baseline(baseline_path)
            compatibility = validate_matrix_baseline_compatibility(
                matrix=matrix,
                baseline=baseline_payload,
            )
            report["matrix_validation"]["baseline_compatibility"] = compatibility
            for diagnostic in compatibility.get("diagnostics", []) or []:
                report["diagnostics"].append(diagnostic)
            if compatibility.get("status") != "PASS" and report.get("status") == STATUS_PASS:
                report["status"] = STATUS_TOOL_ERROR
                report["exit_code"] = EXIT_CODES[STATUS_TOOL_ERROR]
        except AgentToolError as exc:
            _set_failure(
                report,
                STATUS_TOOL_ERROR,
                CybSimDiagnostic(code="BASELINE_INVALID", source=TOOL_NAME, message=str(exc)),
            )

    _finish_report(report, paths, finished_at=dt.datetime.now().isoformat(timespec="seconds"))
    return int(report["exit_code"]), report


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
        description="Capture, compare, or import CybSim validation fingerprints."
    )
    parser.add_argument("--matrix", help="Path to a CybSim validation matrix JSON file.")
    parser.add_argument("--mode", required=True, choices=("capture", "compare", "validate", "import-legacy-om1"))
    parser.add_argument("--baseline", help="Approved baseline JSON path, required in compare mode and optional in validate mode.")
    parser.add_argument("--baseline-out", help="Baseline JSON output path for capture or legacy import mode.")
    parser.add_argument("--overwrite-baseline", action="store_true", help="Allow replacing --baseline-out.")
    parser.add_argument("--legacy-report", help="Accepted legacy OM-1 probe report JSON, required in import mode.")
    parser.add_argument("--legacy-baseline-md", help="Accepted legacy OM-1 baseline Markdown provenance.")
    parser.add_argument(
        "--legacy-result-vars",
        action="append",
        default=[],
        help="Accepted readSimulationResultVars JSON path or glob. May be repeated.",
    )
    parser.add_argument(
        "--matrix-id",
        default="om1-validation-matrix",
        help="Matrix id to record in imported canonical fingerprints.",
    )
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
        if args.mode == "import-legacy-om1":
            if args.legacy_report is None:
                raise ValueError("--mode import-legacy-om1 requires --legacy-report.")
            exit_code, report = run_legacy_om1_baseline_import(
                repo_root=repo_root,
                cybsim_root=cybsim_root,
                legacy_report=args.legacy_report,
                legacy_baseline_md=args.legacy_baseline_md,
                legacy_result_vars=args.legacy_result_vars,
                baseline_out=args.baseline_out,
                overwrite_baseline=args.overwrite_baseline,
                matrix_id=args.matrix_id,
                run_id=args.run_id,
                json_out=args.json_out,
            )
        elif args.mode == "validate":
            if args.matrix is None:
                raise ValueError("--mode validate requires --matrix.")
            matrix_path = _resolve_user_path(args.matrix, base=repo_root)
            exit_code, report = run_matrix_static_validation(
                repo_root=repo_root,
                cybsim_root=cybsim_root,
                matrix_path=matrix_path,
                baseline=args.baseline,
                run_id=args.run_id,
                json_out=args.json_out,
            )
        else:
            if args.matrix is None:
                raise ValueError(f"--mode {args.mode} requires --matrix.")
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

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import AgentToolError, find_repo_root, import_module_version, sanitize_label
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
        resolve_cybsim_root,
        verify_independent_git_roots,
        verify_package_mo,
        write_json_report,
    )
else:  # pragma: no cover
    from ._common import AgentToolError, find_repo_root, import_module_version, sanitize_label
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
        resolve_cybsim_root,
        verify_independent_git_roots,
        verify_package_mo,
        write_json_report,
    )


TOOL_NAME = "cybsim_validate_class"
DEFAULT_STAGES = ("load", "exists", "restriction", "check", "instantiate")
ALLOWED_STAGES = frozenset(DEFAULT_STAGES)
RESTRICTION_COMMANDS = (
    ("isModel", "model"),
    ("isPackage", "package"),
    ("isFunction", "function"),
    ("isRecord", "record"),
    ("isConnector", "connector"),
)
MAX_REPORTED_TEXT = 4000

ImportChecker = Callable[[str], tuple[bool, str]]
ControllerFactory = Callable[..., Any]


def check_importable(module_name: str) -> tuple[bool, str]:
    return import_module_version(module_name)


def create_controller(*, package_mo: Path, load_msl: bool = True) -> Any:
    """Create a real OpenModelica controller lazily."""

    from core.models_mo.om_session import OMSessionConfig, OMSessionController

    config = OMSessionConfig(cybsim_package=package_mo, load_msl=load_msl)
    return OMSessionController.create_real(config=config)


def parse_stages(value: str | Sequence[str] | None) -> tuple[str, ...]:
    if value is None:
        return DEFAULT_STAGES
    if isinstance(value, str):
        raw = re.split(r"[,;\s]+", value.strip()) if value.strip() else []
    else:
        raw = [str(item).strip() for item in value]
    stages = tuple(dict.fromkeys(item for item in raw if item))
    if not stages:
        raise ValueError("At least one validation stage must be provided.")
    unknown = sorted(set(stages) - ALLOWED_STAGES)
    if unknown:
        raise ValueError(f"Unsupported CybSim validation stage(s): {', '.join(unknown)}")
    return stages


def parse_variables(values: Sequence[str] | None) -> tuple[dict[str, str], ...]:
    parsed: list[dict[str, str]] = []
    for value in values or ():
        if "=" not in value:
            raise ValueError("--variable must use NAME=RESULT_NAME.")
        source, result = value.split("=", 1)
        source = source.strip()
        result = result.strip()
        if not source or not result:
            raise ValueError("--variable must include non-empty NAME and RESULT_NAME.")
        parsed.append({"source": source, "result": result})
    return tuple(parsed)


def _append_diagnostic(report: dict[str, Any], diagnostic: CybSimDiagnostic) -> None:
    report["diagnostics"].append(diagnostic.to_dict())


def _set_failure(
    report: dict[str, Any],
    status: str,
    diagnostic: CybSimDiagnostic,
) -> None:
    report["status"] = status
    report["exit_code"] = EXIT_CODES[status]
    _append_diagnostic(report, diagnostic)


def _clip(value: Any) -> Any:
    if isinstance(value, str) and len(value) > MAX_REPORTED_TEXT:
        clipped = value[:MAX_REPORTED_TEXT]
        return f"{clipped}\n... <truncated {len(value) - MAX_REPORTED_TEXT} chars>"
    if isinstance(value, list):
        return [_clip(item) for item in value]
    if isinstance(value, dict):
        return {key: _clip(item) for key, item in value.items()}
    return value


def _record_command(report: dict[str, Any], result: Any) -> None:
    data = om_result_to_dict(result)
    data["raw_response"] = _clip(data.get("raw_response"))
    data["parsed_value"] = _clip(data.get("parsed_value"))
    report["commands"].append(data)


def _add_stage(
    report: dict[str, Any],
    stage: str,
    status: str,
    *,
    detail: str = "",
    expression: str | None = None,
    data: Mapping[str, Any] | None = None,
) -> None:
    report["class_validation"]["stage_results"].append(
        {
            "stage": stage,
            "status": status,
            "detail": detail,
            "expression": expression,
            "data": dict(data or {}),
        }
    )


def _result_text(result: Any) -> str | None:
    value = getattr(result, "parsed_value", None)
    if value in (None, False, ""):
        return None
    return str(value)


def _result_passed(result: Any) -> bool:
    if om_result_has_error(result):
        return False
    value = getattr(result, "parsed_value", None)
    return value not in (None, False, "")


def _finish_report(report: dict[str, Any], paths: Any, *, finished_at: str) -> None:
    report["finished_at"] = finished_at
    report["exit_code"] = EXIT_CODES.get(str(report.get("status")), EXIT_CODES[STATUS_INTERNAL_ERROR])
    write_json_report(report, paths.json_path)
    _write_class_log(report, paths.log_path)


def _write_class_log(report: Mapping[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "CybSim class validation",
        f"tool: {report.get('tool')}",
        f"status: {report.get('status')}",
        f"exit_code: {report.get('exit_code')}",
        f"class: {report.get('class_validation', {}).get('class')}",
        f"started_at: {report.get('started_at')}",
        f"finished_at: {report.get('finished_at')}",
        "",
        "stage_results:",
    ]
    for stage in report.get("class_validation", {}).get("stage_results", []) or []:
        if isinstance(stage, Mapping):
            lines.append(
                "  - "
                + str(stage.get("stage"))
                + " "
                + str(stage.get("status"))
                + ": "
                + str(stage.get("detail"))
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
    class_name: str,
    stages: tuple[str, ...],
    simulate: bool,
    variables: tuple[dict[str, str], ...],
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
    report["class_validation"] = {
        "class": class_name,
        "requested_stages": list(stages),
        "simulate": simulate,
        "variables": list(variables),
        "stage_results": [],
    }
    package_mo = cybsim_root / "package.mo"
    report["artifacts"]["package_mo"] = str(package_mo)
    return report, paths, package_mo


def _validate_simulation_request(
    *,
    simulate: bool,
    stages: tuple[str, ...],
    start_time: float | None,
    stop_time: float | None,
    number_of_intervals: int | None,
    variables: tuple[dict[str, str], ...],
) -> None:
    if not simulate:
        return
    required_stages = {"load", "exists", "restriction"}
    missing = sorted(required_stages - set(stages))
    if missing:
        raise AgentToolError(
            "--simulate requires stages: " + ",".join(sorted(required_stages))
        )
    if start_time is None or stop_time is None or number_of_intervals is None:
        raise AgentToolError(
            "--simulate requires --start-time, --stop-time, and --number-of-intervals."
        )
    if number_of_intervals <= 0:
        raise AgentToolError("--number-of-intervals must be positive.")
    if stop_time <= start_time:
        raise AgentToolError("--stop-time must be greater than --start-time.")
    if not variables:
        raise AgentToolError("--simulate requires at least one explicit --variable NAME=RESULT_NAME.")


def _inspect_restriction(
    *,
    report: dict[str, Any],
    controller: Any,
    class_name: str,
) -> tuple[dict[str, Any], bool]:
    facts: dict[str, Any] = {}
    true_restrictions: list[str] = []
    for command, restriction in RESTRICTION_COMMANDS:
        result = controller.send(f"{command}({class_name})", false_is_error=False)
        _record_command(report, result)
        value = getattr(result, "parsed_value", None)
        facts[restriction] = value
        if value is True:
            true_restrictions.append(restriction)

    partial_result = controller.send(f"isPartial({class_name})", false_is_error=False)
    _record_command(report, partial_result)
    is_partial = getattr(partial_result, "parsed_value", None) is True
    facts["partial"] = is_partial

    if len(true_restrictions) > 1:
        return {"restriction": "ambiguous", "facts": facts, "partial": is_partial}, False
    restriction = true_restrictions[0] if true_restrictions else "unknown"
    return {"restriction": restriction, "facts": facts, "partial": is_partial}, True


def _simulate_command(
    *,
    class_name: str,
    start_time: float,
    stop_time: float,
    number_of_intervals: int,
    method: str | None,
    variables: tuple[dict[str, str], ...],
    result_file: Path,
) -> str:
    from core.models_mo.om_session import quote_om_string

    variable_filter = "|".join(re.escape(item["result"]) for item in variables)
    result_suffix = "_res.mat"
    result_name = result_file.name
    result_prefix = (
        result_name[: -len(result_suffix)]
        if result_name.endswith(result_suffix)
        else result_file.stem
    )
    parts = [
        class_name,
        f"startTime={start_time}",
        f"stopTime={stop_time}",
        f"numberOfIntervals={number_of_intervals}",
        f"fileNamePrefix={quote_om_string(result_prefix)}",
    ]
    if method:
        parts.append(f"method={quote_om_string(method)}")
    if variable_filter:
        # ``quote_om_string`` is intentionally path-oriented and normalizes
        # backslashes to forward slashes. A regex needs its backslashes
        # preserved and escaped in the Modelica string literal.
        parts.append(f"variableFilter={json.dumps(variable_filter, ensure_ascii=False)}")
    return "simulate(" + ", ".join(parts) + ")"


def run_class_validation(
    *,
    repo_root: Path,
    cybsim_root: Path,
    class_name: str,
    stages: tuple[str, ...],
    simulate: bool,
    start_time: float | None,
    stop_time: float | None,
    number_of_intervals: int | None,
    method: str | None,
    variables: tuple[dict[str, str], ...],
    run_id: str | None,
    json_out: str | None,
    import_checker: ImportChecker = check_importable,
    controller_factory: ControllerFactory = create_controller,
    now: dt.datetime | None = None,
) -> tuple[int, dict[str, Any]]:
    if not class_name or not class_name.strip():
        raise AgentToolError("CLASS must be a non-empty Modelica class path.")
    class_name = class_name.strip()
    _validate_simulation_request(
        simulate=simulate,
        stages=stages,
        start_time=start_time,
        stop_time=stop_time,
        number_of_intervals=number_of_intervals,
        variables=variables,
    )

    report, paths, package_mo = _prepare_report(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        class_name=class_name,
        stages=stages,
        simulate=simulate,
        variables=variables,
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

    ok, import_detail = import_checker("OMPython")
    report["environment"]["ompython"] = {"ok": ok, "detail": import_detail}
    if not ok:
        _set_failure(
            report,
            STATUS_ENVIRONMENT_ERROR,
            CybSimDiagnostic(code="OMPYTHON_UNAVAILABLE", source=TOOL_NAME, message=import_detail),
        )
        _finish_report(report, paths, finished_at=finished())
        return int(report["exit_code"]), report

    restriction_info: dict[str, Any] | None = None
    controller = None
    try:
        controller = controller_factory(package_mo=package_mo, load_msl=True)

        om_work_dir = str(paths.work_dir).replace("\\", "/")
        cd_result = controller.send(f'OpenModelica.Scripting.cd("{om_work_dir}")')
        _record_command(report, cd_result)
        if om_result_has_error(cd_result):
            _set_failure(
                report,
                STATUS_TOOL_ERROR,
                CybSimDiagnostic(
                    code="OM_WORKDIR_FAILED",
                    source=TOOL_NAME,
                    message="OpenModelica did not accept the safe working directory.",
                    command=getattr(cd_result, "expression", None),
                ),
            )
            _finish_report(report, paths, finished_at=finished())
            return int(report["exit_code"]), report

        version_result = controller.send("getVersion()")
        _record_command(report, version_result)
        if om_result_has_error(version_result):
            _set_failure(
                report,
                STATUS_ENVIRONMENT_ERROR,
                CybSimDiagnostic(
                    code="OPENMODELICA_VERSION_FAILED",
                    source=TOOL_NAME,
                    message="OpenModelica session was created but getVersion() failed.",
                    command=getattr(version_result, "expression", None),
                ),
            )
            _finish_report(report, paths, finished_at=finished())
            return int(report["exit_code"]), report
        report["environment"]["openmodelica_version"] = _result_text(version_result)

        msl_version = controller.send("getVersion(Modelica)", false_is_error=False)
        _record_command(report, msl_version)
        report["environment"]["modelica_standard_library_version"] = _result_text(msl_version)
        if report["environment"]["modelica_standard_library_version"] is None:
            _append_diagnostic(
                report,
                CybSimDiagnostic(
                    code="MSL_VERSION_UNAVAILABLE",
                    severity="warning",
                    source=TOOL_NAME,
                    message="Modelica Standard Library version was unavailable through getVersion(Modelica).",
                    command=getattr(msl_version, "expression", None),
                ),
            )

        if "load" in stages:
            msl_load = controller.load_modelica_standard_library()
            _record_command(report, msl_load)
            if getattr(msl_load, "success", None) is False:
                _append_diagnostic(
                    report,
                    CybSimDiagnostic(
                        code="MSL_LOAD_RETURNED_FALSE",
                        severity="warning",
                        source=TOOL_NAME,
                        message="loadModel(Modelica) returned false; continuing to load CybSim/package.mo.",
                        command=getattr(msl_load, "expression", None),
                    ),
                )
            load_result = controller.load_file(package_mo)
            _record_command(report, load_result)
            if om_result_has_error(load_result):
                _set_failure(
                    report,
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="CYBSIM_LOADFILE_FAILED",
                        source=TOOL_NAME,
                        message="OpenModelica failed to load CybSim/package.mo.",
                        command=getattr(load_result, "expression", None),
                    ),
                )
                _add_stage(report, "load", "FAIL", expression=getattr(load_result, "expression", None))
                _finish_report(report, paths, finished_at=finished())
                return int(report["exit_code"]), report
            _add_stage(report, "load", "PASS", expression=getattr(load_result, "expression", None))

        if "exists" in stages:
            exists_result = controller.class_exists(class_name)
            _record_command(report, exists_result)
            if not _result_passed(exists_result):
                _set_failure(
                    report,
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="CLASS_NOT_FOUND",
                        source=TOOL_NAME,
                        message=f"Class not found or not loadable: {class_name}",
                        command=getattr(exists_result, "expression", None),
                    ),
                )
                _add_stage(report, "exists", "FAIL", expression=getattr(exists_result, "expression", None))
                _finish_report(report, paths, finished_at=finished())
                return int(report["exit_code"]), report
            _add_stage(report, "exists", "PASS", expression=getattr(exists_result, "expression", None))

        if "restriction" in stages:
            restriction_info, restriction_ok = _inspect_restriction(
                report=report,
                controller=controller,
                class_name=class_name,
            )
            if not restriction_ok:
                _set_failure(
                    report,
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="CLASS_RESTRICTION_AMBIGUOUS",
                        source=TOOL_NAME,
                        message=f"Class restriction is ambiguous for {class_name}.",
                    ),
                )
                _add_stage(report, "restriction", "FAIL", data=restriction_info)
                _finish_report(report, paths, finished_at=finished())
                return int(report["exit_code"]), report
            status_detail = str(restriction_info.get("restriction"))
            if restriction_info.get("restriction") == "unknown":
                _append_diagnostic(
                    report,
                    CybSimDiagnostic(
                        code="CLASS_RESTRICTION_UNKNOWN",
                        severity="warning",
                        source=TOOL_NAME,
                        message=f"Class restriction could not be determined for {class_name}.",
                    ),
                )
            _add_stage(report, "restriction", "PASS", detail=status_detail, data=restriction_info)

        if "check" in stages:
            check_result = controller.send(f"checkModel({class_name})", false_is_error=False)
            _record_command(report, check_result)
            if not _result_passed(check_result):
                _set_failure(
                    report,
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="CHECKMODEL_FAILED",
                        source=TOOL_NAME,
                        message=f"checkModel failed for {class_name}.",
                        command=getattr(check_result, "expression", None),
                    ),
                )
                _add_stage(report, "check", "FAIL", expression=getattr(check_result, "expression", None))
                _finish_report(report, paths, finished_at=finished())
                return int(report["exit_code"]), report
            _add_stage(report, "check", "PASS", expression=getattr(check_result, "expression", None))

        if "instantiate" in stages:
            instantiate_result = controller.send(f"instantiateModel({class_name})", false_is_error=False)
            _record_command(report, instantiate_result)
            if not _result_passed(instantiate_result):
                _set_failure(
                    report,
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="INSTANTIATEMODEL_FAILED",
                        source=TOOL_NAME,
                        message=f"instantiateModel failed for {class_name}.",
                        command=getattr(instantiate_result, "expression", None),
                    ),
                )
                _add_stage(report, "instantiate", "FAIL", expression=getattr(instantiate_result, "expression", None))
                _finish_report(report, paths, finished_at=finished())
                return int(report["exit_code"]), report
            _add_stage(
                report,
                "instantiate",
                "PASS",
                expression=getattr(instantiate_result, "expression", None),
            )

        if simulate:
            if restriction_info is None:
                raise AgentToolError("--simulate requires restriction inspection before simulation.")
            if restriction_info.get("restriction") != "model" or restriction_info.get("partial") is True:
                _set_failure(
                    report,
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="CLASS_NOT_SIMULABLE",
                        source=TOOL_NAME,
                        message=f"Class is not a non-partial model: {class_name}.",
                    ),
                )
                _add_stage(report, "simulate", "FAIL", data=restriction_info)
                _finish_report(report, paths, finished_at=finished())
                return int(report["exit_code"]), report
            result_file = paths.work_dir / f"{sanitize_label(class_name)}_res.mat"
            report["artifacts"]["simulation_result_file"] = str(result_file)
            assert start_time is not None
            assert stop_time is not None
            assert number_of_intervals is not None
            command = _simulate_command(
                class_name=class_name,
                start_time=start_time,
                stop_time=stop_time,
                number_of_intervals=number_of_intervals,
                method=method,
                variables=variables,
                result_file=result_file,
            )
            simulate_result = controller.send(command, false_is_error=False)
            _record_command(report, simulate_result)
            simulation_payload = getattr(simulate_result, "parsed_value", None)
            returned_result_file = (
                simulation_payload.get("resultFile")
                if isinstance(simulation_payload, Mapping)
                else None
            )
            if not _result_passed(simulate_result) or not isinstance(returned_result_file, str) or not returned_result_file.strip():
                _set_failure(
                    report,
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="SIMULATE_FAILED",
                        source=TOOL_NAME,
                        message=f"simulate failed for {class_name}.",
                        command=getattr(simulate_result, "expression", None),
                    ),
                )
                _add_stage(report, "simulate", "FAIL", expression=command)
                _finish_report(report, paths, finished_at=finished())
                return int(report["exit_code"]), report
            returned_path = Path(returned_result_file)
            if not returned_path.is_absolute():
                returned_path = paths.work_dir / returned_path
            report["artifacts"]["simulation_result_file"] = str(returned_path.resolve(strict=False))
            _add_stage(report, "simulate", "PASS", expression=command)

    except ModuleNotFoundError as exc:
        _set_failure(
            report,
            STATUS_ENVIRONMENT_ERROR,
            diagnostic_from_exception(
                "OMPYTHON_SESSION_UNAVAILABLE",
                "Could not create an OMPython-backed OpenModelica session.",
                exc,
                source=TOOL_NAME,
            ),
        )
    except AgentToolError as exc:
        _set_failure(
            report,
            STATUS_TOOL_ERROR,
            CybSimDiagnostic(code="INVALID_CLASS_VALIDATION_REQUEST", source=TOOL_NAME, message=str(exc)),
        )
    except Exception as exc:  # pragma: no cover - real runtime dependent
        _set_failure(
            report,
            STATUS_ENVIRONMENT_ERROR,
            diagnostic_from_exception(
                "OPENMODELICA_CLASS_VALIDATION_FAILED",
                "OpenModelica class validation failed.",
                exc,
                source=TOOL_NAME,
            ),
        )
    finally:
        if controller is not None:
            close = getattr(controller, "close", None)
            if callable(close):
                close()

    _finish_report(report, paths, finished_at=finished())
    return int(report["exit_code"]), report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate one CybSim Modelica class through explicit OpenModelica stages."
    )
    parser.add_argument("class_name", metavar="CLASS", help="Fully qualified CybSim class path.")
    parser.add_argument(
        "--cybsim-root",
        help="Path to the independent CybSim repository root containing package.mo.",
    )
    parser.add_argument("--run-id", help="Stable run id used below notes/agent-runs/YYYY-MM-DD/.")
    parser.add_argument(
        "--stages",
        default=",".join(DEFAULT_STAGES),
        help="Comma/space separated stages: load,exists,restriction,check,instantiate.",
    )
    parser.add_argument("--simulate", action="store_true", help="Run an explicit simulation stage.")
    parser.add_argument("--start-time", type=float)
    parser.add_argument("--stop-time", type=float)
    parser.add_argument("--number-of-intervals", type=int)
    parser.add_argument("--method")
    parser.add_argument(
        "--variable",
        action="append",
        default=[],
        help="Explicit variable mapping NAME=RESULT_NAME. Repeatable.",
    )
    parser.add_argument("--json-out", help="Optional safe JSON report path.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        stages = parse_stages(args.stages)
        variables = parse_variables(args.variable)
        repo_root = find_repo_root()
        cybsim_root = resolve_cybsim_root(repo_root, explicit=args.cybsim_root)
        exit_code, report = run_class_validation(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            class_name=args.class_name,
            stages=stages,
            simulate=args.simulate,
            start_time=args.start_time,
            stop_time=args.stop_time,
            number_of_intervals=args.number_of_intervals,
            method=args.method,
            variables=variables,
            run_id=args.run_id,
            json_out=args.json_out,
            import_checker=check_importable,
            controller_factory=create_controller,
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
    if report.get("environment", {}).get("openmodelica_version"):
        print(f"OPENMODELICA_VERSION={report['environment']['openmodelica_version']}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

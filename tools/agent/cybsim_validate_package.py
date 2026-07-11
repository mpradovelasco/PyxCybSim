from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import time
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
        STATUS_SKIP_UNAVAILABLE,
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
    from tools.agent import cybsim_validate_class as class_tool
else:  # pragma: no cover
    from ._common import AgentToolError, find_repo_root, sanitize_label
    from ._cybsim_common import (
        EXIT_CODES,
        STATUS_ENVIRONMENT_ERROR,
        STATUS_INTERNAL_ERROR,
        STATUS_PASS,
        STATUS_SKIP_UNAVAILABLE,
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
    from . import cybsim_validate_class as class_tool


TOOL_NAME = "cybsim_validate_package"
PACKAGE_SCHEMA_VERSION = "cybsim-package-validation-v1"
DEFAULT_MAX_CLASSES = 25
DEFAULT_TIME_LIMIT_SECONDS = 300.0
VALIDATION_ONLY_MODEL_STAGES = frozenset(("check", "instantiate"))
RESTRICTION_COMMANDS = class_tool.RESTRICTION_COMMANDS


@dataclass(frozen=True)
class DiscoveredClass:
    class_name: str
    restriction: str
    partial: bool | None
    facts: Mapping[str, Any] = field(default_factory=dict)
    root: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "class": self.class_name,
            "restriction": self.restriction,
            "partial": self.partial,
            "facts": dict(self.facts),
        }
        if self.root is not None:
            payload["root"] = self.root
        return payload


@dataclass(frozen=True)
class PackageDiscovery:
    classes: tuple[DiscoveredClass, ...]
    skipped: tuple[dict[str, Any], ...] = ()
    discovered_count: int | None = None


class PackageValidationFailure(AgentToolError):
    def __init__(self, status: str, diagnostic: CybSimDiagnostic) -> None:
        super().__init__(diagnostic.message)
        self.status = status
        self.diagnostic = diagnostic


ImportChecker = Callable[[str], tuple[bool, str]]
ControllerFactory = Callable[..., Any]
DiscoveryRunner = Callable[..., PackageDiscovery]
ClassRunner = Callable[..., tuple[int, dict[str, Any]]]


def check_importable(module_name: str) -> tuple[bool, str]:
    return class_tool.check_importable(module_name)


def create_controller(*, package_mo: Path, load_msl: bool = True) -> Any:
    return class_tool.create_controller(package_mo=package_mo, load_msl=load_msl)


def parse_stages(value: str | Sequence[str] | None) -> tuple[str, ...]:
    return class_tool.parse_stages(value)


def parse_roots(value: str | Sequence[str] | None, *, package_name: str) -> tuple[str, ...]:
    if value is None:
        return (package_name,)
    if isinstance(value, str):
        raw = re.split(r"[,;\s]+", value.strip()) if value.strip() else []
    else:
        raw = [str(item).strip() for item in value]
    roots = tuple(dict.fromkeys(item for item in raw if item))
    if not roots:
        raise ValueError("At least one package root must be provided.")
    for root in roots:
        if root != package_name and not root.startswith(package_name + "."):
            raise ValueError(f"Root {root!r} is outside requested package {package_name!r}.")
    return roots


def parse_max_classes(value: int | str | None) -> int:
    max_classes = DEFAULT_MAX_CLASSES if value is None else int(value)
    if max_classes <= 0:
        raise ValueError("--max-classes must be positive.")
    return max_classes


def parse_time_limit_seconds(value: float | str | None) -> float | None:
    if value in (None, ""):
        return DEFAULT_TIME_LIMIT_SECONDS
    seconds = float(value)
    if seconds <= 0:
        raise ValueError("--time-limit-seconds must be positive.")
    return seconds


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
    _refresh_summary(report)
    write_json_report(report, paths.json_path)
    _write_package_log(report, paths.log_path)


def _write_package_log(report: Mapping[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    validation = report.get("package_validation", {}) or {}
    lines = [
        "CybSim package validation",
        f"tool: {report.get('tool')}",
        f"status: {report.get('status')}",
        f"exit_code: {report.get('exit_code')}",
        f"package: {validation.get('package')}",
        f"roots: {', '.join(validation.get('roots', []) or [])}",
        f"started_at: {report.get('started_at')}",
        f"finished_at: {report.get('finished_at')}",
        "",
        "summary:",
    ]
    summary = validation.get("summary", {}) or {}
    for key in ("discovered", "validated", "skipped", "failed"):
        lines.append(f"  {key}: {summary.get(key, 0)}")
    lines.append("")
    lines.append("classes:")
    for item in validation.get("classes", []) or []:
        if isinstance(item, Mapping):
            lines.append(
                "  - "
                + str(item.get("class"))
                + " "
                + str(item.get("status"))
                + ": "
                + str(item.get("reason", ""))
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


def _record_command(report: dict[str, Any], result: Any) -> None:
    report["commands"].append(om_result_to_dict(result))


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


def _prepare_report(
    *,
    repo_root: Path,
    cybsim_root: Path,
    package_name: str,
    roots: tuple[str, ...],
    stages: tuple[str, ...],
    include_partials: bool,
    max_classes: int,
    time_limit_seconds: float | None,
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
    package_mo = cybsim_root / "package.mo"
    report["artifacts"]["package_mo"] = str(package_mo)
    report["package_validation"] = {
        "schema_version": PACKAGE_SCHEMA_VERSION,
        "package": package_name,
        "roots": list(roots),
        "requested_stages": list(stages),
        "include_partials": include_partials,
        "max_classes": max_classes,
        "time_limit_seconds": time_limit_seconds,
        "discovered_class_count": 0,
        "classes": [],
        "summary": {
            "discovered": 0,
            "validated": 0,
            "skipped": 0,
            "failed": 0,
        },
    }
    return report, paths, package_mo


def _refresh_summary(report: dict[str, Any]) -> None:
    validation = report.get("package_validation")
    if not isinstance(validation, dict):
        return
    classes = validation.get("classes", []) or []
    validation["summary"] = {
        "discovered": int(validation.get("discovered_class_count") or len(classes)),
        "validated": sum(1 for item in classes if isinstance(item, Mapping) and item.get("status") == "VALIDATED"),
        "skipped": sum(1 for item in classes if isinstance(item, Mapping) and item.get("status") == "SKIPPED"),
        "failed": sum(1 for item in classes if isinstance(item, Mapping) and item.get("status") == "FAILED"),
    }


def _normalize_class_name(value: Any, *, root: str) -> str | None:
    if value in (None, ""):
        return None
    name = str(value).strip()
    if not name:
        return None
    if name == root or name.startswith(root + ".") or name.startswith("CybSim."):
        return name
    return root + "." + name


def _classify_class(*, controller: Any, report: dict[str, Any], class_name: str, root: str) -> DiscoveredClass:
    facts: dict[str, Any] = {}
    true_restrictions: list[str] = []
    for command, restriction in RESTRICTION_COMMANDS:
        result = controller.send(f"{command}({class_name})", false_is_error=False)
        _record_command(report, result)
        value = None if om_result_has_error(result) else getattr(result, "parsed_value", None)
        facts[restriction] = value
        if value is True:
            true_restrictions.append(restriction)

    partial_result = controller.send(f"isPartial({class_name})", false_is_error=False)
    _record_command(report, partial_result)
    partial: bool | None
    if om_result_has_error(partial_result):
        partial = None
    else:
        raw_partial = getattr(partial_result, "parsed_value", None)
        partial = raw_partial if isinstance(raw_partial, bool) else None
    facts["partial"] = partial

    if len(true_restrictions) > 1:
        restriction = "ambiguous"
    elif true_restrictions:
        restriction = true_restrictions[0]
    else:
        restriction = "unknown"
    return DiscoveredClass(class_name=class_name, restriction=restriction, partial=partial, facts=facts, root=root)


def _skip_entry(class_name: str, *, reason: str, root: str | None = None) -> dict[str, Any]:
    payload = {
        "class": class_name,
        "restriction": None,
        "partial": None,
        "status": "SKIPPED",
        "reason": reason,
        "class_report": None,
    }
    if root is not None:
        payload["root"] = root
    return payload


def default_discovery_runner(
    *,
    package_mo: Path,
    report: dict[str, Any],
    paths: Any,
    package_name: str,
    roots: tuple[str, ...],
    max_classes: int,
    time_limit_seconds: float | None,
    controller_factory: ControllerFactory,
) -> PackageDiscovery:
    controller = None
    deadline = time.monotonic() + time_limit_seconds if time_limit_seconds is not None else None
    try:
        controller = controller_factory(package_mo=package_mo, load_msl=True)

        work_dir = str(paths.work_dir).replace("\\", "/")
        cd_result = controller.send(f'OpenModelica.Scripting.cd("{work_dir}")')
        _record_command(report, cd_result)
        if om_result_has_error(cd_result):
            raise PackageValidationFailure(
                STATUS_TOOL_ERROR,
                CybSimDiagnostic(
                    code="OM_WORKDIR_FAILED",
                    source=TOOL_NAME,
                    message="OpenModelica did not accept the safe working directory.",
                    command=getattr(cd_result, "expression", None),
                ),
            )

        version_result = controller.send("getVersion()")
        _record_command(report, version_result)
        if om_result_has_error(version_result):
            raise PackageValidationFailure(
                STATUS_ENVIRONMENT_ERROR,
                CybSimDiagnostic(
                    code="OPENMODELICA_VERSION_FAILED",
                    source=TOOL_NAME,
                    message="OpenModelica session was created but getVersion() failed.",
                    command=getattr(version_result, "expression", None),
                ),
            )
        report["environment"]["openmodelica_version"] = _result_text(version_result)

        msl_version = controller.send("getVersion(Modelica)", false_is_error=False)
        _record_command(report, msl_version)
        report["environment"]["modelica_standard_library_version"] = _result_text(msl_version)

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
            raise PackageValidationFailure(
                STATUS_SOURCE_ERROR,
                CybSimDiagnostic(
                    code="CYBSIM_LOADFILE_FAILED",
                    source=TOOL_NAME,
                    message="OpenModelica failed to load CybSim/package.mo.",
                    command=getattr(load_result, "expression", None),
                ),
            )

        package_exists = controller.class_exists(package_name)
        _record_command(report, package_exists)
        if not _result_passed(package_exists):
            raise PackageValidationFailure(
                STATUS_SOURCE_ERROR,
                CybSimDiagnostic(
                    code="PACKAGE_NOT_FOUND",
                    source=TOOL_NAME,
                    message=f"Package not found or not loadable: {package_name}",
                    command=getattr(package_exists, "expression", None),
                ),
            )

        discovered_by_root: dict[str, str] = {}
        for root in roots:
            root_exists = controller.class_exists(root)
            _record_command(report, root_exists)
            if not _result_passed(root_exists):
                raise PackageValidationFailure(
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="ROOT_NOT_FOUND",
                        source=TOOL_NAME,
                        message=f"Package root not found or not loadable: {root}",
                        command=getattr(root_exists, "expression", None),
                    ),
                )

            list_result = controller.list_classes(root, recursive=True)
            _record_command(report, list_result)
            if om_result_has_error(list_result):
                raise PackageValidationFailure(
                    STATUS_SKIP_UNAVAILABLE,
                    CybSimDiagnostic(
                        code="CLASS_DISCOVERY_UNAVAILABLE",
                        severity="warning",
                        source=TOOL_NAME,
                        message=f"OpenModelica could not list classes below {root}.",
                        command=getattr(list_result, "expression", None),
                    ),
                )
            raw_classes = getattr(list_result, "parsed_value", None) or ()
            if isinstance(raw_classes, str):
                raw_classes = (raw_classes,)
            for item in raw_classes:
                class_name = _normalize_class_name(item, root=root)
                if class_name is not None:
                    discovered_by_root.setdefault(class_name, root)

        discovered_names = tuple(sorted(discovered_by_root))
        selected_names = discovered_names[:max_classes]
        skipped = tuple(
            _skip_entry(class_name, reason="max_classes_limit", root=discovered_by_root[class_name])
            for class_name in discovered_names[max_classes:]
        )

        classes: list[DiscoveredClass] = []
        for class_name in selected_names:
            if deadline is not None and time.monotonic() >= deadline:
                skipped = (
                    *skipped,
                    *(
                        _skip_entry(name, reason="time_limit_seconds", root=discovered_by_root[name])
                        for name in selected_names[len(classes) :]
                    ),
                )
                break
            classes.append(
                _classify_class(
                    controller=controller,
                    report=report,
                    class_name=class_name,
                    root=discovered_by_root[class_name],
                )
            )

        return PackageDiscovery(
            classes=tuple(classes),
            skipped=skipped,
            discovered_count=len(discovered_names),
        )
    finally:
        if controller is not None:
            close = getattr(controller, "close", None)
            if callable(close):
                close()


def default_class_runner(
    *,
    repo_root: Path,
    cybsim_root: Path,
    class_name: str,
    stages: tuple[str, ...],
    run_id: str,
    now: dt.datetime | None,
) -> tuple[int, dict[str, Any]]:
    return class_tool.run_class_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        class_name=class_name,
        stages=stages,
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


def _selection_skip_reason(
    info: DiscoveredClass,
    *,
    stages: tuple[str, ...],
    include_partials: bool,
) -> str | None:
    if info.restriction == "ambiguous":
        return "ambiguous_restriction"
    if info.partial is True and not include_partials:
        return "partial"
    if VALIDATION_ONLY_MODEL_STAGES.intersection(stages):
        if info.partial is True:
            return "partial_cannot_check_or_instantiate"
        if info.restriction != "model":
            return f"{info.restriction}_not_model"
    return None


def _class_report_summary(report: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "status": report.get("status"),
        "exit_code": report.get("exit_code"),
        "json_report": (report.get("artifacts") or {}).get("json_report"),
        "log": (report.get("artifacts") or {}).get("log"),
        "stage_results": (report.get("class_validation") or {}).get("stage_results", []),
        "diagnostics": list(report.get("diagnostics") or []),
    }


def _validated_entry(
    info: DiscoveredClass,
    *,
    status: str,
    reason: str,
    stages: tuple[str, ...],
    class_report: Mapping[str, Any] | None,
) -> dict[str, Any]:
    payload = info.to_dict()
    payload.update(
        {
            "status": status,
            "reason": reason,
            "stages": list(stages),
            "class_report": None if class_report is None else _class_report_summary(class_report),
        }
    )
    return payload


def _apply_extra_class_limit(
    discovery: PackageDiscovery,
    *,
    max_classes: int,
) -> PackageDiscovery:
    if len(discovery.classes) <= max_classes:
        return discovery
    kept = discovery.classes[:max_classes]
    skipped = tuple(
        _skip_entry(item.class_name, reason="max_classes_limit", root=item.root)
        for item in discovery.classes[max_classes:]
    )
    return PackageDiscovery(
        classes=kept,
        skipped=(*discovery.skipped, *skipped),
        discovered_count=discovery.discovered_count,
    )


def run_package_validation(
    *,
    repo_root: Path,
    cybsim_root: Path,
    package_name: str,
    stages: tuple[str, ...],
    include_partials: bool,
    max_classes: int,
    roots: tuple[str, ...],
    time_limit_seconds: float | None,
    run_id: str | None,
    json_out: str | None,
    import_checker: ImportChecker = check_importable,
    controller_factory: ControllerFactory = create_controller,
    discovery_runner: DiscoveryRunner = default_discovery_runner,
    class_runner: ClassRunner = default_class_runner,
    now: dt.datetime | None = None,
) -> tuple[int, dict[str, Any]]:
    if not package_name or not package_name.strip():
        raise AgentToolError("PACKAGE must be a non-empty Modelica package path.")
    package_name = package_name.strip()

    report, paths, package_mo = _prepare_report(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        package_name=package_name,
        roots=roots,
        stages=stages,
        include_partials=include_partials,
        max_classes=max_classes,
        time_limit_seconds=time_limit_seconds,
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
            CybSimDiagnostic(code="CYBSIM_PACKAGE_MO_MISSING", source=TOOL_NAME, message=str(exc)),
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

    try:
        discovery = discovery_runner(
            package_mo=package_mo,
            report=report,
            paths=paths,
            package_name=package_name,
            roots=roots,
            max_classes=max_classes,
            time_limit_seconds=time_limit_seconds,
            controller_factory=controller_factory,
        )
        discovery = _apply_extra_class_limit(discovery, max_classes=max_classes)
        validation = report["package_validation"]
        validation["discovered_class_count"] = (
            discovery.discovered_count if discovery.discovered_count is not None else len(discovery.classes)
        )
        validation["classes"].extend(discovery.skipped)

        if validation["discovered_class_count"] == 0:
            _set_failure(
                report,
                STATUS_SKIP_UNAVAILABLE,
                CybSimDiagnostic(
                    code="NO_CLASSES_DISCOVERED",
                    severity="warning",
                    source=TOOL_NAME,
                    message=f"No classes were discovered below package roots: {', '.join(roots)}.",
                ),
            )

        for index, info in enumerate(discovery.classes, start=1):
            reason = _selection_skip_reason(info, stages=stages, include_partials=include_partials)
            if reason == "ambiguous_restriction":
                validation["classes"].append(
                    _validated_entry(
                        info,
                        status="FAILED",
                        reason=reason,
                        stages=stages,
                        class_report=None,
                    )
                )
                _set_failure(
                    report,
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="CLASS_RESTRICTION_AMBIGUOUS",
                        source=TOOL_NAME,
                        message=f"Class restriction is ambiguous for {info.class_name}.",
                    ),
                )
                continue
            if reason is not None:
                validation["classes"].append(
                    _validated_entry(
                        info,
                        status="SKIPPED",
                        reason=reason,
                        stages=stages,
                        class_report=None,
                    )
                )
                continue

            class_run_id = f"{paths.run_dir.name}_{index:03d}_{sanitize_label(info.class_name)}"
            class_exit, class_report = class_runner(
                repo_root=repo_root,
                cybsim_root=cybsim_root,
                class_name=info.class_name,
                stages=stages,
                run_id=class_run_id,
                now=now,
            )
            if class_exit == 0 and class_report.get("status") == STATUS_PASS:
                validation["classes"].append(
                    _validated_entry(
                        info,
                        status="VALIDATED",
                        reason="validated",
                        stages=stages,
                        class_report=class_report,
                    )
                )
            else:
                validation["classes"].append(
                    _validated_entry(
                        info,
                        status="FAILED",
                        reason="class_validation_failed",
                        stages=stages,
                        class_report=class_report,
                    )
                )
                _set_failure(
                    report,
                    STATUS_SOURCE_ERROR,
                    CybSimDiagnostic(
                        code="CLASS_VALIDATION_FAILED",
                        source=TOOL_NAME,
                        message=f"C3 class validation failed for {info.class_name}.",
                    ),
                )

    except PackageValidationFailure as exc:
        _set_failure(report, exc.status, exc.diagnostic)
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
            CybSimDiagnostic(code="INVALID_PACKAGE_VALIDATION_REQUEST", source=TOOL_NAME, message=str(exc)),
        )
    except Exception as exc:  # pragma: no cover - real runtime dependent
        _set_failure(
            report,
            STATUS_ENVIRONMENT_ERROR,
            diagnostic_from_exception(
                "OPENMODELICA_PACKAGE_VALIDATION_FAILED",
                "OpenModelica package validation failed.",
                exc,
                source=TOOL_NAME,
            ),
        )

    _finish_report(report, paths, finished_at=finished())
    return int(report["exit_code"]), report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate a bounded CybSim Modelica package subtree through C3 class contracts."
    )
    parser.add_argument("package", metavar="PACKAGE", help="Fully qualified CybSim package path.")
    parser.add_argument(
        "--cybsim-root",
        help="Path to the independent CybSim repository root containing package.mo.",
    )
    parser.add_argument("--run-id", help="Stable run id used below notes/agent-runs/YYYY-MM-DD/.")
    parser.add_argument(
        "--stages",
        default=",".join(class_tool.DEFAULT_STAGES),
        help="Comma/space separated stages: load,exists,restriction,check,instantiate.",
    )
    parser.add_argument(
        "--include-partials",
        action="store_true",
        help="Allow partial classes through selection for load/exists/restriction-only validation.",
    )
    parser.add_argument(
        "--max-classes",
        type=int,
        default=DEFAULT_MAX_CLASSES,
        help="Maximum number of discovered classes to classify and validate.",
    )
    parser.add_argument(
        "--roots",
        help="Comma/space separated package roots under PACKAGE. Defaults to PACKAGE.",
    )
    parser.add_argument(
        "--time-limit-seconds",
        type=float,
        default=DEFAULT_TIME_LIMIT_SECONDS,
        help="Soft time limit for discovery/classification before launching more class validations.",
    )
    parser.add_argument("--json-out", help="Optional safe JSON report path.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        stages = parse_stages(args.stages)
        max_classes = parse_max_classes(args.max_classes)
        time_limit_seconds = parse_time_limit_seconds(args.time_limit_seconds)
        package_name = args.package.strip()
        roots = parse_roots(args.roots, package_name=package_name)
        repo_root = find_repo_root()
        cybsim_root = resolve_cybsim_root(repo_root, explicit=args.cybsim_root)
        exit_code, report = run_package_validation(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            package_name=package_name,
            stages=stages,
            include_partials=args.include_partials,
            max_classes=max_classes,
            roots=roots,
            time_limit_seconds=time_limit_seconds,
            run_id=args.run_id,
            json_out=args.json_out,
            import_checker=check_importable,
            controller_factory=create_controller,
            discovery_runner=default_discovery_runner,
            class_runner=default_class_runner,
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
    summary = report.get("package_validation", {}).get("summary", {})
    if summary:
        print(
            "SUMMARY="
            + ",".join(
                f"{key}={summary.get(key, 0)}"
                for key in ("discovered", "validated", "skipped", "failed")
            )
        )
    if report.get("environment", {}).get("openmodelica_version"):
        print(f"OPENMODELICA_VERSION={report['environment']['openmodelica_version']}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

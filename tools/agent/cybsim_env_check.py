from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import AgentToolError, find_repo_root, import_module_version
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
        write_human_log,
        write_json_report,
    )
else:  # pragma: no cover
    from ._common import AgentToolError, find_repo_root, import_module_version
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
        write_human_log,
        write_json_report,
    )


TOOL_NAME = "cybsim_env_check"
ImportChecker = Callable[[str], tuple[bool, str]]
ControllerFactory = Callable[..., Any]


def check_importable(module_name: str) -> tuple[bool, str]:
    return import_module_version(module_name)


def create_controller(*, package_mo: Path, load_msl: bool = True) -> Any:
    """Create a real OpenModelica controller lazily."""

    from core.models_mo.om_session import OMSessionConfig, OMSessionController

    config = OMSessionConfig(cybsim_package=package_mo, load_msl=load_msl)
    return OMSessionController.create_real(config=config)


def _append_diagnostic(report: dict[str, Any], diagnostic: CybSimDiagnostic) -> None:
    report["diagnostics"].append(diagnostic.to_dict())


def _set_failure(
    report: dict[str, Any],
    status: str,
    diagnostic: CybSimDiagnostic,
) -> str:
    report["status"] = status
    report["exit_code"] = EXIT_CODES[status]
    _append_diagnostic(report, diagnostic)
    return status


def _finish_report(report: dict[str, Any], paths: Any, *, finished_at: str) -> None:
    report["finished_at"] = finished_at
    report["exit_code"] = EXIT_CODES.get(str(report.get("status")), 4)
    write_json_report(report, paths.json_path)
    write_human_log(report, paths.log_path)


def _record_command(report: dict[str, Any], result: Any) -> None:
    report["commands"].append(om_result_to_dict(result))


def _result_text(result: Any) -> str | None:
    value = getattr(result, "parsed_value", None)
    if value in (None, False, ""):
        return None
    return str(value)


def run_env_check(
    *,
    repo_root: Path,
    cybsim_root: Path,
    run_id: str | None,
    log_root: str | None,
    json_out: str | None,
    load_package: bool,
    no_load_msl: bool,
    import_checker: ImportChecker = check_importable,
    controller_factory: ControllerFactory = create_controller,
    now: dt.datetime | None = None,
) -> tuple[int, dict[str, Any]]:
    started = (now or dt.datetime.now()).isoformat(timespec="seconds")
    finished = lambda: dt.datetime.now().isoformat(timespec="seconds")

    try:
        pyx_git = collect_git_identity(repo_root)
        cybsim_git = collect_git_identity(cybsim_root)
        verify_independent_git_roots(pyx_git, cybsim_git)
        paths = allocate_run_paths(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            tool_name=TOOL_NAME,
            run_id=run_id,
            log_root=log_root,
            json_out=json_out,
            now=now,
        )
    except AgentToolError:
        raise

    report = make_base_report(
        tool=TOOL_NAME,
        paths=paths,
        pyx_git=pyx_git,
        cybsim_git=cybsim_git,
        started_at=started,
    )
    package_mo = cybsim_root / "package.mo"
    report["artifacts"]["package_mo"] = str(package_mo)
    report["environment"]["python"] = sys.executable
    report["environment"]["load_package"] = load_package
    report["environment"]["load_msl"] = not no_load_msl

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
    report["environment"]["ompython"] = {
        "ok": ok,
        "detail": import_detail,
    }
    if not ok:
        _set_failure(
            report,
            STATUS_ENVIRONMENT_ERROR,
            CybSimDiagnostic(
                code="OMPYTHON_UNAVAILABLE",
                source=TOOL_NAME,
                message=import_detail,
            ),
        )
        _finish_report(report, paths, finished_at=finished())
        return int(report["exit_code"]), report

    controller = None
    try:
        controller = controller_factory(package_mo=package_mo, load_msl=not no_load_msl)

        om_work_dir = str(paths.work_dir).replace("\\", "/")
        cd_result = controller.send(
            f'OpenModelica.Scripting.cd("{om_work_dir}")'
        )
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

        msl_result = controller.send("getVersion(Modelica)", false_is_error=False)
        _record_command(report, msl_result)
        msl_version = _result_text(msl_result)
        report["environment"]["modelica_standard_library_version"] = msl_version
        if msl_version is None:
            _append_diagnostic(
                report,
                CybSimDiagnostic(
                    code="MSL_VERSION_UNAVAILABLE",
                    severity="warning",
                    source=TOOL_NAME,
                    message="Modelica Standard Library version was unavailable through getVersion(Modelica).",
                    command=getattr(msl_result, "expression", None),
                ),
            )

        if load_package:
            if not no_load_msl:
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
                _finish_report(report, paths, finished_at=finished())
                return int(report["exit_code"]), report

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
    except Exception as exc:  # pragma: no cover - real runtime dependent
        _set_failure(
            report,
            STATUS_ENVIRONMENT_ERROR,
            diagnostic_from_exception(
                "OPENMODELICA_SESSION_FAILED",
                "OpenModelica session preflight failed.",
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
        description="Canonical CybSim OpenModelica environment and package preflight."
    )
    parser.add_argument(
        "--cybsim-root",
        help="Path to the independent CybSim repository root containing package.mo.",
    )
    parser.add_argument("--run-id", help="Stable run id used below notes/agent-runs/YYYY-MM-DD/.")
    parser.add_argument("--log-root", help="Optional safe log root. Defaults to notes/agent-runs.")
    parser.add_argument("--json-out", help="Optional safe JSON report path.")
    parser.add_argument(
        "--load-package",
        action="store_true",
        help="Run loadModel(Modelica) and loadFile(CybSim/package.mo).",
    )
    parser.add_argument(
        "--no-load-msl",
        action="store_true",
        help="Skip loadModel(Modelica) when --load-package is used.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        repo_root = find_repo_root()
        cybsim_root = resolve_cybsim_root(repo_root, explicit=args.cybsim_root)
        exit_code, report = run_env_check(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            run_id=args.run_id,
            log_root=args.log_root,
            json_out=args.json_out,
            load_package=args.load_package,
            no_load_msl=args.no_load_msl,
            import_checker=check_importable,
            controller_factory=create_controller,
        )
    except AgentToolError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_SOURCE_ERROR]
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

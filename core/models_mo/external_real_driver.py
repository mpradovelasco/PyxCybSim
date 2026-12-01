"""Reusable real-runtime helpers for generated external `.experimentspec` scaffolds."""

from __future__ import annotations

import importlib.util
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Literal

from core.config.project_context import (
    ProjectContext,
    ProjectContextError,
    project_base,
    project_context_for_source,
    project_context_for_spec,
    resolve_declared_path,
)
from core.models_mo.config import cybsim_package_for_project
from core.models_mo.external_runner import run_fmu_external
from core.models_mo.om_runtime import (
    OMDirectRuntimeBackend,
    OMSimulationRequest,
    replace_om_request,
    run_om_external,
)
from core.models_mo.om_session import OMSessionConfig, OMSessionController


RealExternalRunStatus = Literal["passed", "skipped", "failed"]


@dataclass(frozen=True)
class RealExternalDriverOptions:
    """Options shared by user-owned real external runtime drivers."""

    output_dir_name: str
    output_dir: Path | None = None
    result_prefix: str | None = None
    build_dataset: bool = True
    build_exports: bool = False
    skip_on_missing_runtime: bool = True
    query_variable_metadata: bool | None = None

    def __post_init__(self) -> None:
        if not self.output_dir_name or not self.output_dir_name.strip():
            raise ValueError("output_dir_name must be non-empty.")
        if self.output_dir is not None:
            object.__setattr__(self, "output_dir", Path(self.output_dir))
        if self.result_prefix is not None and not self.result_prefix.strip():
            raise ValueError("result_prefix must be non-empty when provided.")


@dataclass(frozen=True)
class RealExternalRunReport:
    """Structured pass/skip/fail report for notebooks and tutorial tooling."""

    status: RealExternalRunStatus
    result: Any | None = None
    reason: str | None = None
    evidence: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence", MappingProxyType(dict(self.evidence)))


class RealExternalDriverSkip(RuntimeError):
    """Raised when an optional real runtime cannot run in this environment."""

    def __init__(self, message: str, *, evidence: Mapping[str, Any] | None = None):
        super().__init__(message)
        self.evidence = MappingProxyType(dict(evidence or {}))


def load_colocated_scaffold(driver_file: str | Path, name: str) -> ModuleType:
    """Load a sibling scaffold when isolated Python omits the script directory."""

    if not name.isidentifier():
        raise ImportError(f"Invalid generated scaffold module name: {name!r}")
    path = Path(driver_file).resolve().with_name(f"{name}.py")
    if not path.is_file():
        raise ModuleNotFoundError(f"Generate the experiment scaffold next to the driver: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load the generated experiment scaffold: {path}")
    scaffold = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scaffold)
    return scaffold


def run_real_from_scaffold(
    scaffold: Any,
    *,
    options: RealExternalDriverOptions,
) -> Any:
    """Run a generated external scaffold through its declared real backend.

    Relative paths declared by the specification resolve against the project
    that owns the scaffold's `.experimentspec`, never the PyxCybSim installation.
    """

    spec, lowered = scaffold.prepare()
    context = _scaffold_context(scaffold, spec)
    evidence = _base_evidence(scaffold, lowered, context=context)
    backend = _backend_value(lowered)
    if backend == "fmu":
        return _run_real_fmu_from_scaffold(
            scaffold, lowered, options=options, evidence=evidence, context=context
        )
    if backend != "openmodelica":
        raise ValueError(f"Unsupported external backend for real driver: {backend!r}")
    return _run_real_om_from_scaffold(
        scaffold, lowered, options=options, evidence=evidence, context=context
    )


def _scaffold_context(scaffold: Any, spec: Any) -> ProjectContext | None:
    """Owning project of the scaffold's specification, from its source path."""

    return project_context_for_spec(spec) or project_context_for_source(
        getattr(scaffold, "SPEC_PATH", None)
    )


def _run_real_om_from_scaffold(
    scaffold: Any,
    lowered: Any,
    *,
    options: RealExternalDriverOptions,
    evidence: Mapping[str, Any],
    context: ProjectContext | None = None,
) -> Any:
    if not _module_available("OMPython"):
        _missing_runtime("OMPython is not importable in this environment.", options, evidence)

    has_trajectories = bool(getattr(lowered, "input_trajectories", ()))
    if has_trajectories and lowered.model.package_path is None:
        raise ValueError("Declare the Modelica wrapper using EXTERNAL_MODEL package_path.")
    package_mo = _resolve_declared_package_path(lowered, context=context)
    evidence = {**evidence, "PACKAGE": str(package_mo)}
    if not package_mo.is_file():
        if has_trajectories:
            raise FileNotFoundError(f"Declared Modelica package_path was not found: {package_mo}")
        _missing_runtime(f"CybSim package.mo was not found: {package_mo}", options, evidence)

    try:
        return scaffold.run(
            om_runner=_make_real_om_runner(package_mo=package_mo, options=options, context=context),
            build_dataset=options.build_dataset,
            build_exports=options.build_exports,
        )
    except RealExternalDriverSkip as exc:
        raise RealExternalDriverSkip(str(exc), evidence={**evidence, **exc.evidence}) from exc


def _run_real_fmu_from_scaffold(
    scaffold: Any,
    lowered: Any,
    *,
    options: RealExternalDriverOptions,
    evidence: Mapping[str, Any],
    context: ProjectContext | None = None,
) -> Any:
    if not _module_available("fmpy"):
        _missing_runtime("FMPy is not importable in this environment.", options, evidence)

    fmu_path = _resolve_declared_fmu_path(lowered, context=context)
    evidence = {**evidence, "FMU": str(fmu_path)}
    if not fmu_path.is_file():
        _missing_runtime(f"FMU file not found: {fmu_path}", options, evidence)

    try:
        return scaffold.run(
            fmu_runner=_make_real_fmu_runner(options=options, context=context),
            build_dataset=options.build_dataset,
            build_exports=options.build_exports,
        )
    except RealExternalDriverSkip as exc:
        raise RealExternalDriverSkip(str(exc), evidence={**evidence, **exc.evidence}) from exc


def run_report_from_scaffold(
    scaffold: Any,
    *,
    options: RealExternalDriverOptions,
) -> RealExternalRunReport:
    """Run a scaffold and return a structured pass/skip/fail report."""

    try:
        result = run_real_from_scaffold(scaffold, options=options)
    except RealExternalDriverSkip as exc:
        return RealExternalRunReport(
            status="skipped",
            result=None,
            reason=str(exc),
            evidence=exc.evidence,
        )
    except Exception as exc:
        evidence = _best_effort_evidence(scaffold)
        return RealExternalRunReport(
            status="failed",
            result=None,
            reason=f"{type(exc).__name__}: {exc}",
            evidence=evidence,
        )

    return RealExternalRunReport(
        status="passed",
        result=result,
        evidence=_best_effort_evidence(scaffold, result=result),
    )


def main_from_scaffold(
    scaffold: Any,
    *,
    options: RealExternalDriverOptions,
    argv: Sequence[str] | None = None,
) -> int:
    """CLI entry point for user-owned real-runtime drivers."""

    _ = argv
    report = run_report_from_scaffold(scaffold, options=options)
    if report.status == "passed":
        print_report(report)
        return 0
    if report.status == "skipped":
        print_report(report)
        return 0
    print_report(report)
    return 1


def print_report(report: RealExternalRunReport) -> None:
    """Print stable tutorial markers consumed by validation tooling."""

    marker = report.status.upper()
    print(f"RESULT={marker}")
    for key, value in report.evidence.items():
        if value is not None:
            print(f"{key}={value}")
    if report.status == "skipped" and report.reason:
        print(f"REASON={report.reason}")
    if report.status == "failed" and report.reason:
        print(f"ERROR={report.reason}")


def _make_real_om_runner(
    *,
    package_mo: Path,
    options: RealExternalDriverOptions,
    context: ProjectContext | None = None,
):
    def _real_om_runner(request: OMSimulationRequest) -> Any:
        # The working directory is fixed here, against the owning project, so
        # the request that runs names an absolute directory.
        request = replace_om_request(
            request,
            working_directory=_resolve_working_directory(
                request.working_directory, options=options, context=context
            ),
        )
        return _run_real_om_request(request, package_mo=package_mo, options=options)

    return _real_om_runner


def _make_real_fmu_runner(
    *,
    options: RealExternalDriverOptions,
    context: ProjectContext | None = None,
):
    def _real_fmu_runner(fmu_path: str | Path, **kwargs: Any) -> Any:
        return _run_real_fmu_request(_resolve_fmu_path(fmu_path, context=context), options=options, **kwargs)

    return _real_fmu_runner


def _run_real_om_request(
    request: OMSimulationRequest,
    *,
    package_mo: Path,
    options: RealExternalDriverOptions,
) -> Any:
    if not package_mo.is_file():
        raise RealExternalDriverSkip(f"CybSim package.mo was not found: {package_mo}")

    working_directory = _resolve_working_directory(request.working_directory, options=options)
    working_directory.mkdir(parents=True, exist_ok=True)
    provenance = dict(request.provenance)
    if provenance.get("external_input_trajectory_runtime_binding_prepared"):
        provenance["cybsim_package"] = str(package_mo)
    resolved_request = replace_om_request(
        request,
        cybsim_package=package_mo,
        working_directory=working_directory,
        provenance=provenance,
        result_prefix=request.result_prefix or options.result_prefix or _result_prefix_from_request(request),
        query_variable_metadata=(
            request.query_variable_metadata
            if options.query_variable_metadata is None
            else options.query_variable_metadata
        ),
    )
    config = OMSessionConfig(cybsim_package=package_mo)
    try:
        controller = OMSessionController.create_real(config=config)
    except Exception as exc:
        raise RealExternalDriverSkip(
            f"Could not start a real OpenModelica/OMPython session: {exc}"
        ) from exc

    backend = OMDirectRuntimeBackend(controller=controller, config=config)
    try:
        return run_om_external(resolved_request, backend=backend)
    finally:
        backend.close()


def _run_real_fmu_request(
    fmu_path: str | Path,
    *,
    options: RealExternalDriverOptions,
    **kwargs: Any,
) -> Any:
    _ = options
    resolved_fmu_path = _resolve_fmu_path(fmu_path)
    if not resolved_fmu_path.is_file():
        raise RealExternalDriverSkip(f"FMU file not found: {resolved_fmu_path}")
    return run_fmu_external(resolved_fmu_path, **kwargs)


def _resolve_declared_package_path(lowered: Any, *, context: ProjectContext | None = None) -> Path:
    model = getattr(lowered, "model", None)
    return _resolve_package_path(getattr(model, "package_path", None), context=context)


def _resolve_declared_fmu_path(lowered: Any, *, context: ProjectContext | None = None) -> Path:
    model = getattr(lowered, "model", None)
    fmu_path = getattr(model, "fmu_path", None)
    if fmu_path is None:
        raise RealExternalDriverSkip("FMU path is not declared by the external descriptor.")
    return _resolve_fmu_path(fmu_path, context=context)


def _resolve_package_path(
    package_path: str | Path | None,
    *,
    context: ProjectContext | None = None,
) -> Path:
    return cybsim_package_for_project(package_path, context=context)


def _resolve_fmu_path(fmu_path: str | Path, *, context: ProjectContext | None = None) -> Path:
    return resolve_declared_path(fmu_path, context=context, what="fmu_path")


def _resolve_working_directory(
    working_directory: str | Path | None,
    *,
    options: RealExternalDriverOptions,
    context: ProjectContext | None = None,
) -> Path:
    if working_directory is not None:
        return resolve_declared_path(working_directory, context=context, what="working_directory")
    output_root = (
        Path(options.output_dir).expanduser().resolve()
        if options.output_dir is not None
        else project_base(context, what="real-driver output directory")
        / "experiments"
        / "generated_outputs"
        / "direct_om"
        / options.output_dir_name
    )
    return output_root / "om_work"


def _result_prefix_from_request(request: OMSimulationRequest) -> str:
    label = request.label or request.model_class.rsplit(".", maxsplit=1)[-1]
    return _safe_stem(str(label))


def _safe_stem(value: str) -> str:
    chars = [char if char.isalnum() or char in {"-", "_"} else "_" for char in value]
    stem = "".join(chars).strip("_")
    return stem or "external_real_run"


def _module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def _missing_runtime(
    message: str,
    options: RealExternalDriverOptions,
    evidence: Mapping[str, Any],
) -> None:
    if options.skip_on_missing_runtime:
        raise RealExternalDriverSkip(message, evidence=evidence)
    raise ModuleNotFoundError(message)


def _best_effort_evidence(scaffold: Any, *, result: Any | None = None) -> Mapping[str, Any]:
    try:
        spec, lowered = scaffold.prepare()
    except Exception:
        return {"SPEC": str(getattr(scaffold, "SPEC_PATH", "<unknown>"))}
    return _base_evidence(
        scaffold, lowered, result=result, context=_scaffold_context(scaffold, spec)
    )


def _base_evidence(
    scaffold: Any,
    lowered: Any,
    *,
    result: Any | None = None,
    context: ProjectContext | None = None,
) -> Mapping[str, Any]:
    model = getattr(lowered, "model", None)
    runtime = getattr(lowered, "runtime", None)
    variables = tuple(getattr(lowered, "variables", ()) or ())
    variable = variables[0] if variables else None
    evidence: dict[str, Any] = {
        "SPEC": str(getattr(scaffold, "SPEC_PATH", "<unknown>")),
        "BACKEND": _backend_value(lowered),
        "MODEL_CLASS": getattr(model, "model_class", None),
        "MODEL_KNOWLEDGE_ID": getattr(model, "model_knowledge_id", None),
        "VARIABLE": getattr(variable, "source", None),
        "ALIAS": getattr(variable, "output_name", None),
        "PARAMETER_OVERRIDE": _parameter_override_text(getattr(runtime, "parameter_overrides", {})),
        "PROJECT_ROOT": None if context is None else str(context.root),
    }
    package_path = getattr(model, "package_path", None)
    if package_path is not None:
        evidence["PACKAGE"] = _evidence_path(_resolve_package_path, package_path, context)
    fmu_path = getattr(model, "fmu_path", None)
    if fmu_path is not None:
        evidence["FMU"] = _evidence_path(_resolve_fmu_path, fmu_path, context)
    if result is not None:
        evidence.update(_result_evidence(result, variable=variable))
    return {key: value for key, value in evidence.items() if value is not None}


def _evidence_path(resolve: Any, value: Any, context: ProjectContext | None) -> str:
    try:
        return str(resolve(value, context=context))
    except ProjectContextError:
        return str(value)


def _backend_value(lowered: Any) -> str | None:
    model = getattr(lowered, "model", None)
    backend = getattr(model, "backend", None)
    value = getattr(backend, "value", backend)
    return None if value is None else str(value)


def _parameter_override_text(overrides: Any) -> str | None:
    items = tuple(dict(overrides or {}).items())
    if not items:
        return None
    return ", ".join(f"{key}={value}" for key, value in items)


def _result_evidence(result: Any, *, variable: Any | None) -> Mapping[str, Any]:
    outcome = getattr(result, "outcome", None)
    times = tuple(getattr(outcome, "t", ()) or ())
    values = getattr(outcome, "values", {}) or {}
    source = getattr(variable, "source", None)
    alias = getattr(variable, "output_name", None)
    selected_values = tuple(values.get(alias) or values.get(source) or ())
    provenance = getattr(outcome, "provenance", {}) or {}

    evidence: dict[str, Any] = {"N_TIMES": len(times)}
    backend_name = getattr(outcome, "backend_name", None)
    if backend_name is not None:
        evidence["BACKEND_NAME"] = backend_name
    if selected_values:
        evidence["FIRST_VALUE"] = selected_values[0]
        evidence["LAST_VALUE"] = selected_values[-1]
    if provenance.get("fmu_path"):
        evidence["FMU"] = provenance["fmu_path"]
    if provenance.get("result_file"):
        evidence["RESULT_FILE"] = provenance["result_file"]
    if provenance.get("working_directory"):
        evidence["WORKING_DIRECTORY"] = provenance["working_directory"]
    return evidence


__all__ = [
    "RealExternalDriverOptions",
    "RealExternalDriverSkip",
    "RealExternalRunReport",
    "load_colocated_scaffold",
    "main_from_scaffold",
    "print_report",
    "run_real_from_scaffold",
    "run_report_from_scaffold",
]

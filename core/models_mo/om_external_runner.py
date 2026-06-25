"""External direct OpenModelica case, batch, and safety-preflight helpers."""

from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field, replace
import os
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, Callable, Literal, Mapping, Sequence

from .external_adapter import (
    ExternalDiagnostic,
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from .om_input_trajectories import (
    OMInputTrajectory,
    OMInputTrajectoryFile,
    OMInputTrajectoryTableFormat,
    build_om_input_trajectory_parameter_overrides,
    prepare_om_input_trajectory_files,
)
from .om_runtime import (
    OMDirectRuntimeBackend,
    OMSimulationDiagnostic,
    OMSimulationRequest,
    OMVariableRequest,
    run_om_external,
)
from .om_wrapper_registry import (
    OMWrapperRegistryError,
    OMWrapperSpec,
    default_om_wrapper_registry,
)


OMExternalDiagnosticSeverity = Literal["info", "warning", "error"]
OMExternalCleanupPolicy = Literal["preserve", "runtime_temporary"]
OMExternalParallelMode = Literal["sequential", "process_isolated_prototype", "process_isolated"]
OMExternalRunner = Callable[[OMSimulationRequest], ExternalSimulationOutcome]

_SAFE_BACKEND_OPTIONS = {
    "load_cybsim",
    "query_variable_metadata",
    "require_class_exists",
    "use_modelica_default_units",
}
_BLOCKED_BACKEND_OPTIONS = {
    "combitimetable",
    "external_table",
    "external_tables",
    "input_table",
    "input_tables",
    "input_trajectories",
    "input_trajectory",
    "parallel",
    "timeout",
    "timeout_seconds",
}
_SLUG_SAFE = re.compile(r"[^A-Za-z0-9_.-]+")


class OMExternalRunnerError(RuntimeError):
    """Raised when an external direct OM case or batch cannot be run safely."""


class OMExternalBackendOptionError(OMExternalRunnerError, ValueError):
    """Raised for unsupported direct OM backend options."""


class OMExternalParallelSafetyError(OMExternalRunnerError, ValueError):
    """Raised when a direct OM batch violates parallel-safety contracts."""

    def __init__(
        self,
        message: str,
        diagnostics: Sequence["OMExternalBatchDiagnostic"] = (),
    ):
        super().__init__(message)
        self.diagnostics = tuple(diagnostics)


@dataclass(frozen=True)
class OMExternalBatchDiagnostic:
    """Structured diagnostic emitted by the direct OM external batch layer."""

    message: str
    severity: OMExternalDiagnosticSeverity = "error"
    case_id: str | None = None
    case_index: int | None = None
    source: str | None = None
    exception_type: str | None = None
    exception_message: str | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.severity not in {"info", "warning", "error"}:
            raise ValueError("severity must be 'info', 'warning', or 'error'.")
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class OMExternalCaseSpec:
    """Explicit external direct OpenModelica case contract."""

    case_id: str
    modelica_class: str
    variables: Sequence[OMVariableRequest | str]
    start_time: float = 0.0
    stop_time: float = 1.0
    output_times: Sequence[float] | None = None
    number_of_intervals: int | None = None
    output_interval: float | None = None
    time_unit: str | None = None
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    start_value_overrides: Mapping[str, Any] = field(default_factory=dict)
    backend_options: Mapping[str, Any] = field(default_factory=dict)
    working_directory: str | Path | None = None
    result_file_stem: str | None = None
    cleanup_policy: OMExternalCleanupPolicy = "preserve"
    cybsim_package: str | Path | None = None
    load_cybsim: bool = True
    require_class_exists: bool = True
    query_variable_metadata: bool = False
    use_modelica_default_units: bool = False
    label: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    input_trajectories: Sequence[OMInputTrajectory] = ()
    input_trajectory_files: Sequence[OMInputTrajectoryFile] = ()
    input_trajectory_table_format: OMInputTrajectoryTableFormat = "csv"
    wrapper_spec: OMWrapperSpec | None = None
    wrapper_spec_id: str | None = None

    def __post_init__(self) -> None:
        case_id = str(self.case_id).strip()
        modelica_class = str(self.modelica_class).strip()
        if not case_id:
            raise OMExternalRunnerError("OMExternalCaseSpec.case_id must be non-empty.")
        if not modelica_class:
            raise OMExternalRunnerError("OMExternalCaseSpec.modelica_class must be non-empty.")
        if not self.variables:
            raise OMExternalRunnerError("OMExternalCaseSpec requires at least one variable.")
        if self.cleanup_policy not in {"preserve", "runtime_temporary"}:
            raise OMExternalRunnerError("cleanup_policy must be 'preserve' or 'runtime_temporary'.")
        if self.cleanup_policy == "runtime_temporary" and self.working_directory is not None:
            raise OMExternalRunnerError(
                "cleanup_policy='runtime_temporary' cannot be used with a caller-supplied working_directory."
            )
        grid_count = sum(
            value is not None
            for value in (self.output_times, self.number_of_intervals, self.output_interval)
        )
        if grid_count != 1:
            raise OMExternalRunnerError(
                "Provide exactly one of output_times, number_of_intervals, or output_interval."
            )
        _validate_safe_backend_options(self.backend_options)
        input_trajectories = tuple(self.input_trajectories)
        for trajectory in input_trajectories:
            if not isinstance(trajectory, OMInputTrajectory):
                raise OMExternalRunnerError(
                    "OMExternalCaseSpec.input_trajectories must contain "
                    "OMInputTrajectory objects."
                )
        input_trajectory_files = tuple(self.input_trajectory_files)
        for trajectory_file in input_trajectory_files:
            if not isinstance(trajectory_file, OMInputTrajectoryFile):
                raise OMExternalRunnerError(
                    "OMExternalCaseSpec.input_trajectory_files must contain "
                    "OMInputTrajectoryFile objects."
                )
        if input_trajectories and input_trajectory_files:
            raise OMExternalRunnerError(
                "Pass either input_trajectories or input_trajectory_files, not both."
            )
        if self.input_trajectory_table_format not in {"csv", "modelica_text"}:
            raise OMExternalRunnerError(
                "input_trajectory_table_format must be 'csv' or 'modelica_text'."
            )
        for trajectory_file in input_trajectory_files:
            if trajectory_file.table_format != self.input_trajectory_table_format:
                raise OMExternalRunnerError(
                    "input_trajectory_files must match input_trajectory_table_format: "
                    f"{trajectory_file.table_format!r} != "
                    f"{self.input_trajectory_table_format!r}."
                )
        wrapper_spec = self.wrapper_spec
        if wrapper_spec is not None and not isinstance(wrapper_spec, OMWrapperSpec):
            raise OMExternalRunnerError(
                "OMExternalCaseSpec.wrapper_spec must be an OMWrapperSpec."
            )
        wrapper_spec_id = None
        if self.wrapper_spec_id is not None:
            wrapper_spec_id = str(self.wrapper_spec_id).strip()
            if not wrapper_spec_id:
                raise OMExternalRunnerError("wrapper_spec_id must be non-empty when provided.")
        if wrapper_spec is not None and wrapper_spec_id is not None:
            raise OMExternalRunnerError(
                "Pass either wrapper_spec or wrapper_spec_id, not both."
            )
        object.__setattr__(self, "case_id", case_id)
        object.__setattr__(self, "modelica_class", modelica_class)
        object.__setattr__(self, "variables", tuple(self.variables))
        object.__setattr__(self, "start_time", float(self.start_time))
        object.__setattr__(self, "stop_time", float(self.stop_time))
        if self.output_times is not None:
            object.__setattr__(self, "output_times", tuple(float(t) for t in self.output_times))
        if self.number_of_intervals is not None:
            object.__setattr__(self, "number_of_intervals", int(self.number_of_intervals))
        if self.output_interval is not None:
            object.__setattr__(self, "output_interval", float(self.output_interval))
        working_directory = None if self.working_directory is None else Path(self.working_directory)
        cybsim_package = None if self.cybsim_package is None else Path(self.cybsim_package)
        object.__setattr__(self, "working_directory", working_directory)
        object.__setattr__(self, "cybsim_package", cybsim_package)
        object.__setattr__(self, "parameter_overrides", MappingProxyType(dict(self.parameter_overrides)))
        object.__setattr__(self, "start_value_overrides", MappingProxyType(dict(self.start_value_overrides)))
        object.__setattr__(self, "backend_options", MappingProxyType(dict(self.backend_options)))
        object.__setattr__(self, "input_trajectories", input_trajectories)
        object.__setattr__(self, "input_trajectory_files", input_trajectory_files)
        object.__setattr__(
            self,
            "input_trajectory_table_format",
            self.input_trajectory_table_format,
        )
        object.__setattr__(self, "wrapper_spec", wrapper_spec)
        object.__setattr__(self, "wrapper_spec_id", wrapper_spec_id)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class OMExternalExecutionPolicy:
    """Direct OM batch execution policy.

    Stable execution remains sequential. Real Direct OpenModelica parallelism
    is explicit opt-in through ``parallel_mode="process_isolated"`` and uses
    one worker process, backend, and OM session per concurrent case.
    """

    fail_fast: bool = False
    preserve_order: bool = True
    max_cases: int | None = None
    max_workers: int = 1
    parallel_mode: OMExternalParallelMode = "sequential"

    def __post_init__(self) -> None:
        parallel_mode = str(self.parallel_mode)
        if parallel_mode not in {"sequential", "process_isolated_prototype", "process_isolated"}:
            raise OMExternalRunnerError(
                "parallel_mode must be 'sequential', 'process_isolated_prototype', "
                "or 'process_isolated'."
            )
        max_workers = int(self.max_workers)
        if max_workers < 1:
            raise OMExternalRunnerError("max_workers must be positive.")
        if parallel_mode == "sequential" and max_workers != 1:
            raise OMExternalRunnerError(
                "Stable direct OM execution is sequential: max_workers=1. "
                "Use parallel_mode='process_isolated' for explicit process-isolated "
                "Direct OpenModelica parallel execution."
            )
        if self.max_cases is not None and int(self.max_cases) < 1:
            raise OMExternalRunnerError("max_cases must be positive when provided.")
        object.__setattr__(self, "max_cases", None if self.max_cases is None else int(self.max_cases))
        object.__setattr__(self, "max_workers", max_workers)
        object.__setattr__(self, "parallel_mode", parallel_mode)


@dataclass(frozen=True)
class OMExternalBatchSpec:
    """Explicit sequential batch of direct OM external cases."""

    cases: Sequence[OMExternalCaseSpec]
    batch_id: str | None = None
    label: str | None = None
    working_directory_root: str | Path | None = None
    execution_policy: OMExternalExecutionPolicy = field(default_factory=OMExternalExecutionPolicy)
    shared_backend_options: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        cases = tuple(self.cases)
        if not cases:
            raise OMExternalRunnerError("OMExternalBatchSpec requires at least one case.")
        for case in cases:
            if not isinstance(case, OMExternalCaseSpec):
                raise TypeError("OMExternalBatchSpec.cases must contain OMExternalCaseSpec objects.")
        case_ids = tuple(case.case_id for case in cases)
        duplicates = sorted({case_id for case_id in case_ids if case_ids.count(case_id) > 1})
        if duplicates:
            raise OMExternalRunnerError("Duplicate direct OM case_id value(s): " + ", ".join(duplicates))
        if self.execution_policy.max_cases is not None and len(cases) > self.execution_policy.max_cases:
            raise OMExternalRunnerError(
                f"Direct OM batch has {len(cases)} cases, exceeding max_cases={self.execution_policy.max_cases}."
            )
        _validate_safe_backend_options(self.shared_backend_options)
        working_directory_root = (
            None if self.working_directory_root is None else Path(self.working_directory_root)
        )
        object.__setattr__(self, "cases", cases)
        object.__setattr__(self, "working_directory_root", working_directory_root)
        object.__setattr__(self, "shared_backend_options", MappingProxyType(dict(self.shared_backend_options)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class OMExternalFailedCase:
    """Failed direct OM external case execution."""

    case_index: int
    case_id: str
    case: OMExternalCaseSpec
    exception_type: str
    error_message: str
    diagnostics: tuple[OMExternalBatchDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "case_index", int(self.case_index))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class OMExternalBatchResult:
    """Structured direct OM external batch result with partial results."""

    batch: OMExternalBatchSpec
    outcomes: tuple[ExternalSimulationOutcome, ...] = ()
    failed_cases: tuple[OMExternalFailedCase, ...] = ()
    case_order: tuple[str, ...] = ()
    diagnostics: tuple[OMExternalBatchDiagnostic, ...] = ()
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "outcomes", tuple(self.outcomes))
        object.__setattr__(self, "failed_cases", tuple(self.failed_cases))
        if not self.case_order:
            object.__setattr__(self, "case_order", tuple(case.case_id for case in self.batch.cases))
        else:
            object.__setattr__(self, "case_order", tuple(self.case_order))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    @property
    def ok(self) -> bool:
        """Whether every declared case completed successfully."""
        return self.n_failed == 0 and self.n_success == self.n_cases

    @property
    def n_cases(self) -> int:
        """Number of declared cases."""
        return len(self.batch.cases)

    @property
    def n_success(self) -> int:
        """Number of successful outcomes."""
        return len(self.outcomes)

    @property
    def n_failed(self) -> int:
        """Number of failed cases."""
        return len(self.failed_cases)


def om_external_case_to_request(
    case: OMExternalCaseSpec,
    *,
    case_index: int | None = None,
    batch_id: str | None = None,
    working_directory_root: str | Path | None = None,
    shared_backend_options: Mapping[str, Any] | None = None,
    batch_metadata: Mapping[str, Any] | None = None,
    batch_provenance: Mapping[str, Any] | None = None,
) -> OMSimulationRequest:
    """Map one direct OM external case to an ``OMSimulationRequest``."""

    if not isinstance(case, OMExternalCaseSpec):
        raise TypeError("case must be an OMExternalCaseSpec.")
    options = _merge_backend_options(shared_backend_options, case.backend_options)
    bool_options = _bool_backend_options(options)
    wrapper_spec = _resolve_case_wrapper_spec(case)
    _validate_case_wrapper_binding(case, wrapper_spec)
    working_directory, working_directory_policy = _case_working_directory(
        case,
        case_index=case_index,
        working_directory_root=working_directory_root,
    )
    result_prefix = _case_result_file_stem(case, case_index=case_index)
    input_trajectory_files = tuple(case.input_trajectory_files)
    input_trajectory_parameter_overrides: dict[str, str] = {}
    if case.input_trajectories:
        if working_directory is None:
            raise OMExternalRunnerError(
                "Direct OM input trajectories require a caller-supplied "
                "working_directory or batch working_directory_root so table "
                "files have deterministic per-case ownership."
            )
        input_trajectory_files = prepare_om_input_trajectory_files(
            case.input_trajectories,
            directory=working_directory,
            case_id=case.case_id,
            case_index=case_index,
            file_stem=result_prefix,
            start_time=case.start_time,
            stop_time=case.stop_time,
            ownership="runtime_owned",
            table_format=case.input_trajectory_table_format,
        )
        if case.input_trajectory_table_format == "modelica_text":
            input_trajectory_parameter_overrides = (
                build_om_input_trajectory_parameter_overrides(input_trajectory_files)
            )
    elif input_trajectory_files and case.input_trajectory_table_format == "modelica_text":
        input_trajectory_parameter_overrides = (
            build_om_input_trajectory_parameter_overrides(input_trajectory_files)
        )
    parameter_overrides = _merge_case_and_input_parameter_overrides(
        case.parameter_overrides,
        input_trajectory_parameter_overrides,
    )
    input_trajectory_metadata = [
        trajectory_file.to_metadata() for trajectory_file in input_trajectory_files
    ]
    wrapper_metadata = (
        None if wrapper_spec is None else _wrapper_binding_metadata(wrapper_spec)
    )
    metadata = {
        **dict(batch_metadata or {}),
        **dict(case.metadata),
        "ID": case.case_id,
        "case_id": case.case_id,
    }
    if wrapper_metadata is not None:
        metadata["modelica_wrapper"] = wrapper_metadata
    if input_trajectory_metadata:
        metadata["input_trajectories"] = input_trajectory_metadata
    if input_trajectory_parameter_overrides:
        metadata["input_trajectory_parameter_overrides"] = dict(
            input_trajectory_parameter_overrides
        )
    provenance = {
        **dict(batch_provenance or {}),
        **dict(case.provenance),
        "case_id": case.case_id,
        "batch_id": batch_id,
        "om_external_runner_phase": "30A",
        "execution_scope": "direct_om_sequential_case",
        "working_directory_policy": working_directory_policy,
        "result_file_stem": result_prefix,
        "safe_backend_options": dict(options),
        "parameter_overrides": dict(parameter_overrides),
        "case_parameter_overrides": dict(case.parameter_overrides),
        "start_value_overrides": dict(case.start_value_overrides),
    }
    if wrapper_metadata is not None:
        provenance["modelica_wrapper"] = wrapper_metadata
    if input_trajectory_metadata:
        provenance["input_trajectory_files"] = input_trajectory_metadata
        provenance["input_trajectory_parameter_overrides"] = dict(
            input_trajectory_parameter_overrides
        )
        provenance["input_trajectory_policy"] = _input_trajectory_policy(
            case.input_trajectory_table_format,
            runtime_parameter_overrides=bool(input_trajectory_parameter_overrides),
            wrapper_spec=wrapper_spec,
        )
    return OMSimulationRequest(
        model_class=_request_modelica_class(case, wrapper_spec),
        variables=case.variables,
        start_time=case.start_time,
        stop_time=case.stop_time,
        output_times=case.output_times,
        number_of_intervals=case.number_of_intervals,
        output_interval=case.output_interval,
        time_unit=case.time_unit,
        use_modelica_default_units=bool_options.get(
            "use_modelica_default_units",
            case.use_modelica_default_units,
        ),
        parameter_overrides=parameter_overrides,
        start_value_overrides=case.start_value_overrides,
        simulation_options={},
        working_directory=working_directory,
        result_prefix=result_prefix,
        cybsim_package=case.cybsim_package,
        load_cybsim=bool_options.get("load_cybsim", case.load_cybsim),
        require_class_exists=bool_options.get("require_class_exists", case.require_class_exists),
        query_variable_metadata=bool_options.get(
            "query_variable_metadata",
            case.query_variable_metadata,
        ),
        metadata=metadata,
        provenance=provenance,
        label=case.label or case.case_id,
    )


def run_om_external_case_spec(
    case: OMExternalCaseSpec,
    *,
    runner: OMExternalRunner | None = None,
    backend: OMDirectRuntimeBackend | None = None,
    case_index: int | None = None,
    batch_id: str | None = None,
    working_directory_root: str | Path | None = None,
    shared_backend_options: Mapping[str, Any] | None = None,
    batch_metadata: Mapping[str, Any] | None = None,
    batch_provenance: Mapping[str, Any] | None = None,
) -> ExternalSimulationOutcome:
    """Run one direct OM external case through an injected or default runner."""

    request = om_external_case_to_request(
        case,
        case_index=case_index,
        batch_id=batch_id,
        working_directory_root=working_directory_root,
        shared_backend_options=shared_backend_options,
        batch_metadata=batch_metadata,
        batch_provenance=batch_provenance,
    )
    run = runner or (lambda req: run_om_external(req, backend=backend))
    outcome = run(request)
    return replace(
        outcome,
        provenance={
            **dict(outcome.provenance),
            "case_id": case.case_id,
            "batch_id": batch_id,
            "om_external_runner_phase": "30A",
            "request_provenance": dict(request.provenance),
        },
    )


def run_om_external_batch(
    batch: OMExternalBatchSpec | Iterable[OMExternalCaseSpec],
    *,
    runner: OMExternalRunner | None = None,
    process_runner: OMExternalRunner | None = None,
    backend: OMDirectRuntimeBackend | None = None,
    batch_id: str | None = None,
    label: str | None = None,
    working_directory_root: str | Path | None = None,
    execution_policy: OMExternalExecutionPolicy | None = None,
    shared_backend_options: Mapping[str, Any] | None = None,
    metadata: Mapping[str, Any] | None = None,
    provenance: Mapping[str, Any] | None = None,
) -> OMExternalBatchResult:
    """Run direct OM cases with failure isolation."""

    batch_spec = _coerce_batch_spec(
        batch,
        batch_id=batch_id,
        label=label,
        working_directory_root=working_directory_root,
        execution_policy=execution_policy,
        shared_backend_options=shared_backend_options,
        metadata=metadata,
        provenance=provenance,
    )
    if batch_spec.execution_policy.parallel_mode == "process_isolated":
        return _run_om_external_batch_process_isolated(
            batch_spec,
            runner=runner,
            process_runner=process_runner,
            backend=backend,
        )
    _reject_unimplemented_parallel_execution(
        batch_spec,
        runner=runner,
        backend=backend,
    )
    if process_runner is not None:
        raise OMExternalRunnerError(
            "process_runner is only valid with parallel_mode='process_isolated'."
        )
    outcomes: list[ExternalSimulationOutcome] = []
    failed_cases: list[OMExternalFailedCase] = []
    diagnostics: list[OMExternalBatchDiagnostic] = []

    for index, case in enumerate(batch_spec.cases):
        try:
            outcome = run_om_external_case_spec(
                case,
                runner=runner,
                backend=backend,
                case_index=index,
                batch_id=batch_spec.batch_id,
                working_directory_root=batch_spec.working_directory_root,
                shared_backend_options=batch_spec.shared_backend_options,
                batch_metadata=batch_spec.metadata,
                batch_provenance=batch_spec.provenance,
            )
            outcomes.append(outcome)
            diagnostics.extend(_diagnostics_from_external_outcome(outcome, case_index=index, case_id=case.case_id))
        except Exception as exc:
            failure = _failed_case_from_exception(index, case, batch_spec, exc)
            failed_cases.append(failure)
            diagnostics.extend(failure.diagnostics)
            if batch_spec.execution_policy.fail_fast:
                break

    return OMExternalBatchResult(
        batch=batch_spec,
        outcomes=tuple(outcomes),
        failed_cases=tuple(failed_cases),
        case_order=tuple(case.case_id for case in batch_spec.cases),
        diagnostics=tuple(diagnostics),
        provenance={
            **dict(batch_spec.provenance),
            "batch_id": batch_spec.batch_id,
            "batch_label": batch_spec.label,
            "execution_scope": "direct_om_sequential_batch",
            "max_workers": batch_spec.execution_policy.max_workers,
            "parallel_mode": batch_spec.execution_policy.parallel_mode,
            "parallel_safety_phase": "External Layer vNext Phase 11O",
            "process_isolated_parallel_execution": False,
            "real_parallel_openmodelica_execution": False,
            "thread_parallel_execution": False,
            "shared_om_session_parallel_execution": False,
            "fail_fast": batch_spec.execution_policy.fail_fast,
        },
    )


def _run_om_external_batch_process_isolated(
    batch: OMExternalBatchSpec,
    *,
    runner: OMExternalRunner | None,
    process_runner: OMExternalRunner | None,
    backend: OMDirectRuntimeBackend | None,
) -> OMExternalBatchResult:
    _validate_process_isolated_dispatch(
        batch,
        runner=runner,
        process_runner=process_runner,
        backend=backend,
    )

    outcomes_by_index: dict[int, ExternalSimulationOutcome] = {}
    failed_by_index: dict[int, OMExternalFailedCase] = {}
    diagnostics_by_index: dict[int, list[OMExternalBatchDiagnostic]] = {}
    worker_payloads: list[dict[str, Any]] = []

    for index, case in enumerate(batch.cases):
        try:
            request = om_external_case_to_request(
                case,
                case_index=index,
                batch_id=batch.batch_id,
                working_directory_root=batch.working_directory_root,
                shared_backend_options=batch.shared_backend_options,
                batch_metadata=batch.metadata,
                batch_provenance=batch.provenance,
            )
            worker_payloads.append(
                {
                    "case_index": index,
                    "case_id": case.case_id,
                    "request": _request_to_worker_payload(request),
                }
            )
        except Exception as exc:
            failure = _failed_case_from_exception(index, case, batch, exc)
            failed_by_index[index] = failure
            diagnostics_by_index[index] = list(failure.diagnostics)
            if batch.execution_policy.fail_fast:
                break

    if not (batch.execution_policy.fail_fast and failed_by_index):
        max_workers = min(batch.execution_policy.max_workers, len(worker_payloads))
        if max_workers > 0:
            with ProcessPoolExecutor(max_workers=max_workers) as executor:
                futures = {
                    executor.submit(
                        _run_process_isolated_payload,
                        payload,
                        process_runner,
                    ): payload
                    for payload in worker_payloads
                }
                for future in as_completed(futures):
                    payload = futures[future]
                    index = int(payload["case_index"])
                    case = batch.cases[index]
                    try:
                        worker_result = future.result()
                    except Exception as exc:
                        failure = _failed_case_from_exception(index, case, batch, exc)
                    else:
                        if worker_result.get("ok"):
                            outcome = _outcome_from_worker_payload(worker_result["outcome"])
                            outcome = _stamp_process_isolated_outcome(
                                outcome,
                                case=case,
                                batch=batch,
                                worker_result=worker_result,
                                process_runner=process_runner,
                            )
                            outcomes_by_index[index] = outcome
                            diagnostics_by_index[index] = list(
                                _diagnostics_from_external_outcome(
                                    outcome,
                                    case_index=index,
                                    case_id=case.case_id,
                                )
                            )
                            continue
                        failure = _failed_case_from_worker_result(
                            index,
                            case,
                            batch,
                            worker_result,
                        )
                    failed_by_index[index] = failure
                    diagnostics_by_index[index] = list(failure.diagnostics)
                    if batch.execution_policy.fail_fast:
                        for pending in futures:
                            if not pending.done():
                                pending.cancel()
                        break

    outcomes = tuple(outcomes_by_index[index] for index in sorted(outcomes_by_index))
    failed_cases = tuple(failed_by_index[index] for index in sorted(failed_by_index))
    diagnostics = tuple(
        diagnostic
        for index in range(len(batch.cases))
        for diagnostic in diagnostics_by_index.get(index, ())
    )
    return OMExternalBatchResult(
        batch=batch,
        outcomes=outcomes,
        failed_cases=failed_cases,
        case_order=tuple(case.case_id for case in batch.cases),
        diagnostics=diagnostics,
        provenance={
            **dict(batch.provenance),
            "batch_id": batch.batch_id,
            "batch_label": batch.label,
            "execution_scope": "direct_om_process_isolated_batch",
            "max_workers": batch.execution_policy.max_workers,
            "effective_max_workers": min(batch.execution_policy.max_workers, len(worker_payloads))
            if worker_payloads
            else 0,
            "parallel_mode": batch.execution_policy.parallel_mode,
            "parallel_safety_phase": "External Layer vNext Phase 11O",
            "process_isolated_parallel_execution": True,
            "process_worker_mode": "custom_runner"
            if process_runner is not None
            else "openmodelica_direct",
            "real_parallel_openmodelica_execution": process_runner is None,
            "thread_parallel_execution": False,
            "shared_om_session_parallel_execution": False,
            "fail_fast": batch.execution_policy.fail_fast,
            "preserve_order": batch.execution_policy.preserve_order,
        },
    )


def validate_om_external_parallel_safety(
    batch: OMExternalBatchSpec,
) -> tuple[OMExternalBatchDiagnostic, ...]:
    """Inspect a batch for Phase 4 process-isolated artifact collisions.

    This is a fake-first preflight helper. It does not run OpenModelica, create
    workers, or write files.
    """

    if not isinstance(batch, OMExternalBatchSpec):
        raise TypeError("batch must be an OMExternalBatchSpec.")
    diagnostics: list[OMExternalBatchDiagnostic] = []
    if batch.execution_policy.parallel_mode == "sequential":
        return ()

    seen_directories: dict[str, tuple[int, str, Path]] = {}
    seen_results: dict[tuple[str, str], tuple[int, str, Path]] = {}
    for index, case in enumerate(batch.cases):
        working_directory, working_directory_policy = _case_working_directory(
            case,
            case_index=index,
            working_directory_root=batch.working_directory_root,
        )
        result_prefix = _case_result_file_stem(case, case_index=index)
        base_provenance = {
            "batch_id": batch.batch_id,
            "parallel_mode": batch.execution_policy.parallel_mode,
            "max_workers": batch.execution_policy.max_workers,
            "worker_mode": batch.execution_policy.parallel_mode,
            "working_directory": None
            if working_directory is None
            else str(working_directory),
            "working_directory_policy": working_directory_policy,
            "result_file_stem": result_prefix,
            "input_trajectory_count": len(case.input_trajectories)
            + len(case.input_trajectory_files),
        }
        if case.input_trajectories and working_directory is None:
            diagnostics.append(
                OMExternalBatchDiagnostic(
                    message=(
                        "Process-isolated Direct OM input trajectory cases require "
                        "a deterministic working_directory or batch "
                        "working_directory_root before dispatch."
                    ),
                    severity="error",
                    case_id=case.case_id,
                    case_index=index,
                    source="direct_om_parallel_safety",
                    provenance=base_provenance,
                )
            )
            continue
        if working_directory is None:
            continue

        directory_key = _path_identity(working_directory)
        previous_directory = seen_directories.get(directory_key)
        if previous_directory is not None:
            prev_index, prev_case_id, prev_directory = previous_directory
            diagnostics.append(
                OMExternalBatchDiagnostic(
                    message=(
                        "Duplicate resolved Direct OM working directory for "
                        "cases that could execute concurrently: "
                        f"{prev_case_id!r} and {case.case_id!r} -> "
                        f"{prev_directory}."
                    ),
                    severity="error",
                    case_id=case.case_id,
                    case_index=index,
                    source="direct_om_parallel_safety",
                    provenance={
                        **base_provenance,
                        "previous_case_id": prev_case_id,
                        "previous_case_index": prev_index,
                        "previous_working_directory": str(prev_directory),
                    },
                )
            )
        else:
            seen_directories[directory_key] = (index, case.case_id, working_directory)

        result_key = (directory_key, result_prefix.casefold())
        previous_result = seen_results.get(result_key)
        if previous_result is not None:
            prev_index, prev_case_id, prev_directory = previous_result
            diagnostics.append(
                OMExternalBatchDiagnostic(
                    message=(
                        "Duplicate Direct OM result prefix inside one resolved "
                        "working directory for cases that could execute "
                        f"concurrently: {result_prefix!r}."
                    ),
                    severity="error",
                    case_id=case.case_id,
                    case_index=index,
                    source="direct_om_parallel_safety",
                    provenance={
                        **base_provenance,
                        "previous_case_id": prev_case_id,
                        "previous_case_index": prev_index,
                        "previous_working_directory": str(prev_directory),
                    },
                )
            )
        else:
            seen_results[result_key] = (index, case.case_id, working_directory)

    return tuple(diagnostics)


def _reject_unimplemented_parallel_execution(
    batch: OMExternalBatchSpec,
    *,
    runner: OMExternalRunner | None,
    backend: OMDirectRuntimeBackend | None,
) -> None:
    policy = batch.execution_policy
    if policy.parallel_mode == "sequential":
        return
    diagnostics = list(validate_om_external_parallel_safety(batch))
    if backend is not None:
        diagnostics.append(
            OMExternalBatchDiagnostic(
                message=(
                    "Process-isolated Direct OM prototype mode cannot accept a "
                    "shared OMDirectRuntimeBackend/session object."
                ),
                severity="error",
                source="direct_om_parallel_safety",
                provenance={
                    "batch_id": batch.batch_id,
                    "parallel_mode": policy.parallel_mode,
                    "max_workers": policy.max_workers,
                    "shared_backend_rejected": True,
                },
            )
        )
    diagnostics.append(
        OMExternalBatchDiagnostic(
            message=(
                "Process-isolated Direct OM execution is not implemented in "
                "Phase 4; this mode validates request/artifact isolation only."
            ),
            severity="error",
            source="direct_om_parallel_safety",
            provenance={
                "batch_id": batch.batch_id,
                "parallel_mode": policy.parallel_mode,
                "max_workers": policy.max_workers,
                "fake_runner_injected": runner is not None,
                "real_parallel_openmodelica_execution": False,
                "thread_parallel_execution": False,
                "shared_om_session_parallel_execution": False,
            },
        )
    )
    raise OMExternalParallelSafetyError(
        "Process-isolated Direct OM execution is not implemented in Phase 4.",
        diagnostics=tuple(diagnostics),
    )


def _validate_process_isolated_dispatch(
    batch: OMExternalBatchSpec,
    *,
    runner: OMExternalRunner | None,
    process_runner: OMExternalRunner | None,
    backend: OMDirectRuntimeBackend | None,
) -> None:
    policy = batch.execution_policy
    diagnostics = list(validate_om_external_parallel_safety(batch))
    if runner is not None:
        diagnostics.append(
            OMExternalBatchDiagnostic(
                message=(
                    "process_isolated Direct OM batches cannot use runner= because "
                    "that hook belongs to the in-process sequential path. Use "
                    "process_runner= for picklable process-worker tests, or omit "
                    "it for real Direct OpenModelica workers."
                ),
                severity="error",
                source="direct_om_parallel_safety",
                provenance={
                    "batch_id": batch.batch_id,
                    "parallel_mode": policy.parallel_mode,
                    "max_workers": policy.max_workers,
                    "in_process_runner_rejected": True,
                    "thread_parallel_execution": False,
                    "shared_om_session_parallel_execution": False,
                },
            )
        )
    if backend is not None:
        diagnostics.append(
            OMExternalBatchDiagnostic(
                message=(
                    "process_isolated Direct OM batches cannot accept a shared "
                    "OMDirectRuntimeBackend/session object; each worker process "
                    "creates and owns its own backend and OM session."
                ),
                severity="error",
                source="direct_om_parallel_safety",
                provenance={
                    "batch_id": batch.batch_id,
                    "parallel_mode": policy.parallel_mode,
                    "max_workers": policy.max_workers,
                    "shared_backend_rejected": True,
                    "thread_parallel_execution": False,
                    "shared_om_session_parallel_execution": False,
                },
            )
        )
    if not policy.preserve_order:
        diagnostics.append(
            OMExternalBatchDiagnostic(
                message=(
                    "process_isolated Direct OM batches preserve declared case "
                    "order for deterministic downstream consumption; "
                    "preserve_order=False is not supported."
                ),
                severity="error",
                source="direct_om_parallel_safety",
                provenance={
                    "batch_id": batch.batch_id,
                    "parallel_mode": policy.parallel_mode,
                    "max_workers": policy.max_workers,
                    "preserve_order": policy.preserve_order,
                },
            )
        )
    if diagnostics:
        raise OMExternalParallelSafetyError(
            "Process-isolated Direct OM batch dispatch failed safety preflight.",
            diagnostics=tuple(diagnostics),
        )


def _run_process_isolated_payload(
    payload: Mapping[str, Any],
    process_runner: OMExternalRunner | None,
) -> dict[str, Any]:
    request = _request_from_worker_payload(payload["request"])
    try:
        if process_runner is None:
            backend = OMDirectRuntimeBackend()
            try:
                outcome = run_om_external(request, backend=backend)
            finally:
                backend.close()
        else:
            outcome = process_runner(request)
        return {
            "ok": True,
            "case_index": int(payload["case_index"]),
            "case_id": str(payload["case_id"]),
            "worker_pid": os.getpid(),
            "request_provenance": _plain_mapping(request.provenance),
            "outcome": _outcome_to_worker_payload(outcome),
        }
    except Exception as exc:  # pragma: no cover - exercised through parent result handling
        return {
            "ok": False,
            "case_index": int(payload["case_index"]),
            "case_id": str(payload["case_id"]),
            "worker_pid": os.getpid(),
            "request_provenance": _plain_mapping(request.provenance),
            "exception_type": type(exc).__name__,
            "error_message": str(exc),
            "diagnostics": [
                _diagnostic_to_worker_payload(item, exception=exc)
                for item in tuple(getattr(exc, "diagnostics", ()) or ())
            ],
        }


def _stamp_process_isolated_outcome(
    outcome: ExternalSimulationOutcome,
    *,
    case: OMExternalCaseSpec,
    batch: OMExternalBatchSpec,
    worker_result: Mapping[str, Any],
    process_runner: OMExternalRunner | None,
) -> ExternalSimulationOutcome:
    return replace(
        outcome,
        provenance={
            **dict(outcome.provenance),
            "case_id": case.case_id,
            "batch_id": batch.batch_id,
            "om_external_runner_phase": "30A",
            "process_isolated_parallel_execution": True,
            "process_worker_mode": "custom_runner"
            if process_runner is not None
            else "openmodelica_direct",
            "real_parallel_openmodelica_execution": process_runner is None,
            "thread_parallel_execution": False,
            "shared_om_session_parallel_execution": False,
            "worker_pid": worker_result.get("worker_pid"),
            "request_provenance": dict(worker_result.get("request_provenance", {}) or {}),
        },
    )


def _failed_case_from_worker_result(
    case_index: int,
    case: OMExternalCaseSpec,
    batch: OMExternalBatchSpec,
    worker_result: Mapping[str, Any],
) -> OMExternalFailedCase:
    exception_type = str(worker_result.get("exception_type") or "ProcessIsolatedWorkerError")
    error_message = str(worker_result.get("error_message") or "Process-isolated worker failed.")
    diagnostics = tuple(
        _batch_diagnostic_from_worker_payload(item, case_index=case_index, case_id=case.case_id)
        for item in worker_result.get("diagnostics", ()) or ()
    )
    if not diagnostics:
        diagnostics = (
            OMExternalBatchDiagnostic(
                message=error_message,
                severity="error",
                case_id=case.case_id,
                case_index=case_index,
                source="direct_om_process_worker",
                exception_type=exception_type,
                exception_message=error_message,
                provenance={
                    "batch_id": batch.batch_id,
                    "worker_pid": worker_result.get("worker_pid"),
                    "process_isolated_parallel_execution": True,
                },
            ),
        )
    return OMExternalFailedCase(
        case_index=case_index,
        case_id=case.case_id,
        case=case,
        exception_type=exception_type,
        error_message=error_message,
        diagnostics=diagnostics,
        metadata=dict(batch.metadata),
        provenance={
            **dict(batch.provenance),
            "batch_id": batch.batch_id,
            "case_id": case.case_id,
            "worker_pid": worker_result.get("worker_pid"),
            "process_isolated_parallel_execution": True,
            "request_provenance": dict(worker_result.get("request_provenance", {}) or {}),
        },
    )


def _variable_request_to_worker_payload(variable: OMVariableRequest) -> dict[str, Any]:
    return {
        "name": variable.name,
        "alias": variable.alias,
        "unit": variable.unit,
        "unit_source": variable.unit_source,
        "required": variable.required,
        "description": variable.description,
        "role": variable.role,
        "metadata": _plain_mapping(variable.metadata),
        "provenance": _plain_mapping(variable.provenance),
    }


def _variable_request_from_worker_payload(payload: Mapping[str, Any]) -> OMVariableRequest:
    return OMVariableRequest(
        name=str(payload["name"]),
        alias=payload.get("alias"),
        unit=payload.get("unit"),
        unit_source=payload.get("unit_source"),
        required=bool(payload.get("required", True)),
        description=payload.get("description"),
        role=payload.get("role", "unknown"),
        metadata=dict(payload.get("metadata", {}) or {}),
        provenance=dict(payload.get("provenance", {}) or {}),
    )


def _request_to_worker_payload(request: OMSimulationRequest) -> dict[str, Any]:
    return {
        "model_class": request.model_class,
        "variables": [_variable_request_to_worker_payload(variable) for variable in request.variables],
        "start_time": request.start_time,
        "stop_time": request.stop_time,
        "output_times": tuple(request.output_times or ()),
        "time_unit": request.time_unit,
        "use_modelica_default_units": request.use_modelica_default_units,
        "parameter_overrides": _plain_mapping(request.parameter_overrides),
        "start_value_overrides": _plain_mapping(request.start_value_overrides),
        "simulation_options": _plain_mapping(request.simulation_options),
        "working_directory": None
        if request.working_directory is None
        else str(request.working_directory),
        "result_prefix": request.result_prefix,
        "cybsim_package": None if request.cybsim_package is None else str(request.cybsim_package),
        "load_cybsim": request.load_cybsim,
        "require_class_exists": request.require_class_exists,
        "query_variable_metadata": request.query_variable_metadata,
        "metadata": _plain_mapping(request.metadata),
        "provenance": _plain_mapping(request.provenance),
        "label": request.label,
    }


def _request_from_worker_payload(payload: Mapping[str, Any]) -> OMSimulationRequest:
    return OMSimulationRequest(
        model_class=str(payload["model_class"]),
        variables=tuple(
            _variable_request_from_worker_payload(item)
            for item in payload.get("variables", ()) or ()
        ),
        start_time=float(payload["start_time"]),
        stop_time=float(payload["stop_time"]),
        output_times=tuple(float(t) for t in payload.get("output_times", ()) or ()),
        number_of_intervals=None,
        output_interval=None,
        time_unit=payload.get("time_unit"),
        use_modelica_default_units=bool(payload.get("use_modelica_default_units", False)),
        parameter_overrides=dict(payload.get("parameter_overrides", {}) or {}),
        start_value_overrides=dict(payload.get("start_value_overrides", {}) or {}),
        simulation_options=dict(payload.get("simulation_options", {}) or {}),
        working_directory=payload.get("working_directory"),
        result_prefix=payload.get("result_prefix"),
        cybsim_package=payload.get("cybsim_package"),
        load_cybsim=bool(payload.get("load_cybsim", True)),
        require_class_exists=bool(payload.get("require_class_exists", True)),
        query_variable_metadata=bool(payload.get("query_variable_metadata", False)),
        metadata=dict(payload.get("metadata", {}) or {}),
        provenance=dict(payload.get("provenance", {}) or {}),
        label=payload.get("label"),
    )


def _external_variable_to_worker_payload(variable: ExternalVariableRef) -> dict[str, Any]:
    return {
        "external_name": variable.external_name,
        "name": variable.name,
        "role": variable.role,
        "unit": variable.unit,
        "description": variable.description,
        "value_reference": variable.value_reference,
        "provenance": _plain_mapping(variable.provenance),
        "required": variable.required,
    }


def _external_variable_from_worker_payload(payload: Mapping[str, Any]) -> ExternalVariableRef:
    return ExternalVariableRef(
        external_name=str(payload["external_name"]),
        name=payload.get("name"),
        role=payload.get("role", "unknown"),
        unit=payload.get("unit"),
        description=payload.get("description"),
        value_reference=payload.get("value_reference"),
        provenance=dict(payload.get("provenance", {}) or {}),
        required=bool(payload.get("required", True)),
    )


def _external_model_to_worker_payload(model: ExternalModelRef) -> dict[str, Any]:
    return {
        "name": model.name,
        "backend_family": model.backend_family,
        "artifact_path": None if model.artifact_path is None else str(model.artifact_path),
        "source_model_name": model.source_model_name,
        "provenance": _plain_mapping(model.provenance),
    }


def _external_model_from_worker_payload(payload: Mapping[str, Any]) -> ExternalModelRef:
    return ExternalModelRef(
        name=str(payload["name"]),
        backend_family=payload.get("backend_family", "external"),
        artifact_path=payload.get("artifact_path"),
        source_model_name=payload.get("source_model_name"),
        provenance=dict(payload.get("provenance", {}) or {}),
    )


def _diagnostic_to_worker_payload(
    diagnostic: Any,
    *,
    exception: Exception | None = None,
) -> dict[str, Any]:
    severity = getattr(diagnostic, "severity", "error")
    if severity not in {"info", "warning", "error"}:
        severity = "error"
    return {
        "message": str(getattr(diagnostic, "message", diagnostic)),
        "severity": severity,
        "source": getattr(diagnostic, "source", None)
        or ("direct_om_process_worker" if exception else None),
        "exception_type": getattr(diagnostic, "exception_type", None)
        or (type(exception).__name__ if exception else None),
        "exception_message": getattr(diagnostic, "exception_message", None)
        or (str(exception) if exception else None),
        "provenance": _plain_mapping(getattr(diagnostic, "provenance", {}) or {}),
    }


def _external_diagnostic_from_worker_payload(payload: Mapping[str, Any]) -> ExternalDiagnostic:
    return ExternalDiagnostic(
        message=str(payload.get("message", "")),
        severity=payload.get("severity", "error"),
        source=payload.get("source"),
        exception_type=payload.get("exception_type"),
        exception_message=payload.get("exception_message"),
    )


def _batch_diagnostic_from_worker_payload(
    payload: Mapping[str, Any],
    *,
    case_index: int,
    case_id: str,
) -> OMExternalBatchDiagnostic:
    return OMExternalBatchDiagnostic(
        message=str(payload.get("message", "")),
        severity=payload.get("severity", "error"),
        case_id=case_id,
        case_index=case_index,
        source=payload.get("source") or "direct_om_process_worker",
        exception_type=payload.get("exception_type"),
        exception_message=payload.get("exception_message"),
        provenance=dict(payload.get("provenance", {}) or {}),
    )


def _outcome_to_worker_payload(outcome: ExternalSimulationOutcome) -> dict[str, Any]:
    return {
        "t": tuple(outcome.t),
        "values": {name: tuple(values) for name, values in outcome.values.items()},
        "variables": [_external_variable_to_worker_payload(variable) for variable in outcome.variables],
        "model": _external_model_to_worker_payload(outcome.model),
        "backend_name": outcome.backend_name,
        "diagnostics": [
            _diagnostic_to_worker_payload(diagnostic)
            for diagnostic in outcome.diagnostics
        ],
        "provenance": _plain_mapping(outcome.provenance),
        "success": outcome.success,
    }


def _outcome_from_worker_payload(payload: Mapping[str, Any]) -> ExternalSimulationOutcome:
    return ExternalSimulationOutcome(
        t=tuple(float(t) for t in payload.get("t", ()) or ()),
        values={
            str(name): tuple(values)
            for name, values in dict(payload.get("values", {}) or {}).items()
        },
        variables=tuple(
            _external_variable_from_worker_payload(item)
            for item in payload.get("variables", ()) or ()
        ),
        model=_external_model_from_worker_payload(payload["model"]),
        backend_name=str(payload["backend_name"]),
        diagnostics=tuple(
            _external_diagnostic_from_worker_payload(item)
            for item in payload.get("diagnostics", ()) or ()
        ),
        provenance=dict(payload.get("provenance", {}) or {}),
        success=bool(payload.get("success", True)),
        metadata=None,
        spec=None,
    )


def _plain_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    return {str(key): _plain_value(value) for key, value in dict(mapping).items()}


def _plain_value(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Mapping):
        return _plain_mapping(value)
    if isinstance(value, tuple):
        return tuple(_plain_value(item) for item in value)
    if isinstance(value, list):
        return [_plain_value(item) for item in value]
    return value


def _coerce_batch_spec(
    batch: OMExternalBatchSpec | Iterable[OMExternalCaseSpec],
    *,
    batch_id: str | None,
    label: str | None,
    working_directory_root: str | Path | None,
    execution_policy: OMExternalExecutionPolicy | None,
    shared_backend_options: Mapping[str, Any] | None,
    metadata: Mapping[str, Any] | None,
    provenance: Mapping[str, Any] | None,
) -> OMExternalBatchSpec:
    if isinstance(batch, OMExternalBatchSpec):
        if any(
            value is not None
            for value in (
                batch_id,
                label,
                working_directory_root,
                execution_policy,
                shared_backend_options,
                metadata,
                provenance,
            )
        ):
            raise OMExternalRunnerError(
                "Pass either an OMExternalBatchSpec or explicit batch options, not both."
            )
        return batch
    return OMExternalBatchSpec(
        cases=tuple(batch),
        batch_id=batch_id,
        label=label,
        working_directory_root=working_directory_root,
        execution_policy=execution_policy or OMExternalExecutionPolicy(),
        shared_backend_options=dict(shared_backend_options or {}),
        metadata=dict(metadata or {}),
        provenance=dict(provenance or {}),
    )


def _validate_safe_backend_options(options: Mapping[str, Any]) -> None:
    for key in options:
        name = str(key)
        normalized = name.lower().replace("-", "_")
        if normalized in _BLOCKED_BACKEND_OPTIONS:
            raise OMExternalBackendOptionError(
                f"Direct OM backend option {name!r} is not implemented in Phase 30A."
            )
        if normalized not in _SAFE_BACKEND_OPTIONS:
            raise OMExternalBackendOptionError(
                f"Unsupported direct OM backend option {name!r}. "
                "Allowed options: " + ", ".join(sorted(_SAFE_BACKEND_OPTIONS)) + "."
            )


def _merge_backend_options(
    shared: Mapping[str, Any] | None,
    case_options: Mapping[str, Any],
) -> dict[str, Any]:
    merged = {**dict(shared or {}), **dict(case_options)}
    _validate_safe_backend_options(merged)
    return merged


def _merge_case_and_input_parameter_overrides(
    case_overrides: Mapping[str, Any],
    input_overrides: Mapping[str, str],
) -> dict[str, Any]:
    merged = dict(case_overrides)
    collisions = sorted(set(merged).intersection(input_overrides))
    if collisions:
        raise OMExternalRunnerError(
            "Input trajectory parameter override(s) collide with explicit "
            "case parameter_overrides: " + ", ".join(collisions)
        )
    merged.update(input_overrides)
    return merged


def _input_trajectory_policy(
    table_format: OMInputTrajectoryTableFormat,
    *,
    runtime_parameter_overrides: bool,
    wrapper_spec: OMWrapperSpec | None,
) -> dict[str, Any]:
    if table_format == "modelica_text":
        policy = {
            "phase": "External Layer vNext Phase 2B",
            "prepared_only": False,
            "runtime_parameter_overrides": runtime_parameter_overrides,
            "consumed_by_model": False,
            "modelica_source_modified": False,
            "binding_mode": "table_file_parameter",
            "table_format": table_format,
            "dose_tables_used_as_solver_inputs": False,
        }
        if wrapper_spec is not None:
            policy.update(
                {
                    "phase": "External Layer vNext Phase W2",
                    "explicit_wrapper_binding": True,
                    "wrapper_spec_id": wrapper_spec.spec_id,
                    "wrapper_class": wrapper_spec.wrapper_class,
                    "simulated_modelica_class": wrapper_spec.simulated_modelica_class,
                    "original_modelica_class": wrapper_spec.original_modelica_class,
                    "table_source_type": wrapper_spec.table_source_type,
                    "wrapper_declares_consumption": True,
                }
            )
        return policy
    return {
        "phase": "External Layer vNext Phase 2",
        "prepared_only": True,
        "consumed_by_model": False,
        "modelica_source_modified": False,
        "dose_tables_used_as_solver_inputs": False,
    }


def _bool_backend_options(options: Mapping[str, Any]) -> dict[str, bool]:
    parsed: dict[str, bool] = {}
    for key, value in options.items():
        normalized = str(key).lower().replace("-", "_")
        if not isinstance(value, bool):
            raise OMExternalBackendOptionError(
                f"Direct OM backend option {key!r} must be a boolean in Phase 30A."
            )
        parsed[normalized] = value
    return parsed


def _resolve_case_wrapper_spec(case: OMExternalCaseSpec) -> OMWrapperSpec | None:
    if case.wrapper_spec is not None:
        return case.wrapper_spec
    if case.wrapper_spec_id is None:
        return None
    try:
        return default_om_wrapper_registry().require(case.wrapper_spec_id)
    except OMWrapperRegistryError as exc:
        raise OMExternalRunnerError(str(exc)) from exc


def _validate_case_wrapper_binding(
    case: OMExternalCaseSpec,
    wrapper_spec: OMWrapperSpec | None,
) -> None:
    has_input_trajectories = bool(case.input_trajectories or case.input_trajectory_files)
    uses_modelica_tables = (
        has_input_trajectories and case.input_trajectory_table_format == "modelica_text"
    )
    if uses_modelica_tables and wrapper_spec is None:
        raise OMExternalRunnerError(
            "Direct OM modelica_text input trajectories require an explicit "
            "table-file wrapper spec or wrapper_spec_id."
        )
    if wrapper_spec is None:
        return
    if wrapper_spec.binding_kind != "explicit_table_file_wrapper":
        raise OMExternalRunnerError(
            "Direct OM W2 supports only explicit_table_file_wrapper specs for "
            f"wrapper-bound cases; got {wrapper_spec.binding_kind!r}."
        )
    if case.modelica_class != wrapper_spec.simulated_modelica_class:
        raise OMExternalRunnerError(
            "OMExternalCaseSpec.modelica_class must match the wrapper spec "
            "simulated_modelica_class for explicit wrapper cases: "
            f"{case.modelica_class!r} != {wrapper_spec.simulated_modelica_class!r}."
        )
    if not has_input_trajectories:
        raise OMExternalRunnerError(
            "explicit table-file wrapper specs require input_trajectories."
        )
    if case.input_trajectory_table_format != "modelica_text":
        raise OMExternalRunnerError(
            "explicit table-file wrapper specs require "
            "input_trajectory_table_format='modelica_text'."
        )
    for trajectory in case.input_trajectories:
        _validate_trajectory_wrapper_alignment(trajectory, wrapper_spec)
    for trajectory_file in case.input_trajectory_files:
        _validate_trajectory_file_wrapper_alignment(trajectory_file, wrapper_spec)


def _validate_trajectory_wrapper_alignment(
    trajectory: OMInputTrajectory,
    wrapper_spec: OMWrapperSpec,
) -> None:
    file_parameter_name = trajectory.file_parameter_name or trajectory.modelica_binding
    if file_parameter_name != wrapper_spec.file_parameter_name:
        raise OMExternalRunnerError(
            "input trajectory file parameter does not match wrapper spec: "
            f"{file_parameter_name!r} != {wrapper_spec.file_parameter_name!r}."
        )
    if trajectory.table_name_parameter_name != wrapper_spec.table_name_parameter_name:
        raise OMExternalRunnerError(
            "input trajectory table-name parameter does not match wrapper spec: "
            f"{trajectory.table_name_parameter_name!r} != "
            f"{wrapper_spec.table_name_parameter_name!r}."
        )
    if trajectory.interpolation != wrapper_spec.interpolation:
        raise OMExternalRunnerError(
            "input trajectory interpolation does not match wrapper spec: "
            f"{trajectory.interpolation!r} != {wrapper_spec.interpolation!r}."
        )
    if trajectory.extrapolation != wrapper_spec.extrapolation:
        raise OMExternalRunnerError(
            "input trajectory extrapolation does not match wrapper spec: "
            f"{trajectory.extrapolation!r} != {wrapper_spec.extrapolation!r}."
        )


def _validate_trajectory_file_wrapper_alignment(
    trajectory_file: OMInputTrajectoryFile,
    wrapper_spec: OMWrapperSpec,
) -> None:
    if trajectory_file.table_format != "modelica_text":
        raise OMExternalRunnerError(
            "explicit table-file wrapper specs require modelica_text "
            "input_trajectory_files."
        )
    if trajectory_file.file_parameter_name != wrapper_spec.file_parameter_name:
        raise OMExternalRunnerError(
            "input trajectory file parameter does not match wrapper spec: "
            f"{trajectory_file.file_parameter_name!r} != "
            f"{wrapper_spec.file_parameter_name!r}."
        )
    if trajectory_file.table_name_parameter_name != wrapper_spec.table_name_parameter_name:
        raise OMExternalRunnerError(
            "input trajectory table-name parameter does not match wrapper spec: "
            f"{trajectory_file.table_name_parameter_name!r} != "
            f"{wrapper_spec.table_name_parameter_name!r}."
        )
    if trajectory_file.interpolation != wrapper_spec.interpolation:
        raise OMExternalRunnerError(
            "input trajectory interpolation does not match wrapper spec: "
            f"{trajectory_file.interpolation!r} != {wrapper_spec.interpolation!r}."
        )
    if trajectory_file.extrapolation != wrapper_spec.extrapolation:
        raise OMExternalRunnerError(
            "input trajectory extrapolation does not match wrapper spec: "
            f"{trajectory_file.extrapolation!r} != {wrapper_spec.extrapolation!r}."
        )


def _request_modelica_class(
    case: OMExternalCaseSpec,
    wrapper_spec: OMWrapperSpec | None,
) -> str:
    if wrapper_spec is None:
        return case.modelica_class
    return wrapper_spec.simulated_modelica_class or case.modelica_class


def _wrapper_binding_metadata(wrapper_spec: OMWrapperSpec) -> dict[str, Any]:
    metadata = wrapper_spec.to_metadata()
    metadata["phase"] = "External Layer vNext Phase W2"
    metadata["wrapper_spec_id"] = wrapper_spec.spec_id
    metadata["modelica_source_modified"] = False
    metadata["generated_modelica_source"] = False
    return metadata


def _case_working_directory(
    case: OMExternalCaseSpec,
    *,
    case_index: int | None,
    working_directory_root: str | Path | None,
) -> tuple[Path | None, str]:
    if case.working_directory is not None:
        return Path(case.working_directory), "caller_supplied_case_directory"
    if working_directory_root is not None:
        return Path(working_directory_root) / _case_directory_name(case, case_index=case_index), "caller_supplied_batch_subdirectory"
    if case.cleanup_policy == "runtime_temporary":
        return None, "runtime_temporary"
    return None, "runtime_temporary_preserved_by_runtime"


def _case_directory_name(case: OMExternalCaseSpec, *, case_index: int | None) -> str:
    slug = _safe_slug(case.case_id)
    if case_index is None:
        return slug
    return f"{case_index + 1:04d}_{slug}"


def _case_result_file_stem(case: OMExternalCaseSpec, *, case_index: int | None) -> str:
    if case.result_file_stem is not None:
        stem = str(case.result_file_stem).strip()
        if not stem:
            raise OMExternalRunnerError("result_file_stem must be non-empty when provided.")
        return _safe_slug(stem)
    return _case_directory_name(case, case_index=case_index)


def _safe_slug(value: str) -> str:
    slug = _SLUG_SAFE.sub("_", str(value).strip()).strip("._-")
    if not slug:
        raise OMExternalRunnerError("Could not derive a safe direct OM case identifier.")
    return slug


def _path_identity(path: Path) -> str:
    try:
        resolved = path.resolve(strict=False)
    except OSError:
        resolved = path.absolute()
    return str(resolved).casefold()


def _failed_case_from_exception(
    case_index: int,
    case: OMExternalCaseSpec,
    batch: OMExternalBatchSpec,
    exc: Exception,
) -> OMExternalFailedCase:
    diagnostics = _diagnostics_from_exception(exc, case_index=case_index, case_id=case.case_id)
    if not diagnostics:
        diagnostics = (
            OMExternalBatchDiagnostic(
                message=str(exc),
                severity="error",
                case_id=case.case_id,
                case_index=case_index,
                source="direct_om_runner",
                exception_type=type(exc).__name__,
                exception_message=str(exc),
            ),
        )
    return OMExternalFailedCase(
        case_index=case_index,
        case_id=case.case_id,
        case=case,
        exception_type=type(exc).__name__,
        error_message=str(exc),
        diagnostics=diagnostics,
        metadata=dict(batch.metadata),
        provenance={
            **dict(batch.provenance),
            "batch_id": batch.batch_id,
            "case_id": case.case_id,
        },
    )


def _diagnostics_from_exception(
    exc: Exception,
    *,
    case_index: int,
    case_id: str,
) -> tuple[OMExternalBatchDiagnostic, ...]:
    raw = tuple(getattr(exc, "diagnostics", ()) or ())
    return tuple(
        _diagnostic_from_any(item, case_index=case_index, case_id=case_id, exception=exc)
        for item in raw
    )


def _diagnostics_from_external_outcome(
    outcome: ExternalSimulationOutcome,
    *,
    case_index: int,
    case_id: str,
) -> tuple[OMExternalBatchDiagnostic, ...]:
    return tuple(
        _diagnostic_from_any(item, case_index=case_index, case_id=case_id)
        for item in outcome.diagnostics
    )


def _diagnostic_from_any(
    item: Any,
    *,
    case_index: int,
    case_id: str,
    exception: Exception | None = None,
) -> OMExternalBatchDiagnostic:
    severity = getattr(item, "severity", "error")
    if severity not in {"info", "warning", "error"}:
        severity = "error"
    return OMExternalBatchDiagnostic(
        message=str(getattr(item, "message", item)),
        severity=severity,
        case_id=case_id,
        case_index=case_index,
        source=getattr(item, "source", None) or ("direct_om_runner" if exception else None),
        exception_type=getattr(item, "exception_type", None) or (type(exception).__name__ if exception else None),
        exception_message=getattr(item, "exception_message", None) or (str(exception) if exception else None),
        provenance=dict(getattr(item, "provenance", {}) or {}),
    )


__all__ = [
    "OMExternalBackendOptionError",
    "OMExternalBatchDiagnostic",
    "OMExternalBatchResult",
    "OMExternalBatchSpec",
    "OMExternalCaseSpec",
    "OMExternalExecutionPolicy",
    "OMExternalFailedCase",
    "OMExternalParallelMode",
    "OMExternalParallelSafetyError",
    "OMExternalRunner",
    "OMExternalRunnerError",
    "om_external_case_to_request",
    "run_om_external_batch",
    "run_om_external_case_spec",
    "validate_om_external_parallel_safety",
]

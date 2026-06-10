"""Execute lowered ``.experimentspec`` studies through the existing scenario backend."""

from __future__ import annotations

import importlib
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .cases import MaterializedExperimentCase, materialize_experiment_cases
from .datasets import ExperimentDatasetArtifact, build_experiment_dataset_artifacts
from .diagnostics import ExperimentSpecError
from .dynamic import (
    DynamicRunOutcome,
    ExperimentSpecDynamicExecutionError,
    execute_dynamic_experiment,
)
from .iov import (
    ExperimentSpecIOVExecutionError,
    materialize_iov_occasion_cases,
    require_supported_iov_execution,
)
from .ir import ExecutionMode, ExperimentSpec
from .lowering import LoweredExperiment, lower_experiment_spec
from .lti_cases import (
    ExperimentSpecLTICaseExecutionError,
    execute_lti_materialized_cases,
)
from .metrics import (
    ExperimentMetricArtifact,
    ExperimentSpecMetricError,
    build_experiment_metric_artifacts,
    unsupported_matrix_option_names,
    unsupported_metric_names,
)
from .parser import parse_experiment_spec, parse_experiment_spec_file
from .summaries import (
    ExperimentSpecSummaryError,
    ExperimentSummaryArtifact,
    build_experiment_summary_artifacts,
)


class ExperimentSpecExecutionError(ExperimentSpecError):
    """Raised when an experiment cannot execute through the existing backend."""


@dataclass(frozen=True)
class ExperimentRunResult:
    """Existing backend outcomes and the specifications that produced them."""

    spec: ExperimentSpec
    lowered: LoweredExperiment
    outcomes: tuple[Any, ...]
    provenance: Mapping[str, Any]
    datasets: Mapping[str, Any] = field(default_factory=dict)
    dataset_artifacts: Mapping[str, ExperimentDatasetArtifact] = field(default_factory=dict)
    metrics: Mapping[str, Any] = field(default_factory=dict)
    metric_artifacts: Mapping[str, ExperimentMetricArtifact] = field(default_factory=dict)
    summary_artifacts: Mapping[str, ExperimentSummaryArtifact] = field(default_factory=dict)
    materialized_cases: tuple[MaterializedExperimentCase, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "outcomes", tuple(self.outcomes))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))
        object.__setattr__(self, "datasets", MappingProxyType(dict(self.datasets)))
        object.__setattr__(
            self,
            "dataset_artifacts",
            MappingProxyType(dict(self.dataset_artifacts)),
        )
        object.__setattr__(self, "metrics", MappingProxyType(dict(self.metrics)))
        object.__setattr__(
            self,
            "metric_artifacts",
            MappingProxyType(dict(self.metric_artifacts)),
        )
        object.__setattr__(
            self,
            "summary_artifacts",
            MappingProxyType(dict(self.summary_artifacts)),
        )
        object.__setattr__(self, "materialized_cases", tuple(self.materialized_cases))


def prepare_experiment(
    spec_or_text: ExperimentSpec | str,
    *,
    source_name: str | None = None,
    validate: bool = True,
) -> LoweredExperiment:
    """Parse when needed, validate, and lower without executing."""

    if isinstance(spec_or_text, ExperimentSpec):
        spec = spec_or_text
    elif isinstance(spec_or_text, str):
        spec = parse_experiment_spec(spec_or_text, source_name=source_name)
    else:
        raise TypeError("spec_or_text must be an ExperimentSpec or .experimentspec text.")
    return lower_experiment_spec(spec, validate=validate)


def run_experiment_spec(
    spec_or_text: ExperimentSpec | str,
    *,
    source_name: str | None = None,
    validate: bool = True,
) -> ExperimentRunResult:
    """Prepare and execute an experiment through the existing ``run_study`` path."""

    lowered = prepare_experiment(spec_or_text, source_name=source_name, validate=validate)
    try:
        require_supported_iov_execution(lowered)
    except ExperimentSpecIOVExecutionError as exc:
        raise ExperimentSpecExecutionError(str(exc)) from exc
    base_meta = {"experimentspec_provenance": dict(lowered.provenance)}
    if lowered.model_contract.model_kind in {"nonlinear", "hybrid"}:
        materialized_cases = materialize_experiment_cases(lowered, base_meta=base_meta)
        try:
            materialized_cases = materialize_iov_occasion_cases(lowered, materialized_cases)
        except ExperimentSpecIOVExecutionError as exc:
            raise ExperimentSpecExecutionError(str(exc)) from exc
        try:
            outcomes = execute_dynamic_experiment(lowered, materialized_cases)
        except ExperimentSpecDynamicExecutionError as exc:
            raise ExperimentSpecExecutionError(str(exc)) from exc
        except Exception as exc:
            raise ExperimentSpecExecutionError(
                f"Could not execute nonlinear/hybrid experiment {lowered.spec.name!r}: {exc}"
            ) from exc
        provenance = dict(lowered.provenance)
        provenance["execution_backend"] = (
            "dynamic_hybrid_split"
            if lowered.model_contract.model_kind == "hybrid"
            else "dynamic_nonlinear"
        )
        artifacts = build_experiment_dataset_artifacts(lowered, outcomes)
        datasets = {
            name: artifact.tables["data"]
            for name, artifact in artifacts.items()
            if artifact.kind == "long"
        }
        try:
            metric_specs = _dynamic_metric_specs_with_safe_grouping(lowered, artifacts)
            metric_artifacts = build_experiment_metric_artifacts(
                metric_specs,
                artifacts,
                lowered=lowered,
                outcomes=outcomes,
                materialized_cases=materialized_cases,
            )
        except ExperimentSpecMetricError:
            raise
        except Exception as exc:
            raise ExperimentSpecMetricError(
                f"Could not compute declared dynamic metrics for experiment "
                f"{lowered.spec.name!r}: {exc}"
            ) from exc
        metrics = {name: artifact.data for name, artifact in metric_artifacts.items()}
        summary_artifacts = build_experiment_summary_artifacts(
            lowered.summary_specs,
            artifacts,
            metric_artifacts,
        )
        return ExperimentRunResult(
            spec=lowered.spec,
            lowered=lowered,
            outcomes=outcomes,
            provenance=provenance,
            datasets=datasets,
            dataset_artifacts=artifacts,
            metrics=metrics,
            metric_artifacts=metric_artifacts,
            summary_artifacts=summary_artifacts,
            materialized_cases=materialized_cases,
        )
    _require_executable_experiment(lowered)
    materialized_cases = materialize_experiment_cases(lowered, base_meta=base_meta)
    if lowered.spec.execution.mode == ExecutionMode.METRICS_ONLY:
        try:
            metric_artifacts = build_experiment_metric_artifacts(
                lowered.metric_specs,
                {},
                lowered=lowered,
                materialized_cases=materialized_cases,
            )
        except ExperimentSpecMetricError:
            raise
        except Exception as exc:
            raise ExperimentSpecMetricError(
                f"Could not compute declared metrics for experiment {lowered.spec.name!r}: {exc}"
            ) from exc
        metrics = {name: artifact.data for name, artifact in metric_artifacts.items()}
        summary_artifacts = build_experiment_summary_artifacts(
            lowered.summary_specs,
            {},
            metric_artifacts,
        )
        provenance = dict(lowered.provenance)
        provenance["execution_backend"] = "metrics_only"
        return ExperimentRunResult(
            spec=lowered.spec,
            lowered=lowered,
            outcomes=(),
            provenance=provenance,
            datasets={},
            dataset_artifacts={},
            metrics=metrics,
            metric_artifacts=metric_artifacts,
            summary_artifacts=summary_artifacts,
            materialized_cases=materialized_cases,
        )
    if lowered.iov_effect_specs:
        try:
            materialized_cases = materialize_iov_occasion_cases(lowered, materialized_cases)
            outcomes = execute_lti_materialized_cases(lowered, materialized_cases)
        except (ExperimentSpecIOVExecutionError, ExperimentSpecLTICaseExecutionError) as exc:
            raise ExperimentSpecExecutionError(str(exc)) from exc
        if not outcomes:
            raise ExperimentSpecExecutionError(
                f"Experiment {lowered.spec.name!r} produced no outcomes through "
                "the materialized-case LTI IOV bridge."
            )
        return _lti_run_result(
            lowered,
            outcomes,
            materialized_cases=materialized_cases,
            execution_backend="run_cases_lti_iov",
        )
    run_study = importlib.import_module("core.scenarios.study_api").run_study
    try:
        outcomes = run_study(
            lowered.model,
            lowered.study_plan,
            lowered.sim_spec,
            lowered.runner_spec,
            base_meta=base_meta,
            return_params=lowered.spec.execution.return_params,
        )
    except Exception as exc:
        raise ExperimentSpecExecutionError(
            f"Experiment {lowered.spec.name!r} failed during existing run_study backend "
            f"execution; lowering/backend compatibility error: {exc}"
        ) from exc
    if not outcomes:
        raise ExperimentSpecExecutionError(
            f"Experiment {lowered.spec.name!r} produced no outcomes through run_study."
        )
    return _lti_run_result(
        lowered,
        outcomes,
        materialized_cases=materialized_cases,
        execution_backend="run_study",
    )


def _lti_run_result(
    lowered: LoweredExperiment,
    outcomes: Any,
    *,
    materialized_cases: tuple[MaterializedExperimentCase, ...],
    execution_backend: str,
) -> ExperimentRunResult:
    provenance = dict(lowered.provenance)
    provenance["execution_backend"] = execution_backend
    artifacts = build_experiment_dataset_artifacts(lowered, outcomes)
    datasets = {
        name: artifact.tables["data"]
        for name, artifact in artifacts.items()
        if artifact.kind == "long"
    }
    try:
        metric_artifacts = build_experiment_metric_artifacts(
            lowered.metric_specs,
            artifacts,
            lowered=lowered,
            outcomes=outcomes,
            materialized_cases=materialized_cases,
        )
    except ExperimentSpecMetricError:
        raise
    except Exception as exc:
        raise ExperimentSpecMetricError(
            f"Could not compute declared metrics for experiment {lowered.spec.name!r}: {exc}"
        ) from exc
    metrics = {name: artifact.data for name, artifact in metric_artifacts.items()}
    summary_artifacts = build_experiment_summary_artifacts(
        lowered.summary_specs,
        artifacts,
        metric_artifacts,
    )
    return ExperimentRunResult(
        spec=lowered.spec,
        lowered=lowered,
        outcomes=tuple(outcomes),
        provenance=provenance,
        datasets=datasets,
        dataset_artifacts=artifacts,
        metrics=metrics,
        metric_artifacts=metric_artifacts,
        summary_artifacts=summary_artifacts,
        materialized_cases=materialized_cases,
    )


def run_experiment_spec_file(
    path: str | Path,
    *,
    validate: bool = True,
) -> ExperimentRunResult:
    """Parse and execute a UTF-8 ``.experimentspec`` file."""

    return run_experiment_spec(parse_experiment_spec_file(path), validate=validate)


def _require_executable_experiment(lowered: LoweredExperiment) -> None:
    if lowered.model_contract.model_kind in {"nonlinear", "hybrid"}:
        raise ExperimentSpecExecutionError(
            "Nonlinear/hybrid experiment lowering is available in v0.4 phase 2, "
            "but nonlinear/hybrid simulation execution is deferred to a later v0.4 phase."
        )
    unsupported = unsupported_metric_names(lowered.metric_specs)
    if unsupported:
        names = ", ".join(unsupported)
        raise ExperimentSpecExecutionError(
            "Only dataset/profile METRICS with kinds auc, aumc, cmax, tmax, clast "
            "and Matrix/LTI METRICS with kinds vss_matrix, vz_terminal_matrix, "
            "cl_matrix, clz_matrix, mrt_matrix, and restricted moment/profile "
            "METRICS with kinds cl_moments, mrt_moments, vss_moments, and "
            "vclz_moments are executable in "
            ".experimentspec v0.3 phase 3C.2. Unsupported metric(s) were "
            f"declared: {names}."
        )
    if lowered.spec.execution.mode == ExecutionMode.METRICS_ONLY:
        if not lowered.metric_specs:
            raise ExperimentSpecExecutionError(
                "metrics_only execution requires source=model matrix/LTI metrics and a "
                "linear/LTI model with accessible matrices."
            )
        invalid = tuple(
            metric.name
            for metric in lowered.metric_specs
            if metric.source_type != "model"
            or metric.kind
            not in {"vss_matrix", "vz_terminal_matrix", "cl_matrix", "clz_matrix", "mrt_matrix"}
        )
        if invalid:
            names = ", ".join(invalid)
            raise ExperimentSpecExecutionError(
                "metrics_only execution requires source=model matrix/LTI metrics and a "
                "linear/LTI model with accessible matrices. Unsupported metric(s): "
                f"{names}."
            )
    unsupported_matrix_options = unsupported_matrix_option_names(lowered.metric_specs)
    if unsupported_matrix_options:
        names = ", ".join(unsupported_matrix_options)
        raise ExperimentSpecExecutionError(
            "Matrix/LTI METRICS with flip-flop, depot, or absorption-controlled terminal "
            "options are not executable in .experimentspec v0.3 phase 3B. Unsupported "
            f"matrix metric option(s) were declared on: {names}."
        )
    scaled_arms = tuple(
        f"{cohort.name}/{arm.name}"
        for cohort in lowered.spec.study.cohorts
        for arm in cohort.arms
        if arm.scales
    )
    if scaled_arms:
        names = ", ".join(scaled_arms)
        raise ExperimentSpecExecutionError(
            "Symbolic dose scaling is preserved by lowering but is not executable in "
            f".experimentspec v0.1 through the current run_study preprocessing contract. "
            f"Scaled arms: {names}."
        )


def _dynamic_metric_specs_with_safe_grouping(
    lowered: LoweredExperiment,
    artifacts: Mapping[str, ExperimentDatasetArtifact],
) -> tuple[Any, ...]:
    metric_specs = []
    for metric in lowered.metric_specs:
        if metric.group_by or metric.source_type != "dataset":
            metric_specs.append(metric)
            continue
        artifact = artifacts.get(str(metric.source_name))
        table = None if artifact is None else artifact.tables.get("data")
        columns = set(()) if table is None else set(table.columns)
        group_by = tuple(column for column in ("CASE_IDX", "ID") if column in columns)
        metric_specs.append(replace(metric, group_by=group_by))
    return tuple(metric_specs)


__all__ = [
    "ExperimentRunResult",
    "DynamicRunOutcome",
    "ExperimentMetricArtifact",
    "ExperimentSpecDynamicExecutionError",
    "ExperimentSpecExecutionError",
    "ExperimentSpecMetricError",
    "ExperimentSpecSummaryError",
    "ExperimentSummaryArtifact",
    "prepare_experiment",
    "run_experiment_spec",
    "run_experiment_spec_file",
]

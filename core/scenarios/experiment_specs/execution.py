"""Execute lowered ``.experimentspec`` studies through the existing scenario backend."""

from __future__ import annotations

import importlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .datasets import ExperimentDatasetArtifact, build_experiment_dataset_artifacts
from .diagnostics import ExperimentSpecError
from .ir import ExperimentSpec
from .lowering import LoweredExperiment, lower_experiment_spec
from .parser import parse_experiment_spec, parse_experiment_spec_file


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

    def __post_init__(self) -> None:
        object.__setattr__(self, "outcomes", tuple(self.outcomes))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))
        object.__setattr__(self, "datasets", MappingProxyType(dict(self.datasets)))
        object.__setattr__(
            self,
            "dataset_artifacts",
            MappingProxyType(dict(self.dataset_artifacts)),
        )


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
    _require_executable_experiment(lowered.spec)
    run_study = importlib.import_module("core.scenarios.study_api").run_study
    try:
        outcomes = run_study(
            lowered.model,
            lowered.study_plan,
            lowered.sim_spec,
            lowered.runner_spec,
            base_meta={"experimentspec_provenance": dict(lowered.provenance)},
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
    provenance = dict(lowered.provenance)
    provenance["execution_backend"] = "run_study"
    artifacts = build_experiment_dataset_artifacts(lowered, outcomes)
    datasets = {
        name: artifact.tables["data"]
        for name, artifact in artifacts.items()
        if artifact.kind == "long"
    }
    return ExperimentRunResult(
        spec=lowered.spec,
        lowered=lowered,
        outcomes=tuple(outcomes),
        provenance=provenance,
        datasets=datasets,
        dataset_artifacts=artifacts,
    )


def run_experiment_spec_file(
    path: str | Path,
    *,
    validate: bool = True,
) -> ExperimentRunResult:
    """Parse and execute a UTF-8 ``.experimentspec`` file."""

    return run_experiment_spec(parse_experiment_spec_file(path), validate=validate)


def _require_executable_experiment(spec: ExperimentSpec) -> None:
    if spec.metrics:
        names = ", ".join(metric.name for metric in spec.metrics)
        raise ExperimentSpecExecutionError(
            "METRICS declarations are validated but metric execution is not implemented "
            f"until v0.3 phase 3. Declared metrics: {names}."
        )
    scaled_arms = tuple(
        f"{cohort.name}/{arm.name}"
        for cohort in spec.study.cohorts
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


__all__ = [
    "ExperimentRunResult",
    "ExperimentSpecExecutionError",
    "prepare_experiment",
    "run_experiment_spec",
    "run_experiment_spec_file",
]

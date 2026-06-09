"""Reusable case materialization for lowered ``.experimentspec`` studies."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from .diagnostics import ExperimentSpecError
from .lowering import LoweredExperiment


class ExperimentSpecCaseMaterializationError(ExperimentSpecError):
    """Raised when lowered experiment cases cannot be materialized."""


@dataclass(frozen=True)
class MaterializedExperimentCase:
    """Immutable case descriptor materialized without simulation execution."""

    case_idx: int
    overrides: Mapping[str, object]
    meta: Mapping[str, object]
    provenance: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "overrides", _freeze_mapping(self.overrides))
        object.__setattr__(self, "meta", _freeze_mapping(self.meta))
        object.__setattr__(self, "provenance", _freeze_mapping(self.provenance))


def materialize_experiment_cases(
    lowered: LoweredExperiment,
    *,
    base_overrides: Mapping[str, Any] | None = None,
    base_meta: Mapping[str, Any] | None = None,
    seed: int = 0,
) -> tuple[MaterializedExperimentCase, ...]:
    """Materialize lowered study cases using the same expansion path as ``run_plan``."""

    try:
        study_compile = __import__("core.scenarios.study_compile", fromlist=["dummy"])
        sweeps = __import__("core.scenarios.sweeps", fromlist=["dummy"])
        plan = study_compile.compile_study_to_sweep_plan(lowered.study_plan)
        preprocessor = study_compile.build_case_preprocessor(lowered.study_plan)
        generated = list(
            sweeps.generate_cases(
                plan,
                base_overrides=base_overrides,
                base_meta=base_meta,
                seed=seed,
            )
        )
        if preprocessor is not None:
            generated = list(preprocessor(generated))
    except Exception as exc:
        raise ExperimentSpecCaseMaterializationError(
            f"Could not materialize experiment cases without simulation: {exc}"
        ) from exc

    provenance = {
        "experiment_name": lowered.spec.name,
        "experiment_version": lowered.spec.version,
        "execution_mode": lowered.spec.execution.mode.value,
    }
    return tuple(
        MaterializedExperimentCase(
            case_idx=index,
            overrides=case.overrides,
            meta=_case_metadata_with_aliases(case.meta),
            provenance=provenance,
        )
        for index, case in enumerate(generated)
    )


def _case_metadata_with_aliases(meta: Mapping[str, Any]) -> Mapping[str, Any]:
    aliased = dict(meta)
    if "regimen" not in aliased:
        if "therapy_regimen_label" in aliased:
            aliased["regimen"] = aliased["therapy_regimen_label"]
        elif "therapy" in aliased:
            aliased["regimen"] = aliased["therapy"]
    if "cohort" not in aliased:
        label = aliased.get("label")
        if isinstance(label, str) and "/" in label:
            aliased["cohort"] = label.split("/", 1)[0]
        else:
            path = aliased.get("path", ())
            for entry in path if isinstance(path, tuple | list) else ():
                if not isinstance(entry, tuple | list) or not entry:
                    continue
                name = str(entry[0])
                if name != "__experiment_root__":
                    aliased["cohort"] = name
                    break
    return aliased


def _freeze_mapping(value: Mapping[str, Any]) -> Mapping[str, object]:
    return MappingProxyType({str(key): _freeze_value(item) for key, item in value.items()})


def _freeze_value(value: Any) -> object:
    if isinstance(value, Mapping):
        return _freeze_mapping(value)
    if isinstance(value, str | bytes) or value is None:
        return value
    if isinstance(value, Sequence):
        return tuple(_freeze_value(item) for item in value)
    return value


__all__ = [
    "ExperimentSpecCaseMaterializationError",
    "MaterializedExperimentCase",
    "materialize_experiment_cases",
]

"""Executable IOV occasion-as-case expansion for experiment-spec runs.

This module is intentionally narrow: it consumes already-lowered inert IOV
descriptors and already materialized base cases, then returns new immutable
case descriptors for existing execution paths.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping, Sequence
from typing import Any

from .cases import MaterializedExperimentCase
from .diagnostics import ExperimentSpecError
from .ir import ExecutionMode
from .lowering import (
    LoweredExperiment,
    LoweredIOVEffectSpec,
    LoweredOccasionIntervalSpec,
    LoweredOccasionSpec,
)


class ExperimentSpecIOVExecutionError(ExperimentSpecError):
    """Raised when executable IOV occasion-as-case expansion is unsupported."""


_RESERVED_METADATA_KEYS = frozenset(
    {
        "base_case_idx",
        "occasion_set",
        "occasion",
        "occasion_index",
        "occasion_start",
        "occasion_end",
        "occasion_time_unit",
    }
)
_RESERVED_METADATA_PREFIXES = ("iov_eta.", "iov_factor.", "iov_seed.", "iov_target.")


def require_supported_iov_execution(lowered: LoweredExperiment) -> None:
    """Reject unsupported executable IOV combinations before backend dispatch."""

    if not lowered.occasion_specs and not lowered.iov_effect_specs:
        return
    if lowered.occasion_specs and not lowered.iov_effect_specs:
        raise ExperimentSpecIOVExecutionError(
            "OCCASIONS without IOV effects are not executable in V0.8; "
            "metadata-only occasion semantics have not been accepted."
        )
    if lowered.spec.execution.mode != ExecutionMode.SIMULATION:
        raise ExperimentSpecIOVExecutionError(
            "Executable IOV in V0.8 requires EXECUTION mode = simulation; "
            "metrics_only IOV is not supported."
        )
    model_kind = lowered.model_contract.model_kind
    if model_kind in {"nonlinear", "hybrid"}:
        if lowered.dynamic_runtime is None:
            raise ExperimentSpecIOVExecutionError(
                "Executable IOV in V0.8 requires nonlinear/hybrid dynamic simulation "
                "using occasion-as-case semantics; no dynamic runtime contract was lowered."
            )
    elif model_kind != "linear":
        raise ExperimentSpecIOVExecutionError(
            "Executable IOV in V0.8 supports only linear/LTI or nonlinear/hybrid "
            "simulation using occasion-as-case semantics; segmented execution and "
            "state carry-over are not supported."
        )
    _single_iov_occasion_name(lowered)
    _require_unique_iov_targets(lowered.iov_effect_specs)


def materialize_iov_occasion_cases(
    lowered: LoweredExperiment,
    base_cases: Sequence[MaterializedExperimentCase],
) -> tuple[MaterializedExperimentCase, ...]:
    """Expand base cases over the executable occasion set and sample IOV etas."""

    if not lowered.iov_effect_specs:
        if lowered.occasion_specs:
            raise ExperimentSpecIOVExecutionError(
                "OCCASIONS without IOV effects are not executable in V0.8; "
                "metadata-only occasion semantics have not been accepted."
            )
        return tuple(base_cases)

    require_supported_iov_execution(lowered)
    occasion_name = _single_iov_occasion_name(lowered)
    occasion = _occasion_by_name(lowered, occasion_name)
    effects = tuple(
        effect for effect in lowered.iov_effect_specs if effect.occasion == occasion.name
    )
    expanded: list[MaterializedExperimentCase] = []
    for base_case in base_cases:
        _reject_reserved_metadata_collisions(base_case)
        for occasion_index, interval in enumerate(occasion.intervals):
            expanded.append(
                _materialize_occasion_case(
                    lowered,
                    base_case=base_case,
                    final_case_idx=len(expanded),
                    occasion=occasion,
                    interval=interval,
                    occasion_index=occasion_index,
                    effects=effects,
                )
            )
    return tuple(expanded)


def _materialize_occasion_case(
    lowered: LoweredExperiment,
    *,
    base_case: MaterializedExperimentCase,
    final_case_idx: int,
    occasion: LoweredOccasionSpec,
    interval: LoweredOccasionIntervalSpec,
    occasion_index: int,
    effects: tuple[LoweredIOVEffectSpec, ...],
) -> MaterializedExperimentCase:
    overrides = dict(base_case.overrides)
    meta = dict(base_case.meta)
    meta.update(
        {
            "base_case_idx": base_case.case_idx,
            "occasion_set": occasion.name,
            "occasion": interval.label,
            "occasion_index": occasion_index,
            "occasion_start": float(interval.start),
            "occasion_end": float(interval.end),
            "occasion_time_unit": interval.unit,
        }
    )
    iov_provenance: list[dict[str, Any]] = []
    for effect in effects:
        base_value = _resolve_base_parameter_value(lowered, base_case, effect.target_parameter)
        _require_positive_finite_scalar(
            base_value,
            label=f"base parameter {effect.target_parameter!r}",
        )
        effective_seed = _effective_iov_seed(
            lowered,
            base_case=base_case,
            occasion=occasion,
            interval=interval,
            occasion_index=occasion_index,
            effect=effect,
        )
        eta = _sample_iov_eta(effect, effective_seed=effective_seed)
        factor = math.exp(eta)
        override_value = base_value * factor
        _require_finite_scalar(
            override_value,
            label=f"IOV override for parameter {effect.target_parameter!r}",
        )
        overrides[effect.target_parameter] = override_value
        meta[f"iov_eta.{effect.name}"] = eta
        meta[f"iov_factor.{effect.name}"] = factor
        meta[f"iov_seed.{effect.name}"] = effective_seed
        meta[f"iov_target.{effect.name}"] = effect.target_parameter
        iov_provenance.append(
            {
                "effect": effect.name,
                "target_parameter": effect.target_parameter,
                "occasion": occasion.name,
                "occasion_label": interval.label,
                "eta": eta,
                "factor": factor,
                "seed": effective_seed,
            }
        )
    return MaterializedExperimentCase(
        case_idx=final_case_idx,
        overrides=overrides,
        meta=meta,
        provenance={
            **dict(base_case.provenance),
            "base_case_idx": base_case.case_idx,
            "iov_occasion_as_case": True,
            "iov_occasion_set": occasion.name,
            "iov_occasion": interval.label,
            "iov_effects": tuple(iov_provenance),
        },
    )


def _single_iov_occasion_name(lowered: LoweredExperiment) -> str:
    names = tuple(dict.fromkeys(effect.occasion for effect in lowered.iov_effect_specs))
    if len(names) != 1:
        raise ExperimentSpecIOVExecutionError(
            "Executable IOV in V0.8 supports one occasion set per run; "
            f"declared IOV effects reference: {', '.join(names) or '<none>'}."
        )
    return names[0]


def _occasion_by_name(lowered: LoweredExperiment, name: str) -> LoweredOccasionSpec:
    for occasion in lowered.occasion_specs:
        if occasion.name == name:
            return occasion
    raise ExperimentSpecIOVExecutionError(
        f"IOV effect references occasion set {name!r}, but no lowered occasion was found."
    )


def _require_unique_iov_targets(effects: Sequence[LoweredIOVEffectSpec]) -> None:
    seen: set[str] = set()
    duplicates: list[str] = []
    for effect in effects:
        if effect.target_parameter in seen:
            duplicates.append(effect.target_parameter)
        seen.add(effect.target_parameter)
    if duplicates:
        raise ExperimentSpecIOVExecutionError(
            "Executable IOV in V0.8 does not stack multiple IOV effects "
            "on the same parameter. Duplicate target parameter(s): "
            f"{', '.join(dict.fromkeys(duplicates))}."
        )


def _reject_reserved_metadata_collisions(base_case: MaterializedExperimentCase) -> None:
    collisions = [
        key
        for key in base_case.meta
        if key in _RESERVED_METADATA_KEYS
        or any(str(key).startswith(prefix) for prefix in _RESERVED_METADATA_PREFIXES)
    ]
    if collisions:
        raise ExperimentSpecIOVExecutionError(
            "Executable IOV cannot overwrite existing case metadata key(s): "
            f"{', '.join(sorted(str(key) for key in collisions))}."
        )


def _resolve_base_parameter_value(
    lowered: LoweredExperiment,
    base_case: MaterializedExperimentCase,
    parameter_name: str,
) -> Any:
    if parameter_name in base_case.overrides:
        return base_case.overrides[parameter_name]
    params = getattr(lowered.model, "params", None)
    if isinstance(params, Mapping) and parameter_name in params:
        return params[parameter_name]
    if params is not None and hasattr(params, parameter_name):
        return getattr(params, parameter_name)
    raise ExperimentSpecIOVExecutionError(
        f"Could not resolve base parameter {parameter_name!r} for executable IOV. "
        "The parameter must be present in the base case overrides or the lowered "
        "model parameter object."
    )


def _sample_iov_eta(effect: LoweredIOVEffectSpec, *, effective_seed: int) -> float:
    np = __import__("numpy")
    rng = np.random.default_rng(effective_seed)
    return float(rng.normal(float(effect.mean), float(effect.sigma)))


def _effective_iov_seed(
    lowered: LoweredExperiment,
    *,
    base_case: MaterializedExperimentCase,
    occasion: LoweredOccasionSpec,
    interval: LoweredOccasionIntervalSpec,
    occasion_index: int,
    effect: LoweredIOVEffectSpec,
) -> int:
    parts = (
        "experimentspec-iov-v1",
        lowered.spec.name,
        lowered.spec.version,
        lowered.spec.source_name,
        effect.name,
        effect.target_parameter,
        effect.seed if effect.seed is not None else 0,
        base_case.case_idx,
        base_case.meta.get("subject_id"),
        occasion.name,
        occasion_index,
        interval.label,
        interval.start,
        interval.end,
    )
    payload = "\x1f".join(_stable_seed_part(part) for part in parts).encode("utf-8")
    digest = hashlib.sha256(payload).digest()
    return int.from_bytes(digest[:8], byteorder="little", signed=False) & ((1 << 63) - 1)


def _stable_seed_part(value: Any) -> str:
    if value is None:
        return "<none>"
    return repr(value)


def _require_positive_finite_scalar(value: Any, *, label: str) -> None:
    magnitude = _finite_scalar_magnitude(value, label=label)
    if magnitude <= 0.0:
        raise ExperimentSpecIOVExecutionError(
            f"Executable lognormal IOV requires positive {label}; got {magnitude:g}."
        )


def _require_finite_scalar(value: Any, *, label: str) -> None:
    _finite_scalar_magnitude(value, label=label)


def _finite_scalar_magnitude(value: Any, *, label: str) -> float:
    np = __import__("numpy")
    magnitude = getattr(value, "magnitude", value)
    try:
        array = np.asarray(magnitude, dtype=float)
    except Exception as exc:
        raise ExperimentSpecIOVExecutionError(
            f"Executable IOV requires scalar numeric {label}; got {value!r}."
        ) from exc
    if array.size != 1:
        raise ExperimentSpecIOVExecutionError(
            f"Executable IOV requires scalar numeric {label}; got shape {array.shape}."
        )
    scalar = float(array.reshape(-1)[0])
    if not math.isfinite(scalar):
        raise ExperimentSpecIOVExecutionError(
            f"Executable IOV requires finite {label}; got {scalar!r}."
        )
    return scalar


__all__ = [
    "ExperimentSpecIOVExecutionError",
    "materialize_iov_occasion_cases",
    "require_supported_iov_execution",
]

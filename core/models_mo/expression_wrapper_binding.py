"""Fake-first binding for reviewed analytic expression wrapper artifacts.

This module prepares inspectable Direct OM case/request metadata for caller-owned
X8 analytic wrapper artifacts that passed X9 review and may have optional X10
runtime-smoke evidence. It does not parse expressions, generate Modelica,
register wrappers, execute OpenModelica, or change `.experimentspec` runtime
behavior.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
import hashlib
import json
from math import isfinite
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .om_external_runner import OMExternalCaseSpec, om_external_case_to_request
from .om_runtime import OMSimulationRequest, OMVariableRequest


EXPRESSION_WRAPPER_BINDING_VERSION = "pyxcybsim-om-expression-wrapper-binding-v1"
EXPRESSION_WRAPPER_BINDING_PHASE = "External Layer vNext Phase X11"


class OMExpressionWrapperBindingError(ValueError):
    """Raised when reviewed analytic wrapper binding metadata is invalid."""


@dataclass(frozen=True)
class OMReviewedAnalyticExpressionWrapperBindingSpec:
    """Explicit source data for one reviewed analytic wrapper binding."""

    artifact_metadata: Mapping[str, Any]
    x9_review_metadata: Mapping[str, Any]
    x10_runtime_smoke_metadata: Mapping[str, Any] | None = None
    case_id: str = "reviewed_analytic_wrapper"
    output_alias: str | None = None
    working_directory: str | Path | None = None
    result_file_stem: str | None = None
    runtime_smoke_required: bool = False
    require_class_exists: bool = True
    query_variable_metadata: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        artifact_metadata = _require_mapping(
            self.artifact_metadata,
            "artifact_metadata",
        )
        x9_review_metadata = _require_mapping(
            self.x9_review_metadata,
            "x9_review_metadata",
        )
        x10_runtime_smoke_metadata = (
            None
            if self.x10_runtime_smoke_metadata is None
            else _require_mapping(
                self.x10_runtime_smoke_metadata,
                "x10_runtime_smoke_metadata",
            )
        )
        case_id = _require_non_empty_text(self.case_id, "case_id")
        output_alias = (
            None
            if self.output_alias is None
            else _require_non_empty_text(self.output_alias, "output_alias")
        )
        working_directory = (
            None
            if self.working_directory is None
            else Path(self.working_directory)
        )
        result_file_stem = (
            None
            if self.result_file_stem is None
            else _require_non_empty_text(self.result_file_stem, "result_file_stem")
        )

        object.__setattr__(
            self,
            "artifact_metadata",
            MappingProxyType(dict(artifact_metadata)),
        )
        object.__setattr__(
            self,
            "x9_review_metadata",
            MappingProxyType(dict(x9_review_metadata)),
        )
        object.__setattr__(
            self,
            "x10_runtime_smoke_metadata",
            None
            if x10_runtime_smoke_metadata is None
            else MappingProxyType(dict(x10_runtime_smoke_metadata)),
        )
        object.__setattr__(self, "case_id", case_id)
        object.__setattr__(self, "output_alias", output_alias)
        object.__setattr__(self, "working_directory", working_directory)
        object.__setattr__(self, "result_file_stem", result_file_stem)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(
            self,
            "provenance",
            MappingProxyType(dict(self.provenance)),
        )


@dataclass(frozen=True)
class OMReviewedAnalyticExpressionWrapperBinding:
    """Prepared Direct OM binding for a reviewed analytic wrapper artifact."""

    spec: OMReviewedAnalyticExpressionWrapperBindingSpec
    case: OMExternalCaseSpec
    request: OMSimulationRequest
    binding_metadata: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "binding_metadata",
            MappingProxyType(dict(self.binding_metadata)),
        )

    def to_metadata(self) -> dict[str, Any]:
        """Return deterministic JSON-like binding metadata."""

        return dict(self.binding_metadata)


def prepare_reviewed_analytic_expression_wrapper_binding(
    spec: OMReviewedAnalyticExpressionWrapperBindingSpec,
) -> OMReviewedAnalyticExpressionWrapperBinding:
    """Validate reviewed wrapper metadata and prepare a Direct OM request."""

    if not isinstance(spec, OMReviewedAnalyticExpressionWrapperBindingSpec):
        raise OMExpressionWrapperBindingError(
            "spec must be an OMReviewedAnalyticExpressionWrapperBindingSpec"
        )

    validated = _validate_reviewed_bundle(spec)
    output_alias = spec.output_alias or validated.output_variable
    variable = OMVariableRequest(
        name=validated.output_variable,
        alias=output_alias,
        unit=validated.output_unit,
        unit_source="request",
        role="output",
        required=True,
        provenance={
            "phase": EXPRESSION_WRAPPER_BINDING_PHASE,
            "binding_version": EXPRESSION_WRAPPER_BINDING_VERSION,
            "expected_source": "X9 table_values",
            "generated_wrapper_registered": False,
        },
    )
    binding_metadata = _binding_metadata(
        spec,
        validated,
        output_alias=output_alias,
    )
    case = OMExternalCaseSpec(
        case_id=spec.case_id,
        modelica_class=validated.wrapper_class,
        variables=(variable,),
        start_time=validated.modelica_time_values[0],
        stop_time=validated.modelica_time_values[-1],
        output_times=validated.modelica_time_values,
        time_unit=validated.modelica_time_unit,
        working_directory=spec.working_directory,
        result_file_stem=spec.result_file_stem,
        cybsim_package=validated.wrapper_source_path,
        load_cybsim=True,
        require_class_exists=spec.require_class_exists,
        query_variable_metadata=spec.query_variable_metadata,
        use_modelica_default_units=False,
        label=spec.case_id,
        metadata={
            **dict(spec.metadata),
            "reviewed_analytic_wrapper_binding": binding_metadata,
        },
        provenance={
            **dict(spec.provenance),
            "reviewed_analytic_wrapper_binding": binding_metadata,
        },
    )
    request = om_external_case_to_request(case)
    return OMReviewedAnalyticExpressionWrapperBinding(
        spec=spec,
        case=case,
        request=request,
        binding_metadata=binding_metadata,
    )


@dataclass(frozen=True)
class _ValidatedBundle:
    wrapper_class: str
    output_variable: str
    output_unit: str
    source_time_unit: str
    modelica_time_unit: str
    modelica_time_values: tuple[float, ...]
    expected_values: tuple[float, ...]
    wrapper_source_path: Path
    manifest_path: Path
    checksum_sha256: str
    runtime_smoke_status: str


def _validate_reviewed_bundle(
    spec: OMReviewedAnalyticExpressionWrapperBindingSpec,
) -> _ValidatedBundle:
    artifact = dict(spec.artifact_metadata)
    review = dict(spec.x9_review_metadata)
    source_spec = _require_mapping(artifact.get("source_spec"), "artifact.source_spec")

    _require_true(artifact.get("generated_wrapper"), "artifact.generated_wrapper")
    _require_true(
        artifact.get("generated_modelica_source"),
        "artifact.generated_modelica_source",
    )
    _require_false(
        artifact.get("modelica_source_modified"),
        "artifact.modelica_source_modified",
    )

    wrapper_class = _require_matching_text(
        source_spec.get("wrapper_class"),
        review.get("wrapper_class"),
        "wrapper_class",
    )
    output_variable = _require_non_empty_text(
        source_spec.get("output_variable"),
        "artifact.source_spec.output_variable",
    )
    source_time_unit = _require_matching_text(
        source_spec.get("source_time_unit"),
        review.get("source_time_unit"),
        "source_time_unit",
    )
    modelica_time_unit = _require_matching_text(
        source_spec.get("modelica_time_unit"),
        review.get("modelica_time_unit"),
        "modelica_time_unit",
    )
    _require_matching_number(
        source_spec.get("time_scale_to_source"),
        review.get("time_scale_to_source"),
        "time_scale_to_source",
    )
    _require_matching_mapping(
        source_spec.get("quantity_unit_factors"),
        review.get("quantity_unit_factors"),
        "quantity_unit_factors",
    )
    output_unit = _require_non_empty_text(review.get("output_unit"), "output_unit")

    if review.get("phase") != "External Layer vNext Phase X9":
        raise OMExpressionWrapperBindingError("x9_review_metadata must be a Phase X9 report")
    _require_true(review.get("passed"), "x9_review_metadata.passed")
    _require_true(
        review.get("validation_artifact_only"),
        "x9_review_metadata.validation_artifact_only",
    )
    _require_false(
        review.get("generated_wrapper_registered"),
        "x9_review_metadata.generated_wrapper_registered",
    )
    _require_false(
        review.get("backend_runtime_invoked"),
        "x9_review_metadata.backend_runtime_invoked",
    )
    _require_false(
        review.get("modelica_source_modified"),
        "x9_review_metadata.modelica_source_modified",
    )

    modelica_time_values = _finite_float_tuple(
        review.get("modelica_time_values"),
        "x9_review_metadata.modelica_time_values",
    )
    expected_values = _finite_float_tuple(
        review.get("table_values"),
        "x9_review_metadata.table_values",
    )
    analytic_values = _finite_float_tuple(
        review.get("analytic_values"),
        "x9_review_metadata.analytic_values",
    )
    if len(modelica_time_values) != len(expected_values) or len(expected_values) != len(analytic_values):
        raise OMExpressionWrapperBindingError(
            "X9 review modelica_time_values, table_values, and analytic_values "
            "must have the same length"
        )
    if not modelica_time_values:
        raise OMExpressionWrapperBindingError("X9 review grid must not be empty")

    wrapper_source_path = _require_existing_file(
        artifact.get("wrapper_source_path"),
        "artifact.wrapper_source_path",
    )
    manifest_path = _require_existing_file(
        artifact.get("manifest_path"),
        "artifact.manifest_path",
    )
    checksum_sha256 = _require_non_empty_text(
        artifact.get("checksum_sha256"),
        "artifact.checksum_sha256",
    )
    _validate_artifact_files(
        artifact,
        source_spec=source_spec,
        wrapper_source_path=wrapper_source_path,
        manifest_path=manifest_path,
        checksum_sha256=checksum_sha256,
        wrapper_class=wrapper_class,
    )
    runtime_smoke_status = _validate_x10_runtime_smoke(
        spec.x10_runtime_smoke_metadata,
        artifact=artifact,
        review=review,
        wrapper_class=wrapper_class,
        output_variable=output_variable,
        output_unit=output_unit,
        expected_values=expected_values,
        runtime_smoke_required=spec.runtime_smoke_required,
    )
    return _ValidatedBundle(
        wrapper_class=wrapper_class,
        output_variable=output_variable,
        output_unit=output_unit,
        source_time_unit=source_time_unit,
        modelica_time_unit=modelica_time_unit,
        modelica_time_values=modelica_time_values,
        expected_values=expected_values,
        wrapper_source_path=wrapper_source_path,
        manifest_path=manifest_path,
        checksum_sha256=checksum_sha256,
        runtime_smoke_status=runtime_smoke_status,
    )


def _validate_artifact_files(
    artifact: Mapping[str, Any],
    *,
    source_spec: Mapping[str, Any],
    wrapper_source_path: Path,
    manifest_path: Path,
    checksum_sha256: str,
    wrapper_class: str,
) -> None:
    actual_checksum = hashlib.sha256(wrapper_source_path.read_bytes()).hexdigest()
    if actual_checksum != checksum_sha256:
        raise OMExpressionWrapperBindingError(
            "artifact.checksum_sha256 does not match wrapper_source_path content"
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OMExpressionWrapperBindingError(
            f"artifact.manifest_path must contain JSON manifest metadata: {exc}"
        ) from exc
    if not isinstance(manifest, Mapping):
        raise OMExpressionWrapperBindingError("artifact manifest must be a mapping")
    if manifest.get("checksum_sha256") != checksum_sha256:
        raise OMExpressionWrapperBindingError(
            "artifact manifest checksum does not match artifact metadata"
        )
    manifest_source_spec = _require_mapping(
        manifest.get("source_spec"),
        "artifact manifest source_spec",
    )
    if manifest_source_spec.get("wrapper_class") != wrapper_class:
        raise OMExpressionWrapperBindingError(
            "artifact manifest wrapper_class does not match X9 review"
        )
    if manifest_source_spec.get("output_variable") != source_spec.get("output_variable"):
        raise OMExpressionWrapperBindingError(
            "artifact manifest output_variable does not match artifact metadata"
        )
    manifest_path_value = manifest.get("wrapper_source_path")
    if manifest_path_value is not None:
        manifest_wrapper_path = Path(str(manifest_path_value)).expanduser()
        try:
            if manifest_wrapper_path.resolve(strict=False) != wrapper_source_path.resolve(strict=False):
                raise OMExpressionWrapperBindingError(
                    "artifact manifest wrapper_source_path does not match artifact metadata"
                )
        except OSError as exc:
            raise OMExpressionWrapperBindingError(
                f"could not resolve artifact manifest wrapper_source_path: {exc}"
            ) from exc
    if artifact.get("generator_version") != manifest.get("generator_version"):
        raise OMExpressionWrapperBindingError(
            "artifact generator_version does not match manifest"
        )


def _validate_x10_runtime_smoke(
    metadata: Mapping[str, Any] | None,
    *,
    artifact: Mapping[str, Any],
    review: Mapping[str, Any],
    wrapper_class: str,
    output_variable: str,
    output_unit: str,
    expected_values: Sequence[float],
    runtime_smoke_required: bool,
) -> str:
    if metadata is None:
        if runtime_smoke_required:
            raise OMExpressionWrapperBindingError(
                "runtime_smoke_required=True requires X10 runtime smoke metadata"
            )
        return "not_provided"
    x10 = dict(metadata)
    if x10.get("phase") != "External Layer vNext Phase X10":
        raise OMExpressionWrapperBindingError(
            "x10_runtime_smoke_metadata must be a Phase X10 report"
        )
    status = _require_non_empty_text(x10.get("status"), "x10_runtime_smoke.status")
    if status not in {"passed", "skipped"}:
        raise OMExpressionWrapperBindingError(
            "x10_runtime_smoke.status must be 'passed' or 'skipped'"
        )
    if runtime_smoke_required and status != "passed":
        raise OMExpressionWrapperBindingError(
            "runtime_smoke_required=True requires a passed X10 runtime smoke"
        )
    _require_true(x10.get("runtime_smoke_optional"), "x10.runtime_smoke_optional")
    _require_true(x10.get("x9_review_passed"), "x10.x9_review_passed")
    _require_false(
        x10.get("generated_wrapper_registered"),
        "x10.generated_wrapper_registered",
    )
    _require_false(
        x10.get("experimentspec_runtime_changed"),
        "x10.experimentspec_runtime_changed",
    )
    _require_false(x10.get("modelica_source_modified"), "x10.modelica_source_modified")
    _require_matching_text(x10.get("wrapper_model"), wrapper_class, "x10.wrapper_model")
    _require_matching_text(
        x10.get("output_variable"),
        output_variable,
        "x10.output_variable",
    )
    _require_matching_text(x10.get("output_unit"), output_unit, "x10.output_unit")
    if "artifact" in x10:
        x10_artifact = _require_mapping(x10.get("artifact"), "x10.artifact")
        _require_matching_text(
            x10_artifact.get("checksum_sha256"),
            artifact.get("checksum_sha256"),
            "x10.artifact.checksum_sha256",
        )
        _require_matching_text(
            x10_artifact.get("wrapper_source_path"),
            artifact.get("wrapper_source_path"),
            "x10.artifact.wrapper_source_path",
        )
    if "x9_review" in x10:
        x10_review = _require_mapping(x10.get("x9_review"), "x10.x9_review")
        _require_matching_text(
            x10_review.get("wrapper_class"),
            review.get("wrapper_class"),
            "x10.x9_review.wrapper_class",
        )
        _require_matching_text(
            x10_review.get("sample_id"),
            review.get("sample_id"),
            "x10.x9_review.sample_id",
        )
        _require_true(x10_review.get("passed"), "x10.x9_review.passed")
    runtime = _require_mapping(x10.get("runtime"), "x10.runtime")
    runtime_expected_values = _finite_float_tuple(
        runtime.get("expected_values"),
        "x10.runtime.expected_values",
        allow_empty=status == "skipped",
    )
    if runtime_expected_values:
        _require_matching_float_tuple(
            runtime_expected_values,
            tuple(expected_values),
            "x10.runtime.expected_values",
        )
    if status == "passed":
        _require_true(
            x10.get("runtime_output_matched_x9"),
            "x10.runtime_output_matched_x9",
        )
        absolute_tolerance = _finite_float(
            runtime.get("absolute_tolerance"),
            "x10.runtime.absolute_tolerance",
        )
        relative_tolerance = _finite_float(
            runtime.get("relative_tolerance"),
            "x10.runtime.relative_tolerance",
        )
        runtime_values = _finite_float_tuple(
            runtime.get("runtime_values"),
            "x10.runtime.runtime_values",
        )
        _require_within_tolerance(
            runtime_values,
            tuple(expected_values),
            "x10.runtime.runtime_values",
            absolute_tolerance=absolute_tolerance,
            relative_tolerance=relative_tolerance,
        )
    return status


def _binding_metadata(
    spec: OMReviewedAnalyticExpressionWrapperBindingSpec,
    bundle: _ValidatedBundle,
    *,
    output_alias: str,
) -> dict[str, Any]:
    runtime_smoke_metadata = (
        None
        if spec.x10_runtime_smoke_metadata is None
        else dict(spec.x10_runtime_smoke_metadata)
    )
    return {
        "binding_version": EXPRESSION_WRAPPER_BINDING_VERSION,
        "phase": EXPRESSION_WRAPPER_BINDING_PHASE,
        "fake_first_binding_contract": True,
        "direct_om_case_prepared": True,
        "direct_om_request_prepared": True,
        "backend_runtime_invoked": False,
        "generated_wrapper_registered": False,
        "experimentspec_runtime_changed": False,
        "modelica_source_modified": False,
        "wrapper_class": bundle.wrapper_class,
        "wrapper_source_path": bundle.wrapper_source_path.as_posix(),
        "manifest_path": bundle.manifest_path.as_posix(),
        "checksum_sha256": bundle.checksum_sha256,
        "output_variable": bundle.output_variable,
        "output_alias": output_alias,
        "output_unit": bundle.output_unit,
        "source_time_unit": bundle.source_time_unit,
        "modelica_time_unit": bundle.modelica_time_unit,
        "modelica_time_values": list(bundle.modelica_time_values),
        "expected_values": list(bundle.expected_values),
        "runtime_smoke_status": bundle.runtime_smoke_status,
        "runtime_smoke_required": bool(spec.runtime_smoke_required),
        "generated_package_load_policy": "OMSimulationRequest.cybsim_package",
        "artifact": dict(spec.artifact_metadata),
        "x9_review": dict(spec.x9_review_metadata),
        "x10_runtime_smoke": runtime_smoke_metadata,
        "provenance": dict(spec.provenance),
    }


def _require_mapping(value: object, field_name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise OMExpressionWrapperBindingError(f"{field_name} must be a mapping")
    return value


def _require_non_empty_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OMExpressionWrapperBindingError(
            f"{field_name} must be a non-empty string"
        )
    return value.strip()


def _require_true(value: object, field_name: str) -> None:
    if value is not True:
        raise OMExpressionWrapperBindingError(f"{field_name} must be true")


def _require_false(value: object, field_name: str) -> None:
    if value is not False:
        raise OMExpressionWrapperBindingError(f"{field_name} must be false")


def _require_matching_text(left: object, right: object, field_name: str) -> str:
    left_text = _require_non_empty_text(left, field_name)
    right_text = _require_non_empty_text(right, field_name)
    if left_text != right_text:
        raise OMExpressionWrapperBindingError(
            f"{field_name} mismatch: {left_text!r} != {right_text!r}"
        )
    return left_text


def _require_matching_number(left: object, right: object, field_name: str) -> float:
    left_number = _finite_float(left, field_name)
    right_number = _finite_float(right, field_name)
    if abs(left_number - right_number) > max(1e-15, abs(right_number) * 1e-12):
        raise OMExpressionWrapperBindingError(
            f"{field_name} mismatch: {left_number!r} != {right_number!r}"
        )
    return left_number


def _require_matching_mapping(left: object, right: object, field_name: str) -> None:
    left_mapping = dict(_require_mapping(left, field_name))
    right_mapping = dict(_require_mapping(right, field_name))
    if left_mapping != right_mapping:
        raise OMExpressionWrapperBindingError(
            f"{field_name} mismatch between artifact and X9 review"
        )


def _require_existing_file(value: object, field_name: str) -> Path:
    text = _require_non_empty_text(value, field_name)
    path = Path(text).expanduser().resolve(strict=False)
    if not path.is_file():
        raise OMExpressionWrapperBindingError(f"{field_name} file not found: {path}")
    return path


def _finite_float(value: object, field_name: str) -> float:
    if isinstance(value, bool):
        raise OMExpressionWrapperBindingError(f"{field_name} must be numeric")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise OMExpressionWrapperBindingError(f"{field_name} must be numeric") from exc
    if not isfinite(number):
        raise OMExpressionWrapperBindingError(f"{field_name} must be finite")
    return number


def _finite_float_tuple(
    value: object,
    field_name: str,
    *,
    allow_empty: bool = False,
) -> tuple[float, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise OMExpressionWrapperBindingError(
            f"{field_name} must be a sequence of finite numbers"
        )
    result = tuple(_finite_float(item, field_name) for item in value)
    if not result and not allow_empty:
        raise OMExpressionWrapperBindingError(f"{field_name} must not be empty")
    return result


def _require_matching_float_tuple(
    left: Sequence[float],
    right: Sequence[float],
    field_name: str,
) -> None:
    if len(left) != len(right):
        raise OMExpressionWrapperBindingError(
            f"{field_name} length mismatch: {len(left)} != {len(right)}"
        )
    for index, (left_value, right_value) in enumerate(zip(left, right, strict=True)):
        if abs(left_value - right_value) > max(1e-12, abs(right_value) * 1e-12):
            raise OMExpressionWrapperBindingError(
                f"{field_name} mismatch at index {index}: "
                f"{left_value!r} != {right_value!r}"
            )


def _require_within_tolerance(
    left: Sequence[float],
    right: Sequence[float],
    field_name: str,
    *,
    absolute_tolerance: float,
    relative_tolerance: float,
) -> None:
    if absolute_tolerance < 0.0 or relative_tolerance < 0.0:
        raise OMExpressionWrapperBindingError(
            f"{field_name} tolerances must be non-negative"
        )
    if len(left) != len(right):
        raise OMExpressionWrapperBindingError(
            f"{field_name} length mismatch: {len(left)} != {len(right)}"
        )
    for index, (left_value, right_value) in enumerate(zip(left, right, strict=True)):
        tolerance = absolute_tolerance + relative_tolerance * max(
            abs(left_value),
            abs(right_value),
        )
        if abs(left_value - right_value) > tolerance:
            raise OMExpressionWrapperBindingError(
                f"{field_name} exceeds tolerance at index {index}: "
                f"{left_value!r} != {right_value!r}"
            )


__all__ = [
    "EXPRESSION_WRAPPER_BINDING_VERSION",
    "OMExpressionWrapperBindingError",
    "OMReviewedAnalyticExpressionWrapperBinding",
    "OMReviewedAnalyticExpressionWrapperBindingSpec",
    "prepare_reviewed_analytic_expression_wrapper_binding",
]

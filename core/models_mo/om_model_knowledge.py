"""Inert CybSim/OpenModelica model knowledge descriptors.

This module records fixture-backed model facts and capability diagnostics. It
does not execute OpenModelica, generate Modelica source, or bind
``.experimentspec`` declarations to runtime requests.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal

from .om_wrapper_registry import (
    COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
    COMBITIMETABLE_SMOKE_WRAPPER_SOURCE,
    COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
    OMWrapperRegistry,
)

OMEvidenceSource = Literal[
    "manual_fixture",
    "cybsim_source",
    "wrapper_registry",
    "tutorial_report",
    "runtime_smoke",
    "openmodelica_metadata_probe",
    "generated_wrapper_review",
    "user_asserted",
]
OMKnowledgeConfidence = Literal[
    "declared",
    "fixture_tested",
    "runtime_observed",
    "unsupported_observed",
    "unknown",
]
OMModelSourceFamily = Literal[
    "cybsim_source",
    "repo_wrapper",
    "generated_artifact",
    "external_package",
    "unknown",
]
OMSourceOwnership = Literal[
    "external_cybsim_checkout",
    "repository_source",
    "caller_generated_artifact",
    "external_caller_package",
    "unknown",
]
OMVariableRole = Literal[
    "parameter",
    "start_value",
    "variable",
    "input",
    "connector",
    "output",
    "operating_input",
    "result",
    "local",
    "unknown",
]
OMUnitSource = Literal[
    "request",
    "openmodelica",
    "modelica_si_default",
    "fixture",
    "cybsim_source",
    "unknown",
]
OMCapabilityKind = Literal[
    "scalar_parameter_override",
    "start_value_override",
    "explicit_table_file_wrapper",
    "reviewed_generated_wrapper_candidate",
    "unsupported_dynamic_target",
    "source_observed_value",
    "unknown",
]
OMBindingFamily = Literal[
    "direct_scalar_override",
    "explicit_wrapper",
    "future_reviewed_generated_wrapper",
    "none",
    "unknown",
]

_SUPPORTED_EVIDENCE_SOURCES: frozenset[str] = frozenset(
    {
        "manual_fixture",
        "cybsim_source",
        "wrapper_registry",
        "tutorial_report",
        "runtime_smoke",
        "openmodelica_metadata_probe",
        "generated_wrapper_review",
        "user_asserted",
    }
)
_SUPPORTED_CONFIDENCE: frozenset[str] = frozenset(
    {
        "declared",
        "fixture_tested",
        "runtime_observed",
        "unsupported_observed",
        "unknown",
    }
)
_SUPPORTED_SOURCE_FAMILIES: frozenset[str] = frozenset(
    {
        "cybsim_source",
        "repo_wrapper",
        "generated_artifact",
        "external_package",
        "unknown",
    }
)
_SUPPORTED_SOURCE_OWNERSHIP: frozenset[str] = frozenset(
    {
        "external_cybsim_checkout",
        "repository_source",
        "caller_generated_artifact",
        "external_caller_package",
        "unknown",
    }
)
_SUPPORTED_VARIABLE_ROLES: frozenset[str] = frozenset(
    {
        "parameter",
        "start_value",
        "variable",
        "input",
        "connector",
        "output",
        "operating_input",
        "result",
        "local",
        "unknown",
    }
)
_SUPPORTED_UNIT_SOURCES: frozenset[str] = frozenset(
    {
        "request",
        "openmodelica",
        "modelica_si_default",
        "fixture",
        "cybsim_source",
        "unknown",
    }
)
_SUPPORTED_CAPABILITY_KINDS: frozenset[str] = frozenset(
    {
        "scalar_parameter_override",
        "start_value_override",
        "explicit_table_file_wrapper",
        "reviewed_generated_wrapper_candidate",
        "unsupported_dynamic_target",
        "source_observed_value",
        "unknown",
    }
)
_SUPPORTED_BINDING_FAMILIES: frozenset[str] = frozenset(
    {
        "direct_scalar_override",
        "explicit_wrapper",
        "future_reviewed_generated_wrapper",
        "none",
        "unknown",
    }
)

_MODELICA_REFERENCE = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$"
)
_MODELICA_VARIABLE_REFERENCE = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*(?:\[[A-Za-z0-9_.]+])?"
    r"(?:\.[A-Za-z_][A-Za-z0-9_]*(?:\[[A-Za-z0-9_.]+])?)*$"
)

BICMPK_DESCRIPTOR_ID = "cybsim.pkmetricsone.bicmpk"
BICMPK_MODELICA_CLASS = "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
BICMPK_SOURCE_PATH = Path("CybSim/UseCases/Papers/PBPK/PKmetricsOne.mo")
BICMPK_SOURCE_SHA256 = (
    "ba4cf9b55f10e8e94d1ad101b1840397e3e37552232edbecd1caeb02aad8fe06"
)
BICMPK_SCALAR_DOSE_TARGET = "desk.Dose.m"
BICMPK_SOURCE_DOSE_VALUE = "desk.Dose.oV"
BICMPK_UNSUPPORTED_DYNAMIC_DOSE_TARGET = "desk.Dose.miV"

COMBITIMETABLE_SMOKE_DESCRIPTOR_ID = "repo.combitimetable_smoke.table_signal"
COMBITIMETABLE_SMOKE_SOURCE_SHA256 = (
    "f5f4ffef507a0406f8e2b036b3f46a3ac2547983917ac9afa3ca1e7e359a2e16"
)


class OMModelKnowledgeError(ValueError):
    """Raised when an OpenModelica model knowledge descriptor is invalid."""


@dataclass(frozen=True)
class OMEvidenceRecord:
    """Source and confidence for one model-knowledge claim."""

    source: OMEvidenceSource
    confidence: OMKnowledgeConfidence
    summary: str
    source_path: str | Path | None = None
    source_reference: str | None = None
    details: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        source = _require_supported(
            self.source,
            supported=_SUPPORTED_EVIDENCE_SOURCES,
            field_name="source",
        )
        confidence = _require_supported(
            self.confidence,
            supported=_SUPPORTED_CONFIDENCE,
            field_name="confidence",
        )
        summary = _require_non_empty_text(self.summary, "summary")
        source_path = _optional_relative_source_path(self.source_path, "source_path")
        source_reference = (
            None
            if self.source_reference is None
            else _require_non_empty_text(self.source_reference, "source_reference")
        )
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "confidence", confidence)
        object.__setattr__(self, "summary", summary)
        object.__setattr__(self, "source_path", source_path)
        object.__setattr__(self, "source_reference", source_reference)
        object.__setattr__(self, "details", MappingProxyType(dict(self.details)))

    def to_metadata(self) -> dict[str, Any]:
        """Return a JSON-like representation."""

        return {
            "source": self.source,
            "confidence": self.confidence,
            "summary": self.summary,
            "source_path": None
            if self.source_path is None
            else self.source_path.as_posix(),
            "source_reference": self.source_reference,
            "details": dict(self.details),
        }


@dataclass(frozen=True)
class OMModelIdentity:
    """Identity and source ownership for one Modelica class."""

    modelica_class: str
    source_family: OMModelSourceFamily
    source_ownership: OMSourceOwnership
    schema_version: str = "om-model-knowledge-v1"
    display_label: str | None = None
    source_path: str | Path | None = None
    source_hash: str | None = None
    evidence: Sequence[OMEvidenceRecord] = ()

    def __post_init__(self) -> None:
        modelica_class = _require_modelica_reference(
            self.modelica_class,
            "modelica_class",
        )
        source_family = _require_supported(
            self.source_family,
            supported=_SUPPORTED_SOURCE_FAMILIES,
            field_name="source_family",
        )
        source_ownership = _require_supported(
            self.source_ownership,
            supported=_SUPPORTED_SOURCE_OWNERSHIP,
            field_name="source_ownership",
        )
        schema_version = _require_safe_id(self.schema_version, "schema_version")
        display_label = (
            None
            if self.display_label is None
            else _require_non_empty_text(self.display_label, "display_label")
        )
        source_path = _optional_relative_source_path(self.source_path, "source_path")
        source_hash = _optional_sha256(self.source_hash, "source_hash")
        evidence = _coerce_evidence(self.evidence)
        object.__setattr__(self, "modelica_class", modelica_class)
        object.__setattr__(self, "source_family", source_family)
        object.__setattr__(self, "source_ownership", source_ownership)
        object.__setattr__(self, "schema_version", schema_version)
        object.__setattr__(self, "display_label", display_label)
        object.__setattr__(self, "source_path", source_path)
        object.__setattr__(self, "source_hash", source_hash)
        object.__setattr__(self, "evidence", evidence)

    def to_metadata(self) -> dict[str, Any]:
        """Return a JSON-like representation."""

        return {
            "modelica_class": self.modelica_class,
            "display_label": self.display_label,
            "source_family": self.source_family,
            "source_ownership": self.source_ownership,
            "schema_version": self.schema_version,
            "source_path": None
            if self.source_path is None
            else self.source_path.as_posix(),
            "source_hash": self.source_hash,
            "evidence": [record.to_metadata() for record in self.evidence],
        }


@dataclass(frozen=True)
class OMModelVariableDescriptor:
    """Known variable, parameter, connector, or result reference."""

    name: str
    role: OMVariableRole
    unit: str | None = None
    unit_source: OMUnitSource = "unknown"
    description: str | None = None
    aliases: Sequence[str] = ()
    evidence: Sequence[OMEvidenceRecord] = ()

    def __post_init__(self) -> None:
        name = _require_modelica_variable_reference(self.name, "name")
        role = _require_supported(
            self.role,
            supported=_SUPPORTED_VARIABLE_ROLES,
            field_name="role",
        )
        unit = None if self.unit is None else _require_non_empty_text(self.unit, "unit")
        unit_source = _require_supported(
            self.unit_source,
            supported=_SUPPORTED_UNIT_SOURCES,
            field_name="unit_source",
        )
        description = (
            None
            if self.description is None
            else _require_non_empty_text(self.description, "description")
        )
        aliases = _coerce_text_tuple(self.aliases, "aliases")
        evidence = _coerce_evidence(self.evidence)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "role", role)
        object.__setattr__(self, "unit", unit)
        object.__setattr__(self, "unit_source", unit_source)
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "aliases", aliases)
        object.__setattr__(self, "evidence", evidence)

    def to_metadata(self) -> dict[str, Any]:
        """Return a JSON-like representation."""

        return {
            "name": self.name,
            "role": self.role,
            "unit": self.unit,
            "unit_source": self.unit_source,
            "description": self.description,
            "aliases": list(self.aliases),
            "evidence": [record.to_metadata() for record in self.evidence],
        }


@dataclass(frozen=True)
class OMWrapperCapabilityRef:
    """Reference from model knowledge to an inert wrapper-registry spec."""

    wrapper_spec_id: str
    target_input: str
    binding_kind: str
    wrapper_class: str | None = None
    simulated_modelica_class: str | None = None
    runtime_ready: bool | None = None
    evidence: Sequence[OMEvidenceRecord] = ()

    def __post_init__(self) -> None:
        wrapper_spec_id = _require_safe_id(self.wrapper_spec_id, "wrapper_spec_id")
        target_input = _require_modelica_variable_reference(
            self.target_input,
            "target_input",
        )
        binding_kind = _require_non_empty_text(self.binding_kind, "binding_kind")
        wrapper_class = _optional_modelica_reference(self.wrapper_class, "wrapper_class")
        simulated_modelica_class = _optional_modelica_reference(
            self.simulated_modelica_class,
            "simulated_modelica_class",
        )
        if self.runtime_ready is not None and not isinstance(self.runtime_ready, bool):
            raise OMModelKnowledgeError("runtime_ready must be bool or None")
        evidence = _coerce_evidence(self.evidence)
        object.__setattr__(self, "wrapper_spec_id", wrapper_spec_id)
        object.__setattr__(self, "target_input", target_input)
        object.__setattr__(self, "binding_kind", binding_kind)
        object.__setattr__(self, "wrapper_class", wrapper_class)
        object.__setattr__(
            self,
            "simulated_modelica_class",
            simulated_modelica_class,
        )
        object.__setattr__(self, "evidence", evidence)

    def to_metadata(self) -> dict[str, Any]:
        """Return a JSON-like representation."""

        return {
            "wrapper_spec_id": self.wrapper_spec_id,
            "target_input": self.target_input,
            "binding_kind": self.binding_kind,
            "wrapper_class": self.wrapper_class,
            "simulated_modelica_class": self.simulated_modelica_class,
            "runtime_ready": self.runtime_ready,
            "evidence": [record.to_metadata() for record in self.evidence],
        }


@dataclass(frozen=True)
class OMUnsupportedTargetDiagnostic:
    """Diagnostic for a known or inferred unsupported/unknown target."""

    target: str
    diagnostic: str
    confidence: OMKnowledgeConfidence = "unknown"
    evidence: Sequence[OMEvidenceRecord] = ()

    def __post_init__(self) -> None:
        target = _require_modelica_variable_reference(self.target, "target")
        diagnostic = _require_non_empty_text(self.diagnostic, "diagnostic")
        confidence = _require_supported(
            self.confidence,
            supported=_SUPPORTED_CONFIDENCE,
            field_name="confidence",
        )
        evidence = _coerce_evidence(self.evidence)
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "diagnostic", diagnostic)
        object.__setattr__(self, "confidence", confidence)
        object.__setattr__(self, "evidence", evidence)

    def to_metadata(self) -> dict[str, Any]:
        """Return a JSON-like representation."""

        return {
            "target": self.target,
            "diagnostic": self.diagnostic,
            "confidence": self.confidence,
            "evidence": [record.to_metadata() for record in self.evidence],
        }


@dataclass(frozen=True)
class OMModelTargetCapability:
    """Known capability or limitation for one model target."""

    target: str
    capability_kind: OMCapabilityKind
    binding_family: OMBindingFamily = "unknown"
    runtime_ready: bool | None = None
    wrapper_spec_id: str | None = None
    generated_wrapper_eligible: bool = False
    diagnostic: str | None = None
    unit: str | None = None
    unit_source: OMUnitSource = "unknown"
    evidence: Sequence[OMEvidenceRecord] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        target = _require_modelica_variable_reference(self.target, "target")
        capability_kind = _require_supported(
            self.capability_kind,
            supported=_SUPPORTED_CAPABILITY_KINDS,
            field_name="capability_kind",
        )
        binding_family = _require_supported(
            self.binding_family,
            supported=_SUPPORTED_BINDING_FAMILIES,
            field_name="binding_family",
        )
        if self.runtime_ready is not None and not isinstance(self.runtime_ready, bool):
            raise OMModelKnowledgeError("runtime_ready must be bool or None")
        wrapper_spec_id = (
            None
            if self.wrapper_spec_id is None
            else _require_safe_id(self.wrapper_spec_id, "wrapper_spec_id")
        )
        if not isinstance(self.generated_wrapper_eligible, bool):
            raise OMModelKnowledgeError(
                "generated_wrapper_eligible must be a boolean"
            )
        diagnostic = (
            None
            if self.diagnostic is None
            else _require_non_empty_text(self.diagnostic, "diagnostic")
        )
        unit = None if self.unit is None else _require_non_empty_text(self.unit, "unit")
        unit_source = _require_supported(
            self.unit_source,
            supported=_SUPPORTED_UNIT_SOURCES,
            field_name="unit_source",
        )
        evidence = _coerce_evidence(self.evidence)

        if capability_kind == "explicit_table_file_wrapper" and wrapper_spec_id is None:
            raise OMModelKnowledgeError(
                "explicit table-file wrapper capabilities require wrapper_spec_id"
            )
        if capability_kind == "unsupported_dynamic_target":
            if self.runtime_ready is not False:
                raise OMModelKnowledgeError(
                    "unsupported dynamic target capabilities require runtime_ready=False"
                )
            if diagnostic is None:
                raise OMModelKnowledgeError(
                    "unsupported dynamic target capabilities require diagnostic"
                )
        if capability_kind == "reviewed_generated_wrapper_candidate":
            if self.runtime_ready is True:
                raise OMModelKnowledgeError(
                    "generated-wrapper candidates must not be runtime-ready bindings"
                )
            if not self.generated_wrapper_eligible:
                raise OMModelKnowledgeError(
                    "generated-wrapper candidates require generated_wrapper_eligible=True"
                )
        if capability_kind in {"source_observed_value", "unknown"}:
            if self.runtime_ready is True:
                raise OMModelKnowledgeError(
                    f"{capability_kind} capabilities must not be runtime-ready"
                )
            if binding_family != "none" and capability_kind == "source_observed_value":
                raise OMModelKnowledgeError(
                    "source-observed values must not declare a runtime binding family"
                )

        object.__setattr__(self, "target", target)
        object.__setattr__(self, "capability_kind", capability_kind)
        object.__setattr__(self, "binding_family", binding_family)
        object.__setattr__(self, "wrapper_spec_id", wrapper_spec_id)
        object.__setattr__(self, "diagnostic", diagnostic)
        object.__setattr__(self, "unit", unit)
        object.__setattr__(self, "unit_source", unit_source)
        object.__setattr__(self, "evidence", evidence)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def is_runtime_binding_capability(self) -> bool:
        """Whether this capability is ready to bind a concrete runtime route."""

        return self.runtime_ready is True and self.capability_kind in {
            "scalar_parameter_override",
            "start_value_override",
            "explicit_table_file_wrapper",
        }

    def to_metadata(self) -> dict[str, Any]:
        """Return a JSON-like representation."""

        return {
            "target": self.target,
            "capability_kind": self.capability_kind,
            "binding_family": self.binding_family,
            "runtime_ready": self.runtime_ready,
            "wrapper_spec_id": self.wrapper_spec_id,
            "generated_wrapper_eligible": self.generated_wrapper_eligible,
            "is_runtime_binding_capability": self.is_runtime_binding_capability,
            "diagnostic": self.diagnostic,
            "unit": self.unit,
            "unit_source": self.unit_source,
            "evidence": [record.to_metadata() for record in self.evidence],
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True)
class OMModelKnowledgeDescriptor:
    """Fixture-backed inert knowledge for one Modelica class."""

    descriptor_id: str
    identity: OMModelIdentity
    variables: Sequence[OMModelVariableDescriptor] = ()
    capabilities: Sequence[OMModelTargetCapability] = ()
    unsupported_targets: Sequence[OMUnsupportedTargetDiagnostic] = ()
    wrapper_capabilities: Sequence[OMWrapperCapabilityRef] = ()
    generated_wrapper_eligible: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        descriptor_id = _require_safe_id(self.descriptor_id, "descriptor_id")
        if not isinstance(self.identity, OMModelIdentity):
            raise OMModelKnowledgeError("identity must be an OMModelIdentity")
        variables = _coerce_variables(self.variables)
        capabilities = _coerce_capabilities(self.capabilities)
        unsupported_targets = _coerce_unsupported_targets(self.unsupported_targets)
        wrapper_capabilities = _coerce_wrapper_capabilities(self.wrapper_capabilities)
        if not isinstance(self.generated_wrapper_eligible, bool):
            raise OMModelKnowledgeError(
                "generated_wrapper_eligible must be a boolean"
            )

        _reject_duplicate_by_key(
            (variable.name for variable in variables),
            "variable name",
        )
        _reject_duplicate_by_key(
            (
                (capability.target, capability.capability_kind)
                for capability in capabilities
            ),
            "target capability",
        )
        _reject_duplicate_by_key(
            (diagnostic.target for diagnostic in unsupported_targets),
            "unsupported target",
        )
        object.__setattr__(self, "descriptor_id", descriptor_id)
        object.__setattr__(self, "variables", variables)
        object.__setattr__(self, "capabilities", capabilities)
        object.__setattr__(self, "unsupported_targets", unsupported_targets)
        object.__setattr__(self, "wrapper_capabilities", wrapper_capabilities)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def modelica_class(self) -> str:
        """Return the described Modelica class."""

        return self.identity.modelica_class

    def variable(self, name: str) -> OMModelVariableDescriptor | None:
        """Return a known variable descriptor by Modelica reference."""

        name = _require_modelica_variable_reference(name, "name")
        for variable in self.variables:
            if variable.name == name:
                return variable
        return None

    def capability_for_target(
        self,
        target: str,
        *,
        kind: str | None = None,
    ) -> OMModelTargetCapability | None:
        """Return a known capability for a target, if one is declared."""

        target = _require_modelica_variable_reference(target, "target")
        if kind is not None:
            kind = _require_supported(
                kind,
                supported=_SUPPORTED_CAPABILITY_KINDS,
                field_name="kind",
            )
        for capability in self.capabilities:
            if capability.target == target and (
                kind is None or capability.capability_kind == kind
            ):
                return capability
        return None

    def unsupported_diagnostic(
        self,
        target: str,
    ) -> OMUnsupportedTargetDiagnostic | None:
        """Return a known unsupported diagnostic for a target, if declared."""

        target = _require_modelica_variable_reference(target, "target")
        for diagnostic in self.unsupported_targets:
            if diagnostic.target == target:
                return diagnostic
        capability = self.capability_for_target(
            target,
            kind="unsupported_dynamic_target",
        )
        if capability is None or capability.diagnostic is None:
            return None
        return OMUnsupportedTargetDiagnostic(
            target=target,
            diagnostic=capability.diagnostic,
            confidence="unsupported_observed",
            evidence=capability.evidence,
        )

    def diagnose_target(self, target: str) -> OMUnsupportedTargetDiagnostic | None:
        """Return None for known supported targets, else a diagnostic."""

        target = _require_modelica_variable_reference(target, "target")
        if self.capability_for_target(target) is not None:
            diagnostic = self.unsupported_diagnostic(target)
            if diagnostic is None:
                return None
            return diagnostic
        diagnostic = self.unsupported_diagnostic(target)
        if diagnostic is not None:
            return diagnostic
        return OMUnsupportedTargetDiagnostic(
            target=target,
            diagnostic=(
                f"target {target!r} is not described for model "
                f"{self.modelica_class!r}"
            ),
            confidence="unknown",
            evidence=(
                OMEvidenceRecord(
                    source="manual_fixture",
                    confidence="unknown",
                    summary="target is absent from the fixture descriptor",
                ),
            ),
        )

    def to_metadata(self) -> dict[str, Any]:
        """Return a JSON-like representation."""

        return {
            "descriptor_id": self.descriptor_id,
            "identity": self.identity.to_metadata(),
            "variables": [variable.to_metadata() for variable in self.variables],
            "capabilities": [
                capability.to_metadata() for capability in self.capabilities
            ],
            "unsupported_targets": [
                diagnostic.to_metadata() for diagnostic in self.unsupported_targets
            ],
            "wrapper_capabilities": [
                capability.to_metadata() for capability in self.wrapper_capabilities
            ],
            "generated_wrapper_eligible": self.generated_wrapper_eligible,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True)
class OMModelKnowledgeCatalog:
    """Immutable catalog of inert Modelica model knowledge descriptors."""

    descriptors: Mapping[str, OMModelKnowledgeDescriptor] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        normalized: dict[str, OMModelKnowledgeDescriptor] = {}
        classes: dict[str, str] = {}
        for key, descriptor in self.descriptors.items():
            if not isinstance(descriptor, OMModelKnowledgeDescriptor):
                raise OMModelKnowledgeError(
                    "catalog entries must be OMModelKnowledgeDescriptor instances"
                )
            descriptor_id = _require_safe_id(key, "descriptor id")
            if descriptor_id != descriptor.descriptor_id:
                raise OMModelKnowledgeError(
                    f"catalog key {descriptor_id!r} does not match descriptor_id "
                    f"{descriptor.descriptor_id!r}"
                )
            if descriptor_id in normalized:
                raise OMModelKnowledgeError(
                    f"duplicate descriptor_id {descriptor_id!r}"
                )
            if descriptor.modelica_class in classes:
                raise OMModelKnowledgeError(
                    f"duplicate modelica_class {descriptor.modelica_class!r}"
                )
            normalized[descriptor_id] = descriptor
            classes[descriptor.modelica_class] = descriptor_id
        object.__setattr__(self, "descriptors", MappingProxyType(normalized))
        object.__setattr__(self, "_classes", MappingProxyType(classes))

    def get(self, descriptor_id: str) -> OMModelKnowledgeDescriptor | None:
        """Return a descriptor by ID, if registered."""

        return self.descriptors.get(_require_safe_id(descriptor_id, "descriptor_id"))

    def require(self, descriptor_id: str) -> OMModelKnowledgeDescriptor:
        """Return a descriptor by ID or raise a catalog error."""

        descriptor = self.get(descriptor_id)
        if descriptor is None:
            raise OMModelKnowledgeError(f"unknown descriptor_id {descriptor_id!r}")
        return descriptor

    def get_by_modelica_class(
        self,
        modelica_class: str,
    ) -> OMModelKnowledgeDescriptor | None:
        """Return a descriptor by Modelica class, if registered."""

        modelica_class = _require_modelica_reference(
            modelica_class,
            "modelica_class",
        )
        descriptor_id = self._classes.get(modelica_class)
        if descriptor_id is None:
            return None
        return self.descriptors[descriptor_id]

    def require_modelica_class(self, modelica_class: str) -> OMModelKnowledgeDescriptor:
        """Return a descriptor by Modelica class or raise a catalog error."""

        descriptor = self.get_by_modelica_class(modelica_class)
        if descriptor is None:
            raise OMModelKnowledgeError(f"unknown modelica_class {modelica_class!r}")
        return descriptor

    def diagnose_target(
        self,
        modelica_class: str,
        target: str,
    ) -> OMUnsupportedTargetDiagnostic | None:
        """Return None for known supported targets, else a diagnostic."""

        descriptor = self.get_by_modelica_class(modelica_class)
        if descriptor is None:
            return OMUnsupportedTargetDiagnostic(
                target=target,
                diagnostic=f"modelica_class {modelica_class!r} is not in the catalog",
                confidence="unknown",
                evidence=(
                    OMEvidenceRecord(
                        source="manual_fixture",
                        confidence="unknown",
                        summary="model class is absent from the fixture catalog",
                    ),
                ),
            )
        return descriptor.diagnose_target(target)

    def validate_wrapper_registry_consistency(
        self,
        registry: OMWrapperRegistry,
    ) -> tuple[str, ...]:
        """Return diagnostics for descriptor references missing from a registry."""

        diagnostics: list[str] = []
        for descriptor in self.descriptors.values():
            for ref in descriptor.wrapper_capabilities:
                spec = registry.get(ref.wrapper_spec_id)
                if spec is None:
                    diagnostics.append(
                        f"{descriptor.descriptor_id}: unknown wrapper_spec_id "
                        f"{ref.wrapper_spec_id!r}"
                    )
                    continue
                if spec.target_input != ref.target_input:
                    diagnostics.append(
                        f"{descriptor.descriptor_id}: wrapper spec "
                        f"{ref.wrapper_spec_id!r} target {spec.target_input!r} "
                        f"does not match descriptor target {ref.target_input!r}"
                    )
                if ref.wrapper_class is not None and spec.wrapper_class != ref.wrapper_class:
                    diagnostics.append(
                        f"{descriptor.descriptor_id}: wrapper spec "
                        f"{ref.wrapper_spec_id!r} wrapper_class "
                        f"{spec.wrapper_class!r} does not match "
                        f"{ref.wrapper_class!r}"
                    )
                if (
                    ref.simulated_modelica_class is not None
                    and spec.simulated_modelica_class != ref.simulated_modelica_class
                ):
                    diagnostics.append(
                        f"{descriptor.descriptor_id}: wrapper spec "
                        f"{ref.wrapper_spec_id!r} simulated_modelica_class "
                        f"{spec.simulated_modelica_class!r} does not match "
                        f"{ref.simulated_modelica_class!r}"
                    )
            for capability in descriptor.capabilities:
                if capability.wrapper_spec_id is None:
                    continue
                spec = registry.get(capability.wrapper_spec_id)
                if spec is None:
                    diagnostics.append(
                        f"{descriptor.descriptor_id}: unknown wrapper_spec_id "
                        f"{capability.wrapper_spec_id!r}"
                    )
                elif spec.target_input != capability.target:
                    diagnostics.append(
                        f"{descriptor.descriptor_id}: capability target "
                        f"{capability.target!r} does not match wrapper spec "
                        f"{capability.wrapper_spec_id!r} target "
                        f"{spec.target_input!r}"
                    )
        return tuple(diagnostics)

    def to_metadata(self) -> dict[str, Any]:
        """Return a JSON-like representation."""

        return {
            "descriptors": {
                key: descriptor.to_metadata()
                for key, descriptor in self.descriptors.items()
            }
        }


def bicmpk_model_knowledge_descriptor() -> OMModelKnowledgeDescriptor:
    """Return the source-backed fixture descriptor for CybSim biCmpPK."""

    source_evidence = OMEvidenceRecord(
        source="cybsim_source",
        confidence="declared",
        summary="curated from CybSim PKmetricsOne.mo",
        source_path=BICMPK_SOURCE_PATH,
        source_reference="model biCmpPK and model deskClass",
        details={"source_hash": BICMPK_SOURCE_SHA256},
    )
    runtime_smoke_evidence = OMEvidenceRecord(
        source="runtime_smoke",
        confidence="runtime_observed",
        summary="guarded Direct OM dose scalar override smoke used desk.Dose.m",
        source_path="doc/pyxcybsim_direct_om_bicmpk_dose_override_wrapper_comparison.md",
        source_reference="DOSE_OVERRIDE_PARAMETER = desk.Dose.m",
    )
    unsupported_evidence = OMEvidenceRecord(
        source="tutorial_report",
        confidence="unsupported_observed",
        summary="desk.Dose.miV was documented as an unsupported dynamic target",
        source_path="doc/pyxcybsim_direct_om_bicmpk_dose_override_wrapper_comparison.md",
        source_reference="DOSE_INPUT_VARIABLE = desk.Dose.miV",
    )

    variables = (
        OMModelVariableDescriptor(
            "desk.Dose.oV",
            role="operating_input",
            unit="mg",
            unit_source="cybsim_source",
            description="Dose operating value used by IVadm mDose",
            evidence=(source_evidence,),
        ),
        OMModelVariableDescriptor(
            "desk.Dose.m",
            role="parameter",
            unit_source="unknown",
            description="Dose scaling parameter used for scalar override smoke",
            evidence=(source_evidence, runtime_smoke_evidence),
        ),
        OMModelVariableDescriptor(
            "desk.Dose.miV",
            role="operating_input",
            unit="mg",
            unit_source="cybsim_source",
            description="Dose operating input value; not a Direct OM dynamic input",
            evidence=(source_evidence, unsupported_evidence),
        ),
        OMModelVariableDescriptor(
            "desk.Weight.oV",
            role="operating_input",
            unit="kg",
            unit_source="cybsim_source",
            description="Model weight operating value",
            evidence=(source_evidence,),
        ),
        OMModelVariableDescriptor(
            "desk.Vc.oV",
            role="operating_input",
            unit="l",
            unit_source="cybsim_source",
            description="Central volume operating value",
            evidence=(source_evidence,),
        ),
        OMModelVariableDescriptor(
            "desk.Vp.oV",
            role="operating_input",
            unit="l",
            unit_source="cybsim_source",
            description="Peripheral volume operating value",
            evidence=(source_evidence,),
        ),
        OMModelVariableDescriptor(
            "desk.kcp.oV",
            role="operating_input",
            unit="m3/h",
            unit_source="cybsim_source",
            description="Microconstant transfer from central to peripheral",
            evidence=(source_evidence,),
        ),
        OMModelVariableDescriptor(
            "desk.kpc.oV",
            role="operating_input",
            unit="m3/h",
            unit_source="cybsim_source",
            description="Microconstant transfer from peripheral to central",
            evidence=(source_evidence,),
        ),
        OMModelVariableDescriptor(
            "desk.kc0.oV",
            role="operating_input",
            unit="m3/h",
            unit_source="cybsim_source",
            description="Central elimination operating value",
            evidence=(source_evidence,),
        ),
        OMModelVariableDescriptor(
            "central.so_c",
            role="connector",
            unit_source="unknown",
            description="Source-observed central concentration signal connector",
            evidence=(source_evidence,),
        ),
        OMModelVariableDescriptor(
            "central.c[lvchems.MD]",
            role="result",
            unit_source="unknown",
            description="Observed central concentration result name used in smoke evidence",
            aliases=("central_MD",),
            evidence=(runtime_smoke_evidence,),
        ),
    )

    unsupported = OMUnsupportedTargetDiagnostic(
        target=BICMPK_UNSUPPORTED_DYNAMIC_DOSE_TARGET,
        diagnostic=(
            "desk.Dose.miV is an input/equation value in the original class; "
            "use the documented scalar override target desk.Dose.m or an "
            "explicit reviewed wrapper contract"
        ),
        confidence="unsupported_observed",
        evidence=(unsupported_evidence,),
    )

    capabilities = (
        OMModelTargetCapability(
            target=BICMPK_SCALAR_DOSE_TARGET,
            capability_kind="scalar_parameter_override",
            binding_family="direct_scalar_override",
            runtime_ready=True,
            unit_source="unknown",
            evidence=(source_evidence, runtime_smoke_evidence),
            metadata={"simulates_original_class": True},
        ),
        OMModelTargetCapability(
            target=BICMPK_SOURCE_DOSE_VALUE,
            capability_kind="source_observed_value",
            binding_family="none",
            runtime_ready=False,
            unit="mg",
            unit_source="cybsim_source",
            evidence=(source_evidence,),
            metadata={
                "modelica_use": "IVadm(... mDose = {{desk.Dose.oV}})",
            },
        ),
        OMModelTargetCapability(
            target=BICMPK_UNSUPPORTED_DYNAMIC_DOSE_TARGET,
            capability_kind="unsupported_dynamic_target",
            binding_family="none",
            runtime_ready=False,
            diagnostic=unsupported.diagnostic,
            unit="mg",
            unit_source="cybsim_source",
            evidence=(source_evidence, unsupported_evidence),
        ),
    )

    return OMModelKnowledgeDescriptor(
        descriptor_id=BICMPK_DESCRIPTOR_ID,
        identity=OMModelIdentity(
            modelica_class=BICMPK_MODELICA_CLASS,
            display_label="CybSim PKmetricsOne biCmpPK",
            source_family="cybsim_source",
            source_ownership="external_cybsim_checkout",
            source_path=BICMPK_SOURCE_PATH,
            source_hash=BICMPK_SOURCE_SHA256,
            evidence=(source_evidence,),
        ),
        variables=variables,
        capabilities=capabilities,
        unsupported_targets=(unsupported,),
        generated_wrapper_eligible=False,
        metadata={
            "phase": "External Layer vNext Phase 13",
            "source_mutation_allowed": False,
            "runtime_execution": "not performed by model knowledge",
        },
    )


def combitimetable_smoke_model_knowledge_descriptor() -> OMModelKnowledgeDescriptor:
    """Return the repository wrapper fixture descriptor for TableSignal."""

    source_evidence = OMEvidenceRecord(
        source="manual_fixture",
        confidence="declared",
        summary="curated from repository CombiTimeTableSmoke wrapper source",
        source_path=COMBITIMETABLE_SMOKE_WRAPPER_SOURCE,
        source_reference="model TableSignal",
        details={"source_hash": COMBITIMETABLE_SMOKE_SOURCE_SHA256},
    )
    registry_evidence = OMEvidenceRecord(
        source="wrapper_registry",
        confidence="fixture_tested",
        summary="default OM wrapper registry exposes combitimetable smoke spec",
        source_path="core/models_mo/om_wrapper_registry.py",
        source_reference=COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
    )

    wrapper_ref = OMWrapperCapabilityRef(
        wrapper_spec_id=COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
        target_input="table.y[1]",
        binding_kind="explicit_table_file_wrapper",
        wrapper_class=COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
        simulated_modelica_class=COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
        runtime_ready=True,
        evidence=(registry_evidence,),
    )

    return OMModelKnowledgeDescriptor(
        descriptor_id=COMBITIMETABLE_SMOKE_DESCRIPTOR_ID,
        identity=OMModelIdentity(
            modelica_class=COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
            display_label="CombiTimeTable smoke TableSignal wrapper",
            source_family="repo_wrapper",
            source_ownership="repository_source",
            source_path=COMBITIMETABLE_SMOKE_WRAPPER_SOURCE,
            source_hash=COMBITIMETABLE_SMOKE_SOURCE_SHA256,
            evidence=(source_evidence,),
        ),
        variables=(
            OMModelVariableDescriptor(
                "inputFileName",
                role="parameter",
                unit_source="unknown",
                description="CombiTimeTable fileName parameter override",
                evidence=(source_evidence, registry_evidence),
            ),
            OMModelVariableDescriptor(
                "inputTableName",
                role="parameter",
                unit_source="unknown",
                description="CombiTimeTable tableName parameter override",
                evidence=(source_evidence, registry_evidence),
            ),
            OMModelVariableDescriptor(
                "table.y[1]",
                role="output",
                unit_source="unknown",
                description="Column 2 table signal exposed by the wrapper",
                evidence=(source_evidence, registry_evidence),
            ),
            OMModelVariableDescriptor(
                "y",
                role="result",
                unit_source="unknown",
                description="Wrapper output alias for table.y[1]",
                aliases=("y",),
                evidence=(source_evidence, registry_evidence),
            ),
        ),
        capabilities=(
            OMModelTargetCapability(
                target="table.y[1]",
                capability_kind="explicit_table_file_wrapper",
                binding_family="explicit_wrapper",
                runtime_ready=True,
                wrapper_spec_id=COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
                unit_source="unknown",
                evidence=(source_evidence, registry_evidence),
                metadata={
                    "table_source_type": "combitimetable",
                    "file_parameter_name": "inputFileName",
                    "table_name_parameter_name": "inputTableName",
                    "table_name": "u_in",
                    "columns": [2],
                    "interpolation": "piecewise_constant",
                    "extrapolation": "hold",
                },
            ),
        ),
        wrapper_capabilities=(wrapper_ref,),
        generated_wrapper_eligible=False,
        metadata={
            "phase": "External Layer vNext Phase 13",
            "source_mutation_allowed": False,
            "runtime_execution": "not performed by model knowledge",
        },
    )


def default_om_model_knowledge_catalog() -> OMModelKnowledgeCatalog:
    """Return the built-in fixture-first OpenModelica model knowledge catalog."""

    descriptors = (
        bicmpk_model_knowledge_descriptor(),
        combitimetable_smoke_model_knowledge_descriptor(),
    )
    return OMModelKnowledgeCatalog(
        {descriptor.descriptor_id: descriptor for descriptor in descriptors}
    )


def _require_non_empty_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OMModelKnowledgeError(f"{field_name} must be a non-empty string")
    return value.strip()


def _require_safe_id(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if "/" in text or "\\" in text or ".." in text:
        raise OMModelKnowledgeError(
            f"{field_name} must not contain path separators or '..'"
        )
    return text


def _require_supported(
    value: object,
    *,
    supported: frozenset[str],
    field_name: str,
) -> str:
    if not isinstance(value, str) or value not in supported:
        choices = ", ".join(sorted(supported))
        raise OMModelKnowledgeError(
            f"unsupported {field_name} {value!r}; expected {choices}"
        )
    return value


def _require_modelica_reference(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_REFERENCE.fullmatch(text):
        raise OMModelKnowledgeError(f"{field_name} must be a Modelica reference")
    return text


def _optional_modelica_reference(value: object, field_name: str) -> str | None:
    if value is None:
        return None
    return _require_modelica_reference(value, field_name)


def _require_modelica_variable_reference(value: object, field_name: str) -> str:
    text = _require_non_empty_text(value, field_name)
    if not _MODELICA_VARIABLE_REFERENCE.fullmatch(text):
        raise OMModelKnowledgeError(
            f"{field_name} must be a Modelica variable reference"
        )
    return text


def _optional_relative_source_path(
    value: str | Path | None,
    field_name: str,
) -> Path | None:
    if value is None:
        return None
    path = Path(value)
    if path.is_absolute():
        raise OMModelKnowledgeError(f"{field_name} must be repository-relative")
    if any(part == ".." for part in path.parts):
        raise OMModelKnowledgeError(f"{field_name} must not contain '..'")
    return path


def _optional_sha256(value: object, field_name: str) -> str | None:
    if value is None:
        return None
    text = _require_non_empty_text(value, field_name).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", text):
        raise OMModelKnowledgeError(f"{field_name} must be a SHA256 hex digest")
    return text


def _coerce_evidence(values: Sequence[OMEvidenceRecord]) -> tuple[OMEvidenceRecord, ...]:
    if isinstance(values, (str, bytes)):
        raise OMModelKnowledgeError("evidence must be OMEvidenceRecord instances")
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMModelKnowledgeError(
            "evidence must be OMEvidenceRecord instances"
        ) from exc
    for value in sequence:
        if not isinstance(value, OMEvidenceRecord):
            raise OMModelKnowledgeError(
                "evidence must be OMEvidenceRecord instances"
            )
    return sequence


def _coerce_variables(
    values: Sequence[OMModelVariableDescriptor],
) -> tuple[OMModelVariableDescriptor, ...]:
    if isinstance(values, (str, bytes)):
        raise OMModelKnowledgeError(
            "variables must be OMModelVariableDescriptor instances"
        )
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMModelKnowledgeError(
            "variables must be OMModelVariableDescriptor instances"
        ) from exc
    for value in sequence:
        if not isinstance(value, OMModelVariableDescriptor):
            raise OMModelKnowledgeError(
                "variables must be OMModelVariableDescriptor instances"
            )
    return sequence


def _coerce_capabilities(
    values: Sequence[OMModelTargetCapability],
) -> tuple[OMModelTargetCapability, ...]:
    if isinstance(values, (str, bytes)):
        raise OMModelKnowledgeError(
            "capabilities must be OMModelTargetCapability instances"
        )
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMModelKnowledgeError(
            "capabilities must be OMModelTargetCapability instances"
        ) from exc
    for value in sequence:
        if not isinstance(value, OMModelTargetCapability):
            raise OMModelKnowledgeError(
                "capabilities must be OMModelTargetCapability instances"
            )
    return sequence


def _coerce_unsupported_targets(
    values: Sequence[OMUnsupportedTargetDiagnostic],
) -> tuple[OMUnsupportedTargetDiagnostic, ...]:
    if isinstance(values, (str, bytes)):
        raise OMModelKnowledgeError(
            "unsupported_targets must be OMUnsupportedTargetDiagnostic instances"
        )
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMModelKnowledgeError(
            "unsupported_targets must be OMUnsupportedTargetDiagnostic instances"
        ) from exc
    for value in sequence:
        if not isinstance(value, OMUnsupportedTargetDiagnostic):
            raise OMModelKnowledgeError(
                "unsupported_targets must be OMUnsupportedTargetDiagnostic instances"
            )
    return sequence


def _coerce_wrapper_capabilities(
    values: Sequence[OMWrapperCapabilityRef],
) -> tuple[OMWrapperCapabilityRef, ...]:
    if isinstance(values, (str, bytes)):
        raise OMModelKnowledgeError(
            "wrapper_capabilities must be OMWrapperCapabilityRef instances"
        )
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMModelKnowledgeError(
            "wrapper_capabilities must be OMWrapperCapabilityRef instances"
        ) from exc
    for value in sequence:
        if not isinstance(value, OMWrapperCapabilityRef):
            raise OMModelKnowledgeError(
                "wrapper_capabilities must be OMWrapperCapabilityRef instances"
            )
    return sequence


def _coerce_text_tuple(values: Sequence[str], field_name: str) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise OMModelKnowledgeError(f"{field_name} must be a sequence of strings")
    try:
        sequence = tuple(values)
    except TypeError as exc:
        raise OMModelKnowledgeError(
            f"{field_name} must be a sequence of strings"
        ) from exc
    return tuple(_require_non_empty_text(value, field_name) for value in sequence)


def _reject_duplicate_by_key(values: Sequence[object], label: str) -> None:
    seen: set[object] = set()
    for value in values:
        if value in seen:
            raise OMModelKnowledgeError(f"duplicate {label} {value!r}")
        seen.add(value)


__all__ = [
    "BICMPK_DESCRIPTOR_ID",
    "BICMPK_MODELICA_CLASS",
    "BICMPK_SCALAR_DOSE_TARGET",
    "BICMPK_SOURCE_DOSE_VALUE",
    "BICMPK_SOURCE_PATH",
    "BICMPK_SOURCE_SHA256",
    "BICMPK_UNSUPPORTED_DYNAMIC_DOSE_TARGET",
    "COMBITIMETABLE_SMOKE_DESCRIPTOR_ID",
    "COMBITIMETABLE_SMOKE_SOURCE_SHA256",
    "OMBindingFamily",
    "OMCapabilityKind",
    "OMEvidenceRecord",
    "OMEvidenceSource",
    "OMKnowledgeConfidence",
    "OMModelIdentity",
    "OMModelKnowledgeCatalog",
    "OMModelKnowledgeDescriptor",
    "OMModelKnowledgeError",
    "OMModelSourceFamily",
    "OMModelTargetCapability",
    "OMModelVariableDescriptor",
    "OMSourceOwnership",
    "OMUnitSource",
    "OMUnsupportedTargetDiagnostic",
    "OMVariableRole",
    "OMWrapperCapabilityRef",
    "bicmpk_model_knowledge_descriptor",
    "combitimetable_smoke_model_knowledge_descriptor",
    "default_om_model_knowledge_catalog",
]

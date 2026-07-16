from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import AgentToolError, find_repo_root
    from tools.agent._cybsim_common import (
        EXIT_CODES,
        STATUS_INTERNAL_ERROR,
        STATUS_SOURCE_ERROR,
        STATUS_TOOL_ERROR,
        CybSimDiagnostic,
        allocate_run_paths,
        collect_git_identity,
        make_base_report,
        reject_inside_cybsim,
        resolve_cybsim_root,
        verify_independent_git_roots,
        verify_package_mo,
        write_json_report,
    )
else:  # pragma: no cover
    from ._common import AgentToolError, find_repo_root
    from ._cybsim_common import (
        EXIT_CODES,
        STATUS_INTERNAL_ERROR,
        STATUS_SOURCE_ERROR,
        STATUS_TOOL_ERROR,
        CybSimDiagnostic,
        allocate_run_paths,
        collect_git_identity,
        make_base_report,
        reject_inside_cybsim,
        resolve_cybsim_root,
        verify_independent_git_roots,
        verify_package_mo,
        write_json_report,
    )


TOOL_NAME = "cybsim_validate_frame_manifest"
MANIFEST_SCHEMA_VERSION = "cybsim-frame-manifest-v1"
COMPATIBLE_INVENTORY_SCHEMA = "cybsim-frame-inventory-v1"

POLICIES = {
    "continue_independent_validation": True,
    "phase_success_requires_all_required_gates": True,
}

ALLOWED_RESTRICTIONS = frozenset(
    {
        "block",
        "class",
        "connector",
        "function",
        "model",
        "operator",
        "package",
        "record",
        "type",
        "unknown",
    }
)
ALLOWED_VISIBILITIES = frozenset({"public", "protected", "unknown"})
ALLOWED_EVIDENCE_LABELS = frozenset(
    {
        "CURRENT_IMPLEMENTATION",
        "PARTIAL_SCAFFOLDING",
        "DESIGN_RATIONALE",
        "HISTORICAL",
        "SUPERSEDED",
        "PENDING",
        "FUTURE",
        "NO_EVIDENCE",
        "EXISTING_RUNTIME_EVIDENCE",
        "PANTELIDES_BLOCKER_RESOLVED_BY_AUTHOR_COMMIT",
        "SUPERSEDED_GENERATED_TUTORIAL",
        "REQUIRES_AUTHOR_GUI_REVIEW",
    }
)
CLAIM_STATES = frozenset({"DECLARED", "AUDITED_EMPTY", "NOT_APPLICABLE", "UNRESOLVED"})
EDGE_TYPES = frozenset(
    {
        "inheritance",
        "instantiation",
        "redeclaration",
        "inner_provider_outer_consumer",
        "desk_output_model_consumer",
        "ontology_use",
        "application",
    }
)
EVIDENCE_VERIFICATION_MODES = {
    "declaration": frozenset({"schema_validated_declaration"}),
    "source": frozenset({"live_git_source_path_verified", "exact_source_anchor_verified"}),
    "structural": frozenset({"openmodelica_existence_restriction_verified"}),
    "runtime": frozenset({"existing_runtime_report_imported"}),
    "documentary": frozenset({"documentary_note_imported"}),
    "gui": frozenset({"source_annotation_declared"}),
    "manual": frozenset({"manual_author_review"}),
}
EVIDENCE_STATUSES = frozenset(
    {"PASS", "PENDING", "UNRESOLVED", "NOT_APPLICABLE", "REQUIRES_AUTHOR_GUI_REVIEW"}
)
SEMANTIC_SECTION_NAMES = (
    "provider_consumers",
    "desk_chains",
    "applications",
    "tutorial_provenance",
    "note_provenance",
    "source_evidence",
    "runtime_evidence",
    "gui_evidence",
    "manual_review_requirements",
)
ONTOLOGY_COLLECTION_NAMES = (
    "chemicals",
    "mcr_chemicals",
    "genes",
    "tissues",
    "proteins",
    "species",
    "physiological_instance",
    "tailored_data",
)

_MODELICA_PATH_RE = re.compile(r"^CybSim(?:\.[A-Za-z_][A-Za-z0-9_]*)+$")
_BUILTIN_EXPRESSION_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\s*\(.*\)$")


class FrameManifestError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class FrameManifestSchemaError(FrameManifestError):
    pass


class FrameManifestValidationError(FrameManifestError):
    pass


def _require_mapping(value: Any, *, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise FrameManifestSchemaError("INVALID_MAPPING", f"{label} must be a JSON object.")
    return value


def _require_list(value: Any, *, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise FrameManifestSchemaError("INVALID_LIST", f"{label} must be a JSON array.")
    return value


def _require_string(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FrameManifestSchemaError("INVALID_STRING", f"{label} must be a non-empty string.")
    return value.strip()


def _require_bool(value: Any, *, label: str) -> bool:
    if not isinstance(value, bool):
        raise FrameManifestSchemaError("INVALID_BOOLEAN", f"{label} must be a boolean.")
    return value


def _optional_string(value: Any, *, label: str) -> str | None:
    if value is None:
        return None
    return _require_string(value, label=label)


def _string_list(value: Any, *, label: str) -> list[str]:
    return [
        _require_string(item, label=f"{label}[{index}]")
        for index, item in enumerate(_require_list(value, label=label))
    ]


def _extensions(data: Mapping[str, Any], known: set[str]) -> dict[str, Any]:
    return {key: copy.deepcopy(value) for key, value in data.items() if key not in known}


def _normalize_restriction(value: Any, *, label: str) -> str:
    if value is None:
        return "unknown"
    restriction = _require_string(value, label=label).lower()
    if restriction not in ALLOWED_RESTRICTIONS:
        raise FrameManifestSchemaError(
            "INVALID_RESTRICTION",
            f"{label} uses unsupported restriction {restriction!r}.",
        )
    return restriction


def _normalize_visibility(value: Any, *, label: str) -> str:
    if value is None:
        return "unknown"
    visibility = _require_string(value, label=label).lower()
    if visibility not in ALLOWED_VISIBILITIES:
        raise FrameManifestSchemaError(
            "INVALID_VISIBILITY",
            f"{label} uses unsupported visibility {visibility!r}.",
        )
    return visibility


def _normalize_evidence_label(value: Any, *, label: str) -> str:
    evidence_label = _require_string(value, label=label)
    if evidence_label not in ALLOWED_EVIDENCE_LABELS:
        raise FrameManifestValidationError(
            "INVALID_EVIDENCE_LABEL",
            f"{label} uses unsupported evidence label {evidence_label!r}.",
        )
    return evidence_label


def _validate_modelica_path(value: Any, *, label: str) -> str:
    path = _require_string(value, label=label)
    if _MODELICA_PATH_RE.fullmatch(path) is None:
        raise FrameManifestValidationError(
            "INVALID_MODELICA_PATH",
            f"{label} must be a fully qualified CybSim Modelica path: {path!r}.",
        )
    return path


def normalize_claim_section(value: Any, *, label: str) -> dict[str, Any]:
    if value is None:
        return {"state": "UNRESOLVED", "items": [], "evidence": [], "extensions": {}}
    data = _require_mapping(value, label=label)
    state = _require_string(data.get("state"), label=f"{label}.state").upper()
    if state not in CLAIM_STATES:
        raise FrameManifestSchemaError(
            "INVALID_CLAIM_STATE",
            f"{label}.state must be one of {sorted(CLAIM_STATES)}.",
        )
    items = copy.deepcopy(_require_list(data.get("items", []), label=f"{label}.items"))
    if state == "DECLARED" and not items:
        raise FrameManifestSchemaError(
            "AMBIGUOUS_EMPTY_CLAIM",
            f"{label} uses DECLARED with no items; use AUDITED_EMPTY, NOT_APPLICABLE, or UNRESOLVED.",
        )
    if state != "DECLARED" and items:
        raise FrameManifestSchemaError(
            "INVALID_CLAIM_ITEMS",
            f"{label} state {state} cannot contain items.",
        )
    evidence = [
        validate_evidence_record(item, label=f"{label}.evidence[{index}]")
        for index, item in enumerate(
            _require_list(data.get("evidence", []), label=f"{label}.evidence")
        )
    ]
    return {
        "state": state,
        "items": items,
        "evidence": evidence,
        "extensions": _extensions(data, {"state", "items", "evidence", "extensions"})
        | copy.deepcopy(data.get("extensions", {})),
    }


def _normalize_scalar_claim(value: Any, *, label: str) -> dict[str, Any]:
    if value is None:
        return {"state": "UNRESOLVED", "value": None, "evidence": [], "extensions": {}}
    if isinstance(value, str):
        return {
            "state": "DECLARED",
            "value": value,
            "evidence": [],
            "extensions": {},
        }
    data = _require_mapping(value, label=label)
    state = _require_string(data.get("state"), label=f"{label}.state").upper()
    if state not in CLAIM_STATES:
        raise FrameManifestSchemaError(
            "INVALID_CLAIM_STATE",
            f"{label}.state must be one of {sorted(CLAIM_STATES)}.",
        )
    claim_value = data.get("value")
    if state == "DECLARED" and claim_value is None:
        raise FrameManifestSchemaError(
            "AMBIGUOUS_EMPTY_CLAIM",
            f"{label} uses DECLARED without a value.",
        )
    if state != "DECLARED" and claim_value is not None:
        raise FrameManifestSchemaError(
            "INVALID_CLAIM_VALUE",
            f"{label} state {state} cannot contain a value.",
        )
    evidence = [
        validate_evidence_record(item, label=f"{label}.evidence[{index}]")
        for index, item in enumerate(
            _require_list(data.get("evidence", []), label=f"{label}.evidence")
        )
    ]
    return {
        "state": state,
        "value": copy.deepcopy(claim_value),
        "evidence": evidence,
        "extensions": _extensions(data, {"state", "value", "evidence", "extensions"})
        | copy.deepcopy(data.get("extensions", {})),
    }


def validate_evidence_record(value: Any, *, label: str) -> dict[str, Any]:
    data = _require_mapping(value, label=label)
    domain = _require_string(data.get("domain"), label=f"{label}.domain")
    if domain not in EVIDENCE_VERIFICATION_MODES:
        raise FrameManifestSchemaError(
            "INVALID_EVIDENCE_DOMAIN",
            f"{label}.domain must be one of {sorted(EVIDENCE_VERIFICATION_MODES)}.",
        )
    verification_mode = _require_string(
        data.get("verification_mode"),
        label=f"{label}.verification_mode",
    )
    if verification_mode not in EVIDENCE_VERIFICATION_MODES[domain]:
        raise FrameManifestValidationError(
            "EVIDENCE_DOMAIN_CONFLATION",
            f"{label} cannot use {verification_mode!r} for evidence domain {domain!r}.",
        )
    evidence_label = _normalize_evidence_label(
        data.get("evidence_label"),
        label=f"{label}.evidence_label",
    )
    status = _require_string(data.get("status", "PASS"), label=f"{label}.status").upper()
    if status not in EVIDENCE_STATUSES:
        raise FrameManifestSchemaError(
            "INVALID_EVIDENCE_STATUS",
            f"{label}.status must be one of {sorted(EVIDENCE_STATUSES)}.",
        )
    return {
        "domain": domain,
        "verification_mode": verification_mode,
        "evidence_label": evidence_label,
        "status": status,
        "source": copy.deepcopy(data.get("source")),
        "extensions": _extensions(
            data,
            {"domain", "verification_mode", "evidence_label", "status", "source", "extensions"},
        )
        | copy.deepcopy(data.get("extensions", {})),
    }


def _declaration_evidence(evidence_label: str) -> dict[str, Any]:
    return {
        "domain": "declaration",
        "verification_mode": "schema_validated_declaration",
        "evidence_label": evidence_label,
        "status": "PASS",
        "source": None,
        "extensions": {},
    }


def _unresolved_ontology() -> dict[str, Any]:
    return {
        "state": "UNRESOLVED",
        "living_structures_path": _normalize_scalar_claim(
            None, label="ontology.living_structures_path"
        ),
        **{
            name: normalize_claim_section(None, label=f"ontology.{name}")
            for name in ONTOLOGY_COLLECTION_NAMES
        },
        "evidence": [],
        "extensions": {},
    }


def _normalize_ontology(value: Any, *, label: str) -> dict[str, Any]:
    if value is None:
        return _unresolved_ontology()
    data = _require_mapping(value, label=label)
    state = _require_string(data.get("state"), label=f"{label}.state").upper()
    if state not in CLAIM_STATES:
        raise FrameManifestSchemaError(
            "INVALID_CLAIM_STATE",
            f"{label}.state must be one of {sorted(CLAIM_STATES)}.",
        )
    ontology = {
        "state": state,
        "living_structures_path": _normalize_scalar_claim(
            data.get("living_structures_path"),
            label=f"{label}.living_structures_path",
        ),
        **{
            name: normalize_claim_section(data.get(name), label=f"{label}.{name}")
            for name in ONTOLOGY_COLLECTION_NAMES
        },
        "evidence": [
            validate_evidence_record(item, label=f"{label}.evidence[{index}]")
            for index, item in enumerate(
                _require_list(data.get("evidence", []), label=f"{label}.evidence")
            )
        ],
        "extensions": _extensions(
            data,
            {
                "state",
                "living_structures_path",
                *ONTOLOGY_COLLECTION_NAMES,
                "evidence",
                "extensions",
            },
        )
        | copy.deepcopy(data.get("extensions", {})),
    }
    return ontology


def _parse_source_anchor(value: Any, *, symbol: str, label: str) -> dict[str, Any]:
    if isinstance(value, str):
        source = _require_string(value, label=label)
        path_text = source
        line: int | None = None
        declared_hash: str | None = None
        path_part, separator, possible_line = source.rpartition(":")
        if separator and possible_line.isdigit():
            path_text = path_part
            line = int(possible_line)
    else:
        data = _require_mapping(value, label=label)
        path_text = _require_string(
            data.get("path", data.get("source_path")),
            label=f"{label}.path",
        )
        raw_line = data.get("line")
        if raw_line is None:
            line = None
        elif isinstance(raw_line, bool) or not isinstance(raw_line, int) or raw_line <= 0:
            raise FrameManifestSchemaError(
                "INVALID_SOURCE_ANCHOR",
                f"{label}.line must be a positive integer when present.",
            )
        else:
            line = raw_line
        symbol = _require_string(data.get("symbol", symbol), label=f"{label}.symbol")
        declared_hash = _optional_string(
            data.get("source_hash_at_validation"),
            label=f"{label}.source_hash_at_validation",
        )
    return {
        "path": _normalize_relative_source_path(path_text, label=f"{label}.path"),
        "line": line,
        "symbol": symbol,
        "source_hash_at_validation": declared_hash,
    }


def _normalize_relative_source_path(value: Any, *, label: str) -> str:
    text = _require_string(value, label=label)
    if "\\" in text or ":" in text:
        raise FrameManifestValidationError(
            "SOURCE_PATH_ESCAPE",
            f"{label} must be a repository-relative POSIX path: {text!r}.",
        )
    pure = PurePosixPath(text)
    if pure.is_absolute() or any(part in {"", ".", ".."} for part in pure.parts):
        raise FrameManifestValidationError(
            "SOURCE_PATH_ESCAPE",
            f"{label} escapes or is not relative to CYBSIM_ROOT: {text!r}.",
        )
    if pure.suffix.lower() != ".mo":
        raise FrameManifestValidationError(
            "INVALID_SOURCE_PATH",
            f"{label} must identify a Modelica .mo source file: {text!r}.",
        )
    return pure.as_posix()


def _relation_declarations(value: Any, *, label: str) -> list[dict[str, Any]]:
    declarations: list[dict[str, Any]] = []
    for index, item in enumerate(_require_list(value, label=label)):
        if isinstance(item, str):
            reference = _require_string(item, label=f"{label}[{index}]")
            extensions: dict[str, Any] = {}
        else:
            data = _require_mapping(item, label=f"{label}[{index}]")
            reference = _require_string(
                data.get("reference", data.get("target")),
                label=f"{label}[{index}].reference",
            )
            extensions = _extensions(data, {"reference", "target", "resolution", "extensions"})
            extensions |= copy.deepcopy(data.get("extensions", {}))
        declarations.append(
            {
                "reference": reference,
                "resolution": {"state": "UNRESOLVED", "target": None, "target_scope": None},
                "extensions": extensions,
            }
        )
    return declarations


def _redeclaration_declarations(value: Any, *, label: str) -> list[dict[str, Any]]:
    declarations: list[dict[str, Any]] = []
    for index, item in enumerate(_require_list(value, label=label)):
        if isinstance(item, str):
            declaration = _require_string(item, label=f"{label}[{index}]")
            extensions: dict[str, Any] = {}
        else:
            data = _require_mapping(item, label=f"{label}[{index}]")
            declaration = _require_string(
                data.get("declaration", data.get("reference")),
                label=f"{label}[{index}].declaration",
            )
            extensions = _extensions(data, {"declaration", "reference", "resolution", "extensions"})
            extensions |= copy.deepcopy(data.get("extensions", {}))
        declarations.append(
            {
                "declaration": declaration,
                "resolution": {"state": "UNRESOLVED", "target": None, "target_scope": None},
                "extensions": extensions,
            }
        )
    return declarations


def _compatibility_tutorial_authority(value: Any) -> dict[str, Any]:
    if value is None:
        return {
            "path": "CybSim.UseCases.Tutorial",
            "authoritative": False,
            "evidence_label": "SUPERSEDED_GENERATED_TUTORIAL",
            "status": "SUPERSEDED_GENERATED_TUTORIAL",
            "verification_mode": "schema_validated_declaration",
            "extensions": {},
        }
    data = _require_mapping(value, label="tutorialAuthority")
    return {
        "path": _require_string(data.get("path"), label="tutorialAuthority.path"),
        "authoritative": _require_bool(
            data.get("authoritative"),
            label="tutorialAuthority.authoritative",
        ),
        "evidence_label": _normalize_evidence_label(
            data.get("evidenceLabel", data.get("evidence_label")),
            label="tutorialAuthority.evidenceLabel",
        ),
        "status": _require_string(
            data.get("status", "SUPERSEDED_GENERATED_TUTORIAL"),
            label="tutorialAuthority.status",
        ),
        "verification_mode": _require_string(
            data.get(
                "verificationMode", data.get("verification_mode", "schema_validated_declaration")
            ),
            label="tutorialAuthority.verificationMode",
        ),
        "extensions": _extensions(
            data,
            {
                "path",
                "authoritative",
                "evidenceLabel",
                "evidence_label",
                "status",
                "verificationMode",
                "verification_mode",
                "extensions",
            },
        )
        | copy.deepcopy(data.get("extensions", {})),
    }


def _normalize_tutorial_authority(value: Any) -> dict[str, Any]:
    if value is None:
        return _compatibility_tutorial_authority(None)
    data = _require_mapping(value, label="tutorial_authority")
    return {
        "path": _require_string(data.get("path"), label="tutorial_authority.path"),
        "authoritative": _require_bool(
            data.get("authoritative"),
            label="tutorial_authority.authoritative",
        ),
        "evidence_label": _normalize_evidence_label(
            data.get("evidence_label"),
            label="tutorial_authority.evidence_label",
        ),
        "status": _require_string(data.get("status"), label="tutorial_authority.status"),
        "verification_mode": _require_string(
            data.get("verification_mode"),
            label="tutorial_authority.verification_mode",
        ),
        "extensions": _extensions(
            data,
            {
                "path",
                "authoritative",
                "evidence_label",
                "status",
                "verification_mode",
                "extensions",
            },
        )
        | copy.deepcopy(data.get("extensions", {})),
    }


def _compatibility_node(
    data: Mapping[str, Any],
    *,
    frame_path: str,
    index: int,
) -> dict[str, Any]:
    label = f"frames[{frame_path}].classes[{index}]"
    path = _require_string(data.get("path"), label=f"{label}.path")
    evidence_label = _normalize_evidence_label(
        data.get("evidenceLabel"),
        label=f"{label}.evidenceLabel",
    )
    source_anchor = _parse_source_anchor(
        data.get("source"),
        symbol=path.rsplit(".", 1)[-1],
        label=f"{label}.source",
    )
    return {
        "path": path,
        "restriction": _normalize_restriction(
            data.get("restriction"), label=f"{label}.restriction"
        ),
        "visibility": _normalize_visibility(data.get("visibility"), label=f"{label}.visibility"),
        "partial": _require_bool(data.get("partial", False), label=f"{label}.partial"),
        "inheritance": _relation_declarations(data.get("inherits", []), label=f"{label}.inherits"),
        "redeclarations": _redeclaration_declarations(
            data.get("redeclares", []),
            label=f"{label}.redeclares",
        ),
        "instantiated_by": _relation_declarations(
            data.get("instantiatedBy", []),
            label=f"{label}.instantiatedBy",
        ),
        "executable": _require_bool(data.get("executable"), label=f"{label}.executable"),
        "semantic_role": _normalize_scalar_claim(None, label=f"{label}.semantic_role"),
        "gui_role": _normalize_scalar_claim(data.get("guiRole"), label=f"{label}.guiRole"),
        "source_anchor": source_anchor,
        "evidence_label": evidence_label,
        "evidence": [_declaration_evidence(evidence_label)],
        "extensions": _extensions(
            data,
            {
                "path",
                "restriction",
                "visibility",
                "partial",
                "inherits",
                "redeclares",
                "instantiatedBy",
                "executable",
                "semanticRole",
                "guiRole",
                "evidenceLabel",
                "source",
            },
        ),
    }


def _compatibility_frame(data: Mapping[str, Any], *, index: int) -> dict[str, Any]:
    label = f"frames[{index}]"
    path = _require_string(data.get("path"), label=f"{label}.path")
    source_anchor = _parse_source_anchor(
        data.get("source"),
        symbol=path.rsplit(".", 1)[-1],
        label=f"{label}.source",
    )
    classes = _require_list(data.get("classes"), label=f"{label}.classes")
    return {
        "path": path,
        "source_path": source_anchor["path"],
        "source_hash_at_validation": None,
        "source_anchor": source_anchor,
        "restriction": _normalize_restriction(
            data.get("restriction"), label=f"{label}.restriction"
        ),
        "visibility": _normalize_visibility(data.get("visibility"), label=f"{label}.visibility"),
        "partial": _require_bool(data.get("partial", False), label=f"{label}.partial"),
        "inheritance": _relation_declarations(data.get("inherits", []), label=f"{label}.inherits"),
        "semantic_role": _normalize_scalar_claim(None, label=f"{label}.semantic_role"),
        "evidence_label": "CURRENT_IMPLEMENTATION",
        "evidence": [_declaration_evidence("CURRENT_IMPLEMENTATION")],
        "nested_classes": [
            _compatibility_node(
                _require_mapping(item, label=f"{label}.classes[{class_index}]"),
                frame_path=path,
                index=class_index,
            )
            for class_index, item in enumerate(classes)
        ],
        "ontology": _unresolved_ontology(),
        **{
            name: normalize_claim_section(None, label=f"{label}.{name}")
            for name in SEMANTIC_SECTION_NAMES
        },
        "extensions": _extensions(
            data,
            {
                "path",
                "source",
                "restriction",
                "visibility",
                "partial",
                "inherits",
                "semanticRole",
                "evidenceLabel",
                "classes",
            },
        ),
    }


def _import_compatibility_inventory(
    payload: Mapping[str, Any],
    *,
    source_path: Path,
) -> dict[str, Any]:
    schema = _require_string(payload.get("schema"), label="schema")
    if schema != COMPATIBLE_INVENTORY_SCHEMA:
        raise FrameManifestSchemaError(
            "UNSUPPORTED_SCHEMA",
            f"Unsupported compatibility schema: {schema!r}.",
        )
    frames = [
        _compatibility_frame(_require_mapping(item, label=f"frames[{index}]"), index=index)
        for index, item in enumerate(_require_list(payload.get("frames"), label="frames"))
    ]
    live = _require_mapping(payload.get("liveSource"), label="liveSource")
    declared_counts = copy.deepcopy(_require_mapping(payload.get("counts", {}), label="counts"))
    gui_boundary = payload.get("guiBoundary")
    manual_review = normalize_claim_section(None, label="manual_review_requirements")
    if isinstance(gui_boundary, Mapping):
        requirements = gui_boundary.get("requiresAuthorReview")
        if isinstance(requirements, list) and requirements:
            manual_review = {
                "state": "DECLARED",
                "items": copy.deepcopy(requirements),
                "evidence": [
                    {
                        "domain": "declaration",
                        "verification_mode": "schema_validated_declaration",
                        "evidence_label": _normalize_evidence_label(
                            gui_boundary.get("evidenceLabel", "REQUIRES_AUTHOR_GUI_REVIEW"),
                            label="guiBoundary.evidenceLabel",
                        ),
                        "status": "REQUIRES_AUTHOR_GUI_REVIEW",
                        "source": "guiBoundary.requiresAuthorReview",
                        "extensions": {},
                    }
                ],
                "extensions": {},
            }
    return {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "manifest_id": "phase8r1-frame-inventory",
        "compatibility_import": True,
        "source_inventory": {
            "schema": schema,
            "path": str(source_path),
            "phase": _optional_string(payload.get("phase"), label="phase"),
            "generated_on": _optional_string(payload.get("generatedOn"), label="generatedOn"),
            "declared_counts": declared_counts,
            "extensions": _extensions(
                payload,
                {
                    "schema",
                    "phase",
                    "generatedOn",
                    "liveSource",
                    "counts",
                    "frames",
                    "tutorialAuthority",
                },
            ),
        },
        "live_source": {
            "repository": _require_string(live.get("repository"), label="liveSource.repository"),
            "branch": _require_string(live.get("branch"), label="liveSource.branch"),
            "head": _require_string(live.get("head"), label="liveSource.head"),
            "extensions": _extensions(live, {"repository", "branch", "head"}),
        },
        "policies": dict(POLICIES),
        "frames": frames,
        "edges": [],
        "unresolved_relationships": [],
        "required_structural_gates": [],
        "manual_review_requirements": manual_review,
        "tutorial_authority": _compatibility_tutorial_authority(payload.get("tutorialAuthority")),
        "extensions": {},
    }


def _native_node(data: Mapping[str, Any], *, frame_path: str, index: int) -> dict[str, Any]:
    label = f"frames[{frame_path}].nested_classes[{index}]"
    path = _require_string(data.get("path"), label=f"{label}.path")
    path_leaf = path.rsplit(".", 1)[-1]
    evidence_label = _normalize_evidence_label(
        data.get("evidence_label"),
        label=f"{label}.evidence_label",
    )
    evidence = [
        validate_evidence_record(item, label=f"{label}.evidence[{evidence_index}]")
        for evidence_index, item in enumerate(
            _require_list(data.get("evidence", []), label=f"{label}.evidence")
        )
    ]
    if not evidence:
        evidence = [_declaration_evidence(evidence_label)]
    source_anchor = _parse_source_anchor(
        data.get("source_anchor"),
        symbol=path_leaf,
        label=f"{label}.source_anchor",
    )
    if source_anchor["symbol"] != path_leaf:
        raise FrameManifestValidationError(
            "SOURCE_ANCHOR_SYMBOL_MISMATCH",
            f"{label}.source_anchor.symbol must equal path leaf {path_leaf!r}.",
        )
    return {
        "path": path,
        "restriction": _normalize_restriction(
            data.get("restriction"), label=f"{label}.restriction"
        ),
        "visibility": _normalize_visibility(data.get("visibility"), label=f"{label}.visibility"),
        "partial": _require_bool(data.get("partial"), label=f"{label}.partial"),
        "inheritance": _relation_declarations(
            data.get("inheritance", []),
            label=f"{label}.inheritance",
        ),
        "redeclarations": _redeclaration_declarations(
            data.get("redeclarations", []),
            label=f"{label}.redeclarations",
        ),
        "instantiated_by": _relation_declarations(
            data.get("instantiated_by", []),
            label=f"{label}.instantiated_by",
        ),
        "executable": _require_bool(data.get("executable"), label=f"{label}.executable"),
        "semantic_role": _normalize_scalar_claim(
            data.get("semantic_role"), label=f"{label}.semantic_role"
        ),
        "gui_role": _normalize_scalar_claim(data.get("gui_role"), label=f"{label}.gui_role"),
        "source_anchor": source_anchor,
        "evidence_label": evidence_label,
        "evidence": evidence,
        "extensions": _extensions(
            data,
            {
                "path",
                "restriction",
                "visibility",
                "partial",
                "inheritance",
                "redeclarations",
                "instantiated_by",
                "executable",
                "semantic_role",
                "gui_role",
                "source_anchor",
                "evidence_label",
                "evidence",
                "extensions",
            },
        )
        | copy.deepcopy(data.get("extensions", {})),
    }


def _native_frame(data: Mapping[str, Any], *, index: int) -> dict[str, Any]:
    label = f"frames[{index}]"
    path = _require_string(data.get("path"), label=f"{label}.path")
    path_leaf = path.rsplit(".", 1)[-1]
    evidence_label = _normalize_evidence_label(
        data.get("evidence_label"),
        label=f"{label}.evidence_label",
    )
    source_path = _normalize_relative_source_path(
        data.get("source_path"),
        label=f"{label}.source_path",
    )
    source_anchor = _parse_source_anchor(
        data.get(
            "source_anchor",
            {"path": source_path, "line": None, "symbol": path_leaf},
        ),
        symbol=path_leaf,
        label=f"{label}.source_anchor",
    )
    if source_anchor["symbol"] != path_leaf:
        raise FrameManifestValidationError(
            "SOURCE_ANCHOR_SYMBOL_MISMATCH",
            f"{label}.source_anchor.symbol must equal path leaf {path_leaf!r}.",
        )
    if source_anchor["path"] != source_path:
        raise FrameManifestValidationError(
            "SOURCE_ANCHOR_PATH_MISMATCH",
            f"{label}.source_anchor.path differs from source_path.",
        )
    declared_frame_hash = _optional_string(
        data.get("source_hash_at_validation"),
        label=f"{label}.source_hash_at_validation",
    )
    if (
        declared_frame_hash is not None
        and source_anchor["source_hash_at_validation"] is not None
        and declared_frame_hash != source_anchor["source_hash_at_validation"]
    ):
        raise FrameManifestValidationError(
            "SOURCE_HASH_MISMATCH",
            f"{label} declares conflicting frame and anchor hashes.",
        )
    if declared_frame_hash is not None:
        source_anchor["source_hash_at_validation"] = declared_frame_hash
    evidence = [
        validate_evidence_record(item, label=f"{label}.evidence[{evidence_index}]")
        for evidence_index, item in enumerate(
            _require_list(data.get("evidence", []), label=f"{label}.evidence")
        )
    ]
    if not evidence:
        evidence = [_declaration_evidence(evidence_label)]
    nested = _require_list(data.get("nested_classes"), label=f"{label}.nested_classes")
    frame = {
        "path": path,
        "source_path": source_path,
        "source_hash_at_validation": declared_frame_hash,
        "source_anchor": source_anchor,
        "restriction": _normalize_restriction(
            data.get("restriction"), label=f"{label}.restriction"
        ),
        "visibility": _normalize_visibility(data.get("visibility"), label=f"{label}.visibility"),
        "partial": _require_bool(data.get("partial", False), label=f"{label}.partial"),
        "inheritance": _relation_declarations(
            data.get("inheritance", []),
            label=f"{label}.inheritance",
        ),
        "semantic_role": _normalize_scalar_claim(
            data.get("semantic_role"), label=f"{label}.semantic_role"
        ),
        "evidence_label": evidence_label,
        "evidence": evidence,
        "nested_classes": [
            _native_node(
                _require_mapping(item, label=f"{label}.nested_classes[{node_index}]"),
                frame_path=path,
                index=node_index,
            )
            for node_index, item in enumerate(nested)
        ],
        "ontology": _normalize_ontology(data.get("ontology"), label=f"{label}.ontology"),
        **{
            name: normalize_claim_section(data.get(name), label=f"{label}.{name}")
            for name in SEMANTIC_SECTION_NAMES
        },
        "extensions": _extensions(
            data,
            {
                "path",
                "source_path",
                "source_hash_at_validation",
                "source_anchor",
                "restriction",
                "visibility",
                "partial",
                "inheritance",
                "semantic_role",
                "evidence_label",
                "evidence",
                "nested_classes",
                "ontology",
                *SEMANTIC_SECTION_NAMES,
                "extensions",
            },
        )
        | copy.deepcopy(data.get("extensions", {})),
    }
    return frame


def _normalize_native_manifest(
    payload: Mapping[str, Any],
    *,
    source_path: Path,
) -> dict[str, Any]:
    schema_version = _require_string(payload.get("schema_version"), label="schema_version")
    if schema_version != MANIFEST_SCHEMA_VERSION:
        raise FrameManifestSchemaError(
            "UNSUPPORTED_SCHEMA",
            f"Unsupported manifest schema_version: {schema_version!r}.",
        )
    policies = _require_mapping(payload.get("policies"), label="policies")
    normalized_policies = {
        key: _require_bool(policies.get(key), label=f"policies.{key}") for key in POLICIES
    }
    live = _require_mapping(payload.get("live_source"), label="live_source")
    return {
        "schema_version": schema_version,
        "manifest_id": _require_string(payload.get("manifest_id"), label="manifest_id"),
        "compatibility_import": False,
        "source_inventory": copy.deepcopy(
            payload.get(
                "source_inventory",
                {
                    "schema": schema_version,
                    "path": str(source_path),
                    "phase": None,
                    "generated_on": None,
                    "declared_counts": {},
                    "extensions": {},
                },
            )
        ),
        "live_source": {
            "repository": _require_string(live.get("repository"), label="live_source.repository"),
            "branch": _require_string(live.get("branch"), label="live_source.branch"),
            "head": _require_string(live.get("head"), label="live_source.head"),
            "extensions": _extensions(live, {"repository", "branch", "head", "extensions"})
            | copy.deepcopy(live.get("extensions", {})),
        },
        "policies": normalized_policies,
        "frames": [
            _native_frame(_require_mapping(item, label=f"frames[{index}]"), index=index)
            for index, item in enumerate(_require_list(payload.get("frames"), label="frames"))
        ],
        "edges": [],
        "_declared_edges": copy.deepcopy(_require_list(payload.get("edges", []), label="edges")),
        "unresolved_relationships": [],
        "required_structural_gates": [],
        "manual_review_requirements": normalize_claim_section(
            payload.get("manual_review_requirements"),
            label="manual_review_requirements",
        ),
        "tutorial_authority": _normalize_tutorial_authority(payload.get("tutorial_authority")),
        "extensions": _extensions(
            payload,
            {
                "schema_version",
                "manifest_id",
                "compatibility_import",
                "source_inventory",
                "live_source",
                "policies",
                "frames",
                "edges",
                "unresolved_relationships",
                "required_structural_gates",
                "manual_review_requirements",
                "tutorial_authority",
                "extensions",
            },
        )
        | copy.deepcopy(payload.get("extensions", {})),
    }


def normalize_frame_manifest(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FrameManifestSchemaError(
            "MANIFEST_NOT_FOUND", f"Manifest file not found: {path}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise FrameManifestSchemaError(
            "MANIFEST_JSON_INVALID",
            f"Manifest file is not valid JSON: {path}: {exc}",
        ) from exc
    data = _require_mapping(payload, label="manifest")
    if data.get("schema") == COMPATIBLE_INVENTORY_SCHEMA:
        return _import_compatibility_inventory(data, source_path=path)
    if data.get("schema_version") == MANIFEST_SCHEMA_VERSION:
        return _normalize_native_manifest(data, source_path=path)
    declared = data.get("schema_version", data.get("schema"))
    raise FrameManifestSchemaError(
        "UNSUPPORTED_SCHEMA",
        f"Unsupported frame manifest schema: {declared!r}.",
    )


def _validate_tutorial_authority(authority: Mapping[str, Any]) -> None:
    path = _require_string(authority.get("path"), label="tutorial_authority.path")
    authoritative = _require_bool(
        authority.get("authoritative"),
        label="tutorial_authority.authoritative",
    )
    evidence_label = _normalize_evidence_label(
        authority.get("evidence_label"),
        label="tutorial_authority.evidence_label",
    )
    if path == "CybSim.UseCases.Tutorial" and authoritative:
        raise FrameManifestValidationError(
            "SUPERSEDED_TUTORIAL_AUTHORITY",
            "The superseded generated CybSim.UseCases.Tutorial tree cannot be selected as current authority.",
        )
    if path == "CybSim.UseCases.Tutorial" and evidence_label != "SUPERSEDED_GENERATED_TUTORIAL":
        raise FrameManifestValidationError(
            "SUPERSEDED_TUTORIAL_LABEL_REQUIRED",
            "CybSim.UseCases.Tutorial must retain SUPERSEDED_GENERATED_TUTORIAL evidence.",
        )


def _validate_manifest_structure(manifest: dict[str, Any]) -> tuple[set[str], set[str]]:
    if manifest.get("policies") != POLICIES:
        raise FrameManifestValidationError(
            "POLICY_MISMATCH",
            "Frame manifest must preserve both fixed Phase 8R2I policy flags as true.",
        )
    frames = manifest["frames"]
    if not frames:
        raise FrameManifestValidationError(
            "EMPTY_MANIFEST", "Frame manifest must contain at least one frame."
        )
    frame_paths: set[str] = set()
    node_paths: set[str] = set()
    for frame_index, frame in enumerate(frames):
        frame_path = _validate_modelica_path(
            frame.get("path"),
            label=f"frames[{frame_index}].path",
        )
        if frame_path in frame_paths or frame_path in node_paths:
            raise FrameManifestValidationError(
                "DUPLICATE_PATH",
                f"Duplicate frame/member path: {frame_path}.",
            )
        frame_paths.add(frame_path)
        _normalize_restriction(frame.get("restriction"), label=f"frames[{frame_path}].restriction")
        _normalize_visibility(frame.get("visibility"), label=f"frames[{frame_path}].visibility")
        _normalize_evidence_label(
            frame.get("evidence_label"),
            label=f"frames[{frame_path}].evidence_label",
        )
        for evidence_index, evidence in enumerate(frame.get("evidence", [])):
            validate_evidence_record(
                evidence,
                label=f"frames[{frame_path}].evidence[{evidence_index}]",
            )
        for node_index, node in enumerate(frame["nested_classes"]):
            node_path = _validate_modelica_path(
                node.get("path"),
                label=f"frames[{frame_path}].nested_classes[{node_index}].path",
            )
            if not node_path.startswith(frame_path + "."):
                raise FrameManifestValidationError(
                    "NODE_OUTSIDE_FRAME",
                    f"Nested node {node_path} is not contained by frame {frame_path}.",
                )
            if node_path in node_paths or node_path in frame_paths:
                raise FrameManifestValidationError(
                    "DUPLICATE_PATH",
                    f"Duplicate frame/member path: {node_path}.",
                )
            node_paths.add(node_path)
            _normalize_restriction(
                node.get("restriction"),
                label=f"nodes[{node_path}].restriction",
            )
            _normalize_visibility(
                node.get("visibility"),
                label=f"nodes[{node_path}].visibility",
            )
            _normalize_evidence_label(
                node.get("evidence_label"),
                label=f"nodes[{node_path}].evidence_label",
            )
            for evidence_index, evidence in enumerate(node.get("evidence", [])):
                validate_evidence_record(
                    evidence,
                    label=f"nodes[{node_path}].evidence[{evidence_index}]",
                )
    declared_counts = manifest.get("source_inventory", {}).get("declared_counts", {})
    if isinstance(declared_counts, Mapping) and declared_counts:
        integer_counts = [
            value
            for value in declared_counts.values()
            if isinstance(value, int) and not isinstance(value, bool)
        ]
        if integer_counts and sum(integer_counts) != len(frames):
            raise FrameManifestValidationError(
                "DECLARED_FRAME_COUNT_MISMATCH",
                "Compatibility inventory frame counts do not match frames[].",
            )
    _validate_tutorial_authority(manifest["tutorial_authority"])
    return frame_paths, node_paths


def _resolve_reference(
    reference: str,
    *,
    frame_path: str,
    all_paths: set[str],
) -> tuple[str, str | None, str | None, str]:
    text = reference.strip()
    if _BUILTIN_EXPRESSION_RE.fullmatch(text):
        return "NOT_APPLICABLE", None, None, "Modelica builtin/type expression"
    if text in all_paths:
        return "RESOLVED", text, "internal", "exact manifest path"
    local_candidate = f"{frame_path}.{text}"
    if local_candidate in all_paths:
        return "RESOLVED", local_candidate, "internal", "exact frame-local path"
    if _MODELICA_PATH_RE.fullmatch(text):
        if text.startswith(frame_path + "."):
            return "DANGLING", text, "internal", "missing declared frame-local node"
        return "RESOLVED", text, "external", "fully qualified external CybSim path"
    return "UNRESOLVED", None, None, "reference is not an exact typed node path"


def _edge_payload(
    *,
    edge_type: str,
    source: str,
    target: str,
    target_scope: str,
    evidence_label: str,
    origin_field: str,
) -> dict[str, Any]:
    return {
        "edge_type": edge_type,
        "source": source,
        "target": target,
        "target_scope": target_scope,
        "evidence_label": evidence_label,
        "verification_mode": "schema_validated_declaration",
        "origin_field": origin_field,
        "extensions": {},
    }


def _append_edge(
    edges: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    edge: dict[str, Any],
) -> None:
    key = (edge["edge_type"], edge["source"], edge["target"])
    if key not in seen:
        seen.add(key)
        edges.append(edge)


def _record_relation_resolution(
    declaration: dict[str, Any],
    *,
    relation_type: str,
    owner: str,
    frame_path: str,
    all_paths: set[str],
    edges: list[dict[str, Any]],
    seen_edges: set[tuple[str, str, str]],
    unresolved: list[dict[str, Any]],
    evidence_label: str,
    reverse: bool = False,
    strict_internal: bool = False,
) -> None:
    reference = declaration["reference"]
    state, target, target_scope, reason = _resolve_reference(
        reference,
        frame_path=frame_path,
        all_paths=all_paths,
    )
    if strict_internal and (state != "RESOLVED" or target_scope != "internal"):
        raise FrameManifestValidationError(
            "DANGLING_EDGE",
            f"{owner} declares missing nested target {reference!r}.",
        )
    if state == "DANGLING":
        if relation_type == "inheritance":
            raise FrameManifestValidationError(
                "DANGLING_EDGE",
                f"{owner} declares dangling inheritance target {reference!r}.",
            )
        state = "UNRESOLVED"
    if reverse and state == "RESOLVED" and target_scope != "internal":
        state = "UNRESOLVED"
        target = None
        target_scope = None
        reason = "instantiated_by does not identify an internal manifest node"
    declaration["resolution"] = {
        "state": state,
        "target": target,
        "target_scope": target_scope,
        "reason": reason,
    }
    if state == "RESOLVED" and target is not None and target_scope is not None:
        source_path, target_path = (target, owner) if reverse else (owner, target)
        _append_edge(
            edges,
            seen_edges,
            _edge_payload(
                edge_type=relation_type,
                source=source_path,
                target=target_path,
                target_scope=target_scope if not reverse else "internal",
                evidence_label=evidence_label,
                origin_field="instantiated_by" if reverse else relation_type,
            ),
        )
    elif state == "UNRESOLVED":
        unresolved.append(
            {
                "relation_type": relation_type,
                "owner": owner,
                "reference": reference,
                "state": "UNRESOLVED",
                "reason": reason,
            }
        )


def _resolve_redeclaration(
    declaration: dict[str, Any],
    *,
    owner: str,
    frame_path: str,
    all_paths: set[str],
    edges: list[dict[str, Any]],
    seen_edges: set[tuple[str, str, str]],
    unresolved: list[dict[str, Any]],
    evidence_label: str,
) -> None:
    raw = declaration["declaration"]
    target_reference = raw.split("=", 1)[1].strip() if "=" in raw else raw.strip()
    target_reference = re.sub(r"\s*\([^)]*undefined[^)]*\)\s*$", "", target_reference).strip()
    state, target, target_scope, reason = _resolve_reference(
        target_reference,
        frame_path=frame_path,
        all_paths=all_paths,
    )
    if state == "DANGLING":
        state = "UNRESOLVED"
    declaration["resolution"] = {
        "state": state,
        "target": target,
        "target_scope": target_scope,
        "reason": reason,
    }
    if state == "RESOLVED" and target is not None and target_scope is not None:
        _append_edge(
            edges,
            seen_edges,
            _edge_payload(
                edge_type="redeclaration",
                source=owner,
                target=target,
                target_scope=target_scope,
                evidence_label=evidence_label,
                origin_field="redeclarations",
            ),
        )
    elif state == "UNRESOLVED":
        unresolved.append(
            {
                "relation_type": "redeclaration",
                "owner": owner,
                "reference": raw,
                "state": "UNRESOLVED",
                "reason": reason,
            }
        )


def _validate_declared_edge(
    value: Any,
    *,
    index: int,
    all_paths: set[str],
) -> dict[str, Any]:
    data = _require_mapping(value, label=f"edges[{index}]")
    edge_type = _require_string(data.get("edge_type"), label=f"edges[{index}].edge_type")
    if edge_type not in EDGE_TYPES:
        raise FrameManifestSchemaError(
            "INVALID_EDGE_TYPE",
            f"edges[{index}].edge_type must be one of {sorted(EDGE_TYPES)}.",
        )
    source = _require_string(data.get("source"), label=f"edges[{index}].source")
    target = _require_string(data.get("target"), label=f"edges[{index}].target")
    target_scope = _require_string(
        data.get("target_scope", "internal"),
        label=f"edges[{index}].target_scope",
    )
    if source not in all_paths:
        raise FrameManifestValidationError(
            "DANGLING_EDGE",
            f"edges[{index}] has missing source node {source!r}.",
        )
    if target_scope == "internal" and target not in all_paths:
        raise FrameManifestValidationError(
            "DANGLING_EDGE",
            f"edges[{index}] has missing internal target node {target!r}.",
        )
    if target_scope == "external" and not _MODELICA_PATH_RE.fullmatch(target):
        raise FrameManifestValidationError(
            "INVALID_EXTERNAL_EDGE",
            f"edges[{index}] external target is not fully qualified: {target!r}.",
        )
    if target_scope not in {"internal", "external"}:
        raise FrameManifestSchemaError(
            "INVALID_TARGET_SCOPE",
            f"edges[{index}].target_scope must be internal or external.",
        )
    evidence_label = _normalize_evidence_label(
        data.get("evidence_label"),
        label=f"edges[{index}].evidence_label",
    )
    verification_mode = _require_string(
        data.get("verification_mode"),
        label=f"edges[{index}].verification_mode",
    )
    if verification_mode != "schema_validated_declaration":
        raise FrameManifestValidationError(
            "EDGE_VERIFICATION_CONFLATION",
            "Typed graph edges in a frame manifest are declarations; runtime or GUI verification belongs to evidence.",
        )
    return {
        "edge_type": edge_type,
        "source": source,
        "target": target,
        "target_scope": target_scope,
        "evidence_label": evidence_label,
        "verification_mode": verification_mode,
        "origin_field": _optional_string(
            data.get("origin_field"),
            label=f"edges[{index}].origin_field",
        ),
        "extensions": _extensions(
            data,
            {
                "edge_type",
                "source",
                "target",
                "target_scope",
                "evidence_label",
                "verification_mode",
                "origin_field",
                "extensions",
            },
        )
        | copy.deepcopy(data.get("extensions", {})),
    }


def _build_frame_graph(
    manifest: dict[str, Any],
    *,
    frame_paths: set[str],
    node_paths: set[str],
) -> None:
    all_paths = frame_paths | node_paths
    edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str, str]] = set()
    unresolved: list[dict[str, Any]] = []
    structural_gates: list[dict[str, Any]] = []
    for frame in manifest["frames"]:
        frame_path = frame["path"]
        for declaration in frame["inheritance"]:
            _record_relation_resolution(
                declaration,
                relation_type="inheritance",
                owner=frame_path,
                frame_path=frame_path,
                all_paths=all_paths,
                edges=edges,
                seen_edges=seen_edges,
                unresolved=unresolved,
                evidence_label=frame["evidence_label"],
            )
        for node in frame["nested_classes"]:
            node_path = node["path"]
            for declaration in node["inheritance"]:
                _record_relation_resolution(
                    declaration,
                    relation_type="inheritance",
                    owner=node_path,
                    frame_path=frame_path,
                    all_paths=all_paths,
                    edges=edges,
                    seen_edges=seen_edges,
                    unresolved=unresolved,
                    evidence_label=node["evidence_label"],
                )
            for declaration in node["redeclarations"]:
                _resolve_redeclaration(
                    declaration,
                    owner=node_path,
                    frame_path=frame_path,
                    all_paths=all_paths,
                    edges=edges,
                    seen_edges=seen_edges,
                    unresolved=unresolved,
                    evidence_label=node["evidence_label"],
                )
            for declaration in node["instantiated_by"]:
                _record_relation_resolution(
                    declaration,
                    relation_type="instantiation",
                    owner=node_path,
                    frame_path=frame_path,
                    all_paths=all_paths,
                    edges=edges,
                    seen_edges=seen_edges,
                    unresolved=unresolved,
                    evidence_label=node["evidence_label"],
                    reverse=True,
                )
            for reference in node["extensions"].get("instantiatesNestedClasses", []) or []:
                declaration = {
                    "reference": _require_string(
                        reference,
                        label=f"{node_path}.extensions.instantiatesNestedClasses[]",
                    ),
                    "resolution": {},
                    "extensions": {},
                }
                _record_relation_resolution(
                    declaration,
                    relation_type="instantiation",
                    owner=node_path,
                    frame_path=frame_path,
                    all_paths=all_paths,
                    edges=edges,
                    seen_edges=seen_edges,
                    unresolved=unresolved,
                    evidence_label=node["evidence_label"],
                    strict_internal=True,
                )
            if node["executable"]:
                structural_gates.append(
                    {
                        "node_path": node_path,
                        "required": True,
                        "evidence_domain": "class_package_structural",
                        "stages": ["load", "exists", "restriction", "check", "instantiate"],
                    }
                )
    for index, declared in enumerate(manifest.pop("_declared_edges", [])):
        edge = _validate_declared_edge(declared, index=index, all_paths=all_paths)
        _append_edge(edges, seen_edges, edge)
    manifest["edges"] = sorted(
        edges,
        key=lambda item: (item["edge_type"], item["source"], item["target"]),
    )
    manifest["unresolved_relationships"] = sorted(
        unresolved,
        key=lambda item: (item["owner"], item["relation_type"], item["reference"]),
    )
    manifest["required_structural_gates"] = sorted(
        structural_gates,
        key=lambda item: item["node_path"],
    )


def _source_declaration_pattern(symbol: str, restriction: str) -> re.Pattern[str]:
    escaped = re.escape(symbol)
    if restriction == "operator":
        restriction_pattern = r"operator(?:\s+(?:record|function))?"
    elif restriction == "unknown":
        restriction_pattern = r"(?:block|class|connector|function|model|operator(?:\s+(?:record|function))?|package|record|type)"
    else:
        restriction_pattern = re.escape(restriction)
    return re.compile(
        (
            r"^\s*"
            r"(?:(?:encapsulated|expandable|final|impure|inner|outer|partial|"
            r"protected|public|pure|redeclare|replaceable)\s+)*"
            rf"{restriction_pattern}\s+{escaped}\b"
        ),
        flags=re.IGNORECASE,
    )


def _modelica_code_lines(text: str) -> list[str]:
    output: list[str] = []
    index = 0
    state = "code"
    while index < len(text):
        char = text[index]
        following = text[index + 1] if index + 1 < len(text) else ""
        if state == "code":
            if char == "/" and following == "/":
                output.extend((" ", " "))
                index += 2
                state = "line_comment"
                continue
            if char == "/" and following == "*":
                output.extend((" ", " "))
                index += 2
                state = "block_comment"
                continue
            if char == '"':
                output.append(" ")
                index += 1
                state = "string"
                continue
            output.append(char)
            index += 1
            continue
        if state == "line_comment":
            if char == "\n":
                output.append("\n")
                state = "code"
            else:
                output.append(" ")
            index += 1
            continue
        if state == "block_comment":
            if char == "*" and following == "/":
                output.extend((" ", " "))
                index += 2
                state = "code"
                continue
            output.append("\n" if char == "\n" else " ")
            index += 1
            continue
        if char == "\\" and following:
            output.append(" ")
            output.append("\n" if following == "\n" else " ")
            index += 2
            continue
        if char == '"':
            output.append(" ")
            index += 1
            state = "code"
            continue
        output.append("\n" if char == "\n" else " ")
        index += 1
    return "".join(output).splitlines()


def _contained_source_file(cybsim_root: Path, source_path: str) -> Path:
    pure = PurePosixPath(_normalize_relative_source_path(source_path, label="source path"))
    resolved_root = cybsim_root.resolve(strict=True)
    candidate = (resolved_root / Path(*pure.parts)).resolve(strict=False)
    try:
        candidate.relative_to(resolved_root)
    except ValueError as exc:
        raise FrameManifestValidationError(
            "SOURCE_PATH_ESCAPE",
            f"Source path resolves outside CYBSIM_ROOT: {source_path!r}.",
        ) from exc
    if not candidate.is_file():
        raise FrameManifestValidationError(
            "SOURCE_FILE_MISSING",
            f"Declared source file does not exist: {source_path}.",
        )
    resolved_candidate = candidate.resolve(strict=True)
    try:
        resolved_candidate.relative_to(resolved_root)
    except ValueError as exc:
        raise FrameManifestValidationError(
            "SOURCE_PATH_ESCAPE",
            f"Source file resolves outside CYBSIM_ROOT: {source_path!r}.",
        ) from exc
    return resolved_candidate


def _verify_anchor(
    anchor: dict[str, Any],
    *,
    restriction: str,
    cybsim_root: Path,
    file_cache: dict[str, tuple[Path, bytes, list[str], str]],
    require_declared_line: bool,
) -> dict[str, Any]:
    source_path = anchor["path"]
    cached = file_cache.get(source_path)
    if cached is None:
        resolved = _contained_source_file(cybsim_root, source_path)
        raw = resolved.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise FrameManifestValidationError(
                "SOURCE_ENCODING_ERROR",
                f"Source file is not UTF-8: {source_path}.",
            ) from exc
        cached = (resolved, raw, _modelica_code_lines(text), hashlib.sha256(raw).hexdigest())
        file_cache[source_path] = cached
    resolved, _, lines, source_hash = cached
    declared_hash = anchor.get("source_hash_at_validation")
    if declared_hash is not None and declared_hash != source_hash:
        raise FrameManifestValidationError(
            "SOURCE_HASH_MISMATCH",
            f"Declared source hash is stale for {source_path}.",
        )
    symbol = anchor["symbol"]
    pattern = _source_declaration_pattern(symbol, restriction)
    line = anchor.get("line")
    if require_declared_line and line is None:
        raise FrameManifestValidationError(
            "SOURCE_ANCHOR_MISSING",
            f"Nested node {symbol} must declare an exact source line.",
        )
    if line is not None:
        if line <= 0 or line > len(lines) or pattern.search(lines[line - 1]) is None:
            raise FrameManifestValidationError(
                "SOURCE_ANCHOR_MISMATCH",
                f"Source anchor {source_path}:{line} does not contain the exact {restriction} declaration for {symbol}.",
            )
        matched_line = line
    else:
        matches = [index for index, text in enumerate(lines, start=1) if pattern.search(text)]
        if len(matches) != 1:
            raise FrameManifestValidationError(
                "SOURCE_ANCHOR_MISMATCH",
                f"Source anchor for {symbol} in {source_path} is not unique (matches={matches}).",
            )
        matched_line = matches[0]
    anchor["line"] = matched_line
    anchor["source_hash_at_validation"] = source_hash
    return {
        "path": source_path,
        "resolved_path": str(resolved),
        "line": matched_line,
        "symbol": symbol,
        "restriction": restriction,
        "sha256": source_hash,
        "status": "PASS",
    }


def _append_source_evidence(target: dict[str, Any], anchor: Mapping[str, Any]) -> None:
    target["evidence"] = [
        evidence
        for evidence in target.get("evidence", [])
        if not (
            evidence.get("domain") == "source"
            and evidence.get("verification_mode") == "exact_source_anchor_verified"
        )
    ]
    target["evidence"].append(
        {
            "domain": "source",
            "verification_mode": "exact_source_anchor_verified",
            "evidence_label": "CURRENT_IMPLEMENTATION",
            "status": "PASS",
            "source": f"{anchor['path']}:{anchor['line']}",
            "extensions": {"sha256": anchor["sha256"]},
        }
    )


def _validate_extension_anchors(
    frame: dict[str, Any],
    *,
    cybsim_root: Path,
    file_cache: dict[str, tuple[Path, bytes, list[str], str]],
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    values = frame.get("extensions", {}).get("analyticRecProtectedFunctions")
    if not isinstance(values, list):
        return results
    for index, item in enumerate(values):
        data = _require_mapping(
            item,
            label=f"{frame['path']}.extensions.analyticRecProtectedFunctions[{index}]",
        )
        path = _require_string(
            data.get("path"),
            label=f"{frame['path']}.extensions.analyticRecProtectedFunctions[{index}].path",
        )
        _validate_modelica_path(
            path,
            label=f"{frame['path']}.extensions.analyticRecProtectedFunctions[{index}].path",
        )
        restriction = _normalize_restriction(
            data.get("restriction"),
            label=f"{path}.restriction",
        )
        _normalize_visibility(data.get("visibility"), label=f"{path}.visibility")
        anchor = _parse_source_anchor(
            data.get("source"),
            symbol=path.rsplit(".", 1)[-1],
            label=f"{path}.source",
        )
        results.append(
            _verify_anchor(
                anchor,
                restriction=restriction,
                cybsim_root=cybsim_root,
                file_cache=file_cache,
                require_declared_line=True,
            )
        )
    return results


def _verify_sources(
    manifest: dict[str, Any],
    *,
    cybsim_root: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    file_cache: dict[str, tuple[Path, bytes, list[str], str]] = {}
    frame_anchors: list[dict[str, Any]] = []
    node_anchors: list[dict[str, Any]] = []
    extension_anchors: list[dict[str, Any]] = []
    for frame in manifest["frames"]:
        frame_anchor = _verify_anchor(
            frame["source_anchor"],
            restriction=frame["restriction"],
            cybsim_root=cybsim_root,
            file_cache=file_cache,
            require_declared_line=False,
        )
        frame["source_hash_at_validation"] = frame_anchor["sha256"]
        _append_source_evidence(frame, frame_anchor)
        frame_anchors.append(frame_anchor)
        for node in frame["nested_classes"]:
            node_anchor = _verify_anchor(
                node["source_anchor"],
                restriction=node["restriction"],
                cybsim_root=cybsim_root,
                file_cache=file_cache,
                require_declared_line=True,
            )
            _append_source_evidence(node, node_anchor)
            node_anchors.append(node_anchor)
        extension_anchors.extend(
            _validate_extension_anchors(
                frame,
                cybsim_root=cybsim_root,
                file_cache=file_cache,
            )
        )
    source_files = [
        {
            "path": source_path,
            "resolved_path": str(cached[0]),
            "sha256": cached[3],
        }
        for source_path, cached in sorted(file_cache.items())
    ]
    return source_files, frame_anchors + node_anchors, extension_anchors


def _write_log(report: Mapping[str, Any], path: Path) -> None:
    validation = report.get("frame_manifest_validation", {})
    counts = validation.get("counts", {}) if isinstance(validation, Mapping) else {}
    lines = [
        "CybSim frame manifest validation",
        f"tool: {report.get('tool')}",
        f"status: {report.get('status')}",
        f"exit_code: {report.get('exit_code')}",
        f"manifest_id: {validation.get('manifest_id') if isinstance(validation, Mapping) else None}",
        f"source_schema: {validation.get('source_schema') if isinstance(validation, Mapping) else None}",
        f"frames: {counts.get('frames') if isinstance(counts, Mapping) else None}",
        f"nodes: {counts.get('nodes') if isinstance(counts, Mapping) else None}",
        f"edges: {counts.get('edges') if isinstance(counts, Mapping) else None}",
        f"unresolved_relationships: {counts.get('unresolved_relationships') if isinstance(counts, Mapping) else None}",
        f"started_at: {report.get('started_at')}",
        f"finished_at: {report.get('finished_at')}",
        "",
        "diagnostics:",
    ]
    for diagnostic in report.get("diagnostics", []) or []:
        if isinstance(diagnostic, Mapping):
            lines.append(
                f"  - {diagnostic.get('severity')} {diagnostic.get('code')}: {diagnostic.get('message')}"
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _finish_report(
    report: dict[str, Any],
    *,
    paths: Any,
    finished_at: str,
) -> None:
    report["finished_at"] = finished_at
    report["exit_code"] = EXIT_CODES.get(
        str(report.get("status")), EXIT_CODES[STATUS_INTERNAL_ERROR]
    )
    write_json_report(report, paths.json_path)
    _write_log(report, paths.log_path)


def run_frame_manifest_validation(
    *,
    repo_root: Path,
    cybsim_root: Path,
    manifest_path: Path,
    run_id: str | None,
    json_out: str | Path | None,
    now: dt.datetime | None = None,
) -> tuple[int, dict[str, Any]]:
    repo_root = repo_root.resolve(strict=False)
    cybsim_root = cybsim_root.resolve(strict=False)
    manifest_path = manifest_path.resolve(strict=False)
    started_at = (now or dt.datetime.now()).isoformat(timespec="seconds")
    pyx_git = collect_git_identity(repo_root)
    cybsim_git = collect_git_identity(cybsim_root)
    verify_independent_git_roots(pyx_git, cybsim_git)
    package_mo = verify_package_mo(cybsim_root)
    paths = allocate_run_paths(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        tool_name=TOOL_NAME,
        run_id=run_id,
        json_out=json_out,
        now=now,
    )
    report = make_base_report(
        tool=TOOL_NAME,
        paths=paths,
        pyx_git=pyx_git,
        cybsim_git=cybsim_git,
        started_at=started_at,
    )
    report["artifacts"]["manifest"] = str(manifest_path)
    report["artifacts"]["package_mo"] = str(package_mo)
    report["frame_manifest_validation"] = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "manifest_id": None,
        "source_schema": None,
        "compatibility_import": False,
        "policies": dict(POLICIES),
        "live_source": None,
        "counts": {
            "frames": 0,
            "nodes": 0,
            "edges": 0,
            "unresolved_relationships": 0,
            "required_structural_gates": 0,
            "source_files": 0,
            "verified_anchors": 0,
            "verified_extension_anchors": 0,
        },
        "manifest": None,
        "source_files": [],
        "edges": [],
        "unresolved_summary": {},
        "verification": {},
        "tutorial_authority": None,
    }
    try:
        manifest = normalize_frame_manifest(manifest_path)
        compatibility_import = bool(manifest["compatibility_import"])
        source_schema = (
            COMPATIBLE_INVENTORY_SCHEMA if compatibility_import else MANIFEST_SCHEMA_VERSION
        )
        frame_paths, node_paths = _validate_manifest_structure(manifest)
        declared_head = manifest["live_source"]["head"]
        if declared_head != cybsim_git.head:
            raise FrameManifestValidationError(
                "LIVE_HEAD_MISMATCH",
                f"Manifest live-source HEAD {declared_head!r} does not match current CybSim HEAD {cybsim_git.head!r}.",
            )
        _build_frame_graph(
            manifest,
            frame_paths=frame_paths,
            node_paths=node_paths,
        )
        source_files, anchors, extension_anchors = _verify_sources(
            manifest,
            cybsim_root=cybsim_root,
        )
        unresolved_by_type: dict[str, int] = {}
        for item in manifest["unresolved_relationships"]:
            relation_type = item["relation_type"]
            unresolved_by_type[relation_type] = unresolved_by_type.get(relation_type, 0) + 1
        validation = report["frame_manifest_validation"]
        validation.update(
            {
                "manifest_id": manifest["manifest_id"],
                "source_schema": source_schema,
                "compatibility_import": compatibility_import,
                "policies": copy.deepcopy(manifest["policies"]),
                "live_source": copy.deepcopy(manifest["live_source"]),
                "counts": {
                    "frames": len(frame_paths),
                    "nodes": len(node_paths),
                    "edges": len(manifest["edges"]),
                    "unresolved_relationships": len(manifest["unresolved_relationships"]),
                    "required_structural_gates": len(manifest["required_structural_gates"]),
                    "source_files": len(source_files),
                    "verified_anchors": len(anchors),
                    "verified_extension_anchors": len(extension_anchors),
                },
                "manifest": manifest,
                "source_files": source_files,
                "edges": copy.deepcopy(manifest["edges"]),
                "unresolved_summary": {
                    "state": "UNRESOLVED" if unresolved_by_type else "AUDITED_EMPTY",
                    "by_relation_type": dict(sorted(unresolved_by_type.items())),
                },
                "verification": {
                    "unique_paths": "PASS",
                    "edge_integrity": "PASS",
                    "evidence_labels": "PASS",
                    "source_containment": "PASS",
                    "source_anchors": "PASS",
                    "source_hashes": "COMPUTED",
                    "live_head": {
                        "status": "PASS",
                        "declared": declared_head,
                        "actual": cybsim_git.head,
                    },
                    "openmodelica": "NOT_RUN",
                    "runtime": "NOT_RUN",
                    "manual_gui": "NOT_RUN",
                },
                "tutorial_authority": copy.deepcopy(manifest["tutorial_authority"]),
            }
        )
    except FrameManifestError as exc:
        report["status"] = (
            STATUS_TOOL_ERROR if isinstance(exc, FrameManifestSchemaError) else STATUS_SOURCE_ERROR
        )
        report["diagnostics"].append(
            CybSimDiagnostic(
                code=exc.code,
                message=str(exc),
                source=TOOL_NAME,
            ).to_dict()
        )
    except Exception as exc:  # pragma: no cover - defensive report boundary
        report["status"] = STATUS_INTERNAL_ERROR
        report["diagnostics"].append(
            CybSimDiagnostic(
                code="UNEXPECTED_FRAME_MANIFEST_ERROR",
                message=f"{type(exc).__name__}: {exc}",
                source=TOOL_NAME,
                exception_type=type(exc).__name__,
                exception_message=str(exc),
            ).to_dict()
        )
    _finish_report(
        report,
        paths=paths,
        finished_at=(now or dt.datetime.now()).isoformat(timespec="seconds"),
    )
    return int(report["exit_code"]), report


def _resolve_user_path(value: str | Path, *, base: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return path.resolve(strict=False)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate a cybsim-frame-manifest-v1 document or compatibility-import "
            "a Phase 8R1 cybsim-frame-inventory-v1 artifact."
        )
    )
    parser.add_argument(
        "--manifest", required=True, help="Frame manifest or Phase 8R1 inventory JSON path."
    )
    parser.add_argument(
        "--cybsim-root", help="Independent CybSim repository root containing package.mo."
    )
    parser.add_argument("--run-id", help="Stable run id used below notes/agent-runs/YYYY-MM-DD/.")
    parser.add_argument("--json-out", help="Optional safe JSON report path outside CYBSIM_ROOT.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        repo_root = find_repo_root()
        cybsim_root = resolve_cybsim_root(repo_root, explicit=args.cybsim_root)
        manifest_path = _resolve_user_path(args.manifest, base=repo_root)
        if args.json_out is not None:
            reject_inside_cybsim(
                _resolve_user_path(args.json_out, base=repo_root),
                cybsim_root=cybsim_root,
                label="JSON report",
            )
        exit_code, report = run_frame_manifest_validation(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            manifest_path=manifest_path,
            run_id=args.run_id,
            json_out=args.json_out,
        )
    except (AgentToolError, FrameManifestError, ValueError) as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_TOOL_ERROR]
    except Exception as exc:  # pragma: no cover - defensive CLI boundary
        print(f"ERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_CODES[STATUS_INTERNAL_ERROR]
    validation = report["frame_manifest_validation"]
    print(f"STATUS={report['status']}")
    print(f"EXIT_CODE={exit_code}")
    print(f"JSON_REPORT={report['artifacts']['json_report']}")
    print(f"LOG={report['artifacts']['log']}")
    print(f"FRAME_COUNT={validation['counts']['frames']}")
    print(f"NODE_COUNT={validation['counts']['nodes']}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

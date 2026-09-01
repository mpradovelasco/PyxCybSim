"""Production request and evidence layer for CybSim book figures.

The book owns declarative intent.  This module derives operational paths,
prepares manual-capture sheets, ingests preserved PNG evidence, renders plots
from normalized data, and records observed state in generated manifests.
It deliberately contains no CybSim-specific scientific model logic.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import os
import platform
import re
import shutil
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

REQUEST_SCHEMA_VERSION = "cybsim-book-figure-request-v1"
CAPTURE_SHEET_SCHEMA_VERSION = "cybsim-book-capture-sheet-v1"
MANIFEST_SCHEMA_VERSION = "cybsim-book-figure-manifest-v1"
SUMMARY_SCHEMA_VERSION = "cybsim-book-figure-verification-v1"
REVIEW_SCHEMA_VERSION = "cybsim-book-figure-review-v1"
EXECUTION_EVIDENCE_SCHEMA_VERSION = "cybsim-book-figure-execution-evidence-v1"
PRODUCTION_RENDERER_CONTRACT_VERSION = "cybsim-book-figure-renderer-v1"
SCIENTIFIC_RENDERER_CONTRACT_VERSION = "cybsim-book-scientific-renderer-v2"
BOOK_NATIVE_RENDERER_CONTRACT_VERSION = "cybsim-book-source-derived-renderer-v1"

REQUEST_KINDS = frozenset({"scientific_plot", "omedit_capture", "book_native"})
REVIEW_VALUES = frozenset({"author_review_required", "approved", "rejected"})
FRESHNESS_VALUES = frozenset({"current", "stale", "missing"})
VALIDATION_VALUES = frozenset({"pass", "invalid", "not_run"})
LEGACY_CAMPAIGN_DISPOSITIONS = frozenset(
    {
        "PRE10G_CURRENT_APPROVED",
        "PHASE10G_EXECUTION_READY",
        "PHASE10G_EXECUTED_AND_VALIDATED",
        "PHASE10G_CURRENT_APPROVED",
        "GENUINELY_STALE",
        "EXPECTED_FUTURE_OUTPUT",
        "MISSING_REQUIRED_INPUT",
        "MISSING_REQUIRED_OUTPUT",
        "AUTHOR_REVIEW_REQUIRED",
        "INVALID",
    }
)
GENERIC_CAMPAIGN_DISPOSITIONS = frozenset(
    {
        "DECLARED_OR_PROPOSED",
        "READY_FOR_AUTHORIZED_PHASE",
        "EXECUTED_OR_PRODUCED_AND_VALIDATED",
        "CURRENT_APPROVED",
        "GENUINELY_STALE",
        "MISSING_REQUIRED_INPUT",
        "MISSING_REQUIRED_OUTPUT",
        "INVALID",
    }
)
BOOK_LAYOUTS: dict[str, dict[str, float]] = {
    "cybsim_6x9": {
        "latex_text_width_pt": 342.56021,
        "tex_points_per_inch": 72.27,
        "minimum_effective_dpi": 300.0,
    }
}

LAYOUT_PROFILES: dict[str, dict[str, Any]] = {
    "scientific_standard": {
        "kind": "scientific_plot",
        "width_fraction": 1.0,
        "vector_publication": True,
        "figure_size_inches": [6.0, 4.0],
    },
    "scientific_compact": {
        "kind": "scientific_plot",
        "width_fraction": 1.0,
        "vector_publication": True,
        "figure_size_inches": [6.0, 3.2],
    },
    "source_context": {
        "kind": "omedit_capture",
        "width_fraction": 1.0,
        "editorial_rule": (
            "Preserve useful class and navigation context; token-level source "
            "readability is not required."
        ),
    },
    "modelica_diagram": {
        "kind": "omedit_capture",
        "width_fraction": 0.88,
    },
    "library_browser": {
        "kind": "omedit_capture",
        "width_fraction": 0.45,
    },
    "single_icon": {
        "kind": "omedit_capture",
        "width_fraction": 0.30,
        "editorial_rule": "Compact individual icon; override when context requires it.",
    },
    "book_native_standard": {
        "kind": "book_native",
        "width_fraction": 1.0,
        "editorial_rule": (
            "Use an exact, versioned source-derived artifact; do not represent it "
            "as an OMEdit raw or scientific runtime result."
        ),
    },
}

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_ACQUISITION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*$")
_MODEL_NAME_RE = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_MODELICA_DECLARATION_KINDS = (
    "package|model|block|class|record|connector|function|type|operator"
)
_BANNED_AUTHOR_KEYS = frozenset(
    {
        "publication_path",
        "review_path",
        "manifest_path",
        "output_root",
        "data_root",
        "raw_path",
        "minimum_pixel_width",
        "effective_dpi",
        "sha256",
        "checksum",
        "dependency_fingerprint",
        "provenance_fingerprint",
        "openmodelica_version",
        "omedit_version",
        "freshness",
        "validation",
        "review",
        "semantic_validation",
        "capture_method",
        "capture_date",
        "crop_rectangle_px",
        "transformation",
        "runtime_path",
    }
)
_FIXED_PLOT_DATE = dt.datetime(2000, 1, 1, tzinfo=dt.UTC)


class FigureRequestError(ValueError):
    """A figure request or observed artifact violates the production contract."""


@dataclass(frozen=True)
class ProductionContext:
    request_path: Path
    request: dict[str, Any]
    pyx_root: Path
    cybsim_root: Path
    simulation_root: Path

    @property
    def book_root(self) -> Path:
        return self.simulation_root / "cybsim"

    @property
    def campaign_id(self) -> str:
        return str(self.request["campaign_id"])

    @property
    def manifest_path(self) -> Path:
        return self.book_root / "figures" / "manifests" / f"{self.campaign_id}.json"

    @property
    def review_evidence_path(self) -> Path:
        return self.book_root / "figures" / "reviews" / f"{self.campaign_id}.json"

    @property
    def capture_sheet_json_path(self) -> Path:
        return self.book_root / "figures" / "capture-sheets" / f"{self.campaign_id}.json"

    @property
    def capture_sheet_markdown_path(self) -> Path:
        return self.book_root / "figures" / "capture-sheets" / f"{self.campaign_id}.md"


@dataclass(frozen=True)
class NormalizedPlotData:
    """Display-unit plot data at a strictly increasing normalized time grid."""

    time: np.ndarray
    series: Mapping[str, np.ndarray]


def _json_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fingerprint(value: Any) -> str:
    return sha256_bytes(_json_bytes(value))


def _require_mapping(value: Any, *, label: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise FigureRequestError(f"{label} must be an object")
    return dict(value)


def _require_nonempty_string(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FigureRequestError(f"{label} must be a non-empty string")
    return value.strip()


def _reject_unknown(mapping: Mapping[str, Any], allowed: set[str], *, label: str) -> None:
    unknown = sorted(set(mapping) - allowed)
    if unknown:
        raise FigureRequestError(f"{label} contains unsupported fields: {', '.join(unknown)}")


def _walk_for_banned_keys(value: Any, *, location: str = "request") -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            if str(key) in _BANNED_AUTHOR_KEYS:
                raise FigureRequestError(
                    f"{location}.{key} is tooling-owned and is not allowed in a production request"
                )
            _walk_for_banned_keys(item, location=f"{location}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _walk_for_banned_keys(item, location=f"{location}[{index}]")


def _validate_slug(value: Any, *, label: str) -> str:
    result = _require_nonempty_string(value, label=label)
    if not _SLUG_RE.fullmatch(result):
        raise FigureRequestError(f"{label} must match {_SLUG_RE.pattern!r}")
    return result


def _validate_optional_execution_phase(value: str | None) -> str | None:
    if value is None:
        return None
    return _validate_slug(value, label="execution phase")


def _validate_acquisition_id(value: Any, *, label: str) -> str:
    result = _require_nonempty_string(value, label=label)
    if not _ACQUISITION_ID_RE.fullmatch(result):
        raise FigureRequestError(f"{label} must match {_ACQUISITION_ID_RE.pattern!r}")
    return result


def _validated_artifact_selection(
    artifact_ids: Sequence[str] | None,
    *,
    available_ids: Sequence[str],
    operation: str,
) -> list[str] | None:
    if artifact_ids is None:
        return None
    requested = [str(value) for value in artifact_ids]
    if not requested:
        raise FigureRequestError(f"{operation} requires at least one artifact ID")
    duplicate_ids = sorted(
        artifact_id
        for artifact_id in set(requested)
        if requested.count(artifact_id) > 1
    )
    if duplicate_ids:
        raise FigureRequestError(
            f"{operation} contains duplicate IDs: " + ", ".join(duplicate_ids)
        )
    available = list(available_ids)
    unknown = sorted(set(requested) - set(available))
    if unknown:
        raise FigureRequestError(
            f"{operation} names unknown artifacts: " + ", ".join(unknown)
        )
    selected = set(requested)
    return [artifact_id for artifact_id in available if artifact_id in selected]


def _validate_relative_path(value: Any, *, label: str) -> str:
    result = _require_nonempty_string(value, label=label).replace("\\", "/")
    pure = PurePosixPath(result)
    if pure.is_absolute() or any(part in {"", ".", ".."} for part in pure.parts):
        raise FigureRequestError(f"{label} must be a normalized relative path")
    if re.match(r"^[A-Za-z]:", result) or "<" in result or ">" in result:
        raise FigureRequestError(f"{label} must not be absolute or templated")
    return pure.as_posix()


def _owned_path(root: Path, relative: str, *, label: str) -> Path:
    root_resolved = root.resolve(strict=False)
    candidate = (root_resolved / PurePosixPath(relative)).resolve(strict=False)
    try:
        candidate.relative_to(root_resolved)
    except ValueError as exc:
        raise FigureRequestError(f"{label} escapes the CybSim book root: {relative}") from exc
    return candidate


def _validate_target(value: Any, *, label: str) -> dict[str, str]:
    target = _require_mapping(value, label=label)
    _reject_unknown(target, {"chapter", "label"}, label=label)
    chapter = _validate_relative_path(target.get("chapter"), label=f"{label}.chapter")
    figure_label = _require_nonempty_string(target.get("label"), label=f"{label}.label")
    if not figure_label.startswith("fig:"):
        raise FigureRequestError(f"{label}.label must start with 'fig:'")
    return {"chapter": chapter, "label": figure_label}


def _validate_phase_order(value: Any, *, label: str = "phase_order") -> list[str]:
    if not isinstance(value, list) or len(value) < 2:
        raise FigureRequestError(f"{label} must contain at least two roadmap phases")
    phases = [
        _validate_slug(item, label=f"{label}[{index}]")
        for index, item in enumerate(value)
    ]
    if len(phases) != len(set(phases)):
        raise FigureRequestError(f"{label} must not contain duplicate phases")
    return phases


def _validate_roadmap(
    value: Any,
    *,
    artifact_kind: str,
    phase_order: Sequence[str],
    label: str,
) -> dict[str, str]:
    roadmap = _require_mapping(value, label=label)
    _reject_unknown(roadmap, {"phase", "lane"}, label=label)
    phase = _validate_slug(roadmap.get("phase"), label=f"{label}.phase")
    if phase not in phase_order:
        raise FigureRequestError(f"{label}.phase {phase!r} is absent from phase_order")
    lane = _require_nonempty_string(roadmap.get("lane"), label=f"{label}.lane")
    expected_lane = {
        "omedit_capture": "manual",
        "scientific_plot": "scientific",
        "book_native": "book_native",
    }[artifact_kind]
    if lane != expected_lane:
        raise FigureRequestError(
            f"{label}.lane must be {expected_lane!r} for {artifact_kind!r}"
        )
    return {"phase": phase, "lane": lane}


def _phase_relation(
    phase_order: Sequence[str], *, active_phase: str, artifact_phase: str
) -> str:
    try:
        active_index = phase_order.index(active_phase)
        artifact_index = phase_order.index(artifact_phase)
    except ValueError as exc:
        raise FigureRequestError(
            "active and artifact phases must both be declared in phase_order"
        ) from exc
    if active_index < artifact_index:
        return "future"
    if active_index > artifact_index:
        return "prior"
    return "active"


def _validate_book_native(value: Any, *, label: str) -> dict[str, Any]:
    production = _require_mapping(value, label=label)
    _reject_unknown(
        production,
        {"method", "source", "publication_format", "checks"},
        label=label,
    )
    if production.get("method") != "exact_copy":
        raise FigureRequestError(f"{label}.method must be 'exact_copy'")
    source = _require_mapping(production.get("source"), label=f"{label}.source")
    _reject_unknown(source, {"repository", "path"}, label=f"{label}.source")
    repository = source.get("repository")
    if repository not in {"simulation", "cybsim", "pyxcybsim"}:
        raise FigureRequestError(
            f"{label}.source.repository must be simulation, cybsim or pyxcybsim"
        )
    source_path = _validate_relative_path(
        source.get("path"), label=f"{label}.source.path"
    )
    publication_format = _require_nonempty_string(
        production.get("publication_format"),
        label=f"{label}.publication_format",
    ).lower()
    if publication_format not in {"pdf", "png", "svg"}:
        raise FigureRequestError(
            f"{label}.publication_format must be pdf, png or svg"
        )
    if PurePosixPath(source_path).suffix.lower() != f".{publication_format}":
        raise FigureRequestError(
            f"{label}.source.path extension must match publication_format"
        )
    checks = production.get("checks")
    if not isinstance(checks, list) or not checks:
        raise FigureRequestError(f"{label}.checks must be a non-empty list")
    normalized_checks = [
        _require_nonempty_string(item, label=f"{label}.checks[{index}]")
        for index, item in enumerate(checks)
    ]
    return {
        "method": "exact_copy",
        "source": {"repository": str(repository), "path": source_path},
        "publication_format": publication_format,
        "checks": normalized_checks,
    }


def _default_profile(artifact: Mapping[str, Any]) -> str:
    if artifact["kind"] == "scientific_plot":
        plot = artifact.get("plot", {})
        return "scientific_compact" if plot.get("layout") == "dual_y" else "scientific_standard"
    if artifact["kind"] == "book_native":
        return "book_native_standard"
    capture = artifact["capture"]
    if "acquisitions" in capture:
        acquisitions = capture["acquisitions"]
        views = [str(item["view"]).casefold() for item in acquisitions]
        target_count = sum(len(item["targets"]) for item in acquisitions)
    else:
        views = [str(capture["view"]).casefold()]
        target_count = len(capture["targets"])
    if len(views) == 1 and views[0] == "text":
        return "source_context"
    if len(views) == 1 and views[0] == "icon" and target_count == 1:
        return "single_icon"
    if len(views) == 1 and "browser" in views[0]:
        return "library_browser"
    return "modelica_diagram"


def _validate_profile_and_layout(artifact: dict[str, Any], *, label: str) -> None:
    profile_name = artifact.get("layout_profile") or _default_profile(artifact)
    if profile_name not in LAYOUT_PROFILES:
        raise FigureRequestError(f"{label}.layout_profile is unsupported: {profile_name!r}")
    profile = LAYOUT_PROFILES[profile_name]
    if profile["kind"] != artifact["kind"]:
        raise FigureRequestError(
            f"{label}.layout_profile {profile_name!r} is not valid for {artifact['kind']}"
        )
    layout = _require_mapping(artifact.get("layout", {}), label=f"{label}.layout")
    _reject_unknown(layout, {"width_fraction"}, label=f"{label}.layout")
    width = layout.get("width_fraction", profile["width_fraction"])
    if isinstance(width, bool) or not isinstance(width, (int, float)):
        raise FigureRequestError(f"{label}.layout.width_fraction must be numeric")
    width = float(width)
    if not math.isfinite(width) or width <= 0 or width > 1:
        raise FigureRequestError(f"{label}.layout.width_fraction must be in (0, 1]")
    artifact["layout_profile"] = profile_name
    artifact["layout"] = {"width_fraction": width}


_CAPTURE_TARGET_ROLES = frozenset(
    {
        "class",
        "package",
        "declaration_class",
        "authoritative_source_class",
        "carrier_class",
        "instance",
        "connector",
        "result_variable",
        "scratch_frame_class",
        "scratch_model_class",
    }
)
_DIALOG_CONTEXTS = frozenset({"CLASS_DEFAULT_DIALOG", "SPECIALIZED_INSTANCE_DIALOG"})
_CARRIER_PROVENANCE_KINDS = frozenset(
    {"VERSIONED_MODELICA_CARRIER", "TEMPORARY_UNVERSIONED_CARRIER"}
)
_ROLE_LAYOUT_KINDS = frozenset({"ICON_DIALOG_DOMINANT", "EXPLICIT_OVERRIDE"})
_PANEL_VERTICAL_ALIGNMENTS = frozenset({"declared", "top", "center", "bottom"})


def _validate_panel_crop(value: Any, *, label: str) -> dict[str, float]:
    crop = _require_mapping(value, label=label)
    sides = ("left", "top", "right", "bottom")
    _reject_unknown(crop, set(sides), label=label)
    normalized: dict[str, float] = {}
    for side in sides:
        fraction = crop.get(side, 0.0)
        if (
            isinstance(fraction, bool)
            or not isinstance(fraction, (int, float))
            or not math.isfinite(float(fraction))
            or not 0 <= float(fraction) < 0.45
        ):
            raise FigureRequestError(
                f"{label}.{side} must be finite and in [0, 0.45)"
            )
        normalized[side] = float(fraction)
    if normalized["left"] + normalized["right"] >= 0.9:
        raise FigureRequestError(f"{label} horizontal crop must preserve content")
    if normalized["top"] + normalized["bottom"] >= 0.9:
        raise FigureRequestError(f"{label} vertical crop must preserve content")
    return normalized


def _validate_capture_target(value: Any, *, label: str) -> dict[str, str]:
    target = _require_mapping(value, label=label)
    _reject_unknown(
        target,
        {"role", "path", "author_input_key", "derived_from", "path_suffix"},
        label=label,
    )
    role = _require_nonempty_string(target.get("role"), label=f"{label}.role")
    if role not in _CAPTURE_TARGET_ROLES:
        raise FigureRequestError(f"{label}.role is unsupported: {role!r}")
    modes = [
        "path" in target,
        "author_input_key" in target,
        "derived_from" in target or "path_suffix" in target,
    ]
    if sum(modes) != 1:
        raise FigureRequestError(
            f"{label} must define exactly one of path, author_input_key, or derived_from/path_suffix"
        )
    normalized = {"role": role}
    if "path" in target:
        normalized["path"] = _require_nonempty_string(target["path"], label=f"{label}.path")
    elif "author_input_key" in target:
        key = _require_nonempty_string(
            target["author_input_key"], label=f"{label}.author_input_key"
        )
        if not re.fullmatch(r"[a-z][a-z0-9_]*", key):
            raise FigureRequestError(f"{label}.author_input_key must be snake_case")
        normalized["author_input_key"] = key
    else:
        base = _require_nonempty_string(target.get("derived_from"), label=f"{label}.derived_from")
        if not re.fullmatch(r"[a-z][a-z0-9_]*", base):
            raise FigureRequestError(f"{label}.derived_from must be snake_case")
        normalized["derived_from"] = base
        normalized["path_suffix"] = _require_nonempty_string(
            target.get("path_suffix"), label=f"{label}.path_suffix"
        )
    return normalized


def _validate_carrier_provenance(value: Any, *, label: str) -> dict[str, Any]:
    provenance = _require_mapping(value, label=label)
    kind = _require_nonempty_string(provenance.get("kind"), label=f"{label}.kind")
    if kind not in _CARRIER_PROVENANCE_KINDS:
        raise FigureRequestError(f"{label}.kind is unsupported: {kind!r}")
    if kind == "VERSIONED_MODELICA_CARRIER":
        _reject_unknown(provenance, {"kind", "retained"}, label=label)
        if provenance.get("retained") is not True:
            raise FigureRequestError(f"{label}.retained must be true for a versioned carrier")
        return {"kind": kind, "retained": True}
    _reject_unknown(
        provenance,
        {
            "kind",
            "retained",
            "instance_name",
            "implementation_authority",
            "qualification",
        },
        label=label,
    )
    if provenance.get("retained") is not False:
        raise FigureRequestError(
            f"{label}.retained must be false for a temporary unversioned carrier"
        )
    instance_name = _require_nonempty_string(
        provenance.get("instance_name"), label=f"{label}.instance_name"
    )
    if not re.fullmatch(r"[A-Za-z_]\w*", instance_name):
        raise FigureRequestError(f"{label}.instance_name must be a Modelica identifier")
    if provenance.get("implementation_authority") != "GENERIC_CLASS":
        raise FigureRequestError(
            f"{label}.implementation_authority must be GENERIC_CLASS"
        )
    if provenance.get("qualification") != "CARRIER_IDENTITY_CANNOT_BE_RECONSTRUCTED":
        raise FigureRequestError(
            f"{label}.qualification must be CARRIER_IDENTITY_CANNOT_BE_RECONSTRUCTED"
        )
    return {
        "kind": kind,
        "retained": False,
        "instance_name": instance_name,
        "implementation_authority": "GENERIC_CLASS",
        "qualification": "CARRIER_IDENTITY_CANNOT_BE_RECONSTRUCTED",
    }


def _validate_capture_acquisition(value: Any, *, label: str) -> dict[str, Any]:
    acquisition = _require_mapping(value, label=label)
    _reject_unknown(
        acquisition,
        {
            "id",
            "targets",
            "view",
            "dialog_context",
            "carrier_provenance",
            "navigation",
            "keep_visible",
        },
        label=label,
    )
    acquisition_id = _validate_acquisition_id(
        acquisition.get("id"), label=f"{label}.id"
    )
    targets = acquisition.get("targets")
    if not isinstance(targets, list) or not targets:
        raise FigureRequestError(f"{label}.targets must be a non-empty list")
    normalized_targets = [
        _validate_capture_target(item, label=f"{label}.targets[{index}]")
        for index, item in enumerate(targets)
    ]
    view = _require_nonempty_string(acquisition.get("view"), label=f"{label}.view")
    dialog_context = acquisition.get("dialog_context")
    is_dialog = "dialog" in view.casefold()
    if is_dialog and dialog_context not in _DIALOG_CONTEXTS:
        raise FigureRequestError(
            f"{label}.dialog_context must classify every dialog as CLASS_DEFAULT_DIALOG "
            "or SPECIALIZED_INSTANCE_DIALOG"
        )
    if not is_dialog and dialog_context is not None:
        raise FigureRequestError(f"{label}.dialog_context is only valid for dialog acquisitions")
    roles = {item["role"] for item in normalized_targets}
    carrier_provenance = (
        _validate_carrier_provenance(
            acquisition["carrier_provenance"], label=f"{label}.carrier_provenance"
        )
        if "carrier_provenance" in acquisition
        else None
    )
    if carrier_provenance is not None and dialog_context != "SPECIALIZED_INSTANCE_DIALOG":
        raise FigureRequestError(
            f"{label}.carrier_provenance is only valid for SPECIALIZED_INSTANCE_DIALOG"
        )
    if dialog_context == "SPECIALIZED_INSTANCE_DIALOG":
        if carrier_provenance is None or carrier_provenance["kind"] == "VERSIONED_MODELICA_CARRIER":
            if not {"carrier_class", "instance"}.issubset(roles):
                raise FigureRequestError(
                    f"{label} specialized instance dialog requires carrier_class and instance "
                    "targets unless typed temporary carrier provenance is declared"
                )
        else:
            if "carrier_class" in roles:
                raise FigureRequestError(
                    f"{label} temporary unversioned carrier must not declare carrier_class"
                )
            declaration_targets = [
                item for item in normalized_targets if item["role"] == "declaration_class"
            ]
            instance_targets = [
                item for item in normalized_targets if item["role"] == "instance"
            ]
            if len(declaration_targets) != 1 or len(instance_targets) != 1:
                raise FigureRequestError(
                    f"{label} temporary unversioned carrier requires exactly one "
                    "declaration_class and one instance target"
                )
            declaration_path = declaration_targets[0].get("path", "")
            if not declaration_path.startswith("CybSim."):
                raise FigureRequestError(
                    f"{label} temporary unversioned carrier requires an exact CybSim generic class"
                )
            if instance_targets[0].get("path") != carrier_provenance["instance_name"]:
                raise FigureRequestError(
                    f"{label} temporary carrier instance target must match "
                    "carrier_provenance.instance_name"
                )
    if dialog_context == "CLASS_DEFAULT_DIALOG" and not roles.intersection(
        {"class", "declaration_class"}
    ):
        raise FigureRequestError(
            f"{label} class-default dialog requires a class or declaration_class target"
        )
    navigation = acquisition.get("navigation")
    keep_visible = acquisition.get("keep_visible")
    for name, sequence in (("navigation", navigation), ("keep_visible", keep_visible)):
        if not isinstance(sequence, list) or not sequence:
            raise FigureRequestError(f"{label}.{name} must be a non-empty list")
    normalized = {
        "id": acquisition_id,
        "targets": normalized_targets,
        "view": view,
        "navigation": [
            _require_nonempty_string(item, label=f"{label}.navigation[{index}]")
            for index, item in enumerate(navigation)
        ],
        "keep_visible": [
            _require_nonempty_string(item, label=f"{label}.keep_visible[{index}]")
            for index, item in enumerate(keep_visible)
        ],
    }
    if dialog_context is not None:
        normalized["dialog_context"] = dialog_context
    if carrier_provenance is not None:
        normalized["carrier_provenance"] = carrier_provenance
    return normalized


def _capture_publication_role(acquisition: Mapping[str, Any]) -> str:
    view = str(acquisition.get("view", "")).casefold()
    if "dialog" in view:
        return "parameter_dialog"
    if view.strip() == "icon" or "icon view" in view:
        return "icon"
    return "other"


def _validate_role_layout(
    value: Any,
    *,
    acquisitions_by_id: Mapping[str, Mapping[str, Any]],
    panels: Sequence[Mapping[str, Any]],
    columns: int,
    label: str,
) -> dict[str, Any]:
    policy = _require_mapping(value, label=label)
    kind = _require_nonempty_string(policy.get("kind"), label=f"{label}.kind")
    if kind not in _ROLE_LAYOUT_KINDS:
        raise FigureRequestError(f"{label}.kind is unsupported: {kind!r}")
    if kind == "EXPLICIT_OVERRIDE":
        _reject_unknown(policy, {"kind", "reason"}, label=label)
        return {
            "kind": kind,
            "reason": _require_nonempty_string(
                policy.get("reason"), label=f"{label}.reason"
            ),
        }
    _reject_unknown(policy, {"kind"}, label=label)
    by_id = {str(panel["acquisition_id"]): panel for panel in panels}
    icon_ids = [
        acquisition_id
        for acquisition_id, acquisition in acquisitions_by_id.items()
        if _capture_publication_role(acquisition) == "icon"
    ]
    dialog_ids = [
        acquisition_id
        for acquisition_id, acquisition in acquisitions_by_id.items()
        if _capture_publication_role(acquisition) == "parameter_dialog"
    ]
    if not icon_ids or not dialog_ids:
        raise FigureRequestError(
            f"{label} ICON_DIALOG_DOMINANT requires at least one Icon view and one dialog view"
        )
    icon_panels = [by_id[item] for item in icon_ids]
    dialog_panels = [by_id[item] for item in dialog_ids]
    icon_cells = {
        (int(panel["column_span"]), float(panel["aspect_ratio"]))
        for panel in icon_panels
    }
    if len(icon_cells) != 1:
        raise FigureRequestError(
            f"{label} ICON_DIALOG_DOMINANT requires equal visual cells for peer icons"
        )
    largest_icon_span = max(int(panel["column_span"]) for panel in icon_panels)
    smallest_dialog_span = min(int(panel["column_span"]) for panel in dialog_panels)
    if smallest_dialog_span <= largest_icon_span:
        raise FigureRequestError(
            f"{label} ICON_DIALOG_DOMINANT requires every dialog to be wider than each icon"
        )
    for icon in icon_panels:
        for dialog in dialog_panels:
            icon_area = int(icon["column_span"]) ** 2 / float(icon["aspect_ratio"])
            dialog_area = int(dialog["column_span"]) ** 2 / float(dialog["aspect_ratio"])
            if dialog_area <= icon_area:
                raise FigureRequestError(
                    f"{label} ICON_DIALOG_DOMINANT requires every dialog area to exceed each icon area"
                )
    if len(icon_panels) == len(dialog_panels) == 1 and (
        int(icon_panels[0]["row"]) == int(dialog_panels[0]["row"])
    ):
        occupied = int(icon_panels[0]["column_span"]) + int(
            dialog_panels[0]["column_span"]
        )
        icon_fraction = int(icon_panels[0]["column_span"]) / occupied
        if not 0.25 <= icon_fraction <= 0.35:
            raise FigureRequestError(
                f"{label} ICON_DIALOG_DOMINANT requires a same-row icon share in [0.25, 0.35]; "
                f"got {icon_fraction:.6g} on the {columns}-column grid"
            )
    return {"kind": kind}


def _validate_capture_composition(
    value: Any,
    *,
    acquisitions_by_id: Mapping[str, Mapping[str, Any]],
    label: str,
) -> dict[str, Any]:
    acquisition_ids = set(acquisitions_by_id)
    composition = _require_mapping(value, label=label)
    _reject_unknown(
        composition,
        {
            "layout",
            "columns",
            "panels",
            "groups",
            "role_layout",
            "add_target_labels",
            "render_annotations",
            "row_alignment",
            "column_gap_fraction",
            "panel_annotation_font_fraction",
            "trim_top_fraction",
            "grayscale_review",
            "verify_modelica_identities",
        },
        label=label,
    )
    if composition.get("layout") != "grid":
        raise FigureRequestError(f"{label}.layout must be 'grid'")
    columns = composition.get("columns")
    if isinstance(columns, bool) or not isinstance(columns, int) or columns < 1:
        raise FigureRequestError(f"{label}.columns must be a positive integer")
    panels = composition.get("panels")
    if not isinstance(panels, list) or not panels:
        raise FigureRequestError(f"{label}.panels must be a non-empty list")
    normalized_panels = []
    panel_ids: list[str] = []
    occupied: set[tuple[int, int]] = set()
    for index, raw_panel in enumerate(panels):
        panel_label = f"{label}.panels[{index}]"
        panel = _require_mapping(raw_panel, label=panel_label)
        _reject_unknown(
            panel,
            {
                "acquisition_id",
                "row",
                "column",
                "column_span",
                "aspect_ratio",
                "panel_label",
                "heading",
                "crop_fractions",
                "row_vertical_alignment",
            },
            label=panel_label,
        )
        acquisition_id = _validate_acquisition_id(
            panel.get("acquisition_id"), label=f"{panel_label}.acquisition_id"
        )
        row = panel.get("row")
        column = panel.get("column")
        span = panel.get("column_span")
        aspect = panel.get("aspect_ratio")
        for name, number in (("row", row), ("column", column), ("column_span", span)):
            if isinstance(number, bool) or not isinstance(number, int) or number < 1:
                raise FigureRequestError(f"{panel_label}.{name} must be a positive integer")
        if column + span - 1 > columns:
            raise FigureRequestError(f"{panel_label} exceeds the declared composition columns")
        if isinstance(aspect, bool) or not isinstance(aspect, (int, float)):
            raise FigureRequestError(f"{panel_label}.aspect_ratio must be numeric")
        aspect = float(aspect)
        if not math.isfinite(aspect) or aspect <= 0:
            raise FigureRequestError(f"{panel_label}.aspect_ratio must be positive")
        cells = {(row, value) for value in range(column, column + span)}
        if occupied.intersection(cells):
            raise FigureRequestError(f"{panel_label} overlaps another composition panel")
        occupied.update(cells)
        normalized_panel: dict[str, Any] = {
            "acquisition_id": acquisition_id,
            "row": row,
            "column": column,
            "column_span": span,
            "aspect_ratio": aspect,
        }
        for name in ("panel_label", "heading"):
            if name in panel:
                normalized_panel[name] = _require_nonempty_string(
                    panel[name], label=f"{panel_label}.{name}"
                )
        if "crop_fractions" in panel:
            normalized_panel["crop_fractions"] = _validate_panel_crop(
                panel["crop_fractions"], label=f"{panel_label}.crop_fractions"
            )
        vertical_alignment = panel.get("row_vertical_alignment", "declared")
        if vertical_alignment not in _PANEL_VERTICAL_ALIGNMENTS:
            raise FigureRequestError(
                f"{panel_label}.row_vertical_alignment must be declared, top, center, or bottom"
            )
        if vertical_alignment != "declared":
            normalized_panel["row_vertical_alignment"] = str(vertical_alignment)
        normalized_panels.append(normalized_panel)
        panel_ids.append(acquisition_id)
    if len(set(panel_ids)) != len(panel_ids) or set(panel_ids) != acquisition_ids:
        raise FigureRequestError(
            f"{label}.panels must reference every acquisition exactly once"
        )
    groups = composition.get("groups", [])
    if not isinstance(groups, list):
        raise FigureRequestError(f"{label}.groups must be a list")
    normalized_groups = []
    grouped_ids: set[str] = set()
    for index, raw_group in enumerate(groups):
        group_label = f"{label}.groups[{index}]"
        group = _require_mapping(raw_group, label=group_label)
        _reject_unknown(group, {"heading", "acquisition_ids"}, label=group_label)
        ids = group.get("acquisition_ids")
        if not isinstance(ids, list) or not ids:
            raise FigureRequestError(f"{group_label}.acquisition_ids must be non-empty")
        normalized_ids = [
            _validate_acquisition_id(
                item, label=f"{group_label}.acquisition_ids[{item_index}]"
            )
            for item_index, item in enumerate(ids)
        ]
        if not set(normalized_ids).issubset(acquisition_ids):
            raise FigureRequestError(f"{group_label} references an unknown acquisition")
        if grouped_ids.intersection(normalized_ids):
            raise FigureRequestError(f"{group_label} duplicates a grouped acquisition")
        grouped_ids.update(normalized_ids)
        normalized_groups.append(
            {
                "heading": _require_nonempty_string(
                    group.get("heading"), label=f"{group_label}.heading"
                ),
                "acquisition_ids": normalized_ids,
            }
        )
    row_alignment = composition.get("row_alignment", "declared")
    if row_alignment not in {"declared", "left", "center", "right"}:
        raise FigureRequestError(
            f"{label}.row_alignment must be declared, left, center, or right"
        )
    column_gap_fraction = composition.get("column_gap_fraction", 0.0)
    if (
        isinstance(column_gap_fraction, bool)
        or not isinstance(column_gap_fraction, (int, float))
        or not math.isfinite(float(column_gap_fraction))
        or not 0 <= float(column_gap_fraction) < 0.5
    ):
        raise FigureRequestError(
            f"{label}.column_gap_fraction must be finite and in [0, 0.5)"
        )
    trim_top_fraction = composition.get("trim_top_fraction", 0.0)
    if (
        isinstance(trim_top_fraction, bool)
        or not isinstance(trim_top_fraction, (int, float))
        or not math.isfinite(float(trim_top_fraction))
        or not 0 <= float(trim_top_fraction) < 0.2
    ):
        raise FigureRequestError(
            f"{label}.trim_top_fraction must be finite and in [0, 0.2)"
        )
    panel_annotation_font_fraction = composition.get(
        "panel_annotation_font_fraction", 0.085
    )
    if (
        isinstance(panel_annotation_font_fraction, bool)
        or not isinstance(panel_annotation_font_fraction, (int, float))
        or not math.isfinite(float(panel_annotation_font_fraction))
        or not 0.01 <= float(panel_annotation_font_fraction) <= 0.2
    ):
        raise FigureRequestError(
            f"{label}.panel_annotation_font_fraction must be finite and in [0.01, 0.2]"
        )
    normalized = {
        "layout": "grid",
        "columns": columns,
        "panels": normalized_panels,
        "groups": normalized_groups,
        "add_target_labels": bool(composition.get("add_target_labels", True)),
        "render_annotations": bool(composition.get("render_annotations", False)),
        "row_alignment": str(row_alignment),
        "column_gap_fraction": float(column_gap_fraction),
        "panel_annotation_font_fraction": float(panel_annotation_font_fraction),
        "trim_top_fraction": float(trim_top_fraction),
        "grayscale_review": bool(composition.get("grayscale_review", False)),
        "verify_modelica_identities": bool(
            composition.get("verify_modelica_identities", False)
        ),
    }
    if "role_layout" in composition:
        normalized["role_layout"] = _validate_role_layout(
            composition["role_layout"],
            acquisitions_by_id=acquisitions_by_id,
            panels=normalized_panels,
            columns=columns,
            label=f"{label}.role_layout",
        )
    return normalized


def _validate_capture(value: Any, *, label: str) -> dict[str, Any]:
    capture = _require_mapping(value, label=label)
    if "acquisitions" in capture or "composition" in capture:
        _reject_unknown(capture, {"acquisitions", "composition"}, label=label)
        acquisitions = capture.get("acquisitions")
        if not isinstance(acquisitions, list) or not acquisitions:
            raise FigureRequestError(f"{label}.acquisitions must be a non-empty list")
        normalized_acquisitions = [
            _validate_capture_acquisition(item, label=f"{label}.acquisitions[{index}]")
            for index, item in enumerate(acquisitions)
        ]
        ids = [item["id"] for item in normalized_acquisitions]
        if len(set(ids)) != len(ids):
            raise FigureRequestError(f"{label} has duplicate acquisition ids")
        normalized = {
            "acquisitions": normalized_acquisitions,
            "composition": _validate_capture_composition(
                capture.get("composition"),
                acquisitions_by_id={item["id"]: item for item in normalized_acquisitions},
                label=f"{label}.composition",
            ),
        }
        if any(
            item.get("carrier_provenance", {}).get("kind")
            == "TEMPORARY_UNVERSIONED_CARRIER"
            for item in normalized_acquisitions
        ) and not normalized["composition"]["verify_modelica_identities"]:
            raise FigureRequestError(
                f"{label}.composition.verify_modelica_identities must be true for a "
                "temporary unversioned carrier"
            )
        return normalized
    _reject_unknown(capture, {"targets", "view", "navigation", "keep_visible"}, label=label)
    targets = capture.get("targets")
    if not isinstance(targets, list) or not targets:
        raise FigureRequestError(f"{label}.targets must be a non-empty list")
    normalized_targets = [
        _require_nonempty_string(item, label=f"{label}.targets[{index}]")
        for index, item in enumerate(targets)
    ]
    view = _require_nonempty_string(capture.get("view"), label=f"{label}.view")
    navigation = capture.get("navigation")
    keep_visible = capture.get("keep_visible")
    for name, sequence in (("navigation", navigation), ("keep_visible", keep_visible)):
        if not isinstance(sequence, list) or not sequence:
            raise FigureRequestError(f"{label}.{name} must be a non-empty list")
    return {
        "targets": normalized_targets,
        "view": view,
        "navigation": [
            _require_nonempty_string(item, label=f"{label}.navigation[{index}]")
            for index, item in enumerate(navigation)
        ],
        "keep_visible": [
            _require_nonempty_string(item, label=f"{label}.keep_visible[{index}]")
            for index, item in enumerate(keep_visible)
        ],
    }


def _validate_scientific(artifact: dict[str, Any], *, label: str) -> None:
    source = _require_mapping(artifact.get("source"), label=f"{label}.source")
    _reject_unknown(source, {"model_class", "source_paths"}, label=f"{label}.source")
    model_class = _require_nonempty_string(
        source.get("model_class"), label=f"{label}.source.model_class"
    )
    if not _MODEL_NAME_RE.fullmatch(model_class):
        raise FigureRequestError(f"{label}.source.model_class is not fully qualified")
    source_paths = source.get("source_paths", [])
    if not isinstance(source_paths, list):
        raise FigureRequestError(f"{label}.source.source_paths must be a list")
    source["model_class"] = model_class
    source["source_paths"] = [
        _validate_relative_path(item, label=f"{label}.source.source_paths[{index}]")
        for index, item in enumerate(source_paths)
    ]
    series = artifact.get("series")
    if not isinstance(series, list) or not series:
        raise FigureRequestError(f"{label}.series must be a non-empty list")
    normalized_series = []
    seen: set[str] = set()
    for index, raw in enumerate(series):
        item_label = f"{label}.series[{index}]"
        item = _require_mapping(raw, label=item_label)
        _reject_unknown(
            item,
            {"id", "result", "label", "display_unit", "axis", "panel", "scale", "limits"},
            label=item_label,
        )
        series_id = _validate_slug(item.get("id"), label=f"{item_label}.id")
        if series_id in seen:
            raise FigureRequestError(f"duplicate scientific series id: {series_id}")
        axis = item.get("axis", "left")
        if axis not in {"left", "right"}:
            raise FigureRequestError(f"{item_label}.axis must be 'left' or 'right'")
        panel = item.get("panel", 1)
        if isinstance(panel, bool) or not isinstance(panel, int) or panel < 1:
            raise FigureRequestError(f"{item_label}.panel must be a positive integer")
        scale = item.get("scale", "linear")
        if scale not in {"linear", "log"}:
            raise FigureRequestError(f"{item_label}.scale must be 'linear' or 'log'")
        limits = item.get("limits")
        if limits is not None:
            if (
                not isinstance(limits, list)
                or len(limits) != 2
                or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in limits)
                or not float(limits[0]) < float(limits[1])
            ):
                raise FigureRequestError(f"{item_label}.limits must be [minimum, maximum]")
            limits = [float(limits[0]), float(limits[1])]
        normalized_series.append(
            {
                "id": series_id,
                "result": _require_nonempty_string(item.get("result"), label=f"{item_label}.result"),
                "label": _require_nonempty_string(item.get("label"), label=f"{item_label}.label"),
                "display_unit": _require_nonempty_string(
                    item.get("display_unit"), label=f"{item_label}.display_unit"
                ),
                "axis": axis,
                "panel": panel,
                "scale": scale,
                "limits": limits,
            }
        )
        seen.add(series_id)
    plot = _require_mapping(artifact.get("plot", {}), label=f"{label}.plot")
    _reject_unknown(
        plot,
        {"layout", "time_result", "time_label", "time_unit", "time_scale", "title"},
        label=f"{label}.plot",
    )
    layout = plot.get("layout", "single_axis")
    if layout not in {"single_axis", "dual_y", "multi_panel"}:
        raise FigureRequestError(f"{label}.plot.layout is unsupported: {layout!r}")
    if layout == "dual_y":
        if max(item["panel"] for item in normalized_series) != 1:
            raise FigureRequestError(f"{label}.plot.layout dual_y requires one panel")
        if {item["axis"] for item in normalized_series} != {"left", "right"}:
            raise FigureRequestError(f"{label}.plot.layout dual_y requires left and right series")
    time_scale = plot.get("time_scale", "linear")
    if time_scale not in {"linear", "log"}:
        raise FigureRequestError(f"{label}.plot.time_scale must be 'linear' or 'log'")
    artifact["source"] = source
    artifact["series"] = normalized_series
    artifact["plot"] = {
        "layout": layout,
        "time_result": _require_nonempty_string(
            plot.get("time_result", "time"), label=f"{label}.plot.time_result"
        ),
        "time_label": _require_nonempty_string(
            plot.get("time_label", "Time"), label=f"{label}.plot.time_label"
        ),
        "time_unit": _require_nonempty_string(
            plot.get("time_unit", "min"), label=f"{label}.plot.time_unit"
        ),
        "time_scale": time_scale,
        "title": plot.get("title"),
    }
    # Normalize the omitted legacy spelling and explicit build_now to one
    # artifact-local request identity.
    artifact["execution"] = _validate_scientific_execution(
        artifact.get("execution", {"timing": "build_now"}),
        label=f"{label}.execution",
    )


def _validate_scientific_execution(value: Any, *, label: str) -> dict[str, Any]:
    execution = _require_mapping(value, label=label)
    _reject_unknown(
        execution,
        {
            "timing",
            "phase",
            "runtime_source",
            "simulation_authority",
            "result_resolution",
            "scientific_validation",
            "unresolved_author_decisions",
        },
        label=label,
    )
    timing = execution.get("timing", "build_now")
    if timing not in {"build_now", "deferred"}:
        raise FigureRequestError(f"{label}.timing must be 'build_now' or 'deferred'")
    normalized: dict[str, Any] = {"timing": timing}
    if timing == "build_now":
        if set(execution) != {"timing"}:
            raise FigureRequestError(
                f"{label} build_now may contain only timing; deferred authority is not applicable"
            )
        return normalized

    phase = _validate_slug(execution.get("phase"), label=f"{label}.phase")
    runtime_source = _require_mapping(
        execution.get("runtime_source"), label=f"{label}.runtime_source"
    )
    _reject_unknown(runtime_source, {"kind", "authority"}, label=f"{label}.runtime_source")
    runtime_kind = runtime_source.get("kind")
    if runtime_kind not in {"live_model", "validated_normalized_data"}:
        raise FigureRequestError(
            f"{label}.runtime_source.kind must be 'live_model' or 'validated_normalized_data'"
        )
    normalized_runtime: dict[str, str] = {"kind": str(runtime_kind)}
    if runtime_kind == "validated_normalized_data":
        normalized_runtime["authority"] = _require_nonempty_string(
            runtime_source.get("authority"), label=f"{label}.runtime_source.authority"
        )
    elif "authority" in runtime_source:
        normalized_runtime["authority"] = _require_nonempty_string(
            runtime_source["authority"], label=f"{label}.runtime_source.authority"
        )

    simulation_authority = execution.get("simulation_authority")
    if simulation_authority == "model_annotations":
        normalized_simulation_authority: str | dict[str, str] = "model_annotations"
    else:
        authority = _require_mapping(
            simulation_authority, label=f"{label}.simulation_authority"
        )
        _reject_unknown(
            authority, {"kind", "contract"}, label=f"{label}.simulation_authority"
        )
        if authority.get("kind") != "explicit_runtime_contract":
            raise FigureRequestError(
                f"{label}.simulation_authority.kind must be 'explicit_runtime_contract'"
            )
        normalized_simulation_authority = {
            "kind": "explicit_runtime_contract",
            "contract": _require_nonempty_string(
                authority.get("contract"), label=f"{label}.simulation_authority.contract"
            ),
        }
    resolution = _require_mapping(
        execution.get("result_resolution"), label=f"{label}.result_resolution"
    )
    _reject_unknown(resolution, {"mode", "contract"}, label=f"{label}.result_resolution")
    resolution_mode = resolution.get("mode")
    if resolution_mode not in {"declared_series_results", "runtime_resolution_required"}:
        raise FigureRequestError(
            f"{label}.result_resolution.mode must be 'declared_series_results' or "
            "'runtime_resolution_required'"
        )
    normalized_resolution: dict[str, str] = {"mode": str(resolution_mode)}
    if resolution_mode == "runtime_resolution_required":
        normalized_resolution["contract"] = _require_nonempty_string(
            resolution.get("contract"), label=f"{label}.result_resolution.contract"
        )
    elif "contract" in resolution:
        normalized_resolution["contract"] = _require_nonempty_string(
            resolution["contract"], label=f"{label}.result_resolution.contract"
        )

    validation = _require_mapping(
        execution.get("scientific_validation"), label=f"{label}.scientific_validation"
    )
    _reject_unknown(
        validation, {"invariants", "comparison_policy"}, label=f"{label}.scientific_validation"
    )
    invariants = validation.get("invariants", [])
    if not isinstance(invariants, list):
        raise FigureRequestError(f"{label}.scientific_validation.invariants must be a list")
    normalized_invariants = [
        _require_nonempty_string(item, label=f"{label}.scientific_validation.invariants[{index}]")
        for index, item in enumerate(invariants)
    ]
    comparison_policy = validation.get("comparison_policy")
    if comparison_policy is not None:
        comparison_policy = _require_nonempty_string(
            comparison_policy, label=f"{label}.scientific_validation.comparison_policy"
        )
    if not normalized_invariants and comparison_policy is None:
        raise FigureRequestError(
            f"{label}.scientific_validation requires an invariant or comparison_policy"
        )

    unresolved = execution.get("unresolved_author_decisions")
    if not isinstance(unresolved, list):
        raise FigureRequestError(f"{label}.unresolved_author_decisions must be a list")
    normalized_unresolved = [
        _require_nonempty_string(item, label=f"{label}.unresolved_author_decisions[{index}]")
        for index, item in enumerate(unresolved)
    ]
    return {
        "timing": timing,
        "phase": phase,
        "runtime_source": normalized_runtime,
        "simulation_authority": normalized_simulation_authority,
        "result_resolution": normalized_resolution,
        "scientific_validation": {
            "invariants": normalized_invariants,
            "comparison_policy": comparison_policy,
        },
        "unresolved_author_decisions": normalized_unresolved,
    }


def _validate_editorial_handoff(value: Any, *, artifact_id: str, label: str) -> str | dict[str, Any]:
    if isinstance(value, str):
        return _require_nonempty_string(value, label=label)
    handoff = _require_mapping(value, label=label)
    _reject_unknown(
        handoff,
        {
            "artifact_id",
            "owner",
            "evidence",
            "statement",
            "qualification",
            "placement",
            "temporal_classification",
        },
        label=label,
    )
    required = {
        "artifact_id",
        "owner",
        "evidence",
        "statement",
        "qualification",
        "placement",
        "temporal_classification",
    }
    missing = sorted(required - set(handoff))
    if missing:
        raise FigureRequestError(f"{label} is missing required fields: {', '.join(missing)}")
    handoff_artifact_id = _validate_slug(handoff.get("artifact_id"), label=f"{label}.artifact_id")
    if handoff_artifact_id != artifact_id:
        raise FigureRequestError(f"{label}.artifact_id must equal enclosing artifact {artifact_id!r}")
    owner = _require_mapping(handoff.get("owner"), label=f"{label}.owner")
    _reject_unknown(owner, {"chapter", "section"}, label=f"{label}.owner")
    normalized_owner = {
        "chapter": _require_nonempty_string(owner.get("chapter"), label=f"{label}.owner.chapter"),
        "section": _require_nonempty_string(owner.get("section"), label=f"{label}.owner.section"),
    }
    evidence = handoff.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        raise FigureRequestError(f"{label}.evidence must be a non-empty list")
    normalized_evidence = []
    allowed_authorities = {
        "live_cybsim_source",
        "cybsim_md",
        "raw_capture",
        "book_source",
        "other_versioned",
    }
    for index, raw_evidence in enumerate(evidence):
        evidence_label = f"{label}.evidence[{index}]"
        item = _require_mapping(raw_evidence, label=evidence_label)
        _reject_unknown(item, {"authority", "anchor"}, label=evidence_label)
        authority = item.get("authority")
        if authority not in allowed_authorities:
            raise FigureRequestError(f"{evidence_label}.authority is unsupported: {authority!r}")
        normalized_evidence.append(
            {
                "authority": str(authority),
                "anchor": _require_nonempty_string(item.get("anchor"), label=f"{evidence_label}.anchor"),
            }
        )
    placement = handoff.get("placement")
    if placement not in {"around_figure", "same_chapter", "broader_architecture", "other_chapter"}:
        raise FigureRequestError(f"{label}.placement is unsupported: {placement!r}")
    temporal = handoff.get("temporal_classification")
    if temporal not in {"current", "historical", "future", "mixed"}:
        raise FigureRequestError(f"{label}.temporal_classification is unsupported: {temporal!r}")
    return {
        "artifact_id": handoff_artifact_id,
        "owner": normalized_owner,
        "evidence": normalized_evidence,
        "statement": _require_nonempty_string(handoff.get("statement"), label=f"{label}.statement"),
        "qualification": _require_nonempty_string(
            handoff.get("qualification"), label=f"{label}.qualification"
        ),
        "placement": str(placement),
        "temporal_classification": str(temporal),
    }


def load_figure_request(path: str | os.PathLike[str]) -> dict[str, Any]:
    """Load and strictly validate the stable, minimal author request."""

    request_path = Path(path).expanduser().resolve(strict=False)
    try:
        payload = json.loads(request_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FigureRequestError(f"Figure request does not exist: {request_path}") from exc
    except json.JSONDecodeError as exc:
        raise FigureRequestError(f"Figure request is invalid JSON: {request_path}: {exc}") from exc
    request = _require_mapping(payload, label="request")
    _walk_for_banned_keys(request)
    _reject_unknown(
        request,
        {
            "schema_version",
            "campaign_id",
            "book_layout",
            "description",
            "phase_order",
            "artifacts",
        },
        label="request",
    )
    if request.get("schema_version") != REQUEST_SCHEMA_VERSION:
        raise FigureRequestError(
            f"schema_version must be {REQUEST_SCHEMA_VERSION!r}; got {request.get('schema_version')!r}"
        )
    request["campaign_id"] = _validate_slug(request.get("campaign_id"), label="campaign_id")
    book_layout = request.get("book_layout", "cybsim_6x9")
    if book_layout not in BOOK_LAYOUTS:
        raise FigureRequestError(f"book_layout is unsupported: {book_layout!r}")
    request["book_layout"] = book_layout
    if "description" in request:
        request["description"] = _require_nonempty_string(
            request["description"], label="description"
        )
    phase_order = (
        _validate_phase_order(request["phase_order"])
        if "phase_order" in request
        else None
    )
    if phase_order is not None:
        request["phase_order"] = phase_order
    artifacts = request.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise FigureRequestError("artifacts must be a non-empty list")
    normalized = []
    seen: set[str] = set()
    for index, raw in enumerate(artifacts):
        label = f"artifacts[{index}]"
        artifact = _require_mapping(raw, label=label)
        _reject_unknown(
            artifact,
            {
                "id",
                "kind",
                "objective",
                "target",
                "layout_profile",
                "layout",
                "capture",
                "source",
                "series",
                "plot",
                "execution",
                "roadmap",
                "production",
                "editorial_handoff",
            },
            label=label,
        )
        artifact_id = _validate_slug(artifact.get("id"), label=f"{label}.id")
        if artifact_id in seen:
            raise FigureRequestError(f"duplicate artifact id: {artifact_id}")
        kind = artifact.get("kind")
        if kind not in REQUEST_KINDS:
            raise FigureRequestError(f"{label}.kind is unsupported: {kind!r}")
        item = {
            "id": artifact_id,
            "kind": kind,
            "objective": _require_nonempty_string(
                artifact.get("objective"), label=f"{label}.objective"
            ),
            "target": _validate_target(artifact.get("target"), label=f"{label}.target"),
        }
        if phase_order is None and "roadmap" in artifact:
            raise FigureRequestError(
                f"{label}.roadmap requires a request-level phase_order"
            )
        if phase_order is not None:
            if "roadmap" not in artifact:
                raise FigureRequestError(
                    f"{label}.roadmap is required when phase_order is declared"
                )
            item["roadmap"] = _validate_roadmap(
                artifact["roadmap"],
                artifact_kind=str(kind),
                phase_order=phase_order,
                label=f"{label}.roadmap",
            )
        if "layout_profile" in artifact:
            item["layout_profile"] = artifact["layout_profile"]
        if "layout" in artifact:
            item["layout"] = artifact["layout"]
        if kind == "omedit_capture":
            if any(
                key in artifact
                for key in ("source", "series", "plot", "execution", "production")
            ):
                raise FigureRequestError(f"{label} mixes OMEdit and scientific fields")
            item["capture"] = _validate_capture(artifact.get("capture"), label=f"{label}.capture")
        elif kind == "scientific_plot":
            if "capture" in artifact or "production" in artifact:
                raise FigureRequestError(f"{label} mixes scientific and OMEdit fields")
            item.update({key: artifact.get(key) for key in ("source", "series", "plot")})
            if "execution" in artifact:
                item["execution"] = artifact["execution"]
            _validate_scientific(item, label=label)
            if (
                phase_order is not None
                and item["execution"].get("timing") == "deferred"
                and item["execution"].get("phase") != item["roadmap"]["phase"]
            ):
                raise FigureRequestError(
                    f"{label}.execution.phase must equal {label}.roadmap.phase"
                )
        else:
            if any(
                key in artifact
                for key in ("capture", "source", "series", "plot", "execution")
            ):
                raise FigureRequestError(
                    f"{label} mixes book-native and manual/scientific fields"
                )
            if phase_order is None:
                raise FigureRequestError(
                    f"{label} book_native artifacts require phase_order and roadmap"
                )
            item["production"] = _validate_book_native(
                artifact.get("production"), label=f"{label}.production"
            )
        if "editorial_handoff" in artifact:
            editorial_handoff = artifact["editorial_handoff"]
            if not isinstance(editorial_handoff, list) or not editorial_handoff:
                raise FigureRequestError(f"{label}.editorial_handoff must be a non-empty list")
            item["editorial_handoff"] = [
                _validate_editorial_handoff(
                    note,
                    artifact_id=artifact_id,
                    label=f"{label}.editorial_handoff[{note_index}]",
                )
                for note_index, note in enumerate(editorial_handoff)
            ]
        _validate_profile_and_layout(item, label=label)
        normalized.append(item)
        seen.add(artifact_id)
    request["artifacts"] = normalized
    return request


def create_production_context(
    request_path: str | os.PathLike[str],
    *,
    pyx_root: str | os.PathLike[str],
    cybsim_root: str | os.PathLike[str],
    simulation_root: str | os.PathLike[str],
) -> ProductionContext:
    simulation = Path(simulation_root).expanduser().resolve(strict=False)
    book_root = (simulation / "cybsim").resolve(strict=False)
    resolved_request = Path(request_path).expanduser().resolve(strict=False)
    try:
        resolved_request.relative_to(book_root)
    except ValueError as exc:
        raise FigureRequestError(
            f"Production figure request must be book-owned under {book_root}: {resolved_request}"
        ) from exc
    return ProductionContext(
        request_path=resolved_request,
        request=load_figure_request(resolved_request),
        pyx_root=Path(pyx_root).expanduser().resolve(strict=False),
        cybsim_root=Path(cybsim_root).expanduser().resolve(strict=False),
        simulation_root=simulation,
    )


def layout_metrics(request: Mapping[str, Any], artifact: Mapping[str, Any]) -> dict[str, Any]:
    layout = BOOK_LAYOUTS[str(request["book_layout"])]
    text_width_inches = layout["latex_text_width_pt"] / layout["tex_points_per_inch"]
    fraction = float(artifact["layout"]["width_fraction"])
    inclusion = text_width_inches * fraction
    minimum_dpi = float(layout["minimum_effective_dpi"])
    minimum_pixels = math.ceil(inclusion * minimum_dpi - 1e-12)
    return {
        "layout_profile": artifact["layout_profile"],
        "width_fraction": fraction,
        "latex_text_width_inches": text_width_inches,
        "inclusion_width_inches": inclusion,
        "minimum_effective_dpi": minimum_dpi,
        "minimum_native_pixel_width": minimum_pixels,
    }


def acquisition_layout_metrics(
    request: Mapping[str, Any], artifact: Mapping[str, Any], panel: Mapping[str, Any]
) -> dict[str, Any]:
    plate = layout_metrics(request, artifact)
    composition = artifact["capture"]["composition"]
    columns = int(composition["columns"])
    span = int(panel["column_span"])
    aspect = float(panel["aspect_ratio"])
    plate_pixel_width = int(plate["minimum_native_pixel_width"])
    column_edges = [
        round(index * plate_pixel_width / columns) for index in range(columns + 1)
    ]
    nominal_column_width = plate_pixel_width / columns
    column_gap = round(
        nominal_column_width * float(composition.get("column_gap_fraction", 0.0))
    )
    first_column = int(panel["column"]) - 1
    last_column = first_column + span
    tile_pixel_width = column_edges[last_column] - column_edges[first_column] - column_gap
    if tile_pixel_width < 1:
        raise FigureRequestError(
            f"{artifact['id']}/{panel['acquisition_id']} column gap leaves no tile width"
        )
    tile_pixel_height = math.ceil(tile_pixel_width / aspect - 1e-12)
    text_width_inches = plate["latex_text_width_inches"]
    inches_per_pixel = plate["inclusion_width_inches"] / plate_pixel_width
    inclusion_width = tile_pixel_width * inches_per_pixel
    inclusion_height = tile_pixel_height * inches_per_pixel
    tile_fraction = inclusion_width / text_width_inches
    minimum_dpi = plate["minimum_effective_dpi"]
    minimum_content_width = math.ceil(inclusion_width * minimum_dpi - 1e-12)
    minimum_content_height = math.ceil(inclusion_height * minimum_dpi - 1e-12)
    trim_top_fraction = float(composition.get("trim_top_fraction", 0.0))
    crop = panel.get("crop_fractions", {})
    crop_left_fraction = float(crop.get("left", 0.0))
    crop_top_fraction = float(crop.get("top", 0.0))
    crop_right_fraction = float(crop.get("right", 0.0))
    crop_bottom_fraction = float(crop.get("bottom", 0.0))

    def minimum_native_extent(
        required_content: int, *, leading: Sequence[float], trailing: float
    ) -> int:
        native = required_content
        while (
            native
            - sum(math.floor(native * fraction + 1e-12) for fraction in leading)
            - math.floor(native * trailing + 1e-12)
            < required_content
        ):
            native += 1
        return native

    minimum_native_width = minimum_native_extent(
        minimum_content_width,
        leading=(crop_left_fraction,),
        trailing=crop_right_fraction,
    )
    minimum_native_height = minimum_native_extent(
        minimum_content_height,
        leading=(trim_top_fraction, crop_top_fraction),
        trailing=crop_bottom_fraction,
    )
    return {
        "layout_profile": artifact["layout_profile"],
        "plate_width_fraction": float(artifact["layout"]["width_fraction"]),
        "tile_width_fraction": tile_fraction,
        "grid_columns": columns,
        "column_span": span,
        "aspect_ratio": aspect,
        "latex_text_width_inches": text_width_inches,
        "inclusion_width_inches": inclusion_width,
        "inclusion_height_inches": inclusion_height,
        "minimum_effective_dpi": minimum_dpi,
        "minimum_native_pixel_width": minimum_native_width,
        "minimum_native_pixel_height": minimum_native_height,
        "minimum_content_pixel_width": minimum_content_width,
        "minimum_content_pixel_height": minimum_content_height,
        "tile_pixel_width": tile_pixel_width,
        "tile_pixel_height": tile_pixel_height,
        "column_gap_pixels": column_gap,
        "trim_top_fraction": trim_top_fraction,
        "crop_fractions": {
            "left": crop_left_fraction,
            "top": crop_top_fraction,
            "right": crop_right_fraction,
            "bottom": crop_bottom_fraction,
        },
    }


def _legacy_aspect_ratio(view: str) -> float:
    lowered = view.casefold()
    if "browser" in lowered:
        return 0.75
    if "text" in lowered:
        return 1.3
    if lowered == "icon":
        return 1.0
    return 1.5


def _capture_entries(artifact: Mapping[str, Any]) -> list[dict[str, Any]]:
    capture = artifact["capture"]
    if "acquisitions" not in capture:
        return [
            {
                "acquisition": {
                    "id": "main",
                    "targets": capture["targets"],
                    "view": capture["view"],
                    "navigation": capture["navigation"],
                    "keep_visible": capture["keep_visible"],
                },
                "panel": {
                    "acquisition_id": "main",
                    "row": 1,
                    "column": 1,
                    "column_span": 1,
                    "aspect_ratio": _legacy_aspect_ratio(str(capture["view"])),
                },
                "legacy": True,
            }
        ]
    panels = {
        item["acquisition_id"]: item for item in capture["composition"]["panels"]
    }
    return [
        {"acquisition": item, "panel": panels[item["id"]], "legacy": False}
        for item in capture["acquisitions"]
    ]


def _capture_target_display(target: Mapping[str, Any] | str) -> str:
    if isinstance(target, str):
        return target
    if "path" in target:
        return str(target["path"])
    if "author_input_key" in target:
        return f"<author input: {target['author_input_key']}>"
    return f"<{target['derived_from']}>{target['path_suffix']}"


def _capture_target_role(target: Mapping[str, Any] | str) -> str:
    return str(target.get("role", "legacy_target")) if isinstance(target, Mapping) else "legacy_target"


def _capture_unresolved_inputs(targets: Sequence[Mapping[str, Any] | str]) -> list[str]:
    keys = []
    for target in targets:
        if not isinstance(target, Mapping):
            continue
        key = target.get("author_input_key") or target.get("derived_from")
        if key and key not in keys:
            keys.append(str(key))
    return keys


def _resolve_modelica_declaration(
    context: ProductionContext, target_path: str
) -> dict[str, Any]:
    """Resolve one exact CybSim declaration against the live source tree."""

    if not target_path.startswith("CybSim."):
        raise FigureRequestError(
            f"Modelica identity must be rooted at CybSim: {target_path}"
        )
    parts = target_path.split(".")[1:]
    source_path = context.cybsim_root.joinpath(*parts, "package.mo")
    if not source_path.is_file():
        source_path = Path()
        for count in range(len(parts), 0, -1):
            candidates = (
                context.cybsim_root.joinpath(*parts[:count]).with_suffix(".mo"),
                context.cybsim_root.joinpath(*parts[:count], "package.mo"),
            )
            source_path = next(
                (candidate for candidate in candidates if candidate.is_file()), Path()
            )
            if source_path.is_file():
                break
    if not source_path.is_file():
        raise FigureRequestError(
            f"Could not resolve live CybSim source for {target_path}"
        )
    source_path = source_path.resolve(strict=True)
    try:
        relative = source_path.relative_to(context.cybsim_root)
    except ValueError as exc:
        raise FigureRequestError(
            f"Resolved CybSim source escapes the live root: {source_path}"
        ) from exc
    text = source_path.read_text(encoding="utf-8")
    leaf = re.escape(parts[-1])
    match = re.search(
        rf"(?m)^[ \t]*(?:(?:encapsulated|partial|replaceable)[ \t]+)*"
        rf"(?P<kind>{_MODELICA_DECLARATION_KINDS})[ \t]+{leaf}\b",
        text,
    )
    if match is None:
        raise FigureRequestError(
            f"Live CybSim source {relative} does not declare {target_path}"
        )
    return {
        "target_path": target_path,
        "source_path": source_path,
        "relative_path": str(relative).replace("\\", "/"),
        "source_sha256": sha256_file(source_path),
        "text": text,
        "match": match,
        "declaration_line": text.count("\n", 0, match.start()) + 1,
        "restriction": match.group("kind"),
    }


def _capture_modelica_identities(
    context: ProductionContext, artifact: Mapping[str, Any]
) -> list[dict[str, Any]]:
    """Verify requested CybSim declarations and nested instances against live source."""

    records: list[dict[str, Any]] = []
    def resolve_declaration(target_path: str) -> dict[str, Any]:
        return _resolve_modelica_declaration(context, target_path)

    def resolve_instance(
        *, acquisition_id: str, target_path: str, carrier_path: str,
        declaration_paths: set[str],
    ) -> dict[str, Any]:
        current_path = carrier_path
        chain = []
        for component in target_path.split("."):
            current = resolve_declaration(current_path)
            leaf = re.escape(current_path.rsplit(".", 1)[-1])
            end_match = re.search(
                rf"(?m)^[ \t]*end[ \t]+{leaf}[ \t]*;",
                current["text"][current["match"].end() :],
            )
            if end_match is None:
                raise FigureRequestError(
                    f"Could not delimit live Modelica class body for {current_path}"
                )
            body_start = current["match"].end()
            body_end = body_start + end_match.start()
            body = current["text"][body_start:body_end]
            component_match = re.search(
                rf"(?m)^[ \t]*(?:(?:final|inner|outer|replaceable|redeclare|"
                rf"parameter|constant|input|output|discrete|flow|stream)[ \t]+)*"
                rf"(?P<type>[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)[ \t]+"
                rf"{re.escape(component)}\b",
                body,
            )
            if component_match is None:
                raise FigureRequestError(
                    f"Live CybSim carrier {current_path} does not declare instance component "
                    f"{component!r} from {target_path!r}"
                )
            declared_type = component_match.group("type")
            if declared_type.startswith("CybSim."):
                candidate_paths = [declared_type]
            else:
                local_path = f"{current_path.rsplit('.', 1)[0]}.{declared_type}"
                root_path = f"CybSim.{declared_type}"
                candidate_paths = (
                    [root_path, local_path]
                    if "." in declared_type
                    else [local_path, root_path]
                )
            declared = None
            for declared_path in dict.fromkeys(candidate_paths):
                try:
                    declared = resolve_declaration(declared_path)
                    break
                except FigureRequestError:
                    continue
            if declared is None:
                raise FigureRequestError(
                    f"Could not resolve declared Modelica type {declared_type!r} "
                    f"for {current_path}.{component} against {candidate_paths}"
                )
            component_offset = body_start + component_match.start()
            chain.append(
                {
                    "component": component,
                    "carrier_path": current_path,
                    "declared_type_path": declared_path,
                    "source_path": current["relative_path"],
                    "source_sha256": current["source_sha256"],
                    "declaration_line": current["text"].count(
                        "\n", 0, component_offset
                    )
                    + 1,
                }
            )
            current_path = declared["target_path"]
        if declaration_paths and current_path not in declaration_paths:
            raise FigureRequestError(
                f"Effective instance {carrier_path}.{target_path} resolves to "
                f"{current_path}, not one of {sorted(declaration_paths)}"
            )
        final = chain[-1]
        return {
            "acquisition_id": acquisition_id,
            "target_role": "instance",
            "target_path": target_path,
            "carrier_path": carrier_path,
            "effective_instance_path": f"{carrier_path}.{target_path}",
            "resolved_declaration_path": current_path,
            "source_path": final["source_path"],
            "source_sha256": final["source_sha256"],
            "declaration_line": final["declaration_line"],
            "restriction": "component",
            "resolution_chain": chain,
            "verification": "static_live_source_exact_instance_chain",
        }

    for entry in _capture_entries(artifact):
        acquisition = entry["acquisition"]
        carrier_provenance = acquisition.get("carrier_provenance", {})
        temporary_carrier = (
            isinstance(carrier_provenance, Mapping)
            and carrier_provenance.get("kind") == "TEMPORARY_UNVERSIONED_CARRIER"
        )
        declaration_paths = {
            str(target["path"])
            for target in acquisition["targets"]
            if isinstance(target, Mapping)
            and target.get("role") == "declaration_class"
            and "path" in target
        }
        carrier_paths = [
            str(target["path"])
            for target in acquisition["targets"]
            if isinstance(target, Mapping)
            and target.get("role") == "carrier_class"
            and "path" in target
        ]
        for target in acquisition["targets"]:
            if not isinstance(target, Mapping) or "path" not in target:
                continue
            role = str(target.get("role", ""))
            target_path = str(target["path"])
            if role == "instance":
                if temporary_carrier:
                    generic_path = next(iter(declaration_paths))
                    resolved = resolve_declaration(generic_path)
                    records.append(
                        {
                            "acquisition_id": acquisition["id"],
                            "target_role": "instance",
                            "target_path": target_path,
                            "carrier_provenance": dict(carrier_provenance),
                            "implementation_authority_path": generic_path,
                            "source_path": resolved["relative_path"],
                            "source_sha256": resolved["source_sha256"],
                            "declaration_line": resolved["declaration_line"],
                            "restriction": "temporary_acquisition_instance",
                            "verification": (
                                "typed_temporary_unversioned_carrier_bound_to_live_generic_class"
                            ),
                        }
                    )
                    continue
                if len(carrier_paths) != 1:
                    raise FigureRequestError(
                        f"{artifact['id']}.{acquisition['id']} instance verification "
                        "requires exactly one carrier_class target"
                    )
                records.append(
                    resolve_instance(
                        acquisition_id=str(acquisition["id"]),
                        target_path=target_path,
                        carrier_path=carrier_paths[0],
                        declaration_paths=declaration_paths,
                    )
                )
                continue
            if role not in {
                "class",
                "package",
                "declaration_class",
                "authoritative_source_class",
                "carrier_class",
            }:
                continue
            if not target_path.startswith("CybSim."):
                continue
            resolved = resolve_declaration(target_path)
            restriction = resolved["restriction"]
            if role == "package" and restriction != "package":
                raise FigureRequestError(
                    f"{target_path} is requested as package but declares {restriction}"
                )
            records.append(
                {
                    "acquisition_id": acquisition["id"],
                    "target_role": role,
                    "target_path": target_path,
                    "source_path": resolved["relative_path"],
                    "source_sha256": resolved["source_sha256"],
                    "declaration_line": resolved["declaration_line"],
                    "restriction": restriction,
                    "verification": "static_live_source_exact_declaration",
                }
            )
    return records


def derive_acquisition_paths(
    context: ProductionContext, artifact: Mapping[str, Any]
) -> list[dict[str, str]]:
    if artifact["kind"] != "omedit_capture":
        return []
    paths = []
    for entry in _capture_entries(artifact):
        acquisition_id = str(entry["acquisition"]["id"])
        if entry["legacy"]:
            filename = f"{artifact['id']}_raw.png"
        else:
            filename = f"{artifact['id']}__{acquisition_id}_raw.png"
        relative = f"latex/figures/manual-input/{context.campaign_id}/{filename}"
        _owned_path(context.book_root, relative, label=f"{artifact['id']}.{acquisition_id}.raw")
        paths.append({"acquisition_id": acquisition_id, "raw": relative})
    if len({item["raw"] for item in paths}) != len(paths):
        raise FigureRequestError(f"{artifact['id']} derives duplicate raw acquisition paths")
    return paths


def _book_native_source_path(
    context: ProductionContext, artifact: Mapping[str, Any]
) -> Path:
    source = artifact["production"]["source"]
    roots = {
        "simulation": context.simulation_root,
        "cybsim": context.cybsim_root,
        "pyxcybsim": context.pyx_root,
    }
    return _owned_path(
        roots[str(source["repository"])],
        str(source["path"]),
        label=f"{artifact['id']}.book_native_source",
    )


def derive_artifact_paths(context: ProductionContext, artifact: Mapping[str, Any]) -> dict[str, Any]:
    campaign = context.campaign_id
    artifact_id = str(artifact["id"])
    generated = f"latex/figures/generated/{campaign}"
    if artifact["kind"] == "omedit_capture":
        raw_paths = derive_acquisition_paths(context, artifact)
        paths: dict[str, Any] = {"publication": f"{generated}/{artifact_id}.png"}
        if "acquisitions" in artifact["capture"]:
            paths["raws"] = {item["acquisition_id"]: item["raw"] for item in raw_paths}
            if artifact["capture"]["composition"].get("grayscale_review", False):
                paths["review"] = f"{generated}/{artifact_id}_review.png"
        else:
            paths["raw"] = raw_paths[0]["raw"]
    elif artifact["kind"] == "scientific_plot":
        paths = {
            "publication": f"{generated}/{artifact_id}.pdf",
            "review": f"{generated}/{artifact_id}_review.png",
            "normalized_data": f"figures/data/{campaign}/{artifact_id}.csv",
        }
    else:
        publication_format = str(artifact["production"]["publication_format"])
        paths = {"publication": f"{generated}/{artifact_id}.{publication_format}"}
    for role, relative in paths.items():
        if role == "raws":
            continue
        _owned_path(context.book_root, relative, label=f"{artifact_id}.{role}")
    raw_relatives = list(paths.get("raws", {}).values())
    if "raw" in paths:
        raw_relatives.append(paths["raw"])
    if any(
        PurePosixPath(raw).parts[:3] == PurePosixPath(paths["publication"]).parts[:3]
        for raw in raw_relatives
    ):
        raise FigureRequestError("manual-input and generated publication trees must be distinct")
    if artifact["kind"] == "book_native":
        publication = _owned_path(
            context.book_root, paths["publication"], label=f"{artifact_id}.publication"
        )
        if _book_native_source_path(context, artifact) == publication:
            raise FigureRequestError(
                f"{artifact_id} book-native source and generated publication must differ"
            )
    return paths


def _png_dimensions(path: Path) -> tuple[int, int]:
    try:
        from PIL import Image
    except Exception as exc:  # pragma: no cover - available in om_env
        raise FigureRequestError("Pillow is required for raster validation") from exc
    with Image.open(path) as image:
        width, height = image.size
    return int(width), int(height)


def _compose_manual_plate(
    context: ProductionContext,
    artifact: Mapping[str, Any],
    paths: Mapping[str, Any],
) -> tuple[Path, list[dict[str, Any]], list[dict[str, Any]]]:
    """Compose declared native raws without fabricating or upscaling.

    The optional top trim removes only explicitly declared OMEdit chrome.  Raw
    evidence remains byte-identical and every derived crop, fit, row shift, gap,
    and annotation is recorded in the returned provenance.
    """

    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as exc:  # pragma: no cover - available in om_env
        raise FigureRequestError("Pillow is required for raster composition") from exc

    composition_spec = artifact["capture"]["composition"]
    entries = _capture_entries(artifact)
    plate_metrics = layout_metrics(context.request, artifact)
    plate_width = int(plate_metrics["minimum_native_pixel_width"])
    columns = int(composition_spec["columns"])
    column_edges = [round(index * plate_width / columns) for index in range(columns + 1)]
    nominal_column_width = plate_width / columns
    column_gap = round(
        nominal_column_width * float(composition_spec.get("column_gap_fraction", 0.0))
    )
    trim_top_fraction = float(composition_spec.get("trim_top_fraction", 0.0))
    render_annotations = bool(composition_spec.get("render_annotations", False))
    role_layout_kind = str(composition_spec.get("role_layout", {}).get("kind", ""))
    row_heights: dict[int, int] = {}
    prepared: list[dict[str, Any]] = []
    raw_provenance: list[dict[str, Any]] = []

    for entry in entries:
        acquisition = entry["acquisition"]
        panel_spec = entry["panel"]
        acquisition_id = str(acquisition["id"])
        unresolved = _capture_unresolved_inputs(acquisition["targets"])
        if unresolved:
            raise FigureRequestError(
                f"{artifact['id']}/{acquisition_id} still requires author input: "
                + ", ".join(unresolved)
            )
        raw_relative = paths["raws"][acquisition_id]
        raw_path = _owned_path(context.book_root, raw_relative, label="manual raw")
        if not raw_path.is_file():
            raise FigureRequestError(f"Required manual capture is missing: {raw_path}")
        if raw_path.suffix.lower() != ".png":
            raise FigureRequestError(f"Manual capture must be PNG: {raw_path}")
        source_width, source_height = _png_dimensions(raw_path)
        crop = panel_spec.get("crop_fractions", {})
        crop_left = math.floor(source_width * float(crop.get("left", 0.0)) + 1e-12)
        global_trim_top = math.floor(source_height * trim_top_fraction + 1e-12)
        panel_crop_top = math.floor(
            source_height * float(crop.get("top", 0.0)) + 1e-12
        )
        crop_top = global_trim_top + panel_crop_top
        crop_right = math.floor(source_width * float(crop.get("right", 0.0)) + 1e-12)
        crop_bottom = math.floor(
            source_height * float(crop.get("bottom", 0.0)) + 1e-12
        )
        content_width = source_width - crop_left - crop_right
        content_height = source_height - crop_top - crop_bottom
        if content_width < 1 or content_height < 1:
            raise FigureRequestError(
                f"{artifact['id']}/{acquisition_id} crop removes the complete raw"
            )
        metrics = acquisition_layout_metrics(context.request, artifact, panel_spec)
        if (
            source_width < metrics["minimum_native_pixel_width"]
            or source_height < metrics["minimum_native_pixel_height"]
            or content_width < metrics["minimum_content_pixel_width"]
            or content_height < metrics["minimum_content_pixel_height"]
        ):
            raise FigureRequestError(
                f"{artifact['id']}/{acquisition_id} has a {source_width}x{source_height}px "
                f"native raw and {content_width}x{content_height}px of declared publication "
                f"content but requires at least {metrics['minimum_native_pixel_width']}x"
                f"{metrics['minimum_native_pixel_height']}px native and "
                f"{metrics['minimum_content_pixel_width']}x"
                f"{metrics['minimum_content_pixel_height']}px after trim for its "
                "publication tile; "
                "upscaling is prohibited"
            )
        first_column = int(panel_spec["column"]) - 1
        last_column = first_column + int(panel_spec["column_span"])
        tile_width = int(metrics["tile_pixel_width"])
        tile_height = int(metrics["tile_pixel_height"])
        row = int(panel_spec["row"])
        row_heights[row] = max(row_heights.get(row, 0), tile_height)
        raw_hash = sha256_file(raw_path)
        prepared.append(
            {
                "acquisition_id": acquisition_id,
                "raw_path": raw_path,
                "raw_relative": raw_relative,
                "raw_hash": raw_hash,
                "source_width": source_width,
                "source_height": source_height,
                "crop_left": crop_left,
                "crop_top": crop_top,
                "crop_right": crop_right,
                "crop_bottom": crop_bottom,
                "global_trim_top": global_trim_top,
                "panel_crop_top": panel_crop_top,
                "content_width": content_width,
                "content_height": content_height,
                "row": row,
                "column_start": first_column,
                "column_end": last_column,
                "declared_x": column_edges[first_column] + column_gap // 2,
                "tile_width": tile_width,
                "tile_height": tile_height,
                "panel": panel_spec,
                "targets": acquisition["targets"],
            }
        )
        raw_provenance.append(
            {
                "acquisition_id": acquisition_id,
                "path": raw_relative,
                "sha256": raw_hash,
                "bytes": raw_path.stat().st_size,
                "pixel_width": source_width,
                "pixel_height": source_height,
                "content_pixel_width": content_width,
                "content_pixel_height": content_height,
                "crop_left_pixels": crop_left,
                "trim_top_pixels": global_trim_top,
                "crop_top_pixels": crop_top,
                "crop_right_pixels": crop_right,
                "crop_bottom_pixels": crop_bottom,
                "panel_crop_pixels": {
                    "left": crop_left,
                    "top": panel_crop_top,
                    "right": crop_right,
                    "bottom": crop_bottom,
                },
                "tile_pixel_width": tile_width,
                "tile_pixel_height": tile_height,
                "tile_inclusion_width_inches": metrics["inclusion_width_inches"],
                "tile_inclusion_height_inches": metrics["inclusion_height_inches"],
                "minimum_native_pixel_width": metrics[
                    "minimum_native_pixel_width"
                ],
                "minimum_native_pixel_height": metrics[
                    "minimum_native_pixel_height"
                ],
                "minimum_effective_dpi": metrics["minimum_effective_dpi"],
                "effective_width_dpi": content_width
                / metrics["inclusion_width_inches"],
                "effective_height_dpi": content_height
                / metrics["inclusion_height_inches"],
                "effective_dpi": min(
                    content_width / metrics["inclusion_width_inches"],
                    content_height / metrics["inclusion_height_inches"],
                ),
                "capture_date": None,
            }
        )

    rows = sorted(row_heights)
    row_alignment = str(composition_spec.get("row_alignment", "declared"))
    row_shifts: dict[int, int] = {}
    row_bounds: dict[int, tuple[int, int]] = {}
    for row in rows:
        row_items = [item for item in prepared if item["row"] == row]
        left = min(item["declared_x"] for item in row_items)
        right = max(item["declared_x"] + item["tile_width"] for item in row_items)
        width = right - left
        if row_alignment == "left":
            target_left = column_gap // 2
        elif row_alignment == "center":
            target_left = (plate_width - width) // 2
        elif row_alignment == "right":
            target_left = plate_width - width - (column_gap - column_gap // 2)
        else:
            target_left = left
        row_shifts[row] = target_left - left
        row_bounds[row] = (target_left, target_left + width)

    group_by_id = {
        acquisition_id: str(group["heading"])
        for group in composition_spec.get("groups", [])
        for acquisition_id in group["acquisition_ids"]
    }
    row_group_headings: dict[int, str] = {}
    for row in rows:
        headings = {
            group_by_id[item["acquisition_id"]]
            for item in prepared
            if item["row"] == row and item["acquisition_id"] in group_by_id
        }
        if len(headings) > 1:
            raise FigureRequestError(
                f"{artifact['id']} row {row} has more than one composition group heading"
            )
        row_group_headings[row] = next(iter(headings), "")

    def load_font(size: int, *, bold: bool = False) -> Any:
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        try:
            return ImageFont.truetype(name, size=size)
        except OSError as exc:  # pragma: no cover - Pillow distributions include DejaVu
            raise FigureRequestError(f"Deterministic composition font is unavailable: {name}") from exc

    measurement = Image.new("RGB", (1, 1), "white")
    measure_draw = ImageDraw.Draw(measurement)
    group_font = load_font(max(16, round(nominal_column_width * 0.15)), bold=True)
    label_size = max(
        11,
        round(
            nominal_column_width
            * float(composition_spec.get("panel_annotation_font_fraction", 0.085))
        ),
    )
    target_label_size = max(7, round(nominal_column_width * 0.050))
    row_label_heights: dict[int, int] = {}
    labels: dict[str, list[dict[str, Any]]] = {}

    def fitted_line(text: str, max_width: int, preferred_size: int) -> dict[str, Any]:
        size = preferred_size
        while size > 6:
            font = load_font(size)
            box = measure_draw.textbbox((0, 0), text, font=font)
            if box[2] - box[0] <= max_width:
                return {"text": text, "font": font, "box": box, "size": size}
            size -= 1
        raise FigureRequestError(
            f"{artifact['id']} annotation cannot fit without microscopic text: {text!r}"
        )

    for item in prepared:
        panel = item["panel"]
        first_line = " ".join(
            value
            for value in (str(panel.get("panel_label", "")), str(panel.get("heading", "")))
            if value
        )
        item_lines: list[dict[str, Any]] = []
        if render_annotations and first_line:
            item_lines.append(fitted_line(first_line, item["tile_width"], label_size))
        if render_annotations and composition_spec.get("add_target_labels", True):
            target_text = " · ".join(_capture_target_display(value) for value in item["targets"])
            item_lines.append(
                fitted_line(target_text, item["tile_width"], target_label_size)
            )
        labels[item["acquisition_id"]] = item_lines
        line_height = sum(line["box"][3] - line["box"][1] for line in item_lines)
        if item_lines:
            line_height += 4 * (len(item_lines) - 1) + 8
        row_label_heights[item["row"]] = max(
            row_label_heights.get(item["row"], 0), line_height
        )

    group_heights: dict[int, int] = {}
    for row, heading in row_group_headings.items():
        if render_annotations and heading:
            box = measure_draw.textbbox((0, 0), heading, font=group_font)
            group_heights[row] = box[3] - box[1] + 10
        else:
            group_heights[row] = 0
    row_gap = max(10, round(nominal_column_width * 0.12)) if render_annotations else 0
    row_offsets: dict[int, int] = {}
    plate_height = 0
    for index, row in enumerate(rows):
        row_offsets[row] = plate_height + group_heights[row]
        plate_height += group_heights[row] + row_heights[row] + row_label_heights.get(row, 0)
        if index < len(rows) - 1:
            plate_height += row_gap
    canvas = Image.new("RGB", (plate_width, plate_height), "white")
    draw = ImageDraw.Draw(canvas)
    if render_annotations:
        for row, heading in row_group_headings.items():
            if not heading:
                continue
            box = draw.textbbox((0, 0), heading, font=group_font)
            width = box[2] - box[0]
            draw.text(
                ((plate_width - width) // 2, row_offsets[row] - group_heights[row]),
                heading,
                fill="black",
                font=group_font,
            )
    transformations: list[dict[str, Any]] = []
    for item in prepared:
        with Image.open(item["raw_path"]) as source:
            image = source.convert("RGB").crop(
                (
                    item["crop_left"],
                    item["crop_top"],
                    item["source_width"] - item["crop_right"],
                    item["source_height"] - item["crop_bottom"],
                )
            )
            scale = min(
                item["tile_width"] / item["content_width"],
                item["tile_height"] / item["content_height"],
                1.0,
            )
            resized_width = max(1, math.floor(item["content_width"] * scale + 1e-12))
            resized_height = max(1, math.floor(item["content_height"] * scale + 1e-12))
            if (resized_width, resized_height) != image.size:
                image = image.resize((resized_width, resized_height), Image.Resampling.LANCZOS)
            tile_x = item["declared_x"] + row_shifts[item["row"]]
            tile_y = row_offsets[item["row"]]
            requested_vertical_alignment = str(
                item["panel"].get("row_vertical_alignment", "declared")
            )
            if requested_vertical_alignment == "center" or (
                requested_vertical_alignment == "declared"
                and role_layout_kind == "ICON_DIALOG_DOMINANT"
            ):
                tile_y += (row_heights[item["row"]] - item["tile_height"]) // 2
                effective_vertical_alignment = "center_in_row"
            elif requested_vertical_alignment == "bottom":
                tile_y += row_heights[item["row"]] - item["tile_height"]
                effective_vertical_alignment = "bottom_in_row"
            elif requested_vertical_alignment == "top":
                effective_vertical_alignment = "top_in_row"
            else:
                effective_vertical_alignment = "declared"
            paste_x = tile_x + (item["tile_width"] - resized_width) // 2
            paste_y = tile_y + (item["tile_height"] - resized_height) // 2
            canvas.paste(image, (paste_x, paste_y))
        label_rectangles = []
        label_y = row_offsets[item["row"]] + row_heights[item["row"]] + 4
        for line in labels[item["acquisition_id"]]:
            box = draw.textbbox((0, 0), line["text"], font=line["font"])
            width = box[2] - box[0]
            height = box[3] - box[1]
            label_x = tile_x + (item["tile_width"] - width) // 2
            draw.text((label_x, label_y), line["text"], fill="black", font=line["font"])
            label_rectangles.append([label_x, label_y, width, height])
            label_y += height + 4
        transformations.append(
            {
                "acquisition_id": item["acquisition_id"],
                "row": item["row"],
                "type": "trim_declared_omedit_chrome_then_fit_with_white_padding",
                "source_dimensions": [item["source_width"], item["source_height"]],
                "crop_rectangle": [
                    item["crop_left"],
                    item["crop_top"],
                    item["content_width"],
                    item["content_height"],
                ],
                "trimmed_region_semantics": (
                    "omedit_top_header_chrome_and_declared_panel_whitespace"
                    if item["crop_left"]
                    or item["panel_crop_top"]
                    or item["crop_right"]
                    or item["crop_bottom"]
                    else "omedit_top_header_chrome"
                ),
                "resized_dimensions": [resized_width, resized_height],
                "tile_rectangle": [
                    tile_x,
                    tile_y,
                    item["tile_width"],
                    item["tile_height"],
                ],
                "paste_origin": [paste_x, paste_y],
                "row_alignment": row_alignment,
                "vertical_alignment": effective_vertical_alignment,
                "row_content_bounds": list(row_bounds[item["row"]]),
                "column_gap_pixels": column_gap,
                "annotation_lines": [line["text"] for line in labels[item["acquisition_id"]]],
                "annotation_font_sizes": [
                    line["size"] for line in labels[item["acquisition_id"]]
                ],
                "annotation_rectangles": label_rectangles,
                "cropped": bool(
                    item["crop_left"]
                    or item["crop_top"]
                    or item["crop_right"]
                    or item["crop_bottom"]
                ),
                "upscaled": False,
            }
        )
    publication = _owned_path(context.book_root, paths["publication"], label="manual publication")
    publication.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(publication, format="PNG", optimize=False, compress_level=9)
    if "review" in paths:
        review = _owned_path(context.book_root, paths["review"], label="manual review")
        review.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("L").convert("RGB").save(
            review, format="PNG", optimize=False, compress_level=9
        )
    for item in prepared:
        if sha256_file(item["raw_path"]) != item["raw_hash"]:
            raise FigureRequestError(
                f"Raw capture changed during composition: {item['raw_relative']}"
            )
    return publication, raw_provenance, transformations


def capture_sheet_payload(context: ProductionContext) -> dict[str, Any]:
    captures: list[dict[str, Any]] = []
    artifact_groups: list[dict[str, Any]] = []
    for artifact in context.request["artifacts"]:
        if artifact["kind"] != "omedit_capture":
            continue
        paths = derive_artifact_paths(context, artifact)
        group_captures: list[dict[str, Any]] = []
        for entry in _capture_entries(artifact):
            acquisition = entry["acquisition"]
            panel = entry["panel"]
            acquisition_id = str(acquisition["id"])
            raw_relative = (
                paths["raw"] if entry["legacy"] else paths["raws"][acquisition_id]
            )
            if entry["legacy"]:
                metrics = layout_metrics(context.request, artifact)
                aspect = float(panel["aspect_ratio"])
                metrics = {
                    **metrics,
                    "plate_width_fraction": metrics["width_fraction"],
                    "tile_width_fraction": metrics["width_fraction"],
                    "grid_columns": 1,
                    "column_span": 1,
                    "aspect_ratio": aspect,
                    "inclusion_height_inches": metrics["inclusion_width_inches"] / aspect,
                    "minimum_native_pixel_height": math.ceil(
                        metrics["inclusion_width_inches"]
                        / aspect
                        * metrics["minimum_effective_dpi"]
                        - 1e-12
                    ),
                }
            else:
                metrics = acquisition_layout_metrics(context.request, artifact, panel)
            raw_path = _owned_path(context.book_root, raw_relative, label="capture raw")
            observed = None
            warnings: list[str] = []
            if raw_path.is_file():
                observed = {
                    "sha256": sha256_file(raw_path),
                    "readable_png": False,
                }
                try:
                    width, height = _png_dimensions(raw_path)
                except (OSError, ValueError):
                    warnings.append(
                        "INVALID_RAW_IMAGE: file is present and hashable but is not a "
                        "readable PNG capture."
                    )
                else:
                    trim_top_pixels = math.floor(
                        height * float(metrics.get("trim_top_fraction", 0.0)) + 1e-12
                    )
                    content_height = height - trim_top_pixels
                    effective_width_dpi = width / metrics["inclusion_width_inches"]
                    effective_height_dpi = (
                        content_height / metrics["inclusion_height_inches"]
                    )
                    observed.update(
                        {
                            "readable_png": True,
                            "pixel_width": width,
                            "pixel_height": height,
                            "content_pixel_width": width,
                            "content_pixel_height": content_height,
                            "trim_top_pixels": trim_top_pixels,
                            "effective_width_dpi": effective_width_dpi,
                            "effective_height_dpi": effective_height_dpi,
                            "effective_dpi": min(
                                effective_width_dpi, effective_height_dpi
                            ),
                        }
                    )
                    if width < metrics["minimum_native_pixel_width"]:
                        warnings.append(
                            "INSUFFICIENT_NATIVE_WIDTH: capture is below the calculated 300 dpi "
                            "tile-width requirement; recapture at native resolution. "
                            "Upscaling is prohibited."
                        )
                    if height < metrics["minimum_native_pixel_height"]:
                        warnings.append(
                            "INSUFFICIENT_NATIVE_HEIGHT: capture is below the calculated 300 dpi "
                            "tile-height requirement after declared trim; recapture at native resolution. "
                            "Upscaling is prohibited."
                        )
            targets = acquisition["targets"]
            unresolved = _capture_unresolved_inputs(targets)
            specification_ready = not unresolved
            raw_present = raw_path.is_file()
            raw_hash_computed = observed is not None and isinstance(
                observed.get("sha256"), str
            )
            raw_integrity_valid = bool(
                observed is not None and observed.get("readable_png") is True
            )
            raw_hash_valid = raw_hash_computed and raw_integrity_valid
            generation_ready = (
                specification_ready and raw_present and raw_hash_valid and not warnings
            )
            capture = {
                "artifact_id": artifact["id"],
                "acquisition_id": acquisition_id,
                # Deprecated compatibility field: this is specification readiness,
                # not evidence that the raw exists on disk.
                "status": "blocked_author_input" if unresolved else "ready",
                "specification_status": (
                    "blocked_author_input" if unresolved else "ready_to_capture"
                ),
                "specification_ready": specification_ready,
                "raw_required": True,
                "raw_present": raw_present,
                "raw_hash_computed": raw_hash_computed,
                "raw_integrity_valid": raw_integrity_valid,
                "raw_hash_valid": raw_hash_valid,
                "generation_ready": generation_ready,
                "unresolved_author_inputs": unresolved,
                "objective": artifact["objective"],
                "targets": [
                    {
                        "role": _capture_target_role(target),
                        "value": _capture_target_display(target),
                    }
                    for target in targets
                ],
                # Kept for backward-compatible consumers of legacy capture sheets.
                "target": [_capture_target_display(target) for target in targets],
                "view": acquisition["view"],
                "dialog_context": acquisition.get("dialog_context"),
                "navigation": acquisition["navigation"],
                "keep_visible": acquisition["keep_visible"],
                "raw_filename": PurePosixPath(raw_relative).name,
                "raw_repository_path": raw_relative,
                "manual_input_directory": str(PurePosixPath(raw_relative).parent),
                "publication_repository_path": paths["publication"],
                "panel": dict(panel),
                "layout": metrics,
                "guidance": [
                    "Capture this native OMEdit view on its own; do not arrange a plate manually.",
                    "Capture at native resolution.",
                    "Do not upscale.",
                    "Preserve useful surrounding OMEdit class and navigation context.",
                    "Do not include unrelated desktop or private content.",
                ],
                "observed_raw": observed,
                "warnings": warnings,
            }
            captures.append(capture)
            group_captures.append(capture)
        composition = artifact["capture"].get(
            "composition",
            {
                "type": "single",
                "columns": 1,
                "panels": [dict(_capture_entries(artifact)[0]["panel"])],
                "add_target_labels": False,
            },
        )
        artifact_groups.append(
            {
                "artifact_id": artifact["id"],
                "objective": artifact["objective"],
                "publication_repository_path": paths["publication"],
                "raw_acquisition_count": len(group_captures),
                "capture_status": (
                    "blocked_author_input"
                    if any(item["status"] != "ready" for item in group_captures)
                    else "ready"
                ),
                "specification_status": (
                    "blocked_author_input"
                    if any(not item["specification_ready"] for item in group_captures)
                    else "ready_to_capture"
                ),
                "raw_presence_status": (
                    "complete"
                    if all(item["raw_present"] for item in group_captures)
                    else "incomplete"
                ),
                "generation_status": (
                    "ready"
                    if all(item["generation_ready"] for item in group_captures)
                    else "blocked"
                ),
                "composition": composition,
                "composition_spec_sha256": fingerprint(composition),
                "publication_processing": [
                    "Preserve every raw acquisition unchanged as evidence.",
                    "Apply only deterministic crop/normalization recorded in provenance.",
                    "Compose the publication plate from the declared grid and panel metadata.",
                    "Add only enabled group headings, panel labels, short headings, and optional target labels deterministically.",
                    "Do not fabricate, redraw, or semantically alter captured OMEdit content.",
                ],
                "captures": group_captures,
            }
        )
    return {
        "schema_version": CAPTURE_SHEET_SCHEMA_VERSION,
        "campaign_id": context.campaign_id,
        "request_path": str(context.request_path.relative_to(context.book_root)).replace("\\", "/"),
        "manual_input_root": f"latex/figures/manual-input/{context.campaign_id}",
        "capture_method": "author_assisted_manual_omedit",
        "computer_use_required": False,
        "publication_artifact_count": len(artifact_groups),
        "raw_acquisition_count": len(captures),
        # Deprecated compatibility counters: these describe specification
        # readiness only.  Explicit physical-evidence counters follow.
        "legacy_field_semantics": {
            "status": "deprecated_specification_readiness_only",
            "ready_raw_count": "deprecated_specification_readiness_count_only",
            "blocked_raw_count": "deprecated_specification_blocked_count_only",
        },
        "ready_raw_count": sum(item["status"] == "ready" for item in captures),
        "blocked_raw_count": sum(item["status"] != "ready" for item in captures),
        "specification_ready_raw_count": sum(item["specification_ready"] for item in captures),
        "specification_blocked_raw_count": sum(
            not item["specification_ready"] for item in captures
        ),
        "raw_present_count": sum(item["raw_present"] for item in captures),
        "raw_hash_computed_count": sum(item["raw_hash_computed"] for item in captures),
        "raw_integrity_valid_count": sum(
            item["raw_integrity_valid"] for item in captures
        ),
        "raw_hash_valid_count": sum(item["raw_hash_valid"] for item in captures),
        "generation_ready_raw_count": sum(item["generation_ready"] for item in captures),
        "artifacts": artifact_groups,
        "captures": captures,
    }


def capture_sheet_markdown(payload: Mapping[str, Any]) -> str:
    lines = [
        f"# Capture sheet: {payload['campaign_id']}",
        "",
        "Computer Use is optional. Capture real OMEdit views manually when needed; never fabricate GUI evidence.",
        "Capture each raw view independently. The tooling composes declared publication plates deterministically; do not arrange unrelated OMEdit windows in ShareX.",
        "Specification readiness means that acquisition instructions are resolved; it does not mean that a raw is already present on disk.",
        "",
        f"- Planned manual raws: `{payload.get('raw_acquisition_count', 0)}`",
        f"- Specification-ready raws: `{payload.get('specification_ready_raw_count', payload.get('ready_raw_count', 0))}`",
        f"- Raws present on disk: `{payload.get('raw_present_count', 0)}`",
        f"- Raws with a computed SHA-256: `{payload.get('raw_hash_computed_count', 0)}`",
        f"- Readable PNG raws: `{payload.get('raw_integrity_valid_count', 0)}`",
        f"- Hash-valid PNG raws: `{payload.get('raw_hash_valid_count', 0)}`",
        f"- Generation-ready raws: `{payload.get('generation_ready_raw_count', 0)}`",
        "",
    ]
    artifacts = payload.get("artifacts", [])
    if not artifacts:
        lines.append("No manual captures are declared.")
    for artifact in artifacts:
        lines.extend(
            [
                f"## `{artifact['artifact_id']}`",
                "",
                f"- Objective: {artifact['objective']}",
                f"- Publication output: `{artifact['publication_repository_path']}`",
                f"- Raw acquisitions: `{artifact['raw_acquisition_count']}`",
                f"- Specification status: `{artifact.get('specification_status', artifact['capture_status'])}`",
                f"- Raw presence: `{artifact.get('raw_presence_status', 'not_recorded')}`",
                f"- Generation status: `{artifact.get('generation_status', 'not_recorded')}`",
                f"- Composition: `{artifact['composition'].get('type', artifact['composition'].get('layout'))}` on a `{artifact['composition']['columns']}`-column deterministic grid",
                f"- Composition specification SHA-256: `{artifact['composition_spec_sha256']}`",
                "- Composition contract: preserve raws; deterministic crop/normalization; declared panel labels/headings/target labels may be added from request metadata; no semantic alteration.",
                "",
            ]
        )
        for item in artifact["captures"]:
            layout = item["layout"]
            panel = item["panel"]
            lines.extend(
                [
                    f"### Raw `{item['acquisition_id']}`",
                    "",
                    f"- Specification: `{'ready to acquire' if item.get('specification_ready', item['status'] == 'ready') else 'blocked by author input'}`",
                    f"- Raw on disk: `{'present' if item.get('raw_present', item.get('observed_raw') is not None) else 'absent'}`",
                    f"- Raw hash/integrity: `{'valid' if item.get('raw_hash_valid', item.get('observed_raw') is not None) else 'not validated'}`",
                    f"- Generation readiness: `{'ready' if item.get('generation_ready', False) else 'blocked'}`",
                    "- Typed targets:",
                ]
            )
            lines.extend(
                f"  - `{target['role']}`: `{target['value']}`" for target in item["targets"]
            )
            lines.extend(
                [
                    f"- OMEdit view: `{item['view']}`",
                    *(
                        [f"- Dialog context: `{item['dialog_context']}`"]
                        if item.get("dialog_context")
                        else []
                    ),
                    f"- Raw filename: `{item['raw_filename']}`",
                    f"- Directory: `{item['manual_input_directory']}`",
                    f"- Plate layout profile: `{layout['layout_profile']}` at `{layout['plate_width_fraction']:.6g}\\textwidth`",
                    f"- Eventual tile: row `{panel['row']}`, column `{panel['column']}`, span `{panel['column_span']}/{layout['grid_columns']}`, aspect `{panel['aspect_ratio']:.6g}`",
                    f"- Minimum native dimensions: `{layout['minimum_native_pixel_width']} × {layout['minimum_native_pixel_height']} px` for `{layout['minimum_effective_dpi']:.0f} dpi` at the eventual tile size",
                    "- Navigation:",
                ]
            )
            lines.extend(f"  {index}. {step}" for index, step in enumerate(item["navigation"], 1))
            lines.append("- Keep visible:")
            lines.extend(f"  - {value}" for value in item["keep_visible"])
            lines.append("- Guidance: capture this raw alone at native resolution; no upscale; preserve useful context.")
            if item["unresolved_author_inputs"]:
                lines.append(
                    "- Blocking author input: `"
                    + "`, `".join(item["unresolved_author_inputs"])
                    + "`"
                )
            for warning in item.get("warnings", []):
                lines.append(f"- Warning: **{warning}**")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def prepare_capture_sheet(
    context: ProductionContext,
    *,
    artifact_ids: Sequence[str] | None = None,
    baseline_payload: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    payload = capture_sheet_payload(context)
    if artifact_ids is not None:
        selected_ids = _validated_artifact_selection(
            artifact_ids,
            available_ids=[str(item["artifact_id"]) for item in payload["artifacts"]],
            operation="Artifact-scoped prepare",
        )
        assert selected_ids is not None
        selected = set(selected_ids)
        if baseline_payload is None:
            raise FigureRequestError(
                "Artifact-scoped prepare requires a committed capture-sheet baseline"
            )
        baseline = _require_mapping(baseline_payload, label="capture-sheet baseline")
        if baseline.get("campaign_id") != context.campaign_id:
            raise FigureRequestError(
                "Capture-sheet baseline campaign_id does not match request"
            )
        new_artifacts = {
            str(item["artifact_id"]): item for item in payload["artifacts"]
        }
        old_artifacts = {
            str(item["artifact_id"]): item
            for item in baseline.get("artifacts", [])
            if isinstance(item, Mapping) and "artifact_id" in item
        }
        merged_artifacts = [
            new_artifacts[artifact_id]
            if artifact_id in selected
            else old_artifacts[artifact_id]
            for artifact_id in [str(item["artifact_id"]) for item in payload["artifacts"]]
            if artifact_id in selected or artifact_id in old_artifacts
        ]
        new_captures = [
            item for item in payload["captures"] if item["artifact_id"] in selected
        ]
        old_captures = [
            item
            for item in baseline.get("captures", [])
            if isinstance(item, Mapping) and item.get("artifact_id") not in selected
        ]
        request_order = {
            str(item["id"]): index
            for index, item in enumerate(context.request["artifacts"])
        }
        merged_captures = sorted(
            [*old_captures, *new_captures],
            key=lambda item: (
                request_order.get(str(item["artifact_id"]), len(request_order)),
                next(
                    (
                        index
                        for index, acquisition in enumerate(
                            new_artifacts.get(str(item["artifact_id"]), {}).get(
                                "captures", []
                            )
                        )
                        if acquisition["acquisition_id"] == item["acquisition_id"]
                    ),
                    0,
                ),
            ),
        )
        payload = {
            **dict(baseline),
            "legacy_field_semantics": {
                "status": "deprecated_specification_readiness_only",
                "ready_raw_count": "deprecated_specification_readiness_count_only",
                "blocked_raw_count": "deprecated_specification_blocked_count_only",
            },
            "artifacts": merged_artifacts,
            "captures": merged_captures,
            "publication_artifact_count": len(merged_artifacts),
            "raw_acquisition_count": len(merged_captures),
            "ready_raw_count": sum(item["status"] == "ready" for item in merged_captures),
            "blocked_raw_count": sum(item["status"] != "ready" for item in merged_captures),
            "specification_ready_raw_count": sum(
                bool(item.get("specification_ready", item.get("status") == "ready"))
                for item in merged_captures
            ),
            "specification_blocked_raw_count": sum(
                not bool(item.get("specification_ready", item.get("status") == "ready"))
                for item in merged_captures
            ),
            "raw_present_count": sum(
                bool(item.get("raw_present", item.get("observed_raw") is not None))
                for item in merged_captures
            ),
            "raw_hash_computed_count": sum(
                bool(
                    item.get(
                        "raw_hash_computed",
                        isinstance((item.get("observed_raw") or {}).get("sha256"), str),
                    )
                )
                for item in merged_captures
            ),
            "raw_integrity_valid_count": sum(
                bool(
                    item.get(
                        "raw_integrity_valid",
                        item.get("raw_hash_valid", item.get("observed_raw") is not None),
                    )
                )
                for item in merged_captures
            ),
            "raw_hash_valid_count": sum(
                bool(item.get("raw_hash_valid", item.get("observed_raw") is not None))
                for item in merged_captures
            ),
            "generation_ready_raw_count": sum(
                bool(
                    item.get(
                        "generation_ready",
                        item.get("status") == "ready"
                        and item.get("observed_raw") is not None
                        and not item.get("warnings", []),
                    )
                )
                for item in merged_captures
            ),
        }
    _write_json(context.capture_sheet_json_path, payload)
    context.capture_sheet_markdown_path.parent.mkdir(parents=True, exist_ok=True)
    context.capture_sheet_markdown_path.write_text(
        capture_sheet_markdown(payload), encoding="utf-8"
    )
    return payload


def normalize_plot_data(
    time: Sequence[float] | np.ndarray,
    series: Mapping[str, Sequence[float] | np.ndarray],
) -> NormalizedPlotData:
    time_values = np.asarray(time, dtype=float).reshape(-1).copy()
    if time_values.size < 2 or not np.all(np.isfinite(time_values)):
        raise FigureRequestError("plot time must contain at least two finite values")
    normalized: dict[str, np.ndarray] = {}
    for name, values in series.items():
        array = np.asarray(values, dtype=float).reshape(-1).copy()
        if array.size != time_values.size or not np.all(np.isfinite(array)):
            raise FigureRequestError(f"plot series {name!r} must match time and be finite")
        normalized[str(name)] = array
    if not normalized:
        raise FigureRequestError("plot data must contain at least one series")
    for index in range(1, time_values.size):
        if time_values[index] <= time_values[index - 1]:
            time_values[index] = np.nextafter(time_values[index - 1], math.inf)
    if not np.all(np.diff(time_values) > 0):
        raise FigureRequestError("plot time normalization did not produce a strict grid")
    return NormalizedPlotData(time=time_values, series=normalized)


def write_normalized_csv(
    data: NormalizedPlotData,
    artifact: Mapping[str, Any],
    path: Path,
) -> None:
    ordered_ids = [item["id"] for item in artifact["series"]]
    missing = [item for item in ordered_ids if item not in data.series]
    if missing:
        raise FigureRequestError(f"normalized data missing series: {', '.join(missing)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["time", *ordered_ids])
        for index, value in enumerate(data.time):
            writer.writerow(
                [format(float(value), ".17g")]
                + [format(float(data.series[item][index]), ".17g") for item in ordered_ids]
            )


def read_normalized_csv(path: Path, artifact: Mapping[str, Any]) -> NormalizedPlotData:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = ["time", *[item["id"] for item in artifact["series"]]]
        if reader.fieldnames != required:
            raise FigureRequestError(
                f"normalized CSV columns for {artifact['id']} must be exactly {required!r}"
            )
        rows = list(reader)
    return normalize_plot_data(
        [float(row["time"]) for row in rows],
        {
            item["id"]: [float(row[item["id"]]) for row in rows]
            for item in artifact["series"]
        },
    )


def render_scientific_plot(
    data: NormalizedPlotData,
    artifact: Mapping[str, Any],
    *,
    pdf_path: Path,
    png_path: Path,
) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt
    except Exception as exc:  # pragma: no cover - available in om_env
        raise FigureRequestError("matplotlib is required for plot generation") from exc
    profile = LAYOUT_PROFILES[str(artifact["layout_profile"])]
    panel_count = max(item["panel"] for item in artifact["series"])
    base_size = profile.get("figure_size_inches", [6.0, 4.0])
    multi_panel_grid = artifact["plot"]["layout"] == "multi_panel" and panel_count > 1
    grid_columns = 2 if multi_panel_grid else 1
    grid_rows = math.ceil(panel_count / grid_columns)
    figure_size = (
        [float(base_size[0]), max(3.2, 2.35 * grid_rows)]
        if multi_panel_grid
        else [float(base_size[0]), float(base_size[1]) * panel_count]
    )
    colors = ["#285f9e", "#b1402c", "#3a7d44", "#7b4d9e", "#8a6d1d", "#333333"]
    with plt.rc_context(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.labelsize": 9,
            "legend.fontsize": 8,
            "figure.dpi": 100,
            "savefig.dpi": 300,
            "pdf.compression": 9,
        }
    ):
        figure, axes_value = plt.subplots(
            grid_rows,
            grid_columns,
            figsize=figure_size,
            sharex=True,
            constrained_layout=True,
            squeeze=False,
        )
        all_axes = list(np.ravel(axes_value))
        axes = all_axes[:panel_count]
        for unused_axis in all_axes[panel_count:]:
            unused_axis.remove()
        for panel_index, left_axis in enumerate(axes, 1):
            panel_series = [item for item in artifact["series"] if item["panel"] == panel_index]
            right_items = [item for item in panel_series if item["axis"] == "right"]
            right_axis = left_axis.twinx() if right_items else None
            handles = []
            labels = []
            for index, item in enumerate(panel_series):
                axis = right_axis if item["axis"] == "right" else left_axis
                line = axis.plot(
                    data.time,
                    data.series[item["id"]],
                    color=colors[index % len(colors)],
                    linestyle="--" if item["axis"] == "right" else "-",
                    linewidth=1.6,
                    label=item["label"],
                )[0]
                axis.set_yscale(item["scale"])
                if item.get("limits") is not None:
                    axis.set_ylim(*item["limits"])
                handles.append(line)
                labels.append(item["label"])
            left_items = [item for item in panel_series if item["axis"] == "left"]
            if left_items:
                left_axis.set_ylabel(
                    f"{left_items[0]['label']} ({left_items[0]['display_unit']})"
                    if len(left_items) == 1
                    else f"Series ({left_items[0]['display_unit']})"
                )
            if right_axis is not None:
                right_axis.set_ylabel(
                    f"{right_items[0]['label']} ({right_items[0]['display_unit']})"
                    if len(right_items) == 1
                    else f"Series ({right_items[0]['display_unit']})"
                )
            left_axis.grid(True, alpha=0.28)
            left_axis.legend(handles, labels, loc="best", frameon=False)
        for axis in axes:
            axis.set_xscale(artifact["plot"]["time_scale"])
        time_label = f"{artifact['plot']['time_label']} ({artifact['plot']['time_unit']})"
        if multi_panel_grid:
            for column in range(grid_columns):
                bottom_index = max(
                    range(column, panel_count, grid_columns), default=column
                )
                axes[bottom_index].tick_params(labelbottom=True)
            figure.supxlabel(time_label)
        else:
            axes[-1].set_xlabel(time_label)
        if artifact["plot"].get("title"):
            figure.suptitle(str(artifact["plot"]["title"]))
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        png_path.parent.mkdir(parents=True, exist_ok=True)
        metadata = {
            "Title": str(artifact["objective"]),
            "Creator": "PyxCybSim CybSim book figure operations",
            "CreationDate": _FIXED_PLOT_DATE,
            "ModDate": _FIXED_PLOT_DATE,
        }
        figure.savefig(pdf_path, format="pdf", metadata=metadata)
        figure.savefig(
            png_path,
            format="png",
            dpi=300,
            metadata={"Software": "PyxCybSim CybSim book figure operations"},
        )
        plt.close(figure)


def _runtime_record(overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
    result = {
        "python_version": platform.python_version(),
        "openmodelica_version": None,
        "omedit_version": None,
    }
    if overrides:
        result.update(dict(overrides))
    return result


def _validate_sha256(value: Any, *, label: str) -> str:
    sha256 = _require_nonempty_string(value, label=label)
    if not _SHA256_RE.fullmatch(sha256):
        raise FigureRequestError(f"{label} must be a lowercase SHA-256 value")
    return sha256


def _validate_review_binding(value: Any, *, label: str) -> dict[str, Any]:
    binding = _require_mapping(value, label=label)
    _reject_unknown(
        binding,
        {
            "publication_sha256",
            "review_sha256",
            "raws",
            "artifact_request_fingerprint",
            "artifact_dependency_fingerprint",
            "source_provenance_fingerprint",
        },
        label=label,
    )
    required = {
        "publication_sha256",
        "raws",
        "artifact_request_fingerprint",
        "artifact_dependency_fingerprint",
        "source_provenance_fingerprint",
    }
    missing = sorted(required - set(binding))
    if missing:
        raise FigureRequestError(f"{label} is missing required fields: {', '.join(missing)}")
    raws = binding.get("raws")
    if not isinstance(raws, list):
        raise FigureRequestError(f"{label}.raws must be a list")
    normalized_raws = []
    seen: set[str] = set()
    for index, raw in enumerate(raws):
        raw_label = f"{label}.raws[{index}]"
        item = _require_mapping(raw, label=raw_label)
        _reject_unknown(item, {"acquisition_id", "sha256"}, label=raw_label)
        acquisition_id = _validate_acquisition_id(
            item.get("acquisition_id"), label=f"{raw_label}.acquisition_id"
        )
        if acquisition_id in seen:
            raise FigureRequestError(f"{label}.raws contains duplicate acquisition_id {acquisition_id!r}")
        normalized_raws.append(
            {
                "acquisition_id": acquisition_id,
                "sha256": _validate_sha256(item.get("sha256"), label=f"{raw_label}.sha256"),
            }
        )
        seen.add(acquisition_id)
    normalized_raws.sort(key=lambda item: item["acquisition_id"])
    normalized: dict[str, Any] = {
        "publication_sha256": _validate_sha256(
            binding.get("publication_sha256"), label=f"{label}.publication_sha256"
        ),
        "raws": normalized_raws,
        "artifact_request_fingerprint": _validate_sha256(
            binding.get("artifact_request_fingerprint"),
            label=f"{label}.artifact_request_fingerprint",
        ),
        "artifact_dependency_fingerprint": _validate_sha256(
            binding.get("artifact_dependency_fingerprint"),
            label=f"{label}.artifact_dependency_fingerprint",
        ),
        "source_provenance_fingerprint": _validate_sha256(
            binding.get("source_provenance_fingerprint"),
            label=f"{label}.source_provenance_fingerprint",
        ),
    }
    if "review_sha256" in binding:
        normalized["review_sha256"] = _validate_sha256(
            binding["review_sha256"], label=f"{label}.review_sha256"
        )
    return normalized


def _review_decisions(context: ProductionContext) -> dict[str, dict[str, Any]]:
    decisions = {
        item["id"]: {
            "state": "author_review_required",
            "binding": None,
            "binding_status": "missing",
            "note": None,
        }
        for item in context.request["artifacts"]
    }
    path = context.review_evidence_path
    if not path.is_file():
        return decisions
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise FigureRequestError(f"Review evidence is invalid JSON: {path}: {exc}") from exc
    review = _require_mapping(payload, label="review evidence")
    _reject_unknown(review, {"schema_version", "campaign_id", "decisions"}, label="review evidence")
    if review.get("schema_version") != REVIEW_SCHEMA_VERSION:
        raise FigureRequestError(f"Review evidence schema must be {REVIEW_SCHEMA_VERSION!r}")
    if review.get("campaign_id") != context.campaign_id:
        raise FigureRequestError("Review evidence campaign_id does not match request")
    raw_decisions = review.get("decisions")
    if not isinstance(raw_decisions, list):
        raise FigureRequestError("Review evidence decisions must be a list")
    seen: set[str] = set()
    for index, value in enumerate(raw_decisions):
        item = _require_mapping(value, label=f"review decisions[{index}]")
        _reject_unknown(
            item, {"artifact_id", "state", "note", "binding"}, label=f"review decisions[{index}]"
        )
        artifact_id = _require_nonempty_string(
            item.get("artifact_id"), label=f"review decisions[{index}].artifact_id"
        )
        state = item.get("state")
        if artifact_id not in decisions or state not in {"approved", "rejected"}:
            raise FigureRequestError(f"Invalid review decision for {artifact_id!r}: {state!r}")
        if artifact_id in seen:
            raise FigureRequestError(f"Duplicate review decision for {artifact_id!r}")
        binding = None
        binding_status = "missing"
        if "binding" in item:
            binding = _validate_review_binding(
                item["binding"], label=f"review decisions[{index}].binding"
            )
            binding_status = "unverified"
        elif state == "approved":
            binding_status = "legacy_unbound"
        note = item.get("note")
        if note is not None:
            note = _require_nonempty_string(note, label=f"review decisions[{index}].note")
        decisions[artifact_id] = {
            "state": str(state),
            "binding": binding,
            "binding_status": binding_status,
            "note": note,
        }
        seen.add(artifact_id)
    return decisions


def _review_states(context: ProductionContext) -> dict[str, str]:
    """Return conservative effective states for legacy build consumers."""

    return {
        artifact_id: (
            "rejected"
            if decision["state"] == "rejected"
            else "author_review_required"
        )
        for artifact_id, decision in _review_decisions(context).items()
    }


def _dependency_record(
    context: ProductionContext,
    *,
    artifacts: Sequence[Mapping[str, Any]] | None = None,
    tolerate_identity_errors: bool = False,
) -> dict[str, Any]:
    sources = []
    model_sources = []
    capture_sources = []
    book_native_sources = []
    dependency_errors = []
    raw = []
    normalized_data = []
    selected_artifacts = (
        context.request["artifacts"] if artifacts is None else list(artifacts)
    )
    for artifact in selected_artifacts:
        paths = derive_artifact_paths(context, artifact)
        if artifact["kind"] == "scientific_plot":
            for relative in artifact["source"]["source_paths"]:
                path = _owned_path(context.cybsim_root, relative, label="CybSim source")
                sources.append(
                    {
                        "artifact_id": artifact["id"],
                        "path": relative,
                        "sha256": sha256_file(path) if path.is_file() else None,
                    }
                )
            execution = artifact.get("execution", {})
            runtime_source = execution.get("runtime_source", {})
            uses_validated_data = (
                execution.get("timing") == "deferred"
                and runtime_source.get("kind") == "validated_normalized_data"
            )
            if not uses_validated_data:
                try:
                    declaration = _resolve_modelica_declaration(
                        context, str(artifact["source"]["model_class"])
                    )
                    if declaration["relative_path"] not in artifact["source"]["source_paths"]:
                        raise FigureRequestError(
                            f"Scientific model {artifact['source']['model_class']} resolves to "
                            f"{declaration['relative_path']}, which is not declared in source_paths"
                        )
                    model_sources.append(
                        {
                            "artifact_id": artifact["id"],
                            "model_class": artifact["source"]["model_class"],
                            "path": declaration["relative_path"],
                            "sha256": declaration["source_sha256"],
                            "restriction": declaration["restriction"],
                            "declaration_line": declaration["declaration_line"],
                        }
                    )
                except (FigureRequestError, OSError, UnicodeError) as exc:
                    if not tolerate_identity_errors:
                        raise
                    dependency_errors.append(
                        {
                            "artifact_id": artifact["id"],
                            "scope": "scientific_model_source",
                            "error": str(exc),
                        }
                    )
            data_path = _owned_path(
                context.book_root, paths["normalized_data"], label="normalized data"
            )
            normalized_data.append(
                {
                    "artifact_id": artifact["id"],
                    "path": paths["normalized_data"],
                    "sha256": sha256_file(data_path) if data_path.is_file() else None,
                }
            )
        elif artifact["kind"] == "omedit_capture":
            if (
                "acquisitions" in artifact["capture"]
                and artifact["capture"]["composition"].get(
                    "verify_modelica_identities", False
                )
            ):
                try:
                    capture_sources.extend(
                        {
                            "artifact_id": artifact["id"],
                            **record,
                        }
                        for record in _capture_modelica_identities(context, artifact)
                    )
                except (FigureRequestError, OSError, UnicodeError) as exc:
                    if not tolerate_identity_errors:
                        raise
                    dependency_errors.append(
                        {
                            "artifact_id": artifact["id"],
                            "scope": "cybsim_capture_sources",
                            "error": str(exc),
                        }
                    )
            raw_paths = (
                [("main", paths["raw"])]
                if "raw" in paths
                else list(paths["raws"].items())
            )
            for acquisition_id, relative in raw_paths:
                raw_path = _owned_path(context.book_root, relative, label="manual raw")
                raw.append(
                    {
                        "artifact_id": artifact["id"],
                        "acquisition_id": acquisition_id,
                        "path": relative,
                        "sha256": sha256_file(raw_path) if raw_path.is_file() else None,
                    }
                )
        else:
            source_path = _book_native_source_path(context, artifact)
            declared = artifact["production"]["source"]
            book_native_sources.append(
                {
                    "artifact_id": artifact["id"],
                    "repository": declared["repository"],
                    "path": declared["path"],
                    "sha256": sha256_file(source_path) if source_path.is_file() else None,
                }
            )
    generator_paths = [Path(__file__).resolve(), Path(__file__).with_name("cybsim_book_figures.py")]
    request_relative = str(context.request_path.relative_to(context.book_root)).replace("\\", "/")
    if artifacts is None:
        request_record: dict[str, Any] = {
            "path": request_relative,
            "sha256": sha256_file(context.request_path),
            "artifact_fingerprints": [
                {
                    "artifact_id": artifact["id"],
                    "sha256": fingerprint(_artifact_request_authority(context, artifact)),
                }
                for artifact in selected_artifacts
            ],
        }
        generator: Any = [
            {
                "path": str(path.relative_to(context.pyx_root)).replace("\\", "/"),
                "sha256": sha256_file(path),
            }
            for path in generator_paths
            if path.is_file()
        ]
    else:
        request_record = {
            "path": request_relative,
            "artifacts": [
                {
                    "artifact_id": artifact["id"],
                    "sha256": fingerprint(_artifact_request_authority(context, artifact)),
                }
                for artifact in selected_artifacts
            ],
        }
        renderer_contracts = {
            _artifact_renderer_contract(artifact) for artifact in selected_artifacts
        }
        if len(renderer_contracts) != 1:
            raise FigureRequestError(
                "Artifact-local dependency evidence requires one renderer contract"
            )
        generator = {"renderer_contract": renderer_contracts.pop()}
    result = {
        "request": request_record,
        "generator": generator,
        "cybsim_sources": sorted(
            sources, key=lambda item: (item["artifact_id"], item["path"])
        ),
        "cybsim_model_sources": sorted(
            model_sources, key=lambda item: (item["artifact_id"], item["model_class"])
        ),
        "cybsim_capture_sources": sorted(
            capture_sources,
            key=lambda item: (item["artifact_id"], item["acquisition_id"]),
        ),
        "manual_raw": sorted(
            raw, key=lambda item: (item["artifact_id"], item["acquisition_id"])
        ),
        "normalized_data": sorted(
            normalized_data, key=lambda item: (item["artifact_id"], item["path"])
        ),
    }
    if book_native_sources:
        result["book_native_sources"] = sorted(
            book_native_sources,
            key=lambda item: (
                item["artifact_id"],
                item["repository"],
                item["path"],
            ),
        )
    if dependency_errors:
        result["errors"] = dependency_errors
    return result


def _artifact_renderer_contract(artifact: Mapping[str, Any]) -> str:
    if artifact["kind"] == "scientific_plot":
        return SCIENTIFIC_RENDERER_CONTRACT_VERSION
    if artifact["kind"] == "book_native":
        return BOOK_NATIVE_RENDERER_CONTRACT_VERSION
    return PRODUCTION_RENDERER_CONTRACT_VERSION


def _artifact_request_authority(
    context: ProductionContext, artifact: Mapping[str, Any]
) -> dict[str, Any]:
    """Return only request data that can materially affect one artifact."""

    authority = {
        "schema_version": context.request["schema_version"],
        "campaign_id": context.request["campaign_id"],
        "book_layout": {
            "id": context.request["book_layout"],
            "settings": BOOK_LAYOUTS[context.request["book_layout"]],
        },
        "layout_profile": {
            "id": artifact["layout_profile"],
            "settings": LAYOUT_PROFILES[artifact["layout_profile"]],
        },
        "artifact": artifact,
    }
    if "phase_order" in context.request:
        authority["phase_order"] = context.request["phase_order"]
    return authority


def _artifact_dependency_evidence(
    context: ProductionContext,
    artifact: Mapping[str, Any],
    *,
    tolerate_identity_errors: bool = False,
) -> tuple[dict[str, Any], str]:
    record = _dependency_record(
        context,
        artifacts=[artifact],
        tolerate_identity_errors=tolerate_identity_errors,
    )
    return record, fingerprint(record)


def _source_provenance_fingerprint(
    dependency_record: Mapping[str, Any], artifact: Mapping[str, Any]
) -> str:
    evidence = {
        "cybsim_sources": dependency_record.get("cybsim_sources", []),
        "cybsim_model_sources": dependency_record.get("cybsim_model_sources", []),
        "cybsim_capture_sources": dependency_record.get("cybsim_capture_sources", []),
        "normalized_data": dependency_record.get("normalized_data", []),
        "runtime_source": artifact.get("execution", {}).get("runtime_source"),
    }
    if "book_native_sources" in dependency_record:
        evidence["book_native_sources"] = dependency_record["book_native_sources"]
    return fingerprint(evidence)


def _approval_binding_evidence(
    context: ProductionContext,
    artifact: Mapping[str, Any],
    artifact_record: Mapping[str, Any],
    dependency_record: Mapping[str, Any],
    dependency_fingerprint: str,
) -> dict[str, Any] | None:
    outputs = {
        str(output.get("role")): output
        for output in artifact_record.get("outputs", [])
        if isinstance(output, Mapping)
    }
    publication = outputs.get("publication")
    if not publication or not isinstance(publication.get("sha256"), str):
        return None
    binding: dict[str, Any] = {
        "publication_sha256": publication["sha256"],
        "raws": sorted(
            [
                {
                    "acquisition_id": str(item["acquisition_id"]),
                    "sha256": str(item["sha256"]),
                }
                for item in dependency_record.get("manual_raw", [])
                if item.get("artifact_id") == artifact["id"]
                and isinstance(item.get("sha256"), str)
            ],
            key=lambda item: item["acquisition_id"],
        ),
        "artifact_request_fingerprint": fingerprint(
            _artifact_request_authority(context, artifact)
        ),
        "artifact_dependency_fingerprint": dependency_fingerprint,
        "source_provenance_fingerprint": _source_provenance_fingerprint(
            dependency_record, artifact
        ),
    }
    review = outputs.get("review")
    if review and isinstance(review.get("sha256"), str):
        binding["review_sha256"] = review["sha256"]
    return binding


def _review_binding_status(
    decision: Mapping[str, Any], expected: Mapping[str, Any] | None
) -> str:
    if decision.get("state") != "approved":
        return "not_approved"
    binding = decision.get("binding")
    if not isinstance(binding, Mapping):
        return str(decision.get("binding_status", "missing"))
    if expected is None:
        return "mismatch"
    return "matching" if dict(binding) == dict(expected) else "mismatch"


def _output_record(path: Path, *, root: Path, role: str, inclusion_width: float | None) -> dict[str, Any]:
    relative = str(path.relative_to(root)).replace("\\", "/")
    record: dict[str, Any] = {
        "role": role,
        "path": relative,
        "format": path.suffix.lower().lstrip("."),
        "exists": path.is_file(),
        "sha256": sha256_file(path) if path.is_file() else None,
        "bytes": path.stat().st_size if path.is_file() else None,
    }
    if path.is_file() and path.suffix.lower() == ".png":
        width, height = _png_dimensions(path)
        record["raster"] = {
            "pixel_width": width,
            "pixel_height": height,
            "inclusion_width_inches": inclusion_width,
            "effective_dpi": width / inclusion_width if inclusion_width else None,
        }
    return record


def _aggregate_states(artifacts: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    fresh = {str(item["freshness"]) for item in artifacts}
    valid = {str(item["validation"]) for item in artifacts}
    reviews = {str(item["review"]) for item in artifacts}
    freshness = "missing" if "missing" in fresh else "stale" if "stale" in fresh else "current"
    validation = "invalid" if "invalid" in valid else "not_run" if "not_run" in valid else "pass"
    review = "rejected" if "rejected" in reviews else "author_review_required" if "author_review_required" in reviews else "approved"
    return {"freshness": freshness, "validation": validation, "review": review}


def _artifact_dependency_items(
    dependency_record: Mapping[str, Any],
    key: str,
    artifact_id: str,
) -> list[dict[str, Any]]:
    values = dependency_record.get(key, [])
    if not isinstance(values, list):
        return []
    return sorted(
        [
            dict(item)
            for item in values
            if isinstance(item, Mapping) and item.get("artifact_id") == artifact_id
        ],
        key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")),
    )


def _execution_output_bindings(
    outputs: Sequence[Mapping[str, Any]],
    *,
    sha256_key: str = "sha256",
) -> list[dict[str, str]]:
    bindings = []
    for output in outputs:
        role = output.get("role")
        path = output.get("path")
        sha256 = output.get(sha256_key)
        if isinstance(role, str) and isinstance(path, str) and isinstance(sha256, str):
            bindings.append({"role": role, "path": path, "sha256": sha256})
    return sorted(bindings, key=lambda item: (item["role"], item["path"]))


def _execution_source_identity(
    artifact: Mapping[str, Any], dependency_record: Mapping[str, Any]
) -> dict[str, Any]:
    artifact_id = str(artifact["id"])
    return {
        "model_class": artifact["source"]["model_class"],
        "cybsim_sources": _artifact_dependency_items(
            dependency_record, "cybsim_sources", artifact_id
        ),
        "cybsim_model_sources": _artifact_dependency_items(
            dependency_record, "cybsim_model_sources", artifact_id
        ),
    }


def _execution_dataset_provenance(
    artifact: Mapping[str, Any], dependency_record: Mapping[str, Any]
) -> dict[str, Any]:
    return {
        "runtime_source": artifact["execution"]["runtime_source"],
        "result_resolution": artifact["execution"]["result_resolution"],
        "normalized_data": _artifact_dependency_items(
            dependency_record, "normalized_data", str(artifact["id"])
        ),
    }


def _execution_evidence_record(
    context: ProductionContext,
    artifact: Mapping[str, Any],
    artifact_record: Mapping[str, Any],
    dependency_record: Mapping[str, Any],
    dependency_fingerprint: str,
    *,
    execution_phase: str,
    runtime: Mapping[str, Any],
    recorded_at: str,
) -> dict[str, Any]:
    return {
        "schema_version": EXECUTION_EVIDENCE_SCHEMA_VERSION,
        "artifact_id": artifact["id"],
        "authorized_phase": execution_phase,
        "execution_status": "complete",
        "request_fingerprint": fingerprint(
            _artifact_request_authority(context, artifact)
        ),
        "dependency_fingerprint": dependency_fingerprint,
        "runtime": {
            "runtime_source": artifact["execution"]["runtime_source"],
            "simulation_authority": artifact["execution"]["simulation_authority"],
            "observed": dict(runtime),
        },
        "source_identity": _execution_source_identity(artifact, dependency_record),
        "outputs": _execution_output_bindings(artifact_record.get("outputs", [])),
        "dataset_provenance": _execution_dataset_provenance(
            artifact, dependency_record
        ),
        "scientific_validation": {
            "status": artifact_record["validation"],
            "results": list(artifact_record.get("validation_results", [])),
            "declared_contract_fingerprint": fingerprint(
                artifact["execution"]["scientific_validation"]
            ),
        },
        "recorded_at": recorded_at,
        "review_state": "author_review_required",
    }


def build_production_campaign(
    context: ProductionContext,
    *,
    plot_data: Mapping[str, NormalizedPlotData] | None = None,
    runtime_provenance: Mapping[str, Any] | None = None,
    artifact_ids: Sequence[str] | None = None,
    execution_phase: str | None = None,
) -> dict[str, Any]:
    """Build outputs and a generated manifest from observed evidence.

    Scientific data are supplied by a runtime adapter in display units.  The
    request never owns transient result paths or validation state.
    """

    plot_data = dict(plot_data or {})
    active_execution_phase = _validate_optional_execution_phase(execution_phase)
    runtime = _runtime_record(runtime_provenance)
    generated_at = dt.datetime.now(dt.UTC).isoformat()
    review_decisions = _review_decisions(context)
    selected_ids = _validated_artifact_selection(
        artifact_ids,
        available_ids=[str(item["id"]) for item in context.request["artifacts"]],
        operation="Artifact-scoped build",
    )
    requested_ids = None if selected_ids is None else set(selected_ids)
    selected_artifacts = [
        artifact
        for artifact in context.request["artifacts"]
        if requested_ids is None or artifact["id"] in requested_ids
    ]
    artifacts = []
    for artifact in selected_artifacts:
        if "roadmap" in artifact:
            authorized_phase = str(artifact["roadmap"]["phase"])
            if active_execution_phase is None:
                raise FigureRequestError(
                    f"Phase-aware artifact {artifact['id']} requires an explicit "
                    "execution phase"
                )
            if active_execution_phase != authorized_phase:
                raise FigureRequestError(
                    f"Phase-aware artifact {artifact['id']} authorizes "
                    f"{authorized_phase!r}, not {active_execution_phase!r}"
                )
        paths = derive_artifact_paths(context, artifact)
        metrics = layout_metrics(context.request, artifact)
        checks: list[dict[str, Any]] = []
        capture_provenance = None
        production_provenance = None
        if artifact["kind"] == "omedit_capture":
            if "acquisitions" in artifact["capture"]:
                identity_records = (
                    _capture_modelica_identities(context, artifact)
                    if artifact["capture"]["composition"].get(
                        "verify_modelica_identities", False
                    )
                    else []
                )
                publication, raw_records, transformations = _compose_manual_plate(
                    context, artifact, paths
                )
                publication_hash = sha256_file(publication)
                publication_width, publication_height = _png_dimensions(publication)
                composition = artifact["capture"]["composition"]
                rectangles = [
                    rectangle
                    for item in transformations
                    for rectangle in [item["tile_rectangle"], *item["annotation_rectangles"]]
                ]
                within_canvas = all(
                    rectangle[0] >= 0
                    and rectangle[1] >= 0
                    and rectangle[0] + rectangle[2] <= publication_width
                    and rectangle[1] + rectangle[3] <= publication_height
                    for rectangle in rectangles
                )
                text_separated = all(
                    rectangle[1] >= item["tile_rectangle"][1] + item["tile_rectangle"][3]
                    for item in transformations
                    for rectangle in item["annotation_rectangles"]
                )
                row_bounds = {
                    item["row"]: item["row_content_bounds"] for item in transformations
                }
                rows_centered = composition["row_alignment"] != "center" or all(
                    abs((bounds[0] + bounds[1]) - publication_width) <= 1
                    for bounds in row_bounds.values()
                )
                qualified_targets = {
                    _capture_target_display(target)
                    for acquisition in artifact["capture"]["acquisitions"]
                    for target in acquisition["targets"]
                }
                annotation_text = {
                    line for item in transformations for line in item["annotation_lines"]
                }
                role_layout_kind = str(
                    composition.get("role_layout", {}).get("kind", "")
                )
                role_hierarchy_pass = True
                if role_layout_kind == "ICON_DIALOG_DOMINANT":
                    acquisition_roles = {
                        str(acquisition["id"]): _capture_publication_role(acquisition)
                        for acquisition in artifact["capture"]["acquisitions"]
                    }
                    icon_tiles = [
                        item
                        for item in transformations
                        if acquisition_roles[item["acquisition_id"]] == "icon"
                    ]
                    dialog_tiles = [
                        item
                        for item in transformations
                        if acquisition_roles[item["acquisition_id"]]
                        == "parameter_dialog"
                    ]
                    role_hierarchy_pass = (
                        bool(icon_tiles)
                        and bool(dialog_tiles)
                        and max(item["tile_rectangle"][2] for item in icon_tiles)
                        < min(item["tile_rectangle"][2] for item in dialog_tiles)
                        and all(
                            item["vertical_alignment"] == "center_in_row"
                            for item in icon_tiles
                        )
                    )
                review_record = None
                if "review" in paths:
                    review_path = _owned_path(
                        context.book_root, paths["review"], label="manual review"
                    )
                    review_record = _output_record(
                        review_path,
                        root=context.book_root,
                        role="review",
                        inclusion_width=metrics["inclusion_width_inches"],
                    )
                checks.extend(
                    [
                        {"check": "all_raws_preserved", "pass": True},
                        {
                            "check": "live_modelica_identities",
                            "pass": not composition["verify_modelica_identities"]
                            or len(identity_records)
                            == sum(
                                1
                                for acquisition in artifact["capture"]["acquisitions"]
                                for target in acquisition["targets"]
                                    if target.get("role")
                                    in {
                                        "class",
                                        "package",
                                        "declaration_class",
                                        "authoritative_source_class",
                                        "carrier_class",
                                        "instance",
                                    }
                                    and (
                                        target.get("role") == "instance"
                                        or str(target.get("path", "")).startswith(
                                            "CybSim."
                                        )
                                    )
                            ),
                        },
                        {"check": "per_tile_native_dimensions", "pass": True},
                        {
                            "check": "no_upscale_composition",
                            "pass": all(not item["upscaled"] for item in transformations),
                        },
                        {
                            "check": "deterministic_composition_spec",
                            "pass": bool(fingerprint(composition)),
                        },
                        {"check": "row_alignment", "pass": rows_centered},
                        {"check": "no_clipping", "pass": within_canvas},
                        {"check": "no_text_collision", "pass": text_separated},
                        {
                            "check": "qualified_target_labels_omitted_when_disabled",
                            "pass": bool(composition["add_target_labels"])
                            or qualified_targets.isdisjoint(annotation_text),
                        },
                        {
                            "check": "grayscale_review",
                            "pass": review_record is None
                            or (
                                review_record["exists"]
                                and review_record["raster"]["pixel_width"]
                                == publication_width
                                and review_record["raster"]["pixel_height"]
                                == publication_height
                            ),
                        },
                    ]
                )
                if role_layout_kind == "ICON_DIALOG_DOMINANT":
                    checks.append(
                        {
                            "check": "icon_dialog_visual_hierarchy",
                            "pass": role_hierarchy_pass,
                        }
                    )
                outputs = [
                    _output_record(
                        publication,
                        root=context.book_root,
                        role="publication",
                        inclusion_width=metrics["inclusion_width_inches"],
                    )
                ]
                if review_record is not None:
                    outputs.append(review_record)
                capture_provenance = {
                    "capture_method": "author_assisted_manual_omedit",
                    "raws": raw_records,
                    "publication_derivative": {
                        "path": paths["publication"],
                        "sha256": publication_hash,
                        "transformation": {
                            "type": "deterministic_grid_composition",
                            "composition": artifact["capture"]["composition"],
                            "composition_spec_sha256": fingerprint(
                                composition
                            ),
                            "panels": transformations,
                            "upscaled": False,
                            "semantic_content_altered": False,
                        },
                    },
                    "review_derivative": (
                        {
                            "path": paths["review"],
                            "sha256": review_record["sha256"],
                            "transformation": "deterministic_grayscale_from_publication",
                        }
                        if review_record is not None
                        else None
                    ),
                    "acquisitions": artifact["capture"]["acquisitions"],
                    "modelica_identity_verification": identity_records,
                }
            else:
                raw_path = _owned_path(context.book_root, paths["raw"], label="manual raw")
                if not raw_path.is_file():
                    raise FigureRequestError(f"Required manual capture is missing: {raw_path}")
                if raw_path.suffix.lower() != ".png":
                    raise FigureRequestError(f"Manual capture must be PNG: {raw_path}")
                width, height = _png_dimensions(raw_path)
                if width < metrics["minimum_native_pixel_width"]:
                    raise FigureRequestError(
                        f"{artifact['id']} is {width}px wide but requires at least "
                        f"{metrics['minimum_native_pixel_width']}px; upscaling is prohibited"
                    )
                raw_before = sha256_file(raw_path)
                publication = _owned_path(
                    context.book_root, paths["publication"], label="manual publication"
                )
                publication.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(raw_path, publication)
                raw_after = sha256_file(raw_path)
                publication_hash = sha256_file(publication)
                checks.extend(
                    [
                        {"check": "raw_preserved", "pass": raw_before == raw_after},
                        {"check": "native_width", "pass": width >= metrics["minimum_native_pixel_width"]},
                        {"check": "no_upscale_exact_copy", "pass": publication_hash == raw_before},
                    ]
                )
                outputs = [
                    _output_record(
                        publication,
                        root=context.book_root,
                        role="publication",
                        inclusion_width=metrics["inclusion_width_inches"],
                    )
                ]
                capture_provenance = {
                    "capture_method": "author_assisted_manual_omedit",
                    "raw": {
                        "path": paths["raw"],
                        "sha256": raw_before,
                        "bytes": raw_path.stat().st_size,
                        "pixel_width": width,
                        "pixel_height": height,
                        "capture_date": None,
                    },
                    "publication_derivative": {
                        "path": paths["publication"],
                        "sha256": publication_hash,
                        "transformation": {"type": "exact_byte_copy", "upscaled": False},
                    },
                    "targets": artifact["capture"]["targets"],
                    "view": artifact["capture"]["view"],
                }
        elif artifact["kind"] == "scientific_plot":
            deferred_execution = artifact.get("execution", {}).get("timing") == "deferred"
            if deferred_execution:
                authorized_phase = str(artifact["execution"]["phase"])
                if active_execution_phase is None:
                    raise FigureRequestError(
                        f"Deferred scientific plot {artifact['id']} requires an explicit "
                        f"execution phase"
                    )
                if active_execution_phase != authorized_phase:
                    raise FigureRequestError(
                        f"Deferred scientific plot {artifact['id']} authorizes "
                        f"{authorized_phase!r}, not {active_execution_phase!r}"
                    )
            if artifact["id"] not in plot_data:
                raise FigureRequestError(
                    f"Normalized runtime data were not supplied for scientific plot {artifact['id']}"
                )
            data = plot_data[artifact["id"]]
            expected = {item["id"] for item in artifact["series"]}
            if set(data.series) != expected:
                raise FigureRequestError(
                    f"Scientific data series for {artifact['id']} must be exactly {sorted(expected)}"
                )
            pdf_path = _owned_path(context.book_root, paths["publication"], label="plot PDF")
            png_path = _owned_path(context.book_root, paths["review"], label="plot review")
            csv_path = _owned_path(
                context.book_root, paths["normalized_data"], label="normalized data"
            )
            write_normalized_csv(data, artifact, csv_path)
            render_scientific_plot(data, artifact, pdf_path=pdf_path, png_path=png_path)
            outputs = [
                _output_record(pdf_path, root=context.book_root, role="publication", inclusion_width=None),
                _output_record(
                    png_path,
                    root=context.book_root,
                    role="review",
                    inclusion_width=metrics["inclusion_width_inches"],
                ),
                _output_record(
                    csv_path, root=context.book_root, role="normalized_data", inclusion_width=None
                ),
            ]
            review_png = outputs[1]["raster"]
            checks.extend(
                [
                    {"check": "strict_time_grid", "pass": bool(np.all(np.diff(data.time) > 0))},
                    {"check": "finite_normalized_data", "pass": bool(np.all(np.isfinite(data.time))) and all(bool(np.all(np.isfinite(v))) for v in data.series.values())},
                    {"check": "vector_publication", "pass": pdf_path.suffix.lower() == ".pdf" and pdf_path.is_file()},
                    {"check": "review_effective_dpi", "pass": review_png["effective_dpi"] >= metrics["minimum_effective_dpi"]},
                ]
            )
        else:
            source_path = _book_native_source_path(context, artifact)
            if not source_path.is_file():
                raise FigureRequestError(
                    f"Required book-native source is missing: {source_path}"
                )
            publication = _owned_path(
                context.book_root,
                paths["publication"],
                label="book-native publication",
            )
            publication.parent.mkdir(parents=True, exist_ok=True)
            source_before = sha256_file(source_path)
            shutil.copyfile(source_path, publication)
            source_after = sha256_file(source_path)
            publication_hash = sha256_file(publication)
            checks.extend(
                [
                    {
                        "check": "versioned_source_preserved",
                        "pass": source_before == source_after,
                    },
                    {
                        "check": "deterministic_exact_copy",
                        "pass": publication_hash == source_before,
                    },
                    {
                        "check": "declared_publication_format",
                        "pass": publication.suffix.lower()
                        == f".{artifact['production']['publication_format']}",
                    },
                ]
            )
            outputs = [
                _output_record(
                    publication,
                    root=context.book_root,
                    role="publication",
                    inclusion_width=metrics["inclusion_width_inches"],
                )
            ]
            production_provenance = {
                "method": "deterministic_exact_copy_from_versioned_source",
                "source": {
                    **artifact["production"]["source"],
                    "sha256": source_before,
                    "bytes": source_path.stat().st_size,
                },
                "publication": {
                    "path": paths["publication"],
                    "sha256": publication_hash,
                    "format": artifact["production"]["publication_format"],
                },
                "declared_checks": artifact["production"]["checks"],
                "manual_raw_required": False,
                "scientific_execution_required": False,
            }
        if capture_provenance is not None and "editorial_handoff" in artifact:
            capture_provenance["editorial_handoff"] = artifact["editorial_handoff"]
        validation = "pass" if checks and all(bool(item["pass"]) for item in checks) else "invalid"
        artifact_dependency, artifact_dependency_fingerprint = (
            _artifact_dependency_evidence(context, artifact)
        )
        artifact_record = {
                "artifact_id": artifact["id"],
                "kind": artifact["kind"],
                "objective": artifact["objective"],
                "target": artifact["target"],
                "layout": metrics,
                "paths": paths,
                "freshness": "current",
                "validation": validation,
                "review": "author_review_required",
                "outputs": outputs,
                "validation_results": checks,
                "capture_provenance": capture_provenance,
                "dependency_record": artifact_dependency,
                "dependency_fingerprint": artifact_dependency_fingerprint,
            }
        if production_provenance is not None:
            artifact_record["production_provenance"] = production_provenance
        if "roadmap" in artifact:
            artifact_record["roadmap"] = artifact["roadmap"]
            artifact_record["production_phase"] = active_execution_phase
        if (
            artifact["kind"] == "scientific_plot"
            and artifact.get("execution", {}).get("timing") == "deferred"
        ):
            assert active_execution_phase is not None
            artifact_record["execution_evidence"] = _execution_evidence_record(
                context,
                artifact,
                artifact_record,
                artifact_dependency,
                artifact_dependency_fingerprint,
                execution_phase=active_execution_phase,
                runtime=runtime,
                recorded_at=generated_at,
            )
        decision = review_decisions[artifact["id"]]
        expected_binding = _approval_binding_evidence(
            context,
            artifact,
            artifact_record,
            artifact_dependency,
            artifact_dependency_fingerprint,
        )
        binding_status = _review_binding_status(decision, expected_binding)
        artifact_record["review_binding_status"] = binding_status
        artifact_record["review"] = (
            "rejected"
            if decision["state"] == "rejected"
            else "approved"
            if binding_status == "matching"
            else "author_review_required"
        )
        artifacts.append(artifact_record)
    existing = None
    current_dependency = _dependency_record(
        context, tolerate_identity_errors=requested_ids is not None
    )
    current_dependency_fingerprint = fingerprint(current_dependency)
    if requested_ids is not None:
        existing = _load_manifest(context)
        if existing is not None:
            previous, manifest_diagnostics = _manifest_artifact_index(
                context, existing
            )
            if manifest_diagnostics:
                raise FigureRequestError(
                    "Scoped build cannot preserve inconsistent manifest evidence: "
                    + ", ".join(
                        str(item["code"]) for item in manifest_diagnostics
                    )
                )
            rebuilt = {str(item["artifact_id"]): item for item in artifacts}
            legacy_dependency_changed = (
                current_dependency_fingerprint
                != existing.get("dependency_fingerprint")
            )
            merged_artifacts = []
            for request_artifact in context.request["artifacts"]:
                artifact_id = str(request_artifact["id"])
                if artifact_id in rebuilt:
                    merged_artifacts.append(rebuilt[artifact_id])
                    continue
                if artifact_id not in previous:
                    continue
                preserved = dict(previous[artifact_id])
                recorded_artifact_fingerprint = preserved.get(
                    "dependency_fingerprint"
                )
                current_artifact_dependency, current_artifact_fingerprint = (
                    _artifact_dependency_evidence(
                        context,
                        request_artifact,
                        tolerate_identity_errors=True,
                    )
                )
                if isinstance(recorded_artifact_fingerprint, str):
                    dependency_changed = (
                        recorded_artifact_fingerprint
                        != current_artifact_fingerprint
                    )
                else:
                    dependency_changed = legacy_dependency_changed
                if dependency_changed:
                    preserved["freshness"] = "stale"
                decision = review_decisions[artifact_id]
                expected_binding = _approval_binding_evidence(
                    context,
                    request_artifact,
                    preserved,
                    current_artifact_dependency,
                    current_artifact_fingerprint,
                )
                binding_status = _review_binding_status(decision, expected_binding)
                preserved["review"] = (
                    "rejected"
                    if decision["state"] == "rejected"
                    else "approved"
                    if not dependency_changed and binding_status == "matching"
                    else "author_review_required"
                )
                preserved["review_binding_status"] = binding_status
                merged_artifacts.append(preserved)
            artifacts = merged_artifacts
    dependency = current_dependency
    dependency_fingerprint = current_dependency_fingerprint
    if existing is not None:
        request_artifacts = {
            str(item["id"]): item for item in context.request["artifacts"]
        }
        all_recorded_dependencies_current = all(
            isinstance(item.get("dependency_fingerprint"), str)
            and item["dependency_fingerprint"]
            == _artifact_dependency_evidence(
                context,
                request_artifacts[str(item["artifact_id"])],
                tolerate_identity_errors=requested_ids is not None,
            )[1]
            for item in artifacts
            if str(item.get("artifact_id")) in request_artifacts
        )
        recorded_dependency = existing.get("dependency_record")
        recorded_fingerprint = existing.get("dependency_fingerprint")
        if (
            not all_recorded_dependencies_current
            and isinstance(recorded_dependency, Mapping)
            and isinstance(recorded_fingerprint, str)
        ):
            # Keep the last campaign-wide baseline while any preserved record
            # still represents older dependencies. Per-artifact evidence is
            # authoritative for newly generated manifests; this baseline also
            # keeps pre-upgrade manifests conservatively auditable.
            dependency = dict(recorded_dependency)
            dependency_fingerprint = recorded_fingerprint
    manifest = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "campaign_id": context.campaign_id,
        "specification_path": str(context.request_path.relative_to(context.book_root)).replace("\\", "/"),
        "generated_at": generated_at,
        "dependency_record": dependency,
        "dependency_fingerprint": dependency_fingerprint,
        "runtime": runtime,
        "artifacts": artifacts,
        "states": _aggregate_states(artifacts),
        "advisories": [],
    }
    if requested_ids is not None:
        assert selected_ids is not None
        manifest["scoped_build_artifacts"] = selected_ids
    _write_json(context.manifest_path, manifest)
    return manifest


def _load_manifest(context: ProductionContext) -> dict[str, Any] | None:
    if not context.manifest_path.is_file():
        return None
    try:
        payload = json.loads(context.manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise FigureRequestError(f"Generated manifest is invalid JSON: {exc}") from exc
    manifest = _require_mapping(payload, label="generated manifest")
    if manifest.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        raise FigureRequestError("Generated manifest has unsupported schema")
    if manifest.get("campaign_id") != context.campaign_id:
        raise FigureRequestError("Generated manifest campaign_id does not match request")
    return manifest


def _manifest_artifact_index(
    context: ProductionContext, manifest: Mapping[str, Any] | None
) -> tuple[dict[str, Mapping[str, Any]], list[dict[str, Any]]]:
    """Index observed evidence without turning it into request authority."""

    if manifest is None:
        return {}, []
    request_ids = {str(item["id"]) for item in context.request["artifacts"]}
    diagnostics: list[dict[str, Any]] = []
    runtime = manifest.get("runtime", {})
    if not isinstance(runtime, Mapping):
        diagnostics.append(
            {
                "code": "malformed_manifest_runtime",
                "message": "manifest.runtime must be an object",
            }
        )
    dependency_record = manifest.get("dependency_record")
    dependency_fingerprint = manifest.get("dependency_fingerprint")
    if not isinstance(dependency_record, Mapping) or not isinstance(
        dependency_fingerprint, str
    ):
        diagnostics.append(
            {
                "code": "malformed_campaign_dependency_evidence",
                "message": "campaign dependency record and fingerprint are required",
            }
        )
    elif fingerprint(dependency_record) != dependency_fingerprint:
        diagnostics.append(
            {
                "code": "campaign_dependency_fingerprint_mismatch",
            }
        )
    raw_records = manifest.get("artifacts")
    if not isinstance(raw_records, list):
        diagnostics.append(
            {
                "code": "malformed_manifest_artifacts",
                "message": "manifest.artifacts must be a list",
            }
        )
        return {}, diagnostics
    index: dict[str, Mapping[str, Any]] = {}
    for position, value in enumerate(raw_records):
        if not isinstance(value, Mapping):
            diagnostics.append(
                {
                    "code": "malformed_manifest_record",
                    "position": position,
                    "message": "manifest artifact record must be an object",
                }
            )
            continue
        artifact_id = value.get("artifact_id")
        if not isinstance(artifact_id, str) or not artifact_id:
            diagnostics.append(
                {
                    "code": "malformed_manifest_record",
                    "position": position,
                    "message": "manifest artifact record requires artifact_id",
                }
            )
            continue
        if artifact_id not in request_ids:
            diagnostics.append(
                {
                    "code": "orphan_manifest_record",
                    "artifact_id": artifact_id,
                    "position": position,
                }
            )
            continue
        if artifact_id in index:
            diagnostics.append(
                {
                    "code": "duplicate_manifest_record",
                    "artifact_id": artifact_id,
                    "position": position,
                }
            )
            continue
        index[artifact_id] = value
    return index, diagnostics


def _handoff_audit(artifact: Mapping[str, Any]) -> dict[str, Any]:
    handoffs = artifact.get("editorial_handoff", [])
    complete = sum(isinstance(item, Mapping) for item in handoffs)
    incomplete = len(handoffs) - complete
    return {
        "total": len(handoffs),
        "complete": complete,
        "incomplete": incomplete,
        "incomplete_entries": [
            {"index": index, "reason": "legacy_unstructured"}
            for index, item in enumerate(handoffs)
            if not isinstance(item, Mapping)
        ],
    }


def _artifact_dependency_contract_status(record: Any) -> str:
    if not isinstance(record, Mapping):
        return "missing"
    request = record.get("request")
    generator = record.get("generator")
    if (
        isinstance(request, Mapping)
        and isinstance(request.get("artifacts"), list)
        and isinstance(generator, Mapping)
        and isinstance(generator.get("renderer_contract"), str)
    ):
        return "artifact_local"
    return "legacy_campaign_bound"


def _source_provenance_complete(
    artifact: Mapping[str, Any], dependency_record: Mapping[str, Any]
) -> bool:
    if artifact["kind"] == "scientific_plot":
        execution = artifact.get("execution", {})
        runtime_source = execution.get("runtime_source", {}) if isinstance(execution, Mapping) else {}
        if runtime_source.get("kind") == "validated_normalized_data":
            return isinstance(runtime_source.get("authority"), str)
        sources = dependency_record.get("cybsim_sources", [])
        model_sources = dependency_record.get("cybsim_model_sources", [])
        return bool(artifact["source"]["source_paths"]) and len(sources) == len(
            artifact["source"]["source_paths"]
        ) and all(isinstance(item.get("sha256"), str) for item in sources) and bool(
            model_sources
        )
    if artifact["kind"] == "book_native":
        sources = dependency_record.get("book_native_sources", [])
        return len(sources) == 1 and all(
            isinstance(item.get("sha256"), str) for item in sources
        )
    capture = artifact["capture"]
    if "acquisitions" not in capture:
        # Legacy single-raw requests have no source-identity switch.  Preserve
        # their valid workflow; their typed target remains in request identity.
        return True
    composition = capture["composition"]
    if not composition.get("verify_modelica_identities", False):
        return False
    identities = dependency_record.get("cybsim_capture_sources", [])
    return bool(identities) and all(
        isinstance(item.get("source_sha256"), str) for item in identities
    )


def _manual_raw_audit(
    context: ProductionContext,
    artifact: Mapping[str, Any],
    old: Mapping[str, Any] | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    expected_by_id: dict[str, str | None] = {}
    evidence_errors: list[dict[str, Any]] = []
    if old is not None:
        old_dependency = old.get("dependency_record")
        if isinstance(old_dependency, Mapping):
            raw_evidence = old_dependency.get("manual_raw", [])
            if not isinstance(raw_evidence, list):
                evidence_errors.append(
                    {
                        "code": "malformed_manual_raw_evidence",
                        "message": "dependency_record.manual_raw must be a list",
                    }
                )
                raw_evidence = []
            for position, item in enumerate(raw_evidence):
                if not isinstance(item, Mapping):
                    evidence_errors.append(
                        {
                            "code": "malformed_manual_raw_record",
                            "position": position,
                        }
                    )
                    continue
                if item.get("artifact_id") != artifact["id"]:
                    continue
                acquisition_id = item.get("acquisition_id")
                if not isinstance(acquisition_id, str) or acquisition_id in expected_by_id:
                    evidence_errors.append(
                        {
                            "code": "invalid_manual_raw_acquisition",
                            "position": position,
                            "acquisition_id": acquisition_id,
                        }
                    )
                    continue
                expected_by_id[acquisition_id] = item.get("sha256")
    records = []
    for item in derive_acquisition_paths(context, artifact):
        path = _owned_path(context.book_root, item["raw"], label="manual raw audit")
        exists = path.is_file()
        actual = sha256_file(path) if exists else None
        readable_png = False
        if exists:
            try:
                _png_dimensions(path)
                readable_png = path.suffix.lower() == ".png"
            except (OSError, ValueError):
                readable_png = False
        recorded = expected_by_id.get(item["acquisition_id"])
        if old is not None and item["acquisition_id"] not in expected_by_id:
            evidence_errors.append(
                {
                    "code": "missing_manual_raw_evidence",
                    "acquisition_id": item["acquisition_id"],
                }
            )
        records.append(
            {
                "acquisition_id": item["acquisition_id"],
                "path": item["raw"],
                "exists": exists,
                "readable_png": readable_png,
                "actual_sha256": actual,
                "recorded_sha256": recorded,
                "hash_computed": isinstance(actual, str),
                "integrity_valid": readable_png and isinstance(actual, str),
                "evidence_bound": isinstance(recorded, str),
                "checksum_match": (
                    None if recorded is None or actual is None else recorded == actual
                ),
            }
        )
    return records, evidence_errors


def _scientific_execution_readiness(
    context: ProductionContext, artifact: Mapping[str, Any]
) -> dict[str, Any]:
    execution = artifact.get("execution")
    if not isinstance(execution, Mapping):
        return {
            "timing": "build_now",
            "phase": None,
            "ready": False,
            "reasons": ["no_deferred_execution_contract"],
        }
    if execution.get("timing") != "deferred":
        return {
            "timing": "build_now",
            "phase": None,
            "ready": False,
            "reasons": ["output_expected_in_current_build"],
        }
    reasons = []
    runtime_source = execution.get("runtime_source", {})
    if runtime_source.get("kind") == "live_model":
        source_paths = artifact["source"].get("source_paths", [])
        if not source_paths:
            reasons.append("missing_source_paths")
        else:
            for relative in source_paths:
                source = _owned_path(context.cybsim_root, relative, label="scientific readiness source")
                if not source.is_file():
                    reasons.append(f"missing_source:{relative}")
        try:
            declaration = _resolve_modelica_declaration(
                context, str(artifact["source"]["model_class"])
            )
        except (FigureRequestError, OSError, UnicodeError):
            reasons.append("unresolved_model_class")
        else:
            if declaration["relative_path"] not in source_paths:
                reasons.append("model_class_source_not_declared")
    elif not runtime_source.get("authority"):
        reasons.append("missing_validated_data_authority")
    if execution.get("unresolved_author_decisions"):
        reasons.append("unresolved_author_decisions")
    validation = execution.get("scientific_validation", {})
    if not validation.get("invariants") and not validation.get("comparison_policy"):
        reasons.append("missing_scientific_validation_policy")
    return {
        "timing": "deferred",
        "phase": execution.get("phase"),
        "ready": not reasons,
        "reasons": reasons,
        "runtime_source": execution.get("runtime_source"),
        "simulation_authority": execution.get("simulation_authority"),
        "result_resolution": execution.get("result_resolution"),
        "scientific_validation": validation,
    }


def _execution_evidence_validation_errors(
    context: ProductionContext,
    artifact: Mapping[str, Any],
    old: Mapping[str, Any] | None,
    *,
    active_execution_phase: str | None,
    current_dependency: Mapping[str, Any],
    current_dependency_fingerprint: str,
    audited_outputs: Sequence[Mapping[str, Any]],
    validation: str,
    validation_results: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    authorized_phase = str(artifact["execution"]["phase"])
    if active_execution_phase is None:
        errors.append({"code": "missing_active_execution_phase"})
    elif "phase_order" in context.request:
        relation = _phase_relation(
            context.request["phase_order"],
            active_phase=active_execution_phase,
            artifact_phase=authorized_phase,
        )
        if relation == "future":
            errors.append(
                {
                    "code": "wrong_active_execution_phase",
                    "expected": authorized_phase,
                    "actual": active_execution_phase,
                }
            )
    elif active_execution_phase != authorized_phase:
        errors.append(
            {
                "code": "wrong_active_execution_phase",
                "expected": authorized_phase,
                "actual": active_execution_phase,
            }
        )
    if old is None:
        errors.append({"code": "unbound_generated_output"})
        return errors
    evidence = old.get("execution_evidence")
    if not isinstance(evidence, Mapping):
        errors.append({"code": "missing_execution_evidence"})
        return errors

    allowed_fields = {
        "schema_version",
        "artifact_id",
        "authorized_phase",
        "execution_status",
        "request_fingerprint",
        "dependency_fingerprint",
        "runtime",
        "source_identity",
        "outputs",
        "dataset_provenance",
        "scientific_validation",
        "recorded_at",
        "review_state",
    }
    if set(evidence) != allowed_fields:
        errors.append({"code": "execution_evidence_shape_mismatch"})
    if evidence.get("schema_version") != EXECUTION_EVIDENCE_SCHEMA_VERSION:
        errors.append({"code": "unsupported_execution_evidence_schema"})
    if evidence.get("artifact_id") != artifact["id"]:
        errors.append({"code": "execution_evidence_artifact_mismatch"})
    evidence_phase = evidence.get("authorized_phase")
    if not isinstance(evidence_phase, str):
        errors.append({"code": "missing_execution_evidence_phase"})
    elif evidence_phase != authorized_phase:
        errors.append(
            {
                "code": "wrong_execution_evidence_phase",
                "expected": authorized_phase,
                "actual": evidence_phase,
            }
        )
    if evidence.get("execution_status") != "complete":
        errors.append({"code": "execution_not_complete"})
    expected_request_fingerprint = fingerprint(
        _artifact_request_authority(context, artifact)
    )
    if evidence.get("request_fingerprint") != expected_request_fingerprint:
        errors.append({"code": "stale_execution_request_fingerprint"})
    if evidence.get("dependency_fingerprint") != current_dependency_fingerprint:
        errors.append({"code": "execution_dependency_fingerprint_mismatch"})

    runtime = evidence.get("runtime")
    expected_runtime_source = artifact["execution"]["runtime_source"]
    expected_simulation_authority = artifact["execution"]["simulation_authority"]
    if (
        not isinstance(runtime, Mapping)
        or set(runtime) != {"runtime_source", "simulation_authority", "observed"}
        or runtime.get("runtime_source") != expected_runtime_source
        or runtime.get("simulation_authority") != expected_simulation_authority
        or not isinstance(runtime.get("observed"), Mapping)
        or not isinstance(runtime["observed"].get("python_version"), str)
    ):
        errors.append({"code": "execution_runtime_identity_mismatch"})
    if evidence.get("source_identity") != _execution_source_identity(
        artifact, current_dependency
    ):
        errors.append({"code": "execution_source_identity_mismatch"})
    expected_outputs = _execution_output_bindings(
        audited_outputs, sha256_key="actual_sha256"
    )
    if evidence.get("outputs") != expected_outputs:
        errors.append({"code": "execution_output_binding_mismatch"})
    if evidence.get("dataset_provenance") != _execution_dataset_provenance(
        artifact, current_dependency
    ):
        errors.append({"code": "execution_dataset_provenance_mismatch"})

    scientific_validation = evidence.get("scientific_validation")
    if (
        not isinstance(scientific_validation, Mapping)
        or set(scientific_validation)
        != {"status", "results", "declared_contract_fingerprint"}
        or scientific_validation.get("status") != "pass"
        or validation != "pass"
        or scientific_validation.get("results") != list(validation_results)
        or scientific_validation.get("declared_contract_fingerprint")
        != fingerprint(artifact["execution"]["scientific_validation"])
    ):
        errors.append({"code": "execution_scientific_validation_mismatch"})
    recorded_at = evidence.get("recorded_at")
    if not isinstance(recorded_at, str) or not recorded_at:
        errors.append({"code": "missing_execution_timestamp"})
    else:
        try:
            parsed_timestamp = dt.datetime.fromisoformat(recorded_at)
        except ValueError:
            errors.append({"code": "invalid_execution_timestamp"})
        else:
            if parsed_timestamp.tzinfo is None:
                errors.append({"code": "invalid_execution_timestamp"})
    if evidence.get("review_state") != "author_review_required":
        errors.append({"code": "execution_review_state_mismatch"})
    return errors


def _required_validation_checks(artifact: Mapping[str, Any]) -> set[str]:
    if artifact["kind"] == "scientific_plot":
        return {
            "strict_time_grid",
            "finite_normalized_data",
            "vector_publication",
            "review_effective_dpi",
        }
    if artifact["kind"] == "book_native":
        return {
            "versioned_source_preserved",
            "deterministic_exact_copy",
            "declared_publication_format",
        }
    if "acquisitions" in artifact["capture"]:
        checks = {
            "all_raws_preserved",
            "live_modelica_identities",
            "per_tile_native_dimensions",
            "no_upscale_composition",
            "deterministic_composition_spec",
            "row_alignment",
            "no_clipping",
            "no_text_collision",
            "qualified_target_labels_omitted_when_disabled",
            "grayscale_review",
        }
        if artifact["capture"]["composition"].get("role_layout", {}).get(
            "kind"
        ) == "ICON_DIALOG_DOMINANT":
            checks.add("icon_dialog_visual_hierarchy")
        return checks
    return {"raw_preserved", "native_width", "no_upscale_exact_copy"}


def _manifest_validation_status(
    old: Mapping[str, Any] | None,
    *,
    artifact: Mapping[str, Any],
    missing_required_evidence: bool,
    checksum_mismatch: bool,
) -> tuple[str, list[dict[str, Any]]]:
    raw_checks = old.get("validation_results", []) if old is not None else []
    if not isinstance(raw_checks, list):
        return "invalid", [
            {
                "check": "manifest_validation_results_shape",
                "pass": False,
            }
        ]
    checks = list(raw_checks)
    if old is None or missing_required_evidence:
        return "not_run", checks
    if checksum_mismatch:
        return "invalid", checks
    if not checks or any(
        not isinstance(item, Mapping)
        or not isinstance(item.get("check"), str)
        or item.get("pass") is not True
        for item in checks
    ):
        return "invalid", checks
    names = [str(item["check"]) for item in checks]
    if len(names) != len(set(names)) or not _required_validation_checks(
        artifact
    ).issubset(names):
        return "invalid", checks
    return "pass", checks


def _generic_phase_evidence_errors(
    artifact: Mapping[str, Any],
    old: Mapping[str, Any] | None,
    *,
    active_execution_phase: str | None,
    phase_order: Sequence[str],
) -> tuple[str | None, list[dict[str, Any]]]:
    roadmap = artifact.get("roadmap")
    if not isinstance(roadmap, Mapping):
        return None, []
    artifact_phase = str(roadmap["phase"])
    if active_execution_phase is None:
        return None, (
            [{"code": "missing_active_execution_phase"}] if old is not None else []
        )
    relation = _phase_relation(
        phase_order,
        active_phase=active_execution_phase,
        artifact_phase=artifact_phase,
    )
    errors: list[dict[str, Any]] = []
    if old is not None:
        recorded_phase = old.get("production_phase")
        if recorded_phase != artifact_phase:
            errors.append(
                {
                    "code": "production_phase_mismatch",
                    "expected": artifact_phase,
                    "actual": recorded_phase,
                }
            )
        recorded_roadmap = old.get("roadmap")
        if recorded_roadmap != roadmap:
            errors.append({"code": "production_roadmap_binding_mismatch"})
        if relation == "future":
            errors.append(
                {
                    "code": "output_produced_before_authorized_phase",
                    "authorized_phase": artifact_phase,
                    "active_phase": active_execution_phase,
                }
            )
    return relation, errors


def _generic_phase_disposition(record: Mapping[str, Any]) -> str:
    if record.get("review") == "rejected":
        return "INVALID"
    if record.get("phase_evidence_errors"):
        return "INVALID"
    if (
        record.get("dependency_errors")
        or record.get("dependency_evidence_errors")
        or record.get("output_evidence_errors")
        or record.get("raw_evidence_errors")
    ):
        return "INVALID"
    if not record.get("source_provenance_complete", True):
        return "INVALID"
    if int(record.get("handoffs", {}).get("incomplete", 0)):
        return "INVALID"
    if not record.get("specification_ready", True):
        return "INVALID"

    relation = record.get("phase_relation")
    if relation == "future":
        if record.get("manifest_record_exists") or record.get(
            "observed_output_exists"
        ):
            return "INVALID"
        return "DECLARED_OR_PROPOSED"
    if relation is None:
        return (
            "INVALID"
            if record.get("manifest_record_exists")
            else "DECLARED_OR_PROPOSED"
        )

    if not record.get("manifest_record_exists"):
        if relation == "prior":
            return "MISSING_REQUIRED_OUTPUT"
        raws = record.get("raws", [])
        if any(item.get("exists") and not item.get("readable_png") for item in raws):
            return "INVALID"
        scientific = record.get("scientific_execution")
        if (
            isinstance(scientific, Mapping)
            and scientific.get("timing") == "deferred"
            and not scientific.get("ready")
        ):
            return "INVALID"
        return "READY_FOR_AUTHORIZED_PHASE"

    if (
        record.get("kind") == "scientific_plot"
        and record.get("scientific_execution", {}).get("timing") == "deferred"
        and record.get("execution_state") != "EXECUTED_AND_VALIDATED"
    ):
        return "INVALID"
    if record.get("missing_required_input"):
        return "MISSING_REQUIRED_INPUT"
    if record.get("missing_required_output"):
        return "MISSING_REQUIRED_OUTPUT"
    if (
        record.get("dependency_changed")
        or record.get("checksum_mismatch")
        or record.get("source_identity_removed")
    ):
        return "GENUINELY_STALE"
    if record.get("dependency_contract_status") not in {None, "artifact_local"}:
        return "INVALID"
    if record.get("validation") != "pass":
        return "INVALID"
    return (
        "CURRENT_APPROVED"
        if record.get("review_binding_status") == "matching"
        else "EXECUTED_OR_PRODUCED_AND_VALIDATED"
    )


def _classify_audited_record(record: Mapping[str, Any]) -> str:
    if record.get("generic_phase_contract"):
        return _generic_phase_disposition(record)
    if record.get("review") == "rejected":
        return "INVALID"
    if record.get("kind") == "scientific_plot" and record.get(
        "scientific_execution", {}
    ).get("timing") == "deferred":
        readiness = record.get("scientific_execution", {})
        if not readiness.get("ready"):
            return "INVALID"
        execution_state = record.get("execution_state")
        if execution_state == "PRE_EXECUTION":
            return (
                "PHASE10G_EXECUTION_READY"
                if readiness.get("phase") == "phase10g"
                else "EXPECTED_FUTURE_OUTPUT"
            )
        if execution_state != "EXECUTED_AND_VALIDATED":
            return "INVALID"
    if record.get("kind") == "scientific_plot" and not record.get(
        "manifest_record_exists"
    ):
        return "MISSING_REQUIRED_OUTPUT"
    if record.get("missing_required_input"):
        return "MISSING_REQUIRED_INPUT"
    if record.get("missing_required_output"):
        return "MISSING_REQUIRED_OUTPUT"
    if (
        record.get("dependency_changed")
        or record.get("checksum_mismatch")
        or record.get("source_identity_removed")
    ):
        return "GENUINELY_STALE"
    if record.get("dependency_contract_status") not in {None, "artifact_local"}:
        return "INVALID"
    if (
        record.get("dependency_errors")
        or record.get("dependency_evidence_errors")
        or record.get("output_evidence_errors")
        or record.get("raw_evidence_errors")
    ):
        return "INVALID"
    if record.get("validation") != "pass":
        return "INVALID"
    if not record.get("source_provenance_complete", True):
        return "INVALID"
    if int(record.get("handoffs", {}).get("incomplete", 0)):
        return "INVALID"
    if record.get("execution_state") == "EXECUTED_AND_VALIDATED":
        return (
            "PHASE10G_CURRENT_APPROVED"
            if record.get("review_binding_status") == "matching"
            else "PHASE10G_EXECUTED_AND_VALIDATED"
        )
    if record.get("review_binding_status") != "matching":
        return "AUTHOR_REVIEW_REQUIRED"
    return "PRE10G_CURRENT_APPROVED"


def _phase10g_campaign_summary(
    records: Sequence[Mapping[str, Any]],
    *,
    manifest_diagnostics: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    manual = [item for item in records if item.get("kind") == "omedit_capture"]
    scientific = [item for item in records if item.get("kind") == "scientific_plot"]
    ready = sum(
        item.get("disposition") == "PHASE10G_EXECUTION_READY" for item in scientific
    )
    executed = sum(
        item.get("disposition") == "PHASE10G_EXECUTED_AND_VALIDATED"
        for item in scientific
    )
    approved = sum(
        item.get("disposition") == "PHASE10G_CURRENT_APPROVED"
        for item in scientific
    )
    valid_manual = all(
        item.get("disposition") == "PRE10G_CURRENT_APPROVED" for item in manual
    )
    valid_scientific = all(
        item.get("disposition")
        in {
            "PHASE10G_EXECUTION_READY",
            "PHASE10G_EXECUTED_AND_VALIDATED",
            "PHASE10G_CURRENT_APPROVED",
        }
        for item in scientific
    )
    structurally_valid = (
        bool(records)
        and bool(scientific)
        and valid_manual
        and valid_scientific
        and not manifest_diagnostics
        and all(
            int(item.get("handoffs", {}).get("incomplete", 0)) == 0
            and bool(item.get("source_provenance_complete", True))
            for item in records
        )
    )
    if not structurally_valid:
        verdict = "fail"
        state = "PHASE10G_TECHNICAL_VALIDATION_FAILED"
        review_gate = "NOT_REACHED"
    elif ready:
        verdict = "in_progress"
        state = "PHASE10G_EXECUTION_IN_PROGRESS"
        review_gate = "NOT_REACHED"
    else:
        verdict = "pass"
        state = "IMPLEMENTATION_AND_VALIDATION_COMPLETE"
        review_gate = (
            "AWAITING_AUTHOR_REVIEW" if executed else "AUTHOR_APPROVAL_RECORDED"
        )
    return {
        "phase": "phase10g",
        "verdict": verdict,
        "state": state,
        "review_gate": review_gate,
        "scientific_total": len(scientific),
        "scientific_execution_ready": ready,
        "scientific_executed_and_validated": executed,
        "scientific_author_approved": approved,
        "manual_current_approved": sum(
            item.get("disposition") == "PRE10G_CURRENT_APPROVED" for item in manual
        ),
    }


def _generic_phase_summary(
    records: Sequence[Mapping[str, Any]],
    *,
    phase_order: Sequence[str],
    active_execution_phase: str,
    manifest_diagnostics: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    if active_execution_phase not in phase_order:
        raise FigureRequestError(
            f"Active execution phase {active_execution_phase!r} is absent from phase_order"
        )
    active = [item for item in records if item.get("phase_relation") == "active"]
    prior = [item for item in records if item.get("phase_relation") == "prior"]
    future = [item for item in records if item.get("phase_relation") == "future"]
    ready = sum(
        item.get("disposition") == "READY_FOR_AUTHORIZED_PHASE" for item in active
    )
    produced = sum(
        item.get("disposition") == "EXECUTED_OR_PRODUCED_AND_VALIDATED"
        for item in active
    )
    approved = sum(
        item.get("disposition") == "CURRENT_APPROVED" for item in active
    )
    prior_approved = all(
        item.get("disposition") == "CURRENT_APPROVED" for item in prior
    )
    future_declared = all(
        item.get("disposition") == "DECLARED_OR_PROPOSED" for item in future
    )
    active_valid = all(
        item.get("disposition")
        in {
            "READY_FOR_AUTHORIZED_PHASE",
            "EXECUTED_OR_PRODUCED_AND_VALIDATED",
            "CURRENT_APPROVED",
        }
        for item in active
    )
    structurally_valid = (
        bool(records)
        and prior_approved
        and future_declared
        and active_valid
        and not manifest_diagnostics
        and all(
            int(item.get("handoffs", {}).get("incomplete", 0)) == 0
            and bool(item.get("source_provenance_complete", True))
            for item in records
        )
    )
    if not structurally_valid:
        verdict = "fail"
        state = "TECHNICAL_VALIDATION_FAILED"
        review_gate = "NOT_REACHED"
    elif not active:
        verdict = "pass"
        state = (
            "CONTRACTS_PREPARED_AND_FROZEN"
            if not prior
            else "NO_PRODUCTION_REQUIRED_FOR_PHASE"
        )
        review_gate = "AWAITING_AUTHOR_REVIEW"
    elif ready:
        verdict = "in_progress"
        state = "AUTHORIZED_PHASE_EXECUTION_IN_PROGRESS"
        review_gate = "NOT_REACHED"
    else:
        verdict = "pass"
        state = "IMPLEMENTATION_AND_VALIDATION_COMPLETE"
        review_gate = (
            "AWAITING_AUTHOR_REVIEW" if produced else "AUTHOR_APPROVAL_RECORDED"
        )
    lane_counts = {
        lane: sum(item.get("roadmap_lane") == lane for item in active)
        for lane in ("manual", "scientific", "book_native")
    }
    return {
        "phase": active_execution_phase,
        "verdict": verdict,
        "state": state,
        "review_gate": review_gate,
        "active_total": len(active),
        "active_ready": ready,
        "active_executed_or_produced_and_validated": produced,
        "active_current_approved": approved,
        "prior_total": len(prior),
        "prior_current_approved": sum(
            item.get("disposition") == "CURRENT_APPROVED" for item in prior
        ),
        "future_total": len(future),
        "future_declared_or_proposed": sum(
            item.get("disposition") == "DECLARED_OR_PROPOSED" for item in future
        ),
        "active_lane_counts": lane_counts,
    }


def _campaign_summary(
    records: Sequence[Mapping[str, Any]],
    *,
    manifest_diagnostics: Sequence[Mapping[str, Any]] = (),
    active_execution_phase: str | None = None,
    phase_order: Sequence[str] | None = None,
) -> dict[str, Any]:
    generic_contract = bool(phase_order and active_execution_phase != "phase10g")
    disposition_names = (
        GENERIC_CAMPAIGN_DISPOSITIONS
        if generic_contract
        else LEGACY_CAMPAIGN_DISPOSITIONS
    )
    dispositions = {
        disposition: sum(item.get("disposition") == disposition for item in records)
        for disposition in sorted(disposition_names)
    }
    manual = [item for item in records if item.get("kind") == "omedit_capture"]
    scientific = [item for item in records if item.get("kind") == "scientific_plot"]
    book_native = [item for item in records if item.get("kind") == "book_native"]
    raw_records = [raw for item in manual for raw in item.get("raws", [])]
    incomplete_handoffs = sum(
        int(item.get("handoffs", {}).get("incomplete", 0)) for item in records
    )
    source_incomplete = sum(
        not bool(item.get("source_provenance_complete", True)) for item in records
    )
    allowed = (
        {
            "DECLARED_OR_PROPOSED",
            "READY_FOR_AUTHORIZED_PHASE",
            "EXECUTED_OR_PRODUCED_AND_VALIDATED",
            "CURRENT_APPROVED",
        }
        if generic_contract
        else {
            "PRE10G_CURRENT_APPROVED",
            "PHASE10G_EXECUTION_READY",
            "EXPECTED_FUTURE_OUTPUT",
        }
    )
    verdict = (
        "pass"
        if records
        and all(item.get("disposition") in allowed for item in records)
        and incomplete_handoffs == 0
        and source_incomplete == 0
        and not manifest_diagnostics
        else "fail"
    )
    result = {
        "verdict": verdict,
        "total_requests": len(records),
        "manual_requests": len(manual),
        "scientific_requests": len(scientific),
        "scientific_future_requests": sum(
            item.get("scientific_execution", {}).get("timing") == "deferred"
            for item in scientific
        ),
        "manual_author_review_required": sum(
            item.get("review") == "author_review_required" for item in manual
        ),
        "manual_missing_input": sum(
            bool(item.get("missing_required_input")) for item in manual
        ),
        "manual_missing_output": sum(
            bool(item.get("missing_required_output")) for item in manual
        ),
        "manual_specification_not_ready": sum(
            not bool(item.get("specification_ready", True)) for item in manual
        ),
        "genuinely_stale": dispositions["GENUINELY_STALE"],
        "effective_review_pending_records": sum(
            item.get("review") == "author_review_required" for item in records
        ),
        "review_bindings_matching": sum(
            item.get("review_binding_status") == "matching" for item in records
        ),
        "review_bindings_legacy_unbound": sum(
            item.get("review_binding_status") == "legacy_unbound" for item in records
        ),
        "review_bindings_mismatch": sum(
            item.get("review_binding_status") == "mismatch" for item in records
        ),
        "review_decisions_missing": sum(
            item.get("review_decision_state") == "author_review_required" for item in records
        ),
        "invalid": dispositions["INVALID"],
        "raws_required": len(raw_records),
        "raws_present": sum(bool(item.get("exists")) for item in raw_records),
        "raws_hash_computed": sum(
            bool(item.get("hash_computed")) for item in raw_records
        ),
        "raws_integrity_valid": sum(
            bool(item.get("integrity_valid")) for item in raw_records
        ),
        "raws_evidence_bound": sum(
            bool(item.get("evidence_bound")) for item in raw_records
        ),
        "raws_checksum_match": sum(
            item.get("checksum_match") is True for item in raw_records
        ),
        "raws_hash_valid": sum(
            bool(item.get("readable_png")) and isinstance(item.get("actual_sha256"), str)
            and item.get("checksum_match") is not False
            for item in raw_records
        ),
        "incomplete_handoffs": incomplete_handoffs,
        "source_provenance_incomplete": source_incomplete,
        "dependency_error_records": sum(
            bool(item.get("dependency_errors")) for item in records
        ),
        "dependency_evidence_error_records": sum(
            bool(item.get("dependency_evidence_errors")) for item in records
        ),
        "output_evidence_error_records": sum(
            bool(item.get("output_evidence_errors")) for item in records
        ),
        "raw_evidence_error_records": sum(
            bool(item.get("raw_evidence_errors")) for item in records
        ),
        "manifest_diagnostic_count": len(manifest_diagnostics),
        "dispositions": dispositions,
    }
    if generic_contract:
        result.update(
            {
                "book_native_requests": len(book_native),
                "declared_or_proposed": dispositions["DECLARED_OR_PROPOSED"],
                "ready_for_authorized_phase": dispositions[
                    "READY_FOR_AUTHORIZED_PHASE"
                ],
                "executed_or_produced_and_validated": dispositions[
                    "EXECUTED_OR_PRODUCED_AND_VALIDATED"
                ],
                "current_approved": dispositions["CURRENT_APPROVED"],
                "manual_current_approved": sum(
                    item.get("disposition") == "CURRENT_APPROVED" for item in manual
                ),
            }
        )
    else:
        result.update(
            {
                "manual_current_approved": sum(
                    item.get("disposition") == "PRE10G_CURRENT_APPROVED"
                    for item in manual
                ),
                "phase10g_execution_ready": dispositions[
                    "PHASE10G_EXECUTION_READY"
                ],
                "expected_future_output": dispositions["EXPECTED_FUTURE_OUTPUT"],
                "author_review_required": dispositions["AUTHOR_REVIEW_REQUIRED"],
            }
        )
    if active_execution_phase == "phase10g":
        result["phase10g"] = _phase10g_campaign_summary(
            records, manifest_diagnostics=manifest_diagnostics
        )
    elif phase_order is not None and active_execution_phase is not None:
        result["active_phase"] = _generic_phase_summary(
            records,
            phase_order=phase_order,
            active_execution_phase=active_execution_phase,
            manifest_diagnostics=manifest_diagnostics,
        )
    return result


def audit_production_campaign(
    context: ProductionContext,
    *,
    current_runtime: Mapping[str, Any] | None = None,
    execution_phase: str | None = None,
) -> dict[str, Any]:
    active_execution_phase = _validate_optional_execution_phase(execution_phase)
    phase_order = context.request.get("phase_order")
    if (
        phase_order is not None
        and active_execution_phase is not None
        and active_execution_phase not in phase_order
    ):
        raise FigureRequestError(
            f"Active execution phase {active_execution_phase!r} is absent from phase_order"
        )
    generic_phase_contract = bool(
        phase_order is not None and active_execution_phase != "phase10g"
    )
    manifest = _load_manifest(context)
    review_decisions = _review_decisions(context)
    current_dependency = _dependency_record(context, tolerate_identity_errors=True)
    current_fingerprint = fingerprint(current_dependency)
    dependency_changed = bool(
        manifest is not None
        and current_fingerprint != manifest.get("dependency_fingerprint")
    )
    previous, manifest_diagnostics = _manifest_artifact_index(context, manifest)
    records = []
    for artifact in context.request["artifacts"]:
        old = previous.get(artifact["id"])
        phase_relation, phase_evidence_errors = (
            _generic_phase_evidence_errors(
                artifact,
                old,
                active_execution_phase=active_execution_phase,
                phase_order=phase_order,
            )
            if phase_order is not None
            else (None, [])
        )
        current_artifact_dependency, current_artifact_fingerprint = (
            _artifact_dependency_evidence(
                context, artifact, tolerate_identity_errors=True
            )
        )
        dependency_errors = list(current_artifact_dependency.get("errors", []))
        recorded_artifact_fingerprint = (
            old.get("dependency_fingerprint") if old is not None else None
        )
        dependency_contract_status = _artifact_dependency_contract_status(
            old.get("dependency_record") if old is not None else None
        )
        if old is not None and dependency_contract_status == "artifact_local":
            artifact_dependency_changed = (
                current_artifact_fingerprint != recorded_artifact_fingerprint
            )
            dependency_scope = "artifact"
        elif old is not None:
            artifact_dependency_changed = False
            dependency_scope = "legacy_campaign_fallback"
        else:
            artifact_dependency_changed = False
            dependency_scope = "request_without_manifest_evidence"
        recorded_dependency = old.get("dependency_record") if old is not None else None
        dependency_evidence_errors: list[dict[str, Any]] = []
        if old is not None:
            if not isinstance(recorded_dependency, Mapping) or not isinstance(
                recorded_artifact_fingerprint, str
            ):
                dependency_evidence_errors.append(
                    {"code": "malformed_artifact_dependency_evidence"}
                )
            elif fingerprint(recorded_dependency) != recorded_artifact_fingerprint:
                dependency_evidence_errors.append(
                    {"code": "recorded_dependency_fingerprint_mismatch"}
                )
        recorded_capture_sources = (
            recorded_dependency.get("cybsim_capture_sources", [])
            if isinstance(recorded_dependency, Mapping)
            else []
        )
        source_identity_removed = bool(dependency_errors and recorded_capture_sources)
        audited_outputs = []
        missing_output = False
        mismatch = False
        output_evidence_errors: list[dict[str, Any]] = []
        expected_paths = derive_artifact_paths(context, artifact)
        expected_outputs = {
            role: relative
            for role, relative in expected_paths.items()
            if role in {"publication", "review", "normalized_data"}
        }
        old_outputs: dict[str, Mapping[str, Any]] = {}
        raw_old_outputs = (old or {}).get("outputs", [])
        if not isinstance(raw_old_outputs, list):
            output_evidence_errors.append(
                {
                    "code": "malformed_outputs_collection",
                    "message": "manifest artifact outputs must be a list",
                }
            )
            raw_old_outputs = []
        for position, output in enumerate(raw_old_outputs):
            if not isinstance(output, Mapping) or not isinstance(output.get("role"), str):
                output_evidence_errors.append(
                    {
                        "code": "malformed_output_record",
                        "position": position,
                    }
                )
                continue
            role = str(output["role"])
            if role in old_outputs:
                output_evidence_errors.append(
                    {"code": "duplicate_output_role", "role": role}
                )
                continue
            if role not in expected_outputs:
                output_evidence_errors.append(
                    {"code": "unexpected_output_role", "role": role}
                )
                continue
            old_outputs[role] = output
        for role, relative in expected_outputs.items():
            output = old_outputs.get(role)
            path = _owned_path(context.book_root, relative, label="manifest output")
            exists = path.is_file()
            actual = sha256_file(path) if exists else None
            recorded = output.get("sha256") if output is not None else None
            recorded_path = output.get("path") if output is not None else None
            path_matches = output is not None and recorded_path == relative
            if output is not None and not path_matches:
                output_evidence_errors.append(
                    {
                        "code": "output_path_mismatch",
                        "role": role,
                        "recorded_path": recorded_path,
                        "expected_path": relative,
                    }
                )
            checksum_matches = (
                bool(exists and recorded == actual)
                if output is not None
                else False
            )
            missing_output = missing_output or output is None or not exists
            mismatch = mismatch or bool(
                output is not None and exists and recorded != actual
            )
            audited_outputs.append(
                {
                    "role": role,
                    "path": relative,
                    "exists": exists,
                    "recorded_sha256": recorded,
                    "actual_sha256": actual,
                    "recorded_path": recorded_path,
                    "path_match": path_matches if output is not None else None,
                    "checksum_match": (
                        checksum_matches if exists and output is not None else None
                    ),
                }
            )
        if artifact["kind"] == "omedit_capture":
            raws, raw_evidence_errors = _manual_raw_audit(context, artifact, old)
        else:
            raws, raw_evidence_errors = [], []
        unresolved_inputs = sorted(
            {
                key
                for entry in _capture_entries(artifact)
                for key in _capture_unresolved_inputs(entry["acquisition"]["targets"])
            }
        ) if artifact["kind"] == "omedit_capture" else []
        specification_ready = not unresolved_inputs
        missing_physical_input = any(
            not item["exists"] or not item["readable_png"] for item in raws
        )
        missing_input = missing_physical_input or not specification_ready
        raw_mismatch = any(item["checksum_match"] is False for item in raws)
        mismatch = mismatch or raw_mismatch
        scientific_execution = (
            _scientific_execution_readiness(context, artifact)
            if artifact["kind"] == "scientific_plot"
            else None
        )
        source_provenance_complete = _source_provenance_complete(
            artifact, current_artifact_dependency
        )
        freshness = (
            "missing"
            if old is None or missing_input or missing_output
            else "stale"
            if artifact_dependency_changed or mismatch or dependency_contract_status != "artifact_local"
            else "current"
        )
        validation, validation_results = _manifest_validation_status(
            old,
            artifact=artifact,
            missing_required_evidence=missing_input or missing_output,
            checksum_mismatch=mismatch,
        )
        decision = review_decisions[artifact["id"]]
        binding_artifact_record = {
            "outputs": [
                {"role": output["role"], "sha256": output["actual_sha256"]}
                for output in audited_outputs
                if isinstance(output.get("actual_sha256"), str)
            ]
        }
        expected_binding = (
            _approval_binding_evidence(
                context,
                artifact,
                binding_artifact_record,
                current_artifact_dependency,
                current_artifact_fingerprint,
            )
            if old is not None
            else None
        )
        binding_status = _review_binding_status(decision, expected_binding)
        review = (
            "rejected"
            if decision["state"] == "rejected"
            else "approved"
            if binding_status == "matching"
            else "author_review_required"
        )
        execution_state = None
        execution_evidence_errors: list[dict[str, Any]] = []
        deferred_execution = bool(
            scientific_execution is not None
            and scientific_execution.get("timing") == "deferred"
        )
        observed_output_exists = any(
            bool(item.get("exists")) for item in audited_outputs
        )
        if deferred_execution:
            if old is None and not observed_output_exists:
                execution_state = "PRE_EXECUTION"
                freshness = "missing"
                validation = "not_run"
                if review != "rejected":
                    review = "author_review_required"
                binding_status = "not_applicable_future"
            else:
                execution_evidence_errors = _execution_evidence_validation_errors(
                    context,
                    artifact,
                    old,
                    active_execution_phase=active_execution_phase,
                    current_dependency=current_artifact_dependency,
                    current_dependency_fingerprint=current_artifact_fingerprint,
                    audited_outputs=audited_outputs,
                    validation=validation,
                    validation_results=validation_results,
                )
                if execution_evidence_errors:
                    execution_state = "INVALID_EXECUTION_EVIDENCE"
                    validation = "invalid"
                    if review != "rejected":
                        review = "author_review_required"
                    binding_status = "not_applicable_invalid_execution"
                else:
                    execution_state = "EXECUTED_AND_VALIDATED"
        record = {
                "artifact_id": artifact["id"],
                "kind": artifact["kind"],
                "manifest_record_exists": old is not None,
                "unexpected_future_evidence": bool(
                    deferred_execution
                    and execution_state == "INVALID_EXECUTION_EVIDENCE"
                ),
                "execution_state": execution_state,
                "execution_evidence_errors": execution_evidence_errors,
                "freshness": freshness,
                "validation": validation,
                "review": review,
                "review_binding_status": binding_status,
                "review_decision_state": decision["state"],
                "specification_ready": specification_ready,
                "unresolved_author_inputs": unresolved_inputs,
                "dependency_changed": artifact_dependency_changed,
                "dependency_scope": dependency_scope,
                "dependency_contract_status": dependency_contract_status,
                "campaign_dependency_changed": dependency_changed,
                "current_dependency_fingerprint": current_artifact_fingerprint,
                "recorded_dependency_fingerprint": recorded_artifact_fingerprint,
                "checksum_mismatch": mismatch,
                "dependency_errors": dependency_errors,
                "dependency_evidence_errors": dependency_evidence_errors,
                "source_identity_removed": source_identity_removed,
                "output_evidence_errors": output_evidence_errors,
                "raw_evidence_errors": raw_evidence_errors,
                "missing_required_input": missing_input,
                "missing_physical_input": missing_physical_input,
                "missing_required_output": missing_output,
                "source_provenance_complete": source_provenance_complete,
                "handoffs": _handoff_audit(artifact),
                "raws": raws,
                "scientific_execution": scientific_execution,
                "outputs": audited_outputs,
                "validation_results": validation_results,
            }
        if phase_order is not None:
            record.update(
                {
                    "roadmap_phase": artifact.get("roadmap", {}).get("phase"),
                    "roadmap_lane": artifact.get("roadmap", {}).get("lane"),
                    "phase_relation": phase_relation,
                    "phase_evidence_errors": phase_evidence_errors,
                    "generic_phase_contract": generic_phase_contract,
                    "observed_output_exists": observed_output_exists,
                    "unexpected_future_evidence": bool(
                        record["unexpected_future_evidence"]
                        or (
                            phase_relation == "future"
                            and phase_evidence_errors
                        )
                    ),
                }
            )
        record["disposition"] = _classify_audited_record(record)
        records.append(record)
        if phase_evidence_errors:
            manifest_diagnostics.append(
                {
                    "code": "invalid_phase_bound_production_evidence",
                    "artifact_id": artifact["id"],
                    "errors": phase_evidence_errors,
                }
            )
        elif record["unexpected_future_evidence"]:
            manifest_diagnostics.append(
                {
                    "code": (
                        "unexpected_deferred_manifest_evidence"
                        if active_execution_phase is None
                        else "invalid_deferred_execution_evidence"
                    ),
                    "artifact_id": artifact["id"],
                    "errors": execution_evidence_errors,
                }
            )
    advisories = []
    current = _runtime_record(current_runtime)
    generated = manifest.get("runtime", {}) if manifest is not None else {}
    if not isinstance(generated, Mapping):
        generated = {}
    for key in ("openmodelica_version", "omedit_version"):
        if generated.get(key) and current.get(key) and generated[key] != current[key]:
            advisories.append(
                {
                    "code": "tool_version_drift",
                    "tool": key.removesuffix("_version"),
                    "generated_version": generated[key],
                    "current_version": current[key],
                    "freshness_invalidation": False,
                }
            )
    campaign_summary = _campaign_summary(
        records,
        manifest_diagnostics=manifest_diagnostics,
        active_execution_phase=active_execution_phase,
        phase_order=phase_order,
    )
    result = {
        "schema_version": SUMMARY_SCHEMA_VERSION,
        "campaign_id": context.campaign_id,
        "manifest_exists": manifest is not None,
        "current_dependency_fingerprint": current_fingerprint,
        "recorded_dependency_fingerprint": (
            manifest.get("dependency_fingerprint") if manifest is not None else None
        ),
        "states": _aggregate_states(records),
        "campaign_summary": campaign_summary,
        "campaign_verdict": campaign_summary["verdict"],
        "artifacts": records,
        "manifest_diagnostics": manifest_diagnostics,
        "advisories": advisories,
    }
    if active_execution_phase is not None:
        result["active_execution_phase"] = active_execution_phase
    if "phase10g" in campaign_summary:
        result["phase_verdict"] = campaign_summary["phase10g"]["verdict"]
        result["phase_outcome"] = campaign_summary["phase10g"]
    elif "active_phase" in campaign_summary:
        result["phase_verdict"] = campaign_summary["active_phase"]["verdict"]
        result["phase_outcome"] = campaign_summary["active_phase"]
    return result


def verify_production_campaign(
    context: ProductionContext,
    *,
    current_runtime: Mapping[str, Any] | None = None,
    update_manifest: bool = True,
    execution_phase: str | None = None,
) -> dict[str, Any]:
    active_execution_phase = _validate_optional_execution_phase(execution_phase)
    summary = audit_production_campaign(
        context,
        current_runtime=current_runtime,
        execution_phase=active_execution_phase,
    )
    manifest = _load_manifest(context)
    if manifest is None:
        return summary
    previous, _ = _manifest_artifact_index(context, manifest)
    manifest_diagnostics = list(summary.get("manifest_diagnostics", []))
    verified = []
    for audited in summary["artifacts"]:
        old = previous.get(audited["artifact_id"])
        if old is None:
            verified.append(dict(audited))
            continue
        item = dict(audited)
        item["disposition"] = _classify_audited_record(item)
        verified.append(item)
        old["freshness"] = audited["freshness"]
        old["validation"] = audited["validation"]
        old["review"] = audited["review"]
        old["review_binding_status"] = audited["review_binding_status"]
    summary["artifacts"] = verified
    summary["states"] = _aggregate_states(verified)
    summary["campaign_summary"] = _campaign_summary(
        verified,
        manifest_diagnostics=manifest_diagnostics,
        active_execution_phase=active_execution_phase,
        phase_order=context.request.get("phase_order"),
    )
    summary["campaign_verdict"] = summary["campaign_summary"]["verdict"]
    if "phase10g" in summary["campaign_summary"]:
        summary["phase_verdict"] = summary["campaign_summary"]["phase10g"][
            "verdict"
        ]
        summary["phase_outcome"] = summary["campaign_summary"]["phase10g"]
    elif "active_phase" in summary["campaign_summary"]:
        summary["phase_verdict"] = summary["campaign_summary"]["active_phase"][
            "verdict"
        ]
        summary["phase_outcome"] = summary["campaign_summary"]["active_phase"]
    if update_manifest and not manifest_diagnostics:
        manifest["states"] = _aggregate_states(manifest["artifacts"])
        manifest["campaign_summary"] = summary["campaign_summary"]
        manifest["advisories"] = summary["advisories"]
        manifest["verified_at"] = dt.datetime.now(dt.UTC).isoformat()
        _write_json(context.manifest_path, manifest)
    return summary


def production_markdown_report(summary: Mapping[str, Any], context: ProductionContext) -> str:
    states = summary["states"]
    campaign = summary.get("campaign_summary", {})
    lines = [
        f"# CybSim book figure report: {context.campaign_id}",
        "",
        f"- Request: `{str(context.request_path.relative_to(context.book_root)).replace(chr(92), '/')}`",
        f"- Manifest: `{str(context.manifest_path.relative_to(context.book_root)).replace(chr(92), '/')}`",
        f"- Freshness: `{states['freshness']}`",
        f"- Validation: `{states['validation']}`",
        f"- Review: `{states['review']}`",
        f"- Campaign verdict: `{summary.get('campaign_verdict', campaign.get('verdict', 'not_computed'))}`",
        f"- Requests audited: `{campaign.get('total_requests', len(summary.get('artifacts', [])))}`",
        f"- Manual raws: `{campaign.get('raws_present', 0)}/{campaign.get('raws_required', 0)}` present; `{campaign.get('raws_hash_valid', 0)}` hash-valid",
        f"- Incomplete editorial handoffs: `{campaign.get('incomplete_handoffs', 0)}`",
        f"- Manifest evidence diagnostics: `{campaign.get('manifest_diagnostic_count', 0)}`",
        "",
        "Technical validation and author review are independent.",
        "",
        "## Artifacts",
        "",
    ]
    phase_outcome = summary.get("phase_outcome")
    if isinstance(phase_outcome, Mapping):
        lines[9:9] = [
            f"- Active phase: `{phase_outcome['phase']}`",
            f"- Phase verdict: `{phase_outcome['verdict']}`",
            f"- Phase state: `{phase_outcome['state']}`",
            f"- Review gate: `{phase_outcome['review_gate']}`",
        ]
    for item in summary["artifacts"]:
        lines.append(
            f"- `{item['artifact_id']}`: freshness `{item['freshness']}`, "
            f"validation `{item['validation']}`, review `{item['review']}`, "
            f"disposition `{item.get('disposition', 'not_computed')}`."
        )
    return "\n".join(lines) + "\n"


def write_production_report(
    context: ProductionContext,
    *,
    json_path: Path,
    markdown_path: Path,
    current_runtime: Mapping[str, Any] | None = None,
    update_manifest: bool = True,
    execution_phase: str | None = None,
) -> dict[str, Any]:
    summary = verify_production_campaign(
        context,
        current_runtime=current_runtime,
        update_manifest=update_manifest,
        execution_phase=execution_phase,
    )
    _write_json(json_path, summary)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(production_markdown_report(summary, context), encoding="utf-8")
    return summary


def prepopulate_author_decisions(
    backlog_path: Path,
    *,
    book_root: Path,
    resolved_requirement_ids: Sequence[str] = (),
    cybsim_root: Path | None = None,
    dependency_registry_path: Path | None = None,
) -> dict[str, Any]:
    """Import backlog facts into a compact, non-executable author package."""

    payload = json.loads(backlog_path.read_text(encoding="utf-8"))
    records = payload.get("records")
    if not isinstance(records, list):
        raise FigureRequestError("Phase 10G backlog records must be a list")
    resolved = set(resolved_requirement_ids)
    registry_by_label: dict[str, Mapping[str, Any]] = {}
    if dependency_registry_path is not None:
        registry_payload = json.loads(dependency_registry_path.read_text(encoding="utf-8"))
        registry_records = registry_payload.get("records")
        if not isinstance(registry_records, list):
            raise FigureRequestError("Figure dependency registry records must be a list")
        registry_by_label = {
            str(item["reader_reserve_id"]): item
            for item in registry_records
            if isinstance(item, Mapping) and item.get("reader_reserve_id")
        }
    decisions = []
    for record in records:
        requirement_id = str(record["requirement_id"])
        if requirement_id in resolved:
            continue
        source_owner = _validate_relative_path(record["source_owner"], label="backlog source_owner")
        owner_path = _owned_path(book_root, source_owner, label="backlog source owner")
        label = str(record["label"])
        caption = str(record["caption"]).replace("\n", " ").strip()
        result_browser = "result-variable browser" in caption.casefold()
        kind = "omedit_capture" if record["kind"] == "OMEDIT_ICON_OR_DIAGRAM" or result_browser else "scientific_plot"
        unresolved = (
            ["capture.targets", "capture.view", "capture.navigation", "capture.keep_visible"]
            if kind == "omedit_capture"
            else ["source.model_class", "series"]
        )
        imported_capture = None
        live_cybsim = None
        registry = registry_by_label.get(label)
        if kind == "omedit_capture" and registry is not None:
            views = registry.get("requested_views", [])
            targets: list[str] = []
            view_names: list[str] = []
            source_paths: set[str] = set()
            for view in views if isinstance(views, list) else []:
                if not isinstance(view, Mapping):
                    continue
                if view.get("view"):
                    view_names.append(str(view["view"]))
                if view.get("class_or_package"):
                    targets.append(str(view["class_or_package"]))
                targets.extend(str(item) for item in view.get("classes_or_packages", []) or [])
                if view.get("source_path"):
                    source_paths.add(str(view["source_path"]).replace("\\", "/"))
                for path_value in (view.get("source_files_and_sha256") or {}):
                    source_paths.add(str(path_value).replace("\\", "/"))
            keep_visible = [str(item) for item in registry.get("required_visible_elements", [])]
            if targets and view_names and keep_visible:
                imported_capture = {
                    "targets": list(dict.fromkeys(targets)),
                    "view": view_names[0] if len(set(view_names)) == 1 else "Composite",
                    "requested_views": list(dict.fromkeys(view_names)),
                    "keep_visible": keep_visible,
                    "source_registry": registry.get("semantic_id"),
                }
                unresolved = ["capture.navigation"]
            if cybsim_root is not None:
                source_evidence = []
                for relative in sorted(source_paths):
                    normalized_relative = _validate_relative_path(
                        relative, label="dependency registry source path"
                    )
                    source_path = _owned_path(
                        cybsim_root, normalized_relative, label="live CybSim source"
                    )
                    source_evidence.append(
                        {
                            "path": normalized_relative,
                            "exists": source_path.is_file(),
                            "sha256": sha256_file(source_path) if source_path.is_file() else None,
                        }
                    )
                live_cybsim = {
                    "targets": imported_capture["targets"] if imported_capture else targets,
                    "source_files": source_evidence,
                    "authority": "current_live_source",
                }
        current_line = None
        label_present = False
        if owner_path.is_file():
            for line_number, line in enumerate(owner_path.read_text(encoding="utf-8").splitlines(), 1):
                if label in line:
                    current_line = line_number
                    label_present = True
                    break
        prepopulated: dict[str, Any] = {
            "id": label.removeprefix("fig:").replace(":", "-").replace("_", "-").lower(),
            "kind": kind,
            "objective": caption,
            "target": {"chapter": source_owner, "label": label},
        }
        if imported_capture is not None:
            prepopulated["capture"] = imported_capture
        decision: dict[str, Any] = {
                "requirement_id": requirement_id,
                "prepopulated": prepopulated,
                "live_latex": {"label_present": label_present, "line": current_line},
                "unresolved_author_fields": unresolved,
        }
        if live_cybsim is not None:
            decision["live_cybsim"] = live_cybsim
        decisions.append(decision)
    return {
        "schema_version": "cybsim-book-figure-author-decisions-v1",
        "source_backlog": str(backlog_path.relative_to(book_root)).replace("\\", "/"),
        "source_dependency_registry": (
            str(dependency_registry_path.relative_to(book_root)).replace("\\", "/")
            if dependency_registry_path is not None
            else None
        ),
        "resolved_requirement_ids": sorted(resolved),
        "decision_count": len(decisions),
        "decisions": decisions,
        "executable_request": False,
        "next_step": "Author resolves only listed fields; tooling then emits a v1 request and prepare capture sheet.",
    }


__all__ = [
    "BOOK_LAYOUTS",
    "CAPTURE_SHEET_SCHEMA_VERSION",
    "EXECUTION_EVIDENCE_SCHEMA_VERSION",
    "FigureRequestError",
    "LAYOUT_PROFILES",
    "MANIFEST_SCHEMA_VERSION",
    "NormalizedPlotData",
    "ProductionContext",
    "REQUEST_SCHEMA_VERSION",
    "REVIEW_SCHEMA_VERSION",
    "SUMMARY_SCHEMA_VERSION",
    "audit_production_campaign",
    "build_production_campaign",
    "capture_sheet_payload",
    "create_production_context",
    "derive_artifact_paths",
    "layout_metrics",
    "load_figure_request",
    "normalize_plot_data",
    "prepopulate_author_decisions",
    "prepare_capture_sheet",
    "read_normalized_csv",
    "render_scientific_plot",
    "sha256_file",
    "verify_production_campaign",
    "write_normalized_csv",
    "write_production_report",
]

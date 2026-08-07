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
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Mapping, Sequence

import numpy as np


REQUEST_SCHEMA_VERSION = "cybsim-book-figure-request-v1"
CAPTURE_SHEET_SCHEMA_VERSION = "cybsim-book-capture-sheet-v1"
MANIFEST_SCHEMA_VERSION = "cybsim-book-figure-manifest-v1"
SUMMARY_SCHEMA_VERSION = "cybsim-book-figure-verification-v1"
REVIEW_SCHEMA_VERSION = "cybsim-book-figure-review-v1"

REQUEST_KINDS = frozenset({"scientific_plot", "omedit_capture"})
REVIEW_VALUES = frozenset({"author_review_required", "approved", "rejected"})
FRESHNESS_VALUES = frozenset({"current", "stale", "missing"})
VALIDATION_VALUES = frozenset({"pass", "invalid", "not_run"})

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
}

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_MODEL_NAME_RE = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+$")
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
_FIXED_PLOT_DATE = dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc)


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


def _default_profile(artifact: Mapping[str, Any]) -> str:
    if artifact["kind"] == "scientific_plot":
        plot = artifact.get("plot", {})
        return "scientific_compact" if plot.get("layout") == "dual_y" else "scientific_standard"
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


def _validate_capture_acquisition(value: Any, *, label: str) -> dict[str, Any]:
    acquisition = _require_mapping(value, label=label)
    _reject_unknown(
        acquisition,
        {"id", "targets", "view", "dialog_context", "navigation", "keep_visible"},
        label=label,
    )
    acquisition_id = _validate_slug(acquisition.get("id"), label=f"{label}.id")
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
    if dialog_context == "SPECIALIZED_INSTANCE_DIALOG" and not {
        "carrier_class",
        "instance",
    }.issubset(roles):
        raise FigureRequestError(
            f"{label} specialized instance dialog requires carrier_class and instance targets"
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
    return normalized


def _validate_capture_composition(
    value: Any, *, acquisition_ids: set[str], label: str
) -> dict[str, Any]:
    composition = _require_mapping(value, label=label)
    _reject_unknown(
        composition,
        {"layout", "columns", "panels", "groups", "add_target_labels"},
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
            },
            label=panel_label,
        )
        acquisition_id = _validate_slug(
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
            _validate_slug(item, label=f"{group_label}.acquisition_ids[{item_index}]")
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
    return {
        "layout": "grid",
        "columns": columns,
        "panels": normalized_panels,
        "groups": normalized_groups,
        "add_target_labels": bool(composition.get("add_target_labels", True)),
    }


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
        return {
            "acquisitions": normalized_acquisitions,
            "composition": _validate_capture_composition(
                capture.get("composition"), acquisition_ids=set(ids), label=f"{label}.composition"
            ),
        }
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
        {"schema_version", "campaign_id", "book_layout", "description", "artifacts"},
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
        if "layout_profile" in artifact:
            item["layout_profile"] = artifact["layout_profile"]
        if "layout" in artifact:
            item["layout"] = artifact["layout"]
        if kind == "omedit_capture":
            if any(key in artifact for key in ("source", "series", "plot")):
                raise FigureRequestError(f"{label} mixes OMEdit and scientific fields")
            item["capture"] = _validate_capture(artifact.get("capture"), label=f"{label}.capture")
        else:
            if "capture" in artifact:
                raise FigureRequestError(f"{label} mixes scientific and OMEdit fields")
            item.update({key: artifact.get(key) for key in ("source", "series", "plot")})
            _validate_scientific(item, label=label)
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
    columns = int(artifact["capture"]["composition"]["columns"])
    span = int(panel["column_span"])
    aspect = float(panel["aspect_ratio"])
    tile_fraction = float(artifact["layout"]["width_fraction"]) * span / columns
    text_width_inches = plate["latex_text_width_inches"]
    inclusion_width = text_width_inches * tile_fraction
    inclusion_height = inclusion_width / aspect
    minimum_dpi = plate["minimum_effective_dpi"]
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
        "minimum_native_pixel_width": math.ceil(inclusion_width * minimum_dpi - 1e-12),
        "minimum_native_pixel_height": math.ceil(inclusion_height * minimum_dpi - 1e-12),
    }


def _legacy_aspect_ratio(view: str) -> float:
    lowered = view.casefold()
    if "browser" in lowered:
        return 0.75
    if "text" in lowered:
        return 1.3
    if "icon" == lowered:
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


def derive_artifact_paths(context: ProductionContext, artifact: Mapping[str, Any]) -> dict[str, Any]:
    campaign = context.campaign_id
    artifact_id = str(artifact["id"])
    generated = f"latex/figures/generated/{campaign}"
    if artifact["kind"] == "omedit_capture":
        raw_paths = derive_acquisition_paths(context, artifact)
        paths: dict[str, Any] = {"publication": f"{generated}/{artifact_id}.png"}
        if "acquisitions" in artifact["capture"]:
            paths["raws"] = {item["acquisition_id"]: item["raw"] for item in raw_paths}
        else:
            paths["raw"] = raw_paths[0]["raw"]
    else:
        paths = {
            "publication": f"{generated}/{artifact_id}.pdf",
            "review": f"{generated}/{artifact_id}_review.png",
            "normalized_data": f"figures/data/{campaign}/{artifact_id}.csv",
        }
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
    """Compose declared native raws without cropping, fabricating, or upscaling.

    The v1 acquisition contract fixes a deterministic grid and tile aspect for
    planning. Execution fits each complete raw inside its tile and pads with a
    white background. Later semantic cropping, if explicitly approved, remains
    a separate provenance-recorded transformation.
    """

    try:
        from PIL import Image
    except Exception as exc:  # pragma: no cover - available in om_env
        raise FigureRequestError("Pillow is required for raster composition") from exc

    composition_spec = artifact["capture"]["composition"]
    entries = _capture_entries(artifact)
    plate_metrics = layout_metrics(context.request, artifact)
    plate_width = int(plate_metrics["minimum_native_pixel_width"])
    columns = int(composition_spec["columns"])
    column_edges = [round(index * plate_width / columns) for index in range(columns + 1)]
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
        metrics = acquisition_layout_metrics(context.request, artifact, panel_spec)
        if (
            source_width < metrics["minimum_native_pixel_width"]
            or source_height < metrics["minimum_native_pixel_height"]
        ):
            raise FigureRequestError(
                f"{artifact['id']}/{acquisition_id} is {source_width}x{source_height}px "
                f"but requires at least {metrics['minimum_native_pixel_width']}x"
                f"{metrics['minimum_native_pixel_height']}px for its publication tile; "
                "upscaling is prohibited"
            )
        first_column = int(panel_spec["column"]) - 1
        last_column = first_column + int(panel_spec["column_span"])
        tile_width = column_edges[last_column] - column_edges[first_column]
        tile_height = math.ceil(tile_width / float(panel_spec["aspect_ratio"]) - 1e-12)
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
                "row": row,
                "column_start": first_column,
                "column_end": last_column,
                "tile_width": tile_width,
                "tile_height": tile_height,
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
                "capture_date": None,
            }
        )

    rows = sorted(row_heights)
    row_offsets: dict[int, int] = {}
    plate_height = 0
    for row in rows:
        row_offsets[row] = plate_height
        plate_height += row_heights[row]
    canvas = Image.new("RGB", (plate_width, plate_height), "white")
    transformations: list[dict[str, Any]] = []
    for item in prepared:
        with Image.open(item["raw_path"]) as source:
            image = source.convert("RGB")
            scale = min(
                item["tile_width"] / item["source_width"],
                item["tile_height"] / item["source_height"],
                1.0,
            )
            resized_width = max(1, math.floor(item["source_width"] * scale + 1e-12))
            resized_height = max(1, math.floor(item["source_height"] * scale + 1e-12))
            if (resized_width, resized_height) != image.size:
                image = image.resize((resized_width, resized_height), Image.Resampling.LANCZOS)
            tile_x = column_edges[item["column_start"]]
            tile_y = row_offsets[item["row"]]
            paste_x = tile_x + (item["tile_width"] - resized_width) // 2
            paste_y = tile_y + (item["tile_height"] - resized_height) // 2
            canvas.paste(image, (paste_x, paste_y))
        transformations.append(
            {
                "acquisition_id": item["acquisition_id"],
                "type": "fit_complete_raw_with_white_padding",
                "source_dimensions": [item["source_width"], item["source_height"]],
                "resized_dimensions": [resized_width, resized_height],
                "tile_rectangle": [
                    column_edges[item["column_start"]],
                    row_offsets[item["row"]],
                    item["tile_width"],
                    item["tile_height"],
                ],
                "paste_origin": [paste_x, paste_y],
                "cropped": False,
                "upscaled": False,
            }
        )
    publication = _owned_path(context.book_root, paths["publication"], label="manual publication")
    publication.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(publication, format="PNG", optimize=False, compress_level=9)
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
                width, height = _png_dimensions(raw_path)
                effective_width_dpi = width / metrics["inclusion_width_inches"]
                effective_height_dpi = height / metrics["inclusion_height_inches"]
                observed = {
                    "pixel_width": width,
                    "pixel_height": height,
                    "sha256": sha256_file(raw_path),
                    "effective_width_dpi": effective_width_dpi,
                    "effective_height_dpi": effective_height_dpi,
                    "effective_dpi": min(effective_width_dpi, effective_height_dpi),
                }
                if width < metrics["minimum_native_pixel_width"]:
                    warnings.append(
                        "INSUFFICIENT_NATIVE_WIDTH: capture is below the calculated 300 dpi "
                        "tile-width requirement; recapture at native resolution. "
                        "Upscaling is prohibited."
                    )
                if height < metrics["minimum_native_pixel_height"]:
                    warnings.append(
                        "INSUFFICIENT_NATIVE_HEIGHT: capture is below the calculated 300 dpi "
                        "tile-height requirement; recapture at native resolution. "
                        "Upscaling is prohibited."
                    )
            targets = acquisition["targets"]
            unresolved = _capture_unresolved_inputs(targets)
            capture = {
                "artifact_id": artifact["id"],
                "acquisition_id": acquisition_id,
                "status": "blocked_author_input" if unresolved else "ready",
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
                "composition": composition,
                "composition_spec_sha256": fingerprint(composition),
                "publication_processing": [
                    "Preserve every raw acquisition unchanged as evidence.",
                    "Apply only deterministic crop/normalization recorded in provenance.",
                    "Compose the publication plate from the declared grid and panel metadata.",
                    "Add declared panel letters, headings, and fully qualified target labels deterministically.",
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
        "ready_raw_count": sum(item["status"] == "ready" for item in captures),
        "blocked_raw_count": sum(item["status"] != "ready" for item in captures),
        "artifacts": artifact_groups,
        "captures": captures,
    }


def capture_sheet_markdown(payload: Mapping[str, Any]) -> str:
    lines = [
        f"# Capture sheet: {payload['campaign_id']}",
        "",
        "Computer Use is optional. Capture real OMEdit views manually when needed; never fabricate GUI evidence.",
        "Capture each raw view independently. The tooling composes declared publication plates deterministically; do not arrange unrelated OMEdit windows in ShareX.",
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
                f"- Acquisition status: `{artifact['capture_status']}`",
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
                    f"- Status: `{item['status']}`",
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


def prepare_capture_sheet(context: ProductionContext) -> dict[str, Any]:
    payload = capture_sheet_payload(context)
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
    figure_size = [float(base_size[0]), float(base_size[1]) * panel_count]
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
            panel_count,
            1,
            figsize=figure_size,
            sharex=True,
            constrained_layout=True,
        )
        axes = [axes_value] if panel_count == 1 else list(np.ravel(axes_value))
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
        axes[-1].set_xscale(artifact["plot"]["time_scale"])
        axes[-1].set_xlabel(
            f"{artifact['plot']['time_label']} ({artifact['plot']['time_unit']})"
        )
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


def _review_states(context: ProductionContext) -> dict[str, str]:
    states = {item["id"]: "author_review_required" for item in context.request["artifacts"]}
    path = context.review_evidence_path
    if not path.is_file():
        return states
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
    decisions = review.get("decisions")
    if not isinstance(decisions, list):
        raise FigureRequestError("Review evidence decisions must be a list")
    for index, value in enumerate(decisions):
        item = _require_mapping(value, label=f"review decisions[{index}]")
        _reject_unknown(item, {"artifact_id", "state", "note"}, label=f"review decisions[{index}]")
        artifact_id = _require_nonempty_string(
            item.get("artifact_id"), label=f"review decisions[{index}].artifact_id"
        )
        state = item.get("state")
        if artifact_id not in states or state not in {"approved", "rejected"}:
            raise FigureRequestError(f"Invalid review decision for {artifact_id!r}: {state!r}")
        states[artifact_id] = str(state)
    return states


def _dependency_record(context: ProductionContext) -> dict[str, Any]:
    sources = []
    raw = []
    normalized_data = []
    for artifact in context.request["artifacts"]:
        paths = derive_artifact_paths(context, artifact)
        if artifact["kind"] == "scientific_plot":
            for relative in artifact["source"]["source_paths"]:
                path = _owned_path(context.cybsim_root, relative, label="CybSim source")
                sources.append(
                    {"path": relative, "sha256": sha256_file(path) if path.is_file() else None}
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
        else:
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
    generator_paths = [Path(__file__).resolve(), Path(__file__).with_name("cybsim_book_figures.py")]
    return {
        "request": {
            "path": str(context.request_path.relative_to(context.book_root)).replace("\\", "/"),
            "sha256": sha256_file(context.request_path),
        },
        "generator": [
            {
                "path": str(path.relative_to(context.pyx_root)).replace("\\", "/"),
                "sha256": sha256_file(path),
            }
            for path in generator_paths
            if path.is_file()
        ],
        "cybsim_sources": sorted(sources, key=lambda item: item["path"]),
        "manual_raw": raw,
        "normalized_data": normalized_data,
    }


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


def build_production_campaign(
    context: ProductionContext,
    *,
    plot_data: Mapping[str, NormalizedPlotData] | None = None,
    runtime_provenance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build outputs and a generated manifest from observed evidence.

    Scientific data are supplied by a runtime adapter in display units.  The
    request never owns transient result paths or validation state.
    """

    plot_data = dict(plot_data or {})
    review_states = _review_states(context)
    artifacts = []
    for artifact in context.request["artifacts"]:
        paths = derive_artifact_paths(context, artifact)
        metrics = layout_metrics(context.request, artifact)
        checks: list[dict[str, Any]] = []
        capture_provenance = None
        if artifact["kind"] == "omedit_capture":
            if "acquisitions" in artifact["capture"]:
                publication, raw_records, transformations = _compose_manual_plate(
                    context, artifact, paths
                )
                publication_hash = sha256_file(publication)
                checks.extend(
                    [
                        {"check": "all_raws_preserved", "pass": True},
                        {"check": "per_tile_native_dimensions", "pass": True},
                        {
                            "check": "no_upscale_composition",
                            "pass": all(not item["upscaled"] for item in transformations),
                        },
                        {
                            "check": "deterministic_composition_spec",
                            "pass": bool(fingerprint(artifact["capture"]["composition"])),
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
                                artifact["capture"]["composition"]
                            ),
                            "panels": transformations,
                            "upscaled": False,
                            "semantic_content_altered": False,
                        },
                    },
                    "acquisitions": artifact["capture"]["acquisitions"],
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
        else:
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
        validation = "pass" if checks and all(bool(item["pass"]) for item in checks) else "invalid"
        artifacts.append(
            {
                "artifact_id": artifact["id"],
                "kind": artifact["kind"],
                "objective": artifact["objective"],
                "target": artifact["target"],
                "layout": metrics,
                "paths": paths,
                "freshness": "current",
                "validation": validation,
                "review": review_states[artifact["id"]],
                "outputs": outputs,
                "validation_results": checks,
                "capture_provenance": capture_provenance,
            }
        )
    dependency = _dependency_record(context)
    runtime = _runtime_record(runtime_provenance)
    manifest = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "campaign_id": context.campaign_id,
        "specification_path": str(context.request_path.relative_to(context.book_root)).replace("\\", "/"),
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "dependency_record": dependency,
        "dependency_fingerprint": fingerprint(dependency),
        "runtime": runtime,
        "artifacts": artifacts,
        "states": _aggregate_states(artifacts),
        "advisories": [],
    }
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


def audit_production_campaign(
    context: ProductionContext,
    *,
    current_runtime: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    manifest = _load_manifest(context)
    review_states = _review_states(context)
    if manifest is None:
        records = [
            {
                "artifact_id": item["id"],
                "kind": item["kind"],
                "freshness": "missing",
                "validation": "not_run",
                "review": review_states[item["id"]],
                "outputs": [],
            }
            for item in context.request["artifacts"]
        ]
        return {
            "schema_version": SUMMARY_SCHEMA_VERSION,
            "campaign_id": context.campaign_id,
            "manifest_exists": False,
            "states": _aggregate_states(records),
            "artifacts": records,
            "advisories": [],
        }
    current_dependency = _dependency_record(context)
    current_fingerprint = fingerprint(current_dependency)
    dependency_changed = current_fingerprint != manifest.get("dependency_fingerprint")
    previous = {item["artifact_id"]: item for item in manifest.get("artifacts", [])}
    records = []
    for artifact in context.request["artifacts"]:
        old = previous.get(artifact["id"], {})
        audited_outputs = []
        missing = False
        mismatch = False
        for output in old.get("outputs", []):
            path = _owned_path(context.book_root, output["path"], label="manifest output")
            exists = path.is_file()
            actual = sha256_file(path) if exists else None
            matches = bool(exists and output.get("sha256") == actual)
            missing = missing or not exists
            mismatch = mismatch or bool(exists and not matches)
            audited_outputs.append(
                {
                    "path": output["path"],
                    "exists": exists,
                    "recorded_sha256": output.get("sha256"),
                    "actual_sha256": actual,
                    "checksum_match": matches if exists else None,
                }
            )
        freshness = "missing" if missing or not old else "stale" if dependency_changed or mismatch else "current"
        validation = "not_run" if freshness == "missing" else "invalid" if mismatch else str(old.get("validation", "not_run"))
        records.append(
            {
                "artifact_id": artifact["id"],
                "kind": artifact["kind"],
                "freshness": freshness,
                "validation": validation,
                "review": review_states[artifact["id"]],
                "dependency_changed": dependency_changed,
                "checksum_mismatch": mismatch,
                "outputs": audited_outputs,
            }
        )
    advisories = []
    current = _runtime_record(current_runtime)
    generated = manifest.get("runtime", {})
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
    return {
        "schema_version": SUMMARY_SCHEMA_VERSION,
        "campaign_id": context.campaign_id,
        "manifest_exists": True,
        "current_dependency_fingerprint": current_fingerprint,
        "recorded_dependency_fingerprint": manifest.get("dependency_fingerprint"),
        "states": _aggregate_states(records),
        "artifacts": records,
        "advisories": advisories,
    }


def verify_production_campaign(
    context: ProductionContext,
    *,
    current_runtime: Mapping[str, Any] | None = None,
    update_manifest: bool = True,
) -> dict[str, Any]:
    summary = audit_production_campaign(context, current_runtime=current_runtime)
    manifest = _load_manifest(context)
    if manifest is None:
        return summary
    previous = {item["artifact_id"]: item for item in manifest["artifacts"]}
    verified = []
    for audited in summary["artifacts"]:
        old = previous[audited["artifact_id"]]
        checks = list(old.get("validation_results", []))
        no_missing = audited["freshness"] != "missing"
        validation = (
            "not_run"
            if not no_missing
            else "pass"
            if not audited["checksum_mismatch"] and checks and all(bool(item.get("pass")) for item in checks)
            else "invalid"
        )
        item = dict(audited)
        item["validation"] = validation
        item["validation_results"] = checks
        verified.append(item)
        old["freshness"] = audited["freshness"]
        old["validation"] = validation
        old["review"] = audited["review"]
    summary["artifacts"] = verified
    summary["states"] = _aggregate_states(verified)
    if update_manifest:
        manifest["states"] = summary["states"]
        manifest["advisories"] = summary["advisories"]
        manifest["verified_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        _write_json(context.manifest_path, manifest)
    return summary


def production_markdown_report(summary: Mapping[str, Any], context: ProductionContext) -> str:
    states = summary["states"]
    lines = [
        f"# CybSim book figure report: {context.campaign_id}",
        "",
        f"- Request: `{str(context.request_path.relative_to(context.book_root)).replace(chr(92), '/')}`",
        f"- Manifest: `{str(context.manifest_path.relative_to(context.book_root)).replace(chr(92), '/')}`",
        f"- Freshness: `{states['freshness']}`",
        f"- Validation: `{states['validation']}`",
        f"- Review: `{states['review']}`",
        "",
        "Technical validation and author review are independent.",
        "",
        "## Artifacts",
        "",
    ]
    for item in summary["artifacts"]:
        lines.append(
            f"- `{item['artifact_id']}`: freshness `{item['freshness']}`, "
            f"validation `{item['validation']}`, review `{item['review']}`."
        )
    return "\n".join(lines) + "\n"


def write_production_report(
    context: ProductionContext,
    *,
    json_path: Path,
    markdown_path: Path,
    current_runtime: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    summary = verify_production_campaign(
        context, current_runtime=current_runtime, update_manifest=True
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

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
    view = str(capture["view"]).casefold()
    if view == "text":
        return "source_context"
    if view == "icon" and len(capture["targets"]) == 1:
        return "single_icon"
    if "browser" in view:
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


def _validate_capture(value: Any, *, label: str) -> dict[str, Any]:
    capture = _require_mapping(value, label=label)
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


def derive_artifact_paths(context: ProductionContext, artifact: Mapping[str, Any]) -> dict[str, str]:
    campaign = context.campaign_id
    artifact_id = str(artifact["id"])
    generated = f"latex/figures/generated/{campaign}"
    if artifact["kind"] == "omedit_capture":
        paths = {
            "raw": f"latex/figures/manual-input/{campaign}/{artifact_id}_raw.png",
            "publication": f"{generated}/{artifact_id}.png",
        }
    else:
        paths = {
            "publication": f"{generated}/{artifact_id}.pdf",
            "review": f"{generated}/{artifact_id}_review.png",
            "normalized_data": f"figures/data/{campaign}/{artifact_id}.csv",
        }
    for role, relative in paths.items():
        _owned_path(context.book_root, relative, label=f"{artifact_id}.{role}")
    if "raw" in paths and PurePosixPath(paths["raw"]).parts[:3] == PurePosixPath(
        paths["publication"]
    ).parts[:3]:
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


def capture_sheet_payload(context: ProductionContext) -> dict[str, Any]:
    captures = []
    for artifact in context.request["artifacts"]:
        if artifact["kind"] != "omedit_capture":
            continue
        paths = derive_artifact_paths(context, artifact)
        metrics = layout_metrics(context.request, artifact)
        raw_path = _owned_path(context.book_root, paths["raw"], label="capture raw")
        observed = None
        warnings: list[str] = []
        if raw_path.is_file():
            width, height = _png_dimensions(raw_path)
            effective_dpi = width / metrics["inclusion_width_inches"]
            observed = {
                "pixel_width": width,
                "pixel_height": height,
                "sha256": sha256_file(raw_path),
                "effective_dpi": effective_dpi,
            }
            if width < metrics["minimum_native_pixel_width"]:
                warnings.append(
                    "INSUFFICIENT_NATIVE_WIDTH: capture is below the calculated 300 dpi "
                    "minimum; recapture at native resolution. Upscaling is prohibited."
                )
        captures.append(
            {
                "artifact_id": artifact["id"],
                "objective": artifact["objective"],
                "target": artifact["capture"]["targets"],
                "view": artifact["capture"]["view"],
                "navigation": artifact["capture"]["navigation"],
                "keep_visible": artifact["capture"]["keep_visible"],
                "raw_filename": PurePosixPath(paths["raw"]).name,
                "raw_repository_path": paths["raw"],
                "manual_input_directory": str(PurePosixPath(paths["raw"]).parent),
                "publication_repository_path": paths["publication"],
                "layout": metrics,
                "guidance": [
                    "Capture at native resolution.",
                    "Do not upscale.",
                    "Preserve useful surrounding OMEdit class and navigation context.",
                    "Do not include unrelated desktop or private content.",
                ],
                "observed_raw": observed,
                "warnings": warnings,
            }
        )
    return {
        "schema_version": CAPTURE_SHEET_SCHEMA_VERSION,
        "campaign_id": context.campaign_id,
        "request_path": str(context.request_path.relative_to(context.book_root)).replace("\\", "/"),
        "manual_input_root": f"latex/figures/manual-input/{context.campaign_id}",
        "capture_method": "author_assisted_manual_omedit",
        "computer_use_required": False,
        "captures": captures,
    }


def capture_sheet_markdown(payload: Mapping[str, Any]) -> str:
    lines = [
        f"# Capture sheet: {payload['campaign_id']}",
        "",
        "Computer Use is optional. Capture real OMEdit views manually when needed; never fabricate GUI evidence.",
        "",
    ]
    captures = payload.get("captures", [])
    if not captures:
        lines.append("No manual captures are declared.")
    for item in captures:
        layout = item["layout"]
        lines.extend(
            [
                f"## `{item['artifact_id']}`",
                "",
                f"- Objective: {item['objective']}",
                f"- Target: `{'; '.join(item['target'])}`",
                f"- OMEdit view: `{item['view']}`",
                f"- Raw filename: `{item['raw_filename']}`",
                f"- Directory: `{item['manual_input_directory']}`",
                f"- Layout profile: `{layout['layout_profile']}` at `{layout['width_fraction']:.6g}\\textwidth`",
                f"- Minimum native width: `{layout['minimum_native_pixel_width']} px` for `{layout['minimum_effective_dpi']:.0f} dpi`",
                "- Navigation:",
            ]
        )
        lines.extend(f"  {index}. {step}" for index, step in enumerate(item["navigation"], 1))
        lines.append("- Keep visible:")
        lines.extend(f"  - {value}" for value in item["keep_visible"])
        lines.append("- Guidance: native resolution, no upscale, preserve useful context.")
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
            raw_path = _owned_path(context.book_root, paths["raw"], label="manual raw")
            raw.append(
                {
                    "artifact_id": artifact["id"],
                    "path": paths["raw"],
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

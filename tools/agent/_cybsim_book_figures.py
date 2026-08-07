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
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Callable, Mapping, MutableMapping, Sequence

import numpy as np

from tools.agent._cybsim_common import collect_git_identity, default_git_runner


CAMPAIGN_SCHEMA_VERSION = "cybsim-book-figure-campaign-pilot-v0"
MANIFEST_SCHEMA_VERSION = "cybsim-book-figure-manifest-pilot-v0"
SUMMARY_SCHEMA_VERSION = "cybsim-book-figure-verification-pilot-v0"
CAMPAIGN_ID = "cybsim-book-figures-vertical-pilot"

FRESHNESS_VALUES = frozenset({"current", "stale", "missing"})
VALIDATION_VALUES = frozenset({"pass", "invalid", "not_run"})
REVIEW_VALUES = frozenset(
    {"not_required", "author_review_required", "approved", "rejected"}
)
ARTIFACT_KINDS = frozenset(
    {
        "scientific_plot",
        "modelica_diagram",
        "inherited_text_view",
        "instantiated_icon_view",
        "library_browser",
        "omedit_text_view",
    }
)
NATIVE_KIND_MAP = {
    "scientific-plot": "scientific_plot",
    "modelica-diagram-view": "modelica_diagram",
    "omedit-inherited-text-view": "inherited_text_view",
    "omedit-instantiated-icon-view": "instantiated_icon_view",
    "omedit-library-browser-crop": "library_browser",
    "omedit-application-text-view": "omedit_text_view",
}
COMPILER_FLAGS = "--evaluateStructuralParameters=all -d=evaluateAllParameters"
_ANGLE_TOKEN = re.compile(r"<[^>\r\n]+>")
_FIXED_PLOT_DATE = dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc)


class BookFigureError(ValueError):
    """Raised when the provisional pilot contract cannot be honored safely."""


@dataclass(frozen=True)
class CampaignContext:
    campaign_path: Path
    campaign: Mapping[str, Any]
    pyx_root: Path
    cybsim_root: Path
    simulation_root: Path

    @property
    def book_root(self) -> Path:
        if self.campaign.get("path_basis") == "cybsim-book-root":
            # .../cybsim/figures/campaigns/campaign.json -> .../cybsim
            return self.campaign_path.parents[2]
        return self.simulation_root

    @property
    def manifest_path(self) -> Path:
        return _resolve_owned_path(
            self.campaign["manifest_path"], root=self.book_root, label="manifest_path"
        )


@dataclass(frozen=True)
class PlotData:
    time_s: np.ndarray
    concentration_kg_m3: np.ndarray
    source_rate_kg_s: np.ndarray
    mass_kg: np.ndarray

    @property
    def time_min(self) -> np.ndarray:
        return self.time_s / 60.0

    @property
    def concentration_ug_l(self) -> np.ndarray:
        return self.concentration_kg_m3 * 1.0e6

    @property
    def source_rate_ug_min(self) -> np.ndarray:
        return self.source_rate_kg_s * 6.0e10

    @property
    def mass_ug(self) -> np.ndarray:
        return self.mass_kg * 1.0e9


ControllerFactory = Callable[..., Any]


def _json_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fingerprint(value: Any) -> str:
    return sha256_bytes(_json_bytes(value))


def _contains_parent(path_value: str) -> bool:
    normalized = path_value.replace("\\", "/")
    return ".." in PurePosixPath(normalized).parts


def _is_absolute_any_platform(path_value: str) -> bool:
    return PurePosixPath(path_value).is_absolute() or PureWindowsPath(path_value).is_absolute()


def _validate_relative_path(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BookFigureError(f"{label} must be a non-empty repository-relative path")
    if _ANGLE_TOKEN.search(value):
        raise BookFigureError(f"{label} contains an unresolved angle-bracket token: {value!r}")
    if _is_absolute_any_platform(value) or _contains_parent(value):
        raise BookFigureError(f"{label} must not be absolute or contain '..': {value!r}")
    return value.replace("\\", "/")


def _walk_for_tokens(value: Any, *, location: str = "campaign") -> None:
    if isinstance(value, str) and _ANGLE_TOKEN.search(value):
        raise BookFigureError(
            f"{location} contains an unresolved angle-bracket token: {value!r}"
        )
    if isinstance(value, Mapping):
        for key, item in value.items():
            _walk_for_tokens(item, location=f"{location}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _walk_for_tokens(item, location=f"{location}[{index}]")


def _resolve_owned_path(value: str, *, root: Path, label: str) -> Path:
    relative = _validate_relative_path(value, label=label)
    resolved = (root / relative).resolve(strict=False)
    try:
        resolved.relative_to(root.resolve(strict=False))
    except ValueError as exc:  # defensive even after lexical checks
        raise BookFigureError(f"{label} escapes its repository root: {value!r}") from exc
    return resolved


def _require_mapping(value: Any, *, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise BookFigureError(f"{label} must be a JSON object")
    return value


def _require_number(value: Any, *, label: str, positive: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise BookFigureError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number) or (positive and number <= 0):
        qualifier = "positive and finite" if positive else "finite"
        raise BookFigureError(f"{label} must be {qualifier}")
    return number


def load_campaign(path: str | os.PathLike[str]) -> dict[str, Any]:
    """Load and validate the intentionally provisional vertical-pilot JSON."""

    campaign_path = Path(path).expanduser().resolve(strict=False)
    try:
        payload = json.loads(campaign_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise BookFigureError(f"Campaign JSON does not exist: {campaign_path}") from exc
    except json.JSONDecodeError as exc:
        raise BookFigureError(f"Campaign JSON is invalid: {campaign_path}: {exc}") from exc
    campaign = dict(_require_mapping(payload, label="campaign"))
    _walk_for_tokens(campaign)
    if campaign.get("schema") != CAMPAIGN_SCHEMA_VERSION:
        raise BookFigureError(
            f"schema must be {CAMPAIGN_SCHEMA_VERSION!r}; "
            f"got {campaign.get('schema')!r}"
        )
    if campaign.get("campaign_id") != CAMPAIGN_ID:
        raise BookFigureError(
            f"campaign_id must be {CAMPAIGN_ID!r}; got {campaign.get('campaign_id')!r}"
        )
    if campaign.get("path_basis") != "cybsim-book-root":
        raise BookFigureError("path_basis must be 'cybsim-book-root' for this pilot")
    for key in ("output_root", "data_root", "manifest_path"):
        campaign[key] = _validate_relative_path(campaign.get(key), label=key)
    source = dict(_require_mapping(campaign.get("source"), label="source"))
    if not isinstance(source.get("class"), str) or not source["class"].strip():
        raise BookFigureError("source.class must be a non-empty Modelica class name")
    source["path"] = _validate_relative_path(source.get("path"), label="source.path")
    campaign["source"] = source
    native_simulation = dict(
        _require_mapping(campaign.get("simulation"), label="simulation")
    )
    start_time = _require_number(
        native_simulation.get("start_time_s"), label="simulation.start_time_s"
    )
    stop_time = _require_number(
        native_simulation.get("stop_time_s"), label="simulation.stop_time_s"
    )
    if stop_time <= start_time:
        raise BookFigureError("simulation.stop_time_s must be greater than start_time_s")
    intervals = native_simulation.get("number_of_intervals")
    if isinstance(intervals, bool) or not isinstance(intervals, int) or intervals <= 0:
        raise BookFigureError("simulation.number_of_intervals must be a positive integer")
    if str(native_simulation.get("solver", "")).lower() != "dassl":
        raise BookFigureError("simulation.solver must be 'dassl' for this pilot")
    tolerance = _require_number(
        native_simulation.get("tolerance"), label="simulation.tolerance", positive=True
    )
    layout = dict(_require_mapping(campaign.get("layout"), label="layout"))
    text_width_in = _require_number(
        layout.get("latex_text_width_in"), label="layout.latex_text_width_in", positive=True
    )
    minimum_dpi = _require_number(
        layout.get("minimum_effective_dpi"),
        label="layout.minimum_effective_dpi",
        positive=True,
    )

    artifacts = campaign.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise BookFigureError("artifacts must be a non-empty list")
    normalized_artifacts: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_kinds: set[str] = set()
    for index, raw_artifact in enumerate(artifacts):
        artifact = dict(_require_mapping(raw_artifact, label=f"artifacts[{index}]"))
        artifact_id = artifact.get("id")
        native_kind = artifact.get("kind")
        kind = NATIVE_KIND_MAP.get(str(native_kind))
        if not isinstance(artifact_id, str) or not artifact_id.strip():
            raise BookFigureError(f"artifacts[{index}].id must be non-empty")
        if artifact_id in seen_ids:
            raise BookFigureError(f"duplicate artifact_id: {artifact_id}")
        if kind not in ARTIFACT_KINDS:
            raise BookFigureError(f"unsupported artifact kind for {artifact_id}: {native_kind!r}")
        if kind in seen_kinds:
            raise BookFigureError(f"duplicate pilot artifact kind: {kind}")
        review = artifact.get("review", "author_review_required")
        if review not in REVIEW_VALUES:
            raise BookFigureError(f"invalid review state for {artifact_id}: {review!r}")
        latex = dict(_require_mapping(artifact.get("latex"), label=f"{artifact_id}.latex"))
        latex["chapter_path"] = _validate_relative_path(
            latex.get("chapter_path"), label=f"{artifact_id}.latex.chapter_path"
        )
        width_fraction = _require_number(
            latex.get("width_fraction"),
            label=f"{artifact_id}.latex.width_fraction",
            positive=True,
        )
        inclusion_width = text_width_in * width_fraction
        publication_path = _validate_relative_path(
            artifact.get("publication_path"), label=f"{artifact_id}.publication_path"
        )
        outputs = [
            {
                "role": "publication",
                "path": publication_path,
                "format": Path(publication_path).suffix.lstrip(".").lower(),
                "inclusion_width_inches": inclusion_width,
            }
        ]
        if "source_path" in artifact:
            artifact["source_path"] = _validate_relative_path(
                artifact["source_path"], label=f"{artifact_id}.source_path"
            )
        manual_capture: dict[str, Any] | None = None
        if kind != "scientific_plot":
            manual_capture = dict(
                _require_mapping(
                    artifact.get("manual_capture"),
                    label=f"{artifact_id}.manual_capture",
                )
            )
            if manual_capture.get("capture_method") != "author_assisted_manual_omedit":
                raise BookFigureError(
                    f"{artifact_id}.manual_capture.capture_method must be "
                    "'author_assisted_manual_omedit'"
                )
            manual_capture["raw_path"] = _validate_relative_path(
                manual_capture.get("raw_path"),
                label=f"{artifact_id}.manual_capture.raw_path",
            )
            transformation = dict(
                _require_mapping(
                    manual_capture.get("transformation"),
                    label=f"{artifact_id}.manual_capture.transformation",
                )
            )
            if transformation.get("type") != "exact_byte_copy":
                raise BookFigureError(
                    f"{artifact_id} supports only exact_byte_copy ingestion in this pilot"
                )
            manual_capture["transformation"] = transformation
            semantic = dict(
                _require_mapping(
                    manual_capture.get("semantic_validation"),
                    label=f"{artifact_id}.manual_capture.semantic_validation",
                )
            )
            checks = semantic.get("checks")
            if not isinstance(checks, list) or not checks:
                raise BookFigureError(
                    f"{artifact_id}.manual_capture.semantic_validation.checks must be non-empty"
                )
            for check_index, check in enumerate(checks):
                item = _require_mapping(
                    check,
                    label=(
                        f"{artifact_id}.manual_capture.semantic_validation.checks"
                        f"[{check_index}]"
                    ),
                )
                if not isinstance(item.get("check"), str) or not isinstance(
                    item.get("pass"), bool
                ):
                    raise BookFigureError(
                        f"{artifact_id} semantic checks require string check and boolean pass"
                    )
            manual_capture["semantic_validation"] = semantic
        if kind == "scientific_plot":
            for key, role in (
                ("review_path", "review"),
                ("normalized_data_path", "normalized_data"),
            ):
                path_value = _validate_relative_path(
                    artifact.get(key), label=f"{artifact_id}.{key}"
                )
                output: dict[str, Any] = {
                    "role": role,
                    "path": path_value,
                    "format": Path(path_value).suffix.lstrip(".").lower(),
                }
                if role == "review":
                    output["inclusion_width_inches"] = inclusion_width
                outputs.append(output)
        raster_contract = artifact.get("raster_review") if kind == "scientific_plot" else artifact.get("raster")
        if raster_contract is not None:
            raster = dict(_require_mapping(raster_contract, label=f"{artifact_id}.raster"))
            minimum_width = int(
                _require_number(
                    raster.get("minimum_pixel_width"),
                    label=f"{artifact_id}.raster.minimum_pixel_width",
                    positive=True,
                )
            )
            target_output = next(
                output
                for output in outputs
                if output["format"] == "png" and output["role"] in {"publication", "review"}
            )
            target_output["minimum_pixel_width"] = minimum_width
            target_output["minimum_effective_dpi"] = float(
                raster.get("minimum_effective_dpi", minimum_dpi)
            )
        normalized_artifacts.append(
            {
                "artifact_id": artifact_id,
                "kind": kind,
                "native_kind": native_kind,
                "source_class": artifact.get("source_class", source["class"]),
                "outputs": outputs,
                "review": review,
                "capture": artifact.get("capture_intent") or artifact.get("navigation"),
                "manual_capture": manual_capture,
                "native": artifact,
            }
        )
        seen_ids.add(artifact_id)
        seen_kinds.add(str(kind))
    if seen_kinds != ARTIFACT_KINDS:
        missing = sorted(ARTIFACT_KINDS - seen_kinds)
        raise BookFigureError("campaign must declare one artifact of each pilot kind; missing: " + ", ".join(missing))
    scientific = next(
        item for item in normalized_artifacts if item["kind"] == "scientific_plot"
    )["native"]
    series = scientific.get("series")
    if not isinstance(series, list) or len(series) < 2:
        raise BookFigureError("scientific plot must declare concentration and source-rate series")
    concentration_series = next(
        (item for item in series if item.get("semantic_id") == "regional-drug-concentration"),
        None,
    )
    rate_series = next(
        (item for item in series if item.get("semantic_id") == "administration-rate"),
        None,
    )
    validation_series = scientific.get("validation_only_series")
    if not isinstance(concentration_series, Mapping) or not isinstance(rate_series, Mapping):
        raise BookFigureError("scientific plot series semantic identifiers are incomplete")
    if not isinstance(validation_series, list) or not validation_series:
        raise BookFigureError("scientific plot requires a validation_only_series mass result")
    for item, label in (
        (concentration_series.get("requested_result"), "concentration result"),
        (rate_series.get("requested_result"), "source-rate result"),
        (validation_series[0], "mass result"),
    ):
        if not isinstance(item, str) or not item.strip():
            raise BookFigureError(f"{label} must be a non-empty string")
    source_files = list(
        dict.fromkeys(
            [
                source["path"],
                *[
                    item["native"]["source_path"]
                    for item in normalized_artifacts
                    if "source_path" in item["native"]
                ],
            ]
        )
    )
    plot_settings = {
        "figsize_inches": [6.0, 3.2],
        "review_dpi": 300,
        "concentration_ylim": concentration_series.get("suggested_limits", [0, 1000]),
        "source_rate_ylim": rate_series.get("suggested_limits", [0, 220]),
    }
    campaign["_pilot"] = {
        "modelica": {
            "class": source["class"],
            "source_files": source_files,
            "simulation": {
                "start_time": start_time,
                "stop_time": stop_time,
                "number_of_intervals": intervals,
                "tolerance": tolerance,
                "method": "dassl",
                "compiler_flags": COMPILER_FLAGS,
            },
            "variables": {
                "time": {"result": "time", "source_unit": "s"},
                "concentration": {
                    "result": concentration_series["requested_result"],
                    "source_unit": "kg/m3",
                    "display_unit": concentration_series.get("display_unit"),
                },
                "source_rate": {
                    "result": rate_series["requested_result"],
                    "source_unit": "kg/s",
                    "display_unit": rate_series.get("display_unit"),
                },
                "mass": {"result": validation_series[0], "source_unit": "kg"},
            },
            # Fixed expectations of this bounded pilot, not a generalized model contract.
            "science": {
                "clearance_l_per_h": 1.0,
                "volume_l": 1.0,
                "dose_mg": 1.0,
                "pulse_duration_s": 300.0,
            },
            "plot": plot_settings,
        },
        "artifacts": normalized_artifacts,
    }
    return campaign


def create_context(
    campaign_path: str | os.PathLike[str],
    *,
    pyx_root: str | os.PathLike[str],
    cybsim_root: str | os.PathLike[str],
    simulation_root: str | os.PathLike[str],
) -> CampaignContext:
    return CampaignContext(
        campaign_path=Path(campaign_path).expanduser().resolve(strict=False),
        campaign=load_campaign(campaign_path),
        pyx_root=Path(pyx_root).expanduser().resolve(strict=False),
        cybsim_root=Path(cybsim_root).expanduser().resolve(strict=False),
        simulation_root=Path(simulation_root).expanduser().resolve(strict=False),
    )


def _git_record(root: Path) -> dict[str, Any]:
    try:
        identity = collect_git_identity(root)
        return {
            "branch": identity.branch,
            "head": identity.head,
            "clean": not identity.status_short,
            "status_short": list(identity.status_short),
        }
    except Exception as exc:  # provenance may be unavailable in isolated tests
        return {"branch": None, "head": None, "clean": None, "status_short": [], "advisory": str(exc)}


def _git_diff_hash(root: Path, relative_paths: Sequence[str]) -> str:
    args = ["diff", "--binary", "--", *relative_paths]
    code, stdout, stderr = default_git_runner(root, args)
    if code != 0:
        return fingerprint({"unavailable": stderr or stdout or f"exit {code}"})
    return sha256_bytes(stdout.encode("utf-8", errors="replace"))


def _source_evidence(context: CampaignContext) -> list[dict[str, str]]:
    evidence = []
    for value in context.campaign["_pilot"]["modelica"]["source_files"]:
        source = _resolve_owned_path(value, root=context.cybsim_root, label="source_file")
        if not source.is_file():
            raise BookFigureError(f"Required CybSim source is missing: {source}")
        evidence.append({"path": value, "sha256": sha256_file(source)})
    return evidence


def _tool_evidence(context: CampaignContext) -> list[dict[str, str]]:
    paths = (
        Path(__file__).resolve(),
        Path(__file__).with_name("cybsim_book_figures.py").resolve(),
    )
    return [
        {
            "path": str(path.relative_to(context.pyx_root)).replace("\\", "/"),
            "sha256": sha256_file(path),
        }
        for path in paths
        if path.is_file()
    ]


def _dependency_record(context: CampaignContext) -> dict[str, Any]:
    source_files = _source_evidence(context)
    relative_source_paths = [item["path"] for item in source_files]
    manual_captures = []
    for artifact in context.campaign["_pilot"]["artifacts"]:
        capture = artifact.get("manual_capture")
        if not isinstance(capture, Mapping):
            continue
        raw_path = _resolve_owned_path(
            capture["raw_path"], root=context.book_root, label="manual_capture.raw_path"
        )
        if not raw_path.is_file():
            raise BookFigureError(f"Required manual capture is missing: {raw_path}")
        manual_captures.append(
            {
                "artifact_id": artifact["artifact_id"],
                "path": capture["raw_path"],
                "sha256": sha256_file(raw_path),
            }
        )
    return {
        "campaign_sha256": sha256_file(context.campaign_path),
        "cybsim_sources": source_files,
        "cybsim_relevant_diff_sha256": _git_diff_hash(
            context.cybsim_root, relative_source_paths
        ),
        "generator_files": _tool_evidence(context),
        "manual_captures": manual_captures,
    }


def _runtime_provenance(overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "openmodelica_version": None,
        "omedit_version": None,
        "modelica_standard_library_version": None,
    }
    try:
        import matplotlib

        result["matplotlib_version"] = matplotlib.__version__
    except Exception as exc:  # pragma: no cover - required by actual build
        result["matplotlib_version"] = None
        result["matplotlib_advisory"] = str(exc)
    try:
        import scipy

        result["scipy_version"] = scipy.__version__
    except Exception as exc:  # pragma: no cover
        result["scipy_version"] = None
        result["scipy_advisory"] = str(exc)
    if overrides:
        result.update({str(key): value for key, value in overrides.items()})
    return result


def _decode_char_matrix(value: np.ndarray, *, expected: int) -> list[str]:
    array = np.asarray(value)
    candidates: list[list[str]] = []
    if array.ndim == 1:
        candidates.append([_decode_chars(array)])
    elif array.ndim == 2:
        candidates.append([_decode_chars(array[:, index]) for index in range(array.shape[1])])
        candidates.append([_decode_chars(array[index, :]) for index in range(array.shape[0])])
    for candidate in candidates:
        cleaned = [name.rstrip("\x00 ") for name in candidate]
        if len(cleaned) == expected:
            return cleaned
    raise BookFigureError(
        f"Could not decode Dymola MAT names: shape={array.shape}, expected={expected}"
    )


def _decode_chars(value: np.ndarray) -> str:
    flat = np.asarray(value).ravel()
    chars: list[str] = []
    for item in flat:
        if isinstance(item, bytes):
            chars.append(item.decode("latin-1", errors="replace"))
        elif isinstance(item, str):
            chars.append(item)
        else:
            number = int(item)
            chars.append(chr(number) if number else "\x00")
    return "".join(chars)


def read_dymola_mat(path: str | os.PathLike[str], result_names: Sequence[str]) -> dict[str, np.ndarray]:
    """Read selected variables from an OpenModelica/Dymola-v4 MAT result."""

    try:
        from scipy.io import loadmat
    except Exception as exc:  # pragma: no cover - environment preflight owns this
        raise BookFigureError("scipy is required to read OpenModelica MAT results") from exc
    mat_path = Path(path).expanduser().resolve(strict=False)
    if not mat_path.is_file():
        raise BookFigureError(f"Simulation MAT result does not exist: {mat_path}")
    try:
        payload = loadmat(mat_path, chars_as_strings=False, squeeze_me=False)
    except Exception as exc:
        raise BookFigureError(f"Could not read simulation MAT result {mat_path}: {exc}") from exc
    if "name" not in payload or "dataInfo" not in payload:
        raise BookFigureError(f"MAT result is not Dymola/OpenModelica v4 data: {mat_path}")
    data_info = np.asarray(payload["dataInfo"])
    if data_info.ndim != 2:
        raise BookFigureError(f"Invalid dataInfo shape in MAT result: {data_info.shape}")
    if data_info.shape[0] < 2 and data_info.shape[1] >= 2:
        data_info = data_info.T
    variable_count = data_info.shape[1]
    names = _decode_char_matrix(payload["name"], expected=variable_count)
    name_to_index = {name: index for index, name in enumerate(names)}
    missing = [name for name in result_names if name not in name_to_index]
    if missing:
        raise BookFigureError("Required result variable(s) missing from MAT: " + ", ".join(missing))
    result: dict[str, np.ndarray] = {}
    for name in result_names:
        index = name_to_index[name]
        dataset = abs(int(data_info[0, index]))
        row_value = int(data_info[1, index])
        sign = -1.0 if row_value < 0 else 1.0
        row = abs(row_value) - 1
        # Dymola-v4 reserves dataset 0 for time; OpenModelica stores it as the
        # first row of data_2 while dataInfo retains the special zero marker.
        if dataset == 0:
            data_key = "data_2"
            row = 0
        else:
            data_key = f"data_{dataset}"
        if data_key not in payload:
            raise BookFigureError(f"MAT variable {name!r} refers to absent {data_key}")
        data = np.asarray(payload[data_key], dtype=float)
        if data.ndim != 2 or row < 0:
            raise BookFigureError(f"Invalid MAT data location for {name!r}: {data_key}[{row}]")
        if row < data.shape[0]:
            values = data[row, :]
        elif row < data.shape[1]:
            values = data[:, row]
        else:
            raise BookFigureError(f"MAT data row out of range for {name!r}: {row}")
        result[name] = np.asarray(sign * values, dtype=float).reshape(-1)
    return result


def _plot_data_from_mat(context: CampaignContext, mat_path: Path) -> PlotData:
    variables = context.campaign["_pilot"]["modelica"]["variables"]
    names = [str(variables[role]["result"]) for role in ("time", "concentration", "source_rate", "mass")]
    raw = read_dymola_mat(mat_path, names)
    arrays = [raw[name] for name in names]
    lengths = {array.size for array in arrays}
    if len(lengths) != 1 or next(iter(lengths)) < 2:
        raise BookFigureError(f"Result variables have inconsistent or insufficient lengths: {sorted(lengths)}")
    # OpenModelica records both sides of events at the same time.  The
    # normalized publication data keeps the final (post-event) sample at each
    # timestamp so time is strictly increasing while the pulse drop remains at
    # its exact event time.
    time_values = arrays[0]
    keep = np.r_[np.diff(time_values) != 0.0, True]
    arrays = [array[keep] for array in arrays]
    data = PlotData(*arrays)
    for label, values in (
        ("time", data.time_s),
        ("concentration", data.concentration_kg_m3),
        ("source_rate", data.source_rate_kg_s),
        ("mass", data.mass_kg),
    ):
        if not np.all(np.isfinite(values)):
            raise BookFigureError(f"Result variable {label} contains non-finite values")
    return data


def _default_controller_factory(**_kwargs: Any) -> Any:
    from core.models_mo.om_session import OMSessionController

    return OMSessionController.create_real()


def simulate_campaign(
    context: CampaignContext,
    *,
    work_dir: Path,
    controller_factory: ControllerFactory = _default_controller_factory,
) -> tuple[Path, dict[str, Any]]:
    """Run the live class without variableFilter and return its MAT result."""

    work_dir = work_dir.resolve(strict=False)
    work_dir.mkdir(parents=True, exist_ok=True)
    controller = controller_factory()
    commands: list[dict[str, Any]] = []

    def send(expression: str, *, false_is_error: bool = True) -> Any:
        result = controller.send(expression, false_is_error=false_is_error)
        commands.append({"expression": expression, "response": getattr(result, "parsed_value", None)})
        if getattr(result, "success", None) is False:
            diagnostics = "; ".join(
                str(getattr(item, "message", item)) for item in getattr(result, "diagnostics", ())
            )
            raise BookFigureError(f"OpenModelica command failed: {expression}: {diagnostics}")
        return result

    try:
        send(f'setCommandLineOptions("{COMPILER_FLAGS}")')
        if hasattr(controller, "load_modelica_standard_library"):
            result = controller.load_modelica_standard_library()
            commands.append({"expression": "loadModel(Modelica)", "response": getattr(result, "parsed_value", None)})
            if getattr(result, "success", None) is False:
                raise BookFigureError("OpenModelica could not load the Modelica Standard Library")
        package_mo = context.cybsim_root / "package.mo"
        if hasattr(controller, "load_file"):
            result = controller.load_file(package_mo)
            commands.append({"expression": f"loadFile({package_mo.as_posix()})", "response": getattr(result, "parsed_value", None)})
            if getattr(result, "success", None) is False:
                raise BookFigureError(f"OpenModelica could not load {package_mo}")
        else:  # pragma: no cover - real controller exposes load_file
            send(f'loadFile("{package_mo.as_posix()}")')
        version_result = send("getVersion()", false_is_error=False)
        msl_result = send("getVersion(Modelica)", false_is_error=False)
        send(f'OpenModelica.Scripting.cd("{work_dir.as_posix()}")')
        settings = context.campaign["_pilot"]["modelica"]["simulation"]
        prefix = "cybsim_book_figures_vertical_pilot"
        expression = (
            f"simulate({context.campaign['_pilot']['modelica']['class']}, "
            f"startTime={float(settings['start_time']):.17g}, "
            f"stopTime={float(settings['stop_time']):.17g}, "
            f"numberOfIntervals={int(settings['number_of_intervals'])}, "
            f'method="dassl", outputFormat="mat", fileNamePrefix="{prefix}")'
        )
        simulation_result = send(expression)
        response = getattr(simulation_result, "parsed_value", None)
        result_file = response.get("resultFile") if isinstance(response, Mapping) else None
        if not isinstance(result_file, str) or not result_file.strip():
            raise BookFigureError(f"OpenModelica simulation returned no resultFile: {response!r}")
        mat_path = Path(result_file.strip().strip('"'))
        if not mat_path.is_absolute():
            mat_path = work_dir / mat_path
        mat_path = mat_path.resolve(strict=False)
        if not mat_path.is_file():
            raise BookFigureError(f"OpenModelica reported a missing MAT result: {mat_path}")
        return mat_path, {
            "commands": commands,
            "openmodelica_version": getattr(version_result, "parsed_value", None),
            "modelica_standard_library_version": getattr(msl_result, "parsed_value", None),
        }
    finally:
        close = getattr(controller, "close", None)
        if callable(close):
            close()


def validate_science(data: PlotData, science: Mapping[str, Any]) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def record(name: str, passed: bool, **details: Any) -> None:
        checks.append({"check": name, "pass": bool(passed), **details})

    record("time_monotonic", bool(np.all(np.diff(data.time_s) >= 0)))
    pulse = float(science["pulse_duration_s"])
    before_or_at_pulse = data.time_s <= pulse + 1.0e-9
    after_pulse = data.time_s > pulse + 1.0e-9
    source_peak = float(np.max(data.source_rate_kg_s))
    expected_rate = float(science["dose_mg"]) * 1.0e-6 / pulse
    record(
        "source_rate_matches_configured_pulse",
        math.isclose(source_peak, expected_rate, rel_tol=0.02, abs_tol=1.0e-15),
        observed_kg_s=source_peak,
        expected_kg_s=expected_rate,
    )
    if np.any(after_pulse):
        post_source = float(np.max(np.abs(data.source_rate_kg_s[after_pulse])))
        record("source_rate_stops_after_pulse", post_source <= max(1.0e-15, source_peak * 1.0e-6), observed_kg_s=post_source)
    else:
        record("source_rate_stops_after_pulse", False, reason="no samples after pulse")
    concentration = data.concentration_kg_m3
    peak_index = int(np.argmax(concentration))
    record("concentration_rises", float(concentration[peak_index]) > float(concentration[0]))
    record("concentration_declines", peak_index < concentration.size - 1 and float(concentration[-1]) < float(concentration[peak_index]))
    expected_mass = concentration * (float(science["volume_l"]) / 1000.0)
    mass_ok = bool(np.allclose(data.mass_kg, expected_mass, rtol=2.0e-3, atol=1.0e-15))
    record(
        "mass_concentration_volume_relationship",
        mass_ok,
        volume_l=float(science["volume_l"]),
        max_abs_error_kg=float(np.max(np.abs(data.mass_kg - expected_mass))),
    )
    record(
        "clearance_is_one_l_per_h",
        math.isclose(float(science["clearance_l_per_h"]), 1.0, rel_tol=0.0, abs_tol=1.0e-12),
        clearance_l_per_h=float(science["clearance_l_per_h"]),
    )
    return {"status": "pass" if all(item["pass"] for item in checks) else "invalid", "checks": checks}


def write_normalized_csv(data: PlotData, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "time_s",
                "time_min",
                "concentration_kg_m3",
                "concentration_ug_l",
                "source_rate_kg_s",
                "source_rate_ug_min",
                "mass_kg",
                "mass_ug",
            ]
        )
        for values in zip(
            data.time_s,
            data.time_min,
            data.concentration_kg_m3,
            data.concentration_ug_l,
            data.source_rate_kg_s,
            data.source_rate_ug_min,
            data.mass_kg,
            data.mass_ug,
            strict=True,
        ):
            writer.writerow([format(float(value), ".17g") for value in values])


def render_scientific_plot(
    data: PlotData,
    *,
    pdf_path: Path,
    png_path: Path,
    plot_settings: Mapping[str, Any] | None = None,
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    settings = dict(plot_settings or {})
    figsize = tuple(settings.get("figsize_inches", [6.4, 5.0]))
    dpi = int(settings.get("review_dpi", 300))
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    png_path.parent.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.0,
            "axes.labelsize": 9.0,
            "axes.titlesize": 9.0,
            "legend.fontsize": 8.0,
            "lines.linewidth": 1.6,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "savefig.bbox": "tight",
        }
    ):
        figure, concentration_axis = plt.subplots(
            1, 1, figsize=figsize, constrained_layout=True
        )
        rate_axis = concentration_axis.twinx()
        concentration_line = concentration_axis.plot(
            data.time_min,
            data.concentration_ug_l,
            color="#1f5a94",
            label="region.c[lvchems.Drug]",
        )[0]
        rate_line = rate_axis.plot(
            data.time_min,
            data.source_rate_ug_min,
            color="#a13d2d",
            linestyle="--",
            label="source.drugRate[1]",
        )[0]
        concentration_axis.set_xlabel("Time (min)")
        concentration_axis.set_ylabel("region.c[lvchems.Drug] (µg/L)", color="#1f5a94")
        rate_axis.set_ylabel("source.drugRate[1] (µg/min)", color="#a13d2d")
        concentration_axis.tick_params(axis="y", colors="#1f5a94")
        rate_axis.tick_params(axis="y", colors="#a13d2d")
        concentration_axis.legend(
            handles=[concentration_line, rate_line],
            loc="upper right",
            frameon=False,
        )
        if "concentration_ylim" in settings:
            concentration_axis.set_ylim(*settings["concentration_ylim"])
        if "source_rate_ylim" in settings:
            rate_axis.set_ylim(*settings["source_rate_ylim"])
        metadata = {
            "Title": "MinimalModel concentration and input rate",
            "Creator": "PyxCybSim provisional book-figure pilot",
            "CreationDate": _FIXED_PLOT_DATE,
            "ModDate": _FIXED_PLOT_DATE,
        }
        figure.savefig(pdf_path, format="pdf", metadata=metadata)
        figure.savefig(
            png_path,
            format="png",
            dpi=dpi,
            metadata={"Software": "PyxCybSim provisional book-figure pilot"},
        )
        plt.close(figure)


def _scientific_outputs(artifact: Mapping[str, Any], context: CampaignContext) -> dict[str, Path]:
    outputs: dict[str, Path] = {}
    for output in artifact["outputs"]:
        role = str(output.get("role", ""))
        path = _resolve_owned_path(output["path"], root=context.book_root, label="artifact output")
        suffix = path.suffix.lower()
        if role == "publication" or suffix == ".pdf":
            outputs.setdefault("pdf", path)
        elif role == "review" or suffix == ".png":
            outputs.setdefault("png", path)
        elif role == "normalized_data" or suffix == ".csv":
            outputs.setdefault("csv", path)
    missing_roles = {"pdf", "png", "csv"} - outputs.keys()
    if missing_roles:
        raise BookFigureError(
            "scientific_plot outputs must include PDF, review PNG, and normalized CSV; missing: "
            + ", ".join(sorted(missing_roles))
        )
    return outputs


def ingest_manual_captures(context: CampaignContext) -> None:
    """Create publication derivatives from preserved author-supplied PNG evidence."""

    for artifact in context.campaign["_pilot"]["artifacts"]:
        capture = artifact.get("manual_capture")
        if not isinstance(capture, Mapping):
            continue
        raw_path = _resolve_owned_path(
            capture["raw_path"], root=context.book_root, label="manual_capture.raw_path"
        )
        if not raw_path.is_file():
            raise BookFigureError(f"Required manual capture is missing: {raw_path}")
        output = next(item for item in artifact["outputs"] if item["role"] == "publication")
        publication_path = _resolve_owned_path(
            output["path"], root=context.book_root, label="manual publication output"
        )
        publication_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(raw_path, publication_path)


def _png_metadata(path: Path, inclusion_width_inches: float | None) -> dict[str, Any]:
    try:
        from PIL import Image
    except Exception as exc:  # pragma: no cover - present in om_env
        raise BookFigureError("Pillow is required for raster validation") from exc
    with Image.open(path) as image:
        width, height = image.size
    effective_dpi = width / inclusion_width_inches if inclusion_width_inches else None
    return {
        "pixel_width": int(width),
        "pixel_height": int(height),
        "inclusion_width_inches": inclusion_width_inches,
        "effective_dpi": effective_dpi,
    }


def _output_record(path: Path, output_spec: Mapping[str, Any], *, root: Path) -> dict[str, Any]:
    relative = str(path.relative_to(root)).replace("\\", "/")
    record: dict[str, Any] = {
        "role": output_spec.get("role"),
        "path": relative,
        "format": output_spec.get("format") or path.suffix.lstrip(".").lower(),
        "exists": path.is_file(),
        "sha256": sha256_file(path) if path.is_file() else None,
        "bytes": path.stat().st_size if path.is_file() else None,
    }
    if path.is_file() and path.suffix.lower() == ".png":
        width = output_spec.get("inclusion_width_inches")
        record["raster"] = _png_metadata(path, float(width) if width is not None else None)
    return record


def _artifact_records(
    context: CampaignContext,
    *,
    dependency_fingerprint: str,
    science_validation: Mapping[str, Any] | None,
    runtime: Mapping[str, Any],
) -> list[dict[str, Any]]:
    records = []
    for artifact in context.campaign["_pilot"]["artifacts"]:
        outputs = [
            _output_record(
                _resolve_owned_path(output["path"], root=context.book_root, label="artifact output"),
                output,
                root=context.book_root,
            )
            for output in artifact["outputs"]
        ]
        missing = any(not output["exists"] for output in outputs)
        validation_results: list[dict[str, Any]] = []
        for output, output_spec in zip(outputs, artifact["outputs"], strict=True):
            if not output["exists"]:
                continue
            suffix = Path(output["path"]).suffix.lower()
            if suffix == ".pdf":
                actual = _resolve_owned_path(output["path"], root=context.book_root, label="PDF output")
                valid_pdf = actual.read_bytes()[:5] == b"%PDF-" and actual.stat().st_size > 1000
                validation_results.append({"check": "pdf_structure", "path": output["path"], "pass": valid_pdf})
            if suffix == ".png":
                raster = output.get("raster", {})
                effective = raster.get("effective_dpi") if isinstance(raster, Mapping) else None
                if effective is not None:
                    minimum_dpi = float(output_spec.get("minimum_effective_dpi", 300.0))
                    validation_results.append(
                        {
                            "check": "effective_dpi_at_latex_width",
                            "path": output["path"],
                            "pass": float(effective) >= minimum_dpi,
                            "effective_dpi": float(effective),
                            "minimum_effective_dpi": minimum_dpi,
                        }
                    )
                minimum_width = output_spec.get("minimum_pixel_width")
                if minimum_width is not None:
                    actual_width = int(raster.get("pixel_width", 0))
                    validation_results.append(
                        {
                            "check": "minimum_pixel_width",
                            "path": output["path"],
                            "pass": actual_width >= int(minimum_width),
                            "pixel_width": actual_width,
                            "minimum_pixel_width": int(minimum_width),
                        }
                    )
        if artifact["kind"] == "scientific_plot" and science_validation is not None:
            validation_results.extend(science_validation.get("checks", []))
        capture_provenance = None
        manual_capture = artifact.get("manual_capture")
        if isinstance(manual_capture, Mapping):
            raw_path = _resolve_owned_path(
                manual_capture["raw_path"],
                root=context.book_root,
                label="manual_capture.raw_path",
            )
            raw_raster = _png_metadata(raw_path, None) if raw_path.is_file() else None
            publication = next(item for item in outputs if item["role"] == "publication")
            raw_hash = sha256_file(raw_path) if raw_path.is_file() else None
            exact_copy = bool(raw_hash and publication.get("sha256") == raw_hash)
            validation_results.append(
                {
                    "check": "manual_raw_exists",
                    "path": manual_capture["raw_path"],
                    "pass": raw_path.is_file(),
                }
            )
            validation_results.append(
                {
                    "check": "exact_byte_copy",
                    "path": publication["path"],
                    "pass": exact_copy,
                }
            )
            for semantic_check in manual_capture["semantic_validation"]["checks"]:
                validation_results.append(dict(semantic_check))
            capture_provenance = {
                "capture_method": manual_capture["capture_method"],
                "raw": {
                    "path": manual_capture["raw_path"],
                    "sha256": raw_hash,
                    "bytes": raw_path.stat().st_size if raw_path.is_file() else None,
                    "raster": raw_raster,
                },
                "publication_derivative": {
                    "path": publication["path"],
                    "sha256": publication.get("sha256"),
                    "bytes": publication.get("bytes"),
                    "raster": publication.get("raster"),
                },
                "transformation": manual_capture["transformation"],
                "capture_date": manual_capture.get("capture_date"),
                "capture_date_advisory": manual_capture.get("capture_date_advisory"),
                "target_class": artifact["source_class"],
                "target_view": artifact["native"].get("view"),
                "omedit_version": runtime.get("omedit_version"),
                "semantic_validation": manual_capture["semantic_validation"],
            }
        validation = (
            "not_run"
            if missing
            else "pass"
            if validation_results and all(bool(item.get("pass")) for item in validation_results)
            else "invalid"
        )
        records.append(
            {
                "artifact_id": artifact["artifact_id"],
                "kind": artifact["kind"],
                "dependency_fingerprint": dependency_fingerprint,
                "freshness": "missing" if missing else "current",
                "validation": validation,
                "review": artifact["review"],
                "outputs": outputs,
                "validation_results": validation_results,
                "capture": artifact.get("capture"),
                "capture_provenance": capture_provenance,
            }
        )
    return records


def _aggregate_states(artifacts: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    freshness_values = {str(item["freshness"]) for item in artifacts}
    validation_values = {str(item["validation"]) for item in artifacts}
    review_values = {str(item["review"]) for item in artifacts}
    freshness = "missing" if "missing" in freshness_values else "stale" if "stale" in freshness_values else "current"
    validation = "invalid" if "invalid" in validation_values else "not_run" if "not_run" in validation_values else "pass"
    if "rejected" in review_values:
        review = "rejected"
    elif "author_review_required" in review_values:
        review = "author_review_required"
    elif "approved" in review_values:
        review = "approved"
    else:
        review = "not_required"
    return {"freshness": freshness, "validation": validation, "review": review}


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def build_campaign(
    context: CampaignContext,
    *,
    mat_path: str | os.PathLike[str] | None = None,
    work_dir: str | os.PathLike[str] | None = None,
    runtime_provenance: Mapping[str, Any] | None = None,
    controller_factory: ControllerFactory = _default_controller_factory,
) -> dict[str, Any]:
    """Generate the scientific family and a complete generated pilot manifest."""

    run_dir = Path(work_dir).resolve(strict=False) if work_dir else context.pyx_root / "notes" / "agent-runs" / dt.date.today().isoformat() / CAMPAIGN_ID / "work"
    simulation_evidence: dict[str, Any] = {"source": "existing_mat" if mat_path else "live_simulation"}
    if mat_path is None:
        result_path, live = simulate_campaign(
            context, work_dir=run_dir, controller_factory=controller_factory
        )
        simulation_evidence.update(live)
    else:
        result_path = Path(mat_path).expanduser().resolve(strict=False)
    simulation_evidence["result_mat_sha256"] = sha256_file(result_path)
    simulation_evidence["settings"] = dict(context.campaign["_pilot"]["modelica"]["simulation"])
    data = _plot_data_from_mat(context, result_path)
    science_validation = validate_science(data, context.campaign["_pilot"]["modelica"]["science"])
    scientific = next(
        artifact for artifact in context.campaign["_pilot"]["artifacts"] if artifact["kind"] == "scientific_plot"
    )
    outputs = _scientific_outputs(scientific, context)
    write_normalized_csv(data, outputs["csv"])
    render_scientific_plot(
        data,
        pdf_path=outputs["pdf"],
        png_path=outputs["png"],
        plot_settings=context.campaign["_pilot"]["modelica"].get("plot"),
    )
    ingest_manual_captures(context)
    dependency_record = _dependency_record(context)
    dependency_fingerprint = fingerprint(dependency_record)
    runtime = _runtime_provenance(runtime_provenance)
    runtime.update(
        {
            key: value
            for key, value in simulation_evidence.items()
            if key in {"openmodelica_version", "modelica_standard_library_version"}
        }
    )
    repositories = {
        "pyxcybsim": _git_record(context.pyx_root),
        "cybsim": _git_record(context.cybsim_root),
        "simulation": _git_record(context.simulation_root),
    }
    provenance_record = {
        "dependencies": dependency_record,
        "repositories": repositories,
        "runtime": runtime,
        "simulation": simulation_evidence,
    }
    artifacts = _artifact_records(
        context,
        dependency_fingerprint=dependency_fingerprint,
        science_validation=science_validation,
        runtime=runtime,
    )
    manifest = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "pilot_contract": True,
        "contract_frozen": False,
        "campaign_id": CAMPAIGN_ID,
        "specification_path": str(context.campaign_path.relative_to(context.simulation_root)).replace("\\", "/"),
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "modelica_class": context.campaign["_pilot"]["modelica"]["class"],
        "variables": context.campaign["_pilot"]["modelica"]["variables"],
        "dependency_fingerprint": dependency_fingerprint,
        "provenance_fingerprint": fingerprint(provenance_record),
        "dependency_record": dependency_record,
        "provenance": provenance_record,
        "artifacts": artifacts,
        "states": _aggregate_states(artifacts),
        "advisories": [],
    }
    _write_json(context.manifest_path, manifest)
    return manifest


def _load_manifest(context: CampaignContext) -> dict[str, Any] | None:
    if not context.manifest_path.is_file():
        return None
    try:
        payload = json.loads(context.manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BookFigureError(f"Generated manifest is invalid JSON: {context.manifest_path}: {exc}") from exc
    manifest = dict(_require_mapping(payload, label="generated manifest"))
    if manifest.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        raise BookFigureError(f"Generated manifest has unsupported schema: {manifest.get('schema_version')!r}")
    if manifest.get("campaign_id") != CAMPAIGN_ID:
        raise BookFigureError(f"Generated manifest has wrong campaign_id: {manifest.get('campaign_id')!r}")
    return manifest


def audit_campaign(
    context: CampaignContext,
    *,
    current_runtime: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Recompute freshness without modifying the generated manifest."""

    manifest = _load_manifest(context)
    if manifest is None:
        artifacts = [
            {
                "artifact_id": item["artifact_id"],
                "kind": item["kind"],
                "freshness": "missing",
                "validation": "not_run",
                "review": item["review"],
                "outputs": [],
            }
            for item in context.campaign["_pilot"]["artifacts"]
        ]
        return {
            "schema_version": SUMMARY_SCHEMA_VERSION,
            "campaign_id": CAMPAIGN_ID,
            "manifest_exists": False,
            "states": _aggregate_states(artifacts),
            "artifacts": artifacts,
            "advisories": [],
        }
    dependency_record = _dependency_record(context)
    current_dependency_fingerprint = fingerprint(dependency_record)
    dependency_changed = current_dependency_fingerprint != manifest.get("dependency_fingerprint")
    previous_by_id = {item["artifact_id"]: item for item in manifest.get("artifacts", []) if isinstance(item, Mapping) and "artifact_id" in item}
    artifacts = []
    for artifact_spec in context.campaign["_pilot"]["artifacts"]:
        previous = previous_by_id.get(artifact_spec["artifact_id"], {})
        outputs = []
        missing = False
        checksum_mismatch = False
        previous_outputs = {item.get("path"): item for item in previous.get("outputs", []) if isinstance(item, Mapping)}
        for output_spec in artifact_spec["outputs"]:
            path = _resolve_owned_path(output_spec["path"], root=context.book_root, label="artifact output")
            old = previous_outputs.get(output_spec["path"], {})
            exists = path.is_file()
            actual_hash = sha256_file(path) if exists else None
            mismatch = exists and bool(old.get("sha256")) and actual_hash != old.get("sha256")
            missing = missing or not exists
            checksum_mismatch = checksum_mismatch or mismatch
            outputs.append(
                {
                    "path": output_spec["path"],
                    "exists": exists,
                    "recorded_sha256": old.get("sha256"),
                    "actual_sha256": actual_hash,
                    "checksum_match": None if not exists or not old.get("sha256") else not mismatch,
                }
            )
        freshness = "missing" if missing else "stale" if dependency_changed or checksum_mismatch else "current"
        validation = "not_run" if missing else "invalid" if checksum_mismatch else str(previous.get("validation", "not_run"))
        artifacts.append(
            {
                "artifact_id": artifact_spec["artifact_id"],
                "kind": artifact_spec["kind"],
                "freshness": freshness,
                "validation": validation,
                "review": str(previous.get("review", artifact_spec["review"])),
                "dependency_changed": dependency_changed,
                "checksum_mismatch": checksum_mismatch,
                "outputs": outputs,
            }
        )
    advisories: list[dict[str, Any]] = []
    current = _runtime_provenance(current_runtime)
    generated_runtime = manifest.get("provenance", {}).get("runtime", {})
    for key in ("openmodelica_version", "omedit_version"):
        old_value = generated_runtime.get(key) if isinstance(generated_runtime, Mapping) else None
        new_value = current.get(key)
        if old_value and new_value and old_value != new_value:
            advisories.append(
                {
                    "code": "tool_version_drift",
                    "tool": key.removesuffix("_version"),
                    "generated_version": old_value,
                    "current_version": new_value,
                    "freshness_invalidation": False,
                }
            )
    return {
        "schema_version": SUMMARY_SCHEMA_VERSION,
        "campaign_id": CAMPAIGN_ID,
        "manifest_exists": True,
        "current_dependency_fingerprint": current_dependency_fingerprint,
        "recorded_dependency_fingerprint": manifest.get("dependency_fingerprint"),
        "states": _aggregate_states(artifacts),
        "artifacts": artifacts,
        "advisories": advisories,
    }


def verify_campaign(
    context: CampaignContext,
    *,
    current_runtime: Mapping[str, Any] | None = None,
    update_manifest: bool = True,
) -> dict[str, Any]:
    """Audit checksums and validate existing outputs independently of review."""

    audit = audit_campaign(context, current_runtime=current_runtime)
    manifest = _load_manifest(context)
    if manifest is None:
        return audit
    manifest_by_id = {item["artifact_id"]: item for item in manifest["artifacts"]}
    verified_artifacts = []
    for audited in audit["artifacts"]:
        prior = manifest_by_id[audited["artifact_id"]]
        validation_results = list(prior.get("validation_results", []))
        checksum_ok = not audited["checksum_mismatch"]
        no_missing = audited["freshness"] != "missing"
        checks_ok = bool(validation_results) and all(bool(item.get("pass")) for item in validation_results)
        validation = "not_run" if not no_missing else "pass" if checksum_ok and checks_ok else "invalid"
        verified = dict(audited)
        verified["validation"] = validation
        verified["validation_results"] = validation_results
        verified_artifacts.append(verified)
        prior["freshness"] = audited["freshness"]
        prior["validation"] = validation
    summary = dict(audit)
    summary["artifacts"] = verified_artifacts
    summary["states"] = _aggregate_states(verified_artifacts)
    if update_manifest:
        manifest["states"] = summary["states"]
        manifest["advisories"] = summary["advisories"]
        manifest["verified_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        _write_json(context.manifest_path, manifest)
    return summary


def markdown_report(summary: Mapping[str, Any], context: CampaignContext) -> str:
    states = summary["states"]
    lines = [
        "# CybSim book reproducible-figures vertical pilot",
        "",
        "> Provisional pilot report; this contract is not frozen or production-ready.",
        "",
        f"- Campaign: `{CAMPAIGN_ID}`",
        f"- Specification: `{str(context.campaign_path.relative_to(context.simulation_root)).replace(chr(92), '/')}`",
        f"- Manifest: `{str(context.manifest_path.relative_to(context.simulation_root)).replace(chr(92), '/')}`",
        f"- Freshness: `{states['freshness']}`",
        f"- Validation: `{states['validation']}`",
        f"- Review: `{states['review']}`",
        "",
        "## Artifacts",
        "",
    ]
    for artifact in summary["artifacts"]:
        lines.append(
            f"- `{artifact['artifact_id']}` ({artifact['kind']}): "
            f"freshness `{artifact['freshness']}`, validation `{artifact['validation']}`, "
            f"review `{artifact['review']}`."
        )
    if summary.get("advisories"):
        lines.extend(["", "## Advisories", ""])
        for advisory in summary["advisories"]:
            lines.append(f"- `{advisory.get('code')}`: {json.dumps(advisory, sort_keys=True)}")
    return "\n".join(lines) + "\n"


def write_report(
    context: CampaignContext,
    *,
    json_path: Path,
    markdown_path: Path,
    current_runtime: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    summary = verify_campaign(context, current_runtime=current_runtime, update_manifest=True)
    _write_json(json_path, summary)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(markdown_report(summary, context), encoding="utf-8")
    return summary


__all__ = [
    "ARTIFACT_KINDS",
    "BookFigureError",
    "CAMPAIGN_ID",
    "CAMPAIGN_SCHEMA_VERSION",
    "CampaignContext",
    "COMPILER_FLAGS",
    "MANIFEST_SCHEMA_VERSION",
    "PlotData",
    "SUMMARY_SCHEMA_VERSION",
    "audit_campaign",
    "build_campaign",
    "create_context",
    "fingerprint",
    "ingest_manual_captures",
    "load_campaign",
    "markdown_report",
    "read_dymola_mat",
    "render_scientific_plot",
    "sha256_file",
    "simulate_campaign",
    "validate_science",
    "verify_campaign",
    "write_normalized_csv",
    "write_report",
]

"""Explicit export helpers for external simulation outcomes and tables."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field, is_dataclass
import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal

import pandas as pd

from .external_adapter import ExternalDiagnostic, ExternalSimulationOutcome, ExternalVariableRef
from .external_datasets import (
    external_outcomes_to_long_dataframe,
    external_outcomes_to_wide_dataframe,
)


ExternalTableFormat = Literal["csv", "parquet"]


@dataclass(frozen=True)
class ExternalExportArtifact:
    """One file written by an external outcome export."""

    logical_name: str
    path: Path
    kind: str
    row_count: int | None = None
    columns: tuple[str, ...] = ()
    description: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", Path(self.path))
        object.__setattr__(self, "columns", tuple(str(column) for column in self.columns))


@dataclass(frozen=True)
class ExternalExportManifest:
    """Structured summary of an external outcome export."""

    output_dir: Path
    artifacts: tuple[ExternalExportArtifact, ...]
    table_format: str = "csv"
    outcome_count: int = 0
    variables: tuple[str, ...] = ()
    include_wide: bool = False
    created_by: str = "core.models_mo.external_exports"
    provenance: Mapping[str, Any] = field(default_factory=dict)
    diagnostics_summary: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "output_dir", Path(self.output_dir))
        object.__setattr__(self, "artifacts", tuple(self.artifacts))
        object.__setattr__(self, "variables", tuple(str(variable) for variable in self.variables))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))
        object.__setattr__(self, "diagnostics_summary", MappingProxyType(dict(self.diagnostics_summary)))

    def to_json_dict(self) -> dict[str, Any]:
        """Return a deterministic JSON-serializable manifest payload."""
        return _json_safe(
            {
                "output_dir": str(self.output_dir),
                "artifacts": [asdict(artifact) for artifact in self.artifacts],
                "table_format": self.table_format,
                "outcome_count": self.outcome_count,
                "variables": list(self.variables),
                "include_wide": self.include_wide,
                "created_by": self.created_by,
                "provenance": dict(self.provenance),
                "diagnostics_summary": dict(self.diagnostics_summary),
            }
        )


@dataclass(frozen=True)
class ExternalLoadedExport:
    """Loaded Phase 9 external export artifacts without outcome reconstruction."""

    manifest: ExternalExportManifest
    output_dir: Path
    long_df: pd.DataFrame | None = None
    wide_df: pd.DataFrame | None = None
    metadata: Mapping[str, Any] | Sequence[Any] | None = None
    diagnostics: Mapping[str, Any] | Sequence[Any] | None = None
    loaded_paths: Mapping[str, Path] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()
    reconstruction_notes: tuple[str, ...] = (
        "ExternalSimulationOutcome reconstruction is not performed by reload helpers. "
        "Phase 9 artifacts preserve tables, metadata, diagnostics, and provenance, "
        "but they do not unambiguously encode every immutable outcome contract field.",
    )

    def __post_init__(self) -> None:
        object.__setattr__(self, "output_dir", Path(self.output_dir))
        object.__setattr__(self, "loaded_paths", MappingProxyType({k: Path(v) for k, v in self.loaded_paths.items()}))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))
        object.__setattr__(self, "warnings", tuple(self.warnings))
        object.__setattr__(self, "reconstruction_notes", tuple(self.reconstruction_notes))


class ExternalExportError(RuntimeError):
    """Raised when external outcome export cannot complete safely."""


class ExternalReloadError(RuntimeError):
    """Raised when a Phase 9 external export cannot be reloaded safely."""


def export_external_outcomes(
    outcomes: Sequence[ExternalSimulationOutcome],
    output_dir: str | Path,
    *,
    variables: Sequence[str | ExternalVariableRef] | str | ExternalVariableRef | None = None,
    case_ids: Sequence[Any] | None = None,
    case_metadata: bool | Sequence[str] | str = False,
    include_wide: bool = False,
    table_format: ExternalTableFormat = "csv",
    overwrite: bool = False,
    index: bool = False,
    include_table_provenance: bool = False,
    include_table_diagnostics: bool = False,
    provenance: Mapping[str, Any] | None = None,
) -> ExternalExportManifest:
    """Export one or more external outcomes to deterministic table and JSON files."""
    outcomes = tuple(outcomes)
    long_df = external_outcomes_to_long_dataframe(
        outcomes,
        variables=variables,
        case_ids=case_ids,
        case_metadata=case_metadata,
        include_provenance=include_table_provenance,
        include_diagnostics=include_table_diagnostics,
    )
    wide_df = (
        external_outcomes_to_wide_dataframe(
            outcomes,
            variables=variables,
            case_ids=case_ids,
            case_metadata=case_metadata,
            include_units=True,
            include_provenance=include_table_provenance,
            include_diagnostics=include_table_diagnostics,
        )
        if include_wide
        else None
    )
    selected_variables = tuple(str(value) for value in long_df["VAR"].drop_duplicates()) if "VAR" in long_df else ()
    return export_external_outcome_tables(
        output_dir,
        long_df=long_df,
        wide_df=wide_df,
        metadata=_metadata_payload_from_outcomes(outcomes),
        diagnostics=_diagnostics_payload_from_outcomes(outcomes),
        table_format=table_format,
        overwrite=overwrite,
        index=index,
        provenance=provenance,
        outcome_count=len(outcomes),
        selected_variables=selected_variables,
    )


def export_external_outcome_tables(
    output_dir: str | Path,
    *,
    long_df: pd.DataFrame,
    wide_df: pd.DataFrame | None = None,
    metadata: Mapping[str, Any] | Sequence[Any] | None = None,
    diagnostics: Mapping[str, Any] | Sequence[Any] | None = None,
    table_format: ExternalTableFormat = "csv",
    overwrite: bool = False,
    index: bool = False,
    provenance: Mapping[str, Any] | None = None,
    outcome_count: int = 0,
    selected_variables: Sequence[str] | None = None,
) -> ExternalExportManifest:
    """Write external outcome tables and JSON sidecars to disk."""
    output_path = Path(output_dir)
    _validate_table_format(table_format)
    output_path.mkdir(parents=True, exist_ok=True)

    paths = external_export_paths(output_path, table_format=table_format, include_wide=wide_df is not None)
    _check_overwrite(paths.values(), overwrite=overwrite)

    artifacts: list[ExternalExportArtifact] = []
    long_path = paths["long"]
    _write_table(long_df, long_path, table_format=table_format, index=index)
    artifacts.append(_table_artifact("long", long_path, table_format, long_df, "Long external outcome table."))

    if wide_df is not None:
        wide_path = paths["wide"]
        _write_table(wide_df, wide_path, table_format=table_format, index=index)
        artifacts.append(_table_artifact("wide", wide_path, table_format, wide_df, "Wide external outcome table."))

    metadata_payload = _json_safe(metadata if metadata is not None else {})
    metadata_path = paths["metadata"]
    _write_json(metadata_payload, metadata_path)
    artifacts.append(
        ExternalExportArtifact(
            logical_name="metadata",
            path=metadata_path,
            kind="json",
            description="External outcome metadata and provenance sidecar.",
        )
    )

    diagnostics_payload = _json_safe(diagnostics if diagnostics is not None else [])
    diagnostics_path = paths["diagnostics"]
    _write_json(diagnostics_payload, diagnostics_path)
    artifacts.append(
        ExternalExportArtifact(
            logical_name="diagnostics",
            path=diagnostics_path,
            kind="json",
            description="External outcome diagnostics sidecar.",
        )
    )

    manifest_path = paths["manifest"]
    artifacts.append(
        ExternalExportArtifact(
            logical_name="manifest",
            path=manifest_path,
            kind="json",
            description="External export manifest.",
        )
    )
    manifest = ExternalExportManifest(
        output_dir=output_path,
        artifacts=tuple(artifacts),
        table_format=table_format,
        outcome_count=int(outcome_count),
        variables=tuple(selected_variables if selected_variables is not None else _variables_from_long_df(long_df)),
        include_wide=wide_df is not None,
        provenance=dict(provenance or {}),
        diagnostics_summary=_diagnostics_summary(diagnostics_payload),
    )
    write_external_export_manifest(manifest, manifest_path, overwrite=True)
    return manifest


def write_external_export_manifest(
    manifest: ExternalExportManifest,
    path: str | Path | None = None,
    *,
    overwrite: bool = False,
) -> Path:
    """Write an external export manifest JSON file."""
    manifest_path = Path(path) if path is not None else _artifact_path(manifest.output_dir, "manifest", "json")
    _check_overwrite((manifest_path,), overwrite=overwrite)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(manifest.to_json_dict(), manifest_path)
    return manifest_path


def external_export_paths(
    output_dir: str | Path,
    *,
    table_format: ExternalTableFormat = "csv",
    include_wide: bool = False,
) -> dict[str, Path]:
    """Return deterministic external export artifact paths."""
    _validate_table_format(table_format)
    root = Path(output_dir)
    paths = {
        "long": _artifact_path(root, "long", table_format),
        "metadata": _artifact_path(root, "metadata", "json"),
        "diagnostics": _artifact_path(root, "diagnostics", "json"),
        "manifest": _artifact_path(root, "manifest", "json"),
    }
    if include_wide:
        paths["wide"] = _artifact_path(root, "wide", table_format)
    return paths


def load_external_export_manifest(path: str | Path) -> ExternalExportManifest:
    """Load and validate an external export manifest JSON file."""
    manifest_path = Path(path)
    if manifest_path.is_dir():
        manifest_path = manifest_path / "external_manifest.json"
    if not manifest_path.is_file():
        raise ExternalReloadError(f"External export manifest not found: {manifest_path}")
    payload = _read_json_file(manifest_path, logical_name="manifest")
    if not isinstance(payload, Mapping):
        raise ExternalReloadError(f"External export manifest must be a JSON object: {manifest_path}")
    return _manifest_from_payload(payload, manifest_path=manifest_path)


def load_external_export_tables(
    path: str | Path,
    *,
    strict: bool = True,
) -> dict[str, pd.DataFrame]:
    """Load long/wide tables listed in a Phase 9 external export manifest."""
    loaded = load_external_export(path, strict=strict)
    tables: dict[str, pd.DataFrame] = {}
    if loaded.long_df is not None:
        tables["long"] = loaded.long_df
    if loaded.wide_df is not None:
        tables["wide"] = loaded.wide_df
    return tables


def load_external_export(path: str | Path, *, strict: bool = True) -> ExternalLoadedExport:
    """Load Phase 9 external export artifacts from a manifest path or directory."""
    manifest_path = Path(path)
    if manifest_path.is_dir():
        manifest_path = manifest_path / "external_manifest.json"
    manifest = load_external_export_manifest(manifest_path)
    warnings: list[str] = []
    loaded_paths: dict[str, Path] = {"manifest": manifest_path}
    long_df: pd.DataFrame | None = None
    wide_df: pd.DataFrame | None = None
    metadata: Mapping[str, Any] | Sequence[Any] | None = None
    diagnostics: Mapping[str, Any] | Sequence[Any] | None = None

    for artifact in manifest.artifacts:
        artifact_path = _resolve_artifact_path(artifact.path, manifest_path=manifest_path)
        if artifact.logical_name == "manifest":
            loaded_paths["manifest"] = artifact_path
            continue
        if not artifact_path.exists():
            message = f"Manifest-listed external export artifact is missing: {artifact_path}"
            if strict or artifact.logical_name not in {"wide", "metadata", "diagnostics"}:
                raise ExternalReloadError(message)
            warnings.append(message)
            continue

        if artifact.logical_name == "long":
            long_df = _read_table_artifact(artifact, artifact_path)
            _validate_loaded_table(artifact, long_df)
            loaded_paths["long"] = artifact_path
        elif artifact.logical_name == "wide":
            wide_df = _read_table_artifact(artifact, artifact_path)
            _validate_loaded_table(artifact, wide_df)
            loaded_paths["wide"] = artifact_path
        elif artifact.logical_name == "metadata":
            metadata = _read_json_file(artifact_path, logical_name="metadata")
            loaded_paths["metadata"] = artifact_path
        elif artifact.logical_name == "diagnostics":
            diagnostics = _read_json_file(artifact_path, logical_name="diagnostics")
            loaded_paths["diagnostics"] = artifact_path
        else:
            message = f"Unsupported external export artifact logical name: {artifact.logical_name!r}"
            if strict:
                raise ExternalReloadError(message)
            warnings.append(message)

    if long_df is None:
        raise ExternalReloadError("External export manifest does not provide a loadable long table artifact.")

    return ExternalLoadedExport(
        manifest=manifest,
        output_dir=manifest.output_dir,
        long_df=long_df,
        wide_df=wide_df,
        metadata=metadata,
        diagnostics=diagnostics,
        loaded_paths=loaded_paths,
        provenance=dict(manifest.provenance),
        warnings=tuple(warnings),
    )


def validate_external_export(path: str | Path, *, strict: bool = True) -> ExternalLoadedExport:
    """Validate that a Phase 9 external export can be loaded."""
    return load_external_export(path, strict=strict)


def _artifact_path(output_dir: Path, logical_name: str, kind: str) -> Path:
    return output_dir / f"external_{logical_name}.{kind}"


def _table_artifact(
    logical_name: str,
    path: Path,
    table_format: str,
    df: pd.DataFrame,
    description: str,
) -> ExternalExportArtifact:
    return ExternalExportArtifact(
        logical_name=logical_name,
        path=path,
        kind=table_format,
        row_count=int(len(df)),
        columns=tuple(str(column) for column in df.columns),
        description=description,
    )


def _write_table(df: pd.DataFrame, path: Path, *, table_format: str, index: bool) -> None:
    if table_format == "csv":
        df.to_csv(path, index=index, encoding="utf-8")
        return
    if table_format == "parquet":
        try:
            df.to_parquet(path, index=index)
        except (ImportError, ModuleNotFoundError) as exc:
            raise ExternalExportError(
                "Parquet export requires an installed pandas parquet backend such as pyarrow or fastparquet."
            ) from exc
        return
    raise ExternalExportError(f"Unsupported external export table format: {table_format!r}.")


def _write_json(payload: Any, path: Path) -> None:
    with path.open("w", encoding="utf-8") as fh:
        json.dump(_json_safe(payload), fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")


def _check_overwrite(paths: Sequence[Path], *, overwrite: bool) -> None:
    existing = [path for path in paths if Path(path).exists()]
    if existing and not overwrite:
        raise ExternalExportError(
            "External export output already exists; pass overwrite=True to replace: "
            + ", ".join(str(path) for path in existing)
        )


def _validate_table_format(table_format: str) -> None:
    if table_format not in {"csv", "parquet"}:
        raise ExternalExportError(f"Unsupported external export table format: {table_format!r}.")


def _validate_artifact_kind(kind: str) -> None:
    if kind not in {"csv", "parquet", "json"}:
        raise ExternalReloadError(f"Unsupported external export artifact format: {kind!r}.")


def _read_table_artifact(artifact: ExternalExportArtifact, path: Path) -> pd.DataFrame:
    _validate_artifact_kind(artifact.kind)
    if artifact.kind == "csv":
        return pd.read_csv(path)
    if artifact.kind == "parquet":
        try:
            return pd.read_parquet(path)
        except (ImportError, ModuleNotFoundError) as exc:
            raise ExternalReloadError(
                "Parquet reload requires an installed pandas parquet backend such as pyarrow or fastparquet."
            ) from exc
    raise ExternalReloadError(f"Artifact {artifact.logical_name!r} is not a tabular artifact: {artifact.kind!r}.")


def _validate_loaded_table(artifact: ExternalExportArtifact, df: pd.DataFrame) -> None:
    if artifact.row_count is not None and len(df) != artifact.row_count:
        raise ExternalReloadError(
            f"Artifact {artifact.logical_name!r} row count mismatch: "
            f"manifest={artifact.row_count}, loaded={len(df)}."
        )
    expected_columns = tuple(artifact.columns)
    if expected_columns and tuple(str(column) for column in df.columns) != expected_columns:
        raise ExternalReloadError(
            f"Artifact {artifact.logical_name!r} column mismatch: "
            f"manifest={list(expected_columns)!r}, loaded={list(df.columns)!r}."
        )


def _read_json_file(path: Path, *, logical_name: str) -> Any:
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        raise ExternalReloadError(f"Malformed external export {logical_name} JSON: {path}") from exc
    except OSError as exc:
        raise ExternalReloadError(f"Could not read external export {logical_name} JSON: {path}") from exc


def _manifest_from_payload(payload: Mapping[str, Any], *, manifest_path: Path) -> ExternalExportManifest:
    try:
        artifacts_payload = payload["artifacts"]
        if not isinstance(artifacts_payload, Sequence) or isinstance(artifacts_payload, (str, bytes)):
            raise TypeError("artifacts must be a list")
        artifacts = tuple(_artifact_from_payload(item, manifest_path=manifest_path) for item in artifacts_payload)
        output_dir = _resolve_manifest_output_dir(payload.get("output_dir"), manifest_path=manifest_path)
        manifest = ExternalExportManifest(
            output_dir=output_dir,
            artifacts=artifacts,
            table_format=str(payload.get("table_format", "csv")),
            outcome_count=int(payload.get("outcome_count", 0)),
            variables=tuple(str(variable) for variable in payload.get("variables", ())),
            include_wide=bool(payload.get("include_wide", False)),
            created_by=str(payload.get("created_by", "core.models_mo.external_exports")),
            provenance=payload.get("provenance", {}) if isinstance(payload.get("provenance", {}), Mapping) else {},
            diagnostics_summary=(
                payload.get("diagnostics_summary", {})
                if isinstance(payload.get("diagnostics_summary", {}), Mapping)
                else {}
            ),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ExternalReloadError(f"Malformed external export manifest: {manifest_path}") from exc
    _validate_manifest_contract(manifest, manifest_path=manifest_path)
    return manifest


def _artifact_from_payload(payload: Any, *, manifest_path: Path) -> ExternalExportArtifact:
    if not isinstance(payload, Mapping):
        raise TypeError("artifact entries must be objects")
    kind = str(payload.get("kind", ""))
    _validate_artifact_kind(kind)
    return ExternalExportArtifact(
        logical_name=str(payload["logical_name"]),
        path=_resolve_artifact_path(Path(str(payload["path"])), manifest_path=manifest_path),
        kind=kind,
        row_count=None if payload.get("row_count") is None else int(payload["row_count"]),
        columns=tuple(str(column) for column in payload.get("columns", ())),
        description=None if payload.get("description") is None else str(payload.get("description")),
    )


def _resolve_manifest_output_dir(value: Any, *, manifest_path: Path) -> Path:
    if value in (None, ""):
        return manifest_path.parent
    path = Path(str(value))
    if path.is_absolute():
        return path
    return (manifest_path.parent / path).resolve()


def _resolve_artifact_path(path: Path, *, manifest_path: Path) -> Path:
    if path.is_absolute():
        return path
    return (manifest_path.parent / path).resolve()


def _validate_manifest_contract(manifest: ExternalExportManifest, *, manifest_path: Path) -> None:
    logical_names = [artifact.logical_name for artifact in manifest.artifacts]
    if "manifest" not in logical_names:
        raise ExternalReloadError(f"External export manifest does not list a manifest artifact: {manifest_path}")
    if "long" not in logical_names:
        raise ExternalReloadError(f"External export manifest does not list a long table artifact: {manifest_path}")
    if manifest.include_wide and "wide" not in logical_names:
        raise ExternalReloadError(f"External export manifest declares include_wide without a wide artifact: {manifest_path}")
    duplicate_names = sorted({name for name in logical_names if logical_names.count(name) > 1})
    if duplicate_names:
        raise ExternalReloadError(
            "External export manifest contains duplicate artifact logical names: "
            + ", ".join(duplicate_names)
        )


def _variables_from_long_df(long_df: pd.DataFrame) -> tuple[str, ...]:
    if "VAR" not in long_df:
        return ()
    return tuple(str(value) for value in long_df["VAR"].drop_duplicates())


def _metadata_payload_from_outcomes(outcomes: Sequence[ExternalSimulationOutcome]) -> dict[str, Any]:
    return {
        "outcomes": [
            {
                "case_idx": idx,
                "case_id": _case_id_from_outcome(outcome, idx),
                "model": {
                    "name": outcome.model.name,
                    "backend_family": outcome.model.backend_family,
                    "artifact_path": outcome.model.artifact_path,
                    "source_model_name": outcome.model.source_model_name,
                    "provenance": dict(outcome.model.provenance),
                },
                "backend": outcome.backend_name,
                "variables": [
                    {
                        "name": variable.name,
                        "external_name": variable.external_name,
                        "role": variable.role,
                        "unit": variable.unit,
                        "description": variable.description,
                        "value_reference": variable.value_reference,
                        "provenance": dict(variable.provenance),
                    }
                    for variable in outcome.variables
                ],
                "provenance": dict(outcome.provenance),
                "spec_provenance": dict(outcome.spec.provenance) if outcome.spec is not None else {},
            }
            for idx, outcome in enumerate(outcomes)
        ]
    }


def _diagnostics_payload_from_outcomes(outcomes: Sequence[ExternalSimulationOutcome]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, outcome in enumerate(outcomes):
        case_id = _case_id_from_outcome(outcome, idx)
        for diagnostic in outcome.diagnostics:
            rows.append(
                {
                    "case_idx": idx,
                    "case_id": case_id,
                    "diagnostic": _diagnostic_payload(diagnostic),
                }
            )
    return rows


def _diagnostic_payload(diagnostic: ExternalDiagnostic) -> dict[str, Any]:
    return {
        "message": diagnostic.message,
        "severity": diagnostic.severity,
        "backend": diagnostic.backend,
        "source": diagnostic.source,
        "exception_type": diagnostic.exception_type,
        "exception_message": diagnostic.exception_message,
    }


def _diagnostics_summary(diagnostics_payload: Any) -> dict[str, Any]:
    if not isinstance(diagnostics_payload, Sequence) or isinstance(diagnostics_payload, (str, bytes)):
        return {"count": 0}
    severity_counts: dict[str, int] = {}
    for item in diagnostics_payload:
        diagnostic = item.get("diagnostic", {}) if isinstance(item, Mapping) else {}
        severity = str(diagnostic.get("severity", "unknown"))
        severity_counts[severity] = severity_counts.get(severity, 0) + 1
    return {"count": len(diagnostics_payload), "severity_counts": severity_counts}


def _case_id_from_outcome(outcome: ExternalSimulationOutcome, case_idx: int) -> Any:
    spec_provenance: dict[str, Any] = {}
    if outcome.spec is not None:
        spec_provenance.update(dict(outcome.spec.provenance))
    spec_from_outcome = outcome.provenance.get("spec", {})
    if isinstance(spec_from_outcome, Mapping):
        spec_provenance.update(dict(spec_from_outcome))
    return spec_provenance.get("case_id", case_idx)


def _json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return _json_safe(asdict(value))
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [_json_safe(item) for item in value]
    if hasattr(value, "item"):
        try:
            return _json_safe(value.item())
        except Exception:
            pass
    return str(value)


__all__ = [
    "ExternalExportArtifact",
    "ExternalExportError",
    "ExternalExportManifest",
    "ExternalLoadedExport",
    "ExternalReloadError",
    "export_external_outcome_tables",
    "export_external_outcomes",
    "external_export_paths",
    "load_external_export",
    "load_external_export_manifest",
    "load_external_export_tables",
    "validate_external_export",
    "write_external_export_manifest",
]

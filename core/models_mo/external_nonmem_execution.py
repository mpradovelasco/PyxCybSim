"""Fake-first optional execution bridge for table-only NONMEM exports.

This module consumes :class:`ExternalNONMEMExportArtifact` objects produced by
``external_pk_exports`` and creates separate execution-result artifacts. It does
not mutate export artifacts, discover NONMEM installations, or run external
programs.
"""

from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass
from hashlib import sha256
import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable, Literal, Mapping, Sequence

import pandas as pd

from .external_exports import ExternalExportArtifact, ExternalExportManifest
from .external_pk_exports import (
    EXTERNAL_PK_EXPORT_SCHEMA_ID,
    EXTERNAL_PK_EXPORT_TABLE_CONTRACT,
    ExternalNONMEMExportArtifact,
    ExternalNONMEMExportSpec,
    ExternalObservationMapping,
)


NONMEMExecutionSeverity = Literal["info", "warning", "error"]
NONMEMExecutionBackend = Literal["fake"]

EXTERNAL_NONMEM_EXECUTION_SCHEMA_ID = "pyxcybsim.external_nonmem_execution"
EXTERNAL_NONMEM_EXECUTION_SCHEMA_VERSION = "1.0"
EXTERNAL_NONMEM_EXECUTION_ARTIFACT_FAMILY = "external_nonmem_execution"


class ExternalNONMEMExecutionError(RuntimeError):
    """Raised when the optional NONMEM execution bridge cannot proceed."""

    def __init__(
        self,
        message: str,
        diagnostics: Sequence["ExternalNONMEMExecutionDiagnostic"] = (),
    ) -> None:
        super().__init__(message)
        self.diagnostics = tuple(diagnostics)


@dataclass(frozen=True)
class ExternalNONMEMExecutionDiagnostic:
    """Structured diagnostic emitted by the optional NONMEM execution bridge."""

    code: str
    message: str
    severity: NONMEMExecutionSeverity = "error"
    stage: str | None = None
    table: str | None = None
    column: str | None = None
    row: int | None = None
    subject_id: Any | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.severity not in {"info", "warning", "error"}:
            raise ValueError("severity must be 'info', 'warning', or 'error'.")
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalNONMEMRuntimeSpec:
    """Runtime policy for the fake-first optional NONMEM bridge."""

    backend: NONMEMExecutionBackend = "fake"
    allow_real_execution: bool = False
    timeout_seconds: float | None = None
    working_directory_policy: str = "artifact_root"
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.backend != "fake":
            raise ValueError("backend must be 'fake' in Phase 11.")
        if self.allow_real_execution:
            raise ValueError("Phase 11 does not allow real NONMEM execution.")
        if self.timeout_seconds is not None and float(self.timeout_seconds) <= 0:
            raise ValueError("timeout_seconds must be positive when provided.")
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class ExternalNONMEMExecutionSpec:
    """Explicit execution descriptor for a table-only NONMEM export artifact."""

    runtime: ExternalNONMEMRuntimeSpec = field(default_factory=ExternalNONMEMRuntimeSpec)
    run_name: str = "nonmem_fake_run"
    model_name: str | None = None
    control_stream_name: str | None = None
    required_result_columns: Sequence[str] = ("PARAM", "VALUE")
    runner_name: str | None = None
    parser_metadata: Mapping[str, Any] = field(default_factory=dict)
    control_stream_provenance: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.runtime, ExternalNONMEMRuntimeSpec):
            raise TypeError("runtime must be an ExternalNONMEMRuntimeSpec.")
        run_name = str(self.run_name).strip()
        if not run_name:
            raise ValueError("run_name must be non-empty.")
        required = tuple(str(column).strip() for column in self.required_result_columns)
        if not required or any(not column for column in required):
            raise ValueError("required_result_columns must contain non-empty column names.")
        object.__setattr__(self, "run_name", run_name)
        object.__setattr__(self, "required_result_columns", required)
        object.__setattr__(self, "parser_metadata", MappingProxyType(dict(self.parser_metadata)))
        object.__setattr__(self, "control_stream_provenance", MappingProxyType(dict(self.control_stream_provenance)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalNONMEMExecutionRequest:
    """Runner-facing request prepared from a table-only NONMEM export artifact."""

    events_table: pd.DataFrame
    spec: ExternalNONMEMExecutionSpec
    observation_variables: tuple[str, ...]
    observation_value_column: str
    input_metadata: Mapping[str, Any]
    input_provenance: Mapping[str, Any]
    input_manifest_reference: Mapping[str, Any]
    input_table_checksums: Mapping[str, Any]
    prepared_argument_vector: tuple[str, ...] = ()
    diagnostics: tuple[ExternalNONMEMExecutionDiagnostic, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "events_table", self.events_table.copy())
        object.__setattr__(self, "observation_variables", tuple(str(item) for item in self.observation_variables))
        object.__setattr__(self, "input_metadata", MappingProxyType(dict(self.input_metadata)))
        object.__setattr__(self, "input_provenance", MappingProxyType(dict(self.input_provenance)))
        object.__setattr__(self, "input_manifest_reference", MappingProxyType(dict(self.input_manifest_reference)))
        object.__setattr__(self, "input_table_checksums", MappingProxyType(dict(self.input_table_checksums)))
        object.__setattr__(self, "prepared_argument_vector", tuple(str(item) for item in self.prepared_argument_vector))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))

    @property
    def tables(self) -> dict[str, pd.DataFrame]:
        """Return copies under names used by this bridge."""
        return {"nonmem_events": self.events_table.copy()}


@dataclass(frozen=True)
class ExternalNONMEMExecutionResult:
    """Successful fake-first NONMEM workflow result."""

    request: ExternalNONMEMExecutionRequest
    raw_results: pd.DataFrame
    diagnostics: tuple[ExternalNONMEMExecutionDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    manifest: ExternalExportManifest | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "raw_results", self.raw_results.copy())
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalNONMEMFailedExecution:
    """Structured failed or skipped fake-first NONMEM workflow result."""

    request: ExternalNONMEMExecutionRequest | None
    spec: ExternalNONMEMExecutionSpec
    error_message: str
    exception_type: str | None = None
    diagnostics: tuple[ExternalNONMEMExecutionDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    manifest: ExternalExportManifest | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


ExternalNONMEMRunner = Callable[[ExternalNONMEMExecutionRequest], Any]


def load_external_nonmem_export_artifact(path: str | Path) -> ExternalNONMEMExportArtifact:
    """Load a written table-only NONMEM export directory or manifest path."""
    root = Path(path)
    if root.is_file():
        manifest_path = root
        root = manifest_path.parent
    else:
        manifest_path = root / "external_pk_export_manifest.json"
    events_path = root / "nonmem_events.csv"
    metadata_path = root / "external_pk_export_metadata.json"
    diagnostics_path = root / "external_pk_export_diagnostics.json"
    for required_path in (events_path, metadata_path, manifest_path):
        if not required_path.is_file():
            raise ExternalNONMEMExecutionError(f"Required table-only NONMEM export artifact is missing: {required_path}")
    events = pd.read_csv(events_path)
    metadata_payload = _read_json(metadata_path)
    manifest_payload = _read_json(manifest_path)
    diagnostics_payload = _read_json(diagnostics_path) if diagnostics_path.is_file() else []
    metadata = dict(metadata_payload.get("metadata", metadata_payload))
    provenance = dict(metadata_payload.get("provenance", {}))
    value_column = str(metadata.get("observation_value_column", "DV"))
    variables = tuple(str(item) for item in metadata.get("observation_variables", ()))
    observations = tuple(
        ExternalObservationMapping(
            variable,
            output_column=value_column,
            metadata={"loaded_from_manifest": True, "nonmem_output_column_explicit": True},
        )
        for variable in variables
    ) or (ExternalObservationMapping("unknown", output_column=value_column, metadata={"loaded_from_manifest": True}),)
    manifest = _manifest_from_payload(manifest_payload, manifest_path=manifest_path)
    spec = ExternalNONMEMExportSpec(
        observations=observations,
        allow_missing_dose=True,
        provenance={"loaded_from_manifest": str(manifest_path)},
    )
    return ExternalNONMEMExportArtifact(
        events_table=events,
        spec=spec,
        diagnostics=tuple(_diagnostics_from_payload(diagnostics_payload)),
        metadata=metadata,
        provenance=provenance,
        manifest=manifest,
    )


def prepare_external_nonmem_execution_request(
    artifact: ExternalNONMEMExportArtifact,
    spec: ExternalNONMEMExecutionSpec | None = None,
) -> ExternalNONMEMExecutionRequest:
    """Validate and prepare a runner-facing request from a table-only export."""
    execution_spec = spec or ExternalNONMEMExecutionSpec()
    _validate_input_artifact(artifact)
    events = artifact.events_table.copy()
    value_column = str(artifact.metadata.get("observation_value_column", _value_column_from_spec(artifact.spec)))
    return ExternalNONMEMExecutionRequest(
        events_table=events,
        spec=execution_spec,
        observation_variables=tuple(str(item) for item in artifact.metadata.get("observation_variables", ())),
        observation_value_column=value_column,
        input_metadata=dict(artifact.metadata),
        input_provenance=dict(artifact.provenance),
        input_manifest_reference=_manifest_reference(artifact.manifest),
        input_table_checksums={"nonmem_events": _table_fingerprint(events)},
        prepared_argument_vector=(),
        diagnostics=_input_diagnostics(artifact),
    )


def run_external_nonmem_execution(
    artifact: ExternalNONMEMExportArtifact,
    spec: ExternalNONMEMExecutionSpec | None = None,
    *,
    runner: ExternalNONMEMRunner | None = None,
    raise_on_failure: bool = False,
) -> ExternalNONMEMExecutionResult | ExternalNONMEMFailedExecution:
    """Run the optional NONMEM bridge with a fake-first default runner."""
    execution_spec = spec or ExternalNONMEMExecutionSpec()
    request: ExternalNONMEMExecutionRequest | None = None
    try:
        request = prepare_external_nonmem_execution_request(artifact, execution_spec)
        selected_runner, backend, runner_name = _select_runner(execution_spec, runner)
        raw_object = selected_runner(request)
        raw_results = _coerce_raw_results(raw_object, execution_spec)
        diagnostics = (
            *request.diagnostics,
            ExternalNONMEMExecutionDiagnostic(
                code="execution_completed",
                message="External NONMEM fake-first workflow completed.",
                severity="info",
                stage="run",
                provenance={"backend": backend, "runner_name": runner_name},
            ),
        )
        metadata = _success_metadata(request, raw_results=raw_results, backend=backend, runner_name=runner_name)
        provenance = _result_provenance(request, backend=backend, runner_name=runner_name)
        return ExternalNONMEMExecutionResult(
            request=request,
            raw_results=raw_results,
            diagnostics=diagnostics,
            metadata=metadata,
            provenance=provenance,
        )
    except Exception as exc:
        failure = _failed_execution(exc, request=request, spec=execution_spec)
        if raise_on_failure:
            if isinstance(exc, ExternalNONMEMExecutionError):
                raise
            raise ExternalNONMEMExecutionError(failure.error_message, diagnostics=failure.diagnostics) from exc
        return failure


def fake_external_nonmem_runner(request: ExternalNONMEMExecutionRequest) -> pd.DataFrame:
    """Return deterministic NONMEM-shaped rows without running NONMEM."""
    events = request.events_table
    value_column = request.observation_value_column
    observed = events[pd.to_numeric(events.get("EVID"), errors="coerce") == 0].copy()
    rows: list[dict[str, Any]] = []
    ids = list(dict.fromkeys(observed["ID"].tolist())) if "ID" in observed else []
    for order, subject_id in enumerate(ids):
        subject = observed[observed["ID"] == subject_id]
        values = pd.to_numeric(subject[value_column], errors="coerce") if value_column in subject else pd.Series(dtype=float)
        rows.extend(
            [
                {
                    "ID": subject_id,
                    "PARAM": "n_observations",
                    "VALUE": float(len(subject)),
                    "SOURCE": "fake_external_nonmem_runner",
                    "fake_subject_order": order,
                },
                {
                    "ID": subject_id,
                    "PARAM": "max_observation",
                    "VALUE": float(values.max()) if not values.empty else float("nan"),
                    "SOURCE": "fake_external_nonmem_runner",
                    "fake_subject_order": order,
                },
            ]
        )
    dose_count = int((pd.to_numeric(events.get("EVID"), errors="coerce") != 0).sum()) if "EVID" in events else 0
    rows.append(
        {
            "ID": "__all__",
            "PARAM": "n_dose_rows",
            "VALUE": float(dose_count),
            "SOURCE": "fake_external_nonmem_runner",
            "fake_subject_order": -1,
        }
    )
    return pd.DataFrame.from_records(
        rows,
        columns=("ID", "PARAM", "VALUE", "SOURCE", "fake_subject_order"),
    )


def parse_nonmem_results_fixture(source: str | Path | pd.DataFrame) -> pd.DataFrame:
    """Parse a small fixture table representing normalized NONMEM output."""
    table = source.copy() if isinstance(source, pd.DataFrame) else pd.read_csv(Path(source))
    _require_columns(table, ("PARAM", "VALUE"), table="nonmem_results_fixture")
    parsed = table.copy()
    parsed["VALUE"] = pd.to_numeric(parsed["VALUE"], errors="coerce")
    if bool(parsed["VALUE"].isna().any()):
        first = int(parsed.index[parsed["VALUE"].isna()][0])
        _raise(
            "non_finite_result_value",
            "NONMEM fixture result VALUE column contains non-numeric values.",
            stage="parse",
            table="nonmem_results_fixture",
            column="VALUE",
            row=first,
        )
    return parsed


def parse_nonmem_listing_diagnostics(source: str | Path) -> tuple[ExternalNONMEMExecutionDiagnostic, ...]:
    """Parse fixture listing text into structured diagnostics."""
    text = _listing_text(source)
    diagnostics: list[ExternalNONMEMExecutionDiagnostic] = []
    for idx, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        upper = stripped.upper()
        if not stripped:
            continue
        if "MINIMIZATION SUCCESSFUL" in upper:
            diagnostics.append(
                ExternalNONMEMExecutionDiagnostic(
                    code="minimization_successful",
                    message=stripped,
                    severity="info",
                    stage="parse",
                    row=idx,
                )
            )
        elif "WARNING" in upper:
            diagnostics.append(
                ExternalNONMEMExecutionDiagnostic(
                    code="listing_warning",
                    message=stripped,
                    severity="warning",
                    stage="parse",
                    row=idx,
                )
            )
        elif "ERROR" in upper or "TERMINATED" in upper or "LICENSE" in upper:
            diagnostics.append(
                ExternalNONMEMExecutionDiagnostic(
                    code="listing_error",
                    message=stripped,
                    severity="error",
                    stage="parse",
                    row=idx,
                )
            )
    if not diagnostics:
        diagnostics.append(
            ExternalNONMEMExecutionDiagnostic(
                code="listing_unclassified",
                message="NONMEM fixture listing contained no recognized status lines.",
                severity="warning",
                stage="parse",
            )
        )
    return tuple(diagnostics)


def write_external_nonmem_execution(
    execution: ExternalNONMEMExecutionResult | ExternalNONMEMFailedExecution,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
    index: bool = False,
) -> ExternalNONMEMExecutionResult | ExternalNONMEMFailedExecution:
    """Write execution result or failure artifacts to deterministic files."""
    output_path = Path(output_dir)
    include_raw = isinstance(execution, ExternalNONMEMExecutionResult)
    paths = external_nonmem_execution_paths(output_path, include_raw_results=include_raw)
    _check_overwrite(paths.values(), overwrite=overwrite)
    output_path.mkdir(parents=True, exist_ok=True)

    artifacts: list[ExternalExportArtifact] = []
    if include_raw:
        execution.raw_results.to_csv(paths["raw_results"], index=index)
        artifacts.append(
            _table_artifact(
                "nonmem_raw_results",
                paths["raw_results"],
                execution.raw_results,
                description="Raw fake-first NONMEM workflow results.",
            )
        )

    _write_json(dict(execution.metadata), paths["metadata"])
    _write_json([_diagnostic_payload(item) for item in execution.diagnostics], paths["diagnostics"])
    artifacts.extend(
        (
            ExternalExportArtifact(
                "metadata",
                paths["metadata"],
                "json",
                description="External NONMEM execution metadata.",
            ),
            ExternalExportArtifact(
                "diagnostics",
                paths["diagnostics"],
                "json",
                description="External NONMEM execution diagnostics.",
            ),
            ExternalExportArtifact(
                "manifest",
                paths["manifest"],
                "json",
                description="External NONMEM execution manifest.",
            ),
        )
    )
    manifest = ExternalExportManifest(
        output_dir=output_path,
        artifacts=tuple(artifacts),
        table_format="csv",
        outcome_count=0,
        variables=_manifest_variables(execution),
        created_by="core.models_mo.external_nonmem_execution",
        provenance=execution.provenance,
        diagnostics_summary=_diagnostics_summary(execution.diagnostics),
    )
    _write_json(manifest.to_json_dict(), paths["manifest"])
    if isinstance(execution, ExternalNONMEMExecutionResult):
        return ExternalNONMEMExecutionResult(
            request=execution.request,
            raw_results=execution.raw_results,
            diagnostics=execution.diagnostics,
            metadata=execution.metadata,
            provenance=execution.provenance,
            manifest=manifest,
        )
    return ExternalNONMEMFailedExecution(
        request=execution.request,
        spec=execution.spec,
        error_message=execution.error_message,
        exception_type=execution.exception_type,
        diagnostics=execution.diagnostics,
        metadata=execution.metadata,
        provenance=execution.provenance,
        manifest=manifest,
    )


def external_nonmem_execution_paths(
    output_dir: str | Path,
    *,
    include_raw_results: bool = True,
) -> dict[str, Path]:
    """Return deterministic external NONMEM execution artifact paths."""
    root = Path(output_dir)
    paths = {
        "metadata": root / "external_nonmem_execution_metadata.json",
        "diagnostics": root / "external_nonmem_execution_diagnostics.json",
        "manifest": root / "external_nonmem_execution_manifest.json",
    }
    if include_raw_results:
        paths["raw_results"] = root / "nonmem_raw_results.csv"
    return paths


def _validate_input_artifact(artifact: ExternalNONMEMExportArtifact) -> None:
    if not isinstance(artifact, ExternalNONMEMExportArtifact):
        _raise(
            "invalid_input_artifact",
            "External NONMEM execution requires an ExternalNONMEMExportArtifact.",
            stage="prepare",
        )
    metadata = dict(artifact.metadata)
    checks = {
        "schema_id": EXTERNAL_PK_EXPORT_SCHEMA_ID,
        "artifact_family": "external_pk_export",
        "table_contract": EXTERNAL_PK_EXPORT_TABLE_CONTRACT,
        "kind": "nonmem",
        "table_only": True,
        "external_tool_execution": False,
        "r_execution_performed": False,
        "nonmem_execution_performed": False,
        "dose_tables_used_as_solver_inputs": False,
    }
    for key, expected in checks.items():
        if metadata.get(key) != expected:
            _raise(
                "invalid_input_contract",
                f"Input NONMEM export metadata {key!r} must be {expected!r}.",
                stage="prepare",
                provenance={"actual": metadata.get(key)},
            )
    value_column = str(metadata.get("observation_value_column", _value_column_from_spec(artifact.spec)))
    _require_columns(artifact.events_table, ("ID", "TIME", "EVID", "MDV", value_column, "AMT"), table="nonmem_events")


def _input_diagnostics(
    artifact: ExternalNONMEMExportArtifact,
) -> tuple[ExternalNONMEMExecutionDiagnostic, ...]:
    diagnostics = []
    if artifact.manifest is None:
        diagnostics.append(
            ExternalNONMEMExecutionDiagnostic(
                code="input_manifest_absent",
                message=(
                    "Input NONMEM export artifact has no manifest reference; "
                    "execution metadata will rely on in-memory table fingerprints."
                ),
                severity="warning",
                stage="prepare",
            )
        )
    return tuple(diagnostics)


def _select_runner(
    spec: ExternalNONMEMExecutionSpec,
    runner: ExternalNONMEMRunner | None,
) -> tuple[ExternalNONMEMRunner, str, str]:
    if runner is not None:
        return runner, "custom_runner", spec.runner_name or getattr(runner, "__name__", "custom_runner")
    return fake_external_nonmem_runner, "fake", spec.runner_name or "fake_external_nonmem_runner"


def _coerce_raw_results(raw_object: Any, spec: ExternalNONMEMExecutionSpec) -> pd.DataFrame:
    raw_results = getattr(raw_object, "raw_results", raw_object)
    if not isinstance(raw_results, pd.DataFrame):
        _raise(
            "invalid_runner_result",
            "External NONMEM runner must return a pandas DataFrame or an object with raw_results DataFrame.",
            stage="run",
            provenance={"result_type": type(raw_object).__name__},
        )
    table = raw_results.copy()
    _require_columns(table, spec.required_result_columns, table="nonmem_raw_results")
    return table


def _success_metadata(
    request: ExternalNONMEMExecutionRequest,
    *,
    raw_results: pd.DataFrame,
    backend: str,
    runner_name: str,
) -> dict[str, Any]:
    return {
        "schema_id": EXTERNAL_NONMEM_EXECUTION_SCHEMA_ID,
        "schema_version": EXTERNAL_NONMEM_EXECUTION_SCHEMA_VERSION,
        "artifact_family": EXTERNAL_NONMEM_EXECUTION_ARTIFACT_FAMILY,
        "kind": "nonmem_execution",
        "execution_bridge_performed": True,
        "execution_status": "succeeded",
        "execution_backend": backend,
        "runner_name": runner_name,
        "external_tool_execution": False,
        "nonmem_execution_performed": False,
        "fake_execution_performed": True,
        "r_execution_performed": False,
        "input_artifact_mutated": False,
        "input_export_schema_id": request.input_metadata.get("schema_id"),
        "input_export_schema_version": request.input_metadata.get("schema_version"),
        "input_table_contract": request.input_metadata.get("table_contract"),
        "input_manifest_reference": dict(request.input_manifest_reference),
        "input_table_checksums": dict(request.input_table_checksums),
        "observation_variables": list(request.observation_variables),
        "observation_value_column": request.observation_value_column,
        "raw_result_rows": int(len(raw_results)),
        "prepared_argument_vector": list(request.prepared_argument_vector),
        "run_name": request.spec.run_name,
        "model_name": request.spec.model_name,
        "control_stream_name": request.spec.control_stream_name,
        "control_stream_provenance": dict(request.spec.control_stream_provenance),
        "parser_metadata": dict(request.spec.parser_metadata),
        "unit_policy": "preserve_input_export_units",
        "unit_conversion_performed": False,
    }


def _failure_metadata(
    *,
    request: ExternalNONMEMExecutionRequest | None,
    spec: ExternalNONMEMExecutionSpec,
    error_message: str,
) -> dict[str, Any]:
    metadata = {
        "schema_id": EXTERNAL_NONMEM_EXECUTION_SCHEMA_ID,
        "schema_version": EXTERNAL_NONMEM_EXECUTION_SCHEMA_VERSION,
        "artifact_family": EXTERNAL_NONMEM_EXECUTION_ARTIFACT_FAMILY,
        "kind": "nonmem_execution",
        "execution_bridge_performed": False,
        "execution_status": "failed",
        "execution_backend": spec.runtime.backend,
        "external_tool_execution": False,
        "nonmem_execution_performed": False,
        "fake_execution_performed": False,
        "r_execution_performed": False,
        "input_artifact_mutated": False,
        "error_message": error_message,
        "run_name": spec.run_name,
        "model_name": spec.model_name,
        "control_stream_name": spec.control_stream_name,
    }
    if request is not None:
        metadata.update(
            {
                "input_export_schema_id": request.input_metadata.get("schema_id"),
                "input_export_schema_version": request.input_metadata.get("schema_version"),
                "input_table_contract": request.input_metadata.get("table_contract"),
                "input_manifest_reference": dict(request.input_manifest_reference),
                "input_table_checksums": dict(request.input_table_checksums),
                "observation_variables": list(request.observation_variables),
                "observation_value_column": request.observation_value_column,
            }
        )
    return metadata


def _result_provenance(
    request: ExternalNONMEMExecutionRequest,
    *,
    backend: str,
    runner_name: str,
) -> dict[str, Any]:
    return {
        **dict(request.spec.provenance),
        "created_by": "core.models_mo.external_nonmem_execution",
        "schema_id": EXTERNAL_NONMEM_EXECUTION_SCHEMA_ID,
        "schema_version": EXTERNAL_NONMEM_EXECUTION_SCHEMA_VERSION,
        "input_export_provenance": dict(request.input_provenance),
        "execution_backend": backend,
        "runner_name": runner_name,
    }


def _failed_execution(
    exc: Exception,
    *,
    request: ExternalNONMEMExecutionRequest | None,
    spec: ExternalNONMEMExecutionSpec,
) -> ExternalNONMEMFailedExecution:
    if isinstance(exc, ExternalNONMEMExecutionError):
        diagnostics = exc.diagnostics
    else:
        diagnostics = (
            ExternalNONMEMExecutionDiagnostic(
                code="runner_failed",
                message=str(exc),
                severity="error",
                stage="run",
                provenance={"exception_type": type(exc).__name__},
            ),
        )
    message = str(exc)
    metadata = _failure_metadata(request=request, spec=spec, error_message=message)
    provenance = {
        **dict(spec.provenance),
        "created_by": "core.models_mo.external_nonmem_execution",
        "schema_id": EXTERNAL_NONMEM_EXECUTION_SCHEMA_ID,
        "schema_version": EXTERNAL_NONMEM_EXECUTION_SCHEMA_VERSION,
    }
    if request is not None:
        provenance["input_export_provenance"] = dict(request.input_provenance)
    return ExternalNONMEMFailedExecution(
        request=request,
        spec=spec,
        error_message=message,
        exception_type=type(exc).__name__,
        diagnostics=diagnostics,
        metadata=metadata,
        provenance=provenance,
    )


def _manifest_reference(manifest: ExternalExportManifest | None) -> dict[str, Any]:
    if manifest is None:
        return {"present": False}
    return {
        "present": True,
        "output_dir": str(manifest.output_dir),
        "created_by": manifest.created_by,
        "artifacts": [
            {
                "logical_name": artifact.logical_name,
                "path": str(artifact.path),
                "kind": artifact.kind,
                "row_count": artifact.row_count,
                "columns": list(artifact.columns),
            }
            for artifact in manifest.artifacts
        ],
    }


def _manifest_from_payload(payload: Mapping[str, Any], *, manifest_path: Path) -> ExternalExportManifest:
    artifacts = tuple(
        ExternalExportArtifact(
            logical_name=str(item["logical_name"]),
            path=Path(str(item["path"])),
            kind=str(item.get("kind", "")),
            row_count=None if item.get("row_count") is None else int(item["row_count"]),
            columns=tuple(str(column) for column in item.get("columns", ())),
            description=None if item.get("description") is None else str(item.get("description")),
        )
        for item in payload.get("artifacts", ())
    )
    output_dir = Path(str(payload.get("output_dir", manifest_path.parent)))
    return ExternalExportManifest(
        output_dir=output_dir,
        artifacts=artifacts,
        table_format=str(payload.get("table_format", "csv")),
        outcome_count=int(payload.get("outcome_count", 0)),
        variables=tuple(str(item) for item in payload.get("variables", ())),
        include_wide=bool(payload.get("include_wide", False)),
        created_by=str(payload.get("created_by", "core.models_mo.external_pk_exports")),
        provenance=payload.get("provenance", {}) if isinstance(payload.get("provenance", {}), Mapping) else {},
        diagnostics_summary=(
            payload.get("diagnostics_summary", {})
            if isinstance(payload.get("diagnostics_summary", {}), Mapping)
            else {}
        ),
    )


def _table_fingerprint(table: pd.DataFrame) -> dict[str, Any]:
    payload = table.to_csv(index=False, lineterminator="\n")
    return {
        "sha256": sha256(payload.encode("utf-8")).hexdigest(),
        "row_count": int(len(table)),
        "columns": tuple(str(column) for column in table.columns),
    }


def _require_columns(df: pd.DataFrame, columns: Sequence[str], *, table: str) -> None:
    missing = [column for column in columns if column not in df]
    if missing:
        _raise(
            "missing_required_columns",
            f"{table} is missing required column(s): " + ", ".join(missing),
            stage="prepare",
            table=table,
            column=", ".join(missing),
        )


def _value_column_from_spec(spec: ExternalNONMEMExportSpec) -> str:
    columns = tuple(dict.fromkeys(mapping.output_column for mapping in spec.observations))
    if len(columns) == 1:
        return "DV" if columns == ("CONC",) else columns[0]
    return str(columns[0]) if columns else "DV"


def _listing_text(source: str | Path) -> str:
    if isinstance(source, Path):
        return source.read_text(encoding="utf-8")
    text = str(source)
    if "\n" in text or "\r" in text:
        return text
    path = Path(text)
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return text


def _diagnostics_from_payload(payload: Any) -> tuple[ExternalNONMEMExecutionDiagnostic, ...]:
    if not isinstance(payload, Sequence) or isinstance(payload, (str, bytes)):
        return ()
    diagnostics: list[ExternalNONMEMExecutionDiagnostic] = []
    for item in payload:
        if not isinstance(item, Mapping):
            continue
        diagnostics.append(
            ExternalNONMEMExecutionDiagnostic(
                code=str(item.get("code", "input_export_diagnostic")),
                message=str(item.get("message", "")),
                severity=str(item.get("severity", "warning")),  # type: ignore[arg-type]
                stage="input_export",
                table=None if item.get("table") is None else str(item.get("table")),
                column=None if item.get("column") is None else str(item.get("column")),
            )
        )
    return tuple(diagnostics)


def _raise(
    code: str,
    message: str,
    *,
    severity: NONMEMExecutionSeverity = "error",
    stage: str | None = None,
    table: str | None = None,
    column: str | None = None,
    row: int | None = None,
    subject_id: Any | None = None,
    provenance: Mapping[str, Any] | None = None,
) -> None:
    diagnostic = ExternalNONMEMExecutionDiagnostic(
        code=code,
        message=message,
        severity=severity,
        stage=stage,
        table=table,
        column=column,
        row=row,
        subject_id=subject_id,
        provenance=provenance or {},
    )
    raise ExternalNONMEMExecutionError(message, diagnostics=(diagnostic,))


def _table_artifact(
    logical_name: str,
    path: Path,
    table: pd.DataFrame,
    *,
    description: str,
) -> ExternalExportArtifact:
    return ExternalExportArtifact(
        logical_name=logical_name,
        path=path,
        kind="csv",
        row_count=int(len(table)),
        columns=tuple(str(column) for column in table.columns),
        description=description,
    )


def _manifest_variables(execution: ExternalNONMEMExecutionResult | ExternalNONMEMFailedExecution) -> tuple[str, ...]:
    if isinstance(execution, ExternalNONMEMExecutionResult):
        return execution.request.observation_variables
    if execution.request is not None:
        return execution.request.observation_variables
    return ()


def _diagnostics_summary(diagnostics: Sequence[ExternalNONMEMExecutionDiagnostic]) -> dict[str, Any]:
    severity_counts: dict[str, int] = {}
    for diagnostic in diagnostics:
        severity_counts[diagnostic.severity] = severity_counts.get(diagnostic.severity, 0) + 1
    return {"count": len(diagnostics), "severity_counts": severity_counts}


def _check_overwrite(paths: Sequence[Path], *, overwrite: bool) -> None:
    existing = [path for path in paths if path.exists()]
    if existing and not overwrite:
        raise ExternalNONMEMExecutionError(
            "External NONMEM execution artifact(s) already exist: "
            + ", ".join(str(path) for path in existing)
        )


def _diagnostic_payload(diagnostic: ExternalNONMEMExecutionDiagnostic) -> dict[str, Any]:
    return {
        "code": diagnostic.code,
        "message": diagnostic.message,
        "severity": diagnostic.severity,
        "stage": diagnostic.stage,
        "table": diagnostic.table,
        "column": diagnostic.column,
        "row": diagnostic.row,
        "subject_id": diagnostic.subject_id,
        "provenance": dict(diagnostic.provenance),
    }


def _write_json(payload: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_json_safe(payload), indent=2, sort_keys=True), encoding="utf-8")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value) and not isinstance(value, type):
        return _json_safe(value.__dict__)
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    try:
        if pd.isna(value):
            return None
    except Exception:
        pass
    return value


__all__ = [
    "EXTERNAL_NONMEM_EXECUTION_ARTIFACT_FAMILY",
    "EXTERNAL_NONMEM_EXECUTION_SCHEMA_ID",
    "EXTERNAL_NONMEM_EXECUTION_SCHEMA_VERSION",
    "ExternalNONMEMExecutionDiagnostic",
    "ExternalNONMEMExecutionError",
    "ExternalNONMEMExecutionRequest",
    "ExternalNONMEMExecutionResult",
    "ExternalNONMEMExecutionSpec",
    "ExternalNONMEMFailedExecution",
    "ExternalNONMEMRuntimeSpec",
    "external_nonmem_execution_paths",
    "fake_external_nonmem_runner",
    "load_external_nonmem_export_artifact",
    "parse_nonmem_listing_diagnostics",
    "parse_nonmem_results_fixture",
    "prepare_external_nonmem_execution_request",
    "run_external_nonmem_execution",
    "write_external_nonmem_execution",
]

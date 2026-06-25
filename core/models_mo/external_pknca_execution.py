"""Fake-first optional execution bridge for table-only PKNCA exports.

This module consumes :class:`ExternalPKNCAExportArtifact` objects produced by
``external_pk_exports`` and creates separate execution-result artifacts. It does
not mutate export artifacts and it does not import or initialize R at module
import time.
"""

from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable, Literal, Mapping, Sequence

import pandas as pd

from .external_exports import ExternalExportArtifact, ExternalExportManifest
from .external_pk_exports import (
    EXTERNAL_PK_EXPORT_SCHEMA_ID,
    EXTERNAL_PK_EXPORT_TABLE_CONTRACT,
    ExternalPKNCAExportArtifact,
)


PKNCAExecutionSeverity = Literal["info", "warning", "error"]
PKNCAExecutionBackend = Literal["fake", "pknca_client"]

EXTERNAL_PKNCA_EXECUTION_SCHEMA_ID = "pyxcybsim.external_pknca_execution"
EXTERNAL_PKNCA_EXECUTION_SCHEMA_VERSION = "1.0"
EXTERNAL_PKNCA_EXECUTION_ARTIFACT_FAMILY = "external_pknca_execution"


class ExternalPKNCAExecutionError(RuntimeError):
    """Raised when the optional PKNCA execution bridge cannot proceed."""

    def __init__(
        self,
        message: str,
        diagnostics: Sequence["ExternalPKNCAExecutionDiagnostic"] = (),
    ) -> None:
        super().__init__(message)
        self.diagnostics = tuple(diagnostics)


@dataclass(frozen=True)
class ExternalPKNCAExecutionDiagnostic:
    """Structured diagnostic emitted by the optional PKNCA execution bridge."""

    code: str
    message: str
    severity: PKNCAExecutionSeverity = "error"
    stage: str | None = None
    table: str | None = None
    column: str | None = None
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.severity not in {"info", "warning", "error"}:
            raise ValueError("severity must be 'info', 'warning', or 'error'.")
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalPKNCARuntimeSpec:
    """Runtime policy for the optional PKNCA execution bridge."""

    backend: PKNCAExecutionBackend = "fake"
    allow_real_execution: bool = False
    auto_install: bool = False
    repos: str = "https://cloud.r-project.org"
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.backend not in {"fake", "pknca_client"}:
            raise ValueError("backend must be 'fake' or 'pknca_client'.")
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


@dataclass(frozen=True)
class ExternalPKNCAExecutionSpec:
    """Explicit execution descriptor for a table-only PKNCA export artifact."""

    runtime: ExternalPKNCARuntimeSpec = field(default_factory=ExternalPKNCARuntimeSpec)
    require_dose_table: bool = True
    include_metrics_wide: bool = True
    metric_group_cols: Sequence[str] = ("ID",)
    metrics: Mapping[str, Sequence[str]] | None = None
    strict_metrics: bool = False
    runner_name: str | None = None
    interval_metadata: Mapping[str, Any] = field(default_factory=dict)
    route_assumptions: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.runtime, ExternalPKNCARuntimeSpec):
            raise TypeError("runtime must be an ExternalPKNCARuntimeSpec.")
        metric_group_cols = tuple(str(column) for column in self.metric_group_cols)
        if not metric_group_cols:
            raise ValueError("metric_group_cols must contain at least one column.")
        metrics = None
        if self.metrics is not None:
            metrics = MappingProxyType(
                {str(key): tuple(str(item) for item in value) for key, value in self.metrics.items()}
            )
        object.__setattr__(self, "metric_group_cols", metric_group_cols)
        object.__setattr__(self, "metrics", metrics)
        object.__setattr__(self, "interval_metadata", MappingProxyType(dict(self.interval_metadata)))
        object.__setattr__(self, "route_assumptions", MappingProxyType(dict(self.route_assumptions)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalPKNCAExecutionRequest:
    """Runner-facing request prepared from a table-only PKNCA export artifact."""

    concentration_table: pd.DataFrame
    dose_table: pd.DataFrame
    spec: ExternalPKNCAExecutionSpec
    concentration_column: str
    observation_variable: str
    input_metadata: Mapping[str, Any]
    input_provenance: Mapping[str, Any]
    input_manifest_reference: Mapping[str, Any]
    input_table_checksums: Mapping[str, Any]
    diagnostics: tuple[ExternalPKNCAExecutionDiagnostic, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "concentration_table", self.concentration_table.copy())
        object.__setattr__(self, "dose_table", self.dose_table.copy())
        object.__setattr__(self, "input_metadata", MappingProxyType(dict(self.input_metadata)))
        object.__setattr__(self, "input_provenance", MappingProxyType(dict(self.input_provenance)))
        object.__setattr__(self, "input_manifest_reference", MappingProxyType(dict(self.input_manifest_reference)))
        object.__setattr__(self, "input_table_checksums", MappingProxyType(dict(self.input_table_checksums)))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))

    @property
    def tables(self) -> dict[str, pd.DataFrame]:
        """Return copies under the table names expected by ``PKNCAClient``."""
        return {
            "conc": self.concentration_table.copy(),
            "dose": self.dose_table.copy(),
        }


@dataclass(frozen=True)
class ExternalPKNCAExecutionResult:
    """Successful optional PKNCA execution bridge result."""

    request: ExternalPKNCAExecutionRequest
    raw_results: pd.DataFrame
    metrics_wide: pd.DataFrame | None = None
    diagnostics: tuple[ExternalPKNCAExecutionDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    manifest: ExternalExportManifest | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "raw_results", self.raw_results.copy())
        if self.metrics_wide is not None:
            object.__setattr__(self, "metrics_wide", self.metrics_wide.copy())
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


@dataclass(frozen=True)
class ExternalPKNCAFailedExecution:
    """Structured failed or skipped optional PKNCA execution bridge result."""

    request: ExternalPKNCAExecutionRequest | None
    spec: ExternalPKNCAExecutionSpec
    error_message: str
    exception_type: str | None = None
    diagnostics: tuple[ExternalPKNCAExecutionDiagnostic, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    provenance: Mapping[str, Any] = field(default_factory=dict)
    manifest: ExternalExportManifest | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
        object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))


ExternalPKNCARunner = Callable[[ExternalPKNCAExecutionRequest], Any]


def prepare_external_pknca_execution_request(
    artifact: ExternalPKNCAExportArtifact,
    spec: ExternalPKNCAExecutionSpec | None = None,
) -> ExternalPKNCAExecutionRequest:
    """Validate and prepare a runner-facing request from a table-only export."""
    execution_spec = spec or ExternalPKNCAExecutionSpec()
    _validate_input_artifact(artifact, execution_spec)
    concentration = artifact.concentration_table.copy()
    dose = artifact.dose_table.copy()
    return ExternalPKNCAExecutionRequest(
        concentration_table=concentration,
        dose_table=dose,
        spec=execution_spec,
        concentration_column=artifact.spec.concentration_column,
        observation_variable=artifact.spec.observation.source_variable,
        input_metadata=dict(artifact.metadata),
        input_provenance=dict(artifact.provenance),
        input_manifest_reference=_manifest_reference(artifact.manifest),
        input_table_checksums={
            "pknca_concentration": _table_fingerprint(concentration),
            "pknca_dose": _table_fingerprint(dose),
        },
        diagnostics=_input_diagnostics(artifact),
    )


def run_external_pknca_execution(
    artifact: ExternalPKNCAExportArtifact,
    spec: ExternalPKNCAExecutionSpec | None = None,
    *,
    runner: ExternalPKNCARunner | None = None,
    raise_on_failure: bool = False,
) -> ExternalPKNCAExecutionResult | ExternalPKNCAFailedExecution:
    """Run the optional PKNCA bridge with a fake-first default runner."""
    execution_spec = spec or ExternalPKNCAExecutionSpec()
    request: ExternalPKNCAExecutionRequest | None = None
    try:
        request = prepare_external_pknca_execution_request(artifact, execution_spec)
        selected_runner, backend, runner_name = _select_runner(execution_spec, runner)
        raw_object = selected_runner(request)
        raw_results = _coerce_raw_results(raw_object)
        metrics_wide, metric_diagnostics = _build_metrics_wide(raw_results, execution_spec)
        diagnostics = (
            *request.diagnostics,
            *metric_diagnostics,
            ExternalPKNCAExecutionDiagnostic(
                code="execution_completed",
                message="External PKNCA execution bridge completed.",
                severity="info",
                stage="run",
                provenance={"backend": backend, "runner_name": runner_name},
            ),
        )
        metadata = _success_metadata(
            request,
            raw_results=raw_results,
            metrics_wide=metrics_wide,
            backend=backend,
            runner_name=runner_name,
        )
        provenance = _result_provenance(request, backend=backend, runner_name=runner_name)
        return ExternalPKNCAExecutionResult(
            request=request,
            raw_results=raw_results,
            metrics_wide=metrics_wide,
            diagnostics=diagnostics,
            metadata=metadata,
            provenance=provenance,
        )
    except Exception as exc:
        failure = _failed_execution(
            exc,
            request=request,
            spec=execution_spec,
        )
        if raise_on_failure:
            if isinstance(exc, ExternalPKNCAExecutionError):
                raise
            raise ExternalPKNCAExecutionError(failure.error_message, diagnostics=failure.diagnostics) from exc
        return failure


def fake_external_pknca_runner(request: ExternalPKNCAExecutionRequest) -> pd.DataFrame:
    """Return deterministic PKNCA-shaped rows without running R or PKNCA."""
    conc = request.concentration_table
    dose = request.dose_table
    ids = list(dict.fromkeys(conc["ID"].tolist()))
    rows: list[dict[str, Any]] = []
    for idx, subject_id in enumerate(ids):
        subject_conc = conc[conc["ID"] == subject_id]
        subject_dose = dose[dose["ID"] == subject_id] if "ID" in dose else pd.DataFrame()
        conc_values = pd.to_numeric(subject_conc[request.concentration_column], errors="coerce")
        time_values = pd.to_numeric(subject_conc["TIME"], errors="coerce")
        dose_values = pd.to_numeric(subject_dose["DOSE"], errors="coerce") if "DOSE" in subject_dose else pd.Series(dtype=float)
        cmax = float(conc_values.max()) if not conc_values.empty else float("nan")
        tmax = float(time_values.iloc[int(conc_values.argmax())]) if not conc_values.empty else float("nan")
        row_count_value = float(len(subject_conc))
        dose_count_value = float(len(subject_dose))
        first_dose_value = float(dose_values.iloc[0]) if not dose_values.empty else float("nan")
        for metric, value in (
            ("auclast", row_count_value),
            ("cmax", cmax),
            ("tmax", tmax),
            ("dose.count", dose_count_value),
            ("dose.first", first_dose_value),
        ):
            rows.append(
                {
                    "ID": subject_id,
                    "PPTESTCD": metric,
                    "PPORRES": value,
                    "exclude": "",
                    "runner": "fake_external_pknca_runner",
                    "fake_subject_order": idx,
                }
            )
    return pd.DataFrame.from_records(
        rows,
        columns=("ID", "PPTESTCD", "PPORRES", "exclude", "runner", "fake_subject_order"),
    )


def write_external_pknca_execution(
    execution: ExternalPKNCAExecutionResult | ExternalPKNCAFailedExecution,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
    index: bool = False,
) -> ExternalPKNCAExecutionResult | ExternalPKNCAFailedExecution:
    """Write execution result or failure artifacts to deterministic files."""
    output_path = Path(output_dir)
    include_raw = isinstance(execution, ExternalPKNCAExecutionResult)
    include_metrics = include_raw and execution.metrics_wide is not None
    paths = external_pknca_execution_paths(
        output_path,
        include_raw_results=include_raw,
        include_metrics_wide=include_metrics,
    )
    _check_overwrite(paths.values(), overwrite=overwrite)
    output_path.mkdir(parents=True, exist_ok=True)

    artifacts: list[ExternalExportArtifact] = []
    if include_raw:
        execution.raw_results.to_csv(paths["raw_results"], index=index)
        artifacts.append(
            _table_artifact(
                "pknca_raw_results",
                paths["raw_results"],
                execution.raw_results,
                description="Raw PKNCA-style execution results.",
            )
        )
        if include_metrics and execution.metrics_wide is not None:
            execution.metrics_wide.to_csv(paths["metrics_wide"], index=index)
            artifacts.append(
                _table_artifact(
                    "pknca_metrics_wide",
                    paths["metrics_wide"],
                    execution.metrics_wide,
                    description="Wide metric table extracted from raw PKNCA-style results.",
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
                description="External PKNCA execution metadata.",
            ),
            ExternalExportArtifact(
                "diagnostics",
                paths["diagnostics"],
                "json",
                description="External PKNCA execution diagnostics.",
            ),
            ExternalExportArtifact(
                "manifest",
                paths["manifest"],
                "json",
                description="External PKNCA execution manifest.",
            ),
        )
    )
    manifest = ExternalExportManifest(
        output_dir=output_path,
        artifacts=tuple(artifacts),
        table_format="csv",
        outcome_count=0,
        variables=_manifest_variables(execution),
        include_wide=include_metrics,
        created_by="core.models_mo.external_pknca_execution",
        provenance=execution.provenance,
        diagnostics_summary=_diagnostics_summary(execution.diagnostics),
    )
    _write_json(manifest.to_json_dict(), paths["manifest"])
    if isinstance(execution, ExternalPKNCAExecutionResult):
        return ExternalPKNCAExecutionResult(
            request=execution.request,
            raw_results=execution.raw_results,
            metrics_wide=execution.metrics_wide,
            diagnostics=execution.diagnostics,
            metadata=execution.metadata,
            provenance=execution.provenance,
            manifest=manifest,
        )
    return ExternalPKNCAFailedExecution(
        request=execution.request,
        spec=execution.spec,
        error_message=execution.error_message,
        exception_type=execution.exception_type,
        diagnostics=execution.diagnostics,
        metadata=execution.metadata,
        provenance=execution.provenance,
        manifest=manifest,
    )


def external_pknca_execution_paths(
    output_dir: str | Path,
    *,
    include_raw_results: bool = True,
    include_metrics_wide: bool = True,
) -> dict[str, Path]:
    """Return deterministic external PKNCA execution artifact paths."""
    root = Path(output_dir)
    paths = {
        "metadata": root / "external_pknca_execution_metadata.json",
        "diagnostics": root / "external_pknca_execution_diagnostics.json",
        "manifest": root / "external_pknca_execution_manifest.json",
    }
    if include_raw_results:
        paths["raw_results"] = root / "pknca_raw_results.csv"
    if include_metrics_wide:
        paths["metrics_wide"] = root / "pknca_metrics_wide.csv"
    return paths


def _validate_input_artifact(
    artifact: ExternalPKNCAExportArtifact,
    spec: ExternalPKNCAExecutionSpec,
) -> None:
    if not isinstance(artifact, ExternalPKNCAExportArtifact):
        _raise(
            "invalid_input_artifact",
            "External PKNCA execution requires an ExternalPKNCAExportArtifact.",
            stage="prepare",
        )
    metadata = dict(artifact.metadata)
    checks = {
        "schema_id": EXTERNAL_PK_EXPORT_SCHEMA_ID,
        "artifact_family": "external_pk_export",
        "table_contract": EXTERNAL_PK_EXPORT_TABLE_CONTRACT,
        "kind": "pknca",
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
                f"Input PKNCA export metadata {key!r} must be {expected!r}.",
                stage="prepare",
                provenance={"actual": metadata.get(key)},
            )
    _require_columns(
        artifact.concentration_table,
        ("ID", "TIME", artifact.spec.concentration_column, "VAR"),
        table="pknca_concentration",
    )
    _require_columns(artifact.dose_table, ("ID", "TIME", "DOSE"), table="pknca_dose")
    if spec.require_dose_table and artifact.dose_table.empty:
        _raise(
            "missing_dose_rows",
            "External PKNCA execution requires a non-empty PKNCA dose table.",
            stage="prepare",
            table="pknca_dose",
        )


def _input_diagnostics(
    artifact: ExternalPKNCAExportArtifact,
) -> tuple[ExternalPKNCAExecutionDiagnostic, ...]:
    diagnostics = []
    if artifact.manifest is None:
        diagnostics.append(
            ExternalPKNCAExecutionDiagnostic(
                code="input_manifest_absent",
                message=(
                    "Input PKNCA export artifact has no manifest reference; "
                    "execution metadata will rely on in-memory table fingerprints."
                ),
                severity="warning",
                stage="prepare",
            )
        )
    return tuple(diagnostics)


def _select_runner(
    spec: ExternalPKNCAExecutionSpec,
    runner: ExternalPKNCARunner | None,
) -> tuple[ExternalPKNCARunner, str, str]:
    if runner is not None:
        return runner, "custom_runner", spec.runner_name or getattr(runner, "__name__", "custom_runner")
    if spec.runtime.backend == "fake":
        return fake_external_pknca_runner, "fake", spec.runner_name or "fake_external_pknca_runner"
    if spec.runtime.backend == "pknca_client":
        if not spec.runtime.allow_real_execution:
            _raise(
                "real_runtime_not_enabled",
                "Real PKNCAClient execution requires runtime.allow_real_execution=True.",
                stage="preflight",
                provenance={"backend": spec.runtime.backend},
            )
        return _run_with_pknca_client, "pknca_client", spec.runner_name or "PKNCAClient.run_tables"
    _raise("unsupported_backend", f"Unsupported PKNCA execution backend {spec.runtime.backend!r}.", stage="prepare")


def _run_with_pknca_client(request: ExternalPKNCAExecutionRequest) -> Any:
    if importlib.util.find_spec("rpy2") is None:
        _raise(
            "rpy2_unavailable",
            "rpy2 is unavailable; real PKNCAClient execution was skipped.",
            stage="preflight",
        )
    try:
        from core.models_r.pknca_wrapper import PKNCAClient
    except Exception as exc:  # pragma: no cover - environment dependent
        _raise(
            "pknca_client_import_failed",
            f"Could not import PKNCAClient: {exc}",
            stage="preflight",
            provenance={"exception_type": type(exc).__name__},
        )
    try:
        client = PKNCAClient(
            auto_install=request.spec.runtime.auto_install,
            repos=request.spec.runtime.repos,
        )
        return client.run_tables(request.tables)
    except Exception as exc:  # pragma: no cover - environment dependent
        _raise(
            "pknca_client_execution_failed",
            f"PKNCAClient execution failed: {exc}",
            stage="run",
            provenance={"exception_type": type(exc).__name__},
        )


def _coerce_raw_results(raw_object: Any) -> pd.DataFrame:
    raw_results = getattr(raw_object, "raw_results", raw_object)
    if not isinstance(raw_results, pd.DataFrame):
        _raise(
            "invalid_runner_result",
            "External PKNCA runner must return a pandas DataFrame or an object with raw_results DataFrame.",
            stage="run",
            provenance={"result_type": type(raw_object).__name__},
        )
    return raw_results.copy()


def _build_metrics_wide(
    raw_results: pd.DataFrame,
    spec: ExternalPKNCAExecutionSpec,
) -> tuple[pd.DataFrame | None, tuple[ExternalPKNCAExecutionDiagnostic, ...]]:
    if not spec.include_metrics_wide:
        return None, ()
    if raw_results.empty:
        return pd.DataFrame(), ()
    try:
        from core.models_r.pknca_wrapper import pick_pknca_metrics

        return (
            pick_pknca_metrics(
                raw_results,
                metrics=None if spec.metrics is None else dict(spec.metrics),
                group_cols=tuple(spec.metric_group_cols),
                strict=spec.strict_metrics,
            ),
            (),
        )
    except Exception as exc:
        diagnostic = ExternalPKNCAExecutionDiagnostic(
            code="metrics_wide_failed",
            message=f"Could not build wide PKNCA metrics table: {exc}",
            severity="error" if spec.strict_metrics else "warning",
            stage="metrics",
            provenance={"exception_type": type(exc).__name__},
        )
        if spec.strict_metrics:
            raise ExternalPKNCAExecutionError(diagnostic.message, diagnostics=(diagnostic,)) from exc
        return None, (diagnostic,)


def _success_metadata(
    request: ExternalPKNCAExecutionRequest,
    *,
    raw_results: pd.DataFrame,
    metrics_wide: pd.DataFrame | None,
    backend: str,
    runner_name: str,
) -> dict[str, Any]:
    fake_execution = backend in {"fake", "custom_runner"}
    return {
        "schema_id": EXTERNAL_PKNCA_EXECUTION_SCHEMA_ID,
        "schema_version": EXTERNAL_PKNCA_EXECUTION_SCHEMA_VERSION,
        "artifact_family": EXTERNAL_PKNCA_EXECUTION_ARTIFACT_FAMILY,
        "kind": "pknca_execution",
        "execution_bridge_performed": True,
        "execution_status": "succeeded",
        "execution_backend": backend,
        "runner_name": runner_name,
        "external_tool_execution": backend == "pknca_client",
        "r_execution_performed": backend == "pknca_client",
        "fake_execution_performed": fake_execution,
        "nonmem_execution_performed": False,
        "input_artifact_mutated": False,
        "input_export_schema_id": request.input_metadata.get("schema_id"),
        "input_export_schema_version": request.input_metadata.get("schema_version"),
        "input_table_contract": request.input_metadata.get("table_contract"),
        "input_manifest_reference": dict(request.input_manifest_reference),
        "input_table_checksums": dict(request.input_table_checksums),
        "observation_variable": request.observation_variable,
        "concentration_column": request.concentration_column,
        "raw_result_rows": int(len(raw_results)),
        "metrics_wide_rows": None if metrics_wide is None else int(len(metrics_wide)),
        "interval_metadata": dict(request.spec.interval_metadata),
        "route_assumptions": dict(request.spec.route_assumptions),
        "unit_policy": "preserve_input_export_units",
        "unit_conversion_performed": False,
    }


def _failure_metadata(
    *,
    request: ExternalPKNCAExecutionRequest | None,
    spec: ExternalPKNCAExecutionSpec,
    error_message: str,
) -> dict[str, Any]:
    metadata = {
        "schema_id": EXTERNAL_PKNCA_EXECUTION_SCHEMA_ID,
        "schema_version": EXTERNAL_PKNCA_EXECUTION_SCHEMA_VERSION,
        "artifact_family": EXTERNAL_PKNCA_EXECUTION_ARTIFACT_FAMILY,
        "kind": "pknca_execution",
        "execution_bridge_performed": False,
        "execution_status": "failed",
        "execution_backend": spec.runtime.backend,
        "external_tool_execution": False,
        "r_execution_performed": False,
        "fake_execution_performed": False,
        "nonmem_execution_performed": False,
        "input_artifact_mutated": False,
        "error_message": error_message,
        "interval_metadata": dict(spec.interval_metadata),
        "route_assumptions": dict(spec.route_assumptions),
    }
    if request is not None:
        metadata.update(
            {
                "input_export_schema_id": request.input_metadata.get("schema_id"),
                "input_export_schema_version": request.input_metadata.get("schema_version"),
                "input_table_contract": request.input_metadata.get("table_contract"),
                "input_manifest_reference": dict(request.input_manifest_reference),
                "input_table_checksums": dict(request.input_table_checksums),
                "observation_variable": request.observation_variable,
                "concentration_column": request.concentration_column,
            }
        )
    return metadata


def _result_provenance(
    request: ExternalPKNCAExecutionRequest,
    *,
    backend: str,
    runner_name: str,
) -> dict[str, Any]:
    return {
        **dict(request.spec.provenance),
        "created_by": "core.models_mo.external_pknca_execution",
        "schema_id": EXTERNAL_PKNCA_EXECUTION_SCHEMA_ID,
        "schema_version": EXTERNAL_PKNCA_EXECUTION_SCHEMA_VERSION,
        "input_export_provenance": dict(request.input_provenance),
        "execution_backend": backend,
        "runner_name": runner_name,
    }


def _failed_execution(
    exc: Exception,
    *,
    request: ExternalPKNCAExecutionRequest | None,
    spec: ExternalPKNCAExecutionSpec,
) -> ExternalPKNCAFailedExecution:
    if isinstance(exc, ExternalPKNCAExecutionError):
        diagnostics = exc.diagnostics
    else:
        diagnostics = (
            ExternalPKNCAExecutionDiagnostic(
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
        "created_by": "core.models_mo.external_pknca_execution",
        "schema_id": EXTERNAL_PKNCA_EXECUTION_SCHEMA_ID,
        "schema_version": EXTERNAL_PKNCA_EXECUTION_SCHEMA_VERSION,
    }
    if request is not None:
        provenance["input_export_provenance"] = dict(request.input_provenance)
    return ExternalPKNCAFailedExecution(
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


def _raise(
    code: str,
    message: str,
    *,
    severity: PKNCAExecutionSeverity = "error",
    stage: str | None = None,
    table: str | None = None,
    column: str | None = None,
    provenance: Mapping[str, Any] | None = None,
) -> None:
    diagnostic = ExternalPKNCAExecutionDiagnostic(
        code=code,
        message=message,
        severity=severity,
        stage=stage,
        table=table,
        column=column,
        provenance=provenance or {},
    )
    raise ExternalPKNCAExecutionError(message, diagnostics=(diagnostic,))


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


def _manifest_variables(execution: ExternalPKNCAExecutionResult | ExternalPKNCAFailedExecution) -> tuple[str, ...]:
    if isinstance(execution, ExternalPKNCAExecutionResult):
        return (execution.request.observation_variable,)
    if execution.request is not None:
        return (execution.request.observation_variable,)
    return ()


def _diagnostics_summary(diagnostics: Sequence[ExternalPKNCAExecutionDiagnostic]) -> dict[str, Any]:
    severity_counts: dict[str, int] = {}
    for diagnostic in diagnostics:
        severity_counts[diagnostic.severity] = severity_counts.get(diagnostic.severity, 0) + 1
    return {"count": len(diagnostics), "severity_counts": severity_counts}


def _check_overwrite(paths: Sequence[Path], *, overwrite: bool) -> None:
    existing = [path for path in paths if path.exists()]
    if existing and not overwrite:
        raise ExternalPKNCAExecutionError(
            "External PKNCA execution artifact(s) already exist: "
            + ", ".join(str(path) for path in existing)
        )


def _diagnostic_payload(diagnostic: ExternalPKNCAExecutionDiagnostic) -> dict[str, Any]:
    return {
        "code": diagnostic.code,
        "message": diagnostic.message,
        "severity": diagnostic.severity,
        "stage": diagnostic.stage,
        "table": diagnostic.table,
        "column": diagnostic.column,
        "provenance": dict(diagnostic.provenance),
    }


def _write_json(payload: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_json_safe(payload), indent=2, sort_keys=True), encoding="utf-8")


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
    "EXTERNAL_PKNCA_EXECUTION_ARTIFACT_FAMILY",
    "EXTERNAL_PKNCA_EXECUTION_SCHEMA_ID",
    "EXTERNAL_PKNCA_EXECUTION_SCHEMA_VERSION",
    "ExternalPKNCAExecutionDiagnostic",
    "ExternalPKNCAExecutionError",
    "ExternalPKNCAExecutionRequest",
    "ExternalPKNCAExecutionResult",
    "ExternalPKNCAExecutionSpec",
    "ExternalPKNCAFailedExecution",
    "ExternalPKNCARuntimeSpec",
    "external_pknca_execution_paths",
    "fake_external_pknca_runner",
    "prepare_external_pknca_execution_request",
    "run_external_pknca_execution",
    "write_external_pknca_execution",
]

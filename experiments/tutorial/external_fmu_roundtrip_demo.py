"""Tutorial script for the external FMU outcome round trip.

This script demonstrates the explicit Python API path:

FMU -> ExternalSimulationOutcome -> long/wide tables -> export -> reload.

It is intentionally not a notebook, scenario runner, or `.experimentspec`
integration. Missing local FMU/FMPy capabilities are treated as a graceful skip
for command-line tutorial execution.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
from pathlib import Path
from typing import Sequence

import pandas as pd

from core.models_mo.config import fmu_search_root, project_root
from core.models_mo.external_adapter import ExternalSimulationOutcome
from core.models_mo.external_datasets import (
    external_outcome_to_long_dataframe,
    external_outcome_to_wide_dataframe,
)
from core.models_mo.external_exports import (
    ExternalLoadedExport,
    export_external_outcomes,
    load_external_export,
)
from core.models_mo.external_runner import ExternalCaseSpec, run_fmu_external_case
from core.models_mo.fmu_runtime import inspect_fmu_xml
from core.models_mo.fmu_tools import find_fmus


DEFAULT_OUTPUT_DIR = (
    project_root()
    / "experiments"
    / "generated_outputs"
    / "fmu"
    / "external_fmu_roundtrip_demo"
)


@dataclass(frozen=True)
class ExternalRoundTripSummary:
    """Compact result returned by the tutorial round-trip helper."""

    output_dir: Path
    long_rows: int
    wide_rows: int
    manifest_path: Path
    variables: tuple[str, ...]
    skipped: bool = False
    skip_reason: str | None = None


def find_demo_fmu(search_root: str | Path | None = None) -> Path | None:
    """Return the first locally discoverable FMU artifact, if any."""
    root = fmu_search_root(root=search_root) if search_root is not None else fmu_search_root()
    fmus = find_fmus(root)
    return fmus[0] if fmus else None


def choose_demo_outputs(fmu_path: str | Path, *, limit: int = 1) -> tuple[str, ...]:
    """Choose a small deterministic set of Real output variables from FMU XML."""
    metadata = inspect_fmu_xml(fmu_path)
    real_variables = [variable for variable in metadata.variables if variable.variable_type == "Real"]
    output_reals = [variable for variable in real_variables if variable.causality == "output"]
    candidates = output_reals or [variable for variable in real_variables if variable.name != "time"]
    return tuple(variable.name for variable in candidates[:limit])


def execute_demo_case(
    fmu_path: str | Path,
    *,
    start_time: float = 0.0,
    stop_time: float = 0.1,
    output_interval: float = 0.05,
    requested_outputs: Sequence[str] = (),
) -> ExternalSimulationOutcome:
    """Execute one FMU case through the Phase 7 external case runner."""
    path = Path(fmu_path)
    case = ExternalCaseSpec(
        fmu_path=path,
        case_id="external-fmu-roundtrip-demo",
        label=path.stem,
        start_time=start_time,
        stop_time=stop_time,
        output_interval=output_interval,
        requested_outputs=tuple(requested_outputs),
        case_metadata={"tutorial": "external_fmu_roundtrip_demo"},
        provenance={"source": "experiments/tutorial/external_fmu_roundtrip_demo.py"},
    )
    return run_fmu_external_case(case)


def run_roundtrip(
    *,
    outcome: ExternalSimulationOutcome | None = None,
    fmu_path: str | Path | None = None,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    requested_outputs: Sequence[str] | None = None,
    overwrite: bool = True,
) -> tuple[ExternalRoundTripSummary, ExternalLoadedExport]:
    """Run the export/reload round trip for one outcome or one FMU artifact."""
    if outcome is None:
        if fmu_path is None:
            raise ValueError("Provide either an ExternalSimulationOutcome or an FMU path.")
        selected_outputs = tuple(requested_outputs or choose_demo_outputs(fmu_path))
        outcome = execute_demo_case(fmu_path, requested_outputs=selected_outputs)
    else:
        selected_outputs = tuple(requested_outputs or ())

    variables = selected_outputs or tuple(str(variable.name) for variable in outcome.variables)
    long_df = external_outcome_to_long_dataframe(outcome, variables=variables, case_metadata=True)
    wide_df = external_outcome_to_wide_dataframe(outcome, variables=variables, case_metadata=True, include_units=True)
    manifest = export_external_outcomes(
        (outcome,),
        output_dir,
        variables=variables,
        case_metadata=True,
        include_wide=True,
        overwrite=overwrite,
        provenance={"tutorial": "external_fmu_roundtrip_demo"},
    )
    loaded = load_external_export(output_dir)
    _assert_roundtrip_consistency(long_df=long_df, wide_df=wide_df, loaded=loaded)
    return (
        ExternalRoundTripSummary(
            output_dir=Path(output_dir),
            long_rows=len(long_df),
            wide_rows=len(wide_df),
            manifest_path=next(artifact.path for artifact in manifest.artifacts if artifact.logical_name == "manifest"),
            variables=variables,
        ),
        loaded,
    )


def _assert_roundtrip_consistency(
    *,
    long_df: pd.DataFrame,
    wide_df: pd.DataFrame,
    loaded: ExternalLoadedExport,
) -> None:
    if loaded.long_df is None:
        raise RuntimeError("Reloaded export is missing the long table.")
    if loaded.wide_df is None:
        raise RuntimeError("Reloaded export is missing the wide table.")
    if len(loaded.long_df) != len(long_df):
        raise RuntimeError("Reloaded long table row count does not match the source table.")
    if len(loaded.wide_df) != len(wide_df):
        raise RuntimeError("Reloaded wide table row count does not match the source table.")
    for column in ("CASE_IDX", "ID", "TIME", "VAR", "VALUE"):
        if column not in loaded.long_df.columns:
            raise RuntimeError(f"Reloaded long table is missing required column {column!r}.")
    for column in ("CASE_IDX", "ID", "TIME"):
        if column not in loaded.wide_df.columns:
            raise RuntimeError(f"Reloaded wide table is missing required column {column!r}.")
    if loaded.metadata is None:
        raise RuntimeError("Reloaded export is missing metadata sidecar.")
    if loaded.diagnostics is None:
        raise RuntimeError("Reloaded export is missing diagnostics sidecar.")


def _fmpy_available() -> bool:
    return importlib.util.find_spec("fmpy") is not None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fmu", type=Path, default=None, help="Optional FMU artifact path.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Directory for generated artifacts.")
    parser.add_argument("--no-overwrite", action="store_true", help="Refuse to overwrite existing tutorial artifacts.")
    args = parser.parse_args(argv)

    if not _fmpy_available():
        print("SKIP: FMPy is not importable in this environment.")
        return 0

    fmu_path = args.fmu or find_demo_fmu()
    if fmu_path is None:
        print(f"SKIP: no local FMU artifacts found under {fmu_search_root()}.")
        return 0

    try:
        summary, loaded = run_roundtrip(
            fmu_path=fmu_path,
            output_dir=args.output_dir,
            overwrite=not args.no_overwrite,
        )
    except Exception as exc:
        print(f"ERROR: external FMU round-trip demo failed: {exc}")
        return 1

    print("External FMU round-trip demo")
    print(f"- FMU: {Path(fmu_path)}")
    print(f"- output_dir: {summary.output_dir}")
    print(f"- manifest: {summary.manifest_path}")
    print(f"- variables: {', '.join(summary.variables) if summary.variables else '(all)'}")
    print(f"- long rows: {summary.long_rows}")
    print(f"- wide rows: {summary.wide_rows}")
    print(f"- artifacts: {', '.join(artifact.logical_name for artifact in loaded.manifest.artifacts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

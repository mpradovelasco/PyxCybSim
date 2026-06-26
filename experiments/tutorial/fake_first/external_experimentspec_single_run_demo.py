"""Fake-first tutorial for one external ``.experimentspec`` run.

The script exercises the explicit external Phase 29 path:

parse/validate -> prepare/lower -> run with an injected fake FMU runner ->
bridged external table -> table-only PK export artifact.

The explicit dose table in this tutorial is post-simulation export data for
the table-only PK artifact. It is not a dynamic solver input to the FMU.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from core.models_mo.external_adapter import (
    ExternalModelRef,
    ExternalSimulationOutcome,
    ExternalVariableRef,
)
from core.scenarios.experiment_specs import (
    lower_external_experiment_spec,
    parse_experiment_spec_file,
    prepare_external_experiment,
    run_external_experiment_spec_file,
    validate_experiment_spec,
)
from core.scenarios.experiment_specs.external_execution import ExternalExperimentRunResult


SPEC_PATH = Path(__file__).resolve().parent.parent / "external_experimentspec_single_run_example.experimentspec"


def build_tutorial_dose_tables() -> dict[str, pd.DataFrame]:
    """Return the explicit export dose table referenced by the tutorial spec."""

    return {
        "dose_records": pd.DataFrame(
            {
                "ID": ["TUTORIAL_001"],
                "TIME": [0.0],
                "AMT": [100.0],
                "CMT": [1],
                "case_id": ["tutorial_case_001"],
            }
        )
    }


def fake_fmu_runner(
    fmu_path: str,
    *,
    requested_outputs: tuple[ExternalVariableRef, ...],
    provenance: dict[str, Any] | None = None,
    **_: Any,
) -> ExternalSimulationOutcome:
    """Deterministic injected runner that never opens the placeholder FMU path."""

    if not requested_outputs:
        raise ValueError("The tutorial fake runner requires at least one requested output.")
    variable = requested_outputs[0]
    run_provenance = dict(provenance or {})
    case_metadata = {
        **dict(run_provenance.get("case_metadata", {})),
        "ID": "TUTORIAL_001",
        "case_id": "tutorial_case_001",
        "backend": "fake-fmu",
        "model": "tutorial_fake_fmu",
    }
    return ExternalSimulationOutcome(
        t=(0.0, 1.0, 2.0),
        values={variable.external_name: (1.0, 0.72, 0.42)},
        variables=requested_outputs,
        model=ExternalModelRef(
            name="tutorial_fake_fmu",
            backend_family="fmu",
            artifact_path=Path(fmu_path),
            provenance={"tutorial": "external_experimentspec_single_run_demo"},
        ),
        backend_name="fake-fmu",
        provenance={
            **run_provenance,
            "case_metadata": case_metadata,
            "fake_first": True,
        },
    )


def run_fake_demo(path: str | Path = SPEC_PATH) -> ExternalExperimentRunResult:
    """Run the tutorial spec through the explicit external file entry point."""

    return run_external_experiment_spec_file(
        path,
        fmu_runner=fake_fmu_runner,
        dose_tables=build_tutorial_dose_tables(),
    )


def run(path: str | Path = SPEC_PATH) -> ExternalExperimentRunResult:
    """Stable notebook/tooling entry point for the fake-first tutorial."""

    return run_fake_demo(path)


def main() -> int:
    spec = parse_experiment_spec_file(SPEC_PATH)
    report = validate_experiment_spec(spec)
    if not report.ok:
        messages = "; ".join(issue.message for issue in report.errors)
        raise RuntimeError(f"Tutorial .experimentspec validation failed: {messages}")

    prepared = prepare_external_experiment(spec)
    lowered = lower_external_experiment_spec(spec)
    result = run_fake_demo(SPEC_PATH)

    bridge_rows = 0 if result.dataset_artifact is None else len(result.dataset_artifact.long_dataframe)
    export = result.export_artifacts["pknca_tables"]

    print("External .experimentspec single-run tutorial")
    print(f"- spec: {SPEC_PATH.name}")
    print(f"- validated: {report.ok}")
    print(f"- prepared backend: {prepared.model.backend.value}")
    print(f"- lowered variables: {len(lowered.variables)}")
    print(f"- runner backend: {result.outcome.backend_name}")
    print(f"- success: {result.success}")
    print(f"- bridge rows: {bridge_rows}")
    print(f"- pknca concentration rows: {len(export.concentration_table)}")
    print(f"- pknca dose rows: {len(export.dose_table)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

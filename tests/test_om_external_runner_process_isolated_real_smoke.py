from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from core.models_mo.om_external_runner import OMExternalExecutionPolicy, run_om_external_batch
from experiments.tutorial.direct_om_combitimetable_wrapper_demo import (
    OUTPUT_ALIAS,
    WRAPPER_PACKAGE_MO,
    build_cases,
)
from tools.agent.preflight_runtime import check_modelica


pytestmark = [
    pytest.mark.integration,
    pytest.mark.modelica,
]


def _skip_if_preflight_unavailable(package_mo: Path) -> None:
    failures = [item for item in check_modelica() if not item.ok]
    if not package_mo.is_file():
        pytest.skip(f"CombiTimeTableSmoke package.mo unavailable: {package_mo}")
    if failures:
        detail = "; ".join(f"{item.name}: {item.detail}" for item in failures)
        pytest.skip(f"OpenModelica/OMPython preflight unavailable: {detail}")


def test_direct_om_process_isolated_parallel_real_smoke(tmp_path):
    package_mo = Path(WRAPPER_PACKAGE_MO).resolve()
    _skip_if_preflight_unavailable(package_mo)

    cases = tuple(
        replace(
            case,
            cybsim_package=package_mo,
            load_cybsim=True,
            provenance={
                **dict(case.provenance),
                "phase": "External Layer vNext Phase 11O",
                "process_isolated_parallel_execution": True,
            },
        )
        for case in build_cases(stop_time=2.0, number_of_intervals=2)
    )

    result = run_om_external_batch(
        cases,
        batch_id="direct_om_process_isolated_real_smoke",
        label="Direct OM process-isolated real smoke",
        working_directory_root=tmp_path / "om_work",
        execution_policy=OMExternalExecutionPolicy(
            max_workers=2,
            parallel_mode="process_isolated",
            fail_fast=False,
        ),
        metadata={"classification": "real direct OM process-isolated parallel smoke"},
        provenance={"phase": "External Layer vNext Phase 11O"},
    )

    if not result.ok:
        diagnostics = [
            {
                "case_id": item.case_id,
                "message": item.message,
                "source": item.source,
                "exception_type": item.exception_type,
                "exception_message": item.exception_message,
                "provenance": dict(item.provenance),
            }
            for item in result.diagnostics
        ]
        pytest.fail(
            "Real process-isolated Direct OM smoke failed after successful preflight: "
            f"{diagnostics}"
        )

    assert result.provenance["parallel_mode"] == "process_isolated"
    assert result.provenance["process_isolated_parallel_execution"] is True
    assert result.provenance["process_worker_mode"] == "openmodelica_direct"
    assert result.provenance["real_parallel_openmodelica_execution"] is True
    assert result.provenance["thread_parallel_execution"] is False
    assert result.provenance["shared_om_session_parallel_execution"] is False
    assert [outcome.provenance["case_id"] for outcome in result.outcomes] == [
        "table_low",
        "table_high",
    ]

    values_by_case = {
        outcome.provenance["case_id"]: tuple(float(value) for value in outcome.values[OUTPUT_ALIAS])
        for outcome in result.outcomes
    }
    assert values_by_case["table_low"] != values_by_case["table_high"]
    assert all(outcome.provenance["worker_pid"] for outcome in result.outcomes)
    assert len(
        {
            outcome.provenance["request_provenance"]["input_trajectory_files"][0]["path"]
            for outcome in result.outcomes
        }
    ) == 2

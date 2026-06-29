from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.external_runtime_service import (
    build_external_runtime_preflight_request,
    summarize_external_runtime_preflight_request,
)
from gui.pyxcybsim_workbench.services.omedit_service import build_omedit_open_request
from gui.pyxcybsim_workbench.viewmodels.external_simulation_builder import (
    ExternalRuntimeEvidenceStatus,
)

pytestmark = pytest.mark.sandbox


def test_external_runtime_preflight_is_planned_not_executed() -> None:
    request = build_external_runtime_preflight_request()

    assert request.runtimes == ("modelica", "fmu")
    assert request.command == (
        "conda",
        "run",
        "--no-capture-output",
        "-n",
        "om_env",
        "python",
        "tools/agent/preflight_runtime.py",
        "modelica",
        "fmu",
    )
    assert request.evidence_status is ExternalRuntimeEvidenceStatus.PREFLIGHT_PLANNED
    assert "no external runtime was executed" in request.message
    assert dict(summarize_external_runtime_preflight_request(request))["runtimes"] == "modelica,fmu"


def test_external_runtime_preflight_can_target_one_runtime() -> None:
    request = build_external_runtime_preflight_request(include_modelica=False, include_fmu=True)

    assert request.runtimes == ("fmu",)
    assert request.command[-1] == "fmu"


def test_omedit_request_is_process_launch_plan_only(tmp_path: Path) -> None:
    package = tmp_path / "package.mo"
    request = build_omedit_open_request(modelica_class="Demo.Model", package_path=package)

    assert request.command == ("OMEdit", str(package), "--select", "Demo.Model")
    assert request.package_path == package
    assert request.modelica_class == "Demo.Model"
    assert not request.launch_allowed

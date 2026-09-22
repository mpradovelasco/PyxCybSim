"""Detection contract for the Workbench's external-runtime service.

These tests never require a real OpenModelica or R installation: they inject
fake check results and assert how the GUI-facing service reports them. That is
deliberate -- D3 excludes those toolchains from every distributed artifact, so
the contract that matters is how absence is *reported*, not whether this
machine happens to have them.
"""

from __future__ import annotations

import pytest

from core import runtime_detection
from core.runtime_detection import (
    R_STATE_FULL,
    R_STATE_NO_RUNTIME,
    R_STATE_RUNTIME_WITHOUT_BRIDGE,
    RuntimeCheck,
    ToolchainStatus,
)
from gui.pyxcybsim_workbench.services import external_runtime_service as service

pytestmark = pytest.mark.sandbox


def _available(name: str) -> ToolchainStatus:
    return ToolchainStatus(name=name, available=True, detail=f"{name} ok")


def _missing(name: str, remediation: str = "install it") -> ToolchainStatus:
    return ToolchainStatus(
        name=name,
        available=False,
        detail=f"{name}: not found",
        remediation=remediation,
    )


def _patch_probes(
    monkeypatch: pytest.MonkeyPatch,
    *,
    modelica: ToolchainStatus,
    fmu: ToolchainStatus,
    r_state: tuple[str, ToolchainStatus],
) -> None:
    monkeypatch.setattr(service, "detect_modelica_toolchain", lambda: modelica)
    monkeypatch.setattr(service, "detect_fmu_runtime", lambda: fmu)
    monkeypatch.setattr(service, "detect_r_state", lambda: r_state)


# --------------------------------------------------------------------------
# Single implementation of each check (task 14)
# --------------------------------------------------------------------------


def test_cli_and_gui_share_one_implementation_of_each_check() -> None:
    """The CLI must re-export core's checks, not define its own."""

    from tools.agent import preflight_runtime as cli

    for name in ("check_r", "check_rpy2", "check_pknca", "check_fmu", "check_modelica"):
        assert getattr(cli, name) is getattr(runtime_detection, name)
    assert cli.CHECKS is runtime_detection.CHECKS


def test_detection_module_does_not_depend_on_the_tools_tree() -> None:
    """core.runtime_detection must be importable from a distributed artifact.

    A distributed artifact ships core* but neither tools/ nor a checkout, so a
    dependency on tools.agent would make detection unavailable exactly where
    D3 needs it.
    """

    source = (runtime_detection.__file__ or "")
    assert source
    with open(source, encoding="utf-8") as handle:
        text = handle.read()
    assert "tools.agent" not in text
    assert "from tools" not in text


# --------------------------------------------------------------------------
# Toolchain reporting (task 16)
# --------------------------------------------------------------------------


def test_reports_available_toolchains(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_probes(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_FULL, _available("rpy2")),
    )

    report = service.probe_external_runtimes()

    assert report.probed
    assert all(item.available for item in report.items)
    assert {item.key for item in report.items} == {"modelica", "fmu", "r"}


def test_missing_openmodelica_reports_remediation_and_points_at_instructions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_probes(
        monkeypatch,
        modelica=_missing("modelica", "Install the OpenModelica toolchain."),
        fmu=_available("fmu"),
        r_state=(R_STATE_FULL, _available("rpy2")),
    )

    item = service.probe_external_runtimes().by_key("modelica")

    assert item is not None
    assert not item.available
    assert "Install the OpenModelica toolchain." in item.remediation
    assert service.TOOLCHAIN_INSTRUCTIONS in item.remediation
    assert item.needs_attention


# --------------------------------------------------------------------------
# The three R states must not collapse (task 16, D4a)
# --------------------------------------------------------------------------


def test_no_r_runtime_is_reported_as_needing_attention(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_probes(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_NO_RUNTIME, _missing("r", "Install R.")),
    )

    item = service.probe_external_runtimes().by_key("r")

    assert item is not None
    assert not item.available
    assert item.r_state == R_STATE_NO_RUNTIME
    assert item.needs_attention
    assert service.TOOLCHAIN_INSTRUCTIONS in item.remediation


def test_r_without_rpy2_is_an_optional_capability_not_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The normal out-of-the-box state for a user who has R.

    rpy2 is not shipped (D4a), so this state must read as an available optional
    component rather than as a fault the user has to repair.
    """

    _patch_probes(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_RUNTIME_WITHOUT_BRIDGE, _missing("rpy2", "")),
    )

    item = service.probe_external_runtimes().by_key("r")

    assert item is not None
    assert not item.available
    assert item.r_state == R_STATE_RUNTIME_WITHOUT_BRIDGE
    assert item.needs_attention is False
    assert "rpy2" in item.remediation
    assert "GPL-2.0-or-later" in item.remediation


def test_full_r_bridge_state_is_distinct_from_the_other_two(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_probes(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_FULL, _available("rpy2")),
    )

    item = service.probe_external_runtimes().by_key("r")

    assert item is not None
    assert item.available
    assert item.r_state == R_STATE_FULL
    assert not item.needs_attention


def test_the_three_r_states_are_three_distinct_values() -> None:
    assert len({R_STATE_NO_RUNTIME, R_STATE_RUNTIME_WITHOUT_BRIDGE, R_STATE_FULL}) == 3


# --------------------------------------------------------------------------
# Laziness: no probe on the startup path (task 17)
# --------------------------------------------------------------------------


def test_default_report_is_unprobed_and_runs_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Constructing the report must not probe; probing is explicit."""

    def _fail() -> ToolchainStatus:  # pragma: no cover - must not be called
        raise AssertionError("a probe ran without an explicit request")

    monkeypatch.setattr(service, "detect_modelica_toolchain", _fail)
    monkeypatch.setattr(service, "detect_fmu_runtime", _fail)
    monkeypatch.setattr(service, "detect_r_state", _fail)

    report = service.ExternalRuntimeReport()

    assert report.probed is False
    assert report.items == ()
    assert report.by_key("modelica") is None


# The window-level assertion that startup runs no probe lives in
# tests/gui/test_workbench_import_smoke.py, which owns the established
# offscreen-Qt fixture. Constructing a main window needs that fixture's QSettings
# isolation as well as the platform plugin, so duplicating it here is fragile.


# --------------------------------------------------------------------------
# Summary shape
# --------------------------------------------------------------------------


def test_summary_marks_an_unprobed_report(monkeypatch: pytest.MonkeyPatch) -> None:
    pairs = service.summarize_external_runtime_report(service.ExternalRuntimeReport())

    assert pairs == (("probed", "false"),)


def test_summary_lists_each_capability_once_probed(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_probes(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_NO_RUNTIME, _missing("r")),
    )

    pairs = dict(service.summarize_external_runtime_report(service.probe_external_runtimes()))

    assert pairs["probed"] == "true"
    assert pairs["modelica"] == "available"
    assert pairs["r"] == "unavailable"


# --------------------------------------------------------------------------
# Developer-route planning affordance is retained but no longer the only path
# --------------------------------------------------------------------------


def test_planning_request_is_still_available_for_the_developer_route() -> None:
    request = service.build_external_runtime_preflight_request()

    assert request.runtimes == ("modelica", "fmu")
    assert "preflight_runtime.py" in " ".join(request.command)


def test_probing_does_not_go_through_the_planned_conda_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Detection must not shell out to `conda run`, which no artifact has."""

    _patch_probes(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_FULL, _available("rpy2")),
    )

    report = service.probe_external_runtimes()

    for item in report.items:
        assert "conda" not in item.detail
        assert "om_env" not in item.detail


def test_runtime_check_carries_remediation_text() -> None:
    check = RuntimeCheck(name="x", ok=False, detail="d", remediation="fix it")

    assert check.remediation == "fix it"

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
    pknca: ToolchainStatus | None = None,
) -> list[str]:
    """Fake every probe; returns a log of which ones ran."""

    ran: list[str] = []

    def _record(name: str, value: object):
        def _probe():
            ran.append(name)
            return value

        return _probe

    monkeypatch.setattr(service, "detect_modelica_toolchain", _record("modelica", modelica))
    monkeypatch.setattr(service, "detect_fmu_runtime", _record("fmu", fmu))
    monkeypatch.setattr(service, "detect_r_state", _record("r", r_state))
    monkeypatch.setattr(
        service,
        "detect_pknca_package",
        _record("pknca", pknca if pknca is not None else _available("pknca")),
    )
    return ran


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
    # PKNCA is a fourth, separate item, present because R was detected.
    assert [item.key for item in report.items] == ["modelica", "fmu", "r", "pknca"]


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
    monkeypatch.setattr(service, "detect_pknca_package", _fail)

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


# --------------------------------------------------------------------------
# Follow-up #2: PKNCA as a separate item, probe errors, and presentation
# --------------------------------------------------------------------------


def _probe_failed(name: str) -> ToolchainStatus:
    return ToolchainStatus(
        name=name,
        available=False,
        detail=f"{name}: TimeoutExpired",
        remediation="retry",
        probe_error=True,
    )


def _rows(monkeypatch: pytest.MonkeyPatch, **probes: object) -> dict[str, object]:
    _patch_probes(monkeypatch, **probes)
    rows = service.present_external_runtime_report(service.probe_external_runtimes())
    return {row.key: row for row in rows}


def test_pknca_is_probed_only_once_r_is_detected(monkeypatch: pytest.MonkeyPatch) -> None:
    ran = _patch_probes(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_NO_RUNTIME, _missing("r")),
    )

    report = service.probe_external_runtimes()

    assert "pknca" not in ran
    assert report.by_key("pknca") is None
    assert [item.key for item in report.items] == ["modelica", "fmu", "r"]


@pytest.mark.parametrize("r_state", [R_STATE_RUNTIME_WITHOUT_BRIDGE, R_STATE_FULL])
def test_pknca_is_a_separate_item_whenever_r_is_present(
    monkeypatch: pytest.MonkeyPatch,
    r_state: str,
) -> None:
    ran = _patch_probes(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(r_state, _available("r")),
        pknca=_missing("pknca", "Install PKNCA into the R library used by the selected Rscript."),
    )

    report = service.probe_external_runtimes()
    pknca = report.by_key("pknca")

    assert ran.count("pknca") == 1
    assert pknca is not None and not pknca.available
    assert service.TOOLCHAIN_INSTRUCTIONS in pknca.remediation
    # R + rpy2 must not imply PKNCA: the R item keeps its own state only.
    assert report.by_key("r").r_state == r_state


def test_probe_errors_pass_through_to_the_availability_items(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_probes(
        monkeypatch,
        modelica=_probe_failed("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_NO_RUNTIME, _probe_failed("r")),
    )

    report = service.probe_external_runtimes()

    assert report.by_key("modelica").probe_error
    assert report.by_key("r").probe_error
    assert not report.by_key("fmu").probe_error
    # The three R states are unchanged: a probe error is not a fourth state.
    assert report.by_key("r").r_state == R_STATE_NO_RUNTIME


def test_presentation_of_available_toolchains(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = _rows(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_FULL, _available("r")),
    )

    assert all(row.kind is service.RuntimeStatusKind.AVAILABLE for row in rows.values())
    assert all(row.remediation == "" for row in rows.values())
    assert rows["modelica"].group == rows["fmu"].group == service.MODELICA_FMI_GROUP
    assert rows["r"].group == rows["pknca"].group == service.R_GROUP
    # FMPy is the shipped runtime; the OpenModelica toolchain is external.
    assert "ships with PyxCybSim" in rows["fmu"].title
    assert "omc" in rows["modelica"].title
    # R_STATE_FULL never claims PKNCA.
    assert "does not check the PKNCA package" in rows["r"].headline


def test_presentation_of_missing_openmodelica_carries_remediation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rows = _rows(
        monkeypatch,
        modelica=_missing("modelica", "Install the OpenModelica toolchain."),
        fmu=_available("fmu"),
        r_state=(R_STATE_FULL, _available("r")),
    )

    row = rows["modelica"]
    assert row.kind is service.RuntimeStatusKind.UNAVAILABLE
    assert "not found" in row.headline
    assert "Install the OpenModelica toolchain." in row.remediation
    assert service.TOOLCHAIN_INSTRUCTIONS in row.remediation


def test_presentation_of_a_broken_shipped_fmi_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = _rows(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_missing("fmu", "Install fmpy in om_env or skip FMU workflows."),
        r_state=(R_STATE_FULL, _available("r")),
    )

    assert rows["fmu"].kind is service.RuntimeStatusKind.UNAVAILABLE
    assert "damaged" in rows["fmu"].headline


def test_presentation_of_the_three_r_states(monkeypatch: pytest.MonkeyPatch) -> None:
    by_state = {}
    for state, status in (
        (R_STATE_NO_RUNTIME, _missing("r", "Install R.")),
        (R_STATE_RUNTIME_WITHOUT_BRIDGE, _missing("rpy2", "")),
        (R_STATE_FULL, _available("r")),
    ):
        rows = _rows(
            monkeypatch,
            modelica=_available("modelica"),
            fmu=_available("fmu"),
            r_state=(state, status),
        )
        by_state[state] = rows["r"]

    assert by_state[R_STATE_NO_RUNTIME].kind is service.RuntimeStatusKind.UNAVAILABLE
    assert "unavailable" in by_state[R_STATE_NO_RUNTIME].headline
    optional = by_state[R_STATE_RUNTIME_WITHOUT_BRIDGE]
    assert optional.kind is service.RuntimeStatusKind.OPTIONAL_NOT_INSTALLED
    assert "normal state" in optional.headline
    assert "error" not in optional.headline.lower()
    assert "rpy2" in optional.remediation
    assert by_state[R_STATE_FULL].kind is service.RuntimeStatusKind.AVAILABLE
    assert len({row.kind for row in by_state.values()}) == 3


def test_presentation_of_pknca_present_and_absent(monkeypatch: pytest.MonkeyPatch) -> None:
    present = _rows(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_RUNTIME_WITHOUT_BRIDGE, _missing("rpy2", "")),
        pknca=_available("pknca"),
    )["pknca"]
    absent = _rows(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_FULL, _available("r")),
        pknca=_missing("pknca", "Install PKNCA."),
    )["pknca"]

    assert present.kind is service.RuntimeStatusKind.AVAILABLE
    assert absent.kind is service.RuntimeStatusKind.UNAVAILABLE
    assert "not installed" in absent.headline


def test_probe_errors_present_as_check_failed_not_as_absence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rows = _rows(
        monkeypatch,
        modelica=_probe_failed("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_FULL, _available("r")),
        pknca=_probe_failed("pknca"),
    )

    for key in ("modelica", "pknca"):
        assert rows[key].kind is service.RuntimeStatusKind.CHECK_FAILED
        assert "Refresh" in rows[key].remediation
        assert "not found" not in rows[key].headline
        assert "not installed" not in rows[key].headline


def test_probe_error_on_r_detection_is_check_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = _rows(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_NO_RUNTIME, _probe_failed("r")),
    )

    assert rows["r"].kind is service.RuntimeStatusKind.CHECK_FAILED
    assert "pknca" not in rows


def test_a_probe_run_that_raised_presents_every_capability_as_not_checked() -> None:
    rows = service.present_probe_failure("RuntimeError: boom")

    assert [row.key for row in rows] == ["modelica", "fmu", "r"]
    assert all(row.kind is service.RuntimeStatusKind.CHECK_FAILED for row in rows)
    assert all("RuntimeError: boom" in row.detail for row in rows)


def test_markdown_uses_text_markers_groups_and_the_instructions_pointer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import datetime

    _patch_probes(
        monkeypatch,
        modelica=_missing("modelica", "Install the OpenModelica toolchain."),
        fmu=_available("fmu"),
        r_state=(R_STATE_RUNTIME_WITHOUT_BRIDGE, _missing("rpy2", "")),
    )
    rows = service.present_external_runtime_report(service.probe_external_runtimes())

    text = service.format_external_runtime_markdown(
        rows,
        checked_at=datetime(2026, 9, 23, 10, 42, 13),
    )

    assert "Checked at 10:42:13" in text
    assert text.index("## OpenModelica and FMI") < text.index("## R")
    for marker in ("✗ Not available", "✓ Available", "○ Optional component not installed"):
        assert marker in text
    assert service.TOOLCHAIN_INSTRUCTIONS in text


def test_presenting_an_unprobed_report_runs_nothing_and_yields_no_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ran = _patch_probes(
        monkeypatch,
        modelica=_available("modelica"),
        fmu=_available("fmu"),
        r_state=(R_STATE_FULL, _available("r")),
    )

    assert service.present_external_runtime_report(service.ExternalRuntimeReport()) == ()
    assert ran == []

"""Focused coverage for ``core.runtime_detection.detect_r_state``.

D2-P1 acceptance and diagnostic output (``packaging/d2_installer_checks.py``,
``packaging/d4a_rpy2_route_check.py``, ``packaging/active_conda_compatibility.py``)
all read the ``ToolchainStatus`` returned alongside ``R_STATE_RUNTIME_WITHOUT_BRIDGE``.
It must confirm R was actually detected, not merely report the rpy2 probe.
"""

from __future__ import annotations

import pytest

from core import runtime_detection as rd

pytestmark = pytest.mark.sandbox


def test_runtime_without_bridge_status_confirms_r_was_detected(monkeypatch: pytest.MonkeyPatch) -> None:
    r_checks = [rd.RuntimeCheck(name="r:rscript", ok=True, detail="Rscript at C:/R/Rscript.exe")]
    rpy2_checks = [
        rd.RuntimeCheck(
            name="rpy2",
            ok=False,
            detail="ModuleNotFoundError: No module named 'rpy2'",
            remediation="Install rpy2 into this installation's Python runtime.",
        )
    ]
    monkeypatch.setattr(rd, "check_r", lambda: r_checks)
    monkeypatch.setattr(rd, "check_rpy2", lambda: rpy2_checks)

    state, status = rd.detect_r_state()

    assert state == rd.R_STATE_RUNTIME_WITHOUT_BRIDGE
    # The state name/docstring say "R present, rpy2 absent" -- the returned
    # status must agree, not read as an unavailable toolchain.
    assert status.available is True
    assert status.name == rd.R_TOOLCHAIN
    assert "Rscript at C:/R/Rscript.exe" in status.detail
    assert "rpy2" in status.detail.lower()
    assert status.remediation == "Install rpy2 into this installation's Python runtime."


def test_no_runtime_state_unaffected(monkeypatch: pytest.MonkeyPatch) -> None:
    r_checks = [
        rd.RuntimeCheck(name="r:rscript", ok=False, detail="Rscript not found", remediation="Install R.")
    ]
    monkeypatch.setattr(rd, "check_r", lambda: r_checks)

    state, status = rd.detect_r_state()

    assert state == rd.R_STATE_NO_RUNTIME
    assert status.available is False


def test_full_state_also_confirms_r_was_detected(monkeypatch: pytest.MonkeyPatch) -> None:
    r_checks = [rd.RuntimeCheck(name="r:rscript", ok=True, detail="Rscript at C:/R/Rscript.exe")]
    rpy2_checks = [rd.RuntimeCheck(name="rpy2", ok=True, detail="rpy2 3.5.16")]
    monkeypatch.setattr(rd, "check_r", lambda: r_checks)
    monkeypatch.setattr(rd, "check_rpy2", lambda: rpy2_checks)

    state, status = rd.detect_r_state()

    assert state == rd.R_STATE_FULL
    assert status.available is True
    # The returned status must not collapse to the rpy2-only status: it must
    # still name the R toolchain and carry the R evidence, not just rpy2's.
    assert status.name == rd.R_TOOLCHAIN
    assert "Rscript at C:/R/Rscript.exe" in status.detail
    assert "rpy2 3.5.16" in status.detail

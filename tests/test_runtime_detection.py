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


def test_llm_preview_is_route_specific_without_import_or_network(monkeypatch):
    from test_llm_profiles import profile
    def denied(*a, **k):
        raise AssertionError("unexpected runtime import")
    monkeypatch.setattr(rd, "import_module_version", denied)
    checks = rd.check_llm(profile(), package_version=lambda name: "fixture")
    assert all(check.ok for check in checks)
    assert any("unprobed" in check.detail for check in checks)
    assert not rd.check_llm()[0].ok


def test_llm_preview_reports_missing_sdk_credential_without_values():
    from dataclasses import replace
    from importlib.metadata import PackageNotFoundError
    from test_llm_profiles import profile
    from core.llm import contracts as c
    value = profile(True, True)
    value = replace(value, generation=replace(value.generation,
        credential=c.CredentialReference(c.CredentialStore.ENVIRONMENT,"SYNTHETIC_KEY")))
    def missing(name):
        raise PackageNotFoundError(name)
    checks = rd.check_llm(value, package_version=missing, credential_present=lambda ref: False)
    assert any(not check.ok and "credential" in check.name for check in checks)
    assert all("SYNTHETIC_KEY" not in check.detail for check in checks)


def test_llm_preflight_distinguishes_environment_name_from_unknown_os_store(monkeypatch):
    from dataclasses import replace
    from test_llm_profiles import profile
    from core.llm import contracts as c
    from core.llm import credentials

    def denied(*args, **kwargs):
        pytest.fail("Offline preflight must never resolve credentials")

    monkeypatch.setattr(credentials, "resolve_credential", denied)
    monkeypatch.setattr(credentials, "WindowsCredentialStore", denied)
    monkeypatch.setattr(credentials.sys, "platform", "win32")
    name = "PYX_SYNTHETIC_TEST_KEY"
    value = profile()
    value = replace(value, generation=replace(value.generation,
        credential=c.CredentialReference(c.CredentialStore.ENVIRONMENT, name)),
        embedding=replace(value.embedding, credential=c.CredentialReference(c.CredentialStore.OS_STORE, "fixture")))
    monkeypatch.delenv(name, raising=False)
    checks = {check.name: check for check in rd.check_llm(value, package_version=lambda name: "fixture")}
    assert not checks["llm:generation:credential"].ok
    assert "missing in this process" in checks["llm:generation:credential"].detail
    assert "presence unknown" in checks["llm:embedding:credential"].detail
    monkeypatch.setenv(name, "synthetic-value")
    checks = {check.name: check for check in rd.check_llm(value, package_version=lambda name: "fixture")}
    assert checks["llm:generation:credential"].ok
    assert "name present" in checks["llm:generation:credential"].detail
    assert all("synthetic-value" not in check.detail for check in checks.values())


def test_llm_cli_only_adapts_shared_state_selection(tmp_path, monkeypatch):
    from test_llm_profiles import profile
    from core.llm.state import StateLocations, StateStore
    from tools.agent import preflight_runtime as cli
    locations = StateLocations.resolve(user_root=tmp_path / "user", installation_root=tmp_path / "installation")
    store = StateStore(locations)
    store.put(profile())
    seen = []
    def check(value):
        seen.append(value)
        return [rd.RuntimeCheck("llm:fixture",True,"Offline fixture")]
    monkeypatch.setattr(cli,"check_llm",check)
    assert cli.main(["llm","--skip-import-origin-check","--llm-user-root",str(locations.user),
                     "--llm-profile","fixture"]) == 0
    assert seen == [profile()]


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


# --------------------------------------------------------------------------
# probe_error: a probe that could not complete is not an absent capability
# --------------------------------------------------------------------------


def test_omc_found_but_timing_out_is_a_probe_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rd.shutil, "which", lambda name: "C:/OM/bin/omc.exe")
    monkeypatch.setattr(
        rd,
        "_run_capture",
        lambda *_a, **_k: (rd.PROBE_EXCEPTION_CODE, "", "TimeoutExpired: omc"),
    )

    status = rd.detect_modelica_toolchain()

    assert status.available is False
    assert status.probe_error is True


def test_omc_absent_is_not_a_probe_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rd.shutil, "which", lambda name: None)

    status = rd.detect_modelica_toolchain()

    assert status.available is False
    assert status.probe_error is False
    assert "not found" in status.detail


def test_omc_failing_normally_is_not_a_probe_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rd.shutil, "which", lambda name: "C:/OM/bin/omc.exe")
    monkeypatch.setattr(rd, "_run_capture", lambda *_a, **_k: (1, "", "broken install"))

    assert rd.detect_modelica_toolchain().probe_error is False


def test_r_detection_timeout_is_check_failed_not_absence(monkeypatch: pytest.MonkeyPatch) -> None:
    """Decision 2: an Rscript that does not answer must not read as "R absent"."""

    from core.models_r import utils_r_system as urs

    def _timeout(*_args: object, **_kwargs: object):
        raise urs.RscriptTimeoutError("Timed out after 30 s running Rscript")

    monkeypatch.setattr(urs, "detect_r_paths", _timeout)
    monkeypatch.delenv("RSCRIPT", raising=False)
    monkeypatch.setattr(rd.shutil, "which", lambda name: None)

    state, status = rd.detect_r_state()

    assert state == rd.R_STATE_NO_RUNTIME
    assert status.available is False
    assert status.probe_error is True
    assert "RscriptTimeoutError" in status.detail


def test_r_absent_is_not_a_probe_error(monkeypatch: pytest.MonkeyPatch) -> None:
    from core.models_r import utils_r_system as urs

    def _absent(*_args: object, **_kwargs: object):
        raise urs.RPathDetectionError("Rscript not found")

    monkeypatch.setattr(urs, "detect_r_paths", _absent)
    monkeypatch.delenv("RSCRIPT", raising=False)
    monkeypatch.setattr(rd.shutil, "which", lambda name: None)

    state, status = rd.detect_r_state()

    assert state == rd.R_STATE_NO_RUNTIME
    assert status.probe_error is False


def test_pknca_package_view_reuses_check_pknca(monkeypatch: pytest.MonkeyPatch) -> None:
    checks = [
        rd.RuntimeCheck(name="r:detect", ok=True, detail="rscript=C:/R/Rscript.exe"),
        rd.RuntimeCheck(
            name="r:package:PKNCA",
            ok=False,
            detail="PKNCA not installed",
            remediation="Install PKNCA into the R library used by the selected Rscript.",
        ),
    ]
    monkeypatch.setattr(rd, "check_pknca", lambda: checks)

    status = rd.detect_pknca_package()

    assert status.name == "pknca"
    assert status.available is False
    assert status.probe_error is False
    assert "Install PKNCA" in status.remediation


def test_new_field_defaults_keep_existing_constructors_working() -> None:
    check = rd.RuntimeCheck(name="x", ok=False, detail="d")
    status = rd.ToolchainStatus(name="x", available=False, detail="d")

    assert check.probe_error is False
    assert status.probe_error is False


def _real_r_discovery(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
    *,
    candidates: bool,
    subprocess_run,
) -> None:
    """Drive the real Windows discovery chain, faking only candidates and subprocess.

    `detect_r_paths` -> `detect_rscript` -> `detect_system_rscript` ->
    `_validate_rscript` -> `_run_rscript_expr` -> `subprocess.run`.
    """

    from core.models_r import utils_r_system as urs

    rscript = tmp_path / "R-4.6.1" / "bin" / "x64" / "Rscript.exe"
    rscript.parent.mkdir(parents=True)
    rscript.write_text("", encoding="utf-8")
    listed = [((4, 6, 1), rscript)] if candidates else []
    monkeypatch.setattr(urs, "_collect_system_r_candidates", lambda: listed)
    monkeypatch.setattr(urs.subprocess, "run", subprocess_run)
    monkeypatch.delenv("RSCRIPT", raising=False)
    monkeypatch.setattr(rd.shutil, "which", lambda name: None)


def _timing_out(cmd, **kwargs):
    import subprocess

    raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))


def test_system_r_timing_out_through_the_real_discovery_chain_is_check_failed(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    """Copilot review, PR #4: the timeout must survive candidate discovery."""

    _real_r_discovery(monkeypatch, tmp_path, candidates=True, subprocess_run=_timing_out)

    state, status = rd.detect_r_state()

    assert state == rd.R_STATE_NO_RUNTIME
    assert status.available is False
    assert status.probe_error is True  # "! Could not be checked", not "R absent"


def test_no_system_r_through_the_real_discovery_chain_is_plain_absence(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    def _must_not_run(*_args, **_kwargs):  # pragma: no cover - no candidate to validate
        raise AssertionError("no Rscript should have been executed")

    _real_r_discovery(monkeypatch, tmp_path, candidates=False, subprocess_run=_must_not_run)

    state, status = rd.detect_r_state()

    assert state == rd.R_STATE_NO_RUNTIME
    assert status.probe_error is False

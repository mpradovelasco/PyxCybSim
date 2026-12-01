"""The D2 installer's frozen behaviour, checked statically against its source.

The behavioural proof for D2 is the Windows Sandbox acceptance run, which
installs, upgrades, launches and uninstalls the real artifact. That run needs a
disposable Windows guest and takes many minutes, so it cannot be part of the
ordinary test suite. What can live here is the part that is decidable from
`packaging/pyxcybsim_workbench.iss` alone: the promises whose violation would be
a silent regression rather than a visible failure.

Each assertion maps to a frozen decision in
`doc/pyxcybsim_workbench_operational_layer.md` 8.3 or to a Phase 4 acceptance
criterion, and the AppId one is the load-bearing case: change that GUID and
every future installer stops recognising the installation it should replace,
producing a second parallel copy instead of an upgrade.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[1]
ISS = ROOT / "packaging" / "pyxcybsim_workbench.iss"

#: Frozen at the first D2 build. Changing it breaks every future upgrade.
STABLE_APP_ID = "{{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}"


@pytest.fixture(scope="module")
def iss() -> str:
    return ISS.read_text(encoding="utf-8")


def directive(text: str, name: str) -> str | None:
    match = re.search(rf"^{re.escape(name)}=(.*)$", text, re.MULTILINE)
    return match.group(1).strip() if match else None


def test_installer_source_exists() -> None:
    assert ISS.is_file(), f"the D2 installer source is missing: {ISS}"


def test_third_party_information_is_separate_from_unchanged_project_license(iss: str) -> None:
    assert directive(iss, "InfoBeforeFile") == "{#ThirdPartyNoticesFile}"
    assert directive(iss, "LicenseFile") == r"{#PayloadDir}\LICENSE"
    assert "#error ThirdPartyNoticesFile" in iss


def test_app_id_is_the_frozen_stable_identity(iss: str) -> None:
    assert directive(iss, "AppId") == STABLE_APP_ID


def test_installer_requires_explicit_product_version(iss: str) -> None:
    assert "#ifndef AppVersion\n  #error AppVersion must be defined:" in iss
    assert "#define AppVersion" not in iss
    assert directive(iss, "AppVersion") == "{#AppVersion}"
    assert directive(iss, "VersionInfoVersion") == "{#AppVersion}"
    assert directive(iss, "UninstallDisplayName") == "{#AppName} {#AppVersion}"


def test_installs_per_user_by_default(iss: str) -> None:
    assert directive(iss, "PrivilegesRequired") == "lowest"
    assert directive(iss, "DefaultDirName") == r"{localappdata}\Programs\{#AppName}"


def test_start_menu_shortcut_targets_the_d1_launcher(iss: str) -> None:
    icons = [line for line in iss.splitlines()
             if line.startswith("Name:") and "{group}" in line]
    assert any("{#LauncherName}" in line for line in icons), (
        "the Start Menu entry must run the same launcher the portable route runs"
    )


def test_declares_no_environment_or_association_changes(iss: str) -> None:
    """D2 must not put the embedded Python on PATH or set any variable."""
    assert directive(iss, "ChangesEnvironment") == "no"
    assert directive(iss, "ChangesAssociations") == "no"
    registry = re.findall(r"^Root:\s*HK.*$", iss, re.MULTILINE)
    assert registry == [
        'Root: HKA; Subkey: "{#SafetyKey}"; ValueType: string; ValueName: "{#SafetyName}"; '
        'ValueData: "{#SafetyVersion}|{app}"; Flags: uninsdeletevalue uninsdeletekeyifempty'
    ]
    assert "Session Manager\\Environment" not in iss


def test_payload_comes_only_from_the_staged_d1_directory(iss: str) -> None:
    """Every [Files] source must be the checksum-verified payload directory.

    A second source would mean the installer ships something the accepted D1
    archive does not contain, which is exactly what payload equivalence forbids.
    """
    sources = re.findall(r"^Source:\s*\"([^\"]+)\"", iss, re.MULTILINE)
    assert sources, "the installer must actually ship the payload"
    assert all(s.startswith("{#PayloadDir}") for s in sources), sources


def test_payload_is_copied_verbatim_and_stays_replaceable(iss: str) -> None:
    """`ignoreversion` keeps an upgrade from silently keeping an older DLL.

    Without it Inno skips a versioned file whose installed copy has an equal or
    higher version, so an upgrade could leave a Qt or PyFMI library that is not
    the one the payload was validated with.
    """
    files = [
        line for line in iss.splitlines()
        if line.startswith("Source:") and "dontcopy" not in line
    ]
    assert files
    for line in files:
        assert "ignoreversion" in line, line
        assert "recursesubdirs" in line and "createallsubdirs" in line, line


def test_no_freeze_tool_or_fused_executable(iss: str) -> None:
    """O2: Qt and PyFMI must stay discrete, user-replaceable files."""
    lowered = iss.lower()
    for forbidden in ("pyinstaller", "onefile", "--onefile", "nuitka", "cx_freeze"):
        assert forbidden not in lowered, forbidden


def test_installs_no_external_toolchain_and_no_rpy2(iss: str) -> None:
    """D3 and D4a: the installer bundles no OpenModelica, no R, no rpy2."""
    lowered = iss.lower()
    for forbidden in ("rpy2", "openmodelica", "omc.exe", "r-4.", "rscript"):
        assert forbidden not in lowered, forbidden
    # Interactive launch stays opt-in. The static Codex probe in [Code] uses
    # the installed interpreter and has its own contract below.
    run_lines = [ln for ln in iss.splitlines() if ln.startswith("Filename:")]
    for line in run_lines:
        assert "{#LauncherName}" in line or "{uninstallexe}" in line, line


def test_d2_checks_codex_without_launching_an_external_executable(iss: str) -> None:
    assert directive(iss, "SetupLogging") == "yes"
    assert re.findall(r"\b(?:Exec|ExecAsOriginalUser|ShellExec)\(", iss) == ["ExecAsOriginalUser("]
    assert r"ExecAsOriginalUser(ExpandConstant('{app}\python\python.exe')," in iss
    assert "'-I -B -m gui.pyxcybsim_workbench.services.codex_local_runtime'" in iss
    assert "Log(CodexRuntimeMessage)" in iss
    assert "CurPageID = wpFinished" in iss
    assert all(f"{code}: CodexRuntimeMessage :=" in iss for code in (0, 10, 11, 12))


def test_uninstall_uses_inno_ownership_log(iss: str) -> None:
    """Inno removes its files while preserving unknown files in the directory."""
    assert "[UninstallDelete]" not in iss
    assert "DelTree(" not in iss


def test_upgrade_uses_only_the_verified_incoming_path_inventory(iss: str) -> None:
    assert 'Source: "{#PayloadDir}\\D2-PAYLOAD-PATHS.txt"' in iss
    assert "function PrepareToInstall(" in iss
    assert "UnexpectedExistingFile(Root, '', Expected)" in iss
    assert "FILE_ATTRIBUTE_REPARSE_POINT" in iss
    assert "A legacy installation is registered." in iss
    assert "CompareText('{#SafetyVersion}|' + RemoveBackslashUnlessRoot(RegisteredRoot)," in iss


@pytest.mark.parametrize("name", ["windows_sandbox_acceptance.ps1", "windows_sandbox_acceptance_guest.ps1"])
def test_windows_qualification_preserves_the_effective_powershell_security_policy(name: str) -> None:
    source = (ROOT / "packaging" / name).read_text(encoding="utf-8")
    assert re.search(r"(?i)-(?:ExecutionPolicy)\b|\bSet-ExecutionPolicy\b|\bUnblock-File\b", source) is None
    if name == "windows_sandbox_acceptance.ps1":
        assert "powershell.exe -NoProfile -File " in source
    else:
        assert "ArgumentList = @('-NoProfile', '-File', $runner, '-StandardActor')" in source

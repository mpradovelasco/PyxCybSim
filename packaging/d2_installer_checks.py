"""Installer-specific D2 assertions, for the phases around install/uninstall.

The product-level checks are already covered by ``clean_host_acceptance.py``,
which works unchanged against an installed tree because it derives the artifact
root from its own interpreter. What is left, and what this covers, is what the
*installer* is responsible for: where it put the product, the Start Menu entry,
uninstall registration, and -- the part that matters most -- that it neither
mutated the environment nor installed a Conda, Python, OpenModelica, R or rpy2
runtime of its own.

Requires Python 3.10 or later (uses ``X | Y`` union annotations and
``pathlib.Path.is_relative_to``); it does not import the product, so any such
interpreter on the acceptance host will do. Two phases:

    python d2_installer_checks.py pre-uninstall  --install-dir <dir> --user-project <dir>
    python d2_installer_checks.py post-uninstall --install-dir <dir> --user-project <dir>

``pre-uninstall`` also creates the user-state sentinel outside the installation,
so that ``post-uninstall`` can prove the uninstaller left it alone.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import traceback
import winreg
from pathlib import Path

APP_NAME = "PyxCybSim Workbench"
# Must match [Setup] AppId in packaging/pyxcybsim_workbench.iss. Inno registers
# per-user uninstall information under this key plus "_is1".
APP_ID = "{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}"
UNINSTALL_KEY = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_ID}_is1"

SENTINEL_TEXT = "user state that the uninstaller must never touch"

failures: list[str] = []
results: list[tuple[str, bool, str]] = []


def check(title, fn):
    print()
    print("-" * 74)
    print(title)
    print("-" * 74)
    try:
        detail = fn()
        print(f"[PASS] {detail}")
        results.append((title, True, str(detail)))
    except Exception as exc:
        detail = f"{type(exc).__name__}: {exc}"
        print(f"[FAIL] {detail}")
        traceback.print_exc(limit=3)
        failures.append(title)
        results.append((title, False, detail))


def start_menu_shortcut() -> Path:
    appdata = Path(os.environ["APPDATA"])
    return appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "PyxCybSim" / f"{APP_NAME}.lnk"


def read_uninstall_registration() -> dict | None:
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(root, UNINSTALL_KEY) as key:
                values = {}
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                    except OSError:
                        break
                    values[name] = value
                    i += 1
                values["_hive"] = "HKCU" if root == winreg.HKEY_CURRENT_USER else "HKLM"
                return values
        except FileNotFoundError:
            continue
    return None


def env_has_product_traces() -> list[str]:
    """Any sign the installer edited the environment. It must have edited none."""
    traces = []
    for scope, root, subkey in (
        ("HKCU", winreg.HKEY_CURRENT_USER, "Environment"),
        ("HKLM", winreg.HKEY_LOCAL_MACHINE,
         r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ):
        try:
            with winreg.OpenKey(root, subkey) as key:
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                    except OSError:
                        break
                    i += 1
                    text = str(value)
                    low = text.lower()
                    if "pyxcybsim" in low:
                        traces.append(f"{scope}\\{subkey}\\{name} = {text}")
                    elif name.upper() in {"PYTHONHOME", "PYTHONPATH", "CONDA_PREFIX"} and text:
                        traces.append(f"{scope}\\{subkey}\\{name} = {text}")
        except OSError:
            continue
    return traces


# ---------------------------------------------------------------- pre-uninstall


def pre_install_location(install_dir: Path) -> str:
    expected = Path(os.environ["LOCALAPPDATA"]) / "Programs" / APP_NAME
    if install_dir.resolve() != expected.resolve():
        raise AssertionError(f"installed at {install_dir}, expected the per-user default {expected}")
    if not (install_dir / "python" / "python.exe").is_file():
        raise AssertionError("no embedded interpreter at the install location")
    files = sum(1 for p in install_dir.rglob("*") if p.is_file())
    return f"per-user default location {install_dir}, {files} files"


def pre_start_menu() -> str:
    lnk = start_menu_shortcut()
    if not lnk.is_file():
        raise AssertionError(f"no Start Menu shortcut at {lnk}")
    # Resolve the target without extra dependencies, via the Shell COM object.
    import subprocess
    ps = (f"$s=(New-Object -COM WScript.Shell).CreateShortcut('{lnk}');"
          f"Write-Output $s.TargetPath; Write-Output $s.WorkingDirectory")
    # splitlines, not split: the install path contains a space, so splitting on
    # whitespace truncates the target at "…\Programs\PyxCybSim".
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                         capture_output=True, text=True, check=True).stdout.splitlines()
    out = [line.strip() for line in out if line.strip()]
    target = out[0] if out else ""
    workdir = out[1] if len(out) > 1 else ""
    if not target.lower().endswith("pyxcybsim-workbench.cmd"):
        raise AssertionError(f"shortcut targets {target!r}, expected the D1 launcher")
    if not Path(target).is_file():
        raise AssertionError(f"shortcut target does not exist: {target}")
    return f"{lnk.name} -> {target} (working dir {workdir})"


def pre_uninstall_registration(install_dir: Path) -> str:
    reg = read_uninstall_registration()
    if reg is None:
        raise AssertionError(f"no uninstall registration under {UNINSTALL_KEY}")
    loc = reg.get("InstallLocation", "")
    if loc and Path(loc.rstrip("\\")).resolve() != install_dir.resolve():
        raise AssertionError(f"registration points at {loc!r}, not {install_dir}")
    uninstaller = reg.get("UninstallString", "").strip('"')
    if not uninstaller or not Path(uninstaller.split('"')[0]).is_file():
        raise AssertionError(f"UninstallString does not resolve to a file: {uninstaller!r}")
    return (f"{reg['_hive']} {reg.get('DisplayName')} {reg.get('DisplayVersion')}, "
            f"uninstaller {Path(uninstaller).name}")


def pre_no_foreign_runtime(install_dir: Path) -> str:
    """The installer must not have added a Conda, Python, R, OpenModelica or rpy2 runtime."""
    problems = []
    for exe in ("conda", "conda.exe"):
        found = shutil.which(exe)
        if found:
            problems.append(f"conda appeared on PATH: {found}")
    found = shutil.which("python")
    if found and not Path(found).resolve().is_relative_to(install_dir.resolve()):
        problems.append(f"external python appeared on PATH: {found}")
    for exe in ("omc", "R.exe", "Rscript.exe"):
        if shutil.which(exe):
            problems.append(f"{exe} appeared on PATH (the installer must install no toolchain)")
    if list(install_dir.rglob("rpy2")):
        problems.append("rpy2 is present inside the installation (D4a forbids shipping it)")
    if list(install_dir.rglob("conda-meta")) or list(install_dir.rglob("conda.exe")):
        problems.append("Conda machinery is present inside the installation")
    if problems:
        raise AssertionError("; ".join(problems))
    return "no Conda, external Python, OpenModelica, R or rpy2 runtime was added by the installer"


def pre_no_env_mutation() -> str:
    traces = env_has_product_traces()
    if traces:
        raise AssertionError(f"environment was mutated: {traces}")
    return "no PATH or environment variable mentions the product"


def pre_no_user_state_in_install(install_dir: Path) -> str:
    found = [str(p.relative_to(install_dir)) for p in install_dir.rglob(".pyxcybsim")]
    if found:
        raise AssertionError(f".pyxcybsim/ exists inside the installation: {found}")
    return "no .pyxcybsim/ inside the installation directory"


def make_user_state(user_project: Path) -> str:
    """Create user state outside the installation for the uninstaller to spare."""
    state = user_project / ".pyxcybsim"
    state.mkdir(parents=True, exist_ok=True)
    (state / "config.json").write_text(json.dumps({"sentinel": SENTINEL_TEXT}, indent=2),
                                       encoding="utf-8")
    (user_project / "my_experiment.txt").write_text(SENTINEL_TEXT, encoding="utf-8")
    return f"created {state} and {user_project / 'my_experiment.txt'}"


# --------------------------------------------------------------- post-uninstall


def post_install_dir_removed(install_dir: Path) -> str:
    if install_dir.exists():
        leftovers = [str(p.relative_to(install_dir)) for p in install_dir.rglob("*")][:20]
        raise AssertionError(f"{install_dir} still exists; leftovers: {leftovers}")
    return f"{install_dir} removed"


def post_start_menu_removed() -> str:
    lnk = start_menu_shortcut()
    if lnk.exists():
        raise AssertionError(f"Start Menu shortcut survived: {lnk}")
    if lnk.parent.exists() and any(lnk.parent.iterdir()):
        raise AssertionError(f"Start Menu group not cleaned: {list(lnk.parent.iterdir())}")
    return "Start Menu shortcut and group removed"


def post_registration_removed() -> str:
    reg = read_uninstall_registration()
    if reg is not None:
        raise AssertionError(f"uninstall registration survived: {reg.get('DisplayName')}")
    return f"uninstall registration removed from {UNINSTALL_KEY}"


def post_user_state_preserved(user_project: Path) -> str:
    state = user_project / ".pyxcybsim" / "config.json"
    other = user_project / "my_experiment.txt"
    if not state.is_file():
        raise AssertionError(f"UNINSTALLER DESTROYED USER STATE: {state} is gone")
    if json.loads(state.read_text(encoding="utf-8")).get("sentinel") != SENTINEL_TEXT:
        raise AssertionError(f"user state was modified: {state}")
    if not other.is_file() or other.read_text(encoding="utf-8") != SENTINEL_TEXT:
        raise AssertionError(f"user project file was destroyed or modified: {other}")
    return f"{state} and {other} untouched, contents intact"


# -------------------------------------------------------------- installed-state


def count_our_registrations() -> list[str]:
    """Every uninstall entry that is this product, across both hives.

    An upgrade that changed the AppId, or one that failed to replace the
    previous entry, would show up here as two registrations -- which is exactly
    the failure a stable AppId exists to prevent.
    """
    found = []
    base = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    for hive, root in (("HKCU", winreg.HKEY_CURRENT_USER), ("HKLM", winreg.HKEY_LOCAL_MACHINE)):
        try:
            with winreg.OpenKey(root, base) as key:
                i = 0
                while True:
                    try:
                        sub = winreg.EnumKey(key, i)
                    except OSError:
                        break
                    i += 1
                    try:
                        with winreg.OpenKey(key, sub) as subkey:
                            name, _ = winreg.QueryValueEx(subkey, "DisplayName")
                            if "pyxcybsim" in str(name).lower():
                                try:
                                    ver, _ = winreg.QueryValueEx(subkey, "DisplayVersion")
                                except OSError:
                                    ver = "?"
                                found.append(f"{hive}\\{sub} = {name} {ver}")
                    except OSError:
                        continue
        except OSError:
            continue
    return found


def state_single_registration(expect_version: str | None) -> str:
    entries = count_our_registrations()
    if len(entries) != 1:
        raise AssertionError(f"expected exactly one installation, found {len(entries)}: {entries}")
    reg = read_uninstall_registration()
    if reg is None:
        raise AssertionError("the single entry is not under the stable AppId key")
    version = reg.get("DisplayVersion")
    if expect_version and version != expect_version:
        raise AssertionError(f"registered version is {version!r}, expected {expect_version!r}")
    return f"one installation, stable AppId, DisplayVersion={version}"


def state_no_parallel_install_dirs(install_dir: Path) -> str:
    programs = install_dir.parent
    siblings = [p.name for p in programs.iterdir()
                if p.is_dir() and p.name.lower().startswith("pyxcybsim")]
    if siblings != [install_dir.name]:
        raise AssertionError(f"parallel installations under {programs}: {siblings}")
    files = sum(1 for p in install_dir.rglob("*") if p.is_file())
    return f"exactly one installation directory {install_dir} ({files} files)"


def state_product_runs(install_dir: Path) -> str:
    import subprocess
    exe = install_dir / "python" / "python.exe"
    proc = subprocess.run(
        [str(exe), "-c",
         "from gui.pyxcybsim_workbench.app import main; raise SystemExit(main())", "--version"],
        capture_output=True, text=True, cwd=str(install_dir.parent))
    if proc.returncode != 0:
        raise AssertionError(f"--version exited {proc.returncode}: {proc.stderr.strip()[:300]}")
    return f"product runs after this step: {proc.stdout.strip()}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("phase", choices=["pre-uninstall", "post-uninstall", "installed-state"])
    parser.add_argument("--expect-version", default=None,
                        help="installed-state only: the DisplayVersion that must be registered")
    parser.add_argument("--install-dir", type=Path, required=True)
    parser.add_argument("--user-project", type=Path, required=True)
    args = parser.parse_args()

    install_dir = args.install_dir
    user_project = args.user_project

    print("=" * 74)
    print(f"D2 installer checks -- {args.phase}")
    print(f"install dir  : {install_dir}")
    print(f"user project : {user_project}")
    print("=" * 74)

    if args.phase == "installed-state":
        check("Exactly one installation, under the stable AppId",
              lambda: state_single_registration(args.expect_version))
        check("No parallel installation directory",
              lambda: state_no_parallel_install_dirs(install_dir))
        check("Start Menu shortcut still correct", pre_start_menu)
        check("Product still launches", lambda: state_product_runs(install_dir))
    elif args.phase == "pre-uninstall":
        check("Installed to the per-user default location", lambda: pre_install_location(install_dir))
        check("Start Menu shortcut created, targeting the D1 launcher", pre_start_menu)
        check("Uninstall registration present", lambda: pre_uninstall_registration(install_dir))
        check("Installer added no Conda/Python/OpenModelica/R/rpy2 runtime",
              lambda: pre_no_foreign_runtime(install_dir))
        check("Installer mutated no PATH or environment variable", pre_no_env_mutation)
        check("No .pyxcybsim/ inside the installation",
              lambda: pre_no_user_state_in_install(install_dir))
        check("User state created outside the installation", lambda: make_user_state(user_project))
    else:
        check("Installation directory removed", lambda: post_install_dir_removed(install_dir))
        check("Start Menu shortcut removed", post_start_menu_removed)
        check("Uninstall registration removed", post_registration_removed)
        check("Installer left no environment mutation behind", pre_no_env_mutation)
        check("User project and .pyxcybsim/ preserved",
              lambda: post_user_state_preserved(user_project))

    print()
    print("=" * 74)
    for title, ok, detail in results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {title}")
        print(f"         {detail}")
    print()
    if failures:
        print(f"RESULT: FAIL ({len(failures)}): {failures}")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

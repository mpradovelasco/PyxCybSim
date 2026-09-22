"""D1 clean-Windows acceptance check, run on the target machine.

This is the gate the local validation cannot substitute for: a Windows host with
**no Conda installed and no user Python installed**. It is written to be run by
the portable artifact's own embedded interpreter, because that is the only
Python the clean host is allowed to have:

    <artifact>\\python\\python.exe packaging\\clean_host_acceptance.py

or, from anywhere:

    C:\\PyxCybSim-1.2.0-portable\\python\\python.exe clean_host_acceptance.py

Host cleanliness means exactly three things: no Conda installation is required,
no external or user Python installation is required, and execution uses only
the artifact's embedded interpreter. It does **not** mean a bare machine.
OpenModelica and R are deliberately external optional toolchains (D3), so a
qualifying host may have either, both or neither installed; steps 8 and 9 check
that PyxCybSim reports the host's actual state, not that the host lacks them.
Nothing here installs, removes or hides a toolchain to shape the result.

Nothing is installed, downloaded or rebuilt. Step 4 opens a real window on the
Windows platform plugin rather than `offscreen`, so by default it waits for the
operator to close it; pass `--auto-close SECONDS` for an unattended run.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import sys
import traceback
from pathlib import Path

ROOT = Path(sys.executable).resolve().parent.parent
FMU = (ROOT / "app" / "models" / "models_mo" / "fmu" / "Ryu2022"
       / "CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu")

failures: list[str] = []
results: list[tuple[str, bool, str]] = []


def step(number: int, title: str, fn) -> None:
    print()
    print("=" * 74)
    print(f"{number}. {title}")
    print("=" * 74)
    try:
        detail = fn()
        print(f"[PASS] {detail}")
        results.append((title, True, str(detail)))
    except Exception as exc:
        detail = f"{type(exc).__name__}: {exc}"
        print(f"[FAIL] {detail}")
        traceback.print_exc(limit=4)
        failures.append(title)
        results.append((title, False, detail))


def s1_artifact_present() -> str:
    missing = [
        name for name in (
            "python/python.exe", "PyxCybSim-Workbench.cmd", "BUILD-PROVENANCE.json",
            "LICENSE", "THIRD_PARTY_NOTICES.md", "INSTALL-TOOLCHAINS.md",
            "REPLACING-QT.md", "app", "native",
        )
        if not (ROOT / name).exists()
    ]
    if missing:
        raise AssertionError(f"artifact incomplete, missing: {missing}")
    files = sum(1 for p in ROOT.rglob("*") if p.is_file())
    return f"extracted directory only, {files} files at {ROOT}"


def s2_no_conda_no_user_python() -> str:
    """The gate is "not installed", not "not on PATH".

    Clearing PATH is easy and would make this step pass on the development
    machine, which is exactly the substitution this gate exists to prevent. So
    the usual install locations are inspected directly as well.
    """
    problems = []
    for var in ("CONDA_PREFIX", "CONDA_DEFAULT_ENV", "CONDA_SHLVL"):
        if os.environ.get(var):
            problems.append(f"{var}={os.environ[var]!r}")
    for exe in ("conda", "conda.exe", "conda.bat"):
        found = shutil.which(exe)
        if found:
            problems.append(f"conda on PATH: {found}")
    # A user Python installation would leave "no Python required" untested
    # rather than disproved, so it fails the gate either way.
    for exe in ("python", "python.exe", "py", "py.exe"):
        found = shutil.which(exe)
        if found and not Path(found).resolve().is_relative_to(ROOT):
            problems.append(f"external Python on PATH: {found}")

    home = Path(os.environ.get("USERPROFILE", r"C:\Users\Default"))
    programdata = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
    localapp = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
    programfiles = Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))

    conda_locations = [
        home / name for name in
        ("anaconda3", "miniconda3", "miniforge3", "mambaforge", ".conda")
    ] + [
        programdata / name for name in ("Anaconda3", "Miniconda3", "miniforge3")
    ] + [
        localapp / "Continuum" / "anaconda3",
    ]
    for path in conda_locations:
        if path.exists():
            problems.append(f"Conda installed at {path}")

    python_locations = [localapp / "Programs" / "Python"]
    python_locations += list(programfiles.glob("Python3*"))
    python_locations += [Path(r"C:\Python3"), Path(r"C:\Python312"), Path(r"C:\Python313")]
    for path in python_locations:
        if path.exists():
            problems.append(f"Python installed at {path}")
    if (Path(os.environ.get("WINDIR", r"C:\Windows")) / "py.exe").exists():
        problems.append("Python launcher py.exe present in the Windows directory")

    if problems:
        raise AssertionError("; ".join(problems))
    return "no Conda and no user Python: absent from PATH, from CONDA_* and from the usual install locations"


def s3_launcher() -> str:
    import subprocess
    out = []
    for arg in ("--version", "--help"):
        proc = subprocess.run(
            [str(ROOT / "python" / "python.exe"), "-c",
             "from gui.pyxcybsim_workbench.app import main; raise SystemExit(main())", arg],
            capture_output=True, text=True, cwd=str(ROOT),
        )
        if proc.returncode != 0:
            raise AssertionError(f"{arg} exited {proc.returncode}: {proc.stderr.strip()[:300]}")
        out.append(f"{arg} -> exit 0 ({proc.stdout.strip().splitlines()[0][:60]})")
    return "; ".join(out)


def s4_s5_interactive_window(auto_close: float | None) -> str:
    # Deliberately NOT offscreen: the point of this step is the real platform.
    os.environ.pop("QT_QPA_PLATFORM", None)
    from PySide6.QtWidgets import QApplication

    from gui.pyxcybsim_workbench.app import create_workbench_window

    qapp = QApplication.instance() or QApplication([])
    window = create_workbench_window(project_root=ROOT)
    window.show()
    qapp.processEvents()
    if not window.isVisible():
        raise AssertionError("main window did not become visible")
    platform = qapp.platformName()
    if platform == "offscreen":
        raise AssertionError("Qt fell back to the offscreen platform; this step needs a real one")

    if auto_close is None:
        print("    The Workbench window should now be on screen.")
        print("    Close it to continue (this step ends when the window closes).")
        qapp.exec()
        closed = "closed by the operator"
    else:
        from PySide6.QtCore import QTimer
        QTimer.singleShot(int(auto_close * 1000), window.close)
        qapp.exec()
        closed = f"auto-closed after {auto_close:g}s"
    if window.isVisible():
        raise AssertionError("window still visible after close")
    return f"platform={platform!r}, window shown and {closed}"


def s6_pyfmi() -> str:
    import pyfmi
    from pyfmi import load_fmu
    model = load_fmu(str(FMU))
    opts = model.simulate_options()
    opts["ncp"] = 10
    res = model.simulate(start_time=0.0, final_time=1.0, options=opts)
    return (f"PyFMI {pyfmi.__version__}: {model.get_name()} simulated, "
            f"{len(res['time'])} points, t_end={res['time'][-1]:.3f}")


def s7_fmpy() -> str:
    import fmpy
    desc = fmpy.read_model_description(str(FMU))
    res = fmpy.simulate_fmu(str(FMU), start_time=0.0, stop_time=1.0, output_interval=0.1)
    return (f"FMPy {fmpy.__version__}: {desc.modelName} FMI {desc.fmiVersion}, "
            f"{len(res)} rows")


def s8_openmodelica_state() -> str:
    """The OpenModelica state must be reported correctly -- either state is fine.

    OpenModelica is a deliberately external, optional toolchain (D3). A clean
    host may have it installed or not; what D1 requires is that PyxCybSim
    reports the actual state rather than crashing or guessing. So this checks
    the report against the host, instead of requiring the host to lack the tool.
    """
    from core.runtime_detection import detect_modelica_toolchain

    omc = shutil.which("omc")
    status = detect_modelica_toolchain()

    if omc is None:
        if status.available:
            raise AssertionError("omc is not on PATH, but the toolchain was reported available")
        if not status.remediation:
            raise AssertionError("reported unavailable but offered no remediation")
        return (f"OpenModelica absent and correctly reported unavailable: "
                f"detail={status.detail!r}, remediation={status.remediation!r}")

    if not status.available:
        raise AssertionError(
            f"omc is installed at {omc}, but the toolchain was reported unavailable: "
            f"{status.detail!r}"
        )
    # "Available" must mean the installed omc was actually exercised, not merely
    # found: check_omc runs `omc --version` and reports its output as the detail.
    if not status.detail or status.detail.strip() in {"", "available"}:
        raise AssertionError("reported available without validating the installed omc")
    return f"OpenModelica present at {omc} and correctly validated: detail={status.detail!r}"


def s9_r_state() -> str:
    """rpy2 must not ship (D4a); the host's own R may be present or absent.

    R is an external optional toolchain like OpenModelica, so its presence is
    not a gate failure. What must hold is that the artifact ships no rpy2, and
    that whichever of the three canonical states applies is the one reported.
    """
    from core.runtime_detection import (
        R_STATE_FULL,
        R_STATE_NO_RUNTIME,
        R_STATE_RUNTIME_WITHOUT_BRIDGE,
        detect_r_state,
    )

    if importlib.util.find_spec("rpy2") is not None:
        raise AssertionError("rpy2 is present in the artifact; it must not ship (D4a)")

    state, status = detect_r_state()

    if state == R_STATE_FULL:
        # Only reachable if rpy2 were importable, which the check above excludes.
        raise AssertionError(
            "R reported as fully bridged, but the artifact ships no rpy2 -- "
            "an rpy2 outside the artifact is being picked up"
        )
    if state == R_STATE_NO_RUNTIME:
        if not status.remediation:
            raise AssertionError("no R runtime reported, but no remediation offered")
        return (f"no R runtime on this host, correctly reported: "
                f"detail={status.detail!r}, remediation={status.remediation!r}")
    if state == R_STATE_RUNTIME_WITHOUT_BRIDGE:
        return (f"R runtime present without the unshipped rpy2 bridge -- the expected "
                f"out-of-the-box state: remediation={status.remediation!r}")
    raise AssertionError(f"unrecognised R state: {state!r}")


#: Matches a path *segment* that names a Conda installation or the project's
#: development environment. Deliberately not a plain substring test: "conda"
#: occurs inside ordinary names such as `_secondary_axes.py`, which a naive
#: `"conda" in path` check reports as a Conda dependency.
_ENV_MARKER = re.compile(r"^(?:ana|mini)?conda\d*$|^condabin$|^miniforge\d*$"
                         r"|^mambaforge$|^om_env$")


def _is_environment_path(path: Path) -> bool:
    return any(_ENV_MARKER.match(part.lower()) for part in path.parts)


def s10_runtime_paths() -> str:
    suspect = []
    synthetic = []
    # Snapshot first: touching a lazily-imported module can add entries.
    for name, module in sorted(sys.modules.copy().items()):
        origin = getattr(getattr(module, "__spec__", None), "origin", None)
        if not origin or origin in {"built-in", "frozen"}:
            continue
        path = Path(origin)
        if _is_environment_path(path):
            suspect.append(f"{name} -> {path} (environment path)")
            continue
        # Containment first, existence only as the tiebreaker. A stdlib module
        # loaded out of python312.zip has an origin like
        # "...\python\python312.zip\argparse.pyc", which is inside the artifact
        # but is not a filesystem path, so an existence test alone would
        # misreport all of them.
        if path.is_relative_to(ROOT) or path.is_relative_to(Path(sys.prefix)):
            continue
        if not path.exists():
            # Outside the artifact AND naming no actual file: nothing was read
            # from that path, so it cannot be an external dependency. These are
            # modules an extension executes from memory under a bare relative
            # pseudo-filename, which Python resolves against the current
            # directory. shiboken6 does exactly this for `signature_bootstrap`.
            # Recorded rather than silently dropped.
            synthetic.append(f"{name} -> {origin} (no such file; executed from memory)")
            continue
        suspect.append(f"{name} -> {path} (outside the artifact)")
    if suspect:
        raise AssertionError(f"{len(suspect)} modules resolved outside the artifact: {suspect[:8]}")
    detail = f"all {len(sys.modules)} imported modules resolve inside {ROOT}"
    if synthetic:
        detail += f"; {len(synthetic)} in-memory module(s) loaded from no file: {synthetic}"
    return detail


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--auto-close", type=float, default=None,
                        help="close the Workbench window automatically after N seconds "
                             "instead of waiting for the operator")
    args = parser.parse_args()

    print("PyxCybSim D1 clean-Windows acceptance")
    print(f"artifact  : {ROOT}")
    print(f"python    : {sys.executable}")
    print(f"shipped FMU: {FMU.name} (exists={FMU.is_file()})")

    step(1, "Candidate directory extracted, nothing installed", s1_artifact_present)
    step(2, "No Conda and no user Python are prerequisites", s2_no_conda_no_user_python)
    step(3, "Portable launcher --version and --help", s3_launcher)
    step(4, "Workbench opens on the real Windows Qt platform, and closes",
         lambda: s4_s5_interactive_window(args.auto_close))
    step(6, "PyFMI smoke on the shipped FMU", s6_pyfmi)
    step(7, "FMPy smoke on the shipped FMU", s7_fmpy)
    step(8, "OpenModelica external-toolchain state detected correctly", s8_openmodelica_state)
    step(9, "R external-toolchain state detected correctly, rpy2 not shipped", s9_r_state)
    step(10, "No runtime path resolves outside the artifact", s10_runtime_paths)

    print()
    print("=" * 74)
    print("SUMMARY")
    print("=" * 74)
    for title, ok, detail in results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {title}")
        print(f"         {detail}")
    print()
    if failures:
        print(f"RESULT: FAIL ({len(failures)}): {failures}")
        print("D1 NOT ACCEPTED")
        return 1
    print("RESULT: PASS")
    print("D1 ACCEPTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

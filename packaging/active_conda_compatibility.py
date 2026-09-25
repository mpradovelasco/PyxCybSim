"""D1 compatibility check: an active Conda environment must not contaminate it.

D1 says Conda is not *required*, not that Conda must not exist. Plenty of users
have Conda installed and a base or project environment active in their shell, so
the portable artifact has to stay hermetic when launched from one -- its own
interpreter, its own packages, its own native libraries.

This is a compatibility result, not the clean-Windows acceptance gate. Run it
with the project environment deliberately active, launching the *portable*
interpreter rather than the development one:

    conda run --no-capture-output -n om_env \\
        <artifact>\\python\\python.exe packaging\\active_conda_compatibility.py

The distinction it enforces: discovering an external toolchain that the parent
environment made visible is allowed and expected under D3, whereas a product
runtime component -- Python packages, Qt, the FMI libraries, NumPy/SciPy --
resolving out of Conda is contamination and fails.
"""

from __future__ import annotations

import argparse
import ctypes
import email
import importlib.util
import os
import re
import sys
import traceback
from ctypes import wintypes
from pathlib import Path

ROOT = Path(sys.executable).resolve().parent.parent
FMU = (ROOT / "app" / "models" / "models_mo" / "fmu" / "Ryu2022"
       / "CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu")

#: A path *segment* naming a Conda installation or the development environment.
#: Anchored on purpose: "conda" also occurs inside ordinary names such as
#: `_secondary_axes.py`, which a plain substring test misreports.
_ENV_MARKER = re.compile(r"^(?:ana|mini)?conda\d*$|^condabin$|^miniforge\d*$"
                         r"|^mambaforge$|^om_env$")

failures: list[str] = []
results: list[tuple[str, bool, str]] = []


def _is_environment_path(path: Path) -> bool:
    return any(_ENV_MARKER.match(part.lower()) for part in path.parts)


def check(number: int, title: str, fn) -> None:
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


def c0_parent_environment_is_really_active() -> str:
    """The test is meaningless unless Conda really is active in the parent."""
    prefix = os.environ.get("CONDA_PREFIX")
    if not prefix:
        raise AssertionError(
            "CONDA_PREFIX is unset: no Conda environment is active, so this run "
            "would prove nothing. Launch it through `conda run -n om_env ...`."
        )
    on_path = [p for p in os.environ.get("PATH", "").split(os.pathsep)
               if p and _is_environment_path(Path(p))]
    if not on_path:
        raise AssertionError(f"CONDA_PREFIX={prefix!r} but no Conda directory is on PATH")
    return (f"active: CONDA_PREFIX={prefix!r}, "
            f"CONDA_DEFAULT_ENV={os.environ.get('CONDA_DEFAULT_ENV')!r}, "
            f"{len(on_path)} Conda directories on PATH (first: {on_path[0]})")


def c1_sys_executable_is_portable() -> str:
    exe = Path(sys.executable).resolve()
    if _is_environment_path(exe):
        raise AssertionError(f"running the Conda interpreter, not the portable one: {exe}")
    expected = (ROOT / "python" / "python.exe").resolve()
    if exe != expected:
        raise AssertionError(f"sys.executable is {exe}, expected {expected}")
    return str(exe)


def c2_interpreter_paths_are_portable() -> str:
    prefix = Path(sys.prefix).resolve()
    base = Path(sys.base_prefix).resolve()
    for label, path in (("sys.prefix", prefix), ("sys.base_prefix", base)):
        if _is_environment_path(path) or not path.is_relative_to(ROOT):
            raise AssertionError(f"{label} escapes the artifact: {path}")
    stray = [p for p in sys.path if p and (_is_environment_path(Path(p))
                                           or not Path(p).resolve().is_relative_to(ROOT))]
    if stray:
        raise AssertionError(f"sys.path entries outside the artifact: {stray}")
    return f"sys.prefix={prefix}, sys.base_prefix={base}, all {len(sys.path)} sys.path entries inside"


def _origin(module_name: str) -> Path:
    spec = importlib.util.find_spec(module_name)
    if spec is None or not spec.origin:
        raise AssertionError(f"{module_name} has no import origin")
    return Path(spec.origin).resolve()


def _require_portable(module_name: str) -> Path:
    path = _origin(module_name)
    if _is_environment_path(path):
        raise AssertionError(f"{module_name} resolves into a Conda environment: {path}")
    if not path.is_relative_to(ROOT):
        raise AssertionError(f"{module_name} resolves outside the artifact: {path}")
    return path


def c3_project_modules_are_portable() -> str:
    out = [f"{name} -> {_require_portable(name)}"
           for name in ("core", "core.runtime_detection", "gui.pyxcybsim_workbench",
                        "gui.pyxcybsim_workbench.app")]
    return "; ".join(out)


def _shipped_distribution(app_dir: Path, name: str) -> tuple[str, str]:
    """The version of the one `name` distribution the artifact ships, from its metadata.

    The expectation comes from the artifact, not from a constant here: the builder
    vendors whatever conda-forge build the build environment holds, so a hard-coded
    number goes stale on the first rebuild against a newer one. Exactly one metadata
    directory is required, since two would leave the version ambiguous, and it must be
    conda's, because PyFMI's binaries are built against the conda-forge NumPy/SciPy ABI.
    """
    found = sorted(app_dir.glob(f"{name}-*.dist-info"))
    if len(found) != 1:
        raise AssertionError(f"expected exactly one {name}-*.dist-info in {app_dir}, "
                             f"found {len(found)}: {[p.name for p in found]}")
    dist = found[0]
    installer_file = dist / "INSTALLER"
    installer = (installer_file.read_text(encoding="utf-8").strip()
                 if installer_file.is_file() else None)
    if installer != "conda":
        raise AssertionError(f"{dist.name} was installed by {installer!r}, not conda: "
                             f"PyFMI needs the conda-forge {name} build")
    metadata_file = dist / "METADATA"
    if not metadata_file.is_file():
        raise AssertionError(f"{dist.name} has no METADATA")
    metadata = email.message_from_string(metadata_file.read_text(encoding="utf-8"))
    version = metadata.get("Version")
    if (metadata.get("Name") or "").lower() != name or not version:
        raise AssertionError(f"{dist.name} METADATA names {metadata.get('Name')!r} "
                             f"version {version!r}, not {name}")
    if dist.name != f"{name}-{version}.dist-info":
        raise AssertionError(f"{dist.name} disagrees with its METADATA version {version}")
    return version, dist.name


def _require_shipped_distribution(module, app_dir: Path) -> str:
    """The imported `module` must be the artifact's own tree, at the version it ships."""
    name = module.__name__
    if not getattr(module, "__file__", None):
        raise AssertionError(f"{name} has no __file__")
    path = Path(module.__file__).resolve()
    if _is_environment_path(path):
        raise AssertionError(f"{name} resolves into a Conda environment: {path}")
    expected = (app_dir / name / "__init__.py").resolve()
    if path != expected:
        raise AssertionError(f"{name} was imported from {path}, not the artifact's {expected}")
    version, dist = _shipped_distribution(app_dir, name)
    if module.__version__ != version:
        raise AssertionError(f"{name} reports {module.__version__}, "
                             f"but the artifact's {dist} says {version}")
    return f"{name} {version} (conda, {dist}) from {path}"


def c4_numpy_scipy_are_portable(app_dir: Path = ROOT / "app") -> str:
    import numpy
    import scipy
    return "; ".join(_require_shipped_distribution(module, app_dir) for module in (numpy, scipy))


def c5_bridges_are_portable() -> str:
    import fmpy
    import pyfmi
    for name in ("pyfmi", "assimulo", "fmpy", "OMPython"):
        _require_portable(name)
    if pyfmi.__version__ != "2.22.0":
        raise AssertionError(f"PyFMI is {pyfmi.__version__}, expected 2.22.0")
    if fmpy.__version__ != "0.3.20":
        raise AssertionError(f"FMPy is {fmpy.__version__}, expected 0.3.20")
    import assimulo
    return (f"PyFMI {pyfmi.__version__}, Assimulo {assimulo.__version__}, "
            f"FMPy {fmpy.__version__}, OMPython -- all from the artifact")


def _pyfmi_simulate() -> str:
    from pyfmi import load_fmu
    model = load_fmu(str(FMU))
    opts = model.simulate_options()
    opts["ncp"] = 10
    res = model.simulate(start_time=0.0, final_time=1.0, options=opts)
    return f"{len(res['time'])} points, t_end={res['time'][-1]:.3f}"


def _fmpy_simulate() -> str:
    import fmpy
    res = fmpy.simulate_fmu(str(FMU), start_time=0.0, stop_time=1.0, output_interval=0.1)
    return f"{len(res)} rows"


def c6_pyfmi_simulates() -> str:
    return f"PyFMI simulated the shipped FMU: {_pyfmi_simulate()}"


def c7_fmpy_simulates() -> str:
    import fmpy
    desc = fmpy.read_model_description(str(FMU))
    return f"FMPy read {desc.modelName} (FMI {desc.fmiVersion}) and simulated: {_fmpy_simulate()}"


def c8_coexistence_matrix() -> str:
    """Both backends, both orders, in this one Conda-parented process."""
    order = []
    order.append(f"pyfmi->{_pyfmi_simulate()}")
    order.append(f"fmpy->{_fmpy_simulate()}")
    order.append(f"pyfmi again->{_pyfmi_simulate()}")
    order.append(f"fmpy again->{_fmpy_simulate()}")
    return "; ".join(order)


def c9_workbench_real_qt(auto_close: float | None) -> str:
    os.environ.pop("QT_QPA_PLATFORM", None)
    import PySide6
    qt_path = Path(PySide6.__file__).resolve()
    if _is_environment_path(qt_path) or not qt_path.is_relative_to(ROOT):
        raise AssertionError(f"PySide6 resolves outside the artifact: {qt_path}")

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
        raise AssertionError("Qt fell back to offscreen; this check needs the real platform")
    if auto_close is None:
        print("    The Workbench window should now be on screen. Close it to continue.")
        qapp.exec()
        closed = "closed by the operator"
    else:
        from PySide6.QtCore import QTimer
        QTimer.singleShot(int(auto_close * 1000), window.close)
        qapp.exec()
        closed = f"auto-closed after {auto_close:g}s"
    if window.isVisible():
        raise AssertionError("window still visible after close")
    return f"PySide6 {PySide6.__version__} from the artifact, platform={platform!r}, {closed}"


def _loaded_native_modules() -> list[str]:
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.EnumProcessModules.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.HMODULE),
                                         wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    psapi.EnumProcessModules.restype = wintypes.BOOL
    psapi.GetModuleFileNameExW.argtypes = [wintypes.HANDLE, wintypes.HMODULE,
                                           wintypes.LPWSTR, wintypes.DWORD]
    psapi.GetModuleFileNameExW.restype = wintypes.DWORD

    handle = kernel32.GetCurrentProcess()
    arr = (wintypes.HMODULE * 8192)()
    needed = wintypes.DWORD()
    if not psapi.EnumProcessModules(handle, arr, ctypes.sizeof(arr), ctypes.byref(needed)):
        raise OSError(f"EnumProcessModules failed: {ctypes.get_last_error()}")
    count = needed.value // ctypes.sizeof(wintypes.HMODULE)
    buf = ctypes.create_unicode_buffer(32768)
    loaded = []
    for i in range(count):
        if psapi.GetModuleFileNameExW(handle, arr[i], buf, len(buf)):
            loaded.append(buf.value)
    return loaded


#: Third-party software that injects a DLL into every GUI process -- antivirus,
#: AMSI providers, screen readers, translator overlays. These are properties of
#: the operator's desktop, not dependencies of the product, and they appear
#: precisely because check 9 opens a real window. Anything not listed here still
#: fails, so a genuine external dependency cannot hide among them; an operator
#: adds their own with --allow-external and the reason is recorded in the run.
_KNOWN_INJECTORS = ("windows defender", "mpoav.dll", "\\amsi")


def c10_native_provenance(allow_external: tuple[str, ...] = ()) -> str:
    loaded = _loaded_native_modules()
    winroot = os.environ.get("SystemRoot", r"C:\Windows").lower()
    temp = (os.environ.get("TEMP") or "").lower()
    allowed = tuple(a.lower() for a in allow_external)

    buckets: dict[str, list[str]] = {
        "artifact": [], "windows": [], "fmu_payload": [], "injected": [], "unexpected": [],
    }
    for path in loaded:
        low = path.lower()
        p = Path(path)
        if p.is_relative_to(ROOT):
            buckets["artifact"].append(path)
        elif low.startswith(winroot):
            buckets["windows"].append(path)
        elif temp and low.startswith(temp):
            buckets["fmu_payload"].append(path)
        elif any(marker in low for marker in _KNOWN_INJECTORS) or any(a in low for a in allowed):
            buckets["injected"].append(path)
        else:
            buckets["unexpected"].append(path)

    for name in ("artifact", "windows", "fmu_payload", "injected", "unexpected"):
        print(f"    {name:12}: {len(buckets[name])}")
    for path in buckets["injected"]:
        print(f"      injected (desktop software, not a product dependency): {path}")
    for path in buckets["unexpected"]:
        print(f"      UNEXPECTED: {path}")

    from_conda = [p for p in loaded if _is_environment_path(Path(p))]
    if from_conda:
        raise AssertionError(f"{len(from_conda)} native modules loaded from Conda: {from_conda[:8]}")
    if buckets["unexpected"]:
        raise AssertionError(
            f"{len(buckets['unexpected'])} native modules from unexpected locations: "
            f"{buckets['unexpected'][:8]}"
        )
    return (f"{len(loaded)} modules: {len(buckets['artifact'])} artifact, "
            f"{len(buckets['windows'])} Windows, {len(buckets['fmu_payload'])} FMU payload, "
            f"{len(buckets['injected'])} injected, 0 unexpected, 0 from Conda")


def c11_external_toolchain_discovery_is_allowed() -> str:
    """Seeing the parent environment's toolchains is D3 working, not leakage.

    The separation this records: `omc` and `R` are external executables the
    parent shell may expose, which PyxCybSim is meant to discover. Contamination
    would be a *Python or native runtime component* coming from Conda, and
    checks 3 to 5 and 10 are what rule that out.
    """
    import shutil

    from core.runtime_detection import detect_modelica_toolchain, detect_r_state

    modelica = detect_modelica_toolchain()
    state, r_status = detect_r_state()
    omc = shutil.which("omc")
    rscript = shutil.which("Rscript")

    if omc and not modelica.available:
        raise AssertionError(f"omc visible at {omc} but reported unavailable: {modelica.detail!r}")
    if not omc and modelica.available:
        raise AssertionError("omc not visible, yet the toolchain was reported available")
    if importlib.util.find_spec("rpy2") is not None:
        raise AssertionError("rpy2 importable from the portable artifact; it must not ship (D4a)")

    return (f"OpenModelica {'present at ' + omc if omc else 'absent'} -> available="
            f"{modelica.available}; R {'present at ' + rscript if rscript else 'absent'} -> "
            f"state={state}, available={r_status.available}; discovered as external "
            f"executables, no Python runtime component taken from Conda")


def c12_launcher() -> str:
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
        out.append(f"{arg} -> exit 0")
    return "; ".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--auto-close", type=float, default=None,
                        help="close the Workbench window after N seconds instead of waiting")
    parser.add_argument("--allow-external", action="append", default=[], metavar="SUBSTRING",
                        help="acknowledge a third-party DLL this desktop injects into every GUI "
                             "process (antivirus, AMSI provider, translator overlay). Repeatable. "
                             "Each value is recorded in the run output.")
    args = parser.parse_args()

    print("PyxCybSim D1 active-Conda coexistence compatibility check")
    print(f"artifact : {ROOT}")
    print(f"python   : {sys.executable}")
    if args.allow_external:
        print(f"acknowledged desktop injectors: {args.allow_external}")

    check(0, "A Conda environment really is active in the parent shell",
          c0_parent_environment_is_really_active)
    check(1, "sys.executable is the portable interpreter", c1_sys_executable_is_portable)
    check(2, "Interpreter paths belong to the portable runtime", c2_interpreter_paths_are_portable)
    check(3, "PyxCybSim modules resolve from the artifact", c3_project_modules_are_portable)
    check(4, "NumPy and SciPy are the portable versions", c4_numpy_scipy_are_portable)
    check(5, "PyFMI, Assimulo, FMPy and OMPython resolve from the artifact", c5_bridges_are_portable)
    check(6, "PyFMI loads and simulates the shipped FMU", c6_pyfmi_simulates)
    check(7, "FMPy loads and simulates the shipped FMU", c7_fmpy_simulates)
    check(8, "PyFMI/FMPy coexistence matrix under the active environment", c8_coexistence_matrix)
    check(9, "Workbench opens on the real Windows Qt platform and closes",
          lambda: c9_workbench_real_qt(args.auto_close))
    check(10, "Native module provenance after representative execution",
          lambda: c10_native_provenance(tuple(args.allow_external)))
    check(11, "External toolchain discovery allowed; runtime components not from Conda",
          c11_external_toolchain_discovery_is_allowed)
    check(12, "Launcher --version and --help still exit 0", c12_launcher)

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
        print("D1 active-Conda coexistence FAIL")
        return 1
    print("RESULT: PASS")
    print("D1 active-Conda coexistence PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

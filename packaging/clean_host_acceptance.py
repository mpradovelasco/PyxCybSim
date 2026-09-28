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

Step 11 (follow-up #3) generates a model module, runners, a real-runtime driver
and notebooks through the Workbench services into a user project outside the
artifact -- a fresh temporary folder, or a new subfolder of `--user-project DIR`
that leaves the folder's existing files untouched -- with the
`scripts`/`tools` trees blocked, and proves nothing lands in the artifact. It
checks generation only.

Step 12 (follow-up #4) binds a project-generated model, in another new project
folder: Workbench validation, lowering and execution, a generated runner and a
generated notebook (each in a fresh interpreter) must resolve the same project
file, and a project copy of a shipped model must be refused as ambiguous.
Running a real external driver is not part of this check.

Step 13 checks the runtime thread policy (`core/config/runtime_threads.py`,
applied by the artifact's generated `sitecustomize.py`). A fresh interpreter
with no thread control set must bound the live OpenBLAS and OpenMP pools to
one thread, keep its committed memory small, and pass the same bound to a
spawned worker and to joblib workers. A user's thread setting must take effect
in those pools, in every worker: every control set, only `OMP_NUM_THREADS`,
only `GOTO_NUM_THREADS`, or the Simulation Manager guidance. Before this
policy, each interpreter committed about 123 MiB per logical CPU at
`import numpy`, and two of them exhausted a 4 GB guest (D2-P0, 2026-09-24).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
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


#: IO_REPARSE_TAG_APPEXECLINK: a Windows app-execution alias.
_APPEXECLINK = 0x8000001B
#: The stock "python.exe opens the Microsoft Store" stub belongs to App Installer and
#: targets its Python redirector. The alias of a Python genuinely installed from the
#: Store (or by the Python Install Manager) names a different package, so it is not
#: excused.
_STORE_STUB_PACKAGE = "microsoft.desktopappinstaller_8wekyb3d8bbwe"
_STORE_STUB_TARGET = "appinstallerpythonredirector.exe"
_STORE_STUB_NAMES = {"python.exe", "python3.exe"}


def app_exec_link(path: str | Path) -> tuple[str, str] | None:
    """(package family, target exe) of a Windows app-execution alias, or None.

    Reads the alias's own reparse data (``FSCTL_GET_REPARSE_POINT``) with the
    standard library only, since the harness runs under the artifact's
    interpreter on a clean host.
    """
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                     wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
                                     wintypes.HANDLE]
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID,
                                         wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                                         ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
    kernel32.DeviceIoControl.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    # No access rights needed; open the reparse point itself, not its target.
    handle = kernel32.CreateFileW(str(path), 0, 7, None, 3, 0x00200000 | 0x02000000, None)
    if handle in (None, wintypes.HANDLE(-1).value):
        return None
    try:
        buffer = ctypes.create_string_buffer(16 * 1024)
        returned = wintypes.DWORD()
        if not kernel32.DeviceIoControl(handle, 0x000900A8, None, 0, buffer, len(buffer),
                                        ctypes.byref(returned), None):
            return None
        data = buffer.raw[:returned.value]
    finally:
        kernel32.CloseHandle(handle)
    if len(data) < 12 or int.from_bytes(data[0:4], "little") != _APPEXECLINK:
        return None
    # Tag, length, reserved, version; then NUL-separated UTF-16 strings:
    # package family, app user model id, target path, ...
    strings = data[12:].decode("utf-16-le", errors="replace").split("\x00")
    if len(strings) < 3:
        return None
    return strings[0], strings[2]


def is_store_alias(path: str | Path) -> bool:
    """Whether ``path`` is the stock Windows Store *python stub*, which is no Python.

    A full Windows 11 installation has ``%LOCALAPPDATA%\\Microsoft\\WindowsApps`` on
    the user PATH, with a ``python.exe`` that only opens the Microsoft Store. The
    Phase 4 D2-P1 run met it in the guest's own clean baseline, before any
    installer ran. Excused only when every property holds: the name is
    ``python``/``python3``, the folder is ``Microsoft\\WindowsApps``, the file is an
    app-execution alias (not a symlink, hard link or copy), and the alias belongs
    to App Installer and targets its Python redirector. A really installed Store
    Python has an alias of another package, and is still reported.
    """
    candidate = Path(path)
    parts = [part.lower() for part in candidate.parts]
    if candidate.name.lower() not in _STORE_STUB_NAMES:
        return False
    if len(parts) < 3 or parts[-3:-1] != ["microsoft", "windowsapps"]:
        return False
    try:
        info = os.lstat(candidate)
    except OSError:
        return False
    if getattr(info, "st_reparse_tag", 0) != _APPEXECLINK:
        return False
    link = app_exec_link(candidate)
    if link is None:
        return False
    package, target = link
    return package.lower() == _STORE_STUB_PACKAGE and Path(target).name.lower() == _STORE_STUB_TARGET


def on_path(names: tuple[str, ...]) -> list[str]:
    """Every match for ``names`` in every PATH entry, not only the first one."""
    found: list[str] = []
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry.strip():
            continue
        for name in names:
            hit = shutil.which(name, path=entry)
            if hit and hit not in found:
                found.append(hit)
    return found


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
    for found in on_path(("conda", "conda.exe", "conda.bat")):
        problems.append(f"conda on PATH: {found}")
    # A user Python installation would leave "no Python required" untested
    # rather than disproved, so it fails the gate either way. Every PATH entry is
    # inspected, so an excused entry can never hide a later one. The one
    # exception is the stock Windows 11 Store python stub, which is no Python.
    excused = []
    for found in on_path(("python", "python3", "py")):
        if Path(found).resolve().is_relative_to(ROOT):
            continue
        if is_store_alias(found):
            excused.append(found)
            continue
        link = app_exec_link(found)
        detail = f" (app-execution alias of {link[0]} -> {link[1]})" if link else ""
        problems.append(f"external Python on PATH: {found}{detail}")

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

    python_locations = [localapp / "Programs" / "Python", localapp / "Python"]
    python_locations += list((localapp / "Packages").glob("PythonSoftwareFoundation.*"))
    python_locations += list(programfiles.glob("Python3*"))
    python_locations += [Path(r"C:\Python3"), Path(r"C:\Python312"), Path(r"C:\Python313")]
    for path in python_locations:
        if path.exists():
            problems.append(f"Python installed at {path}")
    if (Path(os.environ.get("WINDIR", r"C:\Windows")) / "py.exe").exists():
        problems.append("Python launcher py.exe present in the Windows directory")

    if problems:
        raise AssertionError("; ".join(problems))
    stub = f"; excused the stock Store python stub {excused}" if excused else ""
    return ("no Conda and no user Python: absent from every PATH entry, from CONDA_* and "
            f"from the usual install locations{stub}")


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


#: Developer-only trees a distributed artifact does not ship (follow-up #3).
DEVELOPER_TREES = ("scripts", "tools")

GENERATION_INTERNAL_SPEC = """\
EXPERIMENT: AcceptanceRunner
VERSION: 1.0

MODEL:
module: models.models_py.two_comp_depot
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
concentration: mg/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)

STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true
"""

GENERATION_EXTERNAL_SPEC = """\
EXPERIMENT: AcceptanceExternal
VERSION: 1.1

EXTERNAL_MODEL:
  backend = fmu
  model_id = ryu2022
  fmu_path = models/ryu2022.fmu

EXTERNAL_RUNTIME:
  start_time = 0
  stop_time = 24
  number_of_intervals = 24
  time_unit = h

EXTERNAL_VARIABLES:
variable central:
  source = central.c
  alias = central_concentration
  role = observable
  required = true
"""


class _DeveloperTreeBlocker:
    """Reject any import of a tree the artifact does not ship."""

    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in DEVELOPER_TREES:
            raise ImportError(f"developer-only tree imported by the product: {name}")
        return None


def _install_snapshot(install_root: Path) -> dict[str, tuple[int, int]]:
    """Map every installed file to (size, mtime_ns), so writes of any kind show.

    Bytecode caches are written by any import from a writable install and say
    nothing about generation, so they are left out. Size and modification time
    rather than a content hash: the artifact holds ~15k files, and any write,
    even one restoring the same size, updates the modification time.
    """
    snapshot = {}
    for path in install_root.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            stat = path.stat()
            snapshot[path.relative_to(install_root).as_posix()] = (stat.st_size, stat.st_mtime_ns)
    return snapshot


def _snapshot_changes(
    before: dict[str, tuple[int, int]],
    after: dict[str, tuple[int, int]],
) -> list[str]:
    """Return every added, removed, or modified path between two snapshots."""
    changes = [f"added {p}" for p in sorted(after.keys() - before.keys())]
    changes += [f"removed {p}" for p in sorted(before.keys() - after.keys())]
    changes += [f"modified {p}" for p in sorted(before.keys() & after.keys())
                if before[p] != after[p]]
    return changes


def _write_text(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def run_generation_checks(
    *,
    package_root: Path,
    install_root: Path,
    project: Path,
    expect_installation_guard: bool = True,
    explicit_install_write: bool = False,
) -> str:
    """Prove Workbench generation works from a distributed install alone.

    ``package_root`` is the directory holding the installed ``core``/``gui``/
    ``models`` packages (the artifact's ``app/``); ``install_root`` is the tree
    that must receive no generated file by default; ``project`` is a user
    project outside it. ``expect_installation_guard`` requires the real
    installation guard to refuse a default output next to a shipped
    ``.modelspec``; ``explicit_install_write`` additionally proves an explicit
    output inside the installation is still honoured -- only for disposable
    installs, never an artifact under acceptance.

    Generation is what is verified here, not binding or execution; binding
    project models is step 12, :func:`run_project_binding_checks`.
    """

    import shutil as _shutil
    from importlib.resources import files

    if not any(isinstance(f, _DeveloperTreeBlocker) for f in sys.meta_path):
        sys.meta_path.insert(0, _DeveloperTreeBlocker())
    package_root = package_root.resolve()
    install_root = install_root.resolve()
    project = project.resolve()
    if project.is_relative_to(install_root):
        raise AssertionError(f"the user project {project} must be outside {install_root}")
    # The check writes its own fixture sources; it must never overwrite a user's.
    if project.exists() and any(project.iterdir()):
        raise AssertionError(f"the generation-check project {project} must be new or empty")

    import models.models_py
    from core.config.paths import installation_root
    from core.models_py.specs import generation as model_generation_api
    from core.scenarios.experiment_specs.scaffolds import notebook as notebook_api
    from core.scenarios.experiment_specs.scaffolds import runner as runner_api
    from gui.pyxcybsim_workbench.services import experiment_generation_service as exp_service
    from gui.pyxcybsim_workbench.services import model_generation_service as model_service
    from gui.pyxcybsim_workbench.services import notebook_generation_service as nb_service
    from gui.pyxcybsim_workbench.viewmodels.experiment_generation import (
        ExperimentGenerationRequest,
        ExperimentNotebookGenerationRequest,
        ExperimentNotebookMode,
        ExperimentRunnerKind,
    )
    from gui.pyxcybsim_workbench.viewmodels.model_generation import ModelGenerationRequest

    for module in (models.models_py, model_generation_api, runner_api, notebook_api,
                   model_service, exp_service, nb_service):
        origin = Path(module.__file__).resolve()
        if not origin.is_relative_to(package_root):
            raise AssertionError(f"{module.__name__} loaded from {origin}, not {package_root}")

    sys_path_before = list(sys.path)
    models_path_before = list(models.models_py.__path__)
    snapshot_before = _install_snapshot(install_root)
    shipped = Path(str(files("models.models_py")))

    def written(label: str, result) -> Path:
        path = None if result.plan is None else result.plan.generated_path
        if result.status.value != "written" or path is None:
            raise AssertionError(f"{label}: {result.status.value} -- {result.message}")
        path = Path(path).resolve()
        if not path.is_relative_to(project):
            raise AssertionError(f"{label} written outside the user project: {path}")
        return path

    # Models: default beside the .modelspec, content equal to the shipped module.
    model_dir = project / "models" / "models_py"
    model_dir.mkdir(parents=True, exist_ok=True)
    produced = []
    for stem in ("two_comp_depot", "simple_tmdd_hybrid"):
        spec = model_dir / f"{stem}.modelspec"
        _shutil.copyfile(shipped / f"{stem}.modelspec", spec)
        module = written(stem, model_service.generate_model_from_spec(
            ModelGenerationRequest(path=spec, project_root=project)))
        if module != spec.with_suffix(".py").resolve():
            raise AssertionError(f"{stem}: expected {spec.with_suffix('.py')}, got {module}")
        expected = (shipped / f"{stem}.py").read_bytes().replace(b"\r\n", b"\n")
        if module.read_bytes().replace(b"\r\n", b"\n") != expected:
            raise AssertionError(f"{stem}: generated module differs from the shipped one")
        produced.append(module)
    explicit_dir = project / "explicit_models"
    explicit = written("explicit model", model_service.generate_model_from_spec(
        ModelGenerationRequest(path=model_dir / "two_comp_depot.modelspec",
                               output_dir=explicit_dir, project_root=project)))
    # Same module, different destination: only the header's destination line differs.
    if explicit != (explicit_dir / "two_comp_depot.py").resolve():
        raise AssertionError(f"explicit output_dir not honoured: {explicit}")
    if "Destination module: explicit_models/two_comp_depot.py" not in explicit.read_text(
        encoding="utf-8"
    ):
        raise AssertionError("explicit-output model header does not name its destination")

    # Runners, external scaffold, real driver: generation reads, never runs.
    experiments = project / "experiments"
    internal = _write_text(experiments / "case.experimentspec", GENERATION_INTERNAL_SPEC)
    external = _write_text(experiments / "external.experimentspec", GENERATION_EXTERNAL_SPEC)
    runner = written("runner", exp_service.generate_experiment_runner(
        ExperimentGenerationRequest(path=internal)))
    scaffold = written("external scaffold", exp_service.generate_experiment_runner(
        ExperimentGenerationRequest(path=external)))
    driver = written("real driver", exp_service.generate_experiment_runner(
        ExperimentGenerationRequest(path=external,
                                    runner_kind=ExperimentRunnerKind.EXTERNAL_REAL_DRIVER)))
    checks = {
        runner: ('Path("case.experimentspec")', "run_experiment_spec_file"),
        scaffold: ('Path("external.experimentspec")', "run_external_experiment_spec_file"),
        driver: ("import external as scaffold", "run_report_from_scaffold"),
    }
    for path, needles in checks.items():
        text = path.read_text(encoding="utf-8")
        for needle in needles:
            if needle not in text:
                raise AssertionError(f"{path.name} lacks {needle!r}")
    if driver != (experiments / "external_real_demo.py").resolve():
        raise AssertionError(f"real driver not beside its scaffold: {driver}")

    # Notebooks: beside the runner by default, relative runner reference.
    notebook = written("internal notebook", nb_service.generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(runner_path=runner)))
    external_notebook = written("external-real notebook", nb_service.generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(runner_path=driver,
                                            mode=ExperimentNotebookMode.EXTERNAL_REAL)))
    if notebook != runner.with_suffix(".ipynb"):
        raise AssertionError(f"notebook not beside its runner: {notebook}")
    if 'RUNNER_PATH = Path(\\"case.py\\")' not in notebook.read_text(encoding="utf-8"):
        raise AssertionError("internal notebook lacks the relative runner reference")
    if 'Path(\\"external_real_demo.py\\")' not in external_notebook.read_text(encoding="utf-8"):
        raise AssertionError("external-real notebook lacks the relative driver reference")

    # Nothing generated was imported or executed.
    imported = [name for name, mod in sys.modules.copy().items()
                if getattr(mod, "__file__", None)
                and Path(mod.__file__).resolve().is_relative_to(project)]
    if imported or list(project.rglob("__pycache__")):
        raise AssertionError(f"generation imported project code: {imported}")

    # The installation guard is real here, not simulated.
    guard = "not applicable (source checkout)"
    if expect_installation_guard:
        if installation_root() is None:
            raise AssertionError("installation_root() is None: this is not a distributed install")
        refused = model_service.plan_model_generation(
            ModelGenerationRequest(path=shipped / "two_comp_depot.modelspec"))
        if refused.status.value != "blocked" or refused.failure_kind.value != "protected_output":
            raise AssertionError(f"default output in the installation was not refused: "
                                 f"{refused.status.value} -- {refused.message}")
        guard = "default output beside a shipped .modelspec refused (blocked/protected_output)"

    changes = _snapshot_changes(snapshot_before, _install_snapshot(install_root))
    if changes:
        raise AssertionError(f"generation changed the installation: {changes[:10]}")

    override = "not attempted"
    if explicit_install_write:
        target_dir = shipped / "acceptance_explicit_override"
        forced = model_service.generate_model_from_spec(
            ModelGenerationRequest(path=shipped / "two_comp_depot.modelspec",
                                   output_dir=target_dir))
        if forced.status.value != "written":
            raise AssertionError(f"explicit output in the installation refused: {forced.message}")
        override = f"explicit output honoured at {target_dir}"

    loaded = sorted(name for name in sys.modules if name.split(".")[0] in DEVELOPER_TREES)
    if loaded:
        raise AssertionError(f"developer-only modules loaded: {loaded}")
    if sys.path != sys_path_before or list(models.models_py.__path__) != models_path_before:
        raise AssertionError("generation mutated sys.path or models.models_py.__path__")

    artifacts = produced + [explicit, runner, scaffold, driver, notebook, external_notebook]
    return (f"{len(artifacts)} artifacts generated into {project} "
            f"(2 models, explicit-output model, runner, external scaffold, real driver, "
            f"internal and external-real notebooks); nothing added to {install_root}; "
            f"guard: {guard}; override: {override}; no scripts/tools import; "
            f"sys.path and models.models_py.__path__ unchanged")


def fresh_generation_project(user_project: Path | None, *, install_root: Path) -> Path:
    """Return a new, empty folder for step 11: never an existing user folder itself.

    With ``--user-project`` the check runs in a uniquely named subfolder created
    inside it, so no file the user already has can be overwritten. A folder
    inside the installation is refused before anything is created, following
    symlinks, so a rejected run cannot modify the artifact.
    """
    import tempfile
    if user_project is None:
        return Path(tempfile.mkdtemp(prefix="pyxcybsim_generation_check_"))
    if user_project.resolve().is_relative_to(install_root.resolve()):
        raise AssertionError(
            f"--user-project {user_project} is inside the installation {install_root}"
        )
    user_project.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="pyxcybsim_generation_check_", dir=user_project))


def s11_distributed_generation(user_project: Path | None) -> str:
    project = fresh_generation_project(user_project, install_root=ROOT)
    return run_generation_checks(package_root=ROOT / "app", install_root=ROOT, project=project)


#: Runs a generated runner, or a generated notebook's cells as a kernel would,
#: in a fresh interpreter, and prints the model resolution the run recorded.
BINDING_PROBE = """\
import json, sys
from pathlib import Path
package_root, mode, target = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
sys.path.insert(0, str(package_root))
import core
if not Path(core.__file__).resolve().is_relative_to(package_root.resolve()):
    raise SystemExit(f"core loaded from {core.__file__}, not {package_root}")
if mode == "runner":
    import importlib.util
    spec = importlib.util.spec_from_file_location("acceptance_runner", target)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    result = runner.run()
else:
    namespace = {"__name__": "__main__"}
    for cell in json.loads(target.read_text(encoding="utf-8"))["cells"]:
        if cell["cell_type"] == "code":
            exec(compile("".join(cell["source"]), "<cell>", "exec"), namespace)
            if "result" in namespace:
                break
    result = namespace["result"]
print("MODEL_RESOLUTION=" + json.dumps(result.lowered.provenance["model_resolution"]))
"""


def _probe_resolution(package_root: Path, mode: str, target: Path, *, cwd: Path,
                      scratch: Path) -> dict:
    import json
    import subprocess
    probe = _write_text(scratch / "binding_probe.py", BINDING_PROBE)
    completed = subprocess.run(
        [sys.executable, "-B", str(probe), str(package_root), mode, str(target)],
        cwd=cwd, capture_output=True, text=True, timeout=300, check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(f"{mode} probe failed ({completed.returncode}): "
                             f"{(completed.stdout + completed.stderr)[-2000:]}")
    for line in completed.stdout.splitlines():
        if line.startswith("MODEL_RESOLUTION="):
            return json.loads(line.split("=", 1)[1])
    raise AssertionError(f"{mode} probe printed no model resolution")


def run_project_binding_checks(
    *,
    package_root: Path,
    install_root: Path,
    project: Path,
) -> str:
    """Prove a project-generated model binds identically on every route (follow-up #4).

    In a new, marked user project: a model generated from a renamed copy of a
    shipped `.modelspec` binds through Workbench validation/lowering and
    execution, and a generated runner and notebook, each in a fresh
    interpreter, resolve the very same file. A project copy of a shipped model
    is refused as ambiguous. Nothing lands in the installation, and the import
    state (`sys.path`, `models.models_py.__path__`) is unchanged.
    """

    import shutil as _shutil
    import tempfile
    from importlib.resources import files

    package_root = package_root.resolve()
    install_root = install_root.resolve()
    project = project.resolve()
    if project.is_relative_to(install_root):
        raise AssertionError(f"the user project {project} must be outside {install_root}")
    if project.exists() and any(project.iterdir()):
        raise AssertionError(f"the binding-check project {project} must be new or empty")

    import models.models_py
    from gui.pyxcybsim_workbench.services import experiment_generation_service as exp_service
    from gui.pyxcybsim_workbench.services import model_generation_service as model_service
    from gui.pyxcybsim_workbench.services import notebook_generation_service as nb_service
    from gui.pyxcybsim_workbench.services.experiment_execution_service import (
        run_internal_experiment_spec,
    )
    from gui.pyxcybsim_workbench.services.experimentspec_service import (
        analyze_experiment_spec_file,
    )
    from gui.pyxcybsim_workbench.viewmodels.execution import ExperimentExecutionRequest
    from gui.pyxcybsim_workbench.viewmodels.experiment_generation import (
        ExperimentGenerationRequest,
        ExperimentNotebookGenerationRequest,
    )
    from gui.pyxcybsim_workbench.viewmodels.model_generation import ModelGenerationRequest

    sys_path_before = list(sys.path)
    models_path_before = list(models.models_py.__path__)
    snapshot_before = _install_snapshot(install_root)
    shipped = Path(str(files("models.models_py")))

    # A marked project, so its experiments/ and models/ belong to one project.
    _write_text(project / ".pyxcybsim" / "config.json", "{}\n")
    model_dir = project / "models" / "models_py"
    spec_text = (shipped / "two_comp_depot.modelspec").read_text(encoding="utf-8")
    renamed = _write_text(model_dir / "acceptance_depot.modelspec",
                          spec_text.replace("MODEL: TwoCompDepot", "MODEL: AcceptanceDepot", 1))
    clash = model_dir / "two_comp_depot.modelspec"
    _shutil.copyfile(shipped / "two_comp_depot.modelspec", clash)
    for source in (renamed, clash):
        result = model_service.generate_model_from_spec(
            ModelGenerationRequest(path=source, project_root=project))
        if result.status.value != "written":
            raise AssertionError(f"{source.name}: {result.status.value} -- {result.message}")
    project_model = (model_dir / "acceptance_depot.py").resolve()
    if not project_model.is_file():
        raise AssertionError(f"expected the generated module {project_model}")

    experiments = project / "experiments"
    case = _write_text(experiments / "case.experimentspec", GENERATION_INTERNAL_SPEC.replace(
        "module: models.models_py.two_comp_depot", "module: models.models_py.acceptance_depot"))
    clashing = _write_text(experiments / "clash.experimentspec", GENERATION_INTERNAL_SPEC)

    # Workbench validation/lowering and execution, in this process.
    analysis = analyze_experiment_spec_file(case, model_bound=True, lower=True)
    if not analysis.ok:
        raise AssertionError(f"project model did not bind: "
                             f"{[item.message for item in analysis.diagnostics]}")
    resolution = analysis.model_binding_report.contract.resolution
    if resolution is None or resolution.kind.value != "project" or \
            Path(resolution.path) != project_model:
        raise AssertionError(f"Workbench binding resolved {resolution}, not {project_model}")
    expected = dict(analysis.lowered.provenance["model_resolution"])
    execution = run_internal_experiment_spec(ExperimentExecutionRequest(path=case))
    if not execution.ok:
        raise AssertionError(f"Workbench execution failed: {execution.message}")
    executed = dict(execution.raw_result.lowered.provenance["model_resolution"])
    if executed != expected:
        raise AssertionError(f"Workbench execution resolved {executed}, validation {expected}")

    # Generated runner and notebook, each in a fresh interpreter.
    runner = exp_service.generate_experiment_runner(ExperimentGenerationRequest(path=case))
    if runner.status.value != "written":
        raise AssertionError(f"runner: {runner.status.value} -- {runner.message}")
    runner_path = Path(runner.plan.generated_path)
    notebook = nb_service.generate_experiment_notebook(
        ExperimentNotebookGenerationRequest(runner_path=runner_path))
    if notebook.status.value != "written":
        raise AssertionError(f"notebook: {notebook.status.value} -- {notebook.message}")
    notebook_path = Path(notebook.plan.generated_path)
    scratch = Path(tempfile.mkdtemp(prefix="pyxcybsim_binding_probe_"))
    from_runner = _probe_resolution(package_root, "runner", runner_path, cwd=scratch,
                                    scratch=scratch)
    from_notebook = _probe_resolution(package_root, "notebook", notebook_path,
                                      cwd=notebook_path.parent, scratch=scratch)
    for route, seen in (("runner", from_runner), ("notebook", from_notebook)):
        if seen != expected:
            raise AssertionError(f"{route} resolved {seen}, the Workbench {expected}")

    # A project copy of a shipped model is refused, never silently preferred.
    refused = analyze_experiment_spec_file(clashing, model_bound=True)
    if refused.ok or not any("ambiguous" in item.message for item in refused.diagnostics):
        raise AssertionError("a project copy of the shipped two_comp_depot was not refused "
                             "as ambiguous")

    changes = _snapshot_changes(snapshot_before, _install_snapshot(install_root))
    if changes:
        raise AssertionError(f"binding changed the installation: {changes[:10]}")
    if sys.path != sys_path_before or list(models.models_py.__path__) != models_path_before:
        raise AssertionError("binding mutated sys.path or models.models_py.__path__")
    leaked = [name for name in ("models.models_py.acceptance_depot",) if name in sys.modules]
    if leaked or list(project.rglob("__pycache__")):
        raise AssertionError(f"binding registered {leaked} or wrote bytecode into the project")

    return (f"project model {project_model.relative_to(project).as_posix()} bound by the "
            f"Workbench (validation, lowering, execution), a generated runner and a generated "
            f"notebook, all to the same file; the shipped-name copy refused as ambiguous; "
            f"nothing added to {install_root}; import state unchanged")


def s12_project_model_binding(user_project: Path | None) -> str:
    project = fresh_generation_project(user_project, install_root=ROOT)
    return run_project_binding_checks(package_root=ROOT / "app", install_root=ROOT,
                                      project=project)


# Runs in a fresh interpreter. It reads the thread controls before anything
# imports NumPy (so it sees exactly what startup left), then loads NumPy (the
# OpenBLAS pool) and assimulo's solvers (the OpenMP runtime the PyFMI closure
# ships), and reports the live pools, the committed memory right after
# `import numpy`, and the same for one spawned multiprocessing worker.
THREAD_PROBE = r'''
import json
import multiprocessing
import os
import sys

NAMES = json.loads(sys.argv[1])


def committed_mib():
    # Self-contained on purpose: joblib pickles this function by value for its
    # workers, and a module-level ctypes class cannot be pickled.
    import ctypes
    import ctypes.wintypes as wintypes

    class _Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                "PagefileUsage", "PeakPagefileUsage")]

    counters = _Counters()
    counters.cb = ctypes.sizeof(_Counters)
    handle = ctypes.c_void_p(-1)  # GetCurrentProcess()
    if not ctypes.WinDLL("psapi").GetProcessMemoryInfo(handle, ctypes.byref(counters),
                                                       counters.cb):
        return None
    return round(counters.PagefileUsage / 2**20, 1)


def report():
    env = {name: os.environ.get(name) for name in NAMES}
    import numpy  # noqa: F401 -- initialises the OpenBLAS pool
    committed = committed_mib()
    try:
        import assimulo.solvers  # noqa: F401 -- loads the OpenMP runtime
        openmp_loader = "assimulo.solvers"
    except Exception as exc:
        openmp_loader = f"assimulo.solvers not importable: {type(exc).__name__}: {exc}"
    import threadpoolctl
    pools = [{"api": info.get("internal_api"), "threads": info.get("num_threads"),
              "path": info.get("filepath")} for info in threadpoolctl.threadpool_info()]
    return {"env": env, "pools": pools, "committed_mib": committed,
            "openmp_loader": openmp_loader, "executable": sys.executable, "pid": os.getpid()}


def worker(_):
    return report()


if __name__ == "__main__":
    main = report()
    with multiprocessing.get_context("spawn").Pool(1) as pool:
        main["worker"] = pool.map(worker, [0])[0]
    # joblib (loky), the route the Simulation Manager uses, fills any thread
    # variable it finds unset in its workers with cpu_count() // n_jobs.
    import joblib
    main["joblib"] = joblib.Parallel(n_jobs=2)(joblib.delayed(worker)(i) for i in range(2))
    main["cpus"] = os.cpu_count()
    print("THREADS=" + json.dumps(main))
'''

# The controls the policy must own, written out here rather than read from the
# policy, so a control silently dropped from the policy fails this step.
THREAD_CONTROLS_REQUIRED = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                            "NUMEXPR_NUM_THREADS")
# Fallbacks the libraries read, which a user may set instead (OpenBLAS reads
# GOTO_NUM_THREADS before OMP_NUM_THREADS). Stripped for the default run.
THREAD_FALLBACK_CONTROLS = ("GOTO_NUM_THREADS",)

# One BLAS thread commits well under this; the unbounded default measured
# 2970 MiB on a 24-thread machine, for `import numpy` alone.
THREAD_COMMIT_LIMIT_MIB = 512


def _load_thread_policy(package_root: Path):
    """The product's thread policy, by file path: the module sitecustomize loads."""
    path = package_root / "core" / "config" / "runtime_threads.py"
    spec = importlib.util.spec_from_file_location("_acceptance_runtime_threads", path)
    if spec is None or spec.loader is None or not path.is_file():
        raise AssertionError(f"no thread policy module at {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _thread_probe(python: str | Path, names: tuple[str, ...], env: dict[str, str],
                  scratch: Path) -> dict:
    import json
    import subprocess
    probe = _write_text(scratch / "thread_probe.py", THREAD_PROBE)
    completed = subprocess.run(
        [str(python), "-B", str(probe), json.dumps(list(names))],
        cwd=scratch, env=env, capture_output=True, text=True, timeout=300, check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(f"thread probe failed ({completed.returncode}): "
                             f"{(completed.stdout + completed.stderr)[-2000:]}")
    for line in completed.stdout.splitlines():
        if line.startswith("THREADS="):
            return json.loads(line.split("=", 1)[1])
    raise AssertionError("thread probe printed no report")


def _pools(seen: dict, api: str) -> list[int]:
    return [pool["threads"] for pool in seen["pools"] if pool["api"] == api]


def _expect_pools(label: str, seen: dict, *, openblas: int, openmp: int) -> None:
    got_blas, got_omp = _pools(seen, "openblas"), _pools(seen, "openmp")
    if not got_blas:
        raise AssertionError(f"{label}: no OpenBLAS pool found: {seen['pools']}")
    if not got_omp:
        raise AssertionError(f"{label}: no OpenMP pool found ({seen['openmp_loader']}): "
                             f"{seen['pools']}")
    if set(got_blas) != {openblas} or set(got_omp) != {openmp}:
        raise AssertionError(f"{label}: expected OpenBLAS {openblas} / OpenMP {openmp} threads, "
                             f"got OpenBLAS {got_blas} / OpenMP {got_omp}")


def run_thread_policy_checks(*, python: str | Path, package_root: Path,
                             base_env: dict[str, str] | None = None) -> str:
    """Prove a fresh interpreter bounds its native thread pools, and keeps choices.

    Default: with no thread control in the environment, startup must set every
    control the product must own to one thread before NumPy loads; the live
    OpenBLAS and OpenMP pools must each have one thread; the memory committed
    by `import numpy` must stay under THREAD_COMMIT_LIMIT_MIB; and a spawned
    multiprocessing worker and two joblib workers must be bounded the same way.
    joblib fills any thread variable it finds unset with cpu_count() // n_jobs,
    so every control must arrive set. Then four user settings, each of which
    must take effect in the libraries, in every worker, not merely survive in
    the environment: distinct values for every control; only OMP_NUM_THREADS,
    which OpenBLAS falls back to; only GOTO_NUM_THREADS; and the Simulation
    Manager guidance (MKL, OMP and NUMEXPR at 1, OpenBLAS not named).
    """

    import tempfile

    policy = _load_thread_policy(package_root)
    if set(policy.THREAD_CONTROLS) != set(THREAD_CONTROLS_REQUIRED):
        raise AssertionError(f"the thread policy owns {policy.THREAD_CONTROLS}, "
                             f"not {THREAD_CONTROLS_REQUIRED}")
    names = THREAD_CONTROLS_REQUIRED + THREAD_FALLBACK_CONTROLS
    base = {k: v for k, v in (os.environ if base_env is None else base_env).items()
            if k not in names}
    scratch = Path(tempfile.mkdtemp(prefix="pyxcybsim_thread_probe_"))

    def processes(report: dict) -> list[tuple[str, dict]]:
        return ([("process", report), ("spawned worker", report["worker"])]
                + [(f"joblib worker {i}", seen) for i, seen in enumerate(report["joblib"])])

    def check(label: str, env: dict[str, str], *, want_env: dict, openblas: int,
              openmp: int) -> dict:
        report = _thread_probe(python, names, {**base, **env}, scratch)
        cpus = report["cpus"] or 1
        # A worker report from the probe process itself (e.g. joblib falling back to
        # in-process execution) would prove nothing about workers.
        in_process = [where for where, seen in processes(report)[1:] if seen["pid"] == report["pid"]]
        if in_process:
            raise AssertionError(f"{label}: {in_process} ran in the probe process itself, "
                                 f"not in a worker process")
        for where, seen in processes(report):
            if seen["env"] != want_env:
                raise AssertionError(f"{label}, {where}: thread controls {seen['env']}, "
                                     f"expected {want_env}")
            _expect_pools(f"{label}, {where}", seen, openblas=min(openblas, cpus),
                          openmp=openmp)
        return report

    unset = {name: None for name in names}
    ones = {name: policy.DEFAULT_THREADS for name in THREAD_CONTROLS_REQUIRED}
    default = check("default", {}, openblas=1, openmp=1, want_env={**unset, **ones})
    for where, seen in processes(default):
        committed = seen["committed_mib"]
        if committed is None or committed >= THREAD_COMMIT_LIMIT_MIB:
            raise AssertionError(f"default, {where}: {committed} MiB committed after "
                                 f"import numpy (limit {THREAD_COMMIT_LIMIT_MIB} MiB)")

    every = {name: str(index + 2) for index, name in enumerate(THREAD_CONTROLS_REQUIRED)}
    check("every control set", every, want_env={**unset, **every},
          openblas=int(every["OPENBLAS_NUM_THREADS"]), openmp=int(every["OMP_NUM_THREADS"]))
    check("only OMP_NUM_THREADS=3", {"OMP_NUM_THREADS": "3"},
          want_env={**unset, **{name: "3" for name in THREAD_CONTROLS_REQUIRED}},
          openblas=3, openmp=3)
    check("only GOTO_NUM_THREADS=3", {"GOTO_NUM_THREADS": "3"},
          want_env={**unset, **ones, "GOTO_NUM_THREADS": "3", "OPENBLAS_NUM_THREADS": "3"},
          openblas=3, openmp=1)
    guidance = {"MKL_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1"}
    report = check("Simulation Manager guidance", guidance, want_env={**unset, **ones},
                   openblas=1, openmp=1)

    return (f"{', '.join(THREAD_CONTROLS_REQUIRED)} default to {policy.DEFAULT_THREADS} "
            f"before NumPy loads; OpenBLAS and OpenMP pools 1 thread, "
            f"{default['committed_mib']} MiB committed after import numpy "
            f"(limit {THREAD_COMMIT_LIMIT_MIB}), same in a spawned worker and two joblib "
            f"workers; user settings take effect in every worker (every control set; only "
            f"OMP_NUM_THREADS; only GOTO_NUM_THREADS; the Simulation Manager guidance) on "
            f"{report['cpus']} logical CPUs")


def s13_thread_policy() -> str:
    return run_thread_policy_checks(python=sys.executable, package_root=ROOT / "app")


def s14_shipped_experiments() -> str:
    """Verify the same complete reference payload on portable and installed routes."""
    inventory = json.loads((ROOT / "BUILD-PROVENANCE.json").read_text(
        encoding="utf-8"))["shipped_experiments"]
    entries = inventory["files"]
    expected = {item["path"] for item in entries}
    assert len(entries) == len(expected) == inventory["file_count"] > 0
    assert sum(item["bytes"] for item in entries) == inventory["bytes"]
    for family in ("specchap", "ryu2022", "bicmpk"):
        assert any(path.startswith(f"experiments/tutorial/{family}/") for path in expected)
    for item in entries:
        path = ROOT / "app" / item["path"]
        assert path.is_file(), path
        assert path.stat().st_size == item["bytes"], path
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], path
    actual = {path.relative_to(ROOT / "app").as_posix()
              for path in (ROOT / "app" / "experiments").rglob("*")
              if path.is_file() and "__pycache__" not in path.parts}
    assert actual == expected, (actual - expected, expected - actual)
    assert (ROOT / "app" / "models" / "models_py").is_dir()
    assert not list(ROOT.rglob(".pyxcybsim")), "User state inside installation"
    from gui.pyxcybsim_workbench.services.workbench_info_service import build_help_document
    help_doc = build_help_document(None)
    assert "app/experiments" in help_doc.topic("project-layout").markdown
    assert "not a merged view" in help_doc.topic("project-layout").markdown
    assert all(not re.search(r"\bD[12]\b", topic.markdown) for topic in help_doc.topics)
    return f"{len(entries)} experiment files, {inventory['bytes']} bytes; help and state PASS"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--auto-close", type=float, default=None,
                        help="close the Workbench window automatically after N seconds "
                             "instead of waiting for the operator")
    parser.add_argument("--user-project", type=Path, default=None,
                        help="folder, outside the artifact, in which step 11 creates a new "
                             "uniquely named subfolder for the generation check; existing "
                             "files are never touched. Defaults to a fresh temporary folder.")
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
    step(11, "Workbench generation writes into a user project, never the artifact",
         lambda: s11_distributed_generation(args.user_project))
    step(12, "A project-generated model binds to the same file on every route",
         lambda: s12_project_model_binding(args.user_project))
    step(13, "Native thread pools are bounded before NumPy loads; a user's choice takes effect",
         s13_thread_policy)
    step(14, "Tracked experiment payload, packaged help and external-project boundary",
         s14_shipped_experiments)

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

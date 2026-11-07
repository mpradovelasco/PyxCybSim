"""Build the D1 portable Workbench artifact: a directory with no Conda dependency.

The layout is directory-based on purpose. Qt/PySide6 and PyFMI are LGPL-3.0-only
and must stay discrete, user-replaceable files, so nothing here is fused into a
single-file executable and no freeze tool is used at all -- the artifact is an
embedded CPython plus `pip --target` installs plus a launcher. That also keeps
the licence surface minimal: no additional build tool's terms to clear.

Most of the tree comes from PyPI through `pip --target`. PyFMI cannot: PyPI has
no Python 3.12 wheel for it and its sdist does not build, so its closure is
vendored out of a conda prefix instead. conda-forge is a *build-time binary
source* only -- package contents are copied in, and Conda is neither shipped
nor required to run the result.

Build input provenance (version, source URL, local path, checksum) is recorded
into the artifact so a distributed build can be audited after the fact.

Run from the repository root:
    python packaging/build_portable.py --out dist/portable --conda-prefix <prefix>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

# Official python.org Windows embeddable package. Pinned deliberately: the
# runtime is a shipped component, so its identity belongs in provenance -- and,
# like the pip wheel below, its download is checksum-enforced rather than
# merely recorded, so a compromised or corrupted mirror fails the build instead
# of being vendored into the artifact.
CPYTHON_VERSION = "3.12.7"
CPYTHON_URL = (
    f"https://www.python.org/ftp/python/{CPYTHON_VERSION}/"
    f"python-{CPYTHON_VERSION}-embed-amd64.zip"
)
CPYTHON_ZIP_SHA256 = "0d57bb6cb078b74d23dbfe91f77d6780d45bed328911609f1f7ee2ba1606bf44"

SHIPPED_DOCS = ("LICENSE", "THIRD_PARTY_NOTICES.md", "INSTALL-TOOLCHAINS.md", "REPLACING-QT.md")

# pip ships as a distribution utility, pinned and checksummed. The Windows
# embeddable CPython provides neither `pip` nor `ensurepip`, so without this the
# optional-component instruction in INSTALL-TOOLCHAINS.md -- the documented way
# a user adds the rpy2 bridge to their own installation -- cannot run at all.
# That was measured: the documented command failed with "No module named pip".
#
# pip is MIT-licensed, so shipping it moves no licensing boundary. It is a tool
# the user may invoke; it is emphatically not a route by which the product
# ships rpy2, which remains absent and GPL-2.0-or-later.
PIP_VERSION = "26.2.1"
QT_REQUIREMENT = "PySide6>=6.7"
MINI_RACER_VERSION = "0.14.1"
MINI_RACER_WHEEL = f"mini_racer-{MINI_RACER_VERSION}-py3-none-win_amd64.whl"
MINI_RACER_URL = (
    "https://files.pythonhosted.org/packages/78/60/"
    "e0708ea8533e928f10f985be35af4c02dd2b61f4a7501dc88e8c927d85e5/"
    + MINI_RACER_WHEEL
)
MINI_RACER_SHA256 = "4abd58c62c9955988dbc0cbf5a798914334fe570d2b192f8890bec20135ab6d1"
MATH_RESOURCES = Path("gui/pyxcybsim_workbench/resources/mathjax")
PIP_WHEEL = f"pip-{PIP_VERSION}-py3-none-any.whl"
PIP_WHEEL_URL = (
    "https://files.pythonhosted.org/packages/f3/6e/"
    "1736e5b4ae2b778ef2f81c47d797de9f891d4d8acb047a24ca37a60294dd/" + PIP_WHEEL
)
PIP_WHEEL_SHA256 = "71138adf1f4ca900cdb7d289c21b7494329f2332b6d85f0e1c42108c0384ed3e"

#: Shipped Python bridges installable from PyPI. rpy2 is deliberately absent
#: (decision D4a): it is GPL-2.0-or-later and is offered as an optional
#: post-installation component. PyFMI is absent for a different reason -- see
#: CONDA_VENDOR_ROOTS.
#
# fmpy is pinned, not floated, because the two FMI backends share a process.
# Both bundle SUNDIALS; the artifact therefore has to keep fmpy's copy and the
# conda-forge copy that PyFMI/Assimulo use from being confused for each other.
# With fmpy 0.3.32 they are: whichever backend runs second in one process gets
# the other's SUNDIALS, measured here as an access violation (PyFMI then FMPy)
# and "The solver: CVode is unknown" (FMPy then PyFMI). 0.3.32 adds a
# `sundials_core.dll` and the SUNDIALS 7 layout that conda also uses; 0.3.20 --
# the version the project validates in om_env -- does not, and all four orders
# (each alone, and both sequences) pass. Raising this pin requires re-running
# that same four-way check, not just an import test.
BRIDGES = ("OMPython", "fmpy==0.3.20")

#: PyFMI has no Python 3.12 wheel on PyPI, and its sdist does not build (its
#: `build-system.requires` omits numpy). conda-forge is therefore the only
#: source of a working Windows/3.12 binary, and is used here purely as a
#: build-time binary source: package *contents* are copied into the layout, and
#: nothing that makes Conda a runtime prerequisite is carried over.
CONDA_VENDOR_ROOTS = ("pyfmi",)

#: Python distributions taken from conda rather than pip. PyFMI's binaries are
#: built against the conda-forge numpy/scipy ABI, so those two must come from
#: the same source; the pip-installed copies are replaced.
CONDA_PYTHON_PACKAGES = ("pyfmi", "assimulo", "numpy", "scipy")

#: Excluded from the artifact on licence-policy grounds: each carries a strictly
#: GPL component. They are excluded to preserve PyxCybSim's intended permissive
#: distribution boundary and avoid introducing strong-copyleft obligations into
#: the shipped artifact. The exclusion has also been empirically validated as
#: functionally safe for the tested PyFMI execution paths -- PyFMI loads and
#: simulates on both the dense and sparse CVode linear-solver paths without them.
GPL_EXCLUDED_PACKAGES = frozenset({
    "libumfpack",   # GPL-2.0-or-later
    "libspqr",      # GPL-2.0-or-later
    "librbio",      # GPL-2.0-or-later
    "libparu",      # GPL-3.0-or-later
    "libcholmod",   # LGPL-2.1-or-later AND GPL-2.0-or-later AND Apache-2.0
})

#: Supplied by the embedded CPython instead, so never taken from conda.
CONDA_SKIP_PACKAGES = frozenset({
    "python", "pip", "setuptools", "wheel", "tk", "tzdata", "ca-certificates",
})


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rewrite_pth_lines(lines: list[str]) -> list[str]:
    """Return the embeddable runtime's `._pth` lines with app/ on sys.path and
    site enabled, `import site` placed strictly last.

    A `._pth` file is executed line by line, so `import site` must come after
    every sys.path entry it is meant to see -- otherwise site's own
    `import sitecustomize` runs before app/ is on the path, fails to find it,
    and native/ never gets registered as a DLL directory. Any existing site
    directive is dropped and re-appended last, regardless of where the stock
    file put it.
    """

    lines = [line for line in lines if line.strip() not in ("import site", "#import site")]
    if "..\\app" not in lines:
        lines.append("..\\app")
    lines.append("import site")
    return lines


def sitecustomize_source() -> str:
    """Return the `app/sitecustomize.py` every interpreter of the artifact runs.

    `site` imports it at startup, before any product or user code, which makes
    it the one place that reaches every distributed route: the Workbench,
    generated runners and notebooks run with the artifact's interpreter,
    `python -m pip`, and spawned multiprocessing or joblib workers.

    It does two things, both before any product or user code runs. First,
    native/ is registered as a DLL directory: Windows does not search PATH for
    an extension module's dependencies, and resolving from inside app/ keeps
    the lookup relative to the artifact. Second, the product's thread policy
    (`core/config/runtime_threads.py`) is applied, because a BLAS/OpenMP pool
    is sized when NumPy first loads it. The policy module is loaded by file
    path, so startup runs exactly that one standard-library file and never
    imports the product's `core` package.

    If the policy cannot be applied, startup says so plainly on stderr and the
    process carries on unbounded; `site`'s own generic message would point at
    PYTHONVERBOSE, which the isolated embedded runtime ignores. The build
    refuses an artifact in which the policy does not take effect
    (`check_thread_policy`).
    """

    return (
        '"""Portable-layout runtime configuration (generated by '
        'packaging/build_portable.py)."""\n\n'
        "import importlib.util\n"
        "import os\n"
        "import sys\n"
        "from pathlib import Path\n\n"
        "_app = Path(__file__).resolve().parent\n"
        "_native = _app.parent / \"native\"\n"
        "if _native.is_dir() and hasattr(os, \"add_dll_directory\"):\n"
        "    try:\n"
        "        os.add_dll_directory(str(_native))\n"
        "    except OSError:  # pragma: no cover - defensive\n"
        "        pass\n\n"
        "# Bounded BLAS/OpenMP thread pools, before anything can import NumPy. A\n"
        "# user's thread count is kept (core/config/runtime_threads.py).\n"
        "_policy = _app / \"core\" / \"config\" / \"runtime_threads.py\"\n"
        "try:\n"
        "    _spec = importlib.util.spec_from_file_location(\"_pyxcybsim_runtime_threads\", _policy)\n"
        "    _threads = importlib.util.module_from_spec(_spec)\n"
        "    _spec.loader.exec_module(_threads)\n"
        "    _threads.apply_thread_policy()\n"
        "except Exception as _exc:  # startup must not die, but must not be silent\n"
        "    sys.stderr.write(\n"
        "        f\"PyxCybSim: the runtime thread policy was not applied ({_policy}: \"\n"
        "        f\"{type(_exc).__name__}: {_exc}); BLAS/OpenMP thread pools are unbounded.\\n\"\n"
        "    )\n"
    )


def check_thread_policy(out_dir: Path) -> str:
    """Run the built interpreter with no thread control set, and require the policy's default.

    The build fails rather than ship an artifact whose startup does not bound
    its thread pools -- for example if `core/config/runtime_threads.py` did
    not reach app/.
    """

    policy_file = out_dir / "app" / "core" / "config" / "runtime_threads.py"
    if not policy_file.is_file():
        raise SystemExit(f"[portable] the thread policy {policy_file} is missing from the artifact")
    names = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
             "NUMEXPR_NUM_THREADS", "GOTO_NUM_THREADS")
    env = {k: v for k, v in os.environ.items() if k not in names}
    completed = subprocess.run(
        [str(out_dir / "python" / "python.exe"), "-c",
         "import json, os; print(json.dumps({n: os.environ.get(n) for n in "
         f"{list(names[:4])!r}}}))"],
        env=env, capture_output=True, text=True, timeout=120, check=False,
    )
    expected = {name: "1" for name in names[:4]}
    seen = json.loads(completed.stdout.strip() or "null") if completed.returncode == 0 else None
    if seen != expected or completed.stderr.strip():
        raise SystemExit(f"[portable] the built runtime does not apply the thread policy: "
                         f"exit {completed.returncode}, controls {seen}, "
                         f"stderr {completed.stderr.strip()!r}")
    return "thread policy applied at startup: " + ", ".join(f"{k}=1" for k in expected)


def fetch_runtime(cache: Path) -> tuple[Path, str]:
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / CPYTHON_URL.rsplit("/", 1)[-1]
    if not archive.exists():
        print(f"[portable] downloading {CPYTHON_URL}")
        urllib.request.urlretrieve(CPYTHON_URL, archive)

    checksum = sha256(archive)
    if checksum != CPYTHON_ZIP_SHA256:
        raise SystemExit(
            f"[portable] REFUSING: {archive.name} sha256 {checksum} does not match the "
            f"recorded {CPYTHON_ZIP_SHA256}"
        )
    print(f"[portable] runtime archive {archive.name} sha256={checksum} (verified)")
    return archive, checksum


def read_conda_records(prefix: Path) -> dict[str, dict]:
    """Load the environment's ``conda-meta`` records.

    These are the manifests conda wrote from the packages it downloaded, so each
    gives the exact version, build, channel, URL, checksums, licence, declared
    dependencies and installed file list. They are the authoritative provenance
    for anything vendored out of the environment.
    """
    records: dict[str, dict] = {}
    meta = prefix / "conda-meta"
    if not meta.is_dir():
        raise SystemExit(f"[portable] not a conda prefix (no conda-meta): {prefix}")
    for path in meta.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if data.get("name"):
            records[data["name"]] = data
    return records


def conda_closure(records: dict[str, dict], roots: Sequence[str]) -> list[str]:
    """Resolve the transitive runtime closure of ``roots``, minus the exclusions."""
    seen: set[str] = set()
    stack = list(roots)
    order: list[str] = []
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        record = records.get(name)
        if record is None:
            continue
        if name not in GPL_EXCLUDED_PACKAGES:
            order.append(name)
        for spec in record.get("depends", []):
            stack.append(spec.split()[0].strip().lower())
    return sorted(order)


def vendor_conda_closure(prefix: Path, out_dir: Path, app_dir: Path) -> list[dict]:
    """Copy PyFMI's closure out of a conda prefix into the portable layout.

    Python packages land in ``app/``; native libraries land in ``native/``,
    flattened, because the layout registers exactly one DLL directory. Nothing
    that would make Conda a runtime prerequisite is copied: no ``conda.exe``, no
    ``condabin``, no activation scripts and no environment metadata.
    """
    records = read_conda_records(prefix)
    native_dir = out_dir / "native"
    native_dir.mkdir(parents=True, exist_ok=True)

    vendored: list[dict] = []
    for name in conda_closure(records, CONDA_VENDOR_ROOTS):
        record = records[name]
        took_py = took_dll = 0

        if name in CONDA_PYTHON_PACKAGES:
            # Replace anything pip put there: PyFMI's binaries are built against
            # the conda-forge numpy/scipy ABI and the two must not be mixed.
            # Three shapes must go, not just the package directory:
            #   <name>/            the package tree itself
            #   <name>-<ver>.*     dist-info, and pip's zero-byte `.whl` marker
            #   <name>.libs/       the PyPI wheel's bundled native libraries,
            #                      orphaned once conda's build replaces the
            #                      extensions that preloaded them
            # A directory-only or tree-only sweep strands the other two in the
            # artifact as dead pip-origin weight.
            for pattern in (name, f"{name}-*", f"{name}.libs"):
                for stale in app_dir.glob(pattern):
                    if stale.is_dir():
                        shutil.rmtree(stale)
                    else:
                        stale.unlink()

        for rel in record.get("files", []):
            source = prefix / rel
            if not source.is_file():
                continue
            rel_norm = rel.replace("\\", "/")
            if name in CONDA_PYTHON_PACKAGES and "site-packages/" in rel_norm:
                target = app_dir / rel_norm.split("site-packages/", 1)[1]
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                took_py += 1
            elif (
                name not in CONDA_SKIP_PACKAGES
                and rel_norm.lower().endswith(".dll")
                and "/DLLs/" not in rel_norm
            ):
                target = native_dir / Path(rel_norm).name
                if not target.exists():
                    shutil.copy2(source, target)
                    took_dll += 1

        if took_py or took_dll:
            vendored.append({
                "package": name,
                "version": record.get("version"),
                "build": record.get("build"),
                "channel": record.get("channel"),
                "url": record.get("url"),
                "sha256": record.get("sha256"),
                "md5": record.get("md5"),
                "license": record.get("license"),
                "python_files": took_py,
                "native_dlls": took_dll,
            })

    # Windows does not search PATH for an extension module's dependencies, so
    # the layout must register its own native directory; and every interpreter
    # of the artifact must bound its BLAS/OpenMP pools before NumPy loads. Both
    # happen in the generated sitecustomize.py; see sitecustomize_source().
    (app_dir / "sitecustomize.py").write_text(sitecustomize_source(), encoding="utf-8")
    return vendored


def vendor_pip(cache: Path, app_dir: Path) -> dict:
    """Place a pinned pip into the artifact's own import tree.

    The wheel is taken from PyPI's file host, checked against a recorded
    SHA-256, and unpacked by hand rather than installed. Unpacking by hand is
    the point: a wheel's `.data/scripts` entries are console-script wrappers
    that bake in the path of whichever interpreter installed them, and that
    path would be this build machine's `om_env`. Only `pip/` and its
    `.dist-info` are taken, so `python.exe -m pip` works and no wrapper
    carrying a foreign path ever ships.

    `app/` is already on the artifact's `sys.path` via the runtime's `._pth`,
    so this needs no second site-packages mechanism.
    """
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / PIP_WHEEL
    if not archive.exists():
        print(f"[portable] downloading {PIP_WHEEL_URL}")
        urllib.request.urlretrieve(PIP_WHEEL_URL, archive)

    digest = sha256(archive)
    if digest != PIP_WHEEL_SHA256:
        raise SystemExit(
            f"[portable] REFUSING: {PIP_WHEEL} sha256 {digest} does not match the "
            f"recorded {PIP_WHEEL_SHA256}"
        )
    print(f"[portable] pip wheel {PIP_WHEEL} sha256={digest} (verified)")

    dist_info = f"pip-{PIP_VERSION}.dist-info"
    extracted = 0
    skipped_wrappers = 0
    licence_files: list[str] = []
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            top = info.filename.split("/", 1)[0]
            if top not in {"pip", dist_info}:
                skipped_wrappers += 1
                continue
            target = app_dir / info.filename
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as source, target.open("wb") as handle:
                shutil.copyfileobj(source, handle)
            extracted += 1
            name = Path(info.filename).name
            if top == dist_info and name.upper().startswith(("LICENSE", "AUTHORS")):
                licence_files.append(name)

    if not (app_dir / "pip" / "__main__.py").is_file():
        raise SystemExit("[portable] pip did not unpack correctly: no pip/__main__.py")

    print(f"[portable] pip {PIP_VERSION}: {extracted} files into app/, "
          f"{skipped_wrappers} wrapper/data entries deliberately skipped")
    return {
        "component": "pip",
        "version": PIP_VERSION,
        "role": "distribution utility, so the user can add optional components "
                "such as the rpy2 bridge to this installation",
        "source": PIP_WHEEL_URL,
        "artifact": PIP_WHEEL,
        "sha256": PIP_WHEEL_SHA256,
        "license": "MIT",
        "license_files_shipped": sorted(licence_files),
        "installed_into": "app/",
        "console_script_wrappers_shipped": False,
    }


def vendor_math_runtime(cache: Path, app_dir: Path) -> None:
    """Install the exact Windows x64 wheel into the embedded interpreter's app/."""
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / MINI_RACER_WHEEL
    if not archive.exists():
        print(f"[portable] downloading {MINI_RACER_URL}")
        urllib.request.urlretrieve(MINI_RACER_URL, archive)
    if sha256(archive) != MINI_RACER_SHA256:
        raise SystemExit(f"[portable] REFUSING: {archive.name} does not match the MiniRacer pin")
    # pip relocates the verified wheel's .data/purelib paths and keeps RECORD
    # and the license files. This step can only install the local archive.
    subprocess.run([sys.executable, "-I", "-m", "pip", "--isolated", "install", "--no-index",
                    "--no-deps", "--no-compile", "--target", str(app_dir), str(archive)],
                   timeout=80, check=True)


def check_math_renderer(out_dir: Path) -> dict:
    """Exercise the installed worker and inventory its payload for D1/D2 parity."""
    out_dir = out_dir.resolve()
    app = out_dir / "app"
    python = out_dir / "python" / "python.exe"
    system = os.environ["SYSTEMROOT"]
    env = {"SYSTEMROOT": system, "PATH": os.path.join(system, "System32")}
    script = (
        "import json, py_mini_racer, PySide6; import PySide6.QtSvg as qtsvg; "
        "from gui.pyxcybsim_workbench.widgets import assistant_rendering as r; "
        r"answer=r.render_answer(r'$\sum_{k=1}^n x_k$ $$\left(\begin{pmatrix}a\\b\end{pmatrix}\right)_i$$'); "
        "assert len(answer.images)==2 and not answer.diagnostics, answer.diagnostics; "
        "print(json.dumps([r.__file__, py_mini_racer.__file__, qtsvg.__file__, PySide6.__version__]))"
    )
    completed = subprocess.run([str(python), "-I", "-B", "-c", script], cwd=python.parent, env=env,
                               capture_output=True, text=True, timeout=35, check=False)
    if completed.returncode:
        raise SystemExit(f"[portable] local math startup failed: {completed.stderr.strip()}")
    renderer, mini_racer, qtsvg, qt_version = json.loads(completed.stdout)
    if any(not Path(location).resolve().is_relative_to(app) for location in (renderer, mini_racer, qtsvg)):
        raise SystemExit("[portable] local math renderer imports outside app/")
    resources = app / MATH_RESOURCES
    manifest = json.loads((resources / "manifest.json").read_text(encoding="utf-8"))
    files = [
        Path(qtsvg),
        app / "PySide6" / "Qt6Svg.dll",
        app / "py_mini_racer" / "mini_racer.dll",
        app / "py_mini_racer" / "icudtl.dat",
        *(app / f"mini_racer-{MINI_RACER_VERSION}.dist-info" / "licenses").glob("*"),
        *(path for path in resources.iterdir() if path.is_file()),
    ]
    return {
        "backend": "MathJax TeX/SVG + embedded V8",
        "mini_racer": {"version": MINI_RACER_VERSION, "source": MINI_RACER_URL,
                       "wheel": MINI_RACER_WHEEL, "sha256": MINI_RACER_SHA256},
        "qt_version": qt_version,
        "bundle": manifest,
        "files": {path.relative_to(app).as_posix(): {"sha256": sha256(path), "bytes": path.stat().st_size}
                  for path in sorted(files)},
        "smoke": "two formulas rendered by the embedded worker without developer PATH",
    }


def copy_tracked_experiments(repo_root: Path, app_dir: Path) -> dict:
    """Ship reference material from the Git inventory, never developer outputs.

    This belongs to the portable distribution, not the generic Python wheel.
    Copy working-tree bytes so the same saved sources validated before a build
    are shipped. Missing or linked tracked files fail instead of being omitted.
    """
    repo_root = repo_root.resolve()
    listing = subprocess.run(
        ["git", "-C", str(repo_root), "ls-files", "-z", "--", "experiments/"],
        check=True, capture_output=True,
    ).stdout.decode("utf-8")
    paths = sorted(set(filter(None, listing.split("\0"))))
    if not paths:
        raise ValueError("No tracked experiments found; build from the repository checkout")
    destination = app_dir / "experiments"
    if destination.exists():
        raise ValueError(f"Experiment payload must start empty: {destination}")
    files = []
    for relative in paths:
        source = repo_root / relative
        if (not source.is_file() or source.is_symlink()
                or not source.resolve().is_relative_to(repo_root / "experiments")):
            raise ValueError(f"Missing or linked tracked experiment: {relative}")
        target = app_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        files.append({"path": relative, "bytes": target.stat().st_size,
                      "sha256": sha256(target)})
    return {"policy": "all Git-tracked experiments; no exclusions",
            "file_count": len(files), "bytes": sum(item["bytes"] for item in files),
            "files": files}


def build(out_dir: Path, repo_root: Path, cache: Path, conda_prefix: Path) -> dict:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "python").mkdir(parents=True)
    app_dir = out_dir / "app"
    app_dir.mkdir()

    archive, runtime_sha = fetch_runtime(cache)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(out_dir / "python")

    # The embeddable runtime ships a `._pth` that pins sys.path and leaves
    # `import site` commented out. Two edits are needed: put the vendored app/
    # tree on the path, and enable site so the generated sitecustomize.py runs
    # and registers native/ as a DLL directory. See rewrite_pth_lines() for why
    # the ordering matters.
    for pth in (out_dir / "python").glob("python*._pth"):
        lines = [line.rstrip() for line in pth.read_text(encoding="utf-8").splitlines()]
        lines = rewrite_pth_lines(lines)
        pth.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[portable] configured {pth.name}: app/ on sys.path, site enabled last")

    # Two pieces of setuptools state outlive a package-data change and quietly
    # undo it. `build/lib` is the staging tree, reused as-is. `*.egg-info` holds
    # SOURCES.txt, the file list setuptools keeps serving: with a stale one, the
    # OpenModelica by-products kept reaching the artifact no matter how the
    # patterns in pyproject.toml were narrowed -- measured, not assumed. Both
    # are regenerated from the current declaration, so purging them is safe.
    for stale in (repo_root / "build", *repo_root.glob("*.egg-info")):
        if stale.is_dir():
            print(f"[portable] purging stale setuptools state: {stale.name}")
            shutil.rmtree(stale)

    # Two phases on purpose. Third-party wheels come from PyPI and may use the
    # cache freely. The project itself must not: pip caches the wheel it builds
    # from a local directory and keys it on the version, so an unchanged 1.2.0
    # silently reinstalls a wheel built before a package-data change -- which is
    # how OpenModelica by-products survived a narrowed pattern once already.
    print("[portable] installing third-party runtime dependencies into app/")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--target", str(app_dir),
         "--no-compile", QT_REQUIREMENT, *BRIDGES],
        check=True,
    )

    print("[portable] installing PyxCybSim into app/ (cache bypassed)")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--target", str(app_dir),
         "--no-compile", "--no-cache-dir", "--upgrade", str(repo_root)],
        check=True,
    )
    vendor_math_runtime(cache, app_dir)

    # PEP 610 metadata recording the local build directory. It is meaningful
    # only on the machine that built the artifact, and it bakes a developer
    # checkout path into a distributed file.
    for direct_url in app_dir.glob("*.dist-info/direct_url.json"):
        direct_url.unlink()

    # `pip --target` still writes console-script wrappers, and each one embeds
    # the absolute path of the interpreter that ran pip -- here, om_env's. They
    # cannot work on a machine without that path, and they would be the only
    # thing in the artifact naming a Conda location. The launcher does not use
    # them; the artifact is better off without them.
    script_dir = app_dir / "bin"
    if script_dir.is_dir():
        print(f"[portable] removing {len(list(script_dir.glob('*')))} pip console-script "
              f"wrappers (they hardcode the build interpreter)")
        shutil.rmtree(script_dir)

    print(f"[portable] vendoring the PyFMI closure from {conda_prefix}")
    vendored = vendor_conda_closure(conda_prefix, out_dir, app_dir)

    # After the conda closure, so nothing later sweeps it away.
    print("[portable] vendoring pip as a shipped distribution utility")
    pip_provenance = vendor_pip(cache, app_dir)

    experiments = copy_tracked_experiments(repo_root, app_dir)
    print(f"[portable] experiments: {experiments['file_count']} tracked files, "
          f"{experiments['bytes']} bytes")

    # Everything startup needs is now in place: prove the built interpreter
    # bounds its native thread pools before this tree can become an artifact.
    thread_policy = check_thread_policy(out_dir)
    print(f"[portable] {thread_policy}")
    math_renderer = check_math_renderer(out_dir)
    print(f"[portable] {math_renderer['smoke']}")

    for name in SHIPPED_DOCS:
        source = repo_root / name
        if source.is_file():
            shutil.copy2(source, out_dir / name)

    # Call main() explicitly. `-m gui.pyxcybsim_workbench.app` does not work:
    # the module exposes main() for the console-script entry point and has no
    # `__main__` guard, so `-m` imports it and exits 0 having done nothing.
    # pip's own `app/bin/*.exe` wrappers are no use either -- they embed the
    # path of the interpreter that built the artifact. PYTHONPATH is not set
    # because the embeddable runtime's `._pth` pins sys.path and ignores it.
    launcher = out_dir / "PyxCybSim-Workbench.cmd"
    launcher.write_text(
        "@echo off\r\n"
        "rem PyxCybSim Workbench portable launcher. No Conda, no system Python.\r\n"
        'set "HERE=%~dp0"\r\n'
        '"%HERE%python\\python.exe" -c '
        '"from gui.pyxcybsim_workbench.app import main; raise SystemExit(main())" %*\r\n',
        encoding="utf-8",
    )

    provenance = {
        "built_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "artifact": "D1 portable directory",
        "conda_required": False,
        "freeze_tool": "none (embedded runtime + pip --target)",
        "python_runtime": {
            "version": CPYTHON_VERSION,
            "source": CPYTHON_URL,
            "local_path": str(archive),
            "sha256": runtime_sha,
        },
        "shipped_bridges": list(BRIDGES),
        "shipped_pip": pip_provenance,
        "math_renderer": math_renderer,
        "shipped_experiments": experiments,
        "runtime_thread_policy": thread_policy,
        "conda_forge_vendored": {
            "role": "build-time binary source only; Conda is not a runtime prerequisite",
            "source_prefix": str(conda_prefix),
            "packages": vendored,
        },
        "not_shipped": [
            "rpy2 (GPL-2.0-or-later, optional post-installation component -- the shipped "
            "pip is how a user may add it to their own installation; the product never "
            "downloads or installs it)",
            *(f"{name} (strictly GPL; excluded to preserve the intended permissive "
              f"distribution boundary and avoid strong-copyleft obligations)"
              for name in sorted(GPL_EXCLUDED_PACKAGES)),
        ],
        "qt_replaceable": True,
    }
    (out_dir / "BUILD-PROVENANCE.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )
    return provenance


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the D1 portable Workbench artifact.")
    parser.add_argument("--out", type=Path, default=Path("dist/portable"))
    parser.add_argument("--cache", type=Path, default=Path("dist/_build_cache"))
    parser.add_argument(
        "--conda-prefix",
        type=Path,
        default=Path(os.environ["CONDA_PREFIX"]) if os.environ.get("CONDA_PREFIX") else None,
        help="Conda prefix used as a build-time binary source for the PyFMI closure. "
             "Defaults to CONDA_PREFIX. Conda is not required to run the artifact.",
    )
    args = parser.parse_args()

    if args.conda_prefix is None:
        parser.error("--conda-prefix is required (no CONDA_PREFIX in the environment)")

    repo_root = Path(__file__).resolve().parents[1]
    provenance = build(args.out.resolve(), repo_root, args.cache.resolve(),
                       args.conda_prefix.resolve())
    print(f"[portable] built: {args.out}")
    print(f"[portable] runtime: CPython {provenance['python_runtime']['version']}")
    print(f"[portable] vendored from conda-forge: "
          f"{len(provenance['conda_forge_vendored']['packages'])} packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

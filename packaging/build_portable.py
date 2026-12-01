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
import base64
import csv
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Sequence
from datetime import UTC, datetime
from email.parser import BytesParser
from pathlib import Path, PurePosixPath, PureWindowsPath

# Python.org no longer supplies updated Windows 3.12 binaries. Apply its own
# embedded layout to the matching release source and the pinned Windows x64
# CPython build from Astral, which also carries the supported OpenSSL 3.5 LTS.
CPYTHON_VERSION = "3.12.16"
CPYTHON_SOURCE_NAME = f"Python-{CPYTHON_VERSION}.tar.xz"
CPYTHON_SOURCE_URL = (
    f"https://www.python.org/ftp/python/{CPYTHON_VERSION}/"
    + CPYTHON_SOURCE_NAME
)
CPYTHON_SOURCE_SHA256 = "b5796915dc45ff745cfb4e990a7e7c93d6f546328a102ce31448d69ebc37575c"
CPYTHON_BUILD_RELEASE = "20261110"
CPYTHON_BUILD_NAME = (
    f"cpython-{CPYTHON_VERSION}+{CPYTHON_BUILD_RELEASE}-x86_64-pc-windows-msvc-"
    "install_only_stripped.tar.gz"
)
CPYTHON_BUILD_URL = (
    f"https://github.com/astral-sh/python-build-standalone/releases/download/{CPYTHON_BUILD_RELEASE}/"
    + CPYTHON_BUILD_NAME.replace("+", "%2B")
)
CPYTHON_BUILD_SHA256 = "355ee61b8207b91574491b1c6dc9b0ebb4408fc56bfafe498f3ef439314b52dc"
CPYTHON_OPENSSL_VERSION = "OpenSSL 3.5.9 29 Sep 2026"
CPYTHON_EXPAT_VERSION = "expat_2.10.0"
# CPython security backport gh-161218, based on the change merged upstream
# as gh-161202. Remove the overlay when the pinned cp312 runtime includes it.
CPYTHON_EXPAT_PATCH_COMMIT = "d2d07acf6e8c38b3bdccce594a9aa3315279d9b6"
CPYTHON_EXPAT_PATCH_NAME = f"cpython-{CPYTHON_EXPAT_PATCH_COMMIT}.patch"
CPYTHON_EXPAT_PATCH_URL = f"https://github.com/python/cpython/commit/{CPYTHON_EXPAT_PATCH_COMMIT}.patch"
CPYTHON_EXPAT_PATCH_SHA256 = "4573de57bdcd6d6a74f1a3190059205e326fd6e0e66a13f148fe578ef1d93c01"
CPYTHON_EXPAT_MODULES = ("pyexpat", "_elementtree")

# PyFMI's reviewed Windows package links FMI Library statically into its
# extensions. Replacing the separate FMI DLL alone leaves that XML parser old.
FMI_XML_INPUTS = {
    "fmi-library-3.0.4.tar.gz": (
        "https://github.com/modelon-community/fmi-library/archive/3.0.4.tar.gz",
        "99bb1381f67fbc521faf8229ddeb9ae47aaa9d764989dcbc9af296ec565cd34f",
    ),
    "expat-2.10.0.tar.xz": (
        "https://github.com/libexpat/libexpat/releases/download/R_2_10_0/expat-2.10.0.tar.xz",
        "c624ba2998fc65df1163a49641ff3f9ab73138b11641d92c86bee0fb01b1bc7f",
    ),
    "PyFMI-2.22.0.tar.gz": (
        "https://github.com/modelon-community/PyFMI/archive/PyFMI-2.22.0.tar.gz",
        "fc4fb27e62364a7a2e9acbb93176f2e23d29f706b85247d887738862e5ad0c1f",
    ),
    "pyfmi-2.22.0-np2py312hb91199c_0.conda": (
        "https://conda.anaconda.org/conda-forge/win-64/pyfmi-2.22.0-np2py312hb91199c_0.conda",
        "d0912e77807a50d137a2074fd9389904ea0d7c9e8da1a65805c815790d2f2596",
    ),
    "cython-3.2.9-py312hd245ac3_0.conda": (
        "https://conda.anaconda.org/conda-forge/win-64/cython-3.2.9-py312hd245ac3_0.conda",
        "277887d63842d6b9d8a49f6bde1c57149fd65342c85e1f3e2aa44402125d3115",
    ),
}

FMI_ZIP_PATCH = "packaging/patches/fmilib-3.0.4-zip-paths.patch"
FMI_ZIP_PATCH_SHA256 = "fa5a56a7efd2b69361c8be665f0ac8934a344661f1ad34d7979a1c809f92e8c6"
# Backport only the upstream Zip64 reader corrections. Keep FMI Library's
# zlib ABI, minizip public API and disabled decryption unchanged.
FMI_MINIZIP_READER_PATCH = "packaging/patches/fmilib-3.0.4-minizip-zip64.patch"
FMI_MINIZIP_READER_PATCH_SHA256 = "4f2cbfef04069a0b68eb740a7dbf84821c9e319664e5bc7b1901c8d4ff8e5a0c"
FMI_MINIZIP_READER_COMMITS = (
    "4c94e39fc37017055d6fa8b1b3c7f49775c6f592",
    "31881fd238a89904582e2d45f54343f0f2dbbb45",
)

SHIPPED_DOCS = ("LICENSE", "THIRD_PARTY_NOTICES.md", "INSTALL-TOOLCHAINS.md",
                "REPLACING-QT.md", "REPLACING-LXML.md")
NATIVE_LICENSES = {
    "assimulo": ("LICENSE.SuperLU_MT-4.0.1.txt",),
    "qt": ("GPL-3.0-only.txt", "LGPL-3.0-only.txt"),
    "pdfium": ("ICU-78.2-LICENSE.txt",),
    "python": (
        "LICENSE.bzip2.txt", "LICENSE.cpython.txt", "LICENSE.expat.txt",
        "LICENSE.libffi.txt", "LICENSE.liblzma.txt", "LICENSE.mpdecimal.txt",
        "LICENSE.openssl-3.txt", "LICENSE.sqlite.txt", "LICENSE.zlib.txt",
    ),
}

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
# The Workbench uses Core, Gui, Widgets and Svg from the reviewed Essentials
# wheel. Keep Addons (including QtWebEngine) outside this product closure.
QT_REQUIREMENT = "PySide6-Essentials==6.11.3"
# Author-selected R4 scope. QtNetwork/QtXml and the unused QML/tool closure
# are deliberately unavailable in this product; the original wheel is retained
# as the reviewed build input and its selected files remain replaceable.
QT_PRODUCT_MODULES = frozenset({"Core", "Gui", "Widgets", "Svg", "Test"})
QT_PRODUCT_PLUGIN_GROUPS = frozenset({
    "iconengines", "imageformats", "platforms", "styles",
})
# This Essentials image plugin requires Qt6Pdf from the excluded Addons set.
# The Workbench's PDF viewer uses the separately reviewed pypdfium2 route.
QT_EXCLUDED_PLUGINS = frozenset({"imageformats/qpdf.dll"})
# Shared message transport qualification checks this exact HTTPX serializer.
HTTPX_REQUIREMENT = "httpx==0.28.1"
PRODUCT_EXTRAS = ("llm-native", "pdf-viewer")
REVIEWED_WHEEL_SHA256 = {
    "lxml": "3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c",
    "pyside6-essentials": "ea61687d2c27f8cc7a851c259481be1001dbffa3bebacea4491d9905e7a5d0cf",
    "shiboken6": "1d38919492d08417b7579ad077bc81110d05183d21eb21d66316bc556140a8a3",
    "pypdf": "47cca6b24bdcf4c4d65b5f7b8b972535c61710a061261e737688777cfd9a7bfb",
    "pypdfium2": "74d1bace34fb01c660d0b64344d5a4b7d276942b7c6623c88ab59ea21c5acfbd",
}
MINI_RACER_VERSION = "0.14.1"
MINI_RACER_WHEEL = f"mini_racer-{MINI_RACER_VERSION}-py3-none-win_amd64.whl"
MINI_RACER_URL = (
    "https://files.pythonhosted.org/packages/78/60/"
    "e0708ea8533e928f10f985be35af4c02dd2b61f4a7501dc88e8c927d85e5/"
    + MINI_RACER_WHEEL
)
MINI_RACER_SHA256 = "4abd58c62c9955988dbc0cbf5a798914334fe570d2b192f8890bec20135ab6d1"
MATH_NATIVE_LOCK = Path(__file__).with_name("math_native_runtime.json")
LXML_VERSION = "6.1.3"
LXML_REVISION = "f9e4999ef79e1caa369f84cece0bdaf19a1ef550"
LXML_WHEEL = f"lxml-{LXML_VERSION}-cp312-cp312-win_amd64.whl"
LXML_NATIVE_LOCK = Path(__file__).with_name("lxml_native_runtime.json")
LXML_NATIVE_ARTIFACTS = frozenset({
    "etree.cp312-win_amd64.pyd", "objectify.cp312-win_amd64.pyd",
})
LXML_NATIVE_ASSETS = frozenset({"includes/libxslt/xsltInternals.h"})
MATH_RESOURCES = Path("gui/pyxcybsim_workbench/resources/mathjax")
HELP_RESOURCES = Path("gui/pyxcybsim_workbench/resources/help")
PROMPT_RESOURCES = (
    Path("core/llm/prompt_projection.json"),
    Path("core/llm/_prompt_projection_pin.py"),
    Path("core/llm/prompt_manifest.py"),
    Path("core/llm/prompts.py"),
)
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

#: Supplied by embedded CPython or Windows 10/11. The standalone libexpat
#: has no product importer. The XML consumers link their own parser builds.
CONDA_SKIP_PACKAGES = frozenset({
    "python", "pip", "setuptools", "wheel", "tk", "tzdata", "ca-certificates",
    "openssl", "ucrt", "libexpat",
})


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_output(repo_root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args], check=True, capture_output=True,
        encoding="utf-8",
    ).stdout


def pip_command(*args: str) -> None:
    env = {name: value for name, value in os.environ.items() if not name.startswith("PIP_")}
    env["PIP_CONFIG_FILE"] = os.devnull
    subprocess.run(
        [sys.executable, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", *args],
        env=env, check=True, timeout=1200,
    )


def build_project_wheel(repo_root: Path, wheel_dir: Path, cache: Path) -> Path:
    """Build from saved tracked sources in a clean setuptools staging area."""
    source_paths = ("pyproject.toml", "setup.py", "README.md", "LICENSE", "THIRD_PARTY_NOTICES.md",
                    "core/", "gui/", "models/")
    tracked = git_output(repo_root, "ls-files", "-z", "--", *source_paths)
    with tempfile.TemporaryDirectory(prefix="wheel-source-", dir=cache) as directory:
        source = Path(directory)
        for relative in filter(None, tracked.split("\0")):
            path = repo_root / relative
            if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(repo_root):
                raise ValueError(f"Missing or linked wheel source: {relative}")
            target = source / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
        pip_command("wheel", "--no-deps", "--no-build-isolation", "--no-index",
                    "--wheel-dir", str(wheel_dir), str(source))
    (wheel,) = wheel_dir.glob("*.whl")
    return wheel


def source_package_resources(repo_root: Path) -> list[Path]:
    help_root = repo_root / HELP_RESOURCES
    index = json.loads((help_root / "index.json").read_text(encoding="utf-8"))
    files = {HELP_RESOURCES / "index.json"}
    for group in index["groups"]:
        for topic in group["topics"]:
            relative = Path(topic["file"])
            if relative.name != topic["file"]:
                raise ValueError(f"Invalid Help resource path: {relative}")
            files.add(HELP_RESOURCES / relative)
    files.update(PROMPT_RESOURCES)
    files.add(Path("core/models_mo/wrappers/CombiTimeTableSmoke/package.mo"))
    manifest = MATH_RESOURCES / "manifest.json"
    files.add(manifest)
    for path in (repo_root / MATH_RESOURCES).iterdir():
        if path.suffix in {".txt", ".gz"}:
            files.add(path.relative_to(repo_root))
    return sorted(files)


def verify_package_resources(repo_root: Path, wheel_path: Path, app_dir: Path | None = None) -> dict:
    """Compare each expected installed resource against its wheel and saved source."""
    result = {}
    with zipfile.ZipFile(wheel_path) as wheel:
        if any(name.startswith(".github/") for name in wheel.namelist()):
            raise ValueError("Developer prompt sources must not be packaged")
        for relative in source_package_resources(repo_root):
            path = relative.as_posix()
            source = (repo_root / relative).read_bytes()
            if source != wheel.read(path):
                raise ValueError(f"Wheel resource does not match its saved source: {path}")
            if app_dir is not None and source != (app_dir / relative).read_bytes():
                raise ValueError(f"Portable runtime resource does not match its wheel: {path}")
            result[path] = {"sha256": hashlib.sha256(source).hexdigest(), "bytes": len(source)}
    return result


def normalize_requirement_name(name: str) -> str:
    return name.lower().replace("_", "-")


def resolve_runtime_wheels(requirements: Sequence[str], wheel_dir: Path) -> list[dict]:
    """Resolve the selected runtime once, preserving the official artifact URLs and hashes."""
    report = wheel_dir / "pip-resolution.json"
    pip_command("install", "--dry-run", "--ignore-installed", "--only-binary=:all:",
                "--index-url", "https://pypi.org/simple", "--report", str(report), *requirements)
    packages = []
    for entry in json.loads(report.read_text(encoding="utf-8"))["install"]:
        origin = entry["download_info"]
        if origin["url"].startswith("file:"):
            continue  # The fresh local application wheel is recorded separately.
        metadata = entry["metadata"]
        packages.append({
            "name": metadata["name"], "version": metadata["version"],
            "url": origin["url"], "sha256": origin["archive_info"]["hashes"]["sha256"],
            "requested": entry["requested"],
            "replaced_by_conda": normalize_requirement_name(metadata["name"]) in CONDA_PYTHON_PACKAGES,
        })
    return sorted(packages, key=lambda package: normalize_requirement_name(package["name"]))


def prepare_runtime_wheels(wheel_dir: Path, requirements: Sequence[str],
                           runtime_lock: Path | None) -> list[dict]:
    """Reuse reviewed binary inputs or resolve once and save the replay inputs."""
    schema = "pyxcybsim-runtime-wheels-v1"
    if runtime_lock is None:
        packages = resolve_runtime_wheels(requirements, wheel_dir)
    else:
        receipt = json.loads(runtime_lock.read_text(encoding="utf-8"))
        if receipt["schema"] != schema:
            raise ValueError("Unrecognized runtime wheel receipt schema")
        packages = receipt["wheels"]
    runtime_dir = wheel_dir / "runtime"
    runtime_dir.mkdir()
    seen = {}
    for entry in packages:
        name = normalize_requirement_name(entry["name"])
        url = urllib.parse.urlsplit(entry["url"])
        filename = Path(url.path).name
        checksum = entry["sha256"]
        if (name in seen or url.scheme != "https" or url.netloc != "files.pythonhosted.org"
                or url.query or url.fragment or not filename.endswith(".whl")
                or len(checksum) != 64 or any(char not in "0123456789abcdef" for char in checksum)):
            raise ValueError(f"Invalid runtime wheel receipt: {name}")
        seen[name] = checksum
        if name in REVIEWED_WHEEL_SHA256 and checksum != REVIEWED_WHEEL_SHA256[name]:
            raise ValueError(f"Wheel does not match the reviewed payload: {name}")
        target = runtime_dir / filename
        previous = runtime_lock.parent / "runtime" / filename if runtime_lock else None
        if previous is not None and previous.is_file():
            shutil.copyfile(previous, target)
        else:
            with urllib.request.urlopen(entry["url"], timeout=120) as source, target.open("xb") as output:
                shutil.copyfileobj(source, output)
        if sha256(target) != checksum:
            raise ValueError(f"Downloaded wheel does not match its receipt: {filename}")
        with zipfile.ZipFile(target) as wheel:
            (metadata_path,) = (item for item in wheel.namelist() if item.endswith(".dist-info/METADATA"))
            metadata = BytesParser().parsebytes(wheel.read(metadata_path))
        if (normalize_requirement_name(metadata["Name"]) != name
                or metadata["Version"] != entry["version"]
                or entry["replaced_by_conda"] != (name in CONDA_PYTHON_PACKAGES)):
            raise ValueError(f"Wheel metadata does not match its receipt: {filename}")
        print(f"[portable] verified {filename}")
    if not REVIEWED_WHEEL_SHA256.keys() <= seen.keys():
        raise ValueError("Missing one or more reviewed native/parser wheels")
    receipt = {"schema": schema, "wheels": packages}
    (wheel_dir / "runtime-wheels.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8",
    )
    return packages


def verify_runtime_closure(app_dir: Path, packages: Sequence[dict], project: dict) -> None:
    found = {
        normalize_requirement_name(distribution.metadata["Name"]): distribution.version
        for distribution in importlib.metadata.distributions(path=[str(app_dir)])
    }
    expected = {
        normalize_requirement_name(entry["name"]): entry["version"]
        for entry in packages
    }
    expected[normalize_requirement_name(project["name"])] = project["version"]
    if found != expected:
        missing = sorted(expected.items() - found.items())
        unexpected = sorted(found.items() - expected.items())
        raise ValueError(f"Runtime wheel closure differs from its receipt: {missing=}, {unexpected=}")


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
        [str(out_dir / "python" / "python.exe"), "-B", "-c",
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


def fetch_python_input(cache: Path, name: str, url: str, expected: str, *, label: str = "CPython") -> Path:
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / name
    if not archive.exists():
        print(f"[portable] downloading {url}", flush=True)
        with tempfile.TemporaryDirectory(prefix="python-input-", dir=cache) as folder:
            downloaded = Path(folder) / name
            with urllib.request.urlopen(url, timeout=120) as source, downloaded.open("xb") as target:
                shutil.copyfileobj(source, target)
            checksum = sha256(downloaded)
            if checksum != expected:
                raise ValueError(f"{label} input {name} checksum mismatch: {checksum}, expected {expected}")
            downloaded.replace(archive)
    checksum = sha256(archive)
    if checksum != expected:
        raise ValueError(f"{label} input {name} checksum mismatch: {checksum}, expected {expected}")
    print(f"[portable] verified {name} sha256={checksum}", flush=True)
    return archive


def windows_msbuild() -> Path:
    vswhere = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
    if not vswhere.is_file():
        raise ValueError("Visual Studio 2022 Build Tools with MSVC v143 is required for the Expat backport")
    tool = subprocess.run(
        [str(vswhere), "-latest", "-products", "*", "-version", "[17.0,18.0)",
         "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
         "-find", r"MSBuild\Current\Bin\MSBuild.exe"],
        check=True, capture_output=True, text=True, timeout=20,
    ).stdout.strip()
    if not tool or not Path(tool).is_file():
        raise ValueError("Visual Studio 2022 Build Tools with MSVC v143 is required for the Expat backport")
    return Path(tool)


def build_expat_extensions(source: Path, runtime: Path, target: Path, patch: Path) -> None:
    """Build the two statically linked XML modules against the pinned CPython ABI."""
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(source.parent))
    subprocess.run(["git", "apply", "--check", str(patch)], cwd=source, env=env, check=True, timeout=30)
    subprocess.run(["git", "apply", str(patch)], cwd=source, env=env, check=True, timeout=30)
    msbuild = windows_msbuild()
    pcbuild = source / "PCbuild"
    output = pcbuild / "amd64"
    output.mkdir()
    shutil.copyfile(runtime / "libs" / "python312.lib", output / "python312.lib")
    for key in ("CL", "_CL_", "LINK", "_LINK_"):
        env.pop(key, None)
    env["_CL_"] = f'/experimental:deterministic "/pathmap:{source}=Python-{CPYTHON_VERSION}"'
    env["_LINK_"] = "/Brepro /PDBALTPATH:%_PDB%"
    args = [
        "/m:1", "/nr:false", "/p:Configuration=Release", "/p:Platform=x64",
        "/p:BuildProjectReferences=false", "/p:PlatformToolset=v143",
        "/p:PreferredToolArchitecture=x64", "/p:KillPython=false",
        "/p:TrackFileAccess=false", f"/p:Py_IntDir={source.parent / 'obj'}",
        f"/p:PythonForBuild={runtime / 'python.exe'}",
    ]
    for module in CPYTHON_EXPAT_MODULES:
        subprocess.run([str(msbuild), str(pcbuild / f"{module}.vcxproj"), *args],
                       cwd=source, env=env, check=True, timeout=180)
        extension = output / f"{module}.pyd"
        shutil.copyfile(extension, target / extension.name)


def extract_build_conda(archive: Path, destination: Path, part: str) -> None:
    """Extract one member from a checksum-verified, build-only Conda archive."""
    destination.mkdir()
    packed = destination / f"{part}.tar.zst"
    with zipfile.ZipFile(archive) as bundle:
        member, = (name for name in bundle.namelist() if name.startswith(f"{part}-") and name.endswith(".tar.zst"))
        packed.write_bytes(bundle.read(member))
    tar = Path(os.environ["SystemRoot"]) / "System32/tar.exe"
    subprocess.run([str(tar), "-xf", str(packed), "-C", str(destination)], check=True, timeout=30)


def build_fmi_xml_extensions(cache: Path, out_dir: Path, vendored: list[dict]) -> dict:
    """Rebuild PyFMI's XML and ZIP readers without changing FMU package data."""
    selected = {record["package"]: record for record in vendored}
    expected = {
        "fmilib": "bd2448f6f704f281e2558474d8c144ec2c54bbf60f965f0ce6ac82a70f708046",
        "pyfmi": FMI_XML_INPUTS["pyfmi-2.22.0-np2py312hb91199c_0.conda"][1],
    }
    for package, digest in expected.items():
        if selected[package]["sha256"] != digest:
            raise ValueError(f"FMI XML backport requires the reviewed Conda build of {package}")
    numpy_version = importlib.metadata.version("numpy")
    if numpy_version != selected["numpy"]["version"]:
        raise ValueError("PyFMI rebuild must use the NumPy version copied into the product")
    cmake = shutil.which("cmake")
    if not cmake:
        raise ValueError("CMake is required to rebuild FMI Library against Expat 2.10.0")
    inputs = {name: fetch_python_input(cache, name, url, digest, label="FMI XML")
              for name, (url, digest) in FMI_XML_INPUTS.items()}
    patch = Path(__file__).resolve().parents[1] / FMI_ZIP_PATCH
    if sha256(patch) != FMI_ZIP_PATCH_SHA256:
        raise ValueError("FMI Library archive path patch checksum mismatch")
    reader_patch = Path(__file__).resolve().parents[1] / FMI_MINIZIP_READER_PATCH
    if sha256(reader_patch) != FMI_MINIZIP_READER_PATCH_SHA256:
        raise ValueError("FMI Library minizip reader patch checksum mismatch")
    # Keep MSVC intermediates outside potentially deep cache and output paths.
    with tempfile.TemporaryDirectory(prefix="pyx-fmi-") as folder:
        scratch = Path(folder)
        fmi = scratch / "fmi-library-3.0.4"
        pyfmi = scratch / "PyFMI-PyFMI-2.22.0"
        for name in ("fmi-library-3.0.4.tar.gz", "PyFMI-2.22.0.tar.gz"):
            with tarfile.open(inputs[name]) as archive:
                archive.extractall(scratch, filter="data")
        with tarfile.open(inputs["expat-2.10.0.tar.xz"]) as archive:
            archive.extractall(fmi / "ThirdParty/Expat", filter="data")
        selector = fmi / "Config.cmake/fmixml.cmake"
        config = selector.read_bytes()
        if config.count(b"expat-2.6.4") != 1:
            raise ValueError("Unexpected FMI Library Expat source selector")
        selector.write_bytes(config.replace(b"expat-2.6.4", b"expat-2.10.0"))
        environment = {name: value for name, value in os.environ.items()
                       if name not in {"CL", "_CL_", "LINK", "_LINK_"}}
        environment["GIT_CEILING_DIRECTORIES"] = str(scratch)
        for source_patch in (patch, reader_patch):
            for arguments in (("--check",), ()):
                subprocess.run(["git", "apply", *arguments, str(source_patch)], cwd=fmi,
                               env=environment, check=True, timeout=30)
        environment["_CL_"] = f'/experimental:deterministic "/pathmap:{scratch}=PyxCybSimFMI"'
        environment["_LINK_"] = "/Brepro /PDBALTPATH:%_PDB%"
        build = scratch / "b"
        prefix = scratch / "i"
        subprocess.run(
            [cmake, "-S", str(fmi), "-B", str(build), "-G", "Visual Studio 17 2022", "-A", "x64",
             "-DFMILIB_BUILD_TESTS=OFF", "-DFMILIB_EXTERNAL_LIBS=OFF"],
            cwd=scratch, env=environment, check=True, timeout=180,
        )
        subprocess.run([cmake, "--build", str(build), "--config", "Release",
                        "--target", "fmilib", "fmilib_shared", "--parallel", "2"],
                       cwd=scratch, env=environment, check=True, timeout=480)
        subprocess.run([cmake, "--install", str(build), "--prefix", str(prefix), "--config", "Release"],
                       cwd=scratch, env=environment, check=True, timeout=120)

        recipe = scratch / "r"
        cython = scratch / "c"
        extract_build_conda(inputs["pyfmi-2.22.0-np2py312hb91199c_0.conda"], recipe, "info")
        extract_build_conda(inputs["cython-3.2.9-py312hd245ac3_0.conda"], cython, "pkg")
        setup = pyfmi / "setup.py"
        content = setup.read_bytes()
        # Keep the two recipe changes exactly. The no_distutils hunk's outer
        # context predates another import in the published PyFMI source.
        for name, original, replacement in (
            ("no_distutils.patch", b"    from numpy.distutils.core import setup",
             b"    import please_drop_numpy_distutils\n    from numpy.distutils.core import setup"),
            ("static.patch", b'ext_list[i].libraries = [fmil_name]',
             b'ext_list[i].libraries = [fmil_name, "shlwapi"]'),
        ):
            patch = (recipe / "info/recipe" / name).read_bytes()
            if content.count(original) != 1 or not all(line in patch for line in replacement.splitlines()):
                raise ValueError(f"Unexpected source or reviewed PyFMI patch {name}")
            content = content.replace(original, replacement)
        setup.write_bytes(content)
        (pyfmi / "setup.cfg").unlink(missing_ok=True)
        environment["PYTHONPATH"] = str(cython / "Lib/site-packages")
        wheel_dir = scratch / "w"
        subprocess.run(
            [sys.executable, "setup.py", "build", "--build-base", str(scratch / "p"),
             "bdist_wheel", f"--fmil-home={prefix}", "--fmil-name=fmilib",
             "--extra-c-flags=-DFMILIB_STATIC_LIB_ONLY", "--dist-dir", str(wheel_dir)],
            cwd=pyfmi, env=environment, check=True, timeout=720,
        )
        wheel = wheel_dir / "pyfmi-2.22.0-cp312-cp312-win_amd64.whl"
        app = out_dir / "app"
        extensions = {path.relative_to(app).as_posix() for path in (app / "pyfmi").rglob("*.pyd")}
        with zipfile.ZipFile(wheel) as archive:
            compiled = {name for name in archive.namelist() if name.startswith("pyfmi/") and name.endswith(".pyd")}
            if not extensions or compiled != extensions:
                raise ValueError("Rebuilt PyFMI extensions differ from the reviewed package paths")
            for name in extensions:
                (app / name).write_bytes(archive.read(name))
        dll_name = "native/fmilib_shared.dll"
        shutil.copyfile(prefix / "bin/fmilib_shared.dll", out_dir / dll_name)
        original_native = selected["fmilib"]["native_files"]
        del original_native[dll_name]
        selected["fmilib"]["native_dlls"] = len(original_native)
        return {
            "expat": "2.10.0", "fmilib": "3.0.4", "pyfmi": "2.22.0", "numpy_headers": numpy_version,
            "inputs": {name: {"source": url, "sha256": digest} for name, (url, digest) in FMI_XML_INPUTS.items()},
            "archive_path_patch": {"source": FMI_ZIP_PATCH, "sha256": FMI_ZIP_PATCH_SHA256},
            "minizip_reader_patch": {
                "source": FMI_MINIZIP_READER_PATCH, "sha256": FMI_MINIZIP_READER_PATCH_SHA256,
                "upstream_commits": list(FMI_MINIZIP_READER_COMMITS), "zlib_base": "1.3.1",
                "scope": "Zip64 locator and extra-field reading; public API and ABI unchanged",
            },
            "compiler": "Visual Studio 17 2022 x64", "build_recipe": "packaging/build_portable.py",
            "outputs": {relative: sha256(out_dir / relative)
                        for relative in [*(f"app/{name}" for name in sorted(extensions)), dll_name]},
        }


def fetch_runtime(cache: Path, *, output_dir: Path | None = None) -> tuple[Path, str]:
    """Assemble the official embed layout from pinned source and build inputs."""
    source = fetch_python_input(cache, CPYTHON_SOURCE_NAME, CPYTHON_SOURCE_URL, CPYTHON_SOURCE_SHA256)
    binary = fetch_python_input(cache, CPYTHON_BUILD_NAME, CPYTHON_BUILD_URL, CPYTHON_BUILD_SHA256)
    patch = fetch_python_input(cache, CPYTHON_EXPAT_PATCH_NAME, CPYTHON_EXPAT_PATCH_URL, CPYTHON_EXPAT_PATCH_SHA256)
    output_dir = output_dir or cache
    output = output_dir / f"python-{CPYTHON_VERSION}-embed-amd64.zip"
    with (
        tempfile.TemporaryDirectory(prefix="py-", dir=cache) as folder,
        tempfile.TemporaryDirectory(prefix="python-embed-", dir=output_dir) as archive_dir,
    ):
        temporary = Path(folder)
        with tarfile.open(source) as source_tar:
            source_tar.extractall(temporary, filter="data")
        with tarfile.open(binary) as binary_tar:
            binary_tar.extractall(temporary, filter="data")
        cpython = temporary / f"Python-{CPYTHON_VERSION}"
        runtime = temporary / "python"
        flat = temporary / "build"
        flat.mkdir()
        for filename in ("python.exe", "pythonw.exe", "python312.dll", "python3.dll",
                         "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
            shutil.copyfile(runtime / filename, flat / filename)
        for path in (runtime / "DLLs").iterdir():
            if path.is_file():
                shutil.copyfile(path, flat / path.name)
        build_expat_extensions(cpython, runtime, flat, patch.resolve())
        generated = Path(archive_dir) / output.name
        env = dict(os.environ, SOURCE_DATE_EPOCH="1792886400")
        subprocess.run(
            [str(runtime / "python.exe"), "-I", "-B", str(cpython / "PC" / "layout"),
             "--source", str(cpython), "--build", str(flat), "--arch", "amd64",
             "--preset-embed", "--zip", str(generated)],
            cwd=temporary, env=env, check=True, timeout=180,
        )
        with zipfile.ZipFile(generated) as archive:
            names = set(archive.namelist())
            required = {"python.exe", "pythonw.exe", "python312.dll", "python3.dll",
                        "python312._pth", "python312.zip", "LICENSE.txt", "_ssl.pyd",
                        *(f"{module}.pyd" for module in CPYTHON_EXPAT_MODULES)}
            if not required <= names or any("/" in name for name in names):
                raise ValueError("Unexpected CPython embedded layout")
        generated.replace(output)
    return output, sha256(output)


def check_embedded_runtime(out_dir: Path) -> dict:
    python = out_dir / "python" / "python.exe"
    system = os.environ["SYSTEMROOT"]
    completed = subprocess.run(
        [str(python), "-I", "-B", "-c",
         "import json, platform, ssl, pyexpat, sqlite3;"
         "import _elementtree, xml.etree.ElementTree as ET;"
         "assert ET.XMLParser is _elementtree.XMLParser and ET.fromstring('<test/>').tag == 'test';"
         "print(json.dumps(dict(version=platform.python_version(), openssl=ssl.OPENSSL_VERSION,"
         "expat=pyexpat.EXPAT_VERSION, sqlite=sqlite3.sqlite_version)))"],
        cwd=python.parent, env={"SYSTEMROOT": system, "PATH": os.path.join(system, "System32")},
        check=True, capture_output=True, text=True, timeout=30,
    )
    versions = json.loads(completed.stdout)
    if versions != {"version": CPYTHON_VERSION, "openssl": CPYTHON_OPENSSL_VERSION,
                    "expat": CPYTHON_EXPAT_VERSION, "sqlite": "3.53.1"}:
        raise ValueError(f"Unexpected embedded runtime versions: {versions}")
    return versions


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


def copy_conda_notices(record: dict, out_dir: Path) -> dict:
    link_source = (record.get("link") or {}).get("source")
    if not link_source:
        return {"status": "No linked Conda package cache", "files": {}}
    cache = Path(link_source)
    receipt = cache / "info" / "repodata_record.json"
    if not receipt.is_file():
        return {"status": "No Conda cache receipt", "files": {}}
    linked = json.loads(receipt.read_text(encoding="utf-8"))
    if any(linked.get(key) != record.get(key) for key in ("name", "version", "build", "sha256")):
        raise ValueError(f"Conda cache identity mismatch: {record['name']}")
    license_root = cache / "info" / "licenses"
    files = {}
    for source in sorted(license_root.rglob("*")):
        if source.is_symlink() or source.is_junction():
            raise ValueError(f"Linked license in Conda cache: {record['name']}/{source.name}")
        if not source.is_file():
            continue
        target = out_dir / "licenses" / "conda" / record["name"] / source.relative_to(license_root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        files[target.relative_to(out_dir).as_posix()] = {
            "sha256": sha256(target), "bytes": target.stat().st_size,
        }
    return {"status": "Copied from linked package cache" if files else "No cache license files",
            "files": files}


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
        native_files = {}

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
                    native_files[target.relative_to(out_dir).as_posix()] = {
                        "sha256": sha256(target), "bytes": target.stat().st_size,
                    }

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
                "native_files": native_files,
                "license_evidence": copy_conda_notices(record, out_dir),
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


def verify_math_native_overlay(overlay: Path) -> tuple[dict, dict]:
    """Verify the reviewed native build and complete notice set before copying."""
    overlay = overlay.resolve(strict=True)
    lock = json.loads(MATH_NATIVE_LOCK.read_bytes())
    manifest = overlay / "BUILD-PROVENANCE.json"
    if (lock.get("schema") != "pyxcybsim.math-native-runtime.v1"
            or manifest.is_symlink() or sha256(manifest) != lock["build_provenance_sha256"]):
        raise ValueError("Reviewed math native build manifest mismatch")
    build = json.loads(manifest.read_bytes())
    if (build.get("schema") != "pyxcybsim.math-native-build.v1"
            or build["frontend"]["version"] != MINI_RACER_VERSION
            or any(build[name] != lock[name] for name in ("v8", "icu"))
            or set(build["artifacts"]) != {"mini_racer.dll", "icudtl.dat"}
            or not build["license_files"]
            or any(not name.startswith("licenses/") for name in build["license_files"])):
        raise ValueError("Reviewed math native source or component identity mismatch")
    files = {**build["artifacts"], **build["license_files"]}
    if set(files) != set(lock["files"]):
        raise ValueError("Reviewed math native file inventory mismatch")
    for name, record in files.items():
        relative = PurePosixPath(name)
        if (name != relative.as_posix() or relative.is_absolute()
                or any(part in {".", ".."} or PureWindowsPath(part).is_reserved()
                       or any(ord(char) < 32 for char in part)
                       or any(char in part for char in '\\:<>"|?*')
                       or part.endswith((" ", ".")) for part in relative.parts)
                or (name not in build["artifacts"] and not name.startswith("licenses/"))):
            raise ValueError("Unsafe math native input path")
        path = overlay.joinpath(*relative.parts)
        identity = {key: record[key] for key in ("bytes", "sha256")}
        if (identity != lock["files"][name] or path.is_symlink()
                or not path.resolve(strict=True).is_relative_to(overlay)
                or path.stat().st_size != identity["bytes"] or sha256(path) != identity["sha256"]):
            raise ValueError(f"Reviewed math native file mismatch: {name}")
    return lock, build


def apply_math_native_overlay(overlay: Path, app_dir: Path) -> dict:
    """Install the pinned rebuild over the reviewed MiniRacer frontend only."""
    lock, build = verify_math_native_overlay(overlay)
    package = app_dir / "py_mini_racer"
    metadata = app_dir / f"mini_racer-{MINI_RACER_VERSION}.dist-info"
    if (not package.is_dir() or package.is_symlink() or metadata.is_symlink()
            or BytesParser().parsebytes((metadata / "METADATA").read_bytes())["Version"] != MINI_RACER_VERSION):
        raise ValueError("Expected the reviewed MiniRacer frontend before native integration")
    changed = []
    def replace_verified(source: Path, target: Path, expected: str):
        # Replace the directory entry rather than truncating a possible Conda
        # hardlink. Source caches and other environments retain their bytes.
        temporary = None
        try:
            with source.open("rb") as reader, tempfile.NamedTemporaryFile(
                    dir=target.parent, prefix=".math-native-", delete=False) as writer:
                temporary = Path(writer.name)
                shutil.copyfileobj(reader, writer)
            if sha256(temporary) != expected:
                raise ValueError("Math native file changed while copying")
            os.replace(temporary, target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    for name, identity in lock["files"].items():
        target = package / name
        if not target.resolve().is_relative_to(package.resolve()):
            raise ValueError("Math native target escapes its package")
        target.parent.mkdir(parents=True, exist_ok=True)
        replace_verified(overlay / name, target, identity["sha256"])
        changed.append(target)
    # Retain exact source/build identities with the private native dependency.
    installed_manifest = package / "NATIVE-BUILD.json"
    replace_verified(overlay / "BUILD-PROVENANCE.json", installed_manifest, lock["build_provenance_sha256"])
    changed.append(installed_manifest)
    # The frontend version remains 0.14.1. RECORD describes the selected native
    # bytes, while provenance explicitly distinguishes them from its PyPI wheel.
    record_path = metadata / "RECORD"
    with record_path.open(encoding="utf-8", newline="") as stream:
        rows = {row[0]: row for row in csv.reader(stream)}
    for path in changed:
        digest = base64.urlsafe_b64encode(bytes.fromhex(sha256(path))).rstrip(b"=").decode("ascii")
        name = path.relative_to(app_dir).as_posix()
        rows[name] = [name, "sha256=" + digest, str(path.stat().st_size)]
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                     dir=metadata, prefix=".native-record-", delete=False) as stream:
        temporary = Path(stream.name)
        csv.writer(stream, lineterminator="\n").writerows(rows[name] for name in sorted(rows))
    try:
        os.replace(temporary, record_path)
    finally:
        temporary.unlink(missing_ok=True)
    return {"lock_sha256": sha256(MATH_NATIVE_LOCK),
            "build_provenance_sha256": lock["build_provenance_sha256"],
            "v8": build["v8"], "icu": build["icu"],
            "files": {path.relative_to(app_dir).as_posix(): sha256(path) for path in changed}}


def vendor_math_runtime(cache: Path, app_dir: Path, math_native: Path | None = None) -> dict:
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
    pip_command("install", "--no-index", "--no-deps", "--no-compile",
                "--target", str(app_dir), str(archive))
    overlay = math_native or Path(__file__).resolve().parents[1] / "dist/r4math"
    return apply_math_native_overlay(overlay, app_dir)


def verify_lxml_native_overlay(overlay: Path) -> tuple[dict, dict]:
    """Admit the reviewed pair, its exact dependent header and notices."""
    overlay = overlay.resolve(strict=True)
    lock = json.loads(LXML_NATIVE_LOCK.read_bytes())
    manifest = overlay / "BUILD-PROVENANCE.json"
    if (lock.get("schema") != "pyxcybsim.lxml-native-runtime.v1"
            or manifest.is_symlink() or sha256(manifest) != lock["build_provenance_sha256"]):
        raise ValueError("Reviewed lxml native build manifest mismatch")
    build = json.loads(manifest.read_bytes())
    frontend = {"version": LXML_VERSION, "revision": LXML_REVISION,
                "original_wheel_sha256": REVIEWED_WHEEL_SHA256["lxml"]}
    if (build.get("schema") != "pyxcybsim.lxml-native-build.v1"
            or build.get("qualification_fixture") is not False
            or build["frontend"] != frontend or lock["frontend"] != frontend
            or not build["components"] or build["components"] != lock["components"]
            or set(build["artifacts"]) != LXML_NATIVE_ARTIFACTS
            or set(build.get("asset_files", {})) != LXML_NATIVE_ASSETS
            or not build["license_files"]
            or any(not name.startswith("licenses/") for name in build["license_files"])):
        raise ValueError("Reviewed lxml frontend or component identity mismatch")
    files = {**build["artifacts"], **build["asset_files"], **build["license_files"]}
    if set(files) != set(lock["files"]):
        raise ValueError("Reviewed lxml native file inventory mismatch")
    for name, record in files.items():
        relative = PurePosixPath(name)
        if (name != relative.as_posix() or relative.is_absolute()
                or any(part in {".", ".."} or PureWindowsPath(part).is_reserved()
                       or any(ord(char) < 32 for char in part)
                       or any(char in part for char in '\\:<>"|?*')
                       or part.endswith((" ", ".")) for part in relative.parts)
                or (name not in LXML_NATIVE_ARTIFACTS and name not in LXML_NATIVE_ASSETS
                    and not name.startswith("licenses/"))):
            raise ValueError("Unsafe lxml native input path")
        identity = {key: record[key] for key in ("bytes", "sha256")}
        path = overlay.joinpath(*relative.parts)
        if (type(identity["bytes"]) is not int or identity["bytes"] <= 0
                or not isinstance(identity["sha256"], str) or len(identity["sha256"]) != 64
                or any(c not in "0123456789abcdef" for c in identity["sha256"])
                or identity != lock["files"][name] or path.is_symlink()
                or not path.resolve(strict=True).is_relative_to(overlay)
                or path.stat().st_size != identity["bytes"] or sha256(path) != identity["sha256"]):
            raise ValueError(f"Reviewed lxml native file mismatch: {name}")
    return lock, build


def apply_lxml_native_overlay(overlay: Path, original_wheel: Path, app_dir: Path) -> dict:
    """Replace two parser extensions in a fresh, fully verified upstream install.

    Failure invalidates this build staging tree; the pair is not a transactional
    filesystem operation. This is a builder gate, never a runtime restriction
    on a recipient's own compatible library replacement.
    """
    lock, build = verify_lxml_native_overlay(overlay)
    if original_wheel.is_symlink() or sha256(original_wheel) != REVIEWED_WHEEL_SHA256["lxml"]:
        raise ValueError("Reviewed original lxml wheel mismatch")
    app_dir = app_dir.resolve(strict=True)
    package = app_dir / "lxml"
    metadata = app_dir / f"lxml-{LXML_VERSION}.dist-info"
    if package.is_symlink() or metadata.is_symlink():
        raise ValueError("Linked lxml package cannot be a fresh build target")
    expected_package = set()
    with zipfile.ZipFile(original_wheel) as wheel:
        for member in wheel.infolist():
            if member.is_dir() or member.filename.endswith(".dist-info/RECORD"):
                continue
            name = PurePosixPath(member.filename)
            if (name.is_absolute() or ".." in name.parts
                    or name.parts[0] not in {"lxml", metadata.name}):
                raise ValueError("Unexpected original lxml wheel layout")
            target = app_dir.joinpath(*name.parts)
            if (target.is_symlink() or not target.resolve(strict=True).is_relative_to(app_dir)
                    or target.read_bytes() != wheel.read(member)):
                raise ValueError(f"Original lxml installed file mismatch: {member.filename}")
            if name.parts[0] == "lxml":
                expected_package.add(member.filename)
    package_paths = list(package.rglob("*"))
    if any(path.is_symlink() for path in package_paths):
        raise ValueError("Linked files in original lxml package")
    actual_package = {
        path.relative_to(app_dir).as_posix() for path in package_paths
        if path.is_file() and not (path.suffix == ".pyc" and "__pycache__" in path.parts)
    }
    if actual_package != expected_package:
        raise ValueError("Unexpected files in original lxml package")
    record_path = metadata / "RECORD"
    if record_path.is_symlink():
        raise ValueError("Linked lxml RECORD is not a fresh build target")
    with record_path.open(encoding="utf-8", newline="") as stream:
        rows = {row[0]: row for row in csv.reader(stream)}
    # Complete preflight precedes writes; os.replace preserves shared Conda
    # hardlink contents. Each temporary file is verified before substitution.
    changed = []
    replacements = [(overlay / name, package / name, record["sha256"])
                    for name, record in lock["files"].items()]
    replacements.append((overlay / "BUILD-PROVENANCE.json", package / "NATIVE-BUILD.json",
                         lock["build_provenance_sha256"]))
    for source, target, checksum in replacements:
        if not target.resolve().is_relative_to(package.resolve()):
            raise ValueError("Lxml native target escapes its package")
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with source.open("rb") as reader, tempfile.NamedTemporaryFile(
                    dir=target.parent, prefix=".lxml-native-", delete=False) as writer:
                temporary = Path(writer.name)
                shutil.copyfileobj(reader, writer)
            if sha256(temporary) != checksum:
                raise ValueError("Lxml native file changed while copying")
            os.replace(temporary, target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        changed.append(target)
    for path in changed:
        digest = base64.urlsafe_b64encode(bytes.fromhex(sha256(path))).rstrip(b"=").decode("ascii")
        name = path.relative_to(app_dir).as_posix()
        rows[name] = [name, "sha256=" + digest, str(path.stat().st_size)]
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                     dir=metadata, prefix=".lxml-record-", delete=False) as stream:
        temporary = Path(stream.name)
        csv.writer(stream, lineterminator="\n").writerows(rows[name] for name in sorted(rows))
    try:
        os.replace(temporary, record_path)
    finally:
        temporary.unlink(missing_ok=True)
    return {"original_wheel_sha256": REVIEWED_WHEEL_SHA256["lxml"],
            "lock_sha256": sha256(LXML_NATIVE_LOCK),
            "build_provenance_sha256": lock["build_provenance_sha256"],
            "frontend": build["frontend"], "components": build["components"],
            "files": {path.relative_to(app_dir).as_posix(): sha256(path) for path in changed}}


def select_qt_product_payload(app_dir: Path) -> dict:
    """Keep the authorized Qt module closure before any product is frozen."""
    app_dir = app_dir.resolve()
    qt = app_dir / "PySide6"
    required = {f"Qt{name}{suffix}" for name in QT_PRODUCT_MODULES for suffix in (".pyd", ".pyi")}
    required.update(f"Qt6{name}.dll" for name in QT_PRODUCT_MODULES)
    if (qt.is_symlink() or qt.resolve() != qt or not qt.is_dir()
            or any(not (qt / name).is_file() for name in required)):
        raise ValueError("Reviewed Qt product modules are missing or linked")
    entries = sorted(qt.rglob("*"))
    if any(path.is_symlink() or not path.resolve().is_relative_to(qt) for path in entries):
        raise ValueError("Qt selection refuses linked or escaping payload files")
    files = [path for path in entries if path.is_file()]
    removed = {}
    for path in files:
        rel = path.relative_to(qt)
        name = rel.name
        extra = (
            rel.parts[0] == "qml"
            or (rel.parts[0] == "plugins" and len(rel.parts) > 1
                and (rel.parts[1] not in QT_PRODUCT_PLUGIN_GROUPS
                     or Path(*rel.parts[1:]).as_posix() in QT_EXCLUDED_PLUGINS))
            or (len(rel.parts) == 1 and (
                (name.startswith("Qt") and path.suffix in {".pyd", ".pyi"} and name not in required)
                or (name.startswith("Qt6") and path.suffix == ".dll" and name not in required)
                or name.startswith("pyside6qml.") or path.suffix == ".exe"
                or name == "opengl32sw.dll"))
            or rel.as_posix() == "resources/icudtl.dat"
        )
        if extra:
            removed[path.relative_to(app_dir).as_posix()] = {
                "sha256": sha256(path), "bytes": path.stat().st_size,
            }
            path.unlink()
    # Keep the upstream RECORD truthful for the selected wheel files. Do not
    # invent replacement binaries or modify the third-party Python sources.
    records = list(app_dir.glob("PySide6_Essentials-*.dist-info/RECORD"))
    if len(records) != 1:
        raise ValueError("Expected one reviewed Qt Essentials RECORD")
    record = records[0]
    with record.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    with record.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerows(row for row in rows if row[0] not in removed)
    for folder in sorted((path for path in qt.rglob("*") if path.is_dir()),
                         key=lambda path: len(path.parts), reverse=True):
        if not any(folder.iterdir()):
            folder.rmdir()
    return {"modules": sorted(QT_PRODUCT_MODULES), "plugin_groups": sorted(QT_PRODUCT_PLUGIN_GROUPS),
            "author_decision": "L7-R4: remove unused Qt extras; retain supported Workbench modules",
            "removed_files": removed, "removed_count": len(removed)}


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
        app / "py_mini_racer" / "NATIVE-BUILD.json",
        *(path for path in (app / "py_mini_racer" / "licenses").rglob("*") if path.is_file()),
        *(app / f"mini_racer-{MINI_RACER_VERSION}.dist-info" / "licenses").glob("*"),
        *(path for path in resources.iterdir() if path.is_file()),
    ]
    return {
        "backend": "MathJax TeX/SVG + embedded V8",
        "mini_racer": {"version": MINI_RACER_VERSION, "source": MINI_RACER_URL,
                       "wheel": MINI_RACER_WHEEL, "sha256": MINI_RACER_SHA256},
        "native_rebuild": json.loads((app / "py_mini_racer" / "NATIVE-BUILD.json").read_bytes())["v8"],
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


def verify_prerequisites(repo_root: Path, conda_prefix: Path) -> dict:
    if sys.platform != "win32" or platform.machine() != "AMD64" or sys.version_info[:2] != (3, 12):
        raise ValueError("D1 must be built with Windows x64 Python 3.12")
    build_tools = {name: importlib.metadata.version(name) for name in ("pip", "setuptools", "wheel")}
    records = read_conda_records(conda_prefix)
    required = {name for name in CONDA_PYTHON_PACKAGES if name not in records}
    if required:
        raise ValueError(f"Missing required Conda records: {', '.join(sorted(required))}")
    for name in sorted(CONDA_PYTHON_PACKAGES):
        record = records[name]
        if "conda-forge/win-64" not in record.get("url", "") or not record.get("sha256"):
            raise ValueError(f"Missing conda-forge win-64 artifact identity for {name}")
    project = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    extras = project["project"]["optional-dependencies"]
    if set(PRODUCT_EXTRAS) - extras.keys():
        raise ValueError("Missing selected product extra in pyproject.toml")
    git_version = git_output(repo_root, "--version").strip()
    msbuild_version = subprocess.run(
        [str(windows_msbuild()), "-nologo", "-version"], check=True,
        capture_output=True, text=True, timeout=20,
    ).stdout.strip()
    cmake = shutil.which("cmake")
    if not cmake:
        raise ValueError("CMake is required for the FMI XML backport")
    cmake_version = subprocess.run(
        [cmake, "--version"], check=True, capture_output=True, text=True, timeout=20,
    ).stdout.splitlines()[0]
    return {"python": platform.python_version(), "git": git_version,
            "msbuild": msbuild_version, "cmake": cmake_version, **build_tools}


D2_COMPATIBILITY_INVENTORY = "D2-PAYLOAD-PATHS.txt"


def write_d2_compatibility_inventory(out_dir: Path) -> None:
    """Record the packaged paths used by Inno Setup's upgrade admission check."""
    paths = {
        str(path.relative_to(out_dir))
        for path in out_dir.rglob("*")
        if path.is_file() and "__pycache__" not in path.relative_to(out_dir).parts
    }
    paths.update(("BUILD-PROVENANCE.json", D2_COMPATIBILITY_INVENTORY))
    (out_dir / D2_COMPATIBILITY_INVENTORY).write_text(
        "\n".join(sorted(paths)) + "\n", encoding="utf-8-sig",
    )


def strip_build_install_metadata(app_dir: Path) -> None:
    """Keep local installer provenance and build-interpreter launchers out of D1."""
    for direct_url in app_dir.glob("*.dist-info/direct_url.json"):
        direct_url.unlink()

    script_dir = app_dir / "bin"
    removed_scripts = set()
    if script_dir.is_dir():
        if script_dir.resolve() != app_dir.resolve() / "bin":
            raise ValueError("Build script directory escapes the portable app tree")
        for path in script_dir.rglob("*"):
            if path.is_file():
                relative = path.relative_to(app_dir).as_posix()
                removed_scripts.update((relative, f"../../{relative}"))
        print(f"[portable] removing {len(removed_scripts) // 2} console scripts with build-interpreter paths")
        shutil.rmtree(script_dir)

    # Keep each distributor's file ownership. Drop only the entries for
    # discarded provenance and the console scripts removed from this tree.
    for record in app_dir.glob("*.dist-info/RECORD"):
        direct = f"{record.parent.name}/direct_url.json"
        with record.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        keep = [row for row in rows if not row or (row[0] != direct and row[0] not in removed_scripts)]
        if len(keep) != len(rows):
            with record.open("w", encoding="utf-8", newline="") as stream:
                csv.writer(stream, lineterminator="\n").writerows(keep)


def build(out_dir: Path, repo_root: Path, cache: Path, conda_prefix: Path,
          wheel_dir: Path | None = None, runtime_lock: Path | None = None,
          math_native: Path | None = None, lxml_native: Path | None = None) -> dict:
    if wheel_dir is None:
        wheel_dir = out_dir.with_name(out_dir.name + "-wheels")
    if (out_dir.exists() or wheel_dir.exists() or wheel_dir.is_relative_to(out_dir)
            or out_dir.is_relative_to(wheel_dir) or cache.is_relative_to(out_dir)
            or cache.is_relative_to(wheel_dir)):
        raise ValueError("D1 and wheel outputs must be fresh, separate paths outside the cache")
    build_tools = verify_prerequisites(repo_root, conda_prefix)
    math_native = math_native or repo_root / "dist/r4math"
    verify_math_native_overlay(math_native)
    lxml_native = lxml_native or repo_root / "dist/r4lxml"
    verify_lxml_native_overlay(lxml_native)
    source_identity = {
        "head": git_output(repo_root, "rev-parse", "HEAD").strip(),
        "branch": git_output(repo_root, "branch", "--show-current").strip(),
        "status": git_output(repo_root, "status", "--porcelain").rstrip("\n"),
    }
    cache.mkdir(parents=True, exist_ok=True)
    wheel_dir.mkdir(parents=True)
    print("[portable] building a wheel from saved tracked sources")
    wheel = build_project_wheel(repo_root, wheel_dir, cache)
    verify_package_resources(repo_root, wheel)
    requirements = (f"{wheel}[{','.join(PRODUCT_EXTRAS)}]", QT_REQUIREMENT, HTTPX_REQUIREMENT, *BRIDGES)
    runtime_wheels = prepare_runtime_wheels(wheel_dir, requirements, runtime_lock)
    (out_dir / "python").mkdir(parents=True)
    app_dir = out_dir / "app"
    app_dir.mkdir()

    archive, runtime_sha = fetch_runtime(cache, output_dir=wheel_dir)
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

    print("[portable] installing PyxCybSim and the verified wheel closure into app/")
    pip_command("install", "--no-index", "--find-links", str(wheel_dir / "runtime"),
                "--target", str(app_dir), "--no-compile", "--ignore-installed", *requirements)
    project = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    verify_runtime_closure(app_dir, runtime_wheels, project)
    qt_selection = select_qt_product_payload(app_dir)
    math_native_receipt = vendor_math_runtime(cache, app_dir, math_native)
    lxml_native_receipt = apply_lxml_native_overlay(
        lxml_native, wheel_dir / "runtime" / LXML_WHEEL, app_dir)
    package_resources = verify_package_resources(repo_root, wheel, app_dir)

    print(f"[portable] vendoring the PyFMI closure from {conda_prefix}")
    vendored = vendor_conda_closure(conda_prefix, out_dir, app_dir)
    fmi_xml = build_fmi_xml_extensions(cache, out_dir, vendored)

    # After the conda closure, so nothing later sweeps it away.
    print("[portable] vendoring pip as a shipped distribution utility")
    pip_provenance = vendor_pip(cache, app_dir)
    strip_build_install_metadata(app_dir)

    experiments = copy_tracked_experiments(repo_root, app_dir)
    print(f"[portable] experiments: {experiments['file_count']} tracked files, "
          f"{experiments['bytes']} bytes")

    # Everything startup needs is now in place: prove the built interpreter
    # bounds its native thread pools before this tree can become an artifact.
    thread_policy = check_thread_policy(out_dir)
    print(f"[portable] {thread_policy}")
    embedded_versions = check_embedded_runtime(out_dir)
    math_renderer = check_math_renderer(out_dir)
    print(f"[portable] {math_renderer['smoke']}")

    for name in SHIPPED_DOCS:
        source = repo_root / name
        if source.is_file():
            shutil.copy2(source, out_dir / name)

    native_license_hashes = {}
    for group, names in NATIVE_LICENSES.items():
        target = out_dir / "licenses" / group
        target.mkdir(parents=True, exist_ok=True)
        for name in names:
            license_file = repo_root / "packaging" / "licenses" / group / name
            shutil.copyfile(license_file, target / name)
            relative = (target / name).relative_to(out_dir).as_posix()
            native_license_hashes[relative] = sha256(target / name)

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
        '"%HERE%python\\python.exe" -B -c '
        '"from gui.pyxcybsim_workbench.app import main; raise SystemExit(main())" %*\r\n',
        encoding="utf-8",
        newline="",
    )

    if (git_output(repo_root, "rev-parse", "HEAD").strip() != source_identity["head"]
            or git_output(repo_root, "status", "--porcelain").rstrip("\n") != source_identity["status"]):
        raise ValueError("Repository identity changed during the D1 build")
    provenance = {
        "built_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "artifact": "D1 portable directory",
        "conda_required": False,
        "freeze_tool": "none (embedded runtime + pip --target)",
        "source": source_identity,
        "build_tools": build_tools,
        "project_wheel": {"name": wheel.name, "sha256": sha256(wheel), "bytes": wheel.stat().st_size},
        "project_extras": list(PRODUCT_EXTRAS),
        "package_resources": package_resources,
        "runtime_wheels": runtime_wheels,
        "python_runtime": {
            **embedded_versions,
            "source": CPYTHON_SOURCE_URL,
            "source_sha256": CPYTHON_SOURCE_SHA256,
            "binary_source": CPYTHON_BUILD_URL,
            "binary_source_sha256": CPYTHON_BUILD_SHA256,
            "expat_backport": {
                "source": CPYTHON_EXPAT_PATCH_URL,
                "source_sha256": CPYTHON_EXPAT_PATCH_SHA256,
                "toolset": "MSVC v143",
                "modules": {
                    f"{module}.pyd": sha256(out_dir / "python" / f"{module}.pyd")
                    for module in CPYTHON_EXPAT_MODULES
                },
            },
            "layout": "CPython PC/layout --preset-embed",
            "artifact": archive.name,
            "sha256": runtime_sha,
        },
        "shipped_bridges": list(BRIDGES),
        "shipped_pip": pip_provenance,
        "math_renderer": math_renderer,
        "math_native_rebuild": math_native_receipt,
        "lxml_native_rebuild": lxml_native_receipt,
        "native_license_hashes": native_license_hashes,
        "shipped_experiments": experiments,
        "runtime_thread_policy": thread_policy,
        "conda_forge_vendored": {
            "role": "build-time binary source only; Conda is not a runtime prerequisite",
            "packages": vendored,
        },
        "fmi_xml_backport": fmi_xml,
        "not_shipped": [
            "rpy2 (GPL-2.0-or-later, optional post-installation component -- the shipped "
            "pip is how a user may add it to their own installation; the product never "
            "downloads or installs it)",
            *(f"{name} (strictly GPL; excluded to preserve the intended permissive "
              f"distribution boundary and avoid strong-copyleft obligations)"
              for name in sorted(GPL_EXCLUDED_PACKAGES)),
        ],
        "qt_replaceable": True,
        "qt_product_selection": qt_selection,
    }
    write_d2_compatibility_inventory(out_dir)
    (out_dir / "BUILD-PROVENANCE.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )
    return provenance


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the D1 portable Workbench artifact.")
    parser.add_argument("--out", type=Path, default=Path("dist/portable"))
    parser.add_argument("--cache", type=Path, default=Path("dist/_build_cache"))
    parser.add_argument("--wheel-dir", type=Path,
                        help="Fresh output for the built wheel and verified dependency wheels")
    parser.add_argument("--runtime-lock", type=Path,
                        help="Prior runtime-wheels.json receipt with optional adjacent runtime/ wheels")
    parser.add_argument("--math-native", type=Path,
                        help="Reviewed build_math_native.py output matching packaging/math_native_runtime.json")
    parser.add_argument("--lxml-native", type=Path,
                        help="Reviewed parser extensions matching packaging/lxml_native_runtime.json")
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
                       args.conda_prefix.resolve(),
                       args.wheel_dir.resolve() if args.wheel_dir else None,
                       args.runtime_lock.resolve() if args.runtime_lock else None,
                       args.math_native.resolve() if args.math_native else None,
                       args.lxml_native.resolve() if args.lxml_native else None)
    print(f"[portable] built: {args.out}")
    print(f"[portable] runtime: CPython {provenance['python_runtime']['version']}")
    print(f"[portable] vendored from conda-forge: "
          f"{len(provenance['conda_forge_vendored']['packages'])} packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

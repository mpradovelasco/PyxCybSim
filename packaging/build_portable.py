"""Build the D1 portable Workbench artifact: a directory with no Conda dependency.

The layout is directory-based on purpose. Qt/PySide6 and PyFMI are LGPL-3.0-only
and must stay discrete, user-replaceable files, so nothing here is fused into a
single-file executable and no freeze tool is used at all -- the artifact is an
embedded CPython plus `pip --target` installs plus a launcher. That also keeps
the licence surface minimal: no additional build tool's terms to clear.

Build input provenance (version, source URL, local path, checksum) is recorded
into the artifact so a distributed build can be audited after the fact.

Run from the repository root:
    python packaging/build_portable.py --out dist/portable
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

# Official python.org Windows embeddable package. Pinned deliberately: the
# runtime is a shipped component, so its identity belongs in provenance.
CPYTHON_VERSION = "3.12.7"
CPYTHON_URL = (
    f"https://www.python.org/ftp/python/{CPYTHON_VERSION}/"
    f"python-{CPYTHON_VERSION}-embed-amd64.zip"
)

SHIPPED_DOCS = ("LICENSE", "THIRD_PARTY_NOTICES.md", "INSTALL-TOOLCHAINS.md", "REPLACING-QT.md")

#: Shipped Python bridges. rpy2 is deliberately absent (decision D4a): it is
#: GPL-2.0-or-later and is offered as an optional post-installation component.
BRIDGES = ("OMPython", "fmpy>=0.3", "pyfmi")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_runtime(cache: Path) -> tuple[Path, str]:
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / CPYTHON_URL.rsplit("/", 1)[-1]
    if not archive.exists():
        print(f"[portable] downloading {CPYTHON_URL}")
        urllib.request.urlretrieve(CPYTHON_URL, archive)
    checksum = sha256(archive)
    print(f"[portable] runtime archive {archive.name} sha256={checksum}")
    return archive, checksum


def build(out_dir: Path, repo_root: Path, cache: Path) -> dict:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "python").mkdir(parents=True)
    app_dir = out_dir / "app"
    app_dir.mkdir()

    archive, runtime_sha = fetch_runtime(cache)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(out_dir / "python")

    # The embeddable runtime disables site-packages by default; enable import of
    # the vendored app/ tree without editing any user-facing config.
    for pth in (out_dir / "python").glob("python*._pth"):
        text = pth.read_text(encoding="utf-8")
        if "import site" not in text:
            pth.write_text(text.replace("#import site", "import site") + "\n..\\app\n", encoding="utf-8")

    print("[portable] installing PyxCybSim and its runtime dependencies into app/")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--target", str(app_dir),
         "--no-compile", str(repo_root), "PySide6>=6.6", *BRIDGES],
        check=True,
    )

    for name in SHIPPED_DOCS:
        source = repo_root / name
        if source.is_file():
            shutil.copy2(source, out_dir / name)

    launcher = out_dir / "PyxCybSim-Workbench.cmd"
    launcher.write_text(
        "@echo off\r\n"
        "rem PyxCybSim Workbench portable launcher. No Conda, no system Python.\r\n"
        'set "HERE=%~dp0"\r\n'
        'set "PYTHONPATH=%HERE%app"\r\n'
        '"%HERE%python\\python.exe" -m gui.pyxcybsim_workbench.app %*\r\n',
        encoding="utf-8",
    )

    provenance = {
        "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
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
        "not_shipped": ["rpy2 (GPL-2.0-or-later, optional post-installation component)"],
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
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    provenance = build(args.out.resolve(), repo_root, args.cache.resolve())
    print(f"[portable] built: {args.out}")
    print(f"[portable] runtime: CPython {provenance['python_runtime']['version']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

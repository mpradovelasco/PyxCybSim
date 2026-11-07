"""Stage the math subset with the D1 builder, then check the relocated D2 layout."""
from __future__ import annotations

import argparse
import json
import os
import runpy
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BUILD = ROOT / "packaging" / "build_portable.py"


def _fallback(python, cwd):
    system = os.environ["SYSTEMROOT"]
    cmd = (
        "import core, json; "
        "from gui.pyxcybsim_workbench.widgets.assistant_rendering import render_answer; "
        "r=render_answer('$x^2$'); "
        "assert r.diagnostics==('math_renderer_unavailable',) and '$x^2$' in r.markup and not r.images; "
        "print(json.dumps(r.diagnostics))"
    )
    result = subprocess.run([str(python), "-I", "-B", "-c", cmd], cwd=cwd,
                            env={"SYSTEMROOT": system, "PATH": str(Path(system) / "System32")},
                            capture_output=True, text=True, timeout=25, check=True)
    assert json.loads(result.stdout) == ["math_renderer_unavailable"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--wheels", required=True, type=Path)
    parser.add_argument("--project", required=True, type=Path)
    args = parser.parse_args()
    output, cache, project = (path.resolve() for path in (args.output, args.wheels, args.project))
    output.mkdir(parents=True)
    d1, d2 = output / "D1 portable", output / "D2 payload"
    python_dir, app = d1 / "python", d1 / "app"
    python_dir.mkdir(parents=True)
    app.mkdir()
    build = runpy.run_path(str(BUILD))
    runtime, _ = build["fetch_runtime"](cache)
    with zipfile.ZipFile(runtime) as archive:
        archive.extractall(python_dir)
    for pth in python_dir.glob("python*._pth"):
        updated = build["rewrite_pth_lines"](pth.read_text(encoding="utf-8").splitlines())
        pth.write_text("\n".join(updated) + "\n", encoding="utf-8")

    qt = sorted(cache.glob("pyside6_essentials-*-win_amd64.whl"))
    shiboken = sorted(cache.glob("shiboken6-*-win_amd64.whl"))
    assert len(qt) == len(shiboken) == 1
    wheels = [project, *qt, *shiboken]
    subprocess.run([sys.executable, "-I", "-m", "pip", "--isolated", "install", "--no-index",
                    "--no-deps", "--no-compile", "--target", str(app), *map(str, wheels)],
                   check=True, timeout=100)
    build["vendor_math_runtime"](cache, app)
    (app / "sitecustomize.py").write_text(build["sitecustomize_source"](), encoding="utf-8")
    for name in build["SHIPPED_DOCS"]:
        shutil.copyfile(ROOT / name, d1 / name)
    print(build["check_thread_policy"](d1))
    payload = build["check_math_renderer"](d1)
    (d1 / "MATH-PROBE.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print("PAYLOAD", json.dumps(payload))
    print("WHEELS", json.dumps({wheel.name: build["sha256"](wheel) for wheel in wheels}))

    # D2's generic installer recursively copies the accepted payload. This
    # stages and verifies just the math subset without running an installer.
    bundle = Path(shutil.make_archive(str(output / "D1-probe"), "zip", root_dir=output, base_dir=d1.name))
    shutil.copytree(d1, d2)
    subprocess.run([sys.executable, str(ROOT / "packaging/verify_payload_equivalence.py"),
                    str(bundle), build["sha256"](bundle), str(d2)], timeout=80, check=True)
    assert build["check_math_renderer"](d2) == payload

    python = d2 / "python" / "python.exe"
    resource = d2 / "app" / build["MATH_RESOURCES"] / "mathjax-svg.js.gz"
    library = d2 / "app" / "py_mini_racer" / "mini_racer.dll"
    for label, path in [("asset", resource), ("DLL", library)]:
        backup = path.with_suffix(path.suffix + ".probe")
        path.rename(backup)
        try:
            _fallback(python, output)
            print(f"FALLBACK missing {label}: PASS")
            if label == "asset":
                path.write_bytes(b"modified math resource")
                _fallback(python, output)
                print("FALLBACK corrupt asset: PASS")
        finally:
            backup.replace(path)
    assert build["check_math_renderer"](d2) == payload
    print("D1/D2 MATH PREFLIGHT PASS")


if __name__ == "__main__":
    main()

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import ensure_repo_on_syspath, find_repo_root, import_module_version, print_kv
else:  # pragma: no cover
    from ._common import ensure_repo_on_syspath, find_repo_root, import_module_version, print_kv


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str
    required: bool


BASE_IMPORTS = {
    "core": "project package",
    "numpy": "scientific runtime",
    "scipy": "scientific runtime",
    "pandas": "dataframes/export",
    "matplotlib": "plotting",
    "pint": "units",
    "sympy": "symbolic utilities",
    "joblib": "parallel utilities",
    "threadpoolctl": "thread control",
    "rich": "console utilities",
    "pydantic": "data validation",
}

AGENT_IMPORTS = {
    "pytest": "tests",
    "nbformat": "notebook parsing",
    "nbconvert": "notebook execution",
    "nbclient": "notebook execution engine",
}

OPTIONAL_GROUP_IMPORTS = {
    "excel": {"openpyxl": "Excel export/import"},
    "r": {"rpy2": "R bridge"},
    "fmu": {"fmpy": "FMU/FMI workflows"},
    "modelica": {"OMPython": "OpenModelica Python bridge"},
    "llm": {"openai": "OpenAI-compatible client", "groq": "Groq SDK", "google.genai": "Google GenAI SDK"},
}


def _check_import(name: str, *, required: bool, purpose: str) -> Check:
    ok, detail = import_module_version(name)
    suffix = f"; purpose={purpose}"
    return Check(name=f"import:{name}", ok=ok, detail=f"{detail}{suffix}", required=required)


def _check_python_version() -> Check:
    major, minor = sys.version_info[:2]
    ok = (major, minor) >= (3, 12)
    return Check(
        name="python>=3.12",
        ok=ok,
        detail=sys.version.replace("\n", " "),
        required=True,
    )


def _check_repo_import(repo_root: Path) -> Check:
    try:
        import core  # noqa: F401
        detail = f"core importable from repo root {repo_root}"
        ok = True
    except Exception as exc:
        ok = False
        detail = f"{type(exc).__name__}: {exc}"
    return Check(name="project-import:core", ok=ok, detail=detail, required=True)


def _check_ruff_cli(required: bool) -> Check:
    try:
        result = subprocess.run(
            [sys.executable, "-m", "ruff", "--version"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        ok = result.returncode == 0
        detail = (result.stdout or result.stderr).strip() or f"exit={result.returncode}"
    except Exception as exc:  # pragma: no cover - env dependent
        ok = False
        detail = f"{type(exc).__name__}: {exc}"
    return Check(name="cli:ruff", ok=ok, detail=detail, required=required)


def _check_conda_hint() -> Check:
    exe = Path(sys.executable)
    text = str(exe).lower().replace("\\", "/")
    ok = "om_env" in text or "conda" in text or "mambaforge" in text or "miniconda" in text
    detail = str(exe)
    # This is deliberately informational: there are valid editable/dev layouts where
    # sys.executable does not reveal the env name, but agents must still see it.
    return Check(name="interpreter:conda-hint", ok=ok, detail=detail, required=False)


def _check_conda_exe() -> Check:
    conda = shutil.which("conda")
    if conda:
        return Check(name="cli:conda", ok=True, detail=conda, required=False)
    return Check(name="cli:conda", ok=False, detail="conda not found on PATH", required=False)


def build_checks(require_groups: list[str]) -> list[Check]:
    repo_root = find_repo_root()
    ensure_repo_on_syspath(repo_root)

    checks: list[Check] = []
    checks.append(_check_python_version())
    checks.append(_check_conda_hint())
    checks.append(_check_conda_exe())
    checks.append(_check_repo_import(repo_root))

    for name, purpose in BASE_IMPORTS.items():
        if name == "core":
            continue
        checks.append(_check_import(name, required=True, purpose=purpose))

    for name, purpose in AGENT_IMPORTS.items():
        checks.append(_check_import(name, required=True, purpose=purpose))

    checks.append(_check_ruff_cli(required=False))

    for group in require_groups:
        group_imports = OPTIONAL_GROUP_IMPORTS.get(group)
        if group_imports is None:
            continue
        for name, purpose in group_imports.items():
            checks.append(_check_import(name, required=True, purpose=purpose))

    return checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check that the selected Python environment can run PyxCybSim agent workflows."
    )
    parser.add_argument(
        "--require",
        action="append",
        choices=sorted(OPTIONAL_GROUP_IMPORTS),
        default=[],
        help="Additional optional dependency group that must be importable. Can be repeated.",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    args = parser.parse_args(argv)

    repo_root = find_repo_root()
    checks = build_checks(args.require)
    failed_required = [c for c in checks if c.required and not c.ok]

    if args.json:
        print(json.dumps({"repo_root": str(repo_root), "checks": [asdict(c) for c in checks]}, indent=2))
    else:
        print_kv("REPO_ROOT", repo_root)
        print_kv("PYTHON", sys.executable)
        print_kv("REQUIRED_FAILURES", len(failed_required))
        for c in checks:
            status = "OK" if c.ok else ("FAIL" if c.required else "WARN")
            req = "required" if c.required else "optional"
            print(f"[{status}] {c.name} ({req}) :: {c.detail}")

    return 1 if failed_required else 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
import inspect
import importlib

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import ensure_repo_on_syspath, find_repo_root, import_module_version, print_kv
else:  # pragma: no cover
    from ._common import ensure_repo_on_syspath, find_repo_root, import_module_version, print_kv


@dataclass(frozen=True)
class RuntimeCheck:
    name: str
    ok: bool
    detail: str
    remediation: str = ""


@dataclass(frozen=True)
class RContext:
    rscript: Path
    env: dict[str, str] | None
    detail: str


def _ok(name: str, detail: str) -> RuntimeCheck:
    return RuntimeCheck(name=name, ok=True, detail=detail)


def _fail(name: str, detail: str, remediation: str) -> RuntimeCheck:
    return RuntimeCheck(name=name, ok=False, detail=detail, remediation=remediation)


def _import_check(module: str, *, name: str | None = None, remediation: str = "") -> RuntimeCheck:
    ok, detail = import_module_version(module)
    if ok:
        return _ok(name or f"import:{module}", detail)
    return _fail(name or f"import:{module}", detail, remediation or f"Install/import-enable {module}.")


def _run_capture(
    cmd: list[str],
    *,
    env: dict[str, str] | None = None,
    timeout: int = 30,
) -> tuple[int, str, str]:
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=timeout,
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except Exception as exc:  # pragma: no cover - env dependent
        return 999, "", f"{type(exc).__name__}: {exc}"


def _detect_r_context() -> tuple[RuntimeCheck, RContext | None]:
    """Detect Rscript, preferring PyxCybSim's clean R utilities when present."""

    try:
        from core.models_r.utils_r_system import (  # type: ignore
            build_clean_r_env,
            detect_r_paths,
            resolve_preferred_r_lib,
        )

        rpaths = detect_r_paths(prefer_system=True)
        preferred_lib = resolve_preferred_r_lib(rpaths)
        env = build_clean_r_env(r_home=rpaths.r_home, r_user_lib=preferred_lib)
        detail = (
            f"rscript={rpaths.rscript}; R_HOME={rpaths.r_home}; "
            f"R_VERSION={rpaths.r_version_major_minor[0]}.{rpaths.r_version_major_minor[1]}; "
            f"R_LIB={preferred_lib}"
        )
        return _ok("r:detect", detail), RContext(rscript=rpaths.rscript, env=env, detail=detail)
    except Exception as exc:
        first_error = f"PyxCybSim clean R detection failed: {type(exc).__name__}: {exc}"

    candidate = os.environ.get("RSCRIPT") or shutil.which("Rscript")
    if not candidate:
        return (
            _fail(
                "r:detect",
                first_error + "; no RSCRIPT env var or Rscript on PATH",
                "Install system R/Rscript or set RSCRIPT to the intended executable.",
            ),
            None,
        )

    rscript = Path(candidate).expanduser().resolve()
    code, out, err = _run_capture([str(rscript), "-e", "cat(R.home())"])
    if code != 0:
        return (
            _fail(
                "r:detect",
                first_error + f"; fallback Rscript failed: {err or out}",
                "Check that RSCRIPT/PATH points to a working Rscript.",
            ),
            None,
        )
    detail = f"rscript={rscript}; R_HOME={out}; fallback=PATH/RSCRIPT"
    return _ok("r:detect", detail), RContext(rscript=rscript, env=None, detail=detail)


def check_r() -> list[RuntimeCheck]:
    chk, ctx = _detect_r_context()
    checks = [chk]
    if ctx is None:
        return checks
    code, out, err = _run_capture(
        [str(ctx.rscript), "-e", 'cat(paste0(R.version$major,".",R.version$minor))'],
        env=ctx.env,
    )
    if code == 0:
        checks.append(_ok("r:version", out))
    else:
        checks.append(_fail("r:version", err or out, "Repair the selected Rscript/R_HOME environment."))
    return checks


def check_rpy2() -> list[RuntimeCheck]:
    return [_import_check("rpy2", remediation="Install rpy2 in om_env or do not run rpy2-dependent workflows.")]


def check_pknca() -> list[RuntimeCheck]:
    checks: list[RuntimeCheck] = []
    chk, ctx = _detect_r_context()
    checks.append(chk)
    if ctx is None:
        return checks

    expr = (
        'if (!requireNamespace("PKNCA", quietly=TRUE)) {'
        '  cat("PKNCA not installed"); quit(status=42)'
        '} else {'
        '  cat(as.character(utils::packageVersion("PKNCA")))'
        '}'
    )
    code, out, err = _run_capture([str(ctx.rscript), "-e", expr], env=ctx.env, timeout=60)
    if code == 0:
        checks.append(_ok("r:package:PKNCA", out or "installed"))
    else:
        checks.append(
            _fail(
                "r:package:PKNCA",
                err or out or f"Rscript exit code {code}",
                "Install PKNCA into the R library used by the selected Rscript.",
            )
        )
    return checks


def check_jupyter() -> list[RuntimeCheck]:
    return [
        _import_check("nbformat", remediation="Install nbformat in om_env."),
        _import_check("nbconvert", remediation="Install nbconvert in om_env."),
        _import_check("nbclient", remediation="Install nbclient in om_env."),
        _import_check("jupyter", remediation="Install jupyter/jupyterlab in om_env."),
    ]


def check_fmu() -> list[RuntimeCheck]:
    return [_import_check("fmpy", remediation="Install fmpy in om_env or skip FMU workflows.")]


def check_ompython() -> list[RuntimeCheck]:
    return [_import_check("OMPython", remediation="Install OMPython and configure OpenModelica.")]


def check_omc() -> list[RuntimeCheck]:
    omc = shutil.which("omc")
    if not omc:
        return [_fail("modelica:omc", "omc not found on PATH", "Install OpenModelica or add omc to PATH.")]
    code, out, err = _run_capture([omc, "--version"], timeout=20)
    if code == 0:
        return [_ok("modelica:omc", out or omc)]
    return [_fail("modelica:omc", err or out, "Check the OpenModelica installation.")]


def check_modelica() -> list[RuntimeCheck]:
    return [*check_ompython(), *check_omc()]


def check_llm() -> list[RuntimeCheck]:
    checks = [_import_check("openai", remediation="Install openai in om_env.")]
    local_base = os.environ.get("LOCAL_CHAT_BASE_URL") or os.environ.get("LOCAL_BASE_URL")
    remote_key = (
        os.environ.get("OPENAI_API_KEY")
        or os.environ.get("OPENROUTER_API_KEY")
        or os.environ.get("ANTHROPIC_API_KEY")
        or os.environ.get("GEMINI_API_KEY")
    )
    if local_base or remote_key:
        detail = f"LOCAL_BASE={local_base or '<unset>'}; REMOTE_API_KEY_PRESENT={bool(remote_key)}"
        checks.append(_ok("llm:endpoint-config", detail))
    else:
        checks.append(
            _fail(
                "llm:endpoint-config",
                "No LOCAL_CHAT_BASE_URL/LOCAL_BASE_URL and no known remote API key found.",
                "Configure a local LLM endpoint or provider API key before running llm-marked tests.",
            )
        )
    return checks


CHECKS: dict[str, Callable[[], list[RuntimeCheck]]] = {
    "r": check_r,
    "rpy2": check_rpy2,
    "pknca": check_pknca,
    "jupyter": check_jupyter,
    "fmu": check_fmu,
    "ompython": check_ompython,
    "omc": check_omc,
    "modelica": check_modelica,
    "llm": check_llm,
}

ALIASES = {
    "all": ["jupyter", "r", "rpy2", "pknca", "modelica", "fmu", "llm"],
}


def expand_targets(targets: list[str]) -> list[str]:
    expanded: list[str] = []
    for target in targets:
        expanded.extend(ALIASES.get(target, [target]))
    out: list[str] = []
    for item in expanded:
        if item not in out:
            out.append(item)
    return out


def check_import_origin(package: str, *, expected_root: Path) -> RuntimeCheck:
    import importlib
    import inspect

    expected_root = expected_root.resolve()

    try:
        mod = importlib.import_module(package)
        mod_file = Path(inspect.getfile(mod)).resolve()
    except Exception as exc:
        return RuntimeCheck(
            name=f"import-origin:{package}",
            ok=False,
            detail=f"Cannot import {package!r}: {exc}",
            remediation=(
                "Run: conda run -n om_env python tools/agent/install_editable.py --no-deps"
            ),
        )

    try:
        mod_file.relative_to(expected_root)
    except ValueError:
        return RuntimeCheck(
            name=f"import-origin:{package}",
            ok=False,
            detail=f"{package!r} resolves to {mod_file}, outside expected root {expected_root}",
            remediation=(
                "Run from this worktree: conda run -n om_env python tools/agent/install_editable.py --no-deps"
            ),
        )

    return RuntimeCheck(
        name=f"import-origin:{package}",
        ok=True,
        detail=f"{package!r} resolves to {mod_file}",
        remediation=None,
    )
        

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Preflight external runtimes before expensive tests/notebook execution."
    )
    parser.add_argument(
        "targets",
        nargs="+",
        choices=sorted([*CHECKS.keys(), *ALIASES.keys()]),
        help="Runtime checks to execute, e.g. 'jupyter', 'r pknca', 'modelica fmu'.",
    )
    parser.add_argument("--warn-only", action="store_true", help="Always exit 0 after reporting failures.")
    parser.add_argument(
        "--skip-import-origin-check",
        action="store_true",
        help="Skip verification that the installed editable package resolves to this worktree.",
    )
    args = parser.parse_args(argv)

    repo_root = find_repo_root()

    import_origin_result = None
    if not args.skip_import_origin_check:
        import_origin_result = check_import_origin("core", expected_root=repo_root)

    ensure_repo_on_syspath(repo_root)
    targets = expand_targets(args.targets)

    print_kv("REPO_ROOT", repo_root)
    print_kv("PYTHON", sys.executable)
    print_kv("TARGETS", ",".join(targets))

    results: list[RuntimeCheck] = []
    if import_origin_result is not None:
        results.append(import_origin_result)

    for target in targets:
        results.extend(CHECKS[target]())

    failures = [r for r in results if not r.ok]
    for r in results:
        status = "OK" if r.ok else "FAIL"
        print(f"[{status}] {r.name} :: {r.detail}")
        if r.remediation:
            print(f"    remediation: {r.remediation}")

    print_kv("FAILURES", len(failures))
    if failures and not args.warn_only:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

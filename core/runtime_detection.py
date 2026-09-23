"""External-runtime capability detection, importable from a distributed artifact.

This module holds the single implementation of the PyxCybSim external-runtime
checks. `tools/agent/preflight_runtime.py` is a thin CLI over it, and the
Workbench consumes the same functions directly, so exactly one definition of
each check exists.

It lives under `core` because a distributed artifact ships `core*` but ships
neither `tools/` nor a repository checkout: the Workbench cannot reach
`tools/agent/preflight_runtime.py` at runtime, and must not re-implement the
checks. It deliberately depends on nothing under `tools/`.

Every check is a *capability probe*: it reports whether an external runtime is
usable. It never executes a simulation, a notebook, or a model.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RuntimeCheck:
    """One capability probe result."""

    name: str
    ok: bool
    detail: str
    remediation: str = ""
    #: True when the probe itself could not complete -- a timeout, or an OS error
    #: while running a tool that was found -- as opposed to the capability being
    #: genuinely absent. Only meaningful when ``ok`` is False.
    probe_error: bool = False


@dataclass(frozen=True)
class RContext:
    """A resolved Rscript execution context."""

    rscript: Path
    env: dict[str, str] | None
    detail: str


def import_module_version(module_name: str) -> tuple[bool, str]:
    """Import a module and return ``(ok, version_or_error)``."""

    try:
        module = __import__(module_name)
    except Exception as exc:  # pragma: no cover - depends on local env
        return False, f"{type(exc).__name__}: {exc}"

    version = getattr(module, "__version__", None)
    if version is None:
        version = getattr(getattr(module, "version", None), "__version__", None)
    return True, str(version) if version is not None else "importable"


def _ok(name: str, detail: str) -> RuntimeCheck:
    return RuntimeCheck(name=name, ok=True, detail=detail)


def _fail(name: str, detail: str, remediation: str, *, probe_error: bool = False) -> RuntimeCheck:
    return RuntimeCheck(
        name=name,
        ok=False,
        detail=detail,
        remediation=remediation,
        probe_error=probe_error,
    )


#: `_run_capture` return code meaning the command raised instead of exiting.
PROBE_EXCEPTION_CODE = 999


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
        return PROBE_EXCEPTION_CODE, "", f"{type(exc).__name__}: {exc}"


def _is_rscript_timeout(exc: BaseException) -> bool:
    try:
        from core.models_r.utils_r_system import RscriptTimeoutError
    except Exception:  # pragma: no cover - R utilities unavailable
        return False
    return isinstance(exc, RscriptTimeoutError)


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
        # R was found but did not answer in time: a failed probe, not an absent R.
        primary_timed_out = _is_rscript_timeout(exc)

    candidate = os.environ.get("RSCRIPT") or shutil.which("Rscript")
    if not candidate:
        return (
            _fail(
                "r:detect",
                first_error + "; no RSCRIPT env var or Rscript on PATH",
                "Install system R/Rscript or set RSCRIPT to the intended executable.",
                probe_error=primary_timed_out,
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
                probe_error=primary_timed_out or code == PROBE_EXCEPTION_CODE,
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
        checks.append(
            _fail(
                "r:version",
                err or out,
                "Repair the selected Rscript/R_HOME environment.",
                probe_error=code == PROBE_EXCEPTION_CODE,
            )
        )
    return checks


def check_rpy2() -> list[RuntimeCheck]:
    """Probe the in-process R bridge.

    rpy2 is **not** shipped in a distributed artifact (decision D4a): it is
    GPL-2.0-or-later and is offered as an optional post-installation component.
    This probe is therefore genuinely informative in a distribution — it
    distinguishes "the user added the optional component" from "they did not".
    """

    return [
        _import_check(
            "rpy2",
            remediation=(
                "rpy2 is an optional post-installation component. Install it into this "
                "installation's Python runtime to enable in-process R/PKNCA computation."
            ),
        )
    ]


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
                probe_error=code == PROBE_EXCEPTION_CODE,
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
        return [
            _fail(
                "modelica:omc",
                "omc not found on PATH",
                "Install the OpenModelica toolchain and ensure omc is on PATH.",
            )
        ]
    code, out, err = _run_capture([omc, "--version"], timeout=20)
    if code == 0:
        return [_ok("modelica:omc", out or omc)]
    return [
        _fail(
            "modelica:omc",
            err or out,
            "Check the OpenModelica installation.",
            probe_error=code == PROBE_EXCEPTION_CODE,
        )
    ]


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


# --------------------------------------------------------------------------
# Toolchain-level view, for user-facing surfaces such as the Workbench.
#
# The shipped Python bridges (OMPython, fmpy, pyfmi) always import inside a
# distributed artifact, so their import succeeding proves nothing about whether
# the user can actually run anything. What varies is the external toolchain,
# which D3 excludes from every distributed artifact. rpy2 is the one exception,
# because D4a leaves it unshipped.
# --------------------------------------------------------------------------

MODELICA_TOOLCHAIN = "modelica"
R_TOOLCHAIN = "r"

#: Distinct R availability states the UI must not collapse into one.
R_STATE_NO_RUNTIME = "no_r_runtime"
R_STATE_RUNTIME_WITHOUT_BRIDGE = "r_runtime_without_rpy2"
R_STATE_FULL = "r_runtime_with_rpy2"


@dataclass(frozen=True)
class ToolchainStatus:
    """Whether one external toolchain is usable, and why not when it is not."""

    name: str
    available: bool
    detail: str
    remediation: str = ""
    checks: tuple[RuntimeCheck, ...] = ()
    #: True when unavailability comes from a probe that could not complete.
    probe_error: bool = False


def _summarize(name: str, checks: list[RuntimeCheck]) -> ToolchainStatus:
    failed = [c for c in checks if not c.ok]
    if not failed:
        return ToolchainStatus(
            name=name,
            available=True,
            detail="; ".join(c.detail for c in checks) or "available",
            checks=tuple(checks),
        )
    return ToolchainStatus(
        name=name,
        available=False,
        detail="; ".join(f"{c.name}: {c.detail}" for c in failed),
        remediation=next((c.remediation for c in failed if c.remediation), ""),
        checks=tuple(checks),
        probe_error=any(c.probe_error for c in failed),
    )


def detect_modelica_toolchain() -> ToolchainStatus:
    """Report whether the OpenModelica toolchain is usable.

    Reports the toolchain half: `omc` on PATH answering `--version`. The
    OMPython bridge ships, so its import is not the signal.
    """

    return _summarize(MODELICA_TOOLCHAIN, check_omc())


def detect_fmu_runtime() -> ToolchainStatus:
    """Report whether the FMI runtime backend is usable.

    FMPy is the primary backend currently used and ships with the artifact, so
    this normally reports available; it stays a probe rather than an assumption
    so a broken install is still visible.
    """

    return _summarize("fmu", check_fmu())


def detect_r_state() -> tuple[str, ToolchainStatus]:
    """Return ``(state, status)`` for the R toolchain and the optional bridge.

    The three states are distinct and must be rendered distinctly:

    * ``R_STATE_NO_RUNTIME`` -- no R runtime; R workflows unavailable.
    * ``R_STATE_RUNTIME_WITHOUT_BRIDGE`` -- R present, rpy2 absent. This is the
      normal out-of-the-box condition for a user who has R, because rpy2 is not
      shipped (D4a). It must read as an available optional capability, not an
      error: R and PKNCA *detection* work, PKNCA *computation* does not.
    * ``R_STATE_FULL`` -- R and rpy2 both present; the bridge is fully usable.
    """

    r_checks = check_r()
    r_status = _summarize(R_TOOLCHAIN, r_checks)
    if not r_status.available:
        return R_STATE_NO_RUNTIME, r_status

    bridge = _summarize("rpy2", check_rpy2())
    # `bridge` alone would report `name="rpy2"` and drop all trace of the R
    # detection that just succeeded above -- inconsistent with either state
    # ("R present, rpy2 absent" or "R and rpy2 both present"), whose docstring
    # and `available` value must both attest to R, not only to the bridge.
    combined = ToolchainStatus(
        name=R_TOOLCHAIN,
        # Reached only once r_status.available is True (see the early return
        # above), so the R toolchain itself is available either way; only the
        # optional bridge varies between the two states below.
        available=True,
        detail=f"{r_status.detail}; rpy2: {bridge.detail}",
        remediation=bridge.remediation,
        checks=r_status.checks + bridge.checks,
        probe_error=bridge.probe_error,
    )
    if not bridge.available:
        return R_STATE_RUNTIME_WITHOUT_BRIDGE, combined
    return R_STATE_FULL, combined


def detect_pknca_package() -> ToolchainStatus:
    """Report whether the PKNCA R package is installed for the detected R.

    Separate from `detect_r_state` on purpose: R and rpy2 being present says
    nothing about whether the user installed PKNCA. Reuses `check_pknca`, which
    repeats R detection; callers should only ask once R has been detected.
    """

    return _summarize("pknca", check_pknca())

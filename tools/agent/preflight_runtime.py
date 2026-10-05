"""Preflight external runtimes before expensive tests or notebook execution.

This is a thin CLI over `core.runtime_detection`, which holds the single
implementation of every check. The Workbench consumes the same module directly,
because a distributed artifact ships `core*` but ships neither `tools/` nor a
repository checkout. Keeping one implementation is what stops the GUI and the
CLI from drifting into two different answers about the same runtime.

Only `check_import_origin` lives here: it verifies that the *editable install*
resolves to this worktree, which is a developer-route concern with no meaning
inside a distributed artifact.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import ensure_repo_on_syspath, find_repo_root, print_kv
else:  # pragma: no cover
    from ._common import ensure_repo_on_syspath, find_repo_root, print_kv

# The repository root must be importable before `core.runtime_detection` is
# imported, because this script also runs from a bare checkout.
ensure_repo_on_syspath(find_repo_root())

from core.runtime_detection import (  # noqa: E402  - import after sys.path setup
    ALIASES,
    CHECKS,
    RuntimeCheck,
    check_fmu,
    check_jupyter,
    check_llm,
    check_modelica,
    check_omc,
    check_ompython,
    check_pknca,
    check_r,
    check_rpy2,
    expand_targets,
)

__all__ = [
    "ALIASES",
    "CHECKS",
    "RuntimeCheck",
    "check_fmu",
    "check_import_origin",
    "check_jupyter",
    "check_llm",
    "check_modelica",
    "check_omc",
    "check_ompython",
    "check_pknca",
    "check_r",
    "check_rpy2",
    "expand_targets",
    "main",
]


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
    parser.add_argument("--llm-profile", help="Explicit saved LLM profile ID; otherwise project/user selection.")
    parser.add_argument("--llm-user-root", type=Path, help="Explicit absolute LLM user-state root.")
    parser.add_argument("--llm-project-root", type=Path, help="Explicit existing project; never inferred from CWD.")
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
        if target == "llm":
            from core.llm.state import StateLocations, StateStore
            try:
                locations = StateLocations.resolve(user_root=args.llm_user_root,
                                                   project_root=args.llm_project_root)
                profile, _scope = StateStore(locations).selected_profile(args.llm_profile)
            except (ValueError, TypeError, RuntimeError):
                results.append(RuntimeCheck("llm:profile", False, "No valid selected LLM profile; no probe performed.",
                                            "Configure shared LLM user/project state or select --llm-profile."))
            else:
                results.extend(check_llm(profile))
        else:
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

"""List candidate Modelica model classes from the external CybSim library.

This script is intentionally diagnostic-only:
- it loads CybSim through ``package.mo``;
- it lists non-partial Modelica ``model`` classes below selected package roots;
- it does not simulate, export FMUs, alter Modelica sources, or enter the
  PyxCybSim scenario / ``.experimentspec`` execution layer.

The real OpenModelica session is created lazily only when ``main()`` runs, so
importing this module remains safe in environments without OMPython.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence, TextIO

from core.models_mo.config import cybsim_root
from core.models_mo.om_session import OMSessionConfig, OMSessionController


CYBSIM_ROOTS_ENV = "CYBSIM_ROOTS"
DEFAULT_ROOTS = "CybSim.Test CybSim.UseCases"


@dataclass(frozen=True)
class CybSimModelListing:
    """Structured report returned by the CybSim listing command."""

    package_mo: Path
    roots: tuple[str, ...]
    models: tuple[str, ...]
    diagnostics: tuple[dict[str, Any], ...] = ()

    @property
    def count(self) -> int:
        """Return the number of candidate models."""

        return len(self.models)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""

        return {
            "package_mo": self.package_mo.as_posix(),
            "roots": list(self.roots),
            "count": self.count,
            "models": list(self.models),
            "diagnostics": list(self.diagnostics),
        }


def parse_roots(value: str | Iterable[str]) -> tuple[str, ...]:
    """Parse package roots from a string or iterable.

    Strings accept whitespace, comma and semicolon separators. Empty entries are
    ignored and order is preserved while removing duplicates.
    """

    if isinstance(value, str):
        parts = re.split(r"[,;\s]+", value.strip()) if value.strip() else []
    else:
        parts = [str(item).strip() for item in value]
    roots = tuple(dict.fromkeys(part for part in parts if part))
    if not roots:
        raise ValueError("At least one Modelica package root must be provided.")
    return roots


def _diagnostic_to_dict(diagnostic: Any) -> dict[str, Any]:
    """Normalize an OMDiagnostic-like object for reports."""

    return {
        "severity": str(getattr(diagnostic, "severity", "error")),
        "message": str(getattr(diagnostic, "message", "")),
        "expression": getattr(diagnostic, "expression", None),
        "exception_type": getattr(diagnostic, "exception_type", None),
        "exception_message": getattr(diagnostic, "exception_message", None),
    }


def _result_diagnostics(result: Any) -> tuple[dict[str, Any], ...]:
    return tuple(_diagnostic_to_dict(item) for item in (getattr(result, "diagnostics", ()) or ()))


def _result_has_error(result: Any) -> bool:
    diagnostics = getattr(result, "diagnostics", ()) or ()
    return getattr(result, "success", None) is False or any(
        getattr(diagnostic, "severity", "error") == "error" for diagnostic in diagnostics
    )


def _format_result_error(prefix: str, result: Any) -> str:
    diagnostics = _result_diagnostics(result)
    if diagnostics:
        messages = "; ".join(item["message"] for item in diagnostics if item.get("message"))
    else:
        messages = repr(getattr(result, "raw_response", None))
    expression = getattr(result, "expression", None)
    if expression:
        return f"{prefix}: {messages}\nExpression: {expression}"
    return f"{prefix}: {messages}"


def create_controller(*, package_mo: Path, load_msl: bool = True) -> OMSessionController:
    """Create a real OpenModelica controller lazily.

    This function is intentionally isolated so tests can monkeypatch it without
    requiring OMPython or OpenModelica.
    """

    config = OMSessionConfig(cybsim_package=package_mo, load_msl=load_msl)
    return OMSessionController.create_real(config=config)


def list_cybsim_models(
    controller: Any,
    *,
    package_mo: str | Path,
    roots: Sequence[str],
) -> CybSimModelListing:
    """Load CybSim and list non-partial model classes below ``roots``."""

    package_path = Path(package_mo).expanduser().resolve(strict=False)
    root_tuple = parse_roots(roots)

    load_result = controller.load_cybsim(package_path)
    diagnostics = list(_result_diagnostics(load_result))
    if _result_has_error(load_result):
        raise RuntimeError(_format_result_error("Failed to load CybSim", load_result))

    list_result = controller.list_candidate_models(root_tuple)
    diagnostics.extend(_result_diagnostics(list_result))
    if _result_has_error(list_result):
        raise RuntimeError(_format_result_error("Failed to list CybSim models", list_result))

    models = tuple(str(item) for item in (getattr(list_result, "parsed_value", ()) or ()))
    return CybSimModelListing(
        package_mo=package_path,
        roots=root_tuple,
        models=tuple(sorted(dict.fromkeys(models))),
        diagnostics=tuple(diagnostics),
    )


def print_listing(report: CybSimModelListing, *, stream: TextIO = sys.stdout) -> None:
    """Print a compact human-readable listing report."""

    print(f"CybSim package: {report.package_mo}", file=stream)
    print("Roots:", file=stream)
    for root in report.roots:
        print(f"  {root}", file=stream)
    print(f"Candidate non-partial model classes: {report.count}", file=stream)
    for model in report.models:
        print(f"  {model}", file=stream)


def print_diagnostics(report: CybSimModelListing, *, stream: TextIO = sys.stderr) -> None:
    """Print non-fatal diagnostics, usually warnings, to stderr."""

    for diagnostic in report.diagnostics:
        severity = str(diagnostic.get("severity") or "warning").upper()
        message = diagnostic.get("message") or "OpenModelica diagnostic"
        expression = diagnostic.get("expression")
        if expression:
            print(f"{severity}: {message} [{expression}]", file=stream)
        else:
            print(f"{severity}: {message}", file=stream)


def build_arg_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""

    parser = argparse.ArgumentParser(
        description="List candidate non-partial Modelica model classes from CybSim."
    )
    parser.add_argument(
        "--cybsim-lib",
        default=str(cybsim_root()),
        help="Path to the CybSim library directory containing package.mo. "
        "Defaults to CYBSIM_LIB or repo/CybSim.",
    )
    parser.add_argument(
        "--roots",
        default=os.environ.get(CYBSIM_ROOTS_ENV, DEFAULT_ROOTS),
        help="Package roots to search. Separators: space, comma or semicolon. "
        f"Defaults to {CYBSIM_ROOTS_ENV} or {DEFAULT_ROOTS!r}.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a JSON report instead of a human-readable listing.",
    )
    parser.add_argument(
        "--no-load-msl",
        action="store_true",
        help="Do not attempt the best-effort loadModel(Modelica) step.",
    )
    parser.add_argument(
        "--fail-on-empty",
        action="store_true",
        help="Return exit code 3 if no candidate models are found.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Command-line entry point."""

    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        roots = parse_roots(args.roots)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    package_mo = Path(args.cybsim_lib).expanduser().resolve(strict=False) / "package.mo"

    controller = None
    try:
        controller = create_controller(package_mo=package_mo, load_msl=not args.no_load_msl)
        report = list_cybsim_models(controller, package_mo=package_mo, roots=roots)
    except ModuleNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        if controller is not None:
            close = getattr(controller, "close", None)
            if callable(close):
                close()

    if args.json:
        print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
    else:
        print_listing(report)
        print_diagnostics(report)

    if args.fail_on_empty and report.count == 0:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

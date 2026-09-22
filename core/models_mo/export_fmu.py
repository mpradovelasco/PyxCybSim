"""models_mo/export_fmu.py

CLI utility to list and export FMUs from the CybSim Modelica library using OpenModelica via
OMPython.

Core features
-------------
- Loads CybSim by loading its `package.mo` (portable; no MODELICAPATH required).
- Attempts to load the Modelica Standard Library (MSL) via `loadModel(Modelica)`; warns if
  not available.
- Lists models under selected package roots.
- Filters listed classes to instantiable `model` classes (non-partial).
- Exports FMU as Model Exchange (ME), Co-Simulation (CS), or combined (ME+CS via fmuType="me_cs"), FMI 2.0 by default.

- FMU export uses `OpenModelica.Scripting.buildModelFMU` and sets the destination folder by
  temporarily changing the OpenModelica working directory via `OpenModelica.Scripting.cd()`.
  This avoids using the `outputDirectory` argument, which is not available in some
  OpenModelica/OMC builds.
- Supports cleaning previously generated FMUs.

Typical usage
-------------
List available models (filtered):
    python models_mo/export_fmu.py --list
    python models_mo/export_fmu.py --list --roots "CybSim.UseCases.Papers CybSim.Test"

Export CS
    python -m models_mo.export_fmu --model "<...>" --type cs --clean
    Example:
    python -m models_mo.export_fmu.py --model "CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod" --type cs --clean 
    
Export ME+CS
    python -m models_mo.export_fmu --model "<...>" --type me_cs --clean


Configuration via environment variables
---------------------------------------
- CYBSIM_MODEL   : default model name if --model is omitted
- CYBSIM_ROOTS   : default roots string if --roots is omitted (space/comma/semicolon separated)
- CYBSIM_LIB     : path to CybSim library folder containing package.mo (defaults to repo ./CybSim)
- FMU_OUT_DIR    : output directory (default: "models/models_mo/fmu")
- FMU_TYPE       : "me" or "cs" (default: "me")
- FMU_VERSION    : FMI version string (default: "2.0")
- FMU_SUFFIX     : optional suffix appended to FMU filename

Notes
-----
- Some OpenModelica versions do not support `outputDirectory` for buildModelFMU; this script uses cd().
- Phase 2 does not parse Modelica source to infer inheritance or scientific semantics.
- If `loadModel(Modelica)` returns false, the script warns; exports may still succeed if
  MSL is not required by the target model/library.
"""

from __future__ import annotations

import argparse
import os
import re
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence

from core.models_mo.config import cybsim_root, fmu_output_root
from core.models_mo.om_session import (
    OMFMUExportRequest,
    OMSessionController,
    create_ompython_session,
    norm_om_path,
)


def _norm_path(p: str) -> str:
    """Normalize paths for OpenModelica (prefers forward slashes)."""
    return norm_om_path(p)


def _parse_roots(s: str) -> list[str]:
    """Parse a roots string using separators: whitespace, comma, semicolon."""
    s = (s or "").strip()
    if not s:
        return []
    parts = re.split(r"[,\s;]+", s)
    return [p for p in parts if p]


def _make_omc_session() -> Any:
    """Create an OMPython session lazily so importing this module stays safe."""
    return create_ompython_session()


def _load_libraries(omc: Any, *, cybsim_lib_dir: Path) -> Path:
    """Load MSL (best-effort) and CybSim from a folder containing package.mo."""
    package_mo = cybsim_lib_dir.resolve() / "package.mo"
    controller = OMSessionController(omc)
    result = controller.load_cybsim(package_mo)
    for diagnostic in result.diagnostics:
        if diagnostic.severity == "warning":
            print(f"WARNING: {diagnostic.message}")
    if result.success is False:
        messages = "\n".join(d.message for d in result.diagnostics) or result.raw_response
        raise RuntimeError(f"Failed to load CybSim from {package_mo}\n{messages}")
    return package_mo


def list_models_livingstructures(omc: Any, *, roots: Iterable[str]) -> list[str]:
    """Return non-partial model classes under `roots`.

    The legacy function name is preserved for the CLI. Phase 2 deliberately
    avoids parsing Modelica source to infer ``livingStructures`` inheritance.
    """
    result = OMSessionController(omc).list_candidate_models(tuple(roots))
    return list(result.parsed_value or ())


def _omc_class_exists(omc, class_name: str) -> bool:
    """Best-effort check that a Modelica class exists in the loaded OMC environment.

    OpenModelica scripting APIs differ across versions. Some provide `existClass`,
    while others do not expose `classExists`. We therefore try:
      1) existClass(<name>)
      2) checkModel(<name>)   (best-effort; may compile)
      3) list(<name>)         (returns source if available)
    """
    return bool(OMSessionController(omc).class_exists(class_name).parsed_value)


def export_fmu(
    omc: Any,
    *,
    model: str,
    out_dir: Path,
    fmu_type: str = "me",
    version: str = "2.0",
    suffix: Optional[str] = None,
    clean: bool = False,
    compiler_options: Sequence[str] = (),
) -> Path:
    """Export `model` to an FMU file and return the resulting path.

    `compiler_options` are OpenModelica command-line options applied through
    `setCommandLineOptions` immediately before the build, in order. The default
    is empty, so the compiler's own defaults apply and behavior is unchanged
    unless a caller asks for something specific. No option is hardcoded: which
    options a given model needs is a property of that model and the installed
    compiler, not of this function.
    """
    request = OMFMUExportRequest(
        model=model,
        out_dir=out_dir,
        fmu_type=fmu_type,
        version=version,
        suffix=suffix,
        clean=clean,
        require_output_exists=True,
        compiler_options=tuple(compiler_options),
    )
    result = OMSessionController(omc).export_fmu(request)
    if not result.ok or result.produced_path is None:
        messages = "\n".join(d.message for d in result.diagnostics) or repr(result.command_result.raw_response)
        raise RuntimeError(
            "FMU export did not produce expected file:\n"
            f"  expected: {result.expected_path}\n"
            f"  returned: {result.command_result.raw_response!r}\n"
            f"  checked: {result.produced_path or result.returned_path or result.expected_path}\n"
            f"  diagnostics:\n{messages}"
        )
    return result.produced_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Export FMU via OpenModelica/OMPython.")
    parser.add_argument("--list", action="store_true", help="List candidate non-partial model classes and exit.")
    parser.add_argument(
        "--roots",
        default=os.environ.get("CYBSIM_ROOTS", "CybSim.Test CybSim.UseCases"),
        help=(
            "Package roots to search. Provide as a single string with separators space/comma/semicolon. "
            "Example: \"CybSim.UseCases.Papers CybSim.Test\". If omitted, reads CYBSIM_ROOTS."
        ),
    )
    parser.add_argument(
        "--model",
        default=(os.environ.get("CYBSIM_MODEL", "") or "").strip(),
        help=(
            "Fully-qualified Modelica class name. Example: "
            "\"CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod\". "
            "If omitted, reads CYBSIM_MODEL."
        ),
    )
    parser.add_argument(
        "--cybsim-lib",
        default=str(cybsim_root()),
        help="Path to CybSim library folder containing package.mo (default: repo ./CybSim).",
    )
    parser.add_argument(
        "--out",
        default=str(fmu_output_root()),
        help=(
            "Output directory (relative to workspace or absolute). "
            "Default: models/models_mo/fmu"
        ),
    )
    parser.add_argument("--type", default=os.environ.get("FMU_TYPE", "me"), choices=["me", "cs", "me_cs"])
    parser.add_argument("--version", default=os.environ.get("FMU_VERSION", "2.0"))
    parser.add_argument("--suffix", default=os.environ.get("FMU_SUFFIX", ""))
    parser.add_argument("--clean", action="store_true", help="Delete existing FMU before export.")
    parser.add_argument(
        "--omc-flag",
        action="append",
        default=[],
        metavar="OPTION",
        help=(
            "OpenModelica command-line option applied via setCommandLineOptions before the "
            "build, e.g. --omc-flag=-d=evaluateAllParameters. Repeatable. Omitted by default, "
            "so the compiler's own defaults apply. Record any option used in the artifact's "
            "provenance."
        ),
    )

    args = parser.parse_args()

    cybsim_lib_dir = Path(args.cybsim_lib)
    out_dir = Path(args.out)
    suffix = args.suffix.strip() or None

    omc = _make_omc_session()

    print("OMC version:", omc.sendExpression("getVersion()"))
    try:
        print("Has OM.Scripting:", bool(omc.sendExpression("list(OpenModelica.Scripting)")))
    except Exception:
        pass

    _load_libraries(omc, cybsim_lib_dir=cybsim_lib_dir)

    if args.list:
        roots = _parse_roots(args.roots)
        models = list_models_livingstructures(omc, roots=roots)
        print("\nAvailable candidate models (filtered by roots + non-partial model classes):\n")
        for m in models:
            print(f"  {m}")
        return 0

    model = (args.model or "").strip()
    if not model:
        raise SystemExit("ERROR: model not provided. Use --model or set CYBSIM_MODEL.")

    exists = _omc_class_exists(omc, model)
    if not exists:
        raise SystemExit(f"ERROR: Model '{model}' does not exist in loaded libraries.")

    fmu_path = export_fmu(
        omc,
        model=model,
        out_dir=out_dir,
        fmu_type=args.type,
        version=args.version,
        suffix=suffix,
        clean=args.clean,
        compiler_options=tuple(args.omc_flag or ()),
    )
    print(f"FMU exported: {fmu_path}")
    if args.omc_flag:
        print(f"OMC compiler options applied: {' '.join(args.omc_flag)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

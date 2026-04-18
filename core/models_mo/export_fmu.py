"""models_mo/export_fmu.py

CLI utility to list and export FMUs from the CybSim Modelica library using OpenModelica via
OMPython.

Core features
-------------
- Loads CybSim by loading its `package.mo` (portable; no MODELICAPATH required).
- Attempts to load the Modelica Standard Library (MSL) via `loadModel(Modelica)`; warns if
  not available.
- Lists models under selected package roots.
- Filters listed models to:
    * instantiable `model` classes (non-partial)
    * direct inheritance: Modelica source contains `extends ... livingStructures`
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
- FMU_OUT_DIR    : output directory (default: "models_mo/models/fmu")
- FMU_TYPE       : "me" or "cs" (default: "me")
- FMU_VERSION    : FMI version string (default: "2.0")
- FMU_SUFFIX     : optional suffix appended to FMU filename

Notes
-----
- Some OpenModelica versions do not support `outputDirectory` for buildModelFMU; this script uses cd().
- The livingStructures filter is based on direct textual inheritance (source contains
  `extends livingStructures;`). Indirect inheritance is not evaluated.
- If `loadModel(Modelica)` returns false, the script warns; exports may still succeed if
  MSL is not required by the target model/library.
"""

from __future__ import annotations

import argparse
import os
import re
from pathlib import Path
from typing import Iterable, Optional

from OMPython import OMCSessionZMQ

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CYBSIM_LIB = PROJECT_ROOT / "CybSim"
DEFAULT_FMU_OUT_DIR = Path(__file__).resolve().parent / "models" / "fmu"

_EXTENDS_LS = re.compile(r"\bextends\s+([A-Za-z_]\w*\.)*livingStructures\b", re.IGNORECASE)


def _norm_path(p: str) -> str:
    """Normalize paths for OpenModelica (prefers forward slashes)."""
    return p.replace("\\", "/")


def _parse_roots(s: str) -> list[str]:
    """Parse a roots string using separators: whitespace, comma, semicolon."""
    s = (s or "").strip()
    if not s:
        return []
    parts = re.split(r"[,\s;]+", s)
    return [p for p in parts if p]


def _load_libraries(omc: OMCSessionZMQ, *, cybsim_lib_dir: Path) -> Path:
    """Load MSL (best-effort) and CybSim from a folder containing package.mo."""
    cybsim_lib_dir = cybsim_lib_dir.resolve()
    if not cybsim_lib_dir.exists():
        raise FileNotFoundError(f"CybSim lib dir not found: {cybsim_lib_dir}")

    package_mo = cybsim_lib_dir / "package.mo"
    if not package_mo.exists():
        raise FileNotFoundError(f"package.mo not found in: {cybsim_lib_dir}")

    ok_msl = omc.sendExpression("loadModel(Modelica)")
    if not ok_msl:
        print(
            "WARNING: loadModel(Modelica) returned false. "
            "If CybSim depends on MSL, export may fail. "
            "Check OpenModelica installation / MODELICAPATH."
        )
        try:
            mp = omc.sendExpression("getModelicaPath()")
            print(f"ModelicaPath: {mp}")
        except Exception:
            pass

    pkg_path = _norm_path(str(package_mo))
    ok_cybsim = omc.sendExpression(f'loadFile("{pkg_path}")')
    if not ok_cybsim:
        msg = omc.sendExpression("getErrorString()")
        raise RuntimeError(f"Failed to load CybSim from {package_mo}\n{msg}")

    return package_mo


def list_models_livingstructures(omc: OMCSessionZMQ, *, roots: Iterable[str]) -> list[str]:
    """Return models under `roots` that are non-partial and directly extend livingStructures."""
    roots = list(roots)

    classes: list[str] = []
    for root in roots:
        sub = omc.sendExpression(f"getClassNames({root}, recursive=true)")
        if sub:
            classes.extend(sub)

    candidates: list[str] = []
    for cls in classes:
        try:
            if omc.sendExpression(f"isModel({cls})") and not omc.sendExpression(f"isPartial({cls})"):
                candidates.append(cls)
        except Exception:
            continue

    out: list[str] = []
    for cls in candidates:
        try:
            txt = omc.sendExpression(f"list({cls})") or ""
        except Exception:
            continue
        if _EXTENDS_LS.search(txt):
            out.append(cls)

    return sorted(out)

def _omc_class_exists(omc, class_name: str) -> bool:
    """Best-effort check that a Modelica class exists in the loaded OMC environment.

    OpenModelica scripting APIs differ across versions. Some provide `existClass`,
    while others do not expose `classExists`. We therefore try:
      1) existClass(<name>)
      2) checkModel(<name>)   (best-effort; may compile)
      3) list(<name>)         (returns source if available)
    """
    class_name = (class_name or "").strip()
    if not class_name:
        return False

    try:
        res = omc.sendExpression(f"existClass({class_name})")
        if isinstance(res, bool):
            return res
    except Exception:
        pass

    try:
        res = omc.sendExpression(f"checkModel({class_name})")
        if isinstance(res, bool):
            return res
        if res:
            return True
    except Exception:
        pass

    try:
        txt = omc.sendExpression(f"list({class_name})")
        return bool(txt)
    except Exception:
        return False


def export_fmu(
    omc: OMCSessionZMQ,
    *,
    model: str,
    out_dir: Path,
    fmu_type: str = "me",
    version: str = "2.0",
    suffix: Optional[str] = None,
    clean: bool = False,
) -> Path:
    """Export `model` to an FMU file and return the resulting path."""
    if fmu_type not in {"me", "cs", "me_cs"}:
        raise ValueError("fmu_type must be 'me', 'cs', or 'me_cs'")

    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    safe_model = model.replace(".", "_")
    fmu_name = safe_model + (f"__{suffix}" if suffix else "")
    fmu_path = out_dir / f"{fmu_name}.fmu"

    if clean and fmu_path.exists():
        fmu_path.unlink()

    out_path_str = _norm_path(str(out_dir))

    # OpenModelica's buildModelFMU signature differs across versions. In particular, some
    # builds do NOT support an `outputDirectory` argument. To keep the script compatible,
    # we set the destination by temporarily changing the OMC working directory via
    # OpenModelica.Scripting.cd(), then call buildModelFMU without `outputDirectory`.
    cmd = (
        f'OpenModelica.Scripting.buildModelFMU({model}, version="{version}", fmuType="{fmu_type}", '
        f'fileNamePrefix="{fmu_name}")'
    )

    old_cwd = None
    res = None
    try:
        # Get current working directory (cd("") returns the current directory)
        old_cwd = omc.sendExpression('OpenModelica.Scripting.cd("")')
        omc.sendExpression(f'OpenModelica.Scripting.cd("{out_path_str}")')
        res = omc.sendExpression(cmd)
    except Exception as e:
        # Read errors in RAW mode to avoid OMPython parsing issues.
        try:
            omc_err_raw = omc.sendExpression("getErrorString()", parsed=False)
        except Exception as ee:
            omc_err_raw = f"<getErrorString failed: {ee}>"
        raise RuntimeError(
            "FMU export failed.\n"
            f"CMD: {cmd}\n"
            f"EXC: {e}\n"
            f"getErrorString() raw: {omc_err_raw!r}"
        ) from e
    finally:
        # Restore working directory (best-effort, do not mask the original error)
        if old_cwd:
            try:
                old_cwd_str = str(old_cwd).strip().strip('"')
                omc.sendExpression(f'OpenModelica.Scripting.cd("{_norm_path(old_cwd_str)}")')
            except Exception:
                pass

    # buildModelFMU should return the generated FMU filename (often an absolute path)
    res_path: Optional[Path] = None
    if isinstance(res, str):
        res_str = res.strip().strip('"')
        if res_str:
            rp = Path(res_str)
            res_path = rp if rp.is_absolute() else (out_dir / rp)



    # Prefer the path returned by buildModelFMU, but keep the deterministic expected name
    # as a fallback (some OMC builds may return only the prefix or a relative path).
    candidate = res_path or fmu_path

    if not candidate.exists():
        try:
            msg_raw = omc.sendExpression("getErrorString()", parsed=False)
        except Exception:
            msg_raw = "<getErrorString parse failed>"
        raise RuntimeError(
            "FMU export did not produce expected file:\n"
            f"  expected: {fmu_path}\n"
            f"  returned: {res!r}\n"
            f"  checked: {candidate}\n"
            f"  OpenModelica errors (raw):\n{msg_raw}"
        )

    return candidate


def main() -> int:
    parser = argparse.ArgumentParser(description="Export FMU via OpenModelica/OMPython.")
    parser.add_argument("--list", action="store_true", help="List available models (filtered) and exit.")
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
        default=os.environ.get("CYBSIM_LIB", str(DEFAULT_CYBSIM_LIB)),
        help="Path to CybSim library folder containing package.mo (default: repo ./CybSim).",
    )
    parser.add_argument(
        "--out",
        default=os.environ.get("FMU_OUT_DIR", str(DEFAULT_FMU_OUT_DIR)),
        help="Output directory (relative to workspace or absolute). Default: models_mo/models/fmu",
    )
    parser.add_argument("--type", default=os.environ.get("FMU_TYPE", "me"), choices=["me", "cs", "me_cs"])
    parser.add_argument("--version", default=os.environ.get("FMU_VERSION", "2.0"))
    parser.add_argument("--suffix", default=os.environ.get("FMU_SUFFIX", ""))
    parser.add_argument("--clean", action="store_true", help="Delete existing FMU before export.")

    args = parser.parse_args()

    cybsim_lib_dir = Path(args.cybsim_lib)
    out_dir = Path(args.out)
    suffix = args.suffix.strip() or None

    omc = OMCSessionZMQ()
    
    print("OMC version:", omc.sendExpression("getVersion()"))
    try:
        print("Has OM.Scripting:", bool(omc.sendExpression("list(OpenModelica.Scripting)")))
    except Exception:
        pass
    

    
    _load_libraries(omc, cybsim_lib_dir=cybsim_lib_dir)

    if args.list:
        roots = _parse_roots(args.roots)
        models = list_models_livingstructures(omc, roots=roots)
        print("\nAvailable models (filtered by roots + extends livingStructures):\n")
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
    )
    print(f"FMU exported: {fmu_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

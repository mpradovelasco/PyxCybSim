"""
FMU utilities for CybSim / Modelica-derived models.

Location / conventions (project-relative):
- This module is stored in: <project_root>/models_mo/fmu_tools.py
- FMUs are stored under:    <project_root>/models_mo/models/**/**/*.fmu
  e.g. <project_root>/models_mo/models/ryu2022/<...>/model.fmu

Main capabilities:
- Discover FMUs recursively under models_mo/models/
- Inspect modelDescription.xml (variables, inputs/outputs/parameters, FMI type)
- Simulate FMUs using FMPy for both:
  - ME (Model Exchange): external solver (default CVode via FMPy)
  - CS (Co-Simulation): internal solver (FMU does doStep)

Notes on OpenModelica exports:
- ME FMUs expose continuous states and derivatives; algebraics are typically
  internal. The integrator is chosen by the host (FMPy).
- CS FMUs integrate internally; you choose a communication step size.

Dependencies:
- Required for simulation/inspection: fmpy
- Optional for DataFrame convenience: pandas
- Optional for plotting helpers: matplotlib (only used in notebook/examples)

API is designed to be lightweight and robust for exploratory workflows and CI smoke tests.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Literal, Optional, Sequence, Any, Dict, Tuple, List

import zipfile
import xml.etree.ElementTree as ET


FMIInterface = Literal["me", "cs", "both", "either"]
PreferInterface = Literal["auto", "me", "cs"]


def _project_root_from_models_mo() -> Path:
    # models_mo/ is expected to be directly under project root
    return Path(__file__).resolve().parents[1]


def default_fmu_root() -> Path:
    """Return default FMU root folder: <project_root>/models_mo/models"""
    return Path(__file__).resolve().parent / "models"


@dataclass(frozen=True)
class FMUInfo:
    path: Path
    fmi_version: Optional[str]
    has_me: bool
    has_cs: bool
    model_name: Optional[str] = None
    description: Optional[str] = None

    @property
    def interface(self) -> str:
        if self.has_me and self.has_cs:
            return "both"
        if self.has_me:
            return "me"
        if self.has_cs:
            return "cs"
        return "none"


def find_fmus(
    root: Optional[Path] = None,
    *,
    pattern: str = "*.fmu",
) -> List[Path]:
    """
    Recursively list FMU files under `root` (default: models_mo/models).

    Returns a sorted list of Paths.
    """
    root = default_fmu_root() if root is None else Path(root)
    if not root.exists():
        return []
    return sorted(p for p in root.rglob(pattern) if p.is_file())


def read_model_description_xml(fmu_path: Path) -> str:
    """Read modelDescription.xml content from an FMU (zip)."""
    fmu_path = Path(fmu_path)
    with zipfile.ZipFile(fmu_path, "r") as z:
        xml = z.read("modelDescription.xml")
    return xml.decode("utf-8", errors="replace")


def inspect_fmu(fmu_path: Path) -> FMUInfo:
    """
    Inspect an FMU by parsing modelDescription.xml (no FMPy required).

    Detects if the FMU exposes ModelExchange and/or CoSimulation interfaces.
    """
    fmu_path = Path(fmu_path)
    xml = read_model_description_xml(fmu_path)
    root = ET.fromstring(xml)

    ns = ""
    if root.tag.startswith("{"):
        ns = root.tag.split("}")[0] + "}"

    has_me = root.find(f"{ns}ModelExchange") is not None
    has_cs = root.find(f"{ns}CoSimulation") is not None

    return FMUInfo(
        path=fmu_path,
        fmi_version=root.attrib.get("fmiVersion"),
        has_me=has_me,
        has_cs=has_cs,
        model_name=root.attrib.get("modelName"),
        description=root.attrib.get("description"),
    )


def _require_fmpy():
    try:
        import fmpy  # noqa: F401
    except Exception as e:
        raise ModuleNotFoundError(
            "fmpy is required for this operation. Install with:\n"
            "  conda install -c conda-forge fmpy\n"
            "or\n"
            "  pip install fmpy"
        ) from e


def read_model_description(fmu_path: Path):
    """
    Read and return FMPy model description object.

    This exposes rich info (modelVariables, modelExchange/coSimulation, etc.).
    """
    _require_fmpy()
    from fmpy import read_model_description as _rmd

    return _rmd(str(Path(fmu_path)))


def variables_table(
    fmu_path: Path,
    *,
    include_alias: bool = False,
):
    """
    Return a table of variables.

    If pandas is available, returns a pandas.DataFrame.
    Otherwise returns a list[dict].
    """
    md = read_model_description(fmu_path)

    rows: List[Dict[str, Any]] = []
    for v in md.modelVariables:
        # v.type is an object like Real/Integer/...; in FMPy it compares as string sometimes.
        vtype = getattr(v, "type", None)
        if vtype is None:
            vtype_name = None
        else:
            # Robust: Real is often represented as string "Real" when printed
            vtype_name = getattr(vtype, "__name__", None) or str(vtype)

        row = {
            "name": v.name,
            "type": vtype_name,
            "causality": getattr(v, "causality", None),
            "variability": getattr(v, "variability", None),
            "initial": getattr(v, "initial", None),
            "start": getattr(v, "start", None),
            "unit": getattr(v, "unit", None),
            "description": getattr(v, "description", None),
        }
        if include_alias:
            row["alias"] = getattr(v, "alias", None)
        rows.append(row)

    try:
        import pandas as pd  # type: ignore
        return pd.DataFrame(rows)
    except Exception:
        return rows


def list_by_causality(fmu_path: Path) -> Dict[str, List[str]]:
    """Convenience: return names grouped into inputs/outputs/parameters/locals."""
    md = read_model_description(fmu_path)
    groups: Dict[str, List[str]] = {"input": [], "output": [], "parameter": [], "local": []}
    for v in md.modelVariables:
        c = getattr(v, "causality", None) or "local"
        if c not in groups:
            groups[c] = []
        groups[c].append(v.name)
    for k in groups:
        groups[k].sort()
    return groups


def choose_interface(md, prefer: PreferInterface = "auto") -> Optional[str]:
    """
    Decide which FMI interface to use with FMPy.

    Returns:
      - "ModelExchange" or "CoSimulation" (strings as expected by FMPy), or None (let FMPy decide)
    """
    has_me = md.modelExchange is not None
    has_cs = md.coSimulation is not None

    if prefer == "auto":
        # Prefer ME if present (more control via solver/tolerances), else CS
        if has_me:
            return "ModelExchange"
        if has_cs:
            return "CoSimulation"
        return None

    if prefer == "me":
        return "ModelExchange" if has_me else None
    if prefer == "cs":
        return "CoSimulation" if has_cs else None
    return None


def simulate(
    fmu_path: Path,
    *,
    start_time: float = 0.0,
    stop_time: float = 1.0,
    step_size: float = 0.1,
    outputs: Optional[Sequence[str]] = None,
    prefer: PreferInterface = "auto",
    solver: str = "CVode",
    relative_tolerance: Optional[float] = None,
    absolute_tolerance: Optional[float] = None,
    start_values: Optional[Dict[str, Any]] = None,
    debug_logging: bool = False,
) -> Any:
    """
    Simulate an FMU (ME or CS) using FMPy.

    Parameters
    ----------
    prefer:
        - "auto": prefer ME if available, else CS
        - "me": force ME if available
        - "cs": force CS if available

    solver:
        Only meaningful for ME; ignored for CS by FMPy.

    tolerances:
        Only meaningful for ME; FMPy forwards these to the integrator.

    start_values:
        Dict of variable start values / parameters / inputs to apply at initialization.

    Returns
    -------
    Numpy structured array as returned by fmpy.simulate_fmu().
    """
    _require_fmpy()
    from fmpy import simulate_fmu

    fmu_path = Path(fmu_path)
    md = read_model_description(fmu_path)
    fmi_type = choose_interface(md, prefer=prefer)  # "ModelExchange" / "CoSimulation" / None

    kwargs: Dict[str, Any] = {
        "filename": str(fmu_path),
        "start_time": float(start_time),
        "stop_time": float(stop_time),
        "step_size": float(step_size),
        "output": list(outputs) if outputs else None,
        "start_values": dict(start_values) if start_values is not None else {},
        "debug_logging": bool(debug_logging),
    }

    # ME-specific knobs (safe to pass; but some FMPy versions may not accept them)
    if solver is not None:
        kwargs["solver"] = solver
    if relative_tolerance is not None:
        kwargs["relative_tolerance"] = float(relative_tolerance)
    if absolute_tolerance is not None:
        kwargs["absolute_tolerance"] = float(absolute_tolerance)

    # Interface selection (safe: but some FMPy versions use 'fmi_type', some may not)
    if fmi_type is not None:
        kwargs["fmi_type"] = fmi_type

    # Call with graceful fallback if older/newer FMPy signature differs
    try:
        return simulate_fmu(**kwargs)
    except TypeError as e:
        # Remove arguments that commonly vary across FMPy versions
        for k in ["fmi_type", "absolute_tolerance", "debug_logging"]:
            kwargs.pop(k, None)
        return simulate_fmu(**kwargs)


def result_to_dataframe(result: Any):
    """
    Convert simulate() result to pandas DataFrame if pandas available, else return result.

    Result from FMPy is typically a numpy structured array with fields including 'time'.
    """
    try:
        import pandas as pd  # type: ignore
        return pd.DataFrame(result)
    except Exception:
        return result


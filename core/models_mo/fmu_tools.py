"""
FMU utilities for CybSim / Modelica-derived models.

Location / conventions (project-relative):
- This module is stored in: <project_root>/core/models_mo/fmu_tools.py
- FMUs are stored under:    <project_root>/core/models_mo/models/**/*.fmu
  e.g. <project_root>/core/models_mo/models/fmu/ryu2022/<...>/model.fmu

Main capabilities:
- Discover FMUs recursively under core/models_mo/models/
- Inspect modelDescription.xml (variables, inputs/outputs/parameters, FMI type)
- Simulate FMUs using FMPy for both:
  - ME (Model Exchange): external solver (default CVode via FMPy)
  - CS (Co-Simulation): internal solver (FMU does doStep)

Notes on OpenModelica exports:
- ME FMUs expose continuous states and derivatives; algebraics are typically
  internal. The integrator is chosen by the host (FMPy).
- CS FMUs integrate internally; you choose a communication step size.

Dependencies:
- Required for runtime simulation and FMPy metadata helpers: fmpy
- Optional for DataFrame convenience: pandas
- Optional for plotting helpers: matplotlib (only used in notebook/examples)

API is designed to be lightweight and robust for exploratory workflows and CI smoke tests.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional, Sequence, Any, Dict, List

from .config import fmu_models_root
from .fmu_runtime import (
    FMPyRuntimeBackend,
    FMUSimulationRequest,
    inspect_fmu_xml,
    read_model_description_xml as _read_model_description_xml,
)


FMIInterface = Literal["me", "cs", "both", "either"]
PreferInterface = Literal["auto", "me", "cs"]


def default_fmu_root() -> Path:
    """Return default FMU root folder: <project_root>/core/models_mo/models."""
    return fmu_models_root()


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
    Recursively list FMU files under `root` (default: core/models_mo/models).

    Returns a sorted list of Paths.
    """
    root = default_fmu_root() if root is None else Path(root)
    if not root.exists():
        return []
    return sorted(p for p in root.rglob(pattern) if p.is_file())


def read_model_description_xml(fmu_path: Path) -> str:
    """Read modelDescription.xml content from an FMU (zip)."""
    return _read_model_description_xml(fmu_path)


def inspect_fmu(fmu_path: Path) -> FMUInfo:
    """
    Inspect an FMU by parsing modelDescription.xml (no FMPy required).

    Detects if the FMU exposes ModelExchange and/or CoSimulation interfaces.
    """
    metadata = inspect_fmu_xml(fmu_path)

    return FMUInfo(
        path=Path(fmu_path),
        fmi_version=metadata.fmi_version,
        has_me=metadata.has_model_exchange is True,
        has_cs=metadata.has_co_simulation is True,
        model_name=metadata.model_name,
        description=metadata.description,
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
    fmu_path = Path(fmu_path)
    md = read_model_description(fmu_path)
    fmi_type = choose_interface(md, prefer=prefer)  # "ModelExchange" / "CoSimulation" / None

    backend_options: Dict[str, Any] = {
        "solver": solver,
        "relative_tolerance": relative_tolerance,
        "debug_logging": debug_logging,
        "fmi_type": fmi_type,
    }
    if absolute_tolerance is not None:
        backend_options["absolute_tolerance"] = absolute_tolerance

    result = FMPyRuntimeBackend().simulate(
        FMUSimulationRequest(
            fmu_path=fmu_path,
            start_time=start_time,
            stop_time=stop_time,
            output_interval=step_size,
            start_values=start_values or {},
            output_variables=tuple(outputs or ()),
            backend_options=backend_options,
        )
    )

    try:
        import numpy as np

        dtype = [("time", float), *[(name, object) for name in result.variables]]
        rows = []
        for index, t_value in enumerate(result.time):
            rows.append((t_value, *[values[index] for values in result.variables.values()]))
        return np.array(rows, dtype=dtype)
    except Exception:
        return result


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

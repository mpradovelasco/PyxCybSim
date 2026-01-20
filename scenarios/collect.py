"""scenarios.collect

Transformation of simulation outputs into datasets and file exports.

Formats
-------
Wide
  One row per case, suitable for CSV/Excel. Columns include:
  - parameters: `p_<name>`
  - metrics: `m_<name>`
  - sampled outputs: `y_<var>_t<index>`

Long
  Tidy format for plotting. Rows are (case_id, time_h, variable, value) with
  optional parameters as extra columns.

PKNCA
  Two dataframes that follow the conventions used by the R package PKNCA:
  - concentration frame: columns (subject, time, conc, analyte)
  - dose frame: columns (subject, time, dose, route)

The PKNCA format is intended to let you call PKNCA downstream without any
restructuring. The experiment scripts choose which analytes/observables become
"conc".
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, Iterable, Sequence, Tuple

import numpy as np

import pandas as pd
from scipy.io import savemat

from scenarios.run import ResultCase
from scenarios.protocols import DoseRegimen


def _flatten_params(params: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for k, v in params.items():
        if hasattr(v, "to"):
            out[f"p_{k}"] = float(v.magnitude)
            out[f"p_{k}__unit"] = str(v.units)
        else:
            out[f"p_{k}"] = v
    return out


def to_wide_dataframe(results: Sequence[ResultCase]) -> pd.DataFrame:
    """Build a wide virtual-patient dataset."""
    if len(results) == 0:
        return pd.DataFrame()

    rows: list[Dict[str, Any]] = []
    for r in results:
        row: Dict[str, Any] = {"case_id": r.case_id}
        row.update(_flatten_params(r.params))
        for mk, mv in (r.metrics or {}).items():
            row[f"m_{mk}"] = mv
        # sampled outputs
        for var, y in r.y.items():
            y = np.asarray(y, dtype=float).reshape(-1)
            for j, val in enumerate(y):
                row[f"y_{var}_t{j:03d}"] = float(val)
        rows.append(row)

    df = pd.DataFrame(rows)
    return df


def to_long_dataframe(
    results: Sequence[ResultCase],
    *,
    include_params: bool = True,
) -> pd.DataFrame:
    """Build a tidy dataset with one row per (case_id, time, variable)."""
    if len(results) == 0:
        return pd.DataFrame()

    rows: list[Dict[str, Any]] = []
    for r in results:
        t = np.asarray(r.t_sample_h, dtype=float).reshape(-1)
        pcols = _flatten_params(r.params) if include_params else {}
        for var, y in r.y.items():
            y = np.asarray(y, dtype=float).reshape(-1)
            if y.size != t.size:
                raise ValueError(f"Variable '{var}' has {y.size} points but time has {t.size}.")
            for ti, yi in zip(t, y):
                row = {"case_id": r.case_id, "time_h": float(ti), "variable": var, "value": float(yi)}
                row.update(pcols)
                rows.append(row)

    return pd.DataFrame(rows)


def to_pkmetrics_payload(results: Sequence[ResultCase]) -> list[Dict[str, Any]]:
    """Third format compatible with the project metrics pipeline.

    Returns a list of dicts, one per case, each with:
      - case_id
      - params
      - t_sample_h
      - y (dict)
      - metrics

    This keeps structure intact for direct consumption by Python metric code.
    """
    return [
        {
            "case_id": r.case_id,
            "params": r.params,
            "t_sample_h": np.asarray(r.t_sample_h, dtype=float),
            "y": {k: np.asarray(v, dtype=float) for k, v in r.y.items()},
            "metrics": dict(r.metrics or {}),
            "meta": dict(r.meta or {}),
        }
        for r in results
    ]


def to_pknca_frames(
    results: Sequence[ResultCase],
    *,
    regimen: DoseRegimen,
    analyte_map: Dict[str, str] | None = None,
    conc_observables: Sequence[str] = ("D_c",),
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Create (concentration_df, dose_df) for PKNCA.

    Parameters
    ----------
    analyte_map:
        Optional mapping observable -> analyte label.
    conc_observables:
        Which observables from `ResultCase.y` should be emitted as concentrations.

    Returns
    -------
    conc_df:
        Columns: subject, time, conc, analyte
    dose_df:
        Columns: subject, time, dose, route
    """
    analyte_map = dict(analyte_map or {})
    conc_rows: list[Dict[str, Any]] = []
    for r in results:
        t = np.asarray(r.t_sample_h, dtype=float)
        for obs in conc_observables:
            if obs not in r.y:
                continue
            y = np.asarray(r.y[obs], dtype=float)
            label = analyte_map.get(obs, obs)
            for ti, ci in zip(t, y):
                conc_rows.append({"subject": r.case_id, "time": float(ti), "conc": float(ci), "analyte": label})

    dose_rows: list[Dict[str, Any]] = []
    for r in results:
        for ev in regimen.sorted().events:
            dose_rows.append({"subject": r.case_id, "time": float(ev.time_h), "dose": float(ev.amount_mg), "route": ev.route})

    return pd.DataFrame(conc_rows), pd.DataFrame(dose_rows)


def save_csv(df: pd.DataFrame, path: str) -> None:
    df.to_csv(path, index=False)


def save_excel(
    *,
    path: str,
    wide: pd.DataFrame | None = None,
    long: pd.DataFrame | None = None,
    conc_pknca: pd.DataFrame | None = None,
    dose_pknca: pd.DataFrame | None = None,
) -> None:
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        if wide is not None:
            wide.to_excel(w, sheet_name="wide", index=False)
        if long is not None:
            long.to_excel(w, sheet_name="long", index=False)
        if conc_pknca is not None:
            conc_pknca.to_excel(w, sheet_name="pknca_conc", index=False)
        if dose_pknca is not None:
            dose_pknca.to_excel(w, sheet_name="pknca_dose", index=False)


def save_mat(
    *,
    path: str,
    results: Sequence[ResultCase],
) -> None:
    """Save a compact .mat structure.

    The structure is:
      - case_id: list of strings
      - t_sample_h: 1D array (assumed common)
      - y: dict var -> 2D array (n_cases, n_times)
      - params: dict param -> 1D array (n_cases)
      - metrics: dict metric -> 1D array (n_cases)
    """
    if len(results) == 0:
        raise ValueError("No results to save")

    case_ids = [r.case_id for r in results]
    t = np.asarray(results[0].t_sample_h, dtype=float)

    # y arrays
    vars_all = sorted({k for r in results for k in r.y.keys()})
    y_dict: Dict[str, np.ndarray] = {}
    for var in vars_all:
        mat = np.full((len(results), t.size), np.nan, dtype=float)
        for i, r in enumerate(results):
            if var in r.y:
                mat[i, :] = np.asarray(r.y[var], dtype=float)
        y_dict[var] = mat

    # params and metrics (scalars)
    params_all = sorted({k for r in results for k in r.params.keys()})
    p_dict: Dict[str, np.ndarray] = {}
    for k in params_all:
        arr = np.empty(len(results), dtype=float)
        for i, r in enumerate(results):
            v = r.params.get(k, np.nan)
            arr[i] = float(v.magnitude) if hasattr(v, "to") else float(v)
        p_dict[k] = arr

    metrics_all = sorted({k for r in results for k in (r.metrics or {}).keys()})
    m_dict: Dict[str, np.ndarray] = {}
    for k in metrics_all:
        arr = np.empty(len(results), dtype=float)
        for i, r in enumerate(results):
            v = (r.metrics or {}).get(k, np.nan)
            arr[i] = float(v) if v is not None else np.nan
        m_dict[k] = arr

    savemat(
        path,
        {
            "case_id": np.array(case_ids, dtype=object),
            "t_sample_h": t,
            "y": y_dict,
            "params": p_dict,
            "metrics": m_dict,
        },
    )

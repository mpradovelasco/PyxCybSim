from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional, Sequence, Union, Literal
from pathlib import Path
import json

import numpy as np
import pandas as pd

try:
    from scipy.io import savemat
except Exception:  # pragma: no cover
    savemat = None  # type: ignore

from .runners import ResultCase, FailedCase, RunOutcome
from .dose_events import DoseEvent, UFunctionEvent, DoseLikeEvent, normalize_event


# ------------------------
# Variable specification
# ------------------------

@dataclass(frozen=True)
class VarSpec:
    """
    Variable to extract from a simulation result.

    name:
        Column/variable name (e.g., "CONC", "A_central").
    extractor:
        Callable (t, sim_result) -> 1D array-like / scalar / pint.Quantity
        of length len(t_out), where t is the output time vector in float
        (units handled upstream).
    target_unit:
        Optional unit string used when extractor returns a pint.Quantity.
        If provided, the quantity is converted to this unit before exporting.
        A dimensionality mismatch raises an exception.
    label:
        Optional human-readable label/metadata.
    """

    name: str
    extractor: Callable[[np.ndarray, Any], Any]
    target_unit: str | None = None
    label: str | None = None


@dataclass(frozen=True)
class NormalizedVar:
    values: np.ndarray
    unit: str | None


def _normalize_var_output(x: Any, *, target_unit: str | None = None) -> NormalizedVar:
    """
    Normalize extractor output to float ndarray plus optional unit metadata.

    Accepted outputs:
    - scalar / list / ndarray
    - pint.Quantity-like objects exposing `.magnitude`, `.units`, and `.to(...)`

    If `target_unit` is provided and `x` is a quantity, conversion is attempted.
    Pint will raise on dimensional inconsistency; we intentionally let that
    propagate with a clearer message.
    """
    unit: str | None = None

    if hasattr(x, "magnitude") and hasattr(x, "units"):
        q = x
        if target_unit is not None:
            try:
                q = q.to(target_unit)
            except Exception as exc:
                raise ValueError(
                    f"Extractor returned quantity with unit {getattr(x, 'units', None)!s} "
                    f"which cannot be converted to target_unit={target_unit!r}."
                ) from exc
        unit = str(q.units)
        arr = np.asarray(q.magnitude, dtype=float)
        return NormalizedVar(values=arr, unit=unit)

    arr = np.asarray(x, dtype=float)
    return NormalizedVar(values=arr, unit=None)


def _as_float_array(x: Any) -> np.ndarray:
    # Backward-compatible helper for internal numeric arrays / t vectors.
    if hasattr(x, "magnitude"):
        x = x.magnitude
    return np.asarray(x, dtype=float)


def _get_sim_t(res: Any) -> np.ndarray:
    if not hasattr(res, "t"):
        raise AttributeError("simulation result has no attribute 't'")
    return _as_float_array(res.t)


def _interp_sample(
    t_src: np.ndarray,
    y_src: np.ndarray,
    t_req: np.ndarray,
    *,
    tol: float,
    interp: Literal["linear", "zoh"] = "linear",
) -> np.ndarray:
    """
    Sample y(t) at requested times.

    - If |t_req - t_src| <= tol for some knot, snap to that knot.
    - Otherwise interpolate:
        linear or ZOH-left.
    """
    t_src = np.asarray(t_src, float)
    y_src = np.asarray(y_src, float)
    t_req = np.asarray(t_req, float)

    if t_src.ndim != 1:
        raise ValueError("t_src must be 1D")
    if y_src.shape[0] != t_src.size:
        raise ValueError("y_src length mismatch")

    out = np.empty_like(t_req, dtype=float)

    # fast snapping by searchsorted
    idx = np.searchsorted(t_src, t_req)
    for i, (tr, j) in enumerate(zip(t_req, idx)):
        cand = []
        if 0 <= j < t_src.size:
            cand.append(j)
        if j - 1 >= 0:
            cand.append(j - 1)
        best = None
        best_dt = None
        for k in cand:
            dt = abs(tr - t_src[k])
            if best is None or dt < best_dt:
                best = k
                best_dt = dt
        if best_dt is not None and best_dt <= tol:
            out[i] = y_src[best]  # snap
        else:
            # interpolate
            if tr <= t_src[0]:
                out[i] = y_src[0]
            elif tr >= t_src[-1]:
                out[i] = y_src[-1]
            else:
                k = max(0, j - 1)
                if interp == "zoh":
                    out[i] = y_src[k]
                else:
                    t0, t1 = t_src[k], t_src[k + 1]
                    y0, y1 = y_src[k], y_src[k + 1]
                    a = (tr - t0) / (t1 - t0)
                    out[i] = (1 - a) * y0 + a * y1
    return out


# -----------------------------------
# Outcomes -> long-form dataframe
# -----------------------------------

def outcomes_to_long_dataframe(
    outcomes: Sequence[RunOutcome],
    *,
    vars: Sequence[VarSpec],
    id_from_meta: str = "ID",
    meta_cols: Sequence[str] = (),
    sample_times: Optional[Sequence[float]] = None,
    tol: float = 0.0,
    interp: Literal["linear", "zoh"] = "linear",
    include_failed: bool = False,
) -> pd.DataFrame:
    """
    Convert outcomes into a long-form DataFrame.

    Output columns:
      - CASE_IDX: index in outcomes
      - ID: from case.meta[id_from_meta] if present else case index
      - TIME: sampled time
      - VAR: variable name
      - VALUE: variable value
      - UNIT: unit string when available (None otherwise)
      - LABEL: optional variable label metadata
      - plus meta_cols (if present in case.meta)

    If sample_times is None, uses the simulation output grid.
    """
    rows: list[dict[str, Any]] = []

    for case_idx, oc in enumerate(outcomes):
        if isinstance(oc, FailedCase):
            if include_failed:
                rows.append(
                    {
                        "CASE_IDX": case_idx,
                        "ID": None,
                        "TIME": np.nan,
                        "VAR": "__FAILED__",
                        "VALUE": np.nan,
                        "UNIT": None,
                        "LABEL": None,
                        "error_type": oc.error_type,
                        "error_msg": oc.error_msg,
                    }
                )
            continue

        assert isinstance(oc, ResultCase)
        case = oc.case
        res = oc.result

        t_src = _get_sim_t(res)
        if sample_times is None:
            t_req = t_src
        else:
            t_req = np.asarray(sample_times, float)

        _id = case.meta.get(id_from_meta, case_idx)
        base_meta = {k: case.meta.get(k, None) for k in meta_cols}
        base_meta.update({"CASE_IDX": case_idx, "ID": _id})

        for vs in vars:
            norm = _normalize_var_output(vs.extractor(t_src, res), target_unit=vs.target_unit)
            y_src = np.asarray(norm.values, dtype=float)
            y_req = y_src if sample_times is None else _interp_sample(t_src, y_src, t_req, tol=tol, interp=interp)
            for tval, yval in zip(t_req, y_req):
                r = dict(base_meta)
                r.update(
                    {
                        "TIME": float(tval),
                        "VAR": vs.name,
                        "VALUE": float(yval),
                        "UNIT": norm.unit,
                        "LABEL": vs.label,
                    }
                )
                rows.append(r)

    return pd.DataFrame.from_records(rows)


# -----------------------------------
# Dose event extraction per outcome
# -----------------------------------

def extract_case_events(
    oc: RunOutcome,
    *,
    field: str = "dose_events",
) -> list[DoseLikeEvent]:
    """Return normalized case.meta[field] if present, else []."""
    if isinstance(oc, FailedCase):
        return []
    assert isinstance(oc, ResultCase)
    evs = oc.case.meta.get(field, None)
    if not evs:
        return []
    out: list[DoseLikeEvent] = []
    for e in evs:
        out.append(normalize_event(e))
    return out


# -----------------------------------
# NONMEM event dataset
# -----------------------------------

from typing import Any
import pandas as pd


def _build_caseidx_to_id_map(
    df_long: pd.DataFrame,
    *,
    id_col: str = "ID",
) -> dict[int, Any]:
    """
    Build a stable CASE_IDX -> ID mapping from df_long.

    This avoids re-deriving subject IDs from case.meta using a potentially
    different key than the one originally used in outcomes_to_long_dataframe().
    """
    if "CASE_IDX" not in df_long.columns or id_col not in df_long.columns:
        return {}

    tmp = df_long[["CASE_IDX", id_col]].dropna().drop_duplicates().copy()

    # Force CASE_IDX to integer semantics.
    tmp["CASE_IDX"] = tmp["CASE_IDX"].astype(int)

    # sanity check: one CASE_IDX must map to exactly one ID
    counts = tmp.groupby("CASE_IDX")[id_col].nunique(dropna=True)
    bad = counts[counts > 1]
    if not bad.empty:
        raise ValueError(
            "Inconsistent CASE_IDX -> ID mapping found in df_long for CASE_IDX: "
            + ", ".join(str(int(x)) for x in bad.index)
        )

    mapping: dict[int, Any] = {
        int(case_idx): subj_id
        for case_idx, subj_id in (
            tmp.groupby("CASE_IDX", sort=False)[id_col].first().items()
        )
    }
    return mapping

def to_nonmem_events(
    df_long: pd.DataFrame,
    outcomes: Sequence[RunOutcome],
    *,
    obs_var: str,
    id_col: str = "ID",
    time_col: str = "TIME",
    meta_cols: Sequence[str] = (),
    include_tag: bool = True,
    require_exportable_regimen: bool = True,
    expand_addl: bool = False,
) -> pd.DataFrame:
    """
    Build a NONMEM-style event table merging dose records + observations.

    Parameters
    ----------
    df_long:
        Long-form DF from outcomes_to_long_dataframe.
    outcomes:
        The same outcomes used to build df_long (for accessing case.meta["dose_events"]).
    obs_var:
        Variable name in df_long.VAR to map to DV.
    require_exportable_regimen:
        If True, UFunctionEvent are rejected (they are not exportable as-is).
        If False, UFunctionEvent are dropped from export and recorded via a
        JSON column `UINFO` on the subject's first row (best-effort).
    """
    df_obs = df_long[df_long["VAR"] == obs_var].copy()
    if df_obs.empty:
        raise ValueError(f"No rows found for obs_var={obs_var!r}")

    caseidx_to_id = _build_caseidx_to_id_map(df_long, id_col=id_col)

    df_obs["EVID"] = 0
    df_obs["AMT"] = 0.0
    df_obs["CMT"] = 0
    df_obs["RATE"] = 0.0
    df_obs["II"] = np.nan
    df_obs["ADDL"] = np.nan
    df_obs["SS"] = np.nan
    df_obs["MDV"] = 0
    df_obs["DV"] = df_obs["VALUE"].astype(float)

    keep_cols = [id_col, time_col, "EVID", "AMT", "DV", "MDV", "CMT", "RATE", "II", "ADDL", "SS"]
    if include_tag:
        df_obs["TAG"] = ""
        keep_cols.append("TAG")
    if meta_cols:
        keep_cols.extend(list(meta_cols))

    df_obs = df_obs[keep_cols].rename(columns={id_col: "ID", time_col: "TIME"})

    dose_rows: list[dict[str, Any]] = []
    uinfo_by_id: dict[Any, list[dict[str, Any]]] = {}

    for case_idx, oc in enumerate(outcomes):
        if isinstance(oc, FailedCase):
            continue
        assert isinstance(oc, ResultCase)
        _id = caseidx_to_id.get(case_idx, oc.case.meta.get(id_col, case_idx))

        evs = extract_case_events(oc, field="dose_events")
        for e in evs:
            if isinstance(e, UFunctionEvent):
                if require_exportable_regimen:
                    raise ValueError(
                        f"Found UFunctionEvent(tag={e.tag!r}) for ID={_id!r}. "
                        "Set require_exportable_regimen=False or approximate via segmentation."
                    )
                uinfo_by_id.setdefault(_id, []).append(
                    {"time": float(e.time), "tag": e.tag, "cmt_map": e.cmt_map, "scale": e.scale, "meta": e.meta}
                )
                continue

            assert isinstance(e, DoseEvent)
            ev = e
            if expand_addl and ev.addl and ev.ii:
                n_addl = int(ev.addl)
                for k in range(0, n_addl + 1):
                    t = float(ev.time) + k * float(ev.ii)
                    dose_rows.append(
                        {
                            "ID": _id,
                            "TIME": t,
                            "EVID": int(ev.evid),
                            "AMT": float(ev.amt or 0.0),
                            "DV": 0.0,
                            "MDV": 1,
                            "CMT": int(ev.cmt),
                            "RATE": float(ev.rate or 0.0),
                            "II": np.nan,
                            "ADDL": np.nan,
                            "SS": ev.ss if ev.ss is not None else np.nan,
                            "TAG": ev.tag or "",
                            **{k: oc.case.meta.get(k, None) for k in meta_cols},
                        }
                    )
                continue

            dose_rows.append(
                {
                    "ID": _id,
                    "TIME": float(ev.time),
                    "EVID": int(ev.evid),
                    "AMT": float(ev.amt or 0.0),
                    "DV": 0.0,
                    "MDV": 1,
                    "CMT": int(ev.cmt),
                    "RATE": float(ev.rate or 0.0),
                    "II": float(ev.ii) if ev.ii is not None else np.nan,
                    "ADDL": int(ev.addl) if ev.addl is not None else np.nan,
                    "SS": ev.ss if ev.ss is not None else np.nan,
                    "TAG": ev.tag or "",
                    **{k: oc.case.meta.get(k, None) for k in meta_cols},
                }
            )

    df_dose = pd.DataFrame.from_records(dose_rows)
    if df_dose.empty:
        df_all = df_obs.copy()
    else:
        for c in df_obs.columns:
            if c not in df_dose.columns:
                df_dose[c] = np.nan
        df_dose = df_dose[df_obs.columns]
        df_all = pd.concat([df_dose, df_obs], ignore_index=True)

    if not require_exportable_regimen:
        df_all["UINFO"] = ""
        for _id, infos in uinfo_by_id.items():
            m = df_all["ID"] == _id
            if m.any():
                idx = df_all.loc[m, "TIME"].astype(float).idxmin()
                df_all.at[idx, "UINFO"] = json.dumps(infos, ensure_ascii=False)

    df_all = df_all.sort_values(["ID", "TIME", "EVID"], kind="mergesort").reset_index(drop=True)
    return df_all


# -----------------------------------
# PKNCA tables
# -----------------------------------

def to_pknca_tables(
    df_long: pd.DataFrame,
    outcomes: Sequence[RunOutcome],
    *,
    conc_var: str,
    id_col: str = "ID",
    time_col: str = "TIME",
    meta_cols: Sequence[str] = (),
    require_exportable_regimen: bool = True,
) -> dict[str, pd.DataFrame]:
    """
    Return {'conc': df_conc, 'dose': df_dose} for PKNCA.

    - conc: ID, TIME, CONC (+ meta)
    - dose: ID, TIME, DOSE, (optional RATE/DUR), (+ meta)
    """
    df_conc = df_long[df_long["VAR"] == conc_var].copy()
    if df_conc.empty:
        raise ValueError(f"No rows found for conc_var={conc_var!r}")
    df_conc = df_conc.rename(columns={id_col: "ID", time_col: "TIME"})
    df_conc = df_conc.assign(CONC=df_conc["VALUE"].astype(float))
    cols = ["ID", "TIME", "CONC"] + list(meta_cols)
    df_conc = df_conc[cols]

    dose_rows: list[dict[str, Any]] = []
    caseidx_to_id = _build_caseidx_to_id_map(df_long, id_col=id_col)

    for case_idx, oc in enumerate(outcomes):
        if isinstance(oc, FailedCase):
            continue
        assert isinstance(oc, ResultCase)
        _id = caseidx_to_id.get(case_idx, oc.case.meta.get(id_col, case_idx))
        evs = extract_case_events(oc, field="dose_events")
        for e in evs:
            if isinstance(e, UFunctionEvent):
                if require_exportable_regimen:
                    raise ValueError(
                        f"Found UFunctionEvent(tag={e.tag!r}) for ID={_id!r}. "
                        "Set require_exportable_regimen=False or approximate via segmentation."
                    )
                continue
            assert isinstance(e, DoseEvent)
            rec = {
                "ID": _id,
                "TIME": float(e.time),
                "DOSE": float(e.amt or 0.0),
                "RATE": float(e.rate or 0.0),
                "DUR": float(e.tinf or 0.0),
            }
            rec.update({k: oc.case.meta.get(k, None) for k in meta_cols})
            dose_rows.append(rec)

    df_dose = pd.DataFrame.from_records(dose_rows)
    if df_dose.empty:
        df_dose = pd.DataFrame(columns=["ID", "TIME", "DOSE", "RATE", "DUR"] + list(meta_cols))
    return {"conc": df_conc, "dose": df_dose.sort_values(["ID", "TIME"]).reset_index(drop=True)}


# ------------------------
# Export utilities
# ------------------------

def export_dataset(
    data: Union[pd.DataFrame, Mapping[str, pd.DataFrame]],
    path: Union[str, Path],
    *,
    fmt: Literal["csv", "xlsx", "mat"],
    index: bool = False,
) -> Path:
    """
    Export dataset(s) to CSV/XLSX/MAT.

    - If data is a DataFrame:
        - csv: single file
        - xlsx: single-sheet workbook (sheet name 'data')
        - mat: {'data': structured arrays} best-effort
    - If data is a dict[str, DataFrame]:
        - xlsx: multiple sheets
        - mat: one variable per key
        - csv: writes <stem>_<key>.csv files (returns directory path)
    """
    out_path = Path(path)
    fmt = fmt.lower()  # type: ignore

    if isinstance(data, pd.DataFrame):
        if fmt == "csv":
            data.to_csv(out_path, index=index)
            return out_path
        if fmt == "xlsx":
            with pd.ExcelWriter(out_path, engine="openpyxl") as w:
                data.to_excel(w, sheet_name="data", index=index)
            return out_path
        if fmt == "mat":
            if savemat is None:
                raise RuntimeError("scipy is required for MAT export (scipy.io.savemat not available).")
            md = {"data": data.to_dict(orient="list")}
            savemat(out_path, md)
            return out_path
        raise ValueError(f"Unknown fmt={fmt!r}")

    if fmt == "xlsx":
        with pd.ExcelWriter(out_path, engine="openpyxl") as w:
            for k, df in data.items():
                df.to_excel(w, sheet_name=str(k)[:31], index=index)
        return out_path

    if fmt == "mat":
        if savemat is None:
            raise RuntimeError("scipy is required for MAT export (scipy.io.savemat not available).")
        md = {str(k): df.to_dict(orient="list") for k, df in data.items()}
        savemat(out_path, md)
        return out_path

    if fmt == "csv":
        out_path.parent.mkdir(parents=True, exist_ok=True)
        stem = out_path.stem
        parent = out_path.parent
        for k, df in data.items():
            df.to_csv(parent / f"{stem}_{k}.csv", index=index)
        return parent

    raise ValueError(f"Unknown fmt={fmt!r}")

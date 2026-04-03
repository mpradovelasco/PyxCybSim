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

from pkmetrics.ownSetting.units import (
    ureg,
    normalize_unit_like as _normalize_unit_like,
    convert_scalar_unit as _convert_scalar_unit,
    convert_scalar_unit_without_pint as _convert_scalar_unit_without_pint,
)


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



@dataclass(frozen=True)
class DoseSpec:
    """Target-unit policy for exported dose-event tables.

    Parameters
    ----------
    time_unit, dose_unit, rate_unit:
        Optional target units for event times, administered amount, and rate.
        When provided, export requires the corresponding source units to be
        present in each ``DoseEvent`` so conversion is explicit and safe.
    include_unit_cols:
        Whether export helpers should include explicit unit columns in the
        resulting table when ``include_unit_cols`` is not overridden by the
        caller.
    """

    time_unit: str | None = None
    dose_unit: str | None = None
    rate_unit: str | None = None
    include_unit_cols: bool = True

    def normalized(self) -> "DoseSpec":
        return type(self)(
            time_unit=_normalize_unit_like(self.time_unit),
            dose_unit=_normalize_unit_like(self.dose_unit),
            rate_unit=_normalize_unit_like(self.rate_unit),
            include_unit_cols=bool(self.include_unit_cols),
        )


DatasetDoseSpec = DoseSpec


@dataclass(frozen=True)
class ExportedDoseUnits:
    """Effective units carried by an exported PKMetrics dose table."""

    time_unit: str | None = None
    dose_unit: str | None = None
    rate_unit: str | None = None
    duration_unit: str | None = None
    amount_unit: str | None = None

    def normalized(self) -> "ExportedDoseUnits":
        return type(self)(
            time_unit=_normalize_unit_like(self.time_unit),
            dose_unit=_normalize_unit_like(self.dose_unit),
            rate_unit=_normalize_unit_like(self.rate_unit),
            duration_unit=_normalize_unit_like(self.duration_unit),
            amount_unit=_normalize_unit_like(self.amount_unit),
        )





def _single_nonnull_normalized_unit(values: Sequence[Any]) -> str | None:
    units = {
        _normalize_unit_like(v)
        for v in values
        if v is not None and not pd.isna(v) and _normalize_unit_like(v) is not None
    }
    if not units:
        return None
    if len(units) > 1:
        raise ValueError(f"Found heterogeneous exported units: {sorted(units)!r}")
    return next(iter(units))


def derive_exported_dose_units(
    *,
    dose_spec: DoseSpec | None = None,
    df_dose: pd.DataFrame | None = None,
) -> ExportedDoseUnits | None:
    """Derive the effective units of an exported PKMetrics dose table.

    Priority
    --------
    1. Explicit ``dose_spec`` target units (source of truth when conversion was requested).
    2. Homogeneous unit columns present in ``df_dose``.

    Returns ``None`` only when no dose information is available at all.
    """
    spec_norm = dose_spec.normalized() if dose_spec is not None else None
    if spec_norm is not None:
        return ExportedDoseUnits(
            time_unit=spec_norm.time_unit,
            dose_unit=spec_norm.dose_unit,
            rate_unit=spec_norm.rate_unit,
            duration_unit=spec_norm.time_unit,
            amount_unit=spec_norm.dose_unit,
        ).normalized()

    if df_dose is None or df_dose.empty:
        return None

    cols = set(df_dose.columns)
    inferred = ExportedDoseUnits(
        time_unit=_single_nonnull_normalized_unit(df_dose["TIME_UNIT"].tolist()) if "TIME_UNIT" in cols else None,
        dose_unit=_single_nonnull_normalized_unit(df_dose["DOSE_UNIT"].tolist()) if "DOSE_UNIT" in cols else None,
        rate_unit=_single_nonnull_normalized_unit(df_dose["RATE_UNIT"].tolist()) if "RATE_UNIT" in cols else None,
        duration_unit=_single_nonnull_normalized_unit(df_dose["DUR_UNIT"].tolist()) if "DUR_UNIT" in cols else None,
        amount_unit=_single_nonnull_normalized_unit(df_dose["AMT_UNIT"].tolist()) if "AMT_UNIT" in cols else None,
    ).normalized()

    if inferred.amount_unit is None and inferred.dose_unit is not None:
        inferred = ExportedDoseUnits(
            time_unit=inferred.time_unit,
            dose_unit=inferred.dose_unit,
            rate_unit=inferred.rate_unit,
            duration_unit=inferred.duration_unit,
            amount_unit=inferred.dose_unit,
        )
    if inferred.duration_unit is None and inferred.time_unit is not None:
        inferred = ExportedDoseUnits(
            time_unit=inferred.time_unit,
            dose_unit=inferred.dose_unit,
            rate_unit=inferred.rate_unit,
            duration_unit=inferred.time_unit,
            amount_unit=inferred.amount_unit,
        )

    if all(getattr(inferred, name) is None for name in ("time_unit", "dose_unit", "rate_unit", "duration_unit", "amount_unit")):
        return None
    return inferred.normalized()

def _resolve_include_unit_cols(
    include_unit_cols: bool | None,
    dose_spec: DoseSpec | None,
    *,
    default: bool = True,
) -> bool:
    if include_unit_cols is not None:
        return bool(include_unit_cols)
    if dose_spec is not None:
        return bool(dose_spec.include_unit_cols)
    return default


def _export_dose_event_quantities(
    e: DoseEvent,
    *,
    dose_spec: DoseSpec | None = None,
) -> dict[str, float | str | None]:
    """Return effective export values/units for a DoseEvent."""
    tgt_time_unit = None if dose_spec is None else dose_spec.time_unit
    tgt_dose_unit = None if dose_spec is None else dose_spec.dose_unit
    tgt_rate_unit = None if dose_spec is None else dose_spec.rate_unit

    time_val, time_unit = _convert_scalar_unit(
        float(e.time), src_unit=e.time_unit, dst_unit=tgt_time_unit, quantity_name="event time"
    )
    amt_raw = None if e.amt is None else float(e.amt)
    dose_val, dose_unit = _convert_scalar_unit(
        amt_raw, src_unit=e.amt_unit, dst_unit=tgt_dose_unit, quantity_name="dose amount"
    )
    rate_raw = None if e.rate is None else float(e.rate)
    rate_val, rate_unit = _convert_scalar_unit(
        rate_raw, src_unit=e.rate_unit, dst_unit=tgt_rate_unit, quantity_name="dose rate"
    )
    dur_raw = None if e.tinf is None else float(e.tinf)
    dur_val, dur_unit = _convert_scalar_unit(
        dur_raw, src_unit=e.time_unit, dst_unit=tgt_time_unit, quantity_name="dose duration"
    )
    ii_raw = None if e.ii is None else float(e.ii)
    ii_val, _ = _convert_scalar_unit(
        ii_raw, src_unit=e.time_unit, dst_unit=tgt_time_unit, quantity_name="dose interval"
    )
    bolus_dt_raw = None if getattr(e, "bolus_dt", None) is None else float(e.bolus_dt)
    bolus_dt_val, _ = _convert_scalar_unit(
        bolus_dt_raw, src_unit=e.time_unit, dst_unit=tgt_time_unit, quantity_name="bolus duration"
    )

    return {
        "TIME": time_val,
        "TIME_UNIT": time_unit,
        "DOSE": dose_val,
        "DOSE_UNIT": dose_unit,
        "AMT": dose_val,
        "AMT_UNIT": dose_unit,
        "RATE": rate_val,
        "RATE_UNIT": rate_unit,
        "DUR": dur_val,
        "DUR_UNIT": dur_unit,
        "II": ii_val,
        "BOLUS_DT": bolus_dt_val,
    }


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
    dose_spec: DoseSpec | None = None,
    include_unit_cols: bool | None = None,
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
    if dose_spec is not None:
        dose_spec = dose_spec.normalized()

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
    include_unit_cols = _resolve_include_unit_cols(include_unit_cols, dose_spec)
    if include_unit_cols:
        df_obs["TIME_UNIT"] = pd.NA
        df_obs["AMT_UNIT"] = pd.NA
        df_obs["RATE_UNIT"] = pd.NA

    keep_cols = [id_col, time_col, "EVID", "AMT", "DV", "MDV", "CMT", "RATE", "II", "ADDL", "SS"]
    if include_unit_cols:
        keep_cols.extend(["TIME_UNIT", "AMT_UNIT", "RATE_UNIT"])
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
                    ev_k = DoseEvent(
                        time=t,
                        cmt=ev.cmt,
                        amt=ev.amt,
                        evid=ev.evid,
                        rate=ev.rate,
                        tinf=ev.tinf,
                        bolus_dt=ev.bolus_dt,
                        ii=None,
                        addl=0,
                        ss=ev.ss,
                        tag=ev.tag,
                        id=ev.id,
                        time_unit=ev.time_unit,
                        amt_unit=ev.amt_unit,
                        rate_unit=ev.rate_unit,
                        meta=dict(ev.meta),
                    )
                    q = _export_dose_event_quantities(ev_k, dose_spec=dose_spec)
                    dose_rows.append(
                        {
                            "ID": _id,
                            "TIME": float(q["TIME"]),
                            "EVID": int(ev.evid),
                            "AMT": 0.0 if q["AMT"] is None else float(q["AMT"]),
                            "DV": 0.0,
                            "MDV": 1,
                            "CMT": int(ev.cmt),
                            "RATE": 0.0 if q["RATE"] is None else float(q["RATE"]),
                            "II": np.nan,
                            "ADDL": np.nan,
                            "SS": ev.ss if ev.ss is not None else np.nan,
                            "TAG": ev.tag or "",
                            **({
                                "TIME_UNIT": q["TIME_UNIT"],
                                "AMT_UNIT": q["AMT_UNIT"],
                                "RATE_UNIT": q["RATE_UNIT"],
                            } if include_unit_cols else {}),
                            **{k: oc.case.meta.get(k, None) for k in meta_cols},
                        }
                    )
                continue

            q = _export_dose_event_quantities(ev, dose_spec=dose_spec)
            dose_rows.append(
                {
                    "ID": _id,
                    "TIME": float(q["TIME"]),
                    "EVID": int(ev.evid),
                    "AMT": 0.0 if q["AMT"] is None else float(q["AMT"]),
                    "DV": 0.0,
                    "MDV": 1,
                    "CMT": int(ev.cmt),
                    "RATE": 0.0 if q["RATE"] is None else float(q["RATE"]),
                    "II": float(q["II"]) if q["II"] is not None else np.nan,
                    "ADDL": int(ev.addl) if ev.addl is not None else np.nan,
                    "SS": ev.ss if ev.ss is not None else np.nan,
                    "TAG": ev.tag or "",
                    **({
                        "TIME_UNIT": q["TIME_UNIT"],
                        "AMT_UNIT": q["AMT_UNIT"],
                        "RATE_UNIT": q["RATE_UNIT"],
                    } if include_unit_cols else {}),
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
    dose_spec: DoseSpec | None = None,
    include_unit_cols: bool | None = None,
) -> dict[str, pd.DataFrame]:
    """
    Return {'conc': df_conc, 'dose': df_dose} for PKNCA.

    - conc: ID, TIME, CONC (+ meta)
    - dose: ID, TIME, DOSE, (optional RATE/DUR), (+ meta)
    """
    if dose_spec is not None:
        dose_spec = dose_spec.normalized()

    include_unit_cols = _resolve_include_unit_cols(include_unit_cols, dose_spec)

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
            q = _export_dose_event_quantities(e, dose_spec=dose_spec)
            rec = {
                "ID": _id,
                "TIME": float(q["TIME"]),
                "DOSE": 0.0 if q["DOSE"] is None else float(q["DOSE"]),
                "RATE": 0.0 if q["RATE"] is None else float(q["RATE"]),
                "DUR": 0.0 if q["DUR"] is None else float(q["DUR"]),
                **({
                    "TIME_UNIT": q["TIME_UNIT"],
                    "DOSE_UNIT": q["DOSE_UNIT"],
                    "RATE_UNIT": q["RATE_UNIT"],
                    "DUR_UNIT": q["DUR_UNIT"],
                } if include_unit_cols else {}),
            }
            rec.update({k: oc.case.meta.get(k, None) for k in meta_cols})
            dose_rows.append(rec)

    df_dose = pd.DataFrame.from_records(dose_rows)
    if df_dose.empty:
        base_cols = ["ID", "TIME", "DOSE", "RATE", "DUR"]
        if include_unit_cols:
            base_cols += ["TIME_UNIT", "DOSE_UNIT", "RATE_UNIT", "DUR_UNIT"]
        df_dose = pd.DataFrame(columns=base_cols + list(meta_cols))
    return {"conc": df_conc, "dose": df_dose.sort_values(["ID", "TIME"]).reset_index(drop=True)}


# ------------------------
# Export utilities
# ------------------------

def _sanitize_series_for_mat(s: pd.Series) -> list[Any]:
    """Best-effort sanitization for scipy.io.savemat.

    - numeric columns: missing values become np.nan
    - non-numeric columns: missing values become "" and values are stringified
    """
    if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_bool_dtype(s):
        return s.astype(object).where(pd.notna(s), np.nan).tolist()

    vals: list[Any] = []
    for x in s.astype(object).tolist():
        if x is None or pd.isna(x):
            vals.append("")
        elif isinstance(x, (str, bytes)):
            vals.append(x)
        else:
            vals.append(str(x))
    return vals


def _sanitize_df_for_mat(df: pd.DataFrame) -> dict[str, list[Any]]:
    return {str(col): _sanitize_series_for_mat(df[col]) for col in df.columns}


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
            md = {"data": _sanitize_df_for_mat(data)}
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
        md = {str(k): _sanitize_df_for_mat(df) for k, df in data.items()}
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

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

try:
    from pkmetrics.ownSetting.units import ureg  # type: ignore
except Exception:  # pragma: no cover
    ureg = None  # type: ignore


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


def _normalize_unit_like(unit: Any | None) -> str | None:
    """
    Normalize a unit-like object to a canonical string.

    Accepted:
    - None
    - str, e.g. "h", "hour", "nmol/h"
    - pint Unit / Quantity-like objects exposing `.units`
    - other unit-like objects convertible with `str(...)`

    Strings like "ureg.h" are rejected because they are Python code-like
    representations, not unit names.
    """
    if unit is None:
        return None

    if isinstance(unit, str):
        s = unit.strip()
        if not s:
            return None
        if "ureg." in s:
            raise ValueError(
                f"Invalid unit string {unit!r}. Use a real unit name like 'h' or 'nmol/h', "
                "or pass the Pint unit object directly, e.g. ureg.h."
            )
        return s

    if hasattr(unit, "units"):
        try:
            return str(unit.units).strip()
        except Exception:
            pass

    try:
        s = str(unit).strip()
    except Exception as exc:
        raise TypeError(f"Unsupported unit specification: {unit!r}") from exc

    if not s:
        return None
    if "ureg." in s:
        raise ValueError(
            f"Invalid unit specification {unit!r}. Pass the Pint unit object itself, not the string 'ureg.xxx'."
        )
    return s


@dataclass(frozen=True, slots=True)
class DoseSpec:
    """Export specification for dose-related quantities in standard tabular formats."""

    time_unit: Any | None = None
    dose_unit: Any | None = None
    rate_unit: Any | None = None

    include_unit_cols: bool = True

    time_unit_col: str = "TIME_UNIT"
    dose_unit_col: str = "DOSE_UNIT"
    amt_unit_col: str = "AMT_UNIT"
    rate_unit_col: str = "RATE_UNIT"
    dur_unit_col: str = "DUR_UNIT"

    def normalized(self) -> "DoseSpec":
        return DoseSpec(
            time_unit=_normalize_unit_like(self.time_unit),
            dose_unit=_normalize_unit_like(self.dose_unit),
            rate_unit=_normalize_unit_like(self.rate_unit),
            include_unit_cols=self.include_unit_cols,
            time_unit_col=self.time_unit_col,
            dose_unit_col=self.dose_unit_col,
            amt_unit_col=self.amt_unit_col,
            rate_unit_col=self.rate_unit_col,
            dur_unit_col=self.dur_unit_col,
        )


_MASS_FACTORS = {
    "ug": 1e-6,
    "mcg": 1e-6,
    "mg": 1e-3,
    "g": 1.0,
    "kg": 1e3,
}
_AMOUNT_FACTORS = {
    "pmol": 1e-12,
    "picomol": 1e-12,
    "picomole": 1e-12,
    "nmol": 1e-9,
    "nanomol": 1e-9,
    "nanomole": 1e-9,
    "umol": 1e-6,
    "micromol": 1e-6,
    "micromole": 1e-6,
    "mmol": 1e-3,
    "millimol": 1e-3,
    "millimole": 1e-3,
    "mol": 1.0,
    "mole": 1.0,
}
_TIME_FACTORS = {
    "s": 1.0,
    "sec": 1.0,
    "second": 1.0,
    "min": 60.0,
    "h": 3600.0,
    "hr": 3600.0,
    "hour": 3600.0,
    "d": 86400.0,
    "day": 86400.0,
}

_UNIT_ALIASES = {
    "mole": "mol",
    "nanomole": "nmol",
    "nanomol": "nmol",
    "micromole": "umol",
    "micromol": "umol",
    "millimole": "mmol",
    "millimol": "mmol",
    "picomole": "pmol",
    "picomol": "pmol",
    "hour": "h",
    "hr": "h",
    "day": "d",
    "second": "s",
    "sec": "s",
}

def _fallback_unit_factor(unit: str) -> tuple[float, tuple[int, int, int]]:
    u = _normalize_unit_like(unit)
    if u is None:
        raise ValueError("Unit cannot be empty")
    u = _UNIT_ALIASES.get(u, u)
    if "/" in u:
        num, den = [part.strip() for part in u.split("/", 1)]
        fn, dn = _fallback_unit_factor(num)
        fd, dd = _fallback_unit_factor(den)
        dims = (dn[0] - dd[0], dn[1] - dd[1], dn[2] - dd[2])
        return fn / fd, dims
    if u in _MASS_FACTORS:
        return _MASS_FACTORS[u], (1, 0, 0)
    if u in _AMOUNT_FACTORS:
        return _AMOUNT_FACTORS[u], (0, 1, 0)
    if u in _TIME_FACTORS:
        return _TIME_FACTORS[u], (0, 0, 1)
    raise ValueError(f"Unsupported unit for fallback conversion: {unit!r}")


def _convert_scalar_unit_without_pint(value: float, *, src_unit: str, dst_unit: str) -> float:
    src_factor, src_dims = _fallback_unit_factor(src_unit)
    dst_factor, dst_dims = _fallback_unit_factor(dst_unit)
    if src_dims != dst_dims:
        raise ValueError(f"Incompatible units: {src_unit!r} vs {dst_unit!r}")
    return float(value) * src_factor / dst_factor


def _convert_scalar_unit(
    value: float | None,
    *,
    src_unit: Any | None,
    dst_unit: Any | None,
    quantity_name: str,
) -> tuple[float | None, str | None]:
    """Convert a scalar numeric value between units using Pint when available."""
    src_unit = _normalize_unit_like(src_unit)
    dst_unit = _normalize_unit_like(dst_unit)

    if value is None:
        return None, None

    val = float(value)
    if dst_unit is None:
        return val, src_unit
    if src_unit is None:
        raise ValueError(
            f"Cannot convert {quantity_name}: source unit is missing but target unit {dst_unit!r} was requested."
        )
    if src_unit == dst_unit:
        return val, dst_unit

    try:
        if ureg is not None:
            q = ureg.Quantity(val, src_unit).to(dst_unit)
            return float(q.magnitude), str(q.units)
    except Exception:
        pass

    try:
        converted = _convert_scalar_unit_without_pint(val, src_unit=src_unit, dst_unit=dst_unit)
    except Exception as exc:
        raise ValueError(
            f"Cannot convert {quantity_name} from {src_unit!r} to {dst_unit!r}."
        ) from exc
    return float(converted), str(dst_unit)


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

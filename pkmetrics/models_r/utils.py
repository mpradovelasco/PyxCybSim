
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

try:
    from pkmetrics.ownSetting.units import strip_units_array as _strip_units_array
except Exception:
    def _strip_units_array(values: Any):
        if hasattr(values, "magnitude"):
            values = values.magnitude
        if isinstance(values, (list, tuple)):
            out = []
            for value in values:
                out.append(
                    value.magnitude if hasattr(value, "magnitude") else value
                )
            return np.asarray(out)
        return np.asarray(values)


strip_units_array = _strip_units_array


class RDataPreparationError(ValueError):
    """Raised when tabular data cannot be normalized for R."""


COMMON_COLUMN_ALIASES = {
    "subject": ("ID", "id", "subject", "SUBJECT"),
    "time": ("TIME", "time", "t"),
    "conc": ("CONC", "conc", "DV", "value"),
    "dose": ("DOSE", "dose", "AMT", "amt"),
    "duration": ("DUR", "dur", "duration", "TINF", "tinf"),
    "rate": ("RATE", "rate"),
    "route": ("ROUTE", "route"),
    "analyte": ("ANALYTE", "analyte"),
    "exclude": ("exclude", "EXCLUDE"),
    "blq": ("BLQ", "BLOQ", "blq", "bloq"),
    "lloq": ("LLOQ", "lloq"),
}


@dataclass(frozen=True, slots=True)
class SanitizeOptions:
    dropna: bool = False
    replace_inf: bool = True


@dataclass(frozen=True, slots=True)
class LoadedPKNCATables:
    conc: pd.DataFrame
    dose: pd.DataFrame
    conc_source: Path | None = None
    dose_source: Path | None = None


def coerce_tabular_input(data: pd.DataFrame | Mapping[str, Any]) -> pd.DataFrame:
    """Coerce a supported tabular input into a DataFrame copy."""
    if isinstance(data, pd.DataFrame):
        return data.copy()
    if isinstance(data, Mapping):
        return pd.DataFrame(dict(data))
    raise TypeError("Expected a pandas.DataFrame or a mapping of column -> data.")


def infer_column_name(df: pd.DataFrame, semantic_name: str) -> str:
    """Infer a concrete column name from a semantic alias family."""
    for name in COMMON_COLUMN_ALIASES[semantic_name]:
        if name in df.columns:
            return name
    raise RDataPreparationError(
        f"Could not infer column for '{semantic_name}'. "
        f"Available columns: {list(df.columns)}"
    )


def infer_group_columns(
    df: pd.DataFrame,
    *,
    reserved: Sequence[str],
) -> tuple[str, ...]:
    """Infer grouping columns as all non-reserved columns."""
    reserved_set = set(reserved)
    return tuple(column for column in df.columns if column not in reserved_set)


def normalize_blq_series(series: pd.Series) -> pd.Series:
    """Normalize common BLQ/BLOQ encodings to pandas boolean dtype."""
    def _norm(value: Any):
        if pd.isna(value):
            return pd.NA
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"1", "true", "t", "yes", "y", "blq", "bloq"}:
                return True
            if lowered in {"0", "false", "f", "no", "n"}:
                return False
        return bool(value)

    return series.map(_norm).astype("boolean")


def sanitize_r_dataframe(
    data: pd.DataFrame | Mapping[str, Any],
    *,
    required_cols: Sequence[str],
    numeric_like_cols: Sequence[str] = (),
    string_cols: Sequence[str] = (),
    bool_cols: Sequence[str] = (),
    options: SanitizeOptions = SanitizeOptions(),
) -> pd.DataFrame:
    """Normalize a Python table before sending it to R.

    Notes
    -----
    The input index is reset first so that any later column replacement is
    positional rather than label-aligned. This avoids accidental NaN insertion
    when the source table comes from filtered pandas objects with non-consecutive
    indices.
    """
    df = coerce_tabular_input(data).reset_index(drop=True)

    missing = [column for column in required_cols if column not in df.columns]
    if missing:
        raise RDataPreparationError(f"Missing required columns: {missing}")

    for column in numeric_like_cols:
        if column not in df.columns:
            continue

        series = df[column]
        if pd.api.types.is_numeric_dtype(series):
            df[column] = pd.to_numeric(series, errors="coerce")
            continue

        values = series.to_list()
        has_quantity = any(
            hasattr(value, "magnitude")
            for value in values
            if value is not None and not pd.isna(value)
        )

        if has_quantity:
            array = strip_units_array(values)
            df[column] = pd.Series(array, index=df.index)
            df[column] = pd.to_numeric(df[column], errors="coerce")
        else:
            df[column] = pd.to_numeric(series, errors="coerce")

    for column in string_cols:
        if column in df.columns:
            df[column] = df[column].astype("string")

    for column in bool_cols:
        if column in df.columns:
            df[column] = normalize_blq_series(df[column])

    if options.replace_inf:
        df = df.replace([np.inf, -np.inf], np.nan)

    if options.dropna:
        df = df.dropna(subset=list(required_cols))

    return df.reset_index(drop=True)


def prepare_r_dataframe(
    data: pd.DataFrame | Mapping[str, Any],
    required_cols: Sequence[str],
) -> pd.DataFrame:
    """Backward-compatible helper for simple numeric-only tables."""
    return sanitize_r_dataframe(
        data,
        required_cols=required_cols,
        numeric_like_cols=required_cols,
        options=SanitizeOptions(dropna=True),
    )


def load_pknca_tables(source: str | Path) -> LoadedPKNCATables:
    """Load the paired ``*_conc.csv`` and ``*_dose.csv`` PKNCA files."""
    source = Path(source)
    base = source.with_suffix("") if source.suffix.lower() == ".csv" else source
    conc_path = base.parent / f"{base.name}_conc.csv"
    dose_path = base.parent / f"{base.name}_dose.csv"

    if not conc_path.exists() or not dose_path.exists():
        raise FileNotFoundError(
            f"Could not find paired PKNCA files: {conc_path} and {dose_path}"
        )

    return LoadedPKNCATables(
        conc=pd.read_csv(conc_path),
        dose=pd.read_csv(dose_path),
        conc_source=conc_path,
        dose_source=dose_path,
    )


from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence
import importlib

import pandas as pd

from .core import RPackage, RSession
from .utils import (
    COMMON_COLUMN_ALIASES,
    LoadedPKNCATables,
    SanitizeOptions,
    coerce_tabular_input,
    infer_column_name,
    infer_group_columns,
    load_pknca_tables,
    normalize_blq_series,
    sanitize_r_dataframe,
)


class NCAValidationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ConcentrationColumns:
    subject: str = "subject"
    time: str = "time"
    value: str = "conc"
    group_cols: tuple[str, ...] = ()
    string_cols: tuple[str, ...] = ()
    analyte: str | None = None
    blq: str | None = None
    exclude: str | None = None
    lloq: str | None = None
    duration: str | None = None
    route: str | None = None

    @property
    def required(self) -> tuple[str, ...]:
        cols = [self.subject, self.time, self.value, *self.group_cols]
        for c in (self.analyte, self.blq, self.exclude, self.lloq, self.duration, self.route):
            if c:
                cols.append(c)
        return tuple(dict.fromkeys(cols))

    @classmethod
    def infer(cls, df: pd.DataFrame, *, group_cols: Sequence[str] = ()) -> "ConcentrationColumns":
        return cls(
            subject=infer_column_name(df, "subject"),
            time=infer_column_name(df, "time"),
            value=infer_column_name(df, "conc"),
            group_cols=tuple(group_cols),
            string_cols=tuple(c for c in group_cols if c in df.columns),
            analyte=next((c for c in COMMON_COLUMN_ALIASES["analyte"] if c in df.columns), None),
            blq=next((c for c in COMMON_COLUMN_ALIASES["blq"] if c in df.columns), None),
            exclude=next((c for c in COMMON_COLUMN_ALIASES["exclude"] if c in df.columns), None),
            lloq=next((c for c in COMMON_COLUMN_ALIASES["lloq"] if c in df.columns), None),
            duration=next((c for c in COMMON_COLUMN_ALIASES["duration"] if c in df.columns), None),
            route=next((c for c in COMMON_COLUMN_ALIASES["route"] if c in df.columns), None),
        )


@dataclass(frozen=True, slots=True)
class DoseColumns:
    subject: str = "subject"
    time: str = "time"
    value: str = "dose"
    group_cols: tuple[str, ...] = ()
    string_cols: tuple[str, ...] = ()
    duration: str | None = None
    rate: str | None = None
    route: str | None = None
    analyte: str | None = None
    exclude: str | None = None

    @property
    def required(self) -> tuple[str, ...]:
        cols = [self.subject, self.time, self.value, *self.group_cols]
        for c in (self.duration, self.rate, self.route, self.analyte, self.exclude):
            if c:
                cols.append(c)
        return tuple(dict.fromkeys(cols))

    @classmethod
    def infer(cls, df: pd.DataFrame, *, group_cols: Sequence[str] = ()) -> "DoseColumns":
        return cls(
            subject=infer_column_name(df, "subject"),
            time=infer_column_name(df, "time"),
            value=infer_column_name(df, "dose"),
            group_cols=tuple(group_cols),
            string_cols=tuple(c for c in group_cols if c in df.columns),
            duration=next((c for c in COMMON_COLUMN_ALIASES["duration"] if c in df.columns), None),
            rate=next((c for c in COMMON_COLUMN_ALIASES["rate"] if c in df.columns), None),
            route=next((c for c in COMMON_COLUMN_ALIASES["route"] if c in df.columns), None),
            analyte=next((c for c in COMMON_COLUMN_ALIASES["analyte"] if c in df.columns), None),
            exclude=next((c for c in COMMON_COLUMN_ALIASES["exclude"] if c in df.columns), None),
        )


@dataclass(frozen=True, slots=True)
class BLOQControl:
    mode: str = "keep"
    segments: Mapping[str, Any] = field(default_factory=dict)
    blq_col: str | None = None
    lloq_col: str | None = None
    infer_from_lloq: bool = False


@dataclass(frozen=True, slots=True)
class UnitsSpec:
    concu: str | None = None
    timeu: str | None = None
    doseu: str | None = None
    amountu: str | None = None
    conversions: pd.DataFrame | None = None

    @property
    def enabled(self) -> bool:
        return any(x is not None for x in (self.concu, self.timeu, self.doseu, self.amountu, self.conversions))

    @classmethod
    def simple(cls, *, conc: str, time: str, dose: str | None = None, amount: str | None = None) -> "UnitsSpec":
        return cls(concu=conc, timeu=time, doseu=dose, amountu=amount)


@dataclass(frozen=True, slots=True)
class PKNCAOptionsSpec:
    options: Mapping[str, Any] = field(default_factory=dict)

    @property
    def enabled(self) -> bool:
        return bool(self.options)


DEFAULT_INTERVAL_METRICS_SINGLE_IV = {"auclast": True, "aucinf.obs": True, "cmax": True, "tmax": True, "half.life": True, "cl.obs": True, "vss.obs": True}
DEFAULT_INTERVAL_METRICS_SINGLE_INFUSION = {**DEFAULT_INTERVAL_METRICS_SINGLE_IV, "ceoi": True}
DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR = {"auclast": True, "aucinf.obs": True, "cmax": True, "tmax": True, "half.life": True, "cl.f.obs": True, "vz.f.obs": True}
DEFAULT_INTERVAL_METRICS_TAU = {"auclast": True, "cmax": True, "tmax": True, "cmin": True, "ctrough": True, "ptr": True}


@dataclass(frozen=True, slots=True)
class IntervalSpec:
    start: float | int | None = None
    end: float | int | None = None
    metrics: Mapping[str, Any] = field(default_factory=dict)
    match: Mapping[str, Any] = field(default_factory=dict)
    label: str | None = None

    def as_record(self) -> dict[str, Any]:
        rec = dict(self.match)
        if self.start is not None:
            rec["start"] = self.start
        if self.end is not None:
            rec["end"] = self.end
        rec.update(dict(self.metrics))
        if self.label is not None:
            rec["interval_label"] = self.label
        return rec

    @classmethod
    def single_dose_infusion(cls, *, start: float = 0.0, end: float | int = float("inf"), **match: Any):
        return cls(start=start, end=end, metrics=DEFAULT_INTERVAL_METRICS_SINGLE_INFUSION, match=match, label="single_dose_infusion")

    @classmethod
    def single_dose_iv(cls, *, start: float = 0.0, end: float | int = float("inf"), **match: Any):
        return cls(start=start, end=end, metrics=DEFAULT_INTERVAL_METRICS_SINGLE_IV, match=match, label="single_dose_iv")

    @classmethod
    def single_dose_ev(cls, *, start: float = 0.0, end: float | int = float("inf"), **match: Any):
        return cls(start=start, end=end, metrics=DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR, match=match, label="single_dose_ev")

    @classmethod
    def tau_window(cls, *, start: float, end: float, include_ceoi: bool = False, **match: Any):
        m = dict(DEFAULT_INTERVAL_METRICS_TAU)
        if include_ceoi:
            m["ceoi"] = True
        return cls(start=start, end=end, metrics=m, match=match, label="tau_window")

    @classmethod
    def partial(cls, *, start: float, end: float, metrics: Mapping[str, Any] | None = None, **match: Any):
        return cls(start=start, end=end, metrics=metrics or {"auclast": True}, match=match, label="partial")


@dataclass(frozen=True, slots=True)
class ConcentrationTableSpec:
    data: pd.DataFrame | Mapping[str, Any]
    columns: ConcentrationColumns = field(default_factory=ConcentrationColumns)


@dataclass(frozen=True, slots=True)
class DoseTableSpec:
    data: pd.DataFrame | Mapping[str, Any]
    columns: DoseColumns = field(default_factory=DoseColumns)


@dataclass(frozen=True, slots=True)
class NCARequest:
    conc: ConcentrationTableSpec
    dose: DoseTableSpec | None = None
    intervals: tuple[IntervalSpec, ...] = ()
    dropna: bool = False
    formula: str | None = None
    dose_formula: str | None = None
    units: UnitsSpec | None = None
    bloq: BLOQControl | None = None
    pknca_options: PKNCAOptionsSpec | None = None
    sparse: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class NCAResult:
    raw_results: pd.DataFrame
    intervals_df: pd.DataFrame | None = None
    conc_df: pd.DataFrame | None = None
    dose_df: pd.DataFrame | None = None
    request: NCARequest | None = None
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def exclude_codes(self) -> pd.DataFrame:
        if "exclude" not in self.raw_results.columns:
            return pd.DataFrame(columns=self.raw_results.columns)
        return self.raw_results[self.raw_results["exclude"].notna()].copy()

    def extract_metrics(self, metrics: Sequence[str] | None = None, *, id_cols: Sequence[str] = ("ID",), metric_col: str = "PPTESTCD", value_col: str = "PPORRES", wide: bool = True) -> pd.DataFrame:
        metrics = tuple(metrics) if metrics is not None else ("auclast", "aucinf.obs", "cmax", "tmax", "cl.obs", "vss.obs", "half.life", "ceoi")
        df = self.raw_results
        if metric_col in df.columns:
            df = df[df[metric_col].isin(metrics)].copy()
        if not wide or metric_col not in df.columns or value_col not in df.columns or any(c not in df.columns for c in id_cols):
            return df
        return df.pivot_table(index=list(id_cols), columns=metric_col, values=value_col, aggfunc="first").reset_index()


class PKNCAClient:
    def __init__(self, *, session: RSession | None = None, package: Any | None = None, auto_install: bool = False, repos: str = "https://cloud.r-project.org") -> None:
        self.session = session or RSession()
        self.package = package if package is not None else RPackage(self.session, "PKNCA", auto_install=auto_install, repos=repos)
        self.pknca = self.package.namespace if hasattr(self.package, "namespace") else self.package

    @staticmethod
    def default_intervals(kind: str, *, start: float = 0.0, end: float | int = float("inf"), **match: Any) -> tuple[IntervalSpec, ...]:
        k = kind.lower()
        if k in {"single_infusion", "infusion", "iv_infusion"}:
            return (IntervalSpec.single_dose_infusion(start=start, end=end, **match),)
        if k in {"single_iv", "iv"}:
            return (IntervalSpec.single_dose_iv(start=start, end=end, **match),)
        if k in {"single_ev", "ev", "extravascular"}:
            return (IntervalSpec.single_dose_ev(start=start, end=end, **match),)
        if k in {"tau", "steady_state_tau"}:
            return (IntervalSpec.tau_window(start=start, end=end, **match),)
        raise ValueError(f"Unknown interval preset kind: {kind}")

    def _import_pkmetrics_datasets_module(self):
        return importlib.import_module("pkmetrics.scenarios.datasets")

    def request_from_tables(self, tables: Mapping[str, Any] | LoadedPKNCATables, *, conc_columns: ConcentrationColumns | None = None, dose_columns: DoseColumns | None = None, group_cols: Sequence[str] = (), intervals: Sequence[IntervalSpec] = (), units: UnitsSpec | None = None, bloq: BLOQControl | None = None, pknca_options: PKNCAOptionsSpec | None = None, dropna: bool = False, sparse: bool = False) -> NCARequest:
        if isinstance(tables, LoadedPKNCATables):
            conc_raw, dose_raw = tables.conc, tables.dose
            metadata = {"conc_source": None if tables.conc_source is None else str(tables.conc_source), "dose_source": None if tables.dose_source is None else str(tables.dose_source)}
        else:
            conc_raw, dose_raw = tables["conc"], tables["dose"]
            metadata = {}
        conc_df, dose_df = coerce_tabular_input(conc_raw), coerce_tabular_input(dose_raw)
        conc_columns = conc_columns or ConcentrationColumns.infer(conc_df, group_cols=group_cols)
        dose_columns = dose_columns or DoseColumns.infer(dose_df, group_cols=group_cols)
        return NCARequest(
            conc=ConcentrationTableSpec(conc_df, conc_columns),
            dose=DoseTableSpec(dose_df, dose_columns),
            intervals=tuple(intervals),
            dropna=dropna,
            units=units,
            bloq=bloq,
            pknca_options=pknca_options,
            sparse=sparse,
            metadata=metadata,
        )

    def request_from_files(self, source: str | Path, **kwargs: Any) -> NCARequest:
        return self.request_from_tables(load_pknca_tables(source), **kwargs)

    def request_from_pkmetrics_tables(self, tables: Mapping[str, Any] | LoadedPKNCATables, *, conc_columns: ConcentrationColumns | None = None, dose_columns: DoseColumns | None = None, group_cols: Sequence[str] | None = None, intervals: Sequence[IntervalSpec] = (), units: UnitsSpec | None = None, bloq: BLOQControl | None = None, pknca_options: PKNCAOptionsSpec | None = None, dropna: bool = False, sparse: bool = False) -> NCARequest:
        if isinstance(tables, LoadedPKNCATables):
            conc_df = coerce_tabular_input(tables.conc)
            dose_df = coerce_tabular_input(tables.dose)
        else:
            conc_df = coerce_tabular_input(tables["conc"])
            dose_df = coerce_tabular_input(tables["dose"])
        if group_cols is None:
            inferred = infer_group_columns(conc_df, reserved=("ID", "TIME", "CONC", "VALUE", "VAR", "LABEL", "UNIT"))
            group_cols = tuple(c for c in inferred if c in dose_df.columns)
        return self.request_from_tables(
            tables,
            conc_columns=conc_columns or ConcentrationColumns.infer(conc_df, group_cols=group_cols),
            dose_columns=dose_columns or DoseColumns.infer(dose_df, group_cols=group_cols),
            group_cols=group_cols,
            intervals=intervals,
            units=units,
            bloq=bloq,
            pknca_options=pknca_options,
            dropna=dropna,
            sparse=sparse,
        )

    def request_from_long_and_outcomes(self, df_long: pd.DataFrame, outcomes: Sequence[Any], *, conc_var: str, meta_cols: Sequence[str] = (), datasets_module: Any | None = None, require_exportable_regimen: bool = True, intervals: Sequence[IntervalSpec] = (), units: UnitsSpec | None = None, bloq: BLOQControl | None = None, pknca_options: PKNCAOptionsSpec | None = None, dropna: bool = False, sparse: bool = False) -> NCARequest:
        mod = datasets_module or self._import_pkmetrics_datasets_module()
        tables = mod.to_pknca_tables(df_long, outcomes, conc_var=conc_var, meta_cols=meta_cols, require_exportable_regimen=require_exportable_regimen)
        return self.request_from_pkmetrics_tables(tables, intervals=intervals, units=units, bloq=bloq, pknca_options=pknca_options, dropna=dropna, sparse=sparse)

    def _validate_outcome_ids(
        self,
        outcomes: Sequence[Any],
        *,
        id_from_meta: str,
    ) -> None:
        """
        Ensure that all outcomes provide a valid logical identifier in case.meta.

        Parameters
        ----------
        outcomes:
            PKMetrics run outcomes.
        id_from_meta:
            Metadata field used as the logical subject identifier.

        Raises
        ------
        NCAValidationError
            If any outcome lacks the requested identifier.
        """
        bad: list[tuple[int, Any]] = []

        for idx, oc in enumerate(outcomes):
            case = getattr(oc, "case", None)
            meta = getattr(case, "meta", {}) if case is not None else {}
            value = meta.get(id_from_meta, None)

            if value is None or pd.isna(value):
                bad.append((idx, meta.get("case_id", None)))

        if bad:
            raise NCAValidationError(
                f"Missing or invalid '{id_from_meta}' in outcomes metadata "
                f"for entries: {bad}"
            )


    def _validate_group_alignment(
        self,
        conc_df: pd.DataFrame,
        dose_df: pd.DataFrame | None,
        *,
        group_cols: Sequence[str],
        subject_col: str,
    ) -> None:
        """
        Ensure that concentration and dose tables define the same subject/group keys.

        Parameters
        ----------
        conc_df:
            Concentration table after sanitization.
        dose_df:
            Dose table after sanitization.
        group_cols:
            Grouping columns used in the request.
        subject_col:
            Subject identifier column.

        Raises
        ------
        NCAValidationError
            If concentration and dose tables are not aligned.
        """
        if dose_df is None:
            return

        keys = [*group_cols, subject_col]
        keys = [k for k in keys if k in conc_df.columns and k in dose_df.columns]

        conc_groups = set(
            map(tuple, conc_df[keys].drop_duplicates().to_numpy())
        )
        dose_groups = set(
            map(tuple, dose_df[keys].drop_duplicates().to_numpy())
        )

        if conc_groups != dose_groups:
            only_conc = sorted(conc_groups - dose_groups)[:10]
            only_dose = sorted(dose_groups - conc_groups)[:10]
            raise NCAValidationError(
                "Concentration and dose groups are not aligned. "
                f"Only in concentration: {only_conc}. "
                f"Only in dose: {only_dose}."
            )


    def request_from_outcomes(
        self,
        outcomes: Sequence[Any],
        *,
        vars: Sequence[Any],
        conc_var: str,
        id_from_meta: str = "ID",
        meta_cols: Sequence[str] = (),
        sample_times: Sequence[float] | None = None,
        tol: float = 0.0,
        interp: str = "linear",
        include_failed: bool = False,
        datasets_module: Any | None = None,
        require_exportable_regimen: bool = True,
        intervals: Sequence[IntervalSpec] = (),
        units: UnitsSpec | None = None,
        bloq: BLOQControl | None = None,
        pknca_options: PKNCAOptionsSpec | None = None,
        dropna: bool = False,
        sparse: bool = False,
    ) -> NCARequest:
        """
        Build an NCARequest directly from PKMetrics run outcomes.

        This is a convenience façade over the explicit pipeline:

            outcomes
            -> outcomes_to_long_dataframe(...)
            -> to_pknca_tables(...)
            -> request_from_pkmetrics_tables(...)

        Parameters
        ----------
        outcomes:
            PKMetrics run outcomes.
        vars:
            Variable specifications used to build the long-form dataset.
        conc_var:
            Variable name to be used as concentration in the exported PKNCA table.
        id_from_meta:
            Metadata field used as logical subject identifier.
        meta_cols:
            Metadata fields propagated into the exported dataset and available for
            grouping and interval matching.
        sample_times:
            Optional sampling times to extract/interpolate.
        tol:
            Interpolation tolerance passed to the dataset exporter.
        interp:
            Interpolation mode passed to the dataset exporter.
        include_failed:
            Whether failed outcomes are included in the long-form dataset.
        datasets_module:
            Optional injected scenarios.datasets module.
        require_exportable_regimen:
            If True, reject non-exportable dosing regimens.
        intervals:
            PKNCA interval definitions.
        units:
            Optional PKNCA units specification.
        bloq:
            BLOQ handling configuration.
        pknca_options:
            Optional runtime options for PKNCA.
        dropna:
            Whether required missing values are dropped during sanitization.
        sparse:
            Whether to request sparse handling in PKNCA.

        Notes
        -----
        The keys used in `IntervalSpec.match` must be consistent with the grouping
        columns implied by `meta_cols` and `id_from_meta`.
        """
        mod = datasets_module or self._import_pkmetrics_datasets_module()

        self._validate_outcome_ids(outcomes, id_from_meta=id_from_meta)

        df_long = mod.outcomes_to_long_dataframe(
            outcomes,
            vars=vars,
            id_from_meta=id_from_meta,
            meta_cols=meta_cols,
            sample_times=sample_times,
            tol=tol,
            interp=interp,
            include_failed=include_failed,
        )

        conc_long = df_long[df_long["VAR"] == conc_var].copy()
        if conc_long.empty:
            raise NCAValidationError(
                f"No rows found for concentration variable {conc_var!r}."
            )

        if conc_long["TIME"].isna().any():
            bad = conc_long[conc_long["TIME"].isna()].head(20)
            raise NCAValidationError(
                "The long-form dataset contains missing TIME values for "
                f"{conc_var!r}. Offending rows:\n{bad}"
            )

        tables = mod.to_pknca_tables(
            df_long,
            outcomes,
            conc_var=conc_var,
            meta_cols=meta_cols,
            require_exportable_regimen=require_exportable_regimen,
        )

        if "conc" not in tables or "dose" not in tables:
            raise NCAValidationError(
                "PKMetrics export did not produce both 'conc' and 'dose' tables."
            )

        if tables["conc"]["TIME"].isna().any():
            bad = tables["conc"][tables["conc"]["TIME"].isna()].head(20)
            raise NCAValidationError(
                "The exported concentration table contains missing TIME values. "
                f"Offending rows:\n{bad}"
            )

        if tables["dose"]["TIME"].isna().any():
            bad = tables["dose"][tables["dose"]["TIME"].isna()].head(20)
            raise NCAValidationError(
                "The exported dose table contains missing TIME values. "
                f"Offending rows:\n{bad}"
            )

        return self.request_from_pkmetrics_tables(
            tables,
            intervals=intervals,
            units=units,
            bloq=bloq,
            pknca_options=pknca_options,
            dropna=dropna,
            sparse=sparse,
        )

    def run(self, request: NCARequest) -> NCAResult:
        conc_df = self._prepare_conc_table(
            request.conc,
            request.bloq,
            dropna=request.dropna,
        )
        dose_df = self._prepare_dose_table(
            request.dose,
            dropna=request.dropna,
        ) if request.dose is not None else None

        self._validate_group_alignment(
            conc_df,
            dose_df,
            group_cols=request.conc.columns.group_cols,
            subject_col=request.conc.columns.subject,
        )
        intervals_df = self._prepare_intervals_table(request.intervals) if request.intervals else None
        r_conc_df = self.session.py2rpy(conc_df)
        conc_formula = self.session.formula(
            request.formula
            or self._build_formula(
                response_col=request.conc.columns.value,
                time_col=request.conc.columns.time,
                id_col=request.conc.columns.subject,
                group_cols=request.conc.columns.group_cols,
                analyte_col=request.conc.columns.analyte,
                separator=" + ",
            )
        )
        conc_kwargs = {"data": r_conc_df, "formula": conc_formula}
        if request.conc.columns.duration:
            conc_kwargs["duration"] = request.conc.columns.duration
        if request.sparse:
            conc_kwargs["sparse"] = True
        pknca_conc = self.pknca.PKNCAconc(**conc_kwargs)
        pknca_dose = None
        dose_formula = None
        if dose_df is not None and request.dose is not None:
            r_dose_df = self.session.py2rpy(dose_df)
            dose_formula = self.session.formula(
                request.dose_formula
                or self._build_formula(
                    response_col=request.dose.columns.value,
                    time_col=request.dose.columns.time,
                    id_col=request.dose.columns.subject,
                    group_cols=request.dose.columns.group_cols,
                    analyte_col=request.dose.columns.analyte,
                    separator=" + ",
                )
            )
            dose_kwargs = {"data": r_dose_df, "formula": dose_formula}
            if request.dose.columns.duration:
                dose_kwargs["duration"] = request.dose.columns.duration
            pknca_dose = self.pknca.PKNCAdose(**dose_kwargs)
        data_kwargs = {}
        if intervals_df is not None:
            data_kwargs["intervals"] = self.session.py2rpy(intervals_df)
        if request.units and request.units.enabled and hasattr(self.pknca, "pknca_units_table"):
            data_kwargs["units"] = self._build_units_arg(request.units)
        with self._temporary_pknca_options(request.pknca_options, request.bloq):
            pknca_data = self.pknca.PKNCAdata(pknca_conc, **data_kwargs) if pknca_dose is None else self.pknca.PKNCAdata(pknca_conc, pknca_dose, **data_kwargs)
            r_results = self.pknca.pk_nca(pknca_data)
        return NCAResult(raw_results=self._extract_results_frame(r_results), intervals_df=intervals_df, conc_df=conc_df, dose_df=dose_df, request=request, meta={"formula": str(conc_formula), "dose_formula": None if dose_formula is None else str(dose_formula), "request_metadata": dict(request.metadata)})

    def run_tables(self, tables: Mapping[str, Any] | LoadedPKNCATables, **kwargs: Any) -> NCAResult:
        return self.run(self.request_from_tables(tables, **kwargs))

    def run_pkmetrics_tables(self, tables: Mapping[str, Any] | LoadedPKNCATables, **kwargs: Any) -> NCAResult:
        return self.run(self.request_from_pkmetrics_tables(tables, **kwargs))

    def run_long_and_outcomes(self, df_long: pd.DataFrame, outcomes: Sequence[Any], **kwargs: Any) -> NCAResult:
        return self.run(self.request_from_long_and_outcomes(df_long, outcomes, **kwargs))

    def run_from_outcomes(self, outcomes: Sequence[Any], **kwargs: Any) -> NCAResult:
        return self.run(self.request_from_outcomes(outcomes, **kwargs))

    def run_files(self, source: str | Path, **kwargs: Any) -> NCAResult:
        return self.run(self.request_from_files(source, **kwargs))

    def calculate_result(
        self,
        conc_data: pd.DataFrame | Mapping[str, Any],
        dose_data: pd.DataFrame | Mapping[str, Any],
        *,
        subject_col: str = "subject",
        time_col: str = "time",
        conc_col: str = "conc",
        dose_col: str = "dose",
        group_cols: Sequence[str] = (),
    ) -> "NCAResult":
        """
        Modern API: return a rich NCAResult object.

        This method builds a full NCARequest and executes it through `run(...)`.

        Parameters
        ----------
        conc_data:
            Concentration data (DataFrame or mapping).
        dose_data:
            Dose data (DataFrame or mapping).
        subject_col:
            Subject identifier column name.
        time_col:
            Time column name.
        conc_col:
            Concentration column name.
        dose_col:
            Dose column name.
        group_cols:
            Additional grouping columns (optional).

        Returns
        -------
        NCAResult
            Rich result object with raw results, metrics helpers, and diagnostics.
        """

        req = NCARequest(
            conc=ConcentrationTableSpec(
                conc_data,
                ConcentrationColumns(
                    subject=subject_col,
                    time=time_col,
                    value=conc_col,
                    group_cols=tuple(group_cols),
                    string_cols=tuple(group_cols),
                ),
            ),
            dose=DoseTableSpec(
                dose_data,
                DoseColumns(
                    subject=subject_col,
                    time=time_col,
                    value=dose_col,
                    group_cols=tuple(group_cols),
                    string_cols=tuple(group_cols),
                ),
            ),
        )
        return self.run(req)

    def calculate(
        self,
        conc_data: pd.DataFrame | Mapping[str, Any],
        dose_data: pd.DataFrame | Mapping[str, Any],
        *,
        subject_col: str = "subject",
        time_col: str = "time",
        conc_col: str = "conc",
        dose_col: str = "dose",
        group_cols: Sequence[str] = (),
    ) -> pd.DataFrame:
        """
        Backward-compatible API.

        Returns only the raw PKNCA results (DataFrame),
        preserving legacy behaviour.
        """

        return self.calculate_result(
            conc_data=conc_data,
            dose_data=dose_data,
            subject_col=subject_col,
            time_col=time_col,
            conc_col=conc_col,
            dose_col=dose_col,
            group_cols=group_cols,
        ).raw_results


    def _canonicalize_subject_ids(
        self,
        df: pd.DataFrame,
        *,
        subject_col: str,
    ) -> pd.DataFrame:
        """
        Normalize subject identifiers as strings to preserve alignment between
        concentration and dose tables.

        Notes
        -----
        Subject identifiers are labels, not numeric quantities. They must not be
        coerced through `to_numeric(..., errors="coerce")`.
        """
        out = df.copy()

        if subject_col not in out.columns:
            return out

        out[subject_col] = out[subject_col].map(
            lambda x: pd.NA if pd.isna(x) else str(x)
        ).astype("string")

        return out

    def _prepare_conc_table(
        self,
        spec: ConcentrationTableSpec,
        bloq: BLOQControl | None,
        *,
        dropna: bool,
    ) -> pd.DataFrame:
        cols = spec.columns

        blq_col = bloq.blq_col if (bloq and bloq.blq_col) else cols.blq
        lloq_col = bloq.lloq_col if (bloq and bloq.lloq_col) else cols.lloq
        bool_cols = tuple(c for c in (blq_col,) if c)

        string_cols = tuple(
            dict.fromkeys(
                (
                    cols.subject,   # <- sujeto tratado como identificador
                    *cols.string_cols,
                    *cols.group_cols,
                    *([cols.analyte] if cols.analyte else []),
                    *([cols.route] if cols.route else []),
                )
            )
        )

        numeric_cols = [
            c for c in cols.required
            if c not in string_cols and c not in bool_cols
        ]

        df = sanitize_r_dataframe(
            spec.data,
            required_cols=cols.required,
            numeric_like_cols=numeric_cols,
            string_cols=string_cols,
            bool_cols=bool_cols,
            options=SanitizeOptions(dropna=dropna),
        )

        df = self._canonicalize_subject_ids(df, subject_col=cols.subject)

        if bloq and bloq.infer_from_lloq and blq_col is None and lloq_col and lloq_col in df.columns:
            blq_col = "BLQ"
            df[blq_col] = (df[cols.value] <= df[lloq_col]).astype("boolean")

        if bloq and blq_col and blq_col in df.columns:
            df = self._apply_bloq_control(
                df,
                value_col=cols.value,
                blq_col=blq_col,
                mode=bloq.mode,
            )

        if df[cols.time].isna().any():
            bad = df[df[cols.time].isna()].head(20)
            raise NCAValidationError(
                "Concentration table contains missing TIME values after sanitization. "
                f"Offending rows:\n{bad}"
            )

        if df[cols.subject].isna().any():
            bad = df[df[cols.subject].isna()].head(20)
            raise NCAValidationError(
                "Concentration table contains missing subject identifiers after sanitization. "
                f"Offending rows:\n{bad}"
            )

        return df

    def _prepare_dose_table(
        self,
        spec: DoseTableSpec | None,
        *,
        dropna: bool,
    ) -> pd.DataFrame | None:
        if spec is None:
            return None

        cols = spec.columns

        string_cols = tuple(
            dict.fromkeys(
                (
                    cols.subject,   # <- sujeto tratado como identificador
                    *cols.string_cols,
                    *cols.group_cols,
                    *([cols.analyte] if cols.analyte else []),
                    *([cols.route] if cols.route else []),
                )
            )
        )

        numeric_cols = [
            c for c in cols.required
            if c not in string_cols
        ]

        df = sanitize_r_dataframe(
            spec.data,
            required_cols=cols.required,
            numeric_like_cols=numeric_cols,
            string_cols=string_cols,
            options=SanitizeOptions(dropna=dropna),
        )

        df = self._canonicalize_subject_ids(df, subject_col=cols.subject)

        if df[cols.time].isna().any():
            bad = df[df[cols.time].isna()].head(20)
            raise NCAValidationError(
                "Dose table contains missing TIME values after sanitization. "
                f"Offending rows:\n{bad}"
            )

        if df[cols.subject].isna().any():
            bad = df[df[cols.subject].isna()].head(20)
            raise NCAValidationError(
                "Dose table contains missing subject identifiers after sanitization. "
                f"Offending rows:\n{bad}"
            )

        return df

    def _prepare_intervals_table(
        self,
        intervals: Sequence[IntervalSpec],
    ) -> pd.DataFrame:
        """
        Build and normalize the PKNCA interval table.

        Missing metric flags in heterogeneous interval rows are filled with False.
        Internal Python-only columns such as `interval_label` are dropped before
        sending the table to PKNCA.
        """
        rows = [it.as_record() for it in intervals]
        df = pd.DataFrame(rows)

        # Drop Python-side metadata not accepted by PKNCA
        drop_cols = [c for c in ("interval_label",) if c in df.columns]
        if drop_cols:
            df = df.drop(columns=drop_cols)

        if "start" not in df.columns or "end" not in df.columns:
            raise NCAValidationError(
                "Intervals must define 'start' and 'end'."
            )

        df["start"] = pd.to_numeric(df["start"], errors="coerce")
        df["end"] = pd.to_numeric(df["end"], errors="coerce")

        if df["start"].isna().any() or df["end"].isna().any():
            raise NCAValidationError(
                "Interval table contains missing start/end values."
            )

        protected = {"start", "end"}

        for col in df.columns:
            if col in protected:
                continue

            non_null = df[col].dropna()
            if non_null.empty:
                continue

            is_bool_like = non_null.map(
                lambda x: isinstance(x, (bool, int)) and x in (0, 1, True, False)
            ).all()

            if is_bool_like:
                df[col] = df[col].fillna(False).astype(bool)

        return df

    def _build_units_arg(self, units: UnitsSpec) -> Any:
        kwargs = {k: getattr(units, k) for k in ("concu", "timeu", "doseu", "amountu") if getattr(units, k) is not None}
        if units.conversions is not None:
            kwargs["conversions"] = self.session.py2rpy(units.conversions)
        return self.pknca.pknca_units_table(**kwargs)

    def _extract_results_frame(self, r_results: Any) -> pd.DataFrame:
        try:
            x = r_results.rx2("result")
        except Exception:
            x = r_results
        out = self.session.rpy2py(x)
        return out if isinstance(out, pd.DataFrame) else pd.DataFrame(out)

    def _build_formula(
        self,
        *,
        response_col: str,
        time_col: str,
        id_col: str,
        group_cols: Sequence[str] = (),
        analyte_col: str | None = None,
        separator: str = " + ",
    ) -> str:
        """
        Build an R formula for PKNCA concentration or dose objects.

        Notes
        -----
        PKNCA dose formulas must not use `/` in the grouping part. A flat
        conditioning structure with `+` is safer and more appropriate for the
        PKMetrics export contract.
        """
        grouping = [*group_cols, id_col]

        if analyte_col and analyte_col not in grouping:
            grouping.append(analyte_col)

        rhs = separator.join(grouping)
        return f"{response_col} ~ {time_col} | {rhs}"
    

    def _apply_bloq_control(self, df: pd.DataFrame, *, value_col: str, blq_col: str, mode: str) -> pd.DataFrame:
        mode = mode.lower().strip()
        mask = normalize_blq_series(df[blq_col]).fillna(False)
        out = df.copy()
        if mode == "keep":
            out[blq_col] = mask.astype("boolean")
            return out
        if mode == "drop":
            return out.loc[~mask].reset_index(drop=True)
        if mode == "zero":
            out.loc[mask, value_col] = 0.0
            out[blq_col] = mask.astype("boolean")
            return out
        if mode == "nan":
            out.loc[mask, value_col] = pd.NA
            out[blq_col] = mask.astype("boolean")
            return out
        raise NCAValidationError(f"Unsupported BLOQ mode: {mode!r}")

    def _temporary_pknca_options(self, spec: PKNCAOptionsSpec | None, bloq: BLOQControl | None = None):
        options = dict(spec.options) if spec and spec.enabled else {}
        if bloq and bloq.segments:
            for k, v in bloq.segments.items():
                options[f"conc.blq.{k}"] = v
        return self.session.temporary_options(**options) if options else nullcontext()


class PKNCAWrapper(PKNCAClient):
    # This class is deprecated and will be removed in a future release. Use PKNCAClient instead.
    # It adds extract_metrics as a backward-compatible helper.
    
    def extract_metrics(
        self,
        raw_results: pd.DataFrame,
        metrics: Sequence[str] | None = None,
        *,
        id_cols: Sequence[str] | None = None,
        metric_col: str = "PPTESTCD",
        value_col: str = "PPORRES",
        wide: bool = True,
    ) -> pd.DataFrame:
        """
        Backward-compatible helper.

        Parameters
        ----------
        raw_results:
            DataFrame returned by `calculate(...)` or by `run(...).raw_results`.
        metrics:
            Metrics to keep. If None, use a default useful subset.
        id_cols:
            Identifier columns for wide extraction. If None, infer from
            common conventions.
        metric_col:
            Column containing the PKNCA metric code.
        value_col:
            Column containing the metric numeric value.
        wide:
            If True, return wide format; otherwise return filtered long format.
        """
        if metrics is None:
            metrics = (
                "auclast",
                "aucinf.obs",
                "cmax",
                "tmax",
                "half.life",
                "cl.obs",
                "cl.f.obs",
                "vz.obs",
                "vz.f.obs",
                "vss.obs",
                "vss.f.obs",
                "ceoi",
            )

        if id_cols is None:
            candidates = [
                ("subject",),
                ("ID",),
                ("subject", "analyte"),
                ("ID", "ANALYTE"),
                ("ID", "analyte"),
            ]
            id_cols = next(
                (cols for cols in candidates if all(c in raw_results.columns for c in cols)),
                tuple(c for c in ("ID", "subject") if c in raw_results.columns),
            )

        result = NCAResult(raw_results=raw_results)
        return result.extract_metrics(
            metrics=metrics,
            id_cols=id_cols,
            metric_col=metric_col,
            value_col=value_col,
            wide=wide,
        )

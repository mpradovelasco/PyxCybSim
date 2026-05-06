
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass, field
import importlib
from pathlib import Path
from typing import Any, Mapping, Sequence

import pandas as pd

from core.ownSetting.units import normalize_unit_like as _normalize_unit_like, parse_unit_like as _parse_unit_like, ureg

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
    """Raised when an NCA request is internally inconsistent."""



def _same_unit_symbol(left: Any | None, right: Any | None) -> bool:
    left_s = _normalize_unit_like(left)
    right_s = _normalize_unit_like(right)
    if left_s is None or right_s is None:
        return left_s == right_s
    if left_s == right_s:
        return True
    try:
        one_left = (1 * _parse_unit_like(left_s)).to(_parse_unit_like(right_s))
        return float(one_left.magnitude) == 1.0
    except Exception:
        return False


def _format_unit(unit: Any | None) -> str | None:
    return _normalize_unit_like(unit)


def _coalesce_unit(primary: Any | None, secondary: Any | None) -> str | None:
    first = _format_unit(primary)
    return first if first is not None else _format_unit(secondary)


@dataclass(frozen=True, slots=True)
class ConcentrationColumns:
    """Column contract for the concentration table."""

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
        columns = [self.subject, self.time, self.value, *self.group_cols]
        optional = (
            self.analyte,
            self.blq,
            self.exclude,
            self.lloq,
            self.duration,
            self.route,
        )
        columns.extend(column for column in optional if column)
        return tuple(dict.fromkeys(columns))

    @classmethod
    def infer(
        cls,
        df: pd.DataFrame,
        *,
        group_cols: Sequence[str] = (),
    ) -> "ConcentrationColumns":
        """Infer a concentration table contract from a DataFrame."""
        return cls(
            subject=infer_column_name(df, "subject"),
            time=infer_column_name(df, "time"),
            value=infer_column_name(df, "conc"),
            group_cols=tuple(group_cols),
            string_cols=tuple(col for col in group_cols if col in df.columns),
            analyte=next(
                (col for col in COMMON_COLUMN_ALIASES["analyte"] if col in df.columns),
                None,
            ),
            blq=next(
                (col for col in COMMON_COLUMN_ALIASES["blq"] if col in df.columns),
                None,
            ),
            exclude=next(
                (col for col in COMMON_COLUMN_ALIASES["exclude"] if col in df.columns),
                None,
            ),
            lloq=next(
                (col for col in COMMON_COLUMN_ALIASES["lloq"] if col in df.columns),
                None,
            ),
            duration=next(
                (col for col in COMMON_COLUMN_ALIASES["duration"] if col in df.columns),
                None,
            ),
            route=next(
                (col for col in COMMON_COLUMN_ALIASES["route"] if col in df.columns),
                None,
            ),
        )


@dataclass(frozen=True, slots=True)
class DoseColumns:
    """Column contract for the dose table."""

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
        columns = [self.subject, self.time, self.value, *self.group_cols]
        optional = (
            self.duration,
            self.rate,
            self.route,
            self.analyte,
            self.exclude,
        )
        columns.extend(column for column in optional if column)
        return tuple(dict.fromkeys(columns))

    @classmethod
    def infer(
        cls,
        df: pd.DataFrame,
        *,
        group_cols: Sequence[str] = (),
    ) -> "DoseColumns":
        """Infer a dose table contract from a DataFrame."""
        return cls(
            subject=infer_column_name(df, "subject"),
            time=infer_column_name(df, "time"),
            value=infer_column_name(df, "dose"),
            group_cols=tuple(group_cols),
            string_cols=tuple(col for col in group_cols if col in df.columns),
            duration=next(
                (col for col in COMMON_COLUMN_ALIASES["duration"] if col in df.columns),
                None,
            ),
            rate=next(
                (col for col in COMMON_COLUMN_ALIASES["rate"] if col in df.columns),
                None,
            ),
            route=next(
                (col for col in COMMON_COLUMN_ALIASES["route"] if col in df.columns),
                None,
            ),
            analyte=next(
                (col for col in COMMON_COLUMN_ALIASES["analyte"] if col in df.columns),
                None,
            ),
            exclude=next(
                (col for col in COMMON_COLUMN_ALIASES["exclude"] if col in df.columns),
                None,
            ),
        )


@dataclass(frozen=True, slots=True)
class BLOQControl:
    """Control the handling of BLQ/BLOQ records before calling PKNCA."""

    mode: str = "keep"
    segments: Mapping[str, Any] = field(default_factory=dict)
    blq_col: str | None = None
    lloq_col: str | None = None
    infer_from_lloq: bool = False


@dataclass(frozen=True, slots=True)
class UnitsSpec:
    """Units specification forwarded to ``pknca_units_table()``."""

    concu: str | None = None
    timeu: str | None = None
    doseu: str | None = None
    amountu: str | None = None
    conversions: pd.DataFrame | None = None

    @property
    def enabled(self) -> bool:
        return any(
            value is not None
            for value in (
                self.concu,
                self.timeu,
                self.doseu,
                self.amountu,
                self.conversions,
            )
        )

    @classmethod
    def simple(
        cls,
        *,
        conc: str,
        time: str,
        dose: str | None = None,
        amount: str | None = None,
    ) -> "UnitsSpec":
        """Build a simple units specification without an explicit conversion table."""
        return cls(concu=conc, timeu=time, doseu=dose, amountu=amount)




@dataclass(frozen=True, slots=True)
class ResolvedUnitsSpec:
    """Units used effectively for the outgoing PKNCA request."""

    units: UnitsSpec | None
    source: str

@dataclass(frozen=True, slots=True)
class PKNCAOptionsSpec:
    """Optional runtime options applied to the R session during a call."""

    options: Mapping[str, Any] = field(default_factory=dict)

    @property
    def enabled(self) -> bool:
        return bool(self.options)


DEFAULT_INTERVAL_METRICS_SINGLE_IV = {
    "auclast": True,
    "aucinf.obs": True,
    "cmax": True,
    "tmax": True,
    "half.life": True,
    "cl.obs": True,
    "vss.obs": True,
}
DEFAULT_INTERVAL_METRICS_SINGLE_INFUSION = {
    **DEFAULT_INTERVAL_METRICS_SINGLE_IV,
    "ceoi": True,
}
DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR = {
    "auclast": True,
    "aucinf.obs": True,
    "cmax": True,
    "tmax": True,
    "half.life": True,
    # cl.obs and vz.obs are the interval-valid PKNCA codes for extravascular routes.
    # PyxCybSim interprets them as apparent CL/F and Vz/F when the route is EV.
    # cl.f.obs / vz.f.obs are not valid interval columns in the installed PKNCA API.
    "cl.obs": True,
    "vz.obs": True,
}
DEFAULT_INTERVAL_METRICS_TAU = {
    "auclast": True,
    "cmax": True,
    "tmax": True,
    "cmin": True,
    "ctrough": True,
    "ptr": True,
}


@dataclass(frozen=True, slots=True)
class IntervalSpec:
    """Declarative representation of a PKNCA interval row."""

    start: float | int | None = None
    end: float | int | None = None
    metrics: Mapping[str, Any] = field(default_factory=dict)
    match: Mapping[str, Any] = field(default_factory=dict)
    label: str | None = None

    def as_record(self) -> dict[str, Any]:
        """Return the interval as a flat record.

        ``label`` is kept only on the Python side and is not exported to R.
        """
        record = dict(self.match)
        if self.start is not None:
            record["start"] = self.start
        if self.end is not None:
            record["end"] = self.end
        record.update(dict(self.metrics))
        if self.label is not None:
            record["interval_label"] = self.label
        return record

    @classmethod
    def single_dose_infusion(
        cls,
        *,
        start: float = 0.0,
        end: float | int = float("inf"),
        **match: Any,
    ) -> "IntervalSpec":
        """Preset for a true single-dose IV infusion interval.

        Notes
        -----
        This preset is not appropriate for repeated-dose regimens or for groups
        where more than one relevant dose duration may be present. In those
        cases prefer ``partial(...)`` or ``tau_window(...)``.
        """
        return cls(
            start=start,
            end=end,
            metrics=DEFAULT_INTERVAL_METRICS_SINGLE_INFUSION,
            match=match,
            label="single_dose_infusion",
        )

    @classmethod
    def single_dose_iv(
        cls,
        *,
        start: float = 0.0,
        end: float | int = float("inf"),
        **match: Any,
    ) -> "IntervalSpec":
        """Preset for a true single-dose IV bolus interval."""
        return cls(
            start=start,
            end=end,
            metrics=DEFAULT_INTERVAL_METRICS_SINGLE_IV,
            match=match,
            label="single_dose_iv",
        )

    @classmethod
    def single_dose_ev(
        cls,
        *,
        start: float = 0.0,
        end: float | int = float("inf"),
        **match: Any,
    ) -> "IntervalSpec":
        """Preset for a true single-dose extravascular interval."""
        return cls(
            start=start,
            end=end,
            metrics=DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR,
            match=match,
            label="single_dose_ev",
        )

    @classmethod
    def tau_window(
        cls,
        *,
        start: float,
        end: float,
        include_ceoi: bool = False,
        **match: Any,
    ) -> "IntervalSpec":
        """Preset for a dosing-window style interval."""
        metrics = dict(DEFAULT_INTERVAL_METRICS_TAU)
        if include_ceoi:
            metrics["ceoi"] = True
        return cls(
            start=start,
            end=end,
            metrics=metrics,
            match=match,
            label="tau_window",
        )

    @classmethod
    def partial(
        cls,
        *,
        start: float,
        end: float,
        metrics: Mapping[str, Any] | None = None,
        **match: Any,
    ) -> "IntervalSpec":
        """Generic observational interval.

        This is the most robust preset for complex PyxCybSim studies when the
        regimen should not be interpreted as a strict single-dose design.
        """
        return cls(
            start=start,
            end=end,
            metrics=metrics or {"auclast": True},
            match=match,
            label="partial",
        )

    @classmethod
    def observational_window(
        cls,
        *,
        start: float,
        end: float,
        include_cmax: bool = True,
        include_tmax: bool = True,
        **match: Any,
    ) -> "IntervalSpec":
        """Friendly alias for a partial observational window."""
        metrics: dict[str, Any] = {"auclast": True}
        if include_cmax:
            metrics["cmax"] = True
        if include_tmax:
            metrics["tmax"] = True
        return cls(
            start=start,
            end=end,
            metrics=metrics,
            match=match,
            label="observational_window",
        )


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
    """Complete Python-side request sent to the PKNCA adapter.

    ``units`` stores user-supplied unit hints. For requests originating from
    PyxCybSim-exported dose tables, the authoritative dose/time units are kept
    separately in ``exported_dose_units`` and are validated against
    ``units`` before calling PKNCA.
    """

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
    exported_dose_units: Any | None = None
    from_pyxcybsim_tables: bool = False


@dataclass(slots=True)
class NCAResult:
    """Rich result object returned by ``PKNCAClient.run(...)``."""

    raw_results: pd.DataFrame
    intervals_df: pd.DataFrame | None = None
    conc_df: pd.DataFrame | None = None
    dose_df: pd.DataFrame | None = None
    request: NCARequest | None = None
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def exclude_codes(self) -> pd.DataFrame:
        """Return rows carrying a non-null PKNCA exclusion code."""
        if "exclude" not in self.raw_results.columns:
            return pd.DataFrame(columns=self.raw_results.columns)
        return self.raw_results[self.raw_results["exclude"].notna()].copy()

    def failures_by_metric(self) -> pd.DataFrame:
        """Summarize exclusions by metric code and exclusion code."""
        df = self.exclude_codes
        if df.empty or "PPTESTCD" not in df.columns:
            return df
        group_cols = [col for col in ("PPTESTCD", "exclude") if col in df.columns]
        return (
            df.groupby(group_cols, dropna=False)
            .size()
            .reset_index(name="n")
        )

    def extract_metrics(
        self,
        metrics: Sequence[str] | None = None,
        *,
        id_cols: Sequence[str] = ("ID",),
        metric_col: str = "PPTESTCD",
        value_col: str = "PPORRES",
        wide: bool = True,
        aux_cols: Sequence[str] = ("exclude",),
    ) -> pd.DataFrame:
        """Extract a filtered long or wide metric table from ``raw_results``.

        In long mode, the filtered table is returned as-is, preserving diagnostic
        columns such as ``exclude``, ``start``, and ``end`` when present.

        In wide mode, metric values are pivoted from ``value_col`` and any
        requested auxiliary columns present in the dataframe are also pivoted and
        appended using names of the form ``<metric>__<aux_col>``.
        """
        wanted = tuple(metrics) if metrics is not None else (
            "auclast",
            "aucinf.obs",
            "cmax",
            "tmax",
            "cl.obs",
            "vss.obs",
            "half.life",
            "ceoi",
        )
        df = self.raw_results
        if metric_col in df.columns:
            df = df[df[metric_col].isin(wanted)].copy()

        # Normalize common R missing sentinels in auxiliary diagnostic columns
        for aux_col in aux_cols:
            if aux_col in df.columns:
                s = df[aux_col].astype("string").str.strip()
                mask = s.isin(["NA_character_", "NA", ""])
                df[aux_col] = s.mask(mask, pd.NA)

        if (
            not wide
            or metric_col not in df.columns
            or value_col not in df.columns
            or any(column not in df.columns for column in id_cols)
        ):
            return df

        wide_df = df.pivot_table(
            index=list(id_cols),
            columns=metric_col,
            values=value_col,
            aggfunc="first",
        )

        for aux_col in aux_cols:
            if aux_col in df.columns:
                aux_df = df.pivot_table(
                    index=list(id_cols),
                    columns=metric_col,
                    values=aux_col,
                    aggfunc="first",
                )
                aux_df.columns = [f"{col}__{aux_col}" for col in aux_df.columns]
                wide_df = wide_df.join(aux_df)

        return wide_df.reset_index()


class PKNCAClient:
    """High-level adapter between PyxCybSim tables/outcomes and PKNCA."""

    def __init__(
        self,
        *,
        session: RSession | None = None,
        package: Any | None = None,
        auto_install: bool = False,
        repos: str = "https://cloud.r-project.org",
    ) -> None:
        self.session = session or RSession()
        self.package = (
            package
            if package is not None
            else RPackage(
                self.session,
                "PKNCA",
                auto_install=auto_install,
                repos=repos,
            )
        )
        self.pknca = (
            self.package.namespace
            if hasattr(self.package, "namespace")
            else self.package
        )

    @staticmethod
    def default_intervals(
        kind: str,
        *,
        start: float = 0.0,
        end: float | int = float("inf"),
        **match: Any,
    ) -> tuple[IntervalSpec, ...]:
        """Return a default interval preset by semantic kind."""
        lowered = kind.lower()
        if lowered in {"single_infusion", "infusion", "iv_infusion"}:
            return (IntervalSpec.single_dose_infusion(start=start, end=end, **match),)
        if lowered in {"single_iv", "iv"}:
            return (IntervalSpec.single_dose_iv(start=start, end=end, **match),)
        if lowered in {"single_ev", "ev", "extravascular"}:
            return (IntervalSpec.single_dose_ev(start=start, end=end, **match),)
        if lowered in {"tau", "steady_state_tau"}:
            return (IntervalSpec.tau_window(start=start, end=end, **match),)
        raise ValueError(f"Unknown interval preset kind: {kind}")

    def _import_pyxcybsim_datasets_module(self):
        return importlib.import_module("core.scenarios.datasets")

    def _derive_exported_dose_units(self, *, dose_df: pd.DataFrame | None, dose_spec: Any | None = None) -> Any | None:
        module = self._import_pyxcybsim_datasets_module()
        if not hasattr(module, "derive_exported_dose_units"):
            return None
        return module.derive_exported_dose_units(dose_spec=dose_spec, df_dose=dose_df)

    def _resolve_effective_units_spec(self, request: NCARequest) -> ResolvedUnitsSpec:
        """Resolve the units specification sent to PKNCA with strict validation.

        Rules
        -----
        - For PyxCybSim-exported dose tables, the exported dose/time units are the
          authoritative source of truth. User-provided ``request.units`` may only
          complement concentration/conversion information or exactly agree with
          those authoritative units.
        - Contradictions raise ``NCAValidationError``.
        - For PyxCybSim-exported dose tables, absence of determinable dose/time
          units also raises ``NCAValidationError`` to avoid silent metadata drift.
        - For generic external tables, ``request.units`` is forwarded unchanged.
        """
        user_units = request.units
        exported = request.exported_dose_units

        if not request.from_pyxcybsim_tables:
            return ResolvedUnitsSpec(units=user_units, source="user" if user_units is not None else "none")

        if request.dose is None:
            return ResolvedUnitsSpec(units=user_units, source="user" if user_units is not None else "none")

        if exported is None:
            raise NCAValidationError(
                "Dose units for PyxCybSim-exported tables could not be determined. "
                "Pass an explicit dose_spec during export or include homogeneous "
                "TIME_UNIT/DOSE_UNIT columns in the exported dose table."
            )

        timeu = _format_unit(getattr(exported, "time_unit", None))
        doseu = _coalesce_unit(getattr(exported, "dose_unit", None), getattr(exported, "amount_unit", None))
        amountu = _coalesce_unit(getattr(exported, "amount_unit", None), getattr(exported, "dose_unit", None))

        if timeu is None or doseu is None or amountu is None:
            raise NCAValidationError(
                "PyxCybSim-exported dose tables require unambiguous time and dose/amount units. "
                f"Derived units were time={timeu!r}, dose={doseu!r}, amount={amountu!r}."
            )

        if user_units is not None:
            checks = (
                ("timeu", user_units.timeu, timeu),
                ("doseu", user_units.doseu, doseu),
                ("amountu", user_units.amountu, amountu),
            )
            for field_name, user_value, authoritative in checks:
                if user_value is None:
                    continue
                if not _same_unit_symbol(user_value, authoritative):
                    raise NCAValidationError(
                        f"UnitsSpec.{field_name}={_format_unit(user_value)!r} contradicts the "
                        f"PyxCybSim-exported unit {authoritative!r}."
                    )

        effective = UnitsSpec(
            concu=None if user_units is None else _format_unit(user_units.concu),
            timeu=timeu,
            doseu=doseu,
            amountu=amountu,
            conversions=None if user_units is None else user_units.conversions,
        )
        return ResolvedUnitsSpec(units=effective if effective.enabled else None, source="PyxCybSim")


    def request_from_tables(
        self,
        tables: Mapping[str, Any] | LoadedPKNCATables,
        *,
        conc_columns: ConcentrationColumns | None = None,
        dose_columns: DoseColumns | None = None,
        group_cols: Sequence[str] = (),
        intervals: Sequence[IntervalSpec] = (),
        units: UnitsSpec | None = None,
        bloq: BLOQControl | None = None,
        pknca_options: PKNCAOptionsSpec | None = None,
        dropna: bool = False,
        sparse: bool = False,
    ) -> NCARequest:
        """Build an ``NCARequest`` from already prepared concentration/dose tables.

        The ``dose`` table is optional. When omitted, the request runs in
        concentration-only mode and dose-dependent metrics will not be available.
        """
        if isinstance(tables, LoadedPKNCATables):
            conc_raw, dose_raw = tables.conc, tables.dose
            metadata = {
                "conc_source": None
                if tables.conc_source is None
                else str(tables.conc_source),
                "dose_source": None
                if tables.dose_source is None
                else str(tables.dose_source),
            }
        else:
            if "conc" not in tables:
                raise ValueError("tables must contain at least a 'conc' table")
            conc_raw = tables["conc"]
            dose_raw = tables.get("dose", None)
            metadata = {}

        conc_df = coerce_tabular_input(conc_raw)
        dose_df = None if dose_raw is None else coerce_tabular_input(dose_raw)
        conc_columns = conc_columns or ConcentrationColumns.infer(
            conc_df,
            group_cols=group_cols,
        )
        if dose_df is not None:
            dose_columns = dose_columns or DoseColumns.infer(
                dose_df,
                group_cols=group_cols,
            )
        elif dose_columns is not None:
            raise NCAValidationError(
                "dose_columns was provided, but no 'dose' table is available."
            )

        return NCARequest(
            conc=ConcentrationTableSpec(conc_df, conc_columns),
            dose=None
            if dose_df is None
            else DoseTableSpec(dose_df, dose_columns),
            intervals=tuple(intervals),
            dropna=dropna,
            units=units,
            bloq=bloq,
            pknca_options=pknca_options,
            sparse=sparse,
            metadata=metadata,
            exported_dose_units=None,
            from_pyxcybsim_tables=False,
        )

    def request_from_files(self, source: str | Path, **kwargs: Any) -> NCARequest:
        """Build an ``NCARequest`` from paired ``*_conc``/``*_dose`` CSV files."""
        return self.request_from_tables(load_pknca_tables(source), **kwargs)

    def request_from_pyxcybsim_tables(
        self,
        tables: Mapping[str, Any] | LoadedPKNCATables,
        *,
        conc_columns: ConcentrationColumns | None = None,
        dose_columns: DoseColumns | None = None,
        group_cols: Sequence[str] | None = None,
        intervals: Sequence[IntervalSpec] = (),
        units: UnitsSpec | None = None,
        bloq: BLOQControl | None = None,
        pknca_options: PKNCAOptionsSpec | None = None,
        dropna: bool = False,
        sparse: bool = False,
        dose_spec: Any | None = None,
    ) -> NCARequest:
        """Build an ``NCARequest`` from tables emitted by ``scenarios.datasets``.

        The exported ``dose`` table is optional. When it is absent, grouping is
        inferred from the concentration table alone.
        """
        if isinstance(tables, LoadedPKNCATables):
            conc_df = coerce_tabular_input(tables.conc)
            dose_df = None if tables.dose is None else coerce_tabular_input(tables.dose)
        else:
            conc_df = coerce_tabular_input(tables["conc"])
            dose_raw = tables.get("dose", None)
            dose_df = None if dose_raw is None else coerce_tabular_input(dose_raw)

        if group_cols is None:
            inferred = infer_group_columns(
                conc_df,
                reserved=("ID", "TIME", "CONC", "VALUE", "VAR", "LABEL", "UNIT"),
            )
            if dose_df is None:
                group_cols = tuple(inferred)
            else:
                group_cols = tuple(col for col in inferred if col in dose_df.columns)

        base_request = self.request_from_tables(
            tables,
            conc_columns=conc_columns
            or ConcentrationColumns.infer(conc_df, group_cols=group_cols),
            dose_columns=(
                dose_columns
                or DoseColumns.infer(dose_df, group_cols=group_cols)
                if dose_df is not None
                else None
            ),
            group_cols=group_cols,
            intervals=intervals,
            units=units,
            bloq=bloq,
            pknca_options=pknca_options,
            dropna=dropna,
            sparse=sparse,
        )
        return NCARequest(
            conc=base_request.conc,
            dose=base_request.dose,
            intervals=base_request.intervals,
            dropna=base_request.dropna,
            formula=base_request.formula,
            dose_formula=base_request.dose_formula,
            units=base_request.units,
            bloq=base_request.bloq,
            pknca_options=base_request.pknca_options,
            sparse=base_request.sparse,
            metadata=base_request.metadata,
            exported_dose_units=self._derive_exported_dose_units(dose_df=dose_df, dose_spec=dose_spec),
            from_pyxcybsim_tables=True,
        )

    def request_from_long_and_outcomes(
        self,
        df_long: pd.DataFrame,
        outcomes: Sequence[Any],
        *,
        conc_var: str,
        meta_cols: Sequence[str] = (),
        datasets_module: Any | None = None,
        require_exportable_regimen: bool = True,
        intervals: Sequence[IntervalSpec] = (),
        units: UnitsSpec | None = None,
        bloq: BLOQControl | None = None,
        pknca_options: PKNCAOptionsSpec | None = None,
        dropna: bool = False,
        sparse: bool = False,
        dose_spec: Any | None = None,
        include_unit_cols: bool | None = None,
    ) -> NCARequest:
        """Build a request from an explicit long table plus original outcomes."""
        module = datasets_module or self._import_pyxcybsim_datasets_module()
        tables = module.to_pknca_tables(
            df_long,
            outcomes,
            conc_var=conc_var,
            meta_cols=meta_cols,
            require_exportable_regimen=require_exportable_regimen,
            dose_spec=dose_spec,
            include_unit_cols=include_unit_cols,
        )
        return self.request_from_pyxcybsim_tables(
            tables,
            group_cols=tuple(meta_cols),
            intervals=intervals,
            units=units,
            bloq=bloq,
            pknca_options=pknca_options,
            dropna=dropna,
            sparse=sparse,
            dose_spec=dose_spec,
        )

    def _validate_outcome_ids(
        self,
        outcomes: Sequence[Any],
        *,
        id_from_meta: str,
    ) -> None:
        """Ensure all outcomes provide a valid logical identifier in ``case.meta``."""
        bad: list[tuple[int, Any]] = []
        for index, outcome in enumerate(outcomes):
            case = getattr(outcome, "case", None)
            meta = getattr(case, "meta", {}) if case is not None else {}
            value = meta.get(id_from_meta, None)
            if value is None or pd.isna(value):
                bad.append((index, meta.get("case_id", None)))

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
        """Ensure concentration and dose tables define the same group keys."""
        if dose_df is None:
            return

        keys = [*group_cols, subject_col]
        keys = [
            key for key in keys if key in conc_df.columns and key in dose_df.columns
        ]

        conc_groups = set(map(tuple, conc_df[keys].drop_duplicates().to_numpy()))
        dose_groups = set(map(tuple, dose_df[keys].drop_duplicates().to_numpy()))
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
        dose_spec: Any | None = None,
        include_unit_cols: bool | None = None,
    ) -> NCARequest:
        """Build an ``NCARequest`` directly from PyxCybSim run outcomes.

        This is a thin façade over the explicit pipeline:

            outcomes
            -> outcomes_to_long_dataframe(...)
            -> to_pknca_tables(...)
            -> request_from_pyxcybsim_tables(...)

        Notes
        -----
        The keys used in ``IntervalSpec.match`` should be consistent with
        ``meta_cols``. Grouping is forced to ``tuple(meta_cols)`` to avoid
        accidental inclusion of extra metadata columns such as ``case_id`` when
        they are not explicitly requested.

        ``dose_spec`` is passed through to ``to_pknca_tables(...)`` so the
        dose table can be exported in explicit target units. ``include_unit_cols``
        controls whether the effective exported unit columns are included; when
        omitted it follows the default defined by ``dose_spec`` or by the
        datasets exporter.
        """
        module = datasets_module or self._import_pyxcybsim_datasets_module()
        self._validate_outcome_ids(outcomes, id_from_meta=id_from_meta)

        df_long = module.outcomes_to_long_dataframe(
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

        tables = module.to_pknca_tables(
            df_long,
            outcomes,
            conc_var=conc_var,
            meta_cols=meta_cols,
            require_exportable_regimen=require_exportable_regimen,
            dose_spec=dose_spec,
            include_unit_cols=include_unit_cols,
        )

        if "conc" not in tables or "dose" not in tables:
            raise NCAValidationError(
                "PyxCybSim export did not produce both 'conc' and 'dose' tables."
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

        return self.request_from_pyxcybsim_tables(
            tables,
            group_cols=tuple(meta_cols),
            intervals=intervals,
            units=units,
            bloq=bloq,
            pknca_options=pknca_options,
            dropna=dropna,
            sparse=sparse,
            dose_spec=dose_spec,
        )

    def run(self, request: NCARequest) -> NCAResult:
        """Execute an ``NCARequest`` and return an ``NCAResult``."""
        conc_df = self._prepare_conc_table(
            request.conc,
            request.bloq,
            dropna=request.dropna,
        )
        dose_df = (
            self._prepare_dose_table(request.dose, dropna=request.dropna)
            if request.dose is not None
            else None
        )

        self._validate_group_alignment(
            conc_df,
            dose_df,
            group_cols=request.conc.columns.group_cols,
            subject_col=request.conc.columns.subject,
        )

        intervals_df = (
            self._prepare_intervals_table(request.intervals)
            if request.intervals
            else None
        )

        r_conc_df = self.session.py2rpy(conc_df)
        conc_formula = self.session.formula(
            request.formula
            or self._build_formula(
                response_col=request.conc.columns.value,
                time_col=request.conc.columns.time,
                id_col=request.conc.columns.subject,
                group_cols=request.conc.columns.group_cols,
                analyte_col=request.conc.columns.analyte,
            )
        )

        conc_kwargs: dict[str, Any] = {"data": r_conc_df, "formula": conc_formula}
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
                )
            )
            dose_kwargs: dict[str, Any] = {
                "data": r_dose_df,
                "formula": dose_formula,
            }

            duration_col = request.dose.columns.duration
            rate_col = request.dose.columns.rate
            route_col = request.dose.columns.route

            has_duration = (
                duration_col is not None
                and duration_col in dose_df.columns
                and pd.to_numeric(dose_df[duration_col], errors="coerce")
                .fillna(0.0)
                .ne(0.0)
                .any()
            )
            has_rate = (
                rate_col is not None
                and rate_col in dose_df.columns
                and pd.to_numeric(dose_df[rate_col], errors="coerce")
                .fillna(0.0)
                .ne(0.0)
                .any()
            )
            has_route = (
                route_col is not None
                and route_col in dose_df.columns
                and dose_df[route_col].notna().any()
            )

            if has_duration:
                dose_kwargs["duration"] = duration_col
            elif has_rate:
                dose_kwargs["rate"] = rate_col

            if has_route:
                dose_kwargs["route"] = route_col

            pknca_dose = self.pknca.PKNCAdose(**dose_kwargs)

        data_kwargs: dict[str, Any] = {}
        if intervals_df is not None:
            data_kwargs["intervals"] = self.session.py2rpy(intervals_df)

        resolved_units = self._resolve_effective_units_spec(request)
        if (
            resolved_units.units
            and resolved_units.units.enabled
            and hasattr(self.pknca, "pknca_units_table")
        ):
            data_kwargs["units"] = self._build_units_arg(resolved_units.units)

        with self._temporary_pknca_options(request.pknca_options, request.bloq):
            if pknca_dose is None:
                pknca_data = self.pknca.PKNCAdata(pknca_conc, **data_kwargs)
            else:
                pknca_data = self.pknca.PKNCAdata(
                    pknca_conc,
                    pknca_dose,
                    **data_kwargs,
                )
            r_results = self.pknca.pk_nca(pknca_data)

        return NCAResult(
            raw_results=self._extract_results_frame(r_results),
            intervals_df=intervals_df,
            conc_df=conc_df,
            dose_df=dose_df,
            request=request,
            meta={
                "formula": str(conc_formula),
                "dose_formula": None if dose_formula is None else str(dose_formula),
                "request_metadata": dict(request.metadata),
                "units_source": resolved_units.source,
                "resolved_units": None if resolved_units.units is None else {
                    "concu": resolved_units.units.concu,
                    "timeu": resolved_units.units.timeu,
                    "doseu": resolved_units.units.doseu,
                    "amountu": resolved_units.units.amountu,
                },
            },
        )

    def run_tables(
        self,
        tables: Mapping[str, Any] | LoadedPKNCATables,
        **kwargs: Any,
    ) -> NCAResult:
        """Run NCA directly from generic concentration/dose tables."""
        return self.run(self.request_from_tables(tables, **kwargs))

    def run_pyxcybsim_tables(
        self,
        tables: Mapping[str, Any] | LoadedPKNCATables,
        **kwargs: Any,
    ) -> NCAResult:
        """Run NCA from tables generated by ``scenarios.datasets.to_pknca_tables``."""
        return self.run(self.request_from_pyxcybsim_tables(tables, **kwargs))

    def run_long_and_outcomes(
        self,
        df_long: pd.DataFrame,
        outcomes: Sequence[Any],
        **kwargs: Any,
    ) -> NCAResult:
        """Run NCA from an explicit long dataset plus outcomes."""
        return self.run(self.request_from_long_and_outcomes(df_long, outcomes, **kwargs))

    def run_from_outcomes(
        self,
        outcomes: Sequence[Any],
        **kwargs: Any,
    ) -> NCAResult:
        """Run NCA directly from PyxCybSim outcomes using the compact façade."""
        return self.run(self.request_from_outcomes(outcomes, **kwargs))

    def run_files(self, source: str | Path, **kwargs: Any) -> NCAResult:
        """Run NCA from paired ``*_conc``/``*_dose`` CSV files."""
        return self.run(self.request_from_files(source, **kwargs))

    def calculate_result(
        self,
        conc_data: pd.DataFrame | Mapping[str, Any],
        dose_data: pd.DataFrame | Mapping[str, Any] | None = None,
        *,
        subject_col: str = "subject",
        time_col: str = "time",
        conc_col: str = "conc",
        dose_col: str = "dose",
        group_cols: Sequence[str] = (),
    ) -> NCAResult:
        """Modern compatibility API returning a rich ``NCAResult`` object."""
        request = NCARequest(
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
            dose=None
            if dose_data is None
            else DoseTableSpec(
                dose_data,
                DoseColumns(
                    subject=subject_col,
                    time=time_col,
                    value=dose_col,
                    group_cols=tuple(group_cols),
                    string_cols=tuple(group_cols),
                ),
            ),
            exported_dose_units=None,
            from_pyxcybsim_tables=False,
        )
        return self.run(request)

    def calculate(
        self,
        conc_data: pd.DataFrame | Mapping[str, Any],
        dose_data: pd.DataFrame | Mapping[str, Any] | None = None,
        *,
        subject_col: str = "subject",
        time_col: str = "time",
        conc_col: str = "conc",
        dose_col: str = "dose",
        group_cols: Sequence[str] = (),
    ) -> pd.DataFrame:
        """Backward-compatible API returning the raw PKNCA result table."""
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
        """Normalize subject identifiers as strings.

        Subject identifiers are labels, not magnitudes. They must not be passed
        through ``to_numeric(..., errors="coerce")``.
        """
        out = df.copy()
        if subject_col not in out.columns:
            return out
        out[subject_col] = out[subject_col].map(
            lambda value: pd.NA if pd.isna(value) else str(value)
        ).astype("string")
        return out

    def _prepare_conc_table(
        self,
        spec: ConcentrationTableSpec,
        bloq: BLOQControl | None,
        *,
        dropna: bool,
    ) -> pd.DataFrame:
        """Sanitize the concentration table before sending it to R."""
        cols = spec.columns
        blq_col = bloq.blq_col if bloq and bloq.blq_col else cols.blq
        lloq_col = bloq.lloq_col if bloq and bloq.lloq_col else cols.lloq
        bool_cols = tuple(column for column in (blq_col,) if column)

        string_cols = tuple(
            dict.fromkeys(
                (
                    cols.subject,
                    *cols.string_cols,
                    *cols.group_cols,
                    *([cols.analyte] if cols.analyte else []),
                    *([cols.route] if cols.route else []),
                )
            )
        )
        numeric_cols = [
            column
            for column in cols.required
            if column not in string_cols and column not in bool_cols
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

        if (
            bloq
            and bloq.infer_from_lloq
            and blq_col is None
            and lloq_col
            and lloq_col in df.columns
        ):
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
                "Concentration table contains missing TIME values after "
                f"sanitization. Offending rows:\n{bad}"
            )

        if df[cols.subject].isna().any():
            bad = df[df[cols.subject].isna()].head(20)
            raise NCAValidationError(
                "Concentration table contains missing subject identifiers after "
                f"sanitization. Offending rows:\n{bad}"
            )

        return df

    def _prepare_dose_table(
        self,
        spec: DoseTableSpec | None,
        *,
        dropna: bool,
    ) -> pd.DataFrame | None:
        """Sanitize the dose table before sending it to R."""
        if spec is None:
            return None

        cols = spec.columns
        string_cols = tuple(
            dict.fromkeys(
                (
                    cols.subject,
                    *cols.string_cols,
                    *cols.group_cols,
                    *([cols.analyte] if cols.analyte else []),
                    *([cols.route] if cols.route else []),
                )
            )
        )
        numeric_cols = [
            column for column in cols.required if column not in string_cols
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
                "Dose table contains missing subject identifiers after "
                f"sanitization. Offending rows:\n{bad}"
            )

        return df

    def _prepare_intervals_table(
        self,
        intervals: Sequence[IntervalSpec],
    ) -> pd.DataFrame:
        """Build and normalize the PKNCA interval table.

        Missing metric flags in heterogeneous interval rows are filled with
        ``False``. Python-only metadata columns are removed before export.
        """
        rows = [interval.as_record() for interval in intervals]
        df = pd.DataFrame(rows)

        if "interval_label" in df.columns:
            df = df.drop(columns=["interval_label"])

        if "start" not in df.columns or "end" not in df.columns:
            raise NCAValidationError("Intervals must define 'start' and 'end'.")

        df["start"] = pd.to_numeric(df["start"], errors="coerce")
        df["end"] = pd.to_numeric(df["end"], errors="coerce")

        if df["start"].isna().any() or df["end"].isna().any():
            raise NCAValidationError(
                "Interval table contains missing start/end values."
            )

        for column in df.columns:
            if column in {"start", "end"}:
                continue

            non_null = df[column].dropna()
            if non_null.empty:
                continue

            is_bool_like = non_null.map(
                lambda value: isinstance(value, (bool, int))
                and value in (0, 1, True, False)
            ).all()
            if is_bool_like:
                df[column] = df[column].fillna(False).astype(bool)

        return df

    def _build_units_arg(self, units: UnitsSpec) -> Any:
        """Build the ``units=`` argument for ``PKNCAdata(...)``."""
        kwargs = {
            key: getattr(units, key)
            for key in ("concu", "timeu", "doseu", "amountu")
            if getattr(units, key) is not None
        }
        if units.conversions is not None:
            kwargs["conversions"] = self.session.py2rpy(units.conversions)
        return self.pknca.pknca_units_table(**kwargs)

    def _extract_results_frame(self, r_results: Any) -> pd.DataFrame:
        """Extract the PKNCA result table as a pandas DataFrame."""
        try:
            result = r_results.rx2("result")
        except Exception:
            result = r_results
        out = self.session.rpy2py(result)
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
        """Build a flat R conditioning formula for PKNCA.

        A ``+``-separated grouping structure is used instead of ``/`` because
        ``PKNCAdose`` rejects slash-based formulas and a flat structure better
        matches the PyxCybSim export contract.
        """
        grouping = [*group_cols, id_col]
        if analyte_col and analyte_col not in grouping:
            grouping.append(analyte_col)
        rhs = separator.join(grouping)
        return f"{response_col} ~ {time_col} | {rhs}"

    def _apply_bloq_control(
        self,
        df: pd.DataFrame,
        *,
        value_col: str,
        blq_col: str,
        mode: str,
    ) -> pd.DataFrame:
        """Apply the selected BLOQ handling mode to a prepared concentration table."""
        lowered = mode.lower().strip()
        mask = normalize_blq_series(df[blq_col]).fillna(False)
        out = df.copy()

        if lowered == "keep":
            out[blq_col] = mask.astype("boolean")
            return out
        if lowered == "drop":
            return out.loc[~mask].reset_index(drop=True)
        if lowered == "zero":
            out.loc[mask, value_col] = 0.0
            out[blq_col] = mask.astype("boolean")
            return out
        if lowered == "nan":
            out.loc[mask, value_col] = pd.NA
            out[blq_col] = mask.astype("boolean")
            return out

        raise NCAValidationError(f"Unsupported BLOQ mode: {mode!r}")

    def _temporary_pknca_options(
        self,
        spec: PKNCAOptionsSpec | None,
        bloq: BLOQControl | None = None,
    ):
        """Temporarily apply requested PKNCA-related R options."""
        options = dict(spec.options) if spec and spec.enabled else {}
        if bloq and bloq.segments:
            for key, value in bloq.segments.items():
                options[f"conc.blq.{key}"] = value
        return (
            self.session.temporary_options(**options)
            if options
            else nullcontext()
        )

    def to_pandas(self, raw: Any) -> pd.DataFrame:
        """
        Convert a raw R-side PKNCA object into a pandas DataFrame.

        This helper is intended only for advanced inspection workflows.
        Standard PyxCybSim execution already returns ``NCAResult.raw_results``
        as a pandas DataFrame through ``_extract_results_frame(...)``.
        """
        if raw is None:
            raise ValueError("raw_results is None")

        r_df = self.session.ro.r("as.data.frame")(raw)
        out = self.session.rpy2py(r_df)
        return out if isinstance(out, pd.DataFrame) else pd.DataFrame(out)

class PKNCAWrapper(PKNCAClient):
    """Backward-compatible alias for :class:`PKNCAClient`.

    This wrapper is kept for compatibility with older notebooks and scripts.
    Prefer :class:`PKNCAClient` in new code.
    """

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
        """Backward-compatible helper operating on a raw result DataFrame."""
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
                (
                    candidate
                    for candidate in candidates
                    if all(column in raw_results.columns for column in candidate)
                ),
                tuple(
                    column
                    for column in ("ID", "subject")
                    if column in raw_results.columns
                ),
            )

        result = NCAResult(raw_results=raw_results)
        return result.extract_metrics(
            metrics=metrics,
            id_cols=id_cols,
            metric_col=metric_col,
            value_col=value_col,
            wide=wide,
        )


# ---------------------------------------------------------------------------
# Pure-Python PKNCA helper utilities
# ---------------------------------------------------------------------------
import math as _math


@dataclass(frozen=True, slots=True)
class PKNCARawColumns:
    """Column contract for a PKNCA raw-results DataFrame.

    Attributes
    ----------
    metric:
        Column containing the PKNCA metric name (e.g. ``"PPTESTCD"``).
    value:
        Column containing the numeric metric value (e.g. ``"PPORRES"``).
    subject:
        Column identifying the subject or individual (e.g. ``"subject"``).
    exclude:
        Optional column name for the PKNCA exclusion flag.
    """

    metric: str = "PPTESTCD"
    value: str = "PPORRES"
    subject: str = "subject"
    exclude: str | None = "exclude"


@dataclass(frozen=True, slots=True)
class PKNCAMetricPick:
    """Result of :func:`pick_pknca_metric`."""

    metric: str
    subject: Any
    value: float
    excluded: bool


def infer_pknca_raw_columns(df: pd.DataFrame) -> PKNCARawColumns:
    """Infer a :class:`PKNCARawColumns` contract from column names.

    Checks common PKNCA output column aliases. Falls back to the class
    defaults when no alias is matched.

    Parameters
    ----------
    df:
        A PKNCA raw-results DataFrame.

    Returns
    -------
    PKNCARawColumns
        Column contract for ``df``.
    """
    _METRIC_ALIASES = ("PPTESTCD", "metric", "PARAMETER", "parameter")
    _VALUE_ALIASES = ("PPORRES", "value", "RESULT", "result")
    _SUBJECT_ALIASES = ("subject", "ID", "SUBJID", "USUBJID")
    _EXCLUDE_ALIASES = ("exclude", "EXCLUDE", "excluded")

    def _first_found(candidates: tuple[str, ...]) -> str | None:
        return next((c for c in candidates if c in df.columns), None)

    metric = _first_found(_METRIC_ALIASES) or PKNCARawColumns.__dataclass_fields__["metric"].default
    value = _first_found(_VALUE_ALIASES) or PKNCARawColumns.__dataclass_fields__["value"].default
    subject = _first_found(_SUBJECT_ALIASES) or PKNCARawColumns.__dataclass_fields__["subject"].default
    exclude = _first_found(_EXCLUDE_ALIASES)
    return PKNCARawColumns(metric=metric, value=value, subject=subject, exclude=exclude)


def is_pknca_nonexcluded(
    df: pd.DataFrame,
    cols: PKNCARawColumns | None = None,
) -> pd.Series:
    """Return a boolean Series that is True for non-excluded rows.

    If ``cols.exclude`` is None or the column is absent from ``df``, all rows
    are considered non-excluded.

    Parameters
    ----------
    df:
        PKNCA raw-results DataFrame.
    cols:
        Column contract. If None, inferred from ``df``.

    Returns
    -------
    pd.Series
        Boolean mask aligned with ``df.index``.
    """
    if cols is None:
        cols = infer_pknca_raw_columns(df)
    if cols.exclude is None or cols.exclude not in df.columns:
        return pd.Series(True, index=df.index)
    excl = df[cols.exclude]
    return excl.isna() | (excl.astype(str).str.strip() == "")


def pick_pknca_metric(
    df: pd.DataFrame,
    metric: str,
    subject: Any = None,
    *,
    cols: PKNCARawColumns | None = None,
    nonexcluded_only: bool = True,
) -> PKNCAMetricPick | None:
    """Extract a single metric value for one subject from a PKNCA results table.

    Parameters
    ----------
    df:
        PKNCA raw-results DataFrame.
    metric:
        PKNCA metric name to retrieve (e.g. ``"cl.obs"``).
    subject:
        Subject identifier. If None and the DataFrame contains exactly one
        unique subject, that subject is used automatically.
    cols:
        Column contract. If None, inferred from ``df``.
    nonexcluded_only:
        If True, only non-excluded rows are considered.

    Returns
    -------
    PKNCAMetricPick or None
        The first matching result, or None if no match is found.
    """
    if cols is None:
        cols = infer_pknca_raw_columns(df)

    mask = df[cols.metric] == metric
    if nonexcluded_only:
        mask = mask & is_pknca_nonexcluded(df, cols)

    sub = df[mask]
    if subject is not None:
        sub = sub[sub[cols.subject] == subject]
    elif cols.subject in sub.columns:
        unique_subjects = sub[cols.subject].unique()
        if len(unique_subjects) == 1:
            subject = unique_subjects[0]
        elif len(unique_subjects) > 1:
            raise ValueError(
                f"Multiple subjects found for metric '{metric}'. "
                "Provide a subject identifier."
            )

    if sub.empty:
        return None

    row = sub.iloc[0]
    excluded = not bool(is_pknca_nonexcluded(df, cols).loc[row.name])
    return PKNCAMetricPick(
        metric=metric,
        subject=subject,
        value=float(row[cols.value]),
        excluded=excluded,
    )


def group_pknca_raw_by_id(
    df: pd.DataFrame,
    id_cols: Sequence[str] | None = None,
    *,
    cols: PKNCARawColumns | None = None,
) -> dict[tuple, pd.DataFrame]:
    """Partition a PKNCA raw-results DataFrame into per-subject sub-tables.

    Parameters
    ----------
    df:
        PKNCA raw-results DataFrame.
    id_cols:
        Columns that jointly identify a subject. If None, uses
        ``[cols.subject]``.
    cols:
        Column contract. If None, inferred from ``df``.

    Returns
    -------
    dict
        Mapping of subject-key tuples to sub-DataFrames.
    """
    if cols is None:
        cols = infer_pknca_raw_columns(df)
    if id_cols is None:
        id_cols = [cols.subject]
    missing = [c for c in id_cols if c not in df.columns]
    if missing:
        raise KeyError(f"id_cols not found in DataFrame: {missing}")
    groups: dict[tuple, pd.DataFrame] = {}
    for key, sub in df.groupby(id_cols, sort=False):
        groups[key if isinstance(key, tuple) else (key,)] = sub.reset_index(drop=True)
    return groups


def single_dose_interval_metrics(
    route: str = "extravascular",
    *,
    start: float = 0.0,
    end: float = float("inf"),
    extra_metrics: Mapping[str, Any] | None = None,
) -> IntervalSpec:
    """Build a standard single-dose :class:`IntervalSpec` for a given route.

    Parameters
    ----------
    route:
        ``"extravascular"``, ``"iv_bolus"``, or ``"iv_infusion"``.
    start, end:
        Interval boundaries in time units.
    extra_metrics:
        Additional metric flags merged on top of the route defaults.

    Returns
    -------
    IntervalSpec
        A ready-to-use interval for :class:`NCARequest`.

    Raises
    ------
    ValueError
        If ``route`` is not recognised.
    """
    _ROUTE_DEFAULTS: dict[str, dict[str, Any]] = {
        "extravascular": dict(DEFAULT_INTERVAL_METRICS_EXTRAVASCULAR),
        "iv_bolus": dict(DEFAULT_INTERVAL_METRICS_SINGLE_IV),
        "iv_infusion": dict(DEFAULT_INTERVAL_METRICS_SINGLE_INFUSION),
    }
    if route not in _ROUTE_DEFAULTS:
        raise ValueError(
            f"Unknown route '{route}'. Choose from: {sorted(_ROUTE_DEFAULTS)}."
        )
    metrics: dict[str, Any] = dict(_ROUTE_DEFAULTS[route])
    if extra_metrics:
        metrics.update(extra_metrics)
    return IntervalSpec(start=start, end=end, metrics=metrics)


def validate_pknca_table_alignment(
    conc_df: pd.DataFrame,
    dose_df: pd.DataFrame,
    *,
    conc_cols: ConcentrationColumns | None = None,
    dose_cols: DoseColumns | None = None,
) -> list[str]:
    """Check that concentration and dose tables share the same subject set.

    Parameters
    ----------
    conc_df:
        Concentration DataFrame.
    dose_df:
        Dose DataFrame.
    conc_cols:
        Column contract for the concentration table. If None, the default
        :class:`ConcentrationColumns` subjects column (``"subject"``) is used.
    dose_cols:
        Column contract for the dose table. If None, the default
        :class:`DoseColumns` subjects column (``"subject"``) is used.

    Returns
    -------
    list[str]
        List of warning messages. Empty list means the tables are aligned.
    """
    c_subj = conc_cols.subject if conc_cols is not None else "subject"
    d_subj = dose_cols.subject if dose_cols is not None else "subject"

    warnings: list[str] = []
    if c_subj not in conc_df.columns:
        warnings.append(f"Concentration table missing subject column '{c_subj}'.")
        return warnings
    if d_subj not in dose_df.columns:
        warnings.append(f"Dose table missing subject column '{d_subj}'.")
        return warnings

    conc_subjects = set(conc_df[c_subj].dropna().unique())
    dose_subjects = set(dose_df[d_subj].dropna().unique())
    only_conc = conc_subjects - dose_subjects
    only_dose = dose_subjects - conc_subjects
    if only_conc:
        warnings.append(f"Subjects in conc but not dose: {sorted(only_conc)}.")
    if only_dose:
        warnings.append(f"Subjects in dose but not conc: {sorted(only_dose)}.")
    return warnings


def build_route_pknca_tables_from_canonical(
    df: pd.DataFrame,
    *,
    subject_col: str = "subject",
    time_col: str = "time",
    conc_col: str = "conc",
    dose_col: str = "dose",
    route_col: str = "route",
    nominal_dose_time: float = 0.0,
) -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
    """Split a canonical long DataFrame into per-route (conc, dose) table pairs.

    The canonical format is a single long DataFrame with one row per
    observation. Rows without a concentration (NaN in ``conc_col``) and without
    a dose (NaN in ``dose_col``) are silently dropped.

    Parameters
    ----------
    df:
        Canonical input DataFrame.
    subject_col, time_col, conc_col, dose_col, route_col:
        Column names in ``df``.
    nominal_dose_time:
        Time value inserted into the dose table when the dose time is not
        explicitly available.

    Returns
    -------
    dict
        ``{route_label: (conc_df, dose_df)}`` for each unique value in
        ``route_col``.

    Raises
    ------
    KeyError
        If any of the required columns are absent.
    """
    required = [subject_col, time_col, conc_col, dose_col, route_col]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise KeyError(f"Required columns missing from DataFrame: {missing}")

    result: dict[str, tuple[pd.DataFrame, pd.DataFrame]] = {}
    for route_label, group in df.groupby(route_col, sort=False):
        conc_rows = group[group[conc_col].notna()].copy()
        dose_rows = group[group[dose_col].notna()].copy()

        conc_out = conc_rows[[subject_col, time_col, conc_col]].reset_index(drop=True)
        conc_out.columns = pd.Index(["subject", "time", "conc"])

        if dose_rows.empty:
            dose_out = pd.DataFrame(columns=["subject", "time", "dose"])
        else:
            dose_out = dose_rows[[subject_col, dose_col]].copy()
            dose_out.insert(1, "time", nominal_dose_time)
            dose_out.columns = pd.Index(["subject", "time", "dose"])
            dose_out = dose_out.reset_index(drop=True)

        result[str(route_label)] = (conc_out, dose_out)
    return result


# ---------------------------------------------------------------------------
# Multi-metric wide-table extraction
# ---------------------------------------------------------------------------

# Canonical default candidate mapping.
# ``cl.obs`` / ``vz.obs`` are the valid PKNCA interval codes for both IV and
# EV routes.  PyxCybSim interprets them as true CL / Vz for IV data and as
# apparent CL/F and Vz/F for EV data.  ``cl.f.obs`` and ``vz.f.obs`` are NOT
# valid PKNCA interval column names and are therefore absent here.
DEFAULT_PKNCA_METRIC_CANDIDATES: dict[str, list[str]] = {
    "AUCinf": ["aucinf.obs", "aucinf.pred", "aucinf"],
    "AUMCinf": ["aumcinf.obs", "aumcinf.pred", "aumcinf", "aumc.inf.obs"],
    "AUClast": ["auclast"],
    "Cmax": ["cmax"],
    "Tmax": ["tmax"],
    "lambda_z": ["lambda.z"],
    "half_life": ["half.life"],
    "CL_over_F": ["cl.obs", "cl.pred", "cl"],
    "Vss": ["vss.obs", "vss.pred", "vss"],
    "Vz_over_F": ["vz.obs", "vz.pred", "vz"],
}


def pick_pknca_metrics(
    raw_results: "NCAResult | pd.DataFrame",
    metrics: dict[str, list[str]] | None = None,
    *,
    group_cols: Sequence[str] | None = None,
    strict: bool = False,
    cols: PKNCARawColumns | None = None,
) -> pd.DataFrame:
    """Extract a wide per-subject metrics table from PKNCA raw results.

    For each subject group, each output metric is resolved by trying the
    supplied PKNCA candidate codes in order.  Non-excluded rows are preferred;
    excluded rows are used as a fallback to preserve diagnostic information.
    The resolved source code is stored in a companion ``<metric>__source``
    column.

    Parameters
    ----------
    raw_results:
        :class:`NCAResult` or a raw-results DataFrame.  Must contain
        ``PPTESTCD`` / ``PPORRES`` or equivalent columns recognised by
        :func:`infer_pknca_raw_columns`.
    metrics:
        Mapping of output column name to an ordered list of PKNCA candidate
        codes to try, e.g. ``{"CL_over_F": ["cl.obs", "cl.pred", "cl"]}``.
        When *None*, :data:`DEFAULT_PKNCA_METRIC_CANDIDATES` is used.
    group_cols:
        Columns that jointly identify a subject group.  When *None*, the
        subject column inferred from the column contract is used.
    strict:
        If *True*, raises :exc:`ValueError` when any metric cannot be
        resolved for any subject group.  If *False*, missing values are
        represented as ``float("nan")`` with source ``"metric_absent"``.
    cols:
        Column contract.  If *None*, inferred via
        :func:`infer_pknca_raw_columns`.

    Returns
    -------
    pd.DataFrame
        Wide table with one row per subject group.  Columns: the group
        identifier columns, one value column per metric, and one
        ``<metric>__source`` column per metric.

    Notes
    -----
    ``cl.obs`` / ``vz.obs`` are the valid PKNCA interval codes for both IV
    and EV routes.  Their pharmacokinetic interpretation (true CL / Vz for
    IV data; apparent CL/F and Vz/F for EV data) is the caller's
    responsibility.

    ``cl.f.obs`` and ``vz.f.obs`` are **not** valid PKNCA interval column
    names and are never included as candidates in this function.
    """
    if isinstance(raw_results, NCAResult):
        df = raw_results.raw_results
    else:
        df = raw_results

    if df is None or (hasattr(df, "empty") and df.empty):
        return pd.DataFrame()

    if cols is None:
        cols = infer_pknca_raw_columns(df)
    if metrics is None:
        metrics = DEFAULT_PKNCA_METRIC_CANDIDATES
    if group_cols is None:
        group_cols = [cols.subject]

    missing_gc = [c for c in group_cols if c not in df.columns]
    if missing_gc:
        raise KeyError(f"group_cols not found in DataFrame: {missing_gc}")

    rows: list[dict[str, Any]] = []
    for key, group in df.groupby(list(group_cols), sort=False):
        row: dict[str, Any] = {}
        key_tuple = key if isinstance(key, tuple) else (key,)
        for gc, kv in zip(group_cols, key_tuple):
            row[gc] = kv

        for out_name, candidates in metrics.items():
            value = float("nan")
            source = "metric_absent"
            for code in candidates:
                pick = pick_pknca_metric(group, code, cols=cols, nonexcluded_only=True)
                if pick is not None:
                    value = pick.value
                    source = code
                    break
                # Excluded-row fallback to preserve diagnostic information.
                pick_any = pick_pknca_metric(
                    group, code, cols=cols, nonexcluded_only=False
                )
                if pick_any is not None:
                    value = pick_any.value
                    source = f"{code}__excluded"
                    break

            if strict and not _math.isfinite(value):
                raise ValueError(
                    f"Metric '{out_name}' not found for subject group "
                    f"{key_tuple!r}. Candidates tried: {candidates}. "
                    "Use strict=False to allow missing metrics."
                )
            row[out_name] = value
            row[f"{out_name}__source"] = source

        rows.append(row)

    return pd.DataFrame(rows)

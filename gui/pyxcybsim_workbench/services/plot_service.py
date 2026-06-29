"""Non-Qt plot recipe planning for stored Workbench result artifacts."""

from __future__ import annotations

import csv
from collections import defaultdict
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from ..viewmodels.diagnostics import DiagnosticStage, WorkbenchDiagnostic, diagnostic_from_exception
from ..viewmodels.plots import (
    MonitorPlotPlan,
    PlotColumnSummary,
    PlotFigureStatus,
    PlotKind,
    PlotRecipe,
    PlotRecipePlan,
    PlotRenderFailureKind,
    PlotRenderResult,
    PlotRenderStatus,
)
from ..viewmodels.results import ExperimentResultSummary, ResultTableSummary


PLOT_SERVICE_NAME = "gui.pyxcybsim_workbench.services.plot_service"
SUPPORTED_TABLE_SUFFIXES = {".csv": ",", ".tsv": "\t"}
DEFAULT_SAMPLE_ROWS = 200


def plan_plot_recipe_for_artifact(
    path: str | Path,
    *,
    table_key: str = "data",
    output_path: str | Path | None = None,
    overwrite: bool = False,
    plot_kind: PlotKind | str | None = None,
    x_column: str | None = None,
    y_columns: Sequence[str] | None = None,
) -> PlotRenderResult:
    """Plan a reproducible plot recipe from a stored CSV/TSV artifact."""

    source_path = Path(path)
    preflight = _preflight_table_artifact(source_path)
    if preflight is not None:
        return preflight

    try:
        table = _read_delimited_table_preview(source_path)
    except Exception as exc:  # pragma: no cover - defensive filesystem boundary
        diagnostic = diagnostic_from_exception(
            exc,
            stage=DiagnosticStage.PARSE,
            source_name=str(source_path),
        )
        return PlotRenderResult(
            status=PlotRenderStatus.FAILED,
            failure_kind=PlotRenderFailureKind.READ,
            diagnostics=(diagnostic,),
            message=str(exc),
        )

    if table.row_count == 0:
        diagnostic = _diagnostic(
            "Plot recipes require at least one data row.",
            source_name=str(source_path),
            code="plot.empty_table",
        )
        return PlotRenderResult(
            status=PlotRenderStatus.FAILED,
            failure_kind=PlotRenderFailureKind.EMPTY_TABLE,
            diagnostics=(diagnostic,),
            message=diagnostic.message,
        )

    recipe = _recipe_from_table_summary(
        table,
        source_path=source_path,
        table_key=table_key,
        output_path=_default_output_path(source_path, output_path=output_path),
        plot_kind=plot_kind,
        x_column=x_column,
        y_columns=y_columns,
        title=source_path.stem,
        provenance=(
            ("source_path", str(source_path)),
            ("table_key", table_key),
            ("tool", PLOT_SERVICE_NAME),
            ("rendered", "false"),
        ),
    )
    if recipe is None:
        diagnostic = _diagnostic(
            "No numeric value column could be inferred for a plot recipe.",
            source_name=str(source_path),
            code="plot.no_numeric_values",
        )
        return PlotRenderResult(
            status=PlotRenderStatus.FAILED,
            failure_kind=PlotRenderFailureKind.NO_NUMERIC_VALUES,
            diagnostics=(diagnostic,),
            message=diagnostic.message,
        )

    output_status = classify_plot_figure_status(source_path, recipe.output_path)
    overwrite_required = recipe.output_path is not None and recipe.output_path.exists() and not overwrite
    if overwrite_required:
        output_status = PlotFigureStatus.OVERWRITE_REQUIRED

    plan = PlotRecipePlan(
        recipe=recipe,
        output_status=output_status,
        overwrite_required=overwrite_required,
        message=(
            "Plot recipe planned; existing figure requires explicit overwrite."
            if overwrite_required
            else "Plot recipe planned; no figure was written."
        ),
    )
    return PlotRenderResult(
        status=PlotRenderStatus.PLANNED,
        plan=plan,
        message=plan.message,
    )


def write_plot_figure(recipe: PlotRecipe, *, overwrite: bool = False) -> PlotRenderResult:
    """Render a plot figure through an explicit write call when matplotlib is available."""

    if recipe.source_path is None or not recipe.source_path.exists():
        diagnostic = _diagnostic(
            "A stored source table is required before rendering a figure.",
            source_name="" if recipe.source_path is None else str(recipe.source_path),
            code="plot.render.missing_source",
        )
        return PlotRenderResult(
            status=PlotRenderStatus.FAILED,
            failure_kind=PlotRenderFailureKind.MISSING_SOURCE,
            diagnostics=(diagnostic,),
            message=diagnostic.message,
        )
    if recipe.output_path is None:
        diagnostic = _diagnostic(
            "A figure output path is required before rendering.",
            source_name=str(recipe.source_path),
            code="plot.render.output_path",
        )
        return PlotRenderResult(
            status=PlotRenderStatus.FAILED,
            failure_kind=PlotRenderFailureKind.WRITE,
            diagnostics=(diagnostic,),
            message=diagnostic.message,
        )
    if recipe.output_path.exists() and not overwrite:
        diagnostic = _diagnostic(
            "Plot figure exists; pass overwrite=True to replace it.",
            source_name=str(recipe.output_path),
            code="plot.render.protected_output",
            stage=DiagnosticStage.WRITE,
        )
        return PlotRenderResult(
            status=PlotRenderStatus.BLOCKED,
            failure_kind=PlotRenderFailureKind.PROTECTED_OUTPUT,
            diagnostics=(diagnostic,),
            plan=PlotRecipePlan(
                recipe=recipe,
                output_status=PlotFigureStatus.OVERWRITE_REQUIRED,
                overwrite_required=True,
                diagnostics=(diagnostic,),
                message=diagnostic.message,
            ),
            message=diagnostic.message,
        )

    try:
        import matplotlib

        matplotlib.use("Agg", force=True)
        from matplotlib import pyplot as plt
    except Exception as exc:  # pragma: no cover - environment dependent
        diagnostic = diagnostic_from_exception(
            exc,
            stage=DiagnosticStage.INTERNAL,
            source_name=str(recipe.source_path),
        )
        return PlotRenderResult(
            status=PlotRenderStatus.SKIPPED,
            failure_kind=PlotRenderFailureKind.BACKEND_UNAVAILABLE,
            diagnostics=(diagnostic,),
            plan=PlotRecipePlan(
                recipe=recipe,
                output_status=classify_plot_figure_status(recipe.source_path, recipe.output_path),
                message="Matplotlib is unavailable; figure rendering skipped.",
            ),
            message="Matplotlib is unavailable; figure rendering skipped.",
        )

    try:
        rows = _read_delimited_rows(recipe.source_path)
        if not _render_rows(rows, recipe, plt=plt):
            diagnostic = _diagnostic(
                "No plottable numeric points were found.",
                source_name=str(recipe.source_path),
                code="plot.render.no_points",
            )
            return PlotRenderResult(
                status=PlotRenderStatus.FAILED,
                failure_kind=PlotRenderFailureKind.NO_NUMERIC_VALUES,
                diagnostics=(diagnostic,),
                message=diagnostic.message,
            )
        recipe.output_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(recipe.output_path, bbox_inches="tight")
        plt.close()
    except Exception as exc:  # pragma: no cover - defensive backend/filesystem boundary
        try:
            plt.close()
        except Exception:
            pass
        diagnostic = diagnostic_from_exception(
            exc,
            stage=DiagnosticStage.WRITE,
            source_name=str(recipe.output_path),
        )
        return PlotRenderResult(
            status=PlotRenderStatus.FAILED,
            failure_kind=PlotRenderFailureKind.WRITE,
            diagnostics=(diagnostic,),
            message=str(exc),
        )

    plan = PlotRecipePlan(
        recipe=recipe,
        output_status=classify_plot_figure_status(recipe.source_path, recipe.output_path),
        message="Plot figure written.",
    )
    return PlotRenderResult(
        status=PlotRenderStatus.WRITTEN,
        plan=plan,
        message="Plot figure written.",
    )


def build_monitor_plot_plan(summary: ExperimentResultSummary) -> MonitorPlotPlan:
    """Build monitor-facing plot previews from already-indexed result artifacts."""

    recipes: list[PlotRecipe] = []
    diagnostics: list[WorkbenchDiagnostic] = []
    for artifact in summary.artifact_index.dataset_artifacts:
        for table in artifact.tables:
            recipe = _recipe_from_table_summary(
                table,
                source_path=None,
                table_key=f"{artifact.name}:{table.key}",
                output_path=None,
                title=f"{artifact.name} {table.key}",
                provenance=(
                    ("experiment_name", summary.experiment_name),
                    ("artifact_name", artifact.name),
                    ("artifact_category", artifact.category),
                    ("artifact_kind", artifact.kind),
                    ("table_key", table.key),
                    ("tool", PLOT_SERVICE_NAME),
                    ("rendered", "false"),
                ),
            )
            if recipe is None:
                diagnostics.append(
                    _diagnostic(
                        f"No plot recipe could be inferred for dataset artifact {artifact.name!r}.",
                        source_name=None,
                        code="plot.monitor.no_recipe",
                        severity="warning",
                    )
                )
            else:
                recipes.append(recipe)
    return MonitorPlotPlan(recipes=tuple(recipes), diagnostics=tuple(diagnostics))


def summarize_plot_recipe(recipe: PlotRecipe) -> tuple[tuple[str, str], ...]:
    """Return stable metadata pairs for status panels or logs."""

    return (
        ("source_path", "" if recipe.source_path is None else str(recipe.source_path)),
        ("table_key", recipe.table_key),
        ("plot_kind", recipe.plot_kind.value),
        ("x_column", recipe.x_column),
        ("y_columns", ",".join(recipe.y_columns)),
        ("group_by", ",".join(recipe.group_by)),
        ("color_by", "" if recipe.color_by is None else recipe.color_by),
        ("facet_by", "" if recipe.facet_by is None else recipe.facet_by),
        ("output_path", "" if recipe.output_path is None else str(recipe.output_path)),
        ("row_count", "" if recipe.row_count is None else str(recipe.row_count)),
    )


def classify_plot_figure_status(
    source_path: str | Path | None,
    output_path: str | Path | None,
) -> PlotFigureStatus:
    """Classify a derived figure artifact using filesystem metadata only."""

    if output_path is None:
        return PlotFigureStatus.UNKNOWN
    output = Path(output_path)
    if not output.exists():
        return PlotFigureStatus.MISSING
    if source_path is None:
        return PlotFigureStatus.UNKNOWN
    source = Path(source_path)
    if not source.exists():
        return PlotFigureStatus.UNKNOWN
    if source.stat().st_mtime > output.stat().st_mtime:
        return PlotFigureStatus.STALE
    return PlotFigureStatus.CURRENT


def _preflight_table_artifact(path: Path) -> PlotRenderResult | None:
    if not path.exists():
        diagnostic = _diagnostic(
            f"Stored result artifact does not exist: {path}.",
            source_name=str(path),
            code="plot.missing_source",
        )
        return PlotRenderResult(
            status=PlotRenderStatus.FAILED,
            failure_kind=PlotRenderFailureKind.MISSING_SOURCE,
            diagnostics=(diagnostic,),
            message=diagnostic.message,
        )
    if path.suffix.lower() not in SUPPORTED_TABLE_SUFFIXES:
        diagnostic = _diagnostic(
            f"Unsupported plot artifact suffix {path.suffix!r}; expected .csv or .tsv.",
            source_name=str(path),
            code="plot.unsupported_source",
        )
        return PlotRenderResult(
            status=PlotRenderStatus.FAILED,
            failure_kind=PlotRenderFailureKind.UNSUPPORTED_SOURCE,
            diagnostics=(diagnostic,),
            message=diagnostic.message,
        )
    return None


def _recipe_from_table_summary(
    table: ResultTableSummary,
    *,
    source_path: Path | None,
    table_key: str,
    output_path: Path | None,
    title: str,
    provenance: tuple[tuple[str, str], ...],
    plot_kind: PlotKind | str | None = None,
    x_column: str | None = None,
    y_columns: Sequence[str] | None = None,
) -> PlotRecipe | None:
    column_names = tuple(table.column_names)
    numeric_names = set(table.numeric_column_names)
    if not column_names:
        return None
    columns = tuple(
        PlotColumnSummary(
            name=name,
            numeric=name in numeric_names,
            role=_column_role(name, numeric=name in numeric_names),
        )
        for name in column_names
    )
    x_name = x_column or _first_present(column_names, ("TIME", "time", "T", "t"))
    if x_name is None:
        x_name = _first_numeric(column_names, numeric_names)
    if x_name is None:
        return None

    y_names = tuple(y_columns or ())
    if not y_names:
        value_name = _first_present(column_names, ("VALUE", "value", "CONC", "DV", "mean"))
        if value_name is not None and (value_name in numeric_names or not numeric_names):
            y_names = (value_name,)
    if not y_names:
        y_names = tuple(name for name in column_names if name in numeric_names and name != x_name)
    if not y_names:
        return None

    group_by = _group_columns(column_names, x_name=x_name, y_names=y_names)
    inferred_kind = PlotKind(str(plot_kind)) if plot_kind is not None else _infer_plot_kind(column_names, x_name)
    color_by = group_by[0] if group_by else None
    facet_by = "ID" if "ID" in group_by and color_by != "ID" else None
    return PlotRecipe(
        source_path=source_path,
        table_key=table_key,
        plot_kind=inferred_kind,
        x_column=x_name,
        y_columns=y_names,
        group_by=group_by,
        color_by=color_by,
        facet_by=facet_by,
        title=title,
        output_path=output_path,
        columns=columns,
        row_count=table.row_count,
        provenance=provenance,
    )


def _read_delimited_table_preview(path: Path, *, max_rows: int = DEFAULT_SAMPLE_ROWS) -> ResultTableSummary:
    rows = _read_delimited_rows(path, max_rows=max_rows)
    columns = tuple(rows[0].keys()) if rows else _read_delimited_header(path)
    numeric = _numeric_columns(columns, rows)
    total_rows = _count_delimited_rows(path)
    return ResultTableSummary(
        key="data",
        row_count=total_rows,
        column_names=columns,
        shape=(total_rows, len(columns)),
        numeric_column_names=numeric,
    )


def _read_delimited_header(path: Path) -> tuple[str, ...]:
    delimiter = SUPPORTED_TABLE_SUFFIXES[path.suffix.lower()]
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        try:
            return tuple(str(item) for item in next(reader))
        except StopIteration:
            return ()


def _read_delimited_rows(path: Path, *, max_rows: int | None = None) -> list[dict[str, str]]:
    delimiter = SUPPORTED_TABLE_SUFFIXES[path.suffix.lower()]
    rows: list[dict[str, str]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        for idx, row in enumerate(reader):
            if max_rows is not None and idx >= max_rows:
                break
            rows.append({str(key): "" if value is None else str(value) for key, value in row.items()})
    return rows


def _count_delimited_rows(path: Path) -> int:
    delimiter = SUPPORTED_TABLE_SUFFIXES[path.suffix.lower()]
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        try:
            next(reader)
        except StopIteration:
            return 0
        return sum(1 for _row in reader)


def _numeric_columns(columns: Iterable[str], rows: Sequence[dict[str, str]]) -> tuple[str, ...]:
    numeric: list[str] = []
    for column in columns:
        values = [row.get(column, "") for row in rows if row.get(column, "") != ""]
        if values and all(_as_float(value) is not None for value in values):
            numeric.append(column)
    return tuple(numeric)


def _render_rows(rows: Sequence[dict[str, str]], recipe: PlotRecipe, *, plt: Any) -> bool:
    fig, ax = plt.subplots(figsize=(6.0, 4.0))
    del fig
    valid_points = 0
    grouped = _group_rows(rows, recipe.group_by)
    for y_column in recipe.y_columns:
        for group_key, group_rows in grouped.items():
            points = [
                (_as_float(row.get(recipe.x_column)), _as_float(row.get(y_column)))
                for row in group_rows
            ]
            clean = [(x, y) for x, y in points if x is not None and y is not None]
            if not clean:
                continue
            clean.sort(key=lambda pair: pair[0])
            x_values = [pair[0] for pair in clean]
            y_values = [pair[1] for pair in clean]
            label = _series_label(y_column, group_key)
            if recipe.plot_kind is PlotKind.SCATTER:
                ax.scatter(x_values, y_values, label=label)
            else:
                ax.plot(x_values, y_values, marker="o", label=label)
            valid_points += len(clean)
    if valid_points == 0:
        plt.close()
        return False
    ax.set_xlabel(recipe.x_column)
    ax.set_ylabel(", ".join(recipe.y_columns))
    if recipe.title:
        ax.set_title(recipe.title)
    if len(grouped) > 1 or len(recipe.y_columns) > 1:
        ax.legend(loc="best")
    ax.grid(True, alpha=0.25)
    return True


def _group_rows(
    rows: Sequence[dict[str, str]],
    group_by: tuple[str, ...],
) -> dict[tuple[str, ...], list[dict[str, str]]]:
    grouped: dict[tuple[str, ...], list[dict[str, str]]] = defaultdict(list)
    if not group_by:
        grouped[("",)] = list(rows)
        return dict(grouped)
    for row in rows:
        key = tuple(row.get(column, "") for column in group_by)
        grouped[key].append(row)
    return dict(grouped)


def _series_label(y_column: str, group_key: tuple[str, ...]) -> str:
    group_text = " / ".join(item for item in group_key if item)
    if not group_text:
        return y_column
    return f"{y_column} [{group_text}]"


def _column_role(name: str, *, numeric: bool) -> str:
    upper = name.upper()
    if upper in {"TIME", "T"}:
        return "x"
    if upper in {"VALUE", "CONC", "DV", "MEAN", "MEDIAN"}:
        return "y"
    if upper in {"VAR", "ID", "CASE_IDX", "ARM", "COHORT", "REGIMEN", "GROUP"}:
        return "group"
    return "y" if numeric else "metadata"


def _infer_plot_kind(column_names: tuple[str, ...], x_column: str) -> PlotKind:
    if {"TIME", "VAR", "VALUE"} <= set(column_names):
        return PlotKind.PROFILE
    return PlotKind.LINE if x_column.upper() in {"TIME", "T"} else PlotKind.SCATTER


def _group_columns(
    column_names: tuple[str, ...],
    *,
    x_name: str,
    y_names: tuple[str, ...],
) -> tuple[str, ...]:
    candidates = ("VAR", "ID", "arm", "cohort", "regimen", "GROUP", "CASE_IDX")
    excluded = {x_name, *y_names}
    return tuple(name for name in candidates if name in column_names and name not in excluded)


def _first_present(column_names: tuple[str, ...], candidates: tuple[str, ...]) -> str | None:
    for candidate in candidates:
        if candidate in column_names:
            return candidate
    return None


def _first_numeric(column_names: tuple[str, ...], numeric_names: set[str]) -> str | None:
    for name in column_names:
        if name in numeric_names:
            return name
    return None


def _as_float(value: object) -> float | None:
    if value is None:
        return None
    try:
        return float(str(value).strip())
    except ValueError:
        return None


def _default_output_path(source_path: Path, *, output_path: str | Path | None) -> Path:
    if output_path is not None:
        return Path(output_path)
    return source_path.with_suffix(".png")


def _diagnostic(
    message: str,
    *,
    source_name: str | None,
    code: str,
    stage: DiagnosticStage = DiagnosticStage.VALIDATION,
    severity: str = "error",
) -> WorkbenchDiagnostic:
    return WorkbenchDiagnostic(
        severity=severity,
        message=message,
        stage=stage,
        code=code,
        source_name=source_name,
        raw_type="PlotService",
    )

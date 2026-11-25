"""Project explicitly selected result tables into the ordinary Assistant context."""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass, replace
from io import StringIO
from itertools import islice
from pathlib import Path
from typing import TYPE_CHECKING, Any

from core.llm.profiles import digest, reject_secrets
from core.llm.prompts import ContextBudget, SuppliedContext

if TYPE_CHECKING:
    from core.scenarios.experiment_specs.execution import ExperimentRunResult

    from .result_artifact_service import ResultArtifactTableData


_METHODS = {
    "trapezoid_observed_values": "Trapezoidal integration of sampled values",
    "trapezoid_observed_time_weighted_values": "Trapezoidal integration of time-weighted sampled values",
    "maximum_sampled_value": "Maximum sampled value",
    "earliest_time_of_maximum_sampled_value": "Earliest time at the maximum sampled value",
    "last_finite_value_in_time_order": "Last finite value in time order",
}
_CATEGORY = {"dataset": "Dataset", "metric": "Metric", "summary": "Summary"}
DEFAULT_RESULT_CHARS = ContextBudget().max_item_chars
_MAX_INSPECTED_ROWS = 500
_MAX_DECLARED_UNIT_CHARS = 100
_UNIT_CONFLICT = "Unit conflict: the user-supplied and producer labels differ. Unit equivalence has not been checked."
_USER_UNIT_LABEL = "User-supplied value unit (unverified): "
_TABLE_UNIT_LABEL = "Value units recorded in included rows: "
_UNAVAILABLE = "not available"


@dataclass(frozen=True)
class ScientificResult:
    """A bounded snapshot identity, scoped to the selected content and producer record."""

    name: str
    recorded_unit: str | None
    can_declare_unit: bool
    _facts: tuple[str, ...]
    _table_text: str
    _rows_included: int
    _rows_total: int
    _source_identity: str
    _max_chars: int
    declared_unit: str | None = None

    @property
    def summary(self) -> str:
        lines = [*self._facts]
        if self.declared_unit is not None:
            lines.append(_USER_UNIT_LABEL + self.declared_unit)
            if self.recorded_unit is not None and self.declared_unit != self.recorded_unit:
                lines.append(_UNIT_CONFLICT)
        lines.append(f"Rows included: {self._rows_included} of {self._rows_total}.")
        if self._rows_included < self._rows_total:
            lines.append("Remaining rows were omitted by the capture limits.")
        return "\n".join(lines)

    @property
    def text(self) -> str:
        return f"{self.summary}\n\nTable (CSV)\n{self._table_text}"

    @property
    def key(self) -> str:
        return "result:" + digest((self._source_identity, self.text))

    def with_declared_unit(self, unit: str) -> ScientificResult:
        unit = unit.strip()
        if not unit:
            return replace(self, declared_unit=None)
        if not self.can_declare_unit:
            raise ValueError("Choose a result with one variable before declaring its value unit.")
        if len(unit) > _MAX_DECLARED_UNIT_CHARS or not unit.isprintable():
            raise ValueError(f"Enter a single unit label of at most {_MAX_DECLARED_UNIT_CHARS} characters.")
        result = replace(self, declared_unit=unit)
        result.as_supplied_context()
        return result

    def as_supplied_context(self) -> SuppliedContext:
        text = self.text
        if len(text) > self._max_chars:
            raise ValueError("The selected result exceeds the context limit.")
        try:
            reject_secrets(text)
        except ValueError:
            raise ValueError("The selected result contains potentially sensitive content.") from None
        return SuppliedContext(
            self.key, text, f"{self.name}\nContent snapshot of the selected scientific result",
            "scientific_result",
            self._rows_included < self._rows_total,
        )


def capture_experiment_result(
    result: ExperimentRunResult,
    table: ResultArtifactTableData,
    *,
    source_path: str | Path | None = None,
    max_chars: int = DEFAULT_RESULT_CHARS,
) -> ScientificResult:
    """Read the chosen table and available producer facts without rerunning the experiment."""
    spec = result.spec
    path = spec.source_path or source_path
    name = table.artifact_name
    model = result.lowered.model_contract.model_name
    category = _CATEGORY[table.category]
    if table.category == "dataset":
        artifact = result.dataset_artifacts[name]
        frame = artifact.tables[table.table_key]
    elif table.category == "metric":
        artifact = result.metric_artifacts[name]
        frame = artifact.data
    else:
        artifact = result.summary_artifacts[name]
        frame = artifact.data
    columns, rows, total = _inspect_table(frame, table)
    facts = [
        f"{category}: {name}",
        f"Recorded experiment: {spec.name}",
        f"Recorded model name: {model or _UNAVAILABLE}",
    ]
    if path:
        facts.append(f"Experiment source file: {Path(path).name}")
    time = spec.time
    if time is not None:
        label = "Declared experiment time interval"
        bounds = (time.values[0], time.values[-1]) if time.values else (time.start, time.end)
        if time.values:
            label = "First and last declared time values"
        if bounds[0] is not None and bounds[1] is not None:
            interval = f"{bounds[0]} to {bounds[1]}"
            if time.unit or spec.units:
                interval += f" (default time unit: {time.unit or spec.units.time})"
            facts.append(f"{label}: {interval}")
    backend = result.provenance.get("execution_backend")
    if backend:
        facts.append(f"Recorded execution backend: {backend.replace('_', ' ')}")
    facts.append("Source revision and solver details: not available in this snapshot.")
    unit = None
    single_variable = False
    long_dataset = table.category == "dataset" and artifact.kind == "long" and table.table_key == "data"
    if long_dataset:
        dataset = next((item for item in result.lowered.dataset_specs if item.name == name), None)
        if dataset is not None:
            variables = tuple(
                f"{variable.name} ({variable.target_unit})" if variable.target_unit else variable.name
                for variable in dataset.variables
            )
            facts.append(f"Declared variables: {_short_list(variables)}")
            facts.append(f"Producer sample time unit metadata: {dataset.sample_time_unit}")
            single_variable = len(variables) == 1
    elif table.category == "metric":
        metadata = artifact.metadata
        options = metadata.get("effective_options", {})
        variable = options.get("variable")
        method = _METHODS.get(metadata.get("calculation_method"))
        unit = metadata.get("unit") if metadata.get("unit_status") == "declared" else None
        if variable:
            facts.append(f"Recorded input variable: {variable}")
            single_variable = True
        if method:
            facts.append(f"Recorded calculation: {method}")
            group_by = metadata.get("group_by", ())
            grouping = _short_list(group_by) if group_by else "one group for the input variable"
            facts.append(f"Recorded grouping: {grouping}")
            if "time_col" in options and "value_col" in options:
                facts.append(
                    f"Recorded input columns: time {options['time_col']}, value {options['value_col']}"
                )
        if unit:
            facts.append(f"Declared result unit: {unit}")
        elif variable:
            facts.append("Declared result unit: not available.")
        if source := metadata.get("source_reference"):
            facts.append(f"Input dataset: {source['dataset_name']} (named in this result).")
    identity = digest(("native", str(path or ""), spec.name, table.category, name, table.table_key))
    return _snapshot(
        name, facts, columns, rows, total, unit, single_variable, identity, max_chars,
        include_table_units=long_dataset,
    )


def _inspect_table(frame: Any, fallback: ResultArtifactTableData | None = None):
    """Inspect only a prefix even when the producer retained many more rows."""
    if hasattr(frame, "itertuples"):
        return (
            tuple(map(str, frame.columns)),
            islice(frame.itertuples(index=False, name=None), _MAX_INSPECTED_ROWS),
            len(frame),
        )
    if fallback is not None and not fallback.truncated:
        return fallback.columns, fallback.rows, len(fallback.rows)
    raise ValueError("This result has no compatible table preview.")


def _short_list(values: Iterable[str]) -> str:
    labels = tuple(values)
    text = ", ".join(labels[:4])
    return f"{text} (+{len(labels) - 4} more)" if len(labels) > 4 else text or _UNAVAILABLE


def _snapshot(
    name, facts, columns, rows, total, unit, single_variable, identity, max_chars, *,
    include_table_units,
):
    """Admit a complete CSV prefix; never split a scientific observation."""
    output = StringIO()
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(columns)
    header = output.getvalue().removesuffix("\r\n") + "\n"
    result = ScientificResult(
        name, unit, single_variable, tuple(facts), header, 0, total, identity, max_chars,
    )
    # Reserve the count and optional declaration so changes to them keep the exact same rows.
    declaration = 2 + len(_USER_UNIT_LABEL) + _MAX_DECLARED_UNIT_CHARS + len(_UNIT_CONFLICT)
    remaining = max_chars - len(result.text) - len(str(total))
    if single_variable:
        remaining -= declaration
    table_text = [header]
    labels = ()
    unit_column = columns.index("UNIT") if include_table_units and "UNIT" in columns else None
    for row in rows:
        row_unit = row[unit_column] if unit_column is not None else None
        next_labels = labels
        if isinstance(row_unit, str) and row_unit.strip() and row_unit not in labels:
            next_labels = (*labels, row_unit)
        output.seek(0)
        output.truncate()
        writer.writerow(row)
        line = output.getvalue().removesuffix("\r\n") + "\n"
        unit_summary = 1 + len(_TABLE_UNIT_LABEL) + len(_short_list(next_labels)) if include_table_units else 0
        if len(line) + unit_summary > remaining:
            break
        table_text.append(line)
        remaining -= len(line)
        labels = next_labels
    count = len(table_text) - 1
    if total and not count:
        raise ValueError("No complete observation fits in the selected result's context limit.")
    if include_table_units:
        facts.append(_TABLE_UNIT_LABEL + _short_list(labels))
        if single_variable and len(labels) == 1:
            unit = labels[0]
    result = replace(
        result, recorded_unit=unit, _facts=tuple(facts),
        _table_text="".join(table_text), _rows_included=count,
    )
    result.as_supplied_context()
    return result

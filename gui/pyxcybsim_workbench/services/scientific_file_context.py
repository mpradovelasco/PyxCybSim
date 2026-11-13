"""Describe explicitly selected result files using their existing attachment capture."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from core.llm.prompts import SuppliedContext

ATTACHMENT_ROLES = frozenset({"explicit_attachment", "scientific_result_file", "scientific_result_record"})


def _label(value: object, limit: int = 80) -> str:
    if not isinstance(value, str):
        return ""
    value = " ".join(value.split())
    return value if len(value) <= limit else value[:limit] + "…"


def _table_summary(item, suffix: str) -> str:
    fields = ""
    if item.start == 0 and (item.whole_file or "\n" in item.text):
        try:
            rows = csv.reader(io.StringIO(item.text, newline=""),
                              delimiter="\t" if suffix == ".tsv" else ",", strict=True)
            header = next(rows, [])
        except csv.Error:
            header = []
        if header and all(header):
            fields = ", ".join(_label(field, 36) for field in header[:6])
            if len(header) > 6:
                fields += f" (+{len(header) - 6} more)"
    recorded = f"Possible column headings (first record): {fields}. " if fields else ""
    scope = "Whole table file" if item.whole_file else "Selected text excerpt"
    return f"{scope}. {recorded}Model and solver origin unavailable from this file selection."


def _external_summary(item) -> str | None:
    # Never open paths mentioned by the metadata or infer which file it describes.
    if not item.whole_file:
        return None
    try:
        record = json.loads(item.text)
    except (ValueError, RecursionError):
        return None
    cases = record.get("outcomes") if isinstance(record, dict) else None
    if not isinstance(cases, list) or not cases or not all(
        isinstance(case, dict) and isinstance(case.get("model"), dict)
        and isinstance(case.get("variables"), list) and isinstance(case.get("backend"), str)
        for case in cases
    ):
        return None

    lines = []
    for index, case in enumerate(cases[:2], 1):
        backend = _label(case["backend"])
        model = _label(case["model"].get("name"))
        provenance = case.get("provenance")
        fake = isinstance(provenance, dict) and (
            provenance.get("fake_first") is True or provenance.get("fake_runner_injected") is True
        )
        runtime = "fake-first (recorded)" if fake else "real-runtime verification unavailable"
        variables = []
        for variable in case["variables"][:3]:
            if not isinstance(variable, dict):
                continue
            name = _label(variable.get("name"), 34)
            external = _label(variable.get("external_name"), 34)
            unit = _label(variable.get("unit"), 24)
            if name and external:
                variables.append(f"{name} → {external}" + (f" ({unit})" if unit else ""))
        mapping = ". Variables: " + ", ".join(variables) if variables else ""
        lines.append(f"Case {index}: {model or 'unknown model'} · {backend or 'unknown backend'} · {runtime}{mapping}.")
    if len(cases) > 2:
        lines.append(f"{len(cases) - 2} more cases in the selected record.")
    return "External result record. " + " ".join(lines) + " Association with a separate table is unverified."


def scientific_file_summary(item) -> str | None:
    """Human-readable facts and limits for a captured attachment, with no I/O."""
    suffix = Path(item.resolved_path).suffix.lower()
    if suffix in {".csv", ".tsv"}:
        return _table_summary(item, suffix)
    if suffix == ".json":
        return _external_summary(item)
    return None


def scientific_file_label(item) -> str:
    """Show the selected file's folder and range alongside its name."""
    path = Path(item.resolved_path)
    name = _label(path.name, 160)
    folder = " ".join(str(path.parent).split())
    if len(folder) > 160:
        folder = "…" + folder[-160:]
    extent = "" if item.whole_file else f" · characters {item.start}–{item.end}"
    return f"{name} · {folder}{extent}"


def scientific_file_context(item, *, key: str, locator: str) -> SuppliedContext | None:
    """Use the existing file identity and exact selected bytes as decoded text."""
    summary = scientific_file_summary(item)
    if summary is None:
        return None
    path = Path(item.resolved_path)
    role = "scientific_result_record" if path.suffix.lower() == ".json" else "scientific_result_file"
    return SuppliedContext(key, item.text, f"{scientific_file_label(item)} · {summary}\n{locator}",
                           role, item.start != 0 or item.end != item.total_chars)

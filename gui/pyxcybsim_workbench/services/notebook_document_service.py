"""Notebook document editing helpers for the Workbench.

These helpers only read and write notebook JSON. They never execute cells or
invoke a Jupyter kernel.
"""

from __future__ import annotations

import copy
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class NotebookCell:
    """Editable notebook cell source summary."""

    index: int
    cell_type: str
    source: str
    execution_count: int | None = None
    outputs: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class NotebookDocument:
    """Notebook JSON plus a normalized editable cell list."""

    path: Path
    raw: dict
    cells: tuple[NotebookCell, ...]


@dataclass(frozen=True)
class NotebookDetachResult:
    """Result of creating a detached user-owned notebook copy."""

    ok: bool
    source_path: Path
    detached_path: Path | None
    message: str
    error: str = ""


def load_notebook_document(path: str | Path) -> NotebookDocument:
    """Load notebook JSON and normalize cell source for editing."""

    notebook_path = Path(path)
    data = json.loads(notebook_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Notebook root must be a JSON object: {notebook_path}")
    cells = data.get("cells")
    if not isinstance(cells, list):
        cells = []
    normalized = []
    for index, cell in enumerate(cells):
        if not isinstance(cell, dict):
            normalized.append(NotebookCell(index=index, cell_type="unknown", source=""))
            continue
        normalized.append(
            NotebookCell(
                index=index,
                cell_type=str(cell.get("cell_type") or "unknown"),
                source=_source_to_text(cell.get("source")),
                execution_count=_execution_count(cell.get("execution_count")),
                outputs=_outputs_tuple(cell.get("outputs")),
            )
        )
    return NotebookDocument(path=notebook_path, raw=data, cells=tuple(normalized))


def save_notebook_document(document: NotebookDocument, *, path: str | Path | None = None) -> Path:
    """Save a notebook document after updating edited cell sources."""

    output_path = document.path if path is None else Path(path)
    output_path.write_text(
        json.dumps(document.raw, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return output_path


def update_notebook_cell_source(
    document: NotebookDocument,
    *,
    index: int,
    source: str,
) -> NotebookDocument:
    """Return a notebook document with one cell source updated."""

    data = copy.deepcopy(document.raw)
    cells = data.setdefault("cells", [])
    if not isinstance(cells, list):
        raise ValueError("Notebook cells must be a list.")
    if index < 0 or index >= len(cells):
        raise IndexError(index)
    cell = cells[index]
    if not isinstance(cell, dict):
        cell = {"cell_type": "code", "metadata": {}, "outputs": [], "source": []}
        cells[index] = cell
    cell["source"] = _text_to_source(source)
    return load_notebook_document_from_data(document.path, data)


def load_notebook_document_from_data(path: str | Path, data: dict) -> NotebookDocument:
    """Build a document from already loaded notebook JSON."""

    notebook_path = Path(path)
    cells = data.get("cells")
    cells = cells if isinstance(cells, list) else []
    normalized = []
    for index, cell in enumerate(cells):
        if not isinstance(cell, dict):
            normalized.append(NotebookCell(index=index, cell_type="unknown", source=""))
            continue
        normalized.append(
            NotebookCell(
                index=index,
                cell_type=str(cell.get("cell_type") or "unknown"),
                source=_source_to_text(cell.get("source")),
                execution_count=_execution_count(cell.get("execution_count")),
                outputs=_outputs_tuple(cell.get("outputs")),
            )
        )
    return NotebookDocument(path=notebook_path, raw=data, cells=tuple(normalized))


def update_notebook_cell_execution(
    document: NotebookDocument,
    *,
    index: int,
    outputs: tuple[dict[str, Any], ...] | list[dict[str, Any]],
    execution_count: int | None,
) -> NotebookDocument:
    """Return a notebook document with one code cell's execution metadata updated."""

    data = copy.deepcopy(document.raw)
    cell = _mutable_cell_at(data, index)
    if str(cell.get("cell_type") or "unknown") != "code":
        raise ValueError("Only code cells can store execution outputs.")
    cell["outputs"] = copy.deepcopy(list(outputs))
    cell["execution_count"] = execution_count
    return load_notebook_document_from_data(document.path, data)


def clear_notebook_outputs(
    document: NotebookDocument,
    *,
    indexes: tuple[int, ...] | list[int] | None = None,
) -> NotebookDocument:
    """Return a notebook document with code-cell outputs cleared."""

    data = copy.deepcopy(document.raw)
    cells = data.setdefault("cells", [])
    if not isinstance(cells, list):
        raise ValueError("Notebook cells must be a list.")
    target_indexes = range(len(cells)) if indexes is None else indexes
    for index in target_indexes:
        if index < 0 or index >= len(cells):
            raise IndexError(index)
        cell = cells[index]
        if not isinstance(cell, dict):
            continue
        if str(cell.get("cell_type") or "unknown") != "code":
            continue
        cell["outputs"] = []
        cell["execution_count"] = None
    return load_notebook_document_from_data(document.path, data)


def split_notebook_cell(
    document: NotebookDocument,
    *,
    index: int,
    offset: int,
) -> NotebookDocument:
    """Return a notebook document with one cell split at a source-text offset."""

    data = copy.deepcopy(document.raw)
    cells = data.setdefault("cells", [])
    if not isinstance(cells, list):
        raise ValueError("Notebook cells must be a list.")
    if index < 0 or index >= len(cells):
        raise IndexError(index)
    cell = _mutable_cell_at(data, index)
    source = _source_to_text(cell.get("source"))
    split_at = max(0, min(int(offset), len(source)))
    first_source = source[:split_at]
    second_source = source[split_at:]
    first = copy.deepcopy(cell)
    second = copy.deepcopy(cell)
    first["source"] = _text_to_source(first_source)
    second["source"] = _text_to_source(second_source)
    if str(cell.get("cell_type") or "unknown") == "code":
        for target in (first, second):
            target["outputs"] = []
            target["execution_count"] = None
    cells[index : index + 1] = [first, second]
    return load_notebook_document_from_data(document.path, data)


def detached_notebook_path(path: str | Path) -> Path:
    """Return the first available detached notebook copy path."""

    source = Path(path)
    base = source.with_name(f"{source.stem}__detached{source.suffix}")
    if not base.exists():
        return base
    counter = 2
    while True:
        candidate = source.with_name(f"{source.stem}__detached_{counter}{source.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def detach_notebook_copy(
    path: str | Path,
    *,
    authoritative_source: str | Path | None = None,
) -> NotebookDetachResult:
    """Create a detached notebook copy and mark its Workbench metadata."""

    source = Path(path)
    target = detached_notebook_path(source)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("notebook root must be a JSON object")
        metadata = data.setdefault("metadata", {})
        if not isinstance(metadata, dict):
            metadata = {}
            data["metadata"] = metadata
        metadata["pyxcybsim_workbench"] = {
            "detached": True,
            "detached_from": str(source),
            "authoritative_source": (
                "" if authoritative_source is None else str(authoritative_source)
            ),
            "policy": "user_owned_detached_copy",
        }
        target.write_text(
            json.dumps(data, indent=1, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except Exception as exc:
        return NotebookDetachResult(
            ok=False,
            source_path=source,
            detached_path=None,
            message=f"Detached notebook copy could not be created: {exc}",
            error=str(exc),
        )
    try:
        shutil.copystat(source, target)
    except OSError:
        pass
    return NotebookDetachResult(
        ok=True,
        source_path=source,
        detached_path=target,
        message=f"Detached notebook copy created: {target}",
    )


def _source_to_text(source: object) -> str:
    if isinstance(source, list):
        return "".join(str(part) for part in source)
    if isinstance(source, str):
        return source
    return ""


def _text_to_source(source: str) -> list[str]:
    return source.splitlines(keepends=True)


def _mutable_cell_at(data: dict, index: int) -> dict:
    cells = data.setdefault("cells", [])
    if not isinstance(cells, list):
        raise ValueError("Notebook cells must be a list.")
    if index < 0 or index >= len(cells):
        raise IndexError(index)
    cell = cells[index]
    if not isinstance(cell, dict):
        cell = {"cell_type": "code", "metadata": {}, "outputs": [], "source": []}
        cells[index] = cell
    return cell


def _execution_count(value: object) -> int | None:
    if isinstance(value, int):
        return value
    return None


def _outputs_tuple(value: object) -> tuple[dict[str, Any], ...]:
    if not isinstance(value, list):
        return ()
    return tuple(copy.deepcopy(item) for item in value if isinstance(item, dict))

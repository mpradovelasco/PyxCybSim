"""Capture and export notebook outputs for Workbench Monitor inspection."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .notebook_document_service import NotebookDocument


@dataclass(frozen=True)
class NotebookOutputCapture:
    """One notebook output captured for Monitor inspection/export."""

    notebook_path: Path
    cell_index: int
    output_index: int
    output_type: str
    label: str
    timestamp: str
    execution_count: int | None = None
    cell_type: str = "code"
    mime_type: str = ""
    text: str = ""
    data: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class NotebookOutputCaptureExport:
    """Result of exporting captured notebook outputs."""

    ok: bool
    output_dir: Path
    written_paths: tuple[Path, ...] = ()
    message: str = ""
    warnings: tuple[str, ...] = ()


def capture_notebook_outputs(
    document: NotebookDocument,
    *,
    indexes: tuple[int, ...] | list[int] | None = None,
    timestamp: str | None = None,
) -> tuple[NotebookOutputCapture, ...]:
    """Capture outputs from selected notebook code cells without executing anything."""

    selected = set(range(len(document.cells))) if indexes is None else {int(index) for index in indexes}
    stamp = timestamp or datetime.now(timezone.utc).isoformat()
    captures: list[NotebookOutputCapture] = []
    for cell in document.cells:
        if cell.index not in selected or cell.cell_type != "code":
            continue
        for output_index, output in enumerate(cell.outputs):
            captures.append(
                _capture_from_output(
                    document.path,
                    cell_index=cell.index,
                    output_index=output_index,
                    execution_count=cell.execution_count,
                    output=output,
                    timestamp=stamp,
                )
            )
    return tuple(captures)


def write_notebook_output_captures(
    captures: tuple[NotebookOutputCapture, ...] | list[NotebookOutputCapture],
    *,
    output_dir: str | Path,
) -> NotebookOutputCaptureExport:
    """Export captured notebook outputs as inspection copies plus a manifest."""

    target_dir = Path(output_dir)
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return NotebookOutputCaptureExport(False, target_dir, message=f"Could not create export folder: {exc}")
    written: list[Path] = []
    warnings: list[str] = []
    manifest_items: list[dict[str, Any]] = []
    for capture in captures:
        paths, capture_warnings = _write_capture_files(target_dir, capture)
        written.extend(paths)
        warnings.extend(capture_warnings)
        manifest_items.append(_manifest_item(capture, paths))
    manifest = target_dir / "notebook_outputs_manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "artifact_type": "notebook_outputs",
                "storage_policy": "exported_on_explicit_user_action",
                "capture_count": len(manifest_items),
                "captures": manifest_items,
                "warnings": warnings,
            },
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )
    written.append(manifest)
    return NotebookOutputCaptureExport(
        ok=not warnings,
        output_dir=target_dir,
        written_paths=tuple(written),
        message=(
            f"Exported {len(written)} notebook output file(s) to {target_dir}."
            if not warnings
            else f"Exported notebook outputs with {len(warnings)} warning(s) to {target_dir}."
        ),
        warnings=tuple(warnings),
    )


def capture_summary_text(captures: tuple[NotebookOutputCapture, ...]) -> str:
    """Return a compact Monitor overview for captured notebook outputs."""

    if not captures:
        return "No notebook outputs captured."
    notebooks = sorted({str(capture.notebook_path) for capture in captures})
    image_count = sum(1 for capture in captures if capture.mime_type.startswith("image/"))
    text_count = sum(1 for capture in captures if capture.text)
    return "\n".join(
        (
            "Notebook output capture",
            f"Outputs: {len(captures)}",
            f"Text outputs: {text_count}",
            f"Image outputs: {image_count}",
            "Notebooks:",
            *(f"- {path}" for path in notebooks),
        )
    )


def _capture_from_output(
    notebook_path: Path,
    *,
    cell_index: int,
    output_index: int,
    execution_count: int | None,
    output: dict[str, Any],
    timestamp: str,
) -> NotebookOutputCapture:
    output_type = str(output.get("output_type") or "unknown")
    data = output.get("data") if isinstance(output.get("data"), dict) else {}
    metadata = output.get("metadata") if isinstance(output.get("metadata"), dict) else {}
    mime_type = _preferred_mime_type(output_type, data)
    text = _output_text(output_type, output, data)
    label = f"{notebook_path.name} cell {cell_index + 1} output {output_index + 1}"
    return NotebookOutputCapture(
        notebook_path=Path(notebook_path),
        cell_index=cell_index,
        output_index=output_index,
        output_type=output_type,
        label=label,
        timestamp=timestamp,
        execution_count=execution_count,
        mime_type=mime_type,
        text=text,
        data=dict(data),
        metadata=dict(metadata),
    )


def _preferred_mime_type(output_type: str, data: dict[str, Any]) -> str:
    if output_type == "stream":
        return "text/plain"
    if output_type == "error":
        return "text/x-traceback"
    for mime_type in ("image/png", "image/svg+xml", "text/html", "text/plain"):
        if mime_type in data:
            return mime_type
    return ""


def _output_text(output_type: str, output: dict[str, Any], data: dict[str, Any]) -> str:
    if output_type == "stream":
        return str(output.get("text") or "")
    if output_type == "error":
        traceback = output.get("traceback")
        if isinstance(traceback, list):
            return "\n".join(str(line) for line in traceback)
        return f"{output.get('ename', '')}: {output.get('evalue', '')}".strip(": ")
    for mime_type in ("text/plain", "text/html"):
        if mime_type in data:
            value = data[mime_type]
            if isinstance(value, list):
                return "".join(str(part) for part in value)
            return str(value)
    return ""


def _write_capture_files(
    output_dir: Path,
    capture: NotebookOutputCapture,
) -> tuple[list[Path], list[str]]:
    base = output_dir / (
        f"cell_{capture.cell_index + 1:03d}__output_{capture.output_index + 1:03d}"
    )
    written: list[Path] = []
    warnings: list[str] = []
    data = capture.data or {}
    if capture.text:
        suffix = ".html" if capture.mime_type == "text/html" else ".txt"
        path = base.with_suffix(suffix)
        path.write_text(capture.text, encoding="utf-8")
        written.append(path)
    if "image/png" in data:
        path = base.with_suffix(".png")
        try:
            path.write_bytes(base64.b64decode(str(data["image/png"])))
            written.append(path)
        except Exception as exc:
            warnings.append(f"{capture.label}: PNG export failed: {exc}")
    if "image/svg+xml" in data:
        path = base.with_suffix(".svg")
        svg = data["image/svg+xml"]
        if isinstance(svg, list):
            svg = "".join(str(part) for part in svg)
        path.write_text(str(svg), encoding="utf-8")
        written.append(path)
    payload = base.with_suffix(".json")
    payload.write_text(json.dumps(_capture_payload(capture), indent=2, default=str), encoding="utf-8")
    written.append(payload)
    return written, warnings


def _manifest_item(capture: NotebookOutputCapture, paths: list[Path]) -> dict[str, Any]:
    item = _capture_payload(capture)
    item["written_paths"] = [str(path) for path in paths]
    return item


def _capture_payload(capture: NotebookOutputCapture) -> dict[str, Any]:
    return {
        "notebook_path": str(capture.notebook_path),
        "cell_index": capture.cell_index,
        "output_index": capture.output_index,
        "output_type": capture.output_type,
        "mime_type": capture.mime_type,
        "label": capture.label,
        "timestamp": capture.timestamp,
        "execution_count": capture.execution_count,
        "cell_type": capture.cell_type,
        "metadata": capture.metadata or {},
        "data_keys": sorted((capture.data or {}).keys()),
    }

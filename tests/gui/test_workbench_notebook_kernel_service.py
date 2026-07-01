from __future__ import annotations

import json
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.notebook_document_service import (
    clear_notebook_outputs,
    load_notebook_document,
    save_notebook_document,
    update_notebook_cell_execution,
)
from gui.pyxcybsim_workbench.services.notebook_kernel_service import (
    NotebookCellExecutionRequest,
    NotebookKernelSession,
    NotebookKernelStatus,
    check_notebook_kernel_dependencies,
)

pytestmark = pytest.mark.sandbox


def _skip_if_kernel_unavailable() -> None:
    status = check_notebook_kernel_dependencies()
    if not status.available:
        pytest.skip(status.message)


def test_notebook_kernel_session_preserves_state_across_cells(tmp_path: Path) -> None:
    _skip_if_kernel_unavailable()
    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text('{"nbformat": 4, "metadata": {}, "cells": []}', encoding="utf-8")
    session = NotebookKernelSession(
        notebook_path=notebook,
        cwd=tmp_path,
        startup_timeout_seconds=30,
    )
    try:
        first = session.execute(NotebookCellExecutionRequest(code="x = 41", label="Cell 1"))
        second = session.execute(
            NotebookCellExecutionRequest(code="print(x + 1)", label="Cell 2")
        )
    finally:
        session.shutdown()

    assert first.ok
    assert second.ok
    assert second.stdout.strip() == "42"
    assert second.outputs[0]["output_type"] == "stream"
    assert session.status is NotebookKernelStatus.NOT_STARTED


def test_notebook_kernel_session_emits_execution_events(tmp_path: Path) -> None:
    _skip_if_kernel_unavailable()
    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text('{"nbformat": 4, "metadata": {}, "cells": []}', encoding="utf-8")
    events = []
    session = NotebookKernelSession(
        notebook_path=notebook,
        cwd=tmp_path,
        startup_timeout_seconds=30,
    )
    try:
        result = session.execute(
            NotebookCellExecutionRequest(
                code="print('hello from worker events')",
                label="Cell 1",
                event_callback=events.append,
            )
        )
    finally:
        session.shutdown()

    assert result.ok
    assert any(event.event_type == "kernel_status" for event in events)
    assert any(
        event.event_type == "stdout" and "hello from worker events" in event.text
        for event in events
    )


def test_notebook_document_service_persists_execution_outputs(tmp_path: Path) -> None:
    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(
        json.dumps(
            {
                "nbformat": 4,
                "metadata": {},
                "cells": [
                    {
                        "cell_type": "code",
                        "metadata": {},
                        "source": ["print('hello')\n"],
                        "outputs": [],
                        "execution_count": None,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    document = load_notebook_document(notebook)

    updated = update_notebook_cell_execution(
        document,
        index=0,
        outputs=(
            {
                "output_type": "stream",
                "name": "stdout",
                "text": "hello\n",
            },
        ),
        execution_count=7,
    )
    save_notebook_document(updated)
    data = json.loads(notebook.read_text(encoding="utf-8"))

    assert data["cells"][0]["execution_count"] == 7
    assert data["cells"][0]["outputs"][0]["text"] == "hello\n"

    cleared = clear_notebook_outputs(load_notebook_document(notebook))
    assert cleared.cells[0].execution_count is None
    assert cleared.cells[0].outputs == ()

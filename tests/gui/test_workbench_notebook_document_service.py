from __future__ import annotations

import json
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.monitor_capture_service import (
    capture_notebook_outputs,
    write_notebook_output_captures,
)
from gui.pyxcybsim_workbench.services.notebook_document_service import (
    load_notebook_document,
    split_notebook_cell,
)

pytestmark = pytest.mark.sandbox


def test_notebook_output_capture_exports_text_and_manifest(tmp_path: Path) -> None:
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
                        "execution_count": 4,
                        "outputs": [
                            {
                                "output_type": "stream",
                                "name": "stdout",
                                "text": "hello\n",
                            }
                        ],
                    },
                    {
                        "cell_type": "markdown",
                        "metadata": {},
                        "source": ["# Title\n"],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    document = load_notebook_document(notebook)

    captures = capture_notebook_outputs(document, indexes=[0])
    export = write_notebook_output_captures(captures, output_dir=tmp_path / "exports")

    assert len(captures) == 1
    assert captures[0].cell_index == 0
    assert captures[0].text == "hello\n"
    assert export.ok
    assert any(path.name == "notebook_outputs_manifest.json" for path in export.written_paths)
    assert any(path.suffix == ".txt" for path in export.written_paths)


def test_split_notebook_cell_updates_json_without_execution(tmp_path: Path) -> None:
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
                        "source": ["print(1)\nprint(2)\n"],
                        "execution_count": 9,
                        "outputs": [{"output_type": "stream", "name": "stdout", "text": "old\n"}],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    document = load_notebook_document(notebook)

    updated = split_notebook_cell(document, index=0, offset=len("print(1)\n"))

    assert len(updated.cells) == 2
    assert updated.cells[0].source == "print(1)\n"
    assert updated.cells[1].source == "print(2)\n"
    assert updated.cells[0].execution_count is None
    assert updated.cells[1].outputs == ()

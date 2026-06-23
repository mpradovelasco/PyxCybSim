from __future__ import annotations

import json

import pytest

from tools.agent.check_notebook_portability import scan_notebook


def _write_notebook(path, source: str) -> None:
    path.write_text(
        json.dumps(
            {
                "cells": [
                    {
                        "cell_type": "code",
                        "execution_count": None,
                        "metadata": {},
                        "outputs": [],
                        "source": source,
                    }
                ],
                "metadata": {},
                "nbformat": 4,
                "nbformat_minor": 5,
            }
        ),
        encoding="utf-8",
    )


@pytest.mark.sandbox
def test_detects_path_cwd_as_repo_root_assignment(tmp_path):
    notebook = tmp_path / "cwd_root.ipynb"
    _write_notebook(
        notebook,
        "\n".join(
            [
                "from pathlib import Path",
                "root = Path.cwd()",
                'script_path = root / "experiments" / "tutorial" / "demo.py"',
            ]
        ),
    )

    findings = scan_notebook(notebook)

    assert [finding.code for finding in findings] == ["NBP010"]


@pytest.mark.sandbox
def test_detects_direct_path_cwd_repo_relative_path(tmp_path):
    notebook = tmp_path / "direct_cwd_path.ipynb"
    _write_notebook(
        notebook,
        "\n".join(
            [
                "from pathlib import Path",
                'script_path = Path.cwd() / "experiments" / "tutorial" / "demo.py"',
            ]
        ),
    )

    findings = scan_notebook(notebook)

    assert [finding.code for finding in findings] == ["NBP009"]


@pytest.mark.sandbox
def test_allows_pyproject_repo_root_helper(tmp_path):
    notebook = tmp_path / "repo_root_helper.ipynb"
    _write_notebook(
        notebook,
        "\n".join(
            [
                "from pathlib import Path",
                "def find_repo_root(start: Path | None = None) -> Path:",
                "    current = Path.cwd() if start is None else Path(start)",
                "    for candidate in (current.resolve(), *current.resolve().parents):",
                '        if (candidate / "pyproject.toml").is_file():',
                "            return candidate",
                '    raise FileNotFoundError("repo root not found")',
                "repo_root = find_repo_root()",
                'script_path = repo_root / "experiments" / "tutorial" / "demo.py"',
            ]
        ),
    )

    findings = scan_notebook(notebook)

    assert findings == []

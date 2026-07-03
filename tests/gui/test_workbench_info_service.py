from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services.workbench_info_service import (
    build_about_info,
    build_environment_info,
    build_help_sections,
    format_help_skeleton,
)

pytestmark = pytest.mark.sandbox


def test_about_info_uses_pyproject_metadata(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        """
[project]
name = "PyxCybSim"
version = "1.2.0 (2026-07-03)"
description = "PyxCybSim: Python eXperiments for CybSim"

[tool.my-project]
release-date = "2026-07-03"
""",
        encoding="utf-8",
    )

    info = build_about_info(tmp_path)

    assert info.software_name == "PyxCybSim"
    assert info.version == "1.2.0 (2026-07-03)"
    assert info.description == "PyxCybSim: Python eXperiments for CybSim"
    assert info.author == "Manuel Prado-Velasco"
    assert info.email == "mpradov@us.es"
    assert "Free software" in info.license_status


def test_environment_info_reports_project_and_python(tmp_path: Path) -> None:
    lines = build_environment_info(tmp_path)

    assert any(str(tmp_path.resolve()) in line for line in lines)
    assert any(line.startswith("Python executable:") for line in lines)
    assert any(line.startswith("PySide6 version:") for line in lines)


def test_help_skeleton_is_derived_from_docsources(tmp_path: Path) -> None:
    chapters = tmp_path / "DocSources" / "chapters"
    chapters.mkdir(parents=True)
    (tmp_path / "DocSources" / "main.tex").write_text(
        "\\input{chapters/00_intro}\n\\input{chapters/01_workbench}\n",
        encoding="utf-8",
    )
    (chapters / "00_intro.tex").write_text(
        "\\chapter{Introduction}\n\\section{Purpose}\n",
        encoding="utf-8",
    )
    (chapters / "01_workbench.tex").write_text(
        "\\chapter{PyxCybSim Workbench}\n\\section{Project Tree}\n",
        encoding="utf-8",
    )

    sections = build_help_sections(tmp_path)
    text = format_help_skeleton(sections)

    assert [section.title for section in sections] == [
        "Introduction",
        "PyxCybSim Workbench",
    ]
    assert "Project Tree" in text
    assert "initial help skeleton" in text

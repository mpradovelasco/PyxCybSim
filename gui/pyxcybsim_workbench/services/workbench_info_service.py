"""Non-Qt Workbench informational content for dialogs."""

from __future__ import annotations

import os
import platform
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class WorkbenchAboutInfo:
    """Metadata shown by the Workbench About dialog."""

    software_name: str
    version: str
    description: str
    author: str
    release_date: str
    email: str
    license_status: str


@dataclass(frozen=True)
class HelpSection:
    """One chapter-level help skeleton entry."""

    title: str
    source_path: Path
    sections: tuple[str, ...]


def build_about_info(project_root: str | Path | None = None) -> WorkbenchAboutInfo:
    """Build About dialog metadata from `pyproject.toml` when available."""

    root = Path(project_root or Path.cwd())
    data = _read_pyproject(root / "pyproject.toml")
    project = data.get("project", {}) if isinstance(data.get("project"), dict) else {}
    tool_project = (
        data.get("tool", {}).get("my-project", {})
        if isinstance(data.get("tool"), dict)
        and isinstance(data.get("tool", {}).get("my-project"), dict)
        else {}
    )
    return WorkbenchAboutInfo(
        software_name=str(project.get("name") or "PyxCybSim"),
        version=str(project.get("version") or "unknown"),
        description=str(
            project.get("description") or "Python eXperiments for CybSim"
        ),
        author="Manuel Prado-Velasco",
        release_date=str(
            tool_project.get("release-date")
            or tool_project.get("version-date")
            or "2026-07-03"
        ),
        email="mpradov@us.es",
        license_status="Free software; release preparation in progress.",
    )


def build_environment_info(project_root: str | Path | None = None) -> tuple[str, ...]:
    """Return concise runtime/environment lines for the GUI Environment dialog."""

    root = Path(project_root or Path.cwd()).resolve()
    lines = [
        f"Project root: {root}",
        f"Python executable: {sys.executable}",
        f"Python version: {sys.version.split()[0]}",
        f"Platform: {platform.platform()}",
        f"Machine: {platform.machine()}",
        f"Process cwd: {Path.cwd()}",
        f"Conda environment: {os.environ.get('CONDA_DEFAULT_ENV', '(not set)')}",
        f"Virtual env: {os.environ.get('VIRTUAL_ENV', '(not set)')}",
        f"PyxCybSim version: {build_about_info(root).version}",
        f"Workbench config: {root / '.pyxcybsim' / 'config.json'}",
        f"Workbench UI config: {root / '.pyxcybsim' / 'workbench_ui.json'}",
    ]
    try:
        from PySide6 import __version__ as pyside_version
    except Exception:  # pragma: no cover - optional GUI runtime boundary
        pyside_version = "(PySide6 not importable)"
    lines.append(f"PySide6 version: {pyside_version}")
    return tuple(lines)


def build_help_sections(project_root: str | Path | None = None) -> tuple[HelpSection, ...]:
    """Build a help skeleton from the LaTeX book structure in `DocSources`."""

    root = Path(project_root or Path.cwd()).resolve()
    main_path = root / "DocSources" / "main.tex"
    try:
        main_text = main_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ()
    sections: list[HelpSection] = []
    for include in re.findall(r"\\input\{([^}]+)\}", main_text):
        if not include.startswith("chapters/"):
            continue
        chapter_path = (root / "DocSources" / f"{include}.tex").resolve()
        try:
            text = chapter_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        chapter_title = _first_latex_title(text, "chapter") or chapter_path.stem
        chapter_sections = tuple(_latex_titles(text, "section"))
        sections.append(
            HelpSection(
                title=_clean_latex_inline(chapter_title),
                source_path=chapter_path,
                sections=tuple(_clean_latex_inline(item) for item in chapter_sections),
            )
        )
    return tuple(sections)


def format_help_skeleton(sections: tuple[HelpSection, ...]) -> str:
    """Format the help skeleton as plain text for the initial dialog."""

    if not sections:
        return (
            "PyxCybSim Workbench Help\n\n"
            "The book source structure was not found under DocSources."
        )
    lines = [
        "PyxCybSim Workbench Help",
        "",
        "This is the initial help skeleton. Detailed content will be filled in later.",
        "",
        "Book-derived structure:",
    ]
    for section in sections:
        lines.append(f"- {section.title}")
        for item in section.sections:
            lines.append(f"  - {item}")
    return "\n".join(lines)


def _read_pyproject(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def _first_latex_title(text: str, command: str) -> str | None:
    titles = _latex_titles(text, command)
    return titles[0] if titles else None


def _latex_titles(text: str, command: str) -> list[str]:
    return re.findall(rf"\\{command}\{{([^}}]+)\}}", text)


def _clean_latex_inline(value: str) -> str:
    text = re.sub(r"\\texttt\{([^}]*)\}", r"\1", value)
    text = re.sub(r"\\filepath\{([^}]*)\}", r"\1", text)
    text = text.replace(r"\_", "_")
    text = re.sub(r"\\[a-zA-Z]+\*?", "", text)
    text = text.replace("{", "").replace("}", "")
    return " ".join(text.split())

"""Non-Qt Workbench informational content for dialogs.

Functional help is package data under `resources/help/`: Markdown topics plus
one ordered `index.json` manifest, read through `importlib.resources` so it
loads identically from a repository checkout, a built wheel, and the portable
and installed artifacts. Loading help reads files only; it never executes,
probes, or generates anything.
"""

from __future__ import annotations

import json
import os
import platform
import re
import sys
import tomllib
from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path

HELP_PACKAGE = "gui.pyxcybsim_workbench"
HELP_RESOURCE_PARTS = ("resources", "help")
HELP_INDEX_FILE = "index.json"
HELP_INDEX_SCHEMA = "pyxcybsim-help-index-v1"
HELP_COMMAND_TABLE = "command_table"
FURTHER_READING_HEADING = "## Further reading"
BOOK_APPENDIX_TOPIC_ID = "book-outline"
BOOK_APPENDIX_GROUP = "Appendix"

_MARKDOWN_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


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
    """One chapter-level entry of the optional book-outline appendix."""

    title: str
    source_path: Path
    sections: tuple[str, ...]


@dataclass(frozen=True)
class HelpCommand:
    """One GUI action and the reproducible command that performs the same work."""

    action: str
    label: str
    where: str
    command: str


@dataclass(frozen=True)
class HelpTopic:
    """One help page, in index order."""

    topic_id: str
    title: str
    group: str
    file_name: str
    markdown: str
    modes: tuple[str, ...] = ()
    actions: tuple[str, ...] = ()


@dataclass(frozen=True)
class HelpDocument:
    """The loaded help: ordered topics, the command map, and load diagnostics."""

    title: str
    topics: tuple[HelpTopic, ...]
    commands: tuple[HelpCommand, ...] = ()
    diagnostics: tuple[str, ...] = ()

    @property
    def groups(self) -> tuple[tuple[str, tuple[HelpTopic, ...]], ...]:
        """Topics grouped under their group title, preserving index order."""

        ordered: dict[str, list[HelpTopic]] = {}
        for topic in self.topics:
            ordered.setdefault(topic.group, []).append(topic)
        return tuple((group, tuple(items)) for group, items in ordered.items())

    def topic(self, topic_id: str) -> HelpTopic | None:
        for topic in self.topics:
            if topic.topic_id == topic_id:
                return topic
        return None

    def topic_for_link(self, href: str) -> HelpTopic | None:
        """Resolve an in-help link (a topic file name) to its topic."""

        name = href.split("#", 1)[0].strip().removeprefix("./")
        for topic in self.topics:
            if topic.file_name == name:
                return topic
        return None

    def neighbours(self, topic_id: str) -> tuple[HelpTopic | None, HelpTopic | None]:
        """Return the previous and next topics in index order."""

        ids = [topic.topic_id for topic in self.topics]
        if topic_id not in ids:
            return None, None
        index = ids.index(topic_id)
        previous = self.topics[index - 1] if index > 0 else None
        following = self.topics[index + 1] if index + 1 < len(self.topics) else None
        return previous, following


class HelpContentError(ValueError):
    """Raised when the packaged help index or a topic cannot be loaded."""


def build_about_info(project_root: str | Path | None = None) -> WorkbenchAboutInfo:
    """Read product metadata from the application, or an explicit metadata fixture."""

    from ..app import _package_version

    root = Path(project_root) if project_root is not None else Path(__file__).resolve().parents[3]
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
        version=str(project.get("version") or _package_version()),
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
        license_status=(
            "Free software; PyxCybSim: BSD-3-Clause. "
            "Third-party components are governed by their respective licenses."
        ),
    )


class NoticesContentError(ValueError):
    """The product's third-party notice file cannot be read."""


def third_party_notices_path() -> Path:
    """Resolve the notice beside the application, never in the active project.

    The canonical product places this module below ``app/gui/...`` and the
    notices at the product root. A source checkout keeps them at its root.
    No CWD search or fallback to a user project is permitted.
    """
    application_root = Path(__file__).resolve().parents[3]
    interpreter = Path(sys.executable).resolve()
    if (
        application_root.name == "app"
        and interpreter.parent == application_root.parent / "python"
    ):
        application_root = application_root.parent
    return application_root / "THIRD_PARTY_NOTICES.md"


def load_third_party_notices() -> str:
    """Read the exact local notice as plain text; do not execute or fetch links."""
    path = third_party_notices_path()
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise NoticesContentError(
            f"Could not read the product's THIRD_PARTY_NOTICES.md ({path}): {exc}"
        ) from exc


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
        f"PyxCybSim version: {build_about_info().version}",
        f"Workbench config: {root / '.pyxcybsim' / 'config.json'}",
        f"Workbench UI config: {root / '.pyxcybsim' / 'workbench_ui.json'}",
    ]
    try:
        from PySide6 import __version__ as pyside_version
    except Exception:  # pragma: no cover - optional GUI runtime boundary
        pyside_version = "(PySide6 not importable)"
    lines.append(f"PySide6 version: {pyside_version}")
    return tuple(lines)


def help_resource_root() -> Traversable:
    """Return the packaged help tree; valid in a checkout, a wheel, and both artifacts."""

    return resources.files(HELP_PACKAGE).joinpath(*HELP_RESOURCE_PARTS)


def load_help_index(resource_root: Traversable | Path | None = None) -> dict:
    """Read and structurally check the ordered help index manifest."""

    root = help_resource_root() if resource_root is None else resource_root
    try:
        data = json.loads(root.joinpath(HELP_INDEX_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HelpContentError(f"Help index {HELP_INDEX_FILE} could not be read: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != HELP_INDEX_SCHEMA:
        raise HelpContentError(f"Help index does not declare schema {HELP_INDEX_SCHEMA!r}.")
    groups = data.get("groups")
    if not isinstance(groups, list) or not groups:
        raise HelpContentError("Help index declares no topic groups.")
    for group in groups:
        if (
            not isinstance(group, dict)
            or not _is_nonblank_text(group.get("title"))
            or not isinstance(group.get("topics"), list)
        ):
            raise HelpContentError("Every help index group needs a title and a topic list.")
        for entry in group["topics"]:
            if not isinstance(entry, dict) or not all(
                _is_nonblank_text(entry.get(key)) for key in ("id", "title", "file")
            ):
                raise HelpContentError("Every help topic needs an id, a title and a file.")
    return data


def _is_nonblank_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def build_help_document(
    project_root: str | Path | None = None,
    *,
    resource_root: Traversable | Path | None = None,
) -> HelpDocument:
    """Load the packaged functional help, degrading to one explanatory page on failure.

    `project_root` is used only to offer the optional book-outline appendix when a
    local `book/` checkout exists. Help never depends on it.
    """

    try:
        document = _load_packaged_help(resource_root)
    except HelpContentError as exc:
        document = _fallback_help_document(str(exc))
    appendix = _book_appendix_topic(project_root)
    if appendix is None:
        return document
    return HelpDocument(
        title=document.title,
        topics=(*document.topics, appendix),
        commands=document.commands,
        diagnostics=document.diagnostics,
    )


def help_topic_links(markdown: str) -> tuple[str, ...]:
    """Return the link targets of a Markdown topic, in order of appearance."""

    return tuple(_MARKDOWN_LINK.findall(markdown))


def format_command_table(commands: tuple[HelpCommand, ...]) -> str:
    """Render the GUI-action to reproducible-command map, one Markdown block per action.

    Blocks rather than a table: commands are long, and a table column would squeeze
    them into a narrow strip of the help window.
    """

    blocks = []
    for item in commands:
        blocks.append(
            f"### {_single_line(item.label)}\n\n"
            f"*Where:* {_single_line(item.where)}\n\n"
            f"*Reproducible command:* `{_single_line(item.command)}`"
        )
    return "\n\n".join(blocks)


def build_help_sections(project_root: str | Path | None = None) -> tuple[HelpSection, ...]:
    """Read chapter and section titles from a local `book/` checkout, if present.

    Feeds only the optional, clearly labelled book-outline appendix. `/book` is not
    part of any clone or distribution, so this is never a source of usage help.
    """

    root = Path(project_root or Path.cwd()).resolve()
    main_path = root / "book" / "main.tex"
    try:
        main_text = main_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ()
    sections: list[HelpSection] = []
    for include in re.findall(r"\\input\{([^}]+)\}", main_text):
        if not include.startswith("chapters/"):
            continue
        chapter_path = (root / "book" / f"{include}.tex").resolve()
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
    """Format the book-outline appendix as Markdown, labelled as an outline, not help."""

    lines = [
        "# Appendix: book outline",
        "",
        "*This is an outline of the PyxCybSim book, not usage help.* It is read from a "
        "local book checkout, which exists only in some development workspaces and is "
        "never part of a distribution. The usage help in the other pages is complete "
        "without it.",
        "",
    ]
    if not sections:
        lines.append("No local book checkout was found, so no outline is available.")
        return "\n".join(lines)
    for section in sections:
        lines.append(f"- **{section.title}**")
        for item in section.sections:
            lines.append(f"  - {item}")
    return "\n".join(lines)


def _load_packaged_help(resource_root: Traversable | Path | None) -> HelpDocument:
    root = help_resource_root() if resource_root is None else resource_root
    data = load_help_index(root)
    commands = tuple(_parse_command(item) for item in data.get("commands", ()))
    topics: list[HelpTopic] = []
    for group in data["groups"]:
        group_title = group["title"].strip()
        for entry in group["topics"]:
            topics.append(_load_topic(root, entry, group_title, commands))
    if not topics:
        raise HelpContentError("Help index lists no topics.")
    return HelpDocument(
        title=str(data.get("title") or "PyxCybSim Workbench Help"),
        topics=tuple(topics),
        commands=commands,
    )


def _load_topic(
    root: Traversable | Path,
    entry: object,
    group_title: str,
    commands: tuple[HelpCommand, ...],
) -> HelpTopic:
    if not isinstance(entry, dict) or not entry.get("id") or not entry.get("file"):
        raise HelpContentError("Every help topic needs an id and a file.")
    file_name = str(entry["file"])
    try:
        markdown = root.joinpath(file_name).read_text(encoding="utf-8")
    except OSError as exc:
        raise HelpContentError(f"Help topic {file_name} could not be read: {exc}") from exc
    if entry.get("append") == HELP_COMMAND_TABLE:
        markdown = _insert_before_further_reading(markdown, format_command_table(commands))
    return HelpTopic(
        topic_id=str(entry["id"]),
        title=str(entry["title"]).strip(),
        group=group_title,
        file_name=file_name,
        markdown=markdown,
        modes=tuple(str(item) for item in entry.get("modes", ())),
        actions=tuple(str(item) for item in entry.get("actions", ())),
    )


def _parse_command(item: object) -> HelpCommand:
    if not isinstance(item, dict) or not all(
        item.get(key) for key in ("action", "label", "where", "command")
    ):
        raise HelpContentError("Every help command needs action, label, where and command.")
    return HelpCommand(
        action=str(item["action"]),
        label=str(item["label"]),
        where=str(item["where"]),
        command=str(item["command"]),
    )


def _fallback_help_document(reason: str) -> HelpDocument:
    markdown = (
        "# Help is unavailable\n\n"
        "The Workbench could not load its packaged help pages. The Workbench itself is "
        "unaffected; only this help window is.\n\n"
        "This usually means the installation is incomplete. Reinstall PyxCybSim, or in a "
        "development checkout reinstall the package into the active environment.\n\n"
        f"Details: {reason}\n"
    )
    return HelpDocument(
        title="PyxCybSim Workbench Help",
        topics=(
            HelpTopic(
                topic_id="help-unavailable",
                title="Help unavailable",
                group="Help",
                file_name="",
                markdown=markdown,
            ),
        ),
        diagnostics=(reason,),
    )


def _book_appendix_topic(project_root: str | Path | None) -> HelpTopic | None:
    if project_root is None:
        return None
    sections = build_help_sections(project_root)
    if not sections:
        return None
    return HelpTopic(
        topic_id=BOOK_APPENDIX_TOPIC_ID,
        title="Book outline (local checkout only)",
        group=BOOK_APPENDIX_GROUP,
        file_name="",
        markdown=format_help_skeleton(sections),
    )


def _insert_before_further_reading(markdown: str, block: str) -> str:
    """Place generated content ahead of the page's closing outward-pointer section."""

    head, marker, tail = markdown.partition(f"\n{FURTHER_READING_HEADING}")
    if not marker:
        return f"{markdown.rstrip()}\n\n{block}\n"
    return f"{head.rstrip()}\n\n{block}\n\n{FURTHER_READING_HEADING}{tail}"


def _single_line(value: str) -> str:
    return " ".join(value.split())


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

import ast
import dataclasses
import json
import re
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench import app
from gui.pyxcybsim_workbench.modes import WorkbenchMode
from gui.pyxcybsim_workbench.services.action_policy import ArtifactActionPolicy
from gui.pyxcybsim_workbench.services.workbench_info_service import (
    BOOK_APPENDIX_TOPIC_ID,
    HELP_INDEX_FILE,
    build_about_info,
    build_environment_info,
    build_help_document,
    build_help_sections,
    format_help_skeleton,
    help_resource_root,
    help_topic_links,
    load_help_index,
)

pytestmark = pytest.mark.sandbox

ROOT = Path(__file__).resolve().parents[2]
ACTIONS_SOURCE = ROOT / "gui" / "pyxcybsim_workbench" / "actions.py"

#: Every topic the Phase 5 help outline requires, by topic id.
REQUIRED_TOPICS = (
    "start-here",
    "launch",
    "project-layout",
    "standard-workflow",
    "modelspec",
    "experimentspec",
    "internal-simulation",
    "monitor",
    "advanced-workflow",
    "notebooks-scripts",
    "assistant-installed",
    "assistant-workflows",
    "assistant-profiles",
    "provider-credentials-worktrees",
    "external-modelica-fmu",
    "r-pknca",
    "diagnostics-logs",
    "command-reference",
)


@pytest.mark.parametrize("with_external_toml", [False, True])
def test_about_info_uses_product_metadata(tmp_path: Path, monkeypatch, with_external_toml: bool) -> None:
    if with_external_toml:
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname = "PyxCybSim"\nversion = "9.9.9"\ndescription = "External project"\n'
            '[tool.my-project]\nversion-date = "2099-12-31"\n',
            encoding="utf-8",
        )
    monkeypatch.chdir(tmp_path)
    info = build_about_info()

    assert info.software_name == "PyxCybSim"
    assert info.version == "1.3.0"
    assert info.release_date == "2026-12-01"
    assert info.description == "PyxCybSim: Python eXperiments for CybSim"
    assert info.author == "Manuel Prado-Velasco"
    assert info.email == "mpradov@us.es"
    assert "Free software" in info.license_status


def test_environment_info_reports_project_and_python(tmp_path: Path) -> None:
    lines = build_environment_info(tmp_path)

    assert any(str(tmp_path.resolve()) in line for line in lines)
    assert any(line.startswith("Python executable:") for line in lines)
    assert any(line.startswith("PySide6 version:") for line in lines)


# --- Packaged functional help -------------------------------------------------


def test_packaged_help_loads_without_project_root_or_book(tmp_path: Path) -> None:
    """Help is complete from package data alone: no project root, no book/ checkout."""

    assert not (tmp_path / "book").exists()

    for root in (None, tmp_path):
        document = build_help_document(root)

        assert document.diagnostics == ()
        assert [topic.topic_id for topic in document.topics] == list(REQUIRED_TOPICS)
        assert document.topic(BOOK_APPENDIX_TOPIC_ID) is None
        assert all(topic.markdown.strip() for topic in document.topics)


def test_help_is_read_through_importlib_resources_not_the_project_root() -> None:
    root = help_resource_root()

    assert root.joinpath(HELP_INDEX_FILE).is_file()
    assert Path(str(root)).parts[-3:] == ("pyxcybsim_workbench", "resources", "help")


def test_help_index_lists_every_topic_file_and_nothing_is_orphaned() -> None:
    index = load_help_index()
    listed = [topic["file"] for group in index["groups"] for topic in group["topics"]]
    on_disk = sorted(
        item.name for item in help_resource_root().iterdir() if item.name.endswith(".md")
    )

    assert len(listed) == len(set(listed))
    assert sorted(listed) == on_disk


def test_help_cross_links_resolve_and_every_page_is_linked() -> None:
    document = build_help_document(None)
    incoming = {topic.topic_id: 0 for topic in document.topics}

    for topic in document.topics:
        links = help_topic_links(topic.markdown)
        assert links, f"{topic.file_name} links to no other help page"
        for href in links:
            target = document.topic_for_link(href)
            assert target is not None, f"{topic.file_name}: link {href!r} is not a help page"
            assert target.topic_id != topic.topic_id, f"{topic.file_name} links to itself"
            incoming[target.topic_id] += 1

    unlinked = [topic_id for topic_id, count in incoming.items() if count == 0]
    assert unlinked == ["start-here"] or unlinked == []


def test_assistant_help_index_title_and_incoming_link_labels_match() -> None:
    document = build_help_document(None)
    assistant = document.topic("assistant-installed")
    assert assistant.title == "Using the Assistant"
    assert assistant.markdown.splitlines()[0] == "# Using the Assistant"
    for topic_id in ("assistant-profiles", "assistant-workflows", "monitor"):
        markdown = document.topic(topic_id).markdown
        assert "[Using the Assistant](assistant-installed.md)" in markdown
        assert document.topic_for_link("assistant-installed.md") == assistant


@pytest.mark.parametrize(
    "topics",
    [
        {
            "launch": ("File › Open Project", "separate window", "--project-root"),
            "project-layout": ("Appearance Settings...", "**Apply**", "restore the recorded workspace presentation"),
        },
        {
            "advanced-workflow": ("View › Tools", "eligible Builder JSON", "deferred"),
            "diagnostics-logs": ("Workbench Help", "Environment Info", "**DB Preview**", "**Terminal**"),
        },
        {
            "assistant-workflows": (
                "Use Codex-managed authentication…", "Sign in with Codex…", "SIWC",
                "Interruption requested", "Codex account usage", "each reported limit window",
                "Reset credit details are read-only", "Changes in selected paths", "Undo selected change",
                "install the official Codex 0.167.1 runtime separately",
                "Installed qualification applies to the specific candidate",
            ),
        },
        {
            "notebooks-scripts": (
                "Hide cell index", "Restart Kernel", "Document Mode: Subwindows",
                "Maximize Experiment Workspace", "Restore Workspace Layout",
                "leave code execution to explicit actions", "jupyter_client",
                "Notebook Outputs", "Export",
            ),
        },
    ],
    ids=("projects", "tools", "codex-agent", "notebooks"),
)
def test_help_covers_the_current_workbench_workflows(topics: dict[str, tuple[str, ...]]) -> None:
    document = build_help_document(None)
    for topic_id, expected in topics.items():
        markdown = " ".join(document.topic(topic_id).markdown.split())
        for phrase in expected:
            assert phrase in markdown, topic_id
    assert "Open Project is not available" not in document.topic("launch").markdown
    assert "Placeholder for future tools" not in document.topic("diagnostics-logs").markdown


def test_edited_help_topics_are_in_the_portable_resource_inventory() -> None:
    from tests.test_l7_portable_resources import load_tool

    builder = load_tool("packaging/build_portable.py")
    resources = set(builder.source_package_resources(ROOT))
    for file_name in (
        "index.json", "launch.md", "project-layout.md", "advanced-workflow.md",
        "diagnostics-logs.md", "assistant-workflows.md", "notebooks-scripts.md",
    ):
        assert builder.HELP_RESOURCES / file_name in resources


def test_help_covers_standard_and_advanced_workflows_including_advanced_only_detach() -> None:
    document = build_help_document(None)
    standard = document.topic("standard-workflow")
    advanced = document.topic("advanced-workflow")

    assert standard is not None and advanced is not None
    assert standard.modes == (WorkbenchMode.STANDARD.value,)
    assert advanced.modes == (WorkbenchMode.ADVANCED.value,)
    assert "policy:can_detach" in advanced.actions
    assert "policy:can_detach" not in standard.actions
    assert "Detach" in advanced.markdown and "Advanced" in advanced.markdown
    # Detach is enforced per mode, so the help states it as fact, not as a workaround.
    assert "requires Advanced mode" in advanced.markdown
    assert "convention rather than a" not in advanced.markdown
    assert "not yet hide" not in advanced.markdown
    assert "disabled until you switch to Advanced mode" in standard.markdown
    assert WorkbenchMode.ADVANCED.can_detach_generated_artifacts
    assert not WorkbenchMode.STANDARD.can_detach_generated_artifacts


def test_help_separates_distribution_reference_material_and_user_projects() -> None:
    document = build_help_document(None)
    for topic in document.topics:
        assert not re.search(r"\bD[12]\b", topic.markdown), topic.file_name
    layout = document.topic("project-layout").markdown
    for contract in ("app/experiments/", "app/models/", "--project-root",
                     "not a merged view", "read-only reference", "Upgrades may replace"):
        assert contract in layout
    launch = " ".join(document.topic("launch").markdown.split())
    assert "do not need Conda or `om_env`" in launch
    assert "do not build either product" in launch
    assert "Advanced does not mean developer" in layout


def test_help_modes_name_real_workbench_modes() -> None:
    valid = {mode.value for mode in WorkbenchMode}
    for topic in build_help_document(None).topics:
        assert set(topic.modes) <= valid, topic.topic_id


def test_external_toolchain_topics_reference_the_shipped_instructions() -> None:
    """D3: not shipped, availability reported on demand, instructions referenced."""

    document = build_help_document(None)
    install_doc = (ROOT / "INSTALL-TOOLCHAINS.md").read_text(encoding="utf-8")

    def flat(value: str) -> str:
        """Collapse Markdown line wrapping so phrases can be matched."""

        return " ".join(value.split())

    for topic_id in ("external-modelica-fmu", "r-pknca"):
        text = flat(document.topic(topic_id).markdown)
        assert "INSTALL-TOOLCHAINS.md" in text
        assert "not shipped" in text
        # How availability is reported: on request, in the window, never at startup.
        assert "External › Preflight Modelica/FMU" in text
        assert "Advanced" in text
        assert "never at startup" in text
        assert "Refresh" in text
        assert "! Could not be checked" in text
        assert "does not currently display" not in text
        assert "command-reference.md" in text
        # Reference, never duplicate: no install command or download URL is copied.
        assert "https://" not in text
        assert "install.packages" not in text
        assert "pip install --target" not in text
    assert "External › Preflight Modelica/FMU" in flat(install_doc)
    fmu_text = flat(document.topic("external-modelica-fmu").markdown)
    assert "not active in this release" in fmu_text  # still true of the other two entries
    assert "*Preflight Modelica/FMU*, described above" in fmu_text
    r_text = flat(document.topic("r-pknca").markdown)
    assert "○ Optional component not installed" in r_text
    assert "PKNCA R package" in r_text
    assert "rpy2" in r_text
    for state in ("No R runtime", "R present, rpy2 absent", "R and rpy2 present"):
        assert state in r_text
    assert "Detection" in r_text and "computation" in r_text
    assert "pip install --target" in install_doc  # the owner still carries the command


def test_help_scope_excludes_theory_and_local_book_paths() -> None:
    """Section 5.5: no mathematics, no local book path; every page points outward."""

    for topic in build_help_document(None).topics:
        text = topic.markdown
        # Help may quote literal input delimiters when documenting the renderer.
        prose = re.sub(r"`[^`\n]+`", "", text)
        assert "$" not in prose, topic.file_name
        assert "\\frac" not in prose and "\\(" not in prose, topic.file_name
        assert "book/" not in text and ".tex" not in text, topic.file_name
        headings = re.findall(r"^## (.+)$", text, flags=re.MULTILINE)
        assert headings and headings[-1] in {"Further reading", "Para seguir leyendo"}, topic.file_name
        tail = text.split(f"## {headings[-1]}", 1)[1]
        assert "book" in tail.lower(), topic.file_name


def test_every_documented_action_maps_to_a_reproducible_command() -> None:
    document = build_help_document(None)
    commands = {item.action: item for item in document.commands}
    documented = {action for topic in document.topics for action in topic.actions}

    assert documented, "help declares no GUI actions"
    assert documented <= set(commands), sorted(documented - set(commands))
    assert set(commands) <= documented, sorted(set(commands) - documented)
    for item in document.commands:
        assert item.command.strip() and item.label.strip() and item.where.strip()
    reference = document.topic("command-reference").markdown
    for item in document.commands:
        assert item.command in reference


# --- Truthfulness: help may only name actions that exist ---------------------


def _policy_capabilities() -> set[str]:
    return {
        field.name
        for field in dataclasses.fields(ArtifactActionPolicy)
        if field.name.startswith("can_")
    }


def _menu_action_keys(source: str) -> set[str]:
    """Statically collect the action keys `install_default_actions` registers."""

    tree = ast.parse(source)
    named_tuples = {
        node.targets[0].id: node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and isinstance(node.value, ast.Tuple)
    }
    keys: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for keyword in node.keywords:
                if keyword.arg == "key" and isinstance(keyword.value, ast.Constant):
                    keys.add(str(keyword.value.value))
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Subscript)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "actions"
                    and isinstance(target.slice, ast.Constant)
                ):
                    keys.add(str(target.slice.value))
        elif isinstance(node, ast.For):
            first = node.target.elts[0] if isinstance(node.target, ast.Tuple) else node.target
            iterable = node.iter
            if isinstance(iterable, ast.Name):
                iterable = named_tuples.get(iterable.id, iterable)
            if isinstance(first, ast.Name) and first.id == "key" and isinstance(
                iterable, ast.Tuple
            ):
                for element in iterable.elts:
                    head = element.elts[0] if isinstance(element, ast.Tuple) else element
                    if isinstance(head, ast.Constant):
                        keys.add(str(head.value))
    return keys


def _action_surface() -> set[str]:
    menu = {f"menu:{key}" for key in _menu_action_keys(ACTIONS_SOURCE.read_text("utf-8"))}
    policy = {f"policy:{name}" for name in _policy_capabilities()}
    return menu | policy


def _unknown_help_actions(index: dict) -> list[str]:
    surface = _action_surface()
    declared = [
        action
        for group in index["groups"]
        for topic in group["topics"]
        for action in topic.get("actions", ())
    ]
    declared += [item["action"] for item in index.get("commands", ())]
    return sorted({action for action in declared if action not in surface})


def test_help_names_only_actions_that_exist_in_the_real_action_surface() -> None:
    assert _unknown_help_actions(load_help_index()) == []


def test_truthfulness_check_rejects_a_non_existent_action() -> None:
    index = load_help_index()
    index["groups"][0]["topics"][0]["actions"] = ["menu:open_time_machine"]

    assert _unknown_help_actions(index) == ["menu:open_time_machine"]


def test_static_menu_action_scan_matches_the_installed_qt_actions(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Guards the static scan itself: it must see exactly what Qt installs."""

    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtWidgets import QMainWindow

    from gui.pyxcybsim_workbench.actions import install_default_actions

    window = QMainWindow()
    try:
        installed = set(install_default_actions(window))
    finally:
        window.close()

    assert _menu_action_keys(ACTIONS_SOURCE.read_text("utf-8")) == installed


# --- Degradation and the optional book appendix ------------------------------


def test_help_degrades_to_one_explanatory_page_when_package_data_is_missing(
    tmp_path: Path,
) -> None:
    document = build_help_document(tmp_path, resource_root=tmp_path / "missing-help")

    assert len(document.topics) == 1
    assert document.topics[0].topic_id == "help-unavailable"
    assert "could not load its packaged help" in document.topics[0].markdown
    assert document.diagnostics


def test_help_degrades_when_the_index_is_malformed(tmp_path: Path) -> None:
    (tmp_path / HELP_INDEX_FILE).write_text('{"schema": "something-else"}', encoding="utf-8")

    document = build_help_document(None, resource_root=tmp_path)

    assert [topic.topic_id for topic in document.topics] == ["help-unavailable"]
    assert "schema" in document.diagnostics[0]


@pytest.mark.parametrize(
    ("group", "reason"),
    [
        ({"topics": []}, "group needs a title"),
        ({"title": "   ", "topics": []}, "group needs a title"),
        ({"title": 7, "topics": []}, "group needs a title"),
        ({"title": "G", "topics": [{"id": "a", "file": "a.md"}]}, "topic needs an id, a title"),
        ({"title": "G", "topics": [{"id": "a", "title": "", "file": "a.md"}]}, "topic needs an id"),
    ],
)
def test_help_degrades_when_a_group_or_topic_title_is_missing(
    tmp_path: Path,
    group: dict,
    reason: str,
) -> None:
    """A damaged title must degrade to the fallback page, never render as a silent default."""

    (tmp_path / "a.md").write_text("# A\n", encoding="utf-8")
    index = {"schema": "pyxcybsim-help-index-v1", "groups": [group]}
    (tmp_path / HELP_INDEX_FILE).write_text(json.dumps(index), encoding="utf-8")

    document = build_help_document(None, resource_root=tmp_path)

    assert [topic.topic_id for topic in document.topics] == ["help-unavailable"]
    assert reason in document.diagnostics[0]


def test_help_does_not_overstate_monitor_export_or_pknca_readiness() -> None:
    document = build_help_document(None)
    reference = document.topic("command-reference").markdown
    r_text = document.topic("r-pknca").markdown

    assert "no single-command equivalent" in reference
    assert "plot images" in reference
    # PKNCA readiness is checked on its own, never inferred from R + rpy2.
    assert "R with rpy2 does not mean PKNCA is installed" in r_text
    assert "PKNCA R package" in r_text
    assert "once the PKNCA package is also installed in R" in r_text


def test_help_states_the_input_trajectory_distribution_boundary_truthfully() -> None:
    """Option A (2026-09-24): table-first and fake-first input trajectories are distributed;
    the PyxCybSim OpenModelica smoke wrapper is a checkout-only fixture in v1.

    Tied to reality: the wrapper the help names is the registered one, and no package-data
    pattern ships it, so the help cannot quietly drift from the packaging.
    """

    import fnmatch
    import tomllib

    from core.models_mo.om_wrapper_registry import COMBITIMETABLE_SMOKE_WRAPPER_SOURCE

    external = build_help_document(None).topic("external-modelica-fmu").markdown
    wrapper = COMBITIMETABLE_SMOKE_WRAPPER_SOURCE.as_posix()
    assert wrapper == "core/models_mo/wrappers/CombiTimeTableSmoke/package.mo"
    assert f"`{wrapper}`" in external
    assert "EXTERNAL_INPUT_TRAJECTORIES" in external
    assert "So input trajectories are supported" in external
    assert "fake-first workflow" in external
    assert "not built in" in external and "development test fixture" in external
    assert "Real OpenModelica runs with a wrapper package **you supply**" in external
    assert "`package_path`" in external
    assert "`working_directory` in `EXTERNAL_RUNTIME`" in external
    assert "generated real-runtime driver" in external

    # The "drop-in copy" conditions are exactly what the registry allows today.
    from core.models_mo.om_wrapper_registry import default_om_wrapper_registry

    specs = default_om_wrapper_registry().specs
    assert list(specs) == ["combitimetable_smoke.table_signal"]
    (spec,) = specs.values()
    assert f"`{spec.spec_id}`" in external
    assert spec.simulated_modelica_class == "CombiTimeTableSmoke.TableSignal"
    assert f"`{spec.simulated_modelica_class}`" in external
    for parameter in (spec.file_parameter_name, spec.table_name_parameter_name):
        assert f"`{parameter}`" in external, parameter

    root = Path(__file__).resolve().parents[2]
    manifest_in = root / "MANIFEST.in"
    if manifest_in.exists():  # include-package-data = true would honour it
        assert "wrappers" not in manifest_in.read_text(encoding="utf-8")
    package_data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))[
        "tool"]["setuptools"]["package-data"]
    shipped = [
        f"{package.replace('.', '/')}/{pattern}"
        for package, patterns in package_data.items()
        for pattern in patterns
    ]
    assert not any(fnmatch.fnmatch(wrapper, pattern) for pattern in shipped), shipped


def test_help_states_generation_and_project_model_binding_work_on_every_route() -> None:
    """Follow-ups #3 and #4: generation and project-model binding work in every route."""

    document = build_help_document(None)
    all_text = "\n".join(topic.markdown for topic in document.topics)
    modelspec = document.topic("modelspec").markdown
    experimentspec = document.topic("experimentspec").markdown
    layout = document.topic("project-layout").markdown

    assert "Generation needs a repository checkout" not in all_text
    assert "cannot complete in the portable or installed Workbench" not in all_text
    assert "of the PyxCybSim checkout the Workbench runs from" not in all_text
    assert "Generation works in every route" in modelspec
    assert "next to its `.modelspec`" in layout
    assert "never generates into its own" in layout
    # Follow-up #4 closed G1/G2: the temporary limitation text is gone ...
    assert "an experiment cannot find it yet" not in all_text
    assert "does not yet make the model usable" not in all_text
    assert "can use only the shipped models for now" not in all_text
    assert "that means the models shipped with the Workbench" not in all_text
    # ... and the resolution rule, collision policy and path base are stated.
    assert "The same rule finds that module everywhere" in modelspec
    assert "`models\\models_py\\lab_depot.py` under the project folder" in modelspec
    assert "**never silently replaces**" in modelspec
    assert "*ambiguous* error naming both files" in modelspec
    assert "relative to the experiment's **project folder**" in experimentspec
    assert "not to the Workbench installation" in experimentspec
    assert "recognised by the header the generator writes" in layout

    generation_actions = {
        "menu:generate_python_model",
        "menu:open_generated_model_module",
        "menu:generate_runner",
        "menu:generate_notebook",
    }
    for item in document.commands:
        if item.action in generation_actions:
            assert "repository checkout only" not in item.where, item.action
            assert "scripts/" not in item.command and "tools/" not in item.command, item.action


@pytest.mark.parametrize(
    ("action", "placeholder", "missing"),
    [
        ("menu:generate_python_model", "<spec>", "missing"),
        ("menu:open_generated_model_module", "<spec>", "missing"),
        ("menu:generate_runner", "<spec>", "missing"),
        ("menu:generate_notebook", "<runner>", "missing"),
    ],
)
def test_generation_commands_report_a_missing_source_instead_of_crashing(
    action: str, placeholder: str, missing: str, tmp_path: Path
) -> None:
    """A documented command must show the service diagnostic, not raise (PR #5 review)."""

    import subprocess
    import sys

    command = {item.action: item.command for item in build_help_document(None).commands}[action]
    assert command.startswith('python -c "') and command.endswith('"')
    snippet = command[len('python -c "'):-1].replace('\\"', '"').replace(placeholder, missing)

    completed = subprocess.run(
        [sys.executable, "-c", snippet],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.startswith("failed "), completed.stdout
    assert list(tmp_path.iterdir()) == []


def test_book_outline_is_an_optional_labelled_appendix_after_the_usage_help(
    tmp_path: Path,
) -> None:
    chapters = tmp_path / "book" / "chapters"
    chapters.mkdir(parents=True)
    (tmp_path / "book" / "main.tex").write_text(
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
    document = build_help_document(tmp_path)
    appendix = document.topics[-1]

    assert [section.title for section in sections] == [
        "Introduction",
        "PyxCybSim Workbench",
    ]
    assert [topic.topic_id for topic in document.topics[:-1]] == list(REQUIRED_TOPICS)
    assert appendix.topic_id == BOOK_APPENDIX_TOPIC_ID
    assert appendix.group == "Appendix"
    assert "Project Tree" in appendix.markdown
    assert "not usage help" in appendix.markdown
    assert appendix.markdown == format_help_skeleton(sections)
    assert "initial help skeleton" not in appendix.markdown


def test_book_outline_formatter_handles_no_book() -> None:
    text = format_help_skeleton(())

    assert text.startswith("# Appendix: book outline")
    assert "No local book checkout was found" in text


# --- Rendering in the Workbench ----------------------------------------------


def _prepare_qt_offscreen(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    if not app.is_qt_available():
        pytest.skip("PySide6 is not available in this environment")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings

    settings_root = tmp_path / "qt-settings"
    settings_root.mkdir()
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(settings_root))
    app.create_application(["test"])


def test_help_dialog_renders_markdown_and_navigates(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    from PySide6.QtCore import QUrl
    from PySide6.QtWidgets import QMainWindow, QPushButton, QTextBrowser, QTreeWidget

    from gui.pyxcybsim_workbench.main_window import _create_help_dialog

    parent = QMainWindow()
    dialog = _create_help_dialog(parent, tmp_path)
    try:
        text = dialog.findChild(QTextBrowser, "workbench_help_text")
        index = dialog.findChild(QTreeWidget, "workbench_help_index")
        previous = dialog.findChild(QPushButton, "workbench_help_previous")
        following = dialog.findChild(QPushButton, "workbench_help_next")

        assert dialog.objectName() == "workbench_help_dialog"
        available = dialog.screen().availableGeometry()
        assert (dialog.width(), dialog.height()) == (min(760, available.width() - 32), min(520, available.height() - 56))
        assert text is not None and index is not None
        assert not text.openLinks() and not text.openExternalLinks()
        assert dialog.property("help_topic_count") == len(REQUIRED_TOPICS)
        assert dialog.property("help_current_topic") == "start-here"
        assert not previous.isEnabled() and following.isEnabled()

        # Formatted, not raw source: headings become blocks, markers disappear.
        rendered = text.toPlainText()
        assert rendered.strip()
        assert not rendered.lstrip().startswith("#")
        assert "](" not in rendered
        assert text.document().toMarkdown().strip()

        group_titles = [index.topLevelItem(i).text(0) for i in range(index.topLevelItemCount())]
        assert "Standard workflow" in group_titles and "Advanced workflow" in group_titles

        following.click()
        assert dialog.property("help_current_topic") == REQUIRED_TOPICS[1]
        previous.click()
        assert dialog.property("help_current_topic") == "start-here"

        text.anchorClicked.emit(QUrl("advanced-workflow.md"))
        assert dialog.property("help_current_topic") == "advanced-workflow"
        assert index.currentItem().text(0) == dialog._help_document.topic(
            "advanced-workflow"
        ).title

        dialog._help_show_topic("start-here")
        text.anchorClicked.emit(QUrl("assistant-installed.md"))
        assert dialog.property("help_current_topic") == "assistant-installed"
        assert "Using the Assistant" in text.toPlainText()
        assert "%pyxllm preview" in text.toPlainText()

        dialog._help_show_topic("command-reference")
        assert "Reproducible command" in text.toPlainText()
        assert "|---|" not in text.toPlainText()
    finally:
        dialog.close()
        parent.close()

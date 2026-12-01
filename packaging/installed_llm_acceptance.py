"""L7 smoke of the shipped Assistant, using only the embedded interpreter.

Run from a directory outside the product and checkout:
  <product>/python/python.exe -I -B installed_llm_acceptance.py --report <new-json-file>

Use a native Windows desktop for product acceptance. Explicit --offscreen is
limited build-stage evidence. This harness uses disposable state and fixture
transports, and never opens a real provider connection or runs a scientific model.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import sys
import tempfile
import time
import traceback
from contextlib import ExitStack, redirect_stdout
from dataclasses import replace
from importlib import resources
from io import StringIO
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def product_root() -> Path:
    executable = Path(sys.executable).resolve()
    root = executable.parents[1]
    assert executable == root / "python" / "python.exe", "Use the product's Windows interpreter"
    assert sys.flags.isolated and sys.dont_write_bytecode, "Launch with -I -B"
    assert (root / "BUILD-PROVENANCE.json").is_file(), "Missing build provenance"
    assert not Path.cwd().is_relative_to(root), "Select a working directory outside the distribution"
    assert not any((parent / ".git").exists() for parent in (Path.cwd(), *Path.cwd().parents)), (
        "Select a working directory outside the Git checkout"
    )
    for entry in sys.path:
        assert entry and Path(entry).resolve().is_relative_to(root), f"Foreign sys.path entry: {entry!r}"
    return root


def assert_origin(root: Path, name: str) -> str:
    path = Path(importlib.import_module(name).__file__).resolve()
    assert path.is_relative_to(root / "app"), f"Foreign import: {name} -> {path}"
    return path.relative_to(root).as_posix()


def check_resources(root: Path) -> dict:
    from core.llm._prompt_projection_pin import SHA256
    from core.llm.contracts import Intent
    from core.llm.prompt_manifest import FAMILIES, SOURCE_REVISION, VERSION
    from core.llm.prompts import PromptCatalog, text_hash
    from gui.pyxcybsim_workbench.services.workbench_info_service import build_help_document

    assert not (root / "app" / ".github").exists()
    assert not (root / ".github").exists()
    catalog = PromptCatalog()
    assert catalog.list_families() == tuple(FAMILIES)
    checked: dict[str, dict] = {}
    for family in FAMILIES:
        for intent in Intent:
            prompts = catalog.select(family, intent)
            assert prompts[0].label == "project_contract"
            for prompt in prompts:
                assert text_hash(prompt.body) == prompt.body_hash
                checked[prompt.label] = dict(source=prompt.path, source_sha256=prompt.source_hash,
                                              body_sha256=prompt.body_hash)
    projection = resources.files("core.llm").joinpath("prompt_projection.json").read_bytes()
    assert sha256(projection.replace(b"\r\n", b"\n")) == SHA256
    assert set(checked) == set(json.loads(projection)["entries"])
    help_root = resources.files("gui.pyxcybsim_workbench").joinpath("resources", "help")
    document = build_help_document()
    assert not document.diagnostics, document.diagnostics
    assert document.topic("assistant-installed") is not None
    help_files = {name: sha256(help_root.joinpath(name).read_bytes()) for name in
                  ["index.json", *(topic.file_name for topic in document.topics)]}
    return dict(source_revision=SOURCE_REVISION, projection_version=VERSION, projection_pin=SHA256,
                projection_file_sha256=sha256(projection), families=list(FAMILIES),
                selected_resources=checked, help_files=help_files)


def wait(qt, predicate, label: str, timeout: float = 12.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        qt.processEvents()
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError(f"Timed out waiting for {label}")


def idle(qt, ui):
    wait(qt, lambda: not ui.property("execution_active"), "Assistant worker")


class FixtureProvider:
    def __init__(self, route, calls, entered, release):
        self.route_identity = route
        self.calls, self.entered, self.release = calls, entered, release

    def generate(self, **kwargs):
        from core.llm.providers.base import LLMResponse

        self.calls.append(("generation", self.route_identity, kwargs))
        if self.route_identity.model.requested == "fixture-blocked":
            self.entered.set()
            self.release.wait(12)
            return LLMResponse("LATE FIXTURE MUST NEVER APPEAR", kwargs["model"], {})
        supplied = json.loads(kwargs["user"])["context"]
        citation = "" if not supplied else " [evidence:" + supplied[-1]["handle"] + "]"
        return LLMResponse("Fixture response." + citation, kwargs["model"], {})

    def embed(self, **kwargs):
        self.calls.append(("embedding", self.route_identity, kwargs))
        return [[1.0, 1.0] for _ in kwargs["texts"]]


def fixture_service(project: Path, user: Path, root: Path):
    from core.llm import contracts as c
    from core.llm.assistance import DEFAULT_PERSONA, AssistanceService
    from core.llm.config import LLMConfig
    from core.llm.providers.base import ProviderDiagnostic, capabilities
    from core.llm.state import StateLocations, StateStore

    state = StateStore(StateLocations.resolve(user_root=user, project_root=project, installation_root=root))
    local = c.RuntimeIdentity("fixture-loopback", "1", "http://127.0.0.1:17099", c.Locality.LOCAL, "fixture", True)
    remote = c.RuntimeIdentity("fixture-remote", "1", "https://fixture.invalid", c.Locality.REMOTE,
                               "fixture", remote_tls_verified=True)
    generation = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("local", "1", "chat/completions"),
                                 local, c.ModelIdentity("fixture"), capabilities("local"))
    embedding = replace(generation, operation=c.Operation.EMBEDDING, model=c.ModelIdentity("vectors"))
    profile = c.ResolvedProfile("fixture-local", "1", c.ProfileKind.LOCAL, generation, embedding)
    state.put(profile)
    state.put(replace(profile, profile_id="fixture-remote", kind=c.ProfileKind.CLOUD,
                      generation=replace(generation, runtime=remote), embedding=None, allow_remote_egress=True))
    for model in ("fixture-blocked", "fixture-missing"):
        state.put(replace(profile, profile_id=model, generation=replace(generation, model=c.ModelIdentity(model))))
    state.put(replace(DEFAULT_PERSONA, persona_id="fixture-persona", system_text="Keep the fixture concise."))
    settings = state.read(c.StateOwner.USER)
    settings["defaults"]["profile"] = profile.profile_id
    settings["privacy"]["allow_remote"] = True
    state.save(c.StateOwner.USER, settings)
    calls = []
    entered, release = Event(), Event()

    def factory(route):
        if route.model.requested == "fixture-missing":
            raise ProviderDiagnostic("provider_sdk_unavailable")
        return FixtureProvider(route, calls, entered, release)

    service = AssistanceService(state=state, config=LLMConfig(use_cache=False, use_embed_cache=False, max_retries=0),
                                route_factory=factory)
    return service, calls, entered, release


def check_native_interfaces(service, calls, scratch: Path) -> dict:
    from IPython.core.interactiveshell import InteractiveShell
    from traitlets.config import Config

    from core.llm import contracts as c
    from core.llm.ipython import NativeAssistant, register_magics, unload_ipython_extension

    native = NativeAssistant(service)
    count = len(calls)
    prepared = native.prepare(native.request("Native Python fixture"))
    assert "PREVIEW ONLY" in native.review(exact=True) and len(calls) == count
    outcome = native.execute(prepared, native.authorize(prepared, explicit_action=True)).result
    assert outcome.status is c.CompletionStatus.COMPLETED
    assert outcome.provenance.actual == prepared.preview.routes[0] and not outcome.granted_actions
    assert len(calls) == count + 1
    config = Config()
    config.HistoryManager.enabled = False
    shell = InteractiveShell(config=config, ipython_dir=str(scratch / "ipython"))
    try:
        register_magics(shell, native)
        with redirect_stdout(StringIO()) as transcript:
            shell.run_line_magic("pyxllm", "prepare Native IPython fixture")
            magic = native.pending
            assert magic is not None and len(calls) == count + 1
            shell.run_line_magic("pyxllm", "preview --exact")
            shell.run_line_magic("pyxllm", "send " + magic.preview.preview_hash)
        assert "PREVIEW ONLY" in transcript.getvalue()
        assert native.result.result.status is c.CompletionStatus.COMPLETED
        assert native.result.result.provenance.actual == magic.preview.routes[0]
        assert len(calls) == count + 2
        return dict(python=outcome.preview_hash, ipython=magic.preview.preview_hash)
    finally:
        unload_ipython_extension(shell)
        shell.history_manager.end_session()


def check_rag(service, calls, project: Path) -> dict:
    from core.llm import contracts as c
    from core.llm.context import ModelBudget
    from core.llm.ipython import NativeAssistant
    from core.llm.rag import EmbeddingRecipe, SourceSelection, collect, retrieve

    source = project / "selected-evidence.md"
    source.write_text("The synthetic observation was 4 mg/L at 2 h.\n", encoding="utf-8")
    profile, _ = service.state.selected_profile()
    native = NativeAssistant(service)
    count = len(calls)
    request = native.request("Which observation was supplied?", rag_requested=True)
    corpus = collect((SourceSelection(str(project), "selected", str(project), source.name, approved_document=True),))

    def send(prepared, action, expected_calls):
        assert len(calls) == count + expected_calls and prepared.preview.action is action
        approval = native.authorize(prepared, explicit_action=True)
        outcome = native.execute(prepared, approval)
        completed = outcome.result.status if action is c.Action.SEND else outcome.status
        assert completed is c.CompletionStatus.COMPLETED
        return outcome

    built = send(native.prepare_index(request, corpus, recipe=EmbeddingRecipe(2)), c.Action.BUILD_INDEX, 0)
    queried = send(native.prepare_query(request, built.index), c.Action.QUERY_EMBEDDING, 1)
    prepared = native.prepare(request, evidence=retrieve(built.index, queried.query),
                              model_budget=ModelBudget(profile.generation.model, 64000))
    outcome = send(prepared, c.Action.SEND, 2)
    routes = [(operation, route.model.requested) for operation, route, _call in calls[count:]]
    assert routes == [("embedding", "vectors"), ("embedding", "vectors"), ("generation", "fixture")]
    assert outcome.result.citations and outcome.result.provenance.actual == profile.generation
    return dict(routes=routes, citations=len(outcome.result.citations),
                preview=outcome.result.preview_hash)


def monitor_fixture(window, project: Path):
    from pandas import DataFrame
    from PySide6.QtWidgets import QPushButton

    from gui.pyxcybsim_workbench.services.result_artifact_service import (
        summarize_experiment_run_result,
    )
    from gui.pyxcybsim_workbench.viewmodels.execution import (
        ExperimentExecutionResult,
        ExperimentExecutionStatus,
    )
    from gui.pyxcybsim_workbench.widgets.monitor_workspace import (
        populate_monitor_with_execution_result,
    )

    name = "fixture_metric_" + "long_result_name_" * 6
    artifact = SimpleNamespace(data=DataFrame({"time": [0, 1], "value": [1.0, 2.0]}), metadata={})
    spec = SimpleNamespace(name="Synthetic recorded result", time=None, source_path=None)
    lowered = SimpleNamespace(model_contract=SimpleNamespace(model_name="FixtureModel"))
    result = SimpleNamespace(metric_artifacts={name: artifact}, spec=spec, lowered=lowered, provenance={})
    execution = ExperimentExecutionResult(project / "fixture.experimentspec", ExperimentExecutionStatus.SUCCEEDED,
        summary=summarize_experiment_run_result(result), raw_result=result)
    monitor = window._monitor_workspace_widget
    populate_monitor_with_execution_result(monitor, execution)
    button = monitor.findChild(QPushButton, "monitor_add_assistant_result")
    assert button is not None
    button.click()
    return name


def check_help_ui(window, qt):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialog, QTextBrowser, QTreeWidget, QTreeWidgetItemIterator

    receipt = {}

    def inspect():
        dialog = window.findChild(QDialog, "workbench_help_dialog")
        if dialog is None:
            return
        try:
            tree = dialog.findChild(QTreeWidget, "workbench_help_index")
            body = dialog.findChild(QTextBrowser, "workbench_help_text")
            iterator = QTreeWidgetItemIterator(tree)
            while (item := iterator.value()) is not None:
                if item.data(0, Qt.ItemDataRole.UserRole) == "assistant-installed":
                    tree.setCurrentItem(item)
                    receipt["topic"] = dialog.property("help_current_topic")
                    receipt["body_chars"] = len(body.toPlainText())
                    receipt["ipython_example"] = "%pyxllm preview" in body.toPlainText()
                    body.setFocus()
                    qt.processEvents()
                    QTest.keyClick(body, Qt.Key.Key_PageDown)
                    receipt["keyboard_scroll"] = body.verticalScrollBar().value() > 0
                    break
                iterator += 1
        finally:
            dialog.accept()

    # The real menu action enters a nested event loop. A timer operates the
    # visible topic index and closes the dialog, as an operator would.
    QTimer.singleShot(100, inspect)
    window.findChild(QAction, "action_help_contents").trigger()
    qt.processEvents()
    assert receipt.get("topic") == "assistant-installed" and receipt.get("ipython_example")
    assert receipt.get("keyboard_scroll")
    return receipt


def check_workbench(qt, window, project: Path, calls, entered, release, *, screenshots=None,
                    licensing_root=None) -> dict:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest

    from core.llm import contracts as c
    from core.llm.prompts import PRODUCT_POLICY

    window.show()
    window.findChild(QAction, "action_llm_assist").trigger()
    ui = window._llm_assist_panel.execution
    qt.processEvents()
    assert window.isVisible() and ui.isVisible()
    assert ui.profile.findText("fixture-local") >= 0 and ui.persona.findText("scientific_assistant") >= 0
    assert ui.persona.findText("fixture-persona") >= 0
    ui.quick_profiles.click()
    assert ui.profile_editor is not None and ui.profile_editor.isVisible()
    ui.profile_editor.reject()
    dock = window._assistant_dock
    sizes = {}
    for theme in ("Dark", "Light"):
        window.findChild(QAction, "action_theme_" + theme.lower()).trigger()
        assert window.property("workbench_theme_name") == theme.lower()
        if licensing_root is not None:
            sizes["licensing_" + theme.lower()] = check_installed_notices(qt, window, licensing_root, project)
        dock.setFloating(theme == "Dark")
        assert dock.isFloating() == (theme == "Dark")
        if dock.isFloating():
            dock.resize(380, 560)
        else:
            window.resize(1160, 740)
            window.resizeDocks([dock], [380], Qt.Orientation.Horizontal)
        qt.processEvents()
        narrow = [dock.width(), dock.height()]
        if dock.isFloating():
            dock.resize(570, 720)
        else:
            window.resize(1500, 820)
            window.resizeDocks([dock], [570], Qt.Orientation.Horizontal)
        qt.processEvents()
        restored = [dock.width(), dock.height()]
        assert restored[0] >= narrow[0] and ui.isVisible()
        sizes[theme] = dict(narrow=narrow, restored=restored)
        if screenshots is not None:
            target = screenshots / f"assistant-{theme.lower()}.png"
            assert dock.grab().save(str(target)), f"Could not save {target.name}"

    result_name = monitor_fixture(window, project)
    idle(qt, ui)
    ui.chat_button.click()
    ui.question.setFocus()
    question = "Explain this selected result"
    QTest.keyClicks(ui.question, question, Qt.KeyboardModifier.NoModifier)
    assert ui.question.toPlainText() == question
    ui.prepared_context_button.click()
    ui.prepared_context_prepare.click()
    idle(qt, ui)
    prepared = ui.prepared
    assert prepared is not None and not prepared.preview.diagnostics, ui.status.text()
    assert not calls
    assert "Source revision and solver details: not available" in ui.prepared_context_text.toPlainText()
    assert result_name in ui.prepared_context_text.toPlainText()
    ui.prepared_context_exact.click()
    assert prepared.preview.serialized_messages in ui.preview.toPlainText()
    assert prepared.preview.preview_hash in ui.preview.toPlainText()
    ui.send_button.click()
    idle(qt, ui)
    method, route, call = calls[-1]
    assert len(calls) == 1 and method == "generation" and route == prepared.preview.routes[0]
    assert call["system"].startswith(PRODUCT_POLICY)
    assert all(prompt.body in call["system"] for prompt in prepared.shared.composition.prompts)
    assert call["user"] == prepared.shared.composition.user
    assert '"attempted": [' in ui.result.toPlainText() and '"actual": {' in ui.result.toPlainText()
    assert prepared.preview.preview_hash in ui.result.toPlainText()

    ui.chat_button.click()
    ui.profile.setCurrentText("fixture-remote")
    ui.question.setPlainText("Public synthetic remote fixture")
    ui.normal_send_button.click()
    idle(qt, ui)
    assert ui.consent_decline.isVisible() and len(calls) == 1
    assert ui.prepared.preview.routes[0].runtime.locality is c.Locality.REMOTE
    ui.consent_decline.click()
    assert len(calls) == 1 and ui.prepared is None
    assert ui.question.toPlainText() == "Public synthetic remote fixture"

    ui.profile.setCurrentText("fixture-blocked")
    ui.question.setPlainText("Cancel the local fixture")
    ui.normal_send_button.click()
    try:
        wait(qt, entered.is_set, "fixture provider start")
        ui.cancel_button.click()
        idle(qt, ui)
        assert ui.normal_send_button.isEnabled()
    finally:
        release.set()
    ui.profile.setCurrentText("fixture-missing")
    ui.question.setPlainText("Explain the unavailable provider")
    ui.normal_send_button.click()
    idle(qt, ui)
    shown = ui.result.toPlainText()
    assert "provider_sdk_unavailable" in shown and "LATE FIXTURE" not in shown
    assert len(calls) == 2
    return dict(preview=prepared.preview.preview_hash, route=route.runtime.runtime, theme_dock_sizes=sizes,
                device_pixel_ratio=window.devicePixelRatio(), help=check_help_ui(window, qt),
                remote_declined=True, cancellation_restored=True, missing_provider=True)


def check_math() -> dict:
    from core.llm.client import CancellationToken
    from gui.pyxcybsim_workbench.widgets.assistant_rendering import render_answer, typeset

    sample = r"$\frac{A_c}{V_c}$ and $\input{fixture-private.txt}$"
    rendered = render_answer(sample, dpi=96)
    high = render_answer(sample, foreground="#dedede", dpi=120)
    for result in (rendered, high):
        assert len(result.images) == 1 and "math_unsupported_command" in result.diagnostics
    assert rendered.images[0] != high.images[0]
    for reason, config in (("math_timeout", {"deadline": time.monotonic() - 1}),
                           ("math_cancelled", {"cancellation": CancellationToken()})):
        if token := config.get("cancellation"):
            token.cancel()
        diagnostics = []
        assert typeset(["x"], diagnostics=diagnostics, **config) == [None]
        assert diagnostics == [reason], diagnostics
    return dict(offline=True, dpi=[96, 120], fallback=True, pre_cancel_and_expired_deadline=True)


def check_pdf(fixture: Path) -> dict:
    from pypdf import PdfReader

    from core.llm.research_pdf import extract_pdf
    from gui.pyxcybsim_workbench.widgets.assistant_pdf_render import render_pdf_page

    body = fixture.read_bytes()
    sections, omissions = extract_pdf(body, excerpt_limit=1200, cancelled=lambda: False,
                                      deadline=time.monotonic() + 12)
    assert sections and "getVersion" in " ".join(section.text for section in sections)
    page_count = len(PdfReader(fixture).pages)
    width, height, rgb = render_pdf_page(body, 1, page_count)
    assert len(rgb) == width * height * 3
    return dict(sha256=sha256(body), pages=page_count, sections=len(sections), omissions=omissions,
                raster=[width, height])


def guard_operations(event, args, attempted: list[str], math_launches: list[dict]):
    if event == "pyxcybsim.assistant.math_worker":
        executable, command, package_sid = args
        path = Path(executable)
        if (command == ("-m", "gui.pyxcybsim_workbench.widgets.assistant_rendering", "--math-child")
                and path.is_absolute() and path.name == "python.exe" and path.parent.name == "python"
                and re.fullmatch(r"PyxCybSim\.Math\.[a-f0-9]{32}", path.parent.parent.name)
                and re.fullmatch(r"S-1-15-2(?:-\d+){7}", package_sid)):
            math_launches.append({"executable": executable, "package_sid": package_sid})
            return
    elif event == "subprocess.Popen":
        from subprocess import list2cmdline

        executable, argv, _cwd, _env = args
        prefix = [sys.executable, "-I", "-B", "-m"]
        commands = (
            [*prefix, "core.llm.research_pdf_worker"],
            [*prefix, "gui.pyxcybsim_workbench.widgets.assistant_pdf_render", "1", "2"],
        )
        # CPython on Windows emits a command-line string and may supply None
        # as the executable when CreateProcess will resolve its first argument.
        executable_matches = executable is None or Path(executable).resolve() == Path(sys.executable).resolve()
        if executable_matches and any(argv == list2cmdline(command)
                or (isinstance(argv, (list, tuple)) and list(argv) == command) for command in commands):
            return
    elif event not in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "os.system", "os.startfile"}:
        return
    attempted.append(event)
    raise RuntimeError(f"Unexpected transport or process: {event}")


def check_installed_notices(qt, window, root: Path, project: Path) -> dict:
    """Ordinary product GUI check; no network/editor or license mutation."""
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QPushButton
    from gui.pyxcybsim_workbench import main_window
    from gui.pyxcybsim_workbench.services import workbench_info_service as info

    expected = root / "THIRD_PARTY_NOTICES.md"
    assert (root / "LICENSE").read_text(encoding="utf-8").startswith("BSD 3-Clause License")
    assert info.third_party_notices_path() == expected
    # An active project cannot replace the notices shipped by the product.
    decoy = project / expected.name
    assert not decoy.exists(), "Use a fresh synthetic licensing fixture"
    decoy.write_text("PROJECT DECOY; not product notices", encoding="utf-8")
    about = main_window._create_about_dialog(window, project)
    try:
        about.show()
        qt.processEvents()
        assert "BSD-3-Clause" in about.findChild(QLabel, "about_detail").text()
        assert about.findChild(QPushButton, "about_third_party_notices") is not None
        viewer = main_window._create_third_party_notices_dialog(about)
        try:
            viewer.show()
            qt.processEvents()
            text = viewer.findChild(QPlainTextEdit, "third_party_notices_text")
            assert text.isReadOnly() and not text.property("notice_load_failed")
            assert text.toPlainText() == expected.read_text(encoding="utf-8-sig")
            assert info.load_third_party_notices() == text.toPlainText()
            assert "LGPL-2.1 Section 6.a" in text.toPlainText()
            viewer.resize(480, 320)
            qt.processEvents()
            assert text.viewport().width() > 0 and text.verticalScrollBar().maximum() > 0
            with patch.object(info, "third_party_notices_path", lambda: project / "absent-notice.md"):
                missing = main_window._create_third_party_notices_dialog(about)
                try:
                    missing.show()
                    qt.processEvents()
                    failure = missing.findChild(QPlainTextEdit, "third_party_notices_text")
                    assert failure.property("notice_load_failed")
                    assert "Could not read the product's THIRD_PARTY_NOTICES.md" in failure.toPlainText()
                finally:
                    missing.close()
            return {"status": "PASS", "path": expected.relative_to(root).as_posix(),
                    "sha256": sha256(expected.read_bytes()), "license_sha256": sha256((root / "LICENSE").read_bytes()),
                    "read_only": True, "project_decoy_rejected": True, "platform": qt.platformName(),
                    "theme": window.property("workbench_theme_name"), "narrow_window": True,
                    "missing_notice_diagnostic": True}
        finally:
            viewer.close()
    finally:
        about.close()
        decoy.unlink()


def run(root: Path, report: dict, scratch: Path, *, offscreen: bool, screenshots=None) -> None:
    from PySide6.QtCore import QSettings

    import core
    from gui.pyxcybsim_workbench import main_window
    from gui.pyxcybsim_workbench.app import create_application, create_workbench_window

    assert Path(core.__file__).resolve().is_relative_to(root / "app")
    report["origins"] = {name: assert_origin(root, name) for name in
                         ("core.llm.prompts", "gui.pyxcybsim_workbench.app", "PySide6", "IPython",
                          "numpy", "scipy", "pandas", "py_mini_racer", "pypdf", "pypdfium2", "httpx")}
    report["resources"] = check_resources(root)
    project = scratch / "fixture project"
    project.mkdir()
    service, calls, entered, release = fixture_service(project, scratch / "user", root)
    qt = create_application(["L7 installed acceptance", "-platform", "offscreen" if offscreen else "windows"])
    assert qt.platformName() == ("offscreen" if offscreen else "windows")
    report["qt_platform"] = qt.platformName()
    from gui.pyxcybsim_workbench.services import llm_assist_service
    with ExitStack() as stack:
        def injected(selected):
            assert selected == project
            return service

        stack.enter_context(patch.object(llm_assist_service, "create_assistance_service", injected))
        stack.enter_context(patch.object(main_window, "_layout_settings", lambda: QSettings(
            str(scratch / "layout.ini"), QSettings.Format.IniFormat)))
        window = create_workbench_window(project_root=project, explicit_project_root=True)
        stack.callback(window.close)
        report["workbench"] = check_workbench(qt, window, project, calls, entered, release,
                                              screenshots=screenshots, licensing_root=root)
    report["interfaces"] = check_native_interfaces(service, calls, scratch)
    report["rag"] = check_rag(service, calls, project)
    launch_count = len(report["native_math_launches"])
    report["math"] = check_math()
    assert len(report["native_math_launches"]) > launch_count, "No attested launch through the Windows math broker"
    assert all(not path.is_relative_to(root) for path in
               (service.state.locations.user, service.state.locations.project, service.state.cache_root()))
    assert not (Path.cwd() / ".pyxcybsim").exists()
    report["state"] = dict(user=str(service.state.locations.user), project=str(service.state.locations.project))


def lifecycle_state(project: Path, mode: str):
    """Seed or read product-owned schemas using only a disposable guest."""
    from uuid import uuid4

    from core.config.paths import installation_tree_root
    from core.llm import contracts as c
    from core.llm.assistance import DEFAULT_PERSONA
    from core.llm.cache import CacheRecord, DiskCache
    from core.llm.providers.base import capabilities
    from core.llm.state import Conversation, HistoryTurn, StateError, StateLocations, StateStore

    user_name = os.getlogin().casefold()
    test_profile = Path(os.environ.get("USERPROFILE", "")).name.casefold()
    assert user_name == "wdagutilityaccount" or (
        re.fullmatch(r"pyxr2[a-f0-9]{8}", user_name) and test_profile == user_name
    ), "Use the disposable Windows Sandbox test account"
    guest_scratch = Path(os.environ["TEMP"]).resolve()
    project = project.resolve()
    assert project.is_relative_to(guest_scratch), "Select a new project under guest TEMP"
    if mode == "seed":
        project.mkdir()
    store = StateStore(StateLocations.resolve(project_root=project))
    marker = project / "original-user-source.txt"
    selected = "lifecycle-fixture"
    reference = "PYXCYBSIM_L7_SYNTHETIC_REFERENCE"
    cache_key = DiskCache.make_key({"l7": "synthetic lifecycle cache"})
    user = c.StateOwner.USER
    project_owner = c.StateOwner.PROJECT
    cache = DiskCache(store.cache_root(user))
    if mode == "seed":
        assert not store.locations.user.exists(), "A fresh guest user is required"
        marker.write_text("Original synthetic project source.\n", encoding="utf-8")
        runtime = c.RuntimeIdentity("fixture-loopback", "1", "http://127.0.0.1:17099",
                                    c.Locality.LOCAL, "synthetic fixture", True)
        route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("local", "1", "chat/completions"),
                                runtime, c.ModelIdentity("fixture"), capabilities("local"))
        store.put(c.ResolvedProfile(selected, "1", c.ProfileKind.LOCAL, route, None, persistent_payloads=True))
        store.put(replace(DEFAULT_PERSONA, persona_id=selected, system_text="Synthetic lifecycle persona."))
        store.put(c.CredentialReference(c.CredentialStore.ENVIRONMENT, reference))
        settings = store.read(user)
        settings["defaults"].update(profile=selected, persona=selected)
        settings["privacy"]["persistent_payloads"] = True
        store.save(user, settings)
        settings = store.read(project_owner)
        settings["selection"].update(profile=selected, persona=selected)
        store.save(project_owner, settings)
        store.migrate(user, target_version=3)
        store.configure_history(project, enabled=True)
        conversation = Conversation.new(project, title="Synthetic lifecycle history")
        history = HistoryTurn(str(uuid4()), "fixture", "user", "Synthetic fixture question", "completed")
        store.save_conversation(replace(conversation, turns=(history,)), profile_id=selected)
        record = CacheRecord("fixture", "fixture", "Synthetic cache", {})
        assert cache.set(cache_key, record) is not None
    assert store.locations.installation == installation_tree_root()
    assert not store.locations.user.is_relative_to(store.locations.installation)
    assert not store.locations.project.is_relative_to(store.locations.installation)
    assert StateLocations.resolve().project is None and not (Path.cwd() / ".pyxcybsim").exists()
    assert store.read(project_owner)["selection"]["persona"] == selected
    assert store.history_policy(project)["enabled"]
    history, diagnostics = store.list_conversations(project, summaries=True)
    assert len(history) == 1 and not diagnostics
    assert history[0].title == "Synthetic lifecycle history"
    assert marker.read_text(encoding="utf-8") == "Original synthetic project source.\n"
    os.environ[reference] = "l7-secret-value-never-export"
    exported = store.export(user)
    assert reference in exported and os.environ[reference] not in exported
    assert cache.get(cache_key).text == "Synthetic cache"
    if mode == "delete":
        scope = c.DeletionScope(c.StateContract(user, c.StateCategory.CACHE_INDEX), "generation")
        try:
            store.delete(scope, confirmed_scope_hash="stale")
        except StateError:
            pass
        else:
            raise AssertionError("Unconfirmed cache deletion was accepted")
        store.delete(scope, confirmed_scope_hash=c.contract_hash(scope))
        assert cache.get(cache_key) is None and marker.exists()
        assert store.export(user) == exported
        assert store.list_conversations(project, summaries=True)[0] == history
    return dict(user=str(store.locations.user), project=str(project),
                user_export_sha256=sha256(exported.encode()), history=str(history[0].conversation_id),
                project_source_sha256=sha256(marker.read_bytes()), scoped_deletion=(mode == "delete"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--offscreen", action="store_true", help="limited build-stage evidence")
    parser.add_argument("--screenshots", action="store_true", help="capture native dock evidence")
    parser.add_argument("--pdf-fixture", type=Path, help="local repository-owned synthetic two-page PDF")
    parser.add_argument("--lifecycle", choices=("seed", "verify", "delete"))
    parser.add_argument("--project", type=Path, help="disposable guest project selected for --lifecycle")
    args = parser.parse_args()
    if bool(args.lifecycle) != bool(args.project) or (args.lifecycle and args.offscreen):
        parser.error("--lifecycle and --project require one another and exclude --offscreen")
    if args.screenshots and (args.offscreen or args.lifecycle):
        parser.error("--screenshots requires a native Assistant check")
    root = product_root()
    report_path = args.report.resolve()
    assert not report_path.is_relative_to(root), "Write evidence outside the product"
    # Open exclusively before work so a typo cannot overwrite prior evidence.
    with report_path.open("x", encoding="utf-8") as handle:
        report = dict(product=str(root), cwd=os.getcwd(), host=os.environ.get("COMPUTERNAME"),
                      source_build_sha256=sha256((root / "BUILD-PROVENANCE.json").read_bytes()),
                      mode="offscreen" if args.offscreen else "native-windows", status="FAIL",
                      unexpected_operations=[])
        report["native_math_launches"] = []
        sys.addaudithook(lambda event, values: guard_operations(
            event, values, report["unexpected_operations"], report["native_math_launches"]))
        try:
            if args.lifecycle:
                report["lifecycle"] = lifecycle_state(args.project, args.lifecycle)
            else:
                with tempfile.TemporaryDirectory(prefix="pyxcybsim-l7-") as folder:
                    screenshots = None
                    if args.screenshots:
                        screenshots = report_path.with_suffix(".screenshots")
                        screenshots.mkdir()
                    run(root, report, Path(folder), offscreen=args.offscreen, screenshots=screenshots)
                    if args.pdf_fixture:
                        report["pdf"] = check_pdf(args.pdf_fixture)
            assert not report["unexpected_operations"], report["unexpected_operations"]
            report["status"] = "PASS"
        except Exception:
            report["error"] = traceback.format_exc()
            print(report["error"], file=sys.stderr)
        json.dump(report, handle, ensure_ascii=True, indent=2)
        handle.write("\n")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

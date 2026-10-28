"""Reproducible offscreen workload; timings are observations, not UX acceptance."""
from __future__ import annotations

import json
import platform
import statistics
import threading
import time

import pytest
from test_workbench_llm_execution import setup, until
from test_workbench_llm_workflows import qt  # noqa: F401 - shared isolated Qt fixture

pytestmark = pytest.mark.sandbox


def test_rdx2_bounded_preparation_responsiveness(qt, tmp_path, monkeypatch):  # noqa: F811
    """Additive resource gate; old native workloads and thresholds stay intact."""
    import tracemalloc
    from concurrent.futures import ThreadPoolExecutor
    from dataclasses import replace

    from PySide6.QtTest import QTest
    from test_workbench_llm_chat import memory_bytes
    from test_workbench_llm_execution import widget

    from core.llm import contracts as c
    from core.llm.prompts import SuppliedContext
    from core.llm.providers.base import effective_capabilities

    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    service = adapter.service
    request = service.request("Synthetic resource fixture", request_id="resource")
    route = request.profile.generation
    cap = effective_capabilities(route, service.config)[0]
    policy = c.BudgetPolicy(expanded_selection=True, declarations=(c.CapacityDeclaration(
        c.contract_hash(route), cap.endpoint, cap.api_flavor, 1_000_000),))
    fixtures = (tuple(SuppliedContext(str(i), "x" * 8000) for i in range(16)),
        (SuppliedContext("one", "😀" * 96000), SuppliedContext("two", "α" * 32000)),
        (SuppliedContext("escaped", '"\\\n' * 20000),))
    elapsed, events = [], []
    before = memory_bytes()
    tracemalloc.start()
    def prepare():
        for _ in range(5):
            for context in fixtures:
                current = replace(request, budget_policy=policy, context_handles=tuple(x.handle for x in context))
                started = time.perf_counter()
                prepared = service.prepare(current, context=context)
                elapsed.append((time.perf_counter() - started) * 1000)
                assert prepared.preview.budget_assessment.serialized_request_bytes <= 1_048_576
                assert service.prepare(current, context=context) == prepared
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(prepare)
            deadline = time.monotonic() + 45
            while not future.done() and time.monotonic() < deadline:
                started = time.perf_counter()
                panel.resize(480 + len(events) % 2 * 40, 720)
                qt.processEvents()
                events.append((time.perf_counter() - started) * 1000)
                QTest.qWait(1)
            future.result(timeout=1)
        _, peak = tracemalloc.get_traced_memory()
        assert len(elapsed) == 15 and events
        assert max(elapsed) < 5000 and peak < 64 * 1024 * 1024
        assert sorted(events)[int(.95 * (len(events) - 1))] < 100
        assert not calls
        assert not panel.execution.timer.isActive() and not panel.execution.activity_timer.isActive()
        print("RDX2_PREPARATION_PERFORMANCE=" + json.dumps(dict(qpa=qt.platformName(),
            dpi=panel.logicalDpiY(), dpr=panel.devicePixelRatioF(), preparation_ms=elapsed,
            event_dispatch_ms=events, peak_python_bytes=peak, memory_before=before,
            memory_after=memory_bytes(), fixture_count=3, repetitions=5)))
    finally:
        tracemalloc.stop()
        panel.close()


def test_assistant_workload(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6 import __version__
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QPlainTextEdit, QWidget

    from gui.pyxcybsim_workbench.main_window import create_main_window

    adapter, calls = setup(tmp_path)
    monkeypatch.setattr(
        "gui.pyxcybsim_workbench.services.llm_assist_service.create_assistance_service",
        lambda root: adapter.service,
    )
    window = create_main_window(project_root=adapter.project)
    window.show()
    window._toggle_assistant(True)
    ui = window._llm_assist_panel.execution
    until(qt, lambda: not window.property("project_tree_refresh_running"))
    ticks = []
    ui.timer.timeout.connect(lambda: ticks.append(1))
    release = threading.Event()
    observations = []
    sections = tuple((f"Section {i}", "bounded historical text\n" * 350) for i in range(8))
    try:
        for case in ("hidden", "idle", "cards", "active", "floating_cards", "floating_active"):
            dock = getattr(window, "_assistant_dock", None)
            if case.startswith("floating") and dock is None:
                observations.append(dict(case=case, status="unavailable on baseline"))
                continue
            ui.cancel()
            release.set()
            release = threading.Event()
            window._toggle_assistant(case != "hidden")
            if dock is not None:
                dock.setFloating(case.startswith("floating"))
            creation_ms = None
            if case == "cards":
                start = time.perf_counter()
                for i in range(60):
                    ui.add_card(f"Retained {i}", sections)
                qt.processEvents()
                creation_ms = (time.perf_counter() - start) * 1000
            if "active" in case:
                # Event-controlled fake work: no provider or filesystem operation.
                ui.start_job("prepare", lambda token, barrier=release: barrier.wait(20))
            QTest.qWait(100)
            ticks.clear()
            cpu = time.process_time()
            QTest.qWait(1000)
            idle_cpu_ms = (time.process_time() - cpu) * 1000
            idle_ticks = len(ticks)
            samples = []
            for i in range(80):
                start = time.perf_counter()
                window.resize(1450 + (i % 2) * 120, 850 + (i % 3) * 20)
                window.move(10 + i % 2, 10)
                if dock is not None and dock.isFloating():
                    dock.resize(480 + (i % 2) * 60, 720 + (i % 3) * 20)
                qt.processEvents()
                samples.append((time.perf_counter() - start) * 1000)
            observations.append(dict(
                case=case, idle_poll_ticks=idle_ticks, idle_cpu_ms=round(idle_cpu_ms, 2),
                resize_median_ms=round(statistics.median(samples), 2),
                resize_p95_ms=round(sorted(samples)[75], 2),
                card_creation_ms=None if creation_ms is None else round(creation_ms, 2),
                editors=len(ui.findChildren(QPlainTextEdit)), widgets=len(ui.findChildren(QWidget)),
                resize_samples_ms=samples,
            ))
        print("UX1_PERFORMANCE=" + json.dumps(dict(
            platform=platform.platform(), python=platform.python_version(), qt=__version__,
            actual_qpa=qt.platformName(), dpi=window.logicalDpiY(), dpr=window.devicePixelRatioF(),
            theme=window.property("workbench_theme_name"),
            workload="offscreen; 1s idle; 80 move/resize event drains; 60 x 8 x 8050-char sections",
            observations=observations,
        )))
        assert not calls
    finally:
        ui.cancel()
        release.set()
        window.close()


def test_transcript_workload(qt, tmp_path, monkeypatch):  # noqa: F811
    """Additional visible transcript workload; never replaces the 60-card baseline."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QWidget
    from test_workbench_llm_chat import memory_bytes
    from test_workbench_llm_ux1 import workbench

    from gui.pyxcybsim_workbench.widgets.assistant_transcript import MAX_ROWS
    window, _, calls = workbench(tmp_path, monkeypatch)
    started = time.perf_counter()
    window.show()
    window._toggle_assistant(True)
    until(qt, lambda: not window.property('project_tree_refresh_running'))
    cold_ms = (time.perf_counter() - started) * 1000
    ui = window._llm_assist_panel.execution
    view = ui.session
    text = '\n'.join('bounded historical text\n' * 350 for _ in range(8))
    before = memory_bytes()
    started = time.perf_counter()
    for i in range(60):
        view.append_turn(str(i), 'assistant', text)
    until(qt, lambda: bool(view.rows) and view.job is None and not view.layout_timer.isActive())
    append_ms = (time.perf_counter() - started) * 1000
    reports = []
    release = threading.Event()
    try:
        for floating in (False, True):
            dock = window._assistant_dock
            dock.setFloating(floating)
            QTest.qWait(100)
            samples, keyboard, cancellation = [], [], []
            for i in range(80):
                started = time.perf_counter()
                window.resize(1450 + i % 2 * 120, 850 + i % 3 * 20)
                window.move(10 + i % 2, 10)
                if floating:
                    dock.resize(480 + i % 2 * 60, 720 + i % 3 * 20)
                qt.processEvents()
                samples.append((time.perf_counter() - started) * 1000)
                started = time.perf_counter()
                QTest.keyClick(view, Qt.Key.Key_PageUp if i % 2 else Qt.Key.Key_PageDown)
                qt.processEvents()
                keyboard.append((time.perf_counter() - started) * 1000)
                assert len(view.pool) <= MAX_ROWS
            for _ in range(20):
                release = threading.Event()
                ui.start_job('prepare', lambda token, event=release: event.wait(5))
                started = time.perf_counter()
                ui.cancel_button.click()
                qt.processEvents()
                cancellation.append((time.perf_counter() - started) * 1000)
                release.set()
                assert not ui.timer.isActive() and not ui.activity_timer.isActive()
            reports.append(dict(floating=floating, resize_samples_ms=samples,
                keyboard_dispatch_ms=keyboard, cancel_dispatch_ms=cancellation,
                resize_p95_ms=sorted(samples)[75], keyboard_p95_ms=sorted(keyboard)[75],
                cancel_p95_ms=sorted(cancellation)[18], documents=len(view.pool),
                widgets=len(view.findChildren(QWidget)), cache=len(view.cache),
                viewport=[view.viewport().width(), view.viewport().height()]))
            assert sorted(samples)[75] < 50
            assert sorted(keyboard)[75] < 100 and sorted(cancellation)[18] < 100
        print('RDX1_TRANSCRIPT_PERFORMANCE=' + json.dumps(dict(
            qpa=qt.platformName(), dpi=view.logicalDpiY(), dpr=view.devicePixelRatioF(),
            theme=view.style_key(), cold_show_ms=cold_ms, append_ms=append_ms,
            memory_before=before, memory_after=memory_bytes(), turns=60,
            original_chars_per_turn=len(text), observations=reports)))
        assert not calls
    finally:
        release.set()
        ui.cancel()
        window.close()


def test_secondary_navigation_performance(qt, tmp_path, monkeypatch):  # noqa: F811
    """Additive native/offscreen navigation samples; retain the original workloads."""
    from PySide6.QtCore import qVersion
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QWidget
    from test_workbench_llm_chat import memory_bytes
    from test_workbench_llm_ux1 import workbench

    from gui.pyxcybsim_workbench.widgets.assistant_transcript import MAX_ROWS

    window, _, calls = workbench(tmp_path, monkeypatch)
    window.show()
    window._toggle_assistant(True)
    ui = window._llm_assist_panel.execution
    until(qt, lambda: not window.property("project_tree_refresh_running"))
    for i in range(1000):
        ui.session.append_turn(str(i), "assistant", "Synthetic bounded navigation text")
    until(qt, lambda: bool(ui.session.rows) and ui.session.job is None and not ui.session.layout_timer.isActive())
    reports = []
    memory_before = memory_bytes()
    try:
        for floating in (False, True):
            window._assistant_dock.setFloating(floating)
            QTest.qWait(100)
            samples = []
            for i in range(80):
                started = time.perf_counter()
                ui.navigate((1, 2, 3, 5, 6)[i % 5])
                qt.processEvents()
                ui.navigate(0)
                qt.processEvents()
                samples.append((time.perf_counter() - started) * 1000)
            until(qt, lambda: ui.session.job is None and not ui.session.layout_timer.isActive())
            counts = []
            for _ in range(10):
                ui.navigate(1)
                ui.navigate(0)
                qt.processEvents()
                counts.append(len(ui.findChildren(QWidget)))
            assert len(set(counts)) == 1
            assert len(ui.session.pool) <= MAX_ROWS and not ui.timer.isActive()
            assert sorted(samples)[75] < 100
            reports.append(dict(floating=floating, n=len(samples), median_ms=statistics.median(samples),
                p95_ms=sorted(samples)[75], samples_ms=samples, widgets=counts[-1],
                documents=len(ui.session.pool), cache=len(ui.session.cache),
                viewport=ui.session.viewport().size().toTuple(), window=window.size().toTuple(),
                idle_execution_polling=ui.timer.isActive()))
        print("RDX3_NAVIGATION_PERFORMANCE=" + json.dumps(dict(qpa=qt.platformName(), qt=qVersion(),
            python=platform.python_version(), dpi=ui.logicalDpiX(), dpr=ui.devicePixelRatioF(),
            theme=window.property("workbench_theme_name"), memory_before=memory_before,
            memory_after=memory_bytes(), turns=1000, observations=reports)))
        assert not calls
    finally:
        window.close()

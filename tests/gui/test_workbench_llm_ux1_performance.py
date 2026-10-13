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
            ))
        print("UX1_PERFORMANCE=" + json.dumps(dict(
            platform=platform.platform(), python=platform.python_version(), qt=__version__,
            workload="offscreen; 1s idle; 80 move/resize event drains; 60 x 8 x 8050-char sections",
            observations=observations,
        )))
        assert not calls
    finally:
        ui.cancel()
        release.set()
        window.close()

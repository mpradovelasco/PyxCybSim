"""Bounded native Windows resize workload; synthetic state and no provider I/O.

Invoke through run_monitored.py. Identical data/geometry/repetitions qualify only
this host/workload, not physical drag latency or universal DPI/resource behavior.
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import platform
import statistics
import sys
import tempfile
import time
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch


def distribution(values):
    ordered = sorted(values)
    return dict(n=len(values), p50=statistics.median(values) if values else 0,
        p95=ordered[min(len(ordered) - 1, int(len(ordered) * .95))] if values else 0,
        maximum=max(values, default=0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--instrument", action="store_true")
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--placements", nargs="+", choices=("closed", "docked", "floating", "dock-width"),
        default=("closed", "docked", "floating"))
    parser.add_argument("--workloads", nargs="+", choices=("empty", "short", "many-math", "review", "history"),
        default=("empty", "short", "many-math", "review", "history"))
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("Native Windows required")
    os.environ["QT_QPA_PLATFORM"] = "windows"
    import PySide6
    from _qt_settings import native_settings_snapshot
    from PySide6.QtCore import QEvent, QSettings, Qt, QTimer
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QPlainTextEdit, QWidget

    from core.llm import contracts as c
    from core.llm.assistance import AssistanceService
    from core.llm.providers.base import capabilities
    from core.llm.state import HistoryTurn, StateLocations, StateStore
    from gui.pyxcybsim_workbench import main_window
    from gui.pyxcybsim_workbench.services.llm_assist_service import WorkbenchAssistance
    from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
    from gui.pyxcybsim_workbench.widgets import (
        assistant_context,
        assistant_sessions,
        assistant_transcript,
    )

    class MeasuredApplication(QApplication):
        measured = False
        event_times = defaultdict(list)

        def notify(self, receiver, event):
            if self.measured and event.type() in (QEvent.Type.Resize, QEvent.Type.LayoutRequest):
                key = type(receiver).__name__ + ":" + event.type().name
                started = time.perf_counter()
                try:
                    return super().notify(receiver, event)
                finally:
                    self.event_times[key].append((time.perf_counter() - started) * 1000)
            return super().notify(receiver, event)

    app = MeasuredApplication(["PyxCybSim bounded resize diagnosis"])
    assert app.platformName() == "windows"
    snapshot = native_settings_snapshot()
    report = dict(python=sys.executable, platform=platform.platform(), qt=PySide6.__version__,
        qpa=app.platformName(), instrumented=args.instrument, steps=args.steps, repeats=args.repeats,
        workload="ux2s1-resize-v1-80-turns", files={}, scenarios=[])
    for module in (main_window, assistant_context, assistant_sessions, assistant_transcript):
        path = Path(inspect.getfile(module))
        report["files"][str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    watched = {"relayout", "bind", "fit_summary", "refresh_session_selector", "resizeEvent",
        "rebuild_offsets", "style_key", "populate_answer_browser", "set_view", "render_answer", "finish_resize_layout"}
    counts, durations, active = Counter(), defaultdict(float), {}

    def profile_call(frame, event, arg):
        name = frame.f_code.co_name
        if name in watched and "pyxcybsim_workbench" in frame.f_code.co_filename:
            if event == "call":
                counts[name] += 1
                active[id(frame)] = time.perf_counter()
            elif event == "return" and id(frame) in active:
                durations[name] += (time.perf_counter() - active.pop(id(frame))) * 1000

    calls = []
    def denied(route):
        calls.append(True)
        raise AssertionError("Resize diagnosis cannot construct a provider")

    with tempfile.TemporaryDirectory(prefix="pyxcybsim-resize-") as temporary:
        root = Path(temporary)
        project = root / "project"
        project.mkdir()
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(root / "qt"))
        state = StateStore(StateLocations.resolve(user_root=root / "user", project_root=project,
            installation_root=root / "install"))
        route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("local", "1", "chat/completions"),
            c.RuntimeIdentity("fake-local", "1", "http://127.0.0.1:8080", c.Locality.LOCAL, "fixture", True),
            c.ModelIdentity("fixture"), capabilities("local"))
        state.put(c.ResolvedProfile("fixture", "1", c.ProfileKind.LOCAL, route, None))
        settings = state.read(c.StateOwner.USER)
        settings["defaults"]["profile"] = "fixture"
        state.save(c.StateOwner.USER, settings)
        service = AssistanceService(state=state, route_factory=denied)
        adapter = WorkbenchAssistance(service)
        with (patch.object(main_window, "_layout_settings", lambda: QSettings(str(root / "layout.ini"), QSettings.Format.IniFormat)),
              patch("gui.pyxcybsim_workbench.services.llm_assist_service.create_assistance_service", lambda _: service)):
            window = main_window.create_main_window(project_root=project)
            window.resize(1200, 900)
            window.show()
            gaps = []
            last_tick = time.perf_counter()
            def heartbeat():
                nonlocal last_tick
                now = time.perf_counter()
                gaps.append((now - last_tick) * 1000)
                last_tick = now
            timer = QTimer()
            timer.setInterval(5)
            timer.timeout.connect(heartbeat)
            try:
                for theme in ("light", "dark"):
                    window.findChild(QAction, "action_theme_" + theme).trigger()
                    for placement, workload in [(p, w) for p in args.placements
                            for w in (("empty",) if p == "closed" else ("short", "many-math", "review", "history"))
                            if w in args.workloads]:
                        if placement == "dock-width":
                            window.resize(1800, 900)
                        window._toggle_assistant(placement != "closed")
                        ui = window._llm_assist_panel.execution if hasattr(window, "_llm_assist_panel") else None
                        dock = window._assistant_dock
                        if placement != "closed":
                            dock.setFloating(placement == "floating")
                            dock.resize(560, 850)
                            window.resizeDocks([dock], [560], Qt.Orientation.Horizontal)
                            ui.session.clear()
                            turns = []
                            total = 2 if workload == "short" else 80
                            for index in range(total):
                                text = ("Synthetic message with scientific discussion. " * 22
                                    + r"\(x^2+\alpha\) and \(\begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}\)"
                                    if index % 2 else "Synthetic question " + str(index))
                                turns.append(HistoryTurn(f"turn-{index}", f"request-{index // 2}",
                                    "user" if index % 2 == 0 else "assistant", text, "completed"))
                                ui.session.append_turn(str(index), turns[-1].role, text)
                            ui.conversation = replace(ui.conversation, turns=tuple(turns))
                            ui.update_context_status()
                            ui.navigate(0)
                            if workload == "review":
                                prepared = adapter.prepare(LlmQuestionInput("Synthetic pending question", conversation=ui.conversation))
                                ui.prepared = prepared
                                ui.preview.setPlainText(adapter.preview_text(prepared))
                                ui.result.setPlainText("Previous synthetic result\n" * 200)
                                ui.update_secondary_actions()
                                ui.navigate(2)
                            elif workload == "history":
                                ui.navigate(5)  # Context/History selection presentation, no disk inventory worker.
                            QTest.qWait(250)
                            deadline = time.monotonic() + 20
                            while ui.session.job is not None or ui.session.layout_timer.isActive():
                                if time.monotonic() > deadline:
                                    raise RuntimeError("Transcript did not settle before resize measurement")
                                QTest.qWait(10)
                        QTest.qWait(100)
                        counts.clear()
                        durations.clear()
                        gaps.clear()
                        app.event_times.clear()
                        latencies = []
                        widgets_before = len(window.findChildren(QWidget))
                        docs_before = len(window.findChildren(QPlainTextEdit))
                        last_tick = time.perf_counter()
                        timer.start()
                        app.measured = True
                        if args.instrument:
                            sys.setprofile(profile_call)
                        target = dock if placement in ("floating", "dock-width") else window
                        base_width = (480 if target is dock else
                            max(1300, window.minimumWidth() + 20, window.minimumSizeHint().width() + 20))
                        for _ in range(args.repeats):
                            for step in range(args.steps):
                                fraction = (step if step < args.steps // 2 else args.steps - step) / (args.steps // 2)
                                width = int(base_width + 220 * fraction)
                                started = time.perf_counter()
                                if placement == "dock-width":
                                    window.resizeDocks([dock], [width], Qt.Orientation.Horizontal)
                                else:
                                    target.resize(width, 850 if target is dock else 900)
                                app.processEvents()
                                latencies.append((time.perf_counter() - started) * 1000)
                                QTest.qWait(8)
                        # Include the delayed final text-control layout in the
                        # heartbeat/call evidence, not just the drag's fast path.
                        QTest.qWait(80)
                        sys.setprofile(None)
                        app.measured = False
                        timer.stop()
                        item = dict(theme=theme, placement=placement, workload=workload,
                            geometry=tuple((target.width(), target.height())), dpr=target.devicePixelRatioF(),
                            latency_ms=distribution(latencies), heartbeat_gap_ms=distribution(gaps),
                            event_ms={key: distribution(value) for key, value in app.event_times.items()},
                            python_calls=dict(counts), python_inclusive_ms=dict(durations),
                            widgets_delta=len(window.findChildren(QWidget)) - widgets_before,
                            plain_editors_delta=len(window.findChildren(QPlainTextEdit)) - docs_before)
                        if ui and workload == "review":
                            item["audit_resize_settled"] = not ui.preview._resize_layout_timer.isActive() if hasattr(ui.preview, "_resize_layout_timer") else True
                            assert item["audit_resize_settled"]
                        report["scenarios"].append(item)
                        print(json.dumps(item), flush=True)
                        if ui:
                            ui.prepared = None
                            ui.invalidate()
                assert not calls
            finally:
                sys.setprofile(None)
                window.close()
                app.processEvents()
        report["qsettings_unchanged"] = snapshot == native_settings_snapshot()
        assert report["qsettings_unchanged"]
        report["provider_calls"] = len(calls)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("REPORT=" + str(args.output), flush=True)


if __name__ == "__main__":
    main()

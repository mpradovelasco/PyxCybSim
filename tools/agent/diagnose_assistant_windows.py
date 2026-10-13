"""Bounded native Windows Assistant ownership/activation probe; no provider I/O.

Run through run_monitored.py. Settings and project/state live in a temporary
directory. This deliberately displays and activates only its own Workbench.
It queries internalWinId(), never winId(), so observation does not create HWNDs.
--check asserts native ownership and programmatic activation/order, not physical
mouse clicks. An interactive desktop is required; author click acceptance remains
separate. No native ownership, style or z-order setters are used.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import inspect
import json
import os
import sys
import tempfile
from ctypes import wintypes
from pathlib import Path
from unittest.mock import patch


class Windows:
    def __init__(self):
        self.api = ctypes.WinDLL("user32", use_last_error=True)
        self.api.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
        self.api.GetWindow.restype = wintypes.HWND
        self.api.GetForegroundWindow.restype = wintypes.HWND
        self.api.GetTopWindow.argtypes = [wintypes.HWND]
        self.api.GetTopWindow.restype = wintypes.HWND
        self.api.SetForegroundWindow.argtypes = [wintypes.HWND]
        self.api.SetForegroundWindow.restype = wintypes.BOOL
        self.long = self.api.GetWindowLongPtrW
        self.long.argtypes = [wintypes.HWND, ctypes.c_int]
        self.long.restype = ctypes.c_ssize_t

    def window(self, hwnd):
        if not hwnd:
            return None
        style, extended = self.long(hwnd, -16), self.long(hwnd, -20)
        return dict(hwnd=hwnd, owner=self.api.GetWindow(hwnd, 4) or 0,
                    style=hex(style), exstyle=hex(extended), topmost=bool(extended & 8))

    def order(self, handles):
        result = []
        hwnd = self.api.GetTopWindow(None)
        for _ in range(1000):
            if not hwnd:
                break
            if hwnd in handles:
                result.append(handles[hwnd])
            hwnd = self.api.GetWindow(hwnd, 2)  # GW_HWNDNEXT, front to back.
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--probe-reset", action="store_true",
                      help="After baseline stages, test a public Qt transient-parent reset.")
    mode.add_argument("--probe-reshow", action="store_true",
                      help="Test clearing the transient parent before showing, via public Qt APIs.")
    mode.add_argument("--check", action="store_true",
                      help="Fail on native owner/topmost/activation/order/closure regressions.")
    parser.add_argument("--start-floating", choices=("visible", "hidden"),
                        help="Restore floating state at Workbench creation from isolated settings.")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("This probe requires native Windows.")
    os.environ["QT_QPA_PLATFORM"] = "windows"
    import PySide6
    from PySide6.QtCore import QEvent, QObject, QSettings, Qt
    from PySide6.QtTest import QTest

    from core.llm.assistance import AssistanceService
    from core.llm.state import StateLocations, StateStore
    from gui.pyxcybsim_workbench import main_window
    from gui.pyxcybsim_workbench.app import create_application
    from gui.pyxcybsim_workbench.widgets import assistant_dock

    native = Windows()
    calls = []

    def blocked_provider(route):
        calls.append(str(route))
        raise AssertionError("Native window diagnosis must not contact providers")

    def emit(value):
        print(json.dumps(value, sort_keys=True), flush=True)

    for module in (main_window, assistant_dock):
        source = Path(inspect.getfile(module)).resolve()
        emit(dict(source=str(source), sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
    emit(dict(python=sys.executable, qt=PySide6.__version__, pid=os.getpid(),
              handle_observation="QWidget.internalWinId; does not create native handles"))
    with tempfile.TemporaryDirectory(prefix="pyxcybsim-native-zorder-") as temporary:
        root = Path(temporary)
        project = root / "project"
        project.mkdir()
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(root / "qt"))
        service = AssistanceService(state=StateStore(StateLocations.resolve(
            user_root=root / "user", project_root=project, installation_root=root / "install")),
            route_factory=blocked_provider)
        app = create_application(["Assistant native z-order diagnostic"])
        if app.platformName() != "windows":
            raise RuntimeError("Native Windows platform was not selected")
        if args.start_floating:
            settings = QSettings(str(root / "layout.ini"), QSettings.Format.IniFormat)
            for key, value in (("version", "1"), ("floating", True),
                               ("visible", args.start_floating == "visible")):
                settings.setValue("main_window/assistant_v1/" + key, value)
            settings.sync()
        with (patch.object(main_window, "_layout_settings", lambda: QSettings(
                str(root / "layout.ini"), QSettings.Format.IniFormat)),
              patch("gui.pyxcybsim_workbench.services.llm_assist_service.create_assistance_service",
                    lambda _: service)):
            window = main_window.create_main_window(project_root=project)
            dock = window._assistant_dock
            stage = "created"

            def snapshot(reason):
                main_id, dock_id = int(window.internalWinId()), int(dock.internalWinId())
                handle = dock.windowHandle()
                transient = handle.transientParent() if handle else None
                parents = []
                parent = dock.parentWidget()
                while parent is not None:
                    parents.append(parent.objectName() or type(parent).__name__)
                    parent = parent.parentWidget()
                state = dict(stage=stage, reason=reason, floating=dock.isFloating(),
                          visible=dock.isVisible(), qt_flags=hex(int(dock.windowFlags())),
                          qwindow_flags=hex(int(handle.flags())) if handle else None,
                          qt_transient=transient.objectName() if transient else None,
                          parents=parents, main=native.window(main_id), dock=native.window(dock_id),
                          foreground=native.api.GetForegroundWindow() or 0,
                          front_to_back=native.order({main_id: "main", dock_id: "assistant"}))
                emit(state)
                return state

            def check_floating():
                if not args.check:
                    return
                state = snapshot("check_native_floating")
                assert state["dock"] and state["dock"]["owner"] == 0, state
                assert not state["dock"]["topmost"], state
                assert dock.windowType() == Qt.WindowType.Window
                assert dock.windowHandle().transientParent() is None
                assert dock.parentWidget() is window and dock.isFloating() and dock.isVisible()

            def activate(label, target):
                accepted = native.api.SetForegroundWindow(int(target.internalWinId()))
                QTest.qWait(200)
                state = snapshot(f"SetForegroundWindow accepted={bool(accepted)}")
                if args.check:
                    assert accepted and state["foreground"] == int(target.internalWinId()), state
                    assert state["front_to_back"][0] == label, state
                    check_floating()

            class Watch(QObject):
                def eventFilter(self, obj, event):  # noqa: N802
                    if event.type() in {QEvent.Type.Show, QEvent.Type.Hide, QEvent.Type.WinIdChange,
                                        QEvent.Type.ParentChange, QEvent.Type.WindowActivate,
                                        QEvent.Type.WindowDeactivate}:
                        snapshot(event.type().name)
                    return False

            watch = Watch(window)
            dock.installEventFilter(watch)
            try:
                snapshot("initial")
                window.setGeometry(80, 80, 1100, 780)
                window.show()
                QTest.qWait(150)
                if args.start_floating == "hidden":
                    assert dock.isHidden() and dock.widget() is None
                stage = "first_shown"
                window._toggle_assistant(True)
                QTest.qWait(150)
                snapshot("after_events")
                panel = dock.widget()
                if dock.isFloating():
                    check_floating()
                    stage = "activate_main_restored"
                    activate("main", window)
                    dock.setFloating(False)
                for cycle in (1, 2):
                    stage = f"detach_{cycle}"
                    dock.setFloating(True)
                    snapshot("synchronous_return")
                    dock.setGeometry(380, 200, 520, 700)
                    QTest.qWait(250)
                    snapshot("after_events")
                    check_floating()
                    for label, target in (("main", window), ("assistant", dock), ("main", window)):
                        stage = f"activate_{label}_{cycle}"
                        activate(label, target)
                    if args.probe_reset:
                        stage = f"probe_reset_{cycle}"
                        handle = dock.windowHandle()
                        handle.setTransientParent(window.windowHandle())
                        snapshot("set_main")
                        handle.setTransientParent(None)
                        snapshot("set_none")
                        QTest.qWait(150)
                        native.api.SetForegroundWindow(int(window.internalWinId()))
                        QTest.qWait(200)
                        snapshot("main_activation_after_reset")
                    if args.probe_reshow:
                        stage = f"probe_reshow_{cycle}"
                        dock.hide()
                        dock.windowHandle().setTransientParent(None)
                        snapshot("cleared_before_show")
                        dock.show()
                        QTest.qWait(150)
                        snapshot("after_show")
                        native.api.SetForegroundWindow(int(window.internalWinId()))
                        QTest.qWait(200)
                        snapshot("main_activation_after_show")
                    assert dock.widget() is panel and not calls
                    stage = f"redock_{cycle}"
                    dock.setFloating(False)
                    QTest.qWait(150)
                    snapshot("after_events")
                    assert not dock.isWindow() and dock.parentWidget() is window
                stage = "floating_reshow_and_drag_flags"
                dock.setFloating(True)
                dock.hide()
                dock.show()
                QTest.qWait(150)
                check_floating()
                dock.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.WindowTitleHint)
                dock.show()
                QTest.qWait(150)
                check_floating()
                activate("main", window)
                activate("assistant", dock)
                stage = "close_floating"
                window.close()
                QTest.qWait(150)
                snapshot("after_events")
                assert not window.isVisible() and not dock.isVisible()
                emit(dict(provider_calls=len(calls), single_panel=dock.widget() is panel))
            finally:
                dock.removeEventFilter(watch)
                window.close()
                QTest.qWait(100)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

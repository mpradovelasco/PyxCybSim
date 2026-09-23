"""On-demand external-runtime availability in the Workbench window (follow-up #2).

Every probe here is a fake: these tests assert when the Workbench probes and how
it presents the answer, never whether this machine has OpenModelica or R.
"""

import sys
import threading
from collections.abc import Callable
from pathlib import Path

import pytest

from core.runtime_detection import R_STATE_FULL, R_STATE_RUNTIME_WITHOUT_BRIDGE
from gui.pyxcybsim_workbench import WorkbenchSettings, app
from gui.pyxcybsim_workbench.services import external_runtime_service as service

pytestmark = pytest.mark.sandbox


# --- Harness ---------------------------------------------------------------------


def _prepare_qt_offscreen(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    if not app.is_qt_available():
        pytest.skip("PySide6 is not available in this environment")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings

    settings_root = tmp_path / "qt-settings"
    settings_root.mkdir()
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(settings_root))
    # QSettings(organization, application) ignores setDefaultFormat; pin the
    # window's session store so no real per-user state leaks into the test.
    from gui.pyxcybsim_workbench import main_window

    ini = str(settings_root / "workbench_session.ini")
    monkeypatch.setattr(
        main_window,
        "_layout_settings",
        lambda: QSettings(ini, QSettings.Format.IniFormat),
    )
    app.create_application(["test"])


def _process_qt_until(predicate: Callable[[], bool], *, timeout_ms: int = 5000) -> bool:
    from PySide6.QtCore import QCoreApplication, QElapsedTimer, QThread

    timer = QElapsedTimer()
    timer.start()
    while timer.elapsed() < timeout_ms:
        QCoreApplication.processEvents()
        if predicate():
            return True
        QThread.msleep(10)
    QCoreApplication.processEvents()
    return bool(predicate())


class FakeProbe:
    """Counts calls; optionally holds each call until released, or raises."""

    def __init__(self, report: object = None, *, hold: bool = False, error: str = "") -> None:
        self.report = report if report is not None else _report()
        self.calls = 0
        self.error = error
        self._gate = threading.Event()
        if not hold:
            self._gate.set()

    def release(self) -> None:
        self._gate.set()

    def __call__(self) -> object:
        self.calls += 1
        assert self._gate.wait(10), "fake probe was never released"
        if self.error:
            raise RuntimeError(self.error)
        return self.report


def _report(r_state: str = R_STATE_RUNTIME_WITHOUT_BRIDGE) -> service.ExternalRuntimeReport:
    items = (
        service.RuntimeAvailability(
            key="modelica",
            label="OpenModelica toolchain",
            available=False,
            detail="modelica:omc: omc not found on PATH",
            remediation="Install the OpenModelica toolchain. See INSTALL-TOOLCHAINS.md.",
        ),
        service.RuntimeAvailability(key="fmu", label="FMI runtime (FMPy)", available=True, detail="0.3.20"),
        service.RuntimeAvailability(
            key="r",
            label="R bridge (optional component not installed)",
            available=r_state == R_STATE_FULL,
            detail="rscript=C:/R/Rscript.exe",
            remediation="" if r_state == R_STATE_FULL else service.RPY2_POST_INSTALL_HINT,
            r_state=r_state,
        ),
        service.RuntimeAvailability(key="pknca", label="PKNCA R package", available=True, detail="0.12.1"),
    )
    return service.ExternalRuntimeReport(probed=True, items=items)


def _window(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, probe: FakeProbe) -> object:
    _prepare_qt_offscreen(monkeypatch, tmp_path)
    monkeypatch.setattr(service, "probe_external_runtimes", probe)
    (tmp_path / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    window = app.create_workbench_window(settings=WorkbenchSettings.create(), project_root=tmp_path)
    return window


def _set_mode(window: object, mode: str) -> None:
    from PySide6.QtWidgets import QComboBox

    window.findChild(QComboBox, "workbench_mode_selector").setCurrentText(mode)
    assert window.property("active_workbench_mode") == mode


def _preflight_action(window: object):
    from PySide6.QtGui import QAction

    return window.findChild(QAction, "action_preflight_modelica_fmu")


def _idle(window: object) -> bool:
    return _process_qt_until(lambda: window.property("external_runtime_probe_running") is False)


def _dialog_text(dialog: object) -> str:
    from PySide6.QtWidgets import QTextBrowser

    return dialog.findChild(QTextBrowser, "external_runtime_text").toPlainText()


def _refresh_button(dialog: object):
    from PySide6.QtWidgets import QPushButton

    return dialog.findChild(QPushButton, "external_runtime_refresh")


# --- Laziness: nothing probes without an explicit request ---------------------------


def test_startup_mode_switches_and_tree_refresh_never_probe(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    probe = FakeProbe()
    window = _window(monkeypatch, tmp_path, probe)
    try:
        assert probe.calls == 0  # window creation installed every action
        _set_mode(window, "advanced")
        _set_mode(window, "standard")
        _set_mode(window, "advanced")
        window._refresh_project_tree(full_rescan=False)
        _process_qt_until(lambda: window.property("project_tree_refresh_running") is False)

        assert probe.calls == 0
        assert not window.property("external_runtime_probe_count")
    finally:
        window.close()


# --- Mode policy -----------------------------------------------------------------------


def test_preflight_is_an_enabled_advanced_only_action(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    probe = FakeProbe()
    window = _window(monkeypatch, tmp_path, probe)
    try:
        action = _preflight_action(window)
        assert action is not None
        assert action.text() == "Preflight Modelica/FMU"
        assert "R" in action.toolTip() and "PKNCA" in action.toolTip()

        # Qt reports a hidden action as disabled too, so Standard hides and disables it.
        _set_mode(window, "standard")
        assert not action.isVisible() and not action.isEnabled()
        _set_mode(window, "advanced")
        assert action.isVisible() and action.isEnabled()  # no longer a disabled placeholder
        _set_mode(window, "standard")
        assert not action.isVisible()
        assert probe.calls == 0
    finally:
        window.close()


def test_triggering_the_action_opens_the_dialog_and_probes_once(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    probe = FakeProbe()
    window = _window(monkeypatch, tmp_path, probe)  # skips first when Qt is absent
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    try:
        _set_mode(window, "advanced")
        seen: dict[str, object] = {}
        attempts = {"left": 300}

        def close_dialog() -> None:
            modal = QApplication.activeModalWidget()
            if modal is not None and modal.objectName() == "workbench_external_runtime_dialog":
                _idle(window)
                seen["text"] = _dialog_text(modal)
                modal.reject()
            elif attempts["left"] > 0:
                attempts["left"] -= 1
                QTimer.singleShot(10, close_dialog)

        QTimer.singleShot(0, close_dialog)
        _preflight_action(window).trigger()

        assert probe.calls == 1
        assert "OpenModelica toolchain" in str(seen["text"])
    finally:
        window.close()


# --- Background execution, cache and refresh -------------------------------------------


def test_probe_runs_in_the_background_and_the_gui_stays_responsive(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    probe = FakeProbe(hold=True)
    window = _window(monkeypatch, tmp_path, probe)  # skips first when Qt is absent
    from PySide6.QtCore import QTimer

    from gui.pyxcybsim_workbench.main_window import (
        _create_external_runtime_dialog,
        _start_external_runtime_probe,
    )

    dialog = _create_external_runtime_dialog(window)
    try:
        assert _process_qt_until(lambda: probe.calls == 1)
        assert window.property("external_runtime_probe_running") is True
        assert "Checking" in _dialog_text(dialog)
        assert not _refresh_button(dialog).isEnabled()

        ticks = {"n": 0}
        timer = QTimer()
        timer.timeout.connect(lambda: ticks.__setitem__("n", ticks["n"] + 1))
        timer.start(5)
        assert _process_qt_until(lambda: ticks["n"] >= 5, timeout_ms=2000)  # event loop alive
        timer.stop()

        assert _start_external_runtime_probe(window) is False  # no second worker
        assert probe.calls == 1

        probe.release()
        assert _idle(window)
        assert _refresh_button(dialog).isEnabled()
        text = _dialog_text(dialog)
        assert "✗ Not available" in text
        assert "○ Optional component not installed" in text
        assert "INSTALL-TOOLCHAINS.md" in text
    finally:
        probe.release()
        dialog.reject()
        window.close()


def test_results_are_cached_for_the_session_and_refresh_probes_again(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from gui.pyxcybsim_workbench.main_window import _create_external_runtime_dialog

    probe = FakeProbe()
    window = _window(monkeypatch, tmp_path, probe)
    try:
        first = _create_external_runtime_dialog(window)
        assert _idle(window)
        first.reject()
        assert probe.calls == 1

        second = _create_external_runtime_dialog(window)
        _process_qt_until(lambda: False, timeout_ms=100)
        assert probe.calls == 1  # reopened from the cache
        assert "Checked at" in _dialog_text(second)

        _refresh_button(second).click()
        assert _idle(window)
        assert probe.calls == 2
        second.reject()
    finally:
        window.close()


def _record_async_errors(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Collect exceptions from Qt slots (sys.excepthook) and from worker threads."""

    errors: list[str] = []
    monkeypatch.setattr(sys, "excepthook", lambda *exc: errors.append(repr(exc[1])))
    monkeypatch.setattr(threading, "excepthook", lambda args: errors.append(repr(args.exc_value)))
    return errors


def _delete_now(obj: object) -> None:
    import shiboken6
    from PySide6.QtCore import QCoreApplication, QEvent

    obj.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    assert not shiboken6.isValid(obj), "object was not actually destroyed"


def _join_probe_threads(timeout: float = 10.0) -> None:
    for thread in threading.enumerate():
        if thread.name == "pyxcybsim-external-runtime-probe":
            thread.join(timeout)
            assert not thread.is_alive(), "probe thread did not finish"


def test_closing_the_dialog_mid_check_still_fills_the_window_cache(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Case 1: the dialog is destroyed while the probe runs."""

    probe = FakeProbe(hold=True)
    window = _window(monkeypatch, tmp_path, probe)  # skips first when Qt is absent
    from gui.pyxcybsim_workbench.main_window import (
        _create_external_runtime_dialog,
        _external_runtime_state,
    )

    errors = _record_async_errors(monkeypatch)
    try:
        dialog = _create_external_runtime_dialog(window)
        assert _process_qt_until(lambda: probe.calls == 1)
        dialog.reject()
        _delete_now(dialog)
        state = _external_runtime_state(window)
        assert state["listeners"] == []  # the destroyed dialog is no longer notified

        probe.release()
        _join_probe_threads()
        assert _idle(window)
        assert state["report"] is probe.report  # the session cache still updated
        assert state["running"] is False
        assert errors == []  # no deleted-QObject error, from any thread

        # A dialog opened afterwards reuses the cache and probes nothing.
        reopened = _create_external_runtime_dialog(window)
        assert probe.calls == 1
        assert "Checked at" in _dialog_text(reopened)
        reopened.reject()
    finally:
        probe.release()
        window.close()


def test_destroying_the_main_window_mid_check_is_safe(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Case 2, in process: the window (and the dialog) die while the probe runs.

    The late result must reach no slot: the receiver is a child of the window,
    so Qt drops the connection when the window is destroyed.
    """

    probe = FakeProbe(hold=True)
    window = _window(monkeypatch, tmp_path, probe)  # skips first when Qt is absent
    from gui.pyxcybsim_workbench.main_window import _create_external_runtime_dialog

    errors = _record_async_errors(monkeypatch)
    dialog = _create_external_runtime_dialog(window)
    assert _process_qt_until(lambda: probe.calls == 1)
    dialog.reject()
    window.close()
    _delete_now(window)

    probe.release()
    _join_probe_threads()
    _process_qt_until(lambda: False, timeout_ms=200)  # deliver any queued emission

    assert errors == []


_SHUTDOWN_SCRIPT = r"""
import os, sys, tempfile, time
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QCoreApplication, QEvent, QSettings
from gui.pyxcybsim_workbench import WorkbenchSettings, app, main_window
from gui.pyxcybsim_workbench.services import external_runtime_service as service

root = Path(tempfile.mkdtemp())
ini = str(root / "session.ini")
main_window._layout_settings = lambda: QSettings(ini, QSettings.Format.IniFormat)

def slow_probe():
    time.sleep(float(sys.argv[1]))
    return service.ExternalRuntimeReport(probed=True, items=())

service.probe_external_runtimes = slow_probe
qapp = app.create_application(["shutdown-test"])
(root / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
window = app.create_workbench_window(settings=WorkbenchSettings.create(), project_root=root)
dialog = main_window._create_external_runtime_dialog(window)
time.sleep(0.2)
assert window.property("external_runtime_probe_running") is True
window.close()
window.deleteLater()
QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
qapp.quit()
print("MAIN_DONE", flush=True)
"""


def test_quitting_the_workbench_mid_check_does_not_wait_for_the_probe(tmp_path: Path) -> None:
    """Case 2, real shutdown: a slow probe must not hold the process open or error."""

    import subprocess
    import time

    if not app.is_qt_available():
        pytest.skip("PySide6 is not available in this environment")
    probe_seconds = 20
    started = time.perf_counter()
    run = subprocess.run(
        [sys.executable, "-c", _SHUTDOWN_SCRIPT, str(probe_seconds)],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        timeout=90,
    )
    elapsed = time.perf_counter() - started

    assert run.returncode == 0, run.stderr[-2000:]
    assert "MAIN_DONE" in run.stdout
    assert elapsed < probe_seconds - 5, f"shutdown waited for the probe ({elapsed:.1f} s)"
    assert "Traceback" not in run.stderr
    assert "already deleted" not in run.stderr


# --- Failure presentation ------------------------------------------------------------------


def test_a_probe_that_raises_is_reported_as_check_failed_and_can_be_retried(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from gui.pyxcybsim_workbench.main_window import _create_external_runtime_dialog

    probe = FakeProbe(error="boom")
    window = _window(monkeypatch, tmp_path, probe)
    try:
        dialog = _create_external_runtime_dialog(window)
        assert _idle(window)
        text = _dialog_text(dialog)
        assert "! Could not be checked" in text
        assert "RuntimeError: boom" in text
        assert "✗ Not available" not in text  # a failed check is not absence

        probe.error = ""
        _refresh_button(dialog).click()
        assert _idle(window)
        assert probe.calls == 2
        assert "! Could not be checked" not in _dialog_text(dialog)
        dialog.reject()
    finally:
        window.close()


def test_full_r_bridge_is_shown_without_claiming_pknca(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from gui.pyxcybsim_workbench.main_window import _create_external_runtime_dialog

    probe = FakeProbe(_report(R_STATE_FULL))
    window = _window(monkeypatch, tmp_path, probe)
    try:
        dialog = _create_external_runtime_dialog(window)
        assert _idle(window)
        text = _dialog_text(dialog)
        assert "in-process bridge (rpy2) is installed" in text
        assert "does not check the PKNCA package" in text
        assert "PKNCA R package" in text
        dialog.reject()
    finally:
        window.close()

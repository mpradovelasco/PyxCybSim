"""Real Qt persistence must remain private through close, deletion and atexit."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tools.agent._qt_settings import native_settings_snapshot, private_layout_factory

pytestmark = pytest.mark.sandbox


@pytest.fixture
def qt():
    pytest.importorskip("PySide6")
    from gui.pyxcybsim_workbench.app import create_application

    return create_application(["settings-isolation"])


def test_explicit_org_app_constructor_remains_native_on_windows(tmp_path, qt):
    if sys.platform != "win32":
        pytest.skip("NativeFormat is the Windows registry on Windows")
    from PySide6.QtCore import QSettings

    before = native_settings_snapshot()
    previous = QSettings.defaultFormat()
    try:
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        # Read-only reproduction: no setValue, remove, clear or sync on this object.
        native = QSettings("PyxCybSim", "PyxCybSim Workbench")
        assert native.format() == QSettings.Format.NativeFormat
        assert native.fileName().startswith("\\HKEY_CURRENT_USER\\")
        del native
    finally:
        QSettings.setDefaultFormat(previous)
    assert native_settings_snapshot() == before


def test_real_ini_persistence_roundtrips_layout_session_and_binary(tmp_path, qt):
    from PySide6.QtCore import QByteArray, QSettings

    from gui.pyxcybsim_workbench import main_window

    before = native_settings_snapshot()
    first = main_window._layout_settings()
    target = Path(first.fileName()).resolve()
    assert target.is_relative_to(tmp_path.resolve())
    assert first.format() == QSettings.Format.IniFormat
    assert not first.fallbacksEnabled()
    values = {
        "main_window/layout_version": "private-roundtrip",
        "main_window/geometry": QByteArray(b"\x00\xfflayout"),
        "session/project_root": str(tmp_path),
        "session/experiment_documents": ["one.experimentspec", "two.ipynb"],
    }
    for key, value in values.items():
        first.setValue(key, value)
    first.sync()
    assert first.status() == QSettings.Status.NoError
    del first
    second = main_window._layout_settings()
    second.sync()
    assert target.is_file() and target.stat().st_size
    for key, value in values.items():
        assert second.value(key) == value
    assert native_settings_snapshot() == before


def test_window_close_and_restart_keep_real_layout_and_session_private(tmp_path, qt):
    from PySide6.QtCore import QCoreApplication, QEvent, QSettings, Qt
    from PySide6.QtWidgets import QComboBox

    from gui.pyxcybsim_workbench import main_window

    before = native_settings_snapshot()
    window = main_window.create_main_window(project_root=tmp_path)
    window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    window.show()
    selector = window.findChild(QComboBox, "workbench_mode_selector")
    selector.setCurrentText("advanced")
    qt.processEvents()
    assert window.close()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qt.processEvents()
    state = main_window._layout_settings()
    state.sync()
    assert state.status() == QSettings.Status.NoError
    assert state.value("session/project_root") == str(tmp_path)
    assert state.value("session/mode") == "advanced"
    assert state.value("main_window/geometry") is not None
    assert state.value("main_window/layout_version") == main_window._LAYOUT_VERSION
    restarted = main_window.create_main_window(project_root=tmp_path)
    restarted.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    restarted.show()
    qt.processEvents()
    assert restarted.property("layout_restored")
    assert restarted.property("active_workbench_mode") == "advanced"
    assert restarted.close()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qt.processEvents()
    assert native_settings_snapshot() == before


def test_nested_fixture_cleanup_restores_private_provider(tmp_path, qt, monkeypatch):
    from PySide6.QtCore import QSettings

    from gui.pyxcybsim_workbench import main_window

    before = native_settings_snapshot()
    provider = main_window._layout_settings
    with monkeypatch.context() as nested:
        nested.setattr(main_window, "_layout_settings", private_layout_factory(tmp_path / "nested.ini"))
        main_window._layout_settings().setValue("nested", "real-write")
    assert main_window._layout_settings is provider
    state = main_window._layout_settings()
    state.setValue("after_nested_cleanup", "still-private")
    state.sync()
    assert state.format() == QSettings.Format.IniFormat
    assert Path(state.fileName()).resolve().is_relative_to(tmp_path.resolve())
    assert native_settings_snapshot() == before


_CHILD = r"""
import atexit, sys
from pathlib import Path
from tools.agent._qt_settings import install_private_layout
root = Path(sys.argv[1])
factory = install_private_layout(root / "shutdown.ini")
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from gui.pyxcybsim_workbench import app, main_window
application = app.create_application(["private-shutdown"])
window = main_window.create_main_window(project_root=root)
window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
window.show()
application.processEvents()
assert window.close()
QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
application.processEvents()
def late_write():
    store = main_window._layout_settings()
    store.setValue("late/atexit", "persisted-after-teardown")
    store.sync()
atexit.register(late_write)
print("QPA=" + application.platformName())
"""


def test_entire_gui_process_including_atexit_preserves_native_keys(tmp_path, qt):
    from PySide6.QtCore import QSettings

    before = native_settings_snapshot()
    env = dict(os.environ, QT_QPA_PLATFORM=qt.platformName())
    run = subprocess.run(
        [sys.executable, "-c", _CHILD, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[2],
        env=env, capture_output=True, text=True, timeout=90, check=False,
    )
    after = native_settings_snapshot()
    assert after == before, "Native settings changed during GUI process or teardown"
    assert run.returncode == 0, run.stdout + run.stderr
    assert "QPA=" + qt.platformName() in run.stdout
    assert "Traceback" not in run.stderr and "already deleted" not in run.stderr
    store = QSettings(str(tmp_path / "shutdown.ini"), QSettings.Format.IniFormat)
    assert store.value("late/atexit") == "persisted-after-teardown"
    assert store.value("main_window/layout_version")
    assert store.value("session/project_root") == str(tmp_path)

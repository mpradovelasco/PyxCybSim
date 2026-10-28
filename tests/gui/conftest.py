"""Keep all GUI test layout/session writes away from native user settings."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from tools.agent._qt_settings import (
    install_private_layout,
    native_settings_snapshot,
    private_layout_factory,
    write_snapshot,
)


def pytest_configure(config):
    # Install before GUI module collection can retain aliases to the provider.
    base = config.getoption("basetemp")
    root = Path(base) if base else Path(tempfile.mkdtemp(prefix="pyxcybsim-gui-tests-"))
    root = root.resolve() / "qt-settings-isolation"
    config._pyxcybsim_qt_settings_root = root
    config._pyxcybsim_native_settings_before = native_settings_snapshot()
    install_private_layout(root / "late-teardown.ini")


@pytest.fixture(autouse=True)
def private_workbench_settings(monkeypatch, tmp_path):
    # Undo restores the session-private fallback, never the native provider.
    monkeypatch.setattr(
        "gui.pyxcybsim_workbench.main_window._layout_settings",
        private_layout_factory(tmp_path / "qt-settings" / "layout.ini"),
    )
    yield


def pytest_sessionfinish(session, exitstatus):
    root = session.config._pyxcybsim_qt_settings_root
    before = session.config._pyxcybsim_native_settings_before
    after = native_settings_snapshot()
    write_snapshot(root / "native-before.json", before)
    write_snapshot(root / "native-after.json", after)
    if before != after:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
        print("QT_SETTINGS_GUARD=FAIL: shared HKCU state changed; no restoration attempted")
    # Deliberately retain the private fallback until process exit, including atexit.

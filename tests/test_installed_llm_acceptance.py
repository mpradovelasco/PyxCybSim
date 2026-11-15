"""Checkout rehearsals of the acceptance harness, never product evidence."""
from __future__ import annotations

import importlib.util
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox


@pytest.fixture
def harness():
    path = Path(__file__).resolve().parents[1] / "packaging" / "installed_llm_acceptance.py"
    spec = importlib.util.spec_from_file_location("installed_llm_acceptance", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_guard_blocks_egress_and_nonrenderer_processes(harness, tmp_path):
    attempts = []
    launches = []
    command = ("-m", "gui.pyxcybsim_workbench.widgets.assistant_rendering", "--math-child")
    package_sid = "S-1-15-2-1-2-3-4-5-6-7"
    event = "pyxcybsim.assistant.math_worker"
    executable = str(tmp_path / ("PyxCybSim.Math." + "a" * 32) / "python" / "python.exe")
    harness.guard_operations(event, (executable, command, package_sid), attempts, launches)
    assert launches == [{"executable": executable, "package_sid": package_sid}]
    assert attempts == []
    with pytest.raises(RuntimeError, match="Unexpected transport or process"):
        harness.guard_operations(event, (sys.executable, command, package_sid), attempts, launches)
    with pytest.raises(RuntimeError, match="Unexpected transport or process"):
        argv = [sys.executable, "-I", "-B", *command]
        harness.guard_operations("subprocess.Popen", (sys.executable, argv, None, {}), attempts, launches)
    with pytest.raises(RuntimeError, match="Unexpected transport or process"):
        harness.guard_operations("socket.getaddrinfo", (), attempts, launches)
    assert attempts == [event, "subprocess.Popen", "socket.getaddrinfo"]


def test_rehearse_installed_assistant_workflow(harness, tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    pytest.importorskip("IPython")
    from PySide6.QtCore import QSettings

    from gui.pyxcybsim_workbench import main_window
    from gui.pyxcybsim_workbench.app import create_application, create_workbench_window
    from gui.pyxcybsim_workbench.services import llm_assist_service

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr(main_window, "_layout_settings", lambda: QSettings(
        str(tmp_path / "layout.ini"), QSettings.Format.IniFormat))
    project = tmp_path / "project"
    project.mkdir()
    service, calls, entered, release = harness.fixture_service(project, tmp_path / "user", tmp_path / "install")
    monkeypatch.setattr(llm_assist_service, "create_assistance_service", lambda _project: service)
    qt = create_application(["l7-rehearsal"])
    window = create_workbench_window(project_root=project, explicit_project_root=True)
    try:
        assert harness.check_workbench(qt, window, project, calls, entered, release)["remote_declined"]
        with redirect_stdout(StringIO()):
            assert harness.check_native_interfaces(service, calls, tmp_path)["ipython"]
        assert harness.check_rag(service, calls, project)["citations"]
    finally:
        window.close()


def test_rehearse_disposable_guest_state(harness, tmp_path, monkeypatch):
    from core.config import paths

    monkeypatch.setenv("TEMP", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "LocalAppData"))
    monkeypatch.setattr("os.getlogin", lambda: "WDAGUtilityAccount")
    monkeypatch.setattr(paths, "installation_tree_root", lambda: tmp_path / "install")
    project = tmp_path / "lifecycle"
    seeded = harness.lifecycle_state(project, "seed")
    assert harness.lifecycle_state(project, "verify") == seeded
    assert harness.lifecycle_state(project, "delete")["scoped_deletion"]

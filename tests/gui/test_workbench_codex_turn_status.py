"""Exercise the Codex indicator with a local JSON-RPC peer and native Qt."""

import os
import subprocess
from concurrent.futures import Future
from dataclasses import replace
from pathlib import Path

import pytest

from core.llm.codex_agent import NativeApproval
from core.llm.state import Conversation
from gui.pyxcybsim_workbench import main_window
from gui.pyxcybsim_workbench.widgets import assistant_workspace_agent as workspace_agent
from tests.gui import test_workbench_workspace_agent as workspace_tests
from tests.gui.test_workbench_workspace_agent import no_network as no_network
from tests.gui.test_workbench_workspace_agent import open_workspace as open_workspace
from tests.gui.test_workbench_workspace_agent import qt as qt
from tests.gui.test_workbench_workspace_agent import until

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("no_network"),
              pytest.mark.skipif(os.name != "nt", reason="Windows file authority")]

_PEER = """
import json
import sys
import time
from pathlib import Path

home = Path(sys.argv[1])
def send(message):
    print(json.dumps(message), flush=True)

def terminal(thread, turn, status):
    value = {"id": turn, "status": status}
    if status == "completed":
        value.update(itemsView="summary", items=[
            {"id": turn, "type": "agentMessage", "text": "The partial reply is retained."}])
    send({"method": "turn/completed", "params": {
        "threadId": thread, "turn": value}})

turn = 0
for line in sys.stdin:
    request = json.loads(line)
    method = request["method"]
    params = request.get("params") or {}
    value = {}
    if method == "initialize":
        value = {"codexHome": str(home), "platformOs": "fixture",
                 "platformFamily": "test", "userAgent": "fixture"}
    elif method == "initialized":
        continue
    elif method == "thread/start":
        value = {"thread": {"id": "ux-thread"}}
    elif method == "turn/start":
        turn += 1
        task = params["input"][0]["text"]
        if task == "Observe running":
            until = time.monotonic() + 8
            while not (home / "admit").exists() and time.monotonic() < until:
                time.sleep(0.015)
            assert (home / "admit").exists()
        value = {"turn": {"id": str(turn)}}
    elif method == "turn/interrupt":
        assert (params["threadId"], params["turnId"]) == ("ux-thread", str(turn))
    else:
        raise ValueError(method)
    send({"id": request["id"], "result": value})
    if method == "turn/start":
        terminal("foreign-thread", str(turn), "completed")
        terminal("ux-thread", str(turn - 1), "failed")
        send({"method": "item/agentMessage/delta", "params": {
            "threadId": "ux-thread", "turnId": str(turn), "itemId": str(turn),
            "delta": "The partial reply is retained."}})
        if task == "Finish with a change":
            Path("unrelated.txt").write_bytes(b"fixture change")
            terminal("ux-thread", str(turn), "completed")
        elif task == "Fail explicitly":
            terminal("ux-thread", str(turn), "failed")
        elif task == "Simulate transport loss":
            break
    elif method == "turn/interrupt":
        until = time.monotonic() + 2.5
        while not (home / "interrupt").exists() and time.monotonic() < until:
            time.sleep(0.015)
        terminal("ux-thread", str(turn), "interrupted")
"""


@pytest.fixture
def agent_ui(qt, open_workspace, monkeypatch):
    monkeypatch.setattr(workspace_tests, "_PEER", _PEER)
    window, ui, agent, project = open_workspace()
    ui.agent_mode_button.click()
    theme = os.environ.get("PYXCYBSIM_UX_LOT1_THEME")
    if theme:
        config = main_window.load_workbench_config(project)
        main_window._apply_workbench_config(window, replace(config, theme=replace(config.theme, name=theme)))
    dock = window._assistant_dock
    width = int(os.environ.get("PYXCYBSIM_UX_LOT1_WIDTH", "1260"))
    window.resize(width, 850)
    window.activateWindow()
    qt.processEvents()
    return window, ui, agent, dock, project.parent / "fixture-profile"


def assert_state(agent, state, label, *, motion=False):
    from PySide6.QtGui import QAccessible

    indicator = agent.turn_indicator
    interface = QAccessible.queryAccessibleInterface(indicator)
    assert indicator.state == state
    assert indicator.isVisible()
    assert indicator.text() == label
    assert indicator.contentsRect().width() >= indicator.indent() + indicator.fontMetrics().horizontalAdvance(label)
    assert interface.text(QAccessible.Text.Name) == f"Codex turn: {label}"
    assert indicator.toolTip() == interface.text(QAccessible.Text.Description)
    assert indicator.motion.isActive() == motion


def capture(dock, name):
    target = os.environ.get("PYXCYBSIM_UX_LOT1_CAPTURES")
    if target:
        from PySide6.QtTest import QTest

        QTest.qWait(60)
        image = dock.grab()
        print(f"CAPTURE={name} size={dock.width()}x{dock.height()} dpr={image.devicePixelRatio()} "
              f"physical={image.width()}x{image.height()} dpi={dock.logicalDpiX()} "
              f"qt={dock.screen().name()} platform={os.environ.get('QT_QPA_PLATFORM')}")
        assert image.save(str(Path(target) / f"{name}.png"))


def send(ui, agent, instruction):
    ui.question.setPlainText(instruction)
    assert agent.run_button.isEnabled()
    agent.run_button.click()


def check_windows_automation(qt, root, name, description):
    if os.environ.get("PYXCYBSIM_UX_LOT1_UIA") != "1":
        return
    assert qt.platformName() == "windows"
    code = """
    $ErrorActionPreference = 'Stop'
    Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
    $root = [Windows.Automation.AutomationElement]::FromHandle([IntPtr]::new([int64]$env:UX_LOT1_HWND))
    $name = [Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::NameProperty, $env:UX_LOT1_NAME)
    $elements = $root.FindAll([Windows.Automation.TreeScope]::Descendants, $name)
    if ($elements.Count -ne 1) { throw "Expected one accessible indicator, found $($elements.Count)" }
    $node = $elements[0].Current
    if ($node.ControlType -ne [Windows.Automation.ControlType]::Text -or
        $node.IsKeyboardFocusable -or $node.HelpText -ne $env:UX_LOT1_DESCRIPTION) {
        throw "Unexpected accessibility role: $($node.ControlType.ProgrammaticName), focusable: $($node.IsKeyboardFocusable), help: $($node.HelpText)"
    }
    Write-Output "UIA=$($node.Name) role=$($node.ControlType.ProgrammaticName) focusable=$($node.IsKeyboardFocusable)"
    """
    environment = dict(os.environ, UX_LOT1_HWND=str(int(root.winId())), UX_LOT1_NAME=name,
                       UX_LOT1_DESCRIPTION=description)
    with subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", code],
                          env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          creationflags=subprocess.CREATE_NO_WINDOW) as client:
        try:
            until(qt, lambda: client.poll() is not None, timeout=8)
        finally:
            if client.poll() is None:
                client.kill()
            report = client.communicate()[0].decode(errors="replace")
        assert client.returncode == 0, report
        print(report.strip())


def test_visual_turn_lifecycle(qt, agent_ui, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAccessible
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialog

    window, ui, agent, dock, home = agent_ui
    announced = []
    update_accessibility = QAccessible.updateAccessibility

    def observe_announcement(event):
        if event.object() is agent.turn_indicator:
            announced.append(agent.turn_indicator.state)
        update_accessibility(event)

    monkeypatch.setattr(QAccessible, "updateAccessibility", observe_announcement)
    print(f"WINDOWS_NATIVE_MOTION_ENABLED={workspace_agent._turn_motion_enabled()}")
    motion_allowed = False
    monkeypatch.setattr(workspace_agent, "_turn_motion_enabled", lambda: motion_allowed)
    assert_state(agent, "ready", "Ready")
    capture(dock, "ready")
    ui.question.setPlainText("Observe running")
    ui.question.setFocus()
    until(qt, ui.question.hasFocus)
    QTest.keyClick(ui.question, Qt.Key.Key_Tab)
    assert agent.run_button.hasFocus()
    QTest.keyClick(agent.run_button, Qt.Key.Key_Space)
    assert_state(agent, "preparing", "Preparing turn")
    capture(dock, "preparing")
    (home / "admit").touch()
    until(qt, lambda: "The partial reply is retained." in agent.output.toPlainText())
    assert_state(agent, "running", "Running")
    assert not agent.activity.isVisible()
    capture(dock, "running-static-docked")
    check_windows_automation(qt, window, agent.turn_indicator.accessibleName(), agent.turn_indicator.toolTip())
    dock.setFloating(True)
    dock.resize(int(os.environ.get("PYXCYBSIM_UX_LOT1_DOCK_WIDTH", "405")), 705)
    window.raise_()
    qt.processEvents()
    assert dock.isFloating()
    assert_state(agent, "running", "Running")
    capture(dock, "running-static-floating")

    motion_allowed = True
    reply = Future()
    request = NativeApproval("item/commandExecution/requestApproval", {"command": "fixture"},
                             (("Accept", {"decision": "accept"}), ("Decline", {"decision": "decline"})), reply)
    agent.worker.approvals.put_nowait(request)
    until(qt, lambda: agent.native_approval is not None)
    assert_state(agent, "approval", "Awaiting approval")
    capture(dock, "approval")
    box = agent.native_approval[1]
    assert isinstance(box, QDialog)
    assert box.escapeButton().text() == box.defaultButton().text() == "Decline"
    QTest.keyClick(box, Qt.Key.Key_Escape)
    until(qt, lambda: agent.turn_indicator.motion.isActive())
    assert reply.result() == {"decision": "decline"}
    assert_state(agent, "running", "Running", motion=True)
    angle = agent.turn_indicator.angle
    before_frame = announced.copy()
    until(qt, lambda: agent.turn_indicator.angle != angle)
    assert announced == before_frame
    capture(dock, "running-animated")

    agent.cancel_button.click()
    assert_state(agent, "interrupting", "Interruption requested")
    capture(dock, "interrupting")
    (home / "interrupt").touch()
    until(qt, lambda: not agent.active)
    assert_state(agent, "interrupted", "Interrupted")
    assert "The partial reply is retained." in agent.output.toPlainText()
    capture(dock, "interrupted")

    dock.setFloating(False)
    qt.processEvents()
    send(ui, agent, "Finish with a change")
    until(qt, lambda: not agent.active)
    assert_state(agent, "completed", "Completed")
    assert agent.files.count() == 1
    assert agent.diff.toPlainText()
    assert agent.restore_button.isEnabled()
    assert not agent.run_button.isEnabled()
    capture(dock, "completed-with-review")
    check_windows_automation(qt, window, agent.turn_indicator.accessibleName(), agent.turn_indicator.toolTip())
    agent.dismiss_button.click()
    send(ui, agent, "Fail explicitly")
    until(qt, lambda: not agent.active)
    assert_state(agent, "failed", "Failed")
    capture(dock, "failed")
    send(ui, agent, "Simulate transport loss")
    until(qt, lambda: not agent.active)
    assert_state(agent, "agent_failed", "Failed")
    assert "Workbench" in agent.turn_indicator.toolTip()
    if hasattr(QAccessible.Event, "Announcement"):
        assert announced[:6] == ["preparing", "running", "approval", "running", "interrupting", "interrupted"]
        assert [state for state in announced[6:] if state != "running"] == [
            "preparing", "completed", "preparing", "failed", "preparing", "agent_failed",
        ]


def test_conversation_switch_cannot_display_an_old_turn(qt, agent_ui, monkeypatch):
    _, ui, agent, dock, home = agent_ui
    monkeypatch.setattr(workspace_agent, "_turn_motion_enabled", lambda: True)
    (home / "admit").touch()
    send(ui, agent, "Observe running")
    until(qt, lambda: agent.turn_indicator.motion.isActive())
    indicator_top = agent.turn_indicator.y()
    worker = agent.worker
    previous = ui.conversation
    assert not agent.new_conversation.isEnabled()
    assert not ui.clear_session()
    assert ui.conversation is previous
    # Simulate a different owner reaching the view independently of the blocked menu action.
    ui.conversation = Conversation.new(previous.project)
    agent.sync_context()
    qt.processEvents()
    assert_state(agent, "disconnected", "Disconnected")
    assert agent.output.isHidden()
    assert agent.turn_indicator.y() == indicator_top
    capture(dock, "disconnected")
    (home / "interrupt").touch()
    until(qt, lambda: agent.worker is None)
    assert worker.closed.is_set() and worker.turn_status == "interrupted"
    assert_state(agent, "disconnected", "Disconnected")
    send(ui, agent, "Fail explicitly")
    until(qt, lambda: not agent.active)
    assert agent.worker is not worker
    assert_state(agent, "failed", "Failed")

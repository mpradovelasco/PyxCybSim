"""Native Windows usage view exercised entirely with synthetic observations."""

import os
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest

from core.llm.codex_usage import AccountUsage, UsageAccountDisplay
from gui.pyxcybsim_workbench import main_window
from tests.gui.test_workbench_workspace_agent import no_network, open_workspace, qt, until


pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("no_network"),
              pytest.mark.skipif(os.name != "nt", reason="Windows file authority")]


def capture(widget, name):
    folder = os.environ.get("PYXCYBSIM_UX_LOT2_CAPTURES")
    if folder:
        QTest.qWait(60)
        image = widget.grab()
        print(f"CAPTURE={name} DPR={image.devicePixelRatio()} size={image.width()}x{image.height()}")
        assert image.save(str(Path(folder) / f"{name}.png"))


def test_usage_accessibility_account_scope_and_window_labels(qt, open_workspace, monkeypatch):
    window, ui, agent, project = open_workspace(native_managed=True)
    ui.agent_mode_button.click()
    if theme := os.environ.get("PYXCYBSIM_UX_LOT2_THEME"):
        config = main_window.load_workbench_config(project)
        main_window._apply_workbench_config(window, replace(config, theme=replace(config.theme, name=theme)))
    dock = window._assistant_dock
    window.resize(1260, 850)
    button = agent.usage_button
    refresh = Mock()
    monkeypatch.setattr(button, "_refresh", refresh)
    agent.session_owner = ui.conversation.conversation_id
    account = UsageAccountDisplay.from_verified_account("fixture@example.invalid", {"planType": "plus"})
    raw = {"rateLimits": {"limitId": "codex", "primary": {"usedPercent": 72, "windowDurationMins": 300},
                         "secondary": {"usedPercent": 39, "windowDurationMins": 10080, "resetsAt": 1800000000},
                         "credits": {"hasCredits": True, "unlimited": False, "balance": "2"}},
           "rateLimitResetCredits": {"availableCount": 1, "credits": [
               {"title": "Example reset", "id": "fixture-secret", "expiresAt": 1800000000}]}}
    observation = replace(AccountUsage.from_read(raw, now=1796032800), account=account)
    button.show_usage(observation)
    assert "Primary · 28% remaining" == button.text()
    assert "Latest observation" in button.accessibleName() and "time window" in button.accessibleDescription()
    assert not button.icon().isNull()
    capture(dock, "usage-docked")

    dock.setFloating(True)
    dock.resize(int(os.environ.get("PYXCYBSIM_UX_LOT2_WIDTH", "420")), 705)
    dock.activateWindow()
    button.setFocus()
    until(qt, button.hasFocus)
    assert not button.isHidden() and button.width() >= button.sizeHint().width()
    capture(dock, "usage-floating")
    QTest.keyClick(button, Qt.Key.Key_Space)
    until(qt, button.dialog.isVisible)
    details = button.details.toPlainText()
    assert all(term in details for term in ("Account · f•••", "Plan · Plus", "Weekly · 61%",
                                             "resets", "Additional credits", "Reset credits available · 1"))
    assert "fixture-secret" not in details and "example.invalid" not in details
    assert refresh.call_count == 1
    capture(button.dialog, "usage-details")
    QTest.keyClick(button.dialog, Qt.Key.Key_Escape)
    until(qt, lambda: not button.dialog.isVisible() and button.hasFocus())

    button.mark_previous()
    assert "Previous data" in button.text()
    capture(dock, "usage-previous")
    button.click()
    assert "Previous observation" in button.details.toPlainText()
    ui.clear_session()
    assert button.observation.account is None and button.icon().isNull()
    assert not button.dialog.isVisible() and "Unavailable" in button.text()
    assert "Plus" not in button.details.toPlainText() and "61%" not in button.details.toPlainText()

    unnamed = AccountUsage.from_read({"rateLimits": {"secondary": {"usedPercent": 100}}})
    button.show_usage(unnamed)
    assert button.text() == "Secondary · 0% remaining"
    assert "Weekly" not in button.details.toPlainText() and "Plan" not in button.details.toPlainText()
    assert "Reset credits" not in button.details.toPlainText()

    def session_details(name):
        evidence = []

        def inspect():
            dialog = qt.activeModalWidget()
            try:
                evidence.append(dialog.text())
                capture(dialog, name)
            finally:
                dialog.accept()

        QTimer.singleShot(0, inspect)
        agent.show_session_details()
        return evidence[0]

    agent.session_owner = ui.conversation.conversation_id
    agent.last_turn_inference = agent.session_owner, {"configured_model": "fixture-request",
                                                       "session_model": "fixture-session",
                                                       "reported_reroute": "fixture-reroute",
                                                       "effective_inference_model": "fixture-verified"}
    summary = session_details("session-details")
    assert all(term in summary for term in ("Codex-managed", "fixture-request", "fixture-session",
                                             "fixture-reroute", "fixture-verified"))
    ui.clear_session()
    # Auxiliary actions can take ownership without starting a model turn.
    agent.session_owner = ui.conversation.conversation_id
    summary = session_details("session-other-conversation")
    assert "fixture-" not in summary

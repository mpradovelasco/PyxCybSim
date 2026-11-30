from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QLocale, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialogButtonBox, QDoubleSpinBox, QLabel, QTabWidget, QToolButton, QWidget,
)

from core.llm._codex_frames import ResponseError
from core.llm.codex_agent import NativeAccountStatus, NativeModel, NativeThreadStatus
from core.llm.codex_usage import UsageAccountDisplay
from gui.pyxcybsim_workbench.services.codex_connection import (
    CodexConnection, NativeConnectionStatus, read_native_connection, validate_duration,
)
from gui.pyxcybsim_workbench.services.codex_d1_pilot import PostReview
from gui.pyxcybsim_workbench.services.theme_service import build_theme_application_plan
from gui.pyxcybsim_workbench.services.workbench_config_service import WorkbenchConfig, WorkbenchThemeConfig
from gui.pyxcybsim_workbench.widgets.codex_connection_dialogs import (
    account_outcome_text, authorize_project, choose_duration, choose_native_model, readme_review, tr,
)


pytestmark = pytest.mark.sandbox


@pytest.fixture
def application():
    return QApplication.instance() or QApplication([])


def test_native_status_omits_catalog_error_payload_and_keeps_safe_thread():
    thread = NativeThreadStatus("id", "synthetic", "selected", "low", "idle")
    session = Mock()
    session.native_account.return_value = NativeAccountStatus(None, False)
    session.native_models.side_effect = ResponseError(-32600, "fixture secret diagnostics")
    session.native_thread.return_value = thread
    result = read_native_connection(session, None)
    assert result.catalog_failed and result.thread is thread and not result.models
    assert "fixture secret" not in repr(result)
    session.native_account.return_value = NativeAccountStatus(None, True)
    session.native_models.reset_mock()
    session.native_thread.reset_mock()
    unavailable = read_native_connection(session, "saved")
    assert not unavailable.account.synthetic_available and not unavailable.models and unavailable.thread is None
    session.native_models.assert_not_called()
    session.native_thread.assert_not_called()


def test_native_model_dialog_maps_catalog_choices_and_keeps_routes_distinct(application):
    provider = "synthetic-fixture"
    snapshot = NativeConnectionStatus(provider, NativeAccountStatus(None, False),
                                      (NativeModel("fixture-model", ("low", "high"), "low"),))
    evidence = {}

    def select():
        dialog = application.activeModalWidget()
        evidence["labels"] = "\n".join(label.text() for label in dialog.findChildren(QLabel))
        model = dialog.findChild(QComboBox, "codex_native_model")
        effort = dialog.findChild(QComboBox, "codex_native_effort")
        model.setCurrentIndex(model.findData("fixture-model"))
        effort.setCurrentIndex(effort.findData("high"))
        buttons = dialog.findChild(QDialogButtonBox)
        next(button for button in buttons.buttons()
             if buttons.buttonRole(button) == QDialogButtonBox.ButtonRole.AcceptRole).click()

    QTimer.singleShot(0, select)
    assert choose_native_model(None, snapshot, (None, None), "configured") == ("fixture-model", "high")
    assert provider in evidence["labels"] and "SIWC" in evidence["labels"] and "Codex" in evidence["labels"]


def test_managed_status_dialog_shows_account_required_without_model_actions(application):
    snapshot = NativeConnectionStatus("openai", NativeAccountStatus(None, True))
    evidence = {}

    def inspect():
        dialog = application.activeModalWidget()
        evidence["labels"] = "\n".join(label.text() for label in dialog.findChildren(QLabel))
        buttons = dialog.findChild(QDialogButtonBox)
        evidence["apply"] = next(button for button in buttons.buttons()
                                 if buttons.buttonRole(button) == QDialogButtonBox.ButtonRole.AcceptRole).isEnabled()
        dialog.reject()

    QTimer.singleShot(0, inspect)
    assert choose_native_model(None, snapshot, (None, None), None, managed=True) is None
    labels = evidence["labels"]
    assert "openai" in labels and any(text in labels for text in ("Managed by Codex", "Administrada por Codex"))
    assert any(text in labels for text in ("No account", "No hay cuenta")) and not evidence["apply"]


def test_managed_status_dialog_separates_masked_account_plan_and_session_model(application):
    display = UsageAccountDisplay("a•••", "Plus")
    snapshot = NativeConnectionStatus("openai", NativeAccountStatus("chatgpt", True, True, display),
                                      thread=NativeThreadStatus("id", "openai", "session-model", "low", "idle"))
    labels = []

    def inspect():
        dialog = application.activeModalWidget()
        labels.extend(label.text() for label in dialog.findChildren(QLabel))
        dialog.reject()

    QTimer.singleShot(0, inspect)
    assert choose_native_model(None, snapshot, (None, None), "launcher-model", managed=True) is None
    assert all(text in labels for text in ("a•••", "Plus", "launcher-model", "session-model"))


@pytest.mark.parametrize(
    ("locale", "title", "retry", "thread", "model_name", "failure", "cancelled", "signed_out"),
    [
        ("en_US", "Codex connection and model", "Finite native retries", "System error · low",
         "Model for new instructions", "Codex account · failed", "Codex account · cancelled",
         "Codex account · signed out"),
        ("es_ES", "Conexión y modelo de Codex", "Reintentos nativos limitados", "Error del sistema · low",
         "Modelo para nuevas instrucciones", "Cuenta de Codex · operación fallida",
         "Cuenta de Codex · operación cancelada", "Cuenta de Codex · sesión cerrada"),
    ],
)
def test_native_connection_status_localizes_labels_and_preserves_runtime_values(
    application, locale, title, retry, thread, model_name, failure, cancelled, signed_out,
):
    status = NativeConnectionStatus(
        "openai", NativeAccountStatus("chatgpt", True, True),
        (NativeModel("fixture-model", ("low", "high"), "low"),),
        NativeThreadStatus("id", "openai", "session-model", "low", "systemError"),
        catalog_failed=True, retry_policy="finite",
    )
    observed = {}

    def inspect():
        dialog = application.activeModalWidget()
        observed["title"] = dialog.windowTitle()
        observed["labels"] = [label.text() for label in dialog.findChildren(QLabel)]
        model = dialog.findChild(QComboBox, "codex_native_model")
        effort = dialog.findChild(QComboBox, "codex_native_effort")
        observed["model"] = model.accessibleName(), model.currentData(), effort.currentData()
        QTest.keyClick(dialog, Qt.Key.Key_Escape)

    previous = QLocale()
    QLocale.setDefault(QLocale(locale))
    try:
        QTimer.singleShot(0, inspect)
        assert choose_native_model(None, status, ("fixture-model", "high"), "launcher-model", managed=True) is None
        assert account_outcome_text("failed") == failure
        assert account_outcome_text("cancelled") == cancelled
        assert account_outcome_text("signed out") == signed_out
        assert tr("Untranslated fixture") == "Untranslated fixture"
    finally:
        QLocale.setDefault(previous)

    assert observed["title"] == title
    assert {retry, thread, "openai", "session-model"} <= set(observed["labels"])
    assert observed["model"] == (model_name, "fixture-model", "high")
    assert status.thread.status == "systemError" and status.retry_policy == "finite"


def test_connection_ignores_automatic_activity_and_waits_for_active_turn():
    now = 0
    connection = CodexConnection(clock=lambda: now)
    assert connection.minutes == 240
    now = 4 * 3600 - 1
    assert connection.available and connection.touch()
    assert connection.begin_turn()
    assert connection.configure(30)
    now += 35 * 60
    assert connection.available and not connection.expire()
    connection.end_turn()
    assert not connection.available
    assert connection.expire() and connection.idle_closed
    assert not connection.touch()
    assert connection.configure(None)
    assert not connection.begin_turn()


def test_keep_still_requires_a_live_connection():
    now = 0
    connection = CodexConnection(30, clock=lambda: now)
    now += 1799
    assert connection.configure(None)
    now += 365 * 86400
    assert connection.available and not connection.expire()
    connection.disconnect()
    assert not connection.available
    assert validate_duration(30) == 30
    assert validate_duration(270) == 270
    with pytest.raises(ValueError):
        validate_duration(235)


@pytest.mark.parametrize(("locale", "title", "details", "approve"), (
    ("en-US", "Authorize Codex for this project", "Details and privacy", "Authorize project"),
    ("es-ES", "Autorizar Codex para este proyecto", "Detalles y privacidad", "Autorizar proyecto"),
))
def test_consent_details_are_keyboard_accessible(application, locale, title, details, approve):
    previous = QLocale()
    QLocale.setDefault(QLocale(locale))
    project = SimpleNamespace(root=Path("C:/example/private-data/Short project"))
    dependency = Path("C:/test/dependency.txt")
    fixture = SimpleNamespace(connection=CodexConnection(), d1_effort="low", read_dependencies=(dependency,),
                              d1_account_label=lambda: "fixture@example.invalid")
    evidence = {}

    def inspect():
        modal = application.activeModalWidget()
        toggle = modal.findChild(QToolButton, "codex_project_privacy_details")
        buttons = modal.findChild(QDialogButtonBox)
        evidence["title"] = modal.windowTitle()
        evidence["details"] = toggle.text()
        evidence["compact_height"] = modal.height()
        evidence["initial"] = [label.text() for label in modal.findChildren(QLabel) if label.isVisible()]
        evidence["safe_default"] = next(button.text() for button in buttons.buttons() if button.isDefault())
        toggle.setFocus()
        QTest.keyClick(toggle, Qt.Key.Key_Space)
        evidence["expanded"] = [label.text() for label in modal.findChildren(QLabel) if label.isVisible()]
        evidence["approve"] = next(button.text() for button in buttons.buttons()
                                   if buttons.buttonRole(button) == QDialogButtonBox.ButtonRole.AcceptRole)
        evidence["diagnostic"] = modal.findChild(QCheckBox, "codex_review_each_post").isChecked()
        replay = modal.findChild(QCheckBox, "codex_allow_reasoning_replay")
        evidence["replay_default"] = replay.isChecked()
        assert "OpenAI" in replay.text() and "OpenAI" in replay.accessibleDescription()
        QTest.keyClick(modal, Qt.Key.Key_Escape)

    try:
        QTimer.singleShot(50, inspect)
        assert authorize_project(None, project, fixture) == (False, False, False, False)
    finally:
        QLocale.setDefault(previous)
    assert evidence["title"] == title and evidence["details"] == details and evidence["approve"] == approve
    assert evidence["safe_default"] in ("Cancel", "Cancelar")
    assert "Short project" in evidence["initial"] and "low" in "\n".join(evidence["initial"])
    assert str(project.root) not in "\n".join(evidence["initial"])
    expanded = "\n".join(evidence["expanded"])
    assert str(project.root) in expanded and str(dependency) in expanded and "WinSta0" in expanded
    assert not evidence["diagnostic"] and not evidence["replay_default"]


def test_allowing_encrypted_replay_leaves_tool_and_review_choices_unchecked(application):
    project = SimpleNamespace(root=Path("C:/example/project"))
    fixture = SimpleNamespace(connection=CodexConnection(), d1_effort="low", read_dependencies=(),
                              d1_account_label=lambda: "fixture@example.invalid")

    def accept():
        modal = application.activeModalWidget()
        replay = modal.findChild(QCheckBox, "codex_allow_reasoning_replay")
        replay.setFocus()
        QTest.keyClick(replay, Qt.Key.Key_Space)
        modal.accept()

    QTimer.singleShot(50, accept)
    assert authorize_project(None, project, fixture) == (True, False, False, True)


def test_duration_setting_step_and_keep(application):
    seen = []

    def choose():
        dialog = application.activeModalWidget()
        hours = dialog.findChild(QDoubleSpinBox)
        seen.append((hours.minimum(), hours.singleStep(), hours.value()))
        hours.stepUp()
        dialog.accept()

    QTimer.singleShot(50, choose)
    assert choose_duration(None, 240) == (True, 270)
    assert seen == [(0.5, 0.5, 4.0)]

    def keep():
        dialog = application.activeModalWidget()
        dialog.findChild(QCheckBox).click()
        dialog.accept()

    QTimer.singleShot(50, keep)
    assert choose_duration(None, 270) == (True, None)


def test_dark_theme_keeps_connection_checkbox_text_visible(application):
    parent = QWidget()
    config = WorkbenchConfig(theme=WorkbenchThemeConfig(name="dark"))
    parent.setStyleSheet(build_theme_application_plan(config).stylesheet)
    light_text = []

    def inspect():
        dialog = application.activeModalWidget()
        control = dialog.findChild(QCheckBox, "codex_keep_connected")
        pixels = control.grab().toImage()
        light_text.append(any(pixels.pixelColor(x, y).lightness() >= 180
                              for y in range(pixels.height()) for x in range(32, min(240, pixels.width()))))
        dialog.reject()

    QTimer.singleShot(50, inspect)
    assert choose_duration(parent, 240) == (False, 240)
    assert light_text == [True]


def test_review_shows_the_exact_readme_revisions(application):
    original, amended = "# Model\n", "# Model\n\nSynthetic note.\n"
    proposal = PostReview("Synthetic note.", "fixture", 0, "readme", revisions=(original, amended))
    review = readme_review(None, proposal)
    assert review.objectName() == "codex_d1_scope_expansion"
    tabs = review.findChild(QTabWidget)
    assert tabs.count() == 4
    assert "+Synthetic note." in tabs.widget(0).toPlainText()
    assert tabs.widget(1).toPlainText() == proposal.text
    assert tabs.widget(2).toPlainText() == original
    assert tabs.widget(3).toPlainText() == amended
    review.reject()

"""Research Settings saves only deliberate, validated USER choices."""
import pytest
from test_workbench_llm_execution import qt  # noqa: F401

from core.llm.research_settings import ResearchSettings
from core.llm.state import StateLocations, StateStore
from gui.pyxcybsim_workbench.widgets.assistant_research_settings import show_research_settings

pytestmark = pytest.mark.sandbox


def test_settings_dialog_saves_and_reopens_configuration(qt, tmp_path):  # noqa: F811
    from PySide6.QtWidgets import (
        QComboBox,
        QDialogButtonBox,
        QLabel,
        QLineEdit,
        QPushButton,
        QSpinBox,
    )

    store = StateStore(StateLocations.resolve(user_root=tmp_path / "user"))
    activity = []
    permission = ["Public research allowed in this conversation"]

    def revoke():
        activity.append("revoke")
        permission[0] = "Research permission revoked"

    def open_panel():
        dialog = show_research_settings(None, store, permission_summary=lambda: permission[0],
            revoke=revoke, saved=lambda: activity.append("saved"))
        qt.processEvents()
        return dialog

    dialog = open_panel()
    assert not store.locations.user.exists()
    try:
        general = dialog.findChild(QComboBox, "research_general_backend")
        scientific = dialog.findChild(QComboBox, "research_scientific_portal")
        instance = dialog.findChild(QLineEdit, "research_searxng_instance")
        engine = dialog.findChild(QLineEdit, "research_searxng_engine")
        language = dialog.findChild(QLineEdit, "research_search_language")
        count = dialog.findChild(QSpinBox, "research_max_results")
        save = dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Save)
        assert instance.isHidden()
        general.setCurrentIndex(general.findData("searxng"))
        scientific.setCurrentIndex(scientific.findData("pubmed"))
        assert instance.isVisible()
        save.click()
        assert dialog.isVisible() and not store.locations.user.exists()
        assert any("HTTPS instance address" in label.text() for label in dialog.findChildren(QLabel))
        instance.setText("https://search.example.org")
        engine.setText("duckduckgo")
        language.setText("en-US")
        count.setValue(4)
        save.click()
        assert activity == ["saved"]
    finally:
        if dialog.isVisible():
            dialog.close()

    assert store.research_settings() == ResearchSettings(general_backend="searxng",
        scholarly_backend="pubmed", searxng_instance="https://search.example.org",
        searxng_engine="duckduckgo", search_language="en-US", max_results=4)
    reopened = open_panel()
    try:
        assert reopened.findChild(QComboBox, "research_scientific_portal").currentData() == "pubmed"
        assert reopened.findChild(QComboBox, "research_general_backend").currentData() == "searxng"
        assert reopened.findChild(QLineEdit, "research_searxng_engine").text() == "duckduckgo"
        next(button for button in reopened.findChildren(QPushButton)
             if button.text() == "Revoke research permission").click()
        assert any("permission revoked" in label.text() for label in reopened.findChildren(QLabel))
        assert activity == ["saved", "revoke"]
        assert store.research_configuration()[1] == 1
    finally:
        reopened.close()


def test_settings_explains_marginalia_engine_and_status(qt, tmp_path):  # noqa: F811
    from PySide6.QtWidgets import QComboBox, QDialogButtonBox, QLabel, QLineEdit

    store = StateStore(StateLocations.resolve(user_root=tmp_path / "user"))
    dialog = show_research_settings(None, store, permission_summary=lambda: "Research permission off",
                                    revoke=lambda: None, saved=lambda: None)
    try:
        general = dialog.findChild(QComboBox, "research_general_backend")
        availability = dialog.findChild(QLabel, "research_marginalia_availability")
        language = dialog.findChild(QLineEdit, "research_search_language")
        assert availability.isHidden()
        general.setCurrentIndex(general.findData("marginalia"))
        assert availability.isVisible() and "live checks hit the shared quota" in availability.text()
        assert "provider default" in availability.text() and language.isHidden()
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Save).click()
        assert store.research_settings().general_backend == "marginalia"
    finally:
        dialog.close()


def test_settings_discloses_mwmbl_upstream_and_saves_provider(qt, tmp_path):  # noqa: F811
    from PySide6.QtWidgets import QComboBox, QDialogButtonBox, QLabel, QLineEdit

    store = StateStore(StateLocations.resolve(user_root=tmp_path / "user"))
    dialog = show_research_settings(None, store, permission_summary=lambda: "Research permission off",
                                    revoke=lambda: None, saved=lambda: None)
    try:
        general = dialog.findChild(QComboBox, "research_general_backend")
        notice = dialog.findChild(QLabel, "research_mwmbl_availability")
        language = dialog.findChild(QLineEdit, "research_search_language")
        assert notice.isHidden()
        general.setCurrentIndex(general.findData("mwmbl"))
        assert notice.isVisible() and language.isHidden()
        assert "Wikipedia" in notice.text() and "matching keywords" in notice.text()
        assert "CC BY-NC-SA 4.0" in notice.text()
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Save).click()
        assert store.research_settings().general_backend == "mwmbl"
    finally:
        dialog.close()

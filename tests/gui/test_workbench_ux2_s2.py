"""UX2-S2 synthetic, network-blocked presentation and preferences regression."""
import pytest

from tests.gui.test_workbench_llm_attachment_recovery import case as case
from tests.gui.test_workbench_llm_execution import setup, widget
from tests.gui.test_workbench_llm_profile_editor import no_network as no_network
from tests.gui.test_workbench_sources_ux1 import qt as qt

pytestmark = pytest.mark.sandbox


@pytest.fixture
def tooltip_effects(qt):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    effects = (Qt.UIEffect.UI_FadeTooltip, Qt.UIEffect.UI_AnimateTooltip)
    before = [QApplication.isEffectEnabled(effect) for effect in effects]
    for effect in effects:
        QApplication.setEffectEnabled(effect, False)
    yield
    for effect, enabled in zip(effects, before, strict=True):
        QApplication.setEffectEnabled(effect, enabled)


def test_settings_ownership_is_target_bound(qt, tmp_path):
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        assert not ui.user_owned.isEnabled()
        ui.mode.setCurrentText("advanced")
        ui.intent.setCurrentIndex(ui.intent.findData("create"))
        ui.target.setText(str(tmp_path / "new.py"))
        assert ui.user_owned.isEnabled()
        ui.user_owned.setChecked(True)
        ui.target.setText(str(tmp_path / "another.py"))
        assert not ui.user_owned.isChecked()
        assert "another.py" in ui.user_owned.text()
        ui.intent.setCurrentIndex(ui.intent.findData("question"))
        assert not ui.user_owned.isEnabled() and not ui.user_owned.isChecked()
        assert "Exact Preview" in ui.context.toolTip()
        assert not calls
    finally:
        panel.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_native_tooltip_and_settings_help(case, qt, tmp_path, theme, floating, tooltip_effects):
    from PySide6.QtCore import QEvent, QPoint, Qt
    from PySide6.QtGui import QAction, QHelpEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QToolTip
    window, ui, _, calls = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    dock = window._assistant_dock
    dock.setFloating(floating)
    dock.resize(480, 850)
    ui.navigate(1)
    ui.window().activateWindow()
    ui.chat_button.setFocus()
    qt.processEvents()
    QTest.keyClick(ui.chat_button, Qt.Key.Key_F1)
    qt.processEvents()
    assert "Additional request text" in ui.workflow_help_dialog.help_text.toPlainText()
    ui.workflow_help_dialog.close()
    qt.processEvents()
    ui.window().activateWindow()
    QTest.qWait(100)
    ui.chat_button.setToolTip("Conversation History\n\n" + "Retention is local, never provider capacity. " * 30)
    QTest.mouseMove(ui.chat_button, QPoint(2, 2))
    event = QHelpEvent(QEvent.Type.ToolTip, QPoint(2, 2), ui.chat_button.mapToGlobal(QPoint(2, 2)))
    QApplication.sendEvent(ui.chat_button, event)
    tips = [w for w in QApplication.topLevelWidgets() if w.objectName() == "qtooltip_label" and w.isVisible()]
    assert tips, (QToolTip.text(), [(w.objectName(), w.isVisible(), str(w.windowType())) for w in QApplication.topLevelWidgets()])
    tooltip = tips[0]
    area = tooltip.screen().availableGeometry()
    assert tooltip.width() <= 400 and tooltip.height() < area.height()
    assert area.contains(tooltip.frameGeometry())
    path = tmp_path / f"s2a-{theme}-{floating}-{qt.platformName()}.png"
    assert tooltip.grab().save(str(path))
    print(f"S2_TOOLTIP_CAPTURE={path}; DPR={tooltip.devicePixelRatioF()}")
    QToolTip.hideText()
    assert not calls


def test_compact_tooltip_is_inert_and_scoped(qt, tmp_path):
    from PySide6.QtCore import QEvent, QPoint
    from PySide6.QtGui import QHelpEvent, QTextDocument
    from PySide6.QtWidgets import QLabel, QToolTip

    from gui.pyxcybsim_workbench.widgets.assistant_guidance import compact_tooltip
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    panel.show()
    try:
        text = "History <img src='https://untrusted.invalid'>\n\n" + "A long history explanation. " * 50
        html = compact_tooltip(text, ui)
        assert "&lt;img" in html and "<br/><br/>" not in html
        doc = QTextDocument()
        doc.setHtml(html)
        assert doc.size().width() <= 400
        ui.context.setToolTip(text)
        event = QHelpEvent(QEvent.Type.ToolTip, QPoint(1, 1), ui.mapToGlobal(QPoint(1, 1)))
        assert ui._assistant_tooltips.eventFilter(ui.context, event)
        assert "&lt;img" in QToolTip.text()
        outside = QLabel("Workbench")
        outside.setToolTip("Ordinary Workbench tooltip")
        assert not ui._assistant_tooltips.eventFilter(outside, event)
        outside.deleteLater()
        assert not calls
    finally:
        QToolTip.hideText()
        panel.close()

"""UX2-S2 synthetic, network-blocked presentation and preferences regression."""
import pytest

from core.llm import contracts as c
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


@pytest.mark.parametrize("listing", [(), ("fresh",), tuple(f"model-{i}" for i in range(500)), "failure"])
def test_profile_favorites_explicit_refresh_preserves_unknown(qt, tmp_path, listing):
    from PySide6.QtCore import Qt

    from core.llm.profiles import favorite_models, with_favorite_models
    from core.llm.providers.base import ModelList
    from tests.gui.test_workbench_llm_execution import FakeProvider, until
    calls = []
    class Provider(FakeProvider):
        def list_models(self, **kwargs):
            calls.append(kwargs)
            if listing == "failure":
                raise TimeoutError("private transport details")
            return ModelList(listing, len(listing) == 500)
    adapter, _ = setup(tmp_path, factory=lambda route: Provider(route, calls))
    profile = adapter.service.state.selected_profile()[0]
    adapter.service.state.put(with_favorite_models(profile, ("saved-missing",)))
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        assert not calls and editor.favorite_models() == ("saved-missing",)
        before = adapter.service.state.export(c.StateOwner.USER)
        editor.refresh_favorites()
        until(qt, lambda: editor._worker is None)
        assert len(calls) == 1
        assert editor.favorite_models() == ("saved-missing",)
        assert editor.favorite_list.count() == 1 + (len(listing) if isinstance(listing, tuple) else 0)
        if isinstance(listing, tuple) and listing:
            editor.favorite_list.item(1).setCheckState(Qt.CheckState.Checked)
        editor.favorite_manual.setText("manual-id")
        editor.add_favorite()
        editor.save()
        assert "manual-id" in favorite_models(editor.service.profile("fixture"))
        editor.reject()
        qt.processEvents()
        ui.manage_profiles()
        editor = ui.profile_editor
        assert "manual-id" in editor.favorite_models()
        editor.favorite_list.item(0).setCheckState(Qt.CheckState.Unchecked)
        editor.reject()
        qt.processEvents()
        assert "saved-missing" in favorite_models(adapter.service.state.selected_profile()[0])
        assert before != adapter.service.state.export(c.StateOwner.USER)
        assert len(calls) == 1
    finally:
        panel.close()


def test_favorite_selection_changes_only_next_payload_and_invalidates(qt, tmp_path):
    from core.llm.profiles import with_favorite_models
    from tests.gui.test_workbench_llm_execution import preview, send
    adapter, calls = setup(tmp_path)
    state = adapter.service.state
    state.put(with_favorite_models(state.selected_profile()[0], ("alternate-model",)))
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.question.setPlainText("Synthetic question")
        preview(qt, ui)
        ui.model.setCurrentIndex(ui.model.findText("alternate-model"))
        assert not ui.prepared and not ui._consent_prepared and not calls
        prepared = preview(qt, ui)
        assert prepared.preview.routes[0].model.requested == "alternate-model"
        send(qt, ui)
        assert calls[-1][1]["model"] == "alternate-model"
        assert state.selected_profile()[0].generation.model.requested == "fixture"
        assert ui.effort.count() == 1 and "cannot set reasoning" in ui.effort_hint.text()
    finally:
        panel.close()


def test_remote_profile_refresh_decline_and_cancel_never_commit(qt, tmp_path, monkeypatch):
    import threading

    from PySide6.QtWidgets import QMessageBox

    from core.llm.profiles import with_favorite_models
    from core.llm.providers.base import ModelList
    from tests.gui.test_workbench_llm_execution import FakeProvider, until
    gate, entered = threading.Event(), threading.Event()
    calls = []
    class Provider(FakeProvider):
        def list_models(self, **kwargs):
            calls.append(kwargs)
            entered.set()
            gate.wait(3)
            return ModelList(("late-model",))
    adapter, _ = setup(tmp_path, remote=True, factory=lambda route: Provider(route, calls))
    adapter.service.state.put(with_favorite_models(adapter.service.state.selected_profile()[0], ("saved",)))
    panel = widget(adapter)
    ui = panel.execution
    before = adapter.service.state.export(c.StateOwner.USER)
    try:
        ui.manage_profiles()
        editor = ui.profile_editor
        monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.No)
        editor.refresh_favorites()
        assert not calls and editor._worker is None
        monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Yes)
        editor.refresh_favorites()
        until(qt, entered.is_set)
        editor.reject()
        gate.set()
        qt.processEvents()
        assert adapter.service.state.export(c.StateOwner.USER) == before
    finally:
        gate.set()
        panel.close()


@pytest.mark.parametrize("change, cause", [
    ("model", "not evidenced"), ("adapter", "cannot set reasoning"),
    ("flavor", "must be Responses"), ("fallback", "not evidenced"),
    ("supported", ""), ("sampling", "sampling defaults conflict"),
])
def test_effort_cause_matches_profile_manager(qt, tmp_path, change, cause):
    from dataclasses import replace

    from tests.test_llm_capabilities import luna
    route = luna()
    unknown = replace(route, model=c.ModelIdentity("unqualified-reasoner"))
    if change == "model":
        route = unknown
    elif change == "adapter":
        route = replace(route, provider=c.ProviderIdentity("local", "1", "responses"))
    elif change == "flavor":
        route = replace(route, provider=replace(route.provider, api_flavor="chat/completions"))
    adapter, calls = setup(tmp_path, remote=True)
    state = adapter.service.state
    state.put(replace(state.selected_profile()[0], generation=route, embedding=None,
        fallback_routes=(unknown,) if change == "fallback" else ()))
    if change == "sampling":
        adapter.service.config = replace(adapter.service.config, temperature=.5)
    panel = widget(adapter)
    ui = panel.execution
    try:
        assert cause in ui.effort_hint.text()
        assert (ui.effort.count() > 1) is (change in ("supported", "sampling"))
        ui.manage_profiles()
        text = ui.profile_editor.details.toPlainText()
        if change == "sampling":
            assert "Sampling defaults" in text
        elif cause:
            assert cause in text
        assert "every" in text.lower() and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_native_favorite_editor_keyboard_and_reopen(case, qt, tmp_path, theme):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest

    from core.llm.profiles import favorite_models
    window, ui, adapter, calls = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    ui.manage_profiles()
    editor = ui.profile_editor
    editor.tabs.setCurrentIndex(1)
    editor.favorite_manual.setText("manual-favorite")
    editor.add_favorite()
    editor.favorite_list.setCurrentRow(0)
    editor.favorite_list.setFocus()
    QTest.keyClick(editor.favorite_list, Qt.Key.Key_Space)
    assert not editor.favorite_models()
    QTest.keyClick(editor.favorite_list, Qt.Key.Key_Space)
    editor.save()
    assert favorite_models(adapter.service.state.selected_profile()[0]) == ("manual-favorite",)
    editor.resize(540, 700)
    qt.processEvents()
    path = tmp_path / f"s2b-profiles-{theme}-{qt.platformName()}.png"
    assert editor.grab().save(str(path))
    print(f"S2_PROFILE_CAPTURE={path}")
    editor.reject()
    qt.processEvents()
    assert ui.model.findText("manual-favorite") >= 0 and not calls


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

"""UX2-S2-R1: RAM response presentation, isolated state and fake providers."""
from dataclasses import replace

import pytest

from core.llm import contracts as c
from tests.gui.test_workbench_llm_attachment_recovery import case as case
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_execution import preview
from tests.gui.test_workbench_sources_ux1 import qt as qt

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("value", [800, 2048, 4096, 8192, 3456])
def test_custom_restoration_preserves_presentation_and_prepared_output(case, qt, value):
    _, ui, adapter, calls = case
    state = adapter.service.state
    original = state.selected_profile()[0]
    state.put(replace(original, parameters=c.ProfileParameters(max_output_tokens=4096)))
    ui.refresh_models()
    stored = state.export(c.StateOwner.USER)
    first = ui.conversation.conversation_id
    ui.output_preset.setCurrentIndex(4)
    ui.output.setValue(value)
    ui.question.setPlainText("Keep the explicit Custom response")
    assert ui.clear_session()
    assert ui.output_preset.currentIndex() == 5 and not ui._output_override
    ui.switch_session(ui.session_selector.findData(first))
    print(f"R1_CUSTOM value={value} preset={ui.output_preset.currentText()} visible={ui.output.isVisible()}")
    assert ui.output.value() == value and ui.inputs().max_output_tokens == value
    assert ui.prepared is ui._consent_prepared is None and not ui.egress.isChecked()
    assert ui.output_preset.currentIndex() == 4
    assert ui.output.isVisible() and ui.output_custom_label.isVisible()
    prepared = preview(qt, ui)
    assert prepared.preview.request.max_output_tokens == value
    assert prepared.preview.budget_assessment.effective_output_tokens == value
    assert state.selected_profile()[0].generation == original.generation
    assert ui.selected_model_id() == original.generation.model.requested
    assert state.export(c.StateOwner.USER) == stored and not calls
    assert not (state.locations.user / "history").exists()
    ui.cancel()


def test_three_sessions_separate_same_number_preset_custom_and_profile_default(case, qt):
    _, ui, adapter, calls = case
    state = adapter.service.state
    state.put(replace(state.selected_profile()[0], parameters=c.ProfileParameters(max_output_tokens=2048)))
    ui.refresh_models()
    stored = state.export(c.StateOwner.USER)
    inherited = ui.conversation.conversation_id
    assert ui.clear_session()
    preset = ui.conversation.conversation_id
    ui.output_preset.setCurrentIndex(1)
    assert ui.clear_session()
    custom = ui.conversation.conversation_id
    ui.output_preset.setCurrentIndex(4)
    for key, index, override in ((preset, 1, True), (inherited, 5, False),
            (custom, 4, True), (inherited, 5, False), (preset, 1, True), (custom, 4, True)):
        ui.switch_session(ui.session_selector.findData(key))
        assert ui.output_preset.currentIndex() == index
        assert ui.output.value() == 2048 and ui._output_override is override
        assert ui.output.isVisible() is (index == 4)
        assert ui.inputs().max_output_tokens == (2048 if override else None)
        assert ui.prepared is ui._consent_prepared is None and not ui.egress.isChecked()
        ui.question.setPlainText("Same number, distinct response preference")
        prepared = preview(qt, ui)
        assert prepared.preview.request.max_output_tokens == 2048
        assert prepared.preview.budget_assessment.effective_output_tokens == 2048
        ui.cancel()
    assert state.export(c.StateOwner.USER) == stored and not calls
    assert not (state.locations.user / "history").exists()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_native_custom_restoration_keyboard_and_visibility(case, qt, tmp_path, theme, floating):
    import os

    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest

    window, ui, _, calls = case
    if os.environ.get("PYXCYBSIM_S3_QT_PLATFORM") == "windows":
        assert qt.platformName() == "windows"  # Refuse an offscreen/native attribution mismatch.
    window.findChild(QAction, "action_theme_" + theme).trigger()
    window._assistant_dock.setFloating(floating)
    first = ui.conversation.conversation_id
    ui.output_preset.setCurrentIndex(4)
    ui.output.setValue(2048)
    assert ui.clear_session()
    ui.window().activateWindow()
    ui.session_selector.setFocus()
    QTest.keyClick(ui.session_selector, Qt.Key.Key_Up)
    qt.processEvents()
    assert ui.conversation.conversation_id == first
    assert ui.output_preset.currentIndex() == 4 and ui.output.isVisible()
    assert ui.output.visibleRegion().boundingRect().height() > 0
    assert ui.output.value() == 2048 and ui.inputs().max_output_tokens == 2048
    capture = tmp_path / f"r1-custom-{theme}-{floating}-{qt.platformName()}.png"
    assert ui.grab().save(str(capture))
    print(f"R1_NATIVE qpa={qt.platformName()} DPR={ui.devicePixelRatioF()} theme={theme} floating={floating} capture={capture}")
    assert not calls and ui.prepared is ui._consent_prepared is None

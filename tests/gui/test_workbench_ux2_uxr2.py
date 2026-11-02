"""Local favorites and bounded presentation; synthetic state only."""
import pytest

from tests.gui.test_workbench_llm_execution import setup, widget
from tests.gui.test_workbench_llm_profile_editor import no_network as no_network
from tests.gui.test_workbench_sources_ux1 import qt as qt
from tests.gui.test_workbench_llm_attachment_recovery import case as case

pytestmark = pytest.mark.sandbox


def test_local_favorites_start_and_profile_return(qt, tmp_path):
    from core.llm.profiles import with_favorite_models
    adapter, calls = setup(tmp_path)
    state = adapter.service.state
    state.put(with_favorite_models(state.selected_profile()[0], ("phi4-mini",)))
    panel = widget(adapter)
    ui = panel.execution
    try:
        assert ui.model.findText("phi4-mini") >= 0
        assert not hasattr(ui, "refresh_model_button") and not calls
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.favorite_manual.setText("second-favorite")
        editor.add_favorite()
        editor.save()
        editor.reject()
        qt.processEvents()
        assert ui.model.findText("second-favorite") >= 0 and not calls
    finally:
        panel.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("floating", [False, True])
def test_native_uxr2(case, qt, tmp_path, theme, floating):
    from PySide6.QtGui import QAction
    window, ui, adapter, calls = case
    window.findChild(QAction, "action_theme_" + theme).trigger()
    dock = window._assistant_dock
    dock.setFloating(floating)
    window.resize(1200, 950)
    if floating:
        dock.resize(550, 900)
    ui.navigate(0)
    ui.model.setEditText("phi4-mini")
    ui.output_preset.setCurrentIndex(3)
    qt.processEvents()
    for control, text in ((ui.model, "phi4-mini"), (ui.output_preset, "Extended · 8,192"), (ui.output_mode, "Fixed max")):
        assert control.width() > control.fontMetrics().horizontalAdvance(text) + 16
    path = tmp_path / f"uxr2-{theme}-{floating}-{qt.platformName()}.png"
    assert ui.grab().save(str(path))
    print(f"UXR2_CAPTURE={path}; QPA={qt.platformName()}; DPR={ui.devicePixelRatioF()}")
    assert not calls


@pytest.mark.parametrize("width", [520, 900])
def test_readable_controls_and_late_profile_tooltips(qt, tmp_path, width):
    from PySide6.QtWidgets import QToolTip
    from PySide6.QtCore import QEvent, QPoint
    from PySide6.QtGui import QHelpEvent
    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.resize(width, 950)
    panel.show()
    ui = panel.execution
    try:
        ui.model.setEditText("phi4-mini")
        ui.output_preset.setCurrentIndex(3)
        qt.processEvents()
        for control, text in ((ui.model, "phi4-mini"), (ui.output_preset, "Extended · 8,192"),
                              (ui.output_mode, "Fixed max")):
            assert control.width() > control.fontMetrics().horizontalAdvance(text) + 16
        ui.manage_profiles()
        editor = ui.profile_editor
        for control in (editor.output_default, editor.temperature, editor.top_p, editor.timeout,
                        editor.deadline, editor.generation.endpoint, editor.generation.credential):
            assert control.toolTip()
        control = editor.output_default
        qt.sendEvent(control, QHelpEvent(QEvent.Type.ToolTip, QPoint(3, 3), control.mapToGlobal(QPoint(3, 3))))
        qt.processEvents()
        assert "<br/>" in QToolTip.text() and '<table width="' in QToolTip.text()
        assert not calls
    finally:
        QToolTip.hideText()
        panel.close()

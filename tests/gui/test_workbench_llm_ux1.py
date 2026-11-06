"""UX1 native Qt behavior with isolated settings and deterministic fake providers."""
from __future__ import annotations

import threading

import pytest
from test_workbench_llm_execution import FakeProvider, preview, setup, until, widget
from test_workbench_llm_workflows import qt  # noqa: F401 - shared isolated Qt fixture
from test_workbench_sources_ux1 import qt as native_qt  # noqa: F401 - native-capable fixture

from core.llm.providers.base import LLMResponse

pytestmark = pytest.mark.sandbox


def workbench(tmp_path, monkeypatch, **kwargs):
    from gui.pyxcybsim_workbench.main_window import create_main_window
    adapter, calls = setup(tmp_path, **kwargs)
    monkeypatch.setattr(
        "gui.pyxcybsim_workbench.services.llm_assist_service.create_assistance_service",
        lambda root: adapter.service,
    )
    return create_main_window(project_root=adapter.project), adapter, calls


def test_control_and_single_instance(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QSplitter, QToolButton

    window, adapter, calls = workbench(tmp_path, monkeypatch)
    window.show()
    action = window.findChild(QAction, "action_llm_assist")
    button = window.findChild(QToolButton, "quick_toggle_assistant")
    controls = window._panel_visibility_controls.layout()
    assert controls.itemAt(controls.count() - 1).widget() is button
    assert action not in window.menuBar().actions() and not action.icon().isNull()
    assert button.accessibleName() == "Assistant" and button.toolTip()
    assert action.shortcut().toString() == "Ctrl+Alt+A"
    assert not action.isChecked() and not hasattr(window, "_llm_assist_panel")
    button.setFocus()
    QTest.keyClick(button, Qt.Key.Key_Space)
    panel = window._llm_assist_panel
    ui, dock = panel.execution, window._assistant_dock
    backend = ui.adapter
    assert action.isChecked() and dock.isVisible()
    assert window.findChild(QSplitter, "workbench_assistant_splitter") is None
    ui.question.setPlainText("Preserve the visible draft")
    ui.add_card("Retained", (("Body", "session data"),))
    for floating in (True, False, True, False):
        dock.setFloating(floating)
        qt.processEvents()
        assert dock.isFloating() is floating
        assert dock.widget() is panel and ui.adapter is backend
        assert ui.question.toPlainText() == "Preserve the visible draft"
        assert len(ui._session_cards) == 1 and not ui.egress.isChecked()
    dock.close()
    assert not action.isChecked() and dock.isHidden()
    action.trigger()
    assert dock.widget() is panel and action.isChecked()
    window.activateWindow()
    qt.processEvents()
    ui.question.setFocus()
    qt.processEvents()
    QTest.keyClick(ui.question, Qt.Key.Key_Escape)
    assert dock.isHidden() and not action.isChecked()
    assert not calls and backend.service is adapter.service
    window.close()


@pytest.mark.parametrize("floating,visible", [(False, True), (True, True), (True, False), (False, False)])
def test_restart_persistence(qt, tmp_path, monkeypatch, floating, visible):  # noqa: F811
    from PySide6.QtCore import Qt

    from gui.pyxcybsim_workbench.main_window import _layout_settings, create_main_window
    window, adapter, calls = workbench(tmp_path, monkeypatch)
    window.show()
    window._toggle_assistant(True)
    dock = window._assistant_dock
    window.resizeDocks([dock], [460], Qt.Orientation.Horizontal)
    qt.processEvents()
    width = dock.width()
    dock.setFloating(True)
    dock.resize(540, 700)
    dock.move(30, 40)
    qt.processEvents()
    float_size = dock.size()
    dock.setFloating(floating)
    qt.processEvents()
    window._toggle_assistant(visible)
    _layout_settings().setValue("unrelated/sentinel", "preserve")
    window.close()
    state = _layout_settings()
    assert state.value("main_window/assistant_v1/version") == "1"
    assert state.value("main_window/assistant_v1/floating", type=bool) is floating
    assert state.value("main_window/assistant_v1/visible", type=bool) is visible
    assert abs(state.value("main_window/assistant_v1/docked_width", type=int) - width) < 20
    other = create_main_window(project_root=adapter.project)
    other.show()
    qt.processEvents()
    restored = other._assistant_dock
    assert restored.isFloating() is floating and restored.isVisible() is visible
    if floating:
        assert restored.windowType() == Qt.WindowType.Window
        if restored.windowHandle() is not None:
            assert restored.windowHandle().transientParent() is None
        assert abs(restored.width() - float_size.width()) < 20
        assert abs(restored.height() - float_size.height()) < 40
    if visible:
        assert not other._llm_assist_panel.execution._session_cards
    else:
        assert not hasattr(other, "_llm_assist_panel")
    assert state.value("unrelated/sentinel") == "preserve" and not calls
    # A restart while docked must also retain the last detached geometry.
    other._toggle_assistant(True)
    restored.setFloating(True)
    qt.processEvents()
    assert abs(restored.width() - float_size.width()) < 20
    assert abs(restored.height() - float_size.height()) < 40
    other.close()


def test_legacy_layout_migration(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QSplitter, QWidget

    from gui.pyxcybsim_workbench.main_window import _layout_settings
    legacy = QSplitter(Qt.Orientation.Horizontal)
    legacy.addWidget(QWidget())
    legacy.addWidget(QWidget())
    legacy.resize(1320, 840)
    legacy.setSizes([850, 466])
    state = _layout_settings()
    old = legacy.saveState()
    state.setValue("main_window/workbench_assistant_splitter", old)
    state.setValue("main_window/assistant_visible", True)
    window, _, calls = workbench(tmp_path, monkeypatch)
    window.show()
    qt.processEvents()
    assert window._assistant_dock.isVisible() and not window._assistant_dock.isFloating()
    assert abs(window._assistant_dock.docked_width - 466) < 30
    window.close()
    assert state.value("main_window/workbench_assistant_splitter") == old
    assert state.value("main_window/assistant_v1/version") == "1" and not calls
    legacy.close()


@pytest.mark.parametrize("ending", ["result", "cancel", "hide", "close", "window", "destroy"])
def test_active_dock_transitions_and_late_results(qt, tmp_path, monkeypatch, ending):  # noqa: F811
    entered, release, completed = threading.Event(), threading.Event(), threading.Event()
    calls = []

    class Blocking(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            entered.set()
            release.wait(8)
            completed.set()
            return LLMResponse("delivered once", kwargs["model"], {})

    window, _, _ = workbench(tmp_path, monkeypatch, factory=lambda route: Blocking(route, []))
    window.show()
    window._toggle_assistant(True)
    dock, panel = window._assistant_dock, window._llm_assist_panel
    ui = panel.execution
    ui.question.setPlainText("A deliberate request")
    prepared = preview(qt, ui)
    assert not ui.timer.isActive() and not calls
    ui.send_button.click()
    until(qt, entered.is_set)
    job, backend = ui._job, ui.adapter
    try:
        for floating in (True, False, True):
            dock.setFloating(floating)
            qt.processEvents()
            assert ui._job is job and not job.token.cancelled
            assert ui.prepared is prepared and ui.adapter is backend and ui.timer.isActive()
        if ending == "result":
            release.set()
            until(qt, lambda: ui._job is None)
            assert "delivered once" in ui.result.toPlainText()
            assert not ui.timer.isActive()
        else:
            if ending == "cancel":
                ui.cancel_button.click()
            elif ending == "hide":
                window._toggle_assistant(False)
            elif ending == "close":
                dock.close()
            elif ending == "window":
                window.close()
            else:
                import shiboken6
                shiboken6.delete(window)
            assert job.token.cancelled
            release.set()
            until(qt, completed.is_set)
            if ending != "destroy":
                assert ui.prepared is None and not ui.result.toPlainText()
                assert not ui.timer.isActive()
        assert len(calls) == 1
    finally:
        release.set()
        if ending != "destroy":
            window.close()


@pytest.mark.parametrize("control_name", ["profile", "persona", "output"])
def test_form_wheel_and_deliberate_interaction(qt, tmp_path, control_name, request):  # noqa: F811
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    request.addfinalizer(panel.close)
    panel.resize(550, 650)
    panel.show()
    ui = panel.execution
    ui.tabs.setCurrentIndex(1)
    scroll = ui.tabs.widget(1)
    if control_name == "output":
        # Custom maximum is an explicit Conversation control since UX2-S2.
        ui.navigate(0)
        ui.output_preset.setCurrentIndex(4)
    control = getattr(ui, control_name)
    is_combo = control_name != "output"
    if is_combo:
        control.addItems(["deliberate-a", "deliberate-b"])
    if control_name == "persona":  # Profile and custom output use Conversation controls.
        scroll.ensureWidgetVisible(control)
    qt.processEvents()
    control.setFocus()
    before = control.currentIndex() if is_combo else control.value()
    position = scroll.verticalScrollBar().value()
    QTest.wheelEvent(panel.windowHandle(), control.mapTo(panel, control.rect().center()), QPoint(0, -120))
    qt.processEvents()
    after = control.currentIndex() if is_combo else control.value()
    assert before == after
    if control_name == "persona":
        assert scroll.verticalScrollBar().value() > position
        scroll.ensureWidgetVisible(control)
    control.setFocus()
    QTest.keyClick(control, Qt.Key.Key_Down)
    assert (control.currentIndex() if is_combo else control.value()) != before
    if is_combo:
        control.showPopup()
        # Native combo animation completes asynchronously after showPopup returns.
        until(qt, control.view().isVisible)
        assert control.view().isVisible()
        # A real mouse selection in the open popup remains available.
        index = control.model().index(2, 0)
        QTest.mouseClick(control.view().viewport(), Qt.MouseButton.LeftButton,
                         pos=control.view().visualRect(index).center())
        assert control.currentIndex() == 2
        control.addItems([f"Popup option {i}" for i in range(200)])
        control.showPopup()
        until(qt, control.view().isVisible)
        # Qt offscreen may replace the popup's native QWindow on reopen.
        # Deliver the wheel to its actual view, never a stale native handle.
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QWheelEvent
        viewport = control.view().viewport()
        popup_scroll = control.view().verticalScrollBar()
        popup_before = popup_scroll.value()
        wheel = QWheelEvent(QPointF(viewport.rect().center()),
                            QPointF(viewport.mapToGlobal(viewport.rect().center())),
                            QPoint(), QPoint(0, -120), Qt.MouseButton.NoButton,
                            Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
        qt.sendEvent(viewport, wheel)
        assert popup_scroll.value() > popup_before
        assert control.view().isVisible()
        QTest.keyClick(control.view(), Qt.Key.Key_Up)
        QTest.keyClick(control.view(), Qt.Key.Key_Return)
        assert control.currentIndex() != 2
    else:
        control.selectAll()
        QTest.keyClicks(control, "900")
        assert control.value() == 900
    assert not calls
    panel.close()


def test_idle_selection_invalidation_and_lazy_sections(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtWidgets import QPlainTextEdit, QToolButton

    window, adapter, calls = workbench(tmp_path, monkeypatch)
    window.show()
    window._toggle_assistant(True)
    ui = window._llm_assist_panel.execution
    until(qt, lambda: not window.property("project_tree_refresh_running"))
    source = adapter.project / "source.py"
    source.write_text("x = 1\n", encoding="utf-8")
    window.setProperty("selected_artifact_path", str(source))
    ui.current_button.click()
    ui.question.setPlainText("Explain")
    preview(qt, ui)
    assert not ui.timer.isActive()
    window.setProperty("selected_artifact_path", str(adapter.project / "other.py"))
    assert ui.prepared is None and not ui.send_button.isEnabled()
    ui.add_card("Lazy", (("First", "shown"), ("Second", "<script>plain text</script>")))
    card = ui._session_cards[-1]
    assert len(card.findChildren(QPlainTextEdit)) == 0
    ui.show_audit_records()
    card.findChildren(QToolButton)[0].click()
    assert len(card.findChildren(QPlainTextEdit)) == 1
    toggle = card.findChildren(QToolButton)[1]
    toggle.click()
    editors = card.findChildren(QPlainTextEdit)
    assert len(editors) == 2 and editors[1].toPlainText() == "<script>plain text</script>"
    toggle.click()
    toggle.click()
    assert card.findChildren(QPlainTextEdit) == editors
    assert source.read_text() == "x = 1\n" and not calls
    window.close()


def test_remote_preview_docking_never_grants_consent(qt, tmp_path, monkeypatch):  # noqa: F811
    window, _, calls = workbench(tmp_path, monkeypatch, remote=True)
    window.show()
    window._toggle_assistant(True)
    ui, dock = window._llm_assist_panel.execution, window._assistant_dock
    ui.question.setPlainText("Remote requires deliberate consent")
    prepared = preview(qt, ui)
    for floating in (True, False):
        dock.setFloating(floating)
        qt.processEvents()
        assert ui.prepared is prepared and not ui.egress.isChecked() and not calls
    ui.egress.setChecked(True)
    dock.setFloating(True)
    qt.processEvents()
    assert ui.prepared is prepared and ui.egress.isChecked() and not calls
    dock.close()
    assert ui.prepared is None and not ui.egress.isChecked()
    window.close()


def test_retained_source_freshness_across_presentations(qt, tmp_path, monkeypatch):  # noqa: F811
    from test_workbench_llm_workflows import _r1_complete, workflow_setup

    from gui.pyxcybsim_workbench.main_window import create_main_window
    from gui.pyxcybsim_workbench.services.llm_assist_service import SourceFreshness

    adapter, inputs, calls = workflow_setup(tmp_path)
    monkeypatch.setattr(
        "gui.pyxcybsim_workbench.services.llm_assist_service.create_assistance_service",
        lambda root: adapter.service,
    )
    window = create_main_window(project_root=adapter.project)
    window.show()
    window._toggle_assistant(True)
    ui, dock = window._llm_assist_panel.execution, window._assistant_dock
    card = _r1_complete(qt, ui, inputs)
    original = card.workflow
    dock.setFloating(True)
    inputs.target_path.write_text("changed = 9\n", encoding="utf-8")
    ui.refresh_retained_cards()
    assert card.freshness is SourceFreshness.STALE_SOURCE_CHANGED
    dock.setFloating(False)
    window._toggle_assistant(False)
    inputs.target_path.write_bytes(original.original_source.encode("utf-8"))
    window._toggle_assistant(True)
    assert card.freshness is SourceFreshness.CURRENT and card.workflow is original
    assert len(calls) == 1
    window.close()


@pytest.mark.parametrize("geometry", ["garbage", 42, True, ["garbage"], {"bad": "value"}, b"", b"garbage"])
@pytest.mark.parametrize("startup_floating", [True, False])
def test_r1_corrupt_geometry_is_optional(qt, tmp_path, monkeypatch, geometry, startup_floating):  # noqa: F811
    from PySide6.QtCore import QByteArray
    from PySide6.QtWidgets import QDockWidget

    from gui.pyxcybsim_workbench.main_window import _layout_settings

    state = _layout_settings()
    prefix = "main_window/assistant_v1/"
    state.setValue(prefix + "version", "1")
    state.setValue(prefix + "visible", True)
    state.setValue(prefix + "floating", startup_floating)
    state.setValue(prefix + "floating_geometry", geometry)
    state.setValue("unrelated/sentinel", "retain")
    attempts = []
    original = QDockWidget.restoreGeometry

    def observe(dock, value):
        assert isinstance(value, QByteArray)
        attempts.append(value)
        return original(dock, value)

    monkeypatch.setattr(QDockWidget, "restoreGeometry", observe)
    window, _, calls = workbench(tmp_path, monkeypatch)
    try:
        window.show()
        dock = window._assistant_dock
        panel, backend = dock.widget(), dock.widget().execution.adapter
        if not startup_floating:
            dock.setFloating(True)
        qt.processEvents()
        assert dock.isVisible() and dock.isFloating()
        available = dock.screen().availableGeometry()
        assert 360 <= dock.width() <= available.width()
        assert 200 <= dock.height() <= available.height()
        assert available.intersects(dock.frameGeometry())
        assert len(attempts) == (1 if isinstance(geometry, bytes) and geometry else 0)
        assert dock.floating_geometry is None or isinstance(dock.floating_geometry, QByteArray)
        assert dock.widget() is panel and panel.execution.adapter is backend and not calls
        # Failed optional data does not clear unrelated preferences or the
        # original stored value during startup/presentation.
        assert state.value("unrelated/sentinel") == "retain"
        assert state.value(prefix + "floating_geometry") == geometry
        dock.setFloating(False)
        dock.setFloating(True)
        qt.processEvents()
        assert dock.isVisible() and not calls
    finally:
        window.close()
    assert state.value("unrelated/sentinel") == "retain"
    assert isinstance(state.value(prefix + "floating_geometry"), QByteArray)


@pytest.mark.parametrize("failure", ["rejected", TypeError, ValueError, RuntimeError])
def test_r1_restore_rejection_or_exception_uses_fallback(qt, tmp_path, monkeypatch, failure):  # noqa: F811
    from PySide6.QtCore import QByteArray
    from PySide6.QtWidgets import QDockWidget

    from gui.pyxcybsim_workbench.main_window import _layout_settings

    state = _layout_settings()
    prefix = "main_window/assistant_v1/"
    for key, value in (("version", "1"), ("floating", True), ("visible", True),
                       ("floating_geometry", QByteArray(b"invalid native data"))):
        state.setValue(prefix + key, value)
    attempts = []

    def reject(dock, value):
        attempts.append(value)
        if failure != "rejected":
            raise failure("fixture restore failure")
        return False

    monkeypatch.setattr(QDockWidget, "restoreGeometry", reject)
    window, _, calls = workbench(tmp_path, monkeypatch)
    try:
        window.show()
        qt.processEvents()
        dock = window._assistant_dock
        assert dock.isFloating() and dock.isVisible() and len(attempts) == 1
        assert dock.width() >= 360 and dock.height() >= 200 and not calls
        dock.floating_geometry = QByteArray(b"subsequent data")
        dock.setFloating(False)
        dock.setFloating(True)
        qt.processEvents()
        assert len(attempts) == 2 and dock.isVisible()
    finally:
        window.close()


def test_r1_valid_byte_geometry_is_restored(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtWidgets import QDockWidget

    from gui.pyxcybsim_workbench.main_window import _layout_settings

    saved = QDockWidget()
    saved.setFloating(True)
    saved.setGeometry(30, 40, 520, 700)
    geometry = saved.saveGeometry()
    saved.close()
    state = _layout_settings()
    prefix = "main_window/assistant_v1/"
    for key, value in (("version", "1"), ("floating", True), ("visible", True),
                       ("floating_geometry", bytes(geometry))):
        state.setValue(prefix + key, value)
    window, _, calls = workbench(tmp_path, monkeypatch)
    try:
        window.show()
        qt.processEvents()
        dock = window._assistant_dock
        assert dock.size() == saved.size() and dock.isFloating() and not calls
        dock.setFloating(False)
        dock.setFloating(True)
        qt.processEvents()
        assert dock.size() == saved.size()
    finally:
        window.close()


def test_r1_compact_icon_tracks_theme(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QAction, QIcon, QPalette
    from PySide6.QtWidgets import QStyle, QStyleOptionToolButton, QToolButton

    window, _, calls = workbench(tmp_path, monkeypatch)
    window.show()
    window._toggle_assistant(True)
    button = window.findChild(QToolButton, "quick_toggle_assistant")
    action = window.findChild(QAction, "action_llm_assist")
    panel = window._llm_assist_panel
    backend = panel.execution.adapter
    identity = (action.shortcut().toString(), action.toolTip(), action.isChecked(), button.accessibleName())
    images = []
    try:
        for theme in ("light", "dark", "light"):
            window.findChild(QAction, "action_theme_" + theme).trigger()
            qt.processEvents()
            button.ensurePolished()
            option = QStyleOptionToolButton()
            button.initStyleOption(option)
            content = button.style().subControlRect(QStyle.ComplexControl.CC_ToolButton, option,
                                                   QStyle.SubControl.SC_ToolButton, button)
            assert button.size() == QSize(22, 18) and button.iconSize() == QSize(16, 16)
            assert content.width() >= 16 and content.height() >= 16
            required = button.style().sizeFromContents(QStyle.ContentsType.CT_ToolButton, option,
                                                       QSize(16, 16), button)
            neighbor = window.findChild(QToolButton, "quick_toggle_monitor")
            neighbor_option = QStyleOptionToolButton()
            neighbor.initStyleOption(neighbor_option)
            compact = neighbor.style().sizeFromContents(QStyle.ContentsType.CT_ToolButton,
                                                        neighbor_option, QSize(16, 16), neighbor)
            assert required == compact  # No extra generic padding relative to panel controls.
            image = action.icon().pixmap(QSize(16, 16), QIcon.Mode.Normal, QIcon.State.On).toImage()
            foreground = button.palette().color(QPalette.ColorRole.ButtonText)
            opaque = [image.pixelColor(x, y) for y in range(image.height())
                      for x in range(image.width()) if image.pixelColor(x, y).alpha() >= 128]
            assert len(opaque) >= 16  # The symbol has a usable raster footprint.
            # Scaling antialiased premultiplied pixels introduces rounding.
            assert all(abs(color.red() - foreground.red()) <= 3
                       and abs(color.green() - foreground.green()) <= 3
                       and abs(color.blue() - foreground.blue()) <= 3 for color in opaque), (
                           theme, foreground.getRgb(), {color.getRgb() for color in opaque})
            assert foreground.lightness() > 160 if theme == "dark" else foreground.lightness() < 100
            images.append(image)
            assert identity == (action.shortcut().toString(), action.toolTip(), action.isChecked(),
                                button.accessibleName())
            assert window._llm_assist_panel is panel and panel.execution.adapter is backend and not calls
        assert images[0] != images[1] and images[0] == images[2]
    finally:
        window.close()


def test_floating_window_ownership_and_shortcuts(qt, tmp_path, monkeypatch):  # noqa: F811
    """Offscreen Qt coverage; native HWND/order checks use the diagnostic tool."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    window, _, calls = workbench(tmp_path, monkeypatch)
    window.show()
    window._toggle_assistant(True)
    dock = window._assistant_dock
    panel, backend = dock.widget(), dock.widget().execution.adapter
    question = panel.execution.question
    question.setPlainText("Retain this draft")
    try:
        for _ in range(2):
            dock.setFloating(True)
            qt.processEvents()
            assert dock.windowType() == Qt.WindowType.Window
            assert not dock.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
            assert dock.windowHandle().transientParent() is None
            assert dock.parentWidget() is window and dock.widget() is panel
            assert panel.execution.adapter is backend and dock.isVisible()
            dock.activateWindow()
            question.setFocus()
            qt.processEvents()
            QTest.keyClick(question, Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier)
            QTest.keyClicks(question, "!")
            assert question.toPlainText().endswith("!")
            QTest.keyClick(question, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier
                           | Qt.KeyboardModifier.AltModifier)
            assert dock.isHidden() and not dock.toggleViewAction().isChecked()
            window.activateWindow()
            qt.processEvents()
            QTest.keyClick(window, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier
                           | Qt.KeyboardModifier.AltModifier)
            qt.processEvents()
            assert dock.isVisible() and dock.windowHandle().transientParent() is None
            # Qt can reapply Tool flags while finishing a native docking drag,
            # without another topLevelChanged signal (already floating).
            dock.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.WindowTitleHint)
            dock.show()
            qt.processEvents()
            assert dock.windowType() == Qt.WindowType.Window
            assert dock.windowHandle().transientParent() is None
            dock.setFloating(False)
            qt.processEvents()
            assert not dock.isWindow() and dock.parentWidget() is window
            assert dock.widget() is panel and not calls
        dock.setFloating(True)
        window.close()
        qt.processEvents()
        assert not dock.isVisible()  # No surviving independent window on Workbench close.
    finally:
        window.close()


def test_windows_floating_assistant_reserves_only_the_current_dock_width(
    native_qt, tmp_path, monkeypatch,  # noqa: F811
):
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QToolButton

    if native_qt.platformName() != "windows":
        pytest.skip("The Workbench width reservation is for native Windows docking")
    window, _, calls = workbench(tmp_path, monkeypatch)
    window.show()
    window._toggle_assistant(True)
    dock = window._assistant_dock
    panel = dock.widget()
    presentation = dock.findChild(QAction, "action_float_assistant")
    monitor = window.findChild(QToolButton, "quick_toggle_monitor")
    panel.execution.question.setPlainText("Keep the draft through docking")
    native_qt.processEvents()
    docked_min = window.minimumSizeHint().width()
    available = window.screen().availableGeometry().width() - (window.frameGeometry().width() - window.width())
    try:
        if available < docked_min:
            pytest.skip("The display cannot fit the full Workbench and dock")
        assert monitor.isChecked()
        presentation.trigger()
        until(native_qt, lambda: window.minimumWidth() >= docked_min)
        window.resize(docked_min - 150, window.height())
        assert dock.isFloating() and window.width() >= docked_min

        floating_size = dock.size()
        monitor.click()
        until(native_qt, lambda: window.minimumWidth() < docked_min)
        smaller_min = window.minimumWidth()
        assert dock.size() == floating_size
        window._toggle_assistant(False)
        until(native_qt, lambda: 0 < window.minimumWidth() < smaller_min)
        window.resize(smaller_min - 100, window.height())
        assert window.width() < smaller_min
        window._toggle_assistant(True)
        until(native_qt, lambda: window.width() >= smaller_min)
        presentation.trigger()
        assert not dock.isFloating() and dock.widget() is panel
        assert panel.execution.question.toPlainText() == "Keep the draft through docking"
        assert not calls and panel.execution._job is None
    finally:
        window.close()


@pytest.mark.parametrize("initially_visible", [True, False])
def test_floating_window_unowned_at_first_native_show(qt, tmp_path, monkeypatch, initially_visible):  # noqa: F811
    """Late clearing can pass a final Qt assertion but leave a stale HWND owner."""
    from PySide6.QtCore import QEvent, QObject, Qt

    window, _, calls = workbench(tmp_path, monkeypatch)
    window.show()
    window._toggle_assistant(initially_visible)
    dock = window._assistant_dock
    observed, handles = [], []

    class Watch(QObject):
        def eventFilter(self, obj, event):  # noqa: N802
            if event.type() == QEvent.Type.Show:
                handle = dock.windowHandle()
                if handle is not None and handle not in handles:
                    handles.append(handle)

                    def shown(visible):
                        if visible and dock.windowType() == Qt.WindowType.Window:
                            observed.append(handle.transientParent())

                    handle.visibleChanged.connect(shown)
            return False

    watch = Watch(window)
    dock.installEventFilter(watch)
    try:
        for _ in range(2):
            dock.setFloating(True)
            if not initially_visible:
                assert dock.isHidden()  # Configuring flags must not reveal a hidden Assistant.
            window._toggle_assistant(True)
            qt.processEvents()
            assert observed and all(parent is None for parent in observed)
            assert dock.isVisible() and dock.parentWidget() is window and not calls
            dock.setFloating(False)
            window._toggle_assistant(initially_visible)
            observed.clear()
    finally:
        dock.removeEventFilter(watch)
        window.close()

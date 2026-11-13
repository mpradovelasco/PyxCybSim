"""Focused R2 review recovery through native-capable Workbench callbacks/payloads."""
import json
import socket

import pytest
from test_workbench_llm_execution import until
from test_workbench_llm_ux1 import workbench

from core.llm import contracts as c
from core.llm.client import CancellationToken
from tests.gui.test_workbench_sources_ux1 import qt as qt

pytestmark = pytest.mark.sandbox


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("Unexpected real network")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


@pytest.fixture
def case(qt, tmp_path, monkeypatch):
    window, adapter, calls = workbench(tmp_path, monkeypatch, remote=True)
    window.resize(1280, 900)
    window.show()
    window._toggle_assistant(True)
    dock = window._assistant_dock
    dock.setFloating(True)
    dock.resize(480, 700)
    ui = window._llm_assist_panel.execution
    until(qt, lambda: ui._job is None)
    yield window, ui, adapter, calls
    window.close()
    qt.processEvents()


def click(control):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    QTest.mouseClick(control, Qt.MouseButton.LeftButton)


def attach(qt, monkeypatch, ui, paths, excerpt=None):
    from PySide6.QtWidgets import QFileDialog, QInputDialog, QPushButton
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a, **k: ([str(p) for p in paths], ""))
    if excerpt is not None:
        monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: (excerpt, True))
    click(ui.excerpt_button if excerpt is not None else next(
        button for button in ui.findChildren(QPushButton) if button.text() == "Attach…"))
    until(qt, lambda: ui._job is None)


def send_to_consent(qt, ui):
    click(ui.normal_send_button)
    until(qt, lambda: ui._job is None)


def accept(qt, ui):
    assert ui._consent_prepared is not None
    click(ui.consent_accept)
    until(qt, lambda: ui._job is None)


def payload(calls):
    return json.loads(calls[-1][1]["user"])["context"]


@pytest.mark.parametrize("resolution", ["excerpt", "replace", "omit"])
def test_reject_a_accept_b_requires_explicit_resolution(case, qt, monkeypatch, resolution):
    _, ui, adapter, calls = case
    required = adapter.project / "required.modelspec"
    supplement = adapter.project / "supplement.py"
    required.write_bytes(b"#" * 96001)
    supplement.write_bytes(b"x = 1\r\n")
    draft = "Explain required.modelspec together with supplement.py"
    ui.question.setPlainText(draft)
    attach(qt, monkeypatch, ui, [required])
    attach(qt, monkeypatch, ui, [supplement])
    assert ui._context_rejection and "required.modelspec" in ui.notice.text()
    send_to_consent(qt, ui)
    assert not calls and ui.prepared is None and ui.question.toPlainText() == draft
    assert [item.text for item in ui._attachments] == ["x = 1\r\n"]
    if resolution == "excerpt":
        attach(qt, monkeypatch, ui, [required], "0:20000")
        expected = ["#" * 20000, "x = 1\r\n"]
    elif resolution == "replace":
        required.write_bytes(b"# current required source\r\n")
        attach(qt, monkeypatch, ui, [required])
        expected = ["# current required source\r\n", "x = 1\r\n"]
    else:
        click(ui.dismiss_context_button)
        expected = ["x = 1\r\n"]
    assert not ui._context_rejection and ui.question.toPlainText() == draft
    send_to_consent(qt, ui)
    assert not calls and ui._consent_prepared is not None
    accept(qt, ui)
    assert len(calls) == 1 and [item["text"] for item in payload(calls)] == expected
    assert ui.conversation.turns[-1].status == "completed"


def test_multiple_rejections_resolve_independently_and_preserve_batch_success(case, qt, monkeypatch):
    from PySide6.QtWidgets import QInputDialog
    _, ui, adapter, calls = case
    first, second, good = (adapter.project / name for name in ("first.modelspec", "second.experimentspec", "good.py"))
    first.write_bytes(b"a" * 96001)
    second.write_bytes(b"b" * 96001)
    good.write_bytes(b"good = 1\r\n")
    ui.question.setPlainText("Keep all requested sources unless explicitly omitted")
    attach(qt, monkeypatch, ui, [first, good, second])
    assert len(ui._attachment_rejections) == 2 and len(ui._attachments) == 1
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **k: (a[3][0], True))
    click(ui.dismiss_context_button)
    assert len(ui._attachment_rejections) == 1 and "second" in ui.notice.text()
    send_to_consent(qt, ui)
    assert not calls and ui._consent_prepared is None
    attach(qt, monkeypatch, ui, [second], "1:20")
    send_to_consent(qt, ui)
    assert not calls
    accept(qt, ui)
    assert [item["text"] for item in payload(calls)] == ["good = 1\r\n", "b" * 19]


@pytest.mark.parametrize("resolution", ["whole", "excerpt", "omit"])
def test_changed_source_recovery_replaces_snapshot_even_if_length_changes(case, qt, monkeypatch, resolution):
    _, ui, adapter, calls = case
    source = adapter.project / "source.py"
    source.write_bytes(b"old = 1\r\n")
    attach(qt, monkeypatch, ui, [source])
    ui.question.setPlainText("Review current source")
    source.write_bytes(b"new_value = 234\r\n")
    send_to_consent(qt, ui)
    assert not calls and "changed" in ui.notice.text().lower()
    if resolution == "omit":
        click(ui.dismiss_context_button)
        expected = []
    else:
        attach(qt, monkeypatch, ui, [source], "0:9" if resolution == "excerpt" else None)
        assert len(ui._attachments) == 1
        expected = ["new_value" if resolution == "excerpt" else "new_value = 234\r\n"]
    send_to_consent(qt, ui)
    assert not calls
    accept(qt, ui)
    assert len(calls) == 1 and [item["text"] for item in payload(calls)] == expected


def test_distinct_excerpts_duplicate_selection_remove_and_reattach(case, qt, monkeypatch):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtTest import QTest
    _, ui, adapter, calls = case
    source = adapter.project / "ranges.modelspec"
    source.write_bytes(b"AAAABBBBCCCCDDDD")
    attach(qt, monkeypatch, ui, [source], "0:4")
    attach(qt, monkeypatch, ui, [source], "8:12")
    attach(qt, monkeypatch, ui, [source], "0:4")
    assert [(item.start, item.end) for item in ui._attachments] == [(0, 4), (8, 12)]
    def remove_first():
        menu = ui.attachment_menu
        QTest.mouseClick(menu, Qt.MouseButton.LeftButton, pos=menu.actionGeometry(menu.actions()[0]).center())
    QTimer.singleShot(10, remove_first)
    click(ui.attachment_button)
    assert [item.text for item in ui._attachments] == ["CCCC"]
    attach(qt, monkeypatch, ui, [source], "0:4")
    source.write_bytes(b"EEEEBBBBFFFFDDDD")
    ui.question.setPlainText("Review both exact excerpts")
    send_to_consent(qt, ui)
    assert not calls
    attach(qt, monkeypatch, ui, [source], "0:4")
    send_to_consent(qt, ui)
    assert not calls and "changed" in ui.notice.text().lower()
    attach(qt, monkeypatch, ui, [source], "8:12")
    send_to_consent(qt, ui)
    accept(qt, ui)
    assert [item["text"] for item in payload(calls)] == ["EEEE", "FFFF"]
    assert [item["truncated"] for item in payload(calls)] == [True, True]


def test_freshness_after_preparation_and_old_authorization_cannot_be_reused(case, qt, monkeypatch):
    _, ui, adapter, calls = case
    source = adapter.project / "source.py"
    source.write_bytes(b"old = 1\r\n")
    attach(qt, monkeypatch, ui, [source])
    ui.question.setPlainText("Review exact source")
    send_to_consent(qt, ui)
    old = ui.prepared
    authorization = adapter.service.authorize(old.shared, explicit_action=True, remote_egress_confirmed=True)
    source.write_bytes(b"new = 22\r\n")
    accept(qt, ui)
    assert not calls and ui._context_rejection
    ui.question.setPlainText("Draft survives recovery")
    attach(qt, monkeypatch, ui, [source])
    send_to_consent(qt, ui)
    assert ui.prepared.preview.preview_hash != old.preview.preview_hash
    rejected = adapter.execute(ui.prepared, authorization, cancellation=CancellationToken())
    assert rejected.result.status is c.CompletionStatus.FAILED
    assert "authorization_rejected" in rejected.diagnostics
    assert not calls and ui.question.toPlainText() == "Draft survives recovery"
    accept(qt, ui)
    assert [item["text"] for item in payload(calls)] == ["new = 22\r\n"]


def test_collection_rejection_tracks_current_set_and_requires_explicit_removal(case, qt, monkeypatch):
    from PySide6.QtWidgets import QInputDialog
    _, ui, adapter, calls = case
    paths = [adapter.project / f"file{index:02}.py" for index in range(20)]
    for index, path in enumerate(paths):
        path.write_bytes((f"# {index}\r\n" + "α" * 60000).encode("utf-8"))
    ui.question.setPlainText("Preserve this draft while correcting the collection")
    attach(qt, monkeypatch, ui, paths)
    assert len(ui._attachments) == 20  # O2 remains an ingestion-limit observation.
    assert ui._context_rejection and "2,000,000" in ui.notice.text()
    send_to_consent(qt, ui)
    assert not calls and ui.prepared is None
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **k: ("All attachments", True))
    click(ui.dismiss_context_button)
    assert not ui._attachments and not ui._context_rejection
    attach(qt, monkeypatch, ui, [paths[0]])
    send_to_consent(qt, ui)
    assert not calls
    accept(qt, ui)
    assert [item["text"] for item in payload(calls)] == [paths[0].read_bytes().decode("utf-8")]


def test_batch_keeps_existing_absolute_path_acceptance_policy(case):
    _, _, adapter, calls = case
    result = adapter.attachments(["relative.modelspec"])
    assert not result.accepted and len(result.rejected) == 1
    assert result.rejected[0].diagnostic == "absolute_attachment_required"
    assert not calls


@pytest.mark.parametrize("floating,width,height", [(True, 480, 700), (True, 420, 640), (False, 480, 700)])
@pytest.mark.parametrize("intent", ["explain", "review"])
def test_combined_native_geometry_accessibility_and_details(case, qt, monkeypatch, floating, width, height, intent):
    from PySide6.QtCore import QCoreApplication, QEvent, Qt
    from PySide6.QtGui import QAccessible, QFont
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialog, QFileDialog
    window, ui, adapter, calls = case
    # Match the independent Windows measurements, rather than the inherited 9pt fixture.
    qt.setFont(QFont("Segoe UI", 10))
    dock = window._assistant_dock
    dock.setFloating(floating)
    if floating:
        dock.resize(width, height)
    else:
        window.resize(1360, height + 54)  # The main toolbar/status area occupies 54 logical pixels.
        window.resizeDocks([dock], [width], Qt.Orientation.Horizontal)
    assert ui._listing_result is None  # This source-recovery case performs no Refresh.
    ui.intent.setCurrentIndex(ui.intent.findData("technical_review" if intent == "review" else intent))
    source = adapter.project / "reading.py"
    source.write_bytes(b"x = 1\r\n")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(source), ""))
    assert ui.workflow_picker.text() == "Select source file…"
    click(ui.workflow_picker)
    bad = adapter.project / "required.modelspec"
    bad.write_bytes(b"#" * 96001)
    draft = f"{intent.title()} the selected source"
    ui.question.setPlainText(draft)
    attach(qt, monkeypatch, ui, [bad])
    qt.processEvents()
    for name in ("profile", "selection_envelope", "question"):
        control = getattr(ui, name)
        assert QAccessible.queryAccessibleInterface(control).text(QAccessible.Text.Name)
    for control in (ui.profile, ui.model, ui.intent, ui.effort, ui.output_preset, ui.output_mode,
                    ui.selection_envelope, ui.excerpt_button, ui.workflow_picker, ui.target,
                    ui.dismiss_context_button, ui.normal_send_button, ui.cancel_button):
        assert control.isVisible()
        assert control.height() >= control.minimumSizeHint().height(), control.objectName() or control.text()
        assert ui.rect().contains(control.mapTo(ui, control.rect().topLeft()))
        assert ui.rect().contains(control.mapTo(ui, control.rect().bottomRight()))
    print("REVIEW_RECOVERY_GEOMETRY=" + json.dumps(dict(intent=intent, floating=floating, width=dock.width(), height=dock.height(),
        transcript=[ui.session.viewport().width(), ui.session.viewport().height()], composer=ui.question.height(),
        qpa=qt.platformName(), dpi=dock.screen().logicalDotsPerInch(), dpr=dock.devicePixelRatioF())))
    assert ui.question.height() >= 65
    assert ui.session.viewport().height() >= (140 if height == 640 else 195)
    click(ui.request_details_button)
    qt.processEvents()
    assert ui.request_details_dialog.isVisible() and not ui.capacity_status.isVisible()
    click(ui.request_advanced_toggle)
    qt.processEvents()
    assert ui.capacity_status.isVisible()
    assert ui._listing_result is None and not ui.listing_feedback.isVisible()
    QTest.keyClick(ui.request_details_dialog, Qt.Key.Key_Escape)
    qt.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not ui.findChildren(QDialog)
    assert ui.request_details_button.hasFocus()
    ui.profile.setFocus()
    QTest.keyClick(ui.profile, Qt.Key.Key_Tab)
    assert ui.focusWidget() is not None and not ui.profile.hasFocus()
    assert not calls and ui.question.toPlainText() == draft

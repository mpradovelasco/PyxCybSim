"""Licensing presentation uses product bytes, independently of active projects."""
import os
from pathlib import Path

import pytest

from gui.pyxcybsim_workbench.services import workbench_info_service as info

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("installed", [False, True])
def test_notices_resolve_from_module_not_project(monkeypatch, tmp_path, installed):
    product = tmp_path / "product"
    application = product / "app" if installed else product
    module = application / "gui/pyxcybsim_workbench/services/workbench_info_service.py"
    module.parent.mkdir(parents=True)
    module.touch()
    if installed:
        (product / "python").mkdir()
        (product / "python/python.exe").touch()
        monkeypatch.setattr(info.sys, "executable", str(product / "python/python.exe"))
        # The notice location must not depend on a provenance file surviving.
        (application / "THIRD_PARTY_NOTICES.md").write_text("wrong app file", encoding="utf-8")
    expected = product / "THIRD_PARTY_NOTICES.md"
    expected.write_text("# Delivered notices\nCopyright π\n", encoding="utf-8")
    project = tmp_path / "unrelated-project"
    project.mkdir()
    (project / expected.name).write_text("WRONG PROJECT FILE", encoding="utf-8")
    monkeypatch.setattr(info, "__file__", str(module))
    monkeypatch.chdir(project)
    assert info.third_party_notices_path() == expected
    assert info.load_third_party_notices() == expected.read_text(encoding="utf-8")


def test_source_checkout_named_app_does_not_load_parent_notices(monkeypatch, tmp_path):
    root = tmp_path / "app"
    module = root / "gui/pyxcybsim_workbench/services/workbench_info_service.py"
    module.parent.mkdir(parents=True)
    module.touch()
    (tmp_path / "THIRD_PARTY_NOTICES.md").write_text("wrong parent", encoding="utf-8")
    (root / "THIRD_PARTY_NOTICES.md").write_text("source checkout", encoding="utf-8")
    monkeypatch.setattr(info, "__file__", str(module))
    assert info.load_third_party_notices() == "source checkout"


def test_missing_notice_never_falls_back_to_cwd(monkeypatch, tmp_path):
    monkeypatch.setattr(info, "third_party_notices_path", lambda: tmp_path / "missing/THIRD_PARTY_NOTICES.md")
    (tmp_path / "THIRD_PARTY_NOTICES.md").write_text("not the product", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(info.NoticesContentError, match="Could not read the product's THIRD_PARTY_NOTICES.md"):
        info.load_third_party_notices()


def test_unreadable_notice_is_diagnostic(monkeypatch, tmp_path):
    monkeypatch.setattr(info, "third_party_notices_path", lambda: tmp_path / "THIRD_PARTY_NOTICES.md")
    def denied(*args, **kwargs):
        raise PermissionError("controlled fixture")
    monkeypatch.setattr(Path, "read_text", denied)
    with pytest.raises(info.NoticesContentError, match="controlled fixture"):
        info.load_third_party_notices()


@pytest.fixture
def qt_app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    application = QApplication.instance() or QApplication([])
    yield application


def test_about_opens_internal_notices_viewer(qt_app, tmp_path):
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QAccessible
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QPushButton, QWidget

    from gui.pyxcybsim_workbench import main_window

    path = info.third_party_notices_path()
    original = path.read_bytes()
    (tmp_path / path.name).write_text("WRONG PROJECT FILE", encoding="utf-8")
    owner = QWidget()
    dialog = main_window._create_about_dialog(owner, tmp_path)
    assert "BSD-3-Clause" in dialog.findChild(QLabel, "about_detail").text()
    button = dialog.findChild(QPushButton, "about_third_party_notices")
    assert QAccessible.queryAccessibleInterface(button).text(QAccessible.Text.Name) == "Third-party licenses and notices"
    assert button.toolTip() == "Read the product's THIRD_PARTY_NOTICES.md offline"
    observed = {}

    def inspect():
        viewer = qt_app.activeModalWidget()
        text = viewer.findChild(QPlainTextEdit, "third_party_notices_text")
        observed["title"] = viewer.windowTitle()
        observed["read_only"] = text.isReadOnly()
        observed["content"] = text.toPlainText()
        viewer.reject()

    QTimer.singleShot(0, inspect)
    button.click()
    assert observed == {
        "title": "Third-party licenses and notices — THIRD_PARTY_NOTICES.md",
        "read_only": True,
        "content": path.read_text(encoding="utf-8-sig"),
    }
    assert path.read_bytes() == original
    dialog.close()
    owner.close()


@pytest.mark.parametrize("missing", [False, True])
def test_notices_viewer_plain_read_only_and_failure(qt_app, monkeypatch, missing):
    from PySide6.QtWidgets import QPlainTextEdit, QWidget
    from gui.pyxcybsim_workbench import main_window
    contents = "# Notice\n<script>literal only</script> π"
    def load():
        if missing:
            raise info.NoticesContentError("Could not read the product's THIRD_PARTY_NOTICES.md")
        return contents
    monkeypatch.setattr(main_window, "load_third_party_notices", load)
    owner = QWidget()
    dialog = main_window._create_third_party_notices_dialog(owner)
    text = dialog.findChild(QPlainTextEdit, "third_party_notices_text")
    assert text.isReadOnly()
    assert text.toPlainText() == ("Could not read the product's THIRD_PARTY_NOTICES.md" if missing else contents)
    assert bool(text.property("notice_load_failed")) == missing
    dialog.close()
    owner.close()

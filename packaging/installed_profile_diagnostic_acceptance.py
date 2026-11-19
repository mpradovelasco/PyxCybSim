"""Narrow RC11 installed diagnostic/recovery check; no provider or scientific execution."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    root = Path(sys.executable).resolve().parents[1]
    assert Path(sys.executable).resolve() == root / "python/python.exe"
    assert sys.flags.isolated and sys.dont_write_bytecode
    assert not args.report.exists()
    assert not args.report.resolve().is_relative_to(root), "Keep evidence outside the frozen product"
    import core
    assert Path(core.__file__).resolve().is_relative_to(root / "app")
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QPlainTextEdit
    from gui.pyxcybsim_workbench.app import create_application, create_workbench_window
    from gui.pyxcybsim_workbench import main_window
    from gui.pyxcybsim_workbench.services.workbench_info_service import load_third_party_notices

    requests = []
    def deny_network(*_args, **_kwargs):
        requests.append("unexpected socket connection")
        raise AssertionError("This qualification must not contact any endpoint")

    report = {"status": "PASS", "evidence_class": "NATIVE_INSTALLED_PRODUCT", "cases": {},
              "unexpected_external_requests": 0, "root": str(root)}
    with tempfile.TemporaryDirectory(prefix="pyx-rc11-") as temporary:
        scratch = Path(temporary)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(scratch / "qt"))
        qt = create_application(["RC11 installed diagnostic"])
        assert qt.platformName() == "windows", "A native clean Windows desktop is required"
        with patch("socket.socket.connect", deny_network), patch("socket.socket.connect_ex", deny_network), patch.object(
                main_window, "_layout_settings", lambda: QSettings(str(scratch / "layout.ini"), QSettings.Format.IniFormat)):
            for mode in ("external", "no-project"):
                # Fresh default USER scope each time; the actual service factory is retained.
                user_base = scratch / mode / "local"
                with patch.dict(os.environ, {"LOCALAPPDATA": str(user_base)}):
                    window = create_workbench_window(project_root=root)
                    try:
                        window.show()
                        window._toggle_assistant(True)
                        qt.processEvents()
                        ui = window._llm_assist_panel.execution
                        for action in (ui.manage_profiles, ui.configure_storage):
                            action()
                            assert "points inside the PyxCybSim installation" in ui.status.text()
                            assert '"Use this project association"' in ui.status.text()
                        assert not (user_base / "PyxCybSim/llm/settings.json").exists()
                        external = scratch / mode / "project"
                        external.mkdir(parents=True)
                        ui.project_edit.setText(str(external) if mode == "external" else "")
                        ui.apply_project()
                        ui.manage_profiles()
                        editor = ui.profile_editor
                        assert editor is not None and editor.service.names == ()
                        editor.name.setText("rc11-first-profile")
                        editor.generation.model.setText("synthetic-model")
                        editor.generation.attested.setChecked(True)
                        editor.save()
                        assert editor.service.names == ("rc11-first-profile",)
                        assert (user_base / "PyxCybSim/llm/settings.json").is_file()
                        editor.reject()
                        # Use the real existing About and internal viewer.
                        about = main_window._create_about_dialog(window, None)
                        about.show()
                        notices = main_window._create_third_party_notices_dialog(about)
                        notices.show()
                        qt.processEvents()
                        viewer = notices.findChild(QPlainTextEdit)
                        assert viewer is not None and viewer.isReadOnly()
                        assert viewer.toPlainText() == load_third_party_notices()
                        notices.close()
                        about.close()
                        report["cases"][mode] = {"protected_profiles_and_storage": "PASS", "first_profile": "PASS", "about_offline": "PASS"}
                    finally:
                        window.close()
                        qt.processEvents()
    assert not (root / ".pyxcybsim/llm/settings.json").exists()
    report["notice_sha256"] = hashlib.sha256((root / "THIRD_PARTY_NOTICES.md").read_bytes()).hexdigest()
    help_file = root / "app/gui/pyxcybsim_workbench/resources/help/assistant-profiles.md"
    assert "Use this project association" in help_file.read_text(encoding="utf-8")
    report["help_sha256"] = hashlib.sha256(help_file.read_bytes()).hexdigest()
    assert not requests, "A connection attempt occurred, even if an application handler caught its rejection"
    with args.report.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()

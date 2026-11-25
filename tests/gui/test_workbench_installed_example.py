"""The installed pair stays inspectable and binds from an editable copy."""

from pathlib import Path
import json
import os

import pandas as pd
import pytest

from core.config import paths
from core.config.project_context import project_marker
from core.scenarios.experiment_specs import (
    parse_experiment_spec_file,
    run_experiment_spec_file,
    validate_experiment_spec_model_bound,
)
from core.scenarios.experiment_specs.model_resolution import (
    ModelResolutionKind,
    resolve_experiment_model_module,
)
from gui.pyxcybsim_workbench import app
from gui.pyxcybsim_workbench.services.codex_local_runtime import LocalCodexRuntime
from gui.pyxcybsim_workbench.services.file_operation_service import delete_file, rename_file
from gui.pyxcybsim_workbench.services.installed_example_service import (
    create_installed_example_working_copy,
    installed_example_sources,
)
from gui.pyxcybsim_workbench.widgets.source_editor import plan_source_editor


pytestmark = pytest.mark.sandbox
_MODEL = Path("models/models_py/two_comp_depot.modelspec")
_EXPERIMENT = Path("experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec")


@pytest.fixture
def installed_lti(tmp_path, monkeypatch):
    checkout = paths.distribution_root()
    installation = tmp_path / "Installed Workbench"
    distribution = installation / "app"
    interpreter = installation / "python" / "python.exe"
    interpreter.parent.mkdir(parents=True)
    interpreter.touch()
    for relative in (_MODEL, _EXPERIMENT):
        destination = distribution / relative
        destination.parent.mkdir(parents=True)
        # Real Windows packages ship CRLF. Check byte preservation in the copy.
        content = (checkout / relative).read_text(encoding="utf-8").replace("\n", "\r\n")
        destination.write_bytes(content.encode("utf-8"))
    monkeypatch.setattr(paths, "installation_root", lambda: distribution)
    monkeypatch.setattr(paths, "distribution_root", lambda: distribution)
    return installed_example_sources()


def test_working_copy_preserves_the_lti_study(tmp_path, installed_lti):
    original = (installed_lti.model.read_bytes(), installed_lti.experiment.read_bytes())
    copy = create_installed_example_working_copy(tmp_path)
    model = copy.sources.model
    experiment = copy.sources.experiment
    assert model.read_bytes() == original[0].replace(
        b"MODEL: TwoCompDepot\r\n", b"MODEL: TwoCompDepotWorkingCopy\r\n"
    )
    assert experiment.read_bytes() == original[1].replace(
        b"module: models.models_py.two_comp_depot\r\n",
        b"module: models.models_py.two_comp_depot_working_copy\r\n",
    )
    info = json.loads((copy.root / ".pyxcybsim/working_copy.json").read_text(encoding="utf-8"))
    assert info["model"]["installed_source"] == str(installed_lti.model)
    assert copy.root / info["experiment"]["editable_source"] == experiment
    assert plan_source_editor(model).editable and plan_source_editor(experiment).editable
    assert not plan_source_editor(model.with_suffix(".py"), project_root=copy.root).editable
    assert not (copy.root / ".git").exists()
    assert (copy.root / "pyproject.toml").is_file()

    # Execute only this generated fixture, outside the Workbench process.
    spec = parse_experiment_spec_file(experiment)
    assert validate_experiment_spec_model_bound(spec).ok
    resolution = resolve_experiment_model_module(spec).resolution
    assert resolution.kind == ModelResolutionKind.PROJECT
    assert resolution.path == str(model.with_suffix(".py"))
    master_result = run_experiment_spec_file(installed_lti.experiment)
    copy_result = run_experiment_spec_file(experiment)
    assert len(copy_result.outcomes) == len(master_result.outcomes) == 4
    for name, frame in master_result.datasets.items():
        pd.testing.assert_frame_equal(copy_result.datasets[name], frame)
    for name, frame in master_result.metrics.items():
        pd.testing.assert_frame_equal(copy_result.metrics[name], frame)
    assert (installed_lti.model.read_bytes(), installed_lti.experiment.read_bytes()) == original


@pytest.mark.skipif(os.name != "nt", reason="Windows NTFS inheritance")
def test_private_working_copy_keeps_explicit_workbench_authority(tmp_path, installed_lti):
    from gui.pyxcybsim_workbench.services import codex_windows_grants as grants
    from gui.pyxcybsim_workbench.services.credential_host_windows import _workbench_sid

    copy = create_installed_example_working_copy(tmp_path)
    acl = grants._FileAcl(_workbench_sid())
    targets = ((copy.root, "directory"), (copy.sources.model, "inherited-file"))
    for path, mode in targets:
        with grants._target(grants.GrantEntry.for_path(path, mode)) as handle:
            _, entries = acl.entries(handle)
        workbench = [ace for ace in entries if ace[grants._ACE.size:] == acl._sid]
        assert any(grants._ACE.unpack_from(ace)[3] == 0x1F01FF for ace in workbench)
        owner = [ace for ace in entries if ace[grants._ACE.size:] == grants._OWNER_RIGHTS_SID]
        assert owner and all(grants._ACE.unpack_from(ace)[3] == 0x20000 for ace in owner)
        grants._check_owner_inheritance(entries)

    sid = grants._OWNER_RIGHTS_SID
    legacy = grants._ACE.pack(0, 3, grants._ACE.size + len(sid), 0x1F01FF) + sid
    with pytest.raises(OSError, match="codex_project_acl_owner_relative_access"):
        grants._check_owner_inheritance((legacy,))


@pytest.mark.skipif(os.name != "nt", reason="Local Codex runs on Windows")
def test_writable_agent_scope_excludes_the_installed_tree(tmp_path, installed_lti):
    runtime = LocalCodexRuntime(tmp_path / "codex.exe", 12345)
    install = paths.installation_tree_root()
    for root in (install, install / "app", install.parent):
        with pytest.raises(ValueError, match="outside the product installation"):
            runtime.binding(root, (Path("example.py"),))
    working = create_installed_example_working_copy(tmp_path)
    relative = working.sources.model.relative_to(working.root)
    assert runtime.binding(working.root, (relative,)).grant.directory() == working.root


def test_bound_experiment_uses_readable_marker_when_settings_are_denied(
    tmp_path, monkeypatch, installed_lti,
):
    copy = create_installed_example_working_copy(tmp_path)
    protected = copy.root / ".pyxcybsim/config.json"
    metadata = copy.root / "pyproject.toml"
    path_exists = Path.exists

    def exists(path, *args, **kwargs):
        if path == protected:
            raise PermissionError("Workbench settings are private")
        return path_exists(path, *args, **kwargs)

    monkeypatch.setattr(Path, "exists", exists)
    assert project_marker(copy.root) == "pyproject.toml"
    spec = parse_experiment_spec_file(copy.sources.experiment)
    assert validate_experiment_spec_model_bound(spec).ok
    metadata.unlink()
    with pytest.raises(PermissionError, match="Workbench settings are private"):
        project_marker(copy.root)


def test_installed_sources_are_inspectable_but_protected(tmp_path, installed_lti):
    for source in (installed_lti.model, installed_lti.experiment):
        plan = plan_source_editor(source)
        assert plan.text and not plan.save_allowed
        assert not plan.generation_available and not plan.experiment_runner_generation_available
        assert not rename_file(source, "renamed" + source.suffix).ok
        assert not delete_file(source).ok
        assert source.is_file()
    with pytest.raises(ValueError, match="outside"):
        create_installed_example_working_copy(tmp_path / "Installed Workbench" / "python")


def test_open_external_project_and_reopen_saved_edit(tmp_path, monkeypatch, installed_lti):
    if not app.is_qt_available():
        pytest.skip("Qt is unavailable")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QFileDialog, QMessageBox, QPushButton, QPlainTextEdit

    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    application = app.create_application(["test"])
    choice = "Inspect Experiment"

    def choose(dialog):
        next(button for button in dialog.buttons() if button.text() == choice).click()
        return 0

    monkeypatch.setattr(QMessageBox, "exec", choose)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_args: str(tmp_path))
    window = app.create_workbench_window(project_root=tmp_path)
    child = None
    try:
        installed_example = window.findChild(QAction, "action_installed_example")
        assert installed_example.isEnabled()
        installed_example.trigger()
        assert Path(window.property("active_artifact_path")) == installed_lti.experiment
        assert all(
            editor.isReadOnly()
            for editor in window._experiment_workspace_widget.findChildren(QPlainTextEdit)
        )
        choice = "Edit as Working Copy…"
        installed_example.trigger()
        child = next(iter(application._pyxcybsim_project_windows.values()))
        project_root = Path(child.property("project_root"))
        experiment = project_root / _EXPERIMENT
        assert project_root.parent == tmp_path
        assert Path(child.property("active_artifact_path")) == experiment
        active = child._experiment_workspace_widget
        editor = next(edit for edit in active.findChildren(QPlainTextEdit) if not edit.isReadOnly())
        editor.appendPlainText("# Local project edit")
        save = next(button for button in active.findChildren(QPushButton) if button.text() == "Save")
        save.click()
        assert "# Local project edit" in experiment.read_text(encoding="utf-8")
        assert validate_experiment_spec_model_bound(parse_experiment_spec_file(experiment)).ok
        child.close()
        child = None
        monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_args: str(project_root))
        window.findChild(QAction, "action_open_project").trigger()
        child = next(
            project for project in application._pyxcybsim_project_windows.values() if project.isVisible()
        )
        child._open_workbench_artifact_path(experiment, explicit=True)
        assert any(
            "# Local project edit" in edit.toPlainText()
            for edit in child._experiment_workspace_widget.findChildren(QPlainTextEdit)
        )
    finally:
        if child is not None:
            child.close()
        window.close()

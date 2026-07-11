from __future__ import annotations

import builtins
import importlib
import json
import sys
from pathlib import Path

import pytest

from core.models_mo.om_session import OMCommandResult
from tools.agent import _cybsim_common as common
from tools.agent import cybsim_env_check as tool
from tools.agent._common import AgentToolError


pytestmark = pytest.mark.sandbox


class FakeController:
    def __init__(self):
        self.calls: list[tuple[str, object]] = []
        self.closed = False

    def send(self, expression: str, **kwargs):
        self.calls.append(("send", expression))
        if expression == "getVersion()":
            return OMCommandResult(
                expression=expression,
                raw_response="OpenModelica 1.test",
                parsed_value="OpenModelica 1.test",
            )
        if expression == "getVersion(Modelica)":
            return OMCommandResult(
                expression=expression,
                raw_response="4.0.0",
                parsed_value="4.0.0",
            )
        return OMCommandResult(
            expression=expression,
            raw_response=True,
            success=True,
            parsed_value=True,
        )

    def load_modelica_standard_library(self):
        self.calls.append(("load_modelica_standard_library", None))
        return OMCommandResult(
            expression="loadModel(Modelica)",
            raw_response=True,
            success=True,
            parsed_value=True,
        )

    def load_file(self, package_mo: Path):
        self.calls.append(("load_file", Path(package_mo)))
        return OMCommandResult(
            expression=f"loadFile({package_mo})",
            raw_response=True,
            success=True,
            parsed_value=True,
        )

    def close(self):
        self.closed = True


def _write_minimal_roots(tmp_path: Path) -> tuple[Path, Path]:
    repo_root = tmp_path / "PyxCybSim"
    cybsim_root = tmp_path / "ExternalCybSim"
    repo_root.mkdir()
    cybsim_root.mkdir()
    (repo_root / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    (cybsim_root / "package.mo").write_text("within;\npackage CybSim end CybSim;\n", encoding="utf-8")
    return repo_root, cybsim_root


def _fake_git_collector(repo_root: Path, cybsim_root: Path):
    def collect(path: Path):
        root = repo_root if path.resolve(strict=False) == repo_root else cybsim_root
        return common.GitIdentity(
            root=root,
            branch="main" if root == repo_root else "workingMPV",
            head="abc123" if root == repo_root else "def456",
            status_short=(),
        )

    return collect


def test_env_check_module_imports_without_ompython(monkeypatch: pytest.MonkeyPatch) -> None:
    sys.modules.pop("tools.agent.cybsim_env_check", None)
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("tools.agent.cybsim_env_check")


def test_collect_git_identity_uses_runner_and_normalizes_status(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    calls: list[tuple[str, ...]] = []

    def runner(path: Path, args):
        calls.append(tuple(args))
        assert path == root.resolve(strict=False)
        if tuple(args) == ("rev-parse", "--show-toplevel"):
            return 0, str(root), ""
        if tuple(args) == ("branch", "--show-current"):
            return 0, "feature", ""
        if tuple(args) == ("rev-parse", "HEAD"):
            return 0, "abc123", ""
        if tuple(args) == ("status", "--short", "--untracked-files=all"):
            return 0, " M file.py\n?? new.py\n", ""
        raise AssertionError(args)

    identity = common.collect_git_identity(root, runner=runner)

    assert identity.root == root.resolve(strict=False)
    assert identity.branch == "feature"
    assert identity.head == "abc123"
    assert identity.status_short == (" M file.py", "?? new.py")
    assert ("rev-parse", "--show-toplevel") in calls


def test_allocate_run_paths_rejects_outputs_inside_cybsim(tmp_path: Path) -> None:
    repo_root = tmp_path / "repo"
    cybsim_root = repo_root / "CybSim"
    cybsim_root.mkdir(parents=True)

    with pytest.raises(AgentToolError, match="inside the independent CybSim"):
        common.allocate_run_paths(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            tool_name="cybsim_env_check",
            log_root=cybsim_root / "logs",
        )

    with pytest.raises(AgentToolError, match="inside the independent CybSim"):
        common.allocate_run_paths(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            tool_name="cybsim_env_check",
            json_out=cybsim_root / "report.json",
        )


def test_run_env_check_success_writes_report_and_uses_fake_controller(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    controller = FakeController()
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_env_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        run_id="unit",
        log_root=str(tmp_path / "runs"),
        json_out=None,
        load_package=True,
        no_load_msl=False,
        import_checker=lambda _name: (True, "importable"),
        controller_factory=lambda **_kwargs: controller,
    )

    assert exit_code == 0
    assert report["status"] == "PASS"
    assert report["environment"]["openmodelica_version"] == "OpenModelica 1.test"
    assert report["environment"]["modelica_standard_library_version"] == "4.0.0"
    assert controller.closed is True
    assert ("load_modelica_standard_library", None) in controller.calls
    assert ("load_file", cybsim_root / "package.mo") in controller.calls
    assert not common.is_path_inside(Path(report["roots"]["output_dir"]), cybsim_root)
    assert Path(report["artifacts"]["json_report"]).is_file()
    assert Path(report["artifacts"]["log"]).is_file()

    payload = json.loads(Path(report["artifacts"]["json_report"]).read_text(encoding="utf-8"))
    assert payload["git"]["cybsim"]["root"] == str(cybsim_root)
    assert payload["commands"][0]["expression"].startswith("OpenModelica.Scripting.cd")


def test_run_env_check_missing_package_reports_source_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / "PyxCybSim"
    cybsim_root = tmp_path / "ExternalCybSim"
    repo_root.mkdir()
    cybsim_root.mkdir()
    (repo_root / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_env_check(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        run_id="missing-package",
        log_root=str(tmp_path / "runs"),
        json_out=None,
        load_package=True,
        no_load_msl=False,
        import_checker=lambda _name: pytest.fail("runtime import should not be attempted"),
        controller_factory=lambda **_kwargs: pytest.fail("controller should not be created"),
    )

    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    assert report["diagnostics"][0]["code"] == "CYBSIM_PACKAGE_MO_MISSING"
    assert Path(report["artifacts"]["json_report"]).is_file()


def test_main_emits_paths_and_status(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    controller = FakeController()
    monkeypatch.setattr(tool, "find_repo_root", lambda: repo_root)
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))
    monkeypatch.setattr(tool, "check_importable", lambda _name: (True, "importable"))
    monkeypatch.setattr(tool, "create_controller", lambda **_kwargs: controller)

    code = tool.main(
        [
            "--cybsim-root",
            str(cybsim_root),
            "--run-id",
            "cli",
            "--log-root",
            str(tmp_path / "runs"),
            "--load-package",
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert "STATUS=PASS" in output
    assert "JSON_REPORT=" in output
    assert "LOG=" in output

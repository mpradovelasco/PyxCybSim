from __future__ import annotations

import builtins
import datetime as dt
import importlib
import json
import sys
from pathlib import Path

import pytest

from core.models_mo.om_session import OMCommandResult
from tools.agent import _cybsim_common as common
from tools.agent import cybsim_validate_class as tool
from tools.agent._common import AgentToolError


pytestmark = pytest.mark.sandbox


class FakeController:
    def __init__(
        self,
        *,
        exists: bool = True,
        restriction: str = "model",
        partial: bool = False,
        simulation_result_file: str = "fake_res.mat",
    ) -> None:
        self.exists = exists
        self.restriction = restriction
        self.partial = partial
        self.simulation_result_file = simulation_result_file
        self.calls: list[tuple[str, object]] = []
        self.closed = False

    def send(self, expression: str, **kwargs):
        self.calls.append(("send", expression))
        if expression.startswith("OpenModelica.Scripting.cd"):
            return _om_result(expression, True)
        if expression == "getVersion()":
            return _om_result(expression, "OpenModelica 1.test")
        if expression == "getVersion(Modelica)":
            return _om_result(expression, "4.0.0")
        if expression.startswith("isModel("):
            return _om_result(expression, self.restriction == "model")
        if expression.startswith("isPackage("):
            return _om_result(expression, self.restriction == "package")
        if expression.startswith("isFunction("):
            return _om_result(expression, self.restriction == "function")
        if expression.startswith("isRecord("):
            return _om_result(expression, self.restriction == "record")
        if expression.startswith("isConnector("):
            return _om_result(expression, self.restriction == "connector")
        if expression.startswith("isPartial("):
            return _om_result(expression, self.partial)
        if expression.startswith("checkModel("):
            return _om_result(expression, "Check of FakeModel completed successfully.")
        if expression.startswith("instantiateModel("):
            return _om_result(expression, "flat model\n" + ("x" * 4500))
        if expression.startswith("simulate("):
            return _om_result(expression, {"resultFile": self.simulation_result_file})
        return _om_result(expression, True)

    def load_modelica_standard_library(self):
        self.calls.append(("load_modelica_standard_library", None))
        return _om_result("loadModel(Modelica)", True)

    def load_file(self, package_mo: Path):
        self.calls.append(("load_file", Path(package_mo)))
        return _om_result(f"loadFile({package_mo})", True)

    def class_exists(self, class_name: str):
        self.calls.append(("class_exists", class_name))
        return _om_result(f"existClass({class_name})", self.exists)

    def close(self) -> None:
        self.closed = True


def _om_result(expression: str, value):
    return OMCommandResult(
        expression=expression,
        raw_response=value,
        success=value if isinstance(value, bool) else None,
        parsed_value=value,
    )


def _write_minimal_roots(tmp_path: Path) -> tuple[Path, Path]:
    repo_root = tmp_path / "PyxCybSim"
    cybsim_root = tmp_path / "ExternalCybSim"
    repo_root.mkdir()
    cybsim_root.mkdir()
    (repo_root / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    (cybsim_root / "package.mo").write_text("within;\npackage CybSim end CybSim;\n", encoding="utf-8")
    return repo_root, cybsim_root


def _fake_git_collector(repo_root: Path, cybsim_root: Path):
    repo_resolved = repo_root.resolve(strict=False)
    cybsim_resolved = cybsim_root.resolve(strict=False)

    def collect(path: Path):
        resolved = path.resolve(strict=False)
        root = repo_resolved if resolved == repo_resolved else cybsim_resolved
        return common.GitIdentity(
            root=root,
            branch="main" if root == repo_resolved else "workingMPV",
            head="abc123" if root == repo_resolved else "def456",
            status_short=(),
        )

    return collect


def test_class_validator_module_imports_without_ompython(monkeypatch: pytest.MonkeyPatch) -> None:
    sys.modules.pop("tools.agent.cybsim_validate_class", None)
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("tools.agent.cybsim_validate_class")


def test_parse_stages_accepts_separators_and_rejects_unknown() -> None:
    assert tool.parse_stages("load exists,check;instantiate") == (
        "load",
        "exists",
        "check",
        "instantiate",
    )

    with pytest.raises(ValueError, match="Unsupported"):
        tool.parse_stages("load,export")


def test_parse_variables_requires_explicit_result_mapping() -> None:
    assert tool.parse_variables(["dose=Dose.y", "cp=body.plasma.cp"]) == (
        {"source": "dose", "result": "Dose.y"},
        {"source": "cp", "result": "body.plasma.cp"},
    )

    with pytest.raises(ValueError, match="NAME=RESULT_NAME"):
        tool.parse_variables(["body.plasma.cp"])


def test_simulate_command_preserves_regex_escapes_in_variable_filter(tmp_path: Path) -> None:
    command = tool._simulate_command(
        class_name="CybSim.FakeModel",
        start_time=0.0,
        stop_time=1.0,
        number_of_intervals=10,
        method="dassl",
        variables=(
            {
                "source": "central_mass",
                "result": "central.m[lvchems.Drug]",
            },
        ),
        result_file=tmp_path / "fake_res.mat",
    )

    assert r'variableFilter="central\\.m\\[lvchems\\.Drug\\]"' in command
    assert "central/.m/[lvchems/.Drug/]" not in command
    assert 'fileNamePrefix="fake"' in command
    assert "resultFile=" not in command


def test_run_class_validation_rejects_empty_simulation_result_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    controller = FakeController(simulation_result_file="")
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_class_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        class_name="CybSim.FakeModel",
        stages=tool.DEFAULT_STAGES,
        simulate=True,
        start_time=0.0,
        stop_time=1.0,
        number_of_intervals=10,
        method="dassl",
        variables=({"source": "x", "result": "x"},),
        run_id="empty-result-file",
        json_out=None,
        import_checker=lambda _name: (True, "importable"),
        controller_factory=lambda **_kwargs: controller,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    assert report["diagnostics"][-1]["code"] == "SIMULATE_FAILED"
    assert report["class_validation"]["stage_results"][-1]["status"] == "FAIL"


def test_run_class_validation_default_stages_writes_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    controller = FakeController()
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_class_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        class_name="CybSim.FakeModel",
        stages=tool.DEFAULT_STAGES,
        simulate=False,
        start_time=None,
        stop_time=None,
        number_of_intervals=None,
        method=None,
        variables=(),
        run_id="unit",
        json_out=None,
        import_checker=lambda _name: (True, "importable"),
        controller_factory=lambda **_kwargs: controller,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert report["status"] == "PASS"
    assert report["environment"]["openmodelica_version"] == "OpenModelica 1.test"
    assert report["environment"]["modelica_standard_library_version"] == "4.0.0"
    assert controller.closed is True
    assert ("load_modelica_standard_library", None) in controller.calls
    assert ("load_file", cybsim_root / "package.mo") in controller.calls
    assert ("class_exists", "CybSim.FakeModel") in controller.calls
    assert not common.is_path_inside(Path(report["roots"]["output_dir"]), cybsim_root)
    assert Path(report["artifacts"]["json_report"]).is_file()
    assert Path(report["artifacts"]["log"]).is_file()

    stages = [stage["stage"] for stage in report["class_validation"]["stage_results"]]
    assert stages == ["load", "exists", "restriction", "check", "instantiate"]
    instantiate = next(
        command
        for command in report["commands"]
        if str(command["expression"]).startswith("instantiateModel(")
    )
    assert "<truncated" in instantiate["parsed_value"]

    payload = json.loads(Path(report["artifacts"]["json_report"]).read_text(encoding="utf-8"))
    assert payload["git"]["cybsim"]["root"] == str(cybsim_root.resolve(strict=False))


def test_run_class_validation_refuses_simulation_without_explicit_request(tmp_path: Path) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)

    with pytest.raises(AgentToolError, match="--simulate requires"):
        tool.run_class_validation(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            class_name="CybSim.FakeModel",
            stages=tool.DEFAULT_STAGES,
            simulate=True,
            start_time=None,
            stop_time=None,
            number_of_intervals=None,
            method=None,
            variables=(),
            run_id="bad-simulation",
            json_out=None,
            import_checker=lambda _name: (True, "importable"),
            controller_factory=lambda **_kwargs: FakeController(),
        )


def test_run_class_validation_refuses_partial_class_simulation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    controller = FakeController(restriction="model", partial=True)
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_class_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        class_name="CybSim.PartialModel",
        stages=tool.DEFAULT_STAGES,
        simulate=True,
        start_time=0.0,
        stop_time=1.0,
        number_of_intervals=10,
        method="dassl",
        variables=({"source": "x", "result": "x"},),
        run_id="partial",
        json_out=None,
        import_checker=lambda _name: (True, "importable"),
        controller_factory=lambda **_kwargs: controller,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    assert report["diagnostics"][-1]["code"] == "CLASS_NOT_SIMULABLE"
    assert report["class_validation"]["stage_results"][-1]["stage"] == "simulate"
    assert not any(
        str(call[1]).startswith("simulate(") for call in controller.calls if call[0] == "send"
    )


def test_run_class_validation_missing_package_reports_source_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / "PyxCybSim"
    cybsim_root = tmp_path / "ExternalCybSim"
    repo_root.mkdir()
    cybsim_root.mkdir()
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_class_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        class_name="CybSim.MissingPackage",
        stages=tool.DEFAULT_STAGES,
        simulate=False,
        start_time=None,
        stop_time=None,
        number_of_intervals=None,
        method=None,
        variables=(),
        run_id="missing-package",
        json_out=None,
        import_checker=lambda _name: pytest.fail("runtime import should not be attempted"),
        controller_factory=lambda **_kwargs: pytest.fail("controller should not be created"),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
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
            "CybSim.FakeModel",
            "--cybsim-root",
            str(cybsim_root),
            "--run-id",
            "cli",
            "--stages",
            "load,exists,restriction,check,instantiate",
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert "STATUS=PASS" in output
    assert "JSON_REPORT=" in output
    assert "LOG=" in output
    assert "OPENMODELICA_VERSION=OpenModelica 1.test" in output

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
from tools.agent import cybsim_validate_package as tool


pytestmark = pytest.mark.sandbox


class FakePackageController:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []
        self.closed = False
        self.class_names = (
            "Helper",
            "ModelA",
            "PartialModel",
        )
        self.restrictions = {
            "CybSim.Test.Helper": "package",
            "CybSim.Test.ModelA": "model",
            "CybSim.Test.PartialModel": "model",
        }
        self.partials = {
            "CybSim.Test.Helper": False,
            "CybSim.Test.ModelA": False,
            "CybSim.Test.PartialModel": True,
        }

    def send(self, expression: str, **kwargs):
        self.calls.append(("send", expression))
        if expression.startswith("OpenModelica.Scripting.cd"):
            return _om_result(expression, True)
        if expression == "getVersion()":
            return _om_result(expression, "OpenModelica 1.test")
        if expression == "getVersion(Modelica)":
            return _om_result(expression, "4.0.0")
        if expression.startswith("isModel("):
            return _om_result(expression, self._restriction(expression) == "model")
        if expression.startswith("isPackage("):
            return _om_result(expression, self._restriction(expression) == "package")
        if expression.startswith("isFunction("):
            return _om_result(expression, self._restriction(expression) == "function")
        if expression.startswith("isRecord("):
            return _om_result(expression, self._restriction(expression) == "record")
        if expression.startswith("isConnector("):
            return _om_result(expression, self._restriction(expression) == "connector")
        if expression.startswith("isPartial("):
            return _om_result(expression, self.partials.get(self._arg(expression), False))
        return _om_result(expression, True)

    def load_modelica_standard_library(self):
        self.calls.append(("load_modelica_standard_library", None))
        return _om_result("loadModel(Modelica)", True)

    def load_file(self, package_mo: Path):
        self.calls.append(("load_file", Path(package_mo)))
        return _om_result(f"loadFile({package_mo})", True)

    def class_exists(self, class_name: str):
        self.calls.append(("class_exists", class_name))
        exists = class_name in {"CybSim.Test", *self.restrictions.keys()}
        return _om_result(f"existClass({class_name})", exists)

    def list_classes(self, root: str, *, recursive: bool = True):
        self.calls.append(("list_classes", (root, recursive)))
        return _om_result(f"getClassNames({root}, recursive=true)", self.class_names)

    def close(self) -> None:
        self.closed = True

    def _arg(self, expression: str) -> str:
        return expression.split("(", 1)[1].rsplit(")", 1)[0]

    def _restriction(self, expression: str) -> str | None:
        return self.restrictions.get(self._arg(expression))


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


def _discovered(*items: tool.DiscoveredClass) -> tool.PackageDiscovery:
    return tool.PackageDiscovery(classes=tuple(items), discovered_count=len(items))


def _model(name: str, *, partial: bool = False) -> tool.DiscoveredClass:
    return tool.DiscoveredClass(
        class_name=name,
        restriction="model",
        partial=partial,
        facts={"model": True, "partial": partial},
        root="CybSim.Test",
    )


def _package(name: str) -> tool.DiscoveredClass:
    return tool.DiscoveredClass(
        class_name=name,
        restriction="package",
        partial=False,
        facts={"package": True, "partial": False},
        root="CybSim.Test",
    )


def _class_report(class_name: str, *, status: str = common.STATUS_PASS) -> dict:
    return {
        "status": status,
        "exit_code": common.EXIT_CODES.get(status, 4),
        "artifacts": {
            "json_report": f"C:/fake/{class_name.replace('.', '_')}.json",
            "log": f"C:/fake/{class_name.replace('.', '_')}.log",
        },
        "class_validation": {
            "stage_results": [
                {"stage": "load", "status": "PASS", "detail": ""},
                {"stage": "exists", "status": "PASS", "detail": ""},
                {"stage": "restriction", "status": "PASS", "detail": "model"},
            ]
        },
        "diagnostics": [],
    }


def _fake_class_runner(calls: list[tuple[str, tuple[str, ...]]], *, status: str = common.STATUS_PASS):
    def runner(**kwargs):
        calls.append((kwargs["class_name"], kwargs["stages"]))
        return common.EXIT_CODES.get(status, 4), _class_report(kwargs["class_name"], status=status)

    return runner


def test_package_validator_module_imports_without_ompython(monkeypatch: pytest.MonkeyPatch) -> None:
    sys.modules.pop("tools.agent.cybsim_validate_package", None)
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("tools.agent.cybsim_validate_package")


def test_parse_roots_and_limits_validate_inputs() -> None:
    assert tool.parse_roots("CybSim.Test CybSim.Test.PK", package_name="CybSim.Test") == (
        "CybSim.Test",
        "CybSim.Test.PK",
    )
    assert tool.parse_max_classes(None) == tool.DEFAULT_MAX_CLASSES
    assert tool.parse_time_limit_seconds(None) == tool.DEFAULT_TIME_LIMIT_SECONDS

    with pytest.raises(ValueError, match="outside requested package"):
        tool.parse_roots("CybSim.Other", package_name="CybSim.Test")
    with pytest.raises(ValueError, match="positive"):
        tool.parse_max_classes(0)
    with pytest.raises(ValueError, match="positive"):
        tool.parse_time_limit_seconds(0)


def test_run_package_validation_skips_partial_and_non_model_classes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    calls: list[tuple[str, tuple[str, ...]]] = []
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    def discovery_runner(**kwargs):
        return _discovered(
            _model("CybSim.Test.ModelA"),
            _model("CybSim.Test.PartialModel", partial=True),
            _package("CybSim.Test.HelperPackage"),
        )

    exit_code, report = tool.run_package_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        package_name="CybSim.Test",
        stages=tool.parse_stages("load,exists,restriction,check,instantiate"),
        include_partials=False,
        max_classes=5,
        roots=("CybSim.Test",),
        time_limit_seconds=30.0,
        run_id="package",
        json_out=None,
        import_checker=lambda _name: (True, "importable"),
        discovery_runner=discovery_runner,
        class_runner=_fake_class_runner(calls),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert report["status"] == "PASS"
    assert calls == [("CybSim.Test.ModelA", ("load", "exists", "restriction", "check", "instantiate"))]
    statuses = {item["class"]: item["status"] for item in report["package_validation"]["classes"]}
    reasons = {item["class"]: item["reason"] for item in report["package_validation"]["classes"]}
    assert statuses["CybSim.Test.ModelA"] == "VALIDATED"
    assert statuses["CybSim.Test.PartialModel"] == "SKIPPED"
    assert reasons["CybSim.Test.PartialModel"] == "partial"
    assert reasons["CybSim.Test.HelperPackage"] == "package_not_model"
    assert not common.is_path_inside(Path(report["roots"]["output_dir"]), cybsim_root)
    assert Path(report["artifacts"]["json_report"]).is_file()
    assert Path(report["artifacts"]["log"]).is_file()


def test_include_partials_allows_structural_only_validation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    calls: list[tuple[str, tuple[str, ...]]] = []
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_package_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        package_name="CybSim.Test",
        stages=tool.parse_stages("load,exists,restriction"),
        include_partials=True,
        max_classes=5,
        roots=("CybSim.Test",),
        time_limit_seconds=30.0,
        run_id="partials",
        json_out=None,
        import_checker=lambda _name: (True, "importable"),
        discovery_runner=lambda **_kwargs: _discovered(_model("CybSim.Test.PartialModel", partial=True)),
        class_runner=_fake_class_runner(calls),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert report["status"] == "PASS"
    assert calls == [("CybSim.Test.PartialModel", ("load", "exists", "restriction"))]


def test_run_package_validation_applies_max_class_limit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    calls: list[tuple[str, tuple[str, ...]]] = []
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_package_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        package_name="CybSim.Test",
        stages=tool.parse_stages("load,exists,restriction"),
        include_partials=False,
        max_classes=2,
        roots=("CybSim.Test",),
        time_limit_seconds=30.0,
        run_id="limited",
        json_out=None,
        import_checker=lambda _name: (True, "importable"),
        discovery_runner=lambda **_kwargs: _discovered(
            _model("CybSim.Test.A"),
            _model("CybSim.Test.B"),
            _model("CybSim.Test.C"),
        ),
        class_runner=_fake_class_runner(calls),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert calls == [
        ("CybSim.Test.A", ("load", "exists", "restriction")),
        ("CybSim.Test.B", ("load", "exists", "restriction")),
    ]
    skipped = [item for item in report["package_validation"]["classes"] if item["status"] == "SKIPPED"]
    assert skipped == [
        {
            "class": "CybSim.Test.C",
            "restriction": None,
            "partial": None,
            "status": "SKIPPED",
            "reason": "max_classes_limit",
            "class_report": None,
            "root": "CybSim.Test",
        }
    ]


def test_default_discovery_uses_controller_helpers_and_classifies(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    controller = FakePackageController()
    calls: list[tuple[str, tuple[str, ...]]] = []
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_package_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        package_name="CybSim.Test",
        stages=tool.parse_stages("load,exists,restriction,check,instantiate"),
        include_partials=False,
        max_classes=5,
        roots=("CybSim.Test",),
        time_limit_seconds=30.0,
        run_id="default-discovery",
        json_out=None,
        import_checker=lambda _name: (True, "importable"),
        controller_factory=lambda **_kwargs: controller,
        class_runner=_fake_class_runner(calls),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert report["environment"]["openmodelica_version"] == "OpenModelica 1.test"
    assert controller.closed is True
    assert ("list_classes", ("CybSim.Test", True)) in controller.calls
    assert calls == [("CybSim.Test.ModelA", ("load", "exists", "restriction", "check", "instantiate"))]
    reasons = {item["class"]: item["reason"] for item in report["package_validation"]["classes"]}
    assert reasons["CybSim.Test.Helper"] == "package_not_model"
    assert reasons["CybSim.Test.PartialModel"] == "partial"


def test_failed_class_validation_sets_source_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_package_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        package_name="CybSim.Test",
        stages=tool.parse_stages("load,exists,restriction"),
        include_partials=False,
        max_classes=5,
        roots=("CybSim.Test",),
        time_limit_seconds=30.0,
        run_id="failed",
        json_out=None,
        import_checker=lambda _name: (True, "importable"),
        discovery_runner=lambda **_kwargs: _discovered(_model("CybSim.Test.BadModel")),
        class_runner=_fake_class_runner([], status=common.STATUS_SOURCE_ERROR),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    assert report["diagnostics"][-1]["code"] == "CLASS_VALIDATION_FAILED"
    assert report["package_validation"]["classes"][0]["status"] == "FAILED"


def test_failed_class_validation_continues_with_later_class(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    calls: list[str] = []
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    def class_runner(**kwargs):
        class_name = kwargs["class_name"]
        calls.append(class_name)
        status = common.STATUS_SOURCE_ERROR if class_name.endswith("FirstFails") else common.STATUS_PASS
        return common.EXIT_CODES[status], _class_report(class_name, status=status)

    exit_code, report = tool.run_package_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        package_name="CybSim.Test",
        stages=tool.parse_stages("load,exists,restriction"),
        include_partials=False,
        max_classes=5,
        roots=("CybSim.Test",),
        time_limit_seconds=30.0,
        run_id="continue-after-failure",
        json_out=None,
        import_checker=lambda _name: (True, "importable"),
        discovery_runner=lambda **_kwargs: _discovered(
            _model("CybSim.Test.FirstFails"),
            _model("CybSim.Test.SecondPasses"),
        ),
        class_runner=class_runner,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == common.EXIT_CODES[common.STATUS_SOURCE_ERROR]
    assert report["status"] == common.STATUS_SOURCE_ERROR
    assert calls == ["CybSim.Test.FirstFails", "CybSim.Test.SecondPasses"]
    statuses = {
        item["class"]: item["status"]
        for item in report["package_validation"]["classes"]
    }
    assert statuses == {
        "CybSim.Test.FirstFails": "FAILED",
        "CybSim.Test.SecondPasses": "VALIDATED",
    }


def test_main_emits_paths_status_and_summary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    monkeypatch.setattr(tool, "find_repo_root", lambda: repo_root)
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))
    monkeypatch.setattr(tool, "default_discovery_runner", lambda **_kwargs: _discovered(_model("CybSim.Test.ModelA")))
    monkeypatch.setattr(tool, "default_class_runner", _fake_class_runner([]))

    code = tool.main(
        [
            "CybSim.Test",
            "--cybsim-root",
            str(cybsim_root),
            "--run-id",
            "cli",
            "--stages",
            "load,exists,restriction",
            "--max-classes",
            "3",
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert "STATUS=PASS" in output
    assert "JSON_REPORT=" in output
    assert "LOG=" in output
    assert "SUMMARY=discovered=1,validated=1,skipped=0,failed=0" in output

    payload = json.loads(
        Path(
            next(line.split("=", 1)[1] for line in output.splitlines() if line.startswith("JSON_REPORT="))
        ).read_text(encoding="utf-8")
    )
    assert payload["package_validation"]["package"] == "CybSim.Test"

from __future__ import annotations

import builtins
import datetime as dt
import importlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from core.models_mo.om_session import OMCommandResult
from tools.agent import _cybsim_common as common
from tools.agent import cybsim_validate_matrix as tool
from tools.agent._common import AgentToolError


pytestmark = pytest.mark.sandbox

_MISSING = object()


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


def _matrix_payload(*, simulate: bool = True, tolerance: object = _MISSING) -> dict:
    entry = {
        "id": "biCmpPK",
        "class": "CybSim.Test.PKmetricsOne.biCmpPK",
        "stages": ["load", "exists", "restriction", "check", "instantiate"],
        "required": True,
        "rationale": "Compact fake-first validation carrier.",
        "expected_restriction": "model",
    }
    if simulate:
        entry["stages"].append("simulate")
        entry["simulation"] = {
            "start_time": 0.0,
            "stop_time": 1.0,
            "number_of_intervals": 2,
            "time_samples": [0.0, 0.5, 1.0],
            "use_recorded_defaults": True,
            "variables": [
                {
                    "source": "central",
                    "result": "x",
                    "required": True,
                    "unit": "mol",
                    "abs_tol": 1e-9,
                    "rel_tol": 1e-6,
                }
            ],
        }
        if tolerance is not _MISSING:
            entry["simulation"]["tolerance"] = tolerance
    return {
        "schema_version": tool.MATRIX_SCHEMA_VERSION,
        "matrix_id": "unit-matrix",
        "entries": [entry],
    }


def _write_matrix(tmp_path: Path, payload: dict | None = None) -> Path:
    path = tmp_path / "matrix.json"
    path.write_text(json.dumps(payload or _matrix_payload(), indent=2), encoding="utf-8")
    return path


def _class_report(entry: tool.MatrixEntry, *, status: str = "PASS", restriction: str = "model") -> dict:
    return {
        "status": status,
        "exit_code": common.EXIT_CODES.get(status, 4),
        "artifacts": {
            "json_report": f"C:/fake/{entry.id}_class.json",
            "log": f"C:/fake/{entry.id}_class.log",
        },
        "class_validation": {
            "stage_results": [
                {"stage": "load", "status": "PASS", "detail": ""},
                {"stage": "exists", "status": "PASS", "detail": ""},
                {"stage": "restriction", "status": "PASS", "detail": restriction},
                {"stage": "check", "status": "PASS", "detail": ""},
                {"stage": "instantiate", "status": "PASS", "detail": ""},
            ]
        },
        "diagnostics": [],
    }


def _fake_class_runner(calls: list[tuple[str, tuple[str, ...]]], *, status: str = "PASS"):
    def runner(**kwargs):
        entry = kwargs["entry"]
        calls.append((entry.id, entry.structural_stages))
        return common.EXIT_CODES.get(status, 4), _class_report(entry, status=status)

    return runner


def _fake_simulation_runner(values_by_entry: dict[str, list[float]] | None = None):
    values_by_entry = values_by_entry or {"biCmpPK": [1.0, 2.0, 3.0]}

    def runner(**kwargs):
        entry = kwargs["entry"]
        matrix = kwargs["matrix"]
        simulation = entry.simulation
        assert simulation is not None
        values = values_by_entry[entry.id]
        variables = []
        for variable in simulation.variables:
            variables.append(
                {
                    **variable.to_dict(),
                    "values": values,
                    "finite_count": len(values),
                    "diagnostics": [],
                }
            )
        return tool._simulation_fingerprint(
            matrix=matrix,
            entry=entry,
            simulation=simulation,
            status="PASS",
            result_file=kwargs["paths"].work_dir / f"{entry.id}_res.mat",
            commands=[],
            variables=variables,
            diagnostics=[],
        )

    return runner


class FakeMatrixSimulationController:
    def __init__(self, *, result_file: object = "returned_res.mat") -> None:
        self.result_file = result_file
        self.calls: list[str] = []
        self.closed = False

    def send(self, expression: str, **kwargs):
        self.calls.append(expression)
        if expression.startswith("OpenModelica.Scripting.cd"):
            return _om_result(expression, "C:/fake/work")
        if expression == "getVersion()":
            return _om_result(expression, "OpenModelica fake")
        if expression == "getVersion(Modelica)":
            return _om_result(expression, "4.0.0")
        if expression.startswith("simulate("):
            if isinstance(self.result_file, dict):
                return _om_result(expression, self.result_file)
            return _om_result(expression, {"resultFile": self.result_file})
        if expression.startswith("readSimulationResultVars("):
            return _om_result(expression, ["x"])
        if expression == "val(x, 0)":
            return _om_result(expression, 1.0)
        if expression == "val(x, 0.5)":
            return _om_result(expression, 2.0)
        if expression == "val(x, 1)":
            return _om_result(expression, 3.0)
        return _om_result(expression, True)

    def load_modelica_standard_library(self):
        self.calls.append("loadModel(Modelica)")
        return _om_result("loadModel(Modelica)", True)

    def load_file(self, package_mo: Path):
        self.calls.append(f"loadFile({package_mo})")
        return _om_result(f"loadFile({package_mo})", True)

    def class_exists(self, class_name: str):
        self.calls.append(f"existClass({class_name})")
        return _om_result(f"existClass({class_name})", True)

    def close(self) -> None:
        self.closed = True


def _om_result(expression: str, value: object) -> OMCommandResult:
    return OMCommandResult(
        expression=expression,
        raw_response=value,
        success=value if isinstance(value, bool) else None,
        parsed_value=value,
    )


def _legacy_git_block(repo_root: Path, cybsim_root: Path) -> dict:
    return {
        "pyxcybsim": {
            "root": {"stdout": str(repo_root)},
            "branch": {"stdout": "main"},
            "head": {"stdout": "legacy-pyx-head"},
            "status_short": {"stdout": ""},
        },
        "cybsim": {
            "root": {"stdout": str(cybsim_root)},
            "branch": {"stdout": "workingMPV"},
            "head": {"stdout": "legacy-cybsim-head"},
            "status_short": {"stdout": ""},
        },
    }


def _legacy_fingerprint(
    source: str,
    result: str | None,
    values: list[float],
    *,
    required: bool = True,
    optional_missing: bool = False,
    resolution_status: str = "exact",
    candidates: list[str] | None = None,
) -> dict:
    return {
        "source_variable": source,
        "resolved_variable": result,
        "required": required,
        "optional_missing": optional_missing,
        "finite": bool(values),
        "resolution": {
            "status": resolution_status,
            "candidates": candidates if candidates is not None else ([] if result is None else [result]),
        },
        "sample_times": [0.0, 0.5, 1.0],
        "values": values,
        "unit_source": "test fixture",
        "units": None,
        "note": None,
    }


def _legacy_matrix_entry(class_name: str, *, status: str = "PASS") -> dict:
    return {
        "class": class_name,
        "coverage": "test structural coverage",
        "matrix": True,
        "status": status,
        "commands": {
            f"existClass({class_name})": {"ok": True, "parsed": True, "raw": True, "diagnostics": []},
            f"getClassRestriction({class_name})": {"ok": True, "parsed": True, "raw": "model", "diagnostics": []},
            f"checkModel({class_name})": {"ok": True, "parsed": True, "raw": "Check completed", "diagnostics": []},
            f"instantiateModel({class_name})": {"ok": True, "parsed": True, "raw": "class result", "diagnostics": []},
        },
    }


def _write_legacy_om1_fixture(
    tmp_path: Path,
    repo_root: Path,
    cybsim_root: Path,
    *,
    fingerprints: list[dict] | None = None,
    result_vars: list[str] | None = None,
) -> tuple[Path, Path, Path]:
    result_vars_path = tmp_path / "result_vars_demo.json"
    result_vars_path.write_text(
        json.dumps(result_vars if result_vars is not None else ["x", "stochX.so"], indent=2),
        encoding="utf-8",
    )
    baseline_md = tmp_path / "modeling_approach_om1_baseline.md"
    baseline_md.write_text("# Legacy baseline\n", encoding="utf-8")
    report_path = tmp_path / "om1_probe_report.json"
    report = {
        "schema": "cybsim_book.om1_probe.v1",
        "started_utc": "viernes, 10 de julio de 2026 20:48:16",
        "finished_utc": "viernes, 10 de julio de 2026 20:49:47",
        "repo_root": str(repo_root),
        "cybsim_lib": str(cybsim_root),
        "package_mo": str(cybsim_root / "package.mo"),
        "logs_dir": str(tmp_path),
        "git": _legacy_git_block(repo_root, cybsim_root),
        "environment": {
            "getVersion()": {"raw": "OpenModelica fixture"},
            "getVersion(Modelica)": {"raw": "MSL fixture"},
            "getInstallationDirectoryPath()": {"raw": "C:/om"},
        },
        "affected_path_coverage": {"pbpkSingle": "PASS"},
        "summary": {"status": "PASS"},
        "matrix": [
            _legacy_matrix_entry("CybSim.Test.Structural"),
            _legacy_matrix_entry("CybSim.Test.Demo"),
        ],
        "simulations": [
            {
                "slug": "demo",
                "model": "CybSim.Test.Demo",
                "status": "PASS",
                "grid": {
                    "start": 0.0,
                    "stop": 1.0,
                    "number_of_intervals": 2,
                    "method": "dassl",
                    "tolerance": "1e-6",
                },
                "comparison": {"atol": "1e-9", "rtol": "1e-6"},
                "result_file": str(tmp_path / "demo_res.mat"),
                "result_vars_path": str(result_vars_path),
                "result_vars_count": 2,
                "commands": {},
                "fingerprints": fingerprints
                if fingerprints is not None
                else [
                    _legacy_fingerprint("source_x", "x", [1.0, 2.0, 3.0]),
                    _legacy_fingerprint("stochX.so", "stochX.so", [0.1, 0.2, 0.3]),
                    _legacy_fingerprint(
                        "optional_missing",
                        None,
                        [],
                        required=False,
                        optional_missing=True,
                        resolution_status="not_found",
                        candidates=[],
                    ),
                ],
            }
        ],
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report_path, baseline_md, result_vars_path


def test_matrix_validator_module_imports_without_ompython(monkeypatch: pytest.MonkeyPatch) -> None:
    sys.modules.pop("tools.agent.cybsim_validate_matrix", None)
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("tools.agent.cybsim_validate_matrix")


def test_load_matrix_validates_required_fields(tmp_path: Path) -> None:
    matrix_path = _write_matrix(tmp_path)
    matrix = tool.load_matrix(matrix_path)

    assert matrix.matrix_id == "unit-matrix"
    assert matrix.entries[0].simulation is not None
    assert matrix.entries[0].simulation.variables[0].result == "x"

    missing_result = _matrix_payload()
    del missing_result["entries"][0]["simulation"]["variables"][0]["result"]
    bad_path = _write_matrix(tmp_path, missing_result)
    with pytest.raises(ValueError, match="result"):
        tool.load_matrix(bad_path)

    missing_solver_policy = _matrix_payload()
    missing_solver_policy["entries"][0]["simulation"].pop("use_recorded_defaults")
    bad_path = _write_matrix(tmp_path, missing_solver_policy)
    with pytest.raises(ValueError, match="method or use_recorded_defaults"):
        tool.load_matrix(bad_path)


def test_load_matrix_supports_optional_solver_tolerance(tmp_path: Path) -> None:
    legacy_v1_path = _write_matrix(tmp_path, _matrix_payload())
    legacy_v1 = tool.load_matrix(legacy_v1_path)
    assert legacy_v1.entries[0].simulation is not None
    assert legacy_v1.entries[0].simulation.tolerance is None
    assert "tolerance" not in legacy_v1.entries[0].simulation.to_dict()

    payload = _matrix_payload(tolerance=1e-6)
    matrix = tool.load_matrix(_write_matrix(tmp_path, payload))
    simulation = matrix.entries[0].simulation
    assert simulation is not None
    assert simulation.tolerance == 1e-6
    serialized = json.dumps(matrix.to_dict(), sort_keys=True)
    assert '"tolerance": 1e-06' in serialized


@pytest.mark.parametrize("bad_tolerance", [0.0, -1e-6, "1e-6", float("inf"), float("nan")])
def test_load_matrix_rejects_invalid_solver_tolerance(tmp_path: Path, bad_tolerance: object) -> None:
    payload = _matrix_payload(tolerance=bad_tolerance)
    with pytest.raises(ValueError, match="tolerance"):
        tool.load_matrix(_write_matrix(tmp_path, payload))


def test_simulation_command_propagates_solver_tolerance(tmp_path: Path) -> None:
    matrix = tool.load_matrix(_write_matrix(tmp_path, _matrix_payload(tolerance=1e-6)))
    entry = matrix.entries[0]
    assert entry.simulation is not None

    command = tool._simulation_command(
        entry=entry,
        simulation=entry.simulation,
        result_prefix="result",
    )

    assert "tolerance=1e-06" in command
    assert 'fileNamePrefix="result"' in command
    assert "fileNamePrefix=" in command
    assert "resultFile=" not in command


def test_simulation_command_preserves_variable_filter_regex_escaping(tmp_path: Path) -> None:
    payload = _matrix_payload(tolerance=1e-6)
    variables = payload["entries"][0]["simulation"]["variables"]
    variables[:] = [
        {
            "source": "central.so_c[chemicals.DZP]",
            "result": "central.so_c[lvchems.DZP]",
            "required": True,
            "abs_tol": 1e-10,
            "rel_tol": 1e-8,
        },
        {
            "source": "stimulus1.so",
            "result": "stimulus1.so[1]",
            "required": True,
            "abs_tol": 1e-10,
            "rel_tol": 1e-8,
        },
        {
            "source": "Washout.OutBlood[1].bvf",
            "result": "Washout.OutBlood[1].bvf",
            "required": True,
            "abs_tol": 1e-10,
            "rel_tol": 1e-8,
        },
    ]
    matrix = tool.load_matrix(_write_matrix(tmp_path, payload))
    entry = matrix.entries[0]
    assert entry.simulation is not None

    command = tool._simulation_command(
        entry=entry,
        simulation=entry.simulation,
        result_prefix="result",
    )

    assert "variableFilter=" in command
    assert r"central\\.so_c\\[lvchems\\.DZP\\]" in command
    assert r"stimulus1\\.so\\[1\\]" in command
    assert r"Washout\\.OutBlood\\[1\\]\\.bvf" in command
    assert "|" in command
    assert "central/.so_c" not in command
    assert "stimulus1/.so/[1/]" not in command
    assert "Washout/.OutBlood/[1/]/.bvf" not in command


def test_default_simulation_runner_reads_openmodelica_returned_result_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    matrix = tool.load_matrix(_write_matrix(tmp_path, _matrix_payload(tolerance=1e-6)))
    entry = matrix.entries[0]
    assert entry.simulation is not None
    controller = FakeMatrixSimulationController(result_file="returned_res.mat")
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    package_mo = tmp_path / "package.mo"
    package_mo.write_text("within;\npackage CybSim end CybSim;\n", encoding="utf-8")
    monkeypatch.setattr(tool.class_tool, "create_controller", lambda **kwargs: controller)

    fingerprint = tool.default_simulation_runner(
        repo_root=tmp_path,
        cybsim_root=tmp_path / "cybsim",
        package_mo=package_mo,
        paths=SimpleNamespace(work_dir=work_dir),
        matrix=matrix,
        entry=entry,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    simulate_call = next(call for call in controller.calls if call.startswith("simulate("))
    read_call = next(call for call in controller.calls if call.startswith("readSimulationResultVars("))
    assert "fileNamePrefix=" in simulate_call
    assert 'fileNamePrefix="biCmpPK"' in simulate_call
    assert str(work_dir).replace("\\", "/") not in simulate_call
    assert "resultFile=" not in simulate_call
    assert "tolerance=1e-06" in simulate_call
    assert r"variableFilter=\"x\"" not in simulate_call
    assert 'variableFilter="x"' in simulate_call
    assert "returned_res.mat" in read_call
    assert fingerprint["status"] == "PASS"
    assert fingerprint["result_file"] == str(work_dir / "returned_res.mat")
    assert fingerprint["variables"][0]["values"] == [1.0, 2.0, 3.0]
    assert controller.closed


def test_default_simulation_runner_detects_empty_openmodelica_result_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    matrix = tool.load_matrix(_write_matrix(tmp_path, _matrix_payload(tolerance=1e-6)))
    entry = matrix.entries[0]
    assert entry.simulation is not None
    controller = FakeMatrixSimulationController(
        result_file={
            "resultFile": "",
            "messages": "Simulation execution failed for model: CybSim.Test.PKmetricsOne.biCmpPK",
        }
    )
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    package_mo = tmp_path / "package.mo"
    package_mo.write_text("within;\npackage CybSim end CybSim;\n", encoding="utf-8")
    monkeypatch.setattr(tool.class_tool, "create_controller", lambda **kwargs: controller)

    fingerprint = tool.default_simulation_runner(
        repo_root=tmp_path,
        cybsim_root=tmp_path / "cybsim",
        package_mo=package_mo,
        paths=SimpleNamespace(work_dir=work_dir),
        matrix=matrix,
        entry=entry,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert fingerprint["status"] == "FAIL"
    assert any(item["code"] == "SIMULATE_FAILED" for item in fingerprint["diagnostics"])
    assert not any(call.startswith("readSimulationResultVars(") for call in controller.calls)


def test_capture_aggregates_class_reports_and_writes_baseline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    matrix_path = _write_matrix(tmp_path)
    baseline_out = tmp_path / "baseline.json"
    class_calls: list[tuple[str, tuple[str, ...]]] = []
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_matrix_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        matrix_path=matrix_path,
        mode="capture",
        baseline=None,
        baseline_out=str(baseline_out),
        overwrite_baseline=False,
        run_id="capture",
        json_out=None,
        class_runner=_fake_class_runner(class_calls),
        simulation_runner=_fake_simulation_runner(),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert report["status"] == "PASS"
    assert class_calls == [("biCmpPK", ("load", "exists", "restriction", "check", "instantiate"))]
    assert Path(report["artifacts"]["json_report"]).is_file()
    assert Path(report["artifacts"]["log"]).is_file()
    assert baseline_out.is_file()
    assert not common.is_path_inside(Path(report["roots"]["output_dir"]), cybsim_root)

    baseline = json.loads(baseline_out.read_text(encoding="utf-8"))
    assert baseline["schema_version"] == tool.FINGERPRINT_SCHEMA_VERSION
    assert baseline["fingerprints"][0]["variables"][0]["values"] == [1.0, 2.0, 3.0]


def test_capture_continues_with_later_entry_after_required_class_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    matrix_path = _write_matrix(
        tmp_path,
        {
            "schema_version": tool.MATRIX_SCHEMA_VERSION,
            "matrix_id": "continue-after-failure",
            "entries": [
                {
                    "id": "first_fails",
                    "class": "CybSim.Test.FirstFails",
                    "stages": ["load", "exists", "restriction"],
                    "required": True,
                    "rationale": "Required failure must not suppress later independent evidence.",
                    "expected_restriction": "model",
                },
                {
                    "id": "second_passes",
                    "class": "CybSim.Test.SecondPasses",
                    "stages": ["load", "exists", "restriction"],
                    "required": True,
                    "rationale": "Later entry must still execute after the first required failure.",
                    "expected_restriction": "model",
                },
            ],
        },
    )
    calls: list[str] = []
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    def class_runner(**kwargs):
        entry = kwargs["entry"]
        calls.append(entry.id)
        status = common.STATUS_SOURCE_ERROR if entry.id == "first_fails" else common.STATUS_PASS
        return common.EXIT_CODES[status], _class_report(entry, status=status)

    exit_code, report = tool.run_matrix_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        matrix_path=matrix_path,
        mode="capture",
        baseline=None,
        baseline_out=str(tmp_path / "unused-baseline.json"),
        overwrite_baseline=False,
        run_id="continue-after-failure",
        json_out=None,
        class_runner=class_runner,
        simulation_runner=_fake_simulation_runner(),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == common.EXIT_CODES[common.STATUS_SOURCE_ERROR]
    assert report["status"] == common.STATUS_SOURCE_ERROR
    assert calls == ["first_fails", "second_passes"]
    assert [
        (entry["id"], entry["status"])
        for entry in report["matrix_validation"]["entries"]
    ] == [
        ("first_fails", "FAIL"),
        ("second_passes", "PASS"),
    ]
    assert [
        (fingerprint["entry_id"], fingerprint["status"])
        for fingerprint in report["matrix_validation"]["fingerprints"]
    ] == [
        ("first_fails", "FAIL"),
        ("second_passes", "PASS"),
    ]


def test_capture_rejects_outputs_inside_cybsim(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    matrix_path = _write_matrix(tmp_path)
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    with pytest.raises(AgentToolError, match="inside the independent CybSim"):
        tool.run_matrix_validation(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            matrix_path=matrix_path,
            mode="capture",
            baseline=None,
            baseline_out=str(cybsim_root / "baseline.json"),
            overwrite_baseline=False,
            run_id="unsafe",
            json_out=None,
            class_runner=_fake_class_runner([]),
            simulation_runner=_fake_simulation_runner(),
            now=dt.datetime(2026, 1, 2, 3, 4, 5),
        )


def test_capture_protects_existing_baseline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    matrix_path = _write_matrix(tmp_path)
    baseline_out = tmp_path / "baseline.json"
    baseline_out.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_matrix_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        matrix_path=matrix_path,
        mode="capture",
        baseline=None,
        baseline_out=str(baseline_out),
        overwrite_baseline=False,
        run_id="protected",
        json_out=None,
        class_runner=_fake_class_runner([]),
        simulation_runner=_fake_simulation_runner(),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 3
    assert report["status"] == "TOOL_ERROR"
    assert report["diagnostics"][0]["code"] == "BASELINE_OVERWRITE_PROTECTED"


def test_compare_detects_tolerance_exceeded(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    matrix_path = _write_matrix(tmp_path)
    baseline_path = tmp_path / "baseline.json"
    baseline_path.write_text(
        json.dumps(
            {
                "schema_version": tool.FINGERPRINT_SCHEMA_VERSION,
                "matrix_id": "unit-matrix",
                "fingerprints": [
                    {
                        "entry_id": "biCmpPK",
                        "time_samples": [0.0, 0.5, 1.0],
                        "variables": [
                            {
                                "source": "central",
                                "result": "x",
                                "values": [1.0, 2.0, 3.0],
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_matrix_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        matrix_path=matrix_path,
        mode="compare",
        baseline=str(baseline_path),
        baseline_out=None,
        overwrite_baseline=False,
        run_id="compare",
        json_out=None,
        class_runner=_fake_class_runner([]),
        simulation_runner=_fake_simulation_runner({"biCmpPK": [1.0, 2.5, 3.0]}),
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 2
    assert report["status"] == "SOURCE_ERROR"
    diagnostics = report["matrix_validation"]["comparisons"][0]["diagnostics"]
    assert any(item["code"] == "TOLERANCE_EXCEEDED" for item in diagnostics)


def test_compare_detects_missing_variable_and_incompatible_grid(tmp_path: Path) -> None:
    matrix = tool.load_matrix(_write_matrix(tmp_path))
    entry = matrix.entries[0]
    current = {
        "entry_id": "biCmpPK",
        "time_samples": [0.0, 0.5, 1.0],
        "variables": [{"result": "x", "values": [1.0, 2.0, 3.0]}],
    }
    baseline = {
        "entry_id": "biCmpPK",
        "time_samples": [0.0, 1.0],
        "variables": [{"result": "other", "values": [1.0, 3.0]}],
    }

    comparison = tool.compare_fingerprints(entry=entry, current=current, baseline=baseline)

    assert comparison["status"] == "FAIL"
    codes = {item["code"] for item in comparison["diagnostics"]}
    assert "INCOMPATIBLE_GRID" in codes
    assert "MISSING_VARIABLE" in codes


def test_legacy_om1_import_writes_deterministic_canonical_fingerprint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    legacy_report, legacy_md, result_vars = _write_legacy_om1_fixture(tmp_path, repo_root, cybsim_root)
    baseline_a = tmp_path / "baseline_a.json"
    baseline_b = tmp_path / "baseline_b.json"
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))
    monkeypatch.setattr(
        tool.class_tool,
        "create_controller",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("OpenModelica must not run")),
    )

    for baseline_out in (baseline_a, baseline_b):
        exit_code, report = tool.run_legacy_om1_baseline_import(
            repo_root=repo_root,
            cybsim_root=cybsim_root,
            legacy_report=str(legacy_report),
            legacy_baseline_md=str(legacy_md),
            legacy_result_vars=[str(result_vars)],
            baseline_out=str(baseline_out),
            overwrite_baseline=False,
            matrix_id="om1-validation-matrix",
            run_id=f"import_{baseline_out.stem}",
            json_out=None,
            now=dt.datetime(2026, 1, 2, 3, 4, 5),
        )
        assert exit_code == 0
        assert report["status"] == "PASS"

    assert baseline_a.read_text(encoding="utf-8") == baseline_b.read_text(encoding="utf-8")
    payload = json.loads(baseline_a.read_text(encoding="utf-8"))
    assert payload["schema_version"] == tool.FINGERPRINT_SCHEMA_VERSION
    assert payload["capture_kind"] == "legacy-om1-import"
    assert payload["git"]["pyxcybsim"]["head"] == "legacy-pyx-head"
    assert payload["git"]["cybsim"]["head"] == "legacy-cybsim-head"
    assert payload["environment"]["openmodelica_version"] == "OpenModelica fixture"
    assert {item["role"] for item in payload["import"]["source_artifacts"]} == {
        "legacy_report",
        "legacy_baseline_markdown",
        "legacy_result_vars",
    }
    assert all(len(item["sha256"]) == 64 for item in payload["import"]["source_artifacts"])

    assert {fingerprint["entry_id"] for fingerprint in payload["fingerprints"]} == {"Structural", "demo"}
    structural = next(fingerprint for fingerprint in payload["fingerprints"] if fingerprint["entry_id"] == "Structural")
    assert structural["simulation_request"] is None
    assert structural["class_report"]["stage_results"][2]["stage"] == "check"

    fingerprint = next(fingerprint for fingerprint in payload["fingerprints"] if fingerprint["entry_id"] == "demo")
    assert fingerprint["simulation_request"]["tolerance"] == 1e-6
    assert fingerprint["simulation_request"]["method"] == "dassl"
    variables = {variable["result"]: variable for variable in fingerprint["variables"]}
    assert variables["x"]["values"] == [1.0, 2.0, 3.0]
    assert variables["x"]["required"] is True
    assert variables["stochX.so"]["required"] is False
    assert variables["stochX.so"]["metadata"]["legacy_required"] is True
    assert variables["stochX.so"]["metadata"]["stochastic_policy"] == "non_gating_no_reproducible_seed_evidence"
    assert fingerprint["omitted_variables"][0]["reason"] == "optional_unresolved"


def test_legacy_om1_import_protects_existing_baseline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    legacy_report, legacy_md, result_vars = _write_legacy_om1_fixture(tmp_path, repo_root, cybsim_root)
    baseline_out = tmp_path / "baseline.json"
    baseline_out.write_text('{"keep": true}\n', encoding="utf-8")
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_legacy_om1_baseline_import(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        legacy_report=str(legacy_report),
        legacy_baseline_md=str(legacy_md),
        legacy_result_vars=[str(result_vars)],
        baseline_out=str(baseline_out),
        overwrite_baseline=False,
        matrix_id="om1-validation-matrix",
        run_id="protected_import",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 3
    assert report["status"] == "TOOL_ERROR"
    assert report["diagnostics"][0]["code"] == "BASELINE_OVERWRITE_PROTECTED"
    assert baseline_out.read_text(encoding="utf-8") == '{"keep": true}\n'


def test_legacy_om1_import_rejects_unresolved_ambiguous_required_variable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    legacy_report, legacy_md, result_vars = _write_legacy_om1_fixture(
        tmp_path,
        repo_root,
        cybsim_root,
        fingerprints=[
            _legacy_fingerprint(
                "ambiguous_source",
                None,
                [],
                required=True,
                resolution_status="component_array_ambiguous_first",
                candidates=["x", "y"],
            )
        ],
        result_vars=["x", "y"],
    )
    baseline_out = tmp_path / "baseline.json"
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_legacy_om1_baseline_import(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        legacy_report=str(legacy_report),
        legacy_baseline_md=str(legacy_md),
        legacy_result_vars=[str(result_vars)],
        baseline_out=str(baseline_out),
        overwrite_baseline=False,
        matrix_id="om1-validation-matrix",
        run_id="ambiguous_import",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 3
    assert report["status"] == "TOOL_ERROR"
    assert not baseline_out.exists()
    assert report["diagnostics"][0]["code"] == "LEGACY_BASELINE_IMPORT_FAILED"
    assert "no exact resolved result variable" in report["diagnostics"][0]["exception_message"]


def test_legacy_om1_import_rejects_nonfinite_required_fingerprint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    legacy_report, legacy_md, result_vars = _write_legacy_om1_fixture(
        tmp_path,
        repo_root,
        cybsim_root,
        fingerprints=[_legacy_fingerprint("source_x", "x", [1.0, float("nan"), 3.0])],
        result_vars=["x"],
    )
    baseline_out = tmp_path / "baseline.json"
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))

    exit_code, report = tool.run_legacy_om1_baseline_import(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        legacy_report=str(legacy_report),
        legacy_baseline_md=str(legacy_md),
        legacy_result_vars=[str(result_vars)],
        baseline_out=str(baseline_out),
        overwrite_baseline=False,
        matrix_id="om1-validation-matrix",
        run_id="nonfinite_import",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 3
    assert report["status"] == "TOOL_ERROR"
    assert not baseline_out.exists()
    assert "must be finite" in report["diagnostics"][0]["exception_message"]


def test_static_validate_checks_matrix_and_imported_baseline_compatibility(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    legacy_report, legacy_md, result_vars = _write_legacy_om1_fixture(tmp_path, repo_root, cybsim_root)
    baseline_out = tmp_path / "baseline.json"
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))
    exit_code, _ = tool.run_legacy_om1_baseline_import(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        legacy_report=str(legacy_report),
        legacy_baseline_md=str(legacy_md),
        legacy_result_vars=[str(result_vars)],
        baseline_out=str(baseline_out),
        overwrite_baseline=False,
        matrix_id="om1-validation-matrix",
        run_id="compat_import",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )
    assert exit_code == 0

    matrix_path = _write_matrix(
        tmp_path,
        {
            "schema_version": tool.MATRIX_SCHEMA_VERSION,
            "matrix_id": "om1-validation-matrix",
            "entries": [
                {
                    "id": "Structural",
                    "class": "CybSim.Test.Structural",
                    "stages": ["load", "exists", "restriction", "check"],
                    "required": True,
                    "rationale": "Structural fixture.",
                },
                {
                    "id": "demo",
                    "class": "CybSim.Test.Demo",
                    "stages": ["load", "exists", "restriction", "check", "instantiate", "simulate"],
                    "required": True,
                    "rationale": "Numeric fixture.",
                    "simulation": {
                        "start_time": 0.0,
                        "stop_time": 1.0,
                        "number_of_intervals": 2,
                        "time_samples": [0.0, 0.5, 1.0],
                        "method": "dassl",
                        "tolerance": 1e-6,
                        "variables": [
                            {
                                "source": "source_x",
                                "result": "x",
                                "required": True,
                                "abs_tol": 1e-9,
                                "rel_tol": 1e-6,
                            }
                        ],
                    },
                },
            ],
        },
    )

    exit_code, report = tool.run_matrix_static_validation(
        repo_root=repo_root,
        cybsim_root=cybsim_root,
        matrix_path=matrix_path,
        baseline=str(baseline_out),
        run_id="compat_validate",
        json_out=None,
        now=dt.datetime(2026, 1, 2, 3, 4, 5),
    )

    assert exit_code == 0
    assert report["status"] == "PASS"
    compatibility = report["matrix_validation"]["baseline_compatibility"]
    assert compatibility["status"] == "PASS"
    assert compatibility["checked_entries"] == 2
    assert compatibility["checked_variables"] == 1


def test_main_emits_paths_and_status(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo_root, cybsim_root = _write_minimal_roots(tmp_path)
    matrix_path = _write_matrix(tmp_path)
    monkeypatch.setattr(tool, "find_repo_root", lambda: repo_root)
    monkeypatch.setattr(tool, "collect_git_identity", _fake_git_collector(repo_root, cybsim_root))
    monkeypatch.setattr(tool, "default_class_runner", _fake_class_runner([]))
    monkeypatch.setattr(tool, "default_simulation_runner", _fake_simulation_runner())

    code = tool.main(
        [
            "--matrix",
            str(matrix_path),
            "--mode",
            "capture",
            "--cybsim-root",
            str(cybsim_root),
            "--run-id",
            "cli",
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert "STATUS=PASS" in output
    assert "JSON_REPORT=" in output
    assert "LOG=" in output
    assert "BASELINE_OUT=" in output

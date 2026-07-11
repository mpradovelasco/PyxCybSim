from __future__ import annotations

import builtins
import datetime as dt
import importlib
import json
import sys
from pathlib import Path

import pytest

from tools.agent import _cybsim_common as common
from tools.agent import cybsim_validate_matrix as tool
from tools.agent._common import AgentToolError


pytestmark = pytest.mark.sandbox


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


def _matrix_payload(*, simulate: bool = True) -> dict:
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

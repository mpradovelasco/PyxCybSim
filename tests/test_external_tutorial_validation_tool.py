from __future__ import annotations

from pathlib import Path

import pytest

from tools.agent import run_external_tutorials as tool
from tools.agent._common import LoggedRun


pytestmark = pytest.mark.sandbox


def test_fake_first_plan_uses_only_fake_runner_contract_tutorials() -> None:
    plan = tool.build_tutorial_plan("fake-first")

    names = {item.name for item in plan}
    assert "external_experimentspec_single_run_demo" in names
    assert "external_expression_input_trajectory_wrapper_demo" in names
    assert "external_fmu_roundtrip_demo" not in names
    assert "external_fmu_ryu2022_real_demo" not in names
    assert "external_om_bicmpk_real_demo" not in names
    assert all("--runtime-smoke" not in item.args for item in plan)
    assert {item.runtime for item in plan} == {"fake-first"}
    assert all(item.path.startswith("experiments/tutorial/fake_first/") for item in plan)


def test_real_runtime_plan_includes_real_declarative_and_smoke_tutorials() -> None:
    plan = tool.build_tutorial_plan("real-runtime")
    by_name = {item.name: item for item in plan}

    assert by_name["external_fmu_ryu2022_real_demo"].path == (
        "experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py"
    )
    assert by_name["external_fmu_ryu2022_real_demo"].runtime == "real-fmu"
    assert by_name["external_fmu_ryu2022_real_demo"].artifacts == (
        "experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb",
    )
    assert by_name["external_om_bicmpk_real_demo"].path == (
        "experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py"
    )
    assert by_name["external_om_bicmpk_real_demo"].runtime == "real-openmodelica"
    assert by_name["external_om_bicmpk_real_demo"].artifacts == (
        "experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb",
    )
    assert by_name["direct_om_combitimetable_wrapper_demo"].path == (
        "experiments/tutorial/direct_om_combitimetable_wrapper_demo.py"
    )
    assert "wrapper smoke" in by_name["direct_om_combitimetable_wrapper_demo"].description
    assert "external_fmu_roundtrip_demo" in by_name
    assert all(item.runtime.startswith("real-") for item in plan)


def test_result_detection_handles_pass_skip_and_failure() -> None:
    assert tool.detect_status(0, "RESULT=PASSED\n")[0] == "passed"
    assert tool.detect_status(0, "SKIP: FMPy is not importable\n") == (
        "skipped",
        "FMPy is not importable",
    )
    assert tool.detect_status(0, "RESULT=SKIPPED\nREASON=no omc\n") == (
        "skipped",
        "no omc",
    )
    assert tool.detect_status(1, "RESULT=FAILED\nERROR=boom\n")[0] == "failed"


def test_summary_reports_passed_with_skips() -> None:
    results = (
        tool.TutorialResult(
            name="passed",
            status="passed",
            command=("python", "passed.py"),
            exit_code=0,
            log_path="notes/agent-runs/passed.log",
            elapsed_seconds=0.1,
        ),
        tool.TutorialResult(
            name="skipped",
            status="skipped",
            command=("python", "skipped.py"),
            exit_code=0,
            log_path="notes/agent-runs/skipped.log",
            elapsed_seconds=0.1,
            skip_reason="optional runtime missing",
        ),
    )

    summary = tool.summarize_results(mode="fake-first", results=results)

    assert summary["overall_status"] == "passed_with_skips"
    assert summary["counts"] == {"passed": 1, "skipped": 1, "failed": 0, "total": 2}
    assert summary["results"][1]["skip_reason"] == "optional runtime missing"


def test_summary_schema_records_runtime_logs_skips_artifacts_and_preflight() -> None:
    result = tool.TutorialResult(
        name="skipped-real",
        status="skipped",
        command=("python", "real.py"),
        exit_code=0,
        log_path="notes/agent-runs/preflight.log",
        elapsed_seconds=0.0,
        skip_reason="preflight failed",
        runtime="real-fmu",
        description="Real runtime tutorial.",
        artifacts=("experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb",),
    )

    summary = tool.summarize_results(
        mode="real-runtime",
        results=(result,),
        preflight={"exit_code": 1, "log_path": "notes/agent-runs/preflight.log"},
    )

    payload = summary["results"][0]
    assert payload["runtime"] == "real-fmu"
    assert tuple(payload["command"]) == ("python", "real.py")
    assert payload["exit_code"] == 0
    assert payload["log_path"] == "notes/agent-runs/preflight.log"
    assert payload["skip_reason"] == "preflight failed"
    assert tuple(payload["artifacts"]) == (
        "experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb",
    )
    assert summary["preflight"] == {
        "exit_code": 1,
        "log_path": "notes/agent-runs/preflight.log",
    }


def test_run_tutorial_command_writes_log_backed_result(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path
    script = tmp_path / "demo.py"
    script.write_text("print('demo')\n", encoding="utf-8")
    log_path = tmp_path / "demo.log"

    def fake_make_log_path(_repo_root: Path, *, label: str, suffix: str = ".log", log_root=None) -> Path:
        assert "external_tutorial_demo" in label
        return log_path

    def fake_run_logged(cmd, *, cwd: Path, log_path: Path, timeout=None, env=None) -> LoggedRun:
        assert cwd == repo_root
        assert Path(cmd[1]) == script
        log_path.write_text("RESULT=PASSED\n", encoding="utf-8")
        return LoggedRun(cmd=tuple(str(item) for item in cmd), cwd=cwd, log_path=log_path, returncode=0)

    monkeypatch.setattr(tool, "make_log_path", fake_make_log_path)
    monkeypatch.setattr(tool, "run_logged", fake_run_logged)

    result = tool.run_tutorial_command(
        tool.TutorialCommand(name="demo", path="demo.py"),
        repo_root=repo_root,
    )

    assert result.status == "passed"
    assert result.exit_code == 0
    assert result.log_path == "demo.log"


def test_fake_first_main_does_not_run_preflight(monkeypatch: pytest.MonkeyPatch) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    seen: list[str] = []
    captured: dict[str, object] = {}

    def forbidden_preflight(_repo_root: Path) -> tuple[int, Path, str]:
        raise AssertionError("fake-first mode must not run Modelica/FMU preflight")

    def fake_run(command: tool.TutorialCommand, *, repo_root: Path) -> tool.TutorialResult:
        seen.append(command.name)
        return tool.TutorialResult(
            name=command.name,
            status="passed",
            command=("python", command.path, *command.args),
            exit_code=0,
            log_path=f"notes/agent-runs/{command.name}.log",
            elapsed_seconds=0.01,
            runtime=command.runtime,
            description=command.description,
            artifacts=command.artifacts,
        )

    def fake_write_summary(
        repo_root: Path,
        summary: dict[str, object],
        *,
        mode: str,
    ) -> Path:
        captured["summary"] = summary
        captured["mode"] = mode
        return repo_root / "summary.json"

    monkeypatch.setattr(tool, "find_repo_root", lambda: repo_root)
    monkeypatch.setattr(tool, "_run_preflight", forbidden_preflight)
    monkeypatch.setattr(tool, "run_tutorial_command", fake_run)
    monkeypatch.setattr(tool, "write_summary", fake_write_summary)
    monkeypatch.setattr(tool, "_print_human_summary", lambda *args, **kwargs: None)

    assert tool.main(["--mode", "fake-first"]) == 0
    assert seen == [command.name for command in tool.FAKE_FIRST_TUTORIALS]
    assert captured["mode"] == "fake-first"
    assert "preflight" not in captured["summary"]


def test_real_runtime_preflight_failure_skips_commands_and_records_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    preflight_log = tmp_path / "preflight.log"
    preflight_log.write_text("preflight failed\n", encoding="utf-8")
    expected_preflight_log = tool.repo_relative(preflight_log, repo_root)
    captured: dict[str, object] = {}

    def fake_run_preflight(_repo_root: Path) -> tuple[int, Path, str]:
        return 1, preflight_log, "preflight failed"

    def forbidden_run(
        command: tool.TutorialCommand,
        *,
        repo_root: Path,
    ) -> tool.TutorialResult:
        raise AssertionError(f"real-runtime command should be skipped: {command.name}")

    def fake_write_summary(
        repo_root: Path,
        summary: dict[str, object],
        *,
        mode: str,
    ) -> Path:
        captured["summary"] = summary
        captured["mode"] = mode
        return repo_root / "summary.json"

    monkeypatch.setattr(tool, "find_repo_root", lambda: repo_root)
    monkeypatch.setattr(tool, "_run_preflight", fake_run_preflight)
    monkeypatch.setattr(tool, "run_tutorial_command", forbidden_run)
    monkeypatch.setattr(tool, "write_summary", fake_write_summary)
    monkeypatch.setattr(tool, "_print_human_summary", lambda *args, **kwargs: None)

    assert tool.main(["--mode", "real-runtime"]) == 0

    summary = captured["summary"]
    assert captured["mode"] == "real-runtime"
    assert summary["overall_status"] == "passed_with_skips"
    assert summary["counts"] == {
        "passed": 0,
        "skipped": len(tool.REAL_RUNTIME_TUTORIALS),
        "failed": 0,
        "total": len(tool.REAL_RUNTIME_TUTORIALS),
    }
    assert summary["preflight"]["exit_code"] == 1
    assert summary["preflight"]["log_path"] == expected_preflight_log
    assert all(item["status"] == "skipped" for item in summary["results"])
    assert all(item["log_path"] == expected_preflight_log for item in summary["results"])
    assert all(
        item["skip_reason"] == "Modelica/FMU preflight failed; real-runtime tutorials were not run."
        for item in summary["results"]
    )
    fmu_result = next(
        item for item in summary["results"] if item["name"] == "external_fmu_ryu2022_real_demo"
    )
    assert tuple(fmu_result["artifacts"]) == (
        "experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb",
    )

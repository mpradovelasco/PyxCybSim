from __future__ import annotations

import argparse
import json
import multiprocessing
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from tools.agent import run_tests
from tools.agent._common import HARD_TIMEOUT_EXIT_CODE, INACTIVITY_TIMEOUT_EXIT_CODE

pytestmark = pytest.mark.sandbox


def _args(**overrides: object) -> argparse.Namespace:
    values = dict(
        scope="sandbox", marker=None, paths=[], pytest_args=[], tb="short",
        maxfail=1, basetemp=None, capture=False,
    )
    values.update(overrides)
    return argparse.Namespace(**values)


def _basetemp(command: list[str]) -> Path:
    return Path(command[command.index("--basetemp") + 1])


@pytest.fixture
def harness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    def child(command, *, cwd, log_path, timeout):
        return SimpleNamespace(returncode=0, log_path=log_path)

    runner = Mock(side_effect=child)
    preflight = Mock(return_value=0)
    logs = Mock(wraps=run_tests.make_log_path)
    monkeypatch.setattr(run_tests, "find_repo_root", lambda: tmp_path)
    monkeypatch.setattr(
        run_tests, "_available_markers",
        lambda root: {"sandbox", "r", "modelica", "llm", "slow", "notebook", "integration"},
    )
    monkeypatch.setattr(run_tests, "run_logged", runner)
    monkeypatch.setattr(run_tests, "native_settings_snapshot", Mock(return_value={"fixture": "unchanged"}))
    monkeypatch.setattr(run_tests, "_run_preflight", preflight)
    monkeypatch.setattr(run_tests, "make_log_path", logs)
    monkeypatch.setattr(run_tests, "tail_text", Mock(return_value="child output"))
    return SimpleNamespace(root=tmp_path, runner=runner, preflight=preflight, logs=logs)


def test_default_command_allocates_absolute_dated_basetemp(tmp_path, monkeypatch):
    fixed = datetime(2026, 10, 13, 23, 59, 59)
    monkeypatch.setattr(run_tests, "datetime", SimpleNamespace(now=lambda: fixed))
    command, marker = run_tests.build_pytest_command(_args(), tmp_path)
    path = _basetemp(command)
    assert path.is_absolute() and path.is_dir()
    assert path.parent == tmp_path / "notes" / "agent-runs" / "2026-10-13" / "pytest-temp"
    assert path.name.startswith("pytest-")
    assert path != tmp_path and path.parent != tmp_path
    assert not list(tmp_path.glob(".pytest_tmp*"))
    assert command[:3] == [sys.executable, "-m", "pytest"]
    assert marker == "sandbox and not slow"


def test_repeated_allocations_retain_previous_evidence(tmp_path):
    first = Path(run_tests._allocate_basetemp(tmp_path))
    evidence = first / "evidence.txt"
    evidence.write_text("retain", encoding="utf-8")
    second = Path(run_tests._allocate_basetemp(tmp_path))
    assert first != second
    assert second.is_dir()
    assert evidence.read_text(encoding="utf-8") == "retain"


def test_simultaneous_threads_allocate_independently(tmp_path, monkeypatch):
    barrier = Barrier(2)
    original = run_tests.tempfile.mkdtemp

    def simultaneous(*args, **kwargs):
        barrier.wait(timeout=10)
        return original(*args, **kwargs)

    monkeypatch.setattr(run_tests.tempfile, "mkdtemp", simultaneous)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run_tests.build_pytest_command, _args(), tmp_path) for _ in range(2)]
        paths = [_basetemp(f.result(timeout=15)[0]) for f in futures]
    assert paths[0] != paths[1]
    assert all(path.is_dir() for path in paths)


def _allocate_in_process(root, barrier, results):
    barrier.wait(timeout=15)
    results.put(run_tests._allocate_basetemp(Path(root)))


def test_spawned_processes_allocate_independently(tmp_path):
    context = multiprocessing.get_context("spawn")
    barrier = context.Barrier(2)
    results = context.Queue()
    processes = [
        context.Process(target=_allocate_in_process, args=(str(tmp_path), barrier, results))
        for _ in range(2)
    ]
    try:
        for process in processes:
            process.start()
        paths = [Path(results.get(timeout=20)) for _ in processes]
        for process in processes:
            process.join(timeout=10)
            assert process.exitcode == 0
        assert paths[0] != paths[1]
        assert all(path.is_dir() for path in paths)
    finally:
        for process in processes:
            if process.is_alive():
                process.terminate()
                process.join(timeout=10)
        results.close()
        results.join_thread()


@pytest.mark.parametrize("absolute", [False, True])
def test_explicit_override_is_preserved_without_allocation(harness, monkeypatch, absolute):
    override = str(harness.root / "explicit with spaces") if absolute else "relative with spaces"
    allocate = Mock(side_effect=AssertionError("unexpected automatic allocation"))
    monkeypatch.setattr(run_tests, "_allocate_basetemp", allocate)
    assert run_tests.main(["--basetemp", override]) == 0
    command = harness.runner.call_args.args[0]
    assert command[command.index("--basetemp") + 1] == override
    allocate.assert_not_called()
    assert not (harness.root / "notes" / "agent-runs" / datetime.now().strftime("%Y-%m-%d") / "pytest-temp").exists()


@pytest.mark.parametrize("extra", [["--basetemp", "later"], ["--basetemp=later"]])
@pytest.mark.parametrize("wrapper_override", [None, "earlier"])
def test_extra_override_preserves_precedence_without_allocation(
    harness, monkeypatch, extra, wrapper_override,
):
    allocate = Mock(side_effect=AssertionError("unexpected automatic allocation"))
    monkeypatch.setattr(run_tests, "_allocate_basetemp", allocate)
    argv = [] if wrapper_override is None else ["--basetemp", wrapper_override]
    assert run_tests.main([*argv, "--", *extra]) == 0
    command = harness.runner.call_args.args[0]
    assert command[-len(extra):] == extra
    if wrapper_override:
        assert command[command.index("--basetemp") + 1] == wrapper_override
    allocate.assert_not_called()


@pytest.mark.parametrize("scope,marker", list(run_tests.SCOPE_MARKERS.items()))
def test_scope_markers_are_preserved(tmp_path, scope, marker):
    command, effective = run_tests.build_pytest_command(_args(scope=scope, basetemp="explicit"), tmp_path)
    assert effective == marker
    assert command[command.index("-m", 3) + 1] == marker


@pytest.mark.parametrize("capture", [False, True])
def test_command_options_and_execution_interface(harness, capsys, capture):
    test_file = harness.root / "test_selected.py"
    test_file.write_text("", encoding="utf-8")
    argv = [
        "--scope", "safe", "--marker", "sandbox and integration", "--paths", str(test_file),
        "--maxfail", "3", "--tb", "long", "--timeout", "17", "--basetemp", "explicit",
    ]
    if capture:
        argv.append("--capture")
    argv.extend(["--", "-k", "selected", "--maxfail=5"])
    assert run_tests.main(argv) == 0
    command = harness.runner.call_args.args[0]
    expected = [
        sys.executable, "-m", "pytest", "test_selected.py", "-m", "sandbox and integration",
        "-vv", "--tb", "long", "--maxfail=3", "--basetemp", "explicit",
    ]
    if not capture:
        expected.append("-s")
    assert command == [*expected, "-k", "selected", "--maxfail=5"]
    log_path = harness.runner.call_args.kwargs["log_path"]
    assert log_path.parent == harness.root / "notes" / "agent-runs" / datetime.now().strftime("%Y-%m-%d")
    assert log_path.name.startswith("pytest_safe_") and log_path.suffix == ".log"
    assert harness.runner.call_args.kwargs == dict(cwd=harness.root, log_path=log_path, timeout=17)
    harness.logs.assert_called_once_with(harness.root, label="pytest_safe_" + str(test_file))
    harness.preflight.assert_not_called()
    output = capsys.readouterr().out
    for key in ("REPO_ROOT", "PYTHON", "SCOPE", "MARKER", "COMMAND", "LOG", "EXIT_CODE"):
        assert key + "=" in output
    assert "COMMAND=" + " ".join(command) in output


@pytest.mark.parametrize(
    "argv,targets",
    [
        (["--scope", "r"], ["r", "rpy2", "pknca"]),
        (["--scope", "modelica"], ["modelica", "fmu"]),
        (["--scope", "llm"], ["llm"]),
        (["--scope", "notebook", "--preflight", "always"], ["jupyter"]),
        (["--preflight-target", "fmu", "--preflight-target", "fmu"], ["fmu"]),
        (["--scope", "r", "--preflight", "never"], None),
    ],
)
def test_preflight_selection_is_preserved(harness, argv, targets):
    assert run_tests.main([*argv, "--basetemp", "explicit"]) == 0
    if targets is None:
        harness.preflight.assert_not_called()
    else:
        harness.preflight.assert_called_once_with(harness.root, targets)
    harness.runner.assert_called_once()


def test_failed_preflight_returns_before_allocation_or_execution(harness, monkeypatch):
    harness.preflight.return_value = 124
    allocate = Mock()
    monkeypatch.setattr(run_tests, "_allocate_basetemp", allocate)
    assert run_tests.main(["--scope", "llm"]) == 124
    allocate.assert_not_called()
    harness.logs.assert_not_called()
    harness.runner.assert_not_called()


@pytest.mark.parametrize("exit_code", [0, 7, HARD_TIMEOUT_EXIT_CODE, INACTIVITY_TIMEOUT_EXIT_CODE])
def test_authoritative_child_exit_and_temporary_evidence_are_preserved(harness, capsys, exit_code):
    def child(command, *, cwd, log_path, timeout):
        (_basetemp(command) / "child-evidence.txt").write_text("retain", encoding="utf-8")
        return SimpleNamespace(returncode=exit_code, log_path=log_path)

    harness.runner.side_effect = child
    assert run_tests.main([]) == exit_code
    path = _basetemp(harness.runner.call_args.args[0])
    assert (path / "child-evidence.txt").read_text(encoding="utf-8") == "retain"
    output = capsys.readouterr().out
    assert f"EXIT_CODE={exit_code}" in output
    assert str(path) in output
    assert ("--- LOG TAIL ---" in output) == (exit_code != 0)


@pytest.mark.parametrize("failure_stage", ["parent", "allocation"])
def test_allocation_failure_is_bounded_without_pytest_or_fallback(
    harness, monkeypatch, capsys, failure_stage,
):
    failure = Mock(side_effect=OSError("injected filesystem failure"))
    if failure_stage == "parent":
        monkeypatch.setattr(Path, "mkdir", failure)
    else:
        monkeypatch.setattr(run_tests.tempfile, "mkdtemp", failure)
    assert run_tests.main([]) == 2
    harness.runner.assert_not_called()
    harness.logs.assert_not_called()
    assert not list(harness.root.glob(".pytest_tmp*"))
    error = capsys.readouterr().err
    assert "Could not allocate pytest basetemp under" in error
    assert "injected filesystem failure" in error


def test_missing_test_path_does_not_allocate(harness, monkeypatch):
    allocate = Mock()
    monkeypatch.setattr(run_tests, "_allocate_basetemp", allocate)
    assert run_tests.main(["--paths", "missing_test.py"]) == 2
    allocate.assert_not_called()
    harness.runner.assert_not_called()


@pytest.mark.parametrize("child_exit", [0, 7])
def test_native_guard_reports_drift_without_restoring_or_hiding_child_exit(
    harness, monkeypatch, capsys, child_exit,
):
    before, after = {"fixture": "before"}, {"fixture": "after"}
    monkeypatch.setattr(run_tests, "native_settings_snapshot", Mock(side_effect=[before, after]))
    harness.runner.side_effect = lambda *a, **kw: SimpleNamespace(returncode=child_exit, log_path=kw["log_path"])
    assert run_tests.main([]) == (child_exit or 1)
    assert harness.runner.call_count == 1
    output = capsys.readouterr().out
    assert f"CHILD_EXIT_CODE={child_exit}" in output
    assert "QT_SETTINGS_GUARD=FAIL" in output
    log = harness.runner.call_args.kwargs["log_path"]
    assert json.loads(log.with_suffix(".qsettings-before.json").read_text()) == before
    assert json.loads(log.with_suffix(".qsettings-after.json").read_text()) == after


@pytest.mark.parametrize("stage", ["before", "after"])
def test_unreadable_native_settings_fail_closed(harness, monkeypatch, capsys, stage):
    error = PermissionError("injected read-only registry denial")
    values = [error] if stage == "before" else [{"fixture": "before"}, error]
    monkeypatch.setattr(run_tests, "native_settings_snapshot", Mock(side_effect=values))
    assert run_tests.main([]) == 2
    output = capsys.readouterr()
    assert "Could not verify native Qt settings" in output.err
    assert "injected read-only registry denial" in output.err
    assert harness.runner.call_count == (stage == "after")
    if stage == "after":
        assert "CHILD_EXIT_CODE=0" in output.out


def test_native_snapshot_is_recorded_after_exceptional_child_termination(harness, monkeypatch):
    snapshots = Mock(side_effect=[{"fixture": "before"}, {"fixture": "after-exception"}])
    monkeypatch.setattr(run_tests, "native_settings_snapshot", snapshots)
    harness.runner.side_effect = run_tests.AgentToolError("injected child startup failure")
    assert run_tests.main([]) == 2
    assert snapshots.call_count == 2
    log = harness.runner.call_args.kwargs["log_path"]
    assert json.loads(log.with_suffix(".qsettings-after.json").read_text()) == {"fixture": "after-exception"}

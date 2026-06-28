from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import (
        AgentToolError,
        command_to_string,
        find_repo_root,
        make_log_path,
        print_kv,
        repo_relative,
        resolve_repo_path,
        run_logged,
        tail_text,
    )
else:  # pragma: no cover
    from ._common import (
        AgentToolError,
        command_to_string,
        find_repo_root,
        make_log_path,
        print_kv,
        repo_relative,
        resolve_repo_path,
        run_logged,
        tail_text,
    )


@dataclass(frozen=True)
class TutorialCommand:
    """One tutorial command managed by this helper."""

    name: str
    path: str
    args: tuple[str, ...] = ()
    runtime: str = "fake-first"
    description: str = ""
    artifacts: tuple[str, ...] = ()


@dataclass(frozen=True)
class TutorialResult:
    """Machine-readable result for one tutorial command."""

    name: str
    status: str
    command: tuple[str, ...]
    exit_code: int
    log_path: str
    elapsed_seconds: float
    skip_reason: str | None = None
    runtime: str = "fake-first"
    description: str = ""
    artifacts: tuple[str, ...] = ()


FAKE_FIRST_TUTORIALS: tuple[TutorialCommand, ...] = (
    TutorialCommand(
        name="external_experimentspec_single_run_demo",
        path="experiments/tutorial/fake_first/external_experimentspec_single_run_demo.py",
        runtime="fake-first",
        description="External VERSION 1.1 .experimentspec with injected fake FMU runner.",
    ),
    TutorialCommand(
        name="external_expression_input_trajectory_wrapper_demo",
        path="experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.py",
        runtime="fake-first",
        description="External VERSION 1.2 expression input trajectory and wrapper binding.",
    ),
)

REAL_RUNTIME_TUTORIALS: tuple[TutorialCommand, ...] = (
    TutorialCommand(
        name="external_fmu_ryu2022_real_demo",
        path="experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.py",
        runtime="real-fmu",
        description="Real declarative FMU .experimentspec driver for the Ryu2022 tutorial model.",
        artifacts=("experiments/tutorial/ryu2022/external_fmu_ryu2022_real_demo.ipynb",),
    ),
    TutorialCommand(
        name="external_om_bicmpk_real_demo",
        path="experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.py",
        runtime="real-openmodelica",
        description="Real declarative Direct OpenModelica .experimentspec driver for biCmpPK.",
        artifacts=("experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb",),
    ),
    TutorialCommand(
        name="external_expression_input_trajectory_runtime_smoke",
        path="experiments/tutorial/fake_first/external_expression_input_trajectory_wrapper_demo.py",
        args=("--runtime-smoke",),
        runtime="real-openmodelica",
        description="Optional real OpenModelica runtime smoke for the table-first wrapper path.",
    ),
    TutorialCommand(
        name="direct_om_combitimetable_wrapper_demo",
        path="experiments/tutorial/direct_om_combitimetable_wrapper_demo.py",
        runtime="real-openmodelica",
        description="Optional direct OpenModelica CombiTimeTable wrapper smoke.",
    ),
    TutorialCommand(
        name="external_fmu_roundtrip_demo",
        path="experiments/tutorial/external_fmu_roundtrip_demo.py",
        runtime="real-fmu",
        description="Optional real FMU round trip when FMPy and a local FMU are available.",
    ),
)


def build_tutorial_plan(mode: str) -> tuple[TutorialCommand, ...]:
    if mode == "fake-first":
        return FAKE_FIRST_TUTORIALS
    if mode == "real-runtime":
        return REAL_RUNTIME_TUTORIALS
    if mode == "all":
        return (*FAKE_FIRST_TUTORIALS, *REAL_RUNTIME_TUTORIALS)
    raise AgentToolError(f"Unknown mode: {mode}")


def detect_status(exit_code: int, log_text: str) -> tuple[str, str | None]:
    """Classify a tutorial result from its exit code and stable printed markers."""

    skip_reason: str | None = None
    for raw_line in log_text.splitlines():
        line = raw_line.strip()
        upper = line.upper()
        if upper.startswith("RESULT=SKIPPED"):
            skip_reason = skip_reason or _find_log_value(log_text, "REASON")
            return "skipped", skip_reason
        if line.startswith("SKIP:"):
            return "skipped", line.removeprefix("SKIP:").strip()

    if exit_code != 0:
        return "failed", None

    for raw_line in log_text.splitlines():
        line = raw_line.strip().upper()
        if line.startswith("RESULT=PASSED") or line.startswith("RESULT=PASS"):
            return "passed", None

    return "passed", None


def _find_log_value(log_text: str, key: str) -> str | None:
    prefix = f"{key}="
    for raw_line in log_text.splitlines():
        line = raw_line.strip()
        if line.startswith(prefix):
            return line[len(prefix) :].strip()
    return None


def _run_preflight(repo_root: Path) -> tuple[int, Path, str]:
    script = repo_root / "tools" / "agent" / "preflight_runtime.py"
    if not script.is_file():
        raise AgentToolError(f"Missing preflight script: {script}")
    cmd = [sys.executable, str(script), "modelica", "fmu"]
    log_path = make_log_path(repo_root, label="external_tutorials_preflight_modelica_fmu")
    result = run_logged(cmd, cwd=repo_root, log_path=log_path)
    return result.returncode, log_path, tail_text(log_path, max_lines=80)


def _skipped_by_preflight(
    command: TutorialCommand,
    *,
    repo_root: Path,
    reason: str,
    log_path: str = "",
) -> TutorialResult:
    script_path = repo_root / command.path
    cmd = (sys.executable, str(script_path), *command.args)
    return TutorialResult(
        name=command.name,
        status="skipped",
        command=cmd,
        exit_code=0,
        log_path=log_path,
        elapsed_seconds=0.0,
        skip_reason=reason,
        runtime=command.runtime,
        description=command.description,
        artifacts=_resolve_artifacts(command, repo_root=repo_root),
    )


def _resolve_artifacts(command: TutorialCommand, *, repo_root: Path) -> tuple[str, ...]:
    return tuple(
        repo_relative(resolve_repo_path(path, repo_root=repo_root, must_exist=True), repo_root)
        for path in command.artifacts
    )


def run_tutorial_command(command: TutorialCommand, *, repo_root: Path) -> TutorialResult:
    script_path = resolve_repo_path(command.path, repo_root=repo_root, must_exist=True)
    cmd = [sys.executable, str(script_path), *command.args]
    log_path = make_log_path(repo_root, label=f"external_tutorial_{command.name}")
    start = time.monotonic()
    result = run_logged(cmd, cwd=repo_root, log_path=log_path)
    elapsed = time.monotonic() - start
    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    status, skip_reason = detect_status(result.returncode, log_text)
    return TutorialResult(
        name=command.name,
        status=status,
        command=tuple(cmd),
        exit_code=result.returncode,
        log_path=repo_relative(log_path, repo_root),
        elapsed_seconds=round(elapsed, 3),
        skip_reason=skip_reason,
        runtime=command.runtime,
        description=command.description,
        artifacts=_resolve_artifacts(command, repo_root=repo_root),
    )


def summarize_results(
    *,
    mode: str,
    results: Sequence[TutorialResult],
    preflight: dict[str, object] | None = None,
) -> dict[str, object]:
    failed = [item for item in results if item.status == "failed"]
    skipped = [item for item in results if item.status == "skipped"]
    if failed:
        overall = "failed"
    elif skipped:
        overall = "passed_with_skips"
    else:
        overall = "passed"
    payload: dict[str, object] = {
        "schema_version": 1,
        "mode": mode,
        "overall_status": overall,
        "counts": {
            "passed": sum(1 for item in results if item.status == "passed"),
            "skipped": len(skipped),
            "failed": len(failed),
            "total": len(results),
        },
        "results": [asdict(item) for item in results],
    }
    if preflight is not None:
        payload["preflight"] = preflight
    return payload


def write_summary(repo_root: Path, summary: dict[str, object], *, mode: str) -> Path:
    path = make_log_path(
        repo_root,
        label=f"external_tutorials_{mode}_summary",
        suffix=".json",
    )
    path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def _print_human_summary(summary: dict[str, object], summary_path: Path, repo_root: Path) -> None:
    print_kv("SUMMARY_JSON", repo_relative(summary_path, repo_root))
    print_kv("OVERALL_STATUS", summary["overall_status"])
    counts = summary["counts"]
    if isinstance(counts, dict):
        print(
            "COUNTS="
            + ",".join(
                f"{key}:{counts[key]}"
                for key in ("passed", "skipped", "failed", "total")
                if key in counts
            )
        )
    for item in summary["results"]:  # type: ignore[index]
        if not isinstance(item, dict):
            continue
        line = (
            f"TUTORIAL name={item['name']} status={item['status']} "
            f"exit_code={item['exit_code']} log={item['log_path']}"
        )
        if item.get("skip_reason"):
            line += f" skip_reason={item['skip_reason']}"
        if item.get("artifacts"):
            line += " artifacts=" + ",".join(str(path) for path in item["artifacts"])
        print(line)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run selected external PyxCybSim tutorials through a canonical agent helper."
    )
    parser.add_argument("--mode", choices=["fake-first", "real-runtime", "all"], default="fake-first")
    parser.add_argument(
        "--preflight",
        choices=["auto", "always", "never"],
        default="auto",
        help="Run Modelica/FMU preflight for real-runtime commands.",
    )
    parser.add_argument(
        "--preflight-fail-policy",
        choices=["skip", "fail"],
        default="skip",
        help="How to handle a failed real-runtime preflight.",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        help="Run only a named tutorial command. Can be repeated.",
    )
    parser.add_argument(
        "--json-to-stdout",
        action="store_true",
        help="Print the full machine-readable summary JSON to stdout.",
    )
    args = parser.parse_args(argv)

    try:
        repo_root = find_repo_root()
        plan = build_tutorial_plan(args.mode)
        if args.only:
            selected = set(args.only)
            plan = tuple(item for item in plan if item.name in selected)
            missing = selected - {item.name for item in plan}
            if missing:
                raise AgentToolError("Unknown tutorial name(s): " + ", ".join(sorted(missing)))
        if not plan:
            raise AgentToolError("No tutorial commands selected.")

        print_kv("REPO_ROOT", repo_root)
        print_kv("PYTHON", sys.executable)
        print_kv("MODE", args.mode)
        print_kv("COMMAND_COUNT", len(plan))

        preflight_payload: dict[str, object] | None = None
        preflight_failed = False
        should_preflight = args.preflight == "always" or (
            args.preflight == "auto"
            and any(item.runtime.startswith("real-") for item in plan)
        )
        if should_preflight:
            preflight_exit, preflight_log, preflight_tail = _run_preflight(repo_root)
            preflight_payload = {
                "command": command_to_string(
                    [sys.executable, str(repo_root / "tools" / "agent" / "preflight_runtime.py"), "modelica", "fmu"]
                ),
                "exit_code": preflight_exit,
                "log_path": repo_relative(preflight_log, repo_root),
                "tail": preflight_tail,
            }
            preflight_failed = preflight_exit != 0
            print_kv("PREFLIGHT_EXIT_CODE", preflight_exit)
            print_kv("PREFLIGHT_LOG", repo_relative(preflight_log, repo_root))

        results: list[TutorialResult] = []
        if preflight_failed and args.preflight_fail_policy == "fail":
            summary = summarize_results(mode=args.mode, results=(), preflight=preflight_payload)
            summary["overall_status"] = "failed"
            summary_path = write_summary(repo_root, summary, mode=args.mode)
            _print_human_summary(summary, summary_path, repo_root)
            return 1

        preflight_skip_reason = "Modelica/FMU preflight failed; real-runtime tutorials were not run."
        preflight_skip_log = ""
        if preflight_payload is not None:
            preflight_skip_log = str(preflight_payload.get("log_path") or "")
        for command in plan:
            if (
                preflight_failed
                and args.preflight_fail_policy == "skip"
                and command.runtime.startswith("real-")
            ):
                results.append(
                    _skipped_by_preflight(
                        command,
                        repo_root=repo_root,
                        reason=preflight_skip_reason,
                        log_path=preflight_skip_log,
                    )
                )
                continue
            print("RUNNING=" + command.name)
            results.append(run_tutorial_command(command, repo_root=repo_root))

        summary = summarize_results(mode=args.mode, results=results, preflight=preflight_payload)
        summary_path = write_summary(repo_root, summary, mode=args.mode)
        _print_human_summary(summary, summary_path, repo_root)
        if args.json_to_stdout:
            print(json.dumps(summary, indent=2, sort_keys=True))
        return 1 if summary["overall_status"] == "failed" else 0
    except AgentToolError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

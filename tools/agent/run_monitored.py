from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import (
        DEFAULT_REVIEW_AFTER_SECONDS,
        AgentToolError,
        find_repo_root,
        make_log_path,
        parse_extra_args,
        print_kv,
        resolve_repo_path,
        run_monitored,
    )
else:  # pragma: no cover
    from ._common import (
        DEFAULT_REVIEW_AFTER_SECONDS,
        AgentToolError,
        find_repo_root,
        make_log_path,
        parse_extra_args,
        print_kv,
        resolve_repo_path,
        run_monitored,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run an arbitrary noninteractive command with durable logging, periodic "
            "watchdog reviews, and optional inactivity/hard timeouts."
        )
    )
    parser.add_argument("--cwd", default=".", help="Working directory inside the repository.")
    parser.add_argument(
        "--review-after",
        type=float,
        default=DEFAULT_REVIEW_AFTER_SECONDS,
        help="Seconds between mandatory progress assessments (default: 300).",
    )
    parser.add_argument("--hard-timeout", type=float, help="Wall-clock termination limit in seconds.")
    parser.add_argument(
        "--inactivity-timeout",
        type=float,
        help="Terminate after this many seconds without stdout/stderr activity.",
    )
    parser.add_argument(
        "--expected-max-duration",
        type=float,
        help="Expected duration used to classify no-output review events.",
    )
    parser.add_argument("--label", default="monitored_command", help="Durable log filename label.")
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="Command and arguments after '--'. Shell parsing is not used.",
    )
    args = parser.parse_args(argv)

    try:
        repo_root = find_repo_root()
        cwd = resolve_repo_path(args.cwd, repo_root=repo_root, must_exist=True)
        if not cwd.is_dir():
            raise AgentToolError(f"Command cwd is not a directory: {cwd}")
        command = parse_extra_args(args.command)
        if not command:
            raise AgentToolError("A command is required after '--'.")
        log_path = make_log_path(repo_root, label=args.label)

        print_kv("REPO_ROOT", repo_root)
        print_kv("CWD", cwd)
        print_kv("LOG", log_path)
        print_kv("REVIEW_AFTER_SECONDS", args.review_after)
        print("COMMAND=" + " ".join(command))
        result = run_monitored(
            command,
            cwd=cwd,
            log_path=log_path,
            review_after=args.review_after,
            hard_timeout=args.hard_timeout,
            inactivity_timeout=args.inactivity_timeout,
            expected_max_duration=args.expected_max_duration,
        )
        print_kv("EXIT_CODE", result.returncode)
        print_kv("TIMED_OUT", result.timed_out)
        print_kv("INACTIVE_TIMEOUT", result.inactive_timeout)
        print_kv("TERMINATION_REASON", result.termination_reason or "ORDINARY_EXIT")
        print_kv("WATCHDOG_REVIEW_COUNT", result.review_count)
        print_kv("LOG", result.log_path)
        return result.returncode
    except (AgentToolError, ValueError) as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import (
        AgentToolError,
        find_repo_root,
        make_log_path,
        parse_extra_args,
        print_kv,
        repo_relative,
        resolve_repo_path,
        run_logged,
        sanitize_label,
        tail_text,
    )
else:  # pragma: no cover
    from ._common import (
        AgentToolError,
        find_repo_root,
        make_log_path,
        parse_extra_args,
        print_kv,
        repo_relative,
        resolve_repo_path,
        run_logged,
        sanitize_label,
        tail_text,
    )


def _clear_notebook_outputs(nb_path: Path) -> int:
    import nbformat

    nb = nbformat.read(nb_path, as_version=4)
    cleared = 0
    for cell in nb.cells:
        if cell.get("cell_type") == "code":
            if cell.get("outputs") or cell.get("execution_count") is not None:
                cleared += 1
            cell["outputs"] = []
            cell["execution_count"] = None
    nbformat.write(nb, nb_path)
    return cleared


def _notebook_error_summary(nb_path: Path) -> list[dict[str, object]]:
    try:
        import nbformat

        nb = nbformat.read(nb_path, as_version=4)
    except Exception:
        return []

    errors: list[dict[str, object]] = []
    for idx, cell in enumerate(nb.cells, start=1):
        if cell.get("cell_type") != "code":
            continue
        for out in cell.get("outputs", []):
            if out.get("output_type") == "error":
                traceback = out.get("traceback") or []
                errors.append(
                    {
                        "cell": idx,
                        "ename": out.get("ename"),
                        "evalue": out.get("evalue"),
                        "traceback_tail": traceback[-8:] if isinstance(traceback, list) else traceback,
                    }
                )
    return errors


def _run_preflight(repo_root: Path, targets: list[str]) -> int:
    if not targets:
        return 0
    script = repo_root / "tools" / "agent" / "preflight_runtime.py"
    if not script.is_file():
        print("PRECHECK=SKIPPED_MISSING_PREFLIGHT_SCRIPT")
        print(f"MISSING={script}")
        return 1
    cmd = [sys.executable, str(script), *targets]
    print("PRECHECK_COMMAND=" + " ".join(cmd))
    try:
        proc = subprocess.run(cmd, cwd=str(repo_root), text=True, timeout=300)
    except subprocess.TimeoutExpired:
        print("PRECHECK_TIMEOUT_SECONDS=300")
        return 124
    print(f"PRECHECK_EXIT_CODE={proc.returncode}")
    return int(proc.returncode)


def _prepare_execution_input(
    nb_path: Path,
    *,
    repo_root: Path,
    clear_first: bool,
    inplace: bool,
    log_path: Path,
) -> tuple[Path, Path | None, int]:
    """Return ``(execution_input, temp_dir, cleared_cells)``."""

    if inplace:
        cleared = _clear_notebook_outputs(nb_path) if clear_first else 0
        return nb_path, None, cleared

    temp_dir = log_path.parent / (sanitize_label(nb_path.stem) + "_work")
    temp_dir.mkdir(parents=True, exist_ok=True)
    exec_input = temp_dir / nb_path.name
    shutil.copy2(nb_path, exec_input)
    cleared = _clear_notebook_outputs(exec_input) if clear_first else 0
    return exec_input, temp_dir, cleared


def build_nbconvert_command(
    exec_input: Path,
    *,
    output_path: Path | None,
    inplace: bool,
    timeout: int,
    kernel: str | None,
    execute_preprocessor_args: list[str],
) -> list[str]:
    cmd = [
        sys.executable,
        "-m",
        "jupyter",
        "nbconvert",
        "--to",
        "notebook",
        "--execute",
        f"--ExecutePreprocessor.timeout={timeout}",
    ]
    if kernel:
        cmd.append(f"--ExecutePreprocessor.kernel_name={kernel}")
    cmd.extend(execute_preprocessor_args)
    if inplace:
        cmd.append("--inplace")
    else:
        if output_path is None:
            raise AgentToolError("output_path is required when inplace=False")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cmd.extend(["--output", output_path.name, "--output-dir", str(output_path.parent)])
    cmd.append(str(exec_input))
    return cmd


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Execute a notebook reproducibly through nbconvert and write an agent log."
    )
    parser.add_argument("notebook", help="Notebook path relative to the repository root, or absolute inside it.")
    parser.add_argument(
        "--clear-first",
        action="store_true",
        help="Clear code-cell outputs/execution counts before execution. For --no-inplace, only a temporary copy is cleared.",
    )
    parser.add_argument("--inplace", dest="inplace", action="store_true", default=True)
    parser.add_argument("--no-inplace", dest="inplace", action="store_false")
    parser.add_argument("--output", help="Output notebook path for --no-inplace. Defaults to notes/agent-runs/.../<stem>_executed.ipynb")
    parser.add_argument("--timeout", type=int, default=7200, help="Per-cell nbconvert timeout in seconds.")
    parser.add_argument("--command-timeout", type=int, default=None, help="Timeout for the whole nbconvert subprocess.")
    parser.add_argument("--kernel", help="Optional Jupyter kernel name, e.g. python3 or om_env.")
    parser.add_argument(
        "--preflight",
        action="append",
        default=[],
        choices=["jupyter", "r", "rpy2", "pknca", "modelica", "fmu", "llm"],
        help="Runtime preflight target to run before nbconvert. Can be repeated.",
    )
    parser.add_argument(
        "--keep-workdir",
        action="store_true",
        help="For --no-inplace, keep the temporary execution copy directory.",
    )
    # Use parse_known_args instead of argparse.REMAINDER because agents naturally
    # write commands as: run_notebook.py <notebook> --clear-first --inplace.
    # A REMAINDER positional after <notebook> would incorrectly swallow those
    # recognized options. Unknown trailing args are forwarded to nbconvert.
    args, unknown_nbconvert_args = parser.parse_known_args(argv)

    try:
        repo_root = find_repo_root()
        nb_path = resolve_repo_path(args.notebook, repo_root=repo_root, must_exist=True)
        if nb_path.suffix.lower() != ".ipynb":
            raise AgentToolError(f"Expected .ipynb notebook, got: {nb_path}")

        # Always preflight Jupyter explicitly; external runtimes are opt-in.
        preflight_targets = list(dict.fromkeys(["jupyter", *args.preflight]))
        pre_rc = _run_preflight(repo_root, preflight_targets)
        if pre_rc != 0:
            return pre_rc

        rel = repo_relative(nb_path, repo_root)
        log_path = make_log_path(repo_root, label=f"nbconvert_{rel}")

        output_path: Path | None = None
        if not args.inplace:
            if args.output:
                output_path = resolve_repo_path(args.output, repo_root=repo_root, must_exist=False)
            else:
                output_path = log_path.parent / f"{nb_path.stem}_executed.ipynb"

        exec_input, workdir, cleared = _prepare_execution_input(
            nb_path,
            repo_root=repo_root,
            clear_first=args.clear_first,
            inplace=args.inplace,
            log_path=log_path,
        )
        extra = parse_extra_args(unknown_nbconvert_args)
        cmd = build_nbconvert_command(
            exec_input,
            output_path=output_path,
            inplace=args.inplace,
            timeout=args.timeout,
            kernel=args.kernel,
            execute_preprocessor_args=extra,
        )

        print_kv("REPO_ROOT", repo_root)
        print_kv("PYTHON", sys.executable)
        print_kv("NOTEBOOK", nb_path)
        print_kv("INPLACE", args.inplace)
        print_kv("CLEAR_FIRST", args.clear_first)
        print_kv("CLEARED_CODE_CELLS", cleared)
        if output_path is not None:
            print_kv("OUTPUT", output_path)
        print_kv("LOG", log_path)
        print("COMMAND=" + " ".join(cmd))

        result = run_logged(cmd, cwd=repo_root, log_path=log_path, timeout=args.command_timeout)
        print_kv("EXIT_CODE", result.returncode)
        print_kv("LOG", result.log_path)

        error_source = nb_path if args.inplace else (output_path or exec_input)
        if result.returncode != 0:
            errors = _notebook_error_summary(error_source)
            if errors:
                print("--- NOTEBOOK ERROR SUMMARY ---")
                print(json.dumps(errors, indent=2, ensure_ascii=False))
            print("--- LOG TAIL ---")
            print(tail_text(result.log_path, max_lines=120))
        elif output_path is not None:
            print_kv("EXECUTED_NOTEBOOK", output_path)

        if workdir is not None and not args.keep_workdir:
            shutil.rmtree(workdir, ignore_errors=True)

        return result.returncode
    except AgentToolError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

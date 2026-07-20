from __future__ import annotations

import argparse
import importlib
import inspect
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.agent._common import make_log_path, run_monitored
else:  # pragma: no cover
    from ._common import make_log_path, run_monitored
"""
"C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe" tools/agent/install_editable.py
Equivale:
python -m pip install -e ".[all]"

& "C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe" tools/agent/install_editable.py --no-deps
Equivale:
python -m pip install -e ".[all]" --no-deps
"""

def find_project_root(start: Path | None = None) -> Path:
    p = (start or Path(__file__)).resolve()
    for parent in [p, *p.parents]:
        if (parent / "pyproject.toml").is_file():
            return parent
    raise RuntimeError("pyproject.toml not found; cannot determine project root.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install the current PyxCybSim worktree in editable mode and verify import origin."
    )
    parser.add_argument(
        "--extras",
        default="all",
        help='Extras to install, e.g. "all". Use empty string for plain editable install.',
    )
    parser.add_argument(
        "--no-deps",
        action="store_true",
        help="Pass --no-deps to pip. Useful when the environment already has dependencies installed.",
    )
    parser.add_argument(
        "--package",
        default="core",
        help="Top-level package/module to verify after installation.",
    )
    args = parser.parse_args()

    root = find_project_root()
    target = "." if not args.extras else f".[{args.extras}]"

    cmd = [sys.executable, "-m", "pip", "install", "-e", target]
    if args.no_deps:
        cmd.append("--no-deps")

    print(f"[install_editable] root: {root}")
    print(f"[install_editable] command: {' '.join(cmd)}")

    log_path = make_log_path(root, label="install_editable")
    result = run_monitored(
        cmd,
        cwd=root,
        log_path=log_path,
        expected_max_duration=1800,
        hard_timeout=3600,
    )
    print(f"[install_editable] log: {log_path}")
    if result.returncode != 0:
        return result.returncode

    mod = importlib.import_module(args.package)
    mod_file = Path(inspect.getfile(mod)).resolve()
    root_resolved = root.resolve()

    print(f"[install_editable] imported {args.package} from: {mod_file}")

    try:
        mod_file.relative_to(root_resolved)
    except ValueError as exc:
        raise RuntimeError(
            f"Import origin mismatch: {args.package!r} resolves to {mod_file}, "
            f"which is outside expected project root {root_resolved}."
        ) from exc

    print("[install_editable] editable install verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

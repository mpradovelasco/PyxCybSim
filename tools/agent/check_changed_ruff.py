"""Compare changed-file Ruff diagnostics with an explicit Git source baseline."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


def diagnostics(path, source):
    result = subprocess.run([sys.executable, "-m", "ruff", "check", "--output-format", "json",
        "--stdin-filename", str(path), "-"], input=source, text=True, encoding="utf-8", capture_output=True)
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr)
    lines = source.splitlines()
    return Counter((d["code"], d["message"], lines[d["location"]["row"] - 1].strip())
        for d in json.loads(result.stdout))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args()
    fresh = 0
    for name in args.paths:
        path = Path(name)
        before = subprocess.run(["git", "show", f"{args.base}:{path.as_posix()}"],
            capture_output=True, encoding="utf-8")
        baseline = diagnostics(path, before.stdout) if before.returncode == 0 else Counter()
        current = diagnostics(path, path.read_text(encoding="utf-8"))
        new = current - baseline
        fresh += new.total()
        print(f"{name}: baseline={baseline.total()} current={current.total()} new={new.total()}")
        for (code, message, _), count in new.items():
            print(f"  {count} {code}: {message}")
    print(f"NEW_DIAGNOSTICS={fresh}")
    return 1 if fresh else 0


if __name__ == "__main__":
    raise SystemExit(main())

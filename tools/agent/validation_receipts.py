"""Export bounded command/exit receipts from canonical logs, without payloads."""
from __future__ import annotations

import argparse
import re
from pathlib import Path


def read_receipt(path):
    with path.open("rb") as stream:
        head = stream.read(16384).decode("utf-8", errors="replace")
        stream.seek(max(0, path.stat().st_size - 8192))
        tail = stream.read(8192).decode("utf-8", errors="replace")
    command = re.search(r"^COMMAND=(.*)$", head, re.M)
    codes = re.findall(r"^EXIT_CODE=(-?\d+)\s*$", tail, re.M)
    if command is None or not codes:
        return None
    interpreter = re.search(r"^PYTHON=(.*)$", head, re.M)
    return command[1].strip(), codes[-1], "" if interpreter is None else interpreter[1].strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = args.output.resolve()
    if not output.is_relative_to(root / "doc/validation"):
        parser.error("output must be under doc/validation")
    lines = ["# D1–D4 command receipts", "", "Generated from bounded canonical log headers and terminal exit fields.",
        "Commands below are the monitored child commands; the campaign report records",
        "the Conda prefix, wrappers, environment variables and Git integration commands.",
        "Development failures remain visible; no provider payload/body is copied here.", "",
        "| Log | Exit | Exact child command |", "|---|---|---|"]
    interpreters = set()
    count = 0
    for path in sorted(args.directory.glob("*.log")):
        receipt = read_receipt(path)
        if receipt is None:
            continue
        command, code, interpreter = receipt
        if interpreter:
            interpreters.add(interpreter)
        command = command.replace("|", "\\|").replace("`", "\\`")
        lines.append(f"| `{path.name}` | {code} | `{command}` |")
        count += 1
    lines += ["", "Recorded interpreters:", "", *(f"- `{p}`" for p in sorted(interpreters)), ""]
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"OUTPUT={output}\nRECEIPTS={count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Create/verify an exact-byte source inventory; invoke through run_monitored.py.

Includes tracked and nonignored new files in the declared paths. Generated logs,
the manifest and documentary reports outside those paths are not source seals.
Creation is exclusive: a candidate change requires a new manifest, never overwrite.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

DEFAULT_PATHS = ("core/llm", "gui/pyxcybsim_workbench", "tests", "tools/agent", "pyproject.toml")


def inventory(root, paths):
    names = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others",
        "--exclude-standard", "--", *paths], cwd=root).decode("utf-8").split("\0")
    result = {}
    for name in sorted(set(names) - {""}):
        source = (root / name).resolve()
        if not source.is_relative_to(root):
            raise ValueError("source_outside_repository")
        raw = source.read_bytes()
        result[name] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    if not result:
        raise ValueError("empty_source_inventory")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "verify"))
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--sha256", help="Required manifest digest for verification.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    target = args.manifest.resolve()
    if not target.is_relative_to(root):
        parser.error("manifest must remain inside the repository")
    try:
        if args.action == "create":
            data = dict(schema_version=1, algorithm="sha256", created=datetime.now(UTC).isoformat(),
                source_head=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
                paths=DEFAULT_PATHS, files=inventory(root, DEFAULT_PATHS))
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
        else:
            if not args.sha256:
                parser.error("verify requires --sha256 from the create receipt")
            data = json.loads(target.read_bytes())
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        print(f"MANIFEST={target}\nSHA256={digest}\nSOURCE_HEAD={data['source_head']}")
        if args.action == "verify":
            if digest != args.sha256.lower():
                raise ValueError("manifest_digest_changed")
            if (data["schema_version"] != 1 or data["algorithm"] != "sha256"
                    or data["paths"] != list(DEFAULT_PATHS)):
                raise ValueError("unsupported_source_manifest")
            current = inventory(root, DEFAULT_PATHS)
            changed = sorted(name for name in current.keys() | data["files"].keys()
                if current.get(name) != data["files"].get(name))
            if changed:
                print("CHANGED=" + json.dumps(changed))
                raise ValueError("source_inventory_changed")
        print(f"FILES={len(data['files'])}\nRESULT={'CREATED' if args.action == 'create' else 'UNCHANGED'}")
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(f"RESULT=FAIL\nDIAGNOSTIC={type(exc).__name__}:{exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

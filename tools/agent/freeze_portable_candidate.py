"""Archive a fresh portable build with byte inventory and saved-source identity.

Use through run_monitored.py. Does not rebuild, modify, or accept the product.
"""

import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portable", type=Path)
    parser.add_argument("campaign", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    portable = args.portable.resolve()
    campaign = args.campaign.resolve()
    if not portable.is_relative_to(root / "dist") or not campaign.is_relative_to(root / "dist"):
        parser.error("Use workspace dist/ paths")
    campaign.mkdir(parents=True, exist_ok=True)
    archive = campaign / "PyxCybSim-1.2.0-portable-win64-d1-pre-metrics.zip"
    if archive.exists():
        parser.error("Refusing to replace an existing archive")
    provenance = json.loads((portable / "BUILD-PROVENANCE.json").read_text(encoding="utf-8"))
    built = (portable / "BUILD-PROVENANCE.json").stat().st_mtime
    entries = []
    with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as output:
        for source in sorted(portable.rglob("*")):
            if not source.is_file() or "__pycache__" in source.parts:
                continue
            if source.stat().st_mtime > built:
                raise ValueError(f"Post-build modification: {source}")
            relative = source.relative_to(portable).as_posix()
            data = source.read_bytes()
            output.write(source, "PyxCybSim-1.2.0-portable/" + relative)
            entries.append({"path": relative, "bytes": len(data),
                            "sha256": hashlib.sha256(data).hexdigest()})
    digest = hashlib.file_digest(archive.open("rb"), "sha256").hexdigest()
    def git(*args):
        return subprocess.run(["git", *args], cwd=root, check=True,
                              capture_output=True, text=True).stdout.strip()
    source_paths = ["packaging/build_portable.py", "pyproject.toml"]
    source_paths += [p.as_posix() for p in Path("gui/pyxcybsim_workbench/resources/help").glob("*") if p.is_file()]
    manifest = {"archive": str(archive), "sha256": digest, "bytes": archive.stat().st_size,
                "source_head": git("rev-parse", "HEAD"), "source_branch": git("branch", "--show-current"),
                "source_status": git("status", "--porcelain"),
                "saved_source_sha256": {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in source_paths},
                "files": entries, "build_provenance": provenance,
                "acceptance": "NOT YET RUN"}
    (campaign / "portable-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (campaign / "expected_d1_sha256.txt").write_text(digest + "\n", encoding="utf-8")
    print(f"ARCHIVE={archive}\nSHA256={digest}\nFILES={len(entries)}\nBYTES={archive.stat().st_size}")


if __name__ == "__main__":
    main()

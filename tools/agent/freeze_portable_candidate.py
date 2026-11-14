"""Archive a fresh portable build with byte inventory and saved-source identity.

Use through run_monitored.py. Does not rebuild, modify, or accept the product.
"""

import argparse
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path, PureWindowsPath


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, encoding="utf-8",
    ).stdout.rstrip("\n")


def file_sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def zip_payload(portable: Path, archive: Path, archive_root: str, built_ns: int) -> list[dict]:
    entries = []
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as output:
        for source in sorted(portable.rglob("*")):
            relative = source.relative_to(portable)
            if source.is_symlink() or source.is_junction():
                raise ValueError(f"Linked paths cannot enter the frozen payload: {relative}")
            if not source.is_file() or "__pycache__" in relative.parts:
                continue
            before = source.stat()
            if before.st_mtime_ns > built_ns:
                raise ValueError(f"Post-build modification: {relative}")
            digest = hashlib.sha256()
            size = 0
            with source.open("rb") as handle, output.open(
                f"{archive_root}/{relative.as_posix()}", "w", force_zip64=True,
            ) as member:
                for data in iter(lambda: handle.read(1 << 20), b""):
                    member.write(data)
                    digest.update(data)
                    size += len(data)
            after = source.stat()
            if (before.st_mtime_ns, before.st_size) != (after.st_mtime_ns, size) or size != after.st_size:
                raise ValueError(f"File modified while freezing: {relative}")
            entries.append({"path": relative.as_posix(), "bytes": size, "sha256": digest.hexdigest()})
    return entries


def freeze(root: Path, portable: Path, campaign: Path, archive_name: str) -> dict:
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*\.zip", archive_name)
            or PureWindowsPath(archive_name).is_reserved()):
        raise ValueError("Use a plain Windows-safe ZIP basename for --archive-name")
    if not portable.is_relative_to(root / "dist") or not campaign.is_relative_to(root / "dist"):
        raise ValueError("Use workspace dist/ paths")
    if campaign.is_relative_to(portable):
        raise ValueError("The campaign directory must be outside the portable payload")
    archive = campaign / archive_name
    manifest_file = campaign / "portable-manifest.json"
    checksum_file = campaign / "expected_d1_sha256.txt"
    if any(path.exists() for path in (archive, manifest_file, checksum_file)):
        raise FileExistsError("Refusing to replace an existing archive or receipt")
    provenance_file = portable / "BUILD-PROVENANCE.json"
    provenance = json.loads(provenance_file.read_text(encoding="utf-8"))
    source = {
        "head": git(root, "rev-parse", "HEAD"),
        "branch": git(root, "branch", "--show-current"),
        "status": git(root, "status", "--porcelain"),
    }
    if "source" in provenance and provenance["source"] != source:
        raise ValueError("Current repository identity does not match the D1 build")
    source_paths = ["packaging/build_portable.py", "pyproject.toml"]
    source_paths += [
        path.relative_to(root).as_posix()
        for path in sorted((root / "gui/pyxcybsim_workbench/resources/help").glob("*"))
        if path.is_file()
    ]
    source_paths += list(provenance.get("package_resources", {}))
    source_files = {name: file_sha256(root / name) for name in sorted(set(source_paths))}
    for name, resource in provenance.get("package_resources", {}).items():
        if source_files[name] != resource["sha256"]:
            raise ValueError(f"Package resource changed after the build: {name}")

    campaign.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        with archive.open("xb"):
            created.append(archive)
        entries = zip_payload(portable, archive, archive.stem, provenance_file.stat().st_mtime_ns)
        digest = file_sha256(archive)
        manifest = {
            "archive": str(archive), "archive_root": archive.stem, "sha256": digest,
            "bytes": archive.stat().st_size, "source_head": source["head"],
            "source_branch": source["branch"], "source_status": source["status"],
            "saved_source_sha256": source_files, "files": entries, "build_provenance": provenance,
            "acceptance": "NOT YET RUN",
        }
        for path, text in ((manifest_file, json.dumps(manifest, indent=2)), (checksum_file, digest)):
            with path.open("x", encoding="utf-8") as output:
                created.append(path)
                output.write(text + "\n")
    except BaseException:
        for path in created:
            path.unlink()
        raise
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portable", type=Path)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--archive-name", required=True, help="Explicit candidate ZIP basename")
    args = parser.parse_args()
    try:
        manifest = freeze(Path(__file__).resolve().parents[2], args.portable.resolve(),
                          args.campaign.resolve(), args.archive_name)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"ARCHIVE={manifest['archive']}\nSHA256={manifest['sha256']}\n"
          f"FILES={len(manifest['files'])}\nBYTES={manifest['bytes']}")


if __name__ == "__main__":
    main()

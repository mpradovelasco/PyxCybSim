"""Build a deterministic local compliance dossier for a frozen D1/D2 candidate."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
from zipfile import ZipFile, ZipInfo


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def relative_name(value):
    path = PurePosixPath(value)
    if (not path.parts or value != path.as_posix() or path.is_absolute()
            or any(part in {".", ".."} or part.endswith((".", " "))
                   or PureWindowsPath(part).is_reserved()
                   or re.search(r'[:\\<>|?*"\x00-\x1f]', part) for part in path.parts)):
        raise ValueError(f"Unsafe dossier path: {value!r}")
    return path


def artifact_identity(candidate_dir, receipt, portable):
    artifacts = {role: receipt["artifacts"][role] for role in ("D1", "D2")}
    for record in artifacts.values():
        filename = relative_name(record["file"])
        if len(filename.parts) != 1:
            raise ValueError("Artifact must be named within the candidate directory")
        path = candidate_dir / filename
        if path.stat().st_size != record["bytes"] or sha256(path) != record["sha256"]:
            raise ValueError(f"Artifact does not match the build receipt: {filename}")
    revision = receipt["source"]["revision"]
    if portable["source_head"] != revision or portable["sha256"] != artifacts["D1"]["sha256"]:
        raise ValueError("Portable manifest does not describe the accepted candidate")
    return {"candidate": receipt["candidate"], "source_revision": revision, "artifacts": artifacts}


def zip_entry(name):
    info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    return info


def write_material(archive, name, file, record):
    if not file.is_file() or file.stat().st_size != record["bytes"]:
        raise ValueError(f"Material length or file mismatch: {name}")
    digest = hashlib.sha256()
    size = 0
    with file.open("rb") as reader, archive.open(zip_entry(name), "w", force_zip64=True) as writer:
        while data := reader.read(1024 * 1024):
            writer.write(data)
            digest.update(data)
            size += len(data)
    if digest.hexdigest() != record["sha256"] or size != record["bytes"]:
        raise ValueError(f"Material SHA-256 mismatch: {name}")


def build(candidate_dir, materials_dir, recipe_file, output):
    receipt = read_json(candidate_dir / "release-candidate.json")
    portable = read_json(candidate_dir / "portable-manifest.json")
    inventory_path = candidate_dir / "shipped-dependencies.json"
    inventory = read_json(inventory_path)
    identity = artifact_identity(candidate_dir, receipt, portable)
    recipe = read_json(recipe_file)
    if recipe["candidate"] != identity["candidate"] or recipe["artifacts"] != identity["artifacts"]:
        raise ValueError("Materials recipe belongs to a different release candidate")
    if not recipe["files"] or inventory["inventory_issues"]:
        raise ValueError("Use a nonempty materials recipe and an inventory with no inventory issues")
    payload = {entry["path"]: entry for entry in portable["files"]}
    if len(payload) != len(portable["files"]):
        raise ValueError("Duplicate file path in the portable manifest")
    for group in ("native_files", "license_notice_files"):
        if any(payload.get(entry["path"]) != entry for entry in inventory[group]):
            raise ValueError(f"Inventory group does not match the portable manifest: {group}")
    identity["inventory_sha256"] = sha256(inventory_path)
    identity["payload_file_count"] = len(payload)
    identity["classification"] = "Technical evidence for review. Redistribution clearance pending."
    if output.resolve().is_relative_to(candidate_dir.resolve()):
        raise ValueError("Place the compliance dossier outside the frozen candidate directory")

    folder = materials_dir.resolve()
    entries = {}
    for name, record in recipe["files"].items():
        rel = relative_name(name)
        source = (folder / rel).resolve(strict=True)
        key = rel.as_posix().casefold()
        if not source.is_relative_to(folder) or key in entries:
            raise ValueError(f"Escaping or ambiguous material path: {name}")
        entries[key] = (rel, source, record)

    created = False
    try:
        with output.open("xb") as stream:
            created = True
            with ZipFile(stream, "w") as archive:
                documents = {
                    "candidate.json": identity,
                    "source-index.json": recipe,
                    # Keep the original inventory hash. The build provenance in the
                    # local inventory can contain host paths unsuitable for delivery.
                    "shipped-inventory.json": {
                        key: value for key, value in inventory.items() if key != "input_provenance"
                    },
                }
                for name, data in sorted(documents.items()):
                    encoded = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
                    archive.writestr(zip_entry(name), encoded.encode("utf-8"))
                for rel, source, record in sorted(entries.values()):
                    write_material(archive, f"materials/{rel.as_posix()}", source, record)
    except BaseException:
        if created:
            output.unlink()
        raise
    return sha256(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-dir", required=True, type=Path)
    parser.add_argument("--materials", required=True, type=Path)
    parser.add_argument("--recipe", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    digest = build(args.candidate_dir, args.materials, args.recipe, args.out)
    print(f"SHA256={digest}")
    print(f"DOSSIER={args.out}")


if __name__ == "__main__":
    main()

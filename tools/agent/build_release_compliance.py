"""Build a deterministic local compliance dossier for a frozen D1/D2 candidate."""

from __future__ import annotations

import argparse
from email.parser import BytesHeaderParser
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
from zipfile import ZipFile, ZipInfo

if __package__:
    from .license_audit import canonical_name, portable_native_file, portable_notice_file
else:
    from license_audit import canonical_name, portable_native_file, portable_notice_file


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


def verify_archive_files(d1, portable):
    expected = {entry["path"]: entry for entry in portable["files"]}
    archive_root = relative_name(portable["archive_root"])
    if len(archive_root.parts) != 1 or len(expected) != len(portable["files"]):
        raise ValueError("Ambiguous portable manifest")
    actual = {}
    distributions = []
    with ZipFile(d1) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            rel = relative_name(info.filename).relative_to(archive_root)
            member = rel.as_posix()
            if member in actual:
                raise ValueError(f"Duplicate D1 member: {member}")
            with archive.open(info) as content:
                actual[member] = {"path": member, "bytes": info.file_size,
                                  "sha256": hashlib.file_digest(content, "sha256").hexdigest()}
            metadata_kind = rel.parent.suffix, rel.name
            if (len(rel.parts) == 3 and rel.parts[0] == "app"
                    and metadata_kind in {(".dist-info", "METADATA"), (".egg-info", "PKG-INFO")}):
                metadata = BytesHeaderParser().parsebytes(archive.read(info))
                distributions.append((canonical_name(metadata["Name"]), metadata["Version"]))
    if actual != expected:
        raise ValueError("Portable manifest does not match the frozen D1 members")
    return actual, sorted(distributions)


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


def build(candidate_dir, materials_dir, recipe_file, output, master_index=None):
    receipt = read_json(candidate_dir / "release-candidate.json")
    portable = read_json(candidate_dir / "portable-manifest.json")
    inventory_path = candidate_dir / "shipped-dependencies.json"
    inventory = read_json(inventory_path)
    identity = artifact_identity(candidate_dir, receipt, portable)
    recipe = read_json(recipe_file)
    master_bytes = None
    if master_index is not None:
        master_bytes = master_index.read_bytes()
        master_bytes.decode("utf-8")
        recipe = {**recipe, "root_documents": {"MANIFEST.md": {
            "bytes": len(master_bytes), "sha256": hashlib.sha256(master_bytes).hexdigest()}}}
    if recipe["candidate"] != identity["candidate"] or recipe["artifacts"] != identity["artifacts"]:
        raise ValueError("Materials recipe belongs to a different release candidate")
    if not recipe["files"] or inventory["inventory_issues"]:
        raise ValueError("Use a nonempty materials recipe and an inventory with no inventory issues")
    payload, distributions = verify_archive_files(
        candidate_dir / identity["artifacts"]["D1"]["file"], portable,
    )
    recorded = sorted((canonical_name(item["name"]), item["version"])
                      for item in inventory["distributions"])
    if recorded != distributions:
        expected_packages, recorded_packages = set(distributions), set(recorded)
        raise ValueError(
            f"Distribution inventory does not match D1 ({len(recorded)}/{len(distributions)}). "
            f"Missing {sorted(expected_packages - recorded_packages)[:8]}. "
            f"Unexpected {sorted(recorded_packages - expected_packages)[:8]}."
        )
    for group, is_included in (("native_files", portable_native_file), ("license_notice_files", portable_notice_file)):
        expected = [payload[name] for name in sorted(payload)
                    if is_included(PurePosixPath(name))]
        if sorted(inventory[group], key=lambda entry: entry["path"]) != expected:
            raise ValueError(f"Incomplete or incorrect {group} inventory for D1")
    identity["inventory_sha256"] = sha256(inventory_path)
    identity["payload_file_count"] = len(payload)
    identity["classification"] = (
        "Technical evidence only; supplied legal opinion, author acceptance and publication decisions retain their separate scope."
    )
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
                if master_bytes is not None:
                    archive.writestr(zip_entry("MANIFEST.md"), master_bytes)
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
    parser.add_argument("--master-index", type=Path, help="Reviewed UTF-8 root MANIFEST.md; identity recorded in source-index.json")
    args = parser.parse_args()
    digest = build(args.candidate_dir, args.materials, args.recipe, args.out, args.master_index)
    print(f"SHA256={digest}")
    print(f"DOSSIER={args.out}")


if __name__ == "__main__":
    main()

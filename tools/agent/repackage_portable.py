"""Overlay a fresh application wheel onto a verified D1 without native builds."""
from __future__ import annotations

import argparse
import base64
import csv
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.agent.build_release_candidate import extract_frozen, git, sha256, source_identity  # noqa: E402
from tools.agent.license_audit import portable_native_file  # noqa: E402

# packaging/ is a script directory, distinct from the installed packaging library.
_spec = importlib.util.spec_from_file_location("pyxcybsim_portable_builder", ROOT / "packaging/build_portable.py")
build_portable = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = build_portable
_spec.loader.exec_module(build_portable)

_DOCUMENTARY_SCHEMA = "pyxcybsim-documentary-overlay-v1"
_P1_SCHEMA = "pyxcybsim-p1-integrated-overlay-v1"
_P1_POLICY = "packaging/p1_integrated_overlay.json"
_BROKER_MEMBER = "native/pyxcybsim/p1_windows_egress.exe"
_BROKER_SOURCE = "tools/agent/p1_windows_egress.cpp"


def inventory(folder: Path) -> dict:
    return {path.relative_to(folder).as_posix(): {"bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in sorted(folder.rglob("*")) if path.is_file()}


def check_delta(before: dict, after: dict, policy: dict) -> dict:
    added, removed = set(after) - set(before), set(before) - set(after)
    changed = {name for name in set(before) & set(after) if before[name] != after[name]}
    if (added != set(policy["added_files"]) or removed != set(policy["removed_files"])
            or changed != set(policy["changed_files"])):
        raise ValueError(f"Unexpected overlay delta: added={sorted(added)}, removed={sorted(removed)}, changed={sorted(changed)}")
    native = {name: row for name, row in before.items() if portable_native_file(Path(name))}
    after_native = {name: row for name, row in after.items() if portable_native_file(Path(name))}
    if policy.get("schema") == _P1_SCHEMA:
        broker = policy["p1_broker"]
        expected = {"bytes": broker["bytes"], "sha256": broker["sha256"]}
        if _BROKER_MEMBER not in added or after_native.pop(_BROKER_MEMBER, None) != expected:
            raise ValueError("P1 broker inventory differs from the reviewed addition")
    if not native or native != after_native:
        raise ValueError("Native payload identity changed")
    return {"added": sorted(added), "removed": sorted(removed), "changed": sorted(changed),
            "native_files_unchanged": len(native), "all_other_files_unchanged": len(before) - len(changed)}


def _verify_p1_broker(policy: dict, policy_path: Path, executable: Path | None) -> dict | None:
    if policy["schema"] == _DOCUMENTARY_SCHEMA and executable is None:
        return None
    if policy["schema"] != _P1_SCHEMA or executable is None:
        raise ValueError("The P1 integrated policy and its broker binary must be supplied together")
    if (policy_path.resolve() != ROOT / _P1_POLICY
            or not git("ls-files", "--error-unmatch", _P1_POLICY)
            or build_portable.D2_COMPATIBILITY_INVENTORY not in policy["changed_files"]):
        raise ValueError("P1 needs its tracked policy and a refreshed D2 inventory")
    broker = policy["p1_broker"]
    revision = broker["source_revision"]
    blob = broker["source_blob"]
    if (broker["path"] != _BROKER_MEMBER or _BROKER_MEMBER not in policy["added_files"]
            or git("rev-parse", f"{revision}:{_BROKER_SOURCE}") != blob
            or git("rev-parse", f"HEAD:{_BROKER_SOURCE}") != blob
            or executable.stat().st_size != broker["bytes"] or sha256(executable) != broker["sha256"]):
        raise ValueError("P1 broker binary or source differs from the reviewed policy")
    return broker


def repackage(base: Path, out: Path, wheels: Path, cache: Path, policy_path: Path, *,
              p1_broker: Path | None = None) -> dict:
    base, out, wheels, cache = (path.resolve() for path in (base, out, wheels, cache))
    derived = (out.with_name(out.name + "-base-extraction"), out.with_name(out.name + "-application-wheel"))
    targets = (out, wheels, cache, *derived)
    for path in targets:
        if not path.is_relative_to(ROOT / "dist") or path == ROOT / "dist":
            raise ValueError("Every write target must be below workspace dist")
        if path.is_relative_to(base) or base.is_relative_to(path):
            raise ValueError("Write targets must not overlap the immutable base candidate")
    for index, path in enumerate(targets):
        if any(path.is_relative_to(other) or other.is_relative_to(path) for other in targets[index + 1:]):
            raise ValueError("Repackaging write targets must be separate")
    policy_bytes = policy_path.read_bytes()
    policy = json.loads(policy_bytes)
    if policy["schema"] not in (_DOCUMENTARY_SCHEMA, _P1_SCHEMA):
        raise ValueError("Unrecognized overlay policy")
    source = source_identity()
    if source["status"]:
        raise ValueError("Commit the reviewed source before repackaging")
    broker = _verify_p1_broker(policy, policy_path, p1_broker)
    if out.exists() or wheels.exists():
        raise FileExistsError("Use fresh payload and wheel directories")
    if not out.resolve().is_relative_to(ROOT / "dist"):
        raise ValueError("Output must be below workspace dist")
    receipt = json.loads((base / "release-candidate.json").read_bytes())
    manifest = json.loads((base / "portable-manifest.json").read_bytes())
    d1 = receipt["artifacts"]["D1"]
    if (receipt["candidate"] != policy["base_candidate"] or d1["sha256"] != policy["base_d1_sha256"]
            or receipt["source"]["revision"] != policy["base_source"]
            or manifest["source_head"] != policy["base_source"] or manifest["sha256"] != d1["sha256"]):
        raise ValueError("Base identity differs from reviewed policy")
    staging = out.with_name(out.name + "-base-extraction")
    payload = extract_frozen(base / d1["file"], d1["sha256"], staging)
    before = inventory(payload)
    if before != {row["path"]: {"bytes": row["bytes"], "sha256": row["sha256"]} for row in manifest["files"]}:
        raise ValueError("Base member inventory differs")
    payload.rename(out)
    staging.rmdir()
    wheels.mkdir()
    cache.mkdir(parents=True, exist_ok=True)
    wheel = build_portable.build_project_wheel(ROOT, wheels, cache)
    build_portable.verify_package_resources(ROOT, wheel)
    app_overlay = out.with_name(out.name + "-application-wheel")
    if app_overlay.exists():
        raise FileExistsError(app_overlay)
    build_portable.pip_command("install", "--no-index", "--no-deps", "--no-compile", "--target", str(app_overlay), str(wheel))
    metadata = list(app_overlay.glob("pyxcybsim-*.dist-info"))
    if len(metadata) != 1:
        raise ValueError("Need one application metadata directory")
    # Match the canonical D1's removal of host-bound entrypoints and PEP610 data.
    direct = metadata[0] / "direct_url.json"
    if direct.exists():
        direct.unlink()
    record = metadata[0] / "RECORD"
    members = [path for path in sorted(app_overlay.rglob("*")) if path.is_file()
               and path.relative_to(app_overlay).parts[0] != "bin" and path != record]
    with record.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        for path in members:
            digest = base64.urlsafe_b64encode(hashlib.sha256(path.read_bytes()).digest()).decode().rstrip("=")
            writer.writerow((path.relative_to(app_overlay).as_posix(), "sha256=" + digest, path.stat().st_size))
        writer.writerow((record.relative_to(app_overlay).as_posix(), "", ""))
    for path in [*members, record]:
        target = out / "app" / path.relative_to(app_overlay)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    for name in ("THIRD_PARTY_NOTICES.md", "REPLACING-LXML.md"):
        shutil.copyfile(ROOT / name, out / name)
    if p1_broker is not None:
        target = out / _BROKER_MEMBER
        target.parent.mkdir(parents=True, exist_ok=True)
        with p1_broker.open("rb") as source_stream, target.open("xb") as target_stream:
            shutil.copyfileobj(source_stream, target_stream)
    if build_portable.D2_COMPATIBILITY_INVENTORY in policy["changed_files"]:
        build_portable.write_d2_compatibility_inventory(out)
    package_resources = build_portable.verify_package_resources(ROOT, wheel, out / "app")
    provenance = json.loads((out / "BUILD-PROVENANCE.json").read_bytes())
    base_source = provenance["source"]
    provenance["source"] = {"head": source["revision"], "branch": source["branch"], "status": ""}
    provenance["built_utc"] = datetime.now(UTC).isoformat(timespec="seconds")
    provenance["project_wheel"] = {"name": wheel.name, "sha256": sha256(wheel), "bytes": wheel.stat().st_size}
    provenance["package_resources"] = package_resources
    provenance["documentary_repackaging"] = {
        "base_candidate": receipt["candidate"], "base_d1": d1, "base_source": base_source,
        "base_build_provenance_sha256": before["BUILD-PROVENANCE.json"]["sha256"],
        "policy_sha256": hashlib.sha256(policy_bytes).hexdigest(), "native_rebuilt": False,
        "native_receipts_scope": "Native binaries inherited byte for byte from the reviewed base candidate"}
    if broker is not None:
        provenance["documentary_repackaging"]["p1_broker"] = broker
        provenance["documentary_repackaging"]["native_receipts_scope"] = (
            "Base native binaries inherited byte for byte, with one verified PyxCybSim broker addition")
    # Provenance is last, as required by the canonical freezer's mtime guard.
    (out / "BUILD-PROVENANCE.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    delta = check_delta(before, inventory(out), policy)
    if source_identity() != source:
        raise ValueError("Source changed during overlay")
    report = {"status": "PASS", "source": source, "base_candidate": receipt["candidate"],
              "base_d1_sha256": d1["sha256"], "project_wheel_sha256": sha256(wheel),
              "native_rebuilt": False, "delta": delta}
    if broker is not None:
        report["p1_broker"] = broker
    (wheels / "documentary-repackaging.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-candidate", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--wheel-dir", required=True, type=Path)
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--p1-broker", type=Path)
    args = parser.parse_args()
    repackage(args.base_candidate, args.out, args.wheel_dir, args.cache, args.policy, p1_broker=args.p1_broker)


if __name__ == "__main__":
    main()

"""Prepare SOURCE materials for a documentary repack, preserving native receipts."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.agent.build_release_compliance import relative_name  # noqa: E402
from tools.agent.generate_source_master_index import generate  # noqa: E402

BASE_SOURCE_SHA = "f949c88653b15f7ebbffe92dc168ce50a73e2730f9f723761cfadca56f93c51f"
SOURCE_FILES = (
    ".gitattributes", "gui/pyxcybsim_workbench/main_window.py",
    "gui/pyxcybsim_workbench/services/workbench_info_service.py",
    "tools/agent/build_release_candidate.py", "tools/agent/build_release_compliance.py",
    "tools/agent/repackage_portable.py", "tools/agent/generate_source_master_index.py",
    "tools/agent/prepare_repackaged_compliance.py", "packaging/rc10_compliance_overlay.json",
    "packaging/pyxcybsim_workbench.iss", "doc/legal/LicYDist.md",
    "packaging/installed_llm_acceptance.py",
    "doc/legal/rc9_licensing_compliance_decision.md", "doc/validation/l7_lc_rc10_qualification.md",
    "tests/gui/test_workbench_third_party_notices.py", "tests/test_documentary_repackaging.py",
    "tests/test_release_compliance.py", "tests/test_d2_installer_contract.py",
    "tests/test_source_master_index.py",
)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare(candidate: Path, base_source: Path, out: Path):
    candidate, base_source, out = (path.resolve() for path in (candidate, base_source, out))
    if (out.exists() or not out.is_relative_to(ROOT / "dist") or out == ROOT / "dist"
            or out.is_relative_to(candidate) or candidate.is_relative_to(out)
            or base_source.is_relative_to(out)):
        raise ValueError("Use a fresh separate preparation directory below dist")
    if digest(base_source) != BASE_SOURCE_SHA:
        raise ValueError("Unexpected immutable RC9 SOURCE")
    release = json.loads((candidate / "release-candidate.json").read_bytes())
    portable = json.loads((candidate / "portable-manifest.json").read_bytes())
    source = release["source"]["revision"]
    if source != portable["source_head"] or portable["sha256"] != release["artifacts"]["D1"]["sha256"]:
        raise ValueError("Candidate identity mismatch")
    for role in ("D1", "D2"):
        row = release["artifacts"][role]
        name = relative_name(row["file"])
        if len(name.parts) != 1 or digest(candidate / name) != row["sha256"]:
            raise ValueError("Candidate artifact mismatch")
    materials = out / "materials"
    materials.mkdir(parents=True)
    files = {}
    with ZipFile(base_source) as archive:
        index = json.loads(archive.read("source-index.json"))
        for number, (name, row) in enumerate(sorted(index["files"].items()), 1):
            relative_name(name)
            target = materials / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open("materials/" + name) as reader, target.open("xb") as writer:
                shutil.copyfileobj(reader, writer)
            if target.stat().st_size != row["bytes"] or digest(target) != row["sha256"]:
                raise ValueError("Inherited material differs: " + name)
            files[name] = dict(row)
            if number % 200 == 0:
                print(f"MATERIALS_VERIFIED={number}", flush=True)

    def put(name, data, role):
        relative_name(name)
        target = materials / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        files[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                       "origin": source, "role": role, "scope": release["candidate"]}

    for name in SOURCE_FILES:
        result = subprocess.run(["git", "show", f"{source}:{name}"], cwd=ROOT,
                                capture_output=True, check=True, timeout=60)
        put(name, result.stdout, "Exact candidate source, conditions or build/repackaging recipe")
    inventory = json.loads((candidate / "shipped-dependencies.json").read_bytes())
    rows = {row["path"]: row for row in portable["files"]}
    selected = {row["path"] for row in inventory["license_notice_files"]} | {
        "LICENSE", "THIRD_PARTY_NOTICES.md", "REPLACING-QT.md", "REPLACING-LXML.md", "INSTALL-TOOLCHAINS.md",
        "app/lxml/NATIVE-BUILD.json", "app/lxml/includes/libxslt/xsltInternals.h"}
    with ZipFile(candidate / release["artifacts"]["D1"]["file"]) as archive:
        for name in sorted(selected):
            row = rows[name]
            data = archive.read(portable["archive_root"] + "/" + name)
            if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
                raise ValueError("D1 material differs")
            put(name, data, "Exact delivered notice, instructions, header or native identity")
    delta = candidate / "wheels/documentary-repackaging.json"
    evidence = json.loads(delta.read_bytes())
    if evidence["source"]["revision"] != source or evidence["native_rebuilt"]:
        raise ValueError("Missing native-preservation evidence")
    put("candidate-documentary-repackaging.json", delta.read_bytes(), "All-file/native identity comparison with RC9")
    recipe = {"candidate": release["candidate"], "source_revision": source,
              "artifacts": {role: release["artifacts"][role] for role in ("D1", "D2")},
              "base_source_archive_sha256": BASE_SOURCE_SHA, "files": files}
    recipe_path = out / "materials-recipe.json"
    recipe_path.write_text(json.dumps(recipe, indent=2) + "\n", encoding="utf-8")
    master = generate(candidate, recipe_path, out / "MANIFEST.md")
    report = {"status": "PREPARED_NOT_PUBLISHED", "candidate": release["candidate"],
              "source": source, "materials": len(files), "master_index": master,
              "base_source_sha256": BASE_SOURCE_SHA,
              "scope": "Native source/build receipts inherited unchanged; new documentary/presentation sources identified separately"}
    (out / "preparation-receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "materials": len(files), "master_sha256": master["sha256"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-dir", required=True, type=Path)
    parser.add_argument("--base-source", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    prepare(args.candidate_dir, args.base_source, args.out)


if __name__ == "__main__":
    main()

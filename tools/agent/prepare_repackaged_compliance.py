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
BASE_SOURCE_HASHES = {"PyxCybSim-1.2.0-l7-rc10": BASE_SOURCE_SHA,
    "PyxCybSim-1.2.0-l7-rc11": "0ea6c8e4e2a530ae581645c870d2bc7a2cb0cc760688e2068078f92eba14a470",
    "PyxCybSim-1.2.0-l7-rc12": "2a69b685e744ca079897cb68c1dd352d712c9a9a4b0c388945aa9afb800ec19a",
    "PyxCybSim-1.2.0-l7-rc13": "2a69b685e744ca079897cb68c1dd352d712c9a9a4b0c388945aa9afb800ec19a"}
SOURCE_FILES = (
    ".gitattributes", "gui/pyxcybsim_workbench/main_window.py",
    "gui/pyxcybsim_workbench/services/workbench_info_service.py",
    "tools/agent/build_release_candidate.py", "tools/agent/build_release_compliance.py",
    "tools/agent/repackage_portable.py", "tools/agent/generate_source_master_index.py",
    "tools/agent/prepare_repackaged_compliance.py", "packaging/rc10_compliance_overlay.json",
    "packaging/pyxcybsim_workbench.iss", "doc/legal/LicYDist.md",
    "packaging/installed_llm_acceptance.py",
    "doc/legal/rc9_licensing_compliance_decision.md",
    "doc/operations/release_candidate_windows.md",
    "tests/gui/test_workbench_third_party_notices.py", "tests/test_documentary_repackaging.py",
    "tests/test_release_compliance.py", "tests/test_d2_installer_contract.py",
    "tests/test_source_master_index.py",
    "tests/fixtures/licensing/producer_recipe_paths.json",
)
RC11_SOURCE_FILES = (
    "gui/pyxcybsim_workbench/widgets/llm_assist.py",
    "gui/pyxcybsim_workbench/resources/help/assistant-profiles.md",
    "tests/gui/test_workbench_llm_profile_editor.py",
    "packaging/rc11_diagnostic_overlay.json",
    "packaging/installed_profile_diagnostic_acceptance.py",
)
RC12_SOURCE_FILES = RC11_SOURCE_FILES + (
    "core/llm/providers/base.py", "core/llm/messages.py", "tests/conftest.py",
    "tests/test_llm_evidence_review.py", "tests/test_llm_capabilities.py",
    "tests/test_llm_context.py", "tests/test_llm_message_budget.py",
    "tests/test_llm_message_transport.py", "tests/test_llm_structured_outputs.py",
    "tests/gui/test_workbench_llm_budgeting.py", "tests/gui/test_workbench_llm_memory_ux.py",
    "tests/gui/test_workbench_llm_r2.py", "tests/gui/test_workbench_ux2_s2.py",
    "packaging/rc12_evidence_overlay.json", "doc/validation/l7_llm_evidence_renewal.md",
    "packaging/installed_evidence_review_acceptance.py",
)
RC13_SOURCE_FILES = RC12_SOURCE_FILES + (
    "gui/pyxcybsim_workbench/services/llm_profile_service.py",
    "packaging/rc13_calendar_policy_overlay.json",
    "doc/validation/l6_ux3_2e_reasoning_effort.md",
)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate_post_build_paths(names: set[str], *, candidate: str | None = None) -> None:
    allowed_tools = {"tools/agent/generate_source_master_index.py", "tools/agent/prepare_repackaged_compliance.py",
                     "tools/agent/build_release_compliance.py",
                     "tests/test_source_master_index.py", "tests/fixtures/licensing/producer_recipe_paths.json"}
    if candidate == "PyxCybSim-1.2.0-l7-rc13":
        allowed_tools.add("packaging/installed_evidence_review_acceptance.py")
    for name in names:
        relative_name(name)
        if name not in allowed_tools and not (name.startswith("doc/") and name.endswith(".md")
                                             and name != "doc/legal/LicYDist.md"):
            raise ValueError("Post-build revision changes files outside external documentary tooling/records")


def prepare(candidate: Path, base_source: Path, out: Path, post_build_revision: str | None = None):
    candidate, base_source, out = (path.resolve() for path in (candidate, base_source, out))
    if (out.exists() or not out.is_relative_to(ROOT / "dist") or out == ROOT / "dist"
            or out.is_relative_to(candidate) or candidate.is_relative_to(out)
            or base_source.is_relative_to(out)):
        raise ValueError("Use a fresh separate preparation directory below dist")
    base_source_sha = digest(base_source)
    release = json.loads((candidate / "release-candidate.json").read_bytes())
    if base_source_sha != BASE_SOURCE_HASHES.get(release["candidate"]):
        raise ValueError("Unexpected immutable reference SOURCE for this candidate")
    portable = json.loads((candidate / "portable-manifest.json").read_bytes())
    source = release["source"]["revision"]
    post_source = source
    post_changed = set()
    if post_build_revision:
        post_source = subprocess.run(["git", "rev-parse", "--verify", post_build_revision + "^{commit}"],
            cwd=ROOT, capture_output=True, check=True, text=True, timeout=60).stdout.strip()
        subprocess.run(["git", "merge-base", "--is-ancestor", source, post_source], cwd=ROOT, check=True, timeout=60)
        post_changed = set(subprocess.run(["git", "diff", "--name-only", source, post_source], cwd=ROOT,
            capture_output=True, check=True, text=True, timeout=60).stdout.splitlines())
        validate_post_build_paths(post_changed, candidate=release["candidate"])
    if source == "94e45e41561369ee4836343aab05bb0ba0316c0f" and not post_build_revision:
        raise ValueError("RC10 requires --post-build-revision for the corrected external SOURCE exporter and authentic recipe fixture")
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

    def put(name, data, role, origin=source):
        relative_name(name)
        target = materials / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        files[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                       "origin": origin, "role": role, "scope": release["candidate"]}

    additions = {"PyxCybSim-1.2.0-l7-rc11": RC11_SOURCE_FILES,
                 "PyxCybSim-1.2.0-l7-rc12": RC12_SOURCE_FILES,
                 "PyxCybSim-1.2.0-l7-rc13": RC13_SOURCE_FILES}
    source_files = SOURCE_FILES + additions.get(release["candidate"], ())
    for name in source_files:
        revision = post_source if name in post_changed else source
        result = subprocess.run(["git", "show", f"{revision}:{name}"], cwd=ROOT,
                                capture_output=True, check=True, timeout=60)
        if name in post_changed:
            previous = subprocess.run(["git", "show", f"{source}:{name}"], cwd=ROOT,
                                      capture_output=True, timeout=60)
            if previous.returncode == 0 and previous.stdout != result.stdout:
                history = ("historical/rc10-build-source/" if release["candidate"] == "PyxCybSim-1.2.0-l7-rc10"
                           else "historical/" + release["candidate"] + "-build-source/")
                put(history + name, previous.stdout,
                    "Preserved pre-correction build-time documentary tool", source)
            elif previous.returncode and name != "tests/fixtures/licensing/producer_recipe_paths.json":
                previous.check_returncode()
        put(name, result.stdout, "Exact documentary source or candidate build/repackaging recipe", revision)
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
    put("candidate-documentary-repackaging.json", delta.read_bytes(), "All-file/native identity comparison with the recorded base candidate")
    recipe = {"candidate": release["candidate"], "source_revision": source,
              "artifacts": {role: release["artifacts"][role] for role in ("D1", "D2")},
              "base_source_archive_sha256": base_source_sha, "files": files}
    if post_build_revision:
        recipe["post_build_tools_revision"] = post_source
        recipe["post_build_changed_files"] = sorted(post_changed)
    recipe_path = out / "materials-recipe.json"
    recipe_path.write_text(json.dumps(recipe, indent=2) + "\n", encoding="utf-8")
    master = generate(candidate, recipe_path, out / "MANIFEST.md")
    report = {"status": "PREPARED_NOT_PUBLISHED", "candidate": release["candidate"],
              "source": source, "materials": len(files), "master_index": master,
              "base_source_sha256": base_source_sha,
              "scope": "Native source/build receipts inherited unchanged; new documentary/presentation sources identified separately"}
    (out / "preparation-receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "materials": len(files), "master_sha256": master["sha256"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-dir", required=True, type=Path)
    parser.add_argument("--base-source", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--post-build-revision", help="Descendant Git revision changing only approved non-shipped documentary tools/tests or doc records")
    args = parser.parse_args()
    prepare(args.candidate_dir, args.base_source, args.out, args.post_build_revision)


if __name__ == "__main__":
    main()

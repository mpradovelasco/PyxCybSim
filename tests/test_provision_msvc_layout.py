from __future__ import annotations

import hashlib
from copy import deepcopy
import io
import json
from pathlib import Path
import stat
import tarfile
from zipfile import ZipFile, ZipInfo

import pytest

from tools.agent import provision_msvc_layout as provision
from tools.agent._common import AgentToolError

pytestmark = pytest.mark.sandbox


def package(layout: Path, name: str, members: dict[str, bytes]) -> Path:
    root = layout / name
    root.mkdir(parents=True)
    path = root / "payload.vsix"
    with ZipFile(path, "w") as archive:
        for member, data in members.items():
            archive.writestr(member, data)
    return path


def test_plan_maps_original_parts_without_claiming_admission(tmp_path):
    data = b"ordinary harmless fixture\r\n"
    path = package(tmp_path, "fixture", {"Contents/DIA%20SDK/bin/amd64/file.txt": data,
        "manifest.json": b"metadata only"})
    plan = provision.plan_layout(tmp_path, ("fixture",))
    assert plan["schema"] == provision.SCHEMA
    assert plan["status"] == "PLAN_NOT_APPROVED"
    assert plan["execution_authorized"] is False
    assert plan["file_count"] == 1
    assert plan["msvc_toolset_version"] == "14.44.35207"
    assert plan["windows_sdk_version"] == "10.0.28000.0"
    assert plan["roots"]["vs"] != plan["roots"]["sdk"]
    row = plan["files"][0]
    assert row["destination"] == "DIA SDK/bin/amd64/file.txt"
    assert row["sha256"] == hashlib.sha256(data).hexdigest()
    assert row["sources"] == [{"package": "fixture/payload.vsix",
        "package_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "member": "Contents/DIA%20SDK/bin/amd64/file.txt",
        "part_uri": "/Contents/DIA%20SDK/bin/amd64/file.txt"}]
    assert not (tmp_path / "DIA SDK").exists()


@pytest.mark.parametrize("name", [
    "../outside", "/outside", "C:/outside", "Contents/VC/../outside", "Contents//VC/x",
    "Contents/VC/%2e%2e/outside", "Contents/VC/%252e%252e/outside", "Contents/VC/a%2Fb",
    "Contents/VC/a%5Cb", "Contents/VC/bad%", "Contents/VC/x:stream", "Contents/VC/NUL.txt",
    "Contents/VC/name.", "Contents/VC/name ", "Contents/VC/%ff",
    "Contents/VC/name%00", "Contents/Unreviewed/file.txt",
])
def test_unsafe_or_unreviewed_mapping_is_rejected(tmp_path, name):
    package(tmp_path, "fixture", {name: b"ordinary fixture"})
    with pytest.raises(AgentToolError):
        provision.plan_layout(tmp_path, ("fixture",))


def test_raw_windows_separator_is_rejected_before_archive_mapping():
    # ZipInfo construction on Windows normalizes os.sep; inspect the mapping
    # boundary directly rather than claiming the fixture preserved that name.
    with pytest.raises(AgentToolError):
        provision.contents_destination("Contents/VC/a\\b")


def test_only_reviewed_producer_msbuild_root_spelling_is_mapped():
    assert provision.contents_destination("Contents/Msbuild/Microsoft/file.props") == "MSBuild/Microsoft/file.props"
    with pytest.raises(AgentToolError):
        provision.contents_destination("Contents/msbuild/Microsoft/file.props")


def test_directory_component_case_alias_is_rejected(tmp_path):
    package(tmp_path, "fixture", {"Contents/VC/Tools/a.txt": b"a", "Contents/VC/tools/b.txt": b"b"})
    with pytest.raises(AgentToolError, match="Case-aliased"):
        provision.plan_layout(tmp_path, ("fixture",))


def test_duplicate_member_is_rejected_even_when_bytes_match(tmp_path):
    path = package(tmp_path, "fixture", {"Contents/VC/a.txt": b"same"})
    with ZipFile(path, "a") as archive, pytest.warns(UserWarning):
        archive.writestr("Contents/VC/a.txt", b"same")
    with pytest.raises(AgentToolError, match="Duplicate"):
        provision.plan_layout(tmp_path, ("fixture",))


def test_nonregular_zip_part_is_rejected(tmp_path):
    path = package(tmp_path, "fixture", {})
    item = ZipInfo("Contents/VC/link")
    item.create_system = 3
    item.external_attr = (stat.S_IFLNK | 0o777) << 16
    with ZipFile(path, "a") as archive:
        archive.writestr(item, "outside")
    with pytest.raises(AgentToolError, match="Nonregular"):
        provision.plan_layout(tmp_path, ("fixture",))


def test_cross_package_merge_preserves_every_source_only_for_identical_bytes(tmp_path):
    for name in ("first", "second"):
        package(tmp_path, name, {"Contents/VC/common.txt": b"identical"})
    plan = provision.plan_layout(tmp_path, ("second", "first"))
    assert plan["file_count"] == 1
    assert len(plan["files"][0]["sources"]) == 2
    assert plan == provision.plan_layout(tmp_path, ("first", "second"))


@pytest.mark.parametrize("member,data", [
    ("Contents/VC/common.txt", b"different"),
    ("Contents/VC/Common.txt", b"original"),
    ("Contents/VC/common.txt/child.txt", b"original"),
])
def test_cross_package_conflict_is_rejected(tmp_path, member, data):
    package(tmp_path, "first", {"Contents/VC/common.txt": b"original"})
    package(tmp_path, "second", {member: data})
    with pytest.raises(AgentToolError):
        provision.plan_layout(tmp_path, ("first", "second"))


def test_supplied_complete_hash_map_is_comparison_only(tmp_path):
    package(tmp_path, "fixture", {"Contents/VC/valid.txt": b"text"})
    plan = provision.plan_layout(tmp_path, ("fixture",))
    row = plan["files"][0]
    source = row["sources"][0]
    mapping = {source["package_sha256"]: {source["member"]:
        {"bytes": row["bytes"], "sha256": row["sha256"]}}}
    result = provision.compare_attested_files(plan, mapping)
    assert result["all_consumed_bytes_match_supplied_map"] is True
    assert result["authority_verified"] is False
    assert provision.compare_attested_files(plan, {})["all_consumed_bytes_match_supplied_map"] is False
    mapping[source["package_sha256"]][source["member"]]["bytes"] += 1
    assert provision.compare_attested_files(plan, mapping)["missing_or_mismatched"]


@pytest.mark.parametrize("field", ["destination", "member", "package_sha256", "count", "authority"])
def test_plan_validation_rejects_internal_mapping_tampering(tmp_path, field):
    package(tmp_path, "fixture", {"Contents/VC/valid.txt": b"text"})
    plan = provision.plan_layout(tmp_path, ("fixture",))
    assert provision.validate_plan(plan) == {"mapping_consistent": True, "authority_verified": False}
    changed = deepcopy(plan)
    if field == "destination":
        changed["files"][0]["destination"] = "VC/renamed.txt"
    elif field == "member":
        changed["files"][0]["sources"][0]["member"] = "Contents/VC/renamed.txt"
    elif field == "package_sha256":
        changed["files"][0]["sources"][0]["package_sha256"] = "0" * 64
    elif field == "count":
        changed["file_count"] += 1
    else:
        changed["execution_authorized"] = True
    with pytest.raises(AgentToolError):
        provision.validate_plan(changed)


def test_verified_strings_and_hash_maps_never_authorize_extract_or_execution(tmp_path, monkeypatch):
    monkeypatch.setattr(provision, "REGISTERED_MANIFEST_SHA256", None)
    destination = tmp_path / "never-created"
    claims = {"status": "VERIFIED", "approved": True, "execution_authorized": True}
    with pytest.raises(AgentToolError, match="BLOCKED_NATIVE_ADMISSION"):
        provision.require_execution_approval(claims, claims)
    with pytest.raises(AgentToolError, match="BLOCKED_NATIVE_ADMISSION"):
        provision.extract_candidate(tmp_path, claims, destination, claims)
    with pytest.raises(AgentToolError, match="BLOCKED_NATIVE_ADMISSION"):
        provision.load_toolchain(tmp_path / "lock.json", "0" * 64)
    assert not destination.exists()


def test_default_selection_keeps_store_imports_and_msbuild_target_closure():
    names = provision.OBSERVED_PACKAGES
    assert any("CRT.x64.Store.base" in name for name in names)
    assert any("CRT.x86.Store.base" in name for name in names)
    assert any("Tools.HostX64.TargetX64.base" in name for name in names)
    assert any("Tools.HostX64.TargetX86.base" in name for name in names)
    assert any("Microsoft.Build.Dependencies," in name for name in names)
    assert any("MSBuild.v170.Base," in name for name in names)
    assert any("MSBuild.v170.X64.v143," in name for name in names)
    assert any("MSBuild.v170.x86.v143," in name for name in names)


def test_cli_never_overwrites_a_prior_receipt(tmp_path, monkeypatch):
    package(tmp_path, "fixture", {"Contents/VC/valid.txt": b"text"})
    output = tmp_path / "plan.json"
    output.write_bytes(b"retained")
    monkeypatch.setattr(provision, "ROOT", tmp_path)
    assert provision.main(["--layout", str(tmp_path), "--out", str(output), "--package", "fixture"]) == 2
    assert output.read_bytes() == b"retained"


def test_bounded_member_size_rejects_before_reading(tmp_path, monkeypatch):
    package(tmp_path, "fixture", {"Contents/VC/valid.txt": b"text"})
    monkeypatch.setattr(provision, "MAX_PART_BYTES", 3)
    with pytest.raises(AgentToolError, match="member size"):
        provision.plan_layout(tmp_path, ("fixture",))


def registered_inert_fixture(tmp_path, monkeypatch):
    """Replace source pins only inside the test with harmless fixture bytes."""
    monkeypatch.setattr(provision, "ROOT", tmp_path)
    monkeypatch.setattr(provision, "OBSERVED_PACKAGES", ("fixture",))
    (tmp_path / "dist").mkdir()
    layout = tmp_path / "dist/layout"
    members = {"Contents/" + name: b"inert non-executable fixture" for name in
        provision.role_requirements([])["required_paths"].values()}
    for name in ("Microsoft.VCToolsVersion.default.txt", "Microsoft.VCToolsVersion.v143.default.txt"):
        members["Contents/VC/Auxiliary/Build/" + name] = b"14.44.35207\r\n"
    package(layout, "fixture", members)
    plan = provision.plan_layout(layout, ("fixture",))
    sdk_dir = tmp_path / "dist/sdk-inputs"
    sdk_dir.mkdir()
    sdk_records = []
    sdk_files = [
        {"c/Include/10.0.28000.0/ucrt/stdio.h": b"header"},
        {"c/um/x64/kernel32.lib": b"library", "c/bin/10.0.28000.0/x64/rc.exe": b"inert"},
        {"c/um/x86/kernel32.lib": b"library"},
    ]
    for index, contents in enumerate(sdk_files):
        path = sdk_dir / f"fixture-{index}.nupkg"
        with ZipFile(path, "w") as archive:
            for name, data in contents.items():
                archive.writestr(name, data)
        sdk_records.append({"file": path.name, **provision.file_identity(path)})
    monkeypatch.setattr(provision, "_sdk_expected", lambda: [
        {key: record[key] for key in ("file", "sha256")} for record in sdk_records])
    python = tmp_path / "dist/fixture-python.tar.gz"
    with tarfile.open(python, "w:gz") as archive:
        for name in ("python.exe", "include/Python.h", "libs/python312.lib", "Lib/ordinary.py"):
            data = b"inert Python fixture"
            item = tarfile.TarInfo("python/" + name)
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data))
    python_record = {"file": python.name, **provision.file_identity(python)}
    monkeypatch.setattr(provision, "PYTHON_ARCHIVE", python_record)
    (tmp_path / "proofs").mkdir()
    evidence = tmp_path / "proofs/inert-review.txt"
    evidence.write_bytes(b"test fixture; no real publisher attestation")
    reference = {"path": "proofs/inert-review.txt", **provision.file_identity(evidence)}
    manifest = {"schema": provision.MANIFEST_SCHEMA, "toolset": provision.TOOLSET,
        "sdk_version": provision.SDK_VERSION, "python_archive": python_record,
        "packages": [{**plan["packages"][0], "members": {name:
            {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()} for name, data in members.items()}}],
        "sdk_packages": sdk_records,
        "evidence": {"files": [reference], "reviewer": reference, "policy_source": reference}}
    (tmp_path / "packaging").mkdir()
    manifest_path = tmp_path / provision.MANIFEST_RELATIVE
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(provision, "REGISTERED_MANIFEST_SHA256", provision.file_identity(manifest_path)["sha256"])
    return layout, plan, sdk_dir, python, manifest_path


def test_unregistered_manifest_cannot_be_enabled_by_caller_hash(tmp_path, monkeypatch):
    monkeypatch.setattr(provision, "REGISTERED_MANIFEST_SHA256", None)
    alleged = tmp_path / "alleged.json"
    alleged.write_text('{"status":"VERIFIED","approved":true}')
    with pytest.raises(AgentToolError, match="BLOCKED_NATIVE_ADMISSION"):
        provision.require_execution_approval(alleged, provision.file_identity(alleged)["sha256"])


def test_registered_source_pin_rejects_manifest_mutation(tmp_path, monkeypatch):
    _, _, _, _, manifest = registered_inert_fixture(tmp_path, monkeypatch)
    manifest.write_bytes(manifest.read_bytes() + b" ")
    with pytest.raises(AgentToolError, match="source pin"):
        provision.require_execution_approval()


def test_data_only_support_plan_does_not_require_or_grant_admission(tmp_path, monkeypatch):
    _, _, sdk, python, _ = registered_inert_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(provision, "REGISTERED_MANIFEST_SHA256", None)
    result = provision.plan_support_inputs(list(sdk.glob("*.nupkg")), python)
    assert result["status"] == "SUPPORT_INPUT_PLAN_NOT_APPROVED"
    assert result["authority_verified"] is False
    assert result["sdk_file_count"] == 4
    assert result["python_file_count"] == 4
    assert not (tmp_path / "dist/r4toolchain").exists()


def test_support_plan_rejects_python_bytes_different_from_fixed_source_pin(tmp_path, monkeypatch):
    _, _, sdk, python, _ = registered_inert_fixture(tmp_path, monkeypatch)
    python.write_bytes(python.read_bytes() + b"unapproved")
    with pytest.raises(AgentToolError, match="identity mismatch"):
        provision.plan_support_inputs(list(sdk.glob("*.nupkg")), python)


def test_inert_registered_fixture_provisions_and_loads_complete_map(tmp_path, monkeypatch):
    layout, plan, sdk, python, _ = registered_inert_fixture(tmp_path, monkeypatch)
    destination = tmp_path / "dist/fixture-tools"
    lock = provision.extract_candidate(layout, plan, destination, sdk_inputs=sdk, python_archive=python)
    result = provision.load_toolchain(lock, provision.file_identity(lock)["sha256"])
    assert set(result["roots"]) == {"vs", "sdk", "python"}
    assert set(result["directories"]) == {"vc_tools", "vc_targets", "sdk_include", "sdk_lib", "sdk_bin", "python_include", "python_lib"}
    assert set(result["tools"]) == {"cl", "lib", "link", "nmake", "msbuild", "python"}
    assert result["lock"]["msvc_toolset_version"] == "14.44.35207"
    assert all(path.is_relative_to(destination) for path in result["tools"].values())


@pytest.mark.parametrize("change", ["modified", "extra", "missing", "nested-lock"])
def test_loader_rejects_any_changed_owned_file_set(tmp_path, monkeypatch, change):
    layout, plan, sdk, python, _ = registered_inert_fixture(tmp_path, monkeypatch)
    destination = tmp_path / "dist/fixture-tools"
    lock = provision.extract_candidate(layout, plan, destination, sdk_inputs=sdk, python_archive=python)
    pin = provision.file_identity(lock)["sha256"]
    selected = destination / "python/python.exe"
    if change == "modified":
        selected.write_bytes(b"changed")
    elif change == "missing":
        selected.unlink()
    else:
        (destination / "python" / ("TOOLCHAIN-LOCK.json" if change == "nested-lock" else "extra.dll")).write_bytes(b"unexpected")
    with pytest.raises(AgentToolError, match="inventory differs"):
        provision.load_toolchain(lock, pin)


def test_provisioning_preserves_prior_directory_before_any_write(tmp_path, monkeypatch):
    layout, plan, sdk, python, _ = registered_inert_fixture(tmp_path, monkeypatch)
    destination = tmp_path / "dist/retained"
    destination.mkdir()
    sentinel = destination / "retained.txt"
    sentinel.write_bytes(b"preserve")
    with pytest.raises(AgentToolError, match="fresh owned destination"):
        provision.extract_candidate(layout, plan, destination, sdk_inputs=sdk, python_archive=python)
    assert sentinel.read_bytes() == b"preserve"


def redist_metadata_fixture(layout):
    """Four harmless metadata members, including the separate servicing props."""
    members = {
        "Contents/VC/Auxiliary/Build/Microsoft.VCRedistVersion.default.props": b"inert default props",
        "Contents/VC/Auxiliary/Build/Microsoft.VCRedistVersion.v143.default.props": b"inert v143 props",
        "Contents/VC/Auxiliary/Build/Microsoft.VCRedistVersion.default.txt": b"14.44.35112\r\n",
        "Contents/VC/Redist/MSVC/14.44.35112/Auxiliary/Microsoft.VC.ServicingVersion.Redist.props": b"inert servicing props",
    }
    path = package(layout, "redist-fixture", members)
    return path, members


def test_unregistered_extra_metadata_package_cannot_extend_admitted_inputs(tmp_path, monkeypatch):
    layout, _, sdk, python, _ = registered_inert_fixture(tmp_path, monkeypatch)
    redist_metadata_fixture(layout)
    proposed = provision.plan_layout(layout, ("fixture", "redist-fixture"))
    destination = tmp_path / "dist/not-admitted"
    with pytest.raises(AgentToolError, match="source-pinned package/member identities"):
        provision.extract_candidate(layout, proposed, destination, sdk_inputs=sdk, python_archive=python)
    assert not destination.exists()


def test_registered_metadata_extension_preserves_all_four_exact_members(tmp_path, monkeypatch):
    layout, _, sdk, python, manifest_path = registered_inert_fixture(tmp_path, monkeypatch)
    path, members = redist_metadata_fixture(layout)
    monkeypatch.setattr(provision, "OBSERVED_PACKAGES", ("fixture", "redist-fixture"))
    plan = provision.plan_layout(layout, ("fixture", "redist-fixture"))
    manifest = json.loads(manifest_path.read_bytes())
    original_record = deepcopy(manifest["packages"][0])
    manifest["packages"].append({"package": "redist-fixture/payload.vsix", **provision.file_identity(path),
        "members": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()} for name, data in members.items()}})
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    # Promotion is confined to this inert test; production source pins stay fixed.
    monkeypatch.setattr(provision, "REGISTERED_MANIFEST_SHA256", provision.file_identity(manifest_path)["sha256"])
    destination = tmp_path / "dist/fixture-successor-tools"
    lock = provision.extract_candidate(layout, plan, destination, sdk_inputs=sdk, python_archive=python)
    result = provision.load_toolchain(lock, provision.file_identity(lock)["sha256"])
    assert manifest["packages"][0] == original_record
    for name, data in members.items():
        relative = "vs/" + name.removeprefix("Contents/")
        assert (destination / relative).read_bytes() == data
        assert result["lock"]["files"][relative] == {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

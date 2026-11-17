import hashlib
import json
import os
from zipfile import ZipFile

import pytest

from tools.agent.build_release_compliance import build


pytestmark = pytest.mark.sandbox


def record(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def save(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def dossier(tmp_path):
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    native = {"path": "app/example.dll", **record(b"DLL")}
    metadata = b"Name: Example\nVersion: 1.0\n"
    package = {"path": "app/example-1.0.dist-info/METADATA", **record(metadata)}
    with ZipFile(candidate / "D1.zip", "w") as archive:
        archive.writestr("Product/" + native["path"], b"DLL")
        archive.writestr("Product/" + package["path"], metadata)
    (candidate / "D2.exe").write_bytes(b"D2")
    artifacts = {role: {"file": name, **record((candidate / name).read_bytes())}
                 for role, name in (("D1", "D1.zip"), ("D2", "D2.exe"))}
    save(candidate / "release-candidate.json", {
        "candidate": "test", "source": {"revision": "abc"}, "artifacts": artifacts,
    })
    save(candidate / "portable-manifest.json", {
        "source_head": "abc", "sha256": artifacts["D1"]["sha256"],
        "archive_root": "Product", "files": [native, package],
    })
    save(candidate / "shipped-dependencies.json", {
        "native_files": [native], "license_notice_files": [], "inventory_issues": [],
        "distributions": [{"name": "Example", "version": "1.0"}],
        "input_provenance": {"local_path": "/developer/home"},
    })
    materials = tmp_path / "materials"
    materials.mkdir()
    source = materials / "source.tar.xz"
    source.write_bytes(b"source")
    recipe = tmp_path / "recipe.json"
    save(recipe, {"candidate": "test", "artifacts": artifacts, "files": {
        source.name: {**record(b"source"), "role": "source"},
    }})
    return candidate, materials, recipe, source


def test_dossier_repeats_exact_bytes_and_omits_build_machine_provenance(tmp_path, dossier):
    candidate, materials, recipe, source = dossier
    first, second = tmp_path / "first.zip", tmp_path / "second.zip"
    digest = build(candidate, materials, recipe, first)
    os.utime(source, (1_700_000_000, 1_700_000_000))
    assert build(candidate, materials, recipe, second) == digest
    assert first.read_bytes() == second.read_bytes()
    with ZipFile(first) as archive:
        assert archive.read("materials/source.tar.xz") == source.read_bytes()
        assert b"/developer/home" not in archive.read("shipped-inventory.json")
        assert json.loads(archive.read("candidate.json"))["payload_file_count"] == 2


def test_root_master_index_is_delivered_and_hashed_without_replacing_machine_index(tmp_path, dossier):
    candidate, materials, recipe, _ = dossier
    master = tmp_path / "MANIFEST.md"
    master.write_text("# Sources\n\n[source](materials/source.tar.xz)\n", encoding="utf-8")
    first, second = tmp_path / "first.zip", tmp_path / "second.zip"
    assert build(candidate, materials, recipe, first, master) == build(candidate, materials, recipe, second, master)
    with ZipFile(first) as archive:
        assert archive.read("MANIFEST.md") == master.read_bytes()
        index = json.loads(archive.read("source-index.json"))
        assert index["root_documents"]["MANIFEST.md"] == record(master.read_bytes())
        assert "source.tar.xz" in index["files"]


def test_dossier_preserves_prior_file_and_discards_partial_copy(tmp_path, dossier):
    candidate, materials, recipe, source = dossier
    output = tmp_path / "dossier.zip"
    build(candidate, materials, recipe, output)
    before = output.read_bytes()
    with pytest.raises(FileExistsError):
        build(candidate, materials, recipe, output)
    assert output.read_bytes() == before

    source.write_bytes(b"change")
    invalid = tmp_path / "invalid.zip"
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        build(candidate, materials, recipe, invalid)
    assert not invalid.exists()


def test_dossier_refuses_escaping_material_name(tmp_path, dossier):
    candidate, materials, recipe, _ = dossier
    info = json.loads(recipe.read_bytes())
    info["files"]["../outside.txt"] = record(b"x")
    save(recipe, info)
    with pytest.raises(ValueError, match="Unsafe dossier path"):
        build(candidate, materials, recipe, tmp_path / "dossier.zip")


@pytest.mark.parametrize("omit_from_manifest", [True, False])
def test_dossier_rejects_omissions_even_if_inventory_and_manifest_agree(
        tmp_path, dossier, omit_from_manifest):
    candidate, materials, recipe, _ = dossier
    inventory_path = candidate / "shipped-dependencies.json"
    inventory = json.loads(inventory_path.read_bytes())
    inventory["native_files"] = []
    save(inventory_path, inventory)
    reason = "Incomplete or incorrect native_files"
    if omit_from_manifest:
        portable_path = candidate / "portable-manifest.json"
        portable = json.loads(portable_path.read_bytes())
        portable["files"] = []
        save(portable_path, portable)
        reason = "Portable manifest does not match"
    with pytest.raises(ValueError, match=reason):
        build(candidate, materials, recipe, tmp_path / "dossier.zip")

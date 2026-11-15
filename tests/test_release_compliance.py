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
    artifacts = {}
    for role, name in (("D1", "D1.zip"), ("D2", "D2.exe")):
        data = role.encode("ascii")
        (candidate / name).write_bytes(data)
        artifacts[role] = {"file": name, **record(data)}
    native = {"path": "app/example.dll", **record(b"DLL")}
    save(candidate / "release-candidate.json", {
        "candidate": "test", "source": {"revision": "abc"}, "artifacts": artifacts,
    })
    save(candidate / "portable-manifest.json", {
        "source_head": "abc", "sha256": artifacts["D1"]["sha256"], "files": [native],
    })
    save(candidate / "shipped-dependencies.json", {
        "native_files": [native], "license_notice_files": [], "inventory_issues": [],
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
        assert json.loads(archive.read("candidate.json"))["payload_file_count"] == 1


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

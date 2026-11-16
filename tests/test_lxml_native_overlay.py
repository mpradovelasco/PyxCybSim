"""Release-builder verification of the reviewed static-parser replacement."""

import base64
import csv
import hashlib
import importlib.util
import json
import os
import zipfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def native_tree(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("portable_lxml_test", ROOT / "packaging/build_portable.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    wheel = tmp_path / builder.LXML_WHEEL
    metadata = f"lxml-{builder.LXML_VERSION}.dist-info"
    base = {
        "lxml/__init__.py": b"original frontend",
        "lxml/builder.cp312-win_amd64.pyd": b"original helper",
        "lxml/includes/libxslt/xsltInternals.h": b"original header",
        **{f"lxml/{name}": ("original " + name).encode() for name in builder.LXML_NATIVE_ARTIFACTS},
        f"{metadata}/METADATA": b"Name: lxml\nVersion: 6.1.3\n",
        f"{metadata}/WHEEL": b"Wheel-Version: 1.0\n",
        f"{metadata}/LICENSE": b"original license",
    }
    base[f"{metadata}/RECORD"] = "".join(f"{name},,\n" for name in base).encode()
    with zipfile.ZipFile(wheel, "w") as archive:
        for name, content in base.items():
            archive.writestr(name, content)
    monkeypatch.setitem(builder.REVIEWED_WHEEL_SHA256, "lxml", builder.sha256(wheel))
    app = tmp_path / "app"
    with zipfile.ZipFile(wheel) as archive:
        archive.extractall(app)
    overlay = tmp_path / "overlay"
    overlay.mkdir()
    files = {name: ("rebuilt " + name).encode() for name in builder.LXML_NATIVE_ARTIFACTS}
    files["licenses/COPYING.LIB"] = b"fixture accompanying notice"
    files["includes/libxslt/xsltInternals.h"] = b"reviewed compatible native header"
    records = {}
    for name, content in files.items():
        path = overlay / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        records[name] = {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
    frontend = {"version": builder.LXML_VERSION, "revision": builder.LXML_REVISION,
                "original_wheel_sha256": builder.sha256(wheel)}
    components = {"libxml2": {"revision": "reviewed fixture source"}}
    build = {"schema": "pyxcybsim.lxml-native-build.v1", "frontend": frontend,
             "qualification_fixture": False,
             "components": components,
             "artifacts": {name: records[name] for name in builder.LXML_NATIVE_ARTIFACTS},
             "asset_files": {name: records[name] for name in builder.LXML_NATIVE_ASSETS},
             "license_files": {"licenses/COPYING.LIB": records["licenses/COPYING.LIB"]}}
    manifest = overlay / "BUILD-PROVENANCE.json"
    manifest.write_text(json.dumps(build), encoding="utf-8")
    lock = {"schema": "pyxcybsim.lxml-native-runtime.v1", "frontend": frontend,
            "components": components, "build_provenance_sha256": builder.sha256(manifest),
            "files": records}
    lock_path = tmp_path / "reviewed-lock.json"
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    monkeypatch.setattr(builder, "LXML_NATIVE_LOCK", lock_path)
    return builder, app, overlay, wheel, build, lock, lock_path


def test_lxml_pair_preserves_frontend_helpers_hardlinks_and_correct_record(native_tree, tmp_path):
    builder, app, overlay, wheel, build, lock, lock_path = native_tree
    original = app / "lxml/etree.cp312-win_amd64.pyd"
    shared = tmp_path / "shared-original.pyd"
    os.link(original, shared)
    original_bytes = shared.read_bytes()
    shared_header = tmp_path / "shared-original.h"
    os.link(app / "lxml/includes/libxslt/xsltInternals.h", shared_header)
    receipt = builder.apply_lxml_native_overlay(overlay, wheel, app)
    assert shared.read_bytes() == original_bytes
    assert shared_header.read_bytes() == b"original header"
    assert (app / "lxml/includes/libxslt/xsltInternals.h").read_bytes() == b"reviewed compatible native header"
    assert (app / "lxml/builder.cp312-win_amd64.pyd").read_bytes() == b"original helper"
    assert (app / "lxml/__init__.py").read_bytes() == b"original frontend"
    assert (app / "lxml/NATIVE-BUILD.json").read_bytes() == (overlay / "BUILD-PROVENANCE.json").read_bytes()
    with (app / "lxml-6.1.3.dist-info/RECORD").open(newline="", encoding="utf-8") as stream:
        rows = {row[0]: row for row in csv.reader(stream)}
    for name in (*lock["files"], "NATIVE-BUILD.json"):
        installed = app / "lxml" / name
        relative = installed.relative_to(app).as_posix()
        digest = base64.urlsafe_b64encode(hashlib.sha256(installed.read_bytes()).digest()).rstrip(b"=").decode()
        assert rows[relative] == [relative, "sha256=" + digest, str(installed.stat().st_size)]
        assert receipt["files"][relative] == builder.sha256(installed)
    assert receipt["original_wheel_sha256"] == builder.sha256(wheel)
    assert receipt["lock_sha256"] == builder.sha256(lock_path)


@pytest.mark.parametrize("changed", ["etree.cp312-win_amd64.pyd", "licenses/COPYING.LIB",
                                    "includes/libxslt/xsltInternals.h"])
def test_lxml_native_tamper_rejected_before_either_extension_changes(native_tree, changed):
    builder, app, overlay, wheel, *_ = native_tree
    original = {name: (app / "lxml" / name).read_bytes() for name in builder.LXML_NATIVE_ARTIFACTS}
    (overlay / changed).write_bytes(b"unreviewed input")
    with pytest.raises(ValueError, match="native file mismatch"):
        builder.apply_lxml_native_overlay(overlay, wheel, app)
    assert {name: (app / "lxml" / name).read_bytes() for name in original} == original


@pytest.mark.parametrize("changed", ["lxml/__init__.py", "lxml/builder.cp312-win_amd64.pyd",
                                    "lxml/extra.dll", "lxml/includes/libxslt/xsltInternals.h"])
def test_lxml_base_drift_cannot_hide_behind_same_version(native_tree, changed):
    builder, app, overlay, wheel, *_ = native_tree
    original = (app / "lxml/etree.cp312-win_amd64.pyd").read_bytes()
    (app / changed).write_bytes(b"different base content")
    with pytest.raises(ValueError, match="[Oo]riginal lxml|Unexpected files"):
        builder.apply_lxml_native_overlay(overlay, wheel, app)
    assert (app / "lxml/etree.cp312-win_amd64.pyd").read_bytes() == original


def test_lxml_reviewed_manifest_requires_both_extensions(native_tree):
    builder, app, overlay, wheel, build, lock, lock_path = native_tree
    del build["artifacts"]["objectify.cp312-win_amd64.pyd"]
    manifest = overlay / "BUILD-PROVENANCE.json"
    manifest.write_text(json.dumps(build), encoding="utf-8")
    lock["build_provenance_sha256"] = builder.sha256(manifest)
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    with pytest.raises(ValueError, match="frontend or component identity mismatch"):
        builder.apply_lxml_native_overlay(overlay, wheel, app)


def test_lxml_relink_fixture_cannot_become_production_even_with_matching_lock(native_tree):
    builder, app, overlay, wheel, build, lock, lock_path = native_tree
    original = (app / "lxml/etree.cp312-win_amd64.pyd").read_bytes()
    build["qualification_fixture"] = True
    manifest = overlay / "BUILD-PROVENANCE.json"
    manifest.write_text(json.dumps(build), encoding="utf-8")
    lock["build_provenance_sha256"] = builder.sha256(manifest)
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    with pytest.raises(ValueError, match="frontend or component identity mismatch"):
        builder.apply_lxml_native_overlay(overlay, wheel, app)
    assert (app / "lxml/etree.cp312-win_amd64.pyd").read_bytes() == original


@pytest.mark.parametrize("assets", [{}, {"includes/libxslt/other.h": {"bytes": 1, "sha256": "a" * 64}}])
def test_lxml_asset_contract_requires_the_single_corresponding_header(native_tree, assets):
    builder, app, overlay, wheel, build, lock, lock_path = native_tree
    original = (app / "lxml/etree.cp312-win_amd64.pyd").read_bytes()
    build["asset_files"] = assets
    manifest = overlay / "BUILD-PROVENANCE.json"
    manifest.write_text(json.dumps(build), encoding="utf-8")
    lock["build_provenance_sha256"] = builder.sha256(manifest)
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    with pytest.raises(ValueError, match="frontend or component identity mismatch"):
        builder.apply_lxml_native_overlay(overlay, wheel, app)
    assert (app / "lxml/etree.cp312-win_amd64.pyd").read_bytes() == original

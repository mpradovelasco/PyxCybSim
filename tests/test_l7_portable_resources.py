"""Required release resources and immutable candidate receipts."""

import hashlib
import base64
import csv
import importlib.util
import json
import os
import zipfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.sandbox
ROOT = Path(__file__).resolve().parents[1]


def load_tool(relative):
    spec = importlib.util.spec_from_file_location(Path(relative).stem, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_portable_strips_removed_build_metadata_from_its_record(tmp_path):
    builder = load_tool("packaging/build_portable.py")
    app = tmp_path / "app"
    record_dirs = ["pyxcybsim-1.3.0.dist-info", "numpy-2.5.4.dist-info"]
    scripts = app / "bin"
    scripts.mkdir(parents=True)
    (scripts / "pyxcybsim-workbench.exe").write_bytes(b"synthetic launcher")
    for package in record_dirs:
        info = app / package
        info.mkdir()
        (info / "direct_url.json").write_text("{}", encoding="utf-8")
        (info / "RECORD").write_text(
            f"{package}/direct_url.json,sha256=fixture,2\n"
            "../../bin/pyxcybsim-workbench.exe,sha256=fixture,18\n"
            f"{package}/METADATA,sha256=fixture,1\n"
            f"{package}/RECORD,,\n", encoding="utf-8",
        )
    builder.strip_build_install_metadata(app)
    assert not scripts.exists()
    assert not list(app.glob("*.dist-info/direct_url.json"))
    for package in record_dirs:
        assert (app / package / "RECORD").read_text(encoding="utf-8").splitlines() == [
            f"{package}/METADATA,sha256=fixture,1",
            f"{package}/RECORD,,",
        ]


def test_vendored_windows_runtime_keeps_vc_without_extra_ucrt_or_expat(tmp_path, monkeypatch):
    builder = load_tool("packaging/build_portable.py")
    prefix = tmp_path / "conda"
    output = tmp_path / "product"
    (output / "app").mkdir(parents=True)
    vc = "Library/bin/vcruntime140.dll"
    ucrt = "Library/bin/ucrtbase.dll"
    expat = "Library/bin/libexpat.dll"
    for name in (vc, ucrt, expat):
        path = prefix / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(name.encode("ascii"))
    inputs = {
        "vc14_runtime": {"name": "vc14_runtime", "files": [vc], "depends": ["ucrt >=10", "libexpat"]},
        "ucrt": {"name": "ucrt", "files": [ucrt]},
        "libexpat": {"name": "libexpat", "files": [expat]},
    }
    monkeypatch.setattr(builder, "read_conda_records", lambda _prefix: inputs)
    monkeypatch.setattr(builder, "CONDA_VENDOR_ROOTS", ("vc14_runtime",))

    vendored = builder.vendor_conda_closure(prefix, output, output / "app")
    assert [item["package"] for item in vendored] == ["vc14_runtime"]
    assert (output / "native/vcruntime140.dll").read_bytes() == (prefix / vc).read_bytes()
    assert not (output / "native/ucrtbase.dll").exists()
    assert not (output / "native/libexpat.dll").exists()


def test_resources_are_checked_against_saved_wheel_and_portable_bytes(tmp_path, monkeypatch):
    builder = load_tool("packaging/build_portable.py")
    source = tmp_path / "source"
    app = tmp_path / "app"
    relative = Path("core/llm/prompt_projection.json")
    for root in (source, app):
        resource = root / relative
        resource.parent.mkdir(parents=True)
        resource.write_bytes(b"exact payload")
    monkeypatch.setattr(builder, "source_package_resources", lambda _: [relative])
    wheel = tmp_path / "project.whl"
    with zipfile.ZipFile(wheel, "w") as output:
        output.write(source / relative, relative.as_posix())
    resource = builder.verify_package_resources(source, wheel, app)[relative.as_posix()]
    assert resource["sha256"] == hashlib.sha256(b"exact payload").hexdigest()
    (app / relative).write_bytes(b"other payload")
    with pytest.raises(ValueError, match="Portable runtime resource"):
        builder.verify_package_resources(source, wheel, app)
    (source / relative).write_bytes(b"other payload")
    with pytest.raises(ValueError, match="Wheel resource"):
        builder.verify_package_resources(source, wheel)


def test_fmi_rebuild_rejects_unreviewed_reader_patch_before_compilation(tmp_path, monkeypatch):
    builder = load_tool("packaging/build_portable.py")
    vendored = [
        {"package": "fmilib", "sha256": "bd2448f6f704f281e2558474d8c144ec2c54bbf60f965f0ce6ac82a70f708046"},
        {"package": "pyfmi", "sha256": builder.FMI_XML_INPUTS["pyfmi-2.22.0-np2py312hb91199c_0.conda"][1]},
        {"package": "numpy", "version": "2.5.4"},
    ]
    monkeypatch.setattr(builder.importlib.metadata, "version", lambda _name: "2.5.4")
    monkeypatch.setattr(builder.shutil, "which", lambda _name: "cmake")
    monkeypatch.setattr(builder, "fetch_python_input", lambda *_args, **_kwargs: tmp_path / "input")
    monkeypatch.setattr(builder, "FMI_MINIZIP_READER_PATCH_SHA256", "unreviewed bytes")
    with pytest.raises(ValueError, match="minizip reader patch checksum mismatch"):
        builder.build_fmi_xml_extensions(tmp_path, tmp_path / "product", vendored)
    assert not (tmp_path / "product").exists()


def test_qt_product_selection_removes_unused_runtime_closure_and_updates_record(tmp_path):
    builder = load_tool("packaging/build_portable.py")
    app = tmp_path / "app"
    qt = app / "PySide6"
    retained = {f"Qt{name}{suffix}" for name in ("Core", "Gui", "Widgets", "Svg", "Test")
                for suffix in (".pyd", ".pyi")}
    retained.update(f"Qt6{name}.dll" for name in ("Core", "Gui", "Widgets", "Svg", "Test"))
    retained.update({"__init__.py", "pyside6.abi3.dll",
                     "plugins/platforms/qwindows.dll", "plugins/imageformats/qsvg.dll"})
    excluded = {"opengl32sw.dll", "Qt6Network.dll", "Qt6Xml.dll", "QtNetwork.pyd", "QtXml.pyi", "Qt6Qml.dll",
                "QtQuick.pyd", "pyside6qml.abi3.dll", "designer.exe", "rcc.exe",
                "qml/QtQuick/plugin.dll", "plugins/tls/qopensslbackend.dll", "resources/icudtl.dat",
                "plugins/generic/qtuiotouchplugin.dll", "plugins/platforminputcontexts/qtvirtualkeyboardplugin.dll",
                "plugins/imageformats/qpdf.dll"}
    for relative in retained | excluded:
        path = qt / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(relative.encode())
    metadata = app / "PySide6_Essentials-6.11.3.dist-info"
    metadata.mkdir()
    (metadata / "LICENSE.txt").write_text("unchanged upstream license")
    record = metadata / "RECORD"
    record.write_text("".join(f"PySide6/{relative},,\n" for relative in sorted(retained | excluded)))
    selection = builder.select_qt_product_payload(app)
    assert selection["removed_count"] == len(excluded)
    assert set(selection["removed_files"]) == {f"PySide6/{relative}" for relative in excluded}
    assert all((qt / relative).read_bytes() == relative.encode() for relative in retained)
    assert all(not (qt / relative).exists() for relative in excluded)
    assert set(record.read_text().splitlines()) == {f"PySide6/{relative},," for relative in retained}
    assert (metadata / "LICENSE.txt").read_text() == "unchanged upstream license"


@pytest.fixture
def math_native_overlay(tmp_path, monkeypatch):
    builder = load_tool("packaging/build_portable.py")
    overlay = tmp_path / "native-build"
    files = {"mini_racer.dll": b"reviewed native build", "icudtl.dat": b"reviewed ICU data",
             "licenses/LICENSE": b"Native upstream copyright and license"}
    identities = {}
    for name, data in files.items():
        path = overlay / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        identities[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    build = {"schema": "pyxcybsim.math-native-build.v1", "frontend": {"version": "0.14.1"},
             "v8": {"version": "fixture", "revision": "source-v8"},
             "icu": {"version": "fixture", "revision": "source-icu"},
             "artifacts": {name: identities[name] for name in ("mini_racer.dll", "icudtl.dat")},
             "license_files": {"licenses/LICENSE": identities["licenses/LICENSE"]}}
    provenance = overlay / "BUILD-PROVENANCE.json"
    provenance.write_text(json.dumps(build), encoding="utf-8")
    lock = tmp_path / "runtime-lock.json"
    lock.write_text(json.dumps({"schema": "pyxcybsim.math-native-runtime.v1", "v8": build["v8"],
        "icu": build["icu"], "build_provenance_sha256": builder.sha256(provenance), "files": identities}))
    monkeypatch.setattr(builder, "MATH_NATIVE_LOCK", lock)
    app = tmp_path / "app"
    (app / "py_mini_racer").mkdir(parents=True)
    for name in ("mini_racer.dll", "icudtl.dat"):
        (app / "py_mini_racer" / name).write_bytes(b"original frontend wheel native bytes")
    metadata = app / "mini_racer-0.14.1.dist-info"
    metadata.mkdir()
    (metadata / "METADATA").write_text("Name: mini-racer\nVersion: 0.14.1\n")
    (metadata / "RECORD").write_text("mini_racer-0.14.1.dist-info/RECORD,,\n")
    return builder, overlay, app


def test_native_overlay_keeps_complete_notices_and_truthful_record(math_native_overlay):
    builder, overlay, app = math_native_overlay
    # Another environment's hardlink must retain the original wheel bytes.
    original = app.parent / "shared-runtime.dll"
    os.link(app / "py_mini_racer/mini_racer.dll", original)
    receipt = builder.apply_math_native_overlay(overlay, app)
    assert original.read_bytes() == b"original frontend wheel native bytes"
    assert (app / "py_mini_racer/mini_racer.dll").read_bytes() == b"reviewed native build"
    assert (app / "py_mini_racer/licenses/LICENSE").read_bytes() == (overlay / "licenses/LICENSE").read_bytes()
    assert (app / "py_mini_racer/NATIVE-BUILD.json").read_bytes() == (overlay / "BUILD-PROVENANCE.json").read_bytes()
    with (app / "mini_racer-0.14.1.dist-info/RECORD").open(newline="") as stream:
        rows = {row[0]: row for row in csv.reader(stream)}
    for name, digest in receipt["files"].items():
        assert rows[name][1] == "sha256=" + base64.urlsafe_b64encode(bytes.fromhex(digest)).rstrip(b"=").decode()
        assert int(rows[name][2]) == (app / name).stat().st_size


@pytest.mark.parametrize("changed", ["mini_racer.dll", "licenses/LICENSE", "BUILD-PROVENANCE.json"])
def test_native_overlay_rejects_changed_inputs_before_mutating_frontend(math_native_overlay, changed):
    builder, overlay, app = math_native_overlay
    (overlay / changed).write_bytes(b"unreviewed input")
    with pytest.raises(ValueError, match="mismatch"):
        builder.apply_math_native_overlay(overlay, app)
    assert (app / "py_mini_racer/mini_racer.dll").read_bytes() == b"original frontend wheel native bytes"
    assert not (app / "py_mini_racer/licenses").exists()


@pytest.fixture
def freeze_tree(tmp_path, monkeypatch):
    tool = load_tool("tools/agent/freeze_portable_candidate.py")
    portable = tmp_path / "dist" / "portable"
    portable.mkdir(parents=True)
    (portable / "module.py").write_bytes(b"exact payload")
    (portable / "__pycache__").mkdir()
    (portable / "__pycache__" / "module.pyc").write_bytes(b"generated")
    source = {"head": "commit", "branch": "release", "status": ""}
    (portable / "BUILD-PROVENANCE.json").write_text(
        json.dumps({"source": source}), encoding="utf-8",
    )
    for name in ("packaging/build_portable.py", "pyproject.toml"):
        saved = tmp_path / name
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.touch()
    findings = dict(zip(("rev-parse", "branch", "status"), source.values(), strict=True))
    monkeypatch.setattr(tool, "git", lambda root, command, *args: findings[command])
    return tool, portable, tmp_path / "dist" / "candidate"


def test_freeze_preserves_exact_bytes_and_never_overwrites_receipts(tmp_path, freeze_tree):
    tool, portable, campaign = freeze_tree
    manifest = tool.freeze(tmp_path, portable, campaign, "explicit-candidate.zip")
    archive = campaign / "explicit-candidate.zip"
    with zipfile.ZipFile(archive) as payload:
        assert payload.namelist() == [
            "explicit-candidate/BUILD-PROVENANCE.json",
            "explicit-candidate/module.py",
        ]
        assert payload.read("explicit-candidate/module.py") == b"exact payload"
    assert tool.file_sha256(archive) == manifest["sha256"]
    assert (campaign / "expected_d1_sha256.txt").read_text().strip() == manifest["sha256"]
    with pytest.raises(FileExistsError, match="existing archive or receipt"):
        tool.freeze(tmp_path, portable, campaign, "different-candidate.zip")


def test_freeze_rejects_post_build_changes_without_partial_artifacts(tmp_path, freeze_tree):
    tool, portable, campaign = freeze_tree
    built = (portable / "BUILD-PROVENANCE.json").stat().st_mtime + 2
    os.utime(portable / "module.py", (built, built))
    with pytest.raises(ValueError, match="Post-build modification"):
        tool.freeze(tmp_path, portable, campaign, "explicit-candidate.zip")
    assert list(campaign.iterdir()) == []

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path
import stat
from types import SimpleNamespace
from zipfile import ZipFile, ZipInfo

import pytest

from tools.agent import build_lxml_native as native
from tools.agent._common import AgentToolError

pytestmark = pytest.mark.sandbox


def source_zip(path: Path, members: dict[str, bytes]) -> Path:
    with ZipFile(path, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return path


def test_source_pin_preserves_frontend_and_coherent_corrected_library_unit():
    assert native.FRONTEND == {
        "version": "6.1.3", "revision": "f9e4999ef79e1caa369f84cece0bdaf19a1ef550",
        "original_wheel_sha256": "3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c",
    }
    xml = next(source for source in native.SOURCES if source.name == "libxml2")
    assert xml.revision == "c8797dc3b7964fabdb94d0b3176afb461afbd40b"
    assert native.CORRECTIVE_COMMITS[3] == "b5c2d3582cf736e6d95278cde58863bd0d8e8ff4"
    assert {source.name: source.revision for source in native.SOURCES}["libxslt"] == "c0076eaa6e0d1f99e01107e8db225a308eb1e543"
    assert {source.name: source.revision for source in native.SOURCES}["zlib"] == "0089522e62e6b5d4950e62bd20f0cb06a9288413"
    assert {cve for patch in native.SECURITY_PATCHES for cve in patch["cves"]} == {
        "CVE-2025-10911", "CVE-2026-9947", "CVE-2026-11196", "CVE-2026-87636",
        "CVE-2026-125350", "CVE-2026-85091",
    }


@pytest.mark.parametrize("name", ["../escaped", "root/../../escaped", "C:/escaped", "root/dir:alias", "root/NUL", "root/alias.", "root/alias "])
def test_source_extraction_rejects_escape_before_writing(tmp_path, name):
    archive = source_zip(tmp_path / "source.zip", {name: b"source"})
    destination = tmp_path / "extracted"
    with pytest.raises(AgentToolError):
        native.extract_source(archive, destination)
    assert not destination.exists()
    assert not (tmp_path / "escaped").exists()


def test_source_extraction_rejects_windows_case_alias(tmp_path):
    archive = source_zip(tmp_path / "source.zip", {"root/A.c": b"one", "root/a.c": b"two"})
    with pytest.raises(AgentToolError, match="alias"):
        native.extract_source(archive, tmp_path / "extracted")


def test_source_extraction_rejects_link(tmp_path):
    path = tmp_path / "source.zip"
    with ZipFile(path, "w") as archive:
        item = ZipInfo("root/link")
        item.create_system = 3
        item.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(item, "../../outside")
    with pytest.raises(AgentToolError, match="nonregular"):
        native.extract_source(path, tmp_path / "extracted")


def test_source_extraction_preserves_source_and_notice_bytes(tmp_path):
    members = {"root/source.c": b"first\r\nsecond\n", "root/COPYING.LIB": b"notice\x00"}
    archive = source_zip(tmp_path / "source.zip", members)
    destination = tmp_path / "extracted"
    native.extract_source(archive, destination)
    assert (destination / "source.c").read_bytes() == members["root/source.c"]
    assert (destination / "COPYING.LIB").read_bytes() == members["root/COPYING.LIB"]


def test_source_hash_rejects_same_size_changed_input(tmp_path):
    path = tmp_path / "source"
    path.write_bytes(b"safe")
    pin = native.artifact(path)
    path.write_bytes(b"edit")
    with pytest.raises(AgentToolError, match="identity"):
        native.verify_file(path, pin)


def provenance():
    record = {"bytes": 7, "sha256": "a" * 64}
    return {"qualification_fixture": False, "frontend": native.FRONTEND, "components": {"libiconv": {"version": "1.17.1"}},
            "artifacts": {name: record for name in native.ARTIFACT_NAMES},
            "asset_files": deepcopy(native.ASSET_FILES),
            "license_files": {"licenses/GNU-libiconv-COPYING.LIB": record}}


def test_runtime_lock_rejects_fixture_and_third_extension():
    data = provenance()
    data["qualification_fixture"] = True
    with pytest.raises(AgentToolError, match="fixture"):
        native.runtime_lock(data, "b" * 64)
    data.pop("qualification_fixture")
    with pytest.raises(AgentToolError, match="explicitly false"):
        native.runtime_lock(data, "b" * 64)
    data["qualification_fixture"] = False
    data["artifacts"]["helper.pyd"] = {"bytes": 1, "sha256": "a" * 64}
    with pytest.raises(AgentToolError, match="two"):
        native.runtime_lock(data, "b" * 64)


def test_runtime_lock_binds_only_two_native_files_and_licenses():
    lock = native.runtime_lock(provenance(), "b" * 64)
    assert lock["schema"] == "pyxcybsim.lxml-native-runtime.v1"
    assert lock["build_provenance_sha256"] == "b" * 64
    assert set(lock["files"]) == {*native.ARTIFACT_NAMES, *native.ASSET_FILES, "licenses/GNU-libiconv-COPYING.LIB"}


@pytest.mark.parametrize("change", ["missing", "extra", "hash", "bytes"])
def test_runtime_lock_requires_only_the_exact_matching_header_asset(change):
    data = provenance()
    name = "includes/libxslt/xsltInternals.h"
    if change == "missing":
        data.pop("asset_files")
    elif change == "extra":
        data["asset_files"]["includes/other.h"] = {"bytes": 1, "sha256": "0" * 64}
    elif change == "hash":
        data["asset_files"][name]["sha256"] = "0" * 64
    else:
        data["asset_files"][name]["bytes"] += 1
    with pytest.raises(AgentToolError, match="exact matching"):
        native.runtime_lock(data, "b" * 64)


def test_runtime_lock_rejects_asset_and_license_collision():
    data = provenance()
    data["license_files"].update(deepcopy(native.ASSET_FILES))
    with pytest.raises(AgentToolError, match="overlap"):
        native.runtime_lock(data, "b" * 64)


def test_wheel_extraction_retains_only_selected_native_pair(tmp_path):
    wheel = source_zip(tmp_path / "result.whl", {
        "lxml/" + native.ARTIFACT_NAMES[0]: b"etree",
        "lxml/" + native.ARTIFACT_NAMES[1]: b"objectify",
        "lxml/builder.cp312-win_amd64.pyd": b"upstream helper",
    })
    assert native.wheel_extensions(wheel) == dict(zip(native.ARTIFACT_NAMES, (b"etree", b"objectify")))


def test_missing_or_self_declared_toolchain_cannot_start_build(tmp_path, monkeypatch):
    from tools.agent import provision_msvc_layout
    monkeypatch.setattr(provision_msvc_layout, "REGISTERED_MANIFEST_SHA256", None)
    path = tmp_path / "toolchain.json"
    path.write_text(json.dumps({"schema": "pyxcybsim.windows-native-toolchain.v1",
        "vendor_verification": {"status": "VERIFIED", "receipt_sha256": "a" * 64},
        "msvc_toolset_version": "14.40.33807"}), encoding="utf-8")
    with pytest.raises(AgentToolError, match="BLOCKED_NATIVE_INPUTS"):
        native.require_native_execution_inputs(None, None)
    with pytest.raises(AgentToolError, match="BLOCKED_NATIVE_ADAPTER"):
        native.require_native_execution_inputs(path, hashlib.sha256(path.read_bytes()).hexdigest())
    with pytest.raises(AgentToolError, match="SHA256"):
        native.require_native_execution_inputs(path, "0" * 64)


def test_build_cli_fails_closed_before_creating_cache(tmp_path, capsys):
    cache = tmp_path / "must-not-exist"
    assert native.main(["--phase", "build", "--cache", str(cache)]) == 2
    assert json.loads(capsys.readouterr().out)["native_tools_executed"] is False
    assert not cache.exists()


def test_declarative_recipe_cannot_be_mistaken_for_completed_build():
    recipe = native.build_recipe({"qualification_fixture": False, "source_archives": {}, "asset_files": deepcopy(native.ASSET_FILES)})
    assert recipe["state"] == "PREPARED_NATIVE_EXECUTION_BLOCKED"
    assert recipe["native_tools_executed"] is False
    assert recipe["output_contract"]["artifacts"] == list(native.ARTIFACT_NAMES)
    assert recipe["frontend_environment"]["STATICBUILD"] == "UNSET"
    assert recipe["schema"] == "pyxcybsim.lxml-native-build-recipe.v2"
    assert recipe["security_patches"] == list(native.SECURITY_PATCHES)
    assert recipe["asset_files"] == recipe["output_contract"]["asset_files"] == native.ASSET_FILES


def test_recipe_rejects_unidentified_header_asset():
    with pytest.raises(AgentToolError, match="exact corrected header"):
        native.build_recipe({"qualification_fixture": False, "source_archives": {}})


def test_changed_security_patch_is_rejected_before_creating_cache(tmp_path, monkeypatch):
    for record in native.SECURITY_PATCHES:
        source = native.ROOT / record["path"]
        target = tmp_path / record["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    target = tmp_path / native.SECURITY_PATCHES[0]["path"]
    data = target.read_bytes()
    target.write_bytes(bytes([data[0] ^ 1]) + data[1:])
    monkeypatch.setattr(native, "ROOT", tmp_path)
    monkeypatch.setattr(native, "SOURCES", ())
    cache = tmp_path / "must-not-be-created"
    with pytest.raises(AgentToolError, match="Input identity differs"):
        native.prepare_sources(cache, [])
    assert not cache.exists()


def test_security_preimage_and_postimage_guards_use_exact_bytes(tmp_path, monkeypatch):
    path = tmp_path / "library/source.c"
    path.parent.mkdir()
    before, after = b"inert before\n", b"inert after\n"
    monkeypatch.setattr(native, "SECURITY_SOURCE_FILES", {"library": {"source.c": {
        "before_sha256": hashlib.sha256(before).hexdigest(), "after_sha256": hashlib.sha256(after).hexdigest()}}})
    path.write_bytes(before)
    native.verify_security_sources(tmp_path, after=False)
    with pytest.raises(AgentToolError, match="postimage differs"):
        native.verify_security_sources(tmp_path, after=True)
    path.write_bytes(after)
    native.verify_security_sources(tmp_path, after=True)
    with pytest.raises(AgentToolError, match="preimage differs"):
        native.verify_security_sources(tmp_path, after=False)


def test_prepared_header_is_copied_exactly_and_never_overwritten(tmp_path, monkeypatch):
    name = "includes/libxslt/xsltInternals.h"
    source = tmp_path / "sources/libxslt/libxslt/xsltInternals.h"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"inert header fixture\n")
    expected = {name: native.artifact(source)}
    monkeypatch.setattr(native, "ASSET_FILES", expected)
    assert native.prepare_asset_files(tmp_path) == expected
    assert (tmp_path / "assets" / name).read_bytes() == source.read_bytes()
    with pytest.raises(FileExistsError):
        native.prepare_asset_files(tmp_path)


def test_mismatched_source_header_is_rejected_before_staging_asset(tmp_path):
    source = tmp_path / "sources/libxslt/libxslt/xsltInternals.h"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"wrong inert header\n")
    with pytest.raises(AgentToolError, match="header must match"):
        native.prepare_asset_files(tmp_path)
    assert not (tmp_path / "assets").exists()


def test_producer_project_view_records_only_crlf_transformation(tmp_path):
    names = ("MSVC16/libiconv_static/libiconv_static.vcxproj", "MSVC17/libiconv_dll/libiconv_dll.vcxproj",
             "MSVC17/libiconv_static/libiconv_static.vcxproj")
    for name in names:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"<Project>\r\n</Project>\r\n")
    untouched = tmp_path / "source.c"
    untouched.write_bytes(b"source\r\n")
    views = native.normalize_libiconv_projects(tmp_path)
    assert len(views) == 3
    assert all(view["raw_source"]["sha256"] != view["build_view"]["sha256"] for view in views)
    assert (tmp_path / names[0]).read_bytes() == b"<Project>\n</Project>\n"
    assert untouched.read_bytes() == b"source\r\n"


def dummy_toolchain(tmp_path):
    roots = {name: tmp_path / name for name in ("vs", "sdk", "python")}
    directories = {name: tmp_path / name for name in
        ("vc_tools", "vc_targets", "sdk_include", "sdk_lib", "sdk_bin", "python_include", "python_lib")}
    tools = {role: tmp_path / (role + ".exe") for role in ("msbuild", "cl", "lib", "link", "nmake", "python")}
    return {"roots": roots, "directories": directories, "tools": tools,
            "lock": {"msvc_toolset_version": "14.44.35207"}}


def test_native_plan_preserves_static_library_and_dynamic_crt_contract(tmp_path):
    toolchain = dummy_toolchain(tmp_path)
    steps = native.native_steps(tmp_path, toolchain)
    project = steps[0]["argv"]
    assert "/p:Platform=x64" in project
    assert "/p:WindowsTargetPlatformVersion=10.0.28000.0" in project
    assert "/p:UCRTContentRoot=" + str(toolchain["roots"]["sdk"]) + native.os.sep in project
    assert "/p:TargetUniversalCRTVersion=10.0.28000.0" in project
    assert "/p:ImportDirectoryBuildProps=false" in project
    assert all("cruntime=/MD" in step["argv"] for step in steps if step["name"].startswith("configure-"))
    assert "EXTRA_CFLAGS=/DLIBXML_STATIC" in next(step["argv"] for step in steps if step["name"] == "libxslt")
    assert not any("--fix" in step.get("argv", []) for step in steps)


def test_offline_build_environment_drops_credentials_and_proxy(tmp_path, monkeypatch):
    monkeypatch.setenv("SystemRoot", "C:/Windows")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture-secret")
    monkeypatch.setenv("HTTPS_PROXY", "https://fixture:secret@proxy.invalid")
    monkeypatch.setenv("STATICBUILD", "true")
    environment = native.build_environment(dummy_toolchain(tmp_path), tmp_path / "cache")
    assert "OPENAI_API_KEY" not in environment
    assert "HTTPS_PROXY" not in environment
    assert "STATICBUILD" not in environment
    assert environment["STATIC"] == "true"
    assert environment["STATIC_DEPS"] == "false"
    assert environment["PIP_NO_INDEX"] == "1"
    assert environment["USERPROFILE"].startswith(str(tmp_path))
    assert environment["LOCALAPPDATA"].startswith(environment["USERPROFILE"])


def test_c_only_plan_excludes_host_netfx_environment_and_registry_fallbacks(tmp_path, monkeypatch):
    monkeypatch.setenv("SystemRoot", "C:/Windows")
    names = ("DotNetSdk_IncludePath", "DotNetSdk_LibraryPath_x64", "NETFXKitsDir", "NETFXSDKDir")
    for name in names:
        monkeypatch.setenv(name, "Z:/unreviewed-host-sdk")
    toolchain = dummy_toolchain(tmp_path)
    environment = native.build_environment(toolchain, tmp_path / "cache")
    assert all(name not in environment for name in names)
    project = native.native_steps(tmp_path, toolchain)[0]["argv"]
    for name in names:
        assert [value for value in project if value.startswith("/p:" + name + "=")] == ["/p:" + name + "="]
    assert not any(value.startswith(("/p:IncludePath=", "/p:LibraryPath=")) for value in project)


def test_build_environment_owns_common_data_and_preserves_parent_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("SystemRoot", "D:/Windows")
    host_data = tmp_path / "unrelated-host-state"
    host_data.mkdir()
    sentinel = host_data / "sentinel.txt"
    sentinel.write_bytes(b"synthetic host state")
    for name in ("ProgramData", "ALLUSERSPROFILE", "PUBLIC"):
        monkeypatch.setenv(name, str(host_data))
    monkeypatch.setenv("SystemDrive", "Z:")
    before = dict(native.os.environ)
    cache = tmp_path / "cache"
    environment = native.build_environment(dummy_toolchain(tmp_path), cache)
    assert environment["SystemDrive"] == "D:"
    assert environment["ProgramData"] == environment["ALLUSERSPROFILE"] == str(cache / "build-program-data")
    assert environment["PUBLIC"] == str(cache / "build-public")
    assert all(Path(environment[name]).is_dir() for name in ("ProgramData", "ALLUSERSPROFILE", "PUBLIC"))
    assert all(Path(environment[name]).is_relative_to(cache) for name in ("ProgramData", "ALLUSERSPROFILE", "PUBLIC"))
    assert dict(native.os.environ) == before
    assert {path.name: path.read_bytes() for path in host_data.iterdir()} == {"sentinel.txt": b"synthetic host state"}


@pytest.mark.parametrize("system_root", ["", "Windows", "C:Windows", "//host/share/Windows"])
def test_build_environment_rejects_non_drive_absolute_system_root_before_writing(tmp_path, monkeypatch, system_root):
    monkeypatch.setenv("SystemRoot", system_root)
    cache = tmp_path / "cache"
    with pytest.raises(AgentToolError, match="absolute drive-based SystemRoot"):
        native.build_environment(dummy_toolchain(tmp_path), cache)
    assert not cache.exists()


def test_build_calls_shared_admission_even_with_a_self_declared_status(tmp_path, monkeypatch):
    from tools.agent import provision_msvc_layout as shared
    path = tmp_path / "toolchain.json"
    path.write_text('{"status":"VERIFIED"}', encoding="utf-8")
    seen = []

    def refuse(lock_path, digest):
        seen.append((lock_path, digest))
        raise AgentToolError("BLOCKED_NATIVE_ADMISSION: no independently verified inputs")

    monkeypatch.setattr(shared, "load_toolchain", refuse)
    with pytest.raises(AgentToolError, match="BLOCKED_NATIVE_ADAPTER.*BLOCKED_NATIVE_ADMISSION"):
        native.run_build(tmp_path, tmp_path / "out", "a" * 64, False, path,
                         native.sha256(path), tmp_path)
    assert seen == [(path, native.sha256(path))]
    assert not (tmp_path / "out").exists()
    assert not (tmp_path / "BUILD-STARTED.json").exists()


def inert_preparation(tmp_path, monkeypatch):
    monkeypatch.setattr(native, "SOURCES", ())
    monkeypatch.setattr(native, "SECURITY_PATCHES", ())
    monkeypatch.setattr(native, "SECURITY_SOURCE_FILES", {})
    monkeypatch.setattr(native, "ASSET_FILES", {})
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources/input.c").write_bytes(b"inert fixture\n")
    preparation = {"schema": "pyxcybsim.lxml-native-preparation.v2", "frontend": native.FRONTEND,
        "source_archives": {}, "qualification_fixture": False, "security_patches": [],
        "security_source_files": {}, "asset_files": {}, "source_inventory": native.tree_inventory(tmp_path / "sources")}
    manifest = tmp_path / "PREPARATION.json"
    manifest.write_text(json.dumps(preparation), encoding="utf-8")
    return manifest, preparation


def test_preparation_requires_reviewed_hash_and_every_source_byte(tmp_path, monkeypatch):
    manifest, expected = inert_preparation(tmp_path, monkeypatch)
    assert native.load_preparation(tmp_path, native.sha256(manifest), False) == expected
    with pytest.raises(AgentToolError, match="SHA256"):
        native.load_preparation(tmp_path, "0" * 64, False)
    (tmp_path / "sources/input.c").write_bytes(b"different fixture\n")
    with pytest.raises(AgentToolError, match="source bytes"):
        native.load_preparation(tmp_path, native.sha256(manifest), False)


def test_fixture_preparation_cannot_be_relabelled_as_production(tmp_path, monkeypatch):
    manifest, expected = inert_preparation(tmp_path, monkeypatch)
    expected["qualification_fixture"] = True
    manifest.write_text(json.dumps(expected), encoding="utf-8")
    with pytest.raises(AgentToolError, match="contract"):
        native.load_preparation(tmp_path, native.sha256(manifest), False)
    assert native.load_preparation(tmp_path, native.sha256(manifest), True)["qualification_fixture"] is True


def test_build_wheels_are_verified_without_dependency_resolution(tmp_path, monkeypatch):
    wheel = tmp_path / "inert.whl"
    wheel.write_bytes(b"inert wheel fixture")
    monkeypatch.setattr(native, "BUILD_WHEELS", {wheel.name: native.artifact(wheel)})
    assert native.checked_build_wheels(tmp_path) == [wheel]
    wheel.write_bytes(b"different wheel fixture")
    with pytest.raises(AgentToolError, match="identity"):
        native.checked_build_wheels(tmp_path)


def test_relative_build_wheels_become_repository_absolute_before_child_cwd_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(native, "ROOT", tmp_path)
    directory = tmp_path / "dist/build-wheels"
    directory.mkdir(parents=True)
    wheel = directory / "inert.whl"
    wheel.write_bytes(b"inert wheel fixture")
    monkeypatch.setattr(native, "BUILD_WHEELS", {wheel.name: native.artifact(wheel)})
    child_cwd = tmp_path / "dist/source-cache"
    child_cwd.mkdir()
    monkeypatch.chdir(child_cwd)
    selected = native.checked_build_wheels(Path("dist/build-wheels"))
    assert selected == [wheel] and all(path.is_absolute() for path in selected)


def test_build_path_rejects_dangling_reparse_ancestor_without_following_it(tmp_path, monkeypatch):
    monkeypatch.setattr(native, "ROOT", tmp_path)
    dangling = tmp_path / "dist/dangling"
    original = Path.lstat

    def simulated_reparse(path):
        if path == dangling:
            return SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400)
        return original(path)

    monkeypatch.setattr(Path, "lstat", simulated_reparse)
    with pytest.raises(AgentToolError, match="reparse"):
        native.owned_path(dangling / "output", exists=False)


def test_frontend_environment_uses_only_owned_libraries_and_static_macros(tmp_path, monkeypatch):
    monkeypatch.setenv("SystemRoot", "C:/Windows")
    monkeypatch.setenv("STATICBUILD", "true")
    monkeypatch.setenv("PYTHONPATH", "unrelated-personal-tree")
    python = tmp_path / "isolated/Scripts/python.exe"
    env = native.frontend_environment(dummy_toolchain(tmp_path), tmp_path / "cache", python)
    assert env["LXML_STATIC_CFLAGS"] == "/DLIBXML_STATIC /DLIBXSLT_STATIC /DLIBEXSLT_STATIC"
    assert "STATICBUILD" not in env and "PYTHONPATH" not in env
    assert env["PIP_NO_INDEX"] == "1" and env["PIP_NO_BUILD_ISOLATION"] == "1"
    assert env["PATH"].split(native.os.pathsep)[0] == str(python.parent)
    assert all(str(tmp_path / "cache") in item for item in env["LXML_STATIC_LIBRARY_DIRS"].split(native.os.pathsep))


def test_build_python_clone_uses_independent_files_and_allows_only_cache_bytecode(tmp_path, monkeypatch):
    monkeypatch.setattr(native, "ROOT", tmp_path)
    source = tmp_path / "dist/qualified-python"
    (source / "Lib/__pycache__").mkdir(parents=True)
    (source / "Lib/base.py").write_bytes(b"inert Python source")
    (source / "python312.dll").write_bytes(b"inert DLL")
    (source / "Lib/__pycache__/base.pyc").write_bytes(b"original bytecode fixture")
    clone = tmp_path / "dist/build-python-base"
    baseline = native.clone_build_python(source, clone)
    assert baseline["source_inventory"] == baseline["clone_inventory_before"]
    assert not native.os.path.samefile(source / "python312.dll", clone / "python312.dll")
    assert (clone / "python312.dll").stat().st_nlink == 1
    (clone / "Lib/__pycache__/base.pyc").write_bytes(b"regenerated bytecode fixture")
    (clone / "Lib/__pycache__/new.pyc").write_bytes(b"new bytecode fixture")
    result = native.validate_build_python_clone(clone, baseline)
    assert result["permitted_bytecode_changes"] == ["Lib/__pycache__/base.pyc", "Lib/__pycache__/new.pyc"]
    assert native.tree_inventory(source) == baseline["source_inventory"]
    assert (source / "Lib/__pycache__/base.pyc").read_bytes() == b"original bytecode fixture"


@pytest.mark.parametrize("name", ["Lib/base.py", "python312.dll", "Lib/base.pyc"])
def test_python_clone_rejects_source_binary_or_non_cache_bytecode_changes(tmp_path, monkeypatch, name):
    monkeypatch.setattr(native, "ROOT", tmp_path)
    source = tmp_path / "dist/qualified-python"
    (source / "Lib").mkdir(parents=True)
    (source / "Lib/base.py").write_bytes(b"inert source")
    (source / "python312.dll").write_bytes(b"inert DLL")
    clone = tmp_path / "dist/build-python-base"
    baseline = native.clone_build_python(source, clone)
    (clone / name).write_bytes(b"unapproved modification fixture")
    with pytest.raises(AgentToolError, match="permitted"):
        native.validate_build_python_clone(clone, baseline)
    assert native.tree_inventory(source) == baseline["source_inventory"]


def test_build_revalidates_full_shared_toolchain_before_export_without_running_native_code(tmp_path, monkeypatch):
    monkeypatch.setattr(native, "ROOT", tmp_path)
    monkeypatch.setenv("SystemRoot", "C:/Windows")
    cache = tmp_path / "dist/cache"
    cache.mkdir(parents=True)
    (cache / "PREPARATION.json").write_text("{}", encoding="utf-8")
    python_root = tmp_path / "dist/qualified-python"
    for directory in (python_root / "include", python_root / "libs", python_root / "Lib"):
        directory.mkdir(parents=True, exist_ok=True)
    (python_root / "python.exe").write_bytes(b"inert Python executable fixture")
    (python_root / "include/Python.h").write_bytes(b"inert header")
    (python_root / "libs/python312.lib").write_bytes(b"inert library")
    toolchain = dummy_toolchain(tmp_path)
    toolchain["roots"]["python"] = python_root
    toolchain["tools"]["python"] = python_root / "python.exe"
    toolchain["directories"]["python_include"] = python_root / "include"
    toolchain["directories"]["python_lib"] = python_root / "libs"
    for role, path in toolchain["tools"].items():
        if role != "python":
            path.write_bytes(b"inert native tool fixture")
    lock = tmp_path / "dist/lock.json"
    lock.write_text("{}", encoding="utf-8")
    events, commands = [], []

    def admission(path, digest):
        assert (path, digest) == (lock, native.sha256(lock))
        events.append("full_shared_admission")
        return toolchain

    def no_native_execution(command, **kwargs):
        commands.append(command)
        kwargs["log_path"].write_text("inert unit log", encoding="utf-8")
        if "build" in command:
            output = Path(command[-1])
            output.mkdir()
            (output / "lxml-6.1.3-cp312-cp312-win_amd64.whl").write_bytes(b"inert wheel fixture")
        return SimpleNamespace(returncode=0)

    def export(*args):
        events.append("export")
        assert events == ["full_shared_admission", "full_shared_admission", "export"]
        assert args[4]["python_base_clone"]["non_bytecode_files_unchanged"] is True
        return {"unit_fixture": True}

    monkeypatch.setattr(native, "require_native_execution_inputs", admission)
    monkeypatch.setattr(native, "load_preparation", lambda *args: {"qualification_fixture": False})
    monkeypatch.setattr(native, "checked_build_wheels", lambda *args: [])
    monkeypatch.setattr(native, "native_steps", lambda *args: [])
    monkeypatch.setattr(native, "static_libraries", lambda *args: {})
    monkeypatch.setattr(native, "make_log_path", lambda root, label: cache / (label + ".log"))
    monkeypatch.setattr(native, "run_monitored", no_native_execution)
    monkeypatch.setattr(native, "export_build", export)
    assert native.run_build(cache, tmp_path / "dist/output", "a" * 64, False,
                            lock, native.sha256(lock), tmp_path)["unit_fixture"] is True
    assert len(commands) == 5 and all(command[1:3] == ["-I", "-B"] for command in commands)
    assert commands[0][0] == str(cache / "build-python-base/python.exe")
    assert commands[3][-1] == str(cache / "build-python-base")


def test_export_preserves_pair_asset_notices_and_never_admits_fixture(tmp_path, monkeypatch):
    monkeypatch.setattr(native, "ROOT", tmp_path)
    monkeypatch.setattr(native, "SECURITY_SOURCE_FILES", {})
    cache = tmp_path / "dist/cache"
    for component in ("lxml", "libxml2", "libxslt", "libiconv", "zlib"):
        (cache / "sources" / component).mkdir(parents=True)
        (cache / "sources" / component / "COPYING.LIB").write_bytes(b"inert license fixture")
    name = "includes/libxslt/xsltInternals.h"
    asset = cache / "assets" / name
    asset.parent.mkdir(parents=True)
    asset.write_bytes(b"inert exact header")
    monkeypatch.setattr(native, "ASSET_FILES", {name: native.artifact(asset)})
    (cache / "PREPARATION.json").write_text("{}", encoding="utf-8")
    wheel = source_zip(tmp_path / "result.whl", {
        "lxml/" + native.ARTIFACT_NAMES[0]: b"inert etree",
        "lxml/" + native.ARTIFACT_NAMES[1]: b"inert objectify",
        "lxml/builder.cp312-win_amd64.pyd": b"must remain upstream, never exported",
    })
    preparation = {"qualification_fixture": True, "source_inventory": native.tree_inventory(cache / "sources")}
    output = tmp_path / "dist/fixture"
    record = native.export_build(cache, output, wheel, preparation, {}, [], {})
    assert record["qualification_fixture"] is True and record["runtime_qualified"] is False
    assert {p.name for p in output.glob("*.pyd")} == set(native.ARTIFACT_NAMES)
    assert (output / name).read_bytes() == asset.read_bytes()
    assert (output / "licenses/libiconv/COPYING.LIB").read_bytes() == b"inert license fixture"
    assert not (output / "RUNTIME-LOCK.json").exists()
    with pytest.raises(AgentToolError, match="fresh output"):
        native.export_build(cache, output, wheel, preparation, {}, [], {})

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import stat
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
    assert set(lock["files"]) == {*native.ARTIFACT_NAMES, "licenses/GNU-libiconv-COPYING.LIB"}


def test_wheel_extraction_retains_only_selected_native_pair(tmp_path):
    wheel = source_zip(tmp_path / "result.whl", {
        "lxml/" + native.ARTIFACT_NAMES[0]: b"etree",
        "lxml/" + native.ARTIFACT_NAMES[1]: b"objectify",
        "lxml/builder.cp312-win_amd64.pyd": b"upstream helper",
    })
    assert native.wheel_extensions(wheel) == dict(zip(native.ARTIFACT_NAMES, (b"etree", b"objectify")))


def test_missing_or_self_declared_toolchain_cannot_start_build(tmp_path):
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
    recipe = native.build_recipe({"qualification_fixture": False, "source_archives": {}})
    assert recipe["state"] == "PREPARED_NATIVE_EXECUTION_BLOCKED"
    assert recipe["native_tools_executed"] is False
    assert recipe["output_contract"]["artifacts"] == list(native.ARTIFACT_NAMES)
    assert recipe["frontend_environment"]["STATICBUILD"] == "UNSET"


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
    steps = native.native_steps(tmp_path, dummy_toolchain(tmp_path))
    project = steps[0]["argv"]
    assert "/p:Platform=x64" in project
    assert "/p:WindowsTargetPlatformVersion=10.0.28000.0" in project
    assert "/p:ImportDirectoryBuildProps=false" in project
    assert all("cruntime=/MD" in step["argv"] for step in steps if step["name"].startswith("configure-"))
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

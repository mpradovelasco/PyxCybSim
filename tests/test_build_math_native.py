"""Offline checks for the fixed-input Windows native build preparation."""
import json
from zipfile import ZipFile

import pytest

from tools.agent._common import AgentToolError
from tools.agent.build_math_native import (
    Builder, checked_input, collect_license_files, extract_sdk,
    parse_pdb_contributions, sha256, verify_sdk,
    source_sync_command, V8_REVISION, ICU_REVISION,
    isolated_vcvars_script,
    verify_os_runtime_copies,
)

pytestmark = pytest.mark.sandbox


def test_native_prerequisites_never_discover_or_execute_the_host_compiler(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native

    def unexpected(*args, **kwargs):
        pytest.fail("An unqualified native prerequisite must not execute a tool")

    monkeypatch.setattr(native, "capture", unexpected)
    builder = Builder(tmp_path / "cache", tmp_path / "overlay", 2)
    monkeypatch.setattr(builder, "step", unexpected)
    with pytest.raises(AgentToolError, match="qualified isolated MSVC"):
        builder.prerequisites()


def test_math_builder_does_not_admit_a_self_declared_verified_toolchain(tmp_path, monkeypatch):
    from tools.agent import provision_msvc_layout
    monkeypatch.setattr(provision_msvc_layout, "REGISTERED_MANIFEST_SHA256", None)
    lock = tmp_path / "toolchain.json"
    lock.write_text(json.dumps({"status": "VERIFIED", "msvc_toolset_version": "14.44.35207"}))
    builder = Builder(tmp_path / "cache", tmp_path / "overlay", 2,
                      toolchain_lock=lock, toolchain_lock_sha256=sha256(lock))
    with pytest.raises(AgentToolError, match="BLOCKED"):
        builder.prerequisites()


def test_standalone_export_cannot_trust_an_unqualified_saved_build_state(tmp_path, monkeypatch):
    builder = Builder(tmp_path / "cache", tmp_path / "overlay", 2)
    builder.state["completed_steps"] = ["ninja"]
    monkeypatch.setattr(builder, "verify_sources", lambda: pytest.fail("Admission must precede source/export work"))
    with pytest.raises(AgentToolError, match="qualified isolated MSVC"):
        builder.export()
    assert not builder.output.exists()


def test_actual_build_local_sdk_is_rechecked_against_its_packages(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    builder = Builder(tmp_path / "cache", tmp_path / "overlay", 2)
    package = builder.cache / "inputs/sdk.nupkg"
    package.parent.mkdir()
    with ZipFile(package, "w") as archive:
        archive.writestr("c/Include/10.0.28000.0/um/Windows.h", b"inert approved SDK header")
    monkeypatch.setattr(native, "INPUTS", {package.name: {"sha256": sha256(package)}})
    sdk = builder.workspace / "sdk"
    extract_sdk([package], sdk)
    description = builder.cache / "description"
    description.mkdir()
    records = description / "SDK-FILE-IDENTITIES.json"
    records.write_text(json.dumps(verify_sdk([package], sdk)))
    builder.state.update(sdk_inventory_sha256=sha256(records), debugger_files={})
    builder.verify_build_local_sdk()
    (sdk / "Include/10.0.28000.0/um/Windows.h").write_bytes(b"changed build-local header")
    with pytest.raises(AgentToolError, match="SHA-256 mismatch"):
        builder.verify_build_local_sdk()


def test_math_builder_preserves_the_prior_compiler_cache(tmp_path):
    cache = tmp_path / "cache"
    builder = Builder(cache, tmp_path / "overlay", 2)
    builder.state["configuration"]["adapter_revision"] = 1
    builder.save()
    before = (cache / "BUILD-STATE.json").read_bytes()
    with pytest.raises(AgentToolError, match="configuration changed"):
        Builder(cache, tmp_path / "overlay", 2)
    assert (cache / "BUILD-STATE.json").read_bytes() == before


def test_isolated_vcvars_uses_exact_target_and_sdk_without_host_discovery():
    script = isolated_vcvars_script("14.44.35207")
    assert 'if not "%~2"=="10.0.28000.0" exit /b 2' in script
    assert 'if "%_PYX_NATIVE_CPU%"=="" exit /b 3' in script
    assert "Hostx64\\%_PYX_NATIVE_CPU%" in script
    assert "vswhere" not in script and "VsDevCmd" not in script
    assert 'set "INCLUDE=%VCToolsInstallDir%include;' in script
    assert 'set "LIB=%VCToolsInstallDir%lib\\%_PYX_NATIVE_CPU%;' in script
    with pytest.raises(AgentToolError, match="qualified 14.44 selector"):
        isolated_vcvars_script("14.40.33807")


def test_math_build_environment_drops_host_compiler_options_credentials_and_proxy(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "inert-fixture-secret")
    monkeypatch.setenv("HTTPS_PROXY", "https://fixture.invalid")
    monkeypatch.setenv("CL", "/Iunqualified-header")
    monkeypatch.setenv("LIB", "unqualified-libraries")
    monkeypatch.setenv("INCLUDE", "unqualified-headers")
    monkeypatch.setenv("PATH", "unqualified-host-compiler")
    import tools.agent.build_math_native as native
    monkeypatch.setattr(native.shutil, "which", lambda name: str(tmp_path / "git/bin/git.exe"))
    environment = Builder(tmp_path / "cache", tmp_path / "overlay", 2).environment()
    assert not {"OPENAI_API_KEY", "HTTPS_PROXY", "CL", "LIB", "INCLUDE"} & environment.keys()
    assert "unqualified-host-compiler" not in environment["PATH"]
    assert environment["PYTHONNOUSERSITE"] == "1"
    assert environment["USERPROFILE"].startswith(str(tmp_path))


def test_os_build_runtime_copies_are_exact_and_do_not_claim_x86_loaded(tmp_path):
    import tools.agent.build_math_native as native
    path = tmp_path / "msvcp140.dll"
    path.write_bytes(b"ordinary inert x64 input")
    records = {"x64/msvcp140.dll": native.artifact(path),
               "x86/msvcp140.dll": {"file": path.name, "bytes": 1, "sha256": "0" * 64}}
    assert verify_os_runtime_copies(records, tmp_path) == {path.name: native.artifact(path)}
    path.write_bytes(b"changed copy")
    with pytest.raises(AgentToolError, match="differs from the declared build input"):
        verify_os_runtime_copies(records, tmp_path)


def test_fresh_sync_pins_the_primary_icu_dependency_without_a_shadow_checkout(tmp_path):
    command = source_sync_command(tmp_path / "depot_tools")
    revision_values = [command[index + 1] for index, option in enumerate(command) if option == "--revision"]
    assert revision_values == ["v8@" + V8_REVISION, "v8/third_party/icu@" + ICU_REVISION]
    assert command[-3:] == ["--no-history", "--shallow", "--jobs=2"]


def test_split_sdk_packages_form_a_usable_windows_sdk_layout(tmp_path):
    headers = tmp_path / "sdk-cpp.nupkg"
    libraries = tmp_path / "sdk-cpp-x64.nupkg"
    with ZipFile(headers, "w") as archive:
        archive.writestr("c/Include/10.0.28000.0/um/Windows.h", b"header")
        archive.writestr("c/bin/10.0.28000.0/x64/rc.exe", b"resource compiler")
        archive.writestr("build/native/sdk.props", b"NuGet metadata")
    with ZipFile(libraries, "w") as archive:
        archive.writestr("c/um/x64/kernel32.Lib", b"import library")
        archive.writestr("c/ucrt/x64/ucrt.lib", b"C runtime import library")

    sdk = tmp_path / "sdk"
    assert extract_sdk([headers, libraries], sdk) == 4
    assert (sdk / "Include/10.0.28000.0/um/Windows.h").read_bytes() == b"header"
    assert (sdk / "Lib/10.0.28000.0/um/x64/kernel32.Lib").read_bytes() == b"import library"
    assert (sdk / "Lib/10.0.28000.0/ucrt/x64/ucrt.lib").read_bytes() == b"C runtime import library"
    assert not (sdk / "build").exists()


def test_existing_cache_must_match_the_pinned_input(tmp_path):
    cached = tmp_path / "native-input"
    cached.write_bytes(b"verified source")
    expected = sha256(cached)
    assert checked_input(cached, expected) == cached
    cached.write_bytes(b"different source")
    with pytest.raises(AgentToolError, match="SHA-256 mismatch"):
        checked_input(cached, expected)


def test_sdk_merge_does_not_replace_a_conflicting_library(tmp_path):
    package = tmp_path / "sdk.nupkg"
    with ZipFile(package, "w") as archive:
        archive.writestr("c/um/x64/kernel32.Lib", b"new library")
    sdk = tmp_path / "sdk"
    library = sdk / "Lib/10.0.28000.0/um/x64/kernel32.Lib"
    library.parent.mkdir(parents=True)
    library.write_bytes(b"existing library")
    with pytest.raises(AgentToolError, match="Conflicting SDK files"):
        extract_sdk([package], sdk)
    assert library.read_bytes() == b"existing library"


def test_reused_sdk_is_checked_against_its_package_bytes(tmp_path):
    package = tmp_path / "sdk.nupkg"
    with ZipFile(package, "w") as archive:
        archive.writestr("c/Include/10.0.28000.0/um/Windows.h", b"pinned header")
    sdk = tmp_path / "sdk"
    extract_sdk([package], sdk)
    assert len(verify_sdk([package], sdk)) == 1
    (sdk / "Include/10.0.28000.0/um/Windows.h").write_bytes(b"edited header")
    with pytest.raises(AgentToolError, match="SHA-256 mismatch"):
        verify_sdk([package], sdk)


def test_license_closure_follows_vendor_ancestry_and_declared_cross_directory_license(tmp_path):
    vendor = tmp_path / "third_party/rust/vendor/example/src"
    vendor.mkdir(parents=True)
    (vendor / "lib.rs").write_text("pub fn example() {}")
    (vendor.parent / "LICENSE-MIT").write_text("MIT text")
    declaration = tmp_path / "third_party/rust/example/v1"
    declaration.mkdir(parents=True)
    (declaration / "README.chromium").write_text("License File: //third_party/shared/COPYING\n")
    shared = tmp_path / "third_party/shared"
    shared.mkdir()
    (shared / "COPYING").write_text("Declared license text")
    unused = tmp_path / "third_party/unused"
    unused.mkdir()
    (unused / "LICENSE").write_text("Unused license")
    records = collect_license_files(tmp_path, {"//third_party/rust/example/v1:lib": {
        "sources": ["//third_party/rust/vendor/example/src/lib.rs"]}})
    assert "third_party/rust/vendor/example/LICENSE-MIT" in records
    assert "third_party/rust/example/v1/README.chromium" in records
    assert "third_party/shared/COPYING" in records
    assert "third_party/unused/LICENSE" not in records


def test_pdb_modules_are_separate_from_positive_final_section_contributions():
    text = """Mod 0000 | `producer\\one.obj`:
Obj: `C:\\VS\\libcmt.lib`:
SC[.text] | mod = 0, 0001:0000, size = 0, data crc = 0,
Mod 0001 | `producer\\two.obj`:
Obj: `C:\\SDK\\libucrt.lib`:
Section Contributions
SC[.text] | mod = 0, 0001:0010, size = 0, data crc = 0,
SC[.text] | mod = 1, 0001:0020, size = 42, data crc = 0,
SC[.debug] | mod = 0, 0002:0000, size = 88, data crc = 0,
"""
    modules = parse_pdb_contributions(text)
    assert modules[0]["member"] == "one.obj"
    assert modules[0]["contributions"] == []
    assert modules[1]["object_or_library"] == "C:\\SDK\\libucrt.lib"
    assert modules[1]["contributions"] == [{"section_name": ".text", "section_index": 1,
                                              "offset": 20, "reported_bytes": 42}]


def test_export_recovers_the_visual_studio_installation_used_by_the_cached_build(tmp_path):
    cache, output = tmp_path / "cache", tmp_path / "overlay"
    vs = tmp_path / "recorded-vs"
    vs.mkdir()
    builder = Builder(cache, output, 2, vs)
    builder.state["visual_studio"] = str(vs)
    builder.state["completed_steps"] = ["ninja"]
    builder.save()
    recovered = Builder(cache, output, 2)
    assert recovered.vs == vs
    assert recovered.environment()["vs2022_install"] == str(vs)
    other = tmp_path / "other-vs"
    other.mkdir()
    with pytest.raises(AgentToolError, match="recorded by the build"):
        Builder(cache, output, 2, other)


def test_gn_inventory_checks_a_rust_source_outside_git_before_export(tmp_path):
    builder = Builder(tmp_path / "cache", tmp_path / "overlay", 2)
    source = builder.workspace / "v8/third_party/rust-toolchain/library/core/lib.rs"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"exact std source")
    records = {"//third_party/rust-toolchain/library/core/lib.rs": {
        "file": "lib.rs", "bytes": source.stat().st_size, "sha256": sha256(source)}}
    inventory = builder.cache / "description/GN-SOURCE-IDENTITIES.json"
    inventory.parent.mkdir()
    inventory.write_text(json.dumps(records), encoding="utf-8")
    builder.state["source_inventory_sha256"] = sha256(inventory)
    builder.verify_source_inventory()
    source.write_bytes(b"edited std source")
    with pytest.raises(AgentToolError, match="SHA-256 mismatch"):
        builder.verify_source_inventory()


def test_original_frontend_cache_transition_requires_a_saved_failed_ninja(tmp_path):
    cache = tmp_path / "cache"
    builder = Builder(cache, tmp_path / "overlay", 2)
    builder.state["configuration"].pop("frontend_patch_sha256")
    builder.state["completed_steps"] = ["frontend", "gn"]
    builder.save()
    with pytest.raises(AgentToolError, match="configuration changed"):
        Builder(cache, tmp_path / "overlay", 2)


def test_failed_original_frontend_transition_preserves_source_bytes_and_core_cache(tmp_path):
    cache = tmp_path / "cache"
    builder = Builder(cache, tmp_path / "overlay", 2)
    source = builder.workspace / "original-source.cc"
    source.write_bytes(b"original source still verified before any adaptation")
    builder.state["configuration"].pop("frontend_patch_sha256")
    builder.state["completed_steps"] = ["frontend", "gn"]
    builder.state["logs"] = [{"step": "ninja", "exit_code": 1, "log": "notes/original-failure.log"}]
    builder.save()
    transitioned = Builder(cache, tmp_path / "overlay", 2)
    assert source.read_bytes() == b"original source still verified before any adaptation"
    assert transitioned.state["completed_steps"] == ["frontend"]
    transition = transitioned.state["frontend_cache_transition"]
    assert transition["failed_ninja_log"] == "notes/original-failure.log"
    assert transition["invalidated_steps"] == ["frontend-derived-file-verification", "gn", "ninja"]

"""Offline checks for the fixed-input Windows native build preparation."""
import json
import hashlib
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


def test_direct_bootstrap_preserves_manifests_and_all_sync_hooks(tmp_path):
    import tools.agent.build_math_native as native
    depot = tmp_path / "depot_tools"
    commands = native.depot_bootstrap_commands(depot)
    assert [name for name, _ in commands] == [
        "depot_python_ensure", "depot_python_postprocess", "depot_tools_ensure"]
    assert commands[0][1][0] == commands[2][1][0] == depot / ".cipd_client.exe"
    assert depot / "bootstrap/manifest.txt" in commands[0][1]
    assert depot / "cipd_manifest.txt" in commands[2][1]
    assert commands[1][1] == [native.depot_python(depot), "-B", depot / "bootstrap/bootstrap.py",
                             "--bootstrap-name", native.DEPOT_BOOTSTRAP_NAME]
    sync = source_sync_command(depot)
    assert sync[:3] == [native.depot_python(depot), "-B", depot / "gclient.py"]
    assert not {"--nohooks", "--noprehooks", "--no-bootstrap"}.intersection(map(str, sync))
    assert not any(str(item).lower().endswith((".bat", ".ps1")) for _, command in commands for item in command)


def test_derived_entrypoints_cover_explicit_bat_paths_without_bootstrap_fallback():
    import tools.agent.build_math_native as native
    bridges = native.depot_bridge_bytes()
    assert set(bridges) == {"cipd.bat", "vpython3.bat", "gclient.bat"}
    for data in bridges.values():
        lowered = data.decode("ascii").lower()
        assert "if not exist" in lowered and "exit /b 2" in lowered
        assert not any(word in lowered for word in (
            "powershell", "zone.identifier", "clean_bootstrap", "cipd_bin_setup",
            "update_depot_tools", "selfupdate", ".ps1"))
    assert b'"%~dp0.cipd_client.exe" %*' in bridges["cipd.bat"]
    assert b'"%~dp0.cipd_bin\\vpython3.exe" %*' in bridges["vpython3.bat"]
    assert b' -B "%~dp0gclient.py" %*' in bridges["gclient.bat"]
    assert bridges["cipd.bat"].count(b"goto :RUN") == 4


def test_native_client_copy_is_byte_identical_and_never_rewrites_source(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    source, target = tmp_path / "original.exe", tmp_path / ".cipd_client.exe"
    source.write_bytes(b"ordinary inert client fixture, not executable")
    before = source.read_bytes()
    monkeypatch.setattr(native, "DEPOT_CIPD_SHA256", sha256(source))
    observed = []
    monkeypatch.setattr(native, "assert_no_zone_identifier", lambda path: observed.append(path))
    record = native.copy_native_cipd(source, target)
    assert source.read_bytes() == target.read_bytes() == before
    assert source != target and target.stat().st_nlink == 1
    assert record["copy"]["sha256"] == sha256(source)
    assert observed == [source, target, source]
    target.write_bytes(b"ordinary changed bytes")
    with pytest.raises(AgentToolError, match="SHA-256"):
        native.copy_native_cipd(source, target)
    assert source.read_bytes() == before and target.read_bytes() == b"ordinary changed bytes"


def test_present_zone_observation_stops_before_copy_without_metadata_changes(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    source, target = tmp_path / "source.exe", tmp_path / "target.exe"
    source.write_bytes(b"ordinary inert data")
    def recorded_present(_path):
        raise AgentToolError("Native bootstrap input has Zone.Identifier; preserve it and stop")
    monkeypatch.setattr(native, "assert_no_zone_identifier", recorded_present)
    with pytest.raises(AgentToolError, match="Zone.Identifier"):
        native.copy_native_cipd(source, target)
    assert not target.exists() and source.read_bytes() == b"ordinary inert data"


def inert_depot_builder(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    source = tmp_path / "inert-client.exe"
    source.write_bytes(b"ordinary inert native client fixture")
    monkeypatch.setattr(native, "DEPOT_CIPD_SHA256", sha256(source))
    builder = Builder(tmp_path / "cache", tmp_path / "out", 2, cipd_client_source=source)
    depot = builder.workspace / "depot_tools"
    depot.mkdir()
    inputs = {name: ("ordinary fixed source " + name).encode() for name in native.DEPOT_BOOTSTRAP_SOURCE_HASHES}
    inputs["cipd_client_version"] = (native.DEPOT_CIPD_VERSION + "\n").encode()
    inputs["cipd_client_version.digests"] = ("windows-amd64 sha256 " + sha256(source) + "\n").encode()
    originals = {name: ("ordinary original wrapper " + name).encode() for name in native.DEPOT_BRIDGE_PREIMAGES}
    for name, data in (inputs | originals).items():
        path = depot / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    monkeypatch.setattr(native, "DEPOT_BOOTSTRAP_SOURCE_HASHES", {
        name: hashlib.sha256(data).hexdigest() for name, data in inputs.items()})
    monkeypatch.setattr(native, "DEPOT_BRIDGE_PREIMAGES", {
        name: hashlib.sha256(data).hexdigest() for name, data in originals.items()})
    monkeypatch.setattr(native, "assert_no_zone_identifier", lambda path: None)
    monkeypatch.setattr(builder, "environment", lambda: {})
    def metadata_only(command, *args):
        if command[1:3] == ["rev-parse", "HEAD"]:
            return native.DEPOT_REVISION
        if command[1:3] == ["diff", "--name-only"]:
            return "\n".join(name for name, data in originals.items() if (depot / name).read_bytes() != data)
        assert command[1:3] == ["diff", "--binary"]
        return "ordinary fixed patch fixture; no command executed"
    monkeypatch.setattr(native, "capture", metadata_only)
    return builder, depot, originals


def test_depot_derivation_preserves_exact_before_after_and_rejects_tampering(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    builder, depot, originals = inert_depot_builder(tmp_path, monkeypatch)
    builder.prepare_depot_adapter()
    for name, before in originals.items():
        assert (builder.cache / "description" / ("DEPOT-ORIGINAL-" + name)).read_bytes() == before
        assert (depot / name).read_bytes() == native.depot_bridge_bytes()[name]
    assert (builder.cache / "description/DEPOT-ENTRYPOINTS.patch").is_file()
    assert not (depot / ".versions").exists()  # No synthetic CIPD bootstrap stamps.
    builder.verify_depot_adapter()
    (depot / "cipd.bat").write_bytes(b"ordinary changed wrapper")
    with pytest.raises(AgentToolError, match="entry point changed"):
        builder.verify_depot_adapter()


def test_bootstrap_refuses_old_installations_instead_of_allowing_cleanup(tmp_path, monkeypatch):
    builder, depot, originals = inert_depot_builder(tmp_path, monkeypatch)
    old = depot / "bootstrap-ordinary_old_bin"
    old.mkdir()
    (old / "retained.txt").write_text("preserve")
    with pytest.raises(AgentToolError, match="Preserve existing"):
        builder.prepare_depot_adapter()
    assert (old / "retained.txt").read_text() == "preserve"
    assert all((depot / name).read_bytes() == data for name, data in originals.items())


def test_bootstrap_rejects_unreviewed_tracked_delta_before_derivation(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    builder, depot, originals = inert_depot_builder(tmp_path, monkeypatch)
    monkeypatch.setattr(native, "capture", lambda command, *args:
                        native.DEPOT_REVISION if command[1] == "rev-parse" else "unreviewed.py")
    with pytest.raises(AgentToolError, match="Unexpected tracked"):
        builder.prepare_depot_adapter()
    assert all((depot / name).read_bytes() == data for name, data in originals.items())


def test_bootstrap_plan_runs_only_direct_commands_and_records_generated_python(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    builder, depot, _ = inert_depot_builder(tmp_path, monkeypatch)
    template = depot / "bootstrap/python3.bat"
    template.write_text("ordinary inert generated Python wrapper fixture\n")
    calls = []
    def fake_step(name, command, *args, **kwargs):
        calls.append((name, command))
        assert all(not str(arg).lower().endswith((".bat", ".ps1")) for arg in command)
        if name == "depot_python_ensure":
            python = native.depot_python(depot)
            python.parent.mkdir(parents=True)
            python.write_bytes(b"ordinary inert bundled Python fixture")
        elif name == "depot_python_postprocess":
            (depot / "python3.bat").write_bytes(template.read_bytes())
            (depot / "python3_bin_reldir.txt").write_text(
                str(native.Path(native.DEPOT_BOOTSTRAP_NAME) / "python3/bin"))
        elif name == "depot_tools_ensure":
            target = depot / ".cipd_bin/vpython3.exe"
            target.parent.mkdir()
            target.write_bytes(b"ordinary inert vpython fixture")
    monkeypatch.setattr(builder, "step", fake_step)
    builder.bootstrap_depot()
    assert calls == native.depot_bootstrap_commands(depot)
    assert "bootstrap" in builder.state["completed_steps"]
    assert len(builder.state["depot_bootstrap_tools"]) == 2
    assert (builder.cache / "description/DEPOT-BOOTSTRAP.json").is_file()
    (depot / "python3.bat").write_text("ordinary changed wrapper")
    with pytest.raises(AgentToolError, match="Generated Python entry point"):
        builder.verify_depot_adapter()


def test_final_source_check_rejects_any_fourth_depot_modification(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    builder, depot, _ = inert_depot_builder(tmp_path, monkeypatch)
    builder.prepare_depot_adapter()
    monkeypatch.setattr(native, "SOURCE_REVISIONS", {"depot_tools": native.DEPOT_REVISION})
    def metadata_only(command, *args):
        if command[1] == "rev-parse":
            return native.DEPOT_REVISION
        if command[1] == "status":
            return " M ordinary_unreviewed.py"
        return "\n".join([*native.DEPOT_BRIDGE_PREIMAGES, "ordinary_unreviewed.py"])
    monkeypatch.setattr(native, "capture", metadata_only)
    with pytest.raises(AgentToolError, match="exceed the exact"):
        builder.verify_sources()


def test_owned_environment_excludes_cwd_executable_lookup(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    builder = Builder(tmp_path / "cache", tmp_path / "out", 2)
    monkeypatch.setattr(native.shutil, "which", lambda name: str(tmp_path / "Git/cmd/git.exe"))
    monkeypatch.setenv("PYTHONPATH", "ordinary unwanted inherited module path")
    env = builder.environment()
    assert env["NoDefaultCurrentDirectoryInExePath"] == "1"
    assert env["DEPOT_TOOLS_UPDATE"] == "0"
    assert env["GIT_CONFIG_GLOBAL"] == str(builder.workspace / "git-global.config")
    assert "PYTHONPATH" not in env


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


def inert_pdb_adapter_builder(tmp_path):
    builder = Builder(tmp_path / "cache", tmp_path / "overlay", 2)
    # One real fixture directory represents both sides of the samefile guard;
    # no junction or vendor executable is created by these offline tests.
    builder.vs = builder.alias / "vs-adapter"
    tools = builder.vs / "VC/Tools"
    library = tools / "MSVC/14.44.35207/lib/x64/libcmt.lib"
    library.parent.mkdir(parents=True)
    library.write_bytes(b"inert qualified archive fixture")
    builder.toolchain = {}
    return builder, library


def test_pdb_adapter_normalization_records_archive_and_retained_members(tmp_path, monkeypatch):
    import tools.agent.build_math_native as native
    builder, library = inert_pdb_adapter_builder(tmp_path)
    monkeypatch.setattr(native, "ROOT", tmp_path)
    built = builder.alias / "v8/out/pyxcybsim"
    built.mkdir(parents=True)
    (built / "mini_racer.dll.pdb").write_bytes(b"inert PDB fixture")
    (built / "mini_racer.dll.rsp").write_text("")
    reader = builder.alias / "v8/third_party/llvm-build/Release+Asserts/bin/llvm-pdbutil.exe"
    reader.parent.mkdir(parents=True)
    reader.write_bytes(b"inert reader fixture, never executed")
    (builder.cache / "description").mkdir()
    builder.state["build_tool_identities"] = {"msvc-toolset": {"version": "14.44.35207"}}
    log = tmp_path / "pdb.log"
    log.write_text("""Mod 0000 | `producer\\new_scalar.obj`:
Obj: `o:\\vs-adapter\\VC\\Tools\\MSVC\\14.44.35207\\lib\\x64\\libcmt.lib`:
Mod 0001 | `producer\\unused.obj`:
Obj: `O:\\VS-ADAPTER\\VC\\TOOLS\\MSVC\\14.44.35207\\lib\\x64\\libcmt.lib`:
Section Contributions
SC[.text] | mod = 0, 0001:0010, size = 60, data crc = 0,
SC[.text] | mod = 1, 0001:0080, size = 0, data crc = 0,
""")

    def recorded_pdb_step(name, command, timeout, **kwargs):
        assert name == "pdb_link_contributions"
        builder.state["logs"].append({"log": "pdb.log"})

    monkeypatch.setattr(builder, "step", recorded_pdb_step)
    builder.collect_link_libraries()
    result = json.loads((builder.cache / "description/LINK-LIBRARY-PROVENANCE.json").read_text())
    assert result["debug_path_normalization"]["o:/vs-adapter/VC/Tools/"] == "qualified-visual-studio/VC/Tools/"
    assert len(result["libraries"]) == 1
    record = result["libraries"]["visual-studio/VC/Tools/MSVC/14.44.35207/lib/x64/libcmt.lib"]
    assert record["input"]["sha256"] == sha256(library)
    assert len(record["pdb_modules"]) == 2
    assert [item["member"] for item in record["members_with_final_contributions"]] == ["new_scalar.obj"]


@pytest.mark.parametrize("original", [
    r"o:\vs-adapter\VC\Redist\libcmt.lib",
    r"o:\vs-adapter-other\VC\Tools\libcmt.lib",
    r"o:\host\libcmt.lib",
    r"o:\vs-adapter\VC\Tools\..\libcmt.lib",
    r"o:\vs-adapter\VC\Tools\C:\libcmt.lib",
    r"o:\vs-adapter\VC\Tools\libcmt.lib:other.lib",
])
def test_pdb_adapter_normalization_rejects_unqualified_paths(tmp_path, original):
    builder, _ = inert_pdb_adapter_builder(tmp_path)
    with pytest.raises(AgentToolError, match="PDB VC/Tools"):
        builder.resolve_pdb_vs_tools_library(original)


def test_pdb_adapter_normalization_requires_admission_and_same_root(tmp_path):
    builder, _ = inert_pdb_adapter_builder(tmp_path)
    original = r"o:\vs-adapter\VC\Tools\MSVC\14.44.35207\lib\x64\libcmt.lib"
    builder.toolchain = None
    with pytest.raises(AgentToolError, match="qualified adapter prefix"):
        builder.resolve_pdb_vs_tools_library(original)
    builder.toolchain = {}
    builder.vs = tmp_path / "different-vs"
    (builder.vs / "VC/Tools").mkdir(parents=True)
    with pytest.raises(AgentToolError, match="differs from the qualified input root"):
        builder.resolve_pdb_vs_tools_library(original)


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
